#!/usr/bin/env python3
"""Puts together the game files RelativityCraft plays with.

    python tools/relativity/make_game.py <texture pack> <data tables> <out> [game.zip NAME=FILE ...]

get_sources.py fetches the first two. <out> is a whole game folder, for Falcon.exe and for the checks; game.zip is what RelativityCraft.exe carries: the same without the
data tables, which come from Minecraft and are therefore not handed on (src/stand_in_game.cpp fetches them from Falcon's release).

  <texture pack>  Pixel Perfection Community Edition (https://github.com/Athemis/PixelPerfectionCE), by XSSheep and its contributors, CC BY-SA 4.0. The pictures are
                  its own or changed from them (this script says how), and what comes out of here is under the same licence.
  <data tables>   falcon-data-26.3.zip of Falcon's releases, unpacked: names, numbers, boxes and the models of the animals.

What neither has is made here: the shapes of the blocks (block_shapes.py, block_list.py), the menus, the words. Python 3.9+, standard library only.
"""
import json
import math
import pathlib
import random
import re
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import newer_blocks  # noqa: E402
import pictures  # noqa: E402
from block_list import describe  # noqa: E402
from block_shapes import COLOURS, WOODS, Shapes  # noqa: E402
from pictures import Image  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]

# ---- colours: what everybody knows a block by. The pack's picture is kept, its light and dark spread round this colour ----
TONES = dict(
    stone=(126, 126, 126), dirt=(134, 96, 67), coarse_dirt=(119, 86, 59), cobblestone=(127, 127, 127), sand=(219, 207, 163), red_sand=(190, 102, 33), gravel=(131, 127, 126), bedrock=(85, 85, 85),
    oak_planks=(162, 130, 78), spruce_planks=(115, 85, 49), birch_planks=(192, 175, 121), jungle_planks=(160, 115, 81), acacia_planks=(168, 90, 50), dark_oak_planks=(67, 43, 20), oak_log=(109, 85, 51), spruce_log=(59, 38, 17),
    jungle_log=(85, 68, 25), acacia_log=(103, 97, 87), dark_oak_log=(60, 47, 26), oak_log_top=(151, 122, 73), spruce_log_top=(109, 80, 47), birch_log_top=(193, 179, 135), jungle_log_top=(150, 109, 71), acacia_log_top=(151, 89, 55),
    dark_oak_log_top=(67, 46, 23), sandstone=(216, 203, 156), sandstone_top=(224, 214, 170), sandstone_bottom=(216, 203, 156), cut_sandstone=(218, 206, 160), chiseled_sandstone=(216, 203, 156), red_sandstone=(187, 99, 29), red_sandstone_top=(181, 98, 31),
    red_sandstone_bottom=(186, 99, 29), cut_red_sandstone=(189, 102, 32), chiseled_red_sandstone=(183, 97, 28), bricks=(151, 98, 83), stone_bricks=(122, 122, 122), cracked_stone_bricks=(118, 118, 118), chiseled_stone_bricks=(120, 119, 120), smooth_stone=(159, 159, 159),
    smooth_stone_slab_side=(168, 168, 168), obsidian=(15, 11, 25), netherrack=(98, 38, 38), soul_sand=(81, 62, 51), soul_soil=(76, 58, 47), snow=(249, 254, 254), ice=(146, 184, 254), packed_ice=(142, 180, 250), blue_ice=(116, 168, 253), clay=(161, 166, 179),
    iron_block=(220, 220, 220), gold_block=(246, 208, 62), diamond_block=(98, 237, 228), emerald_block=(42, 203, 88), lapis_block=(31, 67, 140), redstone_block=(176, 25, 5), coal_block=(16, 16, 16), end_stone=(220, 223, 158), end_stone_bricks=(218, 224, 162),
    nether_bricks=(44, 22, 26), red_nether_bricks=(70, 7, 9), quartz_block_side=(236, 230, 223), quartz_block_top=(236, 230, 223), quartz_block_bottom=(237, 230, 224), andesite=(136, 136, 137), polished_andesite=(132, 135, 134), diorite=(189, 188, 189),
    polished_diorite=(193, 193, 195), granite=(149, 103, 86), polished_granite=(154, 107, 89), terracotta=(152, 94, 68), sponge=(196, 192, 75), wet_sponge=(171, 181, 70), furnace_side=(121, 121, 121), furnace_top=(111, 111, 111), purpur_block=(170, 126, 170),
    farmland=(143, 103, 71), farmland_moist=(82, 44, 15), pumpkin_side=(196, 115, 24), melon_side=(114, 146, 30), melon_top=(111, 145, 31), cactus_side=(88, 130, 45), hay_block_side=(166, 136, 38), hay_block_top=(166, 139, 12))
