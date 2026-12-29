"""Which block has which shape and which pictures (block_shapes.py has the shapes). Up to the blocks of Minecraft 1.16, which is what the texture pack knows."""
from block_shapes import COLOURS, DIRS, FROM_EAST, FROM_SOUTH, SIDES, SIX, TURN, WOODS, box

TINTED_LEAVES = "oak spruce birch jungle acacia dark_oak".split()


def describe(s):
    has = s.has
    # ---- plain cubes: whatever has a picture of its own name and nothing better below ----
    for name in """stone granite polished_granite diorite polished_diorite andesite polished_andesite dirt coarse_dirt cobblestone bedrock sand red_sand gravel gold_ore iron_ore coal_ore
                   nether_gold_ore sponge wet_sponge glass lapis_ore lapis_block gold_block iron_block bricks mossy_cobblestone obsidian diamond_ore diamond_block emerald_ore emerald_block
                   nether_quartz_ore ice packed_ice blue_ice clay netherrack soul_sand soul_soil glowstone stone_bricks mossy_stone_bricks cracked_stone_bricks chiseled_stone_bricks nether_bricks
                   red_nether_bricks cracked_nether_bricks chiseled_nether_bricks end_stone end_stone_bricks redstone_block prismarine prismarine_bricks dark_prismarine sea_lantern terracotta coal_block
                   nether_wart_block warped_wart_block shroomlight honeycomb_block crying_obsidian blackstone_placeholder polished_blackstone polished_blackstone_bricks cracked_polished_blackstone_bricks
                   chiseled_polished_blackstone gilded_blackstone netherite_block note_block smooth_stone purpur_block spawner quartz_bricks slime_block_placeholder""".split():
        if has(name):
            s.cube(name)
    for wood in WOODS:
        s.cube(f"{wood}_planks")
    for c in COLOURS:
        for kind in ("wool", "concrete", "concrete_powder", "terracotta", "stained_glass"):
            s.cube(f"{c}_{kind}")
        s.model(f"{c}_glazed_terracotta", {"all": f"{c}_glazed_terracotta"}, "cube_all")
        s.variants(f"{c}_glazed_terracotta", {f"facing={f}": s.ref(f"{c}_glazed_terracotta", y=y) for f, y in FROM_SOUTH.items()})
        s.items[f"{c}_glazed_terracotta"] = f"block/{c}_glazed_terracotta"
        s.model(f"{c}_carpet", {"wool": f"{c}_wool"}, "carpet")
        s.one(f"{c}_carpet")
        s.pane(f"{c}_stained_glass_pane", f"{c}_stained_glass", f"{c}_stained_glass_pane_top")
    for coral in "tube brain bubble fire horn".split():
        for dead in ("", "dead_"):
            s.cube(f"{dead}{coral}_coral_block")
            s.plant(f"{dead}{coral}_coral")
            s.model(f"{dead}{coral}_coral_fan", {"fan": f"{dead}{coral}_coral_fan"}, "fan")
            s.one(f"{dead}{coral}_coral_fan", item=False)
            s.flat(f"{dead}{coral}_coral_fan")
            s.model(f"{dead}{coral}_coral_wall_fan", {"fan": f"{dead}{coral}_coral_fan"}, "wall_fan")
            s.variants(f"{dead}{coral}_coral_wall_fan", {f"facing={f}": s.ref(f"{dead}{coral}_coral_wall_fan", y=y) for f, y in TURN.items()})
    s.cube("magma_block", "magma")
    s.cube("snow_block", "snow")
    s.cube("smooth_quartz", "quartz_block_bottom")
    s.cube("smooth_sandstone", "sandstone_top")
    s.cube("smooth_red_sandstone", "red_sandstone_top")
    for name in "stone cobblestone stone_bricks mossy_stone_bricks cracked_stone_bricks chiseled_stone_bricks".split():
        s.one(f"infested_{name}", name)
    for name in ("redstone_ore", "redstone_lamp"):
        s.model(name, {"all": name}, "cube_all")
        s.model(f"{name}_on", {"all": f"{name}_on" if has(f"{name}_on") else name}, "cube_all")
        s.variants(name, {"lit=false": s.ref(name), "lit=true": s.ref(f"{name}_on")})
        s.items[name] = f"block/{name}"

    # ---- columns and layers ----
    for wood in WOODS:
        log, bark = ("stem", "hyphae") if wood in ("crimson", "warped") else ("log", "wood")
        for bare in ("", "stripped_"):
            s.pillar(f"{bare}{wood}_{log}", f"{bare}{wood}_{log}_top", f"{bare}{wood}_{log}")
            s.pillar(f"{bare}{wood}_{bark}", f"{bare}{wood}_{log}", f"{bare}{wood}_{log}")
    for name, end, side in (("hay_block", "hay_block_top", "hay_block_side"), ("bone_block", "bone_block_top", "bone_block_side"), ("purpur_pillar", "purpur_pillar_top", "purpur_pillar"),
                            ("quartz_pillar", "quartz_pillar_top", "quartz_pillar"), ("basalt", "basalt_top", "basalt_side"), ("polished_basalt", "polished_basalt_top", "polished_basalt_side")):
        s.pillar(name, end, side)
    for name, end, side in (("bookshelf", "oak_planks", "bookshelf"), ("quartz_block", "quartz_block_top", "quartz_block_side"), ("chiseled_quartz_block", "chiseled_quartz_block_top", "chiseled_quartz_block"),
                            ("ancient_debris", "ancient_debris_top", "ancient_debris_side"), ("lodestone", "lodestone_top", "lodestone_side"), ("target", "target_top", "target_side"), ("melon", "melon_top", "melon_side"),
                            ("pumpkin", "pumpkin_top", "pumpkin_side"), ("blackstone", "blackstone_top", "blackstone"), ("jukebox", "jukebox_top", "jukebox_side")):
        s.pillar(name, end, side, axis=False)
    for name in ("sandstone", "red_sandstone"):
        s.layered(name, f"{name}_top", name, f"{name}_bottom")
        for kind in ("cut", "chiseled"):
            s.pillar(f"{kind}_{name}", f"{name}_top", f"{kind}_{name}", axis=False)
    s.layered("tnt", "tnt_top", "tnt_side", "tnt_bottom")
    s.states["tnt"] = dict(variants={"": s.ref("tnt")})
    s.layered("dried_kelp_block", "dried_kelp_top", "dried_kelp_side", "dried_kelp_bottom")
    for name in ("crimson_nylium", "warped_nylium"):
        s.layered(name, name, f"{name}_side", "netherrack")
    # grass and its likes: with snow on them their sides are white
    over = {"particle": "dirt", "top": "grass_block_top", "side": "grass_block_side", "bottom": "dirt", "overlay": "grass_block_side_overlay"}
    s.model("grass_block", over, elements=[box((0, 0, 0), (16, 16, 16), {"down": "#bottom", "up": dict(texture="#top", tintindex=0), "sides": "#side"}),
                                           box((0, 0, 0), (16, 16, 16), {"sides": dict(texture="#overlay", tintindex=0)})])
    s.model("snowy_grass_block", {"top": "snow", "side": "grass_block_snow", "bottom": "dirt"}, "cube_bottom_top")
    for name in ("podzol", "mycelium"):
        s.model(name, {"top": f"{name}_top", "side": f"{name}_side", "bottom": "dirt"}, "cube_bottom_top")
    for name in ("grass_block", "podzol", "mycelium"):
        s.variants(name, {"snowy=false": [s.ref(name, y=y) for y in (0, 90, 180, 270)], "snowy=true": s.ref("snowy_grass_block")})
        s.items[name] = f"block/{name}"
    s.states["dirt"] = dict(variants={"": [s.ref("dirt", y=y) for y in (0, 90, 180, 270)]})
    for wood in TINTED_LEAVES:
        s.model(f"{wood}_leaves", {"all": f"{wood}_leaves"}, "tinted_cube")
        s.one(f"{wood}_leaves")

    # ---- what is cut from blocks ----
    of = {w: f"{w}_planks" for w in WOODS}
    of |= {k: k for k in "stone cobblestone mossy_cobblestone granite polished_granite diorite polished_diorite andesite polished_andesite prismarine dark_prismarine polished_blackstone".split()}
    of |= dict(petrified_oak="oak_planks", smooth_stone=("smooth_stone", "smooth_stone_slab_side"), brick="bricks", stone_brick="stone_bricks", mossy_stone_brick="mossy_stone_bricks", nether_brick="nether_bricks",
               red_nether_brick="red_nether_bricks", end_stone_brick="end_stone_bricks", prismarine_brick="prismarine_bricks", purpur="purpur_block", polished_blackstone_brick="polished_blackstone_bricks",
               quartz=("quartz_block_top", "quartz_block_side", "quartz_block_top"), smooth_quartz="quartz_block_bottom", sandstone=("sandstone_top", "sandstone", "sandstone_bottom"),
               red_sandstone=("red_sandstone_top", "red_sandstone", "red_sandstone_bottom"), smooth_sandstone="sandstone_top", smooth_red_sandstone="red_sandstone_top", cut_sandstone=("sandstone_top", "cut_sandstone"),
               cut_red_sandstone=("red_sandstone_top", "cut_red_sandstone"), blackstone=("blackstone_top", "blackstone"))
    for name, picture in of.items():
        t = (picture,) if isinstance(picture, str) else picture
        s.slab(f"{name}_slab", *t, full="smooth_stone" if name == "smooth_stone" else None)
        s.stairs(f"{name}_stairs", *t)
    for wood in WOODS:
        s.fence(f"{wood}_fence", f"{wood}_planks")
        s.gate(f"{wood}_fence_gate", f"{wood}_planks")
        s.door(f"{wood}_door", wood)
        s.trapdoor(f"{wood}_trapdoor")
        s.plate(f"{wood}_pressure_plate", f"{wood}_planks")
        s.button(f"{wood}_button", f"{wood}_planks")
    s.door("iron_door", "iron")
    s.trapdoor("iron_trapdoor")
    s.fence("nether_brick_fence", "nether_bricks")
    for name in ("stone", "polished_blackstone"):
        s.plate(f"{name}_pressure_plate", name)
        s.button(f"{name}_button", name)
    s.plate("light_weighted_pressure_plate", "gold_block")
    s.plate("heavy_weighted_pressure_plate", "iron_block")
    for name, picture in dict(cobblestone="cobblestone", mossy_cobblestone="mossy_cobblestone", brick="bricks", prismarine="prismarine", red_sandstone="red_sandstone", mossy_stone_brick="mossy_stone_bricks", granite="granite",
                              stone_brick="stone_bricks", nether_brick="nether_bricks", andesite="andesite", red_nether_brick="red_nether_bricks", sandstone="sandstone", end_stone_brick="end_stone_bricks", diorite="diorite",
                              blackstone="blackstone", polished_blackstone="polished_blackstone", polished_blackstone_brick="polished_blackstone_bricks").items():
        s.wall(f"{name}_wall", picture)
    s.pane("glass_pane", "glass", "glass_pane_top")
    s.pane("iron_bars", "iron_bars", "iron_bars")

    # ---- plants ----
    for name in """dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip oxeye_daisy cornflower lily_of_the_valley wither_rose brown_mushroom red_mushroom dead_bush cobweb
                   crimson_fungus warped_fungus crimson_roots warped_roots""".split() + [f"{w}_sapling" for w in TINTED_LEAVES]:
        s.plant(name)
    s.plant("short_grass", True)
    s.plant("fern", True)
    s.plant("nether_sprouts", item="item/nether_sprouts")
    s.plant("sugar_cane", True, item="item/sugar_cane")
    for name in ("weeping_vines", "twisting_vines"):
        s.plant(name)
        s.plant(f"{name}_plant")
        s.items.pop(f"{name}_plant")
    for name in ("lilac", "rose_bush", "peony"):
        s.tall(name)
    s.tall("tall_grass", True)
    s.tall("large_fern", True)
    s.tall("sunflower", bottom="sunflower_bottom", top="sunflower_front")
    s.models.pop("block/sunflower_top")  # (its flower stands in front of the stem)
    s.model("sunflower_top", {"cross": "sunflower_top", "front": "sunflower_front", "back": "sunflower_back", "particle": "sunflower_front"}, ambientocclusion=False, elements=[
        box((0.8, 0, 8), (15.2, 8, 8), {"north": ("#cross", [0, 8, 16, 16]), "south": ("#cross", [0, 8, 16, 16])}, ("y", 45, (8, 8, 8), 1), False),
        box((8, 0, 0.8), (8, 8, 15.2), {"east": ("#cross", [0, 8, 16, 16]), "west": ("#cross", [0, 8, 16, 16])}, ("y", 45, (8, 8, 8), 1), False),
        box((9.6, -1, 1), (9.6, 15, 15), {"west": ("#back", [0, 0, 16, 16]), "east": ("#front", [0, 0, 16, 16])}, ("z", 22.5, (8, 8, 8), 1), False)])
    s.stages("wheat", "age", [f"wheat_stage{k}" for k in range(8)])
    for name in ("carrots", "potatoes"):
        s.stages(name, "age", [f"{name}_stage{k}" for k in (0, 0, 1, 1, 2, 2, 2, 3)])
    s.stages("beetroots", "age", [f"beetroots_stage{k}" for k in range(4)])
    s.stages("nether_wart", "age", [f"nether_wart_stage{k}" for k in (0, 1, 1, 2)])
    s.stages("sweet_berry_bush", "age", [f"sweet_berry_bush_stage{k}" for k in range(4)], kind="cross")
    for name in ("melon", "pumpkin"):
        table = {}
        for age in range(8):
            f = dict(texture="#stem", uv=[0, 0, 16, 2 * age + 2], tintindex=0, cullface=None)
            high = 2 * age + 1
            s.model(f"{name}_stem_{age}", {"stem": f"{name}_stem", "particle": f"{name}_stem"}, ambientocclusion=False, elements=[box((0, -1, 8), (16, high, 8), {"north": dict(f), "south": dict(f)}, ("y", 45, (8, 8, 8), 1), False),
                                                                                                                       box((8, -1, 0), (8, high, 16), {"west": dict(f), "east": dict(f)}, ("y", 45, (8, 8, 8), 1), False)])
            table[f"age={age}"] = s.ref(f"{name}_stem_{age}")
        s.variants(f"{name}_stem", table)
        f = dict(texture="#upper", uv=[0, 0, 16, 16], tintindex=0, cullface=None)
        g = dict(texture="#stem", uv=[0, 0, 16, 8], tintindex=0, cullface=None)
        s.model(f"attached_{name}_stem", {"upper": f"attached_{name}_stem", "stem": f"{name}_stem", "particle": f"{name}_stem"}, ambientocclusion=False, elements=[
            box((0, -1, 8), (16, 7, 8), {"north": dict(g), "south": dict(g)}, ("y", 45, (8, 8, 8), 1), False), box((8, -1, 0), (8, 7, 16), {"west": dict(g), "east": dict(g)}, ("y", 45, (8, 8, 8), 1), False),
            box((8, 0, 0), (8, 16, 16), {"west": dict(f), "east": dict(f, uv=[16, 0, 0, 16])}, shade=False)])
        s.variants(f"attached_{name}_stem", {f"facing={d}": s.ref(f"attached_{name}_stem", y=y - 180) for d, y in TURN.items()})
    f = dict(texture="#pad", uv=[16, 16, 0, 0], tintindex=0)
    s.boxes("lily_pad", {"pad": "lily_pad", "particle": "lily_pad"}, [box((0, 0.25, 0), (16, 0.25, 16), {"up": f, "down": dict(f, uv=[16, 0, 0, 16])})], item=False, ambientocclusion=False)
    s.variants("lily_pad", {"": [s.ref("lily_pad", y=y) for y in (0, 90, 180, 270)]})
    s.flat("lily_pad")
    v = dict(texture="#vine", uv=[0, 0, 16, 16], tintindex=0, cullface=None)
    s.model("vine", {"vine": "vine", "particle": "vine"}, elements=[box((0, 0, 0.8), (16, 16, 0.8), {"north": dict(v, uv=[16, 0, 0, 16]), "south": dict(v)}, shade=False)], ambientocclusion=False)
    s.parts("vine", [({d: "true"}, s.ref("vine", y=y)) for d, y in TURN.items()] + [({"up": "true"}, s.ref("vine", x=270))])
    s.flat("vine")
    s.boxes("cactus", {"top": "cactus_top", "side": "cactus_side", "bottom": "cactus_bottom", "particle": "cactus_side"}, [
        box((0, 0, 0), (16, 16, 16), {"down": "#bottom", "up": "#top"}), box((0, 0, 1), (16, 16, 15), {"north": ("#side", [0, 0, 16, 16]), "south": ("#side", [0, 0, 16, 16])}),
        box((1, 0, 0), (15, 16, 16), {"west": ("#side", [0, 0, 16, 16]), "east": ("#side", [0, 0, 16, 16])})])
    s.plant("bamboo_sapling", texture="bamboo_stage0")
    s.items.pop("bamboo_sapling")
    b = {"all": "bamboo_stalk", "particle": "bamboo_stalk"}
    s.model("bamboo", b, elements=[box((6.5, 0, 6.5), (9.5, 16, 9.5), {"down": ("#all", [13, 4, 16, 7]), "up": ("#all", [13, 0, 16, 3]), "sides": ("#all", [0, 0, 3, 16])})])
    parts = [(None, s.ref("bamboo"))]
    for leaves, picture in (("small", "bamboo_small_leaves"), ("large", "bamboo_large_leaves")):
        s.model(f"bamboo_{leaves}", {"cross": picture}, "cross")
        parts.append(({"leaves": leaves}, s.ref(f"bamboo_{leaves}")))
    s.parts("bamboo", parts)
    s.flat("bamboo", "item/bamboo")
    # under water
    s.plant("kelp", item="item/kelp")
    s.plant("kelp_plant")
    s.items.pop("kelp_plant")
    s.model("seagrass", {"crop": "seagrass"}, "crop")
    s.one("seagrass", item=False)
    s.flat("seagrass", "item/seagrass")
    for half in ("bottom", "top"):
        s.model(f"tall_seagrass_{half}", {"crop": f"tall_seagrass_{half}"}, "crop")
    s.variants("tall_seagrass", {"half=lower": s.ref("tall_seagrass_bottom"), "half=upper": s.ref("tall_seagrass_top")})
    spots = [(6, 6), (3, 3), (9, 4), (5, 10)]
    table = {}
    for count in range(1, 5):
        for wet in ("false", "true"):
            elements = []
            for x, z in ([(6, 6)] if count == 1 else [(3, 3), (9, 9)] if count == 2 else [(6, 9), (2, 2), (9, 4)] if count == 3 else [(2, 2), (9, 2), (2, 9), (9, 9)]):
                elements.append(box((x, 0, z), (x + 4, 6, z + 4), {"down": ("#all", [8, 1, 12, 5]), "up": ("#all", [4, 1, 8, 5]), "sides": ("#all", [4, 5, 8, 11])}))
            s.model(f"sea_pickle_{count}", {"all": "sea_pickle", "particle": "sea_pickle"}, elements=elements)
            table[f"pickles={count},waterlogged={wet}"] = s.ref(f"sea_pickle_{count}")
    s.variants("sea_pickle", table)
    s.flat("sea_pickle", "item/sea_pickle")
    table = {}
    for hatch, picture in enumerate(("turtle_egg", "turtle_egg_slightly_cracked", "turtle_egg_very_cracked")):
        for eggs in range(1, 5):
            shapes = [((5, 0, 4), (9, 7, 8), [0, 0, 4, 4], [1, 4, 5, 11]), ((1, 0, 7), (5, 5, 11), [6, 7, 10, 11], [10, 10, 14, 15]), ((11, 0, 7), (14, 4, 10), [5, 0, 8, 3], [8, 3, 11, 7]), ((6, 0, 10), (10, 4, 14), [0, 11, 4, 15], [4, 11, 8, 15])][:eggs]
            s.model(f"turtle_egg_{hatch}_{eggs}", {"all": picture, "particle": picture}, elements=[box(a, b_, {"up": ("#all", up), "down": ("#all", up), "sides": ("#all", side)}) for a, b_, up, side in shapes])
            table[f"eggs={eggs},hatch={hatch}"] = s.ref(f"turtle_egg_{hatch}_{eggs}")
    s.variants("turtle_egg", table)
    s.flat("turtle_egg", "item/turtle_egg")
    # the huge mushrooms: skin where a side is free
    s.model("mushroom_block_inside", {"texture": "mushroom_block_inside"}, "one_face")
    for name in ("brown_mushroom_block", "red_mushroom_block", "mushroom_stem"):
        s.model(name, {"texture": name}, "one_face")
        s.model(f"{name}_inventory", {"all": name}, "cube_all")
        turns = {"north": {}, "east": dict(y=90), "south": dict(y=180), "west": dict(y=270), "up": dict(x=270), "down": dict(x=90)}
        s.parts(name, [({d: v}, s.ref(name if v == "true" else "mushroom_block_inside", **t)) for d, t in turns.items() for v in ("true", "false")])
        s.items[name] = f"block/{name}_inventory"
    # chorus
    c = {"all": "#all"}
    s.model("chorus_plant_middle", {"all": "chorus_plant", "particle": "chorus_plant"}, elements=[box((4, 4, 4), (12, 12, 12), c)])
    s.model("chorus_plant_side", {"all": "chorus_plant", "particle": "chorus_plant"}, elements=[box((4, 4, 0), (12, 12, 4), c)])
    s.parts("chorus_plant", [(None, s.ref("chorus_plant_middle"))] + [({d: "true"}, s.ref("chorus_plant_side", **t)) for d, t in {**{k: dict(y=v) for k, v in TURN.items()}, "up": dict(x=270), "down": dict(x=90)}.items()])
    s.model("chorus_plant", {"all": "chorus_plant", "particle": "chorus_plant"}, elements=[box((3, 0, 3), (13, 13, 13), c), box((5, 13, 5), (11, 16, 11), c)])
    s.items["chorus_plant"] = "block/chorus_plant"
    for name in ("chorus_flower", "chorus_flower_dead"):
        s.model(name, {"all": name, "particle": name}, elements=[box((2, 14, 2), (14, 16, 14), c), box((0, 2, 2), (2, 14, 14), c), box((2, 2, 0), (14, 14, 2), c), box((2, 2, 14), (14, 14, 16), c), box((14, 2, 2), (16, 14, 14), c), box((2, 0, 2), (14, 14, 14), c)])
    s.variants("chorus_flower", {f"age={k}": s.ref("chorus_flower_dead" if k == 5 else "chorus_flower") for k in range(6)})
    s.items["chorus_flower"] = "block/chorus_flower"
    # in pots
    s.one("flower_pot", item=False)
    s.flat("flower_pot", "item/flower_pot")
    for name in """dandelion poppy blue_orchid allium azure_bluet red_tulip orange_tulip white_tulip pink_tulip oxeye_daisy cornflower lily_of_the_valley wither_rose brown_mushroom red_mushroom dead_bush fern crimson_fungus
                   warped_fungus crimson_roots warped_roots""".split() + [f"{w}_sapling" for w in TINTED_LEAVES]:
        picture = f"{name}_pot" if has(f"{name}_pot") else name
        s.model(f"potted_{name}", {"plant": picture}, "tinted_potted" if name == "fern" else "potted")
        s.one(f"potted_{name}", item=False)
    pot = s.models["block/flower_pot"]["elements"]
    s.boxes("potted_cactus", {"particle": "flower_pot", "pot": "flower_pot", "dirt": "dirt", "cactus": "cactus_side", "top": "cactus_top"}, pot + [box((6, 6, 6), (10, 16, 10), {"up": "#top", "sides": "#cactus"})], item=False)
    s.boxes("potted_bamboo", {"particle": "flower_pot", "pot": "flower_pot", "dirt": "dirt", "plant": "bamboo_stalk", "leaf": "bamboo_singleleaf"},
            pot + [box((7, 0, 7), (9, 16, 9), {"up": ("#plant", [13, 0, 15, 2]), "sides": ("#plant", [6, 0, 8, 16])}), box((0, 2, 8), (16, 18, 8), {"north": ("#leaf", [16, 0, 0, 16]), "south": ("#leaf", [0, 0, 16, 16])}, shade=False)], item=False)

    # ---- on and in the ground ----
    s.boxes("dirt_path", {"top": "dirt_path_top", "side": "dirt_path_side", "bottom": "dirt", "particle": "dirt"}, [box((0, 0, 0), (16, 15, 16), {"down": "#bottom", "up": "#top", "sides": "#side"})])
    for wet in ("", "_moist"):
        s.model(f"farmland{wet}", {"top": f"farmland{wet}", "dirt": "dirt", "particle": "dirt"}, elements=[box((0, 0, 0), (16, 15, 16), {"down": "#dirt", "up": "#top", "sides": "#dirt"})])
    s.variants("farmland", {f"moisture={k}": s.ref("farmland_moist" if k == 7 else "farmland") for k in range(8)})
    s.items["farmland"] = "block/farmland"
    table = {}
    for k in range(1, 8):
        s.model(f"snow_{k}", {"all": "snow", "particle": "snow"}, elements=[box((0, 0, 0), (16, 2 * k, 16), {"all": "#all"})])
        table[f"layers={k}"] = s.ref(f"snow_{k}")
    s.variants("snow", {**table, "layers=8": s.ref("snow_block")})
    s.items["snow"] = "block/snow_1"
    for k in range(4):
        s.model(f"frosted_ice_{k}", {"all": f"frosted_ice_{k}"}, "cube_all")
    s.variants("frosted_ice", {f"age={k}": s.ref(f"frosted_ice_{k}") for k in range(4)})
    for name, small in (("slime_block", 3), ("honey_block", 1)):
        t = dict(top="slime_block", side="slime_block", bottom="slime_block") if name == "slime_block" else dict(top="honey_block_top", side="honey_block_side", bottom="honey_block_bottom")
        f = {"down": "#bottom", "up": "#top", "sides": "#side"}
        s.boxes(name, {**t, "particle": t["top"]}, [box((small,) * 3, (16 - small,) * 3, f), box((0, 0, 0), (16, 16, 16), f)])

    # ---- light and fire ----
    for name, wall, picture in (("torch", "wall_torch", "torch"), ("soul_torch", "soul_wall_torch", "soul_torch")):
        s.model(name, {"torch": picture}, "torch_standing")
        s.one(name, item=False)
        s.model(wall, {"torch": picture}, "torch_on_wall")
        s.variants(wall, {f"facing={d}": s.ref(wall, y=y) for d, y in FROM_EAST.items()})
        s.flat(name)
    for name, kind in (("redstone_torch", "torch_standing"), ("redstone_wall_torch", "torch_on_wall")):
        for off in ("", "_off"):
            s.model(f"{name}{off}", {"torch": f"redstone_torch{off}"}, kind)
        ways = {"": 0} if kind == "torch_standing" else FROM_EAST
        s.variants(name, {(f"facing={d}," if d else "") + f"lit={on}": s.ref(name + ("" if on == "true" else "_off"), y=y) for d, y in ways.items() for on in ("true", "false")})
    s.flat("redstone_torch")
    for name, picture in (("fire", "fire"), ("soul_fire", "soul_fire")):
        for k in (0, 1):
            f = dict(texture="#fire", uv=[0, 0, 16, 16], cullface=None)
            s.model(f"{name}_side{k}", {"fire": f"{picture}_{k}", "particle": f"{picture}_{k}"}, ambientocclusion=False, elements=[box((0, 0, 0.01), (16, 22.4, 0.01), {"north": dict(f), "south": dict(f)}, shade=False)])
            s.model(f"{name}_floor{k}", {"fire": f"{picture}_{k}", "particle": f"{picture}_{k}"}, ambientocclusion=False, elements=[
                box((0, 0, 8.8), (16, 22.4, 8.8), {"south": dict(f)}, ("x", -22.5, (8, 8, 8), 1), False), box((0, 0, 7.2), (16, 22.4, 7.2), {"north": dict(f)}, ("x", 22.5, (8, 8, 8), 1), False),
                box((8.8, 0, 0), (8.8, 22.4, 16), {"west": dict(f)}, ("z", -22.5, (8, 8, 8), 1), False), box((7.2, 0, 0), (7.2, 22.4, 16), {"east": dict(f)}, ("z", 22.5, (8, 8, 8), 1), False)])
        floor = [s.ref(f"{name}_floor0"), s.ref(f"{name}_floor1")]
        side = lambda y: [s.ref(f"{name}_side0", y=y), s.ref(f"{name}_side1", y=y)]
        if name == "fire":
            none = {d: "false" for d in (*TURN, "up")}
            s.parts(name, [(none, floor)] + [({"OR": [{d: "true"}, none]}, side(y)) for d, y in TURN.items()])
        else:
            s.parts(name, [(None, floor)] + [(None, side(y)) for y in TURN.values()])
    for name in ("lantern", "soul_lantern"):
        for hang, up in (("", 0), ("_hanging", 1)):
            elements = [box((5, up, 5), (11, 7 + up, 11), {"down": ("#lantern", [0, 9, 6, 15]), "up": ("#lantern", [0, 9, 6, 15]), "sides": ("#lantern", [0, 2, 6, 9])}),
                        box((6, 7 + up, 6), (10, 9 + up, 10), {"up": ("#lantern", [1, 10, 5, 14]), "sides": ("#lantern", [1, 0, 5, 2])}),
                        box((6.5, 9 + up, 8), (9.5, 11 + 5 * up, 8), {"north": ("#lantern", [14, 1, 11, 3 + 3 * up]), "south": ("#lantern", [11, 1, 14, 3 + 3 * up])}, ("y", 45, (8, 8, 8)), False),
                        box((8, 9 + up, 6.5), (8, 11 + 5 * up, 9.5), {"west": ("#lantern", [14, 10, 11, 12]), "east": ("#lantern", [11, 10, 14, 12])}, ("y", 45, (8, 8, 8)), False)]
            s.model(f"{name}{hang}", {"lantern": name, "particle": name}, elements=elements)
        s.variants(name, {"hanging=false": s.ref(name), "hanging=true": s.ref(f"{name}_hanging")})
        s.flat(name, f"item/{name}")
    for name, fire, lit in (("campfire", "campfire_fire", "campfire_log_lit"), ("soul_campfire", "soul_campfire_fire", "soul_campfire_log_lit")):
        for on in ("", "_off"):
            hot = "#lit" if not on else "#log"
            logs = [box((1, 0, 0), (5, 4, 16), {"north": ("#log", [0, 4, 4, 8]), "south": ("#log", [0, 4, 4, 8]), "west": ("#log", [0, 0, 16, 4]), "east": (hot, [0, 1, 16, 5]), "up": dict(texture="#log", uv=[0, 0, 16, 4], rotation=90), "down": dict(texture="#log", uv=[0, 0, 16, 4], rotation=90)}),
                    box((11, 0, 0), (15, 4, 16), {"north": ("#log", [0, 4, 4, 8]), "south": ("#log", [0, 4, 4, 8]), "west": (hot, [0, 1, 16, 5]), "east": ("#log", [0, 0, 16, 4]), "up": dict(texture="#log", uv=[0, 0, 16, 4], rotation=90), "down": dict(texture="#log", uv=[0, 0, 16, 4], rotation=90)}),
                    box((0, 3, 1), (16, 7, 5), {"north": ("#log", [0, 0, 16, 4]), "south": (hot, [0, 1, 16, 5]), "west": ("#log", [0, 4, 4, 8]), "east": ("#log", [0, 4, 4, 8]), "up": ("#log", [0, 0, 16, 4]), "down": (hot, [0, 4, 16, 8])}),
                    box((0, 3, 11), (16, 7, 15), {"north": (hot, [0, 1, 16, 5]), "south": ("#log", [0, 0, 16, 4]), "west": ("#log", [0, 4, 4, 8]), "east": ("#log", [0, 4, 4, 8]), "up": ("#log", [0, 0, 16, 4]), "down": (hot, [0, 4, 16, 8])}),
                    box((5, 0, 0), (11, 1, 16), {"up": dict(texture=hot, uv=[0, 8, 16, 14], rotation=90), "down": dict(texture="#log", uv=[0, 8, 16, 14], rotation=90), "north": ("#log", [0, 15, 6, 16]), "south": ("#log", [10, 15, 16, 16])})]
            if not on:
                f = ("#fire", [0, 0, 16, 16])
                logs += [box((0.8, 1, 8), (15.2, 17, 8), {"north": f, "south": f}, ("y", 45, (8, 8, 8), 1), False), box((8, 1, 0.8), (8, 17, 15.2), {"west": f, "east": f}, ("y", 45, (8, 8, 8), 1), False)]
            s.model(f"{name}{on}", {"log": "campfire_log", "lit": lit, "fire": fire, "particle": "campfire_log"}, elements=logs)
        s.variants(name, {f"facing={d},lit={on}": s.ref(name + ("" if on == "true" else "_off"), y=y) for d, y in FROM_SOUTH.items() for on in ("true", "false")})
        s.flat(name, f"item/{name}")
    for lit in ("", "_on"):
        s.model(f"end_rod{lit}", {"rod": "end_rod", "particle": "end_rod"}, elements=[box((6, 0, 6), (10, 1, 10), {"down": ("#rod", [6, 6, 2, 2]), "up": ("#rod", [2, 2, 6, 6]), "sides": ("#rod", [2, 6, 6, 7])}),
                                                                               box((7, 1, 7), (9, 16, 9), {"up": ("#rod", [2, 0, 4, 2]), "sides": ("#rod", [0, 0, 2, 15])})])
    s.variants("end_rod", {"facing=up": s.ref("end_rod"), "facing=down": s.ref("end_rod", 180), **{f"facing={d}": s.ref("end_rod", 90, y) for d, y in TURN.items()}})
    s.items["end_rod"] = "block/end_rod"
    s.boxes("beacon", {"glass": "glass", "obsidian": "obsidian", "beacon": "beacon", "particle": "glass"}, [box((0, 0, 0), (16, 16, 16), {"all": "#glass"}), box((2, 0.1, 2), (14, 3, 14), {"all": "#obsidian"}), box((3, 3, 3), (13, 14, 13), {"all": "#beacon"})])

    # ---- things with a front ----
    lit = {}
    for name in ("furnace", "blast_furnace", "smoker"):
        s.facing(name, f"{name}_front", f"{name}_side", f"{name}_top", "smoker_bottom" if name == "smoker" else None, lit=f"{name}_front_on")
    for name, front in (("carved_pumpkin", "carved_pumpkin"), ("jack_o_lantern", "jack_o_lantern")):
        s.facing(name, front, "pumpkin_side", "pumpkin_top")
    s.facing("loom", "loom_front", "loom_side", "loom_top", "loom_bottom")
    for name in ("dispenser", "dropper"):
        s.model(name, {"front": f"{name}_front", "side": "furnace_side", "top": "furnace_top", "bottom": "furnace_top"}, "orientable")
        s.model(f"{name}_vertical", {"particle": "furnace_top", "north": f"{name}_front_vertical", **{d: "furnace_top" for d in DIRS if d != "north"}}, "cube")
        s.variants(name, {**{f"facing={d}": s.ref(name, y=y) for d, y in TURN.items()}, "facing=up": s.ref(f"{name}_vertical", 270), "facing=down": s.ref(f"{name}_vertical", 90)})
        s.items[name] = f"block/{name}"
    table = {}
    for on in ("", "_on"):
        table |= s.six(f"observer{on}", {"north": "observer_front", "south": f"observer_back{on}", "west": "observer_side", "east": "observer_side", "up": "observer_top", "down": "observer_top"}, f",powered={'true' if on else 'false'}")
    s.variants("observer", table)
    s.items["observer"] = "block/observer"
    s.items.pop("observer_on", None)
    table = {}
    for o in ("", "_open"):
        table |= s.six(f"barrel{o}", {"north": f"barrel_top{o}", "south": "barrel_bottom", **{d: "barrel_side" for d in ("west", "east", "up", "down")}}, f",open={'true' if o else 'false'}")
    s.variants("barrel", table)
    s.model("barrel_upright", {"top": "barrel_top", "side": "barrel_side", "bottom": "barrel_bottom"}, "cube_bottom_top")
    s.items["barrel"] = "block/barrel_upright"
    s.items.pop("barrel_open", None)
    for name in ("command_block", "chain_command_block", "repeating_command_block"):
        table = {}
        for sure in ("", "_conditional"):
            side = f"{name}{sure or '_side'}"
            table |= s.six(f"{name}{sure}", {"north": f"{name}_front", "south": f"{name}_back", **{d: side for d in ("west", "east", "up", "down")}}, f",conditional={'true' if sure else 'false'}")
        s.variants(name, table)
        s.items.pop(f"{name}_conditional", None)
    for name in ("crafting_table", "fletching_table", "smithing_table"):
        plank = {"crafting_table": "oak_planks", "fletching_table": "birch_planks", "smithing_table": "smithing_table_bottom"}[name]
        s.model(name, {"particle": f"{name}_front", "down": plank, "up": f"{name}_top", "north": f"{name}_front", "west": f"{name}_front", "south": f"{name}_side", "east": f"{name}_side"}, "cube")
        s.one(name)
    s.model("cartography_table", {"particle": "cartography_table_side3", "down": "dark_oak_planks", "up": "cartography_table_top", "north": "cartography_table_side3", "east": "cartography_table_side3", "south": "cartography_table_side1", "west": "cartography_table_side2"}, "cube")
    s.one("cartography_table")
    for name, end, bottom in (("bee_nest", "bee_nest_top", "bee_nest_bottom"), ("beehive", "beehive_end", "beehive_end")):
        for honey in ("", "_honey"):
            s.model(f"{name}{honey}", {"front": f"{name}_front{honey}", "side": f"{name}_side", "top": end, "bottom": bottom}, "orientable")
        s.variants(name, {f"facing={d},honey_level={k}": s.ref(name + ("_honey" if k == 5 else ""), y=y) for d, y in TURN.items() for k in range(6)})
        s.items[name] = f"block/{name}"
    for k in range(5):
        s.model(f"respawn_anchor_{k}", {"top": "respawn_anchor_top" if k else "respawn_anchor_top_off", "side": f"respawn_anchor_side{k}", "bottom": "respawn_anchor_bottom"}, "cube_bottom_top")
    s.variants("respawn_anchor", {f"charges={k}": s.ref(f"respawn_anchor_{k}") for k in range(5)})
    s.items["respawn_anchor"] = "block/respawn_anchor_0"
    for mode in ("save", "load", "corner", "data"):
        s.model(f"structure_block_{mode}", {"all": f"structure_block_{mode}"}, "cube_all")
    s.variants("structure_block", {f"mode={mode}": s.ref(f"structure_block_{mode}") for mode in ("save", "load", "corner", "data")})
    s.items["structure_block"] = "block/structure_block_save"
    s.model("jigsaw", {"particle": "jigsaw_top", "north": "jigsaw_top", "south": "jigsaw_bottom", **{d: "jigsaw_side" for d in ("west", "east", "up", "down")}}, "cube")
    s.variants("jigsaw", {**{f"orientation={a}_{b_}": s.ref("jigsaw", 90 if a == "down" else 270, TURN[b_]) for a in ("down", "up") for b_ in TURN}, **{f"orientation={d}_up": s.ref("jigsaw", y=y) for d, y in TURN.items()}})
    s.items["jigsaw"] = "block/jigsaw"

    # ---- redstone ----
    for name in ("rail", "powered_rail", "detector_rail", "activator_rail"):
        ways = {"north_south": ("flat", 0), "east_west": ("flat", 90), "ascending_east": ("raised_ne", 90), "ascending_west": ("raised_sw", 90), "ascending_north": ("raised_ne", 0), "ascending_south": ("raised_sw", 0)}
        table = {}
        for on in ("",) if name == "rail" else ("", "_on"):
            for part in ("flat", "raised_ne", "raised_sw"):
                s.model(f"{name}{on}_{part}", {"rail": f"{name}{on}"}, f"track_{part}")
            for way, (part, y) in ways.items():
                table[("" if name == "rail" else f"powered={'true' if on else 'false'},") + f"shape={way}"] = s.ref(f"{name}{on}_{part}", y=y)
        if name == "rail":
            s.model("rail_corner", {"rail": "rail_corner"}, "track_flat")
            table |= {f"shape={way}": s.ref("rail_corner", y=y) for way, y in (("south_east", 0), ("south_west", 90), ("north_west", 180), ("north_east", 270))}
        s.variants(name, table)
        s.flat(name)
    # the wire: a dot, a line to every side, and lines up the walls
    def wire(name, elements, picture):
        s.model(name, {"line": picture, "over": "redstone_dust_overlay", "particle": "redstone_dust_dot"}, elements=elements, ambientocclusion=False)

    ink = lambda uv, **k: dict(texture="#line", uv=uv, tintindex=0, cullface=None, **k)
    wire("redstone_dot", [box((0, 0.25, 0), (16, 0.25, 16), {"up": ink([0, 0, 16, 16]), "down": ink([0, 16, 16, 0])}, shade=False)], "redstone_dust_dot")
    for k in (0, 1):
        wire(f"redstone_line{k}", [box((0, 0.25, 0), (16, 0.25, 8), {"up": ink([0, 0, 16, 8]), "down": ink([0, 8, 16, 0])}, shade=False)], f"redstone_dust_line{k}")
        wire(f"redstone_climb{k}", [box((0, 0, 0.25), (16, 16, 0.25), {"south": ink([0, 0, 16, 16]), "north": ink([16, 0, 0, 16])}, shade=False)], f"redstone_dust_line{k}")
    on = "side|up"
    s.parts("redstone_wire", [({"OR": [{"north": "none", "east": "none", "south": "none", "west": "none"}, {"north": on, "east": on}, {"east": on, "south": on}, {"south": on, "west": on}, {"west": on, "north": on}]}, s.ref("redstone_dot")),
                              ({"north": on}, s.ref("redstone_line0")), ({"south": on}, s.ref("redstone_line0", y=180)), ({"east": on}, s.ref("redstone_line1", y=90)), ({"west": on}, s.ref("redstone_line1", y=270)),
                              ({"north": "up"}, s.ref("redstone_climb0")), ({"south": "up"}, s.ref("redstone_climb0", y=180)), ({"east": "up"}, s.ref("redstone_climb1", y=90)), ({"west": "up"}, s.ref("redstone_climb1", y=270))])

    def little_torch(x, z, lit, top=7):
        t = "#lit" if lit else "#unlit"
        side = (t, [7, 6, 9, 11])
        return [box((x - 1, 2, z - 1), (x + 1, top, z + 1), {"up": (t, [7, 6, 9, 8]), "sides": side}, shade=not lit)]

    base = [box((0, 0, 0), (16, 2, 16), {"down": "#slab", "up": "#top", "sides": ("#slab", [0, 14, 16, 16])})]
    table = {}
    for powered in ("false", "true"):
        for locked in ("false", "true"):
            for delay in range(1, 5):
                lit_, name = powered == "true", f"repeater_{delay}" + ("_on" if powered == "true" else "") + ("_locked" if locked == "true" else "")
                z = 6 + 2 * delay - 1
                other = [box((2, 2, z - 1), (14, 4, z + 1), {"all": "#lock"})] if locked == "true" else little_torch(8, z, lit_)
                s.model(name, {"slab": "smooth_stone", "top": "repeater_on" if lit_ else "repeater", "lit": "redstone_torch", "unlit": "redstone_torch_off", "lock": "bedrock", "particle": "repeater"}, elements=base + little_torch(8, 3, lit_) + other, ambientocclusion=False)
                for d, y in FROM_SOUTH.items():
                    table[f"delay={delay},facing={d},locked={locked},powered={powered}"] = s.ref(name, y=y)
    s.variants("repeater", table)
    s.flat("repeater", "item/repeater")
    table = {}
    for mode in ("compare", "subtract"):
        for powered in ("false", "true"):
            lit_, name = powered == "true", f"comparator_{mode}" + ("_on" if powered == "true" else "")
            s.model(name, {"slab": "smooth_stone", "top": "comparator_on" if lit_ else "comparator", "lit": "redstone_torch", "unlit": "redstone_torch_off", "particle": "comparator"},
                    elements=base + little_torch(5, 12, lit_) + little_torch(11, 12, lit_) + little_torch(8, 3, mode == "subtract", 7 if mode == "subtract" else 5), ambientocclusion=False)
            for d, y in FROM_SOUTH.items():
                table[f"facing={d},mode={mode},powered={powered}"] = s.ref(name, y=y)
    s.variants("comparator", table)
    s.flat("comparator", "item/comparator")
    for down in ("", "_on"):
        lean = ("x", 45 if down else -45, (8, 1, 8))
        s.model(f"lever{down}", {"base": "cobblestone", "lever": "lever", "particle": "cobblestone"}, elements=[box((5, 0, 4), (11, 3, 12), {"all": "#base"}), box((7, 1, 7), (9, 11, 9), {"up": ("#lever", [7, 6, 9, 8]), "sides": ("#lever", [7, 6, 9, 16])}, lean)], ambientocclusion=False)
    table = {}
    for face, x, plus in (("floor", 0, 0), ("wall", 90, 0), ("ceiling", 180, 180)):
        for d, y in TURN.items():
            for on_ in ("false", "true"):
                table[f"face={face},facing={d},powered={on_}"] = s.ref("lever_on" if on_ == "false" else "lever", x, y + plus)
    s.variants("lever", table)
    s.flat("lever")
    for name, top in (("piston", "piston_top"), ("sticky_piston", "piston_top_sticky")):
        s.model(name, {"particle": "piston_side", "north": top, "south": "piston_bottom", "side": "piston_side"}, elements=[box((0, 0, 0), (16, 16, 16), {
            "north": "#north", "south": "#south", "up": ("#side", [0, 0, 16, 16]), "down": dict(texture="#side", uv=[0, 0, 16, 16], rotation=180), "west": dict(texture="#side", uv=[0, 0, 16, 16], rotation=270), "east": dict(texture="#side", uv=[0, 0, 16, 16], rotation=90)})])
        s.model(f"{name}_item", {"particle": "piston_side", "down": "piston_bottom", "up": top, **{d: "piston_side" for d in SIDES}}, "cube")
        s.items[name] = f"block/{name}_item"
    s.model("piston_base", {"particle": "piston_side", "inside": "piston_inner", "south": "piston_bottom", "side": "piston_side"}, elements=[box((0, 0, 4), (16, 16, 16), {
        "north": "#inside", "south": "#south", "up": ("#side", [0, 4, 16, 16]), "down": dict(texture="#side", uv=[0, 4, 16, 16], rotation=180), "west": dict(texture="#side", uv=[0, 4, 16, 16], rotation=270), "east": dict(texture="#side", uv=[0, 4, 16, 16], rotation=90)})])
    for name in ("piston", "sticky_piston"):
        s.variants(name, {f"extended={out},facing={d}": s.ref("piston_base" if out == "true" else name, **t) for d, t in SIX.items() for out in ("true", "false")})
    table = {}
    for kind, top in (("normal", "piston_top"), ("sticky", "piston_top_sticky")):
        for short, far in (("false", 20), ("true", 16)):
            name = f"piston_head_{kind}" + ("_short" if short == "true" else "")
            arm = [0, 0, 16, 4]
            s.model(name, {"particle": top, "platform": top, "back": "piston_top", "side": "piston_side"}, elements=[
                box((0, 0, 0), (16, 16, 4), {"north": "#platform", "south": "#back", "up": ("#side", arm), "down": dict(texture="#side", uv=arm, rotation=180), "west": dict(texture="#side", uv=arm, rotation=270), "east": dict(texture="#side", uv=arm, rotation=90)}),
                box((6, 6, 4), (10, 10, far), {"up": dict(texture="#side", uv=arm, rotation=90, cullface=None), "down": dict(texture="#side", uv=arm, rotation=270, cullface=None), "west": dict(texture="#side", uv=[16, 4, 0, 0], cullface=None), "east": dict(texture="#side", uv=arm, cullface=None)})])
            table |= {f"facing={d},short={short},type={kind}": s.ref(name, **t) for d, t in SIX.items()}
    s.variants("piston_head", table)
    s.only_dust("moving_piston", "piston_side")
    for inverted in ("", "_inverted"):
        s.model(f"daylight_detector{inverted}", {"top": f"daylight_detector{inverted}_top", "side": "daylight_detector_side", "particle": "daylight_detector_top"}, elements=[box((0, 0, 0), (16, 6, 16), {"down": "#side", "up": "#top", "sides": ("#side", [0, 10, 16, 16])})])
    s.variants("daylight_detector", {"inverted=false": s.ref("daylight_detector"), "inverted=true": s.ref("daylight_detector_inverted")})
    s.items["daylight_detector"] = "block/daylight_detector"
    for on_ in ("", "_attached"):
        lean = None if on_ else ("x", -45, (8, 6, 5.2))
        s.model(f"tripwire_hook{on_}", {"hook": "tripwire_hook", "wood": "oak_planks", "particle": "oak_planks"}, ambientocclusion=False, elements=[
            box((6, 1, 14), (10, 9, 16), {"all": "#wood"}), box((7.4, 5.2, 10), (8.8, 6.8, 14), {"all": ("#hook", [7, 9, 9, 11])}, ("x", -45, (8, 6, 14))), box((6.2, 4.2, 6.7), (9.8, 5, 10.3), {"up": ("#hook", [5, 3, 11, 9]), "down": ("#hook", [5, 3, 11, 9]), "sides": ("#hook", [5, 8, 11, 9])})])
    s.variants("tripwire_hook", {f"attached={a},facing={d}": s.ref("tripwire_hook" + ("_attached" if a == "true" else ""), y=y) for d, y in TURN.items() for a in ("true", "false")})
    s.flat("tripwire_hook")
    line = dict(texture="#wire", uv=[0, 2, 16, 0], cullface=None)
    s.model("tripwire", {"wire": "tripwire", "particle": "tripwire"}, ambientocclusion=False, elements=[box((7.75, 1.5, 0), (8.25, 1.5, 8), {"up": dict(line, rotation=90), "down": dict(line, rotation=90)}, shade=False)])
    s.parts("tripwire", [({"OR": [{d: "true"}, {k: "false" for k in TURN}]}, s.ref("tripwire", y=y)) for d, y in TURN.items()])

    # ---- furniture ----
    s.boxes("ladder", {"ladder": "ladder", "particle": "ladder"}, [box((0, 0, 15.2), (16, 16, 15.2), {"north": dict(texture="#ladder", uv=[0, 0, 16, 16]), "south": dict(texture="#ladder", uv=[16, 0, 0, 16])}, shade=False)], item=None, ambientocclusion=False)
    s.variants("ladder", {f"facing={d}": s.ref("ladder", y=y) for d, y in TURN.items()})
    s.flat("ladder")
    for k in range(7):
        x = 1 + 2 * k
        s.model(f"cake_{k}", {"top": "cake_top", "side": "cake_side", "bottom": "cake_bottom", "inside": "cake_inner", "particle": "cake_side"}, elements=[box((x, 0, 1), (15, 8, 15), {"down": "#bottom", "up": "#top", "north": "#side", "south": "#side", "east": "#side", "west": "#inside" if k else "#side"})])
    s.variants("cake", {f"bites={k}": s.ref(f"cake_{k}") for k in range(7)})
    s.flat("cake", "item/cake")
    s.boxes("enchanting_table", {"top": "enchanting_table_top", "side": "enchanting_table_side", "bottom": "enchanting_table_bottom", "particle": "enchanting_table_bottom"}, [box((0, 0, 0), (16, 12, 16), {"down": "#bottom", "up": "#top", "sides": "#side"})])
    frame = [box((0, 0, 0), (16, 13, 16), {"down": "#bottom", "up": "#top", "sides": "#side"})]
    t = {"top": "end_portal_frame_top", "side": "end_portal_frame_side", "bottom": "end_stone", "eye": "end_portal_frame_eye", "particle": "end_stone"}
    s.model("end_portal_frame", t, elements=frame)
    s.model("end_portal_frame_filled", t, elements=frame + [box((4, 13, 4), (12, 16, 12), {"up": ("#eye", [4, 4, 12, 12]), "sides": ("#eye", [4, 0, 12, 3])})])
    s.variants("end_portal_frame", {f"eye={e},facing={d}": s.ref("end_portal_frame" + ("_filled" if e == "true" else ""), y=y) for d, y in FROM_SOUTH.items() for e in ("true", "false")})
    s.items["end_portal_frame"] = "block/end_portal_frame"
    s.boxes("dragon_egg", {"all": "dragon_egg", "particle": "dragon_egg"}, [box((8 - w, y0, 8 - w), (8 + w, y1, 8 + w), {"all": "#all"}) for w, y0, y1 in ((2, 15, 16), (3, 14, 15), (4, 13, 14), (5, 11, 13), (6, 8, 11), (7, 3, 8), (6, 1, 3), (3, 0, 1))])
    for name, top in (("anvil", "anvil_top"), ("chipped_anvil", "chipped_anvil_top"), ("damaged_anvil", "damaged_anvil_top")):
        a = {"all": "#body"}
        s.model(name, {"body": "anvil", "top": top, "particle": "anvil"}, elements=[box((2, 0, 2), (14, 4, 14), a), box((4, 4, 3), (12, 5, 13), a), box((6, 5, 4), (10, 10, 12), a), box((3, 10, 0), (13, 16, 16), {"down": "#body", "up": "#top", "sides": "#body"})],
                display={**s.models["block/block"]["display"], "gui": {"rotation": [30, 135, 0], "scale": [0.625] * 3}})
        s.variants(name, {f"facing={d}": s.ref(name, y=y) for d, y in FROM_SOUTH.items()})
        s.items[name] = f"block/{name}"
    t = {"top": "hopper_top", "side": "hopper_outside", "inside": "hopper_inside", "particle": "hopper_outside"}
    body = [box((0, 10, 0), (16, 11, 16), {"down": "#side", "up": "#inside", "sides": "#side"}), box((0, 11, 0), (2, 16, 16), {"up": "#top", "sides": "#side"}), box((14, 11, 0), (16, 16, 16), {"up": "#top", "sides": "#side"}),
            box((2, 11, 0), (14, 16, 2), {"up": "#top", "north": "#side", "south": "#side"}), box((2, 11, 14), (14, 16, 16), {"up": "#top", "north": "#side", "south": "#side"}), box((4, 4, 4), (12, 10, 12), {"down": "#side", "sides": "#side"})]
    s.model("hopper", t, elements=body + [box((6, 0, 6), (10, 4, 10), {"down": "#side", "sides": "#side"})])
    s.model("hopper_side", t, elements=body + [box((6, 4, 0), (10, 8, 4), {"all": "#side"})])
    s.variants("hopper", {"facing=down": s.ref("hopper"), **{f"facing={d}": s.ref("hopper_side", y=y) for d, y in TURN.items()}})
    s.flat("hopper", "item/hopper")
    t = {"top": "cauldron_top", "side": "cauldron_side", "inside": "cauldron_inner", "bottom": "cauldron_bottom", "particle": "cauldron_side"}
    tub = [box((0, 3, 0), (2, 16, 16), {"up": "#top", "down": "#inside", "sides": "#side"}), box((14, 3, 0), (16, 16, 16), {"up": "#top", "down": "#inside", "sides": "#side"}), box((2, 3, 0), (14, 16, 2), {"up": "#top", "down": "#inside", "north": "#side", "south": "#side"}),
           box((2, 3, 14), (14, 16, 16), {"up": "#top", "down": "#inside", "north": "#side", "south": "#side"}), box((2, 3, 2), (14, 4, 14), {"up": "#inside", "down": "#inside"})]
    for x0, x1 in ((0, 4), (12, 16)):
        for z0, z1 in ((0, 2), (14, 16)):
            tub.append(box((x0, 0, z0), (x1, 3, z1), {"down": "#bottom", "sides": "#side"}))
    for x0, x1 in ((0, 2), (14, 16)):
        for z0, z1 in ((2, 4), (12, 14)):
            tub.append(box((x0, 0, z0), (x1, 3, z1), {"down": "#bottom", "sides": "#side"}))
    s.model("cauldron", t, elements=tub)
    s.one("cauldron", item=False)
    s.flat("cauldron", "item/cauldron")
    for k, high in ((1, 9), (2, 12), (3, 15)):
        s.model(f"water_cauldron_{k}", {**t, "water": "water_still"}, elements=tub + [box((2, high, 2), (14, high, 14), {"up": dict(texture="#water", tintindex=0)})])
    s.variants("water_cauldron", {f"level={k}": s.ref(f"water_cauldron_{k}") for k in (1, 2, 3)})
    s.model("lava_cauldron", {**t, "water": "lava_still"}, elements=tub + [box((2, 15, 2), (14, 15, 14), {"up": "#water"})])
    s.one("lava_cauldron", item=False)
    st, bs = "#stand", "#base"
    s.model("brewing_stand", {"stand": "brewing_stand", "base": "brewing_stand_base", "particle": "brewing_stand"}, ambientocclusion=False, elements=[
        box((7, 0, 7), (9, 14, 9), {"up": (st, [7, 7, 9, 9]), "down": (st, [7, 7, 9, 9]), "sides": (st, [7, 2, 9, 16])}), *[box(a, b_, {"all": bs}) for a, b_ in (((9, 0, 5), (15, 2, 11)), ((1, 0, 1), (7, 2, 7)), ((1, 0, 9), (7, 2, 15)))]])
    parts = [(None, s.ref("brewing_stand"))]
    for k in range(3):
        turn = (("y", 0, (8, 8, 8)), ("y", 45, (8, 8, 8)), ("y", -45, (8, 8, 8)))[k]
        for full in ("true", "false"):
            uv = ([0, 0, 8, 16] if full == "true" else [8, 0, 16, 16])
            a, b_ = ((8, 0, 8), (16, 16, 8)) if k == 0 else ((0, 0, 8), (8, 16, 8))
            back = [uv[2], 0, uv[0], 16]
            s.model(f"brewing_stand_{k}_{full}", {"stand": "brewing_stand", "particle": "brewing_stand"}, ambientocclusion=False, elements=[box(a, b_, {"north": (st, uv if k == 0 else back), "south": (st, back if k == 0 else uv)}, turn, False)])
            parts.append(({f"has_bottle_{k}": full}, s.ref(f"brewing_stand_{k}_{full}")))
    s.parts("brewing_stand", parts)
    s.flat("brewing_stand", "item/brewing_stand")
    table = [(None, s.ref("composter"))]
    side = {"down": "#bottom", "up": "#top", "sides": "#side"}
    s.model("composter", {"top": "composter_top", "bottom": "composter_bottom", "side": "composter_side", "particle": "composter_side"}, elements=[box((0, 0, 0), (16, 2, 16), {"down": "#bottom", "up": "#bottom", "sides": "#side"}), box((0, 0, 0), (2, 16, 16), side), box((14, 0, 0), (16, 16, 16), side),
                                                                                                                                         box((2, 0, 0), (14, 16, 2), side), box((2, 0, 14), (14, 16, 16), side)])
    for k in range(1, 9):
        high = min(3 + 2 * (k - 1), 15)
        s.model(f"composter_{k}", {"inside": "composter_ready" if k == 8 else "composter_compost", "particle": "composter_compost"}, elements=[box((2, 0, 2), (14, high, 14), {"up": "#inside"})])
        table.append(({"level": str(k)}, s.ref(f"composter_{k}")))
    s.parts("composter", table)
    s.items["composter"] = "block/composter"
    s.boxes("lectern", {"base": "lectern_base", "front": "lectern_front", "sides": "lectern_sides", "top": "lectern_top", "bottom": "oak_planks", "particle": "lectern_sides"}, [
        box((0, 0, 0), (16, 2, 16), {"down": "#bottom", "up": "#base", "sides": ("#base", [0, 14, 16, 16])}), box((4, 2, 4), (12, 15, 12), {"north": ("#front", [0, 0, 8, 13]), "south": ("#front", [8, 3, 16, 16]), "west": dict(texture="#sides", uv=[2, 16, 15, 8], rotation=90), "east": dict(texture="#sides", uv=[2, 8, 15, 16], rotation=90)}),
        box((0.0125, 12, 3), (15.9875, 16, 16), {"down": "#bottom", "up": ("#top", [0, 1, 16, 14]), "north": ("#sides", [0, 0, 16, 4]), "south": ("#sides", [0, 4, 16, 8]), "west": ("#sides", [0, 4, 13, 8]), "east": ("#sides", [0, 4, 13, 8])}, ("x", -22.5, (8, 8, 8)))], item=None)
    s.variants("lectern", {f"facing={d}": s.ref("lectern", y=y) for d, y in TURN.items()})
    s.items["lectern"] = "block/lectern"
    s.boxes("grindstone", {"pivot": "grindstone_pivot", "round": "grindstone_round", "side": "grindstone_side", "leg": "dark_oak_log", "particle": "grindstone_side"}, [
        box((12, 0, 6), (14, 7, 10), {"all": "#leg"}), box((2, 0, 6), (4, 7, 10), {"all": "#leg"}), box((12, 7, 5), (14, 13, 11), {"all": ("#pivot", [0, 0, 6, 6])}), box((2, 7, 5), (4, 13, 11), {"all": ("#pivot", [0, 0, 6, 6])}),
        box((4, 4, 2), (12, 16, 14), {"north": ("#round", [0, 0, 8, 12]), "south": ("#round", [0, 0, 8, 12]), "up": ("#round", [0, 0, 8, 12]), "down": ("#round", [0, 0, 8, 12]), "west": ("#side", [0, 0, 12, 12]), "east": ("#side", [0, 0, 12, 12])})], item=None)
    s.variants("grindstone", {f"face={face},facing={d}": s.ref("grindstone", x, y) for face, x in (("floor", 0), ("wall", 90), ("ceiling", 180)) for d, y in TURN.items()})
    s.items["grindstone"] = "block/grindstone"
    s.boxes("stonecutter", {"bottom": "stonecutter_bottom", "top": "stonecutter_top", "side": "stonecutter_side", "saw": "stonecutter_saw", "particle": "stonecutter_bottom"}, [
        box((0, 0, 0), (16, 9, 16), {"down": "#bottom", "up": "#top", "sides": "#side"}), box((1, 9, 8), (15, 16, 8), {"north": dict(texture="#saw", uv=[1, 9, 15, 16]), "south": dict(texture="#saw", uv=[1, 9, 15, 16])})], item=None)
    s.variants("stonecutter", {f"facing={d}": s.ref("stonecutter", y=y) for d, y in TURN.items()})
    s.items["stonecutter"] = "block/stonecutter"
    legs = [box((x, 0, z), (x + 2, 16, z + 2), {"sides": ("#side", [x, 0, x + 2, 16]), "down": ("#bottom", [x, z, x + 2, z + 2])}) for x in (0, 14) for z in (0, 14)]
    bars = [box((2, 14, 0), (14, 16, 2), {"sides": ("#side", [2, 0, 14, 2]), "down": ("#bottom", [2, 14, 14, 16])}), box((2, 14, 14), (14, 16, 16), {"sides": ("#side", [2, 0, 14, 2]), "down": ("#bottom", [2, 0, 14, 2])}),
            box((0, 14, 2), (2, 16, 14), {"sides": ("#side", [2, 0, 14, 2]), "down": ("#bottom", [0, 2, 2, 14])}), box((14, 14, 2), (16, 16, 14), {"sides": ("#side", [2, 0, 14, 2]), "down": ("#bottom", [14, 2, 16, 14])})]
    top = [box((0, 15.99, 0), (16, 16, 16), {"up": "#top", "down": dict(texture="#top", cullface=None)})]
    low = [box((0, 0, 0), (16, 2, 16), {"down": "#top", "up": "#top", "sides": ("#side", [0, 0, 16, 2])})]
    t = {"top": "scaffolding_top", "side": "scaffolding_side", "bottom": "scaffolding_bottom", "particle": "scaffolding_top"}
    s.model("scaffolding", t, elements=top + legs + bars)
    s.model("scaffolding_bottom", t, elements=top + legs + bars + low)
    s.variants("scaffolding", {"bottom=false": s.ref("scaffolding"), "bottom=true": s.ref("scaffolding_bottom")})
    s.items["scaffolding"] = "block/scaffolding"
    if has("chain"):
        for name in ("iron_chain",):
            s.boxes(name, {"all": "chain", "particle": "chain"}, [box((6.5, 0, 8), (9.5, 16, 8), {"north": ("#all", [3, 0, 0, 16]), "south": ("#all", [0, 0, 3, 16])}, ("y", 45, (8, 8, 8)), False), box((8, 0, 6.5), (8, 16, 9.5), {"west": ("#all", [6, 0, 3, 16]), "east": ("#all", [3, 0, 6, 16])}, ("y", 45, (8, 8, 8)), False)], item=None)
            s.variants(name, {f"axis={k}": s.ref(name, **v) for k, v in {"x": dict(x=90, y=90), "y": {}, "z": dict(x=90)}.items()})
            s.flat(name, "item/chain")
    pod = {0: ((6, 7, 11), (10, 12, 15), [0, 4, 4, 9], [0, 0, 4, 4]), 1: ((5, 5, 9), (11, 12, 15), [0, 6, 6, 13], [0, 0, 6, 6]), 2: ((4, 3, 7), (12, 12, 15), [0, 7, 8, 16], [0, 0, 7, 7])}
    table = {}
    for age, (a, b_, side_, up) in pod.items():
        f = ("#all", side_)
        s.model(f"cocoa_{age}", {"all": f"cocoa_stage{age}", "particle": f"cocoa_stage{age}"}, ambientocclusion=False, elements=[box(a, b_, {"sides": f, "up": ("#all", up), "down": ("#all", up)}), box((8, 12, 12), (8, 16, 16), {"west": ("#all", [12, 0, 16, 4]), "east": ("#all", [16, 0, 12, 4])})])
        table |= {f"age={age},facing={d}": s.ref(f"cocoa_{age}", y=y) for d, y in FROM_SOUTH.items()}
    s.variants("cocoa", table)
    wood = {"all": "#post"}
    s.model("bell_floor", {"bar": "dark_oak_planks", "post": "stone", "particle": "bell_bottom"}, elements=[box((2, 13, 7), (14, 15, 9), {"all": "#bar"}), box((14, 0, 4), (16, 16, 12), wood), box((0, 0, 4), (2, 16, 12), wood)])
    s.model("bell_ceiling", {"bar": "dark_oak_planks", "particle": "bell_bottom"}, elements=[box((7, 13, 7), (9, 16, 9), {"all": "#bar"})])
    s.model("bell_between_walls", {"bar": "dark_oak_planks", "particle": "bell_bottom"}, elements=[box((0, 13, 7), (16, 15, 9), {"all": "#bar"})])
    s.model("bell_wall", {"bar": "dark_oak_planks", "particle": "bell_bottom"}, elements=[box((3, 13, 7), (16, 15, 9), {"all": "#bar"})])
    s.variants("bell", {**{f"attachment=floor,facing={d}": s.ref("bell_floor", y=y) for d, y in TURN.items()}, **{f"attachment=ceiling,facing={d}": s.ref("bell_ceiling", y=y) for d, y in TURN.items()},
                        **{f"attachment=double_wall,facing={d}": s.ref("bell_between_walls", y=y) for d, y in FROM_EAST.items()}, **{f"attachment=single_wall,facing={d}": s.ref("bell_wall", y=y) for d, y in FROM_EAST.items()}})
    s.flat("bell", "item/bell")

    # ---- liquids, portals, and what the game draws by itself ----
    s.only_dust("water", "water_still")
    s.only_dust("lava", "lava_still")
    s.only_dust("bubble_column", "water_still")
    p = {"north": "#portal", "south": "#portal"}
    s.model("nether_portal_ns", {"portal": "nether_portal", "particle": "nether_portal"}, elements=[box((0, 0, 6), (16, 16, 10), p)])
    s.variants("nether_portal", {"axis=x": s.ref("nether_portal_ns"), "axis=z": s.ref("nether_portal_ns", y=90)})
    s.only_dust("end_portal", "obsidian")
    s.only_dust("end_gateway", "obsidian")
    for name, dust in (("chest", "oak_planks"), ("trapped_chest", "oak_planks"), ("ender_chest", "obsidian")):
        s.only_dust(name, dust)
    for c in ("", *(f"{k}_" for k in COLOURS)):
        s.only_dust(f"{c}shulker_box", "purpur_block")
    for c in COLOURS:
        s.only_dust(f"{c}_banner", "oak_planks")
        s.only_dust(f"{c}_wall_banner", "oak_planks")
    for head in ("skeleton", "wither_skeleton"):
        s.only_dust(f"{head}_skull", "soul_sand")
        s.only_dust(f"{head}_wall_skull", "soul_sand")
    for head in ("zombie", "player", "creeper", "dragon", "piglin"):
        s.only_dust(f"{head}_head", "soul_sand")
        s.only_dust(f"{head}_wall_head", "soul_sand")
    s.only_dust("conduit", "conduit")
    for name in ("barrier", "structure_void", "light"):
        if has(name):
            s.only_dust(name, name)

    # ---- beds and signs: their pictures are cut out of the ones of the old models (make_game.py: cut_beds, cut_signs) ----
    for c in COLOURS:
        t = {k: f"{c}_bed_{k}" for k in ("head_top", "foot_top", "head_west", "head_east", "foot_west", "foot_east", "head_end", "foot_end")} | {"leg": f"{c}_bed_leg", "bottom": "oak_planks", "particle": f"{c}_wool"}
        leg = lambda x, z: box((x, 0, z), (x + 3, 3, z + 3), {"down": ("#leg", [0, 3, 3, 6]), "sides": ("#leg", [0, 0, 3, 3])})
        head = [box((0, 3, 0), (16, 9, 16), {"down": "#bottom", "up": ("#head_top", [0, 0, 16, 16]), "north": ("#head_end", [0, 0, 16, 6]), "west": ("#head_west", [0, 0, 16, 6]), "east": ("#head_east", [0, 0, 16, 6])}), leg(0, 0), leg(13, 0)]
        foot = [box((0, 3, 0), (16, 9, 16), {"down": "#bottom", "up": ("#foot_top", [0, 0, 16, 16]), "south": ("#foot_end", [0, 0, 16, 6]), "west": ("#foot_west", [0, 0, 16, 6]), "east": ("#foot_east", [0, 0, 16, 6])}), leg(0, 13), leg(13, 13)]
        s.model(f"{c}_bed_head", t, elements=head)
        s.model(f"{c}_bed_foot", t, elements=foot)
        s.variants(f"{c}_bed", {f"facing={d},part={part}": s.ref(f"{c}_bed_{part}", y=y) for d, y in TURN.items() for part in ("head", "foot")})
        shift = lambda e, dz: {**e, "from": [e["from"][0], e["from"][1], e["from"][2] + dz], "to": [e["to"][0], e["to"][1], e["to"][2] + dz], "faces": {k: {a: b_ for a, b_ in f.items() if a != "cullface"} for k, f in e["faces"].items()}}
        s.model(f"{c}_bed_item", t, elements=[shift(e, -8) for e in head] + [shift(e, 8) for e in foot], display={
            "gui": {"rotation": [30, 160, 0], "translation": [2, 3, 0], "scale": [0.5325] * 3}, "ground": {"translation": [0, 1, 2], "scale": [0.25] * 3}, "fixed": {"rotation": [270, 0, 0], "translation": [0, 4, -2], "scale": [0.5] * 3},
            "thirdperson_righthand": {"rotation": [30, 160, 0], "translation": [0, 3, -2], "scale": [0.23] * 3}, "firstperson_righthand": {"rotation": [30, 160, 0], "translation": [0, 3, 0], "scale": [0.375] * 3}})
        s.items[f"{c}_bed"] = f"block/{c}_bed_item"
    for wood_ in WOODS:
        s.sign(wood_)
