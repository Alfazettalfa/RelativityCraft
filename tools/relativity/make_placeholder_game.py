#!/usr/bin/env python3
"""Makes a stand-in for the game's files, so Falcon can be run and measured on a PC with no copy of the game.

    python tools/relativity/make_placeholder_game.py build/placeholder_game
    python tools/relativity/make_placeholder_game.py build/placeholder_game game.zip NAME=FILE ...   (also packs them, with the files named)

Everything is generated here: patterns, a plain 5x7 font, box animals and small tables in the format Falcon reads. Nothing in it comes from
Minecraft, and it is not a substitute for it. Run Falcon with --assets <out>/assets. Python 3.9+, standard library only.
"""
import json
import math
import pathlib
import random
import re
import struct
import sys
import zipfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
MADE = set()  # the files of this run


def png(path, width, height, pixel):
    """pixel(x, y) -> (r, g, b, a)"""
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            rows += bytes(max(0, min(255, int(v))) for v in pixel(x, y))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    MADE.add(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) +
                     chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b""))


# Columns of a 5x7 font, bit 0 at the top, for the characters 32..126.
FONT = """0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649552250 0005030000 001C224100 0041221C00 14083E0814 08083E0808
0050300000 0808080808 0060600000 2010080402 3E5149453E 00427F4000 4261514946 2141454B31 1814127F10 2745454539 3C4A494930 0171090503
3649494936 064949291E 0036360000 0056360000 0814224100 1414141414 0041221408 0201510906 324979413E 7E1111117E 7F49494936 3E41414122
7F4141221C 7F49494941 7F09090901 3E4149497A 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F020C027F 7F0408107F 3E4141413E
7F09090906 3E4151215E 7F09192946 4649494931 01017F0101 3F4040403F 1F2040201F 3F4038403F 6314081463 0708700807 6151494543 007F414100
0204081020 0041417F00 0402010204 4040404040 0001020400 2054545478 7F48444438 3844444420 384444487F 3854545418 087E090102 0C5252523E
7F08040478 00447D4000 2040443D00 7F10284400 00417F4000 7C04180478 7C08040478 3844444438 7C14141408 081414187C 7C08040408 4854545420
043F444020 3C4040207C 1C2040201C 3C4030403C 4428102844 0C5050503C 4464544C44 0008364100 00007F0000 0041360800 1008081008""".split()

