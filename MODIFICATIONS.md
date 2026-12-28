# What RelativityCraft changed in Falcon

RelativityCraft is a modified version of [Falcon](https://github.com/itarqos5/Falcon) by itarqos5, forked at commit `ac46993`. Both are under the Apache License 2.0 (see [LICENSE](LICENSE)). As its section 4(b) asks, this says which files were changed; the history of this repository says how.

* **Special relativity** with a slow speed of light: see [docs/RELATIVITY.md](docs/RELATIVITY.md).
* **A crash when a world opens** (about one start in a hundred) on builds made with MinGW: a thread that ended before it was detached could give its record back to the thread library twice. See `include/falcon/util/threads.hpp`.
* **Memory corruption** by thread-local objects with destructors on the same builds: they are pointers now.
* **Chunks and edited sections that were drawn late or never**: a parked worker thread could swallow the wake-up of a job. See `include/falcon/util/priority_pool.hpp`.
* Recordings (`--record`) never open an error window, and scripted worlds can have game rules and timed edits.

## New files

* `docs/RELATIVITY.md`
* `docs/screenshots/relativity.png`
* `include/falcon/game/light_trails.hpp`
* `include/falcon/game/relativity_screen.hpp`
* `include/falcon/util/relativity.hpp`
* `include/falcon/util/threads.hpp`
* `src/game/game_session_relativity.cpp`
* `src/game/relativity_screen.cpp`
* `src/render/world_renderer_slow_light.cpp`
* `src/util/relativity.cpp`
* `src/world/mob_senses.cpp`
* `tests/test_logic_relativity.cpp`
* `tools/relativity/make_placeholder_game.py`
* `tools/relativity/measure.py`
* `tools/relativity/pixels.py`

## Changed files

* `CMakeLists.txt`
* `README.md`
* `docs/CLIENT.md`
* `include/falcon/client.hpp`
* `include/falcon/game/game_options.hpp`
* `include/falcon/game/game_session.hpp`
* `include/falcon/game/screen_services.hpp`
* `include/falcon/gfx/gl.hpp`
* `include/falcon/gfx/shader.hpp`
* `include/falcon/render/async_cull.hpp`
* `include/falcon/render/camera.hpp`
* `include/falcon/render/particle_system.hpp`
* `include/falcon/render/world_renderer.hpp`
* `include/falcon/util/distance_sort.hpp`
* `include/falcon/util/priority_pool.hpp`
* `include/falcon/world/mob.hpp`
* `include/falcon/world/player.hpp`
* `src/client.cpp`
* `src/client_options.cpp`
* `src/d3d11/d3d11_core.cpp`
* `src/d3d9/d3d9_device.cpp`
* `src/game/falcon_extras_screen.cpp`
* `src/game/game_options.cpp`
* `src/game/game_session.cpp`
* `src/game/game_session_blocks.cpp`
* `src/game/game_session_boats.cpp`
* `src/game/game_session_fishing.cpp`
* `src/game/game_session_minecarts.cpp`
* `src/game/game_session_player.cpp`
* `src/game/game_session_projectiles.cpp`
* `src/game/game_session_render.cpp`
* `src/game/game_session_thrown.cpp`
* `src/gfx/shader.cpp`
* `src/main.cpp`
* `src/net/server_pack_downloader.cpp`
* `src/net/server_pinger.cpp`
* `src/net/skin_fetcher.cpp`
* `src/render/entity_draw.hpp`
* `src/render/mob_renderer.cpp`
* `src/render/particle_system.cpp`
* `src/render/sprite_renderer.cpp`
* `src/render/world_renderer.cpp`
* `src/render/world_renderer_draw.cpp`
* `src/render/world_renderer_edit.cpp`
* `src/render/world_renderer_internal.hpp`
* `src/shaderpacks/modrinth.cpp`
* `src/world/features.cpp`
* `src/world/mob.cpp`
* `src/world/mob_brain.hpp`
* `src/world/player.cpp`
* `src/world/player_movement.cpp`
* `src/worldgen/density.cpp`
* `src/worldgen/lod_surface.cpp`
* `tests/CMakeLists.txt`
* `tests/test_client_player_world.cpp`
* `tests/test_logic.cpp`
* `tests/test_logic.hpp`
