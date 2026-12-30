#pragma once

#include <array>
#include <string>
#include <vector>

// Special relativity with a slow speed of light: what the renderer, the player and the mobs share. Everything here is off (and costs a branch) while
// the speed of light is 0.
//
// The frames. The WORLD frame is the one the blocks are at rest in: positions, ticks and velocities of the game are world-frame coordinates. The
// OBSERVER frame moves with the player's eyes at beta = v / c. A light signal that reaches the eyes now from a point at p (relative to the eyes, world
// frame) left it at -|p| / c, so the event is (-|p|, p), and the boost takes it to p' with
//     p'_along = gamma (p_along + beta |p|),   p'_across = p_across,   |p'| = gamma (|p| + beta . p).
// The direction of p' is the aberrated one, and |p'| / |p| is also the Doppler factor (seen frequency / sent frequency) of a source at rest.
//
// Near the speed of light almost the whole world is seen in a small disc ahead, and what fills it lies nearly straight behind: there gamma |p| and
// gamma beta . p cancel but for the last digits. So nothing here subtracts them. With u = gamma beta and n = p / |p|,
//     gamma + u . n = (1 + |u x n|^2) / (gamma - u . n)      (the same number; the right side is used when u . n < 0),
// which holds in the shaders' 32 bits at any gamma (tested to a million).
namespace falcon::relativity {

using Vec = std::array<double, 3>;

[[nodiscard]] double dot(const Vec& a, const Vec& b);
[[nodiscard]] double length(const Vec& a);

// ---- the setting ----
// In blocks a second; 0 turns relativity off. Below kMinSpeedOfLight it is taken as that.
inline constexpr double kMinSpeedOfLight = 1.0;
void setSpeedOfLight(double blocksPerSecond);
[[nodiscard]] double speedOfLight();
[[nodiscard]] bool enabled();
// How much of the brightness change of the Doppler effect is shown: 0 only the colours change, 1 all of it.
void setBeaming(double strength);
[[nodiscard]] double beaming();

// ---- kinematics ----
// The fastest an observer is ever taken to be: not a speed limit of the game (nothing that moves by its momentum reaches c), but the last speed the
// numbers can tell from c. Lorentz factor 707,107.
inline constexpr double kMaxBeta = 1.0 - 1.0e-12;
[[nodiscard]] double gammaOf(double beta);                    // 1 / sqrt(1 - beta^2)
[[nodiscard]] double momentumFor(double beta);                // gamma beta: the momentum (over m c) that has this speed
[[nodiscard]] double gammaOfVelocity(const Vec& v, double c);  // v in blocks a second
// The game's own velocity is kept as the "proper" velocity w = gamma v (momentum over mass): pushes add to it without a limit, and the speed over the
// ground, w / sqrt(1 + (w / c)^2), stays under c. This is that factor, for a w in blocks a second (1 while relativity is off).
[[nodiscard]] double coordinateFactor(const Vec& w, double c);
[[nodiscard]] double coordinateFactorPerTick(double wx, double wy, double wz);  // (w in blocks a tick, with the current setting)
// The way something goes in a tick that has the velocity w (blocks a tick), for everything that flies, falls, rolls or floats: arrows, dropped items, boats. Always shorter
// than light's; w itself while relativity is off. Something at rest on the ground, which gravity only holds there, is not moving: say so with `rests`.
[[nodiscard]] Vec wayOfTick(double wx, double wy, double wz, bool rests = false);
// Friction, for what walks, swims and flies by its own strength. The game keeps `keep` of a velocity each tick. Here the velocity is a momentum, and what rubs is the speed over the
// ground: the push that holds a zombie at 2.3 blocks a second holds it there however slow light is, and it only takes longer to get there, since the last bit of speed takes more and more
// momentum. That much of the momentum (blocks a tick) is kept. Whoever pushes harder than friction at the speed of light can hold gets ever closer to that, and there is no other limit.
[[nodiscard]] double keptOfTick(double keep, double wx, double wy, double wz);

// A jump is as high as ever, however slow light is: the legs give the energy that height takes, not the push that would do without relativity. The
// momentum (blocks a tick) to leave the ground with instead of `power`, under this gravity and drag, for somebody who moves sideways with this momentum.
[[nodiscard]] double jumpMomentum(double power, double gravity, double drag, double sideways);

// The velocity (over c, in the world) of something that moves with the momentum `own` (over m c) as seen from what itself moves at `beta`: the eyes, which
// swing with the head of a player who runs.
[[nodiscard]] Vec carriedVelocity(const Vec& beta, const Vec& own);

[[nodiscard]] std::string speedText(double beta);  // "99.9999%": with as many digits as tell it from light

// ---- optics ----
[[nodiscard]] Vec apparentPosition(const Vec& p, const Vec& beta);        // world-frame offset -> where it is seen (observer frame)
[[nodiscard]] Vec worldDirection(const Vec& apparent, const Vec& beta);   // a unit direction of the picture -> the unit direction in the world frame
[[nodiscard]] double dopplerFactor(const Vec& p, const Vec& beta);        // of a source at rest in the world
[[nodiscard]] double dopplerFactor(const Vec& p, const Vec& beta, const Vec& sourceBeta);  // ... and of one that moves
// The colour (linear light, 0..1) that a thing of the colour `linear` is seen in with the Doppler factor d, when it glows besides with `glow` times the light
// of a black body of `kelvin`. The one rule for all colours: see the .cpp.
[[nodiscard]] std::array<double, 3> seenColor(const std::array<double, 3>& linear, double glow, double kelvin, double d, double beamingStrength);
// The same as a table for the shaders: kEyeRows rows (what red, green and blue turn into; a black body; the face of the sun, and that of the moon next to what it is at rest, both by
// their measured spectra: real_sky.hpp; the four spectra of the Milky Way and that of its dust) of kEyeColumns, rgb, for d (or kelvin / 288) from 1/4 to 1024 in hundredths of an octave.
inline constexpr int kEyeColumns = 1201, kEyeRows = 11;
// How much less light the eye needs when it is used to the dark of the night than in the sun: ten million times, in octaves.
inline constexpr double kNightOctaves = 23.25;
[[nodiscard]] const std::vector<float>& eyeTable();
// How much of the infrared and the ultraviolet things send back, next to what they do at the edge of the visible: 0, they are black there (nobody knows it
// from the game's pictures), to 1.
void setInvisible(double share);
[[nodiscard]] double invisible();

// ---- the frame being drawn ----
// The observer's velocity over c, set once a frame before anything is drawn; ShaderProgram::use() hands it to the shaders.
struct FrameState {
    Vec beta{};                         // the observer
    std::array<float, 3> momentum{};    // ... as gamma beta, which keeps its digits where beta has only nines
    float gamma = 1.0f;
    std::array<float, 3> sourceBeta{};  // the object being drawn (0: the world)
    std::array<float, 3> sourceMomentum{};
    float sourceGamma = 1.0f;
    std::array<float, 3> sourceMiddle{};  // the point of it that its delay was worked out for
    float sourceDistance = -1.0f;       // ... and the distance of that; below 0: a thing at rest
    unsigned revision = 1;              // changes with every change, so that a program knows when its uniforms are old
};
[[nodiscard]] const FrameState& frame();
void setObserver(const Vec& beta);
[[nodiscard]] Vec observer();
void setSource(const Vec& beta, const Vec& middle);  // `middle`: its middle from the eyes, which its delay was worked out for
// How many straight pieces an edge of a block is drawn in (it is seen bent): for what is laid on the terrain, which the card cuts up the same way.
[[nodiscard]] int cutsOfEdge(const Vec& a, const Vec& b);
// Whether no edge of up to `longest` blocks needs a cut whose ends are within `radius` of `centre` and whose middle is no nearer than `nearest` (true only when it
// is certain). Most of the terrain, most of the time: it is drawn without the stages that cut, which cost the card far more than all the rest of it.
[[nodiscard]] bool staysStraight(const Vec& centre, double radius, double nearest, double longest);
void clearSource();
// Forgets the source while it lives, and then sets it again: for a body whose corners have velocities of their own.
class WithoutSource {
public:
    WithoutSource() : saved_(frame()) { clearSource(); }
    ~WithoutSource();
    WithoutSource(const WithoutSource&) = delete;
    WithoutSource& operator=(const WithoutSource&) = delete;

private:
    FrameState saved_;
};

// Draws without relativity while it lives: the hand, the icons.
class Suspend {
public:
    Suspend();
    ~Suspend();
    Suspend(const Suspend&) = delete;
    Suspend& operator=(const Suspend&) = delete;

private:
    FrameState saved_;
};

[[nodiscard]] bool suspended();

// The texture units of the library's own tables: the eye's, and the motion in moving pictures (BlockModels). Nothing else uses them.
inline constexpr unsigned kEyeUnit = 15, kFlowUnit = 14;

// ---- the shaders ----
// A shader that takes part has the line "//#relativity" after its #version line and uses
//     REL_POSITION(p)      (vertex)   where the point p is seen
//     REL_MODEL(p)         (vertex)   p in the world, for a shader that also draws things in their own space
//     REL_TEXEL(uv, size)  (fragment) before REL_COLOR, for a thing with a picture of `size` pixels: each of them is shifted as one, by its middle
//     REL_FLOW(uv, n, p)   (fragment) before REL_COLOR: the n-th moving picture is of something that moves itself, and p is where the fragment is
//     REL_COLOR(rgb)       (fragment) the colour of a thing as it is seen
//     REL_HAZE(rgb)        (fragment) the same for the fog, which is as cold as the air and at rest like it
//     REL_FOGGED(rgb, haze, fog) (fragment) the two mixed, the second only worked out where there is any fog
//     REL_SKY(d)           (fragment, sky) the world direction seen in the direction d; REL_SKY_COLOR(rgb, d) the colour of the sky seen there, and
//                          REL_SKY_ALL(rgb, sun, moon, stars, d) with `sun` times the light of the sun, the colour that the moon adds to it, and the light of REL_HEAVEN
//     REL_HEAVEN(w, dark, d)  (fragment, sky) the light of the Milky Way and the cosmic background from the direction w of the turning sky, for an eye used to the dark (0..1)
// "//#relativity-parts" is for a body whose parts move on their own: each corner has its own velocity at location 3 (over c, times its Lorentz factor).
// "//#relativity-moved" is for a stiff thing that is swung: uRelMotion takes a point of its model to that velocity.
// The marker is replaced with the library, or with macros that change nothing while relativity is off.
[[nodiscard]] std::string expandShader(const char* source, bool vertex, bool tessellated = false);
// The two stages that cut the terrain's triangles up (see ShaderProgram): they stand between the world's vertex and fragment shaders.
[[nodiscard]] std::string tessControlShader();
[[nodiscard]] std::string tessEvaluationShader(bool endPortal);

}  // namespace falcon::relativity
