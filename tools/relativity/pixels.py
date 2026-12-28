"""PNG reading and the relativity of a picture, worked out per pixel and apart from the game's code (standard library only)."""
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
        self.beta = [v / frame["c"] for v in frame["v"]] if frame["c"] > 0 else [0.0, 0.0, 0.0]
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


WAVES = (612.0, 549.0, 465.0)


def planck(wavelength, kelvin):
    return wavelength ** -5 / math.expm1(14387768.775 / (wavelength * kelvin))


def between(x, a, b):  # 0 at a, 1 at b, smooth
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def reflectance(c, w):
    """How much of the light of wavelength w (nm) a surface sends back whose red, green and blue are c: see "the colour model" of src/util/relativity.cpp."""
    red, green, blue = c
    if WAVES[2] <= w <= WAVES[0]:
        a, b = (1, 0) if w >= WAVES[1] else (2, 1)
        return c[a] + (c[b] - c[a]) * (w - WAVES[a]) / (WAVES[b] - WAVES[a])
    if w < WAVES[2]:  # towards ultraviolet only snowy whites stay bright
        snow = max(0.0, min(1.0, (min(c) - 0.6) / 0.3))
        dark = snow * blue + (1 - snow) * min(0.05, blue)
        return dark + between(w, 320, 400) * (blue - dark)
    leaf = max(0.0, min(1.0, 2.5 * (green - max(red, blue)) / max(green, 1e-4)))  # the red edge of plants
    v = red + leaf * between(w, 680, 750) * (max(red, 0.5) - red)
    return v + between(w, 1300, 3000) * (min(v, 0.08) - v)


def shift_colour(rgb, d, beaming=1.0):
    """The seen colour (0..255) of a surface in daylight that is `rgb` at rest: a black body of 6500 K (without what ozone takes) on its reflectance, and the
    glow of the surface itself at 288 K, both seen with the Doppler factor d. I(w) transforms as I_seen(w) = d^5 I_sent(w d)."""
    linear = [(v / 255) ** 2.2 for v in rgb]
    out = []
    for w in WAVES:
        body, white = reflectance(linear, w * d), planck(w, 6500)
        sun = d ** 5 * planck(w * d, 6500) / white * between(w * d, 290, 330)
        glow = d ** 5 * planck(w * d, 288) / white * 1e5 if w * d * 288 > 14387768.775 / 600 else 0.0
        out.append(body * sun + (1 - body) * glow)
    scale = (d ** 5 * planck(WAVES[1] * d, 6500) / planck(WAVES[1], 6500)) ** (beaming - 1)
    out = [v * scale for v in out]
    top = max(out)
    if top > 1:
        out = [v / top for v in out]
    return [255 * v ** (1 / 2.2) for v in out]
