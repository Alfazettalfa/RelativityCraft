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

* **Movement.** The velocity of whatever moves is its momentum over its mass, `w = gamma v`: of the player and the mobs, and of arrows, thrown and dropped things, boats, carts, falling
  blocks and lit TNT. Pushes add to it without a limit; the speed over the ground is `w / sqrt(1 + (w / c)^2)`, which is below `c` whatever the push. (An arrow leaves the bow with 60
  blocks a second of momentum. With light at 20 that is 95 % of its speed.) What rubs is the speed: so walking, flying and the mobs have Minecraft's own top speeds wherever those are
  slower than light, and only take longer to get there, the last bit of speed taking more and more momentum. Where they are not, one gets ever closer to light's speed. Flying at a
  sprint is one constant force with nothing against it: the momentum grows by the same every tick, without an end.
* **Nothing acts faster than light.** A click goes out to its block, a blow goes along the look and hits what it meets on its way, a chest opens when the sight of what is in it has come
  back, and an explosion comes to near things first and to far ones later. A block that changes is felt by its neighbours a block's way of light later. Redstone follows from that alone: a
  part looks at itself again when the light of a change has come to it, and sees the parts around it as they were when their light left. So a line of dust passes a signal on at the speed
  of light, and so do rails, comparators and a tripwire. Only what is seen can be aimed at.
* **Time.** The ticks of the world are world time. A second at the keyboard is a second of the player's own time, in which the world goes on for `gamma`
  seconds. Hunger, breath, burning, status effects and using items go by the player's clock; every mob has its own (`Mob::properTicks`).
* **Where things are seen.** Every point is drawn where its light comes from for the moving eye (aberration). The terrain is cut up on the GPU
  (tessellation), so straight edges bend. What moves is shorter along its way. The crosshair aims at the block that is seen under it.
* **Light takes time.** Mobs, dropped items, arrows, fireballs, thrown potions and pearls, tridents, rockets, experience, boats, minecarts, falling blocks,
  lit TNT and the fishing bobber are drawn where they were when their light left, as they were then, and one that is gone is seen until its last light has
  come. A block that changes is seen to change when its light arrives. The light of a torch spreads over the blocks round it as fast as light does (and then
  has to come to you). Particles come into the picture when their light does.
  A mob is not one thing with one speed: each corner of its body is followed back to the moment when its own light left, with the swing of the leg or the turn of the head it is on
  (`BodyPast` in `src/render/mob_renderer.cpp`).
* **Mobs see it that way too.** A mob chases, flees, aims at and looks at you, and at other mobs, where its own eyes see them. A blow at somebody who is no
  longer there misses.
* **Colour and brightness.** One rule for everything: blocks, mobs, items, clouds, the sky, the sun. What looks (r, g, b) at rest sends out a spectrum, `r R(w) + g G(w)
  + b B(w)`, plus the glow of a black body of its temperature (288 K; the air 250 K, the sun 5778 K). Seen with the Doppler factor `d` that is `d^5` times the spectrum at `w d`, and the CIE 1931
  observer makes a colour of it. So a blue block that recedes turns teal, green, yellow, orange, red and then black, and a red one that comes at you orange,
  yellow, green, blue, violet and then black. Every pixel of a picture, on blocks and mobs, is one thing with one place and one velocity, and is shifted by these: a leg that swings back is
  redder than the one that comes forward. So is what you hold, by its swing. Outside the visible (380 to 720 nm) things are black, since the game's pictures say nothing of it:
  `/relativity invisible 0.5` makes them half as bright there as at its edge, which shows more of what lies ahead at high speed. From a Doppler factor of about 5 on, the heat of the ground
  is visible light. What gets brighter than the screen is bent towards the brightest it has, as film does it, so that a picture is not lost in one flat colour.
* **Fire.** The gas in a flame rises, 6.84 m/s times the root of the height as it does over any fire (McCaffrey 1979), and flickers as the picture does: where each pixel has gone in the
  next picture is found by comparing them. Look down into a fire.
* **The sun and the moon** shine with their measured spectra: the TSIS-1 solar spectrum, and that times what lunar soil from Apollo 16 sends back of it.
* **The real sky** (on; "Real Stars and Milky Way" in the menu or `relativity_real_sky:false` gives Minecraft's stars back) is as it is measured, from the ultraviolet to the far infrared:
  * the 41,000 stars down to magnitude 8 where the Hipparcos satellite found them, each a black body of the temperature its colour tells;
  * the light of all the others and what dust scatters of it, at 99 wavelengths from 0.1 to 4.2 um ([Bianchi 2024](https://arxiv.org/abs/2409.15778), from the Gaia and Pioneer 10 and 11
    satellites), told as mixtures of four spectra, which is right to 2 or 3 % for red, green and blue at any shift; its fine structure, down to 2.6 minutes of arc, from the 1.7 billion stars
    in NASA's [Deep Star Maps 2020](https://svs.gsfc.nasa.gov/4851);
  * the glow of the cold dust between the stars, by the map of Schlegel, Finkbeiner and Davis (1998) with the spectrum that COBE measured (Arendt et al. 1998);
  * the cosmic background, 2.7255 K.

  All of it is on one scale of brightness, for an eye that sees ten million times less light than one in the sun, and that gets used to the brightest thing in view. So with growing speed the
  infrared light of old stars comes into view ahead, from some 99 % of the speed of light on the clouds of dust, and at 99.9999 % the cosmic background, which the dust outshines until then: a dot
  straight ahead, much smaller than the moon (use the zoom key, Z, and fly steeply upwards: in a level flight the ground is half of what is ahead). This sky is seen as from outside the air, whose
  own warmth would hide the background.
* **Jumping and flying.** A jump is as high as ever, however slow light is: the legs give the energy it takes. With no
  top speed (`/relativity coast on`) the rocket pushes with a constant force that is felt aboard, which adds rapidity at a constant rate: 76 % of the speed of light after one second of yours, 99.94 % after four.

The formulas are in `src/util/relativity.cpp`, the sky in `src/util/real_sky.cpp`, what is on its way in `src/game/game_session_causality.cpp` and `src/world/redstone.cpp`, the clocks in `src/game/game_session_relativity.cpp`, the trails of moving things in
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
* Some things still act at once: a right click on an animal, a boat or a frame (3 blocks off at most), commands, what an enderman and a portal do, and the pull on experience. A piston
  moves its row of blocks as one stiff piece, when its push could have gone to the far end and back; a door is one thing though it is two blocks. With a light slower than 4 blocks a second
  water flows faster than it. Sound is not delayed.
* What you hold is drawn where it is and not where its light left it. A dropped item's slow turning does not shift its colours, its flight does.
* The sky's spectrum is measured a degree fine. What is finer has the spectrum around it, with as much more or less dust in the way as the colours of the finer map tell. Stars of magnitude 8 to
  11.5 are in no map one by one: their light is spread evenly over a degree or more. The bands of soot in the dust's spectrum (3 to 13 um) are smoothed over, and dust is as warm everywhere (19.4 K).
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
