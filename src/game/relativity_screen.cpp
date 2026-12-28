#include "falcon/game/relativity_screen.hpp"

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
    auto coast = makeToggle("Fly without Air Drag", services_.options.relativityCoast, kSmallWidth, [this](bool on) { services_.options.relativityCoast = on; });
    coast->tooltip = "Flying like a rocket in empty space: every push adds up, so holding W takes you past 99.9999% of the speed of light in seconds. Push the other way to stop.";
    auto line = makeToggle("Show Speed", services_.options.relativityHud, kSmallWidth, [this](bool on) { services_.options.relativityHud = on; });
    line->tooltip = "A line with your speed, and how much faster the world's time goes than yours.";
    addPair(std::move(coast), std::move(line));
}

void RelativityScreen::onClose() {
    GameOptionsScreen::onClose();
    if (chosen_ && services_.setSpeedOfLight && *chosen_ != relativity::speedOfLight()) (void)services_.setSpeedOfLight(*chosen_);
}

}  // namespace falcon
