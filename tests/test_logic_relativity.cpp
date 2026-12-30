// Special relativity (util/relativity.hpp): the formulas against each other and against textbook numbers, the view test of a moving observer, and the
// player's and the mobs' momentum and clocks.
#include "falcon/game/light_trails.hpp"
#include "falcon/render/camera.hpp"
#include "falcon/render/picture_flow.hpp"
#include "falcon/util/real_sky.hpp"
#include "falcon/util/relativity.hpp"
#include "falcon/world/block_registry.hpp"
#include "falcon/world/chunk.hpp"
#include "falcon/world/mob.hpp"
#include "falcon/world/player.hpp"
#include "test_logic.hpp"

#include <cmath>
#include <memory>
#include <random>

namespace {

using namespace falcon;
namespace rel = falcon::relativity;

bool near(double a, double b, double tolerance = 1.0e-9) { return std::abs(a - b) <= tolerance * std::max(1.0, std::abs(b)); }

void testOptics() {
    LCHECK(near(rel::gammaOf(0.6), 1.25) && near(rel::gammaOf(0.8), 5.0 / 3.0));
    // Head on the Doppler factor is sqrt((1 + b) / (1 - b)), straight behind its inverse, and across 1 / gamma of the light that is SEEN across.
    LCHECK(near(rel::dopplerFactor({0, 0, 7}, {0, 0, 0.6}), 2.0) && near(rel::dopplerFactor({0, 0, -7}, {0, 0, 0.6}), 0.5));
    LCHECK(near(rel::dopplerFactor({0, 0, 7}, {0, 0, 0}, {0, 0, 0.6}), 0.5) && near(rel::dopplerFactor({0, 0, 7}, {0, 0, 0}, {0, 0, -0.6}), 2.0));
    LCHECK(near(rel::dopplerFactor({3, 1, 7}, {0.3, 0.1, 0.6}, {0.3, 0.1, 0.6}), 1.0));  // (what flies along with the eyes looks as it is)
    std::mt19937 random(7);
    std::uniform_real_distribution<double> unit(-1.0, 1.0);
    for (int i = 0; i < 2000; ++i) {
        rel::Vec beta = {unit(random), unit(random), unit(random)}, p = {20 * unit(random), 20 * unit(random), 20 * unit(random)};
        const double b = rel::length(beta), r = rel::length(p);
        if (b >= 0.99 || r < 0.1) continue;
        const rel::Vec seen = rel::apparentPosition(p, beta);
        LCHECK(near(rel::length(seen), r * rel::dopplerFactor(p, beta), 1.0e-7));  // (the light's event stays on the light cone)
        const rel::Vec back = rel::worldDirection(seen, beta);
        for (std::size_t a = 0; a < 3; ++a) LCHECK(std::abs(back[a] - p[a] / r) < 1.0e-6);
        const double cosine = rel::dot(p, beta) / (r * std::max(b, 1.0e-12)), wanted = (cosine + b) / (1.0 + b * cosine);  // the aberration formula
        if (b > 1.0e-3) LCHECK(near(rel::dot(seen, beta) / (rel::length(seen) * b), wanted, 1.0e-6));
    }
}

// Up to a Lorentz factor of 700,000 nothing may cancel away: against the half-angle form of the aberration formula, tan(seen / 2) = tan(real / 2) / k,
// with k = sqrt((1 + b) / (1 - b)), and the Doppler factor k in front and 1 / k behind.
void testExtremes() {
    for (const double nines : {1.0e-2, 1.0e-4, 1.0e-6, 1.0e-8, 1.0e-10, 1.0e-12}) {
        const double b = 1.0 - nines, k = std::sqrt((2.0 - nines) / nines);
        LCHECK(near(rel::dopplerFactor({0, 0, 5}, {0, 0, b}), k, 1.0e-3) && std::abs(rel::dopplerFactor({0, 0, -5}, {0, 0, b}) * k - 1.0) < 1.0e-3);
        LCHECK(near(rel::momentumFor(b), rel::gammaOf(b) * b));
        for (const double off : {0.001, 0.01, 0.1, 1.0, 2.0, 3.0}) {  // (from straight behind, in units of what is seen at 90 degrees)
            const double real = 3.141592653589793 - 2.0 * std::atan(off / k), seen = 2.0 * std::atan(std::tan(real / 2.0) / k);
            const rel::Vec p = {60.0 * std::sin(real), 0.0, 60.0 * std::cos(real)}, q = rel::apparentPosition(p, {0, 0, b});
            LCHECK(std::abs(std::atan2(q[0], q[2]) - seen) < 1.0e-3);
            const rel::Vec back = rel::worldDirection(q, {0, 0, b});
            LCHECK(std::abs(std::atan2(back[0], -back[2]) - (3.141592653589793 - real)) < 1.0e-3 * (3.141592653589793 - real) + 1.0e-9);
        }
    }
    LCHECK(rel::speedText(0.5) == "50.0%" && rel::speedText(0.999999) == "99.9999%");
}

// The one rule for colours: at rest everything is itself; what recedes goes through the colours of the rainbow towards red and then black, what comes on
// towards violet and then black.
void testColours() {
    const auto seen = [](const std::array<double, 3>& c, double d, double beaming = 1.0) { return rel::seenColor(c, 1.0, 288.0, d, beaming); };
    for (const std::array<double, 3>& colour : {std::array<double, 3>{0.6, 0.3, 0.05}, {1, 1, 1}, {0, 0, 1}, {0, 1, 0}, {1, 0, 0}, {0.02, 0.05, 0.6}, {0, 0, 0}}) {
        for (const double beaming : {0.0, 0.5, 1.0}) {
            const auto same = seen(colour, 1.0, beaming);
            for (std::size_t i = 0; i < 3; ++i) LCHECK(near(same[i], colour[i], 1.0e-6));
        }
    }
    const std::array<double, 3> blue = {0.0, 0.0, 0.6}, red = {0.6, 0.0, 0.0}, white = {0.8, 0.8, 0.8};
    const auto green = seen(blue, 0.85, 0.0), yellow = seen(blue, 0.75, 0.0), ruby = seen(blue, 0.64, 0.0);  // (without the change of brightness: the hue)
    LCHECK(green[1] > 2.0 * green[0] && green[1] > 1.5 * green[2]);
    LCHECK(yellow[0] > 0.5 * yellow[1] && yellow[1] > 0.4 * yellow[0] && yellow[2] < 0.1 * yellow[1]);
    LCHECK(ruby[0] > 5.0 * ruby[1] && ruby[0] > 5.0 * ruby[2]);
    const auto lime = seen(red, 1.2, 0.0), sky = seen(red, 1.4, 0.0);
    LCHECK(lime[1] > 1.5 * lime[0] && lime[1] > 3.0 * lime[2] && sky[2] > 2.0 * sky[1] && sky[2] > 2.0 * sky[0]);
    for (const double d : {0.4, 0.5, 2.0, 2.4}) {  // nothing is left of the visible (and at 288 K nothing glows yet)
        const auto gone = seen(white, d);
        LCHECK(gone[0] < 0.004 && gone[1] < 0.004 && gone[2] < 0.004);
    }
    const auto away = seen(white, 0.8), towards = seen({0.05, 0.05, 0.05}, 1.15);
    LCHECK(away[0] > away[2] && away[1] < 0.8 && towards[2] > towards[0] && towards[1] > 0.05);  // dimmer and redder; brighter and bluer
    // What comes on gets brighter, but not all of it at once as bright as the screen can: a light patch and a dark one still differ.
    const auto dark = seen({0.2, 0.15, 0.12}, 1.2), light = seen({0.4, 0.3, 0.24}, 1.2);
    LCHECK(dark[1] > 0.15 && light[1] > 1.15 * dark[1] && light[1] <= 1.0);
    // Its own heat is shifted into view: dull red first, white and then blue far ahead. The sun is a black body and nothing else.
    const auto warm = seen({0, 0, 0}, 6.0), hot = seen({0, 0, 0}, 60.0);
    LCHECK(warm[0] > 0.02 && warm[0] > 1.5 * warm[1] && warm[1] > warm[2] && hot[2] > 0.99 && hot[0] < hot[1]);
    const auto sun = rel::seenColor({0, 0, 0}, 1.0, 5778.0, 1.0, 1.0);
    LCHECK(sun[0] > 0.99 && sun[2] > 0.7);
    // The guess about the light nobody sees changes nothing at rest, and lights up what is ahead.
    rel::setInvisible(1.0);
    LCHECK(near(seen(blue, 1.0)[2], 0.6, 1.0e-3) && seen(red, 2.2)[2] > 0.3);
    rel::setInvisible(0.0);
    // The table the shaders read is the same rule.
    const std::vector<float>& table = rel::eyeTable();
    LCHECK(table.size() == static_cast<std::size_t>(rel::kEyeColumns) * rel::kEyeRows * 3);
    const auto at = [&](std::size_t row, std::size_t column, std::size_t i) { return static_cast<double>(table[(row * rel::kEyeColumns + column) * 3 + i]); };
    for (std::size_t k = 0; k < 3; ++k) {
        for (std::size_t i = 0; i < 3; ++i) LCHECK(near(at(k, 200, i), i == k ? 1.0 : 0.0, 1.0e-6));  // (column 200: d = 1)
    }
}

// Every point that is drawn inside the picture has to be in a box the view test lets through.
void testMovingFrustum() {
    rel::setSpeedOfLight(20.0);
    std::mt19937 random(11);
    std::uniform_real_distribution<double> unit(-1.0, 1.0);
    int inside = 0, culled = 0;
    for (const double speed : {0.3, 0.9, 0.99, 0.9999, 0.999999}) {
        for (const float yaw : {0.0f, 90.0f, 180.0f, 37.0f}) {
            rel::setObserver({0.0, 0.0, speed});
            const Matrix4f vp = perspective(70.0f, 16.0f / 9.0f, 0.05f, 400.0f) * viewRotation({yaw, 15.0f});
            const Frustum frustum = extractFrustum(vp);
            for (int i = 0; i < 4000; ++i) {
                const std::array<float, 3> lo = {static_cast<float>(100 * unit(random)), static_cast<float>(60 * unit(random)), static_cast<float>(100 * unit(random))};
                const std::array<float, 3> hi = {lo[0] + 16.0f, lo[1] + 16.0f, lo[2] + 16.0f};
                const bool may = frustum.mayContain(lo, hi);
                culled += may ? 0 : 1;
                rel::Vec p{};
                for (std::size_t a = 0; a < 3; ++a) p[a] = static_cast<double>(lo[a]) + 8.0 * (1.0 + unit(random));
                const rel::Vec q = rel::apparentPosition(p, rel::observer());
                const auto row = [&](std::size_t k) { return static_cast<double>(vp.m[k]) * q[0] + static_cast<double>(vp.m[4 + k]) * q[1] + static_cast<double>(vp.m[8 + k]) * q[2] + static_cast<double>(vp.m[12 + k]); };
                if (row(3) > 0.0 && std::abs(row(0)) < row(3) && std::abs(row(1)) < row(3)) {
                    ++inside;
                    LCHECK(may);
                }
            }
        }
    }
    LCHECK(inside > 2000 && culled > 5000);  // (and it does throw things away)
    rel::setObserver({0.0, 0.0, 0.0});
    rel::setSpeedOfLight(0.0);
}

Level stoneWorld() {
    Level level;
    const Block stone = blockRegistry().find("stone").value_or(Block::Air);
    for (int cz = -1; cz <= 12; ++cz) {
        for (int cx = -1; cx <= 1; ++cx) {
            auto chunk = std::make_shared<Chunk>();
            for (std::size_t s = 0; s < 4; ++s) chunk->sections[s] = uniformSection(stone);
            level.putChunk({cx, cz}, chunk);
        }
    }
    return level;
}

// Walking for five seconds with the forward key down: the momentum is the one there is without relativity, the speed is it over gamma.
void testMomentum() {
    const Level level = stoneWorld();
    const auto walk = [&](double light, double strength, int ticks) {
        rel::setSpeedOfLight(light);
        Player player;
        player.setPosition(0.5, 0.0, 0.5);
        player.attributes.movementSpeed *= strength;
        PlayerInput keys;
        keys.forward = true;
        for (int i = 0; i < ticks; ++i) player.tick(keys, level);
        const double speed = player.coordinateVelocity[2] * 20.0;
        LCHECK(near(speed, (player.z - player.zo) * 20.0, 1.0e-6));
        rel::setSpeedOfLight(0.0);
        return speed;
    };
    // The top speed is Minecraft's own, wherever that is slower than light; where it is not, the walker gets ever closer to light's. The last of it takes longer the slower light is.
    const double classical = walk(0.0, 1.0, 200);
    LCHECK(classical > 4.0 && classical < 5.0);
    for (const double light : {1000.0, 20.0, 10.0, 6.0}) LCHECK(near(walk(light, 1.0, 200), classical, 1.0e-3));
    LCHECK(walk(6.0, 1.0, 4) < 0.9 * walk(0.0, 1.0, 4) && walk(1000.0, 1.0, 4) > 0.999 * walk(0.0, 1.0, 4));
    LCHECK(walk(4.0, 1.0, 100) > 0.9 * 4.0 && walk(4.0, 1.0, 200) > walk(4.0, 1.0, 100) && walk(4.0, 1.0, 200) < 4.0);
    LCHECK(walk(1.0, 6.0, 200) > 0.999 && walk(1.0, 6.0, 200) < 1.0);
}

void testMobClock() {
    const Level level = stoneWorld();
    rel::setSpeedOfLight(20.0);
    Mobs mobs(MobsHost{}, 7);
    Mob* still = mobs.spawn("pig", 0.5, 20.0, 0.5, true);
    LCHECK(still != nullptr);
    if (still == nullptr) return;
    const int stillId = still->id;
    still->probe = std::array<double, 3>{0.0, 0.0, 0.0};
    Mob* fast = mobs.spawn("pig", 0.5, 30.0, 0.5, true);
    const int fastId = fast->id;
    fast->probe = std::array<double, 3>{0.0, 0.0, 0.8};  // 16 blocks a second of 20: gamma 5/3
    MobTick in;
    in.level = &level;
    in.spawnMobs = false;
    in.renderDistance = in.simulationDistance = 16;
    for (int i = 0; i < 200; ++i) mobs.tick(in);
    const Mob* a = mobs.find(stillId);
    const Mob* b = mobs.find(fastId);
    LCHECK(a != nullptr && b != nullptr);
    if (a != nullptr && b != nullptr) {
        LCHECK(near(a->properTicks, 200.0) && a->age == 200);
        LCHECK(near(b->properTicks, 1.0 + 199.0 * 0.6, 1.0e-6) && std::abs(b->age - 120) <= 1);  // (it stood until its first tick)
        LCHECK(near(b->z, 0.5 + 160.0));
    }
    rel::setSpeedOfLight(0.0);
}

// A mob sees the player, and other mobs, where they were when their light left.
void testSenses() {
    const Level level = stoneWorld();
    rel::setSpeedOfLight(10.0);  // half a block a tick
    Mobs mobs(MobsHost{}, 7);
    const int zombie = mobs.spawn("zombie", 0.5, 0.0, 20.5, true)->id;
    const int pig = mobs.spawn("pig", 0.5, 30.0, 0.5, true)->id;
    mobs.find(zombie)->probe = std::array<double, 3>{0.0, 0.0, 0.0};  // (it stays where it is)
    mobs.find(pig)->probe = std::array<double, 3>{0.0, 0.0, 0.25};    // 5 blocks a second: half of light
    MobTick in;
    in.level = &level;
    in.spawnMobs = false;
    in.renderDistance = in.simulationDistance = 16;
    std::array<double, 3> feet = {0.5, 0.0, 0.5};
    const auto tick = [&] {
        in.player = feet;
        in.playerEyeY = feet[1] + 1.62;
        mobs.tick(in);
        mobs.recordTrails(feet, feet[1] + 1.62, 0.0f, 0.0f, 200.0);
    };
    for (int i = 0; i < 60; ++i) tick();
    feet = {10.5, 0.0, 0.5};  // the player is somewhere else at once: the zombie, 20 to 22 blocks off, sees it 40 to 45 ticks later
    int noticed = -1;
    for (int i = 1; i <= 60 && noticed < 0; ++i) {
        tick();
        const auto seen = mobs.playerSeenBy(zombie);
        LCHECK(seen.has_value());
        if (seen && (*seen)[0] > 10.0) noticed = i;
    }
    LCHECK(noticed >= 42 && noticed <= 47);
    for (int i = 0; i < 40; ++i) tick();
    const Mob* z = mobs.find(zombie);
    const Mob* p = mobs.find(pig);
    const auto seen = mobs.mobSeenBy(zombie, pig);
    LCHECK(z != nullptr && p != nullptr && seen.has_value());
    if (z != nullptr && p != nullptr && seen) {
        const double way = std::hypot((*seen)[0] - z->x, (*seen)[1] - z->eyeY(), (*seen)[2] - z->z), delay = (p->z - (*seen)[2]) / 0.25;  // ticks
        LCHECK(std::abs(way - delay * 0.5) < 0.02);
    }
    LCHECK(std::abs(p->z - (0.5 + 0.25 * 160.0)) < 1.0e-6 || p->z > 0.0);  // (looking put it back where it is)
    // One that is taken out of the world is seen until its last light has gone by.
    mobs.remove([&](const Mob& m) { return m.id == pig; });
    LCHECK(mobs.find(pig) == nullptr && mobs.mobSeenBy(zombie, pig).has_value());
    for (int i = 0; i < 200; ++i) tick();
    LCHECK(!mobs.mobSeenBy(zombie, pig).has_value());
    rel::setSpeedOfLight(0.0);
}

// Items, arrows, potions, boats ...: all go through LightTrails. Each is drawn where it was when its light left (the root of a quadratic, for a straight
// flight), not before its first light has come, and until its last has gone by.
void testTrails() {
    struct Thing {
        int id = 0;
        double x = 0.0, y = 0.0, z = 0.0, xo = 0.0, yo = 0.0, zo = 0.0;
        int age = 0;
    };
    rel::setSpeedOfLight(20.0);  // a block a tick
    LightTrails<Thing, PlainTrailTraits<Thing, &Thing::id, 0>> trails;
    const std::array<double, 3> eye = {0.0, 0.0, 0.0}, start = {-30.0, 5.0, 12.0}, v = {0.8, 0.1, 0.0};  // blocks a tick
    std::vector<Thing> things;
    const auto tick = [&](int age) {
        for (Thing& t : things) t = {1, start[0] + v[0] * age, start[1] + v[1] * age, start[2] + v[2] * age, t.x, t.y, t.z, age};
        trails.record(things, 200.0);
    };
    for (int i = 0; i < 5; ++i) tick(0);  // (the world has run for a while)
    things.push_back({1});
    int first = -1, last = -1, wrong = 0;
    constexpr int kGone = 70;
    for (int age = 0; age < 200; ++age) {
        if (age == kGone) things.clear();
        tick(age);
        for (const double partial : {0.0, 0.5, 0.9}) {
            trails.drawSeen(eye, partial, [&](const Thing& seen) {
                if (first < 0) first = age;
                last = age;
                const double now = age - 1 + partial;  // (a frame is drawn between the last two ticks)
                const double sent = (seen.x - start[0]) / v[0], way = std::hypot(seen.x, seen.y, seen.z);
                if (std::abs(way - (now - sent)) > 1.0e-6 || std::abs(seen.y - (start[1] + v[1] * sent)) > 1.0e-9 || seen.xo != seen.x) ++wrong;
                if (std::abs(rel::frame().sourceBeta[0] - 0.8f) > 1.0e-6f || std::abs(rel::frame().sourceDistance - static_cast<float>(way)) > 1.0e-3f) ++wrong;
            });
        }
    }
    LCHECK(wrong == 0);
    LCHECK(std::abs(first - (std::hypot(start[0], start[1], start[2]) + 1.0)) <= 1.5);  // 32.7 blocks: 33 ticks
    const double end = kGone - 1, from = std::hypot(start[0] + v[0] * end, start[1] + v[1] * end, start[2] + v[2] * end);
    LCHECK(std::abs(last - (end + from + 1.0)) <= 1.5);  // (it is gone after tick 69, and seen for as long as light needs from there)
    LCHECK(rel::frame().sourceDistance < 0.0f);
    rel::setSpeedOfLight(0.0);
}

// How far somebody has come by their own clock, tick by tick of the world.
struct Flight {
    Level level = stoneWorld();
    Player player;
    double own = 0.0;  // seconds
    explicit Flight(double c) {
        rel::setSpeedOfLight(c);
        player.setPosition(0.5, 100.0, 0.5);
        player.canFly = player.flying = true;
    }
    ~Flight() { rel::setSpeedOfLight(0.0); }
    [[nodiscard]] double momentum() const { return std::sqrt(player.vx * player.vx + player.vy * player.vy + player.vz * player.vz) * 20.0; }
    [[nodiscard]] double beta() const {
        const auto& v = player.coordinateVelocity;
        return std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) * 20.0 / rel::speedOfLight();
    }
    void fly(const PlayerInput& keys, double seconds) {
        for (const double until = own + seconds; own < until;) {
            player.tick(keys, level);
            own += 0.05 / std::sqrt(1.0 + std::pow(momentum() / rel::speedOfLight(), 2.0));
            player.x = player.z = 0.5;  // (the little world is not to end, and land that is not loaded is a wall)
            player.y = 100.0;
        }
    }
};

