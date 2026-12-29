#include "falcon/stand_in_game.hpp"

#include "falcon/assets/resource_source.hpp"
#include "falcon/assets/zip_archive.hpp"
#include "falcon/game/landscape.hpp"
#include "falcon/net/crypto.hpp"
#include "falcon/net/server_pack_downloader.hpp"
#include "falcon/platform/dirs.hpp"
#include "falcon/util/log.hpp"

#include <nlohmann/json.hpp>

#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <optional>
#include <regex>
#include <stdexcept>
#include <string>
#include <system_error>
#include <utility>
#include <vector>

namespace falcon {
namespace fs = std::filesystem;

namespace {

// The data tables: names, numbers and boxes of Minecraft's blocks and items, which Falcon publishes with its release 1.2.0. This program does not hand them on:
// each player's copy fetches them from there, once.
constexpr const char* kTablesUrl = "https://github.com/itarqos5/Falcon/releases/download/v1.2.0/falcon-data-26.3.zip";
constexpr const char* kTablesSha1 = "2e4180f3fe14bed654d244e043c25b38366968c7";
constexpr const char* kTablesSha256 = "e32757140d4974aa622a0505c5db377d2244685cc202f3fe1de5cad5e9e91309";
constexpr const char* kTablesFolder = "tables-26.3";
constexpr const char* kTablesZip = "falcon-data-26.3.zip";

using File = std::vector<unsigned char>;

bool whole(const fs::path& file, std::uintmax_t size) {
    std::error_code ec;
    return fs::is_regular_file(file, ec) && fs::file_size(file, ec) == size && !ec;
}

void write(const fs::path& file, const File& bytes) {  // (what is there already, and whole, is left alone: its time is what the caches go by)
    if (whole(file, bytes.size())) {
        std::ifstream in(file, std::ios::binary);
        File there(bytes.size());
        if (in.read(reinterpret_cast<char*>(there.data()), static_cast<std::streamsize>(there.size())) && there == bytes) return;
    }
    std::error_code ec;
    fs::create_directories(file.parent_path(), ec);
    std::ofstream out(file, std::ios::binary | std::ios::trunc);
    out.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
    out.close();
    if (!out) throw std::runtime_error("The game files could not be written to " + file.parent_path().string() + ". Is the disk full?");
}

// The creative inventory without what this program has no picture for.
File onlyDrawn(const File& text, const ZipArchive& game) {
    nlohmann::json all = nlohmann::json::parse(text.begin(), text.end());
    static const std::regex id("\"?id\"?:\\s*\"minecraft:([a-z0-9_]+)\"");
    for (auto& tab : all.at("tabs")) {
        if (!tab.contains("items")) continue;
        const nlohmann::json items = tab["items"];
        for (const char* list : {"items", "lines", "tags"}) {  // (three lists side by side)
            if (!tab.contains(list) || !tab[list].is_array() || tab[list].size() != items.size()) continue;
            nlohmann::json kept = nlohmann::json::array();
            for (std::size_t i = 0; i < items.size(); ++i) {
                std::smatch name;
                const std::string stack = items[i].get<std::string>();
                if (std::regex_search(stack, name, id) && game.contains("assets/minecraft/items/" + name[1].str() + ".json")) kept.push_back(tab[list][i]);
            }
            tab[list] = std::move(kept);
        }
    }
    const std::string out = all.dump();
    return {out.begin(), out.end()};
}

// The little ones as they were: the grown animal with a head too large for it (the game draws them at half the size). The tables have today's own shapes for them, for
// which this program has no pictures. (The same as in tools/relativity/game_looks.py.)
File oldLittleOnes(const File& text) {
    nlohmann::json models = nlohmann::json::parse(text.begin(), text.end());
    std::vector<std::pair<std::string, nlohmann::json>> made;
    for (const auto& [key, model] : models.items()) {
        const std::size_t at = key.find("_baby#");
        if (at == std::string::npos) continue;
        const auto grown = models.find(key.substr(0, at) + key.substr(at + 5));
        if (grown == models.end()) continue;
        nlohmann::json small = *grown;
        if (small.contains("children") && small["children"].contains("head")) {
            nlohmann::json& head = small["children"]["head"];
            if (head.contains("pose") && head["pose"].size() == 9) {
                for (std::size_t i = 6; i < 9; ++i) head["pose"][i] = head["pose"][i].get<double>() * 1.4;
            }
        }
        made.emplace_back(key, std::move(small));
    }
    for (auto& [key, model] : made) models[key] = std::move(model);
    const std::string out = models.dump();
    return {out.begin(), out.end()};
}

std::string sumOf(const net::Bytes& bytes) {
    std::string sum;
    for (const auto b : net::sha256(bytes)) {
        char two[3];
        std::snprintf(two, sizeof(two), "%02x", static_cast<unsigned>(b));
        sum += two;
    }
    return sum;
}

fs::path tables(const fs::path& home, const ZipArchive& game) {
    const fs::path file = home / kTablesZip, folder = home / kTablesFolder, note = folder / "ready.txt";
    // ready.txt is written last: which program unpacked them, and how large each file is. When all of that is still so, there is nothing to do.
    const std::string program = sumOf(net::Bytes(kStandInGameZip, kStandInGameZip + kStandInGameZipSize));
    {
        std::ifstream in(note);
        std::string by, name;
        std::uintmax_t size = 0;
        std::size_t files = 0;
        bool right = static_cast<bool>(in >> by) && by == program;
        while (right && in >> size >> name) {
            right = whole(folder / name, size);
            ++files;
        }
        if (right && files > 0) return folder;
    }
    bool reused = false;
    long size = 0;
    std::string error;
    if (!net::ServerPackDownloader::download(kTablesUrl, file, kTablesSha1, reused, size, error)) {
        throw std::runtime_error("RelativityCraft needs the internet at its first start: it fetches the names and sizes of the blocks (2.4 MB) from\n" + std::string(kTablesUrl) +
                                 "\n\nThat did not work: " + error + ".\n\nPlease check the connection and start it again. Later starts need no internet.");
    }
    if (!reused) falcon::log::line("fetched the data tables (%ld bytes) from %s\n", size, kTablesUrl);
    net::Bytes bytes;
    {
        std::ifstream in(file, std::ios::binary);
        bytes.assign(std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>());
    }
    const auto zip = sumOf(bytes) == kTablesSha256 ? ZipArchive::fromBytes({bytes.begin(), bytes.end()}) : std::nullopt;
    if (!zip) {
        std::error_code ec;
        fs::remove(file, ec);
        throw std::runtime_error("The data tables that were fetched are not the right ones. Please start the game again.");
    }
    std::string done = program + "\n";
    for (const std::string& name : zip->entryNames()) {
        auto data = zip->read(name);
        if (!data || name.find("..") != std::string::npos) throw std::runtime_error("The data tables cannot be read. Please start the game again.");
        if (name == "creative-inventory.json") data = onlyDrawn(*data, game);
        if (name == "entity-models.json") data = oldLittleOnes(*data);
        write(folder / name, *data);
        done += std::to_string(data->size()) + " " + name + "\n";
    }
    write(note, File(done.begin(), done.end()));
    return folder;
}

}  // namespace

void useStandInGame(ClientOptions& options) {
    if (options.assetsDir || options.dataDir || options.connect) {
        throw std::invalid_argument("RelativityCraft.exe plays with its own files alone. For --assets, --data and --connect build Falcon.exe from the source.");
    }
    const std::optional<fs::path> home = falconDataDir();
    if (!home) throw std::runtime_error("There is no folder to keep the game's files in (LOCALAPPDATA or HOME is not set).");
    auto game = ZipArchive::fromProgram(kStandInGameZip, kStandInGameZipSize);
    if (!game) throw std::runtime_error("The game files inside the program cannot be read: it is damaged. Please download it again.");
    for (const std::string& name : game->entryNames()) {  // the licences, to be read; everything else is read from inside the program
        if (name.rfind("licences/", 0) != 0) continue;
        if (const auto text = game->read(name)) write(*home / name, *text);
    }
    options.standIn = true;
    options.dataDir = tables(*home, *game);
    options.assetsDir = *home / "assets";  // (it need not be there: a file put in it is used instead of the program's own)
    LandscapeFiles landscape{*home, *options.dataDir, game->readText("assets/minecraft/lang/en_us.json").value_or("{}")};
    landscape.writeWords();  // (this program may have words of its own that an earlier one did not have)
    options.landscape = std::make_shared<const LandscapeFiles>(std::move(landscape));
    options.builtInAssets = makeZipPack(std::move(*game));
    if (!options.gameDir) options.gameDir = *home;
    if (!options.play) {
        options.play = "relativity";
        options.landscapeWorld = "relativity landscape";
        options.newWorld = true;
    }
}

}  // namespace falcon