for _wood, _c in dict(oak=(178, 144, 87), spruce=(116, 90, 52), birch=(197, 176, 118), jungle=(172, 133, 85), acacia=(175, 93, 60), dark_oak=(73, 57, 36)).items():
    TONES[f"stripped_{_wood}_log"] = _c
_dyed = dict(
    wool=[(234, 236, 237), (241, 118, 20), (190, 69, 180), (58, 175, 217), (249, 198, 40), (112, 185, 26), (238, 141, 172), (63, 68, 72), (142, 142, 135), (21, 138, 145), (122, 42, 173), (53, 57, 157), (114, 72, 41), (85, 110, 28), (161, 39, 35), (21, 21, 26)],
    concrete=[(207, 213, 214), (224, 97, 1), (169, 48, 159), (36, 137, 199), (241, 175, 21), (94, 169, 24), (214, 101, 143), (55, 58, 62), (125, 125, 115), (21, 119, 136), (100, 32, 156), (45, 47, 143), (96, 60, 32), (73, 91, 36), (142, 33, 33), (8, 10, 15)],
    concrete_powder=[(226, 227, 228), (227, 132, 32), (193, 84, 185), (74, 181, 213), (233, 199, 55), (125, 189, 42), (229, 153, 181), (77, 81, 85), (155, 155, 148), (37, 148, 157), (132, 56, 178), (70, 73, 167), (126, 85, 54), (97, 119, 45), (168, 54, 51), (25, 27, 32)],
    terracotta=[(210, 178, 161), (162, 84, 38), (150, 88, 109), (113, 109, 138), (186, 133, 35), (104, 118, 53), (162, 78, 79), (58, 42, 36), (135, 107, 98), (87, 91, 91), (118, 70, 86), (74, 60, 91), (77, 51, 36), (76, 83, 42), (143, 61, 47), (37, 23, 16)])
for _kind, _list in _dyed.items():
    for _name, _c in zip(COLOURS, _list):
        TONES[f"{_name}_{_kind}"] = _c
GLASS = [(255, 255, 255), (216, 127, 51), (178, 76, 216), (102, 153, 216), (229, 229, 51), (127, 204, 25), (242, 127, 165), (76, 76, 76), (153, 153, 153), (76, 127, 153), (127, 63, 178), (51, 76, 178), (102, 76, 51), (102, 127, 51), (153, 51, 51), (25, 25, 25)]