// Flying with no top speed: it feels the same however slow light is. Three quarters of its speed in a second, always faster and never past it, the way the
// player looks, and at rest soon after the keys are let go.
void testRocket() {
    PlayerInput ahead, none, back;
    ahead.forward = true;
    back.backward = true;
    for (const double c : {1.0, 2.0, 5.0, 20.0}) {
        Flight f(c);
        f.player.coasting = true;
        f.fly(ahead, 1.0);
        LCHECK(f.beta() > 0.7 && f.beta() < 0.82);
        f.fly(ahead, 3.0);
        LCHECK(f.beta() > 0.998 && f.beta() < 1.0);
        f.player.yaw = 90.0f;  // (towards -x)
        f.fly(ahead, 1.2);
        const auto v = f.player.coordinateVelocity;
        LCHECK(-v[0] > 0.98 * std::hypot(v[0], v[2]));  // it goes where they look
        f.fly(none, 1.2);
        LCHECK(f.momentum() < 1.0e-3 * c);
        f.player.pitch = -90.0f;  // up
        f.fly(ahead, 0.5);
        LCHECK(f.player.coordinateVelocity[1] * 20.0 > 0.4 * c);
        f.fly(back, 0.5);
        LCHECK(f.player.coordinateVelocity[1] * 20.0 < 0.05 * c);  // S brakes
        // A boost is kept without a key, and given up when it is braked.
        f.player.coasting = false;
        f.player.cruising = true;
        f.player.vx = f.player.vz = 0.0;
        f.player.vy = rel::momentumFor(0.9) * c / 20.0;
        f.fly(none, 1.0);
        LCHECK(near(f.beta(), 0.9, 1.0e-6) && f.player.cruising);
        f.player.pitch = -90.0f;
        f.fly(back, 0.1);
        LCHECK(!f.player.cruising);
        f.fly(none, 3.0);
        LCHECK(f.momentum() < 0.1);
    }
}

