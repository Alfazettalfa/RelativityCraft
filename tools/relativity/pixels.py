"""PNG reading and the relativity of a picture, worked out per pixel and apart from the game's code (standard library only)."""
import functools
import json
import math
import struct
import zlib


class Picture:
    def __init__(self, path):
        data = open(path, "rb").read()
        at, body = 8, b""
        while at < len(data):
            size, kind = struct.unpack(">I4s", data[at:at + 8])
            chunk = data[at + 8:at + 8 + size]
            if kind == b"IHDR":
                self.width, self.height, depth, colour = struct.unpack(">IIBB", chunk[:10])
                assert depth == 8 and colour in (2, 6), (depth, colour)
                self.bpp = 3 if colour == 2 else 4
            elif kind == b"IDAT":
                body += chunk
            at += 12 + size
        raw, stride, bpp = zlib.decompress(body), self.width * self.bpp, self.bpp
        self.rows, last = [], bytearray(stride)
        for y in range(self.height):
            kind = raw[y * (stride + 1)]
            row = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
            if kind == 1:
                for i in range(bpp, stride):
                    row[i] = (row[i] + row[i - bpp]) & 255
            elif kind == 2:
                row = bytearray((a + b) & 255 for a, b in zip(row, last))
            elif kind == 3:
                for i in range(stride):
                    row[i] = (row[i] + ((row[i - bpp] if i >= bpp else 0) + last[i]) // 2) & 255
            elif kind == 4:
                for i in range(stride):
                    a, b, c = row[i - bpp] if i >= bpp else 0, last[i], last[i - bpp] if i >= bpp else 0
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            self.rows.append(row)
            last = row

    def at(self, x, y):
        return tuple(self.rows[y][x * self.bpp:x * self.bpp + 3])


def read_log(path):
    """[(frame, [mobs drawn in it])]"""
    frames = []
    for line in open(path, encoding="utf-8"):
        entry = json.loads(line)
        if "frame" in entry:
            frames.append((entry, []))
        else:
            frames[-1][1].append(entry)
    return frames


dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
norm = lambda a: math.sqrt(dot(a, a))


class View:
    """The rays of the picture: a pixel's direction in the world's frame, by the velocity-addition form of the aberration formula."""

    def __init__(self, frame):
        yaw, pitch = math.radians(frame["yaw"]), math.radians(frame["pitch"])
        self.width, self.height = frame["size"]
        self.eye = frame["eye"]
        self.beta = frame.get("beta") or ([v / frame["c"] for v in frame["v"]] if frame["c"] > 0 else [0.0, 0.0, 0.0])
        self.speed = norm(self.beta)
        self.gamma = 1 / math.sqrt((1 - self.speed) * (1 + self.speed))
        self.forward = (-math.sin(yaw) * math.cos(pitch), -math.sin(pitch), math.cos(yaw) * math.cos(pitch))
        self.right = (-math.cos(yaw), 0.0, -math.sin(yaw))
        r, f = self.right, self.forward
        self.up = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
        self.tan = math.tan(math.radians(frame["fov"]) / 2)

    def seen_direction(self, px, py):
        x = (2 * px / self.width - 1) * self.tan * self.width / self.height
        y = (1 - 2 * py / self.height) * self.tan
        d = [self.forward[i] + self.right[i] * x + self.up[i] * y for i in range(3)]
        n = norm(d)
        return [v / n for v in d]

    def world_direction(self, seen):
        # The photon flies along -seen in the observer's frame; add the observer's velocity to get its flight in the world's: u = (-seen) (+) beta.
        if self.speed < 1e-12:
            return seen
        u = [-v for v in seen]
        b, g = self.beta, self.gamma
        bu = dot(b, u)
        w = [(u[i] / g + b[i] + g / (1 + g) * bu * b[i]) / (1 + bu) for i in range(3)]
        n = norm(w)
        return [-v / n for v in w]

    def doppler(self, world):  # seen / sent frequency of a source at rest in the direction `world`
        along = dot(self.beta, world)
        if along >= 0:
            return self.gamma * (1 + along)
        side = [world[i] * self.speed ** 2 - self.beta[i] * along for i in range(3)]  # (1 + b.n without cancelling)
        return self.gamma * (1 / self.gamma ** 2 + dot(side, side) / self.speed ** 2) / (1 - along)

    def pixel_of(self, point):
        """Where a point at rest in the world is seen (angle to the direction of motion by the half-angle formula)."""
        p = [point[i] - self.eye[i] for i in range(3)]
        r = norm(p)
        n = [v / r for v in p]
        if self.speed > 1e-12:
            axis = [v / self.speed for v in self.beta]
            cosine = max(-1.0, min(1.0, dot(n, axis)))
            angle = 2 * math.atan(math.sqrt((1 - self.speed) / (1 + self.speed)) * math.tan(math.acos(cosine) / 2))
            side = [n[i] - axis[i] * cosine for i in range(3)]
            s = norm(side) or 1.0
            n = [axis[i] * math.cos(angle) + side[i] / s * math.sin(angle) for i in range(3)]
        z = dot(n, self.forward)
        if z <= 0:
            return None
        return ((dot(n, self.right) / z / (self.tan * self.width / self.height) + 1) / 2 * self.width, (1 - dot(n, self.up) / z / self.tan) / 2 * self.height)


def hit_box(eye, d, lo, hi):
    """(distance, face) where the ray enters the box, or None. Faces: 0 east 1 west 2 up 3 down 4 south 5 north."""
    enter, leave, face = -1e30, 1e30, None
    for a in range(3):
        if abs(d[a]) < 1e-15:
            if not lo[a] <= eye[a] <= hi[a]:
                return None
            continue
        t0, t1 = (lo[a] - eye[a]) / d[a], (hi[a] - eye[a]) / d[a]
        side = 2 * a + 1
        if t0 > t1:
            t0, t1, side = t1, t0, 2 * a
        if t0 > enter:
            enter, face = t0, side
        leave = min(leave, t1)
    return (enter, face) if enter < leave and enter > 0 else None


# ---- colours: a spectrum for every colour, shifted, and what the eye makes of it. The rule is described in src/util/relativity.cpp; here it is written
# on its own, sum by sum, with the CIE 1931 observer as published by Wyman, Sloan and Shirley (2013) and the sRGB screen.


def planck(wavelength, kelvin):
    return (550.0 / wavelength) ** 5 / math.expm1(min(14387768.775 / (wavelength * kelvin), 700.0))


def bell(x, height, middle, left, right):
    return height * math.exp(-0.5 * ((x - middle) * (left if x < middle else right)) ** 2)


def observer(w):  # linear red, green and blue of the screen for light of one wavelength
    x = bell(w, 0.362, 442.0, 0.0624, 0.0374) + bell(w, 1.056, 599.8, 0.0264, 0.0323) + bell(w, -0.065, 501.1, 0.0490, 0.0382)
    y = bell(w, 0.821, 568.8, 0.0213, 0.0247) + bell(w, 0.286, 530.9, 0.0613, 0.0322)
    z = bell(w, 1.217, 437.0, 0.0845, 0.0278) + bell(w, 0.681, 459.0, 0.0385, 0.0725)
    return 3.2406 * x - 1.5372 * y - 0.4986 * z, -0.9689 * x + 1.8758 * y + 0.0415 * z, 0.0557 * x - 0.2040 * y + 1.0570 * z


def step(x, middle, width):
    return 1.0 / (1.0 + math.exp(-(x - middle) / width))


def surfaces(w):  # how much of the light an ideal red, green and blue surface sends back; together all of the visible, and nothing beyond it
    visible, blue, red = step(w, 388, 4) * (1 - step(w, 712, 4)), 1 - step(w, 490, 8), step(w, 590, 4)
    return red * visible, (1 - red - blue) * visible, blue * visible


EYE = [observer(w) for w in range(360, 831)]


def add_up(spectrum):
    total = [0.0, 0.0, 0.0]
    for w, sees in zip(range(360, 831), EYE):
        light = spectrum(float(w))
        for k in range(3):
            total[k] += sees[k] * light
    return total


def solve(m, b):  # three equations (Cramer)
    det = lambda a: a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0]) + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
    return [det([[b[i] if k == n else m[i][k] for k in range(3)] for i in range(3)]) / det(m) for n in range(3)]


