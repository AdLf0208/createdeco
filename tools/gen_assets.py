#!/usr/bin/env python3
"""Regenerate every Create Deco asset from code constants — no jar reads.

Run:  python3 tools/gen_assets.py          # write assets/ + icon.png
      python3 tools/gen_assets.py --check  # exit 1 if files differ from generated

The licence text of record is CC0-1.0, but this port still regenerates its
art: every texture pixel, model box and lang string here is authored in this
file, and the slice evidence records the sha256 comparison against the jar
(0 identical texture entries; jar-derived asset byte count = 0).
"""
import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "createdeco"


def png_rgba(width, height, pixels):
    """pixels: list of rows, each a list of (r, g, b, a). Minimal PNG encoder."""

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    raw = b"".join(b"\x00" + b"".join(struct.pack("4B", *px) for px in row) for row in pixels)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


IRON = (138, 141, 145, 255)
IRON_DARK = (96, 99, 104, 255)
IRON_LIGHT = (176, 179, 184, 255)
COPPER = (184, 106, 70, 255)
COPPER_DARK = (140, 74, 44, 255)
COPPER_LIGHT = (210, 140, 96, 255)
RIVET = (64, 62, 66, 255)


def plate(base, dark, light):
    """A riveted metal plate: dark border, light inner band, corner rivets."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                px[y][x] = dark
            elif x in (1, 14) or y in (1, 14):
                px[y][x] = light
            elif (x in (3, 12) and y in (3, 12)) or (x in (3, 12) and y in (4, 11)):
                px[y][x] = RIVET
    # A centre cross seam, like a folded sheet corner.
    for i in range(4, 12):
        px[7][i] = dark
        px[8][i] = dark
        px[i][7] = dark
        px[i][8] = dark
    return px


def blank(color):
    return [[color] * 16 for _ in range(16)]


def icon_pixels(size=64):
    px = blank((0, 0, 0, 0)) if size == 16 else [[(0, 0, 0, 0)] * size for _ in range(size)]
    # A support girder seen from the side: two posts and a cross bar, copper.
    for y in range(size):
        for x in range(size):
            u, v = x / size, y / size
            post = (0.08 < u < 0.24) or (0.76 < u < 0.92)
            bar = 0.42 < v < 0.58 and 0.08 < u < 0.92
            top = v < 0.12 and 0.08 < u < 0.92
            bottom = v > 0.88 and 0.08 < u < 0.92
            if post or bar or top or bottom:
                px[y][x] = COPPER if (x + y) % 8 < 4 else COPPER_DARK
                if u < 0.10 or u > 0.90 or v < 0.05 or v > 0.95:
                    px[y][x] = RIVET
    return px


def box(frm, to, faces):
    return {"from": frm, "to": to, "faces": faces}


def all_faces(tex):
    return {k: {"texture": tex} for k in ("down", "up", "north", "south", "west", "east")}


def support_model(tex):
    """The girder frame the jar ships: four corner posts joined by panels.

    Boxes are authored here (post thickness 2, panels 1 thick on two sides),
    not copied from the jar model.
    """
    elements = [
        box([0, 0, 0], [2, 16, 2], all_faces("#0")),
        box([14, 0, 0], [16, 16, 2], all_faces("#0")),
        box([0, 0, 14], [2, 16, 16], all_faces("#0")),
        box([14, 0, 14], [16, 16, 16], all_faces("#0")),
        box([2, 0, 0], [14, 16, 1], all_faces("#0")),
        box([2, 0, 15], [14, 16, 16], all_faces("#0")),
        box([0, 0, 2], [1, 16, 14], all_faces("#0")),
        box([15, 0, 2], [16, 16, 14], all_faces("#0")),
    ]
    return {"textures": {"0": tex, "particle": tex}, "elements": elements}


FACING_ROT = {
    "south": {}, "west": {"y": 90}, "north": {"y": 180}, "east": {"y": 270},
    "up": {"x": 270}, "down": {"x": 90},
}
FACINGS = ("down", "up", "north", "south", "west", "east")


def generated_files():
    files = {}

    def put(rel, data):
        files[rel] = data if isinstance(data, bytes) else (json.dumps(data, indent=2) + "\n").encode()

    put("textures/block/iron_support.png", png_rgba(16, 16, plate(IRON, IRON_DARK, IRON_LIGHT)))
    put("textures/block/copper_support.png", png_rgba(16, 16, plate(COPPER, COPPER_DARK, COPPER_LIGHT)))

    for block_id in ("iron_support", "copper_support"):
        tex = f"createdeco:block/{block_id}"
        put(f"models/block/{block_id}.json", support_model(tex))
        variants = {}
        for facing in FACINGS:
            variants[f"facing={facing}"] = {"model": f"createdeco:block/{block_id}", **FACING_ROT[facing]}
        variants[""] = {"model": f"createdeco:block/{block_id}"}
        put(f"blockstates/{block_id}.json", {"variants": variants})
        put(f"items/{block_id}.json", {"model": {"type": "minecraft:model", "model": f"createdeco:block/{block_id}"}})

    put("lang/en_us.json", {
        "block.createdeco.iron_support": "Iron Support",
        "block.createdeco.copper_support": "Copper Support",
        "itemGroup.createdeco.main": "Create Deco",
    })
    return files


def main():
    check = "--check" in sys.argv[1:]
    files = generated_files()
    files["../icon.png"] = png_rgba(64, 64, icon_pixels())

    bad = []
    for rel, data in sorted(files.items()):
        if rel == "../icon.png":
            path = ROOT / "icon.png"
        else:
            path = ASSETS / rel
        if check:
            if not path.exists() or path.read_bytes() != data:
                bad.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print(f"wrote {path.relative_to(ROOT)} ({len(data)} B)")

    if check:
        if bad:
            print("STALE (regenerate with tools/gen_assets.py):")
            for path in bad:
                print(f"  {path}")
            return 1
        print(f"assets up to date ({len(files)} files, all generated by this script)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