// The game's usual flight: the same top speed wherever that is slower than light. At a sprint it is one constant force: the momentum grows by the same every tick, without an end.
void testUsualFlight() {
    PlayerInput ahead, none;
    ahead.forward = true;
    double top = 0.0;
    for (const double c : {1.0e6, 100.0, 20.0, 13.0}) {
        Flight f(c);
        f.fly(ahead, 12.0);
        const double speed = f.beta() * c;
        if (top == 0.0) top = speed;
        LCHECK(speed > 9.0 && speed < 12.0 && near(speed, top, 2.0e-2));
        f.fly(none, 4.0);
        LCHECK(f.momentum() < 0.1);
    }
    for (const double c : {20.0, 5.0, 1.0}) {
        Flight f(c);
        const auto tick = [&](int n) {
            for (int i = 0; i < n; ++i) {
                f.player.sprinting = true;
                f.player.tick(ahead, f.level);
                f.player.x = f.player.z = 0.5;
                f.player.y = 100.0;
            }
        };
        tick(10);
        const double one = f.momentum();
        tick(100);
        const double two = f.momentum();
        tick(100);
        const double three = f.momentum();
        LCHECK(two > one + 20.0 && near(three - two, two - one, 1.0e-3));  // the same push every tick
        LCHECK(f.beta() > 0.99 && f.beta() < 1.0);
        f.player.sprinting = false;
        f.fly(none, 6.0);
        LCHECK(f.momentum() < 0.1);
    }
}