def written(words):
    """Which dots of a line of text are lit: 6 to a letter across, 7 down."""
    letters = [bytes.fromhex(FONT[ord(c) - 32]) for c in words]
    return lambda x, y: 0 <= x < 6 * len(letters) and 0 <= y < 7 and x % 6 < 5 and letters[x // 6][x % 6] >> y & 1


SOLID = dict(solid_render=True, can_occlude=True, full_collision=True, dampening=15, hardness=1.5)
PLAIN = {  # the markers: one flat colour, so a pixel of them can be compared with the theory
    "white_concrete": (230, 230, 230), "red_concrete": (200, 40, 40), "green_concrete": (40, 170, 50), "blue_concrete": (45, 60, 200),
    "yellow_concrete": (230, 200, 40), "orange_concrete": (225, 110, 25), "cyan_concrete": (25, 150, 160), "purple_concrete": (120, 40, 170),
    "black_concrete": (20, 20, 24), "gray_concrete": (110, 110, 112),
}
NOISE = {
    "stone": (126, 126, 128, 12), "dirt": (122, 86, 58, 14), "grass_block": (98, 158, 62, 16), "bedrock": (70, 70, 74, 30), "sand": (218, 206, 158, 8),
    "gravel": (134, 128, 124, 24), "cobblestone": (118, 118, 120, 26), "deepslate": (76, 76, 82, 12), "oak_planks": (170, 134, 82, 8),
    "oak_log": (110, 84, 50, 14), "bricks": (152, 88, 72, 10), "glowstone": (246, 208, 120, 22), "ice": (150, 186, 240, 8), "snow_block": (240, 246, 250, 4),
}
LEVELS = [str(i) for i in range(16)]


def block_table():
    blocks = [("air", {}, dict(replaceable=True, skylight_down=True))]
    for name in NOISE:
        schema = {"axis": ["x", "y", "z"]} if name in ("oak_log", "deepslate") else {"snowy": ["true", "false"]} if name == "grass_block" else {}
        facts = dict(SOLID)
        if name == "glowstone":
            facts["emission"] = 15
        if name == "ice":
            facts["friction"] = 0.98
        blocks.append((name, schema, facts))
    blocks += [(name, {}, dict(SOLID)) for name in PLAIN]
    fluid = dict(liquid=True, replaceable=True, skylight_down=True, dampening=1)
    blocks += [("water", {"level": LEVELS}, fluid), ("lava", {"level": LEVELS}, dict(fluid, emission=15))]
    return blocks


def texture(assets, name):
    rng = random.Random(name)
    grain = [[rng.uniform(-1, 1) for _ in range(16)] for _ in range(16)]
    if name in PLAIN:
        r, g, b = PLAIN[name]
        return png(assets / f"textures/block/{name}.png", 16, 16, lambda x, y: (r, g, b, 255))
    r, g, b, amount = NOISE[name]

    def pixel(x, y):
        shade = grain[y][x] * amount
        if name in ("bricks", "oak_planks", "cobblestone") and (y % 4 == 3 or (x + (y // 4 % 2) * 4) % 8 == 7):
            shade -= 34
        elif x in (0, 15) or y in (0, 15):  # (the edge of every block shows: it is what makes a bent grid visible)
            shade -= 16
        return r + shade, g + shade, b + shade, 255

    png(assets / f"textures/block/{name}.png", 16, 16, pixel)


def box(x0, y0, z0, x1, y1, z1, shade_v):
    """Six quads (sixteenths of a block, y down as the entity models have it) that all read one patch of the picture."""
    u, v = 0.25, shade_v
    faces = [
        ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (1, 0, 0)), ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
        ([(x1, y0, z1), (x0, y0, z1), (x0, y0, z0), (x1, y0, z0)], (0, -1, 0)), ([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0)),
        ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0, 0, -1)), ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
    ]
    return dict(polygons=[[[*p, u, v] for p in quad] for quad, _ in faces], normals=[list(n) for _, n in faces])


def part(pose, shape=None, children=None):
    out = dict(pose=[*pose, 0, 0, 0, 1, 1, 1])
    out.update(shape or dict(polygons=[], normals=[]))
    out["children"] = children or {}
    return out


# How a block is held, dropped and shown in the inventory: turned to show three sides, and small.
SMALL = {
    "gui": {"rotation": [30, 225, 0], "scale": [0.625, 0.625, 0.625]}, "ground": {"translation": [0, 3, 0], "scale": [0.25, 0.25, 0.25]},
    "fixed": {"scale": [0.5, 0.5, 0.5]}, "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375, 0.375, 0.375]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4, 0.4, 0.4]}, "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.4, 0.4, 0.4]},
}

# The windows: how large, where the slots are (the corners of their insides), and how large the picture is.
grid = lambda x, y, columns, rows: [(x + 18 * c, y + 18 * r) for r in range(rows) for c in range(columns)]
carried = lambda x=8, y=84: grid(x, y, 9, 3) + grid(x, y + 58, 9, 1)
FURNACE = (176, 166, [(56, 17), (56, 53), (116, 35)] + carried())
WINDOWS = {
    "inventory": (176, 166, grid(8, 8, 1, 4) + [(77, 62), (154, 28)] + grid(98, 18, 2, 2) + carried()),
    "creative_inventory/tab_items": (195, 136, grid(9, 18, 9, 5) + grid(9, 112, 9, 1)),
    "creative_inventory/tab_item_search": (195, 136, grid(9, 18, 9, 5) + grid(9, 112, 9, 1)),
    "creative_inventory/tab_inventory": (195, 136, [(54, 6), (54, 33), (108, 6), (108, 33), (35, 20), (173, 112)] + grid(9, 54, 9, 3) + grid(9, 112, 9, 1)),
    "generic_54": (176, 222, grid(8, 18, 9, 6) + carried(8, 140)),
    "shulker_box": (176, 166, grid(8, 18, 9, 3) + carried()),
    "dispenser": (176, 166, grid(62, 17, 3, 3) + carried()),
    "hopper": (176, 133, grid(44, 20, 5, 1) + carried(8, 51)),
    "crafting_table": (176, 166, grid(30, 17, 3, 3) + [(124, 35)] + carried()),
    "crafter": (176, 166, grid(26, 17, 3, 3) + [(134, 35)] + carried()),
    "furnace": FURNACE, "blast_furnace": FURNACE, "smoker": FURNACE,
    "brewing_stand": (176, 166, [(56, 51), (79, 58), (102, 51), (79, 17), (17, 17)] + carried()),
    "anvil": (176, 166, [(27, 47), (76, 47), (134, 47)] + carried()),
    "enchanting_table": (176, 166, [(15, 47), (35, 47)] + carried()),
    "grindstone": (176, 166, [(49, 19), (49, 40), (129, 34)] + carried()),
    "stonecutter": (176, 166, [(20, 33), (143, 33)] + carried()),
    "loom": (176, 166, [(13, 26), (33, 26), (23, 45), (143, 57)] + carried()),
    "smithing": (176, 166, [(8, 48), (26, 48), (44, 48), (98, 48)] + carried()),
    "cartography_table": (176, 166, [(15, 15), (15, 52), (145, 39)] + carried()),
    "beacon": (230, 219, [(136, 110)] + carried(36, 137)),
    "horse": (176, 166, [(8, 18), (8, 36)] + carried()),
    "villager": (276, 166, [(136, 37), (162, 37), (220, 37)] + carried(108, 84)),
}


