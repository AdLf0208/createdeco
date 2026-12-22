//! Create Deco — the one `impl Hooks` at the crate root.
//!
//! Slice 1 is the vanilla-material support family: two decorative blocks
//! (`iron_support`, `copper_support`) declared as content on the dispenser
//! template with the jar's exact plus-pattern recipes (four vanilla ingots
//! in, four supports out). Slice 2 adds the red-brick base variants
//! (`corner/long/short/tiled_red_bricks`) cut from one vanilla bricks block
//! at a stonecutter. Slice 3 adds their derived shapes, slice 4 the
//! cracked red bricks block smelted or blasted from vanilla bricks, and
//! slice 5 its slab/stairs/wall cut from the cracked block. Slice 11 adds the
//! coin round trip: copper/gold/netherite coins press into their coinstack and
//! unpack back, the coinstack a layered block on the vanilla snow template.
//! Slice 12 adds the remaining four coin piles (iron, zinc, brass,
//! industrial_iron) with the same round trip and layered loot.
//! Slice 16 adds the iron and copper windows (three ingots around one
//! colorless glass) with the port's own c: item tag declarations and the
//! jar's silk-touch-only loot.
//! Slice 17 adds the iron and copper window panes (six windows in two rows
//! make sixteen panes) on the vanilla glass_pane template, with the 16-state
//! multipart blockstate and the same silk-touch-only loot. Slice 18 adds the
//! pure pane connection rule (which horizontal sides a pane connects to) that
//! the in-game leg proves against all 16 states and the vanilla differential.
//! Slice 21 adds the vanilla-input metal leftovers: the iron/copper catwalk
//! set, mesh fences, bars overlays, the copper bars, the iron ladder and both
//! support wedges cut from vanilla ingots at a stonecutter, plus mossy red
//! bricks from bricks with vine or a moss block. Slice 22 adds the mossy
//! red-brick family: its slab/stairs/wall cut from the carried mossy block and
//! crafted from it shaped, plus the two catwalk-stairs corner recipes.
//! No hook
//! behaviour is needed yet, so this glue is
//! intentionally empty; the pure rules live in [`runtime`] (recipe shapes
//! and the parent-surface refusal table, no `mod_api` types), pinned by
//! unit tests and proven in game by `tools/e2e.sh`. Parent-bound siblings
//! (zinc/brass/andesite/industrial-iron supports, sheet metals) stay out
//! until the `create_reborn` surface they bind to lands — see `notes.md`.
use mod_api::{self, Hooks};

pub mod runtime;

#[derive(Default)]
struct Mod;

#[mod_api::horizon_mod]
impl Hooks for Mod {}
