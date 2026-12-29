"""The animals, the menus, the sky, the font and the words of the game that make_game.py puts together.

The animals, the hearts and the like are the texture pack's (fitted to today's models); the menus are drawn here: plain grey panels, stone buttons, wells for the slots.
"""
import copy
import json
import re

import newer_blocks
import pictures
from block_shapes import COLOURS
from make_placeholder_game import WINDOWS, plain_words, written
from pictures import Image

BLACK, WHITE, PANEL, LIGHT, DARK, WELL, SHADOW = (0, 0, 0, 255), (255, 255, 255, 255), (198, 198, 198, 255), (255, 255, 255, 255), (85, 85, 85, 255), (139, 139, 139, 255), (55, 55, 55, 255)
NONE = (0, 0, 0, 0)

# ---- animals: textures/entity/<today's name> <- the pack's name ----
ANIMALS = """pig/pig_temperate=pig/pig cow/cow_temperate=cow/cow cow/mooshroom_red=cow/red_mooshroom cow/mooshroom_brown=cow/brown_mooshroom sheep/sheep sheep/sheep_wool=sheep/sheep_fur sheep/sheep_wool_undercoat=sheep/sheep_fur chicken/chicken_temperate=chicken
wolf/wolf wolf/wolf_tame wolf/wolf_angry wolf/wolf_collar zombie/zombie zombie/husk zombie/drowned zombie/drowned_outer_layer zombie_villager/zombie_villager piglin/piglin piglin/piglin_brute piglin/zombified_piglin skeleton/skeleton skeleton/stray skeleton/stray_overlay
skeleton/wither_skeleton enderman/enderman enderman/enderman_eyes villager/villager wandering_trader/wandering_trader=wandering_trader illager/pillager illager/vindicator illager/evoker illager/evoker_fangs illager/illusioner illager/ravager illager/vex illager/vex_charging witch/witch=witch
iron_golem/iron_golem creeper/creeper creeper/creeper_armor horse/horse_brown horse/horse_black horse/horse_chestnut horse/horse_creamy horse/horse_darkbrown horse/horse_gray horse/horse_white horse/horse_skeleton horse/horse_zombie horse/donkey horse/mule horse/horse_markings_white
horse/horse_markings_whitefield horse/horse_markings_whitedots horse/horse_markings_blackdots hoglin/hoglin hoglin/zoglin fox/fox fox/fox_snow=fox/snow_fox fox/fox_sleep fox/fox_snow_sleep=fox/snow_fox_sleep cat/ocelot cat/cat_tabby=cat/tabby cat/cat_black=cat/black cat/cat_all_black=cat/all_black
cat/cat_red=cat/red cat/cat_siamese=cat/siamese cat/cat_british_shorthair=cat/british_shorthair cat/cat_calico=cat/calico cat/cat_persian=cat/persian cat/cat_ragdoll=cat/ragdoll cat/cat_white=cat/white cat/cat_jellie=cat/jellie cat/cat_collar llama/llama_brown llama/llama_creamy llama/llama_gray
llama/llama_white bear/polarbear panda/panda panda/panda_brown=panda/brown_panda panda/panda_lazy=panda/lazy_panda panda/panda_weak=panda/weak_panda panda/panda_worried=panda/worried_panda panda/panda_aggressive=panda/aggressive_panda panda/panda_playful=panda/playful_panda
rabbit/rabbit_brown=rabbit/brown rabbit/rabbit_white=rabbit/white rabbit/rabbit_black=rabbit/black rabbit/rabbit_gold=rabbit/gold rabbit/rabbit_salt=rabbit/salt rabbit/rabbit_white_splotched=rabbit/white_splotched rabbit/rabbit_toast=rabbit/toast rabbit/rabbit_caerbannog=rabbit/caerbannog
spider/spider spider/cave_spider spider/spider_eyes=spider_eyes blaze/blaze=blaze ghast/ghast ghast/ghast_shooting fish/cod fish/salmon fish/pufferfish fish/tropical_a fish/tropical_b snow_golem/snow_golem=snow_golem silverfish/silverfish=silverfish endermite/endermite=endermite slime/slime
slime/magmacube squid/squid=squid dolphin/dolphin=dolphin wither/wither wither/wither_invulnerable wither/wither_armor shulker/shulker shulker/spark guardian/guardian=guardian guardian/guardian_elder=guardian_elder guardian/guardian_beam=guardian_beam turtle/turtle=turtle/big_sea_turtle
parrot/parrot_red_blue parrot/parrot_blue parrot/parrot_green parrot/parrot_grey parrot/parrot_yellow_blue bee/bee bee/bee_angry bee/bee_nectar bee/bee_angry_nectar bee/bee_stinger strider/strider strider/strider_cold phantom/phantom=phantom phantom/phantom_eyes=phantom_eyes
boat/oak boat/spruce boat/birch boat/jungle boat/acacia boat/dark_oak minecart/minecart=minecart armorstand/armorstand=armorstand/wood enderdragon/dragon enderdragon/dragon_eyes enderdragon/dragon_exploding enderdragon/dragon_fireball end_crystal/end_crystal end_crystal/end_crystal_beam
projectiles/arrow projectiles/arrow_spectral=projectiles/spectral_arrow projectiles/arrow_tipped=projectiles/tipped_arrow trident/trident=trident trident/trident_riptide=trident_riptide chest/normal chest/normal_left chest/normal_right chest/trapped chest/trapped_left chest/trapped_right chest/ender bell/bell_body
conduit/base conduit/cage conduit/closed_eye conduit/open_eye conduit/wind conduit/wind_vertical banner/banner_base experience/experience_orb=experience_orb end_portal/end_portal=end_portal beacon/beacon_beam=beacon_beam enchantment/enchanting_table_book=enchanting_table_book
shield/shield_base=shield_base shield/shield_base_nopattern=shield_base_nopattern equipment/wings/elytra=elytra equipment/pig_saddle/saddle=pig/pig_saddle equipment/strider_saddle/saddle=strider/strider_saddle fishing/fishing_hook=fishing_hook lead_knot/lead_knot=lead_knot
equipment/horse_body/iron=horse/armor/horse_armor_iron equipment/horse_body/gold=horse/armor/horse_armor_gold equipment/horse_body/diamond=horse/armor/horse_armor_diamond equipment/horse_body/leather=horse/armor/horse_armor_leather""".split()


# Animals the pack paints in colours of its own; here they get the ones everybody knows them by: (colour, how much of the light and dark is kept).
RECOLOURED = {
    "iron_golem/iron_golem": ((208, 200, 190), 0.4), "enderman/enderman": ((20, 18, 22), 0.6), "skeleton/wither_skeleton": ((62, 62, 62), 0.8), "ghast/ghast": ((238, 238, 238), 0.8), "ghast/ghast_shooting": ((238, 238, 238), 0.8),
    "creeper/creeper": ((106, 184, 92), 0.8), "hoglin/hoglin": ((178, 104, 82), 0.6), "hoglin/zoglin": ((214, 128, 120), 0.7), "slime/slime": ((116, 190, 98), 0.8), "endermite/endermite": ((74, 56, 92), 0.8), "enderman/enderman_eyes": ((224, 121, 250), 0.5)}
# The zombie wears what it has always worn: (left, top, width, height) of a 64x64 picture, colour
ZOMBIE = [((0, 0, 64, 16), (92, 132, 76)), ((16, 16, 24, 16), (0, 140, 142)), ((40, 16, 16, 9), (0, 140, 142)), ((40, 25, 16, 7), (92, 132, 76)), ((0, 16, 16, 13), (72, 62, 152)), ((0, 29, 16, 3), (84, 84, 84)),
          ((16, 48, 16, 13), (72, 62, 152)), ((16, 61, 16, 3), (84, 84, 84)), ((32, 48, 16, 9), (0, 140, 142)), ((32, 57, 16, 7), (92, 132, 76))]


def quads_of(part):
    yield from part.get("polygons", [])
    for child in part.get("children", {}).values():
        yield from quads_of(child)


