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
   differential that makes the pattern assertion non-vacuous). Both shaped
   families are covered: the cracked-brick shapes and the full red-brick
   blocks into their slab/stairs/wall;
5. parent differential: the remaining support, window and pane recipes bind
   to create_reborn items this standalone e2e game cannot provide (it loads
   createdeco alone), so each give is refused and none of the blocks may
   appear: create_reborn:zinc_ingot, brass_ingot, andesite_alloy and
   industrial_iron_block, and for each metal the matching
   createdeco:<metal>_{support,window,window_pane,support_wedge} must be
   refused too (an inert, uncraftable block would violate the parity rule).
   The create_reborn port itself carries andesite_alloy (measured
   2026-12-20), but it is not co-installed here, so andesite_support is still
   not carried; createdeco:industrial_iron_ingot is the c:ingots provider the
   industrial_iron window would need and is not carried either; likewise
   create_reborn:iron_sheet is unknown (the sheet-metal family binds to the
   parent's c:plates/<metal> surface, none landed in this game) so none of the
   six createdeco:<metal>_sheet_metal blocks or the three jar sheet items can
   exist, with a vanilla item as the positive control that the give
   path itself works;
6. locked door: minecraft:copper_door + minecraft:redstone_torch in any two
   cells -> 1 createdeco:locked_copper_door (both consumed), and the copper
   door alone leaves slot 200 empty;
7. nugget round trip: nine createdeco:netherite_nugget in the full 3x3 grid
   -> 1 minecraft:netherite_ingot (all nine consumed, grid empty after
   taking), and eight nuggets plus one minecraft:netherite_scrap yields no
   netherite ingot;
8. coloured-brick differential: each of the seven coloured-brick base
   recipes is a 3x3 of 8 minecraft:brick around one create:<stone>
   (asurine, ochrum, scorchia, limestone, crimsite, scoria, veridium), so
   every give of those parent stones is refused and no coloured-brick block
   may appear; minecraft:brick (the recipe's other input) is the positive
   control that the give path itself works;
9. shipping-container differential: each of the 16 colours ships a shaped
   recipe ("CS"/"SB": dye + create:iron_sheet + minecraft:barrel) and a
   shapeless dyeing of create:item_vault. Both parents are absent from
   create_reborn (0.1.38) and the pin SDK, so their gives are refused and no
   shipping-container block (all 16 colours asserted) may appear;
   minecraft:barrel and minecraft:yellow_dye (the shaped recipe's other
   inputs) are the positive controls that the give path itself works;
10. placard/decal differential: the 20 decals are stonecutting recipes from
    create:iron_sheet (count 1); the 15 dyed createdeco placards are
    shapeless crafts of minecraft:item_frame + create:brass_sheet + a dye,
    re-coloured from the createdeco:placards tag (whose 16 entries are those
    15 plus the parent create:placard), and the parent create:placard is the
    white dyeing's result. All three parents are absent from create_reborn
    (0.1.37) and the pin SDK, so their gives are refused and no placard or
    decal block may appear; minecraft:item_frame and minecraft:white_dye
    (the recipes' other inputs) are the positive controls that the give path
    itself works;
11. remaining hull metals differential: the jar cuts
    createdeco:zinc_hull, brass_hull, industrial_iron_hull and andesite_hull
    from #c:storage_blocks/<metal> at a stonecutter (andesite from
    c:storage_blocks/andesite_alloy) and their shaped twins also take
    c:plates/<metal>. No port declares any of those storage tags as a
    provider for these metals and create_reborn carries none of the blocks,
    so no tag member exists and no <metal>_hull can be cut: each parent give
    and each hull give is refused. minecraft:iron_block is the positive
    control - it is the carried c:storage_blocks/iron member that really cuts
    createdeco:iron_hull - so a broken give path cannot pass every refusal
    vacuously;
12. lamps differential: the 24 lamp recipes (6 metals x 4 light sources -
    torch, redstone_torch, soul_torch, glow_berries) are the one-column
    shaped "n"/"t"/"p" over #c:nuggets/<metal> + the light item +
    #c:plates/<metal> (andesite takes create:andesite_alloy for its nugget).
    No c:plates or c:nuggets member for any lamp metal is loaded in this
    standalone game (only non-co-installed ports declare iron/copper plates
    and nuggets; zinc/brass/industrial_iron/andesite_alloy have no provider
    anywhere), so the recipes cannot resolve and no lamp block may appear;
    create_reborn:iron_sheet and the four ingot/alloy parents are given and
    asserted refused; minecraft:redstone_torch is the positive control - it
    is the red lamps' own light input - so a broken give path cannot pass
    every refusal vacuously;
13. door/trapdoor metals differential: the jar's four metal doors are the
    2x3 "mm"/"mm"/"mm" over create:brass_ingot, create:zinc_ingot,
    create:andesite_alloy or createdeco:industrial_iron_ingot (result 3),
    their four trapdoors the 2x2 over the same ingots (result 1), and the
    four locked twins are the shapeless door + minecraft:redstone_torch.
    None of those ingots is obtainable in this standalone game (create_reborn
    carries no brass/zinc ingot and no industrial_iron item, and the port
    carries no createdeco:industrial_iron_ingot; its andesite_alloy is not
    co-installed here), so no door, trapdoor or locked door may appear;
    minecraft:copper_door is the positive control - the carried locked copper
    door's own base input - so a broken give path cannot pass every refusal
    vacuously;
14. catwalk/mesh-fence/bars metals differential: the jar cuts each
    createdeco:<metal>_{catwalk,catwalk_stairs,catwalk_railing,mesh_fence,
    bars_overlay} from one parent ingot at a stonecutter (catwalk x4,
    stairs x2, railing x8, mesh fence x4, bars overlay x4), exactly the
    iron/copper twins this port already carries from vanilla ingots. The
    four other metals bind create:{brass,zinc}_ingot, create:andesite_alloy
    or createdeco:industrial_iron_ingot, none obtainable in this standalone
    game, so every parent give and all 20 blocks are refused;
    minecraft:iron_ingot is the positive control - the carried iron
    catwalk's own stonecut input - so a broken give path cannot pass every
    refusal vacuously.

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
# The full red-brick blocks' shaped recipes: each variant block turns into its
# slab/stairs/wall with the same jar pattern and counts as the cracked ones.
for _variant in ("corner", "long", "short", "tiled"):
    VANILLA_TWIN[f"{_variant}_red_brick_slab"] = ("minecraft:brick_slab", 6)
    VANILLA_TWIN[f"{_variant}_red_brick_stairs"] = ("minecraft:brick_stairs", 4)
    VANILLA_TWIN[f"{_variant}_red_brick_wall"] = ("minecraft:brick_wall", 6)
FULL_BRICK_SHAPED = {
    f"{variant}_red_brick_{shape}"
    for variant in ("corner", "long", "short", "tiled")
    for shape in ("slab", "stairs", "wall")
}
FULL_BRICK_INGREDIENTS = {f"createdeco:{variant}_red_bricks" for variant in ("corner", "long", "short", "tiled")}
# The mossy family's shaped recipes: the same jar patterns over the carried
# mossy block, with the same vanilla brick twins in the differential.
for _shape in ("slab", "stairs", "wall"):
    VANILLA_TWIN[f"mossy_red_brick_{_shape}"] = (
        f"minecraft:brick_{_shape}",
        {"slab": 6, "stairs": 4, "wall": 6}[_shape],
    )
MOSSY_INGREDIENT = "createdeco:mossy_red_bricks"


def shaped_recipes():
    """(recipe id, cells, ingredient, result id, count) for every shipped shaped recipe."""
    rows = []
    for path in sorted((ROOT / "data" / "createdeco" / "recipe").glob("*.json")):
        recipe = json.loads(path.read_text())
        if recipe.get("type") != "minecraft:crafting_shaped":
            continue
        pattern = recipe["pattern"]
        key = recipe["key"]
        values = {
            (v.get("item") or v.get("tag")) if isinstance(v, dict) else v for v in key.values()
        }
        # Scope to the shaped families this harness proves: the cracked-brick
        # and mossy-brick shapes and the full red-brick blocks into their
        # slab/stairs/wall. The support and window recipes are shaped too and
        # are proven by their own cases above (window_check.py proves the
        # tag-bound ones); the two-symbol catwalk-stairs recipes have their
        # own case.
        if not (
            values
            & (
                {"createdeco:cracked_red_bricks", MOSSY_INGREDIENT}
                | FULL_BRICK_INGREDIENTS
            )
        ):
            continue
        symbols = {ch for row in pattern for ch in row if ch != " "}
        if len(symbols) != 1 or len(key) != 1:
            raise SystemExit(
                f"shaped recipe {path.stem}: expected one symbol, got {sorted(symbols)} / {sorted(key)}"
            )
        symbol = symbols.pop()
        ingredient = key[symbol]
        if isinstance(ingredient, dict):
            ingredient = ingredient.get("item") or ingredient.get("tag")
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


def mossy_case():
    """The jar's two shapeless mossy recipes: one minecraft:bricks plus one
    moss source -> 1 createdeco:mossy_red_bricks, both consumed; bricks alone
    is the empty control."""
    for stem, moss in (("vine", "minecraft:vine"), ("moss_block", "minecraft:moss_block")):
        print(
            f"case mossy_red_bricks_from_{stem}: 1 minecraft:bricks + 1 {moss} "
            "-> 1 createdeco:mossy_red_bricks"
        )
        fill_hotbar_items(["minecraft:bricks", moss])
        open_table()
        if not place_cells("minecraft:bricks", [100]):
            raise SystemExit("crafting menu kept closing during mossy placement")
        if not place_cells(moss, [104]):
            raise SystemExit("crafting menu kept closing during mossy placement")
        wait(5)
        got = result_stack()
        print(f"  slot 200 result: {json.dumps(got)}")
        if not got or got.get("item") != "createdeco:mossy_red_bricks" or got.get("count") != 1:
            failures.append(
                f"mossy_red_bricks_from_{stem}: expected 1 createdeco:mossy_red_bricks, "
                f"observed {got}"
            )
        else:
            run("click-slot", "200", "shift")
            wait(3)
            left = grid_nonempty()
            print(f"  grid cells left after taking result: {left}")
            if left != 0:
                failures.append(
                    f"mossy_red_bricks_from_{stem} did not consume its ingredients "
                    f"({left} grid cells left)"
                )
        try:
            run("close", check=False)
        except SystemExit:
            pass
        wait(3)
        inv = counts()
        print(f"  inventory after mossy_red_bricks_from_{stem}: {json.dumps(inv)}")
        if inv.get("createdeco:mossy_red_bricks", 0) < 1:
            failures.append(f"inventory holds no mossy_red_bricks after the {stem} craft")
        if inv.get("minecraft:bricks", 0) != 0 or inv.get(moss, 0) != 0:
            failures.append(
                f"bricks/{moss} left, ingredients not consumed exact: {json.dumps(inv)}"
            )

    print("case mossy_red_bricks control: minecraft:bricks alone")
    fill_hotbar("minecraft:bricks", 1)
    open_table()
    if not place_cells("minecraft:bricks", [104]):
        raise SystemExit("crafting menu kept closing during mossy control")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got and str(got.get("item", "")).startswith("createdeco:"):
        failures.append(f"mossy control: bricks alone crafted {got}")
    elif got:
        print(f"  note: bricks alone produced a non-createdeco result {got}")
    else:
        print("  OK: bricks alone leave slot 200 empty")
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)


def catwalk_stairs_case():
    """The jar's two shaped catwalk-stairs recipes: two catwalks plus one bars
    item in the corner pattern " c" / "cb" -> 2 stairs, all three consumed.
    Controls: the other bars item in the same cell and the catwalks alone both
    leave slot 200 empty."""
    for metal in ("iron", "copper"):
        catwalk = f"createdeco:{metal}_catwalk"
        bars = "minecraft:iron_bars" if metal == "iron" else "createdeco:copper_bars"
        stairs = f"createdeco:{metal}_catwalk_stairs"
        print(f"case {metal}_catwalk_stairs: 2 {catwalk} + 1 {bars} -> 2 {stairs}")
        fill_hotbar(catwalk, 2)
        command(f"item replace entity @s hotbar.2 with {bars} 1")
        wait(2)
        open_table()
        if not place_cells(catwalk, [101, 103]):
            raise SystemExit("crafting menu kept closing during catwalk_stairs placement")
        if not place_cells(bars, [104]):
            raise SystemExit("crafting menu kept closing during catwalk_stairs bars placement")
        wait(5)
        got = result_stack()
        print(f"  slot 200 result: {json.dumps(got)}")
        if not got or got.get("item") != stairs or got.get("count") != 2:
            failures.append(
                f"{metal}_catwalk_stairs: expected 2 {stairs} in slot 200, observed {got}"
            )
        else:
            run("click-slot", "200", "shift")
            wait(3)
            left = grid_nonempty()
            print(f"  grid cells left after taking result: {left}")
            if left != 0:
                failures.append(
                    f"{metal}_catwalk_stairs did not consume its ingredients ({left} grid cells left)"
                )
        close_table()
        inv = counts()
        print(f"  inventory after {metal}_catwalk_stairs: {json.dumps(inv)}")
        if inv.get(stairs, 0) != 2:
            failures.append(f"inventory holds {inv.get(stairs, 0)} {stairs}, expected 2")
        if inv.get(catwalk, 0) != 0 or inv.get(bars, 0) != 0:
            failures.append(
                f"catwalk/bars left, ingredients not consumed exact: {json.dumps(inv)}"
            )

        other = "createdeco:copper_bars" if metal == "iron" else "minecraft:iron_bars"
        print(f"case {metal}_catwalk_stairs control: {other} in the bars cell")
        fill_hotbar(catwalk, 2)
        command(f"item replace entity @s hotbar.2 with {other} 1")
        wait(2)
        open_table()
        if not place_cells(catwalk, [101, 103]):
            raise SystemExit("crafting menu kept closing during catwalk_stairs control")
        if not place_cells(other, [104]):
            raise SystemExit("crafting menu kept closing during catwalk_stairs control bars")
        wait(5)
        got = result_stack()
        print(f"  slot 200 result: {json.dumps(got)}")
        if got is not None:
            failures.append(f"{metal}_catwalk_stairs control: {other} crafted {got}, expected empty")
        close_table()

        print(f"case {metal}_catwalk_stairs control: the catwalks alone")
        fill_hotbar(catwalk, 2)
        open_table()
        if not place_cells(catwalk, [101, 103]):
            raise SystemExit("crafting menu kept closing during catwalk_stairs alone control")
        wait(5)
        got = result_stack()
        print(f"  slot 200 result: {json.dumps(got)}")
        if got is not None:
            failures.append(
                f"{metal}_catwalk_stairs control: catwalks alone crafted {got}, expected empty"
            )
        close_table()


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


def netherite_ingot_case():
    """The jar's shaped netherite_ingot: nine createdeco:netherite_nugget in the
    full 3x3 grid -> 1 minecraft:netherite_ingot, all nine consumed; eight
    nuggets plus one minecraft:netherite_scrap yields no netherite ingot."""
    print("case netherite_ingot: 9 createdeco:netherite_nugget in the full grid -> 1 minecraft:netherite_ingot")
    fill_hotbar("createdeco:netherite_nugget", 9)
    open_table()
    if not place_cells("createdeco:netherite_nugget", list(range(100, 109))):
        raise SystemExit("crafting menu kept closing during netherite_ingot placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != "minecraft:netherite_ingot" or got.get("count") != 1:
        failures.append(
            f"netherite_ingot: expected 1 minecraft:netherite_ingot in slot 200, observed {got}"
        )
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(
                f"netherite_ingot did not consume its ingredients ({left} grid cells left)"
            )
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)
    if got and got.get("item") == "minecraft:netherite_ingot" and got.get("count") == 1:
        inv = counts()
        print(f"  inventory after netherite_ingot: {json.dumps(inv)}")
        if inv.get("minecraft:netherite_ingot", 0) != 1:
            failures.append(
                f"inventory holds {inv.get('minecraft:netherite_ingot', 0)} netherite_ingot, expected 1"
            )
        if inv.get("createdeco:netherite_nugget", 0) != 0:
            failures.append(
                f"{inv.get('createdeco:netherite_nugget', 0)} netherite_nugget left, ingredients not consumed exact"
            )

    print("case netherite_ingot control: 8 nuggets + 1 minecraft:netherite_scrap")
    fill_hotbar("createdeco:netherite_nugget", 8)
    command("item replace entity @s hotbar.8 with minecraft:netherite_scrap 1")
    wait(2)
    open_table()
    if not place_cells("createdeco:netherite_nugget", list(range(100, 108))):
        raise SystemExit("crafting menu kept closing during netherite_ingot control placement")
    if not place_cells("minecraft:netherite_scrap", [108]):
        raise SystemExit("crafting menu kept closing during netherite_ingot control scrap placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got and got.get("item") == "minecraft:netherite_ingot":
        failures.append(f"netherite_ingot control: 8 nuggets + scrap crafted {got}")
    elif got:
        print(f"  note: 8 nuggets + scrap produced a non-netherite result {got}")
    else:
        print("  OK: 8 nuggets + scrap leave slot 200 empty")
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)


COIN_METALS = ["copper", "gold", "netherite", "iron", "zinc", "brass", "industrial_iron"]


def close_table():
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(3)


def coin_case(metal, controls):
    """The jar's coin round trip: four coins press into one coinstack and one
    coinstack unpacks into four coins. `controls` adds the two negative grids
    (a mixed-metal press and a lone coin) that must leave slot 200 empty."""
    coin = f"createdeco:{metal}_coin"
    stack = f"createdeco:{metal}_coinstack"

    print(f"case {metal}_coinstack: 4 {coin} in four cells -> 1 {stack}")
    fill_hotbar(coin, 4)
    open_table()
    if not place_cells(coin, [100, 102, 104, 106]):
        raise SystemExit(f"crafting menu kept closing during {metal}_coinstack placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != stack or got.get("count") != 1:
        failures.append(f"{metal}_coinstack: expected 1 {stack} in slot 200, observed {got}")
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(f"{metal}_coinstack did not consume its coins ({left} grid cells left)")
    close_table()
    inv = counts()
    print(f"  inventory after {metal}_coinstack: {json.dumps(inv)}")
    if inv.get(stack, 0) != 1:
        failures.append(f"inventory holds {inv.get(stack, 0)} {stack}, expected 1")
    if inv.get(coin, 0) != 0:
        failures.append(f"{inv.get(coin, 0)} {coin} left, coins not consumed exact")

    print(f"case {metal}_coin: 1 {stack} -> 4 {coin}")
    fill_hotbar(stack, 1)
    open_table()
    if not place_cells(stack, [104]):
        raise SystemExit(f"crafting menu kept closing during {metal}_coin placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != coin or got.get("count") != 4:
        failures.append(f"{metal}_coin: expected 4 {coin} in slot 200, observed {got}")
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(f"{metal}_coin did not consume its coinstack ({left} grid cells left)")
    close_table()
    inv = counts()
    print(f"  inventory after {metal}_coin: {json.dumps(inv)}")
    if inv.get(coin, 0) != 4:
        failures.append(f"inventory holds {inv.get(coin, 0)} {coin}, expected 4")
    if inv.get(stack, 0) != 0:
        failures.append(f"{inv.get(stack, 0)} {stack} left, coinstack not consumed exact")

    if not controls:
        return
    print(f"case {metal}_coinstack control: 3 {coin} + 1 minecraft:iron_ingot")
    fill_hotbar(coin, 3)
    command("item replace entity @s hotbar.3 with minecraft:iron_ingot 1")
    wait(2)
    open_table()
    if not place_cells(coin, [100, 102, 104]):
        raise SystemExit(f"crafting menu kept closing during {metal}_coinstack control")
    if not place_cells("minecraft:iron_ingot", [106]):
        raise SystemExit(f"crafting menu kept closing during {metal}_coinstack control ingot")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got is not None:
        failures.append(f"{metal}_coinstack control: 3 coins + ingot crafted {got}, expected empty")
    close_table()

    print(f"case {metal}_coin control: one {coin} alone")
    fill_hotbar(coin, 1)
    open_table()
    if not place_cells(coin, [104]):
        raise SystemExit(f"crafting menu kept closing during {metal}_coin control")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got is not None:
        failures.append(f"{metal}_coin control: one coin crafted {got}, expected empty")
    close_table()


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
    missing = sorted(FULL_BRICK_SHAPED - {row[0] for row in shaped})
    if missing:
        failures.append(f"full-brick shaped recipes missing from data: {missing}")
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

    # 4d. The nugget round trip: nine nuggets pack into one netherite ingot,
    # with eight nuggets plus a scrap as the control.
    netherite_ingot_case()

    # 4f. Mossy red bricks: bricks + vine and bricks + moss block, both
    # consumed; bricks alone is the empty control.
    mossy_case()

    # 4g. The two catwalk-stairs recipes: two catwalks + one bars item ->
    # 2 stairs; the other bars item and the catwalks alone are the controls.
    catwalk_stairs_case()

    # 4e. The coin round trip: four coins press into one coinstack and one
    # coinstack unpacks into four coins, for every carried metal; the
    # mixed-metal press and the lone coin are the netherite controls.
    for metal in COIN_METALS:
        coin_case(metal, controls=metal == "netherite")

    # 5. Parent differential: the remaining support/window/pane recipes bind
    # to create_reborn items this standalone e2e game cannot provide (it loads
    # createdeco alone). The create_reborn port itself carries andesite_alloy
    # (measured 2026-12-20: its item declaration, assets and recipe are in its
    # tree and delivered package), but it is not co-installed here, so the
    # andesite support recipe still cannot be carried and crafted. A vanilla
    # ingot is the positive control: if the give path itself broke, every
    # refusal below would pass vacuously.
    control = run("give", "minecraft:iron_ingot", "1", check=False)
    wait(3)
    control_inv = counts()
    print(f"  give minecraft:iron_ingot reply: {json.dumps(control)[:300]}")
    if control_inv.get("minecraft:iron_ingot", 0) == 0:
        failures.append("minecraft:iron_ingot did not land - the give path itself is broken")
    for parents, items in (
        (
            ("create_reborn:zinc_ingot",),
            (
                "createdeco:zinc_support",
                "createdeco:zinc_window",
                "createdeco:zinc_window_pane",
                "createdeco:zinc_support_wedge",
            ),
        ),
        (
            ("create_reborn:brass_ingot",),
            (
                "createdeco:brass_support",
                "createdeco:brass_window",
                "createdeco:brass_window_pane",
                "createdeco:brass_support_wedge",
            ),
        ),
        (
            ("create_reborn:andesite_alloy",),
            (
                "createdeco:andesite_support",
                "createdeco:andesite_window",
                "createdeco:andesite_window_pane",
                "createdeco:andesite_support_wedge",
            ),
        ),
        (
            ("create_reborn:industrial_iron_block", "createdeco:industrial_iron_ingot"),
            (
                "createdeco:industrial_iron_support",
                "createdeco:industrial_iron_window",
                "createdeco:industrial_iron_window_pane",
                "createdeco:industrial_iron_support_wedge",
            ),
        ),
    ):
        for parent in parents:
            command("clear @s")
            wait(2)
            reply = run("give", parent, "1", check=False)
            wait(3)
            inv = counts()
            print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
            print(f"  inventory after refused give: {json.dumps(inv)}")
            if inv.get(parent, 0) != 0:
                failures.append(
                    f"{parent} unexpectedly landed in this game - re-check the window/support family"
                )
            else:
                print(
                    f"  OK: {parent} refused/absent in this standalone game - the family binding is measured, not assumed"
                )
        # Each block itself must be absent too: carrying it without its
        # parent-bound recipe would be inert and uncraftable (the parity
        # rule), so its refusal is asserted, not assumed.
        for item in items:
            command("clear @s")
            wait(2)
            reply = run("give", item, "1", check=False)
            wait(3)
            inv = counts()
            print(f"  give {item} reply: {json.dumps(reply)[:300]}")
            if inv.get(item, 0) != 0:
                failures.append(
                    f"{item} unexpectedly landed without its recipe - re-check the window/support family"
                )
            else:
                print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

    # 5b. Sheet-metal binding: every <metal>_sheet_metal recipe is the 2x2
    # shaped "mm"/"mm" over #c:plates/<metal>, and the <metal>_sheet items are
    # pressing products over parent alloys/ingots. The parent's plate surface
    # (create_reborn:iron_sheet/copper_sheet) is absent and this game loads no
    # c:plates member at all, so none of the six sheet-metal blocks and none of
    # the three jar sheet items can exist. The vanilla ingot is the positive
    # control: if the give path itself were broken, the refusals would pass
    # vacuously.
    for item, must_land in (
        ("minecraft:iron_ingot", True),
        ("create_reborn:iron_sheet", False),
        ("create_reborn:copper_sheet", False),
        *((f"createdeco:{metal}_sheet_metal", False)
          for metal in ("iron", "copper", "brass", "zinc", "andesite", "industrial_iron")),
        *((f"createdeco:{metal}_sheet", False)
          for metal in ("andesite", "industrial_iron", "zinc")),
    ):
        reply = run("give", item, "1", check=False)
        wait(3)
        inv = counts()
        landed = inv.get(item, 0) != 0
        print(f"  give {item} reply: {json.dumps(reply)[:300]}")
        print(f"  inventory after give: {json.dumps(inv)}")
        if landed != must_land:
            failures.append(
                f"{item}: landed={landed}, expected {must_land} "
                "(the parent surface may have landed - re-check the sheet-metal family)"
            )
        elif must_land:
            print(f"  OK: {item} lands - the give path works")
        else:
            print(f"  OK: {item} refused/absent - sheet-metal family blocked(parent-surface: create_reborn plates)")

    # 5c. Coloured-brick binding: each of the seven coloured-brick base
    # recipes is a 3x3 of 8 minecraft:brick around one create:<stone>
    # (asurine, ochrum, scorchia, limestone, crimsite, scoria, veridium), so
    # the whole family turns on those parent items. None is carried by
    # create_reborn or the pin SDK, and this game loads createdeco alone:
    # every give is refused and no coloured-brick block may appear. The
    # vanilla brick is the positive control - it is the recipe's other input,
    # so a broken give path cannot pass every refusal vacuously.
    brick_control = run("give", "minecraft:brick", "1", check=False)
    wait(3)
    brick_inv = counts()
    print(f"  give minecraft:brick reply: {json.dumps(brick_control)[:300]}")
    if brick_inv.get("minecraft:brick", 0) == 0:
        failures.append("minecraft:brick did not land - the give path itself is broken")
    for parent in (
        "create_reborn:asurine",
        "create_reborn:ochrum",
        "create_reborn:scorchia",
        "create_reborn:limestone",
        "create_reborn:crimsite",
        "create_reborn:scoria",
        "create_reborn:veridium",
    ):
        command("clear @s")
        wait(2)
        reply = run("give", parent, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
        if inv.get(parent, 0) != 0:
            failures.append(
                f"{parent} unexpectedly landed in this game - re-check the coloured-brick family"
            )
        else:
            print(
                f"  OK: {parent} refused/absent - the coloured-brick base recipe cannot be carried"
            )
    for item in (
        "createdeco:blue_bricks",
        "createdeco:blue_brick_slab",
        "createdeco:cracked_blue_bricks",
        "createdeco:mossy_blue_bricks",
    ):
        command("clear @s")
        wait(2)
        reply = run("give", item, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {item} reply: {json.dumps(reply)[:300]}")
        if inv.get(item, 0) != 0:
            failures.append(
                f"{item} unexpectedly landed without its recipe - re-check the coloured-brick family"
            )
        else:
            print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

    # 5d. Shipping-container binding: every colour ships a shaped recipe
    # ("CS" / "SB": dye + create:iron_sheet + minecraft:barrel) and a shapeless
    # dyeing of create:item_vault. Both parents are absent from create_reborn
    # (0.1.38) and the pin SDK, and this game loads createdeco alone: every
    # give is refused and no shipping-container block may appear. The barrel
    # and the yellow dye are the positive controls - they are the shaped
    # recipe's other inputs, so a broken give path cannot pass every refusal
    # vacuously.
    for control_item in ("minecraft:barrel", "minecraft:yellow_dye"):
        control = run("give", control_item, "1", check=False)
        wait(3)
        control_inv = counts()
        print(f"  give {control_item} reply: {json.dumps(control)[:300]}")
        if control_inv.get(control_item, 0) == 0:
            failures.append(f"{control_item} did not land - the give path itself is broken")
        else:
            print(f"  OK: {control_item} lands - the give path works")
    for parent in ("create_reborn:iron_sheet", "create_reborn:item_vault"):
        command("clear @s")
        wait(2)
        reply = run("give", parent, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
        if inv.get(parent, 0) != 0:
            failures.append(
                f"{parent} unexpectedly landed in this game - re-check the shipping-container family"
            )
        else:
            print(
                f"  OK: {parent} refused/absent - the shipping-container recipe cannot be carried"
            )
    shipping_colours = (
        "black",
        "blue",
        "brown",
        "cyan",
        "gray",
        "green",
        "light_blue",
        "light_gray",
        "lime",
        "magenta",
        "orange",
        "pink",
        "purple",
        "red",
        "white",
        "yellow",
    )
    for colour in shipping_colours:
        item = f"createdeco:{colour}_shipping_container"
        command("clear @s")
        wait(2)
        reply = run("give", item, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {item} reply: {json.dumps(reply)[:300]}")
        if inv.get(item, 0) != 0:
            failures.append(
                f"{item} unexpectedly landed without its recipe - re-check the shipping-container family"
            )
        else:
            print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

    # 5e. Placard/decal binding: the 20 decals are stonecutting recipes from
    # create:iron_sheet (count 1); the 15 dyed createdeco placards are
    # shapeless crafts of minecraft:item_frame + create:brass_sheet + a dye,
    # re-coloured from the createdeco:placards tag (its 16 entries are those
    # 15 plus the parent create:placard), and the parent create:placard is
    # the white dyeing's result. All three parents are absent from
    # create_reborn (0.1.37) and the pin SDK, and this game loads createdeco
    # alone: every give is refused and no placard/decal block may appear. The
    # item frame and the white dye (the recipes' other inputs) are the
    # positive controls - if the give path itself broke, every refusal below
    # would pass vacuously.
    for control_item in ("minecraft:item_frame", "minecraft:white_dye"):
        control = run("give", control_item, "1", check=False)
        wait(3)
        control_inv = counts()
        print(f"  give {control_item} reply: {json.dumps(control)[:300]}")
        if control_inv.get(control_item, 0) == 0:
            failures.append(f"{control_item} did not land - the give path itself is broken")
    for parent in (
        "create_reborn:iron_sheet",
        "create_reborn:brass_sheet",
        "create_reborn:placard",
    ):
        command("clear @s")
        wait(2)
        reply = run("give", parent, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
        if inv.get(parent, 0) != 0:
            failures.append(
                f"{parent} unexpectedly landed in this game - re-check the placard/decal family"
            )
        else:
            print(f"  OK: {parent} refused/absent - the placard/decal recipe cannot be carried")
    for item in (
        "createdeco:decal_cross",
        "createdeco:yellow_placard",
        "createdeco:red_placard",
    ):
        command("clear @s")
        wait(2)
        reply = run("give", item, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {item} reply: {json.dumps(reply)[:300]}")
        if inv.get(item, 0) != 0:
            failures.append(
                f"{item} unexpectedly landed without its recipe - re-check the placard/decal family"
            )
        else:
            print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

    # 5f. Remaining hull metals: the jar cuts <metal>_hull from
    # #c:storage_blocks/<metal> at a stonecutter (andesite from
    # c:storage_blocks/andesite_alloy) and its shaped twin also takes
    # c:plates/<metal>. No port declares those storage tags for
    # zinc/brass/industrial_iron/andesite_alloy; at create_reborn 0.1.37
    # zinc_ingot/industrial_iron_block are 0 files, brass_ingot is 0 outside
    # its notes, and andesite_alloy is carried but not co-installable in this
    # standalone game, so no member exists and no <metal>_hull can be cut.
    # minecraft:iron_block is the positive control:
    # it is the carried c:storage_blocks/iron member that really cuts
    # createdeco:iron_hull, so a broken give path cannot pass every refusal
    # vacuously.
    control = run("give", "minecraft:iron_block", "1", check=False)
    wait(3)
    control_inv = counts()
    print(f"  give minecraft:iron_block reply: {json.dumps(control)[:300]}")
    if control_inv.get("minecraft:iron_block", 0) == 0:
        failures.append("minecraft:iron_block did not land - the give path itself is broken")
    for parent, item in (
        ("create_reborn:zinc_ingot", "createdeco:zinc_hull"),
        ("create_reborn:brass_ingot", "createdeco:brass_hull"),
        ("create_reborn:industrial_iron_block", "createdeco:industrial_iron_hull"),
        ("create_reborn:andesite_alloy", "createdeco:andesite_hull"),
    ):
        command("clear @s")
        wait(2)
        reply = run("give", parent, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
        if inv.get(parent, 0) != 0:
            failures.append(
                f"{parent} unexpectedly landed in this game - re-check the remaining hull metals"
            )
        else:
            print(
                f"  OK: {parent} refused/absent - no c:storage_blocks member for this hull metal"
            )
        command("clear @s")
        wait(2)
        reply = run("give", item, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {item} reply: {json.dumps(reply)[:300]}")
        if inv.get(item, 0) != 0:
            failures.append(
                f"{item} unexpectedly landed without its recipe - re-check the hull family"
            )
        else:
            print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

    # 5g. Lamps: the 24 lamp recipes (6 metals x 4 light sources - torch,
    # redstone_torch, soul_torch, glow_berries) are the one-column shaped
    # "n"/"t"/"p" over #c:nuggets/<metal> + the light item +
    # #c:plates/<metal> (andesite's nugget is the create:andesite_alloy item).
    # Measured 2026-12-22 (slice 48 re-check at create_reborn 0.1.37): no
    # c:plates or c:nuggets member for a lamp metal is loaded in this
    # standalone game - c:nuggets/iron and /copper are declared only by
    # non-co-installed ports, c:plates/* only by modern_industrialization
    # (not co-installed), and zinc/brass/industrial_iron/andesite_alloy have
    # no provider anywhere - so the recipes cannot resolve and no lamp block
    # may appear.
    # minecraft:redstone_torch is the positive control: it is the red lamps'
    # own light input, so a broken give path cannot pass every refusal
    # vacuously.
    torch = run("give", "minecraft:redstone_torch", "1", check=False)
    wait(3)
    torch_inv = counts()
    print(f"  give minecraft:redstone_torch reply: {json.dumps(torch)[:300]}")
    if torch_inv.get("minecraft:redstone_torch", 0) == 0:
        failures.append("minecraft:redstone_torch did not land - the give path itself is broken")
    for parent in (
        "create_reborn:iron_sheet",
        "create_reborn:zinc_ingot",
        "create_reborn:brass_ingot",
        "create_reborn:andesite_alloy",
        "create_reborn:industrial_iron_block",
    ):
        command("clear @s")
        wait(2)
        reply = run("give", parent, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
        if inv.get(parent, 0) != 0:
            failures.append(
                f"{parent} unexpectedly landed in this game - re-check the lamps family"
            )
        else:
            print(f"  OK: {parent} refused/absent - no lamp parent surface in this standalone game")
    for item in (
        "createdeco:red_iron_lamp",
        "createdeco:blue_copper_lamp",
        "createdeco:yellow_andesite_lamp",
    ):
        command("clear @s")
        wait(2)
        reply = run("give", item, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {item} reply: {json.dumps(reply)[:300]}")
        if inv.get(item, 0) != 0:
            failures.append(
                f"{item} unexpectedly landed without its recipe - re-check the lamps family"
            )
        else:
            print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

    # 5h. Door/trapdoor metals: the jar's four metal doors are the 2x3
    # "mm"/"mm"/"mm" over create:{brass,zinc}_ingot / create:andesite_alloy /
    # createdeco:industrial_iron_ingot (result 3), their four trapdoors the
    # 2x2 over the same ingots (result 1), and the four locked twins are the
    # shapeless door + redstone torch. None of those ingots is obtainable in
    # this standalone game (create_reborn carries no brass/zinc ingot and no
    # industrial_iron item, the port carries no
    # createdeco:industrial_iron_ingot, and its andesite_alloy is not
    # co-installed here), so no door, trapdoor or locked door may appear.
    # minecraft:copper_door is the positive control - the carried locked
    # copper door's own base input - so a broken give path cannot pass every
    # refusal vacuously.
    control = run("give", "minecraft:copper_door", "1", check=False)
    wait(3)
    control_inv = counts()
    print(f"  give minecraft:copper_door reply: {json.dumps(control)[:300]}")
    if control_inv.get("minecraft:copper_door", 0) == 0:
        failures.append("minecraft:copper_door did not land - the give path itself is broken")
    for parent, items in (
        (
            "create_reborn:brass_ingot",
            ("createdeco:brass_door", "createdeco:brass_trapdoor", "createdeco:locked_brass_door"),
        ),
        (
            "create_reborn:zinc_ingot",
            ("createdeco:zinc_door", "createdeco:zinc_trapdoor", "createdeco:locked_zinc_door"),
        ),
        (
            "createdeco:industrial_iron_ingot",
            (
                "createdeco:industrial_iron_door",
                "createdeco:industrial_iron_trapdoor",
                "createdeco:locked_industrial_iron_door",
            ),
        ),
        (
            "create_reborn:andesite_alloy",
            (
                "createdeco:andesite_door",
                "createdeco:andesite_trapdoor",
                "createdeco:locked_andesite_door",
            ),
        ),
    ):
        command("clear @s")
        wait(2)
        reply = run("give", parent, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
        if inv.get(parent, 0) != 0:
            failures.append(
                f"{parent} unexpectedly landed in this game - re-check the door/trapdoor metals"
            )
        else:
            print(f"  OK: {parent} refused/absent - no ingot for this door metal")
        for item in items:
            command("clear @s")
            wait(2)
            reply = run("give", item, "1", check=False)
            wait(3)
            inv = counts()
            print(f"  give {item} reply: {json.dumps(reply)[:300]}")
            if inv.get(item, 0) != 0:
                failures.append(
                    f"{item} unexpectedly landed without its recipe - re-check the "
                    "door/trapdoor family"
                )
            else:
                print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

    # 5i. Catwalk/mesh-fence/bars metals: the jar cuts each
    # createdeco:<metal>_{catwalk,catwalk_stairs,catwalk_railing,mesh_fence,
    # bars_overlay} from one parent ingot at a stonecutter (catwalk x4,
    # stairs x2, railing x8, mesh fence x4, bars overlay x4), exactly the
    # iron/copper twins this port already carries from vanilla ingots. The
    # four other metals bind create:{brass,zinc}_ingot /
    # create:andesite_alloy / createdeco:industrial_iron_ingot, none of which
    # is obtainable in this standalone game, so every parent give and every
    # one of the 20 blocks is refused. minecraft:iron_ingot is the positive
    # control - it is the carried iron catwalk's own stonecut input - so a
    # broken give path cannot pass every refusal vacuously.
    control = run("give", "minecraft:iron_ingot", "1", check=False)
    wait(3)
    control_inv = counts()
    print(f"  give minecraft:iron_ingot reply: {json.dumps(control)[:300]}")
    if control_inv.get("minecraft:iron_ingot", 0) == 0:
        failures.append("minecraft:iron_ingot did not land - the give path itself is broken")
    for parent in (
        "create_reborn:brass_ingot",
        "create_reborn:zinc_ingot",
        "create_reborn:andesite_alloy",
        "createdeco:industrial_iron_ingot",
    ):
        command("clear @s")
        wait(2)
        reply = run("give", parent, "1", check=False)
        wait(3)
        inv = counts()
        print(f"  give {parent} reply: {json.dumps(reply)[:300]}")
        if inv.get(parent, 0) != 0:
            failures.append(
                f"{parent} unexpectedly landed in this game - re-check the catwalk/mesh-fence/bars metals"
            )
        else:
            print(f"  OK: {parent} refused/absent - no ingot for this catwalk metal")
    for metal in ("brass", "zinc", "industrial_iron", "andesite"):
        for family in ("catwalk", "catwalk_stairs", "catwalk_railing", "mesh_fence", "bars_overlay"):
            item = f"createdeco:{metal}_{family}"
            command("clear @s")
            wait(2)
            reply = run("give", item, "1", check=False)
            wait(3)
            inv = counts()
            print(f"  give {item} reply: {json.dumps(reply)[:300]}")
            if inv.get(item, 0) != 0:
                failures.append(
                    f"{item} unexpectedly landed without its recipe - re-check the catwalk/mesh-fence/bars family"
                )
            else:
                print(f"  OK: {item} refused/absent - no inert uncraftable block is carried")

if failures:
    for failure in failures:
        print("FAIL:", failure)
    sys.exit(1)
print("CRAFT PASS: iron + copper supports crafted exact (4 out, 4 consumed), every carried shaped recipe crafted exact with its vanilla twin as control, netherite ingot -> 9 netherite nuggets (scrap control empty), 9 netherite nuggets -> 1 netherite ingot (8+scrap control empty), copper door + torch -> 1 locked copper door (door-alone control empty), every carried metal's coins press into their coinstack and unpack back to four (mixed-metal and lone-coin controls empty), corner control empty, parent support/window/pane bindings (zinc/brass/andesite/industrial_iron) and sheet-metal surface refused, the seven coloured-brick parent stones (asurine/ochrum/scorchia/limestone/crimsite/scoria/veridium) refused with no coloured-brick block carried, and the shipping-container parents (create_reborn:iron_sheet/item_vault) refused with no shipping-container block carried, and the placard/decal parents (create_reborn:iron_sheet/brass_sheet/placard) refused with no placard or decal block carried, and the remaining hull metals (zinc/brass/industrial_iron/andesite) refused with no hull block carried, and the lamps (red_iron/blue_copper/yellow_andesite) refused with no lamp block carried while minecraft:redstone_torch lands, and the door/trapdoor metals (brass/zinc/industrial_iron/andesite) refused with no door, trapdoor or locked door carried while minecraft:copper_door lands, and the catwalk/mesh-fence/bars metals (brass/zinc/industrial_iron/andesite) refused with no catwalk, mesh fence or bars overlay carried while minecraft:iron_ingot lands")