AT_REST = [add_up(lambda w, n=n: surfaces(w)[n] * planck(w, 6500)) for n in range(3)]  # [surface][of the screen]
WHITE = [sum(AT_REST[n][k] for n in range(3)) for k in range(3)]


@functools.lru_cache(maxsize=None)
def light_seen(rgb, d, kelvin=288.0, glow=1.0):  # linear, before it is made to fit the screen
    linear = [(v / 255) ** 2.2 * WHITE[k] for k, v in enumerate(rgb)]
    much = solve([[AT_REST[n][k] for n in range(3)] for k in range(3)], linear)  # of each surface it takes to look like that at rest

    def spectrum(w):  # I(w) seen = d^5 I(w d) sent
        sent = sum(m * s for m, s in zip(much, surfaces(w * d))) * planck(w * d, 6500) + glow * planck(w * d, kelvin) / 2.16e-5
        return d ** 5 * sent

    return [v / WHITE[k] for k, v in enumerate(add_up(spectrum))]


def shift_colour(rgb, d, beaming=1.0):
    """The colour (0..255) in which a thing at 288 K is seen that is `rgb` at rest, with the Doppler factor d."""
    out = [v * d ** (5 * (beaming - 1)) for v in light_seen(tuple(rgb), d)]
    grey, least = max(0.0, 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]), min(out)
    if least < 0:
        out = [max(0.0, grey + (v - grey) * grey / (grey - least)) for v in out]
    # Bent towards the brightest the screen has, so that white with the same shift just reaches it (Reinhard's curve with a white point).
    white = max(1.0, max(v * d ** (5 * (beaming - 1)) for v in light_seen((255, 255, 255), d, 288.0, 0.0)))
    was = max(max(out), 0.0)
    out = [v * (1 + was / white ** 2) / (1 + was) for v in out]
    top = max(1.0, max(out))
    return [255 * (v / top) ** (1 / 2.2) for v in out]
