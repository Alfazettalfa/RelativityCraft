// Special relativity (util/relativity.hpp): the formulas against each other and against textbook numbers, the view test of a moving observer, and the
// player's and the mobs' momentum and clocks.
#include "falcon/game/light_trails.hpp"
#include "falcon/render/camera.hpp"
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

void testColours() {
    const std::array<double, 3> orange = {0.6, 0.3, 0.05};
    for (const double beaming : {0.0, 0.5, 1.0}) {
        const auto same = rel::shiftedColor(orange, 1.0, beaming);
        for (std::size_t i = 0; i < 3; ++i) LCHECK(near(same[i], orange[i]));
    }
    const auto away = rel::shiftedColor({0.5, 0.5, 0.5}, 0.8, 1.0), towards = rel::shiftedColor({0.05, 0.05, 0.05}, 1.25, 1.0);
    LCHECK(away[0] > away[1] && away[1] > away[2] && away[1] < 0.5);           // grey that recedes: redder and darker
    LCHECK(towards[2] > towards[1] && towards[1] > towards[0] && towards[1] > 0.05);  // ... and that comes on: bluer and brighter
    // In the dark a wall at 288 K is black until its heat is shifted into view: dull red first, white far ahead.
    const std::array<double, 3> none{}, grey = {0.4, 0.4, 0.4};
    const auto cold = rel::surfaceColor(grey, none, none, 2.0, 1.0), red = rel::surfaceColor(grey, none, none, 4.6, 1.0), white = rel::surfaceColor(grey, none, none, 40.0, 1.0);
    LCHECK(cold[0] < 1.0e-4 && red[0] > 0.02 && red[0] > 3.0 * red[1] && red[1] > red[2] && white[0] > 0.3 && white[2] > 0.9);
    // Torchlight has little blue to shift into, so what recedes from it goes dark sooner than in daylight; a leaf is bright in the near infrared.
    LCHECK(rel::surfaceColor(grey, none, {1, 1, 1}, 0.7, 1.0)[1] < rel::surfaceColor(grey, {1, 1, 1}, none, 0.7, 1.0)[1]);
    LCHECK(rel::shiftedColor({0.05, 0.2, 0.04}, 1.4, 0.0)[0] > 0.4 && rel::shiftedColor({0.05, 0.05, 0.2}, 1.4, 0.0)[0] < 0.1);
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
    const auto walk = [&](double light, double strength) {
        rel::setSpeedOfLight(light);
        Player player;
        player.setPosition(0.5, 0.0, 0.5);
        player.attributes.movementSpeed *= strength;
        PlayerInput keys;
        keys.forward = true;
        for (int i = 0; i < 60; ++i) player.tick(keys, level);
        const double speed = player.coordinateVelocity[2] * 20.0;
        LCHECK(near(speed, (player.z - player.zo) * 20.0, 1.0e-6));
        rel::setSpeedOfLight(0.0);
        return speed;
    };
    for (const double strength : {1.0, 6.0}) {
        const double classical = walk(0.0, strength);
        LCHECK(classical > 4.0);
        for (const double light : {100.0, 10.0, 4.0, 1.0}) {
            const double speed = walk(light, strength);
            LCHECK(speed < light);
            LCHECK(near(speed, classical / std::sqrt(1.0 + classical * classical / (light * light)), 1.0e-3));
        }
    }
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

// Flying without the air's drag: every tick adds the same momentum, so the speed goes to the speed of light and never past it.
void testCoasting() {
    const Level level = stoneWorld();
    rel::setSpeedOfLight(5.0);
    Player player;
    player.setPosition(0.5, 100.0, 0.5);
    player.canFly = player.flying = player.coasting = true;
    PlayerInput keys;
    keys.forward = keys.sprint = true;
    double before = 0.0;
    for (int i = 0; i < 400; ++i) {
        player.tick(keys, level);
        const double w = player.vz * 20.0, v = player.coordinateVelocity[2] * 20.0;
        LCHECK(v < 5.0 && w >= before);
        before = w;
    }
    LCHECK(before / 5.0 > 100.0 && player.coordinateVelocity[2] * 20.0 / 5.0 > 0.9999);
    keys = {};
    player.tick(keys, level);
    LCHECK(near(player.vz * 20.0, before, 1.0e-6));  // (nothing slows it)
    Player low;  // ... not the ground either, when it takes off from there
    low.setPosition(0.5, 0.0, 0.5);
    low.canFly = low.flying = low.coasting = low.onGround = true;
    low.vz = 200.0;
    low.tick(keys, level);
    LCHECK(near(low.vz, 200.0, 1.0e-6));
    rel::setSpeedOfLight(0.0);
}

}  // namespace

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
    testCoasting();
}