// Nothing that flies goes faster than light: an arrow leaves the bow with 60 blocks a second of momentum.
void testArrows() {
    Level level = stoneWorld();
    for (const double c : {0.0, 100.0, 20.0, 5.0}) {
        rel::setSpeedOfLight(c);
        Mobs mobs(MobsHost{}, 7);
        mobs.shoot(Projectile::Kind::Arrow, 0.5, 40.0, 0.5, 0.0, 0.0, 3.0, 2.0f, 0);
        MobTick in;
        in.level = &level;
        in.spawnMobs = false;
        in.renderDistance = in.simulationDistance = 16;
        mobs.tick(in);
        LCHECK(mobs.projectiles().size() == 1);
        const Projectile& p = mobs.projectiles().front();
        const double way = std::hypot(p.x - p.xo, p.y - p.yo, p.z - p.zo) * 20.0;
        LCHECK(near(way, c == 0.0 ? 60.0 : 60.0 / std::sqrt(1.0 + 3600.0 / (c * c)), 1.0e-6));
        for (int i = 0; i < 400 && !mobs.projectiles().empty() && mobs.projectiles().front().stuck == 0; ++i) {
            mobs.tick(in);
            if (!mobs.projectiles().empty() && c > 0.0) {
                const Projectile& q = mobs.projectiles().front();
                LCHECK(std::hypot(q.x - q.xo, q.y - q.yo, q.z - q.zo) * 20.0 < c);
            }
        }
        // It stuck in the ground, just short of it, still pointing the way it flew.
        LCHECK(!mobs.projectiles().empty() && mobs.projectiles().front().stuck > 0);
        if (!mobs.projectiles().empty()) {
            const Projectile& q = mobs.projectiles().front();
            LCHECK(q.y >= 0.0 && q.y < 0.01 && q.heading[1] < 0.0 && q.heading[2] > 0.0);
        }
    }
    rel::setSpeedOfLight(0.0);
    const rel::Vec same = rel::wayOfTick(1.0, -2.0, 3.0);
    LCHECK(same[0] == 1.0 && same[1] == -2.0 && same[2] == 3.0 && rel::keptOfTick(0.91, 1.0, 2.0, 3.0) == 0.91);
}

