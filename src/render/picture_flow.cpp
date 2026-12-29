#include "falcon/render/picture_flow.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>

namespace falcon {

std::vector<std::array<float, 2>> pictureFlow(const Image& now, const Image& next) {
    const int w = now.width, h = now.height;
    std::vector<std::array<float, 2>> found(static_cast<std::size_t>(std::max(0, w * h)));
    if (now.empty() || next.width != w || next.height != h) return found;
    const auto at = [w, h](const Image& picture, int x, int y, int channel) {  // (how much of a colour is there: nothing where it is clear, and nothing beyond the picture)
        if (x < 0 || y < 0 || x >= w || y >= h) return 0.0f;
        const unsigned char* p = &picture.rgba[(static_cast<std::size_t>(y) * static_cast<std::size_t>(w) + static_cast<std::size_t>(x)) * 4];
        return (channel == 3 ? 255.0f : static_cast<float>(p[channel])) * static_cast<float>(p[3]) / 65025.0f;
    };
    constexpr int kAround = 2, kAside = 2, kUp = 5, kDown = 2;
    std::vector<float> sure(found.size(), 0.0f);  // how much there is round a pixel to tell its way by
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            float best = 1.0e9f, there = 0.0f;
            std::array<float, 2> way{};
            for (int v = -kAround; v <= kAround; ++v) {
                for (int u = -kAround; u <= kAround; ++u) there += at(now, x + u, y + v, 3);
            }
            if (there < 1.0f) continue;
            for (int dy = -kUp; dy <= kDown; ++dy) {
                for (int dx = -kAside; dx <= kAside; ++dx) {
                    float differs = 0.02f * static_cast<float>(dx * dx) + 0.004f * static_cast<float>(dy * dy);  // (of two that fit alike the shorter way)
                    for (int v = -kAround; v <= kAround && differs < best; ++v) {
                        for (int u = -kAround; u <= kAround; ++u) {
                            for (int c = 0; c < 4; ++c) {
                                const float d = at(now, x + u, y + v, c) - at(next, x + u + dx, y + v + dy, c);
                                differs += d * d;
                            }
                        }
                    }
                    if (differs < best) best = differs, way = {static_cast<float>(dx), static_cast<float>(dy)};
                }
            }
            const std::size_t i = static_cast<std::size_t>(y * w + x);
            found[i] = way;
            sure[i] = there / (0.2f + best);
        }
    }
    // Gas moves together: each pixel goes the mean way of those around it, the surer ones first.
    std::vector<std::array<float, 2>> out(found.size());
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            float all = 0.0f;
            std::array<float, 2> sum{};
            for (int v = -1; v <= 1; ++v) {
                for (int u = -1; u <= 1; ++u) {
                    if (x + u < 0 || y + v < 0 || x + u >= w || y + v >= h) continue;
                    const std::size_t i = static_cast<std::size_t>((y + v) * w + x + u);
                    const float much = sure[i] * (u == 0 && v == 0 ? 2.0f : 1.0f);
                    sum[0] += found[i][0] * much, sum[1] += found[i][1] * much, all += much;
                }
            }
            if (all > 0.0f) out[static_cast<std::size_t>(y * w + x)] = {sum[0] / all, sum[1] / all};
        }
    }
    return out;
}

double flameRise(double height, double bright) { return 6.84 * std::sqrt(std::max(height, 0.0)) * (0.35 + 0.65 * std::clamp(bright, 0.0, 1.0)); }

}  // namespace falcon
