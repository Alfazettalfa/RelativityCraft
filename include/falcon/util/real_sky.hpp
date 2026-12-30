#pragma once

#include <array>
#include <cstddef>
#include <vector>

// The real sky: the measured light of the sun and the moon (always used while light is slow, util/relativity.hpp), and, unless Minecraft's stars are chosen over it, the stars that can be seen
// from the Earth, the Milky Way behind them, the cold dust between them and the cosmic background.
//
// All of it is known by its spectrum: seen with the Doppler factor d, light with the spectrum I(w) has the spectrum d^5 I(w d). The stars that are drawn one by one are black bodies. The light of
// all the others was measured from 0.1 to 4.2 um all over the sky, and the light of any place is a mixture of four spectra to a few per cent. The dust that the stars warm to some 19 K gives off
// as much light as they do, in the far infrared: it comes into view at a Doppler factor of 10 to 40, long before the cosmic background does.
namespace falcon::realsky {

// ---- measurements (sky_data.cpp, made by tools/relativity/make_sky.py) ----
[[nodiscard]] const std::vector<float>& measuredSunlight();
[[nodiscard]] const std::vector<float>& measuredMoon();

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
// Every star of the Hipparcos catalogue down to magnitude 8, the brightest first.
[[nodiscard]] std::vector<Star> stars();

// The light of all the others (resources/milky_way.bin, made by tools/relativity/make_milky_way.py: what is measured and by whom is said there), over the galaxy's longitude (from -180 degrees)
// and latitude (from -90). Each picture is followed by smaller ones, half its size and with the same light in them.
inline constexpr double kMostLight = 80.0;                       // a byte b of `light` is kMostLight (b / 255)^3 W / m^3 / sr of starlight, as an eye at rest sees it
inline constexpr double kDustFrom = 0.1, kDustOctaves = 16.0;    // and one of dust is kDustFrom 2^(kDustOctaves b / 255) MJy / sr at 100 um
struct MilkyWay {
    int width = 0, height = 0;
    std::vector<std::vector<unsigned char>> light;
    int kindsWidth = 0, kindsHeight = 0;
    std::vector<std::vector<unsigned char>> kinds;               // four bytes: how much of that light has the first, the second and the third spectrum (the fourth has the rest); and the dust
};
[[nodiscard]] MilkyWay milkyWay(int widest = 8192);  // (the pictures of its light that are wider than that are left out)

// The spectra of the four and of the dust (of 1 W / m^3 / sr to the eye, and of 1 MJy / sr at 100 um), in W / m^2 / nm / sr.
inline constexpr std::size_t kSpectra = 5;
[[nodiscard]] double galaxyLight(std::size_t which, double nanometres);

inline constexpr double kBackground = 2.7255;  // kelvin: the light of the beginning, from everywhere alike

extern const unsigned char kMilkyWay[];  // the file, packed into the program by tools/make_blob.cpp
extern const std::size_t kMilkyWaySize;

}  // namespace falcon::realsky
