#include "falcon/stand_in_game.hpp"

#include "falcon/assets/zip_archive.hpp"
#include "falcon/platform/dirs.hpp"

#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <optional>
#include <stdexcept>
#include <string>
#include <system_error>
#include <vector>

namespace falcon {
namespace fs = std::filesystem;

namespace {

// A folder for these very files: a newer program with other ones does not mix them.
std::string folderName() {
    std::uint64_t hash = 14695981039346656037ull;  // (FNV-1a)
    for (std::size_t i = 0; i < kStandInGameZipSize; ++i) hash = (hash ^ kStandInGameZip[i]) * 1099511628211ull;
    char name[32];
    std::snprintf(name, sizeof(name), "game-%08lx%08lx", static_cast<unsigned long>(hash >> 32), static_cast<unsigned long>(hash & 0xffffffffull));
    return name;
}

// Writes what is missing or was only half written.
void unpack(const fs::path& to) {
    const auto zip = ZipArchive::fromBytes(std::vector<unsigned char>(kStandInGameZip, kStandInGameZip + kStandInGameZipSize));
    if (!zip) throw std::runtime_error("The game files inside the program cannot be read: it is damaged. Please download it again.");
    for (const std::string& name : zip->entryNames()) {
        const auto bytes = zip->read(name);
        if (!bytes) throw std::runtime_error("The game files inside the program cannot be read: it is damaged. Please download it again.");
        const fs::path file = to / name;
        std::error_code ec;
        if (fs::is_regular_file(file, ec) && fs::file_size(file, ec) == bytes->size() && !ec) continue;
        fs::create_directories(file.parent_path(), ec);
        std::ofstream out(file, std::ios::binary | std::ios::trunc);
        out.write(reinterpret_cast<const char*>(bytes->data()), static_cast<std::streamsize>(bytes->size()));
        out.close();
        if (!out) throw std::runtime_error("The game files could not be written to " + to.string() + ". Is the disk full?");
    }
}

}  // namespace

void useStandInGame(ClientOptions& options) {
    if (options.assetsDir || options.dataDir || options.connect) {
        throw std::invalid_argument("RelativityCraft.exe plays with its own blocks alone. For --assets, --data and --connect build Falcon.exe from the source.");
    }
    const std::optional<fs::path> home = falconDataDir();
    if (!home) throw std::runtime_error("Windows names no folder to keep the game's files in (LOCALAPPDATA is not set).");
    const fs::path game = *home / folderName();
    unpack(game);
    options.standIn = true;
    options.assetsDir = game / "assets";
    if (!options.gameDir) options.gameDir = *home;
    if (!options.play) {
        options.play = "relativity";
        options.newWorld = true;
    }
}

}  // namespace falcon
