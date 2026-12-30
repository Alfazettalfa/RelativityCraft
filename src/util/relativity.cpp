#include "falcon/util/relativity.hpp"

#include "falcon/util/real_sky.hpp"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <numbers>

namespace falcon::relativity {
namespace {

double gSpeedOfLight = 0.0;
double gBeaming = 1.0;
FrameState gFrame;
int gSuspended = 0;

// ---- colour ----
// One rule for everything that is seen. A thing that looks (r, g, b) at rest sends out the spectrum
//     S(w) = r R(w) + g G(w) + b B(w)   (+ the glow of a black body of its temperature),
// seen with the Doppler factor d it is L(w) = d^5 S(w d) (Liouville: I / frequency^3 is the same for everybody), and the eye makes a colour of that with
// the CIE 1931 colour matching functions. There are no cases: not for the sky, for leaves, for white things or for torchlight.
//
// R, G and B are daylight (a black body of 6500 K) sent back by an ideal red, green or blue surface. The three share the visible light among them, so that
// all of them together are white, and nothing is assumed of what no eye has seen: outside the visible they are `invisible` times what they are at its
// edge, which is 0 unless the player wants to guess. They are mixed so that at d = 1 every colour is exactly itself.
// (tools/relativity/pixels.py has the same rule, written on its own, to compare the pictures with.)
constexpr double kPlanck = 14387768.775;          // hc / k, nm K
constexpr double kDaylight = 6500.0;
constexpr double kSunlit = 2.16e-5;               // how bright a white wall in the sun is next to the face of the sun: (its radius / its distance)^2
constexpr double kSeenFrom = 388.0, kSeenTo = 712.0;  // the visible, nm
double gInvisible = 0.0;

double planck(double wavelength, double kelvin) {  // the radiance per wavelength, against a scale of its own
    return std::pow(550.0 / wavelength, 5.0) / std::expm1(std::min(kPlanck / (wavelength * kelvin), 700.0));
}
double edge(double x, double middle, double width) { return 1.0 / (1.0 + std::exp(-(x - middle) / width)); }

// The CIE 1931 2-degree observer, as the sums of bells of Wyman, Sloan and Shirley (2013).
std::array<double, 3> observerXyz(double w) {
    const auto bell = [w](double height, double middle, double left, double right) {
        const double t = (w - middle) * (w < middle ? left : right);
        return height * std::exp(-0.5 * t * t);
    };
    return {bell(0.362, 442.0, 0.0624, 0.0374) + bell(1.056, 599.8, 0.0264, 0.0323) + bell(-0.065, 501.1, 0.0490, 0.0382),
            bell(0.821, 568.8, 0.0213, 0.0247) + bell(0.286, 530.9, 0.0613, 0.0322), bell(1.217, 437.0, 0.0845, 0.0278) + bell(0.681, 459.0, 0.0385, 0.0725)};
}
std::array<double, 3> screenRgb(const std::array<double, 3>& c) {  // XYZ to the linear light of the screen (sRGB)
    return {3.2406 * c[0] - 1.5372 * c[1] - 0.4986 * c[2], -0.9689 * c[0] + 1.8758 * c[1] + 0.0415 * c[2], 0.0557 * c[0] - 0.2040 * c[1] + 1.0570 * c[2]};
}
std::array<double, 3> shares(double w, double invisible) {  // of daylight at this wavelength, for the red, the green and the blue surface (before the mixing)
    const double seen = std::clamp(w, kSeenFrom, kSeenTo), visible = edge(w, kSeenFrom, 4.0) * (1.0 - edge(w, kSeenTo, 4.0));
    const double blue = 1.0 - edge(seen, 490.0, 8.0), red = edge(seen, 590.0, 4.0), all = visible + (1.0 - visible) * invisible;
    return {red * all, (1.0 - red - blue) * all, blue * all};
}

using Matrix = std::array<std::array<double, 3>, 3>;  // [of the screen][of the thing]
struct Eye {
    std::array<double, 3> white{};  // what daylight itself gives: the eye is used to it, so it counts as (1, 1, 1)
    Matrix mix{};                   // makes every colour itself at rest
    double invisible;
    explicit Eye(double share) : invisible(share) {
        Matrix m = raw(1.0, invisible);
        for (std::size_t i = 0; i < 3; ++i) {
            white[i] = m[i][0] + m[i][1] + m[i][2];
            for (double& v : m[i]) v /= white[i];
        }
        const auto minor = [&m](std::size_t r, std::size_t k) {
            const std::size_t a = (r + 1) % 3, b = (r + 2) % 3, p = (k + 1) % 3, q = (k + 2) % 3;
            return m[a][p] * m[b][q] - m[a][q] * m[b][p];
        };
        const double determinant = m[0][0] * minor(0, 0) + m[0][1] * minor(0, 1) + m[0][2] * minor(0, 2);
        for (std::size_t r = 0; r < 3; ++r) {
            for (std::size_t k = 0; k < 3; ++k) mix[r][k] = minor(k, r) / determinant;
        }
    }
    static Matrix raw(double d, double invisible) {
        Matrix m{};
        for (double w = 360.0; w <= 830.0; w += 1.0) {
            const std::array<double, 3> eye = screenRgb(observerXyz(w)), part = shares(w * d, invisible);
            const double light = planck(w * d, kDaylight) * std::pow(d, 5.0);
            for (std::size_t i = 0; i < 3; ++i) {
                for (std::size_t k = 0; k < 3; ++k) m[i][k] += eye[i] * light * part[k];
            }
        }
        return m;
    }
    [[nodiscard]] Matrix seen(double d) const {  // the colour (1, 0, 0), (0, 1, 0) and (0, 0, 1) turn into
        const Matrix m = raw(d, invisible);
        Matrix out{};
        for (std::size_t i = 0; i < 3; ++i) {
            for (std::size_t k = 0; k < 3; ++k) {
                for (std::size_t n = 0; n < 3; ++n) out[i][k] += m[i][n] * mix[n][k] / white[i];
            }
        }
        return out;
    }
    template <class Spectrum>
    [[nodiscard]] std::array<double, 3> shifted(double d, Spectrum&& spectrum) const {  // any light, given by its spectrum at rest
        std::array<double, 3> sum{};
        for (double w = 360.0; w <= 830.0; w += 1.0) {
            const std::array<double, 3> eye = screenRgb(observerXyz(w));
            const double light = spectrum(w * d);
            for (std::size_t i = 0; i < 3; ++i) sum[i] += eye[i] * light;
        }
        for (std::size_t i = 0; i < 3; ++i) sum[i] *= std::pow(d, 5.0) / white[i];
        return sum;
    }
    [[nodiscard]] std::array<double, 3> glow(double kelvin) const {  // a black body, next to a white wall in the sun
        std::array<double, 3> sum{};
        for (double w = 360.0; w <= 830.0; w += 1.0) {
            const std::array<double, 3> eye = screenRgb(observerXyz(w));
            for (std::size_t i = 0; i < 3; ++i) sum[i] += eye[i] * planck(w, kelvin) / kSunlit;
        }
        for (std::size_t i = 0; i < 3; ++i) sum[i] /= white[i];
        return sum;
    }
};
const Eye& eye() {
    static Eye it(gInvisible);
    if (it.invisible != gInvisible) it = Eye(gInvisible);
    return it;
}

// `white`: how bright white itself is with the same shift. The screen ends at 1. If everything over it were cut off there, a pig that comes nearer would be one
// flat colour, since most of its picture is over it. So brightness is bent towards the end as film does it (Reinhard's curve with its white point there):
// x (1 + x / white^2) / (1 + x). White just reaches the end, what is darker stays darker, and with no shift (white = 1) nothing changes at all.
void fitToScreen(std::array<double, 3>& c, double white) {
    // A colour purer than the screen's: as much white is added as it takes. One brighter than it: as bright as it goes, in its own hue.
    const double grey = std::max(0.0, 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]), least = std::min({c[0], c[1], c[2]});
    if (least < 0.0) {
        const double keep = grey / (grey - least);
        for (double& v : c) v = std::max(0.0, grey + (v - grey) * keep);
    }
    const double most = std::max(1.0, white), was = std::max({c[0], c[1], c[2]}), bent = (1.0 + was / (most * most)) / (1.0 + was);
    for (double& v : c) v *= bent / std::max(1.0, was * bent);
}

Vec clampBeta(Vec beta) {
    const double b = length(beta);
    if (b > kMaxBeta) {
        for (double& v : beta) v *= kMaxBeta / b;
    }
    return beta;
}

double crossSquared(const Vec& a, const Vec& b) {
    const double x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0];
    return x * x + y * y + z * z;
}

