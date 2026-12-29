#!/usr/bin/env python3
"""Fetches what make_game.py works with, and checks that it is the very same as when the script was written.

    python tools/relativity/get_sources.py <folder>        -> <folder>/pack, <folder>/tables

  pack    Pixel Perfection Community Edition (https://github.com/Athemis/PixelPerfectionCE), by XSSheep and its contributors, CC BY-SA 4.0
  tables  falcon-data-26.3.zip of Falcon's release 1.2.0: names, numbers and boxes, taken from Minecraft. They are used here and not handed on.

What is there already and right is not fetched again. Python 3.9+, standard library only.
"""
import hashlib
import pathlib
import shutil
import sys
import urllib.request
import zipfile

COMMIT = "28e38cab7c1f03f86364ef704f705bebcc13cb3d"
SOURCES = {
    # name: (address, folder inside the zip that is taken off, what digest() must say)
    "pack": (f"https://codeload.github.com/Athemis/PixelPerfectionCE/zip/{COMMIT}", f"PixelPerfectionCE-{COMMIT}/", "814de321a3c7e0e16344db4150749a4b447392ae594143c00731a7662dd9ef53"),
    "tables": ("https://github.com/itarqos5/Falcon/releases/download/v1.2.0/falcon-data-26.3.zip", "", "fba478e06ae4cc1234e777c234939313069f6eebdfd90a8a5d898b45eb1ce650"),
}


def wanted(name, path):
    return name == "tables" or path == "LICENSE.md" or path.startswith("assets/")


def digest(files):
    """Of names and contents, not of the zip: GitHub may pack the same files differently tomorrow."""
    whole = hashlib.sha256()
    for path in sorted(files):
        whole.update(f"{hashlib.sha256(files[path]).hexdigest()} {path}\n".encode())
    return whole.hexdigest()


def fetch(name, folder):
    address, inside, right = SOURCES[name]
    to, note = folder / name, folder / f"{name}.sha256"
    if to.is_dir() and note.exists() and note.read_text() == right:
        return
    print(f"fetching {address}")
    archive = folder / f"{name}.zip"
    with urllib.request.urlopen(address, timeout=60) as answer, open(archive, "wb") as out:
        shutil.copyfileobj(answer, out)
    files = {}
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            path = entry.filename
            if entry.is_dir() or not path.startswith(inside) or not wanted(name, path[len(inside):]):
                continue
            path = path[len(inside):]
            if ".." in path.split("/") or path.startswith("/") or ":" in path or "\\" in path:
                sys.exit(f"{address}: a file named {path!r}")
            files[path] = z.read(entry)
    archive.unlink()
    if digest(files) != right:
        sys.exit(f"{address} is not what it was: its files give {digest(files)}, not {right}")
    if to.exists():
        shutil.rmtree(to)  # (this script's own, of another version)
    for path, data in files.items():
        (to / path).parent.mkdir(parents=True, exist_ok=True)
        (to / path).write_bytes(data)
    note.write_text(right)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    where = pathlib.Path(sys.argv[1])
    where.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        fetch(source, where)
