#!/usr/bin/env python3
"""Craft the two slice-1 supports in a real crafting table.

Called by tools/e2e.sh with the open game's control socket. Cases:

1. negative control: the plus pattern plus one filled corner -> result empty
   (the grid is live, so an empty result is the recipe's answer);
2. iron: " b "/"b b"/" b " with minecraft:iron_ingot -> exactly 4
   createdeco:iron_support in slot 200, ingredients consumed exact;
3. copper: same pattern with minecraft:copper_ingot -> exactly 4
   createdeco:copper_support, ingredients consumed exact;
4. parent differential: create_reborn:zinc_ingot cannot be given at all
   (blocked(parent-surface: create_reborn:zinc_ingot) — our parent port has
   landed no zinc surface), so no zinc_support can appear.

SELFTEST=1 inverts case 2's expectation (names the observed slot-200 stack
and exits 1). Ingredients are placed by filling distinct hotbar slots first
(item replace), then click-slot picking each stack onto the cursor and into
its grid cell (slots 100..108 row-major, result 200), the proven crystalix
pattern for repeated same-item ingredients.
"""
import json
import os
import subprocess
import sys

sock, ctl, gx, gy, gz = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
SELFTEST = os.environ.get("SELFTEST", "0") == "1"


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


def screen_slots():
    screen = run("screen")
    return screen.get("slots", [])


def result_stack():
    for slot in screen_slots():
        if slot.get("slot") == 200 and slot.get("item"):
            return slot
    return None


def grid_nonempty():
    return sum(1 for s in screen_slots() if 100 <= s.get("slot", -1) <= 108 and s.get("item"))


def open_table():
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)
    run("setblock", gx, gy, gz, "minecraft:air")
    run("setblock", gx, gy, gz, "minecraft:crafting_table")
    wait(2)
    command(f"tp @s {float(gx) - 0.5} {gy} {float(gz) + 0.5}")
    wait(3)
    for attempt in range(4):
        command(f"tp @s {float(gx) - 0.5} {gy} {float(gz) + 0.5}")
        wait(3)
        run("interact", gx, gy, gz)
        wait(4)
        for _ in range(6):
            if screen_slots():
                scr = run("screen")
                print(f"  opened screen keys={list(scr.keys())} slots={json.dumps(screen_slots())[:500]}")
                return
            wait(2)
        print(f"  table-open attempt {attempt + 1} did not open; retrying")
    raise SystemExit("the crafting table did not open a menu")


def fill_hotbar(item, n):
    command("clear @s")
    wait(2)
    for hb in range(n):
        reply = command(f"item replace entity @s hotbar.{hb} with {item} 1")
        print(f"  put {item} -> hotbar.{hb}: {json.dumps(reply)[:160]}")
        wait(1)


def find_ingredient(item):
    """First player-inventory slot (0..35) holding `item` in the open menu."""
    for slot in screen_slots():
        n = slot.get("slot", -1)
        if 0 <= n <= 35 and slot.get("item") == item:
            return n
    return None


def place_cells(item, cells):
    """Place one ingredient per grid cell; False if the menu closed midway."""
    for cell in cells:
        src = find_ingredient(item)
        if src is None:
            print(f"  no {item} left in inventory for cell {cell}")
            return False
        run("click-slot", str(src))
        wait(3)
        scr = run("screen", check=False)
        if not screen_slots():
            print(f"  menu closed before placing cell {cell}")
            return False
        run("click-slot", str(cell))
        wait(3)
    return True


def place_plus(item, extra_corner=False):
    cells = [101, 103, 105, 107]  # hollow plus: centre 104 stays empty (jar 'b b')
    if extra_corner:
        cells = [100] + cells
    for attempt in range(3):
        if place_cells(item, cells):
            break
        print(f"  placement attempt {attempt + 1} interrupted (menu closed); reopening")
        # Grid contents return to the inventory when the menu closes; clear any
        # partially filled grid in the reopened menu by closing once more.
        try:
            run("close", check=False)
        except SystemExit:
            pass
        wait(3)
        open_table()
    else:
        raise SystemExit("crafting menu kept closing during placement")
    wait(5)
    print("  grid after place: " + json.dumps(
        [s for s in screen_slots() if 100 <= s.get("slot", -1) <= 108]))


def counts():
    return run("inventory").get("counts", {})


def craft_case(label, ingredient, expected_item, expected_count, extra_corner=False):
    print(f"case {label}: fill hotbar with {ingredient}, open table, place plus pattern"
          + (" + corner" if extra_corner else ""))
    fill_hotbar(ingredient, 6 if extra_corner else 4)
    open_table()
    place_plus(ingredient, extra_corner)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    return got


failures = []

# Startup recipe-load diagnostics (text only): any createdeco recipe error
# at load would explain an empty result slot before placement is blamed.
try:
    loglines = run("logs", "--lines", "8000", check=False)
    text = json.dumps(loglines)
    hits = [ln for ln in str(text).split("\\n") if "recipe" in ln.lower() and ("createdeco" in ln or "invalid" in ln.lower() or "error" in ln.lower())]
    print("startup recipe diagnostic lines:")
    for ln in hits[:20]:
        print("  ", ln[:300])
    if not hits:
        print("   (none)")
