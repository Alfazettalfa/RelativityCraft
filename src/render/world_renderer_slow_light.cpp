#include "falcon/render/world_renderer.hpp"
#include "world_renderer_internal.hpp"

#include <algorithm>
#include <cmath>
#include <unordered_set>

// WorldRenderer: the blocks and the light as they are seen while light is slow (util/relativity.hpp). Off, none of it costs more than a comparison.

namespace falcon {
namespace {

constexpr int kReach = 15;                    // a light goes no further than this
constexpr std::size_t kMostFronts = 32;       // (more at once, a flood or a chain of TNT: the oldest are shown at once)
constexpr double kSoonest = 1.0 / 120.0;      // seconds: what arrives sooner is taken to arrive at once

double distance(double ax, double ay, double az, double bx, double by, double bz) { return std::sqrt((ax - bx) * (ax - bx) + (ay - by) * (ay - by) + (az - bz) * (az - bz)); }

// The light arrays of a section may be shared with a worker that reads them, so they are copied before they are written.
void setLight(std::shared_ptr<const NibbleArray>& array, std::uint8_t fill, int index, int value) {
    auto copy = std::make_shared<NibbleArray>();
    if (array) copy->data = array->data;
    else copy->data.fill(static_cast<std::uint8_t>(fill | (fill << 4)));
    copy->set(index, value);
    array = std::move(copy);
}

}  // namespace

std::size_t WorldRenderer::unseenEdits() const {
    std::size_t n = 0;
    for (const auto& [pos, edits] : unseen_) n += edits.size();
    return n;
}

Block WorldRenderer::blockAsSeen(int x, int y, int z) const {
    if (const auto found = unseen_.find({chunkOf(x), chunkOf(z)}); found != unseen_.end()) {
        for (const UnseenEdit& e : found->second) {
            if (e.x == x && e.y == y && e.z == z) return e.was;  // (the oldest of them first)
        }
    }
    return level_.block(x, y, z);
}

bool WorldRenderer::keepUnseen(int x, int y, int z, Block was) {
    if (slowLight_ <= 0.0) return false;
    if (distance(x + 0.5, y + 0.5, z + 0.5, slowEye_[0], slowEye_[1], slowEye_[2]) < slowLight_ * kSoonest) return false;
    unseen_[{chunkOf(x), chunkOf(z)}].push_back({x, y, z, was, slowClock_});
    return true;
}

void WorldRenderer::keepSeenLight(const std::vector<ChunkPos>& chunks, double x, double y, double z) {
    if (slowLight_ <= 0.0) return;
    for (const ChunkPos& c : chunks) {
        const Chunk* chunk = level_.chunk(c);
        if (chunk != nullptr && chunk->light && !seenLight_.contains(c)) seenLight_[c] = std::make_shared<ChunkLight>(*chunk->light);
    }
    fronts_.push_back({x, y, z, slowClock_});
    if (fronts_.size() > kMostFronts) fronts_.erase(fronts_.begin());
}

void WorldRenderer::forgetSlowLight(ChunkPos pos) {
    unseen_.erase(pos);
    seenLight_.erase(pos);
}

bool WorldRenderer::seenEmpty(const SectionKey& key) const {
    const Chunk* chunk = level_.chunk({key.x, key.z});
    if (chunk == nullptr) return true;
    if (chunk->sections[static_cast<std::size_t>(key.y)]) return false;
    const auto found = unseen_.find({key.x, key.z});
    return found == unseen_.end() || std::none_of(found->second.begin(), found->second.end(), [&](const UnseenEdit& e) { return sectionOf(e.y) == key.y && !blockRegistry().isAir(e.was); });
}

SectionNeighborhood WorldRenderer::seenNeighborhood(const SectionKey& key) const {
    SectionNeighborhood around = snapshotNeighborhood(level_, key.x, key.y, key.z);
    if (unseen_.empty() && seenLight_.empty()) return around;
    for (int dz = -1; dz <= 1; ++dz) {
        for (int dx = -1; dx <= 1; ++dx) {
            const ChunkPos pos{key.x + dx, key.z + dz};
            if (const auto light = seenLight_.find(pos); light != seenLight_.end()) around.lights[static_cast<std::size_t>((dx + 1) + 3 * (dz + 1))] = light->second;
            const auto edits = unseen_.find(pos);
            if (edits == unseen_.end()) continue;
            for (int dy = -1; dy <= 1; ++dy) {
                const int sy = key.y + dy;
                if (sy < 0 || sy >= kSectionCount) continue;
                std::unique_ptr<SectionBuilder> section;
                SectionPtr& slot = around.sections[static_cast<std::size_t>(SectionNeighborhood::slot(dx, dy, dz))];
                for (auto e = edits->second.rbegin(); e != edits->second.rend(); ++e) {  // (the oldest last: it is what is seen)
                    if (sectionOf(e->y) != sy) continue;
                    if (!section) {
                        section = std::make_unique<SectionBuilder>();
                        section->load(slot);
                    }
                    section->set(e->x & 15, (e->y - kMinY) & 15, e->z & 15, e->was);
                }
                if (section) slot = section->build();
            }
        }
    }
    return around;
}

// Once a frame: what has arrived since the last one.
void WorldRenderer::advanceSlowLight() {
    if (unseen_.empty() && seenLight_.empty() && fronts_.empty()) return;
    std::unordered_set<SectionKey, SectionKeyHash> changed;
    const auto touch = [&](int x, int y, int z) {  // the section of a block, and the ones whose faces look at it
        for (int dz = -1; dz <= 1; ++dz) {
            for (int dy = -1; dy <= 1; ++dy) {
                for (int dx = -1; dx <= 1; ++dx) {
                    const int sy = y + dy < kMinY || y + dy >= kMaxY ? -1 : sectionOf(y + dy);
                    if (sy >= 0) changed.insert({chunkOf(x + dx), chunkOf(z + dz), sy});
                }
            }
        }
    };
    const double speed = slowLight_ > 0.0 ? slowLight_ : 1.0e30;  // (switched off: everything arrives)
    for (auto it = unseen_.begin(); it != unseen_.end();) {
        std::erase_if(it->second, [&](const UnseenEdit& e) {
            if (distance(e.x + 0.5, e.y + 0.5, e.z + 0.5, slowEye_[0], slowEye_[1], slowEye_[2]) > speed * (slowClock_ - e.at)) return false;
            touch(e.x, e.y, e.z);
            return true;
        });
        it = it->second.empty() ? unseen_.erase(it) : std::next(it);
    }
    for (LightFront& f : fronts_) {
        if (speed * (slowClock_ - f.drawnAt) < 1.0 && f.drawnAt >= f.at) continue;  // (it has not come a block further)
        f.drawnAt = slowClock_;
        const double way = speed * (slowClock_ - f.at);
        const int r = static_cast<int>(std::min(way, static_cast<double>(kReach))) + 1;
        const int fx = static_cast<int>(std::floor(f.x)), fy = static_cast<int>(std::floor(f.y)), fz = static_cast<int>(std::floor(f.z));
        for (int z = fz - r; z <= fz + r; ++z) {
            for (int x = fx - r; x <= fx + r; ++x) {
                const ChunkPos pos{chunkOf(x), chunkOf(z)};
                const auto seen = seenLight_.find(pos);
                const Chunk* chunk = level_.chunk(pos);
                if (seen == seenLight_.end() || chunk == nullptr || !chunk->light) continue;
                const ChunkLight& real = *chunk->light;
                for (int y = std::max(fy - r, kMinY); y <= std::min(fy + r, kMaxY - 1); ++y) {
                    const int sky = real.skyAt(x & 15, y, z & 15), block = real.blockAt(x & 15, y, z & 15);
                    const bool other = seen->second->skyAt(x & 15, y, z & 15) != sky || seen->second->blockAt(x & 15, y, z & 15) != block;
                    if (!other) continue;
                    if (distance(x + 0.5, y + 0.5, z + 0.5, f.x, f.y, f.z) + distance(x + 0.5, y + 0.5, z + 0.5, slowEye_[0], slowEye_[1], slowEye_[2]) > way) continue;
                    if (seen->second.use_count() > 1) seen->second = std::make_shared<ChunkLight>(*seen->second);  // (a worker is reading the old one)
                    ChunkLight& light = *seen->second;
                    const auto s = static_cast<std::size_t>(sectionOf(y));
                    const int index = SectionData::index(x & 15, (y - kMinY) & 15, z & 15);
                    setLight(light.sky[s], light.skyFill[s], index, sky);
                    setLight(light.block[s], light.blockFill[s], index, block);
                    touch(x, y, z);
                }
            }
        }
    }
    // A front that has gone by everything, with its light worked out, is done; a chunk without one is seen as it is.
    std::erase_if(fronts_, [&](const LightFront& f) {
        const double furthest = 2.0 * (kReach + 2) + distance(f.x, f.y, f.z, slowEye_[0], slowEye_[1], slowEye_[2]);
        if (speed * (slowClock_ - f.at) < furthest) return false;
        for (int dz = -1; dz <= 1; ++dz) {
            for (int dx = -1; dx <= 1; ++dx) {
                if (lightRequested_.contains({chunkOf(static_cast<int>(std::floor(f.x))) + dx, chunkOf(static_cast<int>(std::floor(f.z))) + dz})) return false;
            }
        }
        return true;
    });
    for (auto it = seenLight_.begin(); it != seenLight_.end();) {
        const ChunkPos pos = it->first;
        const bool crossed = std::any_of(fronts_.begin(), fronts_.end(), [&](const LightFront& f) {
            return std::abs(chunkOf(static_cast<int>(std::floor(f.x))) - pos.x) <= 1 && std::abs(chunkOf(static_cast<int>(std::floor(f.z))) - pos.z) <= 1;
        });
        if (crossed) {
            ++it;
            continue;
        }
        const Chunk* chunk = level_.chunk(pos);
        if (chunk != nullptr && chunk->light) {
            for (int sy = 0; sy < kSectionCount; ++sy) {
                const auto s = static_cast<std::size_t>(sy);
                if (it->second->sky[s] == chunk->light->sky[s] && it->second->block[s] == chunk->light->block[s]) continue;
                bool same = true;
                for (int y = kMinY + sy * 16; y < kMinY + sy * 16 + 16 && same; ++y) {
                    for (int i = 0; i < 256 && same; ++i) same = it->second->skyAt(i & 15, y, i >> 4) == chunk->light->skyAt(i & 15, y, i >> 4) && it->second->blockAt(i & 15, y, i >> 4) == chunk->light->blockAt(i & 15, y, i >> 4);
                }
                if (!same) touch(pos.x * 16 + 8, kMinY + sy * 16 + 8, pos.z * 16 + 8);
            }
        }
        it = seenLight_.erase(it);
    }
    // (a few at once, so that they show in this frame; the rest on the workers)
    constexpr std::size_t kMeshNowMost = 2;
    if (changed.size() <= kMeshNowMost) {
        for (const SectionKey& key : changed) meshNow(key);
    } else {
        for (const SectionKey& key : changed) meshLater(key);
    }
}

}  // namespace falcon
