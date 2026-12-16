//! Create Deco — the one `impl Hooks` at the crate root.
//!
//! Slice 1 is the vanilla-material support family: two decorative blocks
//! (`iron_support`, `copper_support`) declared as content on the dispenser
//! template with the jar's exact plus-pattern recipes (four vanilla ingots
//! in, four supports out). No hook behaviour is needed yet, so this glue is
//! intentionally empty; the pure rules live in [`runtime`] (recipe shapes
//! and the parent-surface refusal table, no `mod_api` types), pinned by
//! unit tests and proven in game by `tools/e2e.sh`. Parent-bound siblings
//! (zinc/brass/andesite/industrial-iron supports) stay out until the
//! `create_reborn` surface they bind to lands — see `notes.md`.
use mod_api::{self, Hooks};

pub mod runtime;

#[derive(Default)]
struct Mod;

#[mod_api::horizon_mod]
impl Hooks for Mod {}
