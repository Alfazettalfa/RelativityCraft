"""The shapes of the blocks: for every block a "blockstate" (which model stands for which state) and its models, in the format the game reads.

Texture packs bring pictures, not shapes. These are written for this project, from what the blocks look like and how large their boxes are; the pictures they
name are those of the texture pack (see make_game.py). Lengths are in sixteenths of a block.
"""

DIRS = ("down", "up", "north", "south", "west", "east")
SIDES = ("north", "south", "west", "east")
COLOURS = "white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black".split()
WOODS = "oak spruce birch jungle acacia dark_oak crimson warped".split()
TURN = {"north": 0, "east": 90, "south": 180, "west": 270}       # a model that faces north
FROM_EAST = {"east": 0, "south": 90, "west": 180, "north": 270}  # ... that faces east
FROM_SOUTH = {"south": 0, "west": 90, "north": 180, "east": 270}
SIX = {"down": dict(x=90), "up": dict(x=270), "north": {}, "south": dict(y=180), "west": dict(y=270), "east": dict(y=90)}
AXIS = {"x": dict(x=90, y=90), "y": {}, "z": dict(x=90)}

# How blocks are held, dropped and shown in the inventory.
BLOCK_DISPLAY = {
    "gui": {"rotation": [30, 225, 0], "scale": [0.625] * 3}, "ground": {"translation": [0, 3, 0], "scale": [0.25] * 3}, "fixed": {"scale": [0.5] * 3},
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375] * 3},
    "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4] * 3}, "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.4] * 3},
}


def box(a, b, faces, turn=None, shade=True):
    """faces: {direction or "all"/"sides": texture or (texture, uv) or dict}. A face that lies on the block's side is hidden by a full neighbour."""
    out = {}
    for key, face in faces.items():
        for d in DIRS if key == "all" else SIDES if key == "sides" else (key,):
            f = dict(face) if isinstance(face, dict) else dict(texture=face) if isinstance(face, str) else dict(texture=face[0], uv=face[1])
            edge = {"down": a[1] <= 0, "up": b[1] >= 16, "north": a[2] <= 0, "south": b[2] >= 16, "west": a[0] <= 0, "east": b[0] >= 16}[d]
            if edge and turn is None and "cullface" not in f:
                f["cullface"] = d
            if f.get("cullface", 1) is None:
                del f["cullface"]
            out[d] = f
    e = {"from": list(a), "to": list(b), "faces": out}
    if turn:
        axis, angle, origin = turn[:3]
        e["rotation"] = dict(origin=list(origin), axis=axis, angle=angle, **({"rescale": True} if len(turn) > 3 else {}))
    if not shade:
        e["shade"] = False
    return e


def cross(tint=False, texture="#cross"):
    f = dict(texture=texture, uv=[0, 0, 16, 16], **({"tintindex": 0} if tint else {}))
    return [box((0.8, 0, 8), (15.2, 16, 8), {"north": f, "south": f}, ("y", 45, (8, 8, 8), 1), False), box((8, 0, 0.8), (8, 16, 15.2), {"west": f, "east": f}, ("y", 45, (8, 8, 8), 1), False)]


def crop(texture="#crop"):
    f = dict(texture=texture, uv=[0, 0, 16, 16], cullface=None)
    out = []
    for at in (4, 12):
        out += [box((at, -1, 0), (at, 15, 16), {"west": dict(f), "east": dict(f)}, shade=False), box((0, -1, at), (16, 15, at), {"north": dict(f), "south": dict(f)}, shade=False)]
    return out


def _applied(state):
    for a in [*state.get("variants", {}).values(), *(p["apply"] for p in state.get("multipart", []))]:
        yield from a if isinstance(a, list) else [a]