Vec scaled(const Vec& v, double f) { return {v[0] * f, v[1] * f, v[2] * f}; }

// g + u . n for a unit n and g = sqrt(1 + u^2), without the cancelling (see the header): |p'| / |p|.
double stretch(const Vec& u, double g, const Vec& n) {
    const double along = dot(u, n);
    return along >= 0.0 ? g + along : (1.0 + crossSquared(u, n)) / (g - along);
}

// The unit direction n (towards a source) as an observer sees it who moves with momentum u.
Vec boosted(const Vec& u, double g, const Vec& n) {
    const double size = length(u);
    if (size < 1.0e-9) return n;
    const Vec e = scaled(u, 1.0 / size);
    const double c = dot(e, n), s2 = crossSquared(e, n);
    const double along = c >= 0.0 ? g * c + size : (g * g * s2 - 1.0) / (size - g * c);
    Vec q = {n[0] + e[0] * (along - c), n[1] + e[1] * (along - c), n[2] + e[2] * (along - c)};
    const double l = length(q);
    return l > 0.0 ? scaled(q, 1.0 / l) : n;
}

// The GLSL of the functions above. A point is returned along its apparent direction at its WORLD distance, not at |p'|: every point of one line of sight
// is scaled by the same Doppler factor, so the depth order is right either way, and the near plane, the far plane and the fog stay what they were.
constexpr char kBoostLibrary[] = R"(
float relStretch(vec3 u, float g, vec3 n) {
    float along = dot(u, n);
    if (along >= 0.0) return g + along;
    vec3 across = cross(u, n);
    return (1.0 + dot(across, across)) / (g - along);
}
vec3 relBoosted(vec3 u, float g, vec3 n) {
    float size = length(u);
    if (size < 1.0e-6) return n;
    vec3 e = u / size;
    float c = dot(e, n);
    vec3 turn = cross(e, n);
    float s2 = dot(turn, turn);
    float along = c >= 0.0 ? g * c + size : (g * g * s2 - 1.0) / (size - g * c);
    return normalize(cross(turn, e) + e * along);
}
)";
constexpr char kVertexLibrary[] = R"(
uniform vec3 uRelMomentum;   // the observer's velocity / c, times its Lorentz factor
uniform float uRelGamma;     // its Lorentz factor
uniform vec3 uRelSource;     // the drawn object's velocity / c
uniform vec4 uRelSourceMomentum;  // ... times its Lorentz factor, and that factor
uniform vec3 uRelMiddle;     // the point of it that its delay was worked out for
uniform float uRelDistance;  // ... and how far that is (below 0: a thing at rest)
out vec3 vRelSeen;           // where the point is seen: the fragment takes the observer's Doppler factor from the direction
out float vRelSent;          // the source's part of it
bool relMoving() { return uRelDistance >= 0.0 && dot(uRelSource, uRelSource) > 0.0; }
vec3 relPlace(vec3 p) {
    if (relMoving()) {
        // It is shorter along its way than at rest, by its Lorentz factor.
        float g = uRelSourceMomentum.w;
        p -= uRelSourceMomentum.xyz * (dot(uRelSourceMomentum.xyz, p - uRelMiddle) / (g * (g + 1.0)));
        // The object was put where it was when the light of its middle left; the light of this corner left a little earlier or later: |p + s t| = R - t.
        float far = length(p);
        float a = 1.0 / (uRelSourceMomentum.w * uRelSourceMomentum.w), b = uRelDistance + dot(p, uRelSource), c = (uRelDistance - far) * (uRelDistance + far);
        p += uRelSource * (c / (b + sqrt(max(b * b - a * c, 0.0))));
    }
    return p;
}
vec3 relPosition(vec3 p) {
    vRelSent = 1.0;
    p = relPlace(p);
    float r = length(p);
    if (r < 1.0e-6) { vRelSeen = p; return p; }
    vec3 n = p / r;
    if (relMoving()) vRelSent = 1.0 / relStretch(uRelSourceMomentum.xyz, uRelSourceMomentum.w, n);
    vRelSeen = relBoosted(uRelMomentum, uRelGamma, n) * r;
    return vRelSeen;
}
#define REL_POSITION(p) relPosition(p)
)";
// For a body whose parts move on their own (a mob's legs): every corner has a velocity, and the corners were put where their own light left them.
constexpr char kPartsVertexLibrary[] = R"(
out vec3 vRelPlace;           // where the corner is, relative to the eyes, in the world
out vec3 vRelMotion;          // its velocity / c, times its Lorentz factor
vec3 relOwn = vec3(0.0);
vec3 relCorner(vec3 p) {
    vRelPlace = relPlace(p);
    vRelMotion = relOwn + (relMoving() ? uRelSourceMomentum.xyz : vec3(0.0));
    return relPosition(p);
}
#undef REL_POSITION
)";
constexpr char kCornerMotion[] = R"(
layout(location = 3) in vec3 aRelMotion;
#define REL_POSITION(p) (relOwn = aRelMotion, relCorner(p))
)";
// The same for a stiff thing that turns and is swung (what the player holds): the motion of its points is a matrix times where they are in it.
constexpr char kMovedMotion[] = R"(
uniform mat4 uRelMotion;
vec3 relMoved(vec3 p) { relOwn = (uRelMotion * vec4(p, 1.0)).xyz; return relModel(p); }
#undef REL_MODEL
#define REL_MODEL(p) relMoved(p)
#define REL_POSITION(p) relCorner(p)
)";

