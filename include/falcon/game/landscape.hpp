#pragma once

#include "falcon/ui/screen.hpp"

#include <atomic>
#include <cstdint>
#include <filesystem>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

namespace falcon {

// Minecraft's own landscape, recipes and words for RelativityCraft.exe (stand_in_game.hpp). They are Mojang's, so the program does not carry them: each player's
// copy asks once, showing Mojang's terms, and on a yes fetches Mojang's free server program from Mojang and takes the data out of it. The program itself is never
// run. Without them there are the simple hills.
struct LandscapeFiles {
    std::filesystem::path home;  // the game's folder: what the player answered, and the words (assets/minecraft/lang) are kept in it
    std::filesystem::path data;  // the folder of the data tables, which data/ goes into (ResourceManager::dataRoot)
    std::string ownWords;        // the program's own en_us.json, for what Mojang's does not have

    enum class Answer { None, Yes, No };
    [[nodiscard]] Answer answer() const;
    void setAnswer(Answer answer) const;  // (None: ask again at the next start)

    // Whether all of it is there: every file, and none of another size.
    [[nodiscard]] bool there() const;
    // Mojang's words with the program's own behind them, as a file that is used instead of the program's. Written again when either has changed.
    void writeWords() const;
};

// Puts what the game reads of `serverProgram` (the bytes of Mojang's file) into `files`. `tick` is told how many files are done and how many there are, from any
// thread. False with `error` when that is not possible; what was there before is then as it was.
[[nodiscard]] bool unpackLandscape(std::vector<unsigned char> serverProgram, const LandscapeFiles& files, const std::function<void(std::size_t done, std::size_t all)>& tick, std::string& error);

// Fetching and unpacking, on a thread that nobody waits for.
class LandscapeFetch {
public:
    enum class Step { Fetching, Unpacking, Done, Failed };
    static std::shared_ptr<LandscapeFetch> start(LandscapeFiles files);

    [[nodiscard]] Step step() const { return step_.load(); }
    [[nodiscard]] double part() const { return part_.load(); }  // of this step, 0 to 1
    [[nodiscard]] std::string error() const;
    void cancel() { cancelled_ = true; }

private:
    void run(const LandscapeFiles& files);
    void fail(std::string why);

    std::atomic<Step> step_{Step::Fetching};
    std::atomic<double> part_{0.0};
    std::atomic<bool> cancelled_{false};
    mutable std::mutex mutex_;
    std::string error_;
};

// The question, and then how far it is. `done(true)` when the landscape is there, `done(false)` when the player does without; the screen has closed by then.
class LandscapeScreen : public Screen {
public:
    LandscapeScreen(ScreenNavigator& navigator, LandscapeFiles files, std::function<void(bool there)> done);
    ~LandscapeScreen() override;

    void render(GuiGraphics& graphics, int mouseX, int mouseY, const FrameTime& time) override;
    void onClose() override { withoutIt(); }

protected:
    void init() override;

private:
    void fetch();
    void withoutIt();

    LandscapeFiles files_;
    std::function<void(bool)> done_;
    std::shared_ptr<LandscapeFetch> fetch_;  // null while the question is asked
    std::string error_;                      // what went wrong last time
    std::vector<std::string> lines_;
    int top_ = 0;
    int barY_ = 0;
    bool laidOut_ = false;  // the widgets are the ones of the question, or of the progress, whichever is up
    bool closed_ = false;
};

}  // namespace falcon
