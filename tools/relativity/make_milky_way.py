#!/usr/bin/env python3
"""Makes resources/milky_way.bin: the light of the night sky as it is measured, from the ultraviolet to the far infrared, and the stars down to magnitude 8.

    python tools/relativity/make_milky_way.py <folder with the files below>          (numpy, scipy and Pillow)

    milkyway_2020_8k_gal.exr  where the light comes from, 2.6 minutes of arc fine: 1.7 billion stars, those of the Hipparcos and Tycho catalogues (to magnitude 11.5) left out.
                              Deep Star Maps 2020, NASA/Goddard Space Flight Center Scientific Visualization Studio, Ernie Wright. Gaia DR2: ESA/Gaia/DPAC (CC BY-NC 3.0 IGO).
                              https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004800/a004851/milkyway_2020_8k_gal.exr
    i_lambda.fits, j_lambda.tsv  how bright it is at 99 wavelengths from 0.1 to 4.2 um, all stars and what the dust scatters of their light, a degree fine: Bianchi 2024, A&A 691, A330.
                              VizieR J/A+A/691/A330: asu-binfits?-source=J/A+A/691/A330/i_lambda&-out.all&-out.max=unlimited, and the same of j_lambda with asu-tsv
    lambda_sfd_ebv.fits       the cold dust: Schlegel, Finkbeiner and Davis 1998, from NASA's LAMBDA, https://lambda.gsfc.nasa.gov/data/foregrounds/SFD/lambda_sfd_ebv.fits
    hip8.tsv                  the stars: The Hipparcos Catalogue, ESA 1997. VizieR: asu-tsv?-source=I/239/hip_main&Vmag=<8&-out=HIP,RAICRS,DEICRS,Vmag,B-V&-out.max=unlimited

What comes out is read by src/util/real_sky.cpp. Numbers are little-endian:
    "MWY2", how many pictures (u32) and how long each is (u32)
    how many wavelengths (u32), the first in um (f32), how many to the octave (f32), and that many times five f32: the spectra of four mixtures of starlight, each with a mean over what the eye
        sees of 1 W / m^3 / sr, and that of dust with 1 MJy / sr at 100 um
    how many stars (u32) and four u16 each, the brightest first: right ascension (65536 to the turn), declination (0 to 65535 from pole to pole), hundredths of a magnitude over -2, kelvin
    the pictures (JPEG), over the galaxy's longitude (from -180 degrees, growing) and latitude (from -90):
        eight strips, one above the other, 8192 x 4096 together: the light of the stars, (W / m^3 / sr / MOST) to the power 1/3
        1024 x 512, red, green and blue: how much of it has the first, the second and the third spectrum (the fourth has the rest)
        1024 x 512, grey: the dust, log2(MJy / sr at 100 um / DUST_FROM) / DUST_OCTAVES
"""
import io
import itertools
import pathlib
import struct
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pixels  # noqa: E402  (what an eye sees of a spectrum)

MOST, DUST_FROM, DUST_OCTAVES = 80.0, 0.1, 16.0
QUALITY = [70, 74, 80, 90, 90, 80, 74, 70]  # of the strips, from pole to pole: the band is what one looks at, and the lines near the poles are drawn out wide
MAP_SCALE = 80.0       # W / m^3 / sr at 0.55 um for a 1 in NASA's map: by omega Centauri and M4, whose magnitudes are known, and by how much light stars fainter than 11.5 give
DUST_PER_REDDENING = 1.0 / 0.0184  # MJy / sr at 100 um for one magnitude E(B-V) (Schlegel et al.; Planck 2013 XI gives 49 for its mean dust of 19.4 K)
# Dust, I_nu next to that at 100 um (Arendt et al. 1998, table 4). Longer waves: a black body of 19.4 K times nu^1.6 (Planck intermediate results XLVIII).
DUST = {3.5: 0.00183, 4.9: 0.00291, 12.0: 0.0462, 25.0: 0.0480, 60.0: 0.171, 100.0: 1.0, 140.0: 1.696, 240.0: 1.297}
WAVES, FIRST, PER_OCTAVE = 214, 0.1, 16.0
PIXELS = 49152         # of i_lambda


