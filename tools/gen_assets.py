#!/usr/bin/env python3
"""Regenerate every Create Deco asset from code constants — no jar reads.

Run:  python3 tools/gen_assets.py          # write assets/ + icon.png
      python3 tools/gen_assets.py --check  # exit 1 if files differ from generated

Slice 1 draws the two supports; slice 2 draws the four red-brick base
variants (one mortar-grid texture per variant plus cube_all models); the
later slices reuse those textures for the derived shapes and the cracked
bricks, and the netherite nugget gets its own small lump texture.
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
BRICK = (150, 63, 48, 255)
BRICK_DARK = (116, 44, 34, 255)
BRICK_LIGHT = (178, 86, 66, 255)
MORTAR = (176, 166, 156, 255)
MORTAR_DARK = (140, 130, 122, 255)
NETHERITE = (77, 66, 62, 255)
NETHERITE_DARK = (48, 40, 38, 255)
NETHERITE_LIGHT = (128, 111, 104, 255)
GLINT = (196, 178, 168, 255)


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


def bricks_texture(cols, rows, corner=False):
    """A mortar grid: `cols` bricks across, `rows` courses down, running bond.

    Each brick gets one of three red shades from its grid position so the
    courses read as individual fired bricks. `corner` lights the top-left
    quadrant, the corner motif of the jar's corner-brick block.
    """
    px = [[MORTAR] * 16 for _ in range(16)]
    bw, bh = 16 // cols, 16 // rows
    for y in range(16):
        for x in range(16):
            row = y // bh
            off = (bw // 2) if row % 2 else 0
            bx = (x + off) // bw
            if x % bw == 0 or y % bh == 0:
                px[y][x] = MORTAR_DARK if (x + y) % 7 == 0 else MORTAR
            else:
                shade = (bx * 3 + row * 5) % 3
                px[y][x] = (BRICK, BRICK_LIGHT, BRICK_DARK)[shade]
    if corner:
        for y in range(8):
            for x in range(8):
                if px[y][x] in (BRICK, BRICK_DARK):
                    px[y][x] = BRICK_LIGHT
    return px


def cracked_bricks_texture():
    """The brick grid with two dark, jagged crack lines across it."""
    px = bricks_texture(4, 4)
    for i in range(2, 14):
        px[i][(i * 5 + 3) % 16] = MORTAR_DARK
        px[(i * 3 + 7) % 16][i] = MORTAR_DARK
    return px


def nugget_pixels():
    """A small irregular netherite lump: lit top-left facet, dark lower-right,
    and one glint pixel pair. Drawn from the constants above, never the jar."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 8, y - 8
            if (dx * dx) / 30 + (dy * dy) / 14 <= 1:
                shade = NETHERITE
                if dx + dy <= -5:
                    shade = NETHERITE_LIGHT
                elif dx + dy >= 5:
                    shade = NETHERITE_DARK
                px[y][x] = shade
    for x, y in ((5, 5), (5, 6), (6, 5)):
        px[y][x] = GLINT
    return px


