#!/usr/bin/env python3
"""In-game check for the carried windows (iron_window, copper_window).

Usage: window_check.py <sock> <ctl> <gx> <gy> <gz> <shot_dir>

Legs:
  craft    - three metal ingots around one minecraft:glass in the jar's
             " # " / "#X#" pattern -> 2 createdeco:<metal>_window in slot 200,
             the four inputs consumed, the grid empty after taking, the
             inventory holding exactly the two windows. The jar recipe names
             #c:ingots/<metal> and #c:glass_blocks/colorless, so a green craft
             also proves this port's own tag declarations resolve in game.
  control  - the same three iron ingots with a brick in the centre craft
             nothing: the centre is the colorless-glass tag cell, not any item.
  place    - give a window, place it with ctl place and read the exact block
             id back; windows.png is captured from the same run.
  loot     - the jar's window loot is silk-touch-only. A plain pickaxe breaks
             the placed window and it drops nothing; a silk-touch pickaxe then
             drops exactly one. minecraft:glass is the differential for both
             legs (same template, same vanilla loot rule).
  connect  - all 16 pane connection states: for every subset of the four
             horizontal sides, panes on exactly those sides around the centre
             make it report exactly that subset, for createdeco:iron_window_pane,
             createdeco:copper_window_pane and minecraft:glass_pane (the two
             must match the vanilla booleans); a stone beside a pane lights
             exactly east. pane-connections.png is captured from the same run.
"""
import json
import os
import subprocess
import sys

sock, ctl = sys.argv[1], sys.argv[2]
gx, gy, gz = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
shot_dir = sys.argv[6]

METALS = [("iron", "minecraft:iron_ingot"), ("copper", "minecraft:copper_ingot")]
INGOT_CELLS = [101, 103, 105]  # " # " / "#X#": top middle, middle left and right
GLASS_CELL = 104  # the centre holds the colorless glass
failures = []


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
    return run("screen").get("slots", [])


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
    run("setblock", str(gx), str(gy), str(gz), "minecraft:air")
    run("setblock", str(gx), str(gy), str(gz), "minecraft:crafting_table")
    wait(2)
    for attempt in range(4):
        command(f"tp @s {gx - 0.5} {gy} {gz + 0.5}")
        wait(3)
        run("interact", str(gx), str(gy), str(gz))
        wait(4)
        for _ in range(6):
            if screen_slots():
                return
            wait(2)
        print(f"  table-open attempt {attempt + 1} did not open; retrying")
    raise SystemExit("the crafting table did not open a menu")


def stock(items):
    """Clear the inventory and put one single-item stack per hotbar slot."""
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
        if not screen_slots():
            print(f"  menu closed before placing cell {cell}")
            return False
        run("click-slot", str(cell))
        wait(3)
    return True


def counts():
    return run("inventory").get("counts", {})


def close_table():
    try:
        run("close", check=False)
    except SystemExit:
        pass
    wait(2)


