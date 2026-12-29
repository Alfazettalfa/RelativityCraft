#pragma once

#include "falcon/client.hpp"

#include <cstddef>

namespace falcon {

// RelativityCraft.exe: the game in one file. It carries the stand-in game files that tools/relativity/make_placeholder_game.py makes (blocks, pictures,
// font: nothing in them is Minecraft's) and plays with those alone, so it needs no other program, no copy of Minecraft and no account.

// The zip of those files and of the licences, packed into the program at build time by tools/make_blob.cpp.
extern const unsigned char kStandInGameZip[];
extern const std::size_t kStandInGameZipSize;

// The folder of RelativityCraft.exe, beside where Falcon's would be: the worlds, the settings and the log are kept in it.
inline constexpr const char* kStandInFolder = "RelativityCraft";

// Unpacks the files into the program's own folder (what is there already is left alone) and points the options at them. Without --play a world opens at
// once. Throws when other game files or a server are asked for: this program is not made to play with Minecraft's files, Falcon is, which asks for the
// player's own copy.
void useStandInGame(ClientOptions& options);

}  // namespace falcon