def window(path, width, height, slots, size=(256, 256)):
    """A light panel with a dark rim and a well for every slot."""
    rows = [[(0, 0, 0, 0)] * size[0] for _ in range(size[1])]
    for y in range(height):
        for x in range(width):
            edge = min(x, y, width - 1 - x, height - 1 - y)
            rows[y][x] = (30, 34, 44, 255) if edge == 0 else (236, 238, 242, 255) if edge == 1 else (196, 200, 208, 255)
    for left, top in slots:
        for y in range(top - 1, top + 17):
            for x in range(left - 1, left + 17):
                rim = x in (left - 1, left + 16) or y in (top - 1, top + 16)
                rows[y][x] = (104, 110, 124, 255) if rim else (146, 152, 164, 255)
    png(path, *size, lambda x, y: rows[y][x])


def animal(length, width, body, legs, head):
    top = 24 - legs - body
    leg = lambda: box(-2, 0, -2, 2, legs, 2, 0.75)
    parts = {
        "body": part((0, top, 0), box(-width / 2, 0, -length / 2, width / 2, body, length / 2, 0.25)),
        "head": part((0, top + 1, -length / 2), box(-head / 2, -head / 2, -head, head / 2, head / 2, 0, 0.5)),
    }
    for name, sx, sz in (("right_hind_leg", -1, 1), ("left_hind_leg", 1, 1), ("right_front_leg", -1, -1), ("left_front_leg", 1, -1)):
        parts[name] = part((sx * (width / 2 - 2), 24 - legs, sz * (length / 2 - 2)), leg())
    return part((0, 0, 0), children=parts)


