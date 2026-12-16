# Create Deco — port notes (slice 1: vanilla-material supports, 0.1.0)

Skills: superpowers/using-superpowers, writing-plans, test-driven-development, verification-before-completion; BeautifulRust/rust-best-practices

- **Class / tier:** `content` / `data` (decorative blocks; slice-1 behaviour is
  crafting + placement only). Approach per pin `docs/modpacks.md`: data-tier
  carry-over shape (block declarations on vanilla templates + recipes/loot/lang),
  with the pure recipe rules in `src/runtime.rs` and an intentionally empty
  `impl Hooks` glue. Kind is `native-mod` from 0.1.0 (the mod will ever need
  code when parent-bound recipes land; campaign kind ruling).
- **Pin:** Horizon `7ec3f5b46c2cd06bff377e8080bffef3e7edff19` + mixins
  `e59da9094f0c2fdda6c627fe9eff22dec6a906f0`, launcher 0.2.110, Minecraft 26.3.
- **Registry id:** `createdeco` (re-verified 404 on horizon-mods `main` for both
  `createdeco` and `create_deco`; `createaddition`/`create_hypertube` exist,
  untouched). First publication path.
- **Licence (quoted honestly, sources disagree):** Modrinth project field = MIT;
  upstream repo `talrey/CreateDeco` @ `98dd9713d73abfb030ad0fd6e16e21b3e1c8fc80`
  LICENSE file = CC0-1.0 (whole-work waiver, no assets carve-out); jar
  `neoforge.mods.toml` = "All Rights Reserved", expanded from `gradle.properties`
  `mod_license=All Rights Reserved` whose own comment says that is the default.
  No licence file ships inside the jar. Verdict: licence text of record = CC0-1.0
  (the repo LICENSE file beats the template default; Modrinth MIT corroborates
  permissive intent), rank 0. Ledger license = `CC0-1.0`. Assets are regenerated
  regardless (below), so the assets-coverage dispute cannot leak. Orchestrator
  to confirm this reading.
- **Gates (before scaffold build):** ledger row added, then
  `licence-gate.py createdeco` exit 0 and `dispatch-gate.py createdeco` exit 0
  ("not on main: a first publication"). Full log:
  `ports/_shared/evidence/createdeco/gate-first.log`.
- **Author repo:** `gh repo view AdLf0208/createdeco` → does not exist.
  Tier G skipped (no-repo); hosted leg `blocked(no author repo)`; licensed local
  fallback used (local ladder + launcher `native-build` e2e in the prepared
  crb-e2e-root, released launcher 0.2.110). No repo was created.
- **Wiring rule (owner 2026-12-16):** parent binding references `create_reborn:`
  ids only — never upstream `create:`, never createaddition/create_hypertube.

## Upstream analysis (clean-room, inventory only)

Jar `createdeco-2.1.3.jar` (Modrinth, 1.21.1 NeoForge; sha256
`edacf1ad0bd6b9f1667d711650dc0cde604356d91caca7ca1ec428c2f9400c6e`, kept in
`ports/_shared/licence-cache/`): 6,395 entries, 389 blockstate ids, 1,719
recipes. Families × materials: coloured bricks + variants, sheet metals, hulls,
supports/wedges, doors/trapdoors, windows/panes, lamps, catwalks/railings,
mesh fences, bars, placards, decals, shipping containers, coins. Of 1,719
recipes, 215 have no `createdeco:` input and most of those take `c:plates/*`
tags or `create:*` items. The shallow upstream clone was deleted after these
findings were recorded (jar census + repo LICENSE read only; no Java read).

## Slice 1 subset (gate-decided)

The **supports family**, vanilla-material members only — the jar's hollow-plus
pattern `" b " / "b b" / " b "` (edge-midpoint cells, centre empty):

- `createdeco:iron_support` — `minecraft:iron_ingot` ×4 → 4 (jar recipe exact).
- `createdeco:copper_support` — `minecraft:copper_ingot` ×4 → 4 (jar recipe exact).

Blocks sit on the `minecraft:dispenser` template (gives `facing`); readbacks
are `createdeco:iron_support[facing=west,triggered=false]` /
`createdeco:copper_support[facing=south,triggered=false]`. Deviations: upstream
support state is `facing + waterlogged`; the template's `triggered` property
rides along instead (no waterlogged at this template). Upstream hardness/sound
are Java-side; slice values are iron/copper-block-like and recorded here.

## Parent-binding table (upstream `create:` → our `create_reborn:`)

