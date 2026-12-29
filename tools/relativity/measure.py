#!/usr/bin/env python3
"""Flies Falcon past blocks at known places with known speeds, hidden, and compares what it draws and what its clocks say with special relativity.

    python tools/relativity/measure.py <Falcon.exe> <placeholder game> <work folder> [pictures|clocks|walk|mobs|shades|aim|edits ...]

The predictions are in pixels.py: a ray through every pixel, turned into the world's frame by velocity addition. Nothing is shared with the game's code.
"""
import concurrent.futures
import math
import multiprocessing
import os
import pathlib
import shutil
import subprocess
import sys
import threading

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from pixels import Picture, View, dot, hit_box, norm, read_log, shift_colour  # noqa: E402

C = 20.0
SIZE = (800, 450)
CENTRE = (8.5, -52.0, 8.5)  # where the eyes are in the frame that is measured
GROUND = -60.0              # the top of the flat world's grass
COLOURS = ["white", "red", "green", "blue", "yellow", "orange", "cyan", "purple"]
MARKERS = []                # ((x, y, z) of the block, colour)
for k in range(16):
    angle, radius = 2 * math.pi * (k + 0.5) / 16, (7, 10, 13)[k % 3]
    MARKERS.append(((math.floor(8.5 + radius * math.cos(angle)), (-57, -55, -53)[k % 3], math.floor(8.5 + radius * math.sin(angle))), COLOURS[k % 8]))


