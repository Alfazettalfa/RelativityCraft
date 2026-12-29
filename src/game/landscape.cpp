#include "falcon/game/landscape.hpp"

#include "falcon/assets/zip_archive.hpp"
#include "falcon/net/crypto.hpp"
#include "falcon/net/server_pack_downloader.hpp"
#include "falcon/platform/dialog.hpp"
#include "falcon/text/text_layout.hpp"
#include "falcon/util/log.hpp"
#include "falcon/util/threads.hpp"

#include <nlohmann/json.hpp>

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <thread>
#include <utility>

namespace falcon {
namespace fs = std::filesystem;

namespace {

// Mojang's server program of the version the data tables are of, where Mojang's own list of versions (piston-meta.mojang.com) says it is.
constexpr const char* kServerUrl = "https://piston-data.mojang.com/v1/objects/33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c/server.jar";
constexpr const char* kServerSha1 = "33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c";
constexpr double kServerBytes = 62294556.0;
constexpr const char* kInside = "META-INF/versions/26.3/server-26.3.jar";
constexpr const char* kWords = "assets/minecraft/lang/en_us.json";
constexpr const char* kEula = "https://www.minecraft.net/en-us/eula";
constexpr const char* kPrivacy = "https://go.microsoft.com/fwlink/?LinkId=521839";

constexpr const char* kNote = "landscape.txt";       // how many files there are in data/ and how large they are together; written last
constexpr const char* kTheirWords = "words.json";    // Mojang's en_us.json as it came
constexpr const char* kAnswer = "landscape-answer.txt";

// What the game never reads: the advancements that only unlock recipes in the recipe book, the experiments, and Mojang's own tests.
bool unread(const std::string& name) {
    for (const char* folder : {"data/minecraft/advancement/recipes/", "data/minecraft/datapacks/", "data/minecraft/test_environment/", "data/minecraft/test_instance/"}) {
        if (name.rfind(folder, 0) == 0) return true;
    }
    return false;
}

std::string textOf(const fs::path& file) {
    std::ifstream in(file, std::ios::binary);
    return {std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()};
}

bool put(const fs::path& file, const void* data, std::size_t size) {
    std::ofstream out(file, std::ios::binary | std::ios::trunc);
    out.write(static_cast<const char*>(data), static_cast<std::streamsize>(size));
    out.close();
    return static_cast<bool>(out);
}

std::string noteOf(const fs::path& folder) {
    std::uintmax_t files = 0, bytes = 0;
    std::error_code ec;
    for (fs::recursive_directory_iterator it(folder, ec), end; !ec && it != end; it.increment(ec)) {
        if (!it->is_regular_file(ec)) continue;
        ++files;
        bytes += it->file_size(ec);
    }
    return ec ? std::string() : std::to_string(files) + " files, " + std::to_string(bytes) + " bytes\n";
}

// A virus scanner may still be looking at a file that was written a moment ago, and Windows does not move the folder then.
bool move(const fs::path& from, const fs::path& to) {
    std::error_code ec;
    for (int i = 0; i < 100; ++i) {
        fs::rename(from, to, ec);
        if (!ec) return true;
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
    return false;
}

}  // namespace

LandscapeFiles::Answer LandscapeFiles::answer() const {
    const std::string text = textOf(home / kAnswer);
    return text.rfind("yes", 0) == 0 ? Answer::Yes : text.rfind("no", 0) == 0 ? Answer::No : Answer::None;
}

void LandscapeFiles::setAnswer(Answer answer) const {
    std::error_code ec;
    if (answer == Answer::None) {
        fs::remove(home / kAnswer, ec);
        return;
    }
    fs::create_directories(home, ec);
    const std::string text = answer == Answer::Yes ? std::string("yes: fetched from Mojang, whose terms are at ") + kEula + "\n" : std::string("no: the simple hills\n");
    if (!put(home / kAnswer, text.data(), text.size())) falcon::log::line("landscape: the answer could not be kept\n");
}

bool LandscapeFiles::there() const {
    const std::string note = textOf(data / kNote);
    return !note.empty() && note == noteOf(data / "data");
}

void LandscapeFiles::writeWords() const {
    const std::string theirs = textOf(data / kTheirWords);
    if (theirs.empty()) return;
    nlohmann::json words = nlohmann::json::parse(theirs, nullptr, false);
    const nlohmann::json own = nlohmann::json::parse(ownWords, nullptr, false);
    if (!words.is_object()) return;
    if (own.is_object()) {
        for (const auto& [key, text] : own.items()) {
            if (!words.contains(key)) words[key] = text;
        }
    }
    const fs::path file = home / kWords;
    const std::string text = words.dump();
    if (textOf(file) == text) return;
    std::error_code ec;
    fs::create_directories(file.parent_path(), ec);
    if (!put(file, text.data(), text.size())) falcon::log::line("landscape: the words could not be written\n");
}

bool unpackLandscape(std::vector<unsigned char> serverProgram, const LandscapeFiles& files, const std::function<void(std::size_t, std::size_t)>& tick, std::string& error) {
    const char* const wrong = "Mojang's file is not what was expected";
    const auto outer = ZipArchive::fromBytes(std::move(serverProgram));
    auto inside = outer ? outer->read(kInside) : std::nullopt;
    const auto zip = inside ? ZipArchive::fromBytes(std::move(*inside)) : std::nullopt;
    const auto words = zip ? zip->read(kWords) : std::nullopt;
    if (!words) {
        error = wrong;
        return false;
    }
    std::vector<std::string> names;
    for (const std::string& name : zip->entryNames()) {
        if (name.rfind("data/", 0) == 0 && name.back() != '/' && name.find("..") == std::string::npos && !unread(name)) names.push_back(name);
    }
    if (names.empty()) {
        error = wrong;
        return false;
    }

    // Into a folder beside the real one, which is put in its place when it is whole: a game that is closed half way does not leave half a world.
    std::error_code ec;
    const fs::path fresh = files.data / "data.new", place = files.data / "data", old = files.data / "data.old";
    fs::remove_all(fresh, ec);
    fs::remove_all(old, ec);
    fs::path made;
    for (const std::string& name : names) {  // (sorted, so the files of a folder follow each other)
        fs::path folder = (fresh / name.substr(5)).parent_path();
        if (folder != made) fs::create_directories(folder, ec);
        made = std::move(folder);
    }
    std::atomic<std::size_t> next{0}, done{0};
    std::atomic<bool> good{true};
    const auto work = [&] {
        for (std::size_t i = next++; i < names.size() && good; i = next++) {
            const auto bytes = zip->read(names[i]);
            if (!bytes || !put(fresh / names[i].substr(5), bytes->data(), bytes->size())) good = false;
            const std::size_t now = ++done;
            if (tick) tick(now, names.size());
        }
    };
    {
        std::vector<std::thread> helpers;
        for (unsigned i = 1; i < std::clamp(std::thread::hardware_concurrency(), 2u, 8u); ++i) helpers.emplace_back(work);
        work();
        for (std::thread& helper : helpers) helper.join();
    }
    const std::string note = good ? noteOf(fresh) : std::string();
    if (note.empty() || !put(files.data / kTheirWords, words->data(), words->size())) {
        fs::remove_all(fresh, ec);
        error = "the files could not be written to " + files.data.string() + " (is the disk full?)";
        return false;
    }
    fs::remove(files.data / kNote, ec);
    if ((fs::exists(place, ec) && !move(place, old)) || !move(fresh, place) || !put(files.data / kNote, note.data(), note.size())) {
        error = "the files could not be put in place in " + files.data.string();
        return false;
    }
    fs::remove_all(old, ec);
    files.writeWords();
    return true;
}

std::shared_ptr<LandscapeFetch> LandscapeFetch::start(LandscapeFiles files) {
    auto fetch = std::make_shared<LandscapeFetch>();
    runDetached([fetch, files = std::move(files)] {
        try {
            fetch->run(files);
        } catch (const std::exception& e) {
            fetch->fail(e.what());
        }
    });
    return fetch;
}

std::string LandscapeFetch::error() const {
    const std::lock_guard<std::mutex> lock(mutex_);
    return error_;
}

void LandscapeFetch::fail(std::string why) {
    falcon::log::line("landscape: %s\n", why.c_str());
    {
        const std::lock_guard<std::mutex> lock(mutex_);
        error_ = std::move(why);
    }
    step_ = Step::Failed;
}

void LandscapeFetch::run(const LandscapeFiles& files) {
    const auto began = std::chrono::steady_clock::now();
    const fs::path file = files.home / "minecraft-server-26.3.jar";
    bool reused = false;
    long size = 0;
    std::string error;
    const auto progress = [this](long bytes) {
        part_ = std::min(1.0, static_cast<double>(bytes) / kServerBytes);
        return !cancelled_.load();
    };
    if (!net::ServerPackDownloader::download(kServerUrl, file, kServerSha1, reused, size, error, progress)) return fail(error);
    const double fetched = std::chrono::duration<double>(std::chrono::steady_clock::now() - began).count();
    part_ = 0.0;
    step_ = Step::Unpacking;
    std::vector<unsigned char> bytes;
    {
        std::ifstream in(file, std::ios::binary | std::ios::ate);
        bytes.resize(in ? static_cast<std::size_t>(in.tellg()) : 0);
        in.seekg(0);
        in.read(reinterpret_cast<char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
    }
    const auto tick = [this](std::size_t done, std::size_t all) { part_ = static_cast<double>(done) / static_cast<double>(all); };
    const bool good = unpackLandscape(std::move(bytes), files, tick, error);
    std::error_code ec;
    if (good) fs::remove(file, ec);  // (62 MB that nothing needs any more)
    if (!good) return fail(error);
    falcon::log::line("landscape: %s (%.1f s), unpacked after %.1f s: %s", reused ? "Mojang's file was there" : "fetched Mojang's file", fetched,
                      std::chrono::duration<double>(std::chrono::steady_clock::now() - began).count(), textOf(files.data / kNote).c_str());
    step_ = Step::Done;
}

LandscapeScreen::LandscapeScreen(ScreenNavigator& navigator, LandscapeFiles files, std::function<void(bool)> done)
    : Screen(navigator), files_(std::move(files)), done_(std::move(done)) {
    if (files_.answer() == LandscapeFiles::Answer::Yes) fetch_ = LandscapeFetch::start(files_);  // (the player said yes before, and the files are gone or damaged)
}

LandscapeScreen::~LandscapeScreen() {
    if (fetch_) fetch_->cancel();
}

void LandscapeScreen::fetch() {
    files_.setAnswer(LandscapeFiles::Answer::Yes);
    error_.clear();
    fetch_ = LandscapeFetch::start(files_);
    laidOut_ = false;  // (not here: the button that was pressed is still at work)
}

void LandscapeScreen::withoutIt() {
    if (closed_) return;
    if (fetch_ && fetch_->step() == LandscapeFetch::Step::Unpacking) return;  // (a few seconds, and it cannot be stopped half way)
    closed_ = true;
    // "No" is remembered; a download that was stopped or did not work is asked about again at the next start.
    files_.setAnswer(fetch_ || !error_.empty() ? LandscapeFiles::Answer::None : LandscapeFiles::Answer::No);
    if (fetch_) fetch_->cancel();
    navigator_.pop();
    if (done_) done_(false);
}

void LandscapeScreen::init() {
    laidOut_ = true;
    std::string message;
    if (fetch_) {
        message = "Fetching Minecraft's landscape from Mojang (62 MB, only this once).";
    } else {
        if (!error_.empty()) message = "That did not work: " + error_ + ".\n\n";
        message += "Minecraft's forests, rivers, caves and villages, its recipes and its words belong to Mojang, so they are not part of this game. "
                   "Your game can fetch them from Mojang itself, once: they are in the free Minecraft server program (62 MB). It is not run or changed.\n\n"
                   "By downloading it you agree to the Minecraft End User License Agreement (EULA) and the Privacy Statement. "
                   "They do not say whether the files may be used with another game. RelativityCraft is not made or approved by Mojang or Microsoft.\n\n"
                   "Without it you play on simple hills and nothing can be crafted.";
    }
    lines_.clear();
    for (std::size_t from = 0; from <= message.size();) {  // (a paragraph at a time: wrapText knows no line breaks)
        const std::size_t to = std::min(message.find('\n', from), message.size());
        const std::vector<std::string> paragraph = wrapText(font(), message.substr(from, to - from), std::max(1, std::min(width_ - 40, 360)));
        lines_.insert(lines_.end(), paragraph.begin(), paragraph.end());
        if (paragraph.empty()) lines_.emplace_back();
        from = to + 1;
    }
    const int text = static_cast<int>(lines_.size()) * 9;
    const int below = fetch_ ? 16 + 6 + 16 + 20 : 12 + 20 + 4 + 20;
    top_ = std::max(6, (height_ - (9 + 10 + text + below)) / 2);
    int y = top_ + 9 + 10 + text;
    if (fetch_) {
        barY_ = y + 16;
        addButton("Not Now", {width_ / 2 - 75, barY_ + 6 + 16, 150, 20}, [this] { withoutIt(); });
        return;
    }
    y += 12;
    const auto links = layout::centeredRow(width_, y, {150, 150}, 8);
    addButton("Read the EULA", links[0], [] { (void)openWebAddress(kEula); });
    addButton("Read the Privacy Statement", links[1], [] { (void)openWebAddress(kPrivacy); });
    const auto answers = layout::centeredRow(width_, y + 24, {150, 150}, 8);
    addButton("I Agree, Fetch It", answers[0], [this] { fetch(); });
    addButton("Not Now", answers[1], [this] { withoutIt(); });
}

void LandscapeScreen::render(GuiGraphics& graphics, int mouseX, int mouseY, const FrameTime& time) {
    if (fetch_ && !closed_) {
        if (fetch_->step() == LandscapeFetch::Step::Done) {
            closed_ = true;
            navigator_.pop();
            if (done_) done_(true);
        } else if (fetch_->step() == LandscapeFetch::Step::Failed) {
            error_ = fetch_->error();
            while (!error_.empty() && error_.back() == '.') error_.pop_back();
            fetch_.reset();
            laidOut_ = false;
        }
    }
    if (!laidOut_) resize(width_, height_);
    ui().drawBackdrop(graphics, width_, height_, time.deltaTicks);
    const std::string title = "Minecraft's Landscape";
    graphics.text(title, static_cast<float>(width_ / 2 - graphics.textWidth(title) / 2), static_cast<float>(top_), kWhite);
    int y = top_ + 19;
    for (const std::string& line : lines_) {
        graphics.text(line, static_cast<float>(width_ / 2 - graphics.textWidth(line) / 2), static_cast<float>(y), kWhite);
        y += 9;
    }
    if (fetch_) {
        const bool unpacking = fetch_->step() != LandscapeFetch::Step::Fetching;
        const double part = std::clamp(fetch_->part(), 0.0, 1.0);
        const std::string text = std::string(unpacking ? "Unpacking " : "Downloading ") + std::to_string(static_cast<int>(part * 100.0)) + "%";
        const int left = width_ / 2 - 100;
        graphics.text(text, static_cast<float>(width_ / 2 - graphics.textWidth(text) / 2), static_cast<float>(barY_ - 11), kWhite);
        graphics.fill(left - 1, barY_ - 1, left + 201, barY_ + 7, 0xFFFFFFFFu);
        graphics.fill(left, barY_, left + 200, barY_ + 6, 0xFF000000u);
        graphics.fill(left, barY_, left + static_cast<int>(200.0 * part), barY_ + 6, 0xFF80FF20u);
    }
    Screen::render(graphics, mouseX, mouseY, time);
}

}  // namespace falcon