| Part | Needs (upstream) | Verdict |
|---|---|---|
| iron_support | `minecraft:iron_ingot` | lands (vanilla) |
| copper_support | `minecraft:copper_ingot` | lands (vanilla) |
| zinc_support | `create:zinc_ingot` | blocked(parent-surface: create_reborn:zinc_ingot) |
| brass_support | `create:brass_ingot` | blocked(parent-surface: create_reborn:brass_ingot) |
| andesite_support | `create:andesite_alloy` | blocked(parent-surface: create_reborn:andesite_alloy) |
| industrial_iron_support | `createdeco:industrial_iron_ingot` ← `create:industrial_iron_block` | blocked(parent-surface: create_reborn:industrial_iron_block) |
| sheet_metal / hull / lamp / mesh-fence families | `c:plates/<metal>`, `create:*` ingots | blocked(parent-surface: create_reborn:<metal> — none landed) |

`create_reborn` slice 1 landed only `creative_motor`, `shaft`, `cogwheel`
(read-only evidence, its `notes.md`); no deco ingredient surface exists.

## Coverage (jar family → status)

| Family | Status |
|---|---|
| supports — iron, copper | tested — e2e craft (exact output/consumed), place+readback, loot drop 1 |
| supports — zinc, brass, andesite, industrial_iron (+ wedges) | blocked(parent-surface: create_reborn:zinc_ingot / brass_ingot / andesite_alloy / industrial_iron_block) |
| sheet metals, hulls | blocked(parent-surface: create_reborn plates — none landed) |
| lamps (metals × colours) | blocked(parent-surface: create_reborn plates/nuggets — none landed) |
| coloured bricks + variants | not ported — base recipes take `create:asurine/crimsite/ochrum/...` → blocked(parent-surface: create_reborn:asurine et al.) |
| doors, trapdoors, windows, catwalks, mesh fences, bars | blocked(parent-surface: create_reborn:<metal> ingots/plates — none landed) |
| placards, decals, shipping containers, coins | not ported — slice-1 scope (one family) |

## Verification

(Filled from the recorded runs; see `ports/_shared/evidence/createdeco/`.)

- Unit: `cargo test` 8 passed (hollow-plus exact, filled-centre/corner/wrong-metal
  refusals, zinc_support parent-surface refusal naming `create_reborn:zinc_ingot`);
  clippy `-D warnings` 0; `cargo fmt --check` 0. TDD red first: `red.log` EXIT:101.
- Package ×2 byte-identical; `cargo horizon-mod check` exit 0; `fits` exit 0.
- E2E (local fallback, no author repo): `e2e-default.log` PASS + `EXIT:0` —
  vanilla differential crafts `minecraft:iron_trapdoor` (2×2) in the same
  harness; corner-filled grid leaves slot 200 empty; iron craft slot 200 =
  `{"count":4,"item":"createdeco:iron_support"}` with 4 iron_ingot consumed;
  copper likewise; `create_reborn:zinc_ingot` give refused
  (`{"error":"unknown item create_reborn:zinc_ingot"}`); place readbacks exact;
  survival break drops exactly 1 iron_support. `e2e-selftest.log` FAIL + `EXIT:1`
  naming observed slot-200 `createdeco:iron_support` against the inverted
  expectation. `check-e2e-logs.py createdeco --strict` exit 0.
- Vision: first frame showed missing-texture checker (model faces named the
  texture id instead of `#0`) — a real discrepancy caught by read-opening,
  fixed in the generator, re-proven: copper plate + cross seam renders, iron
  plate icon in hotbar; verdict + sha256 `82220f08…` in the slice report;
  PNGs deleted locally per protocol.
- Control leg: `blocked(control-launch)` locally — unmodded control exports
  stall at the title/missing-mods state in this launcher home (probe evidence
  in `e2e-control.log`); SELFTEST + vanilla differential carry the
  fail-capability proof. Package: `createdeco.hmod` 14,236 B, sha256
  `fdc3e0a6cb667a23f80ee07525f7f2efe92d5799eabbd2245171f55c66fce6c1`
  (24 entries; rebuilt ×2 byte-identical from the final tree after the
  recipe string-format and texture-binding fixes), deployed at the port root.

## Next slice

Next deco family once `create_reborn` lands an ingredient surface: the
**sheet-metal family** (`iron_sheet_metal` first — 2×2 plate → 4), gated on
`blocked(parent-surface: create_reborn:iron_sheet/plate)` becoming real.
In-game assertion: craft 2×2 of the parent plate item at a crafting table,
assert slot 200 = `4 createdeco:iron_sheet_metal` with plates consumed, and
`ctl block` readback of the placed block's exact `axis` state. If the parent
surface still has not landed, the next standalone candidates are the
vanilla-only brick stonecutting variants (`minecraft:bricks` → corner/tiled
red bricks), each with its stonecutter assertion.