// Model space to camera-relative world space, for what is not drawn in the latter (dropped items, falling blocks).
constexpr char kModelLibrary[] = R"(
uniform mat4 uRelModel;
uniform float uRelModelOn;
vec3 relModel(vec3 p) { return uRelModelOn > 0.5 ? (uRelModel * vec4(p, 1.0)).xyz : p; }
#define REL_MODEL(p) relModel(p)
)";

// Straight edges are seen bent, so a triangle of the terrain is cut into smaller ones, the more the larger it looks and the harder the picture is bent
// there. The number of cuts of an edge comes from its two ends alone: two faces that share an edge cut it alike, and no gap opens. A triangle that is
// all seen with a Doppler factor under 0.12 is dropped: nothing the game has is hot enough to be seen there, and at high speed that is most of the sky.
constexpr char kTessControl[] = R"(
layout(vertices = 3) out;
uniform vec3 uRelMomentum;
uniform float uRelGamma;
in vec2 vUv[]; flat in float vLayer[]; flat in float vFace[]; flat in float vAlphaCut[]; in float vFade[]; in vec3 vTint[]; in vec2 vLight[]; in vec3 vPos[];
out vec2 tUv[]; out float tLayer[]; out float tFace[]; out float tAlphaCut[]; out float tFade[]; out vec3 tTint[]; out vec2 tLight[]; out vec3 tPos[];
float doppler(vec3 p) { return relStretch(uRelMomentum, uRelGamma, p / max(length(p), 1.0e-6)); }
float across(vec3 p) { return length(cross(uRelMomentum, p / max(length(p), 1.0e-6))); }
float cuts(vec3 a, vec3 b) {
    vec3 middle = 0.5 * (a + b);
    float d = min(min(doppler(a), doppler(b)), doppler(middle)), bend = max(max(across(a), across(b)), across(middle));
    return clamp(ceil(20.0 * sqrt(bend) / max(d, 0.25) * distance(a, b) / max(length(middle), 0.05)), 1.0, 64.0);
}
void main() {
    tUv[gl_InvocationID] = vUv[gl_InvocationID];
    tLayer[gl_InvocationID] = vLayer[gl_InvocationID];
    tFace[gl_InvocationID] = vFace[gl_InvocationID];
    tAlphaCut[gl_InvocationID] = vAlphaCut[gl_InvocationID];
    tFade[gl_InvocationID] = vFade[gl_InvocationID];
    tTint[gl_InvocationID] = vTint[gl_InvocationID];
    tLight[gl_InvocationID] = vLight[gl_InvocationID];
    tPos[gl_InvocationID] = vPos[gl_InvocationID];
    if (gl_InvocationID == 0) {
        if (max(max(doppler(vPos[0]), doppler(vPos[1])), doppler(vPos[2])) < 0.12) {
            gl_TessLevelOuter[0] = gl_TessLevelOuter[1] = gl_TessLevelOuter[2] = gl_TessLevelInner[0] = 0.0;
        } else {
            gl_TessLevelOuter[0] = cuts(vPos[1], vPos[2]);
            gl_TessLevelOuter[1] = cuts(vPos[2], vPos[0]);
            gl_TessLevelOuter[2] = cuts(vPos[0], vPos[1]);
            gl_TessLevelInner[0] = max(gl_TessLevelOuter[0], max(gl_TessLevelOuter[1], gl_TessLevelOuter[2]));
        }
    }
}
)";
constexpr char kTessEvaluation[] = R"(
layout(triangles, equal_spacing, ccw) in;
uniform mat4 uViewProj;
in vec2 tUv[]; in float tLayer[]; in float tFace[]; in float tAlphaCut[]; in float tFade[]; in vec3 tTint[]; in vec2 tLight[]; in vec3 tPos[];
out vec2 vUv; flat out float vLayer; flat out float vFace; flat out float vAlphaCut; out float vFade; out vec3 vTint; out vec2 vLight; out vec3 vPos; out float vDist;
#ifdef END_PORTAL
out vec4 vTexProj;
#endif
#define BLEND(a) (gl_TessCoord.x * a[0] + gl_TessCoord.y * a[1] + gl_TessCoord.z * a[2])
void main() {
    vUv = BLEND(tUv);
    vLayer = tLayer[0];
    vFace = tFace[0];
    vAlphaCut = tAlphaCut[0];
    vFade = BLEND(tFade);
    vTint = BLEND(tTint);
    vLight = BLEND(tLight);
    vPos = BLEND(tPos);
    vDist = length(vPos);
    gl_Position = uViewProj * vec4(relPosition(vPos), 1.0);
#ifdef END_PORTAL
    vec4 projection = gl_Position * 0.5;
    projection.xy = vec2(projection.x + projection.w, projection.y + projection.w);
    projection.zw = gl_Position.zw;
    vTexProj = projection;
#endif
}
)";

