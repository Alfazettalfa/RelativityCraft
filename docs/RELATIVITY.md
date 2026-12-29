# Special relativity

Falcon can be played with a slow speed of light. It is off until you set one:

* in the chat: `/lightspeed 20` (light goes 20 blocks a second), `/lightspeed off`
* in the menu: Options > Falcon Extras > Relativity...
* for one run: `Falcon --speed-of-light 20`; or `speed_of_light:20.0` in `falcon_options.txt`

Between two speeds it changes at once. Turning it on or off leaves the world and opens it again, since other shader programs draw it then. Walking is 4.3
blocks a second, sprinting 5.6 and flying 11 to 22: 5 to 10 makes walking relativistic, 20 to 30 suits flying.

| Command | |
|---|---|
| `/relativity` | how fast you are, and the commands |
| `/relativity speed <n>\|off`, `/lightspeed <n>\|off` | how fast light goes, in blocks a second |
| `/relativity boost 99.9999%` (or `0.9`) | fly the way you look, that fast, until you press S (creative and spectator) |
| `/relativity coast on\|off` | fly with no top speed: ever faster while you hold W, the way you look, and at rest soon after you let go |
| `/relativity invisible <0..1>` | how bright things are in the infrared and the ultraviolet (0: black) |
| `/relativity stop` | stand still |
| `/relativity beaming <0..1>` | how much of the change of brightness is shown (1: what really happens) |
| `/relativity show on\|off` | the line with your speed |

They are Falcon's own: they need none of the game's files, and nothing is sent to a server.

## What it does

* **Movement.** The player's stored velocity is momentum over mass, `w = gamma v`. Keys, gravity and friction act on it exactly as in the game, with no
  limit; the speed over the ground is `w / sqrt(1 + (w / c)^2)`, which is below `c` whatever the push. The same goes for the mobs.
* **Time.** The ticks of the world are world time. A second at the keyboard is a second of the player's own time, in which the world goes on for `gamma`
  seconds. Hunger, breath, burning, status effects and using items go by the player's clock; every mob has its own (`Mob::properTicks`).
* **Where things are seen.** Every point is drawn where its light comes from for the moving eye (aberration). The terrain is cut up on the GPU
  (tessellation), so straight edges bend. The crosshair aims at the block that is seen under it.
* **Light takes time.** Mobs, dropped items, arrows, fireballs, thrown potions and pearls, tridents, rockets, experience, boats, minecarts, falling blocks,
  lit TNT and the fishing bobber are drawn where they were when their light left, as they were then, and one that is gone is seen until its last light has
  come. A block that changes is seen to change when its light arrives. The light of a torch spreads over the blocks round it as fast as light does (and then
  has to come to you). Particles come into the picture when their light does.
* **Mobs see it that way too.** A mob chases, flees, aims at and looks at you, and at other mobs, where its own eyes see them. A blow at somebody who is no
  longer there misses.
* **Colour and brightness.** One rule for everything: blocks, mobs, items, clouds, the sky, the sun. What looks (r, g, b) at rest sends out a spectrum, `r R(w) + g G(w)
  + b B(w)`, plus the glow of a black body of its temperature (288 K; the air 250 K, the sun 5778 K). Seen with the Doppler factor `d` that is `d^5` times the spectrum at `w d`, and the CIE 1931
  observer makes a colour of it. So a blue block that recedes turns teal, green, yellow, orange, red and then black, and a red one that comes at you orange,
  yellow, green, blue, violet and then black. What moves by itself (a mob, a thrown block, an arrow) is shifted by its own motion as well as by yours.
  Outside the visible (380 to 720 nm) things are black, since the game's pictures say nothing of it: `/relativity invisible 0.5` makes them half as bright there as
  at its edge, which shows more of what lies ahead at high speed. From a Doppler factor of about 5 on, the heat of the ground is visible light.
