# Create Deco (Horizon)

Clean-room Rust port of Create Deco under registry id `createdeco`.

- Slice 1 (0.1.0): the vanilla-material support family — `createdeco:iron_support`
  and `createdeco:copper_support`, each crafted from four vanilla ingots in the
  jar's hollow-plus pattern (`" b " / "b b" / " b "` → 4 supports).
- Slice 2 (0.1.1): the red-brick base variants (`corner_red_bricks`,
  `long_red_bricks`, `short_red_bricks`, `tiled_red_bricks`), each cut from one
  `minecraft:bricks` block at a stonecutter, with their own loot tables and
  pickaxe tag.
- Slice 3 (0.1.2): the derived shapes of every base variant
  (`corner/long/short/tiled_red_brick_{slab,stairs,wall}`), on vanilla brick
  slab/stairs/wall templates, with every stonecutting recipe whose input is
  carried: from `minecraft:bricks`, from each full brick block, and between
  sibling shapes (a full block yields two slabs or one stairs/wall; a slab
  re-cuts one slab). Slab loot drops two for a double slab.
- Slice 4 (0.1.3): `createdeco:cracked_red_bricks`, smelted in a furnace
  (200 ticks) or blasted in a blast furnace (100 ticks) from one
  `minecraft:bricks`, with its loot table and pickaxe tag.
- Slice 5 (0.1.4): the cracked-brick shapes (`cracked_red_brick_slab`,
  `_stairs`, `_wall`), cut from `createdeco:cracked_red_bricks` at a
  stonecutter (two slabs or one stairs/wall per block), with their loot tables
  and pickaxe tag.
- Slice 6 (0.1.5): the cracked-brick shaped crafting recipes at a crafting
  table — three cracked bricks in a row make six slabs, the six-brick
  staircase makes four stairs, and two rows of three make six walls.
- Slice 7 (0.1.6): the `createdeco:netherite_nugget` item and the jar's
  shapeless recipe that breaks one `minecraft:netherite_ingot` into nine
  nuggets, with a generated nugget texture, model and lang.
- Slice 8 (0.1.7): the `createdeco:locked_copper_door`, crafted shapelessly
  from one `minecraft:copper_door` plus one `minecraft:redstone_torch`, on the
  vanilla copper door template with generated door textures and models and a
  loot table that drops the door only from its lower half.

Pure rules live in `src/runtime.rs` (unit-tested, including the parent-surface
refusal table); the blocks are content on vanilla templates with generated
assets (`tools/gen_assets.py`, zero jar-derived bytes).

Parent-bound families (zinc/brass/andesite/industrial-iron supports, sheet
metals, hulls, lamps) are blocked on the `create_reborn` surface they bind to
(no plate/sheet item has landed) — see `notes.md` for the per-part table.
Licence text of record is CC0-1.0 (upstream repo LICENSE; the jar's mods.toml
says "All Rights Reserved" from an un-edited template default — quoted in
`notes.md`).
