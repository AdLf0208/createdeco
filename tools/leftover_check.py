#!/usr/bin/env python3
"""Place, read back and loot every carried metal-leftover block.

Called by tools/e2e.sh with the open game's control socket and a free arena
origin on the stone floor. The block list is the slice's carried family: the
jar's vanilla-input stonecutting set (iron/copper catwalks, stairs, railings,
mesh fences, bars overlays, the copper bars, the iron ladder and both support
wedges) plus the mossy red bricks.

For every block:

1. clear the inventory, give exactly one, place it on the floor
   (`ctl place`; the wall-mounted ladder and wedges against a stone pillar so
   the clicked face is horizontal), then read the block back by exact id;
2. after the whole row is placed, capture the row (same run, offscreen);
3. survival-break each block with a pickaxe and assert exactly one item
   looted into the inventory (each id is distinct, so the count is per id).

The readback fails on a wrong id or an unbound state, and the loot fails when
a block's loot table is missing or wrong - both are real assertions, not a
smoke run. Exit 0 on success, 1 on any failure.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

# The carried family, in the runtime's MetalLeftover::ALL order plus mossy.
LEFTOVER_BLOCKS = [
    "copper_bars",
    "copper_bars_overlay",
    "copper_catwalk",
    "copper_catwalk_railing",
    "copper_catwalk_stairs",
    "copper_mesh_fence",
    "copper_support_wedge",
    "iron_bars_overlay",
    "iron_catwalk",
    "iron_catwalk_railing",
    "iron_catwalk_stairs",
    "iron_ladder",
    "iron_mesh_fence",
    "iron_support_wedge",
    "mossy_red_bricks",
]
# Wall-mounted blocks: the clicked neighbour must be a horizontal face, so
# these go against a pillar one block above the floor (no floor neighbour).
WALL_MOUNTED = {"iron_ladder", "iron_support_wedge", "copper_support_wedge"}

sock, ctl = sys.argv[1], sys.argv[2]
gx, gy, gz = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
shot_dir = sys.argv[6] if len(sys.argv) > 6 else ""

failures: list[str] = []


def run(*args, check=True):
    out = subprocess.run(
        [ctl, "--socket", sock, "--timeout", "30", *args],
        text=True,
        capture_output=True,
    )
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        if check:
            raise SystemExit(f"ctl {' '.join(args)}: {out.stdout}{out.stderr}")
        return {"raw": out.stdout + out.stderr}


def wait(ticks=2):
    run("wait", str(ticks))


def command(line):
    return run("command", line, check=False)


def tp(x, y, z, yaw=None, pitch=None):
    look = "" if yaw is None else f" {yaw} {pitch}"
    command(f"execute in minecraft:overworld run tp @s {x} {y} {z}{look}")


def setblock(x, y, z, state):
    command(f"execute in minecraft:overworld run setblock {x} {y} {z} {state}")


def block_at(x, y, z):
    return run("block", str(x), str(y), str(z)).get("block")


def counts():
    return run("inventory").get("counts", {})


def main() -> int:
    # A wide stone apron so the row and its front vantage stand on solid
    # ground (the default arena floor is -12..20 x, -6..6 z at y=99).
    command(
        f"execute in minecraft:overworld run fill -12 {gy - 1} 7 20 {gy - 1} 18 minecraft:stone"
    )
    command("gamemode creative @s")
    # Bright frames: the world can start at night, and a dark screenshot
    # proves nothing about the placed row.
    command("time set noon")
    wait(3)

    placed = []
    for index, block_id in enumerate(LEFTOVER_BLOCKS):
        bx = gx + index
        mount = block_id in WALL_MOUNTED
        by = gy + 1 if mount else gy
        bz = gz
        setblock(bx, by, bz, "minecraft:air")
        setblock(bx, by + 1, bz, "minecraft:air")
        if mount:
            setblock(bx, by, bz - 1, "minecraft:stone")
        command("clear @s")
        wait(1)
        run("give", f"createdeco:{block_id}", "1")
        wait(3)
        tp(f"{bx + 0.5}", by, f"{bz + 2.5}")
        wait(4)
        reply = run("place", str(bx), str(by), str(bz), "--item", f"createdeco:{block_id}", check=False)
        print(f"place createdeco:{block_id} at {bx},{by},{bz}: {json.dumps(reply)[:220]}")
        wait(5)
        got = block_at(bx, by, bz)
        print(f"  readback {bx},{by},{bz}: {got!r}")
        if got != f"createdeco:{block_id}":
            failures.append(f"{block_id}: placed block read back {got!r}")
        placed.append((block_id, bx, by, bz))
        # Creative placement keeps the hotbar stack; clear it so the loot
        # count below is exactly what the break drops.
        command("clear @s")
        wait(1)

    # Screenshots in the same run: one front view from the south looking north
    # (yaw 180 at this game's yaw-0-is-south convention), and one straight-down
    # view that is yaw-independent.
    if shot_dir:
        os.makedirs(shot_dir, exist_ok=True)
        for name, (x, y, z, yaw, pitch) in {
            "leftovers.png": (gx + 7.5, gy + 2, gz + 11.5, 180, 15),
            "leftovers-top.png": (gx + 7.5, gy + 10, gz + 0.5, 0, 90),
        }.items():
            tp(f"{x}", f"{y}", f"{z}", yaw, pitch)
            wait(10)
            run("screenshot", f"{shot_dir}/{name}", check=False)
            path = f"{shot_dir}/{name}"
            if os.path.exists(path):
                digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
                print(f"sha256 {digest} {path}")
                print(f"SHOT:{path}")
            else:
                print(f"  screenshot {name} was not written (parsed states above remain primary)")

    # Loot: each id is distinct, so its inventory count must be exactly 1
    # after its own break; no clearing between breaks is needed.
    command("gamemode survival @s")
    command("clear @s")
    run("give", "minecraft:iron_pickaxe", "1")
    wait(5)
    run("select", "minecraft:iron_pickaxe")
    for block_id, bx, by, bz in placed:
        tp(f"{bx + 0.5}", f"{by + 1}", f"{bz + 1.5}", 0, 45)
        wait(5)
        reply = run("break", str(bx), str(by), str(bz), check=False)
        wait(10)
        inv = counts().get(f"createdeco:{block_id}", 0)
        for attempt in range(1, 4):
            if inv == 1:
                break
            pos = (reply.get("on_ground") or [{}])[0].get("pos")
            print(f"  {block_id} not looted yet (inv={inv}, on_ground={pos}); attempt {attempt}")
            if pos:
                tp(f"{pos[0]}", f"{pos[1]}", f"{pos[2]}")
            else:
                tp(f"{bx + 0.5}", f"{by + 1}", f"{bz + 0.5}")
            wait(20)
            inv = counts().get(f"createdeco:{block_id}", 0)
        print(f"  {block_id} looted {inv} after the survival break")
        if inv != 1:
            failures.append(f"{block_id}: looted {inv}, expected exactly 1")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    print(
        f"LEFTOVER PASS: {len(LEFTOVER_BLOCKS)} carried metal-leftover blocks placed and read back "
        "by exact id, and each survival break looted exactly one item"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
