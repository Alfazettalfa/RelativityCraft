#pragma once

#include "falcon/client.hpp"

#include <cstddef>

namespace falcon {

// RelativityCraft.exe: the game in one file. It carries the game files that tools/relativity/make_game.py puts together (the pictures are Pixel Perfection's,
// CC BY-SA 4.0; shapes, menus and words are made there), so it needs no other program, no copy of Minecraft and no account. What it does not carry are the data
// tables, which come from Minecraft: it fetches those once, from Falcon's release.

// The zip of those files and of the licences, packed into the program at build time by tools/make_blob.cpp.
extern const unsigned char kStandInGameZip[];
extern const std::size_t kStandInGameZipSize;

// The folder of RelativityCraft.exe, beside where Falcon's would be: the worlds, the settings and the log are kept in it.
inline constexpr const char* kStandInFolder = "RelativityCraft";

// Points the options at the files inside the program and at the data tables, which it fetches at the first start. Without --play a world opens at once. Throws when
// the tables cannot be had, and when other game files or a server are asked for: this program is not made to play with Minecraft's files, Falcon is, which asks
// for the player's own copy.
void useStandInGame(ClientOptions& options);

}  // namespace falcon
