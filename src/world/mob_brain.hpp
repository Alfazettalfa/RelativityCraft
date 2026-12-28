#pragma once

// What a species with wits of its own (world/mob_special.cpp) may ask of the shared brain (world/mob.cpp's MobBrain).

#include "falcon/world/mob.hpp"

#include <array>
#include <cstddef>
#include <vector>

namespace falcon {

struct MobActs {
    Mobs& mobs;
    Mob& m;
    const MobTick& in;
    const Level& level;
    double dx, dy, dz, distSq;  // to the player's feet

    MobActs(Mobs& mobs_, Mob& m_, const MobTick& in_) : mobs(mobs_), m(m_), in(in_), level(*in_.level) {
        dx = in.player[0] - m.x;
        dy = in.player[1] - m.y;
        dz = in.player[2] - m.z;
        distSq = dx * dx + dy * dy + dz * dz;
    }
    MobActs(const MobActs&) = delete;
    MobActs& operator=(const MobActs&) = delete;

    [[nodiscard]] virtual float random() = 0;        // 0..1
    [[nodiscard]] virtual int randomInt(int bound) = 0;  // 0..bound-1
    virtual void walkTo(double tx, double ty, double tz, float speed) = 0;
    virtual void turnBody(float target, float maxStep) = 0;
    virtual void lookAt(double tx, double ty, double tz) = 0;
    virtual void lookAhead() = 0;
    virtual void stop() = 0;
    virtual void wander() = 0;
    [[nodiscard]] virtual bool canSeePlayer() const = 0;
    // A blow or a shot's worth of damage, as the game gives it on Normal: the difficulty scales it here.
    virtual void hurtPlayer(float amount, float knockback) = 0;
    virtual void effectPlayer(const char* effect, int ticks, int amplifier) = 0;
    [[nodiscard]] virtual bool shielded() const = 0;  // the player's shield is up towards this mob (ask before hurtPlayer)
    virtual void sound(const char* event, float volume, float pitch) = 0;
    virtual void drop(const char* item, int count) = 0;
    virtual void particle(const char* name, double x, double y, double z) = 0;
    virtual bool teleportRandom() = 0;
    virtual bool setBlock(int x, int y, int z, Block b) = 0;
    virtual void barter() = 0;            // a piglin's side of a trade, where it stands
    virtual void explode(float power) = 0;  // where it stands (nothing when mobs may not change the world)

protected:
    ~MobActs() = default;
};

// While one of these lives, the world is as the light shows it to one mob (util/relativity.hpp): the player of tick() and every other mob near it are where
// they were when their light left. The brains are written as if they saw things where they are, and so they chase, flee, aim and look at what they SEE.
// What they do happens to the real ones: a blow at somebody who is no longer there misses (lands()).
class MobSenses {
public:
    MobSenses(Mobs& mobs, Mob& mob, const MobTick& in);
    ~MobSenses();
    MobSenses(const MobSenses&) = delete;
    MobSenses& operator=(const MobSenses&) = delete;
    [[nodiscard]] const MobTick& tick() const { return tick_; }
    [[nodiscard]] bool landsOnPlayer() const;
    [[nodiscard]] bool lands(int victim) const;

private:
    struct Moved {
        std::size_t index;
        int id;
        std::array<double, 3> real, seen;
    };
    Mobs& mobs_;
    Mob& mob_;
    const MobTick& real_;
    const MobTick& tick_;
    std::vector<Moved> moved_;
    bool on_ = false;
};

// True when the species is one of those here, which has then thought for this tick.
bool tickSpecialBrain(MobActs& a);
// What it does about the creatures round it (world/mob_goals.cpp). True when that took the tick.
bool tickGoals(MobActs& a);

}  // namespace falcon
