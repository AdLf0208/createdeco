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
GOLD = (222, 178, 60, 255)
GOLD_DARK = (176, 134, 36, 255)
GOLD_LIGHT = (245, 216, 120, 255)
# metal -> (base, dark, light) for the coin and coinstack textures.
COIN_PALETTES = {
    "copper": (COPPER, COPPER_DARK, COPPER_LIGHT),
    "gold": (GOLD, GOLD_DARK, GOLD_LIGHT),
    "netherite": (NETHERITE, NETHERITE_DARK, NETHERITE_LIGHT),
    "iron": (IRON, IRON_DARK, IRON_LIGHT),
    "zinc": ((150, 160, 168, 255), (108, 118, 126, 255), (190, 198, 204, 255)),
    "brass": ((198, 154, 74, 255), (152, 112, 48, 255), (228, 190, 116, 255)),
    "industrial_iron": ((112, 114, 118, 255), (76, 78, 82, 255), (150, 152, 156, 255)),
}
# metal -> its display name in lang (the id stem is not the name).
COIN_NAMES = {
    "copper": "Copper",
    "gold": "Gold",
    "netherite": "Netherite",
    "iron": "Iron",
    "zinc": "Zinc",
    "brass": "Brass",
    "industrial_iron": "Industrial Iron",
}
COIN_METALS = [
    "copper",
    "gold",
    "netherite",
    "iron",
    "zinc",
    "brass",
    "industrial_iron",
]
MAX_COINSTACK_LAYERS = 8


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


def hull_texture(base, dark, light):
    """A riveted crate face: a plate with a recessed panel and corner rivets."""
    px = plate(base, dark, light)
    for i in range(16):
        px[0][i] = dark
        px[15][i] = dark
        px[i][0] = dark
        px[i][15] = dark
    for i in range(2, 14):
        px[2][i] = light
        px[13][i] = dark
        px[i][2] = light
        px[i][13] = dark
    for x, y in ((1, 1), (14, 1), (1, 14), (14, 14)):
        px[y][x] = RIVET
    return px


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


def coin_pixels(base, dark, light):
    """A stamped coin: a round disc with a dark rim, a lit face and a square
    centre mark. Authored here, never the jar."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 8, y - 8
            d2 = dx * dx + dy * dy
            if d2 <= 36:
                if d2 >= 25:
                    px[y][x] = dark
                elif dx + dy < -3:
                    px[y][x] = light
                else:
                    px[y][x] = base
    for y in range(7, 9):
        for x in range(7, 9):
            px[y][x] = dark
    return px


def coinstack_top(base, dark, light):
    """The stack's top face: concentric coin rings."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 8, y - 8
            d2 = dx * dx + dy * dy
            if d2 >= 56:
                px[y][x] = dark
            elif d2 >= 40:
                px[y][x] = light
            elif d2 >= 24:
                px[y][x] = dark
            elif d2 >= 8:
                px[y][x] = light
    return px


def coinstack_side(base, dark, light):
    """The stack's side: one lit band per coin, dark seams between."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if y % 4 == 0:
                px[y][x] = dark
            elif y % 4 == 1:
                px[y][x] = light
            elif x in (0, 15):
                px[y][x] = dark
    return px


def coinstack_bottom(base, dark):
    """The stack's underside: plain metal with a dark border."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                px[y][x] = dark
    return px


