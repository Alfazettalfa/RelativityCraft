#include "falcon/util/real_sky.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <random>
#include <thread>

namespace falcon::realsky {
namespace {

constexpr double kPi = 3.14159265358979323846;
constexpr double kPlanck = 14387768.775;  // hc / k, nm K

double planck(double nanometres, double kelvin) { return std::pow(550.0 / nanometres, 5.0) / std::expm1(std::min(kPlanck / (nanometres * kelvin), 700.0)); }

double between(const std::vector<float>& table, double at) {
    const double x = std::clamp(at, 0.0, static_cast<double>(table.size() - 1));
    const auto i = std::min(static_cast<std::size_t>(x), table.size() - 2);
    const double part = x - static_cast<double>(i);
    return static_cast<double>(table[i]) * (1.0 - part) + static_cast<double>(table[i + 1]) * part;
}

// Clouds: noise of the size of a unit, 0 on the mean and about 1 strong.
double lattice(int x, int y, int z) {
    std::uint32_t h = static_cast<std::uint32_t>(x) * 374761393u + static_cast<std::uint32_t>(y) * 668265263u + static_cast<std::uint32_t>(z) * 2147483647u + 97u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return static_cast<double>((h ^ (h >> 16)) & 0xFFFFFFu) / 8388607.5 - 1.0;
}
double clouds(double x, double y, double z) {
    const double fx = std::floor(x), fy = std::floor(y), fz = std::floor(z);
    const int ix = static_cast<int>(fx), iy = static_cast<int>(fy), iz = static_cast<int>(fz);
    const auto soft = [](double t) { return t * t * (3.0 - 2.0 * t); };
    const double u = soft(x - fx), v = soft(y - fy), w = soft(z - fz);
    const auto mix = [](double a, double b, double t) { return a + (b - a) * t; };
    const auto plane = [&](int k) { return mix(mix(lattice(ix, iy, k), lattice(ix + 1, iy, k), u), mix(lattice(ix, iy + 1, k), lattice(ix + 1, iy + 1, k), u), v); };
    return mix(plane(iz), plane(iz + 1), w) * 1.9;
}
double fractal(double x, double y, double z, int octaves) {
    double sum = 0.0, much = 0.5, all = 0.0;
    for (int i = 0; i < octaves; ++i) {
        sum += much * clouds(x, y, z);
        all += much * much;
        much *= 0.62;
        x = x * 2.03 + 11.7, y = y * 2.03 + 5.3, z = z * 2.03 + 7.9;
    }
    return sum / std::sqrt(all);
}

// The stars by kind: how much of the green light round the sun is theirs, how hot they are, how far they keep to the plane of the galaxy (kpc) and how fast there are fewer of them outwards.
struct Kind {
    double light, kelvin, thick, wide;
    bool young;
};
constexpr std::array<Kind, 5> kKinds = {{
    {0.16, 15000.0, 0.06, 3.2, true},   // O and B: few, blue, short-lived, where the gas is
    {0.27, 8200.0, 0.13, 2.8, true},    // A and early F
    {0.20, 5800.0, 0.30, 2.6, false},   // F, G and early K dwarfs, like the sun
    {0.32, 4400.0, 0.30, 2.6, false},   // K giants: old, large and yellow, most of the light in the end
    {0.05, 3300.0, 0.35, 2.6, false},   // M: giants, and the red dwarfs that are most of all stars and give next to nothing
}};
constexpr double kSunFrom = 8.2, kSunOver = 0.02;  // kpc: from the middle, and over the plane

}  // namespace

double sunlight(double nm) {
    const std::vector<float>& table = measuredSunlight();
    const double first = 205.0, last = first + 5.0 * static_cast<double>(table.size() - 1);
    if (nm < 100.0) return 0.0;                                                                          // (the corona: nothing next to the rest)
    if (nm < first) return static_cast<double>(table.front()) * planck(nm, 4700.0) / planck(first, 4700.0);  // (the coolest layer of the sun is seen there)
    if (nm > last) return static_cast<double>(table.back()) * planck(nm, 5400.0) / planck(last, 5400.0);
    return between(table, (nm - first) / 5.0);
}

double moonlight(double nm) { return sunlight(nm) * between(measuredMoon(), (nm - 300.0) / 25.0); }

std::array<double, 3> direction(double right, double up) {
    const double since = right - 0.5 * kPi;  // (the sun at midsummer: six hours)
    return {std::cos(up) * std::sin(since), std::cos(up) * std::cos(since), -std::sin(up)};
}

std::array<double, 9> toGalaxy() {
    // The poles and the middle of the galaxy (J2000).
    const auto pole = direction(192.85948 / 180.0 * kPi, 27.12825 / 180.0 * kPi), middle = direction(266.40499 / 180.0 * kPi, -28.93617 / 180.0 * kPi);
    const std::array<double, 3> aside = {pole[1] * middle[2] - pole[2] * middle[1], pole[2] * middle[0] - pole[0] * middle[2], pole[0] * middle[1] - pole[1] * middle[0]};  // (longitude 90 degrees)
    return {middle[0], middle[1], middle[2], aside[0], aside[1], aside[2], pole[0], pole[1], pole[2]};
}

MilkyWay milkyWay(int width, int height) {
    MilkyWay sky;
    sky.width = width;
    sky.height = height;
    sky.rgba.assign(static_cast<std::size_t>(width) * static_cast<std::size_t>(height) * 4, 0.0f);
    const auto row = [&](int y) {
        const double b = ((y + 0.5) / height - 0.5) * kPi;
        for (int x = 0; x < width; ++x) {
            const double l = ((x + 0.5) / width - 0.5) * 2.0 * kPi;
            const double dx = std::cos(b) * std::cos(l), dy = std::cos(b) * std::sin(l), dz = std::sin(b);
            std::array<double, 4> light{};
            double thick = 0.0;  // of the dust on the way, for green light
            double r = 0.03, step = 0.03;
            while (r < 24.0) {
                step = 0.03 + 0.055 * r;
                const double at = r + 0.5 * step, px = -kSunFrom + at * dx, py = at * dy, pz = kSunOver + at * dz;
                const double out = std::hypot(px, py), flat = std::abs(pz);
                if (flat > 3.0) break;
                // Dust: in clouds, close to the plane, more of it inwards.
                const double gas = flat < 0.7 ? std::exp(-(std::max(out, 3.2) - kSunFrom) / 4.5 - flat / 0.12) : 0.0;
                const double cloud = gas > 0.0 ? fractal(px * 2.6 + 3.1, py * 2.6 + 0.4, pz * 5.5, at < 2.5 ? 7 : 4) : 0.0;
                thick += 1.15 * step * gas * std::exp(1.9 * cloud - 1.35);
                const double turn = std::atan2(py, px), knots = gas > 0.02 ? std::exp(0.8 * clouds(px * 1.9 - 7.0, py * 1.9 + 2.0, pz * 3.0) - 0.3) : 0.75;
                const double arm = (1.0 + 0.75 * std::cos(2.0 * (turn - std::log(std::max(out, 0.5) / 4.0) / 0.21))) * knots;
                // The bar in the middle: old, yellow stars, and thick enough to bulge out of the plane.
                const double along = px * 0.89 + py * 0.45, aside = -px * 0.45 + py * 0.89;
                const double bulge = 21.0 * std::exp(-std::pow(std::sqrt(std::pow(along / 1.9, 2.0) + std::pow(aside / 0.9, 2.0) + std::pow(pz / 0.75, 2.0)), 1.3));
                for (const Kind& kind : kKinds) {
                    double much = kind.light * std::exp(-(std::max(out, 1.0) - kSunFrom) / kind.wide) * std::exp(-flat / kind.thick) * (kind.young ? arm * std::min(1.0, out / 3.0) : 1.0);
                    if (!kind.young && kind.kelvin < 5000.0) much += bulge * (kind.kelvin > 4000.0 ? 0.75 : 0.25);
                    // Through the dust, as the light of a cooler body.
                    const double seen = much * step * std::exp(-thick), inverse = 1.0 / kind.kelvin + thick * 550.0 / kPlanck;
                    std::size_t node = 0;
                    while (node < 2 && inverse > 1.0 / kNodes[node + 1]) ++node;
                    const double part = std::clamp((inverse - 1.0 / kNodes[node]) / (1.0 / kNodes[node + 1] - 1.0 / kNodes[node]), 0.0, 1.0);
                    light[node] += seen * (1.0 - part);
                    light[node + 1] += seen * part;
                }
                r += step;
            }
            for (std::size_t i = 0; i < 4; ++i) sky.rgba[(static_cast<std::size_t>(y) * static_cast<std::size_t>(width) + static_cast<std::size_t>(x)) * 4 + i] = static_cast<float>(light[i]);
        }
    };
    std::vector<std::thread> workers;
    const int hands = std::clamp(static_cast<int>(std::thread::hardware_concurrency()) / 2, 1, 12);
    for (int k = 0; k < hands; ++k) {
        workers.emplace_back([&, k] {
            for (int y = k; y < height; y += hands) row(y);
        });
    }
    for (std::thread& worker : workers) worker.join();
    std::vector<float> bright;
    bright.reserve(sky.rgba.size() / 4);
    for (std::size_t i = 0; i < sky.rgba.size(); i += 4) bright.push_back(sky.rgba[i] + sky.rgba[i + 1] + sky.rgba[i + 2] + sky.rgba[i + 3]);
    const std::size_t nearTop = bright.size() - 1 - bright.size() / 400;
    std::nth_element(bright.begin(), bright.begin() + static_cast<std::ptrdiff_t>(nearTop), bright.end());
    const float top = std::max(bright[nearTop], 1.0e-9f);
    for (float& v : sky.rgba) v /= top;
    return sky;
}

std::vector<Star> stars() {
    std::vector<Star> out;
    const std::vector<unsigned short>& table = brightStars();
    out.reserve(table.size() / 4 + 14000);
    for (std::size_t i = 0; i + 3 < table.size(); i += 4) {
        const auto d = direction(table[i] / 65536.0 * 2.0 * kPi, (table[i + 1] / 65535.0 - 0.5) * kPi);
        out.push_back({static_cast<float>(d[0]), static_cast<float>(d[1]), static_cast<float>(d[2]), static_cast<float>(std::pow(10.0, -0.4 * (table[i + 2] / 100.0 - 2.0))), static_cast<float>(table[i + 3])});
    }
    // Fainter ones, down to magnitude 8: three times as many a magnitude, most of them in the band.
    const MilkyWay band = milkyWay(128, 64);
    const std::array<double, 9> m = toGalaxy();
    std::mt19937 random(1610);
    std::uniform_real_distribution<double> unit(0.0, 1.0);
    std::normal_distribution<double> bell(0.0, 1.0);
    while (out.size() < table.size() / 4 + 14000) {
        const double z = 2.0 * unit(random) - 1.0, l = 2.0 * kPi * unit(random);
        const auto x = static_cast<std::size_t>(l / (2.0 * kPi) * 127.999), y = static_cast<std::size_t>((std::asin(z) / kPi + 0.5) * 63.999);
        const float* there = &band.rgba[(y * 128 + x) * 4];
        const double all = static_cast<double>(there[0] + there[1] + there[2] + there[3]);
        if (unit(random) > 0.12 + 0.88 * std::sqrt(std::min(all, 1.0))) continue;
        double pick = unit(random) * all;
        std::size_t node = 0;
        while (node < 3 && pick > static_cast<double>(there[node])) pick -= static_cast<double>(there[node++]);
        const double kelvin = kNodes[node] * std::exp(0.12 * bell(random)), magnitude = 8.0 + std::log10(unit(random) * (1.0 - 0.15) + 0.15) / 0.48;
        const double w = std::sqrt(1.0 - z * z), gx = w * std::cos(l - kPi), gy = w * std::sin(l - kPi), gz = z;
        out.push_back({static_cast<float>(m[0] * gx + m[3] * gy + m[6] * gz), static_cast<float>(m[1] * gx + m[4] * gy + m[7] * gz), static_cast<float>(m[2] * gx + m[5] * gy + m[8] * gz),
                       static_cast<float>(std::pow(10.0, -0.4 * magnitude)), static_cast<float>(kelvin)});
    }
    return out;
}

}  // namespace falcon::realsky
