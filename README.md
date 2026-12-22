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
- Slice 9 (0.1.8): the jar's 12 shaped crafting recipes that turn each full
  red-brick block (`corner/long/short/tiled_red_bricks`) into its
  slab/stairs/wall at a crafting table (slab x6 from a row of three, stairs x4
  and wall x6 from six), the same patterns as the cracked-brick recipes.
- Slice 10 (0.1.9): the jar's shaped `netherite_ingot` recipe — nine
  `createdeco:netherite_nugget` in the full 3x3 grid pack back into one
  `minecraft:netherite_ingot` (the round trip of the slice-7 nugget).
- Slice 11 (0.1.10): the coin round trip for copper, gold and netherite —
  four `createdeco:<metal>_coin` press into one `createdeco:<metal>_coinstack`
  and one coinstack unpacks into four coins, the coinstack a layered block on
  the vanilla snow template (`layers=1..8`) whose loot drops four coins per
  layer (32 at the full stack).
- Slice 12 (0.1.11): the remaining four coin piles (`iron`, `zinc`, `brass`,
  `industrial_iron`) with the same round trip, layered loot and generated
  art; the jar's `create:pressing` coin sources stay
  `blocked(parent-surface: create_reborn:mechanical_press)`.
- Slice 16 (0.1.12): the `iron_window` and `copper_window` blocks, three metal
  ingots around one colorless glass in the jar's `" # " / "#X#"` pattern
  (two windows per craft), on the vanilla glass template with the jar's
  silk-touch-only loot. The jar recipes name `c:` item tags and this pin has
  no engine-level common tags, so the port declares `c:ingots/iron`,
  `c:ingots/copper` and `c:glass_blocks/colorless` itself (upstream is a `c:`
  tag provider too).
- Slice 17 (0.1.13): the `iron_window_pane` and `copper_window_pane` blocks,
  six windows in two rows making sixteen panes, on the vanilla `glass_pane`
  template with the full 16-state multipart blockstate and the jar's
  silk-touch-only loot (`c:glass_panes` declared for both).
- Slice 18 (0.1.14): the pane connection states proven in game — for every
  subset of the four horizontal sides, panes on exactly those sides make the
  centre report exactly that subset, for `iron_window_pane`,
  `copper_window_pane` and `minecraft:glass_pane` (the two must match the
  vanilla booleans); a stone beside a pane attaches exactly east. The pure
  connection rule is in `src/runtime.rs`.
- Slice 21 (0.1.15): the vanilla-input metal leftovers, 16 jar recipes whose
  every ingredient is a vanilla item: at a stonecutter one ingot cuts
  `{iron,copper}_catwalk` x4, `_catwalk_stairs` x2, `_catwalk_railing` x8,
  `_mesh_fence` x4, `_bars_overlay` x4, `iron_ladder` x2, `copper_bars` x4 and
  `{iron,copper}_support_wedge` x4; plus `mossy_red_bricks` from
  `minecraft:bricks` with `minecraft:vine` or `minecraft:moss_block`.
- Slice 22 (0.1.16): the mossy red-brick family — `mossy_red_brick_slab`,
  `_stairs` and `_wall` cut from the carried `mossy_red_bricks` at a
  stonecutter (slab x2, stairs x1, wall x1) and crafted from it shaped (slab
  x6 from a row of three, stairs x4 and wall x6 from six), the same jar
  patterns as the cracked family; plus the jar's two catwalk-stairs corner
  recipes (two catwalks and one bars item in `" c" / "cb"` → two stairs; iron
  takes `minecraft:iron_bars`, copper takes `createdeco:copper_bars`).
- Slice 26 (0.1.17): the `iron_hull` and `copper_hull` blocks, one stonecut
  from a vanilla storage block (`#c:storage_blocks/{iron,copper}`, declared by
  the port itself, exactly as the windows declare their `c:` tags), on the
  dispenser template with all six facing variants and self-drop loot; the
  shaped hull twins stay `blocked(parent-surface: c:plates/*)`.

Pure rules live in `src/runtime.rs` (unit-tested, including the parent-surface
refusal table); the blocks are content on vanilla templates with generated
assets (`tools/gen_assets.py`, zero jar-derived bytes).

Parent-bound families (zinc/brass/andesite/industrial-iron supports, sheet
metals, lamps, and the shaped halves of the hulls) are blocked on the
`create_reborn`/`c:plates` surface they bind to (no plate/sheet item has
landed) — see `notes.md` for the per-part table.
Licence text of record is CC0-1.0 (upstream repo LICENSE; the jar's mods.toml
says "All Rights Reserved" from an un-edited template default — quoted in
`notes.md`).
