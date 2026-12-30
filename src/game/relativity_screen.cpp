#include "falcon/game/relativity_screen.hpp"

#include "falcon/game/landscape.hpp"
#include "falcon/util/relativity.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace falcon {
namespace {
constexpr double kOffEnd = 0.04, kFastest = 1000.0;
}

double RelativityScreen::speedToSlider(double speed) {
    if (speed <= 0.0) return 0.0;
    return kOffEnd + (1.0 - kOffEnd) * std::clamp(std::log(speed) / std::log(kFastest), 0.0, 1.0);
}

double RelativityScreen::speedFromSlider(double v) {
    if (v < kOffEnd) return 0.0;
    const double speed = std::exp(std::log(kFastest) * std::clamp((v - kOffEnd) / (1.0 - kOffEnd), 0.0, 1.0));
    const double step = std::pow(10.0, std::floor(std::log10(speed) + 1.0e-9) - 1.0);  // (two digits: 4.3, 20, 350)
    return std::round(speed / step) * step;
}

void RelativityScreen::addOptions() {
    auto speed = makeSlider(
        speedToSlider(relativity::speedOfLight()), kBigWidth,
        [](double v) {
            const double n = speedFromSlider(v);
            if (n <= 0.0) return std::string("Speed of Light: Instant (relativity off)");
            char text[64];
            std::snprintf(text, sizeof text, "Speed of Light: %g blocks/s", n);
            return std::string(text);
        },
        [this](double v) {
            chosen_ = speedFromSlider(v);
            if (services_.setSpeedOfLight && *chosen_ > 0.0 && relativity::enabled()) (void)services_.setSpeedOfLight(*chosen_);
        });
    speed->tooltip = "How fast light goes. Walking is 4.3 blocks a second, sprinting 5.6 and flying 11 to 22: 5 to 10 makes walking relativistic, 20 to 30 suits flying.\n"
                     "Turning it on or off opens the world again when you leave this screen. In the chat: /lightspeed 20";
    addBig(std::move(speed));
    auto beaming = makeSlider(
        services_.options.relativisticBeaming, kBigWidth, [](double v) { return "Brightness Change: " + std::to_string(static_cast<int>(std::lround(v * 100.0))) + "%"; },
        [this](double v) {
            services_.options.relativisticBeaming = v;
            relativity::setBeaming(v);
        });
    beaming->tooltip = "What lies ahead gets far brighter, what lies behind far darker. 100% is what really happens; less makes the colours easier to see.";
    addBig(std::move(beaming));
    auto invisible = makeSlider(
        services_.options.relativityInvisible, kBigWidth, [](double v) { return "Infrared and Ultraviolet: " + (v < 0.005 ? std::string("Black") : std::to_string(static_cast<int>(std::lround(v * 100.0))) + "%"); },
        [this](double v) {
            services_.options.relativityInvisible = v;
            relativity::setInvisible(v);
        });
    invisible->tooltip = "How bright things are in the light nobody sees, which the Doppler shift moves into view. The game's pictures do not say, so they are black there. Raise it to see more of what lies ahead when you are fast.";
    addBig(std::move(invisible));
    auto eyes = makeSlider(
        services_.options.relativityEyes / 0.3, kBigWidth, [](double v) { return "Eyes in Front of the Neck: " + (v < 0.017 ? std::string("Not at All") : std::to_string(static_cast<int>(std::lround(v * 30.0))) + " cm"); },
        [this](double v) { services_.options.relativityEyes = std::round(v * 30.0) / 100.0; });
    eyes->tooltip = "Your eyes move when you turn your head, and what moves sees the world shifted: the side you turn to comes closer together and bluer, for as long as you turn. The slower light is, the more. 10 cm is about right.";
    addBig(std::move(eyes));
    auto coast = makeToggle("No Top Speed in Flight", services_.options.relativityCoast, kSmallWidth, [this](bool on) { services_.options.relativityCoast = on; });
    coast->tooltip = "Holding W makes you ever faster, past 99.9999% of the speed of light, the way you look. Let go and you stop.";
    auto line = makeToggle("Show Speed", services_.options.relativityHud, kSmallWidth, [this](bool on) { services_.options.relativityHud = on; });
    line->tooltip = "A line with your speed, the Lorentz factor that belongs to it, and how much faster the world's time goes than yours.";
    addPair(std::move(coast), std::move(line));
    auto sky = makeToggle("Real Stars and Milky Way", services_.options.relativityRealSky, kBigWidth, [this](bool on) { services_.options.relativityRealSky = on; });
    sky->tooltip = "The night sky as it is from the Earth, in place of Minecraft's stars: 41,000 real stars, the Milky Way from 1.7 billion measured ones, and the cosmic background, which is far too cold to be seen\n"
                   "until you fly at some 99.9999% of the speed of light. All of it has its measured spectrum: at 99% the cold dust between the stars comes into view.";
    addBig(std::move(sky));
    if (services_.landscapeFiles && !services_.minecraftLandscape) {
        auto ask = makeToggle("Ask About Minecraft's Landscape at the Next Start", services_.landscapeFiles->answer() == LandscapeFiles::Answer::None, kBigWidth, [files = services_.landscapeFiles](bool on) {
            files->setAnswer(on ? LandscapeFiles::Answer::None : LandscapeFiles::Answer::No);
        });
        ask->tooltip = "Forests, caves, villages and recipes come from Mojang's free server program, which the game can fetch once.";
        addBig(std::move(ask));
    }
}

void RelativityScreen::onClose() {
    GameOptionsScreen::onClose();
    if (chosen_ && services_.setSpeedOfLight && *chosen_ != relativity::speedOfLight()) (void)services_.setSpeedOfLight(*chosen_);
}

}  // namespace falcon
