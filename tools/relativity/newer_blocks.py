"""What came after Minecraft 1.16, which the texture pack does not know: its pictures are made from the pack's in other colours, or drawn here."""
import random

import pictures
from block_shapes import COLOURS, FROM_EAST, TURN, box
from pictures import Image

NEW_WOODS = {  # planks, bark, inside
    "mangrove": ((118, 54, 49), (84, 67, 41), (120, 55, 48)), "cherry": ((227, 179, 173), (55, 33, 44), (215, 145, 149)), "pale_oak": ((228, 218, 216), (88, 78, 76), (246, 238, 237)), "poplar": ((214, 196, 142), (150, 146, 128), (222, 206, 156)),
    "bamboo": ((194, 173, 81), (127, 144, 58), (196, 176, 84))}
AGES = {"": (192, 108, 80), "exposed_": (161, 126, 104), "weathered_": (109, 153, 111), "oxidized_": (83, 163, 133)}
STONES = dict(cobbled_deepslate=("cobblestone", (77, 77, 81)), polished_deepslate=("polished_andesite", (72, 72, 73)), deepslate_bricks=("stone_bricks", (71, 71, 71)), deepslate_tiles=("nether_bricks", (55, 55, 56)), cracked_deepslate_bricks=("cracked_stone_bricks", (65, 65, 65)),
              cracked_deepslate_tiles=("cracked_nether_bricks", (53, 53, 53)), chiseled_deepslate=("chiseled_stone_bricks", (54, 54, 55)), tuff=("andesite", (108, 110, 103)), polished_tuff=("polished_andesite", (97, 104, 100)), tuff_bricks=("stone_bricks", (98, 103, 95)), chiseled_tuff=("chiseled_stone_bricks", (89, 94, 87)),
              chiseled_tuff_bricks=("chiseled_stone_bricks", (99, 103, 96)), calcite=("diorite", (223, 224, 221)), smooth_basalt=("basalt_top", (73, 72, 78)), dripstone_block=("granite", (134, 108, 93)), amethyst_block=("packed_ice", (134, 98, 191)), raw_iron_block=("cobblestone", (166, 136, 107)),
              raw_copper_block=("cobblestone", (154, 105, 79)), raw_gold_block=("cobblestone", (222, 169, 47)), moss_block=("green_wool", (89, 110, 45)), pale_moss_block=("white_wool", (107, 112, 105)), mud=("soul_soil", (60, 57, 61)), packed_mud=("coarse_dirt", (142, 107, 80)), mud_bricks=("bricks", (137, 104, 79)),
              rooted_dirt=("coarse_dirt", (144, 104, 77)), powder_snow=("snow", (248, 253, 253)), sulfur=("sandstone_top", (216, 198, 74)), polished_sulfur=("polished_andesite", (214, 196, 78)), sulfur_bricks=("stone_bricks", (210, 190, 70)), chiseled_sulfur=("chiseled_stone_bricks", (208, 188, 70)), cinnabar=("netherrack", (152, 44, 42)),
              polished_cinnabar=("polished_granite", (156, 46, 44)), cinnabar_bricks=("stone_bricks", (146, 42, 40)), chiseled_cinnabar=("chiseled_stone_bricks", (142, 40, 38)), resin_block=("honeycomb_block", (217, 99, 25)), resin_bricks=("bricks", (206, 88, 24)), chiseled_resin_bricks=("chiseled_stone_bricks", (200, 85, 24)),
              reinforced_deepslate=("chiseled_stone_bricks", (80, 82, 79)), suspicious_sand=("sand", (208, 196, 152)), suspicious_gravel=("gravel", (124, 120, 118)), potent_sulfur=("sandstone_top", (232, 214, 60)), trial_spawner=("spawner", (59, 78, 92)), vault=("spawner", (62, 72, 80)), creaking_heart=("acacia_log_top", (120, 80, 60)),
              ochre_froglight=("glowstone", (250, 245, 206)), verdant_froglight=("glowstone", (229, 244, 228)), pearlescent_froglight=("glowstone", (245, 240, 239)), tinted_glass=("black_stained_glass", (44, 38, 46)), heavy_core=("iron_block", (82, 86, 94)))