def door_panel(top):
    """One half of a copper door: framed panel with rivets; the top half holds
    a barred window, the bottom half a keyhole. Authored here, never the jar."""
    px = [[COPPER] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                px[y][x] = COPPER_DARK
            elif x in (1, 14):
                px[y][x] = COPPER_LIGHT
    for x in range(2, 14):
        px[2][x] = COPPER_DARK
        px[13][x] = COPPER_DARK
    for x, y in ((3, 3), (12, 3), (3, 12), (12, 12)):
        px[y][x] = RIVET
    if top:
        for y in range(5, 11):
            for x in range(4, 12):
                px[y][x] = COPPER_LIGHT if x % 2 == 0 else COPPER_DARK
    else:
        for y in range(5, 9):
            px[y][7] = RIVET
            px[y][8] = RIVET
        for y in range(9, 12):
            px[y][8] = RIVET
    return px


def door_item_pixels():
    """The door as an item icon: a framed copper rectangle with a keyhole."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(1, 15):
        for x in range(4, 12):
            edge = x in (4, 11) or y in (1, 14)
            px[y][x] = COPPER_DARK if edge else COPPER
    for x, y in ((5, 2), (10, 2), (5, 13), (10, 13)):
        px[y][x] = RIVET
    for y in range(6, 9):
        px[y][7] = RIVET
        px[y][8] = RIVET
    for y in range(9, 11):
        px[y][8] = RIVET
    return px


DOOR_FACING_Y = {"east": 0, "south": 90, "west": 180, "north": 270}


def door_blockstate(block_id):
    """Every door state (32) to its model and rotation, mirroring vanilla's
    door blockstate mapping: the facing sets the base yaw, opening a hinge
    side turns it a further quarter."""
    variants = {}
    for facing, base in DOOR_FACING_Y.items():
        for half in ("lower", "upper"):
            for hinge in ("left", "right"):
                for open_ in ("false", "true"):
                    suffix = "_open" if open_ == "true" else ""
                    model = f"createdeco:block/{block_id}_{half}_{hinge}{suffix}"
                    y = base
                    if open_ == "true":
                        y = (base + (90 if hinge == "left" else 270)) % 360
                    entry = {"model": model}
                    if y:
                        entry["y"] = y
                    variants[f"facing={facing},half={half},hinge={hinge},open={open_}"] = entry
    return {"variants": variants}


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


def wall_blockstate(block_id):
    """A vanilla wall's multipart: post when up, a side per connected face."""
    parts = [{"apply": {"model": f"createdeco:block/{block_id}_post"}, "when": {"up": "true"}}]
    for side, y in (("east", 90), ("south", 180), ("west", 270), ("north", None)):
        for kind, suffix in (("low", "side"), ("tall", "side_tall")):
            apply = {"model": f"createdeco:block/{block_id}_{suffix}", "uvlock": True}
            if y is not None:
                apply["y"] = y
            parts.append({"apply": apply, "when": {side: kind}})
    return {"multipart": parts}


def shape_assets(put, prefix, tex):
    """Models, blockstates and item models for one texture's slab/stairs/wall.

    `prefix` is the block id without its shape suffix (`corner_red_brick`), so
    the three blocks are `<prefix>_{slab,stairs,wall}`; they share `tex`.
    """
    for shape in ("slab", "stairs", "wall"):
        block_id = f"{prefix}_{shape}"
        if shape == "wall":
            for suffix, parent in (
                ("post", "template_wall_post"),
                ("side", "template_wall_side"),
                ("side_tall", "template_wall_side_tall"),
            ):
                put(
                    f"models/block/{block_id}_{suffix}.json",
                    {"parent": f"minecraft:block/{parent}", "textures": {"wall": tex}},
                )
            put(
                f"models/block/{block_id}_inventory.json",
                {"parent": "minecraft:block/wall_inventory", "textures": {"wall": tex}},
            )
            put(f"blockstates/{block_id}.json", wall_blockstate(block_id))
            put(
                f"items/{block_id}.json",
                {
                    "model": {
                        "type": "minecraft:model",
                        "model": f"createdeco:block/{block_id}_inventory",
                    }
                },
            )
        else:
            put(
                f"models/block/{block_id}.json",
                {
                    "parent": f"minecraft:block/{shape}",
                    "textures": {"bottom": tex, "side": tex, "top": tex},
                },
            )
            put(
                f"blockstates/{block_id}.json",
                {"variants": {"": {"model": f"createdeco:block/{block_id}"}}},
            )
            put(
                f"items/{block_id}.json",
                {"model": {"type": "minecraft:model", "model": f"createdeco:block/{block_id}"}},
            )


def generated_files():
    files = {}

    def put(rel, data):
        files[rel] = data if isinstance(data, bytes) else (json.dumps(data, indent=2) + "\n").encode()

    put("textures/block/iron_support.png", png_rgba(16, 16, plate(IRON, IRON_DARK, IRON_LIGHT)))
    put("textures/block/copper_support.png", png_rgba(16, 16, plate(COPPER, COPPER_DARK, COPPER_LIGHT)))

    # Red-brick base variants: full cubes, one generated texture each.
    brick_patterns = {
        "corner_red_bricks": bricks_texture(2, 4, corner=True),
        "long_red_bricks": bricks_texture(2, 6),
        "short_red_bricks": bricks_texture(4, 6),
        "tiled_red_bricks": bricks_texture(4, 4),
    }
    for block_id, pixels in brick_patterns.items():
        tex = f"createdeco:block/{block_id}"
        put(f"textures/block/{block_id}.png", png_rgba(16, 16, pixels))
        put(
            f"models/block/{block_id}.json",
            {"parent": "minecraft:block/cube_all", "textures": {"all": tex}},
        )
        put(f"blockstates/{block_id}.json", {"variants": {"": {"model": f"createdeco:block/{block_id}"}}})
        put(
            f"items/{block_id}.json",
            {"model": {"type": "minecraft:model", "model": f"createdeco:block/{block_id}"}},
        )

    # Cracked red bricks: one full cube, the jar's furnace/blast-furnace output.
    cracked = "cracked_red_bricks"
    tex = f"createdeco:block/{cracked}"
    put(f"textures/block/{cracked}.png", png_rgba(16, 16, cracked_bricks_texture()))
    put(
        f"models/block/{cracked}.json",
        {"parent": "minecraft:block/cube_all", "textures": {"all": tex}},
    )
    put(f"blockstates/{cracked}.json", {"variants": {"": {"model": f"createdeco:block/{cracked}"}}})
    put(
        f"items/{cracked}.json",
        {"model": {"type": "minecraft:model", "model": f"createdeco:block/{cracked}"}},
    )

    # Derived shapes: slab, stairs and wall per brick pattern. The texture is
    # the pattern's own generated brick texture; only models and states are new.
    for pattern in brick_patterns:
        stem = pattern.removesuffix("_bricks")
        shape_assets(put, f"{stem}_brick", f"createdeco:block/{pattern}")

    # Netherite nugget: the item the jar's shapeless ingot recipe yields.
    put("textures/item/netherite_nugget.png", png_rgba(16, 16, nugget_pixels()))
    put(
        "models/item/netherite_nugget.json",
        {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "createdeco:item/netherite_nugget"},
        },
    )
    put(
        "items/netherite_nugget.json",
        {"model": {"type": "minecraft:model", "model": "createdeco:item/netherite_nugget"}},
    )

    # The cracked brick block cuts the same three shapes, all on the crack
    # texture drawn above.
    shape_assets(put, "cracked_red_brick", f"createdeco:block/{cracked}")

    # Locked copper door: vanilla's door parent models with two generated
    # panel textures, the full 32-state blockstate and the item model.
    door = "locked_copper_door"
    put("textures/block/locked_copper_door_bottom.png", png_rgba(16, 16, door_panel(top=False)))
    put("textures/block/locked_copper_door_top.png", png_rgba(16, 16, door_panel(top=True)))
    put("textures/item/locked_copper_door.png", png_rgba(16, 16, door_item_pixels()))
    for half in ("bottom", "top"):
        for hinge in ("left", "right"):
            for suffix in ("", "_open"):
                put(
                    f"models/block/{door}_{'lower' if half == 'bottom' else 'upper'}_{hinge}{suffix}.json",
                    {
                        "parent": f"minecraft:block/door_{half}_{hinge}{suffix}",
                        "textures": {
                            "bottom": "createdeco:block/locked_copper_door_bottom",
                            "top": "createdeco:block/locked_copper_door_top",
                        },
                    },
                )
    put(f"blockstates/{door}.json", door_blockstate(door))
    put(
        f"models/item/{door}.json",
        {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "createdeco:item/locked_copper_door"},
        },
    )
    put(
        f"items/{door}.json",
        {"model": {"type": "minecraft:model", "model": f"createdeco:item/{door}"}},
    )

    for block_id in ("iron_support", "copper_support"):
        tex = f"createdeco:block/{block_id}"
        put(f"models/block/{block_id}.json", support_model(tex))
        variants = {}
        for facing in FACINGS:
            variants[f"facing={facing}"] = {"model": f"createdeco:block/{block_id}", **FACING_ROT[facing]}
        variants[""] = {"model": f"createdeco:block/{block_id}"}
        put(f"blockstates/{block_id}.json", {"variants": variants})
        put(f"items/{block_id}.json", {"model": {"type": "minecraft:model", "model": f"createdeco:block/{block_id}"}})

    lang = {
        "block.createdeco.iron_support": "Iron Support",
        "block.createdeco.copper_support": "Copper Support",
    }
    for pattern in brick_patterns:
        lang[f"block.createdeco.{pattern}"] = " ".join(w.capitalize() for w in pattern.split("_"))
        stem = pattern.removesuffix("_bricks")
        base = " ".join(w.capitalize() for w in stem.split("_"))
        for shape in ("slab", "stairs", "wall"):
            lang[f"block.createdeco.{stem}_brick_{shape}"] = f"{base} Red Brick {shape.capitalize()}"
    lang["block.createdeco.cracked_red_bricks"] = "Cracked Red Bricks"
    for shape in ("slab", "stairs", "wall"):
        lang[f"block.createdeco.cracked_red_brick_{shape}"] = (
            f"Cracked Red Brick {shape.capitalize()}"
        )
    lang["itemGroup.createdeco.main"] = "Create Deco"
    lang["item.createdeco.netherite_nugget"] = "Netherite Nugget"
    lang["block.createdeco.locked_copper_door"] = "Locked Copper Door"
    put("lang/en_us.json", lang)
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