def light(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


def toned(image, colour, contrast=0.8):
    seen = [light(p) for row in image.rows for p in row if p[3] > 127]
    middle = max(1.0, sum(seen) / max(1, len(seen)))

    def change(r, g, b, a):
        k = max(0.0, 1.0 + (light((r, g, b)) / middle - 1.0) * contrast)
        return (*(min(255, round(v * k)) for v in colour), a)
    return image.map(change)


def grey(image, mean=None):  # (what the game tints: leaves, grass, water)
    seen = [light(p) for row in image.rows for p in row if p[3] > 127]
    k = (mean / max(1.0, sum(seen) / max(1, len(seen)))) if mean else 1.0
    return image.map(lambda r, g, b, a: (*[min(255, round(light((r, g, b)) * k))] * 3, a))


class Game:
    def __init__(self, pack, tables, out):
        self.pack, self.tables, self.out = pathlib.Path(pack) / "assets/minecraft", pathlib.Path(tables), pathlib.Path(out).resolve()
        self.assets, self.made, self.opened = self.out / "assets/minecraft", set(), {}
        self.registry = json.loads((self.tables / "registries.json").read_text(encoding="utf-8"))
        self.blocks = [k.split(":")[1] for k in self.registry["minecraft:block"]["entries"]]
        self.items = [k.split(":")[1] for k in self.registry["minecraft:item"]["entries"]]
        self.models = json.loads((self.tables / "entity-models.json").read_text(encoding="utf-8"))
        self.source = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in (*sorted(ROOT.glob("src/**/*.cpp")), *sorted(ROOT.glob("include/**/*.hpp"))))

    # ---- files ----
    def picture(self, name):  # one of the pack's, or None
        if name not in self.opened:
            path = self.pack / f"textures/{name}.png"
            self.opened[name] = pictures.read(path) if path.exists() else None
        return self.opened[name]

    def save(self, name, image):
        path = self.assets / f"textures/{name}.png"
        image.save(path)
        self.made.add(path)

    def text(self, path, text):
        pictures.KEPT[path] = text.encode()
        self.made.add(path)

    def json(self, name, value):
        self.text(self.assets / name, json.dumps(value, separators=(",", ":")))

    def there(self, name):
        return self.assets / f"textures/{name}.png" in self.made

    # ---- the pictures of the blocks ----
    def block_pictures(self):
        renamed = {"grass": "short_grass", "grass_path_top": "dirt_path_top", "grass_path_side": "dirt_path_side"}
        for path in sorted((self.pack / "textures/block").glob("*.png")):
            name = path.stem
            if name.endswith("_e") or name in ("grass1", "debug", "debug2"):  # (_e: what glows in the dark, for a mod)
                continue
            image = self.picture(f"block/{name}")
            if name in TONES:
                image = toned(image, TONES[name])
            self.save(f"block/{renamed.get(name, name)}", image)
            moving = path.with_suffix(".png.mcmeta")
            if moving.exists():
                self.text(self.assets / f"textures/block/{renamed.get(name, name)}.png.mcmeta", moving.read_text(encoding="utf-8"))
        # stone with something in it: the stone is that of the stone
        stone = pictures.read(self.assets / "textures/block/stone.png")
        for ore in "coal iron gold diamond emerald lapis redstone".split():
            image = self.picture(f"block/{ore}_ore")
            spread = lambda p: max(p[:3]) - min(p[:3])
            is_ore = (lambda p: light(p) < 62) if ore == "coal" else (lambda p: spread(p) > (26 if ore == "iron" else 40))
            self.save(f"block/{ore}_ore", Image(16, 16, rows=[[image.at(x, y) if is_ore(image.at(x, y)) else stone.at(x, y) for x in range(16)] for y in range(16)]))
        # the side of the grass is dirt, and the green on it is tinted like the top
        dirt = pictures.read(self.assets / "textures/block/dirt.png")
        for name, top in (("grass_block_snow", (249, 254, 254)), ("podzol_side", (92, 63, 24)), ("mycelium_side", (111, 99, 101))):
            mask = self.picture("block/grass_block_side_overlay")
            tinted = toned(mask, top)
            self.save(f"block/{name}", Image(16, 16, rows=[list(row) for row in dirt.rows]).paste(tinted, 0, 0))
        self.save("block/grass_block_side", dirt)
        for name, mean in (("grass_block_top", 147), ("grass_block_side_overlay", 150), ("short_grass", 145), ("tall_grass_top", 150), ("tall_grass_bottom", 130), ("fern", 125), ("large_fern_top", 125), ("large_fern_bottom", 125), ("vine", 115), ("lily_pad", 130),
                           ("sugar_cane", 210), ("oak_leaves", 135), ("spruce_leaves", 120), ("birch_leaves", 130), ("jungle_leaves", 150), ("acacia_leaves", 145), ("dark_oak_leaves", 145), ("water_still", 177), ("water_flow", 170), ("melon_stem", 150),
                           ("pumpkin_stem", 150), ("attached_melon_stem", 145), ("attached_pumpkin_stem", 145), ("redstone_dust_dot", 220), ("redstone_dust_line0", 220), ("redstone_dust_line1", 220)):
            source = self.picture(f"block/{ {'short_grass': 'grass'}.get(name, name) }")
            self.save(f"block/{name}", grey(source, mean).map(lambda r, g, b, a: (r, g, b, 180 if name.startswith("water") else a)))
        self.save("block/water_overlay", Image(16, 16, (177, 177, 177, 180)))
        birch = self.picture("block/birch_log")
        self.save("block/birch_log", birch.map(lambda r, g, b, a: (216, 215, 210, a) if light((r, g, b)) > 120 else (52, 50, 45, a)))
        # glass: clear, with a light frame and a glint
        rng = random.Random("glass")
        frame = lambda x, y: x in (0, 15) or y in (0, 15)
        glint = {(2, 5), (3, 4), (4, 3), (5, 2), (2, 7), (3, 6), (12, 13), (13, 12), (11, 14), (13, 10)}
        self.save("block/glass", Image(16, 16, rows=[[(208, 234, 233, 255) if frame(x, y) and rng.random() < 0.96 else (232, 246, 246, 255) if (x, y) in glint else (0, 0, 0, 0) for x in range(16)] for y in range(16)]))
        self.save("block/glass_pane_top", Image(16, 16, (208, 234, 233, 255)))
        for name, c in zip(COLOURS, GLASS):
            self.save(f"block/{name}_stained_glass", Image(16, 16, rows=[[(*c, 190 if frame(x, y) else 150 if (x, y) in glint else 110) for x in range(16)] for y in range(16)]))
            self.save(f"block/{name}_stained_glass_pane_top", Image(16, 16, (*c, 190)))
        # beds and signs are blocks with a shape now, and no longer animals: their pictures are cut out of the old ones
        planks = pictures.read(self.assets / "textures/block/oak_planks.png")
        for c, wool in zip(COLOURS, _dyed["wool"]):
            bed = self.picture(f"entity/bed/{c}")
            sheet = lambda w, h, f: Image(16, 16, rows=[[bed.at(*f(x, y)) if x < w and y < h else (0, 0, 0, 0) for x in range(16)] for y in range(16)])
            for part, v in (("head", 0), ("foot", 22)):
                self.save(f"block/{c}_bed_{part}_top", bed.cut(6, v + 6, 16, 16))
                self.save(f"block/{c}_bed_{part}_west", sheet(16, 6, lambda x, y: (5 - y, v + 6 + x)))
                self.save(f"block/{c}_bed_{part}_east", sheet(16, 6, lambda x, y: (22 + y, v + 21 - x)))
            self.save(f"block/{c}_bed_head_end", sheet(16, 6, lambda x, y: (21 - x, 5 - y)))
            self.save(f"block/{c}_bed_foot_end", sheet(16, 6, lambda x, y: (22 + x, 22 + 5 - y)))
            self.save(f"block/{c}_bed_leg", Image(16, 16, rows=[[planks.at(x, y) for x in range(16)] for y in range(16)]))
        for wood in WOODS:
            sign = self.picture(f"entity/signs/{wood}")
            plank = pictures.read(self.assets / f"textures/block/{wood}_planks.png")
            middle = [sum(p[k] for row in plank.rows for p in row) // 256 for k in range(3)]
            sign = toned(sign, middle)
            for part, box_, size in (("front", (2, 2, 24, 12), (16, 8)), ("back", (28, 2, 24, 12), (16, 8)), ("edge", (2, 0, 24, 2), (16, 8)), ("post", (0, 16, 8, 14), (6, 10))):
                small = sign.cut(*box_).scaled(*size)
                self.save(f"block/{wood}_sign_{part}", Image(16, 16, (*middle, 255)).paste(small, 0, 0))

    # ---- the shapes, and what every item is drawn with ----
    def blocks_and_items(self):
        shapes = Shapes(lambda name: self.there(f"block/{name}"))
        describe(shapes)
        newer_blocks.make(self, shapes, toned)
        for fault in shapes.faults():
            print("  shape", fault)
        known = set(self.blocks)
        self.shown = {}
        missing = set()
        for name, model in shapes.models.items():
            for texture in model.get("textures", {}).values():
                if texture.startswith("minecraft:") and not self.there(texture[10:]):
                    missing.add(texture[10:])
            self.json(f"models/{name}.json", model)
        if missing:
            print("no picture for:", " ".join(sorted(missing)))
        for name, state in shapes.states.items():
            if name in known:
                self.json(f"blockstates/{name}.json", state)
        self.done = {b for b in shapes.states if b in known} | {"air", "cave_air", "void_air"}
        flat = {"translation": [0, 2, 0], "scale": [0.5] * 3}
        generated = {"ground": flat, "head": {"rotation": [0, 180, 0], "translation": [0, 13, 7]}, "fixed": {"rotation": [0, 180, 0]}, "thirdperson_righthand": {"translation": [0, 3, 1], "scale": [0.55] * 3}, "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [0.68] * 3}}
        self.json("models/item/generated.json", dict(parent="builtin/generated", gui_light="front", display=generated))
        held = {"thirdperson_righthand": {"rotation": [0, -90, 55], "translation": [0, 4, 0.5], "scale": [0.85] * 3}, "thirdperson_lefthand": {"rotation": [0, 90, -55], "translation": [0, 4, 0.5], "scale": [0.85] * 3},
                "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [0.68] * 3}, "firstperson_lefthand": {"rotation": [0, 90, -25], "translation": [1.13, 3.2, 1.13], "scale": [0.68] * 3}}
        self.json("models/item/handheld.json", dict(parent="minecraft:item/generated", display={**generated, **held}))
        for name, how in shapes.items.items():
            if isinstance(how, tuple):
                picture = how[1]
                if picture.startswith("item/") and self.there(picture):
                    pass
                elif picture.startswith("item/") and not self.picture(picture):
                    picture = f"block/{name}"
                elif picture.startswith("item/"):
                    self.item_picture(picture[5:])
                self.flat(name, picture)
            else:
                tint = [dict(type="minecraft:grass", downfall=1.0, temperature=0.5)] if name == "grass_block" else [dict(type="minecraft:constant", value={"spruce_leaves": -10380959, "birch_leaves": -8345771, "mangrove_leaves": -7158200}.get(name, -12012264))] if name in ("oak_leaves", "spruce_leaves", "birch_leaves", "jungle_leaves", "acacia_leaves", "dark_oak_leaves", "mangrove_leaves") else None
                self.shown[name] = dict(type="minecraft:model", model=f"minecraft:{how}", **({"tints": tint} if tint else {}))
        for name in ("short_grass", "fern", "tall_grass", "large_fern", "bush"):
            self.shown[name]["tints"] = [dict(type="minecraft:grass", downfall=1.0, temperature=0.5)]
        for name in ("vine", "lily_pad"):
            self.shown[name]["tints"] = [dict(type="minecraft:constant", value=-12012264 if name == "vine" else -9321636)]
        self.plain_items()
        newer_blocks.items(self, toned)
        for name, how in self.shown.items():
            if name in set(self.items):
                self.json(f"items/{name}.json", dict(model=how))

    def item_picture(self, name, image=None):
        if not self.there(f"item/{name}"):
            image = image or self.picture("item/" + ("flower_banner_pattern" if name == "mojang_banner_pattern" else name))  # (no company's sign)
            if name.startswith("netherite_") and name.endswith(("_sword", "_axe", "_pickaxe", "_shovel", "_hoe")):  # (the pack's glow: here they are of dark metal)
                image = image.map(lambda r, g, b, a: (*(round(v * (0.35 + 0.65 * light((r, g, b)) / 170)) for v in (84, 76, 80)), a) if r > g + 18 and r > b + 18 and b > 0.45 * r or min(r, g, b) > 200 else (r, g, b, a))
            self.save(f"item/{name}", image)

    def spawn_egg(self, shell, dots):
        egg = grey(self.picture("item/egg"), 200)
        spots = {(7, 3), (8, 3), (7, 4), (4, 7), (5, 7), (5, 8), (9, 6), (10, 6), (10, 7), (11, 7), (7, 8), (7, 9), (8, 9), (3, 10), (4, 10), (4, 11), (10, 10), (11, 10), (11, 11), (7, 12), (8, 12), (6, 5), (9, 13), (5, 13)}
        shell, dots = egg.tinted(*shell), egg.tinted(*dots)
        return Image(16, 16, rows=[[(dots if (x, y) in spots else shell).at(x, y) for x in range(16)] for y in range(16)])

    def flat(self, name, *layers, held=False, tints=None, model=None):
        self.json(f"models/item/{model or name}.json", dict(parent=f"minecraft:item/{'handheld' if held else 'generated'}", textures={f"layer{k}": f"minecraft:{t}" for k, t in enumerate(layers)}))
        how = dict(type="minecraft:model", model=f"minecraft:item/{model or name}", **({"tints": tints} if tints else {}))
        if not model:
            self.shown[name] = how
        return how

    def plain_items(self):
        other = dict(turtle_scute="scute", enchanted_golden_apple="golden_apple", glistering_melon_slice="glistering_melon_slice", spyglass=None, iron_chain="chain")
        tools = ("_sword", "_axe", "_pickaxe", "_shovel", "_hoe")
        for name in self.items:
            if name in self.shown:
                continue
            picture = other.get(name, name)
            if picture and self.picture(f"item/{picture}"):
                self.item_picture(picture)
                self.flat(name, f"item/{picture}", held=name.endswith(tools) or name in ("stick", "bone", "blaze_rod", "fishing_rod", "carrot_on_a_stick", "warped_fungus_on_a_stick", "bamboo"))
        # the ones that turn, are drawn, or are dyed
        for name, count, prop in (("compass", 32, "compass"), ("clock", 64, "time")):
            entries = []
            for k in range(count):
                self.item_picture(f"{name}_{k:02d}")
                at = (k + count // 2) % count if name == "compass" else k
                entries.append(dict(threshold=float(k), model=self.flat(name, f"item/{name}_{at:02d}", model=f"{name}_{at:02d}")))
            self.shown[name] = dict(type="minecraft:range_dispatch", property=f"minecraft:{prop}", scale=float(count), entries=entries, **({"target": "spawn"} if name == "compass" else {"source": "daytime"}))
        for k in range(3):
            self.item_picture(f"bow_pulling_{k}")
        bow_held = {"thirdperson_righthand": {"rotation": [-80, 260, -40], "translation": [-1, -2, 2.5], "scale": [0.9] * 3}, "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [0.68] * 3}}
        pulls = [self.flat("bow", f"item/bow_pulling_{k}", held=True, model=f"bow_pulling_{k}") for k in range(3)]
        self.item_picture("bow")
        still = self.flat("bow", "item/bow", held=True)
        for name in ("bow", "bow_pulling_0", "bow_pulling_1", "bow_pulling_2"):
            path = self.assets / f"models/item/{name}.json"
            self.json(f"models/item/{name}.json", {**json.loads(pictures.KEPT[path]), "display": bow_held})
        self.shown["bow"] = dict(type="minecraft:condition", property="minecraft:using_item", on_false=still, on_true=dict(type="minecraft:range_dispatch", property="minecraft:use_duration", scale=0.05, fallback=pulls[0], entries=[dict(threshold=0.65, model=pulls[1]), dict(threshold=0.9, model=pulls[2])]))
        for part in ("standby", "arrow", "firework", "pulling_0", "pulling_1", "pulling_2"):
            self.item_picture(f"crossbow_{part}")
        cross = {part: self.flat("crossbow", f"item/crossbow_{part}", held=True, model=f"crossbow_{part}") for part in ("standby", "arrow", "firework", "pulling_0", "pulling_1", "pulling_2")}
        self.shown["crossbow"] = dict(type="minecraft:select", property="minecraft:charge_type", cases=[dict(when="arrow", model=cross["arrow"]), dict(when="rocket", model=cross["firework"])], fallback=dict(
            type="minecraft:condition", property="minecraft:using_item", on_false=cross["standby"], on_true=dict(type="minecraft:range_dispatch", property="minecraft:crossbow/pull", fallback=cross["pulling_0"], entries=[dict(threshold=0.58, model=cross["pulling_1"]), dict(threshold=1.0, model=cross["pulling_2"])])))
        for part in "helmet chestplate leggings boots".split():
            self.item_picture(f"leather_{part}")
            self.item_picture(f"leather_{part}_overlay")
            self.flat(f"leather_{part}", f"item/leather_{part}", f"item/leather_{part}_overlay", tints=[dict(type="minecraft:dye", default=-6265536)])
        self.item_picture("potion_overlay")
        for name in ("potion", "splash_potion", "lingering_potion"):
            self.item_picture(name)
            self.flat(name, "item/potion_overlay", f"item/{name}", tints=[dict(type="minecraft:potion", default=-13083194)])
        self.item_picture("tipped_arrow_base")
        self.item_picture("tipped_arrow_head")
        self.flat("tipped_arrow", "item/tipped_arrow_head", "item/tipped_arrow_base", tints=[dict(type="minecraft:potion", default=-13083194)])
        self.item_picture("firework_star_overlay")
        self.flat("firework_star", "item/firework_star", "item/firework_star_overlay")
        # eggs: the colours of the animal
        eggs = dict(bat="4c3e30 0f0f0f", bee="edc343 43241b", blaze="f6b201 fff87e", cat="efc88e 957256", cave_spider="0c424e a80e0e", chicken="a1a1a1 ff0000", cod="c1a76a e5c48b", cow="443626 a1a1a1", creeper="0da70b 000000", dolphin="223b4d f9f9f9", donkey="534539 867566", drowned="8ff1d7 799c65",
                    elder_guardian="ceccba 747693", enderman="161616 000000", endermite="161616 6e6e6e", evoker="959b9b 1e1c1a", fox="d5b69f cc6920", ghast="f9f9f9 bcbcbc", guardian="5a8272 f17d30", hoglin="c66e55 5f6464", horse="c09e7d eee500", husk="797061 e6cc94", llama="c09e7d 995f40", magma_cube="340000 fcfc00",
                    mooshroom="a00f10 b7b7b7", mule="1b0200 51331d", ocelot="efde7d 564434", panda="e7e7e7 1b1b22", parrot="0da70b ff0000", phantom="43518a 88ff00", pig="f0a5a2 db635f", piglin="995f40 f9f3a4", piglin_brute="592a10 f9f3a4", pillager="532f36 959b9b", polar_bear="f2f2f2 959590", pufferfish="f6b201 37c3f2",
                    rabbit="995f40 734831", ravager="757470 5b5049", salmon="a00f10 0e8474", sheep="e7e7e7 ffb5b5", shulker="946794 4d3852", silverfish="6e6e6e 303030", skeleton="c1c1c1 494949", skeleton_horse="68684f e5e5d8", slime="51a03e 7ebf6e", spider="342d27 a80e0e", squid="223b4d 708899", stray="617677 ddeaea",
                    strider="9c3436 4d494d", trader_llama="eaa430 456296", tropical_fish="ef6915 fff9ef", turtle="e7e7e7 00afaf", vex="7a90a4 e8edf1", villager="563c33 bd8b72", vindicator="959b9b 275e61", wandering_trader="456296 eaa430", witch="340000 51a03e", wither_skeleton="141414 474d4d", wolf="d7d3d3 ceaf96",
                    zoglin="c66e55 e6e6e6", zombie="00afaf 799c65", zombie_horse="315234 97c284", zombie_villager="563c33 799c65", zombified_piglin="ea9393 4c7129")
        rgb = lambda text: tuple(int(text[k:k + 2], 16) for k in (0, 2, 4))
        for animal, pair in eggs.items():
            self.item_picture(f"{animal}_spawn_egg", self.spawn_egg(*map(rgb, pair.split())))
            self.flat(f"{animal}_spawn_egg", f"item/{animal}_spawn_egg")
        # what is drawn like the thing itself
        def special(name, what, base="block/block", **more):
            self.shown[name] = dict(type="minecraft:special", base=f"minecraft:{base}", model=dict(type=f"minecraft:{what}", **more))
        for name, texture in (("chest", "normal"), ("trapped_chest", "trapped"), ("ender_chest", "ender")):
            self.json(f"models/item/{name}.json", dict(parent="minecraft:block/block", display={"gui": {"rotation": [30, 45, 0], "scale": [0.625] * 3}, "firstperson_righthand": {"rotation": [0, 315, 0], "scale": [0.4] * 3}}))
            special(name, "chest", f"item/{name}", texture=f"minecraft:{texture}")
        for c in ("", *(f"{k}_" for k in COLOURS)):
            special(f"{c}shulker_box", "shulker_box", texture=f"minecraft:shulker{'_' + c[:-1] if c else ''}")
        for head in ("skeleton_skull", "wither_skeleton_skull", "player_head", "zombie_head", "creeper_head", "dragon_head", "piglin_head"):
            special(head, "player_head" if head == "player_head" else "head", kind=head.rsplit("_", 1)[0])
        for c in COLOURS:
            special(f"{c}_banner", "banner", color=c)
        self.item_picture("trident")
        self.flat("trident", "item/trident", held=True)
        self.json("models/item/shield.json", dict(gui_light="front", display={"gui": {"rotation": [15, -25, -5], "translation": [2, 3, 0], "scale": [0.65] * 3}, "firstperson_righthand": {"rotation": [0, 180, 5], "translation": [-10, 2, -10], "scale": [1.25] * 3},
                                                                               "thirdperson_righthand": {"rotation": [0, 90, 0], "translation": [10, 6, -4], "scale": [1] * 3}, "ground": {"translation": [4, 4, 2], "scale": [0.25] * 3}}))
        special("shield", "shield", "item/shield")
        special("conduit", "conduit")

    # ---- the rest ----
    def tables_and_tabs(self):
        for path in sorted(self.tables.rglob("*")):
            if path.is_file() and path.name not in ("creative-inventory.json", "entity-models.json"):
                to = self.out / path.relative_to(self.tables)
                pictures.KEPT[to] = path.read_bytes()
                self.made.add(to)
        tabs = json.loads((self.tables / "creative-inventory.json").read_text(encoding="utf-8"))
        name_of = lambda stack: re.search(r'"?id"?:\s*"minecraft:([a-z0-9_]+)"', stack).group(1)
        kept = 0
        for tab in tabs["tabs"]:
            keep = [k for k, stack in enumerate(tab.get("items", [])) if name_of(stack) in self.shown]
            for key in ("items", "lines", "tags"):
                if isinstance(tab.get(key), list) and len(tab[key]) == len(tab.get("items", [])) or key == "items":
                    tab[key] = [tab.get(key, [])[k] for k in keep]
            if tab["id"] == "minecraft:search":
                kept = len({name_of(x) for x in tab["items"]})
        self.text(self.out / "creative-inventory.json", json.dumps(tabs, separators=(",", ":")))
        self.offered = kept


def pack(game, target, extras):
    files = {path.relative_to(game.out).as_posix(): path for path in game.made if game.assets in path.parents}  # (not the tables, which only pass through here)
    files.update((name, pathlib.Path(file)) for name, file in (extra.split("=", 1) for extra in extras))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), pictures.KEPT.get(files[name]) or files[name].read_bytes(), zipfile.ZIP_DEFLATED, 9)
    print(f"{len(files)} files -> {target} ({pathlib.Path(target).stat().st_size} bytes)")


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    game = Game(*sys.argv[1:4])
    game.block_pictures()
    game.blocks_and_items()
    game.tables_and_tabs()
    import game_looks
    game_looks.add(game)
    print(f"{pictures.write_kept(game.out)} files new or changed")
    print(f"{len(game.done)} blocks, {len(game.shown)} items ({game.offered} in the creative inventory) -> {game.out}")
    if len(sys.argv) > 4:
        pack(game, sys.argv[4], sys.argv[5:])


if __name__ == "__main__":
    main()