// The rule above, read from a table (eyeTable): the rows are what red, green and blue turn into and the glow of a black body, the columns go by log2.
constexpr char kFragmentLibrary[] = R"(
uniform vec3 uRelMomentum;
uniform float uRelGamma;
uniform float uRelBeaming;
uniform sampler2D uRelEye;
vec3 relEye(float octaves, float row) { return textureLod(uRelEye, vec2(((octaves + 2.0) * 100.0 + 0.5) / 1201.0, (row + 0.5) / 11.0), 0.0).rgb; }
// The same for what shines by itself, past the end of the table too: there an eye sees the long waves only, of which a hot body gives d times more, and thin dust d^0.6 times less.
vec3 relGlow(float octaves, float row) { return relEye(octaves, row) * exp2((row > 9.5 ? -0.6 : 1.0) * max(octaves - 10.0, 0.0)); }
// The light of what looks like `shown` at rest, and glows with `glow` times the light of a black body of `kelvin`, seen `octaves` higher (log2 of the Doppler factor); `white`: that of white.
vec3 relLight(vec3 shown, float glow, float kelvin, float octaves, out vec3 white) {
    vec3 c = pow(max(shown, vec3(0.0)), vec3(2.2)), red = relEye(octaves, 0.0), green = relEye(octaves, 1.0), blue = relEye(octaves, 2.0);
    white = red + green + blue;
    vec3 light = c.r * red + c.g * green + c.b * blue;
    float warm = octaves + log2(kelvin / 288.0);
    if (glow > 0.0 && warm > 0.9) light += glow * relEye(warm, 3.0);  // (under some 540 K nothing glows that an eye could see by day)
    return light;
}
float relBeam(float octaves) { return exp2(5.0 * (uRelBeaming - 1.0) * octaves); }
// Light as the screen can show it.
vec3 relFit(vec3 light, vec3 white) {
    float grey = max(dot(light, vec3(0.2126, 0.7152, 0.0722)), 0.0), least = min(light.r, min(light.g, light.b));
    if (least < 0.0) light = max(grey + (light - grey) * (grey / (grey - least)), vec3(0.0));  // purer than the screen can show: white is added
    // Brighter than it can: bent towards the brightest it can (fitToScreen above), in its own hue.
    float most = max(1.0, max(white.r, max(white.g, white.b))), top = max(light.r, max(light.g, light.b)), bent = (1.0 + top / (most * most)) / (1.0 + top);
    return pow(light * (bent / max(1.0, top * bent)), vec3(1.0 / 2.2));
}
vec3 relSeen(vec3 shown, float glow, float kelvin, float d) {
    vec3 white;
    float octaves = log2(d), beam = relBeam(octaves);
    vec3 light = relLight(shown, glow, kelvin, octaves, white);
    return relFit(light * beam, white * beam);
}
)";
//
// A block or a mob is made of the square pixels of its picture, and each of them is one thing with one place and one velocity: its shift is that of its middle.
// REL_TEXEL finds how far that is from this fragment. What the corners say of a triangle grows evenly over it, the place on the picture too, so the steps to the
// middle that the screen's derivatives give for the one are right for the others, without an approximation.
constexpr char kFragmentVarying[] = R"(
in vec3 vRelSeen;
vec3 relSeenStep = vec3(0.0);
vec2 relSteps(vec2 at) {
    vec2 off = floor(at) + 0.5 - at, x = dFdx(at), y = dFdy(at);
    float area = x.x * y.y - x.y * y.x;
    if (abs(area) < 1.0e-14) return vec2(0.0);
    vec2 steps = vec2(off.x * y.y - off.y * y.x, x.x * off.y - x.y * off.x) / area;
    return steps * min(1.0, 4096.0 / max(length(steps), 1.0));
}
float relToEyes(vec3 seen) {  // the observer's part of the Doppler factor, for what is seen there
    float r = length(seen);
    return r < 1.0e-6 ? 1.0 : 1.0 / relStretch(-uRelMomentum, uRelGamma, seen / r);
}
)";
constexpr char kOneMotion[] = R"(
in float vRelSent;
void relTexel(vec2 at) {
    vec2 steps = relSteps(at);
    relSeenStep = dFdx(vRelSeen) * steps.x + dFdy(vRelSeen) * steps.y;
}
// What moves in a moving picture (a fire's gas) moves over the face it is on: `flow` is the number of that picture, 0 for none.
uniform sampler2DArray uRelFlow;
uniform float uRelTick;  // a block a tick, over c
float relFlowing = 1.0;
void relFlow(vec2 uv, float flow, vec3 place) {
    if (flow < 0.5) return;  // (the same for the whole of a face, so the derivatives below are whole)
    vec2 at = uv * 16.0, x = dFdx(at), y = dFdy(at);
    vec3 placeX = dFdx(place), placeY = dFdy(place);
    float area = x.x * y.y - x.y * y.x;
    if (abs(area) < 1.0e-14) return;
    vec2 pace = (texelFetch(uRelFlow, ivec3(ivec2(mod(floor(at), 16.0)), int(flow + 0.5) - 1), 0).rg * 255.0 - 128.0) / 16.0;
    vec2 steps = vec2(pace.x * y.y - pace.y * y.x, x.x * pace.y - x.y * pace.x) / area;
    vec3 u = (placeX * steps.x + placeY * steps.y) * uRelTick;
    relFlowing = 1.0 / relStretch(u, sqrt(1.0 + dot(u, u)), place / max(length(place), 1.0e-6));
}
#define REL_FLOW(uv, flow, place) relFlow(uv, flow, place)
float relSource() { return vRelSent * relFlowing; }
)";
constexpr char kPartsMotion[] = R"(
in vec3 vRelPlace;
in vec3 vRelMotion;
#define REL_FLOW(uv, flow, place)
vec3 relPlaceStep = vec3(0.0), relMotionStep = vec3(0.0);
void relTexel(vec2 at) {
    vec2 steps = relSteps(at);
    relSeenStep = dFdx(vRelSeen) * steps.x + dFdy(vRelSeen) * steps.y;
    relPlaceStep = dFdx(vRelPlace) * steps.x + dFdy(vRelPlace) * steps.y;
    relMotionStep = dFdx(vRelMotion) * steps.x + dFdy(vRelMotion) * steps.y;
}
float relSource() {
    vec3 u = vRelMotion + relMotionStep, p = vRelPlace + relPlaceStep;
    return 1.0 / relStretch(u, sqrt(1.0 + dot(u, u)), p / max(length(p), 1.0e-6));
}
)";
constexpr char kFragmentColors[] = R"(
#define REL_TEXEL(uv, size) relTexel((uv) * vec2(size))
#define REL_COLOR(c) relSeen(c, 1.0, 288.0, relSource() * relToEyes(vRelSeen + relSeenStep))
#define REL_HAZE(c) relSeen(c, 1.0, 250.0, relToEyes(vRelSeen))
#define REL_FOGGED(c, haze, fog) ((fog) > 0.0 ? mix(REL_COLOR(c), REL_HAZE(haze), fog) : REL_COLOR(c))
)";
constexpr char kSkyLibrary[] = R"(
#define REL_SKY(d) relBoosted(-uRelMomentum, uRelGamma, d)
#define REL_SKY_COLOR(c, d) relSeen(c, 1.0, 250.0, 1.0 / relStretch(-uRelMomentum, uRelGamma, d))
uniform sampler2D uGalaxy;     // the Milky Way (real_sky.hpp): how much starlight comes from where,
uniform sampler2D uGalaxyKinds;   // which spectra it has, and how much dust there is
uniform vec3 uGalaxyX, uGalaxyY, uGalaxyZ;  // the galaxy's own axes: to its middle, aside, to its north pole
uniform float uAdapted;        // the eye gets used to the brightest thing in view: how much less it sees of all the rest
float relSkyOctaves(vec3 d) { return -log2(relStretch(-uRelMomentum, uRelGamma, d)); }
float relLevel(float size, sampler2D picture, float across) { return max(log2(max(size, 1.0e-7) * float(textureSize(picture, 0).x) / across) - 0.5, 0.0); }
// (`size` is how much of the sky a pixel covers there, in radians: its own size times the Doppler factor)
vec3 relHeaven(vec3 w, float size, float dark, float octaves) {
    // An eye that is used to the dark sees ten million times less than one in the sun. The cosmic background is seen where it has been shifted to some 700 K.
    vec3 light = relGlow(octaves - 6.72339, 3.0);
    if (dark > 0.0) {
        vec3 g = vec3(dot(uGalaxyX, w), dot(uGalaxyY, w), dot(uGalaxyZ, w));
        vec2 at = vec2(atan(g.y, g.x) / 6.283185307 + 0.5, asin(clamp(g.z, -1.0, 1.0)) / 3.141592654 + 0.5);
        float across = 6.283185307 * sqrt(sqrt(max(1.0 - g.z * g.z, 0.0)) + 1.0e-4);  // (towards the poles the pictures are drawn out wide)
        float much = textureLod(uGalaxy, at, relLevel(size, uGalaxy, across)).r;
        vec4 kinds = textureLod(uGalaxyKinds, at, relLevel(size, uGalaxyKinds, across));
        light += 80.0 * much * much * much * (kinds.r * relGlow(octaves, 6.0) + kinds.g * relGlow(octaves, 7.0) + kinds.b * relGlow(octaves, 8.0) + max(1.0 - kinds.r - kinds.g - kinds.b, 0.0) * relGlow(octaves, 9.0));
        light += 0.1 * exp2(16.0 * kinds.a) * relGlow(octaves, 10.0);
    }
    return light * exp2(23.25 * dark) * uAdapted;
}
uniform float uRealSky;
vec3 relSkyAll(vec3 color, float sun, vec3 moon, vec3 heaven, float octaves) {
    // (The warmth of the air is shifted into view long before the cosmic background is, and would hide it for ever. The real sky is seen as from outside the air.)
    vec3 white, light = relLight(color, uRealSky > 0.5 ? 0.0 : 1.0, 250.0, octaves, white);
    light += sun * relEye(octaves, 4.0) + (pow(color + moon, vec3(2.2)) - pow(color, vec3(2.2))) * relEye(octaves, 5.0) + heaven;
    float beam = relBeam(octaves);
    return relFit(light * beam, white * beam);
}
#define REL_REAL_SKY (uRealSky > 0.5)
#define REL_HEAVEN(w, size, dark, d) relHeaven(w, size, dark, relSkyOctaves(d))
#define REL_SKY_ALL(c, sun, moon, heaven, d) relSkyAll(c, sun, moon, heaven, relSkyOctaves(d))
)";