def make(game, s, toned):
    """Pictures first, then the shapes; `game` is make_game's Game, `s` its Shapes."""
    read = lambda name: pictures.read(game.assets / f"textures/block/{name}.png").cut(0, 0, 16, 16)
    put = lambda name, image: game.save(f"block/{name}", image)
    rng = random.Random("newer")

    def dotted(image, colour, share):
        return Image(16, 16, rows=[[(*colour, 255) if rng.random() < share else p for p in row] for row in image.rows])

    for name, (source, colour) in STONES.items():
        put(name, toned(read(source), colour, 0.7))
    put("budding_amethyst", dotted(read("amethyst_block"), (200, 165, 240), 0.08))
    put("deepslate", toned(read("blackstone"), (80, 80, 83), 0.6))
    put("deepslate_top", toned(read("blackstone_top"), (87, 87, 89), 0.6))
    put("sculk", dotted(toned(read("black_wool"), (13, 30, 36), 0.8), (24, 110, 120), 0.05))
    stone, deep = read("stone"), read("deepslate")
    veins = {ore: read(f"{ore}_ore") for ore in "coal iron gold diamond emerald lapis redstone".split()}
    changed = lambda p, q: p != q
    put("copper_ore", Image(16, 16, rows=[[((224, 122, 84, 255) if (x + y) % 3 else (90, 160, 130, 255)) if changed(veins["iron"].at(x, y), stone.at(x, y)) else stone.at(x, y) for x in range(16)] for y in range(16)]))
    veins["copper"] = read("copper_ore")
    for ore, image in veins.items():
        put(f"deepslate_{ore}_ore", Image(16, 16, rows=[[image.at(x, y) if changed(image.at(x, y), stone.at(x, y)) else deep.at(x, y) for x in range(16)] for y in range(16)]))
    for age, colour in AGES.items():
        put(f"{age}copper" if age else "copper_block", toned(read("iron_block"), colour, 0.9))
        put(f"{age}cut_copper", toned(read("quartz_bricks"), colour, 0.9))
        put(f"{age}chiseled_copper", toned(read("chiseled_stone_bricks"), colour, 0.8))
        put(f"{age}copper_bulb", toned(read("redstone_lamp"), colour, 0.8))
        put(f"{age}copper_grate", toned(read("iron_trapdoor"), colour, 0.8))
        put(f"{age}copper_trapdoor", toned(read("iron_trapdoor"), colour, 0.8))
        for half in ("bottom", "top"):
            put(f"{age}copper_door_{half}", toned(read(f"iron_door_{half}"), colour, 0.8))
        game.item_picture(f"{age}copper_door", toned(game.picture("item/iron_door"), colour, 0.8))
        put(f"{age}copper_bars", toned(read("iron_bars"), colour, 0.8))
    for wood, (planks, bark, inside) in NEW_WOODS.items():
        put(f"{wood}_planks", toned(read("oak_planks" if wood != "bamboo" else "birch_planks"), planks, 0.9))
        block = "bamboo_block" if wood == "bamboo" else f"{wood}_log"
        put(block, toned(read("oak_log" if wood != "poplar" else "birch_log"), bark, 0.9))
        put(f"{block}_top", toned(read("oak_log_top"), inside, 0.8))
        put(f"stripped_{block}", toned(read("stripped_oak_log"), inside, 0.8))
        put(f"stripped_{block}_top", toned(read("oak_log_top"), inside, 0.7))
        for half in ("bottom", "top"):
            put(f"{wood}_door_{half}", toned(read(f"birch_door_{half}"), planks, 0.9))
        game.item_picture(f"{wood}_door", toned(game.picture("item/birch_door"), planks, 0.9))
        game.item_picture(f"{wood}_sign", toned(game.picture("item/oak_sign"), planks, 0.9))
        put(f"{wood}_trapdoor", toned(read("birch_trapdoor"), planks, 0.9))
        for part in ("front", "back", "edge", "post"):
            put(f"{wood}_sign_{part}", toned(read(f"oak_sign_{part}"), planks, 0.9))
        if wood != "bamboo":
            put(f"{wood}_sapling" if wood != "mangrove" else "mangrove_propagule", toned(read("birch_sapling"), {"cherry": (230, 150, 180), "pale_oak": (150, 156, 146), "poplar": (210, 170, 60)}.get(wood, (90, 130, 60)), 0.8))
    put("bamboo_mosaic", toned(read("quartz_bricks"), (190, 170, 78), 1.0))
    grey_leaves = read("oak_leaves")
    put("mangrove_leaves", grey_leaves)
    for name, colour in dict(cherry_leaves=(229, 173, 194), pale_oak_leaves=(116, 125, 116), azalea_leaves=(90, 115, 44), red_poplar_leaves=(178, 60, 40), orange_poplar_leaves=(214, 124, 40), yellow_poplar_leaves=(222, 184, 58)).items():
        put(name, toned(grey_leaves, colour, 0.8))
    put("flowering_azalea_leaves", Image(16, 16, rows=[[(214, 108, 196, 255) if p[3] and rng.random() < 0.16 else p for p in row] for row in read("azalea_leaves").rows]))
    # plants of many colours, from the ones there are
    for name, source, colour in (("bush", "fern", None), ("firefly_bush", "fern", (70, 96, 50)), ("short_dry_grass", "short_grass", (196, 166, 92)), ("tall_dry_grass", "short_grass", (188, 154, 84)), ("red_shrub", "fern", (168, 56, 44)), ("hanging_roots", "vine", (150, 108, 84)), ("pale_hanging_moss", "vine", (112, 118, 108)),
                                 ("cave_vines", "vine", (90, 110, 44)), ("cactus_flower", "allium", (236, 120, 170)), ("torchflower", "orange_tulip", (230, 130, 40)), ("closed_eyeblossom", "white_tulip", (104, 100, 100)), ("open_eyeblossom", "orange_tulip", (240, 150, 60)), ("golden_dandelion", "dandelion", (250, 210, 70)),
                                 ("spore_blossom", "peony_top", (210, 100, 160)), ("small_dripleaf", "fern", (96, 130, 50)), ("shelf_mushroom", "brown_mushroom", (180, 130, 90)), ("pitcher_plant", "allium", (110, 130, 190)), ("mangrove_roots", "oak_leaves", (76, 60, 39))):
        put(name, read(source) if colour is None else toned(read(source), colour, 0.8))
    put("cave_vines_lit", Image(16, 16, rows=[[(250, 170, 60, 255) if p[3] and rng.random() < 0.12 else p for p in row] for row in read("cave_vines").rows]))
    scattered = lambda a, b, share: Image(16, 16, rows=[[((*(a if rng.random() < 0.7 else b), 255) if rng.random() < share else (0, 0, 0, 0)) for _ in range(16)] for _ in range(16)])
    put("pink_petals", scattered((247, 181, 218), (110, 150, 60), 0.45))
    put("wildflowers", scattered((246, 226, 110), (110, 150, 60), 0.4))
    put("leaf_litter", scattered((150, 108, 60), (120, 84, 48), 0.6))
    put("glow_lichen", scattered((112, 130, 121), (150, 180, 160), 0.6))
    put("sculk_vein", scattered((8, 50, 60), (20, 110, 120), 0.5))
    put("resin_clump", scattered((226, 110, 30), (250, 140, 40), 0.5))
    for name, high in (("small_amethyst_bud", 5), ("medium_amethyst_bud", 8), ("large_amethyst_bud", 11), ("amethyst_cluster", 15)):
        im = Image(16, 16)
        for x0, h in ((8, high), (5, high * 2 // 3), (11, high * 3 // 4), (3, high // 2), (13, high // 2)):
            for y in range(h):
                for x in range(x0 - (1 if y < h - 2 else 0), x0 + 1):
                    im.rows[15 - y][x] = (207, 160, 243, 255) if x == x0 - 1 else (150, 100, 205, 255)
        put(name, im)
    for way in ("up", "down"):
        for part, (a, b) in dict(tip=(0, 3), tip_merge=(1, 3), frustum=(3, 4), middle=(4, 5), base=(5, 7)).items():
            im = Image(16, 16)
            for y in range(16):
                t = y / 15 if way == "up" else 1 - y / 15
                w = a + (b - a) * t
                for x in range(16):
                    if abs(x - 7.5) <= max(0.6, w):
                        im.rows[y][x] = read("dripstone_block").at(x, y)
            put(f"pointed_dripstone_{way}_{part}", im)
    for c in ("", *(f"{k}_" for k in COLOURS)):
        put(f"{c}candle", toned(read("white_wool"), (232, 214, 180), 0.5) if not c else read(f"{c}wool"))

    for wood, colour in (("crimson", (101, 48, 70)), ("warped", (43, 104, 99))):  # (the pack has no such signs to hold)
        game.item_picture(f"{wood}_sign", toned(game.picture("item/oak_sign"), colour, 0.9))

    # ---- shapes ----
    for name in STONES:
        if name not in ("deepslate", "heavy_core", "creaking_heart"):
            s.cube(name)
    s.cube("sculk")
    s.cube("budding_amethyst")
    s.cube("bamboo_mosaic")
    s.pillar("deepslate", "deepslate_top", "deepslate")
    s.one("infested_deepslate", "deepslate")
    s.model("creaking_heart", {"end": "creaking_heart", "side": "pale_oak_log"}, "cube_column")
    s.one("creaking_heart")
    s.cube("copper_ore")
    for ore in veins:
        name = f"deepslate_{ore}_ore"
        s.cube(name)
        if ore == "redstone":
            s.variants(name, {"lit=false": s.ref(name), "lit=true": s.ref(name)})
    of = dict(cobbled_deepslate="cobbled_deepslate", polished_deepslate="polished_deepslate", deepslate_brick="deepslate_bricks", deepslate_tile="deepslate_tiles", tuff="tuff", polished_tuff="polished_tuff", tuff_brick="tuff_bricks", mud_brick="mud_bricks", sulfur="sulfur", polished_sulfur="polished_sulfur",
              sulfur_brick="sulfur_bricks", cinnabar="cinnabar", polished_cinnabar="polished_cinnabar", cinnabar_brick="cinnabar_bricks", resin_brick="resin_bricks")
    for name, picture in of.items():
        s.slab(f"{name}_slab", picture)
        s.stairs(f"{name}_stairs", picture)
        s.wall(f"{name}_wall", picture)
    s.slab("bamboo_mosaic_slab", "bamboo_mosaic")
    s.stairs("bamboo_mosaic_stairs", "bamboo_mosaic")
    for c in COLOURS:
        for kind in ("wool", "concrete", "terracotta"):
            s.slab(f"{c}_{kind}_slab", f"{c}_{kind}")
            s.stairs(f"{c}_{kind}_stairs", f"{c}_{kind}")
    for wax in ("", "waxed_"):
        for age in AGES:
            whole = f"{wax}{age}copper" if age else f"{wax}copper_block"
            s.cube(whole, f"{age}copper" if age else "copper_block")
            for kind in ("cut_copper", "chiseled_copper", "copper_grate"):
                s.cube(f"{wax}{age}{kind}", f"{age}{kind}")
            s.cube(f"{wax}{age}copper_bulb", f"{age}copper_bulb")
            s.slab(f"{wax}{age}cut_copper_slab", f"{age}cut_copper")
            s.stairs(f"{wax}{age}cut_copper_stairs", f"{age}cut_copper")
            s.door(f"{wax}{age}copper_door", f"{age}copper")
            s.flat(f"{wax}{age}copper_door", f"item/{age}copper_door")
            for part in ("bottom", "top", "open"):
                s.model(f"{wax}{age}copper_trapdoor_{part}", {"texture": f"{age}copper_trapdoor"}, f"trapdoor_{part}")
            s.variants(f"{wax}{age}copper_trapdoor", {f"facing={d},half={h},open={o}": s.ref(f"{wax}{age}copper_trapdoor_" + ("open" if o == "true" else h), y=y) for d, y in TURN.items() for h in ("bottom", "top") for o in ("true", "false")})
            s.items[f"{wax}{age}copper_trapdoor"] = f"block/{wax}{age}copper_trapdoor_bottom"
            s.pane(f"{wax}{age}copper_bars", f"{age}copper_bars", f"{age}copper_bars")
    for wood in NEW_WOODS:
        planks, log = f"{wood}_planks", "bamboo_block" if wood == "bamboo" else f"{wood}_log"
        s.cube(planks)
        for bare in ("", "stripped_"):
            s.pillar(f"{bare}{log}", f"{bare}{log}_top", f"{bare}{log}")
            if wood != "bamboo":
                s.pillar(f"{bare}{wood}_wood", f"{bare}{log}", f"{bare}{log}")
        s.slab(f"{wood}_slab", planks)
        s.stairs(f"{wood}_stairs", planks)
        s.fence(f"{wood}_fence", planks)
        s.gate(f"{wood}_fence_gate", planks)
        s.door(f"{wood}_door", wood)
        s.trapdoor(f"{wood}_trapdoor")
        s.plate(f"{wood}_pressure_plate", planks)
        s.button(f"{wood}_button", planks)
        s.sign(wood)
        if wood not in ("bamboo", "mangrove"):
            s.plant(f"{wood}_sapling")
    s.model("mangrove_leaves", {"all": "mangrove_leaves"}, "tinted_cube")
    s.one("mangrove_leaves")
    for name in ("cherry_leaves", "pale_oak_leaves", "azalea_leaves", "flowering_azalea_leaves", "red_poplar_leaves", "orange_poplar_leaves", "yellow_poplar_leaves", "mangrove_roots"):
        s.cube(name)
    s.pillar("muddy_mangrove_roots", "mud", "mangrove_log")
    s.plant("bush", True)
    for name in ("mangrove_propagule", "firefly_bush", "short_dry_grass", "tall_dry_grass", "red_shrub", "hanging_roots", "pale_hanging_moss", "cactus_flower", "torchflower", "closed_eyeblossom", "open_eyeblossom", "golden_dandelion", "spore_blossom", "shelf_mushroom", "pitcher_plant"):
        s.plant(name)
    s.model("small_dripleaf", {"cross": "small_dripleaf"}, "cross")
    s.one("small_dripleaf", item=False)
    s.flat("small_dripleaf")
    for name in ("cave_vines", "cave_vines_plant"):
        for lit in ("", "_lit"):
            s.model(f"{name}{lit}", {"cross": f"cave_vines{lit}"}, "cross")
        s.variants(name, {"berries=false": s.ref(name), "berries=true": s.ref(f"{name}_lit")})
    s.model("torchflower_crop", {"cross": "torchflower"}, "cross")
    s.one("torchflower_crop", item=False)
    for name in ("pink_petals", "wildflowers", "leaf_litter"):
        f = dict(texture="#flat", uv=[0, 0, 16, 16])
        s.boxes(name, {"flat": name, "particle": name}, [box((0, 0.25, 0), (16, 0.25, 16), {"up": f, "down": dict(f, uv=[0, 16, 16, 0])}, shade=False)], item=None, ambientocclusion=False)
        s.variants(name, {f"facing={d}": s.ref(name, y=y) for d, y in TURN.items()})
        s.flat(name)
    for name in ("glow_lichen", "sculk_vein", "resin_clump"):
        f = dict(texture="#thin", uv=[0, 0, 16, 16], cullface=None)
        s.model(name, {"thin": name, "particle": name}, elements=[box((0, 0, 0.1), (16, 16, 0.1), {"north": dict(f, uv=[16, 0, 0, 16]), "south": dict(f)}, shade=False)], ambientocclusion=False)
        s.parts(name, [({d: "true"}, s.ref(name, y=y)) for d, y in TURN.items()] + [({"up": "true"}, s.ref(name, x=270)), ({"down": "true"}, s.ref(name, x=90))])
        s.flat(name)
    for name, wool in (("moss_carpet", "moss_block"), ("pale_moss_carpet", "pale_moss_block")):
        s.model(name, {"wool": wool}, "carpet")
        s.one(name)
    for name, top in (("azalea", "azalea_leaves"), ("flowering_azalea", "flowering_azalea_leaves")):
        s.boxes(name, {"top": top, "stem": "acacia_log", "particle": top}, [box((0, 8, 0), (16, 16, 16), {"up": "#top", "down": "#top", "sides": ("#top", [0, 0, 16, 8])}), box((7, 0, 7), (9, 8, 9), {"sides": "#stem"})])
    s.boxes("big_dripleaf", {"leaf": "moss_block", "stem": "bamboo_stalk", "particle": "moss_block"}, [box((0, 13, 0), (16, 15, 16), {"all": "#leaf"}), box((7, 0, 11), (9, 13, 13), {"sides": ("#stem", [0, 0, 2, 13])})], item=None)
    s.model("big_dripleaf_stem", {"stem": "bamboo_stalk", "particle": "moss_block"}, elements=[box((7, 0, 11), (9, 16, 13), {"sides": ("#stem", [0, 0, 2, 16])})])
    for name in ("big_dripleaf", "big_dripleaf_stem"):
        s.variants(name, {f"facing={d}": s.ref(name, y=y) for d, y in TURN.items()})
    s.items["big_dripleaf"] = "block/big_dripleaf"
    for name in ("small_amethyst_bud", "medium_amethyst_bud", "large_amethyst_bud", "amethyst_cluster"):
        s.model(name, {"cross": name}, "cross")
        s.variants(name, {"facing=up": s.ref(name), "facing=down": s.ref(name, 180), **{f"facing={d}": s.ref(name, 90, y) for d, y in TURN.items()}})
        s.flat(name)
    table = {}
    for way in ("up", "down"):
        for part in ("tip", "tip_merge", "frustum", "middle", "base"):
            s.model(f"pointed_dripstone_{way}_{part}", {"cross": f"pointed_dripstone_{way}_{part}"}, "cross")
            table[f"thickness={part},vertical_direction={way}"] = s.ref(f"pointed_dripstone_{way}_{part}")
    s.variants("pointed_dripstone", table)
    s.flat("pointed_dripstone", "block/pointed_dripstone_up_tip")
    s.boxes("sculk_sensor", {"all": "sculk", "particle": "sculk"}, [box((0, 0, 0), (16, 8, 16), {"all": "#all"})])
    s.boxes("sculk_shrieker", {"all": "sculk", "bone": "bone_block_top", "particle": "sculk"}, [box((0, 0, 0), (16, 8, 16), {"all": "#all"}), box((1, 8, 1), (15, 15, 15), {"sides": ("#bone", [0, 0, 16, 8]), "up": "#bone"})])
    s.pillar("sculk_catalyst", "sculk", "bone_block_side", axis=False)
    s.boxes("heavy_core", {"all": "heavy_core", "particle": "heavy_core"}, [box((4, 0, 4), (12, 8, 12), {"all": "#all"})])
    for c in ("", *(f"{k}_" for k in COLOURS)):
        spots = {1: [(7, 6, 7)], 2: [(5, 6, 7), (9, 5, 6)], 3: [(7, 3, 9), (5, 5, 7), (8, 6, 6)], 4: [(6, 3, 8), (9, 5, 8), (5, 5, 5), (8, 6, 5)]}
        table = {}
        for n, places in spots.items():
            s.model(f"{c}candle_{n}", {"wax": f"{c}candle", "wick": "black_wool", "particle": f"{c}candle"}, elements=[e for x, h, z in places for e in (box((x, 0, z), (x + 2, h, z + 2), {"all": "#wax"}), box((x + 0.75, h, z + 0.75), (x + 1.25, h + 1, z + 1.25), {"all": "#wick"}))])
            table[f"candles={n}"] = s.ref(f"{c}candle_{n}")
        s.variants(f"{c}candle", table)
        s.items[f"{c}candle"] = f"block/{c}candle_1"

    last(game, s, toned, read, put)


def last(game, s, toned, read, put):
    """The rest: signs that hang, shelves, chests and lanterns of copper, cakes with candles and the like."""
    for way in ("up", "down"):
        for part in ("tip", "tip_merge", "frustum", "middle", "base"):
            put(f"sulfur_spike_{way}_{part}", toned(read(f"pointed_dripstone_{way}_{part}"), (222, 204, 76), 0.8))
            s.model(f"sulfur_spike_{way}_{part}", {"cross": f"sulfur_spike_{way}_{part}"}, "cross")
    s.variants("sulfur_spike", {f"thickness={part},vertical_direction={way}": s.ref(f"sulfur_spike_{way}_{part}") for way in ("up", "down") for part in ("tip", "tip_merge", "frustum", "middle", "base")})
    s.flat("sulfur_spike", "block/sulfur_spike_up_tip")

    # signs on chains, and shelves
    woods = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "crimson", "warped", *NEW_WOODS]
    for wood in woods:
        planks = f"{wood}_planks"
        t = {"wood": planks, "chain": "chain", "particle": planks}
        links = [box((x, 10, 8), (x + 3, 16, 8), {"north": ("#chain", [0, 0, 3, 6]), "south": ("#chain", [0, 0, 3, 6])}, shade=False) for x in (2, 11)]
        board = [box((1, 0, 7), (15, 10, 9), {"all": "#wood"})]
        s.model(f"{wood}_hanging_sign", t, elements=board + links)
        s.model(f"{wood}_wall_hanging_sign", t, elements=board + links + [box((0, 14, 6), (16, 16, 10), {"all": "#wood"})])
        s.variants(f"{wood}_hanging_sign", {f"rotation={k}": s.ref(f"{wood}_hanging_sign", y=(k + 2) // 4 * 90 % 360) for k in range(16)})
        s.variants(f"{wood}_wall_hanging_sign", {f"facing={d}": s.ref(f"{wood}_wall_hanging_sign", y=y) for d, y in TURN.items()})
        s.items[f"{wood}_hanging_sign"] = f"block/{wood}_wall_hanging_sign"
        s.model(f"{wood}_shelf", {"wood": planks, "particle": planks}, elements=[box((0, 0, 13), (16, 16, 16), {"all": "#wood"}), box((0, 0, 11), (16, 4, 13), {"all": "#wood"}), box((0, 12, 11), (16, 16, 13), {"all": "#wood"})])
        s.variants(f"{wood}_shelf", {f"facing={d}": s.ref(f"{wood}_shelf", y=y) for d, y in TURN.items()})
        s.items[f"{wood}_shelf"] = f"block/{wood}_shelf"

    # copper: chests, lanterns, chains, rods and statues of every age
    for age, colour in AGES.items():
        metal = f"{age}copper" if age else "copper_block"
        put(f"{age}copper_lantern", toned(read("lantern"), colour, 0.6))
        put(f"{age}copper_chain", toned(read("chain"), colour, 0.8))
        for wax in ("", "waxed_"):
            of = f"{wax}{age}"
            s.boxes(f"{of}copper_chest", {"all": metal, "lock": "iron_block", "particle": metal}, [box((1, 0, 1), (15, 10, 15), {"all": "#all"}), box((1, 10, 1), (15, 14, 15), {"all": "#all"}), box((7, 7, 0), (9, 11, 1), {"all": "#lock"})])
            s.variants(f"{of}copper_chest", {f"facing={d}": s.ref(f"{of}copper_chest", y=y) for d, y in TURN.items()})
            for hang, up in (("", 0), ("_hanging", 1)):
                picture = f"{age}copper_lantern"
                s.model(f"{of}copper_lantern{hang}", {"lantern": picture, "particle": picture}, elements=[box((5, up, 5), (11, 7 + up, 11), {"down": ("#lantern", [0, 9, 6, 15]), "up": ("#lantern", [0, 9, 6, 15]), "sides": ("#lantern", [0, 2, 6, 9])}), box((6, 7 + up, 6), (10, 9 + up, 10), {"up": ("#lantern", [1, 10, 5, 14]), "sides": ("#lantern", [1, 0, 5, 2])})])
            s.variants(f"{of}copper_lantern", {"hanging=false": s.ref(f"{of}copper_lantern"), "hanging=true": s.ref(f"{of}copper_lantern_hanging")})
            s.items[f"{of}copper_lantern"] = f"block/{of}copper_lantern"
            chain = f"{age}copper_chain"
            s.model(f"{of}copper_chain", {"all": chain, "particle": chain}, elements=[box((6.5, 0, 8), (9.5, 16, 8), {"north": ("#all", [3, 0, 0, 16]), "south": ("#all", [0, 0, 3, 16])}, ("y", 45, (8, 8, 8)), False), box((8, 0, 6.5), (8, 16, 9.5), {"west": ("#all", [6, 0, 3, 16]), "east": ("#all", [3, 0, 6, 16])}, ("y", 45, (8, 8, 8)), False)])
            s.variants(f"{of}copper_chain", {"axis=y": s.ref(f"{of}copper_chain"), "axis=z": s.ref(f"{of}copper_chain", 90), "axis=x": s.ref(f"{of}copper_chain", 90, 90)})
            s.flat(f"{of}copper_chain", f"block/{chain}")
            s.model(f"{of}lightning_rod", {"all": metal, "particle": metal}, elements=[box((6, 12, 6), (10, 16, 10), {"all": "#all"}), box((7, 0, 7), (9, 12, 9), {"all": "#all"})])
            s.variants(f"{of}lightning_rod", {"facing=up": s.ref(f"{of}lightning_rod"), "facing=down": s.ref(f"{of}lightning_rod", 180), **{f"facing={d}": s.ref(f"{of}lightning_rod", 90, y) for d, y in TURN.items()}})
            s.items[f"{of}lightning_rod"] = f"block/{of}lightning_rod"
            s.model(f"{of}copper_golem_statue", {"all": metal, "particle": metal}, elements=[box((4, 0, 6), (7, 4, 10), {"all": "#all"}), box((9, 0, 6), (12, 4, 10), {"all": "#all"}), box((4, 4, 5), (12, 9, 11), {"all": "#all"}), box((2, 3, 6), (4, 9, 10), {"all": "#all"}), box((12, 3, 6), (14, 9, 10), {"all": "#all"}), box((4, 9, 3), (12, 14, 12), {"all": "#all"}), box((7, 14, 7), (9, 16, 9), {"all": "#all"})])
            s.variants(f"{of}copper_golem_statue", {f"facing={d}": s.ref(f"{of}copper_golem_statue", y=y) for d, y in TURN.items()})
            s.items[f"{of}copper_golem_statue"] = f"block/{of}copper_golem_statue"
    put("copper_torch", Image(16, 16, rows=[[(130, 230, 150, 255) if p[3] and p[0] > 180 else p for p in row] for row in read("torch").rows]))
    s.model("copper_torch", {"torch": "copper_torch"}, "torch_standing")
    s.one("copper_torch", item=False)
    s.model("copper_wall_torch", {"torch": "copper_torch"}, "torch_on_wall")
    s.variants("copper_wall_torch", {f"facing={d}": s.ref("copper_wall_torch", y=y) for d, y in FROM_EAST.items()})
    s.flat("copper_torch", "block/copper_torch")

    for c in ("", *(f"{k}_" for k in COLOURS)):
        s.model(f"{c}candle_cake", {"top": "cake_top", "side": "cake_side", "bottom": "cake_bottom", "wax": f"{c}candle", "wick": "black_wool", "particle": "cake_side"},
                elements=[box((1, 0, 1), (15, 8, 15), {"down": "#bottom", "up": "#top", "sides": "#side"}), box((7, 8, 7), (9, 14, 9), {"all": "#wax"}), box((7.75, 14, 7.75), (8.25, 15, 8.25), {"all": "#wick"})])
        s.one(f"{c}candle_cake", item=False)
    for name, picture in dict(cherry_sapling="cherry_sapling", pale_oak_sapling="pale_oak_sapling", poplar_sapling="poplar_sapling", mangrove_propagule="mangrove_propagule", torchflower="torchflower", closed_eyeblossom="closed_eyeblossom", open_eyeblossom="open_eyeblossom", golden_dandelion="golden_dandelion",
                              azalea_bush="azalea_leaves", flowering_azalea_bush="flowering_azalea_leaves").items():
        s.model(f"potted_{name}", {"plant": picture}, "potted")
        s.one(f"potted_{name}", item=False)
    t = {"side": "cauldron_side", "snow": "powder_snow", "particle": "cauldron_side"}
    for level, high in ((1, 9), (2, 12), (3, 15)):
        s.model(f"powder_snow_cauldron_{level}", t, elements=[box((0, 3, 0), (2, 16, 16), {"all": "#side"}), box((14, 3, 0), (16, 16, 16), {"all": "#side"}), box((2, 3, 0), (14, 16, 2), {"all": "#side"}), box((2, 3, 14), (14, 16, 16), {"all": "#side"}), box((2, 3, 2), (14, high, 14), {"up": "#snow", "down": "#side"})] + [box((x, 0, z), (x + 4, 3, z + 4), {"all": "#side"}) for x in (0, 12) for z in (0, 12)])
    s.variants("powder_snow_cauldron", {f"level={k}": s.ref(f"powder_snow_cauldron_{k}") for k in (1, 2, 3)})

    # single things
    books = read("bookshelf")
    empty = Image(16, 16, rows=[[tuple(int(v * 0.35) for v in p[:3]) + (255,) if 1 <= x <= 14 and (1 <= y <= 6 or 9 <= y <= 14) else p for x, p in enumerate(row)] for y, row in enumerate(read("oak_planks").rows)])
    put("chiseled_bookshelf_empty", empty)
    put("chiseled_bookshelf_occupied", books)
    s.model("chiseled_bookshelf", {"front": "chiseled_bookshelf_empty", "side": "oak_planks", "particle": "oak_planks"}, elements=[box((0, 0, 0), (16, 16, 16), {"north": "#front", "south": "#side", "east": "#side", "west": "#side", "up": "#side", "down": "#side"})])
    parts = [({"facing": d}, s.ref("chiseled_bookshelf", y=y)) for d, y in TURN.items()]
    for k in range(6):  # (slot 0 is at the top left as one looks at it, which is the high x of a front that faces north)
        x1, y0 = 16 - 16 * (k % 3) / 3, 8 if k < 3 else 0
        s.model(f"chiseled_bookshelf_slot_{k}", {"books": "chiseled_bookshelf_occupied"}, elements=[box((round(x1 - 16 / 3, 3), y0, -0.02), (round(x1, 3), y0 + 8, -0.02), {"north": ("#books", [round(16 - x1, 3), 8 - y0, round(16 - x1 + 16 / 3, 3), 16 - y0])})])
        parts += [({"facing": d, f"slot_{k}_occupied": "true"}, s.ref(f"chiseled_bookshelf_slot_{k}", y=y)) for d, y in TURN.items()]
    s.parts("chiseled_bookshelf", parts)
    s.items["chiseled_bookshelf"] = "block/chiseled_bookshelf"
    put("crafter_top", toned(read("crafting_table_top"), (112, 98, 99), 0.7))
    put("crafter_side", toned(read("dropper_front") if game.there("block/dropper_front") else read("furnace_side"), (112, 98, 99), 0.6))
    s.model("crafter", {"top": "crafter_top", "side": "crafter_side", "particle": "crafter_side"}, elements=[box((0, 0, 0), (16, 16, 16), {"north": "#top", "south": "#side", "east": "#side", "west": "#side", "up": "#side", "down": "#side"})])
    turned = {"up": (270, 0), "down": (90, 0), **{d: (0, y) for d, y in TURN.items()}}
    s.variants("crafter", {f"orientation={o}": s.ref("crafter", *turned[o.split("_")[0]]) for o in ("down_east down_north down_south down_west east_up north_up south_up up_east up_north up_south up_west west_up".split())})
    s.items["crafter"] = "block/crafter"
    s.boxes("calibrated_sculk_sensor", {"all": "sculk", "gem": "amethyst_cluster", "particle": "sculk"}, [box((0, 0, 0), (16, 8, 16), {"all": "#all"}), box((0, 8, 8), (16, 20, 8), {"north": "#gem", "south": "#gem"}, shade=False)])
    s.boxes("decorated_pot", {"all": "terracotta", "particle": "terracotta"}, [box((1, 0, 1), (15, 16, 15), {"all": "#all"}), box((5, 16, 5), (11, 17, 11), {"all": "#all"}), box((4, 17, 4), (12, 20, 12), {"all": "#all"})])
    s.boxes("dried_ghast", {"all": "bone_block_side", "particle": "bone_block_side"}, [box((3, 0, 3), (13, 10, 13), {"all": "#all"})])
    put("sniffer_egg", toned(read("red_wool"), (160, 70, 50), 0.6))
    s.boxes("sniffer_egg", {"all": "sniffer_egg", "particle": "sniffer_egg"}, [box((1, 0, 2), (15, 16, 14), {"all": "#all"})])
    rng = random.Random("spawn")
    put("frogspawn", Image(16, 16, rows=[[((40, 34, 40, 255) if rng.random() < 0.3 else (150, 170, 190, 160)) if (x - 7.5) ** 2 + (y - 7.5) ** 2 < 56 else (0, 0, 0, 0) for x in range(16)] for y in range(16)]))
    s.model("frogspawn", {"all": "frogspawn", "particle": "frogspawn"}, elements=[box((0, 0.25, 0), (16, 0.25, 16), {"up": "#all", "down": "#all"}, shade=False)])
    s.one("frogspawn", item=False)
    s.flat("frogspawn", "block/frogspawn")
    s.model("pitcher_crop_lower", {"all": "packed_mud", "particle": "packed_mud"}, elements=[box((3, 0, 3), (13, 5, 13), {"all": "#all"})])
    s.model("pitcher_crop_grown", {"cross": "pitcher_plant", "particle": "pitcher_plant"}, "cross")
    s.model("pitcher_crop_none", {"particle": "pitcher_plant"}, elements=[])
    s.variants("pitcher_crop", {f"age={k},half={h}": s.ref("pitcher_crop_none" if h == "upper" and k < 3 else "pitcher_crop_lower" if k < 2 else "pitcher_crop_grown") for k in range(5) for h in ("lower", "upper")})
    put("straw_bed", toned(read("hay_block_side"), (206, 172, 60), 0.4))
    s.model("straw_bed", {"all": "straw_bed", "particle": "straw_bed"}, elements=[box((0, 0, 0), (16, 5, 16), {"all": "#all"})])
    s.variants("straw_bed", {f"facing={d}": s.ref("straw_bed", y=y) for d, y in TURN.items()})
    s.items["straw_bed"] = "block/straw_bed"
    for name in ("barrier", "structure_void", "light"):
        s.model(name, {"particle": "glass"}, elements=[])
        s.one(name, item=False)


def items(game, toned):
    """Things to hold that are newer than the pack: ingots, tools and the like in the colours of their material."""
    pic = lambda name: game.picture(f"item/{name}")
    made = {"copper_ingot": ("iron_ingot", (231, 124, 86)), "copper_nugget": ("iron_nugget", (231, 124, 86)), "raw_iron": ("clay_ball", (216, 175, 147)), "raw_gold": ("clay_ball", (245, 200, 70)), "raw_copper": ("clay_ball", (224, 130, 95)), "amethyst_shard": ("prismarine_shard", (177, 130, 232)),
            "echo_shard": ("prismarine_shard", (20, 90, 100)), "glow_ink_sac": ("ink_sac", (60, 210, 190)), "resin_brick": ("brick", (226, 110, 30)), "armadillo_scute": ("scute", (184, 120, 116)), "breeze_rod": ("blaze_rod", (150, 140, 220)), "wind_charge": ("snowball", (170, 180, 230)), "glow_berries": ("sweet_berries", (246, 170, 60)),
            "torchflower_seeds": ("beetroot_seeds", (120, 170, 170)), "pitcher_pod": ("cocoa_beans", (110, 150, 170)), "music_disc_otherside": ("music_disc_cat", (90, 150, 160)), "music_disc_5": ("music_disc_11", (70, 90, 100)), "music_disc_relic": ("music_disc_far", (150, 110, 90)), "blue_egg": ("egg", (130, 180, 200)), "brown_egg": ("egg", (170, 120, 80)),
            "goat_horn": ("bone", (200, 170, 130)), "trial_key": ("name_tag", (180, 120, 90)), "bundle": ("leather", (170, 100, 60)), "netherite_horse_armor": ("iron_horse_armor", (70, 64, 66)), "copper_horse_armor": ("iron_horse_armor", (214, 116, 82)), "spyglass": ("stick", (200, 130, 80)), "brush": ("stick", (190, 150, 110)),
            "powder_snow_bucket": ("milk_bucket", (225, 235, 240)), "tadpole_bucket": ("cod_bucket", (120, 130, 150)), "axolotl_bucket": ("tropical_fish_bucket", (180, 150, 180)), "recovery_compass": ("compass_16", (40, 130, 150)), "mace": ("iron_axe", (90, 90, 100)), "wolf_armor": ("leather_horse_armor", (184, 120, 116))}
    for part in "sword axe pickaxe shovel hoe helmet chestplate leggings boots".split():
        made[f"copper_{part}"] = (f"iron_{part}", (214, 116, 82))
    for wood in NEW_WOODS:
        if wood != "bamboo":
            made[f"{wood}_boat"] = ("oak_boat", NEW_WOODS[wood][0])
    made["bamboo_raft"] = ("birch_boat", NEW_WOODS["bamboo"][0])
    for name, (source, colour) in made.items():
        if name in game.items and name not in game.shown and pic(source):
            image = pic(source)
            if name.startswith("copper_") and name.endswith(("_sword", "_axe", "_pickaxe", "_shovel", "_hoe")):  # (the handle keeps its colour)
                metal = toned(image, colour, 0.9)
                image = Image(16, 16, rows=[[metal.at(x, y) if max(image.at(x, y)[:3]) - min(image.at(x, y)[:3]) < 26 else image.at(x, y) for x in range(16)] for y in range(16)])
            else:
                image = toned(image, colour, 0.9)
            game.item_picture(name, image)
            game.flat(name, f"item/{name}", held=name.endswith(("_sword", "_axe", "_pickaxe", "_shovel", "_hoe")) or name in ("mace", "brush", "breeze_rod"))
    for name, colour in (("barrier", (220, 30, 30)), ("light", (250, 230, 120)), ("structure_void", (120, 200, 220))):  # what only builders see
        ring = Image(16, 16, rows=[[(*colour, 255) if 36 <= (x - 7.5) ** 2 + (y - 7.5) ** 2 <= 60 or name == "barrier" and abs(x - y) <= 1 and (x - 7.5) ** 2 + (y - 7.5) ** 2 < 40 else (0, 0, 0, 0) for x in range(16)] for y in range(16)])
        game.item_picture(name, ring)
        game.flat(name, f"item/{name}")
    more = dict(allay="00daff 00adff", armadillo="ad716d 824848", axolotl="fbc1e3 a62d74", bogged="8a9c72 314d1b", breeze="af94df 9166df", camel="fcc369 cb9337", copper_golem="d77b5a 6a3d2c", creaking="5f5f5f fc7812", frog="d07444 ffc77c", glow_squid="095656 85f1bc", goat="a5947c 55493e", iron_golem="dbcdc1 74a332",
                snow_golem="d9f2f2 81a4a4", sniffer="871e09 25ab70", tadpole="6d533d 160a00", warden="0f4649 39d6e0", ender_dragon="1c1c1c e079fa", wither="141414 4d72a0", parched="b8a888 7a6a52", camel_husk="8a7a62 5a4c3a", happy_ghast="f9f9f9 a0c8f0", nautilus="d8b090 a05038", zombie_nautilus="6a8a70 38504a", sulfur_cube="e8d640 b0a028")
    rgb = lambda text: tuple(int(text[k:k + 2], 16) for k in (0, 2, 4))
    egg, spots = game.picture("item/spawn_egg"), game.picture("item/spawn_egg_overlay")
    for animal, pair in more.items():
        base, dots = pair.split()
        if f"{animal}_spawn_egg" in game.items:
            game.item_picture(f"{animal}_spawn_egg", egg.tinted(*rgb(base)).paste(spots.tinted(*rgb(dots)), 0, 0))
            game.flat(f"{animal}_spawn_egg", f"item/{animal}_spawn_egg")


# ---- animals that came later: painted on their models ----
LATER = {"goat/goat": ("goat", (205, 196, 182)), "axolotl/axolotl_lucy": ("axolotl", (251, 193, 227)), "axolotl/axolotl_wild": ("axolotl", (122, 92, 68)), "axolotl/axolotl_gold": ("axolotl", (250, 205, 40)), "axolotl/axolotl_cyan": ("axolotl", (200, 230, 240)), "axolotl/axolotl_blue": ("axolotl", (72, 84, 190)),
         "frog/frog_temperate": ("frog", (208, 121, 60)), "frog/frog_warm": ("frog", (190, 196, 190)), "frog/frog_cold": ("frog", (90, 130, 70)), "tadpole/tadpole": ("tadpole", (108, 84, 62)), "allay/allay": ("allay", (60, 190, 250)), "warden/warden": ("warden", (18, 60, 70)), "camel/camel": ("camel", (226, 176, 104)),
         "sniffer/sniffer": ("sniffer", (150, 58, 40)), "armadillo/armadillo": ("armadillo", (173, 113, 109)), "breeze/breeze": ("breeze", (150, 140, 215)), "creaking/creaking": ("creaking", (100, 92, 92)), "copper_golem/copper_golem": ("iron_golem", (200, 112, 82))}


def sizes(quads):  # the picture a model was made for: the smallest whose texels its corners fall on
    for size in ((64, 32), (64, 64), (32, 32), (128, 64), (128, 128), (192, 192), (48, 48), (256, 256)):
        if all(abs(v[3] * size[0] - round(v[3] * size[0])) < 0.02 and abs(v[4] * size[1] - round(v[4] * size[1])) < 0.02 for q in quads for v in q):
            return size
    return 128, 128


def paint(models, model, colour, quads_of):
    part = models.get(f"minecraft:{model}#main")
    if part is None:
        return None
    w, h = sizes(list(quads_of(part)))
    image = Image(w, h)

    def go(p, name):
        for q in p.get("polygons", []):
            x0, x1 = (round(f(v[3] for v in q) * w) for f in (min, max))
            y0, y1 = (round(f(v[4] for v in q) * h) for f in (min, max))
            front = all(abs(v[2] - q[0][2]) < 0.01 for v in q) and q[0][2] < 0
            for y in range(max(0, y0), min(h, y1)):
                for x in range(max(0, x0), min(w, x1)):
                    shade = 1.0 + ((x * 7 + y * 13 + x * y) % 5 - 2) * 0.03 - 0.12 * (y - y0) / max(1, y1 - y0)
                    image.rows[y][x] = (*(max(0, min(255, round(v * shade))) for v in colour), 255)
            if front and name == "head" and x1 - x0 >= 4 and y1 - y0 >= 3:
                for x in (x0 + 1, x1 - 2):
                    image.rows[min(h - 1, (y0 + y1) // 2)][min(w - 1, x)] = (20, 16, 16, 255)
        for child, c in p.get("children", {}).items():
            go(c, "head" if "head" in child else child)

    go(part, "")
    return image