* **Jumping and flying.** A jump is as high as ever, however slow light is: the legs give the energy it takes. Flying goes by the flier's own clock. With no
  top speed (`/relativity coast on`) the rocket pushes with a constant force that is felt aboard, which adds rapidity at a constant rate: 76 % of the speed of light after one second of yours, 99.94 % after four.

The formulas are in `src/util/relativity.cpp`, the clocks in `src/game/game_session_relativity.cpp`, the trails of moving things in
`include/falcon/game/light_trails.hpp`, what mobs see in `src/world/mob_senses.cpp`, and the delayed blocks in `src/render/world_renderer_slow_light.cpp`.

## Very near the speed of light

It works up to 99.9999999999 % (a Lorentz factor of 700,000); past that the numbers cannot tell a speed from light's. Two things to know:

* **You see little, and that is right.** The whole world is squeezed into a disc ahead of you that is about `6 / sqrt(gamma)` radians across in visible light:
  12 degrees at 99.9999 %. Everything else is redshifted into black. The zoom key (Falcon Extras) helps.
* **Slow motion.** At 99.9999 % of 20 blocks a second, one second of yours is 14,000 ticks of the world and 14,000 blocks of the way, some 900 rows of
  chunks. When the PC cannot tick or load that in time, everything (both clocks and the motion) runs slower than life, and the line says by how much. Nothing
  is skipped, so what you see is right. A slower light needs less: with 1 block a second it is 700 blocks a second of yours. A recording (`--record`) runs at
  full speed and waits for the world instead.

## What is approximate, or missing

* A texel is three numbers and not a spectrum, and many spectra look alike. The one used is the plainest: red, green and blue share the visible light among them. A screen cannot show a colour as pure as a spectral
  one, nor brighter than white: white is added, or it is drawn as bright as it goes, in its own hue.
* The light that falls on a moving thing is not shifted on its way there, only on its way from there to you.
* What you do to a block happens at once, though you only see it later; nothing carries your push there at the speed of light. Sound is not delayed.
* A blow, a push or an explosion works at once on what is near it. You hit a mob where it is, not where you see it: aim ahead of one that runs.
* On a server time dilation is off (its clock is its own), other players and its mobs are drawn as it reports them, and it may object to the movement.
* OpenGL only: the game uses it while relativity is on. The far terrain (LODs) is off, and shader packs are not adapted.
* Faces are not merged while it is on (a face of many blocks could not bend), so there is more to draw. The sections are drawn one call each: many of them cut up on the GPU
  in one `glMultiDrawElementsIndirect` hang an Intel Arc about once in six starts.
* Only sections with a triangle that has to be cut go through the tessellation stages (`relativity::staysStraight`, a bound on the safe side): the rest is drawn by a
  program without them, which gives the same picture. In a forest, at 1920 x 1080 on an Intel Arc, that took the card's time for the world from 21 to 4 ms a frame.

## Checking it

`tools/relativity/make_placeholder_game.py <folder>` makes a stand-in for the game's files out of nothing, so this works without a copy of Minecraft:

```sh
python tools/relativity/make_placeholder_game.py out/placeholder_game
python tools/relativity/measure.py dist/Falcon.exe out/placeholder_game out/measure [pictures] [clocks] [walk] [mobs] [shades] [aim] [edits] [turning]
```

`measure.py` flies the hidden game past known blocks at known speeds and compares every pixel, clock and position with predictions of its own
(`pixels.py` casts a ray through each pixel; it shares no code with the game). The pieces it uses also work by hand: `--relativity-log <file>` (a line of JSON a
frame), `--mob-probe <type>:<x>,<y>,<z>[,<vx>,<vy>,<vz>]`, `--world-type flat`, `--world-seed <n>` and `--gamerule <name>=<value>` with `--new-world`,
`--edit X,Y,Z,BLOCK@SECONDS`, and `--cam-path` with `--record`, whose times are world time here. The unit tests are in `tests/test_logic_relativity.cpp`.
