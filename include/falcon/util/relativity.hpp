#pragma once

#include <array>
#include <string>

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

[[nodiscard]] std::string speedText(double beta);  // "99.9999%": with as many digits as tell it from light

// ---- optics ----
[[nodiscard]] Vec apparentPosition(const Vec& p, const Vec& beta);        // world-frame offset -> where it is seen (observer frame)
[[nodiscard]] Vec worldDirection(const Vec& apparent, const Vec& beta);   // a unit direction of the picture -> the unit direction in the world frame
[[nodiscard]] double dopplerFactor(const Vec& p, const Vec& beta);        // of a source at rest in the world
[[nodiscard]] double dopplerFactor(const Vec& p, const Vec& beta, const Vec& sourceBeta);  // ... and of one that moves
// The colour (linear light, 0..) of a surface seen with the Doppler factor d: its own colour (`albedo`), and the light that falls on it from the sky and
// from torches and the like. See the .cpp for the model. The second is for a surface of which only the lit colour is known.
[[nodiscard]] std::array<double, 3> surfaceColor(const std::array<double, 3>& albedo, const std::array<double, 3>& skyLight, const std::array<double, 3>& blockLight, double d,
                                                 double beamingStrength);
[[nodiscard]] std::array<double, 3> shiftedColor(const std::array<double, 3>& linear, double d, double beamingStrength);
[[nodiscard]] std::array<double, 3> skyColor(const std::array<double, 3>& linear, double d, double beamingStrength);  // ... of the open sky (and of haze)

// ---- the frame being drawn ----
// The observer's velocity over c, set once a frame before anything is drawn; ShaderProgram::use() hands it to the shaders.
struct FrameState {
    Vec beta{};                         // the observer
    std::array<float, 3> momentum{};    // ... as gamma beta, which keeps its digits where beta has only nines
    float gamma = 1.0f;
    std::array<float, 3> sourceBeta{};  // the object being drawn (0: the world)
    std::array<float, 3> sourceMomentum{};
    float sourceGamma = 1.0f;
    float sourceDistance = -1.0f;       // the distance of the point its delay was worked out for; below 0: a thing at rest
    float blockShare = 0.0f;            // how much of the light on it is torchlight, 0..1 (for what is drawn with one light for all of it)
    unsigned revision = 1;              // changes with every change, so that a program knows when its uniforms are old
};
[[nodiscard]] const FrameState& frame();
void setObserver(const Vec& beta);
[[nodiscard]] Vec observer();
void setSource(const Vec& beta, double distance);
// How many straight pieces an edge of a block is drawn in (it is seen bent): for what is laid on the terrain, which the card cuts up the same way.
[[nodiscard]] int cutsOfEdge(const Vec& a, const Vec& b);
void clearSource();
void setBlockShare(float share);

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

// ---- the shaders ----
// A shader that takes part has the line "//#relativity" after its #version line and uses
//     REL_POSITION(p)      (vertex)   where the point p is seen
//     REL_MODEL(p)         (vertex)   p in the world, for a shader that also draws things in their own space
//     REL_SURFACE(albedo, light, sky)  (fragment) albedo * light, shifted; `sky` is the part of the light that comes from the sky
//     REL_SKY_PART(light)  (fragment) that part, for what is drawn with one light for all of it (setBlockShare)
//     REL_COLOR(rgb)       (fragment) ... where only the product is known
//     REL_HAZE(rgb)        (fragment) the fog's colour, shifted as the sky's
//     REL_SKY(d)           (fragment, sky) the world direction seen in the direction d; REL_SKY_COLOR(sky, disc, d) shifts its colour (the sky's
//                                   own, and the sun's, the moon's and the stars' on it)
// The marker is replaced with the library, or with macros that change nothing while relativity is off.
[[nodiscard]] std::string expandShader(const char* source, bool vertex, bool tessellated = false);
// The two stages that cut the terrain's triangles up (see ShaderProgram): they stand between the world's vertex and fragment shaders.
[[nodiscard]] std::string tessControlShader();
[[nodiscard]] std::string tessEvaluationShader(bool endPortal);

}  // namespace falcon::relativity
