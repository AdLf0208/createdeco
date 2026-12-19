//! Create Deco — the one `impl Hooks` at the crate root.
//!
//! Slice 1 is the vanilla-material support family: two decorative blocks
//! (`iron_support`, `copper_support`) declared as content on the dispenser
//! template with the jar's exact plus-pattern recipes (four vanilla ingots
//! in, four supports out). Slice 2 adds the red-brick base variants
//! (`corner/long/short/tiled_red_bricks`) cut from one vanilla bricks block
//! at a stonecutter. Slice 3 adds their derived shapes, slice 4 the
//! cracked red bricks block smelted or blasted from vanilla bricks, and
//! slice 5 its slab/stairs/wall cut from the cracked block. No hook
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
