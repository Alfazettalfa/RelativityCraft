#!/usr/bin/env python3
"""Makes src/util/sky_data.cpp: what the game knows of the real sky, from measurements.

    python tools/relativity/make_sky.py <folder with the two files below>

    tsis1.csv       the sunlight outside the air, 202 to 2730 nm (TSIS-1 Hybrid Solar Reference Spectrum, Coddington et al. 2021, LASP / NASA / NOAA):
                    https://lasp.colorado.edu/lisird/latis/dap/tsis1_hsrs_p1nm.csv?&wavelength>=202&wavelength<=2731
    relabbdr.tab    how much of it lunar soil sends back, 300 to 2550 nm (Apollo 16 soil 62231, RELAB at Brown University, NASA PDS):
                    in https://pds-geosciences.wustl.edu/lunar/mk88-l-120cvf-3-rdr-120color-v1/mkls0001.zip
"""
import pathlib
import sys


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

}}  // namespace falcon::realsky
""", encoding="utf-8", newline="\n")
    print(f"{len(sunlight)} steps of sunlight, {out.stat().st_size} bytes")


main()
