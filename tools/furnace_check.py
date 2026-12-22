#!/usr/bin/env python3
"""Smelt and blast minecraft:bricks into createdeco:cracked_red_bricks.

Called by tools/e2e.sh with the open game's control socket and the position
the harness may place a furnace at. Slots are Horizon's container ids:
300 input, 301 fuel, 302 result (the furnace menu's three slots).

Legs:

1. furnace: one minecraft:bricks in slot 300 and one coal in 301 cook into
   createdeco:cracked_red_bricks x1 in 302 (200 ticks); the 300 input is
   emptied and taking the result raises the inventory count by exactly one;
2. blast furnace: the same input cooks in 100 ticks;
3. control: minecraft:stone in a furnace with fuel produces no
   createdeco:cracked_red_bricks (the differential for the legs above).

Usage: python3 tools/furnace_check.py SOCK CTL X Y Z
"""
from __future__ import annotations

import json
import subprocess
import sys

INPUT = 300
FUEL = 301
RESULT = 302
OUTPUT = "createdeco:cracked_red_bricks"
BRICKS = "minecraft:bricks"
FUEL_ITEM = "minecraft:coal"
# Ticks waited per station: the cook time plus a margin.
COOK = {"minecraft:furnace": 220, "minecraft:blast_furnace": 120}