# Near the speed of light only what lies nearly straight behind is seen at a size: another set for that, 40 to 60 blocks back, up to 14 degrees off the way.
BEHIND = []
for k in range(16):
    angle, radius, back = 2 * math.pi * (k + 0.5) / 16, (2.5, 5, 8, 12)[k % 4], (40, 46, 52, 58)[(k // 4 + k) % 4]
    BEHIND.append(((math.floor(8.5 + radius * math.cos(angle)), math.floor(-46 + radius * math.sin(angle)), math.floor(8.5 - back)), COLOURS[k % 8]))
EXTREME = (8.5, -45.0, 8.5)


AT_ONCE = int(os.environ.get("GAMES_AT_ONCE", "2"))  # games at the same time: more of them only wait for the card, and for each other
FLIGHTS = threading.BoundedSemaphore(AT_ONCE)


def finish(command, log, environment, limit=90):
    """Runs a game to its end. One that takes too long is asked to close and never killed: a killed one can leave its work on the card, where nothing but a restart ends it."""
    with open(log, "w", encoding="utf-8", errors="replace") as out:
        game = subprocess.Popen([str(c) for c in command], stdout=out, stderr=subprocess.STDOUT, env=environment)
        try:
            return game.wait(limit)
        except subprocess.TimeoutExpired:
            if sys.platform == "win32":
                import ctypes
                from ctypes import wintypes
                user = ctypes.windll.user32

                def close(window, _):
                    owner = wintypes.DWORD()
                    user.GetWindowThreadProcessId(window, ctypes.byref(owner))
                    if owner.value == game.pid:
                        user.PostMessageW(window, 0x10, 0, 0)  # WM_CLOSE
                    return True
                user.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(close), 0)
            else:
                game.terminate()
        try:
            game.wait(30)
        except subprocess.TimeoutExpired:
            sys.exit(f"the game (process {game.pid}) does not close: it may be stuck in the graphics driver, so no other one is started")
        return 0xDEAD


class Lab:
    def __init__(self, exe, game, work):
        self.exe, self.game, self.work = pathlib.Path(exe).resolve(), pathlib.Path(game).resolve(), pathlib.Path(work).resolve()

    def run(self, name, options, path=None, seconds=0.5, fps=10, size=SIZE, settings=""):
        folder = self.work / name
        shutil.rmtree(folder, ignore_errors=True)  # (this script's own output of an earlier run)
        (folder / "home").mkdir(parents=True)
        (folder / "home/falcon_options.txt").write_text("renderDistance:8\nrenderClouds:0\nchunkSectionFadeInTime:0.0\nbobView:false\nenableVsync:false\nfovEffectScale:0.0\n" + settings, encoding="utf-8")
        command = [self.exe, "--assets", self.game / "assets", "--game-dir", folder / "home", "--play", "w", "--new-world", "--world-type", "flat", "--world-seed", "1", "--gamerule", "spawn_mobs=false", "--gamerule", "random_tick_speed=0", "--gamemode",
                   "creative", "--time", "6000", "--size", f"{size[0]}x{size[1]}", "--record", folder / "frames", "--record-fps", fps, "--record-length", seconds, "--record-after", "6",
                   "--key", "290@0", "--relativity-log", folder / "log.jsonl", *options]
        if path:
            (folder / "path.txt").write_text("".join(f"{t} {' '.join(map(str, path(t)))}\n" for t in range(-3, 400)), encoding="utf-8")
            command += ["--cam-path", folder / "path.txt", "--cam", ",".join(map(str, path(0)))]
        for attempt in range(3):  # (a run that dies is said out loud and tried again: a measurement is of the runs that finish)
            # (FALCON_FRAME_AHEAD: without it a hidden game queues a thousand frames in the driver before the first one is read)
            with FLIGHTS:
                code = finish(command, folder / "game.txt", dict(os.environ, FALCON_NO_PACING="1", FALCON_FRAME_AHEAD="2", FALCON_LOG_DIR=str(folder)))
            if code == 0:
                break
            print(f"!! {name}: the game " + ("did not finish and was closed" if code == 0xDEAD else f"crashed (exit {code:#x})") + f", attempt {attempt + 1}", flush=True)
        else:
            raise RuntimeError(f"{name}: exit {code}\n" + (folder / "game.txt").read_text(encoding="utf-8", errors="replace")[-2000:])
        pictures = sorted((folder / "frames").glob("*.png"))
        return pictures, read_log(folder / "log.jsonl")[-len(pictures):]


def flight(beta, yaw, pitch, extreme=False):
    """A path along +z that is at CENTRE in the fifth frame (0.4 s of the player's time); an extreme one at EXTREME in the first."""
    if extreme:
        return lambda t: (EXTREME[0], EXTREME[1] - 1.62, EXTREME[2] + beta * C * t, yaw, pitch)
    reach = 0.4 / math.sqrt(1 - beta * beta)
    return lambda t: (CENTRE[0], CENTRE[1] - 1.62, CENTRE[2] + beta * C * (t - reach), yaw, pitch)


def what_is_there(view, px, py, markers):
    """('marker', index, face) / ('ground',) / ('sky',) seen in the middle of a pixel, and the world direction."""
    d = view.world_direction(view.seen_direction(px + 0.5, py + 0.5))
    best, what = 1e30, ("sky",)
    if d[1] < 0:
        best, what = (GROUND - view.eye[1]) / d[1], ("ground",)
    for i, ((x, y, z), _) in enumerate(markers):
        hit = hit_box(view.eye, d, (x, y, z), (x + 1, y + 1, z + 1))
        if hit and hit[0] < best:
            best, what = hit[0], ("marker", i, hit[1], hit[0])
    return what, d


def middle_of_pixel(view, d, box, face, far):
    """The direction to the middle of the pixel of the block's picture (16 x 16 on a face) that the ray d meets: each is shifted as one."""
    point = [view.eye[a] + d[a] * far - box[a] for a in range(3)]
    middle = [point[a] if a == face // 2 else (min(15, max(0, math.floor(point[a] * 16))) + 0.5) / 16 for a in range(3)]
    way = [box[a] + middle[a] - view.eye[a] for a in range(3)]
    return [v / norm(way) for v in way]


def share(semaphore):  # (at most AT_ONCE games at once, however many processes work out pictures)
    global FLIGHTS
    FLIGHTS = semaphore


def one_view(task):
    lab, beta, yaw, extreme = task
    path = flight(beta, yaw, 0 if extreme else 14, extreme)
    markers, at, settings = (BEHIND, 0, "fov:30\n") if extreme else (MARKERS, 4, "")
    edits = lambda paint: [o for (x, y, z), colour in markers for o in ("--edit", f"{x},{y},{z},{paint or colour}_concrete")]
    name = f"b{beta:g}_y{yaw}" + ("_x" if extreme else "")
    light = ["--speed-of-light", C]
    # All the blocks white and then all black: only their own pixels differ, whatever is behind them. Then in colour, without and with the brightness.
    fly = lambda kind, strength, paint: lab.run(name + "_" + kind, [*light, "--beaming", strength, *edits(paint)], path, seconds=0.1 if extreme else 0.5, settings=settings)
    with concurrent.futures.ThreadPoolExecutor(4) as four:
        (white, frames), (black, _), (plain, _), (full, _) = four.map(lambda a: fly(*a), (("white", 0, "white"), ("black", 0, "black"), ("plain", 0, None), ("full", 1, None)))
    a, b, plain, c = (Picture(kind[at]) for kind in (white, black, plain, full))
    view = View(frames[at][0])
    predicted, wrong, sums = {}, 0, {}
    samples = []
    for y in range(a.height):
        for x in range(a.width):
            what, d = what_is_there(view, x, y, markers)
            p, q = a.at(x, y), b.at(x, y)
            real = max(abs(p[i] - q[i]) for i in range(3)) > 3
            if what[0] == "marker" and max(shift_colour((255, 255, 255), view.doppler(d), 0)) < 12:
                continue  # (its light is shifted out of sight: white and black look the same)
            if what[0] == "marker":
                s = predicted.setdefault(what[1], [0, 0, 0])
                s[0] += 1; s[1] += x; s[2] += y
                shift = view.doppler(middle_of_pixel(view, d, markers[what[1]][0], what[2], what[3]))
                samples.append((what[1], what[2], shift, plain.at(x, y), c.at(x, y), x, y))
            if real != (what[0] == "marker"):
                wrong += 1
            if real:
                sums[(x, y)] = 1
    # the middle of each block's pixels: predicted, and drawn (the pixels that the block changed, within 3 pixels of where it should be)
    drawn = {}
    owner = {(x, y): i for i, _, _, _, _, x, y in samples}
    for (x, y) in sums:
        near = next((owner[(x + dx, y + dy)] for r in range(4) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if (x + dx, y + dy) in owner), None)
        if near is not None:
            s = drawn.setdefault(near, [0, 0, 0])
            s[0] += 1; s[1] += x; s[2] += y
    offsets = []
    for i, (n, sx, sy) in predicted.items():
        if n >= (12 if extreme else 30):
            m = drawn.get(i, [1, 1e9, 1e9])
            offsets.append(math.hypot(m[1] / m[0] - sx / n, m[2] / m[0] - sy / n))
    inside = [s for s in samples if all((s[5] + dx, s[6] + dy) in owner and owner[(s[5] + dx, s[6] + dy)] == s[0] for dx in (-1, 0, 1) for dy in (-1, 0, 1))]
    return dict(name=name, beta=beta, yaw=yaw, extreme=extreme, markers=markers, speed=view.speed, blocks=len(offsets), offsets=offsets, marker_pixels=len(samples), wrong=wrong, total=a.width * a.height,
                samples=[s[:5] for s in inside], eye=view.eye)


def pictures(lab):
    tasks = [(lab, beta, yaw, False) for beta in (0.0, 0.5, 0.9, 0.99) for yaw in (0, 90, 180)]
    tasks += [(lab, 0.0, 180, True)] + [(lab, beta, 0, True) for beta in (0.99, 0.9999, 0.999999, 0.99999999)]
    with concurrent.futures.ProcessPoolExecutor(8, initializer=share, initargs=(multiprocessing.BoundedSemaphore(AT_ONCE),)) as pool:
        results = list(pool.map(one_view, tasks))
    # the colour each face has at rest, from the pictures at speed 0
    rest = {}
    for r in results:
        if r["beta"] == 0:
            for i, face, _, _, seen in r["samples"]:
                rest.setdefault((r["markers"][i][1], face), []).append(seen)
    rest = {k: tuple(sorted(c[j] for c in v)[len(v) // 2] for j in range(3)) for k, v in rest.items()}
    print(f"\nWhere blocks are seen, and their colours (light at {C:g} blocks/s, {SIZE[0]}x{SIZE[1]}; 16 blocks all round the player, and for the last five rows 16 far behind)")
    print(f"{'speed':>11} {'looking':>8} {'blocks':>6} {'centre off by (px)':>20} {'pixels wrong':>14} {'Doppler factors':>17} {'colour off by (of 255), brightness off/on':>42}")
    for r in results:
        errors = [[], []]
        for i, face, d, plain, full in r["samples"]:
            base = rest.get((r["markers"][i][1], face))
            if base is None:
                continue
            for k, seen in ((0, plain), (1, full)):
                want = shift_colour(base, d, k)
                errors[k].append(max(abs(want[j] - seen[j]) for j in range(3)))
        ds = [s[2] for s in r["samples"]] or [1]
        text = " / ".join(f"mean {sum(e) / len(e):.2f} max {max(e):.0f}" if e else "-" for e in errors)
        off = r["offsets"] or [0]
        print(f"{r['speed']:>10.8g}c {({0: 'ahead', 90: 'aside', 180: 'behind'})[r['yaw']]:>8} {r['blocks']:>6} {f'mean {sum(off) / len(off):.3f} max {max(off):.3f}':>20} "
              f"{r['wrong']:>5} of {r['total']} {f'{min(ds):.2f}..{max(ds):.2f}':>17} {text:>42}")


def one_turn(task):
    """The head turns while the player stands or flies: the eyes swing on a circle, and what they see is shifted by that motion too."""
    lab, beta, rate = task
    c, arm = 1.0, 0.5
    path = lambda t: (CENTRE[0], CENTRE[1] - 1.62, CENTRE[2] + beta * c * t, rate * t, 14)
    name = f"turn_{beta:g}_{rate}"
    fly = lambda paint: lab.run(f"{name}_{paint}", ["--speed-of-light", c, "--beaming", 0, *[o for (x, y, z), _ in MARKERS for o in ("--edit", f"{x},{y},{z},{paint}_concrete")]], path, seconds=1, settings=f"relativity_eyes:{arm}\n")
    with concurrent.futures.ThreadPoolExecutor(2) as two:
        (white, frames), (black, _) = two.map(fly, ("white", "black"))
    frame = frames[-1]
    # what the velocity of the eyes should be, by the addition of velocities, worked out here without the game's code
    yaw, pitch = math.radians(frame["yaw"]), math.radians(frame["pitch"])
    own = arm * math.radians(rate) / c * math.cos(pitch)
    own = own / math.sqrt(1 + own * own)
    swing = (-math.cos(yaw) * own, 0.0, -math.sin(yaw) * own)
    k, g = 1 + beta * swing[2], math.sqrt(1 - beta * beta)
    want = (swing[0] * g / k, 0.0, (swing[2] + beta) / k)
    off = math.dist(want, frame["beta"])
    a, b, view, wrong, shown = Picture(white[-1]), Picture(black[-1]), View(dict(frame, beta=want)), 0, 0
    for y in range(a.height):
        for x in range(a.width):
            what, d = what_is_there(view, x, y, MARKERS)
            if what[0] == "marker" and max(shift_colour((255, 255, 255), view.doppler(d), 0)) < 12:
                continue
            p, q = a.at(x, y), b.at(x, y)
            shown += what[0] == "marker"
            wrong += (max(abs(p[i] - q[i]) for i in range(3)) > 3) != (what[0] == "marker")
    return beta, rate, math.dist(want, (0, 0, 0)), off, shown, wrong, a.width * a.height


def turning(lab):
    tasks = [(lab, beta, rate) for beta in (0.0, 0.5) for rate in (0, 100, -300)]
    with concurrent.futures.ProcessPoolExecutor(6, initializer=share, initargs=(multiprocessing.BoundedSemaphore(AT_ONCE),)) as pool:
        print("\nTurning the head (light at 1 block/s, eyes 0.5 blocks before the neck)")
        print(f"{'body':>6} {'turning':>10} {'eyes should go':>15} {'off by':>10} {'block pixels':>13} {'pixels wrong':>16}")
        for beta, rate, speed, off, shown, wrong, total in pool.map(one_turn, tasks):
            print(f"{beta:>5g}c {rate:>6} \N{DEGREE SIGN}/s {speed:>14.4f}c {off:>10.1e} {shown:>13} {wrong:>7} of {total}")


def one_clock(task):
    lab, beta = task
    at = lambda t: (0.5, -40, 0.5 + beta * C * t, 0, 10)
    _, frames = lab.run(f"clock{int(beta * 1000):03d}", ["--speed-of-light", C], at, seconds=12, fps=20, size=(160, 90))
    a, b = frames[0][0], frames[-1][0]
    return beta, b["player_ticks"] - a["player_ticks"], b["world_ticks"] - a["world_ticks"], b["player_s"] - a["player_s"], b["world_s"] - a["world_s"], b["eye"][2] - a["eye"][2]


def extreme_clock(lab):
    beta = 0.999999  # (0.35 s of the player's time are 4,950 ticks of the world's)
    at = lambda t: (0.5, -40, 0.5 + beta * C * t, 0, 10)
    _, frames = lab.run("clock_extreme", ["--speed-of-light", C], at, seconds=0.35, fps=20, size=(160, 90), settings="renderDistance:4\n")
    a, b = frames[0][0], frames[-1][0]
    return beta, (b["player_s"] - a["player_s"]) * 20, b["world_ticks"] - a["world_ticks"], b["player_s"] - a["player_s"], b["world_s"] - a["world_s"], b["eye"][2] - a["eye"][2]


def clocks(lab):
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(one_clock, [(lab, b) for b in (0.0, 0.5, 0.8, 0.95, 0.99)]))
    rows.append(extreme_clock(lab))
    print("\nThe player's clock against the world's (12 s of the player's time)")
    print(f"{'speed':>6} {'player ticks':>13} {'world ticks':>12} {'ratio':>8} {'gamma':>8} {'blocks flown / world s':>23}")
    for beta, own, world, ps, ws, way in rows:
        print(f"{beta:>8g}c {own:>10.0f} {world:>12} {world / own:>8.4f} {1 / math.sqrt(1 - beta * beta):>8.4f} {way / ws:>23.4f}")


def one_walk(task):
    lab, c, effect = task
    options = ["--speed-of-light", c, "--key", "87@0+"] + (["--effect", f"speed,60,{effect}"] if effect else [])
    _, frames = lab.run(f"walk{c:g}_{effect}", options, seconds=6, fps=20, size=(160, 90))
    a, b = frames[60][0], frames[-1][0]
    way = math.dist(a["eye"], b["eye"])
    return c, effect, way / (b["world_s"] - a["world_s"]), way / (b["player_s"] - a["player_s"]), (b["world_ticks"] - a["world_ticks"]) / (b["player_ticks"] - a["player_ticks"])


def walk(lab):
    tasks = [(lab, c, 0) for c in (100000.0, 20.0, 10.0, 6.0, 5.0)]
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(one_walk, tasks))
    print("\nWalking with W held down (pushes add momentum, friction goes by the speed)")
    print(f"{'light':>8} {'push':>8} {'speed':>8} {'theory':>8} {'of c':>7} {'blocks / own s':>15} {'clock ratio':>12} {'gamma':>7}")
    for c, effect, v, own, ratio in rows:
        w = next(r[2] for r in rows if r[0] > 1000 and r[1] == effect)
        momentum = w / math.sqrt(1 - (w / c) ** 2)  # friction goes by the speed, so the top speed is Minecraft's own wherever that is slower than light
        gamma = math.sqrt(1 + (momentum / c) ** 2)
        print(f"{c:>8g} {'normal' if not effect else 'huge':>8} {v:>8.4f} {momentum / gamma:>8.4f} {v / c:>7.4f} {own:>15.4f} {ratio:>12.4f} {gamma:>7.4f}")


def seen_from(eye, start, velocity, elapsed, c):
    """Where something on start + velocity t is seen at `elapsed`: |x(t) - eye| = c (elapsed - t), a quadratic."""
    p = [start[i] + velocity[i] * elapsed - eye[i] for i in range(3)]
    a, b, q = c * c - dot(velocity, velocity), dot(p, velocity), dot(p, p)
    delay = (-b + math.sqrt(b * b + a * q)) / a
    return delay, [start[i] + velocity[i] * (elapsed - delay) for i in range(3)]


def one_aim(task):
    lab, beta, yaw = task
    at = lambda t: (0.5, -59.9, 0.5 + beta * C * (t - 1), yaw, 38)
    _, frames = lab.run(f"aim{int(beta * 100)}_{yaw}", ["--speed-of-light", C], at, seconds=3, fps=20, size=(160, 90))
    right = naive = aimed = 0
    for frame, _ in frames[1:]:
        view = View(frame)
        spots = []
        for d in (view.world_direction(view.forward), view.forward):
            t = (GROUND - view.eye[1]) / d[1] if d[1] < 0 else 1e9
            spots.append([1, math.floor(view.eye[0] + d[0] * t), int(GROUND) - 1, math.floor(view.eye[2] + d[2] * t)] if t < 4.45 else [0, 0, 0, 0])
        aimed += spots[0][0]
        right += frame["target"] == spots[0]
        naive += frame["target"] == spots[1]
    return beta, yaw, len(frames) - 1, aimed, right, naive


def aim(lab):
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(one_aim, [(lab, b, y) for b in (0.0, 0.5, 0.9) for y in (0, 90)]))
    print("\nThe block that is aimed at, against the one that is seen in the middle of the picture")
    print(f"{'speed':>6} {'looking':>8} {'frames':>7} {'block in reach':>15} {'right':>6} {'as if light were instant':>25}")
    for beta, yaw, n, aimed, right, naive in rows:
        print(f"{beta:>5.2f}c {'ahead' if yaw == 0 else 'aside':>8} {n:>7} {aimed:>15} {right:>6} {naive:>25}")


def one_mob(task):
    lab, beta = task
    speeds = (0.0, 0.5, 0.8, 0.95)
    probes = [o for k, s in enumerate(speeds) for o in ("--mob-probe", f"pig:{-40 if s else 8},{-50 - 3 * k},{24 + 4 * k},{s * C},0,0")]
    at = lambda t: (0.5, -50, 0.5 + beta * C * (t - 3), 0, 5)
    pictures_, frames = lab.run(f"mobs{int(beta * 100)}", ["--speed-of-light", C, *probes], at, seconds=8 * math.sqrt(1 - beta * beta), fps=20, size=(480, 270))
    rows = []
    for k, s in enumerate(speeds):
        track = [(f, m) for f, ms in frames for m in ms if m["type"] == "pig" and abs(m["now"][2] - (24 + 4 * k)) < 1e-6 and abs(m["now"][1] - (-50 - 3 * k)) < 1e-6]
        a, b = track[len(track) // 3], track[-1]
        # (the place it is at now, and its velocity: the rest follows)
        worst = delays = 0
        for f, m in track[len(track) // 3:]:
            middle = [m["now"][0], m["now"][1] + m["height"] / 2, m["now"][2]]
            delay, seen = seen_from(f["eye"], middle, (s * C, 0, 0), 0, C)
            worst = max(worst, math.dist(seen, [m["seen"][0], m["seen"][1] + m["height"] / 2, m["seen"][2]]))
            delays = max(delays, abs(delay - m["delay"]))
        age, lived = b[0]["world_ticks"] - a[0]["world_ticks"], (b[1]["clock_now"] - a[1]["clock_now"]) * 20
        rows.append((beta, s, lived / age, math.sqrt(1 - s * s), b[1]["delay"], delays, worst, len(track)))
    return rows


def mobs(lab):
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        rows = [r for group in pool.map(one_mob, [(lab, b) for b in (0.0, 0.6, 0.9)]) for r in group]
    print("\nMobs that fly past: their own clocks, and where they are seen (where they were when the light left)")
    print(f"{'player':>7} {'mob':>6} {'its clock':>10} {'1/gamma':>8} {'light delay (s)':>16} {'delay off by':>13} {'place off by (blocks)':>22} {'frames':>7}")
    for beta, s, lived, want, delay, late, worst, n in rows:
        print(f"{beta:>6.2f}c {s:>5.2f}c {lived:>10.4f} {want:>8.4f} {delay:>16.3f} {late:>13.5f} {worst:>22.5f} {n:>7}")


def one_shade(task):
    """Animals in front of an eye that rests or moves: the pixel at the middle of each, and the Doppler factor it is seen with."""
    lab, name, probes, eye_speed, seconds = task
    at = lambda t: (0.5, -57.5, 0.5 + eye_speed * C * (t - 1), 0, 12)
    pictures_, frames = lab.run(f"shade_{name}", ["--speed-of-light", C, *[o for p in probes for o in ("--mob-probe", p)]], at, seconds=seconds, fps=10, size=(480, 270))
    seen = []
    for path, (frame, mobs_) in zip(pictures_, frames):
        view, picture = View(frame), None
        spots = []
        for m in mobs_:
            middle = [m["seen"][0], m["seen"][1] + m["height"] * 0.55, m["seen"][2]]
            pixel, off = view.pixel_of(middle), [middle[i] - frame["eye"][i] for i in range(3)]
            if pixel and 8 < pixel[0] < 472 and 8 < pixel[1] < 262 and 2.5 < norm(off) < 14:
                n = [v / norm(off) for v in off]
                sent = 1 / (1 / math.sqrt(1 - dot(m["beta"], m["beta"])) * (1 + dot(m["beta"], n)))
                spots.append((norm(off), pixel, m["mob"], norm(m["beta"]), sent * view.doppler(n)))
        for far, pixel, mob, speed, d in spots:
            if any(near < far and math.dist(pixel, other) < 480 / near for near, other, *_ in spots):
                continue  # (another one may stand in front of it)
            picture = picture or Picture(path)
            seen.append((mob, speed, d, picture.at(round(pixel[0]), round(pixel[1]))))
    return name, seen


def shades(lab):
    """The colour of what moves: of animals flown past at set speeds, and of ones that walk about as they like."""
    tasks = [(lab, f"{b:+.1f}", [f"pig:0.5,-59,{12 - b * C},0,0,{b * C}"], 0.0, 1.8) for b in (0.0, 0.1, -0.1, 0.3, -0.3, 0.5, -0.5)]
    tasks += [(lab, "moving eye", [f"pig:0.5,-59,{9 + 0.3 * C},0,0,{-0.3 * C}"], -0.4, 1.8)]
    tasks += [(lab, f"walking {kind}", [f"{kind}:{x},-60,{z}" for x, z in ((-3, 6), (0, 9), (3, 7), (5, 11), (-5, 10))], 0.0, 14) for kind in ("pig", "sheep")]
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        rows = dict(pool.map(one_shade, tasks))
    # The colour at rest. One that walks about turns, and shows sides that are lit differently: the same colour, brighter or darker by a factor that is not known.
    still = {kind: next(c for _, speed, _, c in rows[name] if speed == 0) for kind, name in (("pig", "+0.0"), ("sheep", "walking sheep"))}
    sides = {kind: [[min(255.0, v * k / 100) for v in c] for k in range(60, 181)] for kind, c in still.items()}
    print("\nThe colour of animals that move (light at 20 blocks/s), against the theory for the Doppler factor each is seen with")
    print(f"{'animal':>14} {'pictures':>9} {'speeds':>14} {'Doppler factors':>16} {'colour off by (of 255), middle / 9 of 10':>42}")
    for name, seen in rows.items():
        moving = [r for r in seen if r[1] > 0.003 or name == "+0.0"]
        if not moving:
            print(f"{name:>14}   none in sight")
            continue
        off = sorted(min(max(abs(a - b) for a, b in zip(shift_colour(c, d), colour)) for c in (sides[name.split()[1]] if "walking" in name else [still["pig"]])) for _, _, d, colour in moving)
        speeds, factors = [r[1] for r in moving], [r[2] for r in moving]
        print(f"{name:>14} {len(moving):>9} {min(speeds):>6.3f}-{max(speeds):.3f}c {min(factors):>9.3f}-{max(factors):.3f} {off[len(off) // 2]:>32.1f} / {off[len(off) * 9 // 10]:.1f}")


def one_edit(task):
    """A block put 0.4 s after the start, `far` blocks off (--edit): the frame its picture changes, against the light's way."""
    lab, far, beta = task
    spot = (0, -55, 8 + far)
    at = lambda t: (0.5, -56.1, 8.5 - beta * C * t, 0, 0)
    fps, when = 40, 0.4
    pictures_, frames = lab.run(f"edit{far}_{int(beta * 100)}", ["--speed-of-light", C, "--edit", f"{spot[0]},{spot[1]},{spot[2]},black_concrete@{when}"],
                                at, seconds=3.2, fps=fps, size=(320, 180))
    unseen = [f["unseen"] for f, _ in frames]
    first = next((i for i, n in enumerate(unseen) if n > 0), None)
    if first is None:
        return far, beta, None, None, None
    last = next((i for i in range(first, len(unseen)) if unseen[i] == 0), len(unseen) - 3)
    looks = [Picture(p).at(160, 90) for p in pictures_[first:last + 3]]
    shown = next((first + i for i in range(1, len(looks)) if max(abs(looks[i][k] - looks[0][k]) for k in range(3)) > 60), None)
    if shown is None:
        return far, beta, None, None, None
    put, seen = frames[first][0], frames[shown][0]
    middle = [spot[0] + 0.5, spot[1] + 0.5, spot[2] + 0.5]
    return far, beta, seen["world_s"] - put["world_s"], math.dist(middle, seen["eye"]) / C, max(1 / fps / math.sqrt(1 - beta * beta), 0.05)


def edits(lab):
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(one_edit, [(lab, far, b) for far, b in ((5, 0.0), (15, 0.0), (28, 0.0), (15, 0.5), (15, -0.5))]))
    print("\nA block that is put somewhere: when it is seen (world time)")
    print(f"{'blocks off':>10} {'going away at':>14} {'seen after (s)':>15} {'light needs (s)':>16} {'a frame or tick is':>19}")
    for far, beta, took, need, grain in rows:
        print(f"{far:>10} {beta:>13.2f}c " + (f"{took:>15.3f} {need:>16.3f} {grain:>19.3f}" if took is not None else "   it was never seen"))


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    laboratory = Lab(*sys.argv[1:4])
    for test in sys.argv[4:] or ["pictures", "clocks", "walk", "mobs", "shades", "aim", "edits", "turning"]:
        dict(pictures=pictures, clocks=clocks, walk=walk, mobs=mobs, shades=shades, aim=aim, edits=edits, turning=turning)[test](laboratory)
