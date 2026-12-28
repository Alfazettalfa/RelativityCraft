#include "falcon/util/relativity.hpp"

#include <algorithm>
#include <cmath>
#include <cstring>

namespace falcon::relativity {
namespace {

double gSpeedOfLight = 0.0;
double gBeaming = 1.0;
FrameState gFrame;
int gSuspended = 0;

// ---- the colour model ----
// A picture has three numbers a texel, not a spectrum, so one is made for it, out of what is known of real things:
//  * The light. Daylight is a black body of 6500 K (cut off below 300 nm, where the ozone takes it), torchlight one of 2200 K. A black body seen with the
//    Doppler factor d is exactly a black body of d times the temperature, brightness included.
//  * The surface. Its reflectance is the texel's red, green and blue at the wavelengths the three stand for, with straight lines between them. Beyond them:
//    leaves and grass are bright in the near infrared (the "red edge" at 700 nm), everything darkens towards 3000 nm, and only snow-like whites reflect
//    ultraviolet. It is read at the wavelength the light had when it left.
//  * The heat. Everything glows as a black body of its own temperature, 288 K, in the far infrared; from a Doppler factor of 4 on that is visible light, by
//    day and by night. (kSunlit is how bright a white wall in the sun is next to the face of the sun.)
//  * The sky. Its light is scattered by the air, by as much as its own red and blue say (at most Rayleigh's fourth power of the wavelength): the
//    ultraviolet sky is bright, the infrared one black but for the heat of the air (250 K).
constexpr double kRed = 612.0, kGreen = 549.0, kBlue = 465.0;     // nm
constexpr double kPlanck = 14387768.775;                            // hc / k, nm K
constexpr double kDaylight = 6500.0, kTorch = 2200.0, kGround = 288.0, kAir = 250.0, kSunlit = 1.0e-5;

double planckRatio(double wavelength, double d, double kelvin) {  // how much brighter at this wavelength the black body is, for being seen with d
    const double x = kPlanck / kelvin / wavelength;
    return std::expm1(x) / std::expm1(x / d);
}
double heat(double wavelength, double d, double kelvin) {  // the glow, against a sunlit white
    return std::expm1(kPlanck / kDaylight / wavelength) / std::expm1(std::min(kPlanck / kelvin / wavelength / d, 700.0)) / kSunlit;
}
double smooth(double a, double b, double x) {
    const double t = std::clamp((x - a) / (b - a), 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
}
double ozone(double wavelength) { return smooth(290.0, 330.0, wavelength); }

double reflectance(const std::array<double, 3>& c, double wavelength) {
    const double most = std::max(c[0], c[2]), least = std::min({c[0], c[1], c[2]});
    if (wavelength <= kBlue) {
        const double snow = std::clamp((least - 0.6) / 0.3, 0.0, 1.0);
        const double ultraviolet = std::min(c[2], 0.05) * (1.0 - snow) + c[2] * snow;
        return c[2] + (ultraviolet - c[2]) * (1.0 - smooth(320.0, 400.0, wavelength));
    }
    if (wavelength >= kRed) {
        const double leaf = std::clamp((c[1] - most) / std::max(c[1], 1.0e-4) * 2.5, 0.0, 1.0);
        const double near = c[0] + (std::max(c[0], 0.5) - c[0]) * leaf * smooth(680.0, 750.0, wavelength);
        return near + (std::min(near, 0.08) - near) * smooth(1300.0, 3000.0, wavelength);
    }
    if (wavelength < kGreen) return c[2] + (c[1] - c[2]) * (wavelength - kBlue) / (kGreen - kBlue);
    return c[1] + (c[0] - c[1]) * (wavelength - kGreen) / (kRed - kGreen);
}

void fitToScreen(std::array<double, 3>& c) {  // (too bright to show: the hue is kept)
    const double top = std::max({c[0], c[1], c[2]});
    if (top > 1.0) {
        for (double& v : c) v /= top;
    }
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
uniform float uRelDistance;  // the distance its delay was worked out for (below 0: at rest)
out vec3 vRelSeen;           // where the point is seen: the fragment takes the observer's Doppler factor from the direction
out float vRelSent;          // the source's part of it
vec3 relPosition(vec3 p) {
    vRelSent = 1.0;
    bool moving = uRelDistance >= 0.0 && dot(uRelSource, uRelSource) > 0.0;
    if (moving) {
        // The object was put where it was when the light of its middle left; the light of this corner left a little earlier or later: |p + s t| = R - t.
        float far = length(p);
        float a = 1.0 / (uRelSourceMomentum.w * uRelSourceMomentum.w), b = uRelDistance + dot(p, uRelSource), c = (uRelDistance - far) * (uRelDistance + far);
        p += uRelSource * (c / (b + sqrt(max(b * b - a * c, 0.0))));
    }
    float r = length(p);
    if (r < 1.0e-6) { vRelSeen = p; return p; }
    vec3 n = p / r;
    if (moving) vRelSent = 1.0 / relStretch(uRelSourceMomentum.xyz, uRelSourceMomentum.w, n);
    vRelSeen = relBoosted(uRelMomentum, uRelGamma, n) * r;
    return vRelSeen;
}
#define REL_POSITION(p) relPosition(p)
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

constexpr char kFragmentLibrary[] = R"(
uniform vec3 uRelMomentum;
uniform float uRelGamma;
uniform float uRelBeaming;
uniform float uRelBlockShare;
const vec3 kRelWave = vec3(612.0, 549.0, 465.0);
vec3 relPlanck(float kelvin, float d) {  // planckRatio
    vec3 x = vec3(14387768.775 / kelvin) / kRelWave;
    return (exp(x) - 1.0) / (exp(min(x / d, vec3(80.0))) - 1.0);
}
vec3 relHeat(float kelvin, float d) {
    vec3 x = vec3(14387768.775 / kelvin / d) / kRelWave;
    return (exp(vec3(2213.5029) / kRelWave) - 1.0) / (exp(min(x, vec3(80.0))) - 1.0) * 1.0e5;
}
vec3 relReflectance(vec3 c, float d) {
    vec3 from = kRelWave * d;
    vec3 seen = mix(mix(vec3(c.b), vec3(c.g), clamp((from - 465.0) / 84.0, 0.0, 1.0)), vec3(c.r), clamp((from - 549.0) / 63.0, 0.0, 1.0));
    if (d < 1.0) {
        float ultraviolet = mix(min(c.b, 0.05), c.b, clamp((min(c.r, min(c.g, c.b)) - 0.6) / 0.3, 0.0, 1.0));
        return mix(seen, vec3(ultraviolet), 1.0 - smoothstep(vec3(320.0), vec3(400.0), from));
    }
    float leaf = clamp((c.g - max(c.r, c.b)) / max(c.g, 1.0e-4) * 2.5, 0.0, 1.0);
    vec3 near = mix(seen, max(seen, vec3(max(c.r, 0.5))), leaf * smoothstep(vec3(680.0), vec3(750.0), from));
    return mix(near, min(near, vec3(0.08)), smoothstep(vec3(1300.0), vec3(3000.0), from));
}
vec3 relShown(vec3 c, float d) {
    c *= pow(relPlanck(6500.0, d).g, uRelBeaming - 1.0);
    float top = max(c.r, max(c.g, c.b));
    if (top > 1.0) c /= top;  // (too bright to show: the hue is kept)
    return pow(c, vec3(1.0 / 2.2));
}
vec3 relLinear(vec3 shown) { return pow(max(shown, vec3(0.0)), vec3(2.2)); }
// albedo, the light and its sky part: as shown (the game multiplies those).
vec3 relSurface(vec3 albedo, vec3 light, vec3 sky, float d) {
    if (abs(d - 1.0) < 1.0e-5) return albedo * light;
    vec3 all = relLinear(light), day = min(relLinear(sky), all);
    vec3 body = relReflectance(relLinear(albedo), d);
    vec3 falls = day * relPlanck(6500.0, d) * smoothstep(vec3(290.0), vec3(330.0), kRelWave * d) + (all - day) * relPlanck(2200.0, d);
    return relShown(body * falls + (1.0 - body) * relHeat(288.0, d), d);
}
vec3 relHaze(vec3 shown, vec3 disc, float d) {
    if (abs(d - 1.0) < 1.0e-5) return shown + disc;
    vec3 c = relLinear(shown), from = kRelWave * d;
    vec3 seen = mix(mix(vec3(c.b), vec3(c.g), clamp((from - 465.0) / 84.0, 0.0, 1.0)), vec3(c.r), clamp((from - 549.0) / 63.0, 0.0, 1.0));
    float power = clamp(log(max(c.r, 1.0e-4) / max(c.b, 1.0e-4)) / log(465.0 / 612.0), 0.0, 4.0);
    seen *= pow(min(from, vec3(465.0)) / 465.0, vec3(-power)) * pow(max(from, vec3(612.0)) / 612.0, vec3(-power));
    vec3 day = relPlanck(6500.0, d) * smoothstep(vec3(290.0), vec3(330.0), from);
    float full = max(disc.r, max(disc.g, disc.b));  // (the face of the sun is far brighter than the white it is shown as)
    vec3 bright = relLinear(disc) * (1.0 + 1.0e5 * smoothstep(0.9, 1.0, full));
    return relShown((seen + bright) * day + relHeat(250.0, d) * 0.8, d);
}
)";
constexpr char kFragmentVarying[] = R"(
in vec3 vRelSeen;
in float vRelSent;
float relD() {
    float r = length(vRelSeen);
    return r < 1.0e-6 ? 1.0 : vRelSent / relStretch(-uRelMomentum, uRelGamma, vRelSeen / r);
}
#define REL_SURFACE(a, l, s) relSurface(a, l, s, relD())
#define REL_SKY_PART(l) ((l) * pow(1.0 - uRelBlockShare, 1.0 / 2.2))
#define REL_COLOR(c) relSurface(c, vec3(1.0), REL_SKY_PART(vec3(1.0)), relD())
#define REL_HAZE(c) relHaze(c, vec3(0.0), relD())
)";
constexpr char kSkyLibrary[] = R"(
#define REL_SKY(d) relBoosted(-uRelMomentum, uRelGamma, d)
#define REL_SKY_COLOR(c, disc, d) relHaze(c, disc, 1.0 / relStretch(-uRelMomentum, uRelGamma, d))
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
double coordinateFactorPerTick(double wx, double wy, double wz) { return coordinateFactor({wx * 20.0, wy * 20.0, wz * 20.0}, gSpeedOfLight); }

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

double dopplerFactor(const Vec& p, const Vec& beta) { return dopplerFactor(p, beta, {0.0, 0.0, 0.0}); }
double dopplerFactor(const Vec& p, const Vec& beta, const Vec& sourceBeta) {
    const double r = length(p);
    if (r <= 0.0) return 1.0;
    const Vec n = scaled(p, 1.0 / r);
    const double g = gammaOf(length(beta)), gs = gammaOf(length(sourceBeta));
    return stretch(scaled(clampBeta(beta), g), g, n) / stretch(scaled(clampBeta(sourceBeta), gs), gs, n);
}

std::array<double, 3> surfaceColor(const std::array<double, 3>& albedo, const std::array<double, 3>& skyLight, const std::array<double, 3>& blockLight, double d,
                                   double beamingStrength) {
    const double waves[3] = {kRed, kGreen, kBlue};
    const double exposure = std::pow(planckRatio(kGreen, d, kDaylight), beamingStrength - 1.0);
    std::array<double, 3> out{};
    for (std::size_t i = 0; i < 3; ++i) {
        const double from = waves[i] * d, body = reflectance(albedo, from);
        const double falls = skyLight[i] * planckRatio(waves[i], d, kDaylight) * ozone(from) + blockLight[i] * planckRatio(waves[i], d, kTorch);
        out[i] = (body * falls + (1.0 - body) * heat(waves[i], d, kGround)) * exposure;
    }
    fitToScreen(out);
    return out;
}
std::array<double, 3> shiftedColor(const std::array<double, 3>& linear, double d, double beamingStrength) {
    return surfaceColor(linear, {1.0, 1.0, 1.0}, {0.0, 0.0, 0.0}, d, beamingStrength);
}
std::array<double, 3> skyColor(const std::array<double, 3>& linear, double d, double beamingStrength) {
    const double waves[3] = {kRed, kGreen, kBlue};
    const double exposure = std::pow(planckRatio(kGreen, d, kDaylight), beamingStrength - 1.0);
    const double power = std::clamp(std::log(std::max(linear[0], 1.0e-4) / std::max(linear[2], 1.0e-4)) / std::log(kBlue / kRed), 0.0, 4.0);
    std::array<double, 3> out{};
    for (std::size_t i = 0; i < 3; ++i) {
        const double from = waves[i] * d;
        double seen = from <= kBlue    ? linear[2] * std::pow(from / kBlue, -power)
                      : from >= kRed   ? linear[0] * std::pow(from / kRed, -power)
                      : from < kGreen ? linear[2] + (linear[1] - linear[2]) * (from - kBlue) / (kGreen - kBlue)
                                      : linear[1] + (linear[0] - linear[1]) * (from - kGreen) / (kRed - kGreen);
        out[i] = (seen * planckRatio(waves[i], d, kDaylight) * ozone(from) + heat(waves[i], d, kAir) * 0.8) * exposure;
    }
    fitToScreen(out);
    return out;
}

const FrameState& frame() { return gFrame; }

void setObserver(const Vec& beta) {
    gFrame.beta = clampBeta(beta);
    const double g = gammaOf(length(gFrame.beta));
    gFrame.gamma = static_cast<float>(g);
    for (std::size_t i = 0; i < 3; ++i) gFrame.momentum[i] = static_cast<float>(gFrame.beta[i] * g);
    changed();
}
Vec observer() { return gFrame.beta; }

void setSource(const Vec& beta, double distance) {
    const Vec b = clampBeta(beta);
    const double g = gammaOf(length(b));
    gFrame.sourceGamma = static_cast<float>(g);
    for (std::size_t i = 0; i < 3; ++i) {
        gFrame.sourceBeta[i] = static_cast<float>(b[i]);
        gFrame.sourceMomentum[i] = static_cast<float>(b[i] * g);
    }
    gFrame.sourceDistance = static_cast<float>(distance);
    changed();
}
void clearSource() {
    if (gFrame.sourceDistance < 0.0f && gFrame.blockShare == 0.0f) return;
    gFrame.sourceBeta = gFrame.sourceMomentum = {};
    gFrame.sourceGamma = 1.0f;
    gFrame.sourceDistance = -1.0f;
    gFrame.blockShare = 0.0f;
    changed();
}
void setBlockShare(float share) {
    if (gFrame.blockShare == share) return;
    gFrame.blockShare = share;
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
    const bool sky = text.compare(at, std::strlen("//#relativity-sky"), "//#relativity-sky") == 0;
    std::string library;
    if (!enabled()) {
        library = vertex ? "#define REL_POSITION(p) (p)\n#define REL_MODEL(p) (p)" : "#define REL_SURFACE(a, l, s) ((a) * (l))\n#define REL_COLOR(c) (c)\n#define REL_SKY_PART(l) (l)\n#define REL_HAZE(c) (c)\n#define REL_SKY(d) (d)\n#define REL_SKY_COLOR(c, disc, d) ((c) + (disc))";
    } else if (vertex) {
        library = (tessellated ? std::string("#define REL_POSITION(p) (p)\n") : std::string(kBoostLibrary) + kVertexLibrary) + kModelLibrary;
    } else {
        library = std::string(kBoostLibrary) + kFragmentLibrary + (sky ? kSkyLibrary : kFragmentVarying);
    }
    text.replace(at, (end == std::string::npos ? text.size() : end) - at, library);
    return text;
}

}  // namespace falcon::relativity
