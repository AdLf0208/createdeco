#!/usr/bin/env python3
"""Cut every carried red-brick recipe at a stonecutter, exactly as shipped.

Called by tools/e2e.sh with the open game's control socket and the position
the harness may place a stonecutter at. The table is read from the port's own
`data/createdeco/recipe/*.json`, so the leg proves what the package carries:
a recipe added to the data is a case here, and a recipe that stops working is
a named failure.

For each input (grouped, one stonecutter opening per group):

1. place a `minecraft:stonecutter` on a stone base, open it with
   `ctl interact` and guard the open menu (`menu.station == "Stonecutter"`);
2. put one input into the input (slot 600) and assert the createdeco offers
   are exactly the shipped recipes for that input;
3. for each recipe: find its offer index, select its cell with `click-gui`
   (the recipe grid is 4x3, so the offer list is scrolled to the row when the
   index is past the visible page), assert `info.selected` is that index and
   `info.result` reads `<id> x<count>`;
4. take the result (slot 650) into a free inventory slot, then assert the
   input slot is empty (the input was consumed) and the inventory gained
   exactly the recipe's count.

Then the differential: vanilla `minecraft:stone` offers no `createdeco:`
recipe and selects no createdeco result.

`SELFTEST=1` inverts the first case's expected count, so a working package
must FAIL that run with the `(selftest, must fail)` marker (`EXIT:1` is its
fail-capability proof).

Usage: python3 tools/stonecut_check.py SOCK CTL X Y Z
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

INPUT = 600
RESULT = 650
VISIBLE = 12  # the stonecutter's 4x3 recipe grid
ROOT = Path(__file__).resolve().parent.parent


def declared_tag_item(tag):
    """The first plain item the port's own tag file declares for `tag`."""
    namespace, _, path = tag.partition(":")
    if not path:
        namespace, path = "minecraft", namespace
    tag_path = ROOT / "data" / namespace / "tags" / "item" / f"{path}.json"
    if not tag_path.is_file():
        raise SystemExit(
            f"STONECUT FAIL: a recipe names tag #{tag} but {tag_path.relative_to(ROOT)} does not exist"
        )
    values = json.loads(tag_path.read_text()).get("values") or []
    if not values:
        raise SystemExit(
            f"STONECUT FAIL: tag #{tag} declares no values in {tag_path.relative_to(ROOT)}"
        )
    value = values[0]
    if isinstance(value, dict):
        value = value.get("id")
    if not isinstance(value, str) or value.startswith("#"):
        raise SystemExit(f"STONECUT FAIL: tag #{tag} first value {value!r} is not a plain item")
    return value


def shipped_recipes():
    """(input, recipe id, result id, count) for every shipped stonecutting recipe.

    A tag ingredient resolves to the first item the port's own tag file
    declares, exactly what the game resolves it to when no other provider
    ships that tag.
    """
    rows = []
    for path in sorted((ROOT / "data" / "createdeco" / "recipe").glob("*.json")):
        recipe = json.loads(path.read_text())
        if recipe.get("type") != "minecraft:stonecutting":
            continue
        ingredient = recipe["ingredient"]
        if isinstance(ingredient, dict):
            if "tag" in ingredient:
                ingredient = declared_tag_item(ingredient["tag"])
            else:
                ingredient = ingredient.get("item")
        elif ingredient.startswith("#"):
            ingredient = declared_tag_item(ingredient[1:])
        result = recipe["result"]
        rows.append(
            (ingredient, f"createdeco:{path.stem}", result["id"], int(result.get("count", 1)))
        )
    return rows