def steve():
    """The player: brown hair, a teal shirt, blue trousers, grey shoes. Drawn here."""
    skin, hair, shirt, trousers, shoes = (178, 131, 105), (52, 35, 18), (0, 157, 157), (70, 58, 165), (92, 92, 92)
    image = Image(64, 64)

    def fill(x, y, w, h, c):
        for j in range(h):
            for i in range(w):
                n = ((x + i) * 7 + (y + j) * 13 + (x + i) * (y + j)) % 5 - 2
                image.rows[y + j][x + i] = (*(max(0, min(255, v + 3 * n)) for v in c), 255)

    fill(8, 0, 8, 8, hair)       # the head: top, chin, sides, face, back
    fill(16, 0, 8, 8, skin)
    fill(0, 8, 32, 8, skin)
    fill(0, 8, 8, 4, hair)
    fill(16, 8, 8, 4, hair)
    fill(24, 8, 8, 7, hair)
    fill(8, 8, 8, 2, hair)
    fill(8, 10, 1, 1, hair)
    fill(15, 10, 1, 1, hair)
    for x, c in ((9, (255, 255, 255)), (10, (74, 60, 160)), (13, (74, 60, 160)), (14, (255, 255, 255))):
        image.rows[12][x] = (*c, 255)
    fill(11, 13, 2, 1, (150, 104, 80))
    fill(10, 14, 4, 1, (108, 66, 50))
    fill(16, 16, 24, 16, shirt)  # the body
    fill(20, 16, 16, 4, shirt)
    fill(21, 20, 6, 1, skin)
    for x, y in ((40, 16), (32, 48)):  # the arms
        fill(x, y + 4, 16, 12, skin)
        fill(x + 4, y, 8, 4, shirt)
        fill(x, y + 4, 16, 4, shirt)
    for x, y in ((0, 16), (16, 48)):   # the legs
        fill(x, y + 4, 16, 12, trousers)
        fill(x + 4, y, 8, 4, trousers)
        fill(x, y + 13, 16, 3, shoes)
    for y in range(64):          # (nothing where the picture has nothing to say)
        for x in range(64):
            used = (8 <= x < 24 and y < 8) or (x < 32 and 8 <= y < 16) or (y >= 16 and y < 20 and (4 <= x < 12 or 20 <= x < 36 or 44 <= x < 52)) or (20 <= y < 32 and x < 56) or (48 <= y < 52 and (20 <= x < 28 or 36 <= x < 44)) or (y >= 52 and 16 <= x < 48)
            if not used:
                image.rows[y][x] = NONE
    return image


