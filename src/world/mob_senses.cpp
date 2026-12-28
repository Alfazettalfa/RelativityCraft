#include "mob_brain.hpp"

#include "falcon/game/light_trails.hpp"
#include "falcon/util/relativity.hpp"

#include <algorithm>
#include <cmath>

// Mobs: what is remembered of where things were while light is slow, and what a mob therefore sees. Nothing here runs while relativity is off.

namespace falcon {
namespace {

constexpr double kSight = 32.0;  // blocks: further off, no brain looks at another creature

// Where the light of something shows it that has these samples, the newest `age` ticks old (0: from the last tick), to an eye. Nothing when no light of it
// has come yet, or when its last has gone by.
std::optional<double> momentOf(const MobTrail& trail, long long tick, double partial, const std::array<double, 3>& eye, double middle) {
    if (trail.samples.empty()) return std::nullopt;
    const double newest = static_cast<double>(trail.samples.size() - 1), present = newest + static_cast<double>(tick - trail.lastTick) + partial;
    const auto distanceAt = [&](double t) {
        const auto k = static_cast<std::size_t>(std::clamp(std::floor(t), 0.0, std::max(0.0, newest - 1.0)));
        const MobSample &a = trail.samples[k], &b = trail.samples[std::min(k + 1, trail.samples.size() - 1)];
        const double part = std::clamp(t - static_cast<double>(k), 0.0, 1.0);
        return std::hypot(a.x + (b.x - a.x) * part - eye[0], a.y + (b.y - a.y) * part + middle - eye[1], a.z + (b.z - a.z) * part - eye[2]);
    };
    const double t = momentSeen(present, relativity::speedOfLight() / 20.0, distanceAt);
    if (t < 0.0 && trail.bornHere) return std::nullopt;
    if (trail.gone && t > newest) return std::nullopt;
    return t;
}

std::array<double, 3> placeAt(const MobTrail& trail, double t) {
    const double newest = static_cast<double>(trail.samples.size() - 1);
    const auto k = static_cast<std::size_t>(std::clamp(std::floor(t), 0.0, std::max(0.0, newest - 1.0)));
    const MobSample &a = trail.samples[k], &b = trail.samples[std::min(k + 1, trail.samples.size() - 1)];
    const double part = std::clamp(t - static_cast<double>(k), 0.0, 1.0);
    return {a.x + (b.x - a.x) * part, a.y + (b.y - a.y) * part, a.z + (b.z - a.z) * part};
}

}  // namespace

void Mobs::remember(const Mob& m) {
    if (!relativity::enabled()) return;
    if (const auto found = trails_.find(m.id); found != trails_.end()) found->second.gone = std::make_shared<const Mob>(m);
}

void Mobs::recordTrails(const std::array<double, 3>& playerFeet, double playerEyeY, float playerYaw, float playerPitch, double reach) {
    ++trailTick_;
    const std::size_t keep = trailLength(reach);
    playerTrail_.push_back({playerFeet, playerEyeY, playerYaw, playerPitch});
    while (playerTrail_.size() > keep) playerTrail_.pop_front();
    for (const Mob& m : mobs_) {
        MobTrail& trail = trails_[m.id];
        if (trail.samples.empty()) trail.bornHere = m.age <= 1 && trailTick_ > 2;
        trail.lastTick = trailTick_;
        trail.samples.push_back({m.x, m.y, m.z, m.properTicks, m.yaw, m.headYaw, m.headPitch, m.limbPos, m.limbSpeed, m.health, m.flapTime, m.action, m.age, m.hurtTime,
                                 m.deathTime, m.burn, m.fuse, m.fuseDir});
        while (trail.samples.size() > keep) {
            trail.samples.pop_front();
            trail.bornHere = false;
        }
    }
    // (one that is gone stays until light has crossed all that is drawn; one that left without a word, with a chunk or a dimension, goes at once)
    std::erase_if(trails_, [&](const auto& entry) {
        const long long age = trailTick_ - entry.second.lastTick;
        return entry.second.gone ? age > static_cast<long long>(keep) : age > 0;
    });
}

MobSenses::MobSenses(Mobs& mobs, Mob& mob, const MobTick& in) : mobs_(mobs), mob_(mob), real_(in), tick_(relativity::enabled() ? mobs.sensed_ : in) {
    if (!relativity::enabled()) return;
    on_ = true;
    const std::array<double, 3> eye = {mob.x, mob.eyeY(), mob.z};
    const double light = relativity::speedOfLight() / 20.0;
    // The player. (The samples are from the ends of the ticks before this one, and where the player is now is `in`.)
    MobTick& sees = mobs.sensed_;
    sees.player = in.player;
    sees.playerEyeY = in.playerEyeY;
    sees.playerYaw = in.playerYaw;
    sees.playerPitch = in.playerPitch;
    const auto& trail = mobs.playerTrail_;
    if (!trail.empty()) {
        const double middle = static_cast<double>(in.playerHeight) * 0.5, newest = static_cast<double>(trail.size() - 1);
        const auto at = [&](double t) {
            const auto k = static_cast<std::size_t>(std::clamp(std::floor(t), 0.0, newest));
            const double part = std::clamp(t - static_cast<double>(k), 0.0, 1.0);
            Mobs::PlayerSample s = trail[k];
            const Mobs::PlayerSample next = k + 1 < trail.size() ? trail[k + 1] : Mobs::PlayerSample{in.player, in.playerEyeY, in.playerYaw, in.playerPitch};
            for (std::size_t i = 0; i < 3; ++i) s.feet[i] += (next.feet[i] - s.feet[i]) * part;
            s.eyeY += (next.eyeY - s.eyeY) * part;
            return s;
        };
        const double t = momentSeen(newest + 1.0, light, [&](double when) {
            const Mobs::PlayerSample s = at(when);
            return std::hypot(s.feet[0] - eye[0], s.feet[1] + middle - eye[1], s.feet[2] - eye[2]);
        });
        const Mobs::PlayerSample s = at(std::max(t, 0.0));
        sees.player = s.feet;
        sees.playerEyeY = s.eyeY;
        sees.playerYaw = s.yaw;
        sees.playerPitch = s.pitch;
    }
    // The other creatures: put where they are seen for as long as this one thinks.
    std::vector<Mob>& all = mobs.mobs_;
    for (std::size_t i = 0; i < all.size(); ++i) {
        Mob& other = all[i];
        const double dx = other.x - mob.x, dy = other.y - mob.y, dz = other.z - mob.z;
        if (&other == &mob || dx * dx + dy * dy + dz * dz > kSight * kSight) continue;
        const auto found = mobs.trails_.find(other.id);
        if (found == mobs.trails_.end()) continue;
        const std::optional<double> t = momentOf(found->second, mobs.trailTick_, 0.0, eye, static_cast<double>(other.height) * 0.5);
        if (!t) continue;
        const std::array<double, 3> seen = placeAt(found->second, *t);
        moved_.push_back({i, other.id, {other.x, other.y, other.z}, seen});
        other.x = seen[0];
        other.y = seen[1];
        other.z = seen[2];
    }
    mobs.senses_ = this;
}

MobSenses::~MobSenses() {
    if (!on_) return;
    mobs_.senses_ = nullptr;
    for (const Moved& was : moved_) {
        if (was.index >= mobs_.mobs_.size()) continue;
        Mob& other = mobs_.mobs_[was.index];
        if (other.id != was.id) continue;
        if (other.x != was.seen[0] || other.y != was.seen[1] || other.z != was.seen[2]) continue;  // (what this one did has put it somewhere else)
        other.x = was.real[0];
        other.y = was.real[1];
        other.z = was.real[2];
    }
}

namespace {
// A blow is aimed at what is seen. It lands when the victim is really no more than a block further off than it looks.
bool stillThere(const Mob& mob, const std::array<double, 3>& seen, const std::array<double, 3>& real) {
    const double looks = std::hypot(seen[0] - mob.x, seen[1] - mob.y, seen[2] - mob.z), is = std::hypot(real[0] - mob.x, real[1] - mob.y, real[2] - mob.z);
    return is <= looks + 1.0;
}
}  // namespace

bool MobSenses::landsOnPlayer() const { return !on_ || stillThere(mob_, tick_.player, real_.player); }
bool MobSenses::lands(int victim) const {
    for (const Moved& m : moved_) {
        if (m.id == victim) return stillThere(mob_, m.seen, m.real);
    }
    return true;
}

std::optional<std::array<double, 3>> Mobs::playerSeenBy(int id) const {
    const auto mob = std::find_if(mobs_.begin(), mobs_.end(), [&](const Mob& m) { return m.id == id; });
    if (!relativity::enabled() || mob == mobs_.end() || playerTrail_.empty()) return std::nullopt;
    Mobs& self = const_cast<Mobs&>(*this);  // (the senses put everything back)
    MobTick in = sensed_;
    in.player = playerTrail_.back().feet;
    in.playerEyeY = playerTrail_.back().eyeY;
    const MobSenses senses(self, *self.find(id), in);
    return senses.tick().player;
}

std::optional<std::array<double, 3>> Mobs::mobSeenBy(int id, int other) const {
    const auto mob = std::find_if(mobs_.begin(), mobs_.end(), [&](const Mob& m) { return m.id == id; });
    const auto trail = trails_.find(other);
    if (!relativity::enabled() || mob == mobs_.end() || trail == trails_.end()) return std::nullopt;
    const std::optional<double> t = momentOf(trail->second, trailTick_, 0.0, {mob->x, mob->eyeY(), mob->z}, 0.0);
    return t ? std::optional(placeAt(trail->second, *t)) : std::nullopt;
}

}  // namespace falcon