void changed() { ++gFrame.revision; }

}  // namespace

double dot(const Vec& a, const Vec& b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
double length(const Vec& a) { return std::sqrt(dot(a, a)); }

void setSpeedOfLight(double blocksPerSecond) {
    gSpeedOfLight = blocksPerSecond > 0.0 && std::isfinite(blocksPerSecond) ? std::max(blocksPerSecond, kMinSpeedOfLight) : 0.0;
    changed();
}
double speedOfLight() { return gSpeedOfLight; }
bool enabled() { return gSpeedOfLight > 0.0; }
void setBeaming(double strength) {
    gBeaming = std::clamp(strength, 0.0, 1.0);
    changed();
}
double beaming() { return gBeaming; }

double gammaOf(double beta) {
    const double b = std::min(std::abs(beta), kMaxBeta);
    return 1.0 / std::sqrt((1.0 - b) * (1.0 + b));  // (1 - b * b would lose the digits that matter near 1)
}
double momentumFor(double beta) { return std::min(std::abs(beta), kMaxBeta) * gammaOf(beta); }
double gammaOfVelocity(const Vec& v, double c) { return c > 0.0 ? gammaOf(length(v) / c) : 1.0; }
double coordinateFactor(const Vec& w, double c) { return c > 0.0 ? 1.0 / std::sqrt(1.0 + dot(w, w) / (c * c)) : 1.0; }
Vec carriedVelocity(const Vec& beta, const Vec& own) {  // (the boost of the four-vector (gamma', own) by the velocity beta)
    const Vec b = clampBeta(beta);
    const double g = gammaOf(length(b)), e = std::sqrt(1.0 + dot(own, own));
    const Vec u = scaled(b, g);
    const double along = dot(u, own), k = along / (g + 1.0) + e, whole = g * e + along;
    return {(own[0] + u[0] * k) / whole, (own[1] + u[1] * k) / whole, (own[2] + u[2] * k) / whole};
}
double jumpMomentum(double power, double gravity, double drag, double sideways) {
    if (!enabled() || power <= 0.0 || gravity <= 0.0) return power;
    const double c = gSpeedOfLight / 20.0;
    const auto height = [&](double w, bool slow) {  // of the jump: the game's own steps
        double top = 0.0, across = sideways;
        for (int i = 0; i < 2000 && w > 0.0; ++i) {
            top += slow ? w / std::sqrt(1.0 + (w * w + across * across) / (c * c)) : w;
            w = (w - gravity) * drag;
            across *= slow ? 1.0 - 0.09 / std::sqrt(1.0 + (w * w + across * across) / (c * c)) : 0.91;
        }
        return top;
    };
    const double wanted = height(power, false);
    double low = power, high = power;
    while (height(high, true) < wanted && high < 1.0e4) high *= 2.0;
    for (int i = 0; i < 40; ++i) {
        const double middle = 0.5 * (low + high);
        (height(middle, true) < wanted ? low : high) = middle;
    }
    return high;
}
double coordinateFactorPerTick(double wx, double wy, double wz) { return coordinateFactor({wx * 20.0, wy * 20.0, wz * 20.0}, gSpeedOfLight); }
double keptOfTick(double keep, double wx, double wy, double wz) { return enabled() ? 1.0 - (1.0 - keep) * coordinateFactorPerTick(wx, wy, wz) : keep; }
Vec wayOfTick(double wx, double wy, double wz, bool rests) {
    if (!enabled()) return {wx, wy, wz};
    const double factor = coordinateFactorPerTick(wx, rests && wy < 0.0 ? 0.0 : wy, wz);
    return {wx * factor, wy * factor, wz * factor};
}

Vec apparentPosition(const Vec& p, const Vec& beta) {
    const double g = gammaOf(length(beta)), r = length(p);
    if (r <= 0.0) return p;
    const Vec u = scaled(clampBeta(beta), g), n = scaled(p, 1.0 / r);
    return scaled(boosted(u, g, n), r * stretch(u, g, n));
}

Vec worldDirection(const Vec& apparent, const Vec& beta) {
    const double g = gammaOf(length(beta)), l = length(apparent);
    return l > 0.0 ? boosted(scaled(clampBeta(beta), -g), g, scaled(apparent, 1.0 / l)) : apparent;
}

int cutsOfEdge(const Vec& a, const Vec& b) {  // (the same sum as cuts() of the shader)
    const Vec beta = observer(), middle = {0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2])}, along = {b[0] - a[0], b[1] - a[1], b[2] - a[2]};
    const double g = gammaOf(length(beta));
    const Vec u = scaled(beta, g);
    double least = 1.0e30, bend = 0.0;
    for (const Vec& p : {a, b, middle}) {
        const Vec n = scaled(p, 1.0 / std::max(length(p), 1.0e-6));
        least = std::min(least, stretch(u, g, n));
        bend = std::max(bend, std::sqrt(crossSquared(u, n)));
    }
    return static_cast<int>(std::clamp(std::ceil(20.0 * std::sqrt(bend) / std::max(least, 0.25) * length(along) / std::max(length(middle), 0.05)), 1.0, 64.0));
}

