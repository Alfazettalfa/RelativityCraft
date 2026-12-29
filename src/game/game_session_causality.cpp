// GameSession: what is on its way while light is slow (util/relativity.hpp). Nothing the player does, and nothing that happens to a block, matters anywhere before light could have
// gone there: a click on a chest opens it when it has got there, and the window comes up when the sight of what is in it has come back; a blow goes out along the look as fast as
// light and hits what it meets on its way; and a block hears of what happens next to it a block's way of light later. (Redstone has its own clockwork: world/redstone.hpp.)
#include "falcon/game/game_session.hpp"
#include "falcon/util/relativity.hpp"
#include "falcon/world/mob.hpp"

#include <algorithm>
#include <cmath>
#include <utility>

namespace falcon {

double GameSession::moment() const { return arriving_ ? *arriving_ : static_cast<double>(worldTicks_); }

double GameSession::lightTicks(double blocks) const { return relativity::enabled() && !remote_ ? blocks * 20.0 / relativity::speedOfLight() : 0.0; }

void GameSession::afterLight(double blocks, std::function<void()> arrives) {
    const double ticks = lightTicks(blocks);
    if (ticks <= 0.0) arrives();
    else onItsWay_.emplace(moment() + ticks, std::move(arrives));
}

// After the world's clock has gone on by a tick: what has come by now. `all`: whatever is on its way, before the world is saved and left.
void GameSession::letArrive(bool all) {
    for (int guard = 0; guard < 200000 && !onItsWay_.empty() && (all || onItsWay_.begin()->first <= static_cast<double>(worldTicks_)); ++guard) {
        auto next = onItsWay_.extract(onItsWay_.begin());
        arriving_ = next.key();
        next.mapped()();
    }
    arriving_.reset();
    if (all && redstone_) redstone_->settle();
    advanceBlows();
}

double GameSession::reachTo(int x, int y, int z) const {
    return reaching_ ? std::max(0.0, std::hypot(x + 0.5 - reaching_->from[0], y + 0.5 - reaching_->from[1], z + 0.5 - reaching_->from[2]) - 0.5) : 0.0;
}

// ---- the player's hands ----

// While this lives, what the player's click does to blocks is gathered, and sent off when it is all known: a door is two blocks, and they are put down together.
GameSession::Reaching::Reaching(GameSession& session, const std::array<double, 3>& eye) : session_(session) {
    if (relativity::enabled() && !session.remote_) session.reaching_ = Reach{eye, {}, 0.0};
}
GameSession::Reaching::~Reaching() {
    if (!session_.reaching_) return;
    Reach reach = std::move(*session_.reaching_);
    session_.reaching_.reset();
    if (reach.edits.empty()) return;
    for (const Reach::Edit& edit : reach.edits) session_.awaited_.insert(edit.at);
    session_.afterLight(reach.farthest, [&session = session_, edits = std::move(reach.edits)] {
        for (const Reach::Edit& edit : edits) session.awaited_.erase(edit.at);
        // (Something else has come to stand there meanwhile: the hand comes too late.)
        const Level& level = session.renderer_.level();
        for (const Reach::Edit& edit : edits) {
            const Block there = level.block(edit.at[0], edit.at[1], edit.at[2]);
            if (session.registry_->state(there).block != session.registry_->state(edit.was).block) return;
        }
        for (const Reach::Edit& edit : edits) session.setBlock(edit.at[0], edit.at[1], edit.at[2], edit.to);
    });
}

bool GameSession::handReachesFor(int x, int y, int z, Block block) {
    if (!reaching_) return false;
    const std::array<int, 3> at = {x, y, z};
    Block was = renderer_.level().block(x, y, z);
    for (const Reach::Edit& edit : reaching_->edits) {
        if (edit.at == at) was = edit.was;  // (a second thought of the same click)
    }
    std::erase_if(reaching_->edits, [&](const Reach::Edit& edit) { return edit.at == at; });
    reaching_->edits.push_back({at, was, block});
    reaching_->farthest = std::max(reaching_->farthest, reachTo(x, y, z));
    return true;
}

// ---- blows ----

void GameSession::advanceBlows() {
    if (blows_.empty()) return;
    const double light = relativity::enabled() ? relativity::speedOfLight() / 20.0 : 1.0e9;  // blocks a tick
    std::vector<FlyingBlow> still;
    for (FlyingBlow& blow : std::exchange(blows_, {})) {
        const double to = std::min(blow.limit, (static_cast<double>(worldTicks_) - blow.since) * light), way = to - blow.gone;
        const std::array<double, 3> from = {blow.from[0] + blow.along[0] * blow.gone, blow.from[1] + blow.along[1] * blow.gone, blow.from[2] + blow.along[2] * blow.gone};
        int kind = -1, id = -1;
        double nearest = way + 1.0e-6;
        const auto consider = [&](int what, int who, double distance) {
            if (who >= 0 && distance <= nearest) kind = what, id = who, nearest = distance;
        };
        double distance = nearest;
        if (mobSim_) {
            const int mob = mobSim_->pick(from, blow.along, nearest, &distance);
            consider(0, mob, distance);
        }
        const int boat = localBoatUnderCrosshair(from, blow.along, nearest, &distance);
        consider(1, boat, distance);
        const int cart = localMinecartUnderCrosshair(from, blow.along, nearest, &distance);
        consider(2, cart, distance);
        const int hanging = localHangingUnderCrosshair(from, blow.along, nearest, &distance);
        consider(3, hanging, distance);
        const int modEntity = modEntityUnderCrosshair(from, blow.along, nearest, &distance);
        consider(4, modEntity, distance);
        if (kind >= 0) {
            landing_ = blow.blow;
            if (kind == 0) attackMob(id);
            else if (kind == 1) attackLocalBoat(id);
            else if (kind == 2) attackLocalMinecart(id);
            else if (kind == 3) hitLocalHanging(id);
            else attackModEntity(id);
            landing_.reset();
            continue;
        }
        blow.gone = to;
        if (to < blow.limit - 1.0e-9) still.push_back(blow);
    }
    blows_.insert(blows_.end(), still.begin(), still.end());
}

}  // namespace falcon