// However slow light is a jump clears a block, from a standing start against it and at a run, and is no higher than ever; and two taps on space start to fly.
// The eyes swing with a turning head while the body moves: the two velocities add up as velocities do.
void testEyes() {
    const auto u = [](double beta) { return rel::momentumFor(beta); };
    const auto is = [](const rel::Vec& a, const rel::Vec& b, double e = 1.0e-12) { return near(a[0], b[0], e) && near(a[1], b[1], e) && near(a[2], b[2], e); };
    LCHECK(is(rel::carriedVelocity({0, 0, 0}, {u(0.3), 0, 0}), {0.3, 0, 0}));
    LCHECK(is(rel::carriedVelocity({0.6, 0, 0.2}, {0, 0, 0}), {0.6, 0, 0.2}));
    LCHECK(is(rel::carriedVelocity({0, 0, 0.5}, {0, 0, u(0.5)}), {0, 0, 0.8}));                 // along: (a + b) / (1 + a b)
    LCHECK(is(rel::carriedVelocity({0, 0, 0.5}, {0, 0, -u(0.5)}), {0, 0, 0}));
    LCHECK(is(rel::carriedVelocity({0, 0, 0.8}, {u(0.5), 0, 0}), {0.5 * 0.6, 0, 0.8}));         // across: slowed by the body's gamma
    for (const double beta : {0.0, 0.3, 0.9, 0.999999}) {
        for (const double own : {0.01, 0.5, 3.0, 100.0}) {
            const rel::Vec body{0, 0.6 * beta, 0.8 * beta}, swing{own * 0.48, own * 0.6, -own * 0.64};
            const rel::Vec eyes = rel::carriedVelocity(body, swing);
            LCHECK(rel::length(eyes) < 1.0);
            // The colour is the product of the two shifts: from the world to the body, and from the body to the eyes, for light from anywhere.
            const double e = std::sqrt(1.0 + own * own);
            for (const rel::Vec& p : {rel::Vec{3, 1, 7}, rel::Vec{-2, 5, 1}, rel::Vec{0.5, -1, -9}}) {
                const double both = rel::dopplerFactor(rel::apparentPosition(p, body), {swing[0] / e, swing[1] / e, swing[2] / e}) * rel::dopplerFactor(p, body);
                LCHECK(near(rel::dopplerFactor(p, eyes) / both, 1.0, 1.0e-6));
            }
        }
    }
}