bool staysStraight(const Vec& centre, double radius, double nearest, double longest) {
    const Vec beta = observer();
    const double b = length(beta);
    if (b < 1.0e-9) return true;
    const double g = gammaOf(b), size = b * g, far = length(centre);
    // The directions of the points make up a cone round the centre's: from `from` to `to`, as angles to the way the observer moves.
    double from = 0.0, to = std::numbers::pi;
    if (far > radius) {
        const double middle = std::acos(std::clamp(dot(centre, beta) / (far * b), -1.0, 1.0)), half = std::asin(radius / far);
        from = std::max(0.0, middle - half);
        to = std::min(std::numbers::pi, middle + half);
    }
    const double least = g + size * std::cos(to), across = from <= std::numbers::pi / 2 && to >= std::numbers::pi / 2 ? 1.0 : std::max(std::sin(from), std::sin(to));
    // (a hair under one: the card works with fewer digits)
    return 20.0 * std::sqrt(size * across) / std::max(least, 0.25) * longest / std::max(nearest, 0.05) < 0.99;
}

double dopplerFactor(const Vec& p, const Vec& beta) { return dopplerFactor(p, beta, {0.0, 0.0, 0.0}); }
double dopplerFactor(const Vec& p, const Vec& beta, const Vec& sourceBeta) {
    const double r = length(p);
    if (r <= 0.0) return 1.0;
    const Vec n = scaled(p, 1.0 / r);
    const double g = gammaOf(length(beta)), gs = gammaOf(length(sourceBeta));
    return stretch(scaled(clampBeta(beta), g), g, n) / stretch(scaled(clampBeta(sourceBeta), gs), gs, n);
}