except SystemExit:
    print("startup recipe diagnostic unavailable")


print("recipe give createdeco:iron_support ->",
      json.dumps(command("recipe give @s createdeco:iron_support"))[:300])
print("recipe give createdeco:copper_support ->",
      json.dumps(command("recipe give @s createdeco:copper_support"))[:300])
print("recipe give minecraft:iron_trapdoor ->",
      json.dumps(command("recipe give @s minecraft:iron_trapdoor"))[:300])

# 0. Vanilla differential in the SAME harness: 2x2 iron ingots -> iron_block.
print("case vanilla differential: 2x2 minecraft:iron_ingot -> minecraft:iron_trapdoor (wins over iron_block)")
fill_hotbar("minecraft:iron_ingot", 4)
open_table()
ok = place_cells("minecraft:iron_ingot", [100, 101, 103, 104])
print(f"  vanilla placement complete: {ok}")
wait(10)
got = result_stack()
print(f"  vanilla slot 200 result: {json.dumps(got)}")
if not got or got.get("item") != "minecraft:iron_trapdoor" or got.get("count") != 1:
    failures.append(f"VANILLA differential failed in same harness: expected 1 minecraft:iron_trapdoor (2x2 ingots; trapdoor wins over iron_block), observed {got}")
else:
    print("  OK: vanilla 2x2 iron_trapdoor crafts in this harness")
    run("click-slot", "200", "shift"); wait(3)
try:
    run("close", check=False)
except SystemExit:
    pass
wait(2)

# 1. Negative control: plus pattern with a filled corner crafts nothing.
got = craft_case("corner-filled control", "minecraft:iron_ingot", None, 0, extra_corner=True)
if got is not None:
    failures.append(f"corner-filled grid crafted {got.get('count')} {got.get('item')}, expected empty result")
else:
    print("  OK: corner-filled grid leaves slot 200 empty")
try:
    run("close", check=False)
except SystemExit:
    pass
wait(2)

# 2. Iron support: exact jar recipe.
got = craft_case("iron_support", "minecraft:iron_ingot", "createdeco:iron_support", 4)
want_item = "createdeco:copper_support" if SELFTEST else "createdeco:iron_support"
if not got or got.get("item") != want_item or got.get("count") != 4:
    failures.append(
        f"iron craft: expected 4 {want_item} in slot 200, observed {got}"
        + (" (SELFTEST inverted expectation)" if SELFTEST else "")
    )
elif not SELFTEST:
    run("click-slot", "200", "shift")
    wait(3)
    left = grid_nonempty()
    print(f"  grid cells left after taking result: {left}")
    if left != 0:
        failures.append(f"iron craft did not consume ingredients ({left} grid cells left)")
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)
    inv = counts()
    print(f"  inventory after iron craft: {json.dumps(inv)}")
    if inv.get("createdeco:iron_support", 0) != 4:
        failures.append(f"inventory holds {inv.get('createdeco:iron_support', 0)} iron_support, expected 4")
    if inv.get("minecraft:iron_ingot", 0) != 0:
        failures.append(f"{inv.get('minecraft:iron_ingot', 0)} iron_ingot left, ingredients not consumed exact")

# 3. Copper support: exact jar recipe.
if not SELFTEST:
    got = craft_case("copper_support", "minecraft:copper_ingot", "createdeco:copper_support", 4)
    if not got or got.get("item") != "createdeco:copper_support" or got.get("count") != 4:
        failures.append(f"copper craft: expected 4 createdeco:copper_support in slot 200, observed {got}")
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(f"copper craft did not consume ingredients ({left} grid cells left)")
        try:
            run("close", check=False)
        except SystemExit:
            pass
        wait(3)
        inv = counts()
        print(f"  inventory after copper craft: {json.dumps(inv)}")
        if inv.get("createdeco:copper_support", 0) != 4:
            failures.append(f"inventory holds {inv.get('createdeco:copper_support', 0)} copper_support, expected 4")
        if inv.get("minecraft:copper_ingot", 0) != 0:
            failures.append(f"{inv.get('minecraft:copper_ingot', 0)} copper_ingot left, ingredients not consumed exact")

    # 4. Parent differential: the create_reborn zinc surface does not exist,
    # so the parent-bound zinc_support recipe cannot be crafted in game.
    command("clear @s")
    wait(2)
    reply = run("give", "create_reborn:zinc_ingot", "1", check=False)
    wait(3)
    inv = counts()
    print(f"  give create_reborn:zinc_ingot reply: {json.dumps(reply)[:300]}")
    print(f"  inventory after refused give: {json.dumps(inv)}")
    if inv.get("create_reborn:zinc_ingot", 0) != 0 or inv.get("createdeco:zinc_support", 0) != 0:
        failures.append("create_reborn:zinc_ingot unexpectedly landed — parent surface exists?")
    else:
        print("  OK: create_reborn:zinc_ingot refused/absent — zinc_support blocked(parent-surface: create_reborn:zinc_ingot)")

if failures:
    for failure in failures:
        print("FAIL:", failure)
    sys.exit(1)
print("CRAFT PASS: iron + copper supports crafted exact (4 out, 4 consumed), corner control empty, parent zinc refused")
