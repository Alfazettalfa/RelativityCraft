#pragma once

#include "falcon/assets/image.hpp"

#include <array>
#include <vector>

namespace falcon {

// How what is in a moving picture moves: for every pixel, where the pattern around it has gone in the next picture, in pixels to the right and down (hot gas in a fire: mostly up).
// Found by laying the surroundings of each pixel over the next picture and looking where they fit best. Nothing there (a clear pixel with clear ones around it) moves nowhere.
[[nodiscard]] std::vector<std::array<float, 2>> pictureFlow(const Image& now, const Image& next);

// How fast the gas of a flame rises, in blocks a second, `height` blocks over what burns: 6.84 m/s times the root of the height, whatever the fire (McCaffrey 1979, measured on flames
// from 14 to 57 kW). `bright` (0 to 1): the core is the fastest, and what is dim is held back by the air around it.
[[nodiscard]] double flameRise(double height, double bright);

}  // namespace falcon