def craft_case(metal, ingot):
    want = f"createdeco:{metal}_window"
    print(f"case {want}: three {ingot} around one minecraft:glass")
    command("gamemode creative")
    stock([ingot] * 3 + ["minecraft:glass"])
    open_table()
    if not place_cells(ingot, INGOT_CELLS) or not place_cells("minecraft:glass", [GLASS_CELL]):
        raise SystemExit(f"crafting menu kept closing during {want} placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != want or got.get("count") != 2:
        failures.append(f"{want}: expected 2 {want} in slot 200, observed {got}")
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(f"{want} did not consume its ingredients ({left} grid cells left)")
    close_table()
    inv = counts()
    print(f"  inventory after {want}: {json.dumps(inv)}")
    if inv.get(want, 0) != 2:
        failures.append(f"inventory holds {inv.get(want, 0)} {want}, expected 2")
    if inv.get(ingot, 0) != 0 or inv.get("minecraft:glass", 0) != 0:
        failures.append(f"{want}: ingredients not consumed exact: {json.dumps(inv)}")


def control_case():
    print("case control: the same three iron ingots with a brick in the centre")
    stock(["minecraft:iron_ingot"] * 3 + ["minecraft:bricks"])
    open_table()
    if not place_cells("minecraft:iron_ingot", INGOT_CELLS) or not place_cells(
        "minecraft:bricks", [GLASS_CELL]
    ):
        raise SystemExit("crafting menu kept closing during the control placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got:
        failures.append(f"control: a brick centre crafted {got}, expected an empty result")
    close_table()


def block_at(x, y, z):
    return run("block", str(x), str(y), str(z)).get("block", "")


def place_window(x, z):
    item = "createdeco:iron_window"
    command("gamemode creative")
    command("clear @s")
    wait(2)
    run("setblock", str(x), "100", str(z), "minecraft:air")
    wait(2)
    reply = run("give", item, "1", check=False)
    wait(3)
    command(f"tp @s {x + 0.5} 100.0 {z + 1.5}")
    wait(3)
    reply = run("place", str(x), "100", str(z), "--item", item, check=False)
    print(f"  place {item} at {x},100,{z}: {json.dumps(reply)[:300]}")
    wait(3)
    got = block_at(x, 100, z)
    print(f"  readback at {x},100,{z}: {got!r}")
    if got != item:
        failures.append(f"placed {item} read back {got!r}")


def break_case(label, x, z, block, tool, tool_id, want_drop):
    """Survival-break the block at (x,100,z) holding `tool`; assert the drop count."""
    command("gamemode survival")
    command("clear @s")
    wait(2)
    reply = command(f"give @s {tool} 1")
    wait(3)
    run("select", tool_id)
    held = (run("inventory").get("held") or {}).get("item", "")
    print(f"  held for {label}: {held} (give reply {json.dumps(reply)[:120]})")
    if held != tool_id:
        failures.append(f"{label}: cannot hold {tool_id} (held {held})")
        return
    command(f"tp @s {x + 0.5} 101.0 {z + 1.5} 0 45")
    wait(3)
    reply = run("break", str(x), "100", str(z), check=False)
    wait(5)
    left = block_at(x, 100, z)
    drops = reply.get("drops", {}) if isinstance(reply, dict) else {}
    total = sum(drops.values()) if isinstance(drops, dict) else 0
    print(f"  break {label}: drops={json.dumps(drops)} block after={left!r}")
    if left == block:
        failures.append(f"{label}: the block at {x},100,{z} was not broken (still {left})")
    elif total != want_drop:
        failures.append(f"{label}: dropped {total}, expected {want_drop} (drops {drops})")


def loot_case(x, z):
    command("gamemode creative")
    wait(2)
    silk = "minecraft:diamond_pickaxe[enchantments={silk_touch:1}]"
    for label, block, tool, tool_id, want in (
        ("vanilla glass, plain pickaxe", "minecraft:glass", "minecraft:iron_pickaxe", "minecraft:iron_pickaxe", 0),
        ("window, plain pickaxe", "createdeco:iron_window", "minecraft:iron_pickaxe", "minecraft:iron_pickaxe", 0),
        ("vanilla glass, silk pickaxe", "minecraft:glass", silk, "minecraft:diamond_pickaxe", 1),
        ("window, silk pickaxe", "createdeco:iron_window", silk, "minecraft:diamond_pickaxe", 1),
    ):
        command(f"setblock {x} 100 {z} {block}")
        wait(3)
        got = block_at(x, 100, z)
        print(f"  setblock for {label}: {got!r}")
        if got != block:
            failures.append(f"{label}: setblock read back {got!r}")
            continue
        break_case(label, x, z, block, tool, tool_id, want)


PANE_CELLS = [100, 101, 102, 103, 104, 105]  # the jar's two rows of three
PANE_STATE = {
    "east": "false",
    "north": "false",
    "south": "false",
    "waterlogged": "false",
    "west": "false",
}


def parse_state(text):
    """The `[k=v,...]` part of a block state as a dict (order-independent)."""
    if "[" not in text or "]" not in text:
        return {}
    body = text[text.index("[") + 1 : text.rindex("]")]
    return dict(pair.split("=", 1) for pair in body.split(","))


def state_at(x, y, z):
    return run("block", str(x), str(y), str(z)).get("state", "")


def pane_craft_case(metal):
    window = f"createdeco:{metal}_window"
    want = f"createdeco:{metal}_window_pane"
    print(f"case {want}: six {window} in the jar's two rows")
    command("gamemode creative")
    stock([window] * 6)
    open_table()
    if not place_cells(window, PANE_CELLS):
        raise SystemExit(f"crafting menu kept closing during {want} placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if not got or got.get("item") != want or got.get("count") != 16:
        failures.append(f"{want}: expected 16 {want} in slot 200, observed {got}")
    else:
        run("click-slot", "200", "shift")
        wait(3)
        left = grid_nonempty()
        print(f"  grid cells left after taking result: {left}")
        if left != 0:
            failures.append(f"{want} did not consume its ingredients ({left} grid cells left)")
    close_table()
    inv = counts()
    print(f"  inventory after {want}: {json.dumps(inv)}")
    if inv.get(want, 0) != 16:
        failures.append(f"inventory holds {inv.get(want, 0)} {want}, expected 16")
    if inv.get(window, 0) != 0:
        failures.append(f"{want}: windows not consumed exact: {json.dumps(inv)}")


def pane_control_case():
    print("case pane control: five iron windows plus a brick")
    stock(["createdeco:iron_window"] * 5 + ["minecraft:bricks"])
    open_table()
    if not place_cells("createdeco:iron_window", PANE_CELLS[:5]) or not place_cells(
        "minecraft:bricks", [PANE_CELLS[5]]
    ):
        raise SystemExit("crafting menu kept closing during the pane control placement")
    wait(5)
    got = result_stack()
    print(f"  slot 200 result: {json.dumps(got)}")
    if got:
        failures.append(f"pane control: five windows + a brick crafted {got}, expected empty")
    close_table()


def place_pane(x, z, block):
    command("gamemode creative")
    command("clear @s")
    wait(2)
    run("setblock", str(x), "100", str(z), "minecraft:air")
    wait(2)
    run("give", block, "1", check=False)
    wait(3)
    command(f"tp @s {x + 0.5} 100.0 {z + 1.5}")
    wait(3)
    reply = run("place", str(x), "100", str(z), "--item", block, check=False)
    print(f"  place {block} at {x},100,{z}: {json.dumps(reply)[:300]}")
    wait(3)
    got = state_at(x, 100, z)
    print(f"  readback at {x},100,{z}: {got!r}")
    return got


def pane_place_case(x, z):
    vanilla = place_pane(x, z, "minecraft:glass_pane")
    ours = place_pane(x, z, "createdeco:iron_window_pane")
    print(f"  vanilla state {json.dumps(parse_state(vanilla))}")
    print(f"  ours state {json.dumps(parse_state(ours))}")
    if not ours.startswith("createdeco:iron_window_pane"):
        failures.append(f"placed createdeco:iron_window_pane read back {ours!r}")
    if parse_state(ours) != PANE_STATE:
        failures.append(f"iron window pane state {parse_state(ours)} != {PANE_STATE}")
    if parse_state(ours) != parse_state(vanilla):
        failures.append(
            f"our pane state {parse_state(ours)} differs from vanilla glass_pane"
            f" {parse_state(vanilla)}"
        )


def pane_screenshot(x, z):
    command("gamemode creative")
    command("clear @s")
    wait(2)
    command(f"tp @s {x + 0.5} 102.0 {z + 3.5} 180 30")
    wait(10)
    run("screenshot", f"{shot_dir}/panes.png", check=False)
    if os.path.exists(f"{shot_dir}/panes.png"):
        print(f"SHOT:{shot_dir}/panes.png")


def pane_loot_case(x, z):
    command("gamemode creative")
    wait(2)
    silk = "minecraft:diamond_pickaxe[enchantments={silk_touch:1}]"
    for label, block, tool, tool_id, want in (
        ("vanilla glass_pane, plain pickaxe", "minecraft:glass_pane", "minecraft:iron_pickaxe", "minecraft:iron_pickaxe", 0),
        ("iron window pane, plain pickaxe", "createdeco:iron_window_pane", "minecraft:iron_pickaxe", "minecraft:iron_pickaxe", 0),
        ("vanilla glass_pane, silk pickaxe", "minecraft:glass_pane", silk, "minecraft:diamond_pickaxe", 1),
        ("iron window pane, silk pickaxe", "createdeco:iron_window_pane", silk, "minecraft:diamond_pickaxe", 1),
    ):
        command(f"setblock {x} 100 {z} {block}")
        wait(3)
        got = block_at(x, 100, z)
        print(f"  setblock for {label}: {got!r}")
        if got != block:
            failures.append(f"{label}: setblock read back {got!r}")
            continue
        break_case(label, x, z, block, tool, tool_id, want)


PANE_SIDES = ["east", "north", "south", "west"]
PANE_OFFSETS = {"east": (1, 0), "north": (0, -1), "south": (0, 1), "west": (-1, 0)}


def clear_pane_area(x, z):
    command(f"setblock {x} 100 {z} minecraft:air")
    for side in PANE_SIDES:
        dx, dz = PANE_OFFSETS[side]
        command(f"setblock {x + dx} 100 {z + dz} minecraft:air")
    wait(2)


def read_pane(x, z):
    state = state_at(x, 100, z)
    return state, parse_state(state)


def pane_connection_case(x, z):
    """All 16 connection states, exact, with the vanilla glass_pane differential.

    For every subset of the four horizontal sides, a pane is set at (x,100,z)
    with panes on exactly those sides and the centre state is read back: it must
    report exactly that subset (the multipart's 16 states). The same
    arrangements run for minecraft:glass_pane and must report the same booleans.
    """
    command("gamemode creative")
    command("clear @s")
    wait(2)
    observed = {}
    for block, label in (
        ("createdeco:iron_window_pane", "iron window pane"),
        ("minecraft:glass_pane", "vanilla glass_pane"),
        ("createdeco:copper_window_pane", "copper window pane"),
    ):
        for mask in range(16):
            sides = [side for bit, side in enumerate(PANE_SIDES) if mask & (1 << bit)]
            clear_pane_area(x, z)
            command(f"setblock {x} 100 {z} {block}")
            for side in sides:
                dx, dz = PANE_OFFSETS[side]
                command(f"setblock {x + dx} 100 {z + dz} {block}")
            wait(2)
            state, got = read_pane(x, z)
            want = {side: ("true" if side in sides else "false") for side in PANE_SIDES}
            want["waterlogged"] = "false"
            observed[(label, mask)] = got
            print(f"  {label} sides={sides or 'none'}: {state!r}")
            if got != want:
                failures.append(f"{label} connection state for {sides or 'no sides'}: {got} != {want}")
    for mask in range(16):
        vanilla = observed[("vanilla glass_pane", mask)]
        for label in ("iron window pane", "copper window pane"):
            if observed[(label, mask)] != vanilla:
                failures.append(
                    f"{label} {observed[(label, mask)]} differs from vanilla glass_pane"
                    f" {vanilla} (mask {mask:04b})"
                )
    # A sturdy face attaches too: stone beside a dry pane lights exactly east.
    for block, label in (
        ("createdeco:iron_window_pane", "iron window pane"),
        ("minecraft:glass_pane", "vanilla glass_pane"),
    ):
        clear_pane_area(x, z)
        command(f"setblock {x} 100 {z} {block}")
        command(f"setblock {x + 1} 100 {z} minecraft:stone")
        wait(2)
        state, got = read_pane(x, z)
        print(f"  {label} beside stone: {state!r}")
        if got.get("east") != "true" or any(
            got.get(side) != "false" for side in ("north", "south", "west")
        ):
            failures.append(f"{label} beside stone: {got}, expected east=true only")


def pane_connection_screenshot(x, z):
    command("gamemode creative")
    command("clear @s")
    for side in PANE_SIDES:
        dx, dz = PANE_OFFSETS[side]
        command(f"setblock {x + dx} 100 {z + dz} createdeco:iron_window_pane")
    command(f"setblock {x} 100 {z} createdeco:iron_window_pane")
    for dx in (-1, 0, 1):
        command(f"setblock {x + dx} 100 {z + 3} createdeco:iron_window_pane")
    command(f"tp @s {x + 0.5} 102.0 {z + 5.5} 180 30")
    wait(10)
    run("screenshot", f"{shot_dir}/pane-connections.png", check=False)
    if os.path.exists(f"{shot_dir}/pane-connections.png"):
        print(f"SHOT:{shot_dir}/pane-connections.png")


def screenshot(x, z):
    command("gamemode creative")
    command("clear @s")
    wait(2)
    command(f"tp @s {x + 0.5} 102.0 {z + 3.5} 180 30")
    wait(10)
    run("screenshot", f"{shot_dir}/windows.png", check=False)
    if os.path.exists(f"{shot_dir}/windows.png"):
        print(f"SHOT:{shot_dir}/windows.png")


craft_case("iron", "minecraft:iron_ingot")
craft_case("copper", "minecraft:copper_ingot")
control_case()
place_window(17, -1)
screenshot(17, -1)
loot_case(17, -1)
pane_craft_case("iron")
pane_craft_case("copper")
pane_control_case()
pane_place_case(18, -1)
pane_screenshot(18, -1)
pane_loot_case(18, -1)
pane_connection_case(-8, 0)
pane_connection_screenshot(-8, 0)

if failures:
    for failure in failures:
        print("FAIL:", failure)
    sys.exit(1)
print(
    "WINDOW PASS: iron and copper windows crafted exact (2 out, 3 ingots + 1 glass consumed)"
    " through the port's own c: tags, the brick centre is the empty control, placed and read back"
    " exact, and the silk-touch-only loot drops 0 without and 1 with silk touch, matching vanilla"
    " glass in both legs; the panes are crafted from six windows (16 out), placed with the vanilla"
    " glass_pane state and looted the same silk-touch-only way; every one of the 16 pane"
    " connection states reads back exact for iron and copper and matches the vanilla glass_pane"
    " booleans, and a stone beside a pane attaches exactly east"
)