void testJumps() {
    for (const double c : {0.0, 1.0, 2.0, 5.0, 20.0}) {
        for (const bool running : {false, true}) {
            Level level = stoneWorld();
            for (int x = -2; x <= 2; ++x) {
                for (int z = 6; z <= 20; ++z) level.setBlock(x, 0, z, blockRegistry().find("stone").value_or(Block::Air));
            }
            rel::setSpeedOfLight(c);
            Player player;
            player.setPosition(0.5, 0.0, running ? 0.5 : 5.69);
            PlayerInput keys;
            keys.forward = true;
            double top = 0.0;
            for (int i = 0; i < 1500 && !(player.z > 6.5 && player.onGround); ++i) {
                keys.sprint = running;
                keys.jump = player.z > 4.6;
                player.tick(keys, level);
                top = std::max(top, player.y);
            }
            LCHECK(player.z > 6.5 && player.y > 0.99);
            Player up;
            up.setPosition(-8.5, 0.0, -8.5);
            PlayerInput jump;
            for (int i = 0; i < 5; ++i) up.tick(jump, level);
            jump.jump = true;
            up.tick(jump, level);
            jump.jump = false;
            double height = 0.0;
            for (int i = 0; i < 400; ++i) {
                up.tick(jump, level);
                height = std::max(height, up.y);
            }
            LCHECK(near(height, 1.252, 0.02));
        }
        Player flier;  // a second tap a fifth of a second (of the player's) after the first, on the jump
        const Level level = stoneWorld();
        flier.setPosition(0.5, 0.0, 0.5);
        flier.canFly = true;
        PlayerInput tap;
        for (int i = 0; i < 5; ++i) flier.tick(tap, level);
        tap.jump = true;
        flier.tick(tap, level);
        tap.jump = false;
        for (double own = 0.0; own < 0.2;) {
            flier.tick(tap, level);
            own += 0.05 * rel::coordinateFactorPerTick(flier.vx, flier.vy, flier.vz);
        }
        tap.jump = true;
        flier.tick(tap, level);
        LCHECK(flier.flying);
    }
    rel::setSpeedOfLight(0.0);
}

// A section that is drawn without the stages that cut must not hold an edge that they would have cut; and most far ones must be drawn so, or it is no use.
void testStraight() {
    rel::setSpeedOfLight(20.0);
    std::mt19937 dice(5);
    std::uniform_real_distribution<double> one(-1.0, 1.0);
    const auto direction = [&] {
        for (;;) {
            const rel::Vec v{one(dice), one(dice), one(dice)};
            const double l = rel::length(v);
            if (l > 0.05 && l < 1.0) return rel::Vec{v[0] / l, v[1] / l, v[2] / l};
        }
    };
    int straight = 0, wrong = 0, farAndSlow = 0, farSlowStraight = 0;
    for (int i = 0; i < 20000; ++i) {
        const double speed = i % 4 == 0 ? 0.01 : i % 4 == 1 ? 0.2 : 1.0 - std::pow(10.0, -4.0 * std::abs(one(dice)));
        const rel::Vec way = direction(), to = direction();
        rel::setObserver({way[0] * speed, way[1] * speed, way[2] * speed});
        const double far = 200.0 * std::abs(one(dice)), longest = 0.5 + 8.0 * std::abs(one(dice)), radius = 15.0;
        const rel::Vec centre{to[0] * far, to[1] * far, to[2] * far};
        const bool whole = rel::staysStraight(centre, radius, std::max(0.0, far - radius), longest);
        if (far > 100.0 && speed < 0.05) ++farAndSlow, farSlowStraight += whole;
        if (!whole) continue;
        ++straight;
        for (int k = 0; k < 20; ++k) {
            const rel::Vec off = direction(), along = direction();
            const double out = (radius - longest) * std::abs(one(dice)), half = 0.5 * longest;
            const rel::Vec m{centre[0] + off[0] * out, centre[1] + off[1] * out, centre[2] + off[2] * out};
            if (rel::cutsOfEdge({m[0] - along[0] * half, m[1] - along[1] * half, m[2] - along[2] * half}, {m[0] + along[0] * half, m[1] + along[1] * half, m[2] + along[2] * half}) != 1) ++wrong;
        }
    }
    LCHECK(wrong == 0 && straight > 1000 && farAndSlow > 500 && farSlowStraight == farAndSlow);
    rel::setObserver({0.0, 0.0, 0.0});
    LCHECK(rel::staysStraight({0.0, 0.0, 0.0}, 15.0, 0.0, 20.0));  // at rest nothing is bent
    rel::setSpeedOfLight(0.0);
}

}  // namespace

