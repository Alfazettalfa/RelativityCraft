# What RelativityCraft changed in Falcon

RelativityCraft is a modified version of [Falcon](https://github.com/itarqos5/Falcon) by itarqos5, forked at commit `ac46993`. Both are under the Apache License 2.0 (see [LICENSE](LICENSE)). As its section 4(b) asks, this says which files were changed; the history of this repository says how.

* **Special relativity** with a slow speed of light: see [docs/RELATIVITY.md](docs/RELATIVITY.md).
* **A crash when a world opens** (about one start in a hundred) on builds made with MinGW: a thread that ended before it was detached could give its record back to the thread library twice. See `include/falcon/util/threads.hpp`.
* **Memory corruption** by thread-local objects with destructors on the same builds: they are pointers now.
* **Chunks and edited sections that were drawn late or never**: a parked worker thread could swallow the wake-up of a job. See `include/falcon/util/priority_pool.hpp`.
* **A picture that is missing** from the game's files or a resource pack is drawn as the magenta and black "missing texture" and said in the log. It closed the game before.
* **A hang of the graphics card** while relativity is on: the world is no longer drawn with one indirect call for many sections then. See `src/render/world_renderer.cpp`.
* **Dark dots on snow, slabs and paths**: a side that the block next to it hides is not drawn any more, as in Minecraft. See `findFilledSides` in `src/world/mesher.cpp`.
* **Arrows that are stuck in a block** are drawn, the way they flew, where they met it. The zoom key is Z unless it was chosen otherwise, and a new world is in Creative unless one chooses otherwise.
* **RelativityCraft.exe**, the game in one file with game files of its own: see `src/stand_in_game.cpp` and `tools/relativity/make_game.py`. It asks before it fetches Minecraft's landscape from Mojang: see `src/game/landscape.cpp`.
* Recordings (`--record`) never open an error window, and scripted worlds can have game rules and timed edits.

## New files

* `.gitattributes`
* `docs/RELATIVITY.md`
* `docs/THIRD_PARTY_LICENSES.txt`
* `docs/screenshots/relativity/contraction.jpg`
* `docs/screenshots/relativity/doppler.jpg`
* `docs/screenshots/relativity/every-pixel.jpg`
* `docs/screenshots/relativity/flight.jpg`
* `docs/screenshots/relativity/light-delay.jpg`
* `docs/screenshots/relativity/night-sky.jpg`
* `docs/screenshots/relativity/take-off.webp`
* `docs/screenshots/relativity/time-dilation.jpg`
* `include/falcon/game/landscape.hpp`
* `include/falcon/game/light_trails.hpp`
* `include/falcon/game/relativity_screen.hpp`
* `include/falcon/render/picture_flow.hpp`
* `include/falcon/stand_in_game.hpp`
* `include/falcon/util/real_sky.hpp`
* `include/falcon/util/relativity.hpp`
* `include/falcon/util/threads.hpp`
* `play.cmd`
* `resources/milky_way.bin`
* `src/game/game_session_causality.cpp`
* `src/game/game_session_relativity.cpp`
* `src/game/landscape.cpp`
* `src/game/relativity_screen.cpp`
* `src/render/picture_flow.cpp`
* `src/render/world_renderer_slow_light.cpp`
* `src/stand_in_game.cpp`
* `src/util/real_sky.cpp`
* `src/util/relativity.cpp`
* `src/util/sky_data.cpp`
* `src/world/mob_senses.cpp`
* `tests/test_logic_relativity.cpp`
* `tools/relativity/block_list.py`
* `tools/relativity/block_shapes.py`
* `tools/relativity/game_looks.py`
* `tools/relativity/get_sources.py`
* `tools/relativity/make_game.py`
* `tools/relativity/make_milky_way.py`
* `tools/relativity/make_placeholder_game.py`
* `tools/relativity/make_sky.py`
* `tools/relativity/measure.py`
* `tools/relativity/newer_blocks.py`
* `tools/relativity/pictures.py`
* `tools/relativity/pixels.py`

## Changed files

* `.gitignore`
* `CMakeLists.txt`
* `CMakePresets.json`
* `README.md`
* `cmake/legacy_tls.cmake`
* `docs/CLIENT.md`
* `include/falcon/assets/resource_manager.hpp`
* `include/falcon/assets/zip_archive.hpp`
* `include/falcon/client.hpp`
* `include/falcon/game/game_options.hpp`
* `include/falcon/game/game_session.hpp`
* `include/falcon/game/screen_services.hpp`
* `include/falcon/gfx/gl.hpp`
* `include/falcon/gfx/shader.hpp`
* `include/falcon/gfx/texture_manager.hpp`
* `include/falcon/net/server_pack_downloader.hpp`
* `include/falcon/platform/dirs.hpp`
* `include/falcon/render/async_cull.hpp`
* `include/falcon/render/block_models.hpp`
* `include/falcon/render/camera.hpp`
* `include/falcon/render/hand_renderer.hpp`
* `include/falcon/render/mob_renderer.hpp`
* `include/falcon/render/particle_system.hpp`
* `include/falcon/render/world_renderer.hpp`
* `include/falcon/ui/gui_graphics.hpp`
* `include/falcon/ui/sprite_manager.hpp`
* `include/falcon/util/distance_sort.hpp`
* `include/falcon/util/priority_pool.hpp`
* `include/falcon/world/block_physics.hpp`
* `include/falcon/world/block_render.hpp`
* `include/falcon/world/fishing.hpp`
* `include/falcon/world/level_info.hpp`
* `include/falcon/world/mesher.hpp`
* `include/falcon/world/mob.hpp`
* `include/falcon/world/new_world.hpp`
* `include/falcon/world/player.hpp`
* `include/falcon/world/raycast.hpp`
* `include/falcon/world/redstone.hpp`
* `src/assets/image.cpp`
* `src/assets/resource_manager.cpp`
* `src/client.cpp`
* `src/client_options.cpp`
* `src/d3d11/d3d11_core.cpp`
* `src/d3d9/d3d9_device.cpp`
* `src/game/create_world_screen.cpp`
* `src/game/falcon_extras_screen.cpp`
* `src/game/game_options.cpp`
* `src/game/game_session.cpp`
* `src/game/game_session_blocks.cpp`
* `src/game/game_session_blockuse.cpp`
* `src/game/game_session_boats.cpp`
* `src/game/game_session_containers.cpp`
* `src/game/game_session_dimensions.cpp`
* `src/game/game_session_fishing.cpp`
* `src/game/game_session_minecarts.cpp`
* `src/game/game_session_player.cpp`
* `src/game/game_session_potions.cpp`
* `src/game/game_session_projectiles.cpp`
* `src/game/game_session_render.cpp`
* `src/game/game_session_thrown.cpp`
* `src/game/mod_screen.cpp`
* `src/game/remote_container_screen.cpp`
* `src/game/title_screen.cpp`
* `src/gfx/shader.cpp`
* `src/gfx/texture_manager.cpp`
* `src/main.cpp`
* `src/net/server_pack_downloader.cpp`
* `src/net/server_pinger.cpp`
* `src/net/skin_fetcher.cpp`
* `src/platform/dirs.cpp`
* `src/render/block_models.cpp`
* `src/render/entity_draw.hpp`
* `src/render/hand_renderer.cpp`
* `src/render/mob_renderer.cpp`
* `src/render/particle_system.cpp`
* `src/render/sprite_renderer.cpp`
* `src/render/world_renderer.cpp`
* `src/render/world_renderer_draw.cpp`
* `src/render/world_renderer_edit.cpp`
* `src/render/world_renderer_internal.hpp`
* `src/shaderpacks/modrinth.cpp`
* `src/ui/sprite_manager.cpp`
* `src/world/block_physics.cpp`
* `src/world/boat.cpp`
* `src/world/features.cpp`
* `src/world/item_entity.cpp`
* `src/world/level_info.cpp`
* `src/world/mesher.cpp`
* `src/world/minecart.cpp`
* `src/world/mob.cpp`
* `src/world/mob_brain.hpp`
* `src/world/mob_special.cpp`
* `src/world/new_world.cpp`
* `src/world/player.cpp`
* `src/world/player_movement.cpp`
* `src/world/raycast.cpp`
* `src/world/redstone.cpp`
* `src/world/xp_orb.cpp`
* `src/worldgen/density.cpp`
* `src/worldgen/lod_surface.cpp`
* `tests/CMakeLists.txt`
* `tests/test_client.cpp`
* `tests/test_client_audio_zip_save.cpp`
* `tests/test_client_mesh_player.cpp`
* `tests/test_client_options_world.cpp`
* `tests/test_client_player_world.cpp`
* `tests/test_logic.cpp`
* `tests/test_logic.hpp`
* `tests/test_support.hpp`
* `tests/test_world_rules.cpp`
