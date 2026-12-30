# RelativityCraft

**Minecraft, but with special relativity and a speed of light that you set, as slow as you like.** Set it to 20 blocks a second and fly: the world bends, shifts through its colours and piles up ahead of you, **time dilation** makes your clock and the world's run apart, and everything is seen where it was when its light left. Nothing is faked or toned down: there is no speed cap, only momentum and the Lorentz factor, up to 99.9999 % of the speed of light and beyond.

![Taking off over a village and speeding up to 99.6 % of the speed of light](docs/screenshots/relativity/take-off.webp)

*Every picture here is the game itself. It is a game of its own that looks and plays like Minecraft: not an official Minecraft product, and not approved by or associated with Mojang or Microsoft.*

## Play

**Windows 10 or 11, nothing else needed:** download **[RelativityCraft-Windows.zip](https://github.com/Alfazettalfa/RelativityCraft/releases/latest/download/RelativityCraft-Windows.zip)** (15 MB), open it and double-click `RelativityCraft.exe`. That is the whole game in one file, with its pictures inside: no Minecraft, no account, no installation. Worlds and settings are kept in `%LOCALAPPDATA%\RelativityCraft`; to be rid of it, delete that folder and the file.

* **The first start needs the internet**: the game fetches a table of names, numbers and boxes (2.4 MB) from [Falcon's release](https://github.com/itarqos5/Falcon/releases/tag/v1.2.0), checks it and keeps it. Nothing about you is sent, and later starts need no connection.
* **It then asks about Minecraft's landscape**: forests, rivers, caves, villages, the recipes and the words. They are Mojang's and not in this program; if you agree to [Mojang's terms](https://www.minecraft.net/en-us/eula), your game fetches Mojang's free server program (62 MB) from Mojang, once, and takes them out of it without running it. The terms do not say whether that is meant for other games, so it is your decision. If you say no, you play on simple hills, without recipes; Options > Falcon Extras > Relativity... has a switch to be asked again.
* A world keeps the ground it was made with. Worlds from version 1.0 keep their hills, and the game opens a new world beside them.
* The program is not signed, so Windows may say that it protected your PC: *More info*, then *Run anyway*. You can also build it yourself, below.
* It needs a graphics card with OpenGL 4 (nearly any since 2012).
* From a clone: double-click `play.cmd`, which fetches the same file and starts it.

Press space twice to fly, and T to type a command. `/relativity coast on` takes away the top speed: hold W and get ever faster, let go and you stop. `/relativity boost 90%` shoots you off the way you look, S or `/relativity stop` stops you, and `/lightspeed 5` makes light so slow that walking is enough. Fly away from a blue block: it turns green, yellow, red and then black.

## What you see

### The world bends, and changes colour

What lies ahead crowds together and turns blue, then violet, then black; what lies behind spreads out and turns red. At 99 % the heat of the ground ahead has become visible light.

![Flying over a snowy village at rest and at 30, 50, 70, 90 and 99 percent of the speed of light](docs/screenshots/relativity/flight.jpg)

### Time dilation

The faster you are, the slower your clock goes. Fly off at 99.95 % of the speed of light and come back: for you it took 38 seconds, but at home it is night. The line at the top of the screen says how much faster the world's time runs than yours. Every animal and monster has a clock of its own, too.

![The same village at noon, and at night after a flight of 38 seconds](docs/screenshots/relativity/time-dilation.jpg)

### The Doppler effect

Colours are shifted by calculating with light and not with colour names: red turns green when you fly towards it, and blue turns green when you fly away.

![A wall in 16 colours, seen while flying towards it and away from it](docs/screenshots/relativity/doppler.jpg)

It is worked out for every pixel by its own motion, down to the legs of a running pig and the hot gas that rises in a flame.

![Running animals in shifted colours, and a fire seen from above at three speeds of light](docs/screenshots/relativity/every-pixel.jpg)

### Lengths, and when light left

What flies past is shorter along its way, and the light from its far end set out earlier than that from its near one. So a flock that comes looks drawn out, and one that goes squeezed together.

![A flock of white sheep standing, and running past at 70 percent of the speed of light](docs/screenshots/relativity/contraction.jpg)

### Nothing is faster than light

You see a zombie 20 blocks away where it was a second ago, and it chases you to where *it* sees *you*. A field that changes all at once changes for you from near to far. Redstone, arrows, explosions, your clicks and your blows take their time as well.

![A field that turns orange from near to far, and a row of lamps that redstone lights one after the other](docs/screenshots/relativity/light-delay.jpg)

### The real night sky

41,000 real stars, the Milky Way and the dust in it, with their measured spectra from the ultraviolet to the far infrared, and the cosmic background. So the sky, too, shows what you would see: at 90 % the infrared light of old stars, at 99.8 % the glow of the cold dust, and at 99.9999 % the cosmic background. (Options > Falcon Extras > Relativity... > Real Stars and Milky Way turns it off.)

![The night sky at rest, and at 90, 99.8 and 99.9999 percent of the speed of light](docs/screenshots/relativity/night-sky.jpg)

## Try it

| type this (T opens the chat) | and |
| --- | --- |
| `/lightspeed 20` | light goes 20 blocks a second; `/lightspeed 5` makes walking fast, `/lightspeed off` ends it |
| `/relativity boost 90%` | off you go, the way you look; S or `/relativity stop` stops you |
| `/relativity coast on` | no top speed: hold W and get ever faster |
| hold Z | zoom, and turn the wheel |

`/relativity` lists the rest, and so does the menu: Options > Falcon Extras > Relativity... What is exact, what is approximate and how it is all measured: [docs/RELATIVITY.md](docs/RELATIVITY.md).

### Where its look comes from

The pictures of the blocks, items, animals and menus are those of **[Pixel Perfection Community Edition](https://github.com/Athemis/PixelPerfectionCE)** by XSSheep and its contributors ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). Some were recoloured, cut up or put together anew for this game, and what the pack does not have was made from its own pictures; the scripts in `tools/relativity/` say how, and the results are under the same licence. Thank you! The shapes of the blocks, the menus and the words were made for this game. The tables that the first start fetches were taken from Minecraft by Falcon; they are not in this repository and not in the program, and neither is Minecraft's landscape (see above). RelativityCraft is not made by or affiliated with Mojang or Microsoft; Minecraft is their trademark.

RelativityCraft is a fork of **[Falcon](https://github.com/itarqos5/Falcon) by itarqos5** (Apache License 2.0), which is the whole game underneath: the renderer, the worlds, the mobs, all of it written from scratch. Thank you! What was changed here is listed in [MODIFICATIONS.md](MODIFICATIONS.md). Falcon's own README follows; its releases and launcher are Falcon's, without relativity.

To build the one-file game from source (CMake, Ninja, Python and a C++20 compiler):

```sh
cmake --preset release
cmake --build --preset relativitycraft   # makes dist-relativitycraft/RelativityCraft.exe
```

The first build also fetches the texture pack and the tables (about 5 MB). The one-file game plays with its own files alone. `Falcon.exe`, from the preset `release`, has relativity too and reads the files of a copy of Minecraft that you own, as Falcon does.

---

# Falcon

**A from-scratch C++20 reimplementation (OpenGL, Vulkan and Direct3D fallbacks) of the Minecraft: Java Edition client (26.4)** — the menus, the options screens, and a real singleplayer world with a port of the game's own terrain generator, lighting, physics, inventory, mobs and dimensions. It starts in **16 MB** and a **32-chunk world settles at about 1 GB** (more while it loads).

![A chasm and a lake, rendered by Falcon](docs/screenshots/03-cinematic-chasm.jpg)

More screenshots: `docs/screenshots/`. They show the game's own textures, read from your installation at run time.

## What it is

* **The client's screens**, laid out like the 26.3/26.4 ones: title screen with panorama, Singleplayer and Create New World, Multiplayer, all Options screens, key binds, languages and resource packs.
* **Singleplayer** on a ported world generator: the Overworld's noise terrain, aquifers, surface rules, features and structures; the Nether and the End with their features, structures, mobs, the End fight, portals and gateways; a chunk light engine, smooth lighting, biome tints, flowing water, the game's player physics at 20 ticks a second, survival health/food/XP, block breaking/placing, inventories, crafting, containers and furnaces, redstone, commands, villagers, enchanting, brewing and more. Details are in [docs/GAMEPLAY.md](docs/GAMEPLAY.md) and [docs/SINGLEPLAYER.md](docs/SINGLEPLAYER.md).
* **Multiplayer** with the 26.3 protocol (777): server list pings, joining, remote chunks, entities, blocks, inventory, chat/command signing and online-mode login. See [docs/MULTIPLAYER.md](docs/MULTIPLAYER.md).
* **Rendering and performance**: an OpenGL renderer with occlusion culling, multi-draw, greedy meshing, mip-mapped texture arrays, Distant-Horizons-style LODs in all three dimensions, a Vulkan backend and Direct3D backends. Numbers and methods are in [docs/RENDERING.md](docs/RENDERING.md) and [docs/performance.md](docs/performance.md).
* **Small and fast**: a few MB of RAM at the menu, shrinking mesh buffers, compressed copies of unloaded chunks, background chunk generation and LOD building. Startup, memory and the full command-line reference are in [docs/CLIENT.md](docs/CLIENT.md).

## Not affiliated, and nothing of Minecraft is in here

Falcon is an independent project, **not** made by or affiliated with Mojang or Microsoft; Minecraft is their trademark.
This repository contains **no Minecraft assets, code or data**: no textures, sounds, language files, models, jar files, worlds or generated game data. Falcon reads the files of a copy of the game **you** own, at run time. Without one it cannot run, and tests that need the game's data skip themselves.

The one published piece of the game's data is not in the repository but on the **GitHub release**: `falcon-data-26.3.zip` (about 2.4 MB of data tables the singleplayer world reads). The launcher downloads it and checks its SHA-256; it contains no textures, sounds or code.

## Downloading

The launcher is on the [GitHub release](https://github.com/itarqos5/Falcon/releases): take `FalconLauncher-Windows-x64.zip` (Windows) or `FalconLauncher-linux-x86_64` (Linux), and check them against `SHA256SUMS.txt` (or the `.sha256` file next to the Linux one). Builds, signing and verification are described in [docs/RELEASE.md](docs/RELEASE.md).

## Game assets

Falcon does **not** ship or modify any Minecraft files and never opens the client jar. It reads an *unpacked* `assets` folder (the one containing `minecraft/textures`, `minecraft/lang`, ...). The launcher downloads and unpacks the game for you (under `%LOCALAPPDATA%\Falcon\game\26.4\assets` on Windows), so running `Falcon.exe` directly works afterwards; `--assets <dir>` and `FALCON_ASSETS_DIR` point it elsewhere. The full search order and requirements are in [docs/CLIENT.md](docs/CLIENT.md).

## Build and run

```sh
cmake --preset release          # once (fetches the pinned dependencies)
cmake --build --preset release  # builds and replaces dist/Falcon.exe
cmake --build --preset check    # builds and runs the unit test suites
```

The default build is Release (optimised, stripped, about 2.4 MB); `debug` gives symbols and shares `build/`. `dist/` and `build/` are git-ignored: play from `dist/` (or `dist/Falcon` on Linux). For the launcher: `cmake --preset launcher`, then `cmake --build --preset launcher` (it embeds the client; see [launcher/README.md](launcher/README.md)).

Linux requirements, dependencies, build options, the code layout and contributing rules are in [docs/BUILDING.md](docs/BUILDING.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentation

* [docs/CLIENT.md](docs/CLIENT.md) — screens, options, resource packs, sound and music, the command line, startup, memory and known gaps
* [docs/SINGLEPLAYER.md](docs/SINGLEPLAYER.md) — worlds, playing a world, items, inventories, containers and crafting
* [docs/GAMEPLAY.md](docs/GAMEPLAY.md) — world generation, features and structures, mobs, day/weather, the Nether and End, redstone, commands, effects
* [docs/MULTIPLAYER.md](docs/MULTIPLAYER.md) — the server list and joining a server
* [docs/RENDERING.md](docs/RENDERING.md) — OpenGL, Vulkan, shaders, LODs and rendering internals
* [docs/RELATIVITY.md](docs/RELATIVITY.md) — playing with a slow speed of light, and how it is checked
* [docs/performance.md](docs/performance.md) — measured rendering, memory and startup work
* [docs/TERRAIN.md](docs/TERRAIN.md) — comparing Falcon's world with the real game and with vanilla
* [docs/LOGS.md](docs/LOGS.md) — client logs and crash reports
* [docs/UI.md](docs/UI.md) — the UI library; [docs/JVM.md](docs/JVM.md) — the mod VM; [docs/mods/README.md](docs/mods/README.md) — the mod API; [docs/anticheat.md](docs/anticheat.md) — the server anticheat test rig
* [tools/terrain/README.md](tools/terrain/README.md) — the terrain comparison rig

## License

Falcon is licensed under the [Apache License, Version 2.0](LICENSE). It contains no Minecraft assets or game code: it reads the files of a copy of the game that the player owns (and the data tables of the release, see above). Minecraft is a trademark of Mojang AB / Microsoft; Falcon is not affiliated with them.