def main() -> int:
    sock, ctl = sys.argv[1], sys.argv[2]
    x, y, z = (int(v) for v in sys.argv[3:6])

    def run(*args: str) -> dict:
        out = subprocess.run([ctl, "--socket", sock, *args], text=True, capture_output=True)
        try:
            return json.loads(out.stdout)
        except json.JSONDecodeError:
            raise SystemExit(f"FURNACE FAIL: ctl {' '.join(args)}: {out.stdout}{out.stderr}")

    def wait(ticks: int = 2) -> None:
        run("wait", str(ticks))

    def screen_slots() -> list[dict]:
        return run("screen").get("slots", [])

    def menu_open() -> bool:
        ids = {int(entry.get("slot", -1)) for entry in screen_slots()}
        return {INPUT, FUEL, RESULT} <= ids

    def menu() -> dict:
        """Assert the furnace menu is open: its three slots are listed.

        `Game.container` is not the guard (it holds the block position, not a
        count, and only for some containers); `inventory_slots.rs` extends
        300..303 whenever the open block entity is a furnace, so the slot ids
        are the honest check.
        """
        if not menu_open():
            ids = sorted(int(entry.get("slot", -1)) for entry in screen_slots())
            raise SystemExit(f"FURNACE FAIL: no furnace menu is open (slots={ids})")
        return {"slots": screen_slots()}

    def stack(slot: int) -> dict | None:
        """The stack in a slot, or None: `screen` lists empty slots flat."""
        for entry in menu()["slots"]:
            if int(entry.get("slot", -1)) == slot and entry.get("item"):
                return {"item": entry["item"], "count": int(entry.get("count", 0))}
        return None

    def counts() -> dict[str, int]:
        return run("inventory").get("counts", {})

    def close() -> None:
        # Closing is answered a tick or two later; wait until the screen
        # really reports playing, or a later click lands in the old menu.
        for _ in range(12):
            try:
                run("close")
            except SystemExit:
                pass
            wait(3)
            if run("screen").get("screen") == "playing":
                return
        raise SystemExit(f"FURNACE FAIL: the menu did not close: {run('screen')}")

    def open_station(block: str) -> None:
        close()
        run("command", "clear @s")
        run("command", "kill @e[type=minecraft:item]")
        wait(2)
        # Opening is a client interact answered on a later tick and it fails
        # transiently (the ironfurnaces lesson): re-assert the block and the
        # player's spot, then retry instead of ending the leg on one miss.
        for attempt in range(1, 6):
            run("setblock", str(x), str(y), str(z), block)
            run("command", f"tp @s {x - 0.5} {y} {z + 0.5}")
            wait(2)
            run("look-at-block", str(x), str(y), str(z))
            wait(2)
            run("interact", str(x), str(y), str(z))
            wait(6)
            if menu_open():
                return
            print(f"  {block} did not open (attempt {attempt}/5)", flush=True)
            wait(4)
        raise SystemExit(f"FURNACE FAIL: {block} did not open after five attempts")

    def feed(item: str, slot: int, verify: bool = True) -> None:
        source = None
        for entry in run("screen").get("slots", []):
            if int(entry.get("slot", -1)) <= 35 and entry.get("item") == item:
                source = int(entry["slot"])
                break
        if source is None:
            run("give", item, "1")
            wait(2)
            for entry in run("screen").get("slots", []):
                if int(entry.get("slot", -1)) <= 35 and entry.get("item") == item:
                    source = int(entry["slot"])
                    break
        if source is None:
            raise SystemExit(
                f"FURNACE FAIL: {item} is not in the inventory "
                f"({json.dumps(counts(), sort_keys=True)})"
            )
        run("click-slot", str(source))
        wait(1)
        run("click-slot", str(slot))
        wait(2)
        if not verify:
            # The fuel slot empties as the furnace takes the coal into its
            # burn state, so only the cooked result can prove it landed.
            return
        got = stack(slot)
        if got is None or got.get("item") != item or int(got.get("count", 0)) != 1:
            raise SystemExit(f"FURNACE FAIL: slot {slot} does not hold one {item}: {got}")

    def cook(block: str, ingredient: str, ticks: int) -> dict | None:
        open_station(block)
        feed(ingredient, INPUT)
        feed(FUEL_ITEM, FUEL, verify=False)
        wait(ticks)
        result = stack(RESULT)
        print(f"  {block} {ingredient}: result slot {RESULT} after {ticks} ticks: {json.dumps(result)}")
        return result

    for block, ticks in COOK.items():
        result = cook(block, BRICKS, ticks)
        if not result or result.get("item") != OUTPUT or int(result.get("count", 0)) != 1:
            raise SystemExit(
                f"FURNACE FAIL: {block} cooked {json.dumps(result)}, expected {OUTPUT} x1"
            )
        left = stack(INPUT)
        if left is not None and int(left.get("count", 0)) > 0:
            raise SystemExit(f"FURNACE FAIL: the {INPUT} input was not consumed: {left}")
        before = counts().get(OUTPUT, 0)
        run("click-slot", str(RESULT))
        wait(1)
        free = None
        for entry in run("screen").get("slots", []):
            slot = int(entry.get("slot", -1))
            if slot <= 35 and not entry.get("item"):
                free = slot
                break
        if free is None:
            raise SystemExit("FURNACE FAIL: no empty inventory slot for the cooked result")
        run("click-slot", str(free))
        wait(2)
        after = counts().get(OUTPUT, 0)
        if after != before + 1:
            raise SystemExit(
                f"FURNACE FAIL: the inventory holds {after} {OUTPUT}, expected {before + 1}"
            )
        print(f"PASS {block}: {OUTPUT} x1 cooked from {BRICKS}, the input was consumed, the result taken")

    # Control: fuel and stone, no createdeco output. Stone has its own vanilla
    # recipe (smooth stone), so a non-empty result proves the furnace ran and
    # the differential is real; the assertion is that it is never our output.
    result = cook("minecraft:furnace", "minecraft:stone", COOK["minecraft:furnace"])
    if result is None:
        raise SystemExit(
            "FURNACE FAIL: the stone control produced nothing - the furnace did not run, "
            "so the control proves nothing"
        )
    if result.get("item", "").startswith("createdeco:"):
        raise SystemExit(f"FURNACE FAIL: stone cooked a createdeco output {json.dumps(result)}")
    print(f"  control: stone in the furnace yields {json.dumps(result)} and no createdeco output")
    close()
    print(
        f"FURNACE PASS: {BRICKS} smelts and blasts into {OUTPUT} x1 exact "
        "(input consumed, result taken); stone yields no createdeco output"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