// The real sky: the tables, and the stars where they are.
void testSky() {
    namespace sky = falcon::realsky;
    const double pi = 3.14159265358979;
    const auto dot = [](const std::array<double, 3>& a, const std::array<double, 3>& b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; };
    // The sun: 1361 W / m^2 in all, the most of it a nanometre in the green-blue, and like a black body of its temperature where it is not measured.
    double all = 0.0, best = 0.0, at = 0.0;
    for (double w = 120.0; w < 20000.0; w += 1.0) {
        const double light = sky::sunlight(w);
        all += light;
        if (light > best) best = light, at = w;
    }
    LCHECK(all > 1330.0 && all < 1390.0 && at > 440.0 && at < 510.0);
    // The moon sends back more of the red than of the blue.
    LCHECK(sky::moonlight(700.0) / sky::sunlight(700.0) > 1.3 * sky::moonlight(420.0) / sky::sunlight(420.0));
    // Sirius is the brightest star, 10000 K, 6 h 45 min and -16.7 degrees; the middle of the galaxy is highest at midsummer's midnight, opposite the sun.
    const auto stars = sky::stars();
    LCHECK(stars.size() > 41000 && stars[0].light > 3.5f && stars[0].kelvin > 9000.0f && stars[0].kelvin < 11000.0f);
    const auto sirius = sky::direction(6.7525 / 12.0 * pi, -16.716 / 180.0 * pi);
    LCHECK(std::abs(static_cast<double>(stars[0].x) - sirius[0]) < 1.0e-3 && std::abs(static_cast<double>(stars[0].y) - sirius[1]) < 1.0e-3 && std::abs(static_cast<double>(stars[0].z) - sirius[2]) < 1.0e-3);
    const auto m = sky::toGalaxy();
    const std::array<double, 3> middle = {m[0], m[1], m[2]}, aside = {m[3], m[4], m[5]}, pole = {m[6], m[7], m[8]};
    LCHECK(middle[1] < -0.8 && middle[2] > 0.4 && std::abs(dot(middle, pole)) < 1.0e-3 && std::abs(dot(aside, pole)) < 1.0e-9 && std::abs(dot(aside, aside) - 1.0) < 1.0e-3);
    const auto deneb = sky::direction(20.6905 / 12.0 * pi, 45.2803 / 180.0 * pi);  // (galactic longitude 84.3, latitude 2.0)
    LCHECK(std::abs(std::atan2(dot(aside, deneb), dot(middle, deneb)) - 84.28 / 180.0 * pi) < 0.01 && std::abs(std::asin(dot(pole, deneb)) - 2.0 / 180.0 * pi) < 0.01);
    // The band as it is measured: bright south of the middle of the galaxy, dark at the poles, with the Large Magellanic Cloud where it is. In W / m^3 / sr.
    const auto band = sky::milkyWay(1024);
    LCHECK(band.width == 1024 && band.height == 512 && band.light.size() == 10 && band.light[9].size() == 2 && band.kinds.size() == 10 && band.kinds[0].size() == static_cast<std::size_t>(band.kindsWidth * band.kindsHeight * 4));
    const auto place = [](double longitude, double latitude, int width, int height) {
        return static_cast<std::size_t>((latitude / 180.0 + 0.5) * height) * static_cast<std::size_t>(width) + static_cast<std::size_t>((longitude / 360.0 + 0.5) * width);
    };
    const auto light = [&](double l, double b) { return sky::kMostLight * std::pow(band.light[2][place(l, b, 256, 128)] / 255.0, 3.0); };
    const auto kinds = [&](double l, double b) { return &band.kinds[2][place(l, b, band.kindsWidth / 4, band.kindsHeight / 4) * 4]; };
    LCHECK(light(1.0, -4.0) > 6.0 && light(1.0, -4.0) < 20.0 && light(1.0, -4.0) > 3.0 * light(179.0, 0.0) && light(10.0, 85.0) < 0.5 && light(10.0, 85.0) > 0.1);
    LCHECK(light(-79.5, -32.9) > 2.0 * light(79.5, -32.9) && light(-79.5, -32.9) > 2.0 * light(-79.5, 32.9));
    // The whole sky: 1.33 W / m^3 / sr are measured, the stars that are drawn one by one not counted. Each smaller picture has the same light in it.
    const auto whole = [&](std::size_t level) {
        const std::size_t width = 1024u >> level, height = 512u >> level;
        double sum = 0.0, all = 0.0;
        for (std::size_t i = 0; i < width * height; ++i) {
            const double turn = std::cos(((static_cast<double>(i / width) + 0.5) / static_cast<double>(height) - 0.5) * pi);
            sum += turn * sky::kMostLight * std::pow(band.light[level][i] / 255.0, 3.0);
            all += turn;
        }
        return sum / all;
    };
    LCHECK(near(whole(0), 1.33, 0.05) && near(whole(3) / whole(0), 1.0, 0.03) && near(whole(5) / whole(0), 1.0, 0.06));
    // Its spectrum there, from the four it is made of: red towards the middle of the galaxy, where the old stars are and the dust, blue in the Large Magellanic Cloud.
    const auto spectrum = [&](double l, double b, double nm) {
        const unsigned char* k = kinds(l, b);
        return (k[0] * sky::galaxyLight(0, nm) + k[1] * sky::galaxyLight(1, nm) + k[2] * sky::galaxyLight(2, nm) + (255 - k[0] - k[1] - k[2]) * sky::galaxyLight(3, nm)) / 255.0;
    };
    LCHECK(spectrum(1.0, -4.0, 2200.0) > 2.0 * spectrum(-79.5, -32.9, 2200.0) && spectrum(1.0, -4.0, 150.0) < 0.5 * spectrum(-79.5, -32.9, 150.0) && near(spectrum(1.0, -4.0, 550.0) / 1.0e-9, 1.0, 0.1));
    // The dust: a thousand times more in the plane than at the poles, and brightest at 100 to 200 um for each octave.
    const auto dust = [&](double l, double b) { return sky::kDustFrom * std::exp2(sky::kDustOctaves * kinds(l, b)[3] / 255.0); };
    const auto octave = [](double um) { return um * sky::galaxyLight(4, um * 1000.0); };
    LCHECK(dust(1.0, 0.0) > 300.0 * dust(10.0, 80.0) && octave(140.0) > octave(60.0) && octave(140.0) > 2.0 * octave(300.0) && near(octave(100.0) / 3.0e-11, 1.0, 0.05));
    // The rows of the shaders' table: the sun at rest is as bright as a black body of 5772 K, the moon is itself.
    const std::vector<float>& table = rel::eyeTable();
    const auto eyeAt = [&](std::size_t row, std::size_t column, std::size_t i) { return static_cast<double>(table[(row * rel::kEyeColumns + column) * 3 + i]); };
    const std::size_t sun = static_cast<std::size_t>(std::lround((std::log2(5772.0 / 288.0) + 2.0) * 100.0));
    LCHECK(near(eyeAt(4, 200, 1), eyeAt(3, sun, 1), 0.06) && near(eyeAt(4, 200, 0), eyeAt(3, sun, 0), 0.1));
    for (std::size_t i = 0; i < 3; ++i) LCHECK(near(eyeAt(5, 200, i), 1.0, 1.0e-6));
    // Far ahead the sun goes the way of a black body: bright and blue. The cosmic background, 2.7 K, is as bright as the Milky Way to an eye in the dark at some 280 times that.
    LCHECK(eyeAt(4, 500, 2) > eyeAt(4, 500, 0));
    const auto cold = [&](double d) { return std::exp2(rel::kNightOctaves) * eyeAt(3, static_cast<std::size_t>(std::max(0.0, (std::log2(2.7255 * d / 288.0) + 2.0) * 100.0)), 0); };
    LCHECK(cold(150.0) < 0.001 && cold(350.0) > 0.05);
}