class Shapes:
    """Collects the files. `has(name)`: whether there is a picture block/<name>."""

    def __init__(self, has):
        self.has, self.states, self.models, self.items, self.twice = has, {}, {}, {}, []
        self.templates()

    # ---- writing down ----
    def model(self, name, textures=None, parent=None, elements=None, **more):
        m = dict(more)
        if parent:
            m["parent"] = f"minecraft:block/{parent}"
        elif elements is not None:
            m["parent"] = "minecraft:block/block"
        if textures:
            m["textures"] = {k: v if v.startswith("#") or ":" in v else f"minecraft:block/{v}" for k, v in textures.items()}
        if elements is not None:
            m["elements"] = elements
        if self.models.setdefault(f"block/{name}", m) != m:
            self.twice.append(name)
            self.models[f"block/{name}"] = m
        return name

    def faults(self):
        """What would be drawn as nothing or as magenta: a name used for two shapes, a shape that leads to itself or to nothing, a picture that is not there."""
        out = [f"{name}: two shapes of this name" for name in self.twice]
        used = {f"block/{a['model'].split('/')[1]}" for state in self.states.values() for a in _applied(state)} | {m for m in self.items.values() if isinstance(m, str)}
        for name in sorted(used):
            pictures, elements, seen, at = {}, None, set(), name
            while at and at not in ("block/block",):
                if at in seen or at not in self.models:
                    out.append(f"{name}: {'leads to itself' if at in seen else 'no shape ' + at}")
                    break
                seen.add(at)
                m = self.models[at]
                pictures = m.get("textures", {}) | pictures
                elements = m["elements"] if elements is None and "elements" in m else elements
                at = m.get("parent", "").removeprefix("minecraft:")
            for face in (f for e in elements or [] for f in e["faces"].values()):
                p, steps = face["texture"], 0
                while p.startswith("#") and steps < 9:
                    p, steps = pictures.get(p[1:], ""), steps + 1
                if not p or p.startswith("#") or not self.has(p.removeprefix("minecraft:block/")):
                    out.append(f"{name}: no picture for {face['texture']} ({p})")
        return sorted(set(out))

    def ref(self, name, x=0, y=0, lock=False, weight=1):
        r = dict(model=f"minecraft:block/{name}")
        for k, v in (("x", x % 360), ("y", y % 360)):
            if v:
                r[k] = v
        if lock:
            r["uvlock"] = True
        if weight > 1:
            r["weight"] = weight
        return r

    def variants(self, name, table):
        self.states[name] = dict(variants=table)

    def parts(self, name, parts):
        self.states[name] = dict(multipart=[dict(when=w, apply=a) if w else dict(apply=a) for w, a in parts])

    def one(self, name, model=None, item=True, **turn):
        self.variants(name, {"": self.ref(model or name, **turn)})
        if item:
            self.items.setdefault(name, f"block/{model or name}")

    def flat(self, name, texture=None):
        self.items[name] = ("flat", texture or f"block/{name}")

    # ---- shapes that many blocks share ----
    def templates(self):
        m = self.model
        self.models["block/block"] = dict(gui_light="side", display=BLOCK_DISPLAY)
        m("cube", {"particle": "#north"}, elements=[box((0, 0, 0), (16, 16, 16), {d: f"#{d}" for d in DIRS})])
        m("cube_all", {k: "#all" for k in ("particle", *DIRS)}, "cube")
        m("tinted_cube", {"particle": "#all"}, elements=[box((0, 0, 0), (16, 16, 16), {"all": dict(texture="#all", tintindex=0)})])
        m("cube_column", {"particle": "#side", "down": "#end", "up": "#end", **{d: "#side" for d in SIDES}}, "cube")
        m("cube_bottom_top", {"particle": "#side", "down": "#bottom", "up": "#top", **{d: "#side" for d in SIDES}}, "cube")
        m("orientable", {"particle": "#front", "down": "#bottom", "up": "#top", "north": "#front", "south": "#side", "west": "#side", "east": "#side"}, "cube")
        m("cross", {"particle": "#cross"}, elements=cross(), ambientocclusion=False)
        m("tinted_cross", {"particle": "#cross"}, elements=cross(True), ambientocclusion=False)
        m("crop", {"particle": "#crop"}, elements=crop(), ambientocclusion=False)
        three = {"particle": "#side"}
        faces = {"down": "#bottom", "up": "#top", "sides": "#side"}
        m("slab", three, elements=[box((0, 0, 0), (16, 8, 16), faces)])
        m("slab_top", three, elements=[box((0, 8, 0), (16, 16, 16), faces)])
        m("stairs", three, elements=[box((0, 0, 0), (16, 8, 16), faces), box((8, 8, 0), (16, 16, 16), faces)], display={**BLOCK_DISPLAY, "gui": {"rotation": [30, 135, 0], "scale": [0.625] * 3}})
        m("outer_stairs", three, elements=[box((0, 0, 0), (16, 8, 16), faces), box((8, 8, 8), (16, 16, 16), faces)])
        m("inner_stairs", three, elements=[box((0, 0, 0), (16, 8, 16), faces), box((8, 8, 0), (16, 16, 16), faces), box((0, 8, 8), (8, 16, 16), faces)])
        t = {"particle": "#texture"}
        a = {"all": "#texture"}
        m("fence_post", t, elements=[box((6, 0, 6), (10, 16, 10), a)])
        m("fence_side", t, elements=[box((7, 12, 0), (9, 15, 9), a), box((7, 6, 0), (9, 9, 9), a)])
        m("fence_inventory", t, elements=[box((6, 0, 0), (10, 16, 4), a), box((6, 0, 12), (10, 16, 16), a), box((7, 13, -2), (9, 15, 18), a), box((7, 5, -2), (9, 7, 18), a)],
          display={**BLOCK_DISPLAY, "gui": {"rotation": [30, 135, 0], "scale": [0.625] * 3}})
        for wall, dy in (("", 0), ("_wall", -3)):
            def bar(x0, y0, z0, x1, y1, z1):
                return box((x0, y0 + dy, z0), (x1, y1 + dy, z1), a)
            m(f"fence_gate{wall}", t, elements=[bar(0, 5, 7, 2, 16, 9), bar(14, 5, 7, 16, 16, 9), bar(6, 6, 7, 8, 15, 9), bar(8, 6, 7, 10, 15, 9), bar(2, 6, 7, 6, 9, 9), bar(2, 12, 7, 6, 15, 9),
                                                  bar(10, 6, 7, 14, 9, 9), bar(10, 12, 7, 14, 15, 9)], display={**BLOCK_DISPLAY, "gui": {"rotation": [30, 45, 0], "translation": [0, -1, 0], "scale": [0.8] * 3}})
            m(f"fence_gate_open{wall}", t, elements=[bar(0, 5, 7, 2, 16, 9), bar(14, 5, 7, 16, 16, 9), bar(0, 6, 13, 2, 15, 15), bar(14, 6, 13, 16, 15, 15), bar(0, 6, 9, 2, 9, 13), bar(0, 12, 9, 2, 15, 13),
                                                       bar(14, 6, 9, 16, 9, 13), bar(14, 12, 9, 16, 15, 13)])
        w = {"particle": "#wall"}
        q = {"all": "#wall"}
        m("wall_post", w, elements=[box((4, 0, 4), (12, 16, 12), q)])
        m("wall_side", w, elements=[box((5, 0, 0), (11, 14, 8), q)])
        m("wall_side_tall", w, elements=[box((5, 0, 0), (11, 16, 8), q)])
        m("wall_inventory", w, elements=[box((4, 0, 4), (12, 16, 12), q), box((5, 0, 0), (11, 13, 16), q)], display={**BLOCK_DISPLAY, "gui": {"rotation": [30, 135, 0], "scale": [0.625] * 3}})
        p = {"particle": "#pane"}
        edge = ("#edge", [7, 0, 9, 16])
        m("pane_post", p, elements=[box((7, 0, 7), (9, 16, 9), {"down": ("#edge", [7, 7, 9, 9]), "up": ("#edge", [7, 7, 9, 9])})])
        m("pane_side", p, elements=[box((7, 0, 0), (9, 16, 7), {"down": ("#edge", [7, 0, 9, 7]), "up": ("#edge", [7, 0, 9, 7]), "north": edge, "west": ("#pane", [16, 0, 9, 16]), "east": ("#pane", [9, 0, 16, 16])})])
        m("pane_noside", p, elements=[box((7, 0, 7), (9, 16, 9), {"north": ("#pane", [9, 0, 7, 16])})])
        # doors: a plate on the west side; "right" is the other way round
        for half, end in (("bottom", "down"), ("top", "up")):
            for hinge, flip in (("left", False), ("right", True)):
                outside, inside = ([0, 0, 16, 16], [16, 0, 0, 16]) if not flip else ([16, 0, 0, 16], [0, 0, 16, 16])
                m(f"door_{half}_{hinge}", {"particle": f"#{half}"}, elements=[box((0, 0, 0), (3, 16, 16), {
                    end: ("#bottom", [13, 0, 16, 16]), "north": (f"#{half}", [3, 0, 0, 16]), "south": (f"#{half}", [0, 0, 3, 16]), "west": (f"#{half}", outside), "east": (f"#{half}", inside)})])
        side = [0, 16, 16, 13]
        m("trapdoor_bottom", t, elements=[box((0, 0, 0), (16, 3, 16), {"down": "#texture", "up": "#texture", "sides": ("#texture", side)})])
        m("trapdoor_top", t, elements=[box((0, 13, 0), (16, 16, 16), {"down": "#texture", "up": "#texture", "sides": ("#texture", side)})])
        m("trapdoor_open", t, elements=[box((0, 0, 13), (16, 16, 16), {"down": ("#texture", [0, 13, 16, 16]), "up": ("#texture", [0, 16, 16, 13]), "north": "#texture", "south": "#texture",
                                                                       "west": ("#texture", [16, 0, 13, 16]), "east": ("#texture", [13, 0, 16, 16])})])
        m("plate_up", t, elements=[box((1, 0, 1), (15, 1, 15), a)])
        m("plate_down", t, elements=[box((1, 0, 1), (15, 0.5, 15), a)])
        m("button", t, elements=[box((5, 0, 6), (11, 2, 10), a)])
        m("button_pressed", t, elements=[box((5, 0, 6), (11, 1.02, 10), a)])
        m("button_inventory", t, elements=[box((5, 6, 6), (11, 10, 10), a)])
        m("carpet", {"particle": "#wool"}, elements=[box((0, 0, 0), (16, 1, 16), {"all": "#wool"})])
        stick = {"down": ("#torch", [7, 13, 9, 15]), "up": ("#torch", [7, 6, 9, 8])}
        whole = ("#torch", [0, 0, 16, 16])
        m("torch_standing", {"particle": "#torch"}, ambientocclusion=False, elements=[box((7, 0, 7), (9, 10, 9), stick, shade=False), box((7, 0, 0), (9, 16, 16), {"west": whole, "east": whole}, shade=False),
                                                                             box((0, 0, 7), (16, 16, 9), {"north": whole, "south": whole}, shade=False)])
        lean = ("z", -22.5, (0, 3.5, 8))
        m("torch_on_wall", {"particle": "#torch"}, ambientocclusion=False, elements=[box((-1, 3.5, 7), (1, 13.5, 9), stick, lean, False), box((-1, 3.5, 0), (1, 19.5, 16), {"west": whole, "east": whole}, lean, False),
                                                                            box((-8, 3.5, 7), (8, 19.5, 9), {"north": whole, "south": whole}, lean, False)])
        m("track_flat", {"particle": "#rail"}, ambientocclusion=False, elements=[box((0, 1, 0), (16, 1, 16), {"down": dict(texture="#rail", uv=[0, 16, 16, 0], cullface=None), "up": dict(texture="#rail", uv=[0, 0, 16, 16], cullface=None)})])
        for way, angle in (("ne", 45), ("sw", -45)):
            m(f"track_raised_{way}", {"particle": "#rail"}, ambientocclusion=False, elements=[box((0, 9, 0), (16, 9, 16), {"down": ("#rail", [0, 16, 16, 0]), "up": ("#rail", [0, 0, 16, 16])}, ("x", angle, (8, 9, 8), 1))])
        m("one_face", {"particle": "#texture"}, ambientocclusion=False, elements=[box((0, 0, 0), (16, 16, 0), {"north": dict(texture="#texture", cullface="north")})])
        pot = {"particle": "flower_pot", "pot": "flower_pot", "dirt": "dirt"}
        rim = [box((5, 0, 5), (6, 6, 11), {"all": "#pot"}), box((10, 0, 5), (11, 6, 11), {"all": "#pot"}), box((6, 0, 5), (10, 6, 6), {"all": "#pot"}), box((6, 0, 10), (10, 6, 11), {"all": "#pot"}),
               box((6, 0, 6), (10, 4, 10), {"down": "#pot", "up": "#dirt"})]
        m("flower_pot", pot, elements=rim)
        for tint in (False, True):
            f = dict(texture="#plant", uv=[0, 0, 16, 16], **({"tintindex": 0} if tint else {}))
            m("tinted_potted" if tint else "potted", pot, elements=rim + [box((2.6, 4, 8), (13.4, 16, 8), {"north": f, "south": f}, ("y", 45, (8, 8, 8), 1), False), box((8, 4, 2.6), (8, 16, 13.4), {"west": f, "east": f}, ("y", 45, (8, 8, 8), 1), False)])
        m("fan", {"particle": "#fan"}, ambientocclusion=False, elements=[
            box((8, 0, 0), (24, 0, 16), {"up": ("#fan", [16, 0, 0, 16]), "down": ("#fan", [16, 0, 0, 16])}, ("z", 22.5, (8, 0, 0)), False), box((-8, 0, 0), (8, 0, 16), {"up": ("#fan", [0, 0, 16, 16]), "down": ("#fan", [0, 0, 16, 16])}, ("z", -22.5, (8, 0, 0)), False),
            box((0, 0, 8), (16, 0, 24), {"up": dict(texture="#fan", uv=[0, 0, 16, 16], rotation=180), "down": dict(texture="#fan", uv=[0, 0, 16, 16])}, ("x", -22.5, (0, 0, 8)), False),
            box((0, 0, -8), (16, 0, 8), {"up": ("#fan", [0, 0, 16, 16]), "down": dict(texture="#fan", uv=[0, 0, 16, 16], rotation=180)}, ("x", 22.5, (0, 0, 8)), False)])
        m("wall_fan", {"particle": "#fan"}, ambientocclusion=False, elements=[
            box((0, 8, 0), (16, 8, 16), {"up": ("#fan", [0, 0, 16, 16]), "down": ("#fan", [0, 16, 16, 0])}, ("x", 22.5, (8, 8, 14)), False), box((0, 8, 0), (16, 8, 16), {"up": ("#fan", [0, 0, 16, 16]), "down": ("#fan", [0, 16, 16, 0])}, ("x", -22.5, (8, 8, 14)), False)])

    # ---- families ----
    def cube(self, name, texture=None):
        self.model(name, {"all": texture or name}, "cube_all")
        self.one(name)

    def pillar(self, name, end, side, axis=True):
        self.model(name, {"end": end, "side": side}, "cube_column")
        self.variants(name, {f"axis={k}": self.ref(name, **v) for k, v in AXIS.items()} if axis else {"": self.ref(name)})
        self.items[name] = f"block/{name}"

    def layered(self, name, top, side, bottom):
        self.model(name, {"top": top, "side": side, "bottom": bottom}, "cube_bottom_top")
        self.one(name)

    def slab(self, name, top, side=None, bottom=None, full=None):
        t = {"top": top, "side": side or top, "bottom": bottom or top}
        self.model(name, t, "slab")
        self.model(f"{name}_top", t, "slab_top")
        self.model(f"{name}_double", t, "cube_bottom_top")
        self.variants(name, {"type=bottom": self.ref(name), "type=top": self.ref(f"{name}_top"), "type=double": self.ref(full or f"{name}_double")})
        self.items[name] = f"block/{name}"

    def stairs(self, name, top, side=None, bottom=None):
        t = {"top": top, "side": side or top, "bottom": bottom or top}
        self.model(name, t, "stairs")
        self.model(f"{name}_inner", t, "inner_stairs")
        self.model(f"{name}_outer", t, "outer_stairs")
        table = {}
        for facing, y in FROM_EAST.items():
            for half in ("bottom", "top"):
                for shape in ("straight", "inner_left", "inner_right", "outer_left", "outer_right"):
                    left, corner = shape.endswith("left"), shape != "straight"
                    turn = y + (-90 if corner and left and half == "bottom" else 90 if corner and not left and half == "top" else 0)
                    model = name + ("_inner" if shape.startswith("inner") else "_outer" if shape.startswith("outer") else "")
                    table[f"facing={facing},half={half},shape={shape}"] = self.ref(model, 180 if half == "top" else 0, turn, lock=half == "top" or turn % 360 != 0)
        self.variants(name, table)
        self.items[name] = f"block/{name}"

    def fence(self, name, texture):
        self.model(f"{name}_post", {"texture": texture}, "fence_post")
        self.model(f"{name}_side", {"texture": texture}, "fence_side")
        self.model(f"{name}_inventory", {"texture": texture}, "fence_inventory")
        self.parts(name, [(None, self.ref(f"{name}_post"))] + [({d: "true"}, self.ref(f"{name}_side", y=y, lock=True)) for d, y in TURN.items()])
        self.items[name] = f"block/{name}_inventory"

    def gate(self, name, texture):
        table = {}
        for wall in ("", "_wall"):
            for opened in ("", "_open"):
                self.model(f"{name}{opened}{wall}", {"texture": texture}, f"fence_gate{opened}{wall}")
                for facing, y in FROM_SOUTH.items():
                    table[f"facing={facing},in_wall={'true' if wall else 'false'},open={'true' if opened else 'false'}"] = self.ref(f"{name}{opened}{wall}", y=y, lock=True)
        self.variants(name, table)
        self.items[name] = f"block/{name}"

    def wall(self, name, texture):
        for part in ("post", "side", "side_tall", "inventory"):
            self.model(f"{name}_{part}", {"wall": texture}, f"wall_{part}")
        parts = [({"up": "true"}, self.ref(f"{name}_post"))]
        for d, y in TURN.items():
            parts += [({d: "low"}, self.ref(f"{name}_side", y=y, lock=True)), ({d: "tall"}, self.ref(f"{name}_side_tall", y=y, lock=True))]
        self.parts(name, parts)
        self.items[name] = f"block/{name}_inventory"

    def pane(self, name, glass, edge):
        for part in ("post", "side", "noside"):
            self.model(f"{name}_{part}", {"pane": glass, "edge": edge}, f"pane_{part}")
        parts = [(None, self.ref(f"{name}_post"))]
        for d, y in TURN.items():
            parts += [({d: "true"}, self.ref(f"{name}_side", y=y)), ({d: "false"}, self.ref(f"{name}_noside", y=y))]
        self.parts(name, parts)
        self.flat(name, f"block/{glass}")

    def door(self, name, wood):
        table = {}
        for half, part in (("lower", "bottom"), ("upper", "top")):
            for hinge in ("left", "right"):
                self.model(f"{name}_{part}_{hinge}", {"bottom": f"{wood}_door_bottom", "top": f"{wood}_door_top"}, f"door_{part}_{hinge}")
                other = "right" if hinge == "left" else "left"
                for facing, y in FROM_EAST.items():
                    table[f"facing={facing},half={half},hinge={hinge},open=false"] = self.ref(f"{name}_{part}_{hinge}", y=y)
                    table[f"facing={facing},half={half},hinge={hinge},open=true"] = self.ref(f"{name}_{part}_{other}", y=y + (90 if hinge == "left" else 270))
        self.variants(name, table)
        self.flat(name, f"item/{name}")

    def trapdoor(self, name):
        for part in ("bottom", "top", "open"):
            self.model(f"{name}_{part}", {"texture": name}, f"trapdoor_{part}")
        table = {}
        for facing, y in TURN.items():
            for half in ("bottom", "top"):
                table[f"facing={facing},half={half},open=false"] = self.ref(f"{name}_{half}", y=y)
                table[f"facing={facing},half={half},open=true"] = self.ref(f"{name}_open", y=y)
        self.variants(name, table)
        self.items[name] = f"block/{name}_bottom"

    def plate(self, name, texture):
        self.model(name, {"texture": texture}, "plate_up")
        self.model(f"{name}_down", {"texture": texture}, "plate_down")
        if name.endswith("weighted_pressure_plate"):
            self.variants(name, {f"power={k}": self.ref(f"{name}_down" if k else name) for k in range(16)})
        else:
            self.variants(name, {"powered=false": self.ref(name), "powered=true": self.ref(f"{name}_down")})
        self.items[name] = f"block/{name}"

    def button(self, name, texture):
        for part in ("", "_pressed", "_inventory"):
            self.model(f"{name}{part}", {"texture": texture}, f"button{part}")
        table = {}
        for face, x, plus in (("floor", 0, 0), ("wall", 90, 0), ("ceiling", 180, 180)):
            for facing, y in TURN.items():
                for down in ("false", "true"):
                    table[f"face={face},facing={facing},powered={down}"] = self.ref(name + ("_pressed" if down == "true" else ""), x, y + plus, lock=face == "wall")
        self.variants(name, table)
        self.items[name] = f"block/{name}_inventory"

    def plant(self, name, tint=False, item=None, texture=None):
        self.model(name, {"cross": texture or name}, "tinted_cross" if tint else "cross")
        self.one(name, item=False)
        self.flat(name, item or f"block/{texture or name}")

    def tall(self, name, tint=False, bottom=None, top=None):
        for half, t in (("bottom", bottom or f"{name}_bottom"), ("top", top or f"{name}_top")):
            self.model(f"{name}_{half}", {"cross": t}, "tinted_cross" if tint else "cross")
        self.variants(name, {"half=lower": self.ref(f"{name}_bottom"), "half=upper": self.ref(f"{name}_top")})
        self.flat(name, f"block/{top or name + '_top'}")

    def stages(self, name, prop, pictures, kind="crop", item=None):
        table = {}
        for value, picture in enumerate(pictures):
            self.model(f"{name}_{picture}", {kind: picture}, kind)
            table[f"{prop}={value}"] = self.ref(f"{name}_{picture}")
        self.variants(name, table)
        if item:
            self.flat(name, item)

    def facing(self, name, front, side, top, bottom=None, lit=None):
        t = {"front": front, "side": side, "top": top, "bottom": bottom or top}
        self.model(name, t, "orientable")
        self.items[name] = f"block/{name}"
        if lit:
            self.model(f"{name}_on", {**t, "front": lit}, "orientable")
            self.variants(name, {f"facing={f},lit={on}": self.ref(name + ("_on" if on == "true" else ""), y=y) for f, y in TURN.items() for on in ("true", "false")})
        else:
            self.variants(name, {f"facing={f}": self.ref(name, y=y) for f, y in TURN.items()})

    def six(self, name, textures, when=""):  # a cube that looks out of one of six sides (as made: north)
        self.model(name, {"particle": textures["north"], **textures}, "cube")
        self.items.setdefault(name, f"block/{name}")
        return {f"facing={d}{when}": self.ref(name, **turn) for d, turn in SIX.items()}

    def boxes(self, name, textures, elements, item=True, **more):
        self.model(name, textures, elements=elements, **more)
        if item is not None:
            self.one(name, item=item)

    def only_dust(self, name, particle, item=None):  # what the game draws by itself: only what flies off it when it breaks is known here
        self.model(name, {"particle": particle})
        self.one(name, item=False)
        if item:
            self.items[name] = item

    def sign(self, wood_):
        s = self
        t = {"front": f"{wood_}_sign_front", "back": f"{wood_}_sign_back", "edge": f"{wood_}_sign_edge", "post": f"{wood_}_sign_post", "particle": f"{wood_}_planks"}
        board = lambda y0, z0: box((0, y0, z0), (16, y0 + 8, z0 + 4 / 3), {"north": ("#back", [0, 0, 16, 8]), "south": ("#front", [0, 0, 16, 8]), "up": ("#edge", [0, 0, 16, 1.33]), "down": ("#edge", [0, 0, 16, 1.33]), "west": ("#edge", [0, 0, 1.33, 8]), "east": ("#edge", [0, 0, 1.33, 8])})
        s.model(f"{wood_}_sign", t, elements=[board(9.33, 7.33), box((7.33, 0, 7.33), (8.67, 9.33, 8.67), {"sides": ("#post", [0, 0, 1.33, 9.33]), "down": ("#post", [0, 0, 1.33, 1.33])})])
        for k in range(1, 4):  # sixteen ways round: the quarter turns by the state, the rest by the model
            turned = [dict(e, rotation=dict(origin=[8, 8, 8], axis="y", angle=-22.5 * k if k < 3 else 22.5)) for e in s.models[f"block/{wood_}_sign"]["elements"]]
            s.model(f"{wood_}_sign_{k}", t, elements=[{**e, "faces": {d: {a: b_ for a, b_ in f.items() if a != "cullface"} for d, f in e["faces"].items()}} for e in turned])
        s.variants(f"{wood_}_sign", {f"rotation={r}": s.ref(f"{wood_}_sign" + (f"_{r % 4}" if r % 4 else ""), y=90 * (r // 4) + (90 if r % 4 == 3 else 0)) for r in range(16)})
        s.model(f"{wood_}_wall_sign", t, elements=[board(4.33, 0.33)])
        s.variants(f"{wood_}_wall_sign", {f"facing={d}": s.ref(f"{wood_}_wall_sign", y=y) for d, y in FROM_SOUTH.items()})
        s.flat(f"{wood_}_sign", f"item/{wood_}_sign")