def write_text(path, text):
    MADE.add(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


VAGUE = {"title", "tooltip", "description", "desc", "info", "message", "name", "label", "text", "header", "header2", "question", "narration"}


def plain_words(key):
    """What a key of the language file is likely to say: "deathScreen.respawn" is "Respawn"."""
    parts = key.split(".")
    while len(parts) > 2 and parts[-1] in VAGUE:
        parts.pop()
    last = parts[-2] if parts[-1] in VAGUE and len(parts) == 2 else parts[-1]
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|_", " ", last).lower()
    return words[:1].upper() + words[1:]


def pack(out, target, extras):
    """The files of this run in one zip, the same bytes every time."""
    files = {path.relative_to(out).as_posix(): path for path in MADE}
    files.update((name, pathlib.Path(file)) for name, file in (extra.split("=", 1) for extra in extras))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), files[name].read_bytes(), zipfile.ZIP_DEFLATED, 9)
    print(f"{len(files)} files -> {target} ({pathlib.Path(target).stat().st_size} bytes)")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1]).resolve()
    assets = out / "assets" / "minecraft"
    write = lambda path, value: write_text(path, json.dumps(value, separators=(",", ":")))

    # ---- the tables ----
    blocks = block_table()
    states, defaults, model_states = [], {}, {}
    for name, schema, facts in blocks:
        combos = [{}]
        for key, values in schema.items():
            combos = [dict(c, **{key: v}) for c in combos for v in values]
        first = len(states)
        defaults[f"minecraft:{name}"] = first + (1 if name in ("grass_block", "oak_log", "deepslate") else 0)
        if schema:
            model_states[f"minecraft:{name}"] = dict(schema=schema, states=combos)
        for _ in combos:
            state = dict(id=len(states), render_shape="INVISIBLE" if name == "air" else "MODEL", push="PUSH_PULL", item=f"minecraft:{name}", friction=0.6,
                         speed_factor=1.0, jump_factor=1.0, sound=dict(volume=1.0, pitch=1.0, step=dict(id="minecraft:block.stone.step")))
            state.update(facts)
            if "full_collision" in facts:  # what the cursor can hit, and the lines drawn round it
                corners = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
                state["outline"] = [[0, 0, 0, 1, 1, 1]]
                state["outline_edges"] = [[*p, *q] for p in corners for q in corners if p < q and sum(m != n for m, n in zip(p, q)) == 1]
            states.append(state)
    ids = lambda names: {"entries": {f"minecraft:{n}": {"protocol_id": i} for i, n in enumerate(names)}}
    items = [name for name, _, _ in blocks if name not in ("water", "lava")]
    write(out / "registries.json", {"minecraft:block": ids([b[0] for b in blocks]), "minecraft:item": ids(items)})
    write(out / "model-states.json", model_states)
    write(out / "gameplay-facts.json", dict(states=states))
    write(out / "facts.json", dict(states=[], defaults=defaults))
    write(out / "items.json", {f"minecraft:{n}": {"minecraft:item_model": f"minecraft:{n}"} for n in items})
    animals = dict(pig=(16, 10, 8, 6, 8), cow=(18, 12, 10, 12, 8), sheep=(16, 8, 6, 12, 6), chicken=(8, 6, 6, 5, 4), wolf=(12, 6, 6, 8, 6))
    write(out / "entity-models.json", {f"minecraft:{n}#main": animal(*size) for n, size in animals.items()})

    # ---- the pictures and models ----
    for name in [*NOISE, *PLAIN]:
        texture(assets, name)
        write(assets / f"blockstates/{name}.json", dict(variants={"": dict(model=f"minecraft:block/{name}")}))
        faces = {f: dict(texture="#all", cullface=f) for f in ("down", "up", "north", "south", "west", "east")}
        write(assets / f"models/block/{name}.json", dict(display=SMALL, textures=dict(all=f"minecraft:block/{name}"), elements=[{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}]))
        write(assets / f"items/{name}.json", dict(model=dict(type="minecraft:model", model=f"minecraft:block/{name}")))
    for name, colour in (("water", (50, 90, 210, 170)), ("lava", (230, 100, 20, 255))):
        for kind in ("still", "flow"):
            png(assets / f"textures/block/{name}_{kind}.png", 16, 16, lambda x, y: colour)
    # Strong colours: white or grey stays what it is when its light shifts a little, but green turns orange in what walks away and blue in what comes near.
    coats = {"pig/pig_temperate": (250, 80, 110), "cow/cow_temperate": (205, 60, 45), "sheep/sheep": (70, 245, 80), "chicken/chicken_temperate": (250, 205, 40), "wolf/wolf": (110, 240, 170)}
    for path, (r, g, b) in coats.items():
        png(assets / f"textures/entity/{path}.png", 8, 8, lambda x, y: [(r, g, b, 255), (r, g, b, 255), (r * .9, g * .9, b * .9, 255), (r * .7, g * .7, b * .7, 255)][y // 2])
    for stage in range(10):
        png(assets / f"textures/block/destroy_stage_{stage}.png", 16, 16, lambda x, y: (0, 0, 0, 150 if (x * 7 + y * 11) % 16 <= stage else 0))
    disc = lambda x, y: (255, 250, 220, 255) if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 70 else (0, 0, 0, 0)
    png(assets / "textures/environment/celestial/sun.png", 32, 32, disc)
    png(assets / "textures/environment/celestial/moon/full_moon.png", 32, 32, disc)
    # The clouds: a map of 128 x 128 cells that repeats, where waves of a few sizes add up. Most of the sky is free.
    rng = random.Random("clouds")
    waves = [(2 * math.pi * rng.randint(-n, n) / 128, 2 * math.pi * rng.randint(-n, n) / 128, rng.uniform(0, 7)) for n in (4, 6, 9, 13, 18, 24) for _ in range(5)]
    cloudy = lambda x, y: sum(math.sin(a * x + b * y + c) for a, b, c in waves) > 4.5
    png(assets / "textures/environment/clouds.png", 128, 128, lambda x, y: (255, 255, 255, 255) if cloudy(x, y) else (0, 0, 0, 0))  # (the game goes by the brightness)
    png(assets / "textures/entity/player/wide/steve.png", 64, 64, lambda x, y: (186, 140, 112, 255))

    # ---- the menus: a plain picture for every one the source names ----
    names, pictures = set(), set()
    for source in (*ROOT.glob("src/**/*.cpp"), *ROOT.glob("include/**/*.hpp")):
        text = source.read_text(encoding="utf-8", errors="ignore")
        names |= set(re.findall(r'"([a-z0-9_]+(?:/[a-z0-9_]+)+)"', text))
        pictures |= set(re.findall(r'"(textures/[a-z0-9_/]+\.png)"', text))
        pictures |= {f"textures/{name}" for name in re.findall(r'"((?:gui|misc|entity|mob_effect)/[a-z0-9_/]+\.png)"', text)}
    hearts = [k + h + f + b for k in ("", "poisoned_", "withered_", "absorbing_", "frozen_") for h in ("", "hardcore_") for f in ("full", "half") for b in ("", "_blinking")]
    names |= {f"hud/heart/{n}" for n in hearts + ["container", "container_blinking", "container_hardcore", "container_hardcore_blinking"]}  # (put together at run time)
    names |= {f"container/creative_inventory/tab_{row}_{state}_{k}" for row in ("top", "bottom") for state in ("selected", "unselected") for k in range(1, 8)}
    names |= {f"container/enchanting_table/level_{k}{end}" for k in (1, 2, 3) for end in ("", "_disabled")}
    names |= {f"container/{kind}/{part}_progress" for kind in ("furnace", "blast_furnace", "smoker") for part in ("burn", "lit")}
    names |= {f"advancements/{frame}_frame_{state}" for frame in ("task", "goal", "challenge") for state in ("obtained", "unobtained")}
    names |= {f"advancements/tab_above_{place}{end}" for place in ("left", "middle", "right") for end in ("", "_selected")}
    names |= {f"recipe_book/crafting_overlay{able}{lit}" for able in ("", "_disabled") for lit in ("", "_highlighted")}
    names |= {f"world_list/{name}{end}" for name in ("join", "warning", "error", "marked_join") for end in ("", "_highlighted")}
    names |= {f"hud/food_{fill}_hunger" for fill in ("empty", "half", "full")}
    for name, (width, height, slots) in WINDOWS.items():
        window(assets / f"textures/gui/container/{name}.png", width, height, slots, (512, 256) if name == "villager" else (256, 256))
    window(assets / "textures/gui/recipe_book.png", 147, 166, [])
    window(assets / "textures/gui/book.png", 192, 192, [])
    window(assets / "textures/gui/container/gamemode_switcher.png", 125, 75, [], (128, 128))
    png(assets / "textures/gui/advancements/window.png", 256, 256, lambda x, y: (196, 200, 208, 255) if x < 252 and y < 140 and not (9 <= x < 243 and 18 <= y < 131) else (0, 0, 0, 0))
    for name in ("powder_snow_outline", "pumpkinblur", "spyglass_scope", "underwater"):  # (laid over the whole picture)
        png(assets / f"textures/misc/{name}.png", 1, 1, lambda x, y: (0, 0, 0, 0))
    for name in names:
        path = assets / f"textures/gui/sprites/{name}.png"
        if not name.startswith(("textures/", "block/", "item/", "entity/", "models/")):
            lit = 150 if "highlighted" in name or "full" in name or "selection" in name else 96
            clear = "crosshair" not in name and name.startswith("hud/")
            png(path, 16, 16, lambda x, y: (255, 255, 255, 255 if x == 8 or y == 8 else 0) if "crosshair" in name else
                (lit, lit, lit, 160 if clear else 255) if 0 < x < 15 and 0 < y < 15 else (30, 30, 30, 200 if clear else 255))
    for name in pictures:
        if assets / name not in MADE:
            grey = 0 if "vignette" in name else 90  # (the vignette is taken away from the picture: black leaves it alone)
            png(assets / name, 16, 16, lambda x, y: (grey, grey, grey, 255))
    for face in range(6):
        png(assets / f"textures/gui/title/background/panorama_{face}.png", 16, 16, lambda x, y: (60, 80 + 4 * y, 120, 255))
    png(assets / "textures/gui/title/background/panorama_overlay.png", 1, 1, lambda x, y: (0, 0, 0, 0))
    for name, w, h, words, wide, tall in (("minecraft", 256, 64, "RelativityCraft", 2, 4), ("minceraft", 256, 64, "RelativityCraft", 2, 4), ("edition", 128, 16, "light is slow here", 1, 1)):
        lit, left, top = written(words), (w - 6 * wide * len(words)) // 2, 8 if h > 16 else 3
        png(assets / f"textures/gui/title/{name}.png", w, h, lambda x, y: (255, 255, 255, 255 if lit((x - left) // wide, (y - top) // tall) else 0))

    # ---- text ----
    glyph = lambda c: bytes.fromhex(FONT[c - 32]) if 32 <= c <= 126 else None

    def letter(x, y):
        columns = glyph(y // 8 * 16 + x // 8)
        on = columns is not None and x % 8 < 5 and y % 8 < 7 and columns[x % 8] >> (y % 8) & 1
        return 255, 255, 255, 255 if on else 0

    png(assets / "textures/font/ascii.png", 128, 128, letter)
    chars = ["".join(chr(r * 16 + c) if 32 <= r * 16 + c <= 126 else "\0" for c in range(16)) for r in range(16)]
    write(assets / "font/default.json", dict(providers=[dict(type="space", advances={" ": 4}), dict(type="bitmap", file="minecraft:font/ascii.png", ascent=7, chars=chars)]))
    keys = set()
    for source in (*ROOT.glob("src/**/*.cpp"), *ROOT.glob("include/**/*.hpp")):
        keys |= set(re.findall(r'"([a-zA-Z]+(?:\.[a-zA-Z0-9_]+)+)"', source.read_text(encoding="utf-8", errors="ignore")))
    keys = {k for k in keys if k.split(".")[-1] not in ("png", "json", "txt", "dat", "cpp", "hpp", "ogg", "nbt", "log", "zip", "jar", "com", "net", "exe", "dll")}
    keys |= {f"{kind}.minecraft.{name}" for kind in ("block", "item") for name in items} | {f"entity.minecraft.{name}" for name in animals}
    keys |= {f"soundCategory.{k}" for k in "master music record weather block hostile neutral player ambient voice ui".split()}  # (and those put together at run time)
    keys |= {f"options.modelPart.{k}" for k in "cape jacket left_sleeve right_sleeve left_pants_leg right_pants_leg hat".split()}
    keys |= {f"{group}.{k}" for group in ("selectWorld.gameMode", "gameMode") for k in ("survival", "creative", "hardcore", "adventure", "spectator")}
    write(assets / "lang/en_us.json", {key: plain_words(key) for key in sorted(keys)} | {
        "language.name": "English", "language.region": "US", "language.code": "en_us", "gui.done": "Done", "gui.cancel": "Cancel", "gui.back": "Back", "gui.proceed": "Go on",
        "gui.yes": "Yes", "gui.no": "No", "options.on": "on", "options.off": "off", "options.generic_value": "%s: %s", "options.percent_value": "%s: %s%%", "options.title": "Options",
        "menu.singleplayer": "Play alone", "menu.multiplayer": "Play on a server", "menu.online": "Realms", "menu.options": "Options", "menu.quit": "Quit", "menu.game": "Paused",
        "menu.returnToGame": "Go on playing", "menu.returnToMenu": "Save and leave", "options.video": "Picture", "options.controls": "Keys", "options.sounds": "Sound",
        "options.language": "Language", "options.chat": "Chat", "options.resourcepack": "Resource packs", "options.accessibility": "Accessibility", "options.online": "Online",
        "options.skinCustomisation": "Skin", "itemGroup.buildingBlocks": "Blocks", "deathScreen.title": "You died", "options.fov": "Field of view", "options.renderDistance": "Render distance"})
    # The creative inventory: every block, in one tab and in the search.
    stack = lambda name: f'{{id:"minecraft:{name}",count:1}}'
    write(out / "creative-inventory.json", dict(tabs=[
        dict(id="minecraft:building_blocks", type="CATEGORY", row="TOP", column=0, title="Blocks", icon=stack("bricks"), items=[stack(n) for n in items if n != "air"]),
        dict(id="minecraft:search", type="SEARCH", row="TOP", column=6, title="Search", icon=stack("glowstone"), items=[stack(n) for n in items if n != "air"],
             lines=[[plain_words(f"block.minecraft.{n}")] for n in items if n != "air"]),
        dict(id="minecraft:inventory", type="INVENTORY", row="BOTTOM", column=6, title="Inventory", icon=stack("oak_planks"), items=[]),
    ]))
    write(assets / "sounds.json", {})
    write_text(assets / "texts/splashes.txt", "Light is slow!\n")
    print(f"{len(blocks)} blocks ({len(states)} states), {len(items)} items, {len(animals)} animals -> {out}")
    if len(sys.argv) > 2:
        pack(out, sys.argv[2], sys.argv[3:])


if __name__ == "__main__":
    main()
