#!/usr/bin/env python3
"""Regenerate the red-brick data files from one table — no jar reads.

Run:  python3 tools/gen_data.py          # write data/
      python3 tools/gen_data.py --check  # exit 1 if files differ from generated

The table is the carried red-brick family: four brick patterns (corner, long,
short, tiled), three building shapes (slab, stairs, wall), the stonecutter
sources the jar cuts them from (the vanilla bricks block, the four full brick
blocks, and the derived blocks themselves), the cracked red bricks block
the jar smelts and blasts from vanilla bricks, the jar's shaped crafting
recipes that turn cracked bricks back into their shapes, the netherite
nugget item with its shapeless recipe (one ingot in any cell -> nine nuggets),
and the locked copper door (one copper door plus one redstone torch, shapeless)
with the door's lower-half-only loot table.
A full block cuts two slabs or one stairs/wall; a slab re-cuts one slab;
stairs and walls re-cut one for one and never across shapes.

The recipe ids mirror the jar exactly
(`<variant>_red_brick_<shape>_from_<source>_stonecutting`), and the block
declarations copy the matching vanilla `brick_*` template. The unit tests in
`src/runtime.rs` pin the same rules, and `tools/stonecut_check.py` proves every
shipped recipe in game, so a drift between this table and the game shows up as
a red e2e case naming the recipe.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

VARIANTS = ["corner", "long", "short", "tiled"]
CRACKED = "cracked_red_bricks"
NUGGET = "netherite_nugget"
NUGGET_INGOT = "minecraft:netherite_ingot"
# Locked doors: block id -> (vanilla door, redstone torch). The jar ships five;
# only the copper one binds to a vanilla door, the rest need create_reborn doors.
LOCKED_DOORS = {
    "locked_copper_door": ("minecraft:copper_door", "minecraft:redstone_torch"),
}
# Shape suffix -> (template, how many one full block cuts into)
SHAPES = {
    "slab": ("minecraft:brick_slab", 2),
    "stairs": ("minecraft:brick_stairs", 1),
    "wall": ("minecraft:brick_wall", 1),
}
# The jar's shaped crafting recipes for the cracked-brick shapes:
# shape -> (pattern rows, result count, recipe group or None).
SHAPED = {
    "slab": (["XXX"], 6, "createdeco"),
    "stairs": (["X  ", "XX ", "XXX"], 4, "createdeco"),
    "wall": (["XXX", "XXX"], 6, None),
}
PROPERTIES = {
    "hardness": 2.0,
    "explosion_resistance": 6.0,
    "requires_tool": True,
    "sounds": "minecraft:stone",
}


def base_id(variant):
    return f"{variant}_red_bricks"


def shape_id(variant, shape):
    return f"{variant}_red_brick_{shape}"


def sources():
    """Every carried stonecutter input: (block id, recipe stem, shape or None)."""
    rows = [("minecraft:bricks", "bricks", None)]
    rows += [(f"createdeco:{base_id(v)}", base_id(v), None) for v in VARIANTS]
    rows += [
        (f"createdeco:{shape_id(v, s)}", shape_id(v, s), s) for v in VARIANTS for s in SHAPES
    ]
    return rows


def recipes():
    """Every carried stonecutting recipe: (id, ingredient, result, count)."""
    out = []
    for variant in VARIANTS:
        for shape, (_, full_count) in SHAPES.items():
            result = f"createdeco:{shape_id(variant, shape)}"
            for ingredient, stem, source_shape in sources():
                if source_shape is not None:
                    if source_shape != shape:
                        continue
                    if ingredient == result:
                        continue  # the jar ships no self recipe
                    count = 1
                else:
                    count = full_count
                out.append((
                    f"{shape_id(variant, shape)}_from_{stem}_stonecutting",
                    ingredient,
                    result,
                    count,
                ))
    return out


def block_declaration(shape):
    return {
        "template": SHAPES[shape][0],
        "properties": PROPERTIES,
        "item": True,
    }


def cracked_recipes():
    """The jar's smelting and blasting recipes for cracked red bricks: the
    vanilla bricks block cooks into one, in 200 ticks at a furnace and 100 at
    a blast furnace."""
    return [
        (f"{CRACKED}_from_bricks_smelting", "minecraft:smelting", 200),
        (f"{CRACKED}_from_bricks_blasting", "minecraft:blasting", 100),
    ]


def loot_table(block_id, slab):
    # 26.3 loot shape (vanilla brick_slab/brick_stairs): a pool-level singular
    # `condition` object, and entry `modifier`s typed by `type`. The 1.21 shape
    # (`conditions` arrays of `{"condition": ...}`, `functions`) parses but its
    # condition objects carry no `type`, so 26.3 evaluates them false and the
    # block drops nothing (measured in run 50424653445).
    if slab:
        return {
            "type": "minecraft:block",
            "pools": [
                {
                    "rolls": 1,
                    "entries": [
                        {
                            "type": "minecraft:item",
                            "name": block_id,
                            "modifier": [
                                {
                                    "type": "minecraft:set_count",
                                    "condition": {
                                        "type": "minecraft:match_block",
                                        "blocks": block_id,
                                        "state": {"type": "double"},
                                    },
                                    "count": 2,
                                },
                                {"type": "minecraft:explosion_decay"},
                            ],
                        }
                    ],
                }
            ],
        }
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "rolls": 1,
                "condition": {"type": "minecraft:survives_explosion"},
                "entries": [{"type": "minecraft:item", "name": block_id}],
            }
        ],
    }


def door_loot_table(block_id):
    """A door's loot in 26.3's shape (vanilla copper_door): only the lower half
    drops the item, so breaking the upper half yields nothing."""
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "rolls": 1,
                "condition": {"type": "minecraft:survives_explosion"},
                "entries": [
                    {
                        "type": "minecraft:item",
                        "name": block_id,
                        "condition": {
                            "type": "minecraft:match_block",
                            "blocks": block_id,
                            "state": {"half": "lower"},
                        },
                    }
                ],
            }
        ],
    }


def creative_tab():
    items = ["createdeco:iron_support", "createdeco:copper_support"]
    items += [f"createdeco:{base_id(v)}" for v in VARIANTS]
    items += [f"createdeco:{shape_id(v, s)}" for v in VARIANTS for s in SHAPES]
    items += [f"createdeco:{shape_id('cracked', s)}" for s in SHAPES]
    items.append(f"createdeco:{CRACKED}")
    items.append(f"createdeco:{NUGGET}")
    items += [f"createdeco:{door}" for door in LOCKED_DOORS]
    return {"icon": "createdeco:iron_support", "items": items, "title": "itemGroup.createdeco.main"}


def pickaxe_tag():
    values = [f"createdeco:{base_id(v)}" for v in VARIANTS]
    values += [f"createdeco:{shape_id(v, s)}" for v in VARIANTS for s in SHAPES]
    values += [f"createdeco:{shape_id('cracked', s)}" for s in SHAPES]
    values.append(f"createdeco:{CRACKED}")
    values += [f"createdeco:{door}" for door in LOCKED_DOORS]
    return {"values": values}


def generated_files():
    files = {}
    for variant in VARIANTS:
        for shape in SHAPES:
            block_id = shape_id(variant, shape)
            files[f"createdeco/horizon/block/{block_id}.json"] = block_declaration(shape)
            files[f"createdeco/loot_table/blocks/{block_id}.json"] = loot_table(
                f"createdeco:{block_id}", slab=shape == "slab"
            )
        files[f"createdeco/loot_table/blocks/{base_id(variant)}.json"] = loot_table(
            f"createdeco:{base_id(variant)}", slab=False
        )
    for recipe_id_, ingredient, result, count in recipes():
        files[f"createdeco/recipe/{recipe_id_}.json"] = {
            "type": "minecraft:stonecutting",
            "ingredient": ingredient,
            "result": {"id": result, "count": count},
        }
    files[f"createdeco/loot_table/blocks/{CRACKED}.json"] = loot_table(
        f"createdeco:{CRACKED}", slab=False
    )
    # The cracked brick block cuts the same three shapes as any full brick
    # block: two slabs or one stairs/wall, from createdeco:cracked_red_bricks.
    for shape, (_, full_count) in SHAPES.items():
        block_id = shape_id("cracked", shape)
        files[f"createdeco/horizon/block/{block_id}.json"] = block_declaration(shape)
        files[f"createdeco/loot_table/blocks/{block_id}.json"] = loot_table(
            f"createdeco:{block_id}", slab=shape == "slab"
        )
        files[f"createdeco/recipe/{block_id}_from_{CRACKED}_stonecutting.json"] = {
            "type": "minecraft:stonecutting",
            "ingredient": f"createdeco:{CRACKED}",
            "result": {"id": f"createdeco:{block_id}", "count": full_count},
        }
    for recipe_id_, kind, ticks in cracked_recipes():
        files[f"createdeco/recipe/{recipe_id_}.json"] = {
            "type": kind,
            "category": "blocks",
            "ingredient": "minecraft:bricks",
            "result": {"id": f"createdeco:{CRACKED}", "count": 1},
            "experience": 0.1,
            "cookingtime": ticks,
        }
    # The jar's shaped crafting recipes: cracked bricks into their shapes,
    # 26.3 dialect (a bare-string key ingredient, `result {id, count}`).
    for shape, (pattern, count, group) in SHAPED.items():
        recipe = {
            "type": "minecraft:crafting_shaped",
            "category": "building",
            "key": {"X": f"createdeco:{CRACKED}"},
            "pattern": pattern,
            "result": {"id": f"createdeco:{shape_id('cracked', shape)}", "count": count},
        }
        if group is not None:
            recipe["group"] = group
        files[f"createdeco/recipe/{shape_id('cracked', shape)}.json"] = recipe
    files["createdeco/horizon/creative_tab/createdeco.json"] = creative_tab()
    files["minecraft/tags/block/mineable/pickaxe.json"] = pickaxe_tag()
    # The jar's netherite nugget item and its shapeless recipe: one ingot in
    # any grid cell breaks into nine nuggets. The item templates the vanilla
    # nugget (same plain-item behaviour and stack size).
    files[f"createdeco/horizon/item/{NUGGET}.json"] = {"template": "minecraft:iron_nugget"}
    files[f"createdeco/recipe/{NUGGET}_from_netherite_ingot.json"] = {
        "type": "minecraft:crafting_shapeless",
        "category": "misc",
        "ingredients": [NUGGET_INGOT],
        "result": {"id": f"createdeco:{NUGGET}", "count": 9},
    }
    # Locked doors: a door block on the vanilla copper_door template, its
    # shapeless torch recipe, and the lower-half-only loot table. The jar tags
    # them as doors (block + item) and mineable with a pickaxe.
    for block_id, (door, torch) in LOCKED_DOORS.items():
        files[f"createdeco/horizon/block/{block_id}.json"] = {
            "template": door,
            "item": True,
        }
        files[f"createdeco/loot_table/blocks/{block_id}.json"] = door_loot_table(
            f"createdeco:{block_id}"
        )
        files[f"createdeco/recipe/{block_id}.json"] = {
            "type": "minecraft:crafting_shapeless",
            "category": "misc",
            "ingredients": [torch, door],
            "result": {"id": f"createdeco:{block_id}", "count": 1},
        }
    locked_ids = [f"createdeco:{door}" for door in LOCKED_DOORS]
    files["minecraft/tags/block/doors.json"] = {"values": locked_ids}
    files["minecraft/tags/item/doors.json"] = {"values": locked_ids}
    return files


def main():
    check = "--check" in sys.argv[1:]
    files = generated_files()
    bad = []
    for rel, data in sorted(files.items()):
        path = DATA / rel
        encoded = (json.dumps(data, indent=2) + "\n").encode()
        if check:
            if not path.exists() or path.read_bytes() != encoded:
                bad.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(encoded)
            print(f"wrote {path.relative_to(ROOT)} ({len(encoded)} B)")

    if check:
        if bad:
            print("STALE (regenerate with tools/gen_data.py):")
            for path in bad:
                print(f"  {path}")
            return 1
        print(f"data up to date ({len(files)} files, all generated by this script)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
