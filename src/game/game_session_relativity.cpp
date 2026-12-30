#include "falcon/game/game_session.hpp"

#include "falcon/util/log.hpp"
#include "falcon/util/relativity.hpp"
#include "game_session_internal.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <sstream>
#include <thread>

// GameSession: special relativity (util/relativity.hpp). The world's ticks count world-frame time. The player lives in proper time: a second at the
// keyboard is a second for the player, in which the world goes on for gamma seconds; what belongs to the player's body (hunger, breath, the bow that is
// drawn) ticks by the player's clock. Every mob has a clock of its own (Mob::properTicks) and is seen where it was when its light left.

namespace falcon {
namespace {

constexpr double kTicksPerSecond = 20.0;
constexpr double kFastTravel = 100.0;  // blocks in a second of the player's

double wrapDegrees(double d) {
    d = std::fmod(d, 360.0);
    if (d >= 180.0) d -= 360.0;
    if (d < -180.0) d += 360.0;
    return d;
}

}  // namespace

// The player's velocity over the ground, in blocks a second of world time.
std::array<double, 3> GameSession::observerVelocity() const {
    if (pathVelocity_) return *pathVelocity_;
    if (pinnedPose_) return {0.0, 0.0, 0.0};
    const double t = std::clamp(partialTick_, 0.0, 1.0);  // (eased over the tick, or the picture would jump with every push)
    std::array<double, 3> v{};
    for (std::size_t i = 0; i < 3; ++i) v[i] = velocityO_[i] + (velocity_[i] - velocityO_[i]) * t;
    return v;
}

double GameSession::relativisticRate() const {
    if (!relativity::enabled() || remote_) return 1.0;  // (a server's clock is the server's)
    return relativity::gammaOfVelocity(observerVelocity(), relativity::speedOfLight());
}

// How much of the player's time this frame may go by. Near the speed of light a second of it is gamma seconds of the world, in which the player crosses
// gamma v blocks: at 99.9999 % of a light of 20 blocks a second that is 14,000 ticks and 900 rows of chunks. What the PC cannot tick or load in time is not
// left out: everything, both clocks and the motion, goes slower than life, so that what is seen is right at every speed.
double GameSession::affordable(double playerSeconds) {
    pace_ = 1.0;
    if (!relativity::enabled() || remote_ || playerSeconds <= 0.0 || exact_) return playerSeconds;
    const double wanted = playerSeconds * relativisticRate();
    constexpr double kTickBudget = 14.0;  // milliseconds a frame
    double most = std::max(static_cast<double>(kMaxTicksPerFrame), kTickBudget / std::max(tickMillis_, 1.0e-3)) / kTicksPerSecond;
    const double speed = relativity::length(observerVelocity());
    if (speed * relativisticRate() > kFastTravel) {  // (slower than this the world may come in late, as it does in the game)
        const int radius = renderDistance();
        const double margin = std::max(0.0, renderer_.readyRadius() - 0.5 * radius) * 16.0;  // blocks that may be flown before half the view is missing
        most = std::min(most, margin * std::min(1.0, 12.0 * playerSeconds) / speed);
    }
    if (wanted > most) pace_ = most / wanted;
    shownPace_ += (pace_ - shownPace_) * std::min(1.0, 4.0 * playerSeconds);
    return playerSeconds * pace_;
}

// A recording is not made in real time, so it goes at full speed and waits for the world instead (--record).
void GameSession::waitForWorld() {
    if (!exact_ || !ready_ || !relativity::enabled()) return;
    const auto started = std::chrono::steady_clock::now();
    while (!renderer_.settled() && std::chrono::steady_clock::now() - started < std::chrono::seconds(30)) {
        renderer_.update(player_.x, player_.z, renderDistance(), 20.0);
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
}

double GameSession::worldSecondsFor(double playerSeconds) {
    if (!relativity::enabled() || remote_) {
        worldSeconds_ += playerSeconds;
        return playerSeconds;
    }
    const double world = playerSeconds * relativisticRate();
    playerSeconds_ += playerSeconds;
    worldSeconds_ += world;
    return world;
}

// One world tick has gone by: whether the player's own clock has completed a tick too.
bool GameSession::advancePlayerClock() {
    if (!relativity::enabled() || remote_) return true;
    const std::array<double, 3> v = pathVelocity_ ? *pathVelocity_ : velocity_;
    playerClock_ += 1.0 / relativity::gammaOfVelocity(v, relativity::speedOfLight());
    if (playerClock_ < 1.0 - 1.0e-9) return false;
    playerClock_ -= 1.0;
    return true;
}

void GameSession::noteVelocity() {
    velocityO_ = velocity_;
    velocity_ = {0.0, 0.0, 0.0};
    if (pinnedPose_) return;
    const bool carried = ridingLocalBoat() || ridingLocalMinecart() || ridingMobId_ >= 0 || riding();
    velocity_ = carried ? std::array<double, 3>{player_.x - player_.xo, player_.y - player_.yo, player_.z - player_.zo} : player_.coordinateVelocity;
    for (double& v : velocity_) v *= kTicksPerSecond;
}

// The eyes do not lie on the axis the head turns on but in front of it, so they move when it turns. (Seen from behind or in front there is no head to turn.)
// The body is as short along its motion as anything that moves.
std::array<double, 3> GameSession::eyesFromNeck() const {
    if (!relativity::enabled() || perspective_ != 0 || pinnedPose_) return {0.0, 0.0, 0.0};
    const auto look = Look{viewYaw(), player_.pitch}.forward();
    const std::array<double, 3> v = observerVelocity();
    const double speed2 = relativity::dot(v, v), l = services_.options.relativityEyes;
    const relativity::Vec d{look[0], look[1], look[2]};
    const double shorter = speed2 > 1.0e-12 ? relativity::dot(d, v) / speed2 * (1.0 / relativity::gammaOfVelocity(v, relativity::speedOfLight()) - 1.0) : 0.0;
    return {l * (d[0] + v[0] * shorter), l * (d[1] + v[1] * shorter), l * (d[2] + v[2] * shorter)};
}

// What is seen depends on nothing but where things are from the eyes and how fast the two pass each other: this is the velocity of the eyes, the body's and
// what the turning head adds to it.
void GameSession::beginRelativisticFrame(const Camera& cam) {
    if (!relativity::enabled()) return;
    std::array<double, 3> beta = observerVelocity();
    for (double& v : beta) v /= relativity::speedOfLight();
    constexpr double kRadians = 3.14159265358979323846 / 180.0;
    const double now = exact_ ? playerSeconds_ : std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    const double passed = now - headAt_;
    const std::array<double, 2> turned = {wrapDegrees(static_cast<double>(cam.look.yaw) - static_cast<double>(headYaw_)) * kRadians, static_cast<double>(cam.look.pitch - headPitch_) * kRadians};
    headYaw_ = cam.look.yaw;
    headPitch_ = cam.look.pitch;
    if (headAt_ < 0.0 || passed > 0.5 || perspective_ != 0) {
        headTurn_ = {};
    } else if (passed > 0.0) {
        // (A mouse tells its way in steps that do not fall together with the frames; a head has a mass and turns smoothly.)
        const double ease = 1.0 - std::exp(-passed / 0.04);
        for (std::size_t i = 0; i < 2; ++i) headTurn_[i] += (turned[i] / passed - headTurn_[i]) * ease;
    }
    headAt_ = now;
    const double l = services_.options.relativityEyes / relativity::speedOfLight();
    if (l > 0.0 && (std::abs(headTurn_[0]) > 1.0e-6 || std::abs(headTurn_[1]) > 1.0e-6)) {
        const double yaw = static_cast<double>(cam.look.yaw) * kRadians, pitch = static_cast<double>(cam.look.pitch) * kRadians;
        const double sy = std::sin(yaw), cy = std::cos(yaw), sp = std::sin(pitch), cp = std::cos(pitch), a = l * headTurn_[0], b = l * headTurn_[1];
        // (As a momentum, like every push in the game: however hard the neck pulls, the eyes stay slower than light.)
        beta = relativity::carriedVelocity(beta, {-a * cy * cp + b * sy * sp, -b * cp, -a * sy * cp - b * cy * sp});
    }
    relativity::clearSource();
    relativity::setObserver(beta);
}

// After every world tick: where everything that moves is now, kept for as long as light needs to cross the world that is drawn.
void GameSession::recordTrails() {
    if (!relativity::enabled()) return;
    const double reach = static_cast<double>(renderDistance()) * 16.0 + 64.0;
    if (mobSim_) {
        mobSim_->recordTrails({player_.x, player_.y, player_.z}, player_.eyeY(), player_.yaw, player_.pitch, reach);
        trails_.shots.record(mobSim_->projectiles(), reach);
    }
    const auto named = [this](auto& things) -> auto& {
        for (auto& thing : things) {
            if (thing.seenId == 0) thing.seenId = nextSeenId_++;
        }
        return things;
    };
    trails_.items.record(itemEntities_.items(), 80.0);  // (drawn up to 64 blocks off)
    trails_.orbs.record(xpOrbs_.orbs(), 64.0);
    if (physics_) {
        trails_.falling.record(physics_->fallingBlocks(), 112.0);
        trails_.tnt.record(physics_->primedTnt(), 112.0);
    }
    trails_.potions.record(named(potions_), reach);
    trails_.tridents.record(named(tridents_), 80.0);
    trails_.rockets.record(named(rockets_), reach);
    trails_.boats.record(localBoats_, reach);
    trails_.carts.record(localMinecarts_, reach);
    std::vector<LocalFishing> cast;
    if (fishing_) {
        if (fishing_->seenId == 0) fishing_->seenId = nextSeenId_++;
        cast.push_back(*fishing_);
    }
    trails_.bobber.record(cast, 64.0);
}

// The mob as its light shows it to an eye at `eye` now (light_trails.hpp: momentSeen). False when no light of it arrives: it is too new, or gone too long.
bool GameSession::mobAsSeen(const Mob& now, const std::array<double, 3>& eye, Mob& seen, MobPast& past) {
    const auto found = mobSim_->trails().find(now.id);
    if (found == mobSim_->trails().end() || found->second.samples.empty()) return false;
    const std::deque<MobSample>& samples = found->second.samples;
    const double c = relativity::speedOfLight() / kTicksPerSecond;  // blocks a tick
    const double middle = static_cast<double>(now.height) * 0.5;
    const auto newest = static_cast<double>(samples.size() - 1);    // (sample k was taken k - newest ticks before the last tick)
    // (a frame is drawn between the last two ticks; one that is no more has its last sample some ticks back)
    const double present = newest + static_cast<double>(mobSim_->trailTick() - found->second.lastTick) - 1.0 + std::clamp(partialTick_, 0.0, 1.0);
    const auto at = [&](double t, auto field) {
        const auto k = static_cast<std::size_t>(std::clamp(std::floor(t), 0.0, std::max(0.0, newest - 1.0)));
        const std::size_t next = std::min(k + 1, samples.size() - 1);
        const double part = std::clamp(t - static_cast<double>(k), 0.0, 1.0);
        const double a = static_cast<double>(samples[k].*field), b = static_cast<double>(samples[next].*field);
        return a + (b - a) * part;
    };
    const auto distanceAt = [&](double t) { return std::hypot(at(t, &MobSample::x) - eye[0], at(t, &MobSample::y) + middle - eye[1], at(t, &MobSample::z) - eye[2]); };
    const double t = momentSeen(present, c, distanceAt);
    if (t < 0.0 && found->second.bornHere) return false;  // no light of it has arrived yet
    if (found->second.gone && t > newest) return false;    // its last light has gone by
    seen = now;
    seen.x = seen.xo = at(t, &MobSample::x);
    seen.y = seen.yo = at(t, &MobSample::y);
    seen.z = seen.zo = at(t, &MobSample::z);
    const auto k = static_cast<std::size_t>(std::clamp(std::floor(t), 0.0, std::max(0.0, newest - 1.0)));
    const MobSample& a = samples[k];
    const MobSample& b = samples[std::min(k + 1, samples.size() - 1)];
    const double part = std::clamp(t - static_cast<double>(k), 0.0, 1.0);
    seen.yaw = seen.yawo = static_cast<float>(static_cast<double>(a.yaw) + wrapDegrees(static_cast<double>(b.yaw) - static_cast<double>(a.yaw)) * part);
    seen.headYaw = a.headYaw;
    seen.headPitch = a.headPitch;
    seen.limbSpeed = seen.limbSpeedO = a.limbSpeed;
    seen.limbPos = static_cast<float>(at(t, &MobSample::limbPos)) + seen.limbSpeed * (1.0f - static_cast<float>(partialTick_));
    seen.age = a.age;
    seen.hurtTime = a.hurtTime;
    seen.health = a.health;
    seen.deathTime = a.deathTime;
    seen.burn = a.burn;
    seen.fuse = a.fuse;
    seen.fuseDir = a.fuseDir;
    seen.action = a.action;
    seen.flapTime = seen.oFlapTime = a.flapTime;
    seen.properTicks = at(t, &MobSample::properTicks);
    // How fast it was going when the light left; a mob that stood before the first sample was at rest.
    relativity::Vec beta{};
    if (t >= 0.0) {
        beta = {(b.x - a.x) / c, (b.y - a.y) / c, (b.z - a.z) / c};
    }
    relativity::setSource(beta, {seen.x - eye[0], seen.y + middle - eye[1], seen.z - eye[2]});
    // And how it was at other moments, for the light of its feet and its tail. (Before its first sample it stood there; the moment after the last one is guessed from the two before.)
    const double first = static_cast<double>(found->second.lastTick) - newest;  // the tick of the first sample
    past.present = first + present;
    past.seen = first + t;
    past.lightPerTick = c;
    past.middle = middle;
    past.poseAt = [&samples, first, newest](double tick, MobPose& pose) {
        const double when = tick - first;
        const auto i = static_cast<std::size_t>(std::clamp(std::floor(when), 0.0, std::max(0.0, newest - 1.0)));
        const MobSample &from = samples[i], &to = samples[std::min(i + 1, samples.size() - 1)];
        const double share = std::max(0.0, when - static_cast<double>(i));
        const auto between = [share](double x, double y) { return x + (y - x) * share; };
        const auto turned = [share](float x, float y) { return static_cast<float>(static_cast<double>(x) + wrapDegrees(static_cast<double>(y) - static_cast<double>(x)) * share); };
        const auto soft = [&between](float x, float y) { return static_cast<float>(between(static_cast<double>(x), static_cast<double>(y))); };
        pose.position = {between(from.x, to.x), between(from.y, to.y), between(from.z, to.z)};
        pose.bodyYaw = turned(from.yaw, to.yaw);
        pose.headYaw = turned(from.headYaw, to.headYaw);
        pose.headPitch = soft(from.headPitch, to.headPitch);
        pose.walkPosition = soft(from.limbPos, to.limbPos);
        pose.walkSpeed = std::clamp(soft(from.limbSpeed, to.limbSpeed), 0.0f, 1.0f);
        pose.ageTicks = static_cast<double>(from.age) + share;
        pose.action = soft(from.action, to.action);
        pose.flapTime = soft(from.flapTime, to.flapTime);
        if (from.fuse > 0) pose.swell = (static_cast<float>(from.fuse) + static_cast<float>(from.fuseDir > 0 ? share : -share)) / 28.0f;
        else pose.swell = 0.0f;
        pose.death = from.health > 0.0f ? 0.0f : static_cast<float>(from.deathTime) + static_cast<float>(share) + 1.0f;
    };
    if (relativityLog_ != nullptr) {
        std::fprintf(relativityLog_,
                     "{\"mob\":%d,\"type\":\"%s\",\"seen\":[%.6f,%.6f,%.6f],\"now\":[%.6f,%.6f,%.6f],\"delay\":%.6f,\"beta\":[%.7f,%.7f,%.7f],\"height\":%.4f,\"clock_seen\":%.5f,\"clock_now\":%.5f,\"age\":%d}\n",
                     now.id, now.species->id, seen.x, seen.y, seen.z, now.xo + (now.x - now.xo) * partialTick_, now.yo + (now.y - now.yo) * partialTick_,
                     now.zo + (now.z - now.zo) * partialTick_, (present - t) / kTicksPerSecond, beta[0], beta[1], beta[2], static_cast<double>(now.height), seen.properTicks / kTicksPerSecond,
                     now.properTicks / kTicksPerSecond, now.age);
    }
    return true;
}

bool GameSession::openRelativityLog(const std::filesystem::path& file) {
    relativityLog_ = std::fopen(file.string().c_str(), "wb");
    return relativityLog_ != nullptr;
}

void GameSession::logRelativisticFrame(const Camera& cam, int width, int height) {
    if (relativityLog_ == nullptr) return;
    const std::array<double, 3> v = observerVelocity();
    const relativity::Vec eyes = relativity::observer();
    std::fprintf(relativityLog_,
                 "{\"beta\":[%.17g,%.17g,%.17g],\"frame\":%lld,\"c\":%.6f,\"player_s\":%.6f,\"world_s\":%.6f,\"world_ticks\":%lld,\"player_ticks\":%.0f,\"partial\":%.6f,\"eye\":[%.6f,%.6f,%.6f],\"v\":[%.16g,%.16g,%.16g],"
                 "\"w\":[%.10g,%.10g,%.10g],\"pace\":%.4f,\"unseen\":%zu,\"yaw\":%.5f,\"pitch\":%.5f,\"fov\":%.5f,\"size\":[%d,%d],\"target\":[%d,%d,%d,%d]}\n",
                 eyes[0], eyes[1], eyes[2], relativityFrame_++, relativity::speedOfLight(), playerSeconds_, worldSeconds_, worldTicks_, playerAgeTicks_, partialTick_, cam.x, cam.y, cam.z, v[0], v[1], v[2],
                 player_.vx * kTicksPerSecond, player_.vy * kTicksPerSecond, player_.vz * kTicksPerSecond, pace_, renderer_.unseenEdits(), static_cast<double>(cam.look.yaw), static_cast<double>(cam.look.pitch),
                 static_cast<double>(cam.fov), width, height, target_ ? 1 : 0, target_ ? target_->x : 0, target_ ? target_->y : 0, target_ ? target_->z : 0);
    std::fflush(relativityLog_);
}

// --mob-probe: a mob that flies on in a straight line at a set speed, for measuring.
bool GameSession::addMobProbe(const std::string& type, const std::array<double, 3>& position, const std::optional<std::array<double, 3>>& velocity) {
    Mob* mob = mobSim_ ? mobSim_->spawn(type, position[0], position[1], position[2], true) : nullptr;
    if (mob == nullptr) return false;
    if (velocity) mob->probe = std::array<double, 3>{(*velocity)[0] / kTicksPerSecond, (*velocity)[1] / kTicksPerSecond, (*velocity)[2] / kTicksPerSecond};
    return true;
}

// ---- what the player sees of it, and what they can say ----

std::string relativity::speedText(double beta) {
    const double g = gammaOf(beta);
    char text[48];
    const int digits = g < 5.0 ? 1 : std::clamp( static_cast<int>(std::ceil(std::log10(2.0 * g * g) - 1.0e-3)) - 2, 1, 12);  // (as many nines as it takes)
    const double unit = std::pow(10.0, digits);  // (cut and not rounded: it is never 100%)
    std::snprintf(text, sizeof text, "%.*f%%", digits, std::floor(beta * 100.0 * unit + 1.0e-3) / unit);
    return text;
}

std::string GameSession::relativityLine() const {
    if (!relativity::enabled()) return {};
    const double beta = relativity::length(observerVelocity()) / relativity::speedOfLight(), g = relativity::gammaOf(beta);
    char text[200];
    int n = std::snprintf(text, sizeof text, "%s of light (%g blocks/s)   Lorentz factor %.*f", relativity::speedText(beta).c_str(), relativity::speedOfLight(), g < 10.0 ? 3 : (g < 1000.0 ? 1 : 0), g);
    if (!remote_) n += std::snprintf(text + n, sizeof text - static_cast<std::size_t>(n), "   world's time x%.2f", relativisticRate());
    if (shownPace_ < 0.9) std::snprintf(text + n, sizeof text - static_cast<std::size_t>(n), shownPace_ < 0.1 ? "   slow motion 1:%.0f" : "   slow motion 1:%.1f", 1.0 / std::max(shownPace_, 1.0e-4));
    return text;
}

// /relativity ... and /lightspeed ...: Falcon's own, so they work without the game's command list, and on a server (nothing is sent to it).
bool GameSession::relativityCommand(const std::string& line) {
    std::istringstream words(line);
    std::string command, what, value;
    words >> command >> what >> value;
    if (command == "lightspeed") {
        value = what;
        what = "speed";
    } else if (command != "relativity") {
        return false;
    }
    const auto number = [](std::string text, double& out) {
        const bool percent = !text.empty() && text.back() == '%';
        if (percent) text.pop_back();
        char* end = nullptr;
        out = std::strtod(text.c_str(), &end);
        if (text.empty() || *end != '\0' || !std::isfinite(out)) return false;
        if (percent) out /= 100.0;
        return true;
    };
    double n = 0.0;
    if (what == "speed" && (value == "off" || (number(value, n) && n >= 0.0))) {
        if (value == "off") n = 0.0;
        if (n > 0.0 && n < relativity::kMinSpeedOfLight) n = relativity::kMinSpeedOfLight;
        char text[120];
        if (n > 0.0) std::snprintf(text, sizeof text, "Light now goes %g blocks a second", n);
        addChatMessage(n > 0.0 ? text : "Light is instant again: relativity is off");
        if (services_.setSpeedOfLight) {
            if (const std::string note = services_.setSpeedOfLight(n); !note.empty()) addChatMessage(note);
        }
        return true;
    }
    if (what == "boost" && number(value, n) && n >= 0.0 && n < 1.0) {
        if (!relativity::enabled()) {
            addChatMessage("§cLight is instant: give it a speed first, with /relativity speed 20");
        } else if (!player_.canFly) {
            addChatMessage("§cOnly somebody who can fly can be boosted (creative or spectator)");
        } else {
            const auto look = relativity::worldDirection(Look{player_.yaw, player_.pitch}.forward(), relativity::observer());
            const double w = relativity::momentumFor(n) * relativity::speedOfLight() / kTicksPerSecond;
            player_.flying = true;
            player_.onGround = false;  // (flying ends on the ground: who stands on it would stay there)
            player_.vx = look[0] * w;
            player_.vy = look[1] * w;
            player_.vz = look[2] * w;
            player_.cruising = n > 0.0;  // (it keeps this speed until S is pressed)
            char text[160];
            std::snprintf(text, sizeof text, "Off you go at %s of the speed of light (Lorentz factor %.4g). S or /relativity stop stops you", relativity::speedText(n).c_str(), relativity::gammaOf(n));
            addChatMessage(text);
        }
        return true;
    }
    if (what == "stop") {
        player_.vx = player_.vy = player_.vz = 0.0;
        player_.cruising = false;
        addChatMessage("Stopped");
        return true;
    }
    if (what == "coast" && (value == "on" || value == "off")) {
        services_.options.relativityCoast = value == "on";
        addChatMessage(value == "on" ? "Flying with no top speed: hold W and get ever faster, let go and you stop" : "Flying at the game's usual speeds");
        return true;
    }
    if (what == "beaming" && number(value, n) && n >= 0.0 && n <= 1.0) {
        services_.options.relativisticBeaming = n;
        relativity::setBeaming(n);
        char text[80];
        std::snprintf(text, sizeof text, "Showing %.0f%% of the change of brightness", n * 100.0);
        addChatMessage(text);
        return true;
    }
    if (what == "invisible" && number(value, n) && n >= 0.0 && n <= 1.0) {
        services_.options.relativityInvisible = n;
        relativity::setInvisible(n);
        char text[120];
        std::snprintf(text, sizeof text, n > 0.0 ? "Things send back %.0f%% as much infrared and ultraviolet as light" : "Things are black in the infrared and the ultraviolet", n * 100.0);
        addChatMessage(text);
        return true;
    }
    if (what == "eyes" && number(value, n) && n >= 0.0 && n <= 50.0) {
        services_.options.relativityEyes = n / 100.0;
        char text[120];
        std::snprintf(text, sizeof text, n > 0.0 ? "Your eyes are %g cm in front of your neck: they move when you turn your head" : "Your eyes are where your head turns: turning does not move them", n);
        addChatMessage(text);
        return true;
    }
    if (what == "show" && (value == "on" || value == "off")) {
        services_.options.relativityHud = value == "on";
        return true;
    }
    if (what.empty()) addChatMessage(relativity::enabled() ? relativityLine() : "Light is instant: relativity is off");
    for (const char* help : {"§7/relativity speed <blocks per second>|off  (or /lightspeed <n>): how fast light goes", "§7/relativity boost <99.9999%|0.9>: fly the way you look, that fast",
                             "§7/relativity stop", "§7/relativity coast on|off: flying with no top speed, ever faster while you hold W", "§7/relativity beaming <0..1>: how much of the brightness change is shown",
                             "§7/relativity invisible <0..1>: how bright things are in infrared and ultraviolet (0: black)",
                             "§7/relativity eyes <0..50>: how many centimetres your eyes are in front of your neck; they swing when you turn your head",
                             "§7/relativity show on|off: the line with your speed"}) {
        addChatMessage(help);
    }
    return true;
}

}  // namespace falcon
