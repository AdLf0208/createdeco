#!/usr/bin/env python3
"""Regenerate the red-brick data files from one table — no jar reads.

Run:  python3 tools/gen_data.py          # write data/
      python3 tools/gen_data.py --check  # exit 1 if files differ from generated

The table is the carried red-brick family: four brick patterns (corner, long,
short, tiled), three building shapes (slab, stairs, wall), the stonecutter
sources the jar cuts them from (the vanilla bricks block, the four full brick
blocks, and the derived blocks themselves), the cracked red bricks block
the jar smelts and blasts from vanilla bricks, the jar's shaped crafting
recipes that turn cracked bricks back into their shapes and each full brick
block into its slab/stairs/wall, the netherite
nugget item with its shapeless recipe (one ingot in any cell -> nine nuggets)
and its shaped round trip (nine nuggets in the full grid -> one ingot),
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
# Coin metals: the jar ships seven piles and all seven are carried - each pair
# is a coin item and a coinstack block on the vanilla snow layer template. The
# jar presses the coins in a Create mechanical press (iron from vanilla iron
# nuggets, the rest from Create/Create Deco nuggets), which the create_reborn
# parent has not landed, so every coin source stays parent-bound and only the
# self-contained round trip is carried.
COIN_METALS = [
    "copper",
    "gold",
    "netherite",
    "iron",
    "zinc",
    "brass",
    "industrial_iron",
]
COINS_PER_LAYER = 4
MAX_COINSTACK_LAYERS = 8
# Locked doors: block id -> (vanilla door, redstone torch). The jar ships five;
# only the copper one binds to a vanilla door, the rest need create_reborn doors.
LOCKED_DOORS = {
    "locked_copper_door": ("minecraft:copper_door", "minecraft:redstone_torch"),
}
# Windows: the jar's " # " / "#X#" pattern - three metal ingots around one
# colorless glass. Only iron and copper bind to vanilla items. The jar recipes
# name c: tags, and this pin has no engine-level common tags, so the port
# declares the tags its own recipes read (upstream is a c: tag provider too:
# its jar ships c: tags for its own materials).
WINDOW_METALS = {"iron": "minecraft:iron_ingot", "copper": "minecraft:copper_ingot"}
WINDOW_GLASS_TAG = "c:glass_blocks/colorless"
WINDOW_GLASS = "minecraft:glass"
# Metal leftovers: the jar's vanilla-input stonecutting set - the iron/copper
# catwalk family, mesh fences, bars and overlays, the copper bars, the iron
# ladder and the support wedges. Every recipe takes a vanilla ingot (census of
# the jar's 1,569 recipes), so none binds a create_reborn item. The shaped
# siblings over c:plates/* stay out (no plate provider exists).
# block id -> (template, blocks one ingot cuts into)
LEFTOVERS = {
    "copper_bars": ("minecraft:iron_bars", 4),
    "copper_bars_overlay": ("minecraft:iron_bars", 4),
    "copper_catwalk": ("minecraft:snow", 4),
    "copper_catwalk_railing": ("minecraft:iron_bars", 8),
    "copper_catwalk_stairs": ("minecraft:brick_stairs", 2),
    "copper_mesh_fence": ("minecraft:cobblestone_wall", 4),
    "copper_support_wedge": ("minecraft:ladder", 4),
    "iron_bars_overlay": ("minecraft:iron_bars", 4),
    "iron_catwalk": ("minecraft:snow", 4),
    "iron_catwalk_railing": ("minecraft:iron_bars", 8),
    "iron_catwalk_stairs": ("minecraft:brick_stairs", 2),
    "iron_ladder": ("minecraft:ladder", 2),
    "iron_mesh_fence": ("minecraft:cobblestone_wall", 4),
    "iron_support_wedge": ("minecraft:ladder", 4),
}
# The jar blockstate properties the chosen template does not have.
LEFTOVER_STATE_PROPERTIES = {
    "copper_catwalk": {"bottom": {"type": "boolean"}},
    "iron_catwalk": {"bottom": {"type": "boolean"}},
    "copper_catwalk_stairs": {
        "railing_left": {"type": "boolean"},
        "railing_right": {"type": "boolean"},
    },
    "iron_catwalk_stairs": {
        "railing_left": {"type": "boolean"},
        "railing_right": {"type": "boolean"},
    },
    "copper_support_wedge": {
        "orientation": {"type": "enum", "values": ["1", "2", "3", "4"]}
    },
    "iron_support_wedge": {
        "orientation": {"type": "enum", "values": ["1", "2", "3", "4"]}
    },
}
LEFTOVER_DEFAULT_STATE = {
    "copper_support_wedge": {"orientation": "1"},
    "iron_support_wedge": {"orientation": "1"},
}
# The jar's metal-decoration loot tables carry no tool condition (any tool
# drops them), so the port declares requires_tool false instead of inheriting
# a template's true (the coinstack precedent).
LEFTOVER_PROPERTIES = {
    "hardness": 5.0,
    "explosion_resistance": 6.0,
    "requires_tool": False,
    "random_ticks": False,
    "sounds": "minecraft:iron_block",
}
MOSSY = "mossy_red_bricks"
MOSSY_TEMPLATE = "minecraft:mossy_stone_bricks"
MOSSY_PROPERTIES = {
    "hardness": 2.0,
    "explosion_resistance": 6.0,
    "requires_tool": True,
    "sounds": "minecraft:stone",
}
# The jar's two shapeless mossy recipes: bricks plus one moss source.
MOSSY_SOURCES = {"vine": "minecraft:vine", "moss_block": "minecraft:moss_block"}
# Hulls: the jar cuts each hull from its metal's storage-block tag at a
# stonecutter; its shaped twin also needs c:plates/*, which no provider ships.
# Only iron and copper bind vanilla storage blocks.
HULL_METALS = {"iron": "minecraft:iron_block", "copper": "minecraft:copper_block"}
HULL_PROPERTIES = {
    "hardness": 5.0,
    "explosion_resistance": 6.0,
    "requires_tool": True,
    "sounds": "minecraft:iron_block",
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


def silk_touch_loot_table(block_id):
    """Glass-like loot in 26.3's shape (vanilla glass): only a silk-touch tool
    drops the block."""
    return {
        "type": "minecraft:block",
        "pools": [
            {
                "rolls": 1,
                "condition": "minecraft:tool/can_silk_touch",
                "entries": [{"type": "minecraft:item", "name": block_id}],
            }
        ],
    }


def coinstack_loot_table(metal):
    """The jar's coinstack loot in 26.3's shape: one entry per layer, each
    matching that exact layer state and setting the count to four per layer
    (vanilla snow's table is the same pattern with snowballs)."""
    block_id = f"createdeco:{metal}_coinstack"
    coin = f"createdeco:{metal}_coin"
    entries = [
        {
            "type": "minecraft:item",
            "name": coin,
            "condition": {
                "type": "minecraft:match_block",
                "blocks": block_id,
                "state": {"layers": str(layers)},
            },
            "modifier": {
                "type": "minecraft:set_count",
                "count": layers * COINS_PER_LAYER,
                "add": False,
            },
        }
        for layers in range(1, MAX_COINSTACK_LAYERS + 1)
    ]
    return {
        "type": "minecraft:block",
        "pools": [{"rolls": 1, "bonus_rolls": 0.0, "entries": entries}],
    }


def creative_tab():
    items = ["createdeco:iron_support", "createdeco:copper_support"]
    items += [f"createdeco:{base_id(v)}" for v in VARIANTS]
    items += [f"createdeco:{shape_id(v, s)}" for v in VARIANTS for s in SHAPES]
    items += [f"createdeco:{shape_id('cracked', s)}" for s in SHAPES]
    items.append(f"createdeco:{CRACKED}")
    items.append(f"createdeco:{NUGGET}")
    items += [f"createdeco:{door}" for door in LOCKED_DOORS]
    items += [f"createdeco:{m}_coin" for m in COIN_METALS]
    items += [f"createdeco:{m}_coinstack" for m in COIN_METALS]
    items += [f"createdeco:{m}_window" for m in WINDOW_METALS]
    items += [f"createdeco:{m}_window_pane" for m in WINDOW_METALS]
    items += [f"createdeco:{m}_hull" for m in HULL_METALS]
    items += [f"createdeco:{block_id}" for block_id in LEFTOVERS]
    items.append(f"createdeco:{MOSSY}")
    items += [f"createdeco:mossy_red_brick_{shape}" for shape in SHAPES]
    return {"icon": "createdeco:iron_support", "items": items, "title": "itemGroup.createdeco.main"}


def pickaxe_tag():
    values = [f"createdeco:{base_id(v)}" for v in VARIANTS]
    values += [f"createdeco:{shape_id(v, s)}" for v in VARIANTS for s in SHAPES]
    values += [f"createdeco:{shape_id('cracked', s)}" for s in SHAPES]
    values.append(f"createdeco:{CRACKED}")
    values += [f"createdeco:{door}" for door in LOCKED_DOORS]
    values += [f"createdeco:{block_id}" for block_id in LEFTOVERS]
    values += [f"createdeco:{m}_hull" for m in HULL_METALS]
    values.append(f"createdeco:{MOSSY}")
    values += [f"createdeco:mossy_red_brick_{shape}" for shape in SHAPES]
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
    # The jar's shaped recipes from each full red-brick block into its
    # slab/stairs/wall: the same patterns, counts and groups as the cracked
    # ones, with the variant block as the ingredient.
    for variant in VARIANTS:
        for shape, (pattern, count, group) in SHAPED.items():
            recipe = {
                "type": "minecraft:crafting_shaped",
                "category": "building",
                "key": {"X": f"createdeco:{base_id(variant)}"},
                "pattern": pattern,
                "result": {"id": f"createdeco:{shape_id(variant, shape)}", "count": count},
            }
            if group is not None:
                recipe["group"] = group
            files[f"createdeco/recipe/{shape_id(variant, shape)}.json"] = recipe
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
    # The jar's shaped netherite_ingot recipe: nine nuggets in the full 3x3
    # grid pack back into one netherite ingot (the one remaining jar crafting
    # recipe whose every ingredient this port carries).
    files["createdeco/recipe/netherite_ingot.json"] = {
        "type": "minecraft:crafting_shaped",
        "category": "misc",
        "key": {"X": f"createdeco:{NUGGET}"},
        "pattern": ["XXX", "XXX", "XXX"],
        "result": {"id": "minecraft:netherite_ingot", "count": 1},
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
    # Coins: each metal's coin is a plain item (the vanilla nugget template),
    # its coinstack a block on the vanilla snow layer template (the jar's state
    # is layers=1..8 plus waterlogged; this template has layers only). The jar
    # presses four coins into one stack and unpacks one stack into four, and its
    # loot table drops four coins per layer.
    for metal in COIN_METALS:
        coin = f"{metal}_coin"
        stack = f"{metal}_coinstack"
        files[f"createdeco/horizon/item/{coin}.json"] = {"template": "minecraft:iron_nugget"}
        files[f"createdeco/horizon/block/{stack}.json"] = {
            # The vanilla snow layer gives the layers=1..8 shape, but its own
            # tool and melt rules are snow's, not a coin pile's: the jar's
            # coinstack loot has no tool condition (it drops by hand), so the
            # port declares requires_tool false instead of inheriting snow's
            # true, and stops the random tick that would melt the pile.
            "template": "minecraft:snow",
            "properties": {"requires_tool": False, "random_ticks": False},
            "item": True,
        }
        files[f"createdeco/loot_table/blocks/{stack}.json"] = coinstack_loot_table(metal)
        files[f"createdeco/recipe/{stack}.json"] = {
            "type": "minecraft:crafting_shapeless",
            "category": "misc",
            "ingredients": [f"createdeco:{coin}"] * COINS_PER_LAYER,
            "result": {"id": f"createdeco:{stack}", "count": 1},
        }
        files[f"createdeco/recipe/{coin}.json"] = {
            "type": "minecraft:crafting_shapeless",
            "category": "misc",
            "ingredients": [f"createdeco:{stack}"],
            "result": {"id": f"createdeco:{coin}", "count": COINS_PER_LAYER},
        }
    files["createdeco/tags/block/coin_piles.json"] = {
        "values": [f"createdeco:{m}_coinstack" for m in COIN_METALS]
    }
    # Windows: a full cube on the vanilla glass template per vanilla-bindable
    # metal, its tag-bound shaped recipe and its silk-touch-only loot. The
    # port declares the c: item tags the jar recipes read (no engine common
    # tags exist at this pin).
    for metal, ingot in WINDOW_METALS.items():
        block_id = f"{metal}_window"
        files[f"createdeco/horizon/block/{block_id}.json"] = {
            "template": "minecraft:glass",
            "item": True,
        }
        files[f"createdeco/loot_table/blocks/{block_id}.json"] = silk_touch_loot_table(
            f"createdeco:{block_id}"
        )
        files[f"createdeco/recipe/{block_id}.json"] = {
            "type": "minecraft:crafting_shaped",
            "category": "building",
            "key": {"#": f"#c:ingots/{metal}", "X": f"#{WINDOW_GLASS_TAG}"},
            "pattern": [" # ", "#X#"],
            "result": {"id": f"createdeco:{block_id}", "count": 2},
        }
        files[f"c/tags/item/ingots/{metal}.json"] = {"values": [ingot]}
    files[f"c/tags/item/glass_blocks/colorless.json"] = {"values": [WINDOW_GLASS]}
    # The jar's own tags listing its windows: common glass blocks (block side)
    # and vanilla's impermeable.
    window_ids = [f"createdeco:{metal}_window" for metal in WINDOW_METALS]
    files["c/tags/block/glass_blocks.json"] = {"values": window_ids}
    files["minecraft/tags/block/impermeable.json"] = {"values": window_ids}
    # Window panes: a thin pane on the vanilla glass_pane template per carried
    # window metal, six windows in two rows -> sixteen panes, the jar's
    # silk-touch-only pane loot and its c:glass_panes tag entry.
    for metal in WINDOW_METALS:
        pane = f"{metal}_window_pane"
        files[f"createdeco/horizon/block/{pane}.json"] = {
            "template": "minecraft:glass_pane",
            "item": True,
        }
        files[f"createdeco/loot_table/blocks/{pane}.json"] = silk_touch_loot_table(
            f"createdeco:{pane}"
        )
        files[f"createdeco/recipe/{pane}.json"] = {
            "type": "minecraft:crafting_shaped",
            "category": "building",
            "key": {"#": f"createdeco:{metal}_window"},
            "pattern": ["###", "###"],
            "result": {"id": f"createdeco:{pane}", "count": 16},
        }
    files["c/tags/block/glass_panes.json"] = {
        "values": [f"createdeco:{metal}_window_pane" for metal in WINDOW_METALS]
    }
    # Metal leftovers: one carried block per vanilla-input stonecutting recipe,
    # its self-drop loot, and the same tags the jar puts it in (restricted to
    # the ids this port carries; tag merges are additive).
    for block_id, (template, count) in LEFTOVERS.items():
        declaration = {
            "template": template,
            "properties": LEFTOVER_PROPERTIES,
            "item": True,
        }
        if block_id in LEFTOVER_STATE_PROPERTIES:
            declaration["state_properties"] = LEFTOVER_STATE_PROPERTIES[block_id]
        if block_id in LEFTOVER_DEFAULT_STATE:
            declaration["default_state"] = LEFTOVER_DEFAULT_STATE[block_id]
        files[f"createdeco/horizon/block/{block_id}.json"] = declaration
        files[f"createdeco/loot_table/blocks/{block_id}.json"] = loot_table(
            f"createdeco:{block_id}", slab=False
        )
        metal = block_id.split("_")[0]
        files[f"createdeco/recipe/{block_id}_from_stonecutting.json"] = {
            "type": "minecraft:stonecutting",
            "ingredient": f"minecraft:{metal}_ingot",
            "result": {"id": f"createdeco:{block_id}", "count": count},
        }
    files[f"createdeco/horizon/block/{MOSSY}.json"] = {
        "template": MOSSY_TEMPLATE,
        "properties": MOSSY_PROPERTIES,
        "item": True,
    }
    files[f"createdeco/loot_table/blocks/{MOSSY}.json"] = loot_table(
        f"createdeco:{MOSSY}", slab=False
    )
    for stem, moss in MOSSY_SOURCES.items():
        files[f"createdeco/recipe/{MOSSY}_from_{stem}.json"] = {
            "type": "minecraft:crafting_shapeless",
            "category": "building",
            "ingredients": ["minecraft:bricks", moss],
            "result": {"id": f"createdeco:{MOSSY}", "count": 1},
        }
    # The mossy family's derived shapes: the vanilla brick slab/stairs/wall
    # templates on the mossy texture, cut from the carried mossy block (two
    # slabs or one stairs/wall) and crafted from it with the jar's patterns.
    for shape, (_, full_count) in SHAPES.items():
        block_id = f"mossy_red_brick_{shape}"
        files[f"createdeco/horizon/block/{block_id}.json"] = block_declaration(shape)
        files[f"createdeco/loot_table/blocks/{block_id}.json"] = loot_table(
            f"createdeco:{block_id}", slab=shape == "slab"
        )
        files[f"createdeco/recipe/{block_id}_from_{MOSSY}_stonecutting.json"] = {
            "type": "minecraft:stonecutting",
            "ingredient": f"createdeco:{MOSSY}",
            "result": {"id": f"createdeco:{block_id}", "count": full_count},
        }
        pattern, count, group = SHAPED[shape]
        recipe = {
            "type": "minecraft:crafting_shaped",
            "category": "building",
            "key": {"X": f"createdeco:{MOSSY}"},
            "pattern": pattern,
            "result": {"id": f"createdeco:{block_id}", "count": count},
        }
        if group is not None:
            recipe["group"] = group
        files[f"createdeco/recipe/{block_id}.json"] = recipe
    # Hulls: a metal crate on the dispenser template (the supports' proven
    # facing template), its self-drop loot, the jar's stonecutting recipe from
    # the port's own c:storage_blocks tag declaration, and the jar's hull
    # block tag. The shaped twin stays out while c:plates/* has no provider.
    for metal, storage in HULL_METALS.items():
        block_id = f"{metal}_hull"
        files[f"createdeco/horizon/block/{block_id}.json"] = {
            "template": "minecraft:dispenser",
            "default_state": {"facing": "south"},
            "properties": HULL_PROPERTIES,
            "item": True,
        }
        files[f"createdeco/loot_table/blocks/{block_id}.json"] = loot_table(
            f"createdeco:{block_id}", slab=False
        )
        files[f"createdeco/recipe/{block_id}_from_stonecutting.json"] = {
            "type": "minecraft:stonecutting",
            "ingredient": f"#c:storage_blocks/{metal}",
            "result": {"id": f"createdeco:{block_id}", "count": 1},
        }
        files[f"c/tags/item/storage_blocks/{metal}.json"] = {"values": [storage]}
    files["createdeco/tags/block/train_hulls.json"] = {
        "values": [f"createdeco:{metal}_hull" for metal in HULL_METALS]
    }
    # The jar's two catwalk-stairs recipes: two catwalks plus one bars item in
    # the corner pattern " c" / "cb" make two stairs. The copper twin takes the
    # port's copper bars, not vanilla iron bars (the jar's exact ingredient).
    for metal in ("iron", "copper"):
        bars = "minecraft:iron_bars" if metal == "iron" else "createdeco:copper_bars"
        files[f"createdeco/recipe/{metal}_catwalk_stairs.json"] = {
            "type": "minecraft:crafting_shaped",
            "category": "misc",
            "key": {"b": bars, "c": f"createdeco:{metal}_catwalk"},
            "pattern": [" c", "cb"],
            "result": {"id": f"createdeco:{metal}_catwalk_stairs", "count": 2},
        }
    family = list(LEFTOVERS)
    files["createdeco/tags/block/catwalks.json"] = {
        "values": [f"createdeco:{k}" for k in family if k.endswith("_catwalk")]
    }
    files["createdeco/tags/block/catwalk_stairs.json"] = {
        "values": [f"createdeco:{k}" for k in family if k.endswith("_catwalk_stairs")]
    }
    files["createdeco/tags/block/railings.json"] = {
        "values": [f"createdeco:{k}" for k in family if k.endswith("_catwalk_railing")]
    }
    files["createdeco/tags/block/support_wedges.json"] = {
        "values": [f"createdeco:{k}" for k in family if k.endswith("_support_wedge")]
    }
    files["createdeco/tags/block/ladders.json"] = {"values": ["createdeco:iron_ladder"]}
    files["minecraft/tags/block/bars.json"] = {
        "values": [
            "createdeco:iron_bars_overlay",
            "createdeco:copper_bars_overlay",
            "createdeco:copper_bars",
        ]
    }
    files["minecraft/tags/block/climbable.json"] = {"values": ["createdeco:iron_ladder"]}
    fences = [f"createdeco:{k}" for k in family if k.endswith("_mesh_fence")]
    files["minecraft/tags/block/fences.json"] = {"values": fences}
    files["minecraft/tags/item/fences.json"] = {"values": fences}
    files["minecraft/tags/block/stairs.json"] = {
        "values": [f"createdeco:{k}" for k in family if k.endswith("_catwalk_stairs")]
    }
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
