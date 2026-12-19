#!/usr/bin/env python3
"""Craft the carried support and shaped recipes in a real crafting table.

Called by tools/e2e.sh with the open game's control socket. Cases:

1. negative control: the plus pattern plus one filled corner -> result empty
   (the grid is live, so an empty result is the recipe's answer);
2. iron: " b "/"b b"/" b " with minecraft:iron_ingot -> exactly 4
   createdeco:iron_support in slot 200, ingredients consumed exact;
3. copper: same pattern with minecraft:copper_ingot -> exactly 4
   createdeco:copper_support, ingredients consumed exact;
4. shaped: every `minecraft:crafting_shaped` recipe shipped in
   data/createdeco/recipe/ is placed from its own pattern (cells read from
   the JSON) and must yield its exact result id and count with the
   ingredients consumed; the same cells with minecraft:bricks must yield the
   vanilla brick counterpart and never a createdeco result (the
   differential that makes the pattern assertion non-vacuous);
5. parent differential: create_reborn:zinc_ingot cannot be given at all
   (blocked(parent-surface: create_reborn:zinc_ingot) — our parent port has
   landed no zinc surface), so no zinc_support can appear;
6. locked door: minecraft:copper_door + minecraft:redstone_torch in any two
   cells -> 1 createdeco:locked_copper_door (both consumed), and the copper
   door alone leaves slot 200 empty.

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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# The vanilla brick recipe each carried shaped recipe mirrors: same pattern,
# vanilla ingredient. Asserting it exactly is what proves the cells are right;
# "no createdeco result" alone would also pass on a wrong pattern.
VANILLA_TWIN = {
    "cracked_red_brick_slab": ("minecraft:brick_slab", 6),
    "cracked_red_brick_stairs": ("minecraft:brick_stairs", 4),
    "cracked_red_brick_wall": ("minecraft:brick_wall", 6),
}


def shaped_recipes():
    """(recipe id, cells, ingredient, result id, count) for every shipped shaped recipe."""
    rows = []
    for path in sorted((ROOT / "data" / "createdeco" / "recipe").glob("*.json")):
        recipe = json.loads(path.read_text())
        if recipe.get("type") != "minecraft:crafting_shaped":
            continue
        pattern = recipe["pattern"]
        key = recipe["key"]
        symbols = {ch for row in pattern for ch in row if ch != " "}
        if len(symbols) != 1 or len(key) != 1:
            raise SystemExit(
                f"shaped recipe {path.stem}: expected one symbol, got {sorted(symbols)} / {sorted(key)}"
            )
        symbol = symbols.pop()
        ingredient = key[symbol]
        if isinstance(ingredient, dict):
            ingredient = ingredient.get("item") or ingredient.get("tag")
        # Scope to this slice's family: the cracked-brick shaped recipes. The
        # support recipes are shaped too and are proven by their own cases above.
        if ingredient != "createdeco:cracked_red_bricks":
            continue
        cells = [
            100 + row * 3 + col
            for row, line in enumerate(pattern)
            for col, ch in enumerate(line)
            if ch == symbol
        ]
        # Anchor the pattern at the bottom of the grid (the brief's slab case:
        # three cracked bricks in the bottom row). A shaped recipe matches at
        # any offset, so this proves the offset rule in game, not just the
        # canonical top-left placement.
        shift = (3 - len(pattern)) * 3
        cells = [cell + shift for cell in cells]
        result = recipe["result"]
        rows.append((path.stem, cells, ingredient, result["id"], int(result.get("count", 1))))
    return rows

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


def fill_hotbar_items(items):
    """Clear the inventory and put one of each item in its own hotbar slot."""
    command("clear @s")
    wait(2)
    for hb, item in enumerate(items):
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


def shaped_case(recipe, cells, ingredient, expected_item, expected_count):
    print(f"case {recipe}: {len(cells)} {ingredient} at cells {cells}")
    fill_hotbar(ingredient, len(cells))
    open_table()
    if not place_cells(ingredient, cells):
        raise SystemExit(f"crafting menu kept closing during {recipe} placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != expected_item or got.get("count") != expected_count:
        failures.append(
            f"{recipe}: expected {expected_count} {expected_item} in slot 200, observed {got}"
        )
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(f"{recipe} did not consume its ingredients ({left} grid cells left)")
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)
    if not got or got.get("item") != expected_item or got.get("count") != expected_count:
        return
    inv = counts()
    print(f"  inventory after {recipe}: {json.dumps(inv)}")
    if inv.get(expected_item, 0) != expected_count:
        failures.append(
            f"inventory holds {inv.get(expected_item, 0)} {expected_item}, expected {expected_count}"
        )
    if inv.get(ingredient, 0) != 0:
        failures.append(
            f"{inv.get(ingredient, 0)} {ingredient} left, ingredients not consumed exact"
        )


def shaped_control(recipe, cells, vanilla_item, vanilla_count):
    print(f"case {recipe} control: the same cells with minecraft:bricks")
    fill_hotbar("minecraft:bricks", len(cells))
    open_table()
    if not place_cells("minecraft:bricks", cells):
        raise SystemExit(f"crafting menu kept closing during {recipe} control placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got and str(got.get("item", "")).startswith("createdeco:"):
        failures.append(f"{recipe} control: vanilla bricks crafted a createdeco result {got}")
    if not got or got.get("item") != vanilla_item or got.get("count") != vanilla_count:
        failures.append(
            f"{recipe} control: expected the vanilla twin {vanilla_count} {vanilla_item}, observed {got}"
        )
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)


def nugget_case():
    """The jar's shapeless netherite_nugget_from_netherite_ingot: one
    minecraft:netherite_ingot anywhere in the grid -> 9 createdeco:netherite_nugget,
    and a netherite scrap in the same cell must yield no createdeco result."""
    print("case netherite_nugget: 1 minecraft:netherite_ingot in one grid cell -> 9 createdeco:netherite_nugget")
    fill_hotbar("minecraft:netherite_ingot", 1)
    open_table()
    if not place_cells("minecraft:netherite_ingot", [104]):
        raise SystemExit("crafting menu kept closing during netherite_nugget placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != "createdeco:netherite_nugget" or got.get("count") != 9:
        failures.append(
            f"netherite_nugget: expected 9 createdeco:netherite_nugget in slot 200, observed {got}"
        )
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(f"netherite_nugget did not consume its ingredient ({left} grid cells left)")
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)
    if got and got.get("item") == "createdeco:netherite_nugget" and got.get("count") == 9:
        inv = counts()
        print(f"  inventory after netherite_nugget: {json.dumps(inv)}")
        if inv.get("createdeco:netherite_nugget", 0) != 9:
            failures.append(
                f"inventory holds {inv.get('createdeco:netherite_nugget', 0)} netherite_nugget, expected 9"
            )
        if inv.get("minecraft:netherite_ingot", 0) != 0:
            failures.append(
                f"{inv.get('minecraft:netherite_ingot', 0)} netherite_ingot left, ingredient not consumed exact"
            )

    print("case netherite_nugget control: minecraft:netherite_scrap in the same cell")
    fill_hotbar("minecraft:netherite_scrap", 1)
    open_table()
    if not place_cells("minecraft:netherite_scrap", [104]):
        raise SystemExit("crafting menu kept closing during netherite_nugget control placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got and str(got.get("item", "")).startswith("createdeco:"):
        failures.append(f"netherite_nugget control: scrap crafted a createdeco result {got}")
    elif got:
        print(f"  note: scrap produced a non-createdeco result {got}")
    else:
        print("  OK: scrap leaves slot 200 empty")
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)


def door_case():
    """The jar's shapeless locked_copper_door: one minecraft:copper_door plus one
    minecraft:redstone_torch in any two cells -> 1 createdeco:locked_copper_door,
    both consumed; a copper door without the torch yields no createdeco result."""
    print(
        "case locked_copper_door: 1 minecraft:copper_door + 1 minecraft:redstone_torch "
        "-> 1 createdeco:locked_copper_door"
    )
    fill_hotbar_items(["minecraft:copper_door", "minecraft:redstone_torch"])
    open_table()
    if not place_cells("minecraft:copper_door", [104]):
        raise SystemExit("crafting menu kept closing during locked_copper_door placement")
    if not place_cells("minecraft:redstone_torch", [100]):
        raise SystemExit("crafting menu kept closing during locked_copper_door torch placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != "createdeco:locked_copper_door" or got.get("count") != 1:
        failures.append(
            "locked_copper_door: expected 1 createdeco:locked_copper_door in slot 200, "
            f"observed {got}"
        )
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(
                f"locked_copper_door did not consume its ingredients ({left} grid cells left)"
            )
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)
    inv = counts()
    print(f"  inventory after locked_copper_door: {json.dumps(inv)}")
    if inv.get("createdeco:locked_copper_door", 0) != 1:
        failures.append(
            "inventory holds "
            f"{inv.get('createdeco:locked_copper_door', 0)} locked_copper_door, expected 1"
        )
    if inv.get("minecraft:copper_door", 0) != 0 or inv.get("minecraft:redstone_torch", 0) != 0:
        failures.append(
            "copper_door/redstone_torch left, ingredients not consumed exact: " + json.dumps(inv)
        )

    # Control: the copper door alone is no createdeco recipe.
    print("case locked_copper_door control: the copper door alone")
    fill_hotbar("minecraft:copper_door", 1)
    open_table()
    if not place_cells("minecraft:copper_door", [104]):
        raise SystemExit("crafting menu kept closing during locked_copper_door control")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got and str(got.get("item", "")).startswith("createdeco:"):
        failures.append(f"locked_copper_door control: copper door alone crafted {got}")
    elif got:
        print(f"  note: copper door alone produced a non-createdeco result {got}")
    else:
        print("  OK: copper door alone leaves slot 200 empty")
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)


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
        + (" (selftest, must fail)" if SELFTEST else "")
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

    # 4. Shaped: every carried crafting_shaped recipe from its own pattern,
    # then the same cells with vanilla bricks (the non-vacuous differential).
    print("== shaped: every carried crafting_shaped recipe from its own pattern ==")
    shaped = shaped_recipes()
    if not shaped:
        failures.append("no shaped crafting recipes found under data/createdeco/recipe")
    for recipe, cells, ingredient, result, count in shaped:
        shaped_case(recipe, cells, ingredient, result, count)
        twin = VANILLA_TWIN.get(recipe)
        if twin is None:
            failures.append(f"{recipe}: no vanilla twin recorded for the differential")
        else:
            shaped_control(recipe, cells, *twin)

    # 4b. Shapeless: one netherite ingot breaks into nine netherite nuggets,
    # with a netherite scrap in the same cell as the control.
    nugget_case()

    # 4c. Shapeless: a copper door plus a redstone torch lock into one door,
    # both consumed; the copper door alone is the control.
    door_case()

    # 5. Parent differential: the create_reborn zinc surface does not exist,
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
print("CRAFT PASS: iron + copper supports crafted exact (4 out, 4 consumed), every carried shaped recipe crafted exact with its vanilla twin as control, netherite ingot -> 9 netherite nuggets (scrap control empty), copper door + torch -> 1 locked copper door (door-alone control empty), corner control empty, parent zinc refused")