def coinstack_item_pixels(base, dark, light):
    """The stack as an item icon: a short stack of coin edges."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(3, 14):
        for x in range(3, 13):
            if x in (3, 12):
                px[y][x] = dark
            elif y % 3 == 0:
                px[y][x] = dark
            elif y % 3 == 1:
                px[y][x] = light
            else:
                px[y][x] = base
    return px


def coinstack_model(layers, top, side, bottom):
    """One layered model: a box `2 * layers` pixels tall with the stack's top,
    side and bottom textures (vanilla snow's shape, our own art)."""
    height = 2 * layers
    return {
        "textures": {"top": top, "side": side, "bottom": bottom, "particle": side},
        "elements": [
            {
                "from": [0, 0, 0],
                "to": [16, height, 16],
                "faces": {
                    "down": {"texture": "#bottom", "cullface": "down"},
                    "up": {"texture": "#top"},
                    "north": {"texture": "#side", "cullface": "north"},
                    "south": {"texture": "#side", "cullface": "south"},
                    "west": {"texture": "#side", "cullface": "west"},
                    "east": {"texture": "#side", "cullface": "east"},
                },
            }
        ],
    }


def window_pixels(base, dark, light):
    """A framed window: a metal border with corner rivets and a cross mullion
    over pale glass."""
    glass = (206, 226, 232, 110)
    px = [[glass] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                px[y][x] = dark
            elif x in (1, 14) or y in (1, 14):
                px[y][x] = light
            elif x in (7, 8) or y in (7, 8):
                px[y][x] = base
    for cx, cy in ((3, 3), (12, 3), (3, 12), (12, 12)):
        px[cy][cx] = RIVET
    return px


def pane_pixels(base, dark, light):
    """One pane face: a metal frame with corner rivets over pale glass."""
    glass = (206, 226, 232, 110)
    px = [[glass] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                px[y][x] = dark
            elif x in (1, 14) or y in (1, 14):
                px[y][x] = light
    for cx, cy in ((3, 3), (12, 3), (3, 12), (12, 12)):
        px[cy][cx] = RIVET
    return px


def pane_edge_pixels(base, dark):
    """The pane's thin edge seen from the rim: solid metal with rivets."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                px[y][x] = dark
            elif x % 5 == 2 and y % 5 == 2:
                px[y][x] = RIVET
    return px


def pane_blockstate(stem):
    """A vanilla pane's multipart: post always, a side per connected face and
    a no-side per open face, with vanilla's exact rotations."""
    model = f"createdeco:block/{stem}"
    parts = [{"apply": {"model": f"{model}_post"}}]
    for side, suffix, y in (
        ("north", "side", None),
        ("east", "side", 90),
        ("south", "side_alt", None),
        ("west", "side_alt", 90),
    ):
        apply = {"model": f"{model}_{suffix}"}
        if y is not None:
            apply["y"] = y
        parts.append({"apply": apply, "when": {side: "true"}})
    for side, suffix, y in (
        ("north", "noside", None),
        ("east", "noside_alt", None),
        ("south", "noside_alt", 90),
        ("west", "noside", 270),
    ):
        apply = {"model": f"{model}_{suffix}"}
        if y is not None:
            apply["y"] = y
        parts.append({"apply": apply, "when": {side: "false"}})
    return {"multipart": parts}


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


def grate_pixels(base, dark, light):
    """A walkway grate: a dark slot grid with lit rims."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x % 4 == 0 or y % 4 == 0:
                px[y][x] = dark
            elif x % 4 == 1 or y % 4 == 1:
                px[y][x] = light
    return px


def rod_pixels(base, dark, light, spacing=4):
    """Vertical metal rods for bars and railings: dark seams, lit rods."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x % spacing == 0:
                px[y][x] = dark
            elif x % spacing == 1:
                px[y][x] = light
    return px


def overlay_pixels(base, dark, light):
    """A thin overlay mesh: horizontal slats over open gaps."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if y % 3 == 0:
                px[y][x] = dark
            elif y % 3 == 1:
                px[y][x] = base if x % 2 else light
    return px


def mesh_pixels(base, dark, light):
    """A crosshatched fence mesh."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x % 4 < 2 and y % 4 < 2:
                px[y][x] = light if (x + y) % 2 else base
            elif x % 4 < 2 or y % 4 < 2:
                px[y][x] = dark
    return px


def ladder_pixels(base, dark, light):
    """Two vertical rails with rungs every four pixels."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x in (0, 1, 14, 15):
                px[y][x] = dark if x in (0, 15) else light
            elif y % 4 in (0, 1):
                px[y][x] = base if y % 4 == 0 else light
    return px


def wedge_pixels(base, dark, light):
    """A wedge plate: a lit diagonal edge over a dark foot."""
    px = [[base] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if x > y:
                px[y][x] = dark
            elif abs(x - y) <= 1:
                px[y][x] = light
    return px


def mossy_bricks_texture():
    """The red-brick grid with green moss creeping over the bricks."""
    px = bricks_texture(4, 4)
    moss = (86, 116, 62, 255)
    moss_light = (118, 150, 84, 255)
    for y in range(16):
        for x in range(16):
            if (x * 7 + y * 5) % 11 < 4:
                px[y][x] = moss_light if (x + y) % 3 == 0 else moss
    return px


def item_icon(pixels):
    """A hotbar icon: the block's main texture inside a dark frame."""
    clear = (0, 0, 0, 0)
    px = [[clear] * 16 for _ in range(16)]
    for y in range(1, 15):
        for x in range(1, 15):
            if x in (1, 14) or y in (1, 14):
                px[y][x] = RIVET
            else:
                px[y][x] = pixels[y - 1][x - 1]
    return px


def thin_box(frm, to, tex):
    """One cuboid element with the same texture on every face."""
    return box(frm, to, all_faces(tex))


def bars_assets(put, block_id, tex):
    """Post + side models and the bars multipart for one carried bars block."""
    model = f"createdeco:block/{block_id}"
    put(f"models/block/{block_id}_post.json", {"textures": {"0": tex}, "elements": [thin_box([7, 0, 7], [9, 16, 9], "#0")]})
    put(f"models/block/{block_id}_side.json", {"textures": {"0": tex}, "elements": [thin_box([7, 8, 0], [9, 10, 8], "#0")]})
    put(f"models/block/{block_id}_side_alt.json", {"textures": {"0": tex}, "elements": [thin_box([7, 8, 8], [9, 10, 16], "#0")]})
    parts = [{"apply": {"model": f"{model}_post"}}]
    for side, suffix, y in (
        ("north", "side", None),
        ("east", "side", 90),
        ("south", "side_alt", None),
        ("west", "side_alt", 90),
    ):
        apply = {"model": f"{model}_{suffix}"}
        if y is not None:
            apply["y"] = y
        parts.append({"apply": apply, "when": {side: "true"}})
    put(f"blockstates/{block_id}.json", {"multipart": parts})


def wall_assets(put, block_id, tex):
    """Post + side models for the carried mesh fences (the wall states)."""
    put(f"models/block/{block_id}_post.json", {"textures": {"0": tex}, "elements": [thin_box([6, 0, 6], [10, 16, 10], "#0")]})
    put(f"models/block/{block_id}_side.json", {"textures": {"0": tex}, "elements": [thin_box([6, 0, 0], [10, 10, 8], "#0")]})
    put(f"models/block/{block_id}_side_tall.json", {"textures": {"0": tex}, "elements": [thin_box([6, 0, 0], [10, 14, 8], "#0")]})
    put(f"blockstates/{block_id}.json", wall_blockstate(block_id))


def catwalk_assets(put, block_id, tex, support):
    """A walkway deck plate and its underside brace; the bottom state adds it."""
    put(f"models/block/{block_id}.json", {"textures": {"0": tex}, "elements": [thin_box([0, 0, 0], [16, 2, 16], "#0")]})
    put(f"models/block/{block_id}_support.json", {"textures": {"0": support}, "elements": [thin_box([2, 0, 2], [14, 1, 14], "#0")]})
    put(
        f"blockstates/{block_id}.json",
        {
            "multipart": [
                {"apply": {"model": f"createdeco:block/{block_id}"}},
                {"apply": {"model": f"createdeco:block/{block_id}_support"}, "when": {"bottom": "true"}},
            ]
        },
    )


def stairs_assets(put, block_id, tex):
    """A thin stair plate with optional left/right rails, rotated per facing."""
    model = f"createdeco:block/{block_id}"
    put(f"models/block/{block_id}.json", {"textures": {"0": tex}, "elements": [thin_box([0, 8, 0], [16, 10, 16], "#0"), thin_box([0, 0, 8], [16, 8, 16], "#0")]})
    put(f"models/block/{block_id}_rail_left.json", {"textures": {"0": tex}, "elements": [thin_box([0, 10, 0], [1, 16, 16], "#0")]})
    put(f"models/block/{block_id}_rail_right.json", {"textures": {"0": tex}, "elements": [thin_box([15, 10, 0], [16, 16, 16], "#0")]})
    parts = []
    for facing, y in (("north", None), ("east", 90), ("south", 180), ("west", 270)):
        apply = {"model": model}
        if y is not None:
            apply["y"] = y
        parts.append({"apply": apply, "when": {"facing": facing}})
        for rail in ("left", "right"):
            apply = {"model": f"{model}_rail_{rail}"}
            if y is not None:
                apply["y"] = y
            parts.append({"apply": apply, "when": {"facing": facing, f"railing_{rail}": "true"}})
    put(f"blockstates/{block_id}.json", {"multipart": parts})


def ladder_assets(put, block_id, tex):
    """Two rails and four rungs on the block's back face, rotated per facing."""
    elements = [thin_box([0, 0, 0], [2, 16, 1], "#0"), thin_box([14, 0, 0], [16, 16, 1], "#0")]
    elements += [thin_box([2, y, 0], [14, y + 1, 1], "#0") for y in (2, 6, 10, 14)]
    put(f"models/block/{block_id}.json", {"textures": {"0": tex}, "elements": elements})
    variants = {}
    for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        entry = {"model": f"createdeco:block/{block_id}"}
        if y:
            entry["y"] = y
        variants[f"facing={facing}"] = entry
    put(f"blockstates/{block_id}.json", {"variants": variants})


def wedge_assets(put, block_id, tex):
    """A stepped wedge plus a flat horizontal variant for the four orientations."""
    model = f"createdeco:block/{block_id}"
    put(f"models/block/{block_id}.json", {"textures": {"0": tex}, "elements": [thin_box([0, 0, 0], [16, 4, 16], "#0"), thin_box([0, 4, 0], [16, 8, 10], "#0"), thin_box([0, 8, 0], [16, 12, 4], "#0")]})
    put(f"models/block/{block_id}_horizontal.json", {"textures": {"0": tex}, "elements": [thin_box([0, 0, 0], [16, 6, 16], "#0")]})
    variants = {}
    for facing, base_y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        for orientation in ("1", "2", "3", "4"):
            stem = model if orientation in ("1", "3") else f"{model}_horizontal"
            entry = {"model": stem}
            if orientation == "3":
                entry["x"] = 270
            y = (base_y + (90 if orientation == "4" else 0)) % 360
            if y:
                entry["y"] = y
            variants[f"facing={facing},orientation={orientation}"] = entry
    put(f"blockstates/{block_id}.json", {"variants": variants})


def item_assets(put, block_id, icon):
    """An item icon texture, its generated item model and the items entry."""
    put(f"textures/item/{block_id}.png", png_rgba(16, 16, icon))
    put(f"models/item/{block_id}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"createdeco:item/{block_id}"}})
    put(f"items/{block_id}.json", {"model": {"type": "minecraft:model", "model": f"createdeco:item/{block_id}"}})


# Metal leftovers: id -> (art kind, texture stem). Every one is drawn here.
LEFTOVER_ART = {
    "copper_bars": ("bars", "bars"),
    "copper_bars_overlay": ("bars", "bars_overlay"),
    "copper_catwalk": ("catwalk", "catwalk"),
    "copper_catwalk_railing": ("bars", "catwalk_rail"),
    "copper_catwalk_stairs": ("stairs", "catwalk_stairs"),
    "copper_mesh_fence": ("wall", "mesh_fence"),
    "copper_support_wedge": ("wedge", "support_wedge"),
    "iron_bars_overlay": ("bars", "bars_overlay"),
    "iron_catwalk": ("catwalk", "catwalk"),
    "iron_catwalk_railing": ("bars", "catwalk_rail"),
    "iron_catwalk_stairs": ("stairs", "catwalk_stairs"),
    "iron_ladder": ("ladder", "ladder"),
    "iron_mesh_fence": ("wall", "mesh_fence"),
    "iron_support_wedge": ("wedge", "support_wedge"),
}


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


def hull_model(tex):
    """A hollow metal crate: rim bands, corner posts and four side panels.

    Boxes are authored here, not copied from the jar's train-hull model.
    """
    elements = [
        box([0, 0, 0], [16, 1, 16], all_faces("#0")),
        box([0, 15, 0], [16, 16, 16], all_faces("#0")),
        box([0, 1, 0], [2, 15, 2], all_faces("#0")),
        box([14, 1, 0], [16, 15, 2], all_faces("#0")),
        box([0, 1, 14], [2, 15, 16], all_faces("#0")),
        box([14, 1, 14], [16, 15, 16], all_faces("#0")),
        box([2, 1, 0], [14, 15, 1], all_faces("#0")),
        box([2, 1, 15], [14, 15, 16], all_faces("#0")),
        box([0, 1, 2], [1, 15, 14], all_faces("#0")),
        box([15, 1, 2], [16, 15, 14], all_faces("#0")),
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

    # Hulls: a riveted metal crate per vanilla-bindable metal on the dispenser
    # template; the six facing variants rotate the model and the empty
    # fallback covers the template's triggered property.
    for metal in ("iron", "copper"):
        base, dark, light = COIN_PALETTES[metal]
        block_id = f"{metal}_hull"
        tex = f"createdeco:block/{block_id}"
        put(f"textures/block/{block_id}.png", png_rgba(16, 16, hull_texture(base, dark, light)))
        put(f"models/block/{block_id}.json", hull_model(tex))
        variants = {}
        for facing in FACINGS:
            variants[f"facing={facing}"] = {
                "model": f"createdeco:block/{block_id}",
                **FACING_ROT[facing],
            }
        variants[""] = {"model": f"createdeco:block/{block_id}"}
        put(f"blockstates/{block_id}.json", {"variants": variants})
        put(
            f"items/{block_id}.json",
            {"model": {"type": "minecraft:model", "model": f"createdeco:block/{block_id}"}},
        )

    # Coins: a stamped coin item and its layered coinstack block (vanilla's
    # snow layer shape, layers=1..8, our own art and model boxes).
    for metal in COIN_METALS:
        base, dark, light = COIN_PALETTES[metal]
        coin = f"{metal}_coin"
        stack = f"{metal}_coinstack"
        put(f"textures/item/{coin}.png", png_rgba(16, 16, coin_pixels(base, dark, light)))
        put(
            f"models/item/{coin}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"createdeco:item/{coin}"}},
        )
        put(
            f"items/{coin}.json",
            {"model": {"type": "minecraft:model", "model": f"createdeco:item/{coin}"}},
        )
        top = f"createdeco:block/{stack}_top"
        side = f"createdeco:block/{stack}_side"
        bottom = f"createdeco:block/{stack}_bottom"
        put(f"textures/block/{stack}_top.png", png_rgba(16, 16, coinstack_top(base, dark, light)))
        put(f"textures/block/{stack}_side.png", png_rgba(16, 16, coinstack_side(base, dark, light)))
        put(f"textures/block/{stack}_bottom.png", png_rgba(16, 16, coinstack_bottom(base, dark)))
        put(f"textures/item/{stack}.png", png_rgba(16, 16, coinstack_item_pixels(base, dark, light)))
        variants = {}
        for layers in range(1, MAX_COINSTACK_LAYERS + 1):
            put(
                f"models/block/{stack}_{layers}.json",
                coinstack_model(layers, top, side, bottom),
            )
            variants[f"layers={layers}"] = {"model": f"createdeco:block/{stack}_{layers}"}
        put(f"blockstates/{stack}.json", {"variants": variants})
        put(
            f"models/item/{stack}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"createdeco:item/{stack}"}},
        )
        put(
            f"items/{stack}.json",
            {"model": {"type": "minecraft:model", "model": f"createdeco:item/{stack}"}},
        )

    # Windows: a framed-glass full cube per vanilla-bindable metal, on the
    # vanilla glass template; the block model is vanilla's cube_column with
    # our generated frame texture on both the end and side faces.
    for metal in ("iron", "copper"):
        base, dark, light = COIN_PALETTES[metal]
        block_id = f"{metal}_window"
        tex = f"createdeco:block/{block_id}"
        put(f"textures/block/{block_id}.png", png_rgba(16, 16, window_pixels(base, dark, light)))
        put(
            f"models/block/{block_id}.json",
            {"parent": "minecraft:block/cube_column", "textures": {"end": tex, "side": tex}},
        )
        put(
            f"blockstates/{block_id}.json",
            {"variants": {"": {"model": f"createdeco:block/{block_id}"}}},
        )
        put(
            f"items/{block_id}.json",
            {"model": {"type": "minecraft:model", "model": f"createdeco:block/{block_id}"}},
        )

    # Window panes: a framed pane texture per metal on the vanilla pane
    # template models (post/side/side_alt/noside/noside_alt) and the full
    # multipart blockstate of the 16 connection states.
    for metal in ("iron", "copper"):
        base, dark, light = COIN_PALETTES[metal]
        stem = f"{metal}_window_pane"
        tex = f"createdeco:block/{stem}"
        edge = f"createdeco:block/{stem}_top"
        put(f"textures/block/{stem}.png", png_rgba(16, 16, pane_pixels(base, dark, light)))
        put(f"textures/block/{stem}_top.png", png_rgba(16, 16, pane_edge_pixels(base, dark)))
        for suffix, parent, needs_edge in (
            ("post", "template_glass_pane_post", True),
            ("side", "template_glass_pane_side", True),
            ("side_alt", "template_glass_pane_side_alt", True),
            ("noside", "template_glass_pane_noside", False),
            ("noside_alt", "template_glass_pane_noside_alt", False),
        ):
            textures = {"pane": tex}
            if needs_edge:
                textures["edge"] = edge
            put(
                f"models/block/{stem}_{suffix}.json",
                {"parent": f"minecraft:block/{parent}", "textures": textures},
            )
        put(f"blockstates/{stem}.json", pane_blockstate(stem))
        put(
            f"items/{stem}.json",
            {"model": {"type": "minecraft:model", "model": f"createdeco:item/{stem}"}},
        )
        put(
            f"models/item/{stem}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": tex}},
        )

    # Metal leftovers: every block the jar stonecuts from a vanilla ingot.
    # The texture is drawn per metal from the shared palette; the states mirror
    # the template's behaviour (connections, facing, layers) plus the jar's own
    # properties this port declares (railing sides, wedge orientation, catwalk
    # bottom). The catwalk uses the snow layer template because the scaffolding
    # item would not place through the control socket's click (measured in run
    # 50617463304), and the snow layer is the walkable low platform this
    # harness already proves for the coinstacks.
    def leftover_texture(kind, metal, base, dark, light):
        if kind == "bars":
            return rod_pixels(base, dark, light)
        if kind == "catwalk":
            return grate_pixels(base, dark, light)
        if kind == "stairs":
            return grate_pixels(base, dark, light)
        if kind == "wall":
            return mesh_pixels(base, dark, light)
        if kind == "wedge":
            return wedge_pixels(base, dark, light)
        return ladder_pixels(base, dark, light)

    for block_id, (kind, tex_stem) in LEFTOVER_ART.items():
        metal = block_id.split("_")[0]
        base, dark, light = COIN_PALETTES[metal]
        stem = f"{metal}_{tex_stem}"
        tex = f"createdeco:block/{stem}"
        pixels = leftover_texture(kind, metal, base, dark, light)
        put(f"textures/block/{stem}.png", png_rgba(16, 16, pixels))
        if kind == "bars":
            bars_assets(put, block_id, tex)
        elif kind == "wall":
            wall_assets(put, block_id, tex)
        elif kind == "catwalk":
            put(f"textures/block/{stem}_support.png", png_rgba(16, 16, rod_pixels(base, dark, light, spacing=8)))
            catwalk_assets(put, block_id, tex, f"createdeco:block/{stem}_support")
        elif kind == "stairs":
            stairs_assets(put, block_id, tex)
        elif kind == "wedge":
            wedge_assets(put, block_id, tex)
        else:
            ladder_assets(put, block_id, tex)
        item_assets(put, block_id, item_icon(pixels))

    # Mossy red bricks: a full cube with the mossy brick texture, and the
    # family's slab/stairs/wall on the vanilla brick-shape parents sharing it.
    mossy = "mossy_red_bricks"
    mossy_tex = mossy_bricks_texture()
    put(f"textures/block/{mossy}.png", png_rgba(16, 16, mossy_tex))
    put(f"models/block/{mossy}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"createdeco:block/{mossy}"}})
    put(f"blockstates/{mossy}.json", {"variants": {"": {"model": f"createdeco:block/{mossy}"}}})
    item_assets(put, mossy, item_icon(mossy_tex))
    shape_assets(put, "mossy_red_brick", f"createdeco:block/{mossy}")

    lang = {
        "block.createdeco.iron_support": "Iron Support",
        "block.createdeco.copper_support": "Copper Support",
    }
    for metal in ("iron", "copper"):
        lang[f"block.createdeco.{metal}_hull"] = f"{metal.capitalize()} Hull"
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
    for metal in COIN_METALS:
        name = COIN_NAMES[metal]
        lang[f"item.createdeco.{metal}_coin"] = f"{name} Coin"
        lang[f"block.createdeco.{metal}_coinstack"] = f"{name} Coin Stack"
    for metal in ("iron", "copper"):
        lang[f"block.createdeco.{metal}_window"] = f"{metal.capitalize()} Window"
        lang[f"block.createdeco.{metal}_window_pane"] = f"{metal.capitalize()} Window Pane"
    for block_id in LEFTOVER_ART:
        lang[f"block.createdeco.{block_id}"] = " ".join(
            word.capitalize() for word in block_id.split("_")
        )
    lang[f"block.createdeco.{mossy}"] = "Mossy Red Bricks"
    for shape in ("slab", "stairs", "wall"):
        lang[f"block.createdeco.mossy_red_brick_{shape}"] = (
            f"Mossy Red Brick {shape.capitalize()}"
        )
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