def main() -> int:
    sock, ctl = sys.argv[1], sys.argv[2]
    x, y, z = (int(v) for v in sys.argv[3:6])
    selftest = os.environ.get("SELFTEST", "0") == "1"

    rows = shipped_recipes()
    if not rows:
        raise SystemExit("STONECUT FAIL: no shipped stonecutting recipes under data/createdeco/recipe")
    # The bricks group first so the SELFTEST inversion fails on the first case.
    groups: dict[str, list[tuple[str, str, int]]] = {}
    for ingredient, recipe, result, count in rows:
        groups.setdefault(ingredient, []).append((recipe, result, count))
    order = sorted(groups, key=lambda item: (item != "minecraft:bricks", item))

    def run(*args: str) -> dict:
        out = subprocess.run([ctl, "--socket", sock, *args], text=True, capture_output=True)
        try:
            return json.loads(out.stdout)
        except json.JSONDecodeError:
            raise SystemExit(f"STONECUT FAIL: ctl {' '.join(args)}: {out.stdout}{out.stderr}")

    def wait(ticks: int = 2) -> None:
        run("wait", str(ticks))

    def menu() -> dict:
        reply = run("menu")
        if reply.get("station") != "Stonecutter":
            raise SystemExit(
                f"STONECUT FAIL: no stonecutter menu is open (station={reply.get('station')!r})"
            )
        # `ctl menu` lists only NON-EMPTY slots: an empty input/result slot is
        # absent, not zero, so the guard is the station name, not slot presence.
        return reply

    def info() -> dict:
        return menu().get("info") or {}

    def screen_slots() -> list[dict]:
        """`ctl screen` lists every slot, empty ones included (flat item/count)."""
        return run("screen").get("slots", [])

    def stack(slot: int) -> dict | None:
        for entry in menu().get("slots", []):
            if int(entry["slot"]) == slot:
                return entry.get("stack") or None
        return None

    def counts() -> dict[str, int]:
        return run("inventory").get("counts", {})

    def close() -> None:
        try:
            run("close")
        except SystemExit:
            pass
        wait(2)

    def open_cutter(item: str) -> None:
        close()
        run("setblock", str(x), str(y - 1), str(z), "minecraft:stone")
        run("setblock", str(x), str(y), str(z), "minecraft:stonecutter")
        wait(2)
        run("command", "clear @s")
        run("command", "kill @e[type=minecraft:item]")
        wait(2)
        run("give", item, "1")
        wait(2)
        run("command", f"tp @s {x - 0.5} {y} {z + 0.5}")
        wait(2)
        run("look-at-block", str(x), str(y), str(z))
        wait(1)
        run("interact", str(x), str(y), str(z))
        wait(3)
        menu()

    def feed(item: str) -> None:
        source = None
        for attempt in range(1, 6):
            source_count = 0
            for entry in screen_slots():
                if int(entry["slot"]) <= 35 and entry.get("item") == item:
                    source = int(entry["slot"])
                    source_count = int(entry.get("count", 0))
                    break
            if source is not None and source_count == 1:
                break
            if source is not None:
                # A retried give merged into one stack: feeding it would put two
                # items in the input. Reset the inventory and give exactly one.
                print(f"  {item} source stack is {source_count}, not 1; re-clearing and giving one")
                run("command", "clear @s")
                wait(1)
                run("give", item, "1")
                source = None
            elif counts().get(item, 0) == 0:
                # The give can race the clear on a loaded runner (measured in
                # the first hosted run of this slice): re-issue it only while
                # the inventory really lacks it, never after it has landed.
                print(f"  {item} not in the inventory yet (attempt {attempt}); giving it again")
                run("give", item, "1")
            else:
                print(f"  {item} given but not in the screen yet (attempt {attempt}); waiting")
            wait(4)
        if source is None:
            raise SystemExit(
                f"STONECUT FAIL: {item} is not in the inventory ({json.dumps(counts(), sort_keys=True)})"
            )
        run("click-slot", str(source))
        wait(1)
        run("click-slot", str(INPUT))
        wait(2)
        got = stack(INPUT)
        if got is None or got.get("item") != item or int(got.get("count", 0)) != 1:
            raise SystemExit(f"STONECUT FAIL: slot {INPUT} does not hold one {item}: {got}")

    def cell(position: int) -> tuple[int, int]:
        """The centre of recipe cell `position` on the visible page (GUI origin 52,14)."""
        return (52 + 16 * (position % 4) + 8, 14 + 18 * (position // 4) + 9)

    def scroll(steps: int) -> None:
        run("scroll-at", "80", "30", str(steps))
        wait(1)

    def select(index: int, offers: list[str]) -> dict:
        scroll(5)  # every case starts at the top of the list
        if index < VISIBLE:
            page = index
        else:
            rows = (len(offers) + 3) // 4
            offscreen = max(0, rows - 3)
            scroll(-5)
            page = index - offscreen * 4
        cx, cy = cell(page)
        run("click-gui", str(cx), str(cy))
        wait(2)
        return info()

    def take(result_item: str, count: int) -> None:
        before = stack(RESULT)
        if (
            before is None
            or before.get("item") != result_item
            or int(before.get("count", 0)) != count
        ):
            raise SystemExit(
                f"STONECUT FAIL: slot {RESULT} holds {before}, expected {result_item} x{count}"
            )
        old = counts().get(result_item, 0)
        run("click-slot", str(RESULT))
        wait(1)
        free = None
        for entry in screen_slots():
            slot = int(entry["slot"])
            if slot <= 35 and not entry.get("item"):
                free = slot
                break
        if free is None:
            raise SystemExit("STONECUT FAIL: no empty inventory slot for the cut result")
        run("click-slot", str(free))
        wait(2)
        left = stack(INPUT)
        if left is not None and int(left.get("count", 0)) > 0:
            raise SystemExit(f"STONECUT FAIL: the {INPUT} input was not consumed: {left}")
        after = counts().get(result_item, 0)
        if after != old + count:
            raise SystemExit(
                f"STONECUT FAIL: the inventory holds {after} {result_item}, expected {old + count}"
            )

    first = True
    for ingredient in order:
        cases = groups[ingredient]
        open_cutter(ingredient)
        for recipe, result, count in cases:
            run("command", "clear @s")
            run("give", ingredient, "1")
            wait(1)
            feed(ingredient)
            offers = info().get("recipes") or []
            shipped = {r for r, _, _ in cases}
            extra = sorted(o for o in offers if o.startswith("createdeco:") and o not in shipped)
            if extra:
                raise SystemExit(
                    f"STONECUT FAIL: {ingredient} offers unshipped createdeco recipes {extra}"
                )
            if recipe not in offers:
                raise SystemExit(f"STONECUT FAIL: the stonecutter offers {offers}, not {recipe}")
            index = offers.index(recipe)
            expected = count
            if selftest and first:
                expected = count + 1
                print(f"(selftest: expecting {result} x{expected} instead of x{count})")
            chosen = select(index, offers)
            want = f"{result} x{expected}"
            if chosen.get("selected") != index or chosen.get("result") != want:
                if selftest and first:
                    raise SystemExit(
                        f"STONECUT FAIL: selftest inverted expectation: wanted {want!r}, observed "
                        f"selected={chosen.get('selected')} result={chosen.get('result')!r} "
                        "(selftest, must fail)"
                    )
                raise SystemExit(
                    f"STONECUT FAIL: selected {chosen.get('selected')}, result {chosen.get('result')!r}, "
                    f"expected cell {index} and {want!r} ({recipe})"
                )
            if selftest and first:
                raise SystemExit(
                    "STONECUT FAIL: selftest selected the inverted expectation without a mismatch "
                    "(selftest, must fail)"
                )
            first = False
            print(f"  cell {index} selects {chosen.get('result')} ({recipe})")
            take(result, count)
            print(f"PASS {recipe}: {result} x{count}, the {ingredient} input was consumed")

    print("== differential: vanilla minecraft:stone offers no createdeco recipe ==")
    open_cutter("minecraft:stone")
    feed("minecraft:stone")
    offers = info().get("recipes") or []
    deco = [offer for offer in offers if offer.startswith("createdeco:")]
    if deco:
        raise SystemExit(f"STONECUT FAIL: vanilla stone offers createdeco recipes {deco}")
    if offers:
        chosen = select(0, offers)
        result = chosen.get("result") or ""
        if result.startswith("createdeco:"):
            raise SystemExit(f"STONECUT FAIL: vanilla stone selected a createdeco result {result}")
    print(f"  vanilla stone offers only {offers}; no createdeco result")

    print(
        f"STONECUT PASS: {len(rows)} shipped red-brick recipes cut in game "
        "(output id and count asserted, input consumed, inventory gained the count); "
        "vanilla stone offers no createdeco recipe"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
