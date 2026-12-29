"""Pictures as rows of (r, g, b, a), read from and written to PNG files with the standard library alone."""
import concurrent.futures
import hashlib
import json
import os
import pathlib
import struct
import zlib


class Image:
    def __init__(self, width, height, fill=(0, 0, 0, 0), rows=None):
        self.width, self.height = width, height
        self.rows = rows if rows is not None else [[fill] * width for _ in range(height)]

    def at(self, x, y):
        return self.rows[y][x] if 0 <= x < self.width and 0 <= y < self.height else (0, 0, 0, 0)

    def cut(self, x, y, w, h):
        return Image(w, h, rows=[[self.at(x + i, y + j) for i in range(w)] for j in range(h)])

    def paste(self, other, x, y):  # (over what is there)
        for j, row in enumerate(other.rows):
            for i, p in enumerate(row):
                if 0 <= x + i < self.width and 0 <= y + j < self.height and p[3]:
                    if p[3] == 255:
                        self.rows[y + j][x + i] = p
                    else:
                        q, a = self.rows[y + j][x + i], p[3] / 255
                        out = a + q[3] / 255 * (1 - a)
                        self.rows[y + j][x + i] = (*(round((p[k] * a + q[k] * q[3] / 255 * (1 - a)) / out) for k in range(3)), round(out * 255))
        return self

    def map(self, change):  # change(r, g, b, a) -> the same
        return Image(self.width, self.height, rows=[[tuple(change(*p)) for p in row] for row in self.rows])

    def remade(self, w, h, source):  # source(x, y) -> (x, y) in this picture
        return Image(w, h, rows=[[self.at(*source(x, y)) for x in range(w)] for y in range(h)])

    def scaled(self, w, h):
        return self.remade(w, h, lambda x, y: ((2 * x + 1) * self.width // (2 * w), (2 * y + 1) * self.height // (2 * h)))

    def tinted(self, r, g, b):
        return self.map(lambda x, y, z, a: (x * r // 255, y * g // 255, z * b // 255, a))

    def empty(self):
        return all(p[3] == 0 for row in self.rows for p in row)

    def save(self, path):
        raw = b"".join(b"\0" + bytes(v for p in row for v in p) for row in self.rows)
        chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        KEPT[pathlib.Path(path)] = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.width, self.height, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


KEPT = {}  # every file that was made, by its path: they are written in one go at the end (write_kept)


def write_kept(root):
    """Writes the files that are not there yet or changed, many at a time, and takes away the ones of an earlier run that are not made any more."""
    root = pathlib.Path(root)
    note, new = root / ".made.json", {p.relative_to(root).as_posix(): hashlib.sha1(data).hexdigest() for p, data in KEPT.items()}
    old = json.loads(note.read_text(encoding="utf-8")) if note.exists() else {}
    for folder in sorted({p.parent for p in KEPT}):
        folder.mkdir(parents=True, exist_ok=True)
    there = {}  # (what the folders say of their files: asking for each of thousands takes most of a minute)
    folders = [str(root)]
    while folders:
        with os.scandir(folders.pop()) as entries:
            for e in entries:
                if e.is_dir():
                    folders.append(e.path)
                else:
                    there[pathlib.Path(e.path)] = e.stat().st_size

    def write(item):
        path, data = item
        name = path.relative_to(root).as_posix()
        if old.get(name) != new[name] or there.get(path) != len(data):
            path.write_bytes(data)
            return 1
        return 0

    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        written = sum(pool.map(write, KEPT.items()))
    for name in old.keys() - new.keys():
        (root / name).unlink(missing_ok=True)
    note.write_text(json.dumps(new, sort_keys=True), encoding="utf-8")
    return written


def read(path):
    data = KEPT.get(pathlib.Path(path)) or pathlib.Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is no PNG")
    at, body, palette, clear = 8, b"", b"", b""
    while at + 8 <= len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        part = data[at + 8:at + 8 + size]
        if kind == b"IHDR":
            width, height, depth, colour, _, _, interlaced = struct.unpack(">IIBBBBB", part)
            if interlaced or width > 4096 or height > 65536:
                raise ValueError(f"{path}: interlaced, or too large")
        elif kind == b"PLTE":
            palette = part
        elif kind == b"tRNS":
            clear = part
        elif kind == b"IDAT":
            body += part
        at += 12 + size
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    stride, step = (width * channels * depth + 7) // 8, max(1, channels * depth // 8)
    raw, rows, last = zlib.decompress(body), [], bytearray(stride)
    for y in range(height):
        kind, row = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = row[i - step] if i >= step else 0
            if kind == 1:
                row[i] = (row[i] + a) & 255
            elif kind == 2:
                row[i] = (row[i] + last[i]) & 255
            elif kind == 3:
                row[i] = (row[i] + (a + last[i]) // 2) & 255
            elif kind == 4:
                b, c = last[i], last[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        last = row
        if depth == 16:
            values = row[::2]
        elif depth == 8:
            values = row
        else:
            values = [(row[i * depth // 8] >> (8 - depth - i * depth % 8)) & ((1 << depth) - 1) for i in range(width * channels)]
        out = []
        for x in range(width):
            v = values[x * channels:(x + 1) * channels]
            if colour == 3:
                k = v[0]
                out.append((*palette[3 * k:3 * k + 3], clear[k] if k < len(clear) else 255))
            elif colour in (0, 4):
                grey = v[0] * 255 // ((1 << min(depth, 8)) - 1)
                key = clear and depth <= 8 and struct.unpack(">H", clear[:2])[0] == v[0]
                out.append((grey, grey, grey, v[1] if colour == 4 else 0 if key else 255))
            else:
                key = colour == 2 and clear and depth == 8 and struct.unpack(">HHH", clear[:6]) == tuple(v[:3])
                out.append((v[0], v[1], v[2], v[3] if colour == 6 else 0 if key else 255))
        rows.append(out)
    return Image(width, height, rows=rows)
