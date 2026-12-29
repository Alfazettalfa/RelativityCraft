#!/usr/bin/env python3
"""Makes src/util/sky_data.cpp: what the game knows of the real sky, from measurements.

    python tools/relativity/make_sky.py <folder with the three files below>

    tsis1.csv       the sunlight outside the air, 202 to 2730 nm (TSIS-1 Hybrid Solar Reference Spectrum, Coddington et al. 2021, LASP / NASA / NOAA):
                    https://lasp.colorado.edu/lisird/latis/dap/tsis1_hsrs_p1nm.csv?&wavelength>=202&wavelength<=2731
    relabbdr.tab    how much of it lunar soil sends back, 300 to 2550 nm (Apollo 16 soil 62231, RELAB at Brown University, NASA PDS):
                    in https://pds-geosciences.wustl.edu/lunar/mk88-l-120cvf-3-rdr-120color-v1/mkls0001.zip
    bsc5.dat.gz     the stars that can be seen without a telescope (Yale Bright Star Catalogue, 5th edition, Hoffleit and Warren 1991):
                    http://tdc-www.harvard.edu/catalogs/bsc5.dat.gz
"""
import gzip
import math
import pathlib
import sys

FAINTEST = 6.3


def mean(rows, low, high):
    inside = [v for w, v in rows if low <= w < high]
    return sum(inside) / len(inside)


def line_wrapped(numbers, form, per_line=16):
    text = [form(n) for n in numbers]
    return ",\n    ".join(", ".join(text[i:i + per_line]) for i in range(0, len(text), per_line))


def main():
    folder = pathlib.Path(sys.argv[1])
    sun = [tuple(map(float, line.split(",")[:2])) for line in (folder / "tsis1.csv").read_text().splitlines()[1:] if line]
    soil = [tuple(map(float, line.split(","))) for line in (folder / "relabbdr.tab").read_text().splitlines() if line.strip()]
    # 5 nm steps, each the mean of what was measured there
    sunlight = [mean(sun, w - 2.5, w + 2.5) for w in range(205, 2726, 5)]
    steps = list(range(300, 2551, 25))
    moon = [mean(soil, w - 12.5, w + 12.5) for w in steps]
    stars = []
    for line in gzip.open(folder / "bsc5.dat.gz", "rt", encoding="latin-1"):
        try:
            hours, minutes, seconds = int(line[75:77]), int(line[77:79]), float(line[79:83])
            sign, degrees, arcmin, arcsec = line[83], int(line[84:86]), int(line[86:88]), int(line[88:90])
            magnitude = float(line[102:107])
        except ValueError:
            continue  # (a nova or a cluster that was given a number)
        if magnitude > FAINTEST:
            continue
        try:
            colour = float(line[109:114])
        except ValueError:
            colour = {"O": -0.3, "B": -0.15, "A": 0.1, "F": 0.4, "G": 0.7, "K": 1.2, "M": 1.6}.get(line[129:130], 0.6)
        # Ballesteros 2012: the temperature of the black body with that colour (B - V)
        kelvin = 4600.0 * (1.0 / (0.92 * colour + 1.7) + 1.0 / (0.92 * colour + 0.62))
        right = (hours + minutes / 60 + seconds / 3600) / 24
        up = (degrees + arcmin / 60 + arcsec / 3600) * (-1 if sign == "-" else 1)
        stars.append((magnitude, round(right * 65536) % 65536, round((up + 90) / 180 * 65535), round((magnitude + 2) * 100), round(min(kelvin, 40000.0))))
    stars.sort()
    flat = [v for star in stars for v in star[1:]]
    out = pathlib.Path(__file__).resolve().parents[2] / "src/util/sky_data.cpp"
    out.write_text(f"""// Made by tools/relativity/make_sky.py from published measurements (the sources are named there). Not to be edited by hand.
#include "falcon/util/real_sky.hpp"

namespace falcon::realsky {{

// The sunlight outside the air, W / m^2 / nm, from {205} nm in steps of 5.
const std::vector<float>& measuredSunlight() {{
    static const std::vector<float> table = {{
    {line_wrapped(sunlight, lambda v: f"{v:.4g}f")}}};
    return table;
}}

// How much of it lunar soil sends back, from 300 nm in steps of 25.
const std::vector<float>& measuredMoon() {{
    static const std::vector<float> table = {{
    {line_wrapped(moon, lambda v: f"{v:.4f}f")}}};
    return table;
}}

// The {len(stars)} stars brighter than magnitude {FAINTEST}, the brightest first: right ascension (65536 to the turn), declination (0 to 65535 from pole to pole), hundredths of a magnitude
// over -2, kelvin.
const std::vector<unsigned short>& brightStars() {{
    static const std::vector<unsigned short> table = {{
    {line_wrapped(flat, str, 32)}}};
    return table;
}}

}}  // namespace falcon::realsky
""", encoding="utf-8", newline="\n")
    print(f"{len(stars)} stars, {len(sunlight)} steps of sunlight, {out.stat().st_size} bytes; the brightest: {stars[:3]}")


main()