def read_exr(path):
    """Half floats B, G, R in blocks of 16 lines (ZIP): that is all this map uses of the format. Gives R, G, B."""
    data = path.read_bytes()
    if data[:4] != b"\x76\x2f\x31\x01":
        sys.exit(f"{path} is no EXR picture")
    at, head = 8, {}
    while data[at]:
        name_end = data.index(b"\0", at)
        type_end = data.index(b"\0", name_end + 1)
        size = struct.unpack("<i", data[type_end + 1:type_end + 5])[0]
        head[data[at:name_end].decode()] = data[type_end + 5:type_end + 5 + size]
        at = type_end + 5 + size
    left, top, right, bottom = struct.unpack("<4i", head["dataWindow"])
    width, height = right - left + 1, bottom - top + 1
    if head["compression"] != b"\x03":
        sys.exit("not the kind of EXR this reads")
    where = struct.unpack(f"<{(height + 15) // 16}Q", data[at + 1:at + 1 + 8 * ((height + 15) // 16)])
    out = np.zeros((height, 3, width), np.uint16)

    def block(start):
        y, size = struct.unpack("<ii", data[start:start + 8])
        lines = min(16, bottom + 1 - y)
        full, raw = lines * 3 * width * 2, data[start + 8:start + 8 + size]
        if size < full:
            steps = np.frombuffer(zlib.decompress(raw), np.uint8).astype(np.int64)
            steps[1:] -= 128
            mixed = (np.cumsum(steps) & 255).astype(np.uint8)
            raw = np.empty(full, np.uint8)
            raw[0::2], raw[1::2] = mixed[:(full + 1) // 2], mixed[(full + 1) // 2:]
            raw = raw.tobytes()
        out[y - top:y - top + lines] = np.frombuffer(raw, "<u2").reshape(lines, 3, width)

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(block, where))
    return out.view(np.float16)[:, ::-1].transpose(0, 2, 1).astype(np.float32)


def read_fits(path):
    """The first binary table with single numbers in its columns, as {name: values}."""
    data, at = path.read_bytes(), 0
    while at < len(data):
        head, last = {}, False
        while not last:
            for i in range(0, 2880, 80):
                card = data[at + i:at + i + 80].decode("latin-1")
                last = last or card[:8] == "END     "
                if card[8:10] == "= ":
                    head.setdefault(card[:8].strip(), card[10:].split("/")[0].strip().strip("'").strip())
            at += 2880
        size = abs(int(head["BITPIX"])) // 8 * int(np.prod([int(head[f"NAXIS{i + 1}"]) for i in range(int(head["NAXIS"]))])) if int(head["NAXIS"]) else 0
        if head.get("XTENSION") == "BINTABLE":
            kinds = {"E": ">f4", "J": ">i4"}
            form = np.dtype([(head[f"TTYPE{i + 1}"], kinds[head[f"TFORM{i + 1}"][-1]]) for i in range(int(head["TFIELDS"]))])
            return np.frombuffer(data[at:at + size], form, int(head["NAXIS2"]))
        at += (size + 2879) // 2880 * 2880
    sys.exit(f"{path} has no table")


def read_tsv(path):
    return [line.rstrip("\n").split("\t") for line in path.read_text().splitlines() if line[:1] != "#" and line.split("\t")[0].strip().isdigit()]


def vector(longitude, latitude):
    return np.stack([np.cos(latitude) * np.cos(longitude), np.cos(latitude) * np.sin(longitude), np.sin(latitude)], -1)


def healpix(side):
    """The middles of the pixels of a HEALPix map in nested order (Gorski et al. 2005)."""
    pixel = np.arange(12 * side * side)
    face, inside = pixel // side ** 2, pixel % side ** 2
    x, y = np.zeros_like(inside), np.zeros_like(inside)
    for bit in range(13):
        x |= ((inside >> (2 * bit)) & 1) << bit
        y |= ((inside >> (2 * bit + 1)) & 1) << bit
    ring = np.repeat([2, 3, 4], 4)[face] * side - x - y - 1
    north, south = ring < side, ring > 3 * side
    many = np.where(north, ring, np.where(south, 4 * side - ring, side))
    z = np.where(north, 1 - many ** 2 / (3 * side ** 2), np.where(south, many ** 2 / (3 * side ** 2) - 1, (2 * side - ring) * 2 / (3 * side)))
    shift = np.where(north | south, 0, (ring - side) & 1)
    along = (np.array([1, 3, 5, 7, 0, 2, 4, 6, 1, 3, 5, 7])[face] * many + x - y + 1 + shift) // 2
    along = np.where(along > 4 * many, along - 4 * many, np.where(along < 1, along + 4 * many, along))
    turn = (along - (shift + 1) * 0.5) * np.pi / 2 / many
    return np.stack([np.sqrt(1 - z * z) * np.cos(turn), np.sqrt(1 - z * z) * np.sin(turn), z], -1)


def grid(width, height):
    latitude, longitude = np.meshgrid(((np.arange(height) + 0.5) / height - 0.5) * np.pi, ((np.arange(width) + 0.5) / width - 0.5) * 2 * np.pi, indexing="ij")
    return vector(longitude, latitude).reshape(-1, 3)


def mean_of(picture, n):
    return picture.reshape(picture.shape[0] // n, n, picture.shape[1] // n, n, *picture.shape[2:]).mean((1, 3))


def smooth(picture, sigma):
    """Round the longitude it goes on, at the poles it stops."""
    reach = int(3 * sigma + 1)
    bell = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    bell /= bell.sum()
    wide = np.concatenate([picture[:, -reach:], picture, picture[:, :reach]], 1)
    picture = sum(b * wide[:, i:i + picture.shape[1]] for i, b in enumerate(bell))
    tall = np.concatenate([picture[:1]] * reach + [picture] + [picture[-1:]] * reach, 0)
    return sum(b * tall[i:i + picture.shape[0]] for i, b in enumerate(bell))


def larger(picture, times):
    """Between the middles of the places on a straight line."""
    height, width = picture.shape[:2]
    x, y = (np.arange(width * times) + 0.5) / times - 0.5, np.clip((np.arange(height * times) + 0.5) / times - 0.5, 0, height - 1)
    x0, y0 = np.floor(x).astype(int), np.minimum(np.floor(y).astype(int), height - 2)
    fx, fy = (x - x0).reshape(1, -1, *[1] * (picture.ndim - 2)), (y - y0).reshape(-1, 1, *[1] * (picture.ndim - 2))
    rows = picture[:, x0 % width] * (1 - fx) + picture[:, (x0 + 1) % width] * fx
    return rows[y0] * (1 - fy) + rows[y0 + 1] * fy


def planck(um, kelvin):
    return um ** -5.0 / np.expm1(np.minimum(14387.769 / (um * kelvin), 600.0))


def kelvin_of(colour):
    kelvins = np.geomspace(2000.0, 50000.0, 300)  # (a cooler one is redder than a screen can show)
    bodies = [np.array(pixels.add_up(lambda w, t=t: pixels.planck(w, t))) / np.array(pixels.WHITE) for t in kelvins]
    ratio = np.array([np.log(c[2] / c[0]) for c in bodies])  # (blue to red grows with the temperature)
    return np.interp(np.log(np.maximum(colour[..., 2], 1e-7) / np.maximum(colour[..., 0], 1e-7)), ratio, kelvins)


def weights_of(spectra, basis):
    """Least squares with no weight under 0: whichever of the basis may be left out is tried."""
    best, out = np.full(len(spectra), np.inf), np.zeros((len(spectra), len(basis)))
    for n in range(1, len(basis) + 1):
        for some in itertools.combinations(range(len(basis)), n):
            found = spectra @ np.linalg.pinv(basis[list(some)])
            off = ((spectra - found @ basis[list(some)]) ** 2).sum(1)
            better = (found >= -1e-9).all(1) & (off < best)
            best[better] = off[better]
            out[better] = 0.0
            out[np.ix_(better, some)] = found[better]
    return out


def few_spectra(shapes, strength, count):
    """Non-negative factorisation (Lee and Seung): the few spectra that all the others are mixtures of."""
    random = np.random.default_rng(1)
    pick = random.choice(len(shapes), 9000, False)
    weight = strength[pick][:, None]
    share, basis, wanted = random.random((9000, count)) + 0.1, shapes[random.choice(len(shapes), count, False)] + 0.01, shapes[pick] * weight
    for step in range(800):
        heavy = share * weight
        basis *= (heavy.T @ wanted) / (heavy.T @ (heavy @ basis) + 1e-12)
        share *= (wanted @ basis.T) / ((share * weight) @ (basis @ basis.T) + 1e-12)
        if step % 50 == 0:
            most = basis.max(1)
            basis, share = basis / most[:, None], share * most
    return basis


def jpeg(values, quality):
    out = io.BytesIO()
    Image.fromarray((np.clip(values, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)).save(out, "JPEG", quality=quality, optimize=True, subsampling=0)
    return out.getvalue()


def main():
    folder = pathlib.Path(sys.argv[1])
    waves = np.array([float(r[1]) for r in read_tsv(folder / "j_lambda.tsv")])
    table = read_fits(folder / "i_lambda.fits")
    measured = np.stack([table[f"I{i + 1:02d}"].astype(float) for i in range(len(waves))], 1)
    # What an eye makes of a spectrum: its mean over the green, by the luminosity of each wave.
    seen = np.arange(380.0, 781.0, 5.0)
    luminosity = np.array([np.dot(pixels.observer(w), (0.2126, 0.7152, 0.0722)) for w in seen])
    brightness = np.array([np.interp(seen / 1000.0, waves, row) for row in np.eye(len(waves))]) @ (luminosity / luminosity.sum())

    pole, middle = vector(*np.radians((192.85948, 27.12825))), vector(*np.radians((266.40499, -28.93617)))
    to_galaxy = np.stack([middle, np.cross(pole, middle), pole])
    places = healpix(64) @ to_galaxy.T  # (the map is a celestial one)
    tree = cKDTree(places)

    # The stars that are drawn one by one come off it: black bodies of the temperature their colour tells (Ballesteros 2012).
    stars = np.array([[float(v) if v.strip() else 0.6 for v in r[1:5]] for r in read_tsv(folder / "hip8.tsv")])
    stars = stars[np.argsort(stars[:, 2], kind="stable")]
    kelvin = np.clip(4600.0 * (1.0 / (0.92 * stars[:, 3] + 1.7) + 1.0 / (0.92 * stars[:, 3] + 0.62)), 2000.0, 40000.0)
    spots = 3.63e-2 * 10 ** (-0.4 * stars[:, 2])[:, None] * planck(waves[None], kelvin[:, None]) / planck(0.55, kelvin)[:, None] / (4 * np.pi / PIXELS)
    rest = measured.copy()
    np.subtract.at(rest, tree.query(vector(np.radians(stars[:, 0]), np.radians(stars[:, 1])) @ to_galaxy.T)[1], spots)
    # Single stars that are left would be spots a degree wide: each place gets the median of the 13 around it, which are 2 degrees across. What is finer comes from the other map.
    calm = np.maximum(np.median(rest[tree.query(places, 13)[1]], 1), 1e-4)
    calm_light = calm @ brightness
    shapes = calm / calm_light[:, None]
    usual = shapes.mean(0)
    basis = few_spectra(shapes / usual, np.clip(calm_light / np.median(calm_light), 0.3, 5.0), 4) * usual
    basis /= (basis @ brightness)[:, None]
    basis = basis[np.argsort(basis[:, 10])]

    # The fine map: how much light comes from there. Where the coarse one has more, that is the stars of magnitude 8 to 11.5 and the light that dust scatters: it is added smoothly.
    sky = read_exr(folder / "milkyway_2020_8k_gal.exr")[::-1, ::-1]  # (there the longitude grows to the left and north is on top)
    light = sky @ np.array([0.2126, 0.7152, 0.0722], np.float32) * MAP_SCALE
    quarter = mean_of(light, 4)
    near = tree.query(grid(quarter.shape[1], quarter.shape[0]), workers=-1)[1]
    area = np.repeat(np.cos(((np.arange(quarter.shape[0]) + 0.5) / quarter.shape[0] - 0.5) * np.pi), quarter.shape[1])
    fine_there = np.bincount(near, quarter.ravel() * area, PIXELS) / np.bincount(near, area, PIXELS)
    fine_there = np.median(fine_there[tree.query(places, 13)[1]], 1)
    more = np.maximum(calm_light - fine_there, 0.1 * calm_light)
    distance, some = tree.query(grid(256, 128), 6, workers=-1)
    pull = np.exp(-0.5 * (distance / np.radians(0.8)) ** 2) + 1e-9
    pull /= pull.sum(1, keepdims=True)
    on_grid = lambda v: smooth((v[some] * pull.reshape(*pull.shape, *[1] * (v.ndim - 1))).sum(1).reshape(128, 256, *v.shape[1:]), 0.7)
    more_grid, calm_grid = on_grid(more), on_grid(calm)
    # Far from the band there is little of it, and what is left of single stars would look like fog: there it is smoothed over 5 degrees.
    far = np.clip((abs(((np.arange(128) + 0.5) / 128 - 0.5) * 180.0) - 6.0) / 12.0, 0.0, 1.0)[:, None]
    more_grid = more_grid * (1.0 - far) + smooth(more_grid, 3.5) * far

    # The fine map's own colours, a third of a degree fine: how much more or less dust is in the way there than around it. (A quarter of its stars were measured without a colour, the faintest
    # ones behind the thickest dust, and the map has those white. So towards the inner galaxy the light within 2 degrees of the plane is taken to be no hotter than at both sides of that.)
    coarse = mean_of(sky, 8)
    warmth = kelvin_of(np.stack([smooth(coarse[..., i], 1.2) for i in range(3)], -1))
    rows, columns = warmth.shape
    b, l = ((np.arange(rows) + 0.5) / rows - 0.5) * 180.0, ((np.arange(columns) + 0.5) / columns - 0.5) * 360.0
    broad = smooth(warmth, 3.0)
    part = np.clip((b + 2.2) / 4.4, 0.0, 1.0)[:, None]
    beside = broad[np.argmin(abs(b + 2.2))] * (1.0 - part) + broad[np.argmin(abs(b - 2.2))] * part
    much = np.clip((2.2 - abs(b)) / 0.5, 0.0, 1.0)[:, None] * np.clip((60.0 - abs(l)) / 10.0, 0.0, 1.0)[None, :]
    warmth = warmth * (1.0 - much) + np.minimum(warmth, beside) * much
    fine_light, more_light = mean_of(light, 8), larger(more_grid, 4)
    veil = (1.0 / warmth - smooth(1.0 / warmth, 5.0)) * 14387.769 / 0.55 * fine_light / (fine_light + more_light)
    veil = np.clip(veil, -0.6, 2.5)
    # Every place: the measured spectrum, a little more or less of it lost in dust, told as a mixture of the four.
    share = np.zeros((rows, columns, 4))
    thinning = np.minimum(0.55 / waves, 3.0)
    for i in range(0, rows, 32):
        spectra = larger(calm_grid[max(0, i // 4 - 1):i // 4 + 9], 4)
        spectra = spectra[i - 4 * max(0, i // 4 - 1):][:32] * np.exp(-veil[i:i + 32, :, None] * thinning)
        spectra = spectra.reshape(-1, len(waves))
        found = weights_of(spectra / usual, basis / usual)
        share[i:i + 32] = (found / found.sum(1, keepdims=True)).reshape(-1, columns, 4)

    dust_map = read_fits(folder / "lambda_sfd_ebv.fits")["TEMPERATURE"].astype(float)
    dust_near = healpix(512)
    cell = (np.minimum(((np.arcsin(dust_near[:, 2]) / np.pi + 0.5) * rows).astype(int), rows - 1) * columns
            + np.minimum(((np.arctan2(dust_near[:, 1], dust_near[:, 0]) / (2 * np.pi) + 0.5) * columns).astype(int), columns - 1))
    held = np.bincount(cell, None, rows * columns)
    dust = np.bincount(cell, dust_map, rows * columns) / np.maximum(held, 1)
    empty = np.flatnonzero(held == 0)
    dust[empty] = dust_map[cKDTree(dust_near).query(grid(columns, rows)[empty], workers=-1)[1]]
    dust = dust.reshape(rows, columns) * DUST_PER_REDDENING

    # The spectra on one scale of wavelengths. Past the last measured one starlight goes on as that of hot bodies does; the hydrogen between the stars lets nothing through under 0.0912 um.
    scale = FIRST * 2.0 ** (np.arange(WAVES) / PER_OCTAVE)
    starlight = [np.where(scale <= waves[-1], np.exp(np.interp(np.log(scale), np.log(waves), np.log(np.maximum(s, 1e-9)))), s[-1] * (waves[-1] / scale) ** 4) for s in basis]
    at = np.array(sorted(DUST))
    glow = np.exp(np.interp(np.log(scale), np.log(at), np.log([DUST[a] for a in at])))
    glow = np.where(scale < at[0], glow * (scale / at[0]) ** 6, glow)
    glow = np.where(scale > at[-1], DUST[at[-1]] * (scale / at[-1]) ** 2 * (planck(scale, 19.4) / planck(at[-1], 19.4)) * (at[-1] / scale) ** 1.6, glow) * (scale >= 1.0)
    glow *= 1e-20 * 2.99792458e8 / (scale * 1e-6) ** 2  # (from I_nu in MJy / sr to I_lambda in W / m^3 / sr)

    whole = light + larger(more_grid, light.shape[0] // 128).astype(np.float32)
    height = whole.shape[0] // len(QUALITY)
    parts = [jpeg(np.cbrt(whole[i * height:(i + 1) * height] / MOST), q) for i, q in enumerate(QUALITY)]
    parts.append(jpeg(share[..., :3], 90))
    parts.append(jpeg(np.log2(np.maximum(dust, DUST_FROM) / DUST_FROM) / DUST_OCTAVES, 90))
    catalogue = np.stack([np.round(stars[:, 0] / 360.0 * 65536) % 65536, np.round((stars[:, 1] + 90.0) / 180.0 * 65535), np.round((stars[:, 2] + 2.0) * 100.0), np.round(kelvin)], -1)
    out = pathlib.Path(__file__).resolve().parents[2] / "resources/milky_way.bin"
    out.write_bytes(b"MWY2" + struct.pack(f"<{1 + len(parts)}I", len(parts), *map(len, parts)) + struct.pack("<Iff", WAVES, FIRST, PER_OCTAVE)
                    + np.array([*starlight, glow], "<f4").tobytes() + struct.pack("<I", len(stars)) + catalogue.astype("<u2").tobytes() + b"".join(parts))
    turn = np.cos(b / 180 * np.pi)
    mean = lambda v: float((v.mean(1) * turn).sum() / turn.sum())
    print(f"{out.stat().st_size} bytes: {[len(p) for p in parts]}, {len(stars)} stars")
    print(f"mean light {mean(mean_of(whole, 8)):.3f} W/m^3/sr, measured without the stars that are drawn {(rest @ brightness).mean():.3f}; with them {(measured @ brightness).mean():.3f}")
    print(f"brightest part {np.percentile(mean_of(whole, 8), 99.75):.1f}, poles {mean_of(whole, 8)[-40:].mean():.2f} and {mean_of(whole, 8)[:40].mean():.2f}; dust from {dust.min():.2f} to {dust.max():.0f} MJy/sr")


main()
