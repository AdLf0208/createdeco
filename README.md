# Create Deco (Horizon)

Clean-room Rust port of Create Deco under registry id `createdeco`. Slice 1
(0.1.0): the vanilla-material support family — `createdeco:iron_support` and
`createdeco:copper_support`, each crafted from four vanilla ingots in the jar's
hollow-plus pattern (`" b " / "b b" / " b "` → 4 supports). Pure recipe rules
live in `src/runtime.rs` (unit-tested, including the parent-surface refusal
table); the blocks are content on the dispenser template with generated
assets (`tools/gen_assets.py`, zero jar-derived bytes).

Parent-bound families (zinc/brass/andesite/industrial-iron supports, sheet
metals, hulls, lamps) are blocked on the `create_reborn` surface they bind
to — see `notes.md` for the per-part table. Licence text of record is
CC0-1.0 (upstream repo LICENSE; the jar's mods.toml says "All Rights
Reserved" from an un-edited template default — quoted in `notes.md`).