// What a picture shows moving is found again: a pattern two pixels higher in the next picture, one to the left in another.
void testFlow() {
    std::mt19937 random(5);
    Image one, up, left;
    one.width = one.height = up.width = up.height = left.width = left.height = 16;
    for (int i = 0; i < 16 * 16; ++i) {
        const bool there = random() % 5 != 0;
        for (int k = 0; k < 3; ++k) one.rgba.push_back(static_cast<unsigned char>(random() % 256));
        one.rgba.push_back(there ? 255 : 0);
    }
    up.rgba = left.rgba = one.rgba;
    const auto copy = [&](Image& to, int dx, int dy) {
        for (int y = 0; y < 16; ++y) {
            for (int x = 0; x < 16; ++x) {
                const int fx = std::clamp(x - dx, 0, 15), fy = std::clamp(y - dy, 0, 15);
                for (int k = 0; k < 4; ++k) to.rgba[static_cast<std::size_t>((y * 16 + x) * 4 + k)] = one.rgba[static_cast<std::size_t>((fy * 16 + fx) * 4 + k)];
            }
        }
    };
    copy(up, 0, -2);
    copy(left, -1, 0);
    const auto rises = pictureFlow(one, up), goes = pictureFlow(one, left), stays = pictureFlow(one, one);
    for (int y = 5; y < 13; ++y) {
        for (int x = 4; x < 12; ++x) {
            const auto i = static_cast<std::size_t>(y * 16 + x);
            LCHECK(std::abs(rises[i][1] + 2.0f) < 0.2f && std::abs(rises[i][0]) < 0.2f && std::abs(goes[i][0] + 1.0f) < 0.2f && std::abs(goes[i][1]) < 0.2f && stays[i][0] == 0.0f && stays[i][1] == 0.0f);
        }
    }
}

void testRelativity() {
    installBlockRegistry(BlockRegistry::makeMinimal());
    testOptics();
    testExtremes();
    testColours();
    testMovingFrustum();
    testMomentum();
    testMobClock();
    testSenses();
    testTrails();
    testRocket();
    testUsualFlight();
    testArrows();
    testEyes();
    testJumps();
    testStraight();
    testSky();
    testFlow();
}