def animals(game):
    from make_game import toned
    for entry in ANIMALS:
        new, _, old = entry.partition("=")
        image = game.picture(f"entity/{old or new}")
        if image is None:
            print("no animal picture:", old or new)
            continue
        if new.startswith("chicken/"):  # (the pack's hens are brown: the white ones everybody knows keep their beak and comb)
            image = image.map(lambda r, g, b, a: (r, g, b, a) if r - g > 95 or (r > 180 and b < 90) else (*[min(255, 118 + (r + g + b) // 3)] * 3, a))
        if new in RECOLOURED:
            image = toned(image, *RECOLOURED[new])
        if new == "zombie/zombie" and image.height >= 64:
            for (x, y, w, h), colour in ZOMBIE:
                part = image.cut(x, y, w, h)
                if any(p[3] > 127 for row in part.rows for p in row):
                    part = toned(part, colour, 0.55)
                    for j in range(h):
                        image.rows[y + j][x:x + w] = part.rows[j]
        game.save(f"entity/{new}", image)
    for c in COLOURS:
        game.save(f"entity/shulker/shulker_{c}", game.picture(f"entity/shulker/shulker_{c}"))
    for path in sorted((game.pack / "textures/entity/banner").glob("*.png")):
        if path.stem not in ("banner_base", "mojang"):
            game.save(f"entity/banner/{path.stem}", game.picture(f"entity/banner/{path.stem}"))
    for name in ("steve", "alex", "ari", "efe", "kai", "makena", "noor", "sunny", "zuri"):
        game.save(f"entity/player/wide/{name}", steve())
        game.save(f"entity/player/slim/{name}", steve())
    for stuff in "chainmail diamond gold iron leather netherite turtle".split():
        for layer, where in (("1", "humanoid"), ("2", "humanoid_leggings")):
            image = game.picture(f"models/armor/{stuff}_layer_{layer}")
            if image:
                game.save(f"entity/equipment/{where}/{ {'turtle': 'turtle_scute'}.get(stuff, stuff) }", image)
        for layer, where in (("1", "humanoid"), ("2", "humanoid_leggings")):
            image = game.picture(f"models/armor/{stuff}_layer_{layer}_overlay")
            if image:
                game.save(f"entity/equipment/{where}/{stuff}_overlay", image)

    # Today's models of a few animals want taller pictures than the old ones: what is new on them (a muzzle) is painted in the colour next to it.
    models = copy.deepcopy(game.models)
    for new, model in (("cow/cow_temperate", "cow"), ("cow/mooshroom_red", "mooshroom"), ("cow/mooshroom_brown", "mooshroom"), ("pig/pig_temperate", "pig")):
        image = pictures.read(game.assets / f"textures/entity/{new}.png")
        whole = Image(64, 64).paste(image, 0, 0)
        for q in quads_of(models[f"minecraft:{model}#main"]):
            x0, x1, y0, y1 = (round(f(v[k] for v in q) * 64) for k, f in ((3, min), (3, max), (4, min), (4, max)))
            empty = all(whole.at(x, y)[3] == 0 for y in range(y0, y1) for x in range(x0, x1))
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if empty:
                        whole.rows[y][x] = (222, 190, 178, 255) if model != "pig" else (240, 165, 162, 255)
        game.save(f"entity/{new}", whole)
    # The bat and the rabbit have been made anew since: their pictures are painted on the new models, in the colours of the old ones.
    for model, names in (("bat", ("bat/bat",)), ("rabbit", [e.partition("=")[0] for e in ANIMALS if e.startswith("rabbit/")])):
        for new in names:
            old = game.picture("entity/bat") if model == "bat" else game.picture("entity/" + dict(e.split("=") for e in ANIMALS if e.startswith("rabbit/"))[new])
            seen = [p for row in old.rows for p in row if p[3] > 127]
            fur = [sum(p[k] for p in seen) // len(seen) for k in range(3)]
            size = 32 if model == "bat" else 64
            image = Image(size, size)

            def paint(part, name):
                for q in part.get("polygons", []):
                    x0, x1, y0, y1 = (round(f(v[k] for v in q) * size) for k, f in ((3, min), (3, max), (4, min), (4, max)))
                    front = all(abs(v[2] - q[0][2]) < 0.01 for v in q) and q[0][2] < 0
                    for y in range(y0, y1):
                        for x in range(x0, x1):
                            shade = 1.0 + ((x * 7 + y * 13 + x * y) % 5 - 2) * 0.03 - 0.12 * (y - y0) / max(1, y1 - y0) - (0.25 if "wing" in name else 0)
                            image.rows[y][x] = (*(max(0, min(255, round(v * shade))) for v in fur), 255)
                    if front and name == "head" and x1 - x0 >= 4 and y1 - y0 >= 3:
                        for x in (x0, x1 - 1):
                            image.rows[(y0 + y1) // 2][x] = (20, 16, 16, 255)
                for child, p in part.get("children", {}).items():
                    paint(p, child if name in ("", "body", "root") or child != "head" else name)
            paint(models[f"minecraft:{model}#main"], "")
            game.save(f"entity/{new}", image)
    for new, (model, colour) in newer_blocks.LATER.items():
        image = newer_blocks.paint(models, model, colour, quads_of)
        if image:
            game.save(f"entity/{new}", image)
    game.save("entity/squid/glow_squid", toned(game.picture("entity/squid"), (40, 170, 160)))
    game.save("entity/skeleton/bogged", toned(game.picture("entity/skeleton/skeleton"), (140, 156, 114)))
    for wood, (planks, _, _) in newer_blocks.NEW_WOODS.items():
        game.save(f"entity/boat/{wood}", toned(game.picture("entity/boat/oak"), planks))
    for wood in ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", *newer_blocks.NEW_WOODS):
        boat = pictures.read(game.assets / f"textures/entity/boat/{wood}.png")
        game.save(f"entity/chest_boat/{wood}", Image(128, 128).paste(boat, 0, 0).paste(boat.cut(0, 0, 128, 64), 0, 59))
    for age, colour in newer_blocks.AGES.items():  # (the game draws chests itself, from pictures of their own)
        for half in ("", "_left", "_right"):
            game.save(f"entity/chest/copper{'_' + age[:-1] if age else ''}{half}", toned(pictures.read(game.assets / f"textures/entity/chest/normal{half}.png"), colour, 0.8))
    # The little ones: the grown animal with a head too large for it (the game draws them at half the size).
    for key in list(models):
        grown = key.replace("_baby#", "#")
        if "_baby#" in key and grown in models:
            small = copy.deepcopy(models[grown])
            head = small.get("children", {}).get("head")
            if head and len(head.get("pose", [])) == 9:
                head["pose"][6:9] = [v * 1.4 for v in head["pose"][6:9]]
            models[key] = small
    game.text(game.out / "entity-models.json", json.dumps(models, separators=(",", ":")))


# ---- menus ----
def panel(w, h, width=256, height=256):
    """A grey sheet that stands out: light on its upper left, dark on its lower right, black round it with the corners off."""
    im = Image(width, height)
    for y in range(h):
        for x in range(w):
            left, top, right, bottom = x, y, w - 1 - x, h - 1 - y
            near, far = min(left, top), min(right, bottom)
            corner = min(left, right) + min(top, bottom)
            if corner < 2 or (corner == 2 and min(left, right, top, bottom) == 0):
                c = NONE if corner < 2 else BLACK
            elif min(near, far) == 0 or corner == 2:
                c = BLACK
            elif near < 3 and far >= 3 - (near < 2):
                c = LIGHT
            elif far < 3 and near >= 3 - (far < 2):
                c = DARK
            else:
                c = PANEL
            im.rows[y][x] = c
    return im


def well(im, x, y, w=18, h=18):
    for j in range(h):
        for i in range(w):
            c = SHADOW if (i == 0 and j < h - 1) or (j == 0 and i < w - 1) else LIGHT if (i == w - 1 and j) or (j == h - 1 and i) else WELL
            im.rows[y + j][x + i] = c


def arrow(im, x, y, c=WELL):  # 22 x 15, to the right
    for j in range(15):
        reach = 8 - abs(j - 7)
        for i in range(22):
            if (5 <= j <= 9 and i < 14) or (14 <= i < 14 + reach):
                im.rows[y + j][x + i] = c


def button(w=200, h=20, state=""):
    im = Image(w, h)
    for y in range(h):
        for x in range(w):
            n = ((x * 5 + y * 11 + x * y * 3) % 7 - 3) * 2
            edge = x in (0, w - 1) or y in (0, h - 1)
            if state == "off":
                c = (0, 0, 0) if edge else (43 + n // 2,) * 3
            else:
                base = (126, 136, 191) if state == "lit" else (111, 111, 111)
                up = 58 if y == 1 or x == 1 else 0
                down = 34 if y >= h - 3 else 0
                c = ((255, 255, 255) if state == "lit" else (0, 0, 0)) if edge else tuple(max(0, min(255, v + n + up - down)) for v in base)
            im.rows[y][x] = (*c, 255)
    return im


def framed(w, h, inside, edge):
    return Image(w, h, rows=[[edge if x in (0, w - 1) or y in (0, h - 1) else inside for x in range(w)] for y in range(h)])


def icon(rows, colours):
    return Image(len(rows[0]), len(rows), rows=[[colours.get(c, NONE) for c in row] for row in rows])


def menus(game):
    sprites = {}
    icons, atlas = game.picture("gui/icons"), game.picture("gui/widgets")
    put = lambda name, image, border=None: sprites.__setitem__(name, (image, border))
    # buttons and fields
    for name, state in (("button", ""), ("button_highlighted", "lit"), ("button_disabled", "off")):
        put(f"widget/{name}", button(state=state), 3)
    for name, state in (("slider", "off"), ("slider_highlighted", "off")):
        put(f"widget/{name}", button(state=state), 3)
    put("widget/slider_handle", button(8, 20), 3)
    put("widget/slider_handle_highlighted", button(8, 20, "lit"), 3)
    lock = icon(["....####....", "...#....#...", "...#....#...", "..########..", "..########..", "..###..###..", "..###..###..", "..########..", "..########.."], {"#": (150, 150, 150, 255)})
    put("widget/locked_button_disabled", button(20, 20, "off").paste(lock, 4, 5), None)
    put("widget/text_field", framed(200, 20, BLACK, (160, 160, 160, 255)), 1)
    put("widget/text_field_highlighted", framed(200, 20, BLACK, WHITE), 1)
    tick = icon([".........#", "........##", ".#.....##.", ".##...##..", "..##.##...", "...###....", "....#....."], {"#": WHITE})
    for name in ("checkbox", "checkbox_selected"):
        for lit in ("", "_highlighted"):
            box = framed(17, 17, (20, 20, 20, 255), WHITE if lit else (160, 160, 160, 255))
            put(f"widget/{name}{lit}", box.paste(tick, 3, 5) if "selected" in name else box)
    bar = framed(6, 32, (192, 192, 192, 255), (128, 128, 128, 255))
    for y in range(31):
        bar.rows[y][0] = bar.rows[y][1] = (192, 192, 192, 255)
    put("widget/scroller", bar, 1)
    put("widget/scroller_background", Image(6, 32, (0, 0, 0, 255)), 1)
    for name in ("tab", "tab_highlighted", "tab_selected", "tab_selected_highlighted"):
        im = Image(130, 24, (0, 0, 0, 110) if "selected" in name else (0, 0, 0, 190))
        edge = WHITE if "highlighted" in name else (150, 150, 150, 255) if "selected" in name else (70, 70, 70, 255)
        for x in range(130):
            im.rows[0][x] = edge
        for y in range(24):
            im.rows[y][0] = im.rows[y][129] = edge
        put(f"widget/{name}", im, dict(left=2, top=2, right=2, bottom=0))
    triangle = lambda w, h, right, c: Image(w, h, rows=[[c if (x if right else w - 1 - x) <= (w - 1) - abs(2 * y - h + 1) * (w - 1) // h else NONE for x in range(w)] for y in range(h)])
    for lit, c in (("", (220, 220, 220, 255)), ("_highlighted", (255, 255, 160, 255))):
        put(f"widget/page_forward{lit}", Image(23, 13).paste(triangle(9, 13, True, c), 7, 0))
        put(f"widget/page_backward{lit}", Image(23, 13).paste(triangle(9, 13, False, c), 7, 0))
        put(f"recipe_book/page_forward{lit}", Image(12, 17).paste(triangle(8, 13, True, c), 2, 2))
        put(f"recipe_book/page_backward{lit}", Image(12, 17).paste(triangle(8, 13, False, c), 2, 2))
        put(f"transferable_list/select{lit}", Image(32, 32).paste(triangle(12, 18, True, c), 12, 7))
        put(f"transferable_list/unselect{lit}", Image(32, 32).paste(triangle(12, 18, False, c), 2, 7))
        put(f"server_list/join{lit}", Image(32, 32).paste(triangle(14, 20, True, c), 10, 6))
        put(f"world_list/join{lit}", Image(32, 32).paste(triangle(14, 20, True, c), 10, 6))
        up = triangle(12, 12, True, c).remade(12, 12, lambda x, y: (11 - y, x))
        for kind in ("transferable_list", "server_list"):
            put(f"{kind}/move_up{lit}", Image(32, 32).paste(up, 18, 3))
            put(f"{kind}/move_down{lit}", Image(32, 32).paste(up.remade(12, 12, lambda x, y: (x, 11 - y)), 18, 17))
    # what is on the screen while playing
    hotbar = Image(182, 22)
    for y in range(22):
        for x in range(182):
            k, edge = (x - 1) % 20, x in (0, 181) or y in (0, 21)
            line = k in (0, 19) or y in (1, 20)
            hotbar.rows[y][x] = (0, 0, 0, 255) if edge else (139, 139, 139, 190) if line else (0, 0, 0, 110)
    put("hud/hotbar", hotbar)
    chosen = Image(24, 23)
    for y in range(23):
        for x in range(24):
            d = min(x, y, 23 - x, 23 - y)
            chosen.rows[y][x] = BLACK if d in (0, 3) else (222, 222, 222, 255) if d == 1 else (170, 170, 170, 255) if d == 2 else NONE
    put("hud/hotbar_selection", chosen)
    side = Image(29, 24).paste(hotbar.cut(0, 0, 21, 22), 0, 1)
    for y in range(24):
        side.rows[y][21] = BLACK if 1 <= y <= 22 else NONE
    put("hud/hotbar_offhand_left", side)
    cross = icon(["......."[:7]] * 15, {})
    cross = Image(15, 15, rows=[[WHITE if (x == 7 and 3 <= y <= 11) or (y == 7 and 3 <= x <= 11) else NONE for x in range(15)] for y in range(15)])
    put("hud/crosshair", cross)
    for name, rows in (("background", 0), ("progress", 1)):
        put(f"hud/crosshair_attack_indicator_{name}", Image(16, 4, rows=[[(WHITE if rows else (120, 120, 120, 255)) if y in (1, 2) else NONE for x in range(16)] for y in range(4)]))
        put(f"hud/hotbar_attack_indicator_{name}", Image(18, 18, (0, 0, 0, 0) if not rows else (255, 255, 255, 150)))
        full = lambda c, d: Image(182, 5, rows=[[BLACK if y in (0, 4) or x in (0, 181) else (d if (x - 1) % 10 == 9 else c) for x in range(182)] for y in range(5)])
        put(f"hud/experience_bar_{name}", full((128, 255, 32, 255), (90, 200, 20, 255)) if rows else full((44, 60, 34, 255), (28, 40, 22, 255)))
        put(f"hud/jump_bar_{name}", full((70, 130, 230, 255), (50, 100, 200, 255)) if rows else full((40, 48, 66, 255), (28, 34, 50, 255)))
        for c, rgb in dict(pink=(236, 0, 184), blue=(0, 183, 236), red=(236, 53, 0), green=(29, 236, 0), yellow=(233, 236, 0), purple=(123, 0, 236), white=(236, 236, 236)).items():
            dim = tuple(v // 4 for v in rgb)
            put(f"boss_bar/{c}_{name}", Image(182, 5, rows=[[(*(rgb if rows else dim), 255) if y in (1, 2, 3) else (*(v // 2 for v in (rgb if rows else dim)), 255) for x in range(182)] for y in range(5)]))
        for n in (6, 10, 12, 20):
            put(f"boss_bar/notched_{n}_{name}", Image(182, 5, rows=[[(0, 0, 0, 200) if x and x % (182 // n) == 0 else NONE for x in range(182)] for y in range(5)]))
    bit = lambda x, y: icons.cut(x, y, 9, 9)
    kinds = {"": 52, "poisoned_": 88, "withered_": 124, "absorbing_": 160, "frozen_": 52}
    for hard, row in (("", 0), ("hardcore_", 45)):
        for kind, x in kinds.items():
            for blink, dx in (("", 0), ("_blinking", 18)):
                dx = 0 if kind in ("absorbing_",) else dx
                for fill, d in (("full", 0), ("half", 9)):
                    put(f"hud/heart/{kind}{hard}{fill}{blink}", bit(x + dx + d, row))
        put(f"hud/heart/container{'_hardcore' if hard else ''}", bit(16, row))
        put(f"hud/heart/container{'_hardcore' if hard else ''}_blinking", bit(25, row))
    for hunger, x, empty in (("", 52, 16), ("_hunger", 88, 133)):
        put(f"hud/food_empty{hunger}", bit(empty, 27))
        put(f"hud/food_full{hunger}", bit(x, 27))
        put(f"hud/food_half{hunger}", bit(x + 9, 27))
    for name, x, y in (("armor_empty", 16, 9), ("armor_half", 25, 9), ("armor_full", 34, 9), ("air", 16, 18), ("air_bursting", 25, 18)):
        put(f"hud/{name}", bit(x, y))
    plate = panel(24, 24, 24, 24)
    dark = plate.map(lambda r, g, b, a: (r // 4, g // 4, b // 4, a * 3 // 4))
    put("hud/effect_background", dark)
    put("hud/effect_background_ambient", dark)
    # tooltips: a dark sheet with a violet line in it
    sheet, line = Image(100, 100), Image(100, 100)
    for y in range(8, 92):
        for x in range(8, 92):
            corner = x in (8, 91) and y in (8, 91)
            if not corner:
                sheet.rows[y][x] = (16, 0, 16, 240)
            if 9 <= x <= 90 and 9 <= y <= 90 and (x in (9, 90) or y in (9, 90)):
                t = (y - 9) / 81
                line.rows[y][x] = (80 - round(40 * t), 0, 255 - round(128 * t), 80)
    put("tooltip/background", sheet, 10)
    put("tooltip/frame", line, 10)
    # in the windows
    put("container/slot", framed(18, 18, WELL, SHADOW))
    well(sprites["container/slot"][0], 0, 0)
    put("container/slot_highlight_back", Image(24, 24))
    put("container/slot_highlight_front", Image(24, 24, rows=[[(255, 255, 255, 128) if 4 <= x < 20 and 4 <= y < 20 else NONE for x in range(24)] for y in range(24)]))
    for name in ("helmet", "chestplate", "leggings", "boots", "shield"):
        put(f"container/slot/{name}", game.picture(f"item/empty_armor_slot_{name}").map(lambda r, g, b, a: (55, 55, 55, a * 2 // 3)))
    for row in ("top", "bottom"):
        for state in ("selected", "unselected"):
            whole = panel(26, 32, 26, 32)
            if row == "top":
                tab = Image(26, 32, rows=[whole.rows[y] if y < 26 else whole.rows[20] for y in range(32)])
            else:
                tab = Image(26, 32, rows=[whole.rows[y] if y > 5 else whole.rows[12] for y in range(32)])
            if state == "unselected":
                tab = tab.map(lambda r, g, b, a: (r * 7 // 10, g * 7 // 10, b * 7 // 10, a))
                for y in range(28, 32) if row == "top" else range(4):
                    tab.rows[y] = [NONE] * 26
            for k in range(1, 8):
                put(f"container/creative_inventory/tab_{row}_{state}_{k}", tab)
    for kind, w in (("creative_inventory", 12), ("loom", 12), ("stonecutter", 12), ("villager", 6)):
        h = 27 if kind == "villager" else 15
        grip = Image(w, h)
        for y in range(h):
            for x in range(w):
                grip.rows[y][x] = LIGHT if (x == 0 and y < h - 1) or (y == 0 and x < w - 1) else DARK if x == w - 1 or y == h - 1 else PANEL if (y % 2 or not 3 <= y < h - 3 or not 2 <= x < w - 2) else WELL
        put(f"container/{kind}/scroller", grip)
        put(f"container/{kind}/scroller_disabled", grip.map(lambda r, g, b, a: (r * 3 // 4, g * 3 // 4, b * 3 // 4, a)))
    flame = game.picture("gui/container/furnace").cut(176, 0, 14, 14)
    flame = flame.map(lambda r, g, b, a: (r, g, b, a if r > 120 else 0))
    white = Image(24, 16)
    arrow(white, 0, 0, WHITE)
    for kind in ("furnace", "blast_furnace", "smoker"):
        put(f"container/{kind}/lit_progress", flame)
        put(f"container/{kind}/burn_progress", white)
    no = icon(["##....##", "###..###", ".######.", "..####..", "..####..", ".######.", "###..###", "##....##"], {"#": (205, 40, 40, 255)})
    for kind, w, h in (("anvil", 28, 21), ("grindstone", 28, 21), ("smithing", 28, 21), ("cartography_table", 28, 21), ("loom", 26, 26)):
        put(f"container/{kind}/error", Image(w, h).paste(no, w // 2 - 4, h // 2 - 4))
    put("container/anvil/text_field", framed(110, 16, BLACK, (160, 160, 160, 255)))
    put("container/anvil/text_field_disabled", framed(110, 16, (60, 60, 60, 255), (90, 90, 90, 255)))
    for state, look in (("", ""), ("_highlighted", "lit"), ("_disabled", "off"), ("_selected", "lit")):
        put(f"container/beacon/button{state}", button(22, 22, look))
        if state != "_selected":
            put(f"container/enchanting_table/enchantment_slot{state}", button(108, 19, look))
    for state, look in (("", ""), ("_highlighted", "lit"), ("_selected", "off")):
        put(f"container/loom/pattern{state}", button(14, 14, look))
        put(f"container/stonecutter/recipe{state}", button(16, 18, look))
    put("container/beacon/confirm", Image(18, 18).paste(tick.map(lambda r, g, b, a: (60, 200, 60, a)), 4, 6))
    put("container/beacon/cancel", Image(18, 18).paste(no, 5, 5))
    for k in (1, 2, 3):
        dots = Image(16, 16)
        for n in range(k):
            dots.paste(framed(5, 5, (128, 255, 32, 255), (40, 110, 10, 255)), 1 + 5 * n, 6)
        put(f"container/enchanting_table/level_{k}", dots)
        put(f"container/enchanting_table/level_{k}_disabled", dots.map(lambda r, g, b, a: (r // 3, g // 3, b // 3, a)))
    put("container/brewing_stand/brew_progress", Image(9, 28, rows=[[WHITE if abs(x - 4) <= (27 - y if y > 22 else 1) else NONE for x in range(9)] for y in range(28)]))
    put("container/brewing_stand/bubbles", Image(12, 29, rows=[[(220, 235, 255, 255) if (x * 5 + y * 3) % 11 == 0 else NONE for x in range(12)] for y in range(29)]))
    put("container/brewing_stand/fuel_length", Image(18, 4, (240, 170, 40, 255)))
    put("container/villager/trade_arrow", Image(10, 9).paste(triangle(6, 9, True, WELL), 3, 0))
    put("container/villager/trade_arrow_out_of_stock", Image(10, 9).paste(no, 1, 0))
    put("container/villager/out_of_stock", Image(28, 21).paste(no, 10, 6))
    put("container/villager/experience_bar_background", Image(102, 5, (60, 60, 60, 255)))
    put("container/villager/experience_bar_current", Image(102, 5, (128, 255, 32, 255)))
    slots = Image(90, 54)
    for r in range(3):
        for c in range(5):
            well(slots, 18 * c, 18 * r)
    put("container/horse/chest_slots", slots)
    # the recipe book, lists, messages
    book = game.picture("item/knowledge_book").map(lambda r, g, b, a: (g // 2, g, g // 3, a)) if game.picture("item/knowledge_book") else Image(16, 16)
    for lit, look in (("", ""), ("_highlighted", "lit")):
        put(f"recipe_book/button{lit}", button(20, 18, look).paste(book, 2, 1))
        for state in ("enabled", "disabled"):
            put(f"recipe_book/filter_{state}{lit}", button(26, 16, look if state == "enabled" else "off" if not lit else "lit"))
        for off in ("", "_disabled"):
            put(f"recipe_book/crafting_overlay{off}{lit}", button(24, 24, "off" if off and not lit else look))
    for name, shade in (("slot_craftable", 255), ("slot_uncraftable", 150), ("slot_many_craftable", 255), ("slot_many_uncraftable", 150)):
        im = Image(24, 24)
        well(im, 0, 0, 24, 24)
        put(f"recipe_book/{name}", im.map(lambda r, g, b, a: (r, g * shade // 255, b * shade // 255, a)))
    put("recipe_book/overlay_recipe", panel(32, 32, 32, 32), 4)
    put("recipe_book/tab", panel(35, 27, 35, 27).map(lambda r, g, b, a: (r * 7 // 10, g * 7 // 10, b * 7 // 10, a)))
    put("recipe_book/tab_selected", panel(35, 27, 35, 27))
    message = panel(160, 32, 160, 32).map(lambda r, g, b, a: (r // 5, g // 5, b // 5, a))
    put("toast/now_playing", message, 4)
    for frame, c in (("task", (200, 160, 60)), ("goal", (90, 160, 220)), ("challenge", (170, 90, 200))):
        for state in ("obtained", "unobtained"):
            put(f"advancements/{frame}_frame_{state}", framed(26, 26, (*(c if state == "obtained" else (110, 110, 110)), 255), BLACK))
    for place in ("left", "middle", "right"):
        for chosen_ in ("", "_selected"):
            tab = panel(28, 32, 28, 32)
            put(f"advancements/tab_above_{place}{chosen_}", tab if chosen_ else tab.map(lambda r, g, b, a: (r * 7 // 10, g * 7 // 10, b * 7 // 10, a)))
    put("gamemode_switcher/slot", framed(26, 26, (30, 30, 30, 200), (90, 90, 90, 255)))
    put("gamemode_switcher/selection", framed(26, 26, NONE, WHITE))
    for k in range(1, 6):
        bars = Image(10, 8, rows=[[((60, 220, 60, 255) if x // 2 < k else (80, 80, 80, 255)) if x % 2 == 0 and y >= 7 - x // 2 - 2 else NONE for x in range(10)] for y in range(8)])
        for where in (f"icon/ping_{k}", f"server_list/ping_{k}", f"server_list/pinging_{k}"):
            put(where, bars)
    for where in ("icon/ping_unknown", "server_list/unreachable", "server_list/incompatible"):
        put(where, Image(10, 8).paste(no, 1, 0))
    globe = icon(["....#####....", "..##abbab##..", ".#babbabbab#.", ".#abbaabbba#.", "#bbabbbabbab#", "#abbbabbabbb#", "#babbabbbabb#", "#bbbabbabbab#", "#abbabbbabba#", ".#babbbabba#.", ".#bbabbabbb#.", "..##babba##..", "....#####...."], {"#": (30, 40, 70, 255), "a": (90, 190, 90, 255), "b": (80, 140, 230, 255)})
    person = icon(["....###....", "....###....", "....###....", ".#########.", "....###....", "....###....", "....###....", "...##.##...", "...#...#...", "..##...##.."], {"#": WHITE})
    friends = icon(["..###...###..", "..###...###..", "..###...###..", ".#####.#####.", ".#####.#####.", ".#####.#####."], {"#": WHITE})
    magnifier = icon(["..####....", ".#....#...", "#......#..", "#......#..", "#......#..", ".#....#...", "..#####...", "......##..", ".......##.", "........##"], {"#": (190, 190, 190, 255)})
    for name, im in (("icon/language", globe), ("icon/accessibility", person), ("friends/friends", friends), ("icon/search", magnifier), ("icon/checkmark", tick), ("icon/info", icon([".##.", ".##.", "....", ".##.", ".##.", ".##.", ".##."], {"#": WHITE})), ("icon/link", magnifier),
                     ("icon/music_notes", icon(["...####", "...#..#", "...#..#", "...#..#", ".###.##", ".##..##"], {"#": WHITE}))):
        whole = Image(16, 16) if name == "icon/music_notes" else Image(15, 15)
        put(name, whole.paste(im, (whole.width - im.width) // 2, (whole.height - im.height) // 2))
    for name, (image, border) in sprites.items():
        game.save(f"gui/sprites/{name}", image)
        if border:
            game.text(game.assets / f"textures/gui/sprites/{name}.png.mcmeta", json.dumps({"gui": {"scaling": {"type": "nine_slice", "width": image.width, "height": image.height, "border": border}}}))
    asked = set(re.findall(r'"((?:widget|hud|icon|container|tooltip|toast|recipe_book|world_list|server_list|transferable_list|gamemode_switcher|friends|boss_bar|advancements)/[a-z0-9_/]*[a-z0-9])"', game.source))
    for name in sorted(asked - set(sprites)):
        if not name.endswith(".png") and not game.there(f"gui/sprites/{name}"):
            game.save(f"gui/sprites/{name}", Image(16, 16))  # (something small that is not drawn: nothing is better than a wrong thing)

    # the windows
    large = {"crafting_table": (120, 31, 26), "furnace": (112, 31, 26), "blast_furnace": (112, 31, 26), "smoker": (112, 31, 26), "stonecutter": (139, 29, 26), "crafter": (130, 31, 26)}
    arrows = {"inventory": None, "crafting_table": (90, 35), "furnace": (80, 35), "blast_furnace": (80, 35), "smoker": (80, 35), "anvil": (102, 48), "smithing": (68, 49), "grindstone": (95, 34), "cartography_table": (35, 31), "crafter": (92, 35)}
    for name, (width, height, places) in WINDOWS.items():
        im = panel(width, height, 512 if name == "villager" else 256)
        for x, y in places:
            big = large.get(name)
            if big and big[0] + 5 == x and big[1] + 4 in (y, y + 1, y - 1):
                well(im, *big[:2], 26, 26)
            else:
                well(im, x - 1, y - 1)
        if arrows.get(name):
            arrow(im, *arrows[name])
        if name in ("furnace", "blast_furnace", "smoker"):
            im.paste(Image(14, 14, rows=[[WELL if flame.at(x, y)[3] else NONE for x in range(14)] for y in range(14)]), 56, 36)
        if name == "inventory":
            arrow_ = Image(22, 15)
            arrow(arrow_, 0, 0)
            im.paste(arrow_.cut(4, 0, 18, 15), 135, 29)
            for y in range(7, 79):
                for x in range(25, 76):
                    im.rows[y][x] = BLACK if 26 <= x < 75 and 8 <= y < 78 else WELL
        if name == "creative_inventory/tab_inventory":
            for y in range(5, 51):
                for x in range(72, 106):
                    im.rows[y][x] = BLACK
        if name == "creative_inventory/tab_item_search":
            im.paste(framed(90, 12, BLACK, (160, 160, 160, 255)), 80, 4)
        if name.startswith("creative_inventory/tab_item"):
            well(im, 174, 17, 14, 114)
        if name == "horse":
            for y in range(17, 71):
                for x in range(25, 79):
                    im.rows[y][x] = BLACK
        game.save(f"gui/container/{name}", im)
    game.save("gui/recipe_book", panel(147, 166))
    page = Image(256, 256)
    for y in range(180):
        for x in range(20, 166):
            page.rows[y][x] = (110, 70, 40, 255) if x < 23 or x > 162 or y < 3 or y > 176 else (250, 242, 220, 255)
    game.save("gui/book", page)
    game.save("gui/container/gamemode_switcher", panel(125, 75, 128, 128).map(lambda r, g, b, a: (r // 5, g // 5, b // 5, a * 9 // 10)))
    window = panel(252, 140)
    for y in range(18, 131):
        for x in range(9, 243):
            window.rows[y][x] = NONE
    game.save("gui/advancements/window", window)
    stone = pictures.read(game.assets / "textures/block/stone.png")
    game.save("gui/advancements/backgrounds/stone", stone)
    # the title
    for name, words, wide, tall, w, h in (("minecraft", "RelativityCraft", 2, 4, 256, 64), ("minceraft", "RelativityCraft", 2, 4, 256, 64), ("edition", "light is slow here", 1, 1, 128, 16)):
        lit, left, top = written(words), (w - 6 * wide * len(words)) // 2, 8 if h > 16 else 3
        im = Image(w, h)
        for y in range(h):
            for x in range(w):
                u, v = (x - left) // wide, (y - top) // tall
                if lit(u, v):
                    n = ((x * 7 + y * 13 + x * y) % 5 - 2) * 5
                    c = 205 + n - (45 if h > 16 and not lit(u, v + 1) and (y - top) % tall >= tall - 2 else 0)
                    im.rows[y][x] = (c, c, c, 255) if h > 16 else (255, 220, 60, 255)
                elif h > 16 and any(lit((x + i - left) // wide, (y + j - top) // tall) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    im.rows[y][x] = (25, 25, 25, 255)
        game.save(f"gui/title/{name}", im)
    for k in range(6):
        own = pictures.ROOT_PANORAMA / f"panorama_{k}.png" if hasattr(pictures, "ROOT_PANORAMA") else None
        game.save(f"gui/title/background/panorama_{k}", pictures.read(own) if own and own.exists() else Image(16, 16, rows=[[(110, 150 + 3 * y, 225, 255)] * 16 for y in range(16)]))
    game.save("gui/title/background/panorama_overlay", Image(1, 1))


# ---- sky, small things, letters and words ----
# ---- words that cannot be guessed from their keys: those with a number or a name in them, and whole sentences ----
WORDS = {
    "book.byAuthor": "by %1$s", "book.editTitle": "Enter Book Title:", "book.finalizeWarning": "Once it is signed, the book can no longer be changed.", "book.generation.0": "Original", "book.generation.1": "Copy of original", "book.generation.2": "Copy of a copy",
    "book.generation.3": "Worn out", "book.pageIndicator": "Page %1$s of %2$s", "book.signButton": "Sign", "book.edit.title": "Edit Book", "book.view.title": "Book", "chat.coordinates.tooltip": "Click to teleport", "chat.copy.click": "Click to copy", "chat.type.announcement": "[%s] %s",
    "chat.type.emote": "* %s %s", "chat.type.team.sent": "-> %s <%s> %s", "chat.type.advancement.task": "%s has made the advancement %s", "container.chestDouble": "Large Chest", "container.enderchest": "Ender Chest", "container.brewing": "Brewing Stand", "container.repair": "Repair & Name",
    "container.repair.cost": "Enchantment Cost: %1$s", "container.repair.expensive": "Too Expensive!", "container.upgrade": "Upgrade Gear", "container.enchant.clue": "%s . . . ?", "container.enchant.lapis.many": "%s Lapis Lazuli", "container.enchant.lapis.one": "1 Lapis Lazuli",
    "container.enchant.level.many": "%s Enchantment Levels", "container.enchant.level.one": "1 Enchantment Level", "container.enchant.level.requirement": "Level Requirement: %s", "container.grindstone_title": "Repair & Disenchant", "controls.title": "Controls", "controls.keybinds": "Key Binds...",
    "controls.keybinds.title": "Key Binds", "controls.keybinds.duplicateKeybinds": "This key is also used for:\n%s", "controls.resetAll": "Reset Keys", "dataPack.title": "Select Data Packs", "disconnect.lost": "Connection Lost", "editGamerule.inGame.button": "Game Rules...", "editGamerule.title": "Edit Game Rules",
    "gui.recipebook.search_hint": "Search...", "gui.recipebook.toggleRecipes.all": "Showing All", "gui.recipebook.toggleRecipes.craftable": "Showing Craftable", "gui.recipebook.moreRecipes": "Right-click for more", "gui.toMenu": "Back to Server List", "gui.entity_tooltip.type": "Type: %s",
    "lectern.take_book": "Take Book", "merchant.trades": "Trades", "options.ao": "Smooth Lighting", "options.autoJump": "Auto-Jump", "options.autoSuggestCommands": "Command Suggestions", "options.blocks": "%s blocks", "options.chunks": "%s chunks", "options.framerate": "%s fps",
    "options.framerateLimit": "Max Framerate", "options.framerateLimit.max": "Unlimited", "options.multiplier": "%sx", "options.chat.color": "Colors", "options.chat.links": "Web Links", "options.chat.links.prompt": "Prompt on Links", "options.chat.scale": "Chat Text Size", "options.chat.title": "Chat Settings",
    "options.chat.opacity": "Chat Text Opacity", "options.chat.width": "Width", "options.chat.height.focused": "Focused Height", "options.chat.height.unfocused": "Unfocused Height", "options.chat.line_spacing": "Line Spacing", "options.chat.delay": "Chat Delay: %s seconds", "options.chat.visibility": "Chat",
    "options.chat.visibility.full": "Shown", "options.chat.visibility.system": "Commands Only", "options.entityDistanceScaling": "Entity Distance", "options.fovEffectScale": "FOV Effects", "options.gamma": "Brightness", "options.gamma.min": "Dark", "options.gamma.max": "Bright",
    "options.hideLightningFlashes": "Hide Lightning Flashes", "options.key.hold": "Hold", "options.key.toggle": "Toggle", "options.language.title": "Language", "options.languageAccuracyWarning": "The words of this game are its own and may differ from what you know.", "options.mouse_settings": "Mouse Settings...",
    "options.mouse_settings.title": "Mouse Settings", "options.mouseWheelSensitivity": "Scroll Sensitivity", "options.narrator.notavailable": "Not Available", "options.renderClouds": "Clouds", "options.renderCloudsDistance": "Cloud Distance", "options.realmsNotifications.button": "Notifications...",
    "options.reducedDebugInfo": "Reduced Debug Info", "options.screenEffectScale": "Distortion Effects", "options.sensitivity.max": "Fastest", "options.sensitivity.min": "Slowest", "options.skinCustomisation.title": "Skin Customization", "options.sounds.title": "Music & Sound Options",
    "options.accessibility.title": "Accessibility Settings", "options.accessibility.link": "Accessibility Guide", "options.font": "Font Settings...", "options.font.title": "Font Settings", "options.vsync": "VSync", "options.worldOptions.button": "World Options...", "options.discrete_mouse_scroll": "Discrete Scrolling",
    "options.online.title": "Online Options", "options.modelPart.hat": "Hat", "options.graphicsApi": "Graphics API", "options.graphicsApi.d3d9": "Direct3D 9", "options.graphicsApi.d3d11": "Direct3D 11", "options.graphicsApi.d3d12": "Direct3D 12", "options.graphicsApi.opengl": "OpenGL",
    "options.graphicsApi.opengl31": "OpenGL 3.1", "options.inactivityFpsLimit.afk": "AFK", "pack.available.title": "Available", "pack.dropInfo": "Drag and drop files into this window to add packs", "pack.openFolder": "Open Pack Folder", "pack.source.builtin": "built-in", "pack.source.server": "server",
    "pack.nameAndSource": "%s (%s)", "pack.incompatible": "Incompatible", "pack.incompatible.new": "(Made for a newer version of Minecraft)", "pack.incompatible.old": "(Made for an older version of Minecraft)", "potion.whenDrank": "When Applied:", "potion.withAmplifier": "%s %s",
    "potion.withDuration": "%s (%s)", "question.title": "Are you sure?", "question.message": "Are you sure?", "resourcePack.title": "Select Resource Packs", "resourcePack.vanilla.description": "How the game looks without a pack", "resourcePack.vanilla.name": "Default",
    "screenshot.success": "Saved screenshot as %s", "screenshot.failure": "Couldn't save screenshot: %s", "selectServer.defaultName": "Minecraft Server", "selectServer.deleteButton": "Delete", "selectServer.deleteQuestion": "Are you sure you want to remove this server?",
    "selectServer.deleteWarning": "'%s' will be gone for good.", "selectServer.direct": "Direct Connection", "selectServer.select": "Join Server", "selectServer.add": "Add Server", "selectWorld.deleteButton": "Delete", "selectWorld.deleteQuestion": "Are you sure you want to delete this world?",
    "selectWorld.deleteWarning": "'%s' will be gone for good.", "selectWorld.enterSeed": "Seed for the world generator", "selectWorld.seedInfo": "Leave blank for a random seed", "selectWorld.mapFeatures": "Generate Structures", "selectWorld.mapFeatures.info": "Villages, shipwrecks, etc.",
    "selectWorld.mapType": "World Type", "selectWorld.bonusItems": "Bonus Chest", "selectWorld.customizeType": "Customize", "selectWorld.allowCommands.info": "Commands like /gamemode, /experience", "selectWorld.edit.title": "Edit World", "selectWorld.edit.backup": "Make Backup",
    "selectWorld.edit.backupFolder": "Open Backups Folder", "selectWorld.edit.openFolder": "Open World Folder", "selectWorld.edit.optimize": "Optimize World", "selectWorld.targetFolder": "Save folder: %s", "selectWorld.version": "Version:", "selectWorld.loading_list": "Loading World List",
    "soundCategory.master": "Master Volume", "soundCategory.record": "Jukebox/Note Blocks", "soundCategory.block": "Blocks", "soundCategory.hostile": "Hostile Mobs", "soundCategory.neutral": "Friendly Mobs", "soundCategory.player": "Players", "soundCategory.ambient": "Ambient/Environment",
    "soundCategory.voice": "Voice/Speech", "soundCategory.ui": "UI", "stat.generalButton": "General", "stat.itemsButton": "Items", "stat.mobsButton": "Mobs", "multiplayer.title": "Play Multiplayer", "multiplayer.downloadingTerrain": "Loading terrain...", "key.attack": "Attack/Destroy",
    "key.use": "Use Item/Place Block", "key.back": "Walk Backwards", "key.forward": "Walk Forwards", "key.left": "Strafe Left", "key.right": "Strafe Right", "key.pickItem": "Pick Block", "key.playerlist": "List Players", "key.inventory": "Open/Close Inventory", "key.drop": "Drop Selected Item",
    "key.chat": "Open Chat", "key.command": "Open Command", "key.screenshot": "Take Screenshot", "key.fullscreen": "Toggle Fullscreen", "key.swapOffhand": "Swap Item With Offhand", "key.smoothCamera": "Toggle Cinematic Camera", "key.socialInteractions": "Social Interactions Screen",
    "key.loadToolbarActivator": "Load Hotbar Activator", "key.saveToolbarActivator": "Save Hotbar Activator", "key.mouse": "Button %1$s", "key.mouse.left": "Left Button", "key.mouse.right": "Right Button", "key.mouse.middle": "Middle Button", "key.mouse.4": "Button 4", "key.keyboard.unknown": "Not Bound",
    "key.category.minecraft.misc": "Miscellaneous", "key.category.minecraft.creative": "Creative Mode", "key.category.minecraft.spectator": "Spectator", **{f"key.hotbar.{k}": f"Hotbar Slot {k}" for k in range(1, 10)}}


def menu_words(key):
    """A guess that looks like a menu: "options.viewBobbing" is "View Bobbing", and a command that worked says so."""
    parts, said = key.split("."), plain_words(key)
    if parts[0] == "commands":
        last = parts[-1].lower()
        return f"/{parts[1]}: " + ("done" if "success" in parts else "nothing changed" if "unchanged" in last else "that did not work" if "fail" in last else said[:1].lower() + said[1:])
    if parts[-1] != "tooltip" and parts[0] in ("options", "key", "selectWorld", "selectServer", "manageServer", "controls", "gui", "createWorld", "container", "editGamerule", "stat", "soundCategory", "pack"):
        said = " ".join(w if w in ("of", "the", "and", "to", "in", "on", "for", "with") and k else w[:1].upper() + w[1:] for k, w in enumerate(said.split(" ")))
    return " ".join({"Fps": "FPS", "Gui": "GUI", "Fov": "FOV", "fov": "FOV", "gui": "GUI", "fps": "FPS", "Ip": "Address"}.get(w, w) for w in said.split(" "))


def the_rest(game):
    def rgb(n, v):
        return tuple(n), v
    sun = game.picture("environment/sun")
    game.save("environment/celestial/sun", sun)
    moons, side = game.picture("environment/moon_phases"), game.picture("environment/moon_phases").width // 4
    for k, name in enumerate("full_moon waning_gibbous third_quarter waning_crescent new_moon waxing_crescent first_quarter waxing_gibbous".split()):
        game.save(f"environment/celestial/moon/{name}", moons.cut(k % 4 * side, k // 4 * side, side, side))
    clouds = game.picture("environment/clouds")
    game.save("environment/clouds", clouds.map(lambda r, g, b, a: WHITE if a > 10 else BLACK))
    for name in ("rain", "snow", "end_sky"):
        game.save(f"environment/{name}", game.picture(f"environment/{name}"))
    # What tints grass and leaves: by how warm (to the left) and how wet (to the top) it is, between three colours.
    for name, wet, dry, cold in (("grass", (71, 205, 51), (191, 183, 85), (128, 180, 151)), ("foliage", (26, 191, 0), (174, 164, 42), (96, 161, 123)), ("dry_foliage", (163, 117, 70), (163, 130, 80), (140, 110, 80))):
        rows = []
        for y in range(256):
            row = []
            for x in range(256):
                t = 1 - x / 255
                w = min(1.0, (1 - y / 255) / t) if t > 0 else 0.0  # (wetness counts by how warm it is)
                row.append((*(round(t * (w * a_ + (1 - w) * b_) + (1 - t) * c_) for a_, b_, c_ in zip(wet, dry, cold)), 255))
            rows.append(row)
        game.save(f"colormap/{name}", Image(256, 256, rows=rows))
    for folder in ("particle", "mob_effect"):
        for path in sorted((game.pack / f"textures/{folder}").glob("*.png")):
            game.save(f"{folder}/{path.stem}", game.picture(f"{folder}/{path.stem}"))
    for name in "alban aztec aztec2 back bomb burning_skull bust courbet creebet fighters graham kebab match pigscene plant pointer pool sea skeleton skull_and_roses stage sunset void wanderer wasteland wither".split():
        game.save(f"painting/{name}", game.picture(f"painting/{name}"))
    for name in ("map_background",):
        game.save(f"map/{name}", game.picture(f"map/{name}"))
        game.save(f"map/{name}_checkerboard", game.picture(f"map/{name}"))
    for name in ("pumpkinblur", "underwater", "forcefield"):
        game.save(f"misc/{name}", game.picture(f"misc/{name}"))
    for name in ("powder_snow_outline", "spyglass_scope"):
        game.save(f"misc/{name}", Image(1, 1))
    grass = pictures.read(game.assets / "textures/block/dirt.png")
    for name in ("unknown_pack", "unknown_server"):
        game.save(f"misc/{name}", grass.scaled(64, 64))
    vignette = Image(256, 256, rows=[[(*[min(255, max(0, round(255 * (((x - 127.5) / 127.5) ** 2 + ((y - 127.5) / 127.5) ** 2 - 0.75) * 0.22)))] * 3, 255) for x in range(256)] for y in range(256)])
    game.save("misc/vignette", vignette)
    # letters: the pack's, in white
    font = game.picture("font/ascii").map(lambda r, g, b, a: (255, 255, 255, 255 if a > 127 else 0))
    game.save("font/ascii", font)
    rows = ["\0" * 16] * 16
    for r in range(2, 8):
        rows[r] = "".join(chr(16 * r + k) if 32 < 16 * r + k < 127 else "\0" for k in range(16))
    rows[9] = "\0" * 12 + "£\0\0ƒ"
    rows[10] = "\0" * 6 + "ªº\0\0¬\0\0\0«»"
    rows[11], rows[12], rows[13] = "░▒▓│┤╡╢╖╕╣║╗╝╜╛┐", "└┴┬├─┼╞╟╚╔╩╦╠═╬╧", "╨╤╥╙╘╒╓╫╪┘┌█▄▌▐▀"
    rows[15] = "≡±≥≤⌠⌡÷≈°∙·√ⁿ²■\0"
    game.json("font/default.json", dict(providers=[dict(type="space", advances={" ": 4}), dict(type="bitmap", file="minecraft:font/ascii.png", ascent=7, chars=rows)]))
    # words: the names of things from the tables, the rest from the keys, and the ones that are seen most by hand
    keys = {k for k in re.findall(r'"([a-zA-Z]+(?:\.[a-zA-Z0-9_]+)+)"', game.source) if k.split(".")[-1] not in ("png", "json", "txt", "dat", "cpp", "hpp", "ogg", "nbt", "log", "zip", "jar", "com", "net", "exe", "dll")}
    keys |= {f"soundCategory.{k}" for k in "master music record weather block hostile neutral player ambient voice ui".split()}
    keys |= {f"options.modelPart.{k}" for k in "cape jacket left_sleeve right_sleeve left_pants_leg right_pants_leg hat".split()}
    keys |= {f"{group}.{k}" for group in ("selectWorld.gameMode", "gameMode") for k in ("survival", "creative", "hardcore", "adventure", "spectator")}
    words = {k: menu_words(k) for k in sorted(keys)}
    small = {"of", "the", "and", "a", "on", "with", "in", "o"}
    spoken = lambda name: " ".join(w if w in small and i else w.capitalize() for i, w in enumerate(name.split("_")))
    for name in game.blocks:
        words[f"block.minecraft.{name}"] = spoken(name)
    for name in game.items:
        words[f"item.minecraft.{name}"] = spoken(name)
    for name in game.registry["minecraft:entity_type"]["entries"]:
        words[f"entity.{name.replace(':', '.')}"] = spoken(name.split(":")[1])
    tabs = json.loads((game.tables / "creative-inventory.json").read_text(encoding="utf-8"))["tabs"]
    for tab in tabs:
        if tab["id"] == "minecraft:search":
            for stack, lines in zip(tab["items"], tab.get("lines", [])):
                name = re.search(r'"?id"?:\s*"minecraft:([a-z0-9_]+)"', stack).group(1)
                if lines and isinstance(lines[0], str) and "components" not in stack:
                    words[f"{'block' if name in game.blocks else 'item'}.minecraft.{name}"] = lines[0]
                    words[f"item.minecraft.{name}"] = lines[0]
        camel = re.sub(r"_(\w)", lambda m: m.group(1).upper(), tab["id"].split(":")[1])
        for key in (f"itemGroup.{camel}", {"buildingBlocks": "itemGroup.buildingBlocks", "coloredBlocks": "itemGroup.coloredBlocks", "naturalBlocks": "itemGroup.natural", "functionalBlocks": "itemGroup.functional", "redstoneBlocks": "itemGroup.redstone", "toolsAndUtilities": "itemGroup.tools",
                                            "foodAndDrinks": "itemGroup.foodAndDrink"}.get(camel, f"itemGroup.{camel}")):
            words[key] = tab.get("title") or spoken(tab["id"].split(":")[1])
    words.update(WORDS)
    words.update({
        "language.name": "English", "language.region": "US", "language.code": "en_us", "gui.done": "Done", "gui.cancel": "Cancel", "gui.back": "Back", "gui.proceed": "Proceed", "gui.yes": "Yes", "gui.no": "No", "gui.stats": "Statistics", "gui.advancements": "Advancements",
        "gui.toTitle": "Back to Title Screen", "options.on": "ON", "options.off": "OFF", "options.generic_value": "%s: %s", "options.percent_value": "%s: %s%%", "options.title": "Options", "menu.singleplayer": "Singleplayer", "menu.multiplayer": "Multiplayer", "menu.online": "Realms",
        "menu.options": "Options...", "menu.quit": "Quit Game", "menu.game": "Game Menu", "menu.returnToGame": "Back to Game", "menu.returnToMenu": "Save and Quit to Title", "options.video": "Video Settings...", "options.controls": "Controls...", "options.sounds": "Music & Sounds...",
        "options.language": "Language...", "options.chat": "Chat Settings...", "options.resourcepack": "Resource Packs...", "options.accessibility": "Accessibility Settings...", "options.online": "Online...", "options.skinCustomisation": "Skin Customization...", "options.fov": "FOV",
        "options.renderDistance": "Render Distance", "options.pixel_value": "%s: %spx", "options.chat.delay_none": "Chat Delay: None", "options.fov.min": "Normal", "options.fov.max": "Quake Pro", "deathScreen.title": "You Died!", "deathScreen.respawn": "Respawn",
        "deathScreen.titleScreen": "Title Screen", "deathScreen.score": "Score", "selectWorld.title": "Select World", "selectWorld.select": "Play Selected World", "selectWorld.create": "Create New World", "selectWorld.edit": "Edit", "selectWorld.delete": "Delete",
        "selectWorld.recreate": "Re-Create", "selectWorld.enterName": "World Name", "selectWorld.newWorld": "New World", "selectWorld.gameMode": "Game Mode", "container.crafting": "Crafting", "container.inventory": "Inventory", "itemGroup.search": "Search Items", "itemGroup.inventory": "Survival Inventory",
        "itemGroup.hotbar": "Saved Hotbars", "inventory.binSlot": "Destroy Item", "createWorld.tab.game.title": "Game", "createWorld.tab.world.title": "World", "createWorld.tab.more.title": "More", "options.difficulty": "Difficulty", "selectWorld.allowCommands": "Allow Commands"})
    game.json("lang/en_us.json", words)
    game.json("sounds.json", {})
    game.text(game.assets / "texts/splashes.txt", "Light is slow!\nNo speed limit but one!\nNow with a real spectrum!\nMind the redshift!\nLorentz approved!\n")


def add(game):
    animals(game)
    menus(game)
    the_rest(game)
