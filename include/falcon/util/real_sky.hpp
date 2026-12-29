#pragma once

#include <array>
#include <vector>

// The real sky: the measured light of the sun and the moon (always used while light is slow, util/relativity.hpp), and, for whoever chooses it over Minecraft's stars, the stars that
// can be seen from the Earth, the Milky Way behind them and the cosmic background.
//
// Everything in it glows like a black body, and a black body stays one however it is shifted: seen with the Doppler factor d, one of T kelvin is one of T d. Dust between the stars
// changes nothing of that. It takes away more of the blue than of the red, by exp(-t 550 nm / wavelength), and that turns the light of a black body into that of a cooler one (Wien):
//     1 / T' = 1 / T + t 550 nm k / (h c).
// So the whole Milky Way is told by how much light of which temperature comes from where.
namespace falcon::realsky {

// ---- measurements (sky_data.cpp, made by tools/relativity/make_sky.py) ----
[[nodiscard]] const std::vector<float>& measuredSunlight();
[[nodiscard]] const std::vector<float>& measuredMoon();
[[nodiscard]] const std::vector<unsigned short>& brightStars();

// The light of the sun at a wavelength in nm, in W / m^2 / nm at the Earth, and what lunar soil sends back of it. (Past what is measured the sun goes on as the black body it is there.)
[[nodiscard]] double sunlight(double nanometres);
[[nodiscard]] double moonlight(double nanometres);

// ---- the sky ----
// Directions are in the frame that turns with Minecraft's stars: the sun at +y, the axis of the sky along z with its north pole at -z. It is midsummer: the middle of the Milky Way
// stands highest at midnight.
[[nodiscard]] std::array<double, 3> direction(double rightAscension, double declination);  // radians
[[nodiscard]] std::array<double, 9> toGalaxy();  // from there to the galaxy's own frame (x to its middle, z to its north pole), row by row

struct Star {
    float x, y, z;
    float light;   // next to a star of magnitude 0, to the eye at rest
    float kelvin;
};
// The stars of the catalogue, and as many fainter ones strewn where the Milky Way has them.
[[nodiscard]] std::vector<Star> stars();

// The light of all the stars that are not seen one by one, over the galaxy's longitude (from -180 degrees) and latitude (from -90): for each place four numbers, how bright it is in the
// green with the light of a black body of each of kNodes. 1 is the brightest part of it.
inline constexpr std::array<double, 4> kNodes = {12000.0, 6000.0, 4000.0, 2600.0};
struct MilkyWay {
    int width = 0, height = 0;
    std::vector<float> rgba;
};
[[nodiscard]] MilkyWay milkyWay(int width, int height);

inline constexpr double kBackground = 2.7255;  // kelvin: the light of the beginning, from everywhere alike

}  // namespace falcon::realsky
