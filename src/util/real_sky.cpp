#include "falcon/util/real_sky.hpp"

#include "falcon/assets/image.hpp"

#include <algorithm>
#include <bit>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <thread>
#include <utility>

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

// The file: "MWY2", how many pictures and how long each is; how many wavelengths, the first and how many to the octave, and the spectra; how many stars, and these; the pictures.
struct File {
    std::vector<std::vector<unsigned char>> pictures;
    double first = 1.0, perOctave = 1.0;
    std::vector<float> spectra;
    std::vector<unsigned short> stars;  // four for each
};
std::size_t number(std::size_t at, std::size_t bytes = 4) {
    std::size_t n = 0;
    for (std::size_t i = 0; i < bytes; ++i) n |= static_cast<std::size_t>(kMilkyWay[at + i]) << (8 * i);
    return n;
}
float real(std::size_t at) { return std::bit_cast<float>(static_cast<std::uint32_t>(number(at))); }
const File& file() {
    static const File* const read = [] {
        auto* f = new File;  // (never given back: another thread may still read it when the game ends)
        const std::size_t count = number(4);
        std::size_t at = 8 + 4 * count;
        const std::size_t waves = number(at);
        f->first = static_cast<double>(real(at + 4));
        f->perOctave = static_cast<double>(real(at + 8));
        at += 12;
        for (std::size_t i = 0; i < waves * kSpectra; ++i, at += 4) f->spectra.push_back(real(at));
        const std::size_t stars = number(at);
        at += 4;
        for (std::size_t i = 0; i < stars * 4; ++i, at += 2) f->stars.push_back(static_cast<unsigned short>(number(at, 2)));
        for (std::size_t i = 0; i < count; ++i) {
            const std::size_t size = number(8 + 4 * i);
            f->pictures.emplace_back(kMilkyWay + at, kMilkyWay + at + size);
            at += size;
        }
        return f;
    }();
    return *read;
}

// The smaller pictures: the mean of what the bytes stand for, and not of the bytes.
template <class Mean>
std::vector<std::vector<unsigned char>> smaller(std::vector<unsigned char> level, int width, int height, std::size_t channels, int widest, Mean&& mean) {
    std::vector<std::vector<unsigned char>> out;
    while (true) {
        std::vector<unsigned char> half;
        if (width >= 2 && height >= 2) {
            const std::size_t row = static_cast<std::size_t>(width) * channels;
            half.reserve(level.size() / 4);
            for (std::size_t y = 0; y + 1 < static_cast<std::size_t>(height); y += 2) {
                const unsigned char* a = &level[y * row];
                for (std::size_t x = 0; x + channels < row; x += 2 * channels) {
                    for (std::size_t k = 0; k < channels; ++k) half.push_back(mean(k, a[x + k], a[x + channels + k], a[row + x + k], a[row + x + channels + k]));
                }
            }
        }
        if (width <= widest) out.push_back(std::move(level));
        if (half.empty()) return out;
        level = std::move(half);
        width /= 2;
        height /= 2;
    }
}

}  // namespace

double galaxyLight(std::size_t which, double nm) {
    const File& f = file();
    const std::size_t waves = f.spectra.size() / kSpectra;
    const double at = std::log2(nm / 1000.0 / f.first) * f.perOctave;
    if (nm < 91.2 || at > static_cast<double>(waves - 1)) return 0.0;  // (hydrogen lets nothing through that is shorter than that)
    const auto i = static_cast<std::size_t>(std::clamp(at, 0.0, static_cast<double>(waves) - 1.001));
    const double part = std::max(0.0, at - static_cast<double>(i)), a = static_cast<double>(f.spectra[which * waves + i]), b = static_cast<double>(f.spectra[which * waves + i + 1]);
    return 1.0e-9 * (a * (1.0 - part) + b * part);
}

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

MilkyWay milkyWay(int widest) {
    MilkyWay sky;
    const auto& files = file().pictures;
    std::vector<std::optional<Image>> pictures(files.size());
    std::vector<std::thread> workers;
    for (std::size_t i = 0; i < files.size(); ++i) workers.emplace_back([&pictures, &files, i] { pictures[i] = decodePng(files[i]); });
    for (std::thread& worker : workers) worker.join();
    for (const auto& picture : pictures) {
        if (!picture || picture->empty()) return sky;
    }
    const std::size_t strips = pictures.size() - 2;
    const Image &kinds = *pictures[strips], &dust = *pictures[strips + 1];
    if (kinds.rgba.size() != dust.rgba.size()) return sky;
    sky.kindsWidth = kinds.width;
    sky.kindsHeight = kinds.height;
    std::vector<unsigned char> both = kinds.rgba;
    for (std::size_t i = 0; i < both.size(); i += 4) both[i + 3] = dust.rgba[i];
    std::array<float, 256> cube{}, power{};
    for (std::size_t b = 0; b < 256; ++b) {
        cube[b] = static_cast<float>(b * b * b);
        power[b] = std::exp2(static_cast<float>(b) * static_cast<float>(kDustOctaves / 255.0));
    }
    sky.kinds = smaller(std::move(both), kinds.width, kinds.height, 4, kinds.width, [&](std::size_t k, unsigned char a, unsigned char b, unsigned char c, unsigned char d) {
        if (k < 3) return static_cast<unsigned char>((a + b + c + d + 2) / 4);
        return static_cast<unsigned char>(std::log2(0.25f * (power[a] + power[b] + power[c] + power[d])) * static_cast<float>(255.0 / kDustOctaves) + 0.5f);
    });
    int height = 0;
    std::vector<unsigned char> light;
    light.reserve(pictures.front()->rgba.size() / 4 * strips);
    for (std::size_t i = 0; i < strips; ++i) {
        for (std::size_t p = 0; p < pictures[i]->rgba.size(); p += 4) light.push_back(pictures[i]->rgba[p]);
        height += pictures[i]->height;
        if (i > 0) pictures[i].reset();
    }
    const int width = pictures.front()->width;
    sky.light = smaller(std::move(light), width, height, 1, widest, [&](std::size_t, unsigned char a, unsigned char b, unsigned char c, unsigned char d) {
        return static_cast<unsigned char>(std::cbrt(0.25f * (cube[a] + cube[b] + cube[c] + cube[d])) + 0.5f);
    });
    for (sky.width = width, sky.height = height; sky.width > widest; sky.width /= 2) sky.height /= 2;
    return sky;
}

std::vector<Star> stars() {
    const std::vector<unsigned short>& table = file().stars;
    std::vector<Star> out;
    out.reserve(table.size() / 4);
    for (std::size_t i = 0; i + 3 < table.size(); i += 4) {
        const auto d = direction(table[i] / 65536.0 * 2.0 * kPi, (table[i + 1] / 65535.0 - 0.5) * kPi);
        out.push_back({static_cast<float>(d[0]), static_cast<float>(d[1]), static_cast<float>(d[2]), static_cast<float>(std::pow(10.0, -0.4 * (table[i + 2] / 100.0 - 2.0))), static_cast<float>(table[i + 3])});
    }
    return out;
}

}  // namespace falcon::realsky