std::array<double, 3> seenColor(const std::array<double, 3>& linear, double glow, double kelvin, double d, double beamingStrength) {
    const Matrix m = eye().seen(d);
    const std::array<double, 3> hot = eye().glow(kelvin * d);
    const double shown = std::pow(d, 5.0 * (beamingStrength - 1.0));
    std::array<double, 3> out{};
    double white = 0.0;
    for (std::size_t i = 0; i < 3; ++i) {
        out[i] = (m[i][0] * linear[0] + m[i][1] * linear[1] + m[i][2] * linear[2] + glow * hot[i]) * shown;
        white = std::max(white, (m[i][0] + m[i][1] + m[i][2]) * shown);
    }
    fitToScreen(out, white);
    return out;
}

const std::vector<float>& eyeTable() {
    static std::vector<float> table;
    static double madeFor = -1.0;
    if (madeFor == gInvisible) return table;
    madeFor = gInvisible;
    table.assign(static_cast<std::size_t>(kEyeColumns) * kEyeRows * 3, 0.0f);
    // The sun's face is as bright to the eye as that of the black body of its temperature; the moon is counted next to itself at rest.
    const auto brightness = [](const std::array<double, 3>& v) { return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
    const std::array<double, 3> sunHere = eye().shifted(1.0, realsky::sunlight), moonHere = eye().shifted(1.0, realsky::moonlight);
    const double face = brightness(eye().glow(5772.0)) / brightness(sunHere);
    // The Milky Way is counted as the black bodies are: next to a white wall in the sun.
    const double wall = brightness(sunHere) / std::numbers::pi;
    constexpr std::size_t galaxy = kEyeRows - realsky::kSpectra;
    for (int x = 0; x < kEyeColumns; ++x) {
        const double d = std::exp2(x / 100.0 - 2.0);
        // (past two octaves up there is nothing left of the visible, and without the guess nothing at all)
        const Matrix m = d < 4.0 || gInvisible > 0.0 ? eye().seen(d) : Matrix{};
        const std::array<double, 3> hot = eye().glow(288.0 * d);
        const std::array<double, 3> sun = eye().shifted(d, realsky::sunlight), moon = eye().shifted(d, realsky::moonlight);
        std::array<std::array<double, 3>, realsky::kSpectra> far{};
        for (std::size_t k = 0; k < far.size(); ++k) far[k] = eye().shifted(d, [k](double w) { return realsky::galaxyLight(k, w); });
        for (std::size_t i = 0; i < 3; ++i) {
            for (std::size_t row = 0; row < kEyeRows; ++row) {
                table[(row * static_cast<std::size_t>(kEyeColumns) + static_cast<std::size_t>(x)) * 3 + i] =
                    static_cast<float>(row < 3 ? m[i][row] : row == 3 ? hot[i] : row == 4 ? sun[i] * face : row == 5 ? moon[i] / moonHere[i] : far[row - galaxy][i] / wall);
            }
        }
    }
    return table;
}
void setInvisible(double share) {
    gInvisible = std::clamp(share, 0.0, 1.0);
    changed();
}
double invisible() { return gInvisible; }

const FrameState& frame() { return gFrame; }

void setObserver(const Vec& beta) {
    gFrame.beta = clampBeta(beta);
    const double g = gammaOf(length(gFrame.beta));
    gFrame.gamma = static_cast<float>(g);
    for (std::size_t i = 0; i < 3; ++i) gFrame.momentum[i] = static_cast<float>(gFrame.beta[i] * g);
    changed();
}
Vec observer() { return gFrame.beta; }

void setSource(const Vec& beta, const Vec& middle) {
    const Vec b = clampBeta(beta);
    const double g = gammaOf(length(b));
    gFrame.sourceGamma = static_cast<float>(g);
    for (std::size_t i = 0; i < 3; ++i) {
        gFrame.sourceBeta[i] = static_cast<float>(b[i]);
        gFrame.sourceMomentum[i] = static_cast<float>(b[i] * g);
    }
    for (std::size_t i = 0; i < 3; ++i) gFrame.sourceMiddle[i] = static_cast<float>(middle[i]);
    gFrame.sourceDistance = static_cast<float>(length(middle));
    changed();
}
void clearSource() {
    if (gFrame.sourceDistance < 0.0f) return;
    gFrame.sourceBeta = gFrame.sourceMomentum = {};
    gFrame.sourceGamma = 1.0f;
    gFrame.sourceDistance = -1.0f;
    changed();
}
WithoutSource::~WithoutSource() {
    if (saved_.sourceDistance < 0.0f) return;
    gFrame.sourceBeta = saved_.sourceBeta;
    gFrame.sourceMomentum = saved_.sourceMomentum;
    gFrame.sourceMiddle = saved_.sourceMiddle;
    gFrame.sourceGamma = saved_.sourceGamma;
    gFrame.sourceDistance = saved_.sourceDistance;
    changed();
}
bool suspended() { return gSuspended > 0; }
Suspend::Suspend() : saved_(gFrame) {
    ++gSuspended;
    const unsigned revision = gFrame.revision;
    gFrame = {};
    gFrame.revision = revision + 1;
}
Suspend::~Suspend() {
    --gSuspended;
    const unsigned revision = gFrame.revision;
    gFrame = saved_;
    gFrame.revision = revision + 1;
}

std::string tessControlShader() { return std::string("#version 400 core\n") + kBoostLibrary + kTessControl; }
std::string tessEvaluationShader(bool endPortal) {
    return std::string("#version 400 core\n") + (endPortal ? "#define END_PORTAL\n" : "") + kBoostLibrary + kVertexLibrary + kTessEvaluation;
}

std::string expandShader(const char* source, bool vertex, bool tessellated) {
    constexpr const char* kMarker = "//#relativity";
    std::string text = source;
    const std::size_t at = text.find(kMarker);
    if (at == std::string::npos) return text;
    const std::size_t end = text.find('\n', at);
    const auto marked = [&](const char* marker) { return text.compare(at, std::strlen(marker), marker) == 0; };
    const bool sky = marked("//#relativity-sky"), moved = marked("//#relativity-moved"), parts = moved || marked("//#relativity-parts");
    std::string library;
    if (!enabled()) {
        library = vertex ? "#define REL_POSITION(p) (p)\n#define REL_MODEL(p) (p)" : "#define REL_TEXEL(uv, size)\n#define REL_FLOW(uv, flow, place)\n#define REL_COLOR(c) (c)\n#define REL_HAZE(c) (c)\n#define REL_FOGGED(c, haze, fog) mix(c, haze, fog)\n#define REL_SKY(d) (d)\n#define REL_SKY_COLOR(c, d) (c)\n#define REL_REAL_SKY false\n#define REL_HEAVEN(w, dark, d) vec3(0.0)\n#define REL_SKY_ALL(c, sun, moon, heaven, d) ((c) + (moon))";
    } else if (vertex) {
        library = (tessellated ? std::string("#define REL_POSITION(p) (p)\n") : std::string(kBoostLibrary) + kVertexLibrary + (parts ? kPartsVertexLibrary : "")) + kModelLibrary + (moved ? kMovedMotion : parts ? kCornerMotion : "");
    } else {
        library = std::string(kBoostLibrary) + kFragmentLibrary + (sky ? std::string(kSkyLibrary) : std::string(kFragmentVarying) + (parts ? kPartsMotion : kOneMotion) + kFragmentColors);
    }
    text.replace(at, (end == std::string::npos ? text.size() : end) - at, library);
    return text;
}

}  // namespace falcon::relativity
