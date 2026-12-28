#pragma once

#include "falcon/game/game_options_screen.hpp"

#include <optional>

namespace falcon {

// Falcon Extras > "Relativity": how fast light goes, and what is shown of it (util/relativity.hpp, docs/RELATIVITY.md).
class RelativityScreen : public GameOptionsScreen {
public:
    RelativityScreen(ScreenNavigator& navigator, ScreenServices& services) : GameOptionsScreen(navigator, services, "Relativity") {}
    void onClose() override;

    // The slider's place (0..1) for a speed of light and back: off at the left end, then 1 to 1000 blocks a second, each step a like factor.
    [[nodiscard]] static double speedToSlider(double blocksPerSecond);
    [[nodiscard]] static double speedFromSlider(double v);

protected:
    void addOptions() override;

private:
    std::optional<double> chosen_;  // turning relativity on or off opens the world again: done once, when the screen is left
};

}  // namespace falcon
