#!/usr/bin/env bash
# In-game check for Create Deco (slice 3: derived shapes; slice 2: red-brick
# variants; slice 1: supports).
#
#   tools/e2e.sh             # GAME=<launcher-built game> CTL=<horizon-ctl>
#   SELFTEST=1 tools/e2e.sh  # inverts the first stonecutter expectation: MUST
#                            # exit 1 naming the observed recipe map.
#   EXPECT_MOD=0 tools/e2e.sh  # control leg on the unmodded game: the mod's
#                            # ids must be unknown.
#
# Legs (all in the Overworld on a stone floor at y=99, player at y=100;
# the End spawn platform races the void fall on slow starts):
#   stonecut — tools/stonecut_check.py: every shipped red-brick stonecutting
#              recipe (read from data/createdeco/recipe/) cut at a stonecutter,
#              each taken result consuming exactly one input; minecraft:stone
#              control lists no createdeco result.
#   furnace  — tools/furnace_check.py: minecraft:bricks + fuel in a furnace cook
#              into createdeco:cracked_red_bricks x1 (input consumed, result
#              taken), the same in a blast furnace, and a stone-in-furnace
#              control that yields no createdeco output; then the block is
#              placed, read back exact and later survival-broken for 1 loot.
#   bricks  — place each red-brick base variant, read back the exact id,
#              survival-break each with a pickaxe and assert exactly 1.
#   craft   - tools/craft_check.py: corner-filled grid empty, iron plus ->
#              4 createdeco:iron_support (4 iron_ingot consumed), copper plus
#              -> 4 createdeco:copper_support (4 copper_ingot consumed),
#              create_reborn:{zinc_ingot,brass_ingot,andesite_alloy,
#              industrial_iron_block} refused and the matching
#              createdeco:<metal>_{support,window,window_pane,support_wedge}
#              refused too (parent differential; a vanilla ingot is the
#              positive control), and the remaining hull metals
#              (zinc/brass/industrial_iron/andesite) refused with their
#              createdeco:<metal>_hull (minecraft:iron_block is the control),
#              and the four catwalk/mesh-fence/bars metals refused with their
#              createdeco:<metal>_{catwalk,catwalk_stairs,catwalk_railing,
#              mesh_fence,bars_overlay} (minecraft:iron_ingot is the control).
#   place   — give both supports, place each with `ctl place`, read back the
#              exact block state (`facing=...` on the dispenser template).
#   loot    — survival-break the placed iron support: exactly 1 item drops.
#   shapes  — place each derived shape (slab/stairs/wall per brick pattern and
#              the three cracked-brick shapes), read back its exact state
#              properties (slab type=bottom, stairs half=bottom, wall up=true),
#              survival-break each and assert its loot; a setblock double slab
#              must drop 2.
#   lock    — place createdeco:locked_copper_door, read back half=lower on the
#              bottom block and half=upper above it; survival-break the LOWER
#              half and assert exactly one door loots (the upper half is gone
#              and dropped nothing); break a second door from its UPPER half and
#              assert still exactly one door total (drops=1, the lower half pops
#              off with its own drop, never a double drop), with a vanilla
#              minecraft:copper_door upper-half break as the differential.
#   coins   — tools/coin_check.py: every carried coinstack placed at layers=1
#              and layers=8, read back by exact state, survival-broken for 4
#              and 32 coins; vanilla snow at layers=8 drops snowballs instead.
#   windows — tools/window_check.py: four ingots around one glass craft 2
#              iron/copper windows through the port's own c: tags, the brick
#              centre is the empty control, the placed window reads back exact,
#              and the silk-touch-only loot drops 0 without and 1 with silk
#              touch (vanilla glass as the differential); windows.png captured.
#              Then the panes: six windows in two rows craft 16
#              iron/copper panes, five windows + a brick is the empty control,
#              the placed pane reads back the exact vanilla glass_pane state,
#              and its silk-touch-only loot drops 0/1 with vanilla glass_pane
#              as the differential; panes.png captured. Then the connection
#              states: all 16 subsets of the four horizontal sides read back
#              exact on the centre pane (iron, copper, and the vanilla
#              glass_pane differential reporting the same booleans), and a
#              stone beside a pane attaches exactly east;
#              pane-connections.png captured.
#   leftovers — tools/leftover_check.py: every carried metal-leftover block
#              (the iron/copper catwalk set, mesh fences, bars overlays, the
#              copper bars, the iron ladder, both support wedges) and the mossy
#              red bricks is given, placed, read back by exact id, captured in
#              the same run (leftovers.png front, leftovers-top.png top-down)
#              and survival-broken for exactly one looted item.
#   hulls    — place createdeco:{iron,copper}_hull, read back facing, express
#              all six facing variants, capture hulls.png, survival-break each
#              for exactly 1. The stonecut recipe from #c:storage_blocks is cut
#              by the stonecut leg above; the shaped twins are not carried
#              (c:plates/* has no provider).
#
# Screenshots are taken inside this same run (--offscreen) after the parsed
# assertions pass; the caller read-opens them and records verdict + sha256,
# then deletes the PNGs (they never ship).
set -uo pipefail

SELFTEST=${SELFTEST:-0}
EXPECT_MOD=${EXPECT_MOD:-1}

PORT=${PORT:-$(cd "$(dirname "$0")/.." && pwd)}
GAME=${GAME:-$HOME/.cache/horizon-e2e/7ec3f5b/createdeco/horizon-client}
CTL=${CTL:-/home/adlf/Desktop/all_the_mods_10_rust_rewrite/ports/_shared/bin/horizon-7ec3f5b/horizon-ctl}
RES=${RES:-${HORIZON_RES:-/home/adlf/Desktop/horizon/.local/horizon-client/26.3}}
SOCK=${SOCK:-/tmp/opencode/createdeco-e2e.sock}
SHOT_DIR=${SHOT_DIR:-}

[ -x "$CTL" ] || { echo "missing horizon-ctl: $CTL"; echo "EXIT:1"; exit 1; }
[ -x "$GAME" ] || { echo "missing game: $GAME"; echo "EXIT:1"; exit 1; }
[ -d "$RES/assets" ] || { echo "missing prepared resources: $RES"; echo "EXIT:1"; exit 1; }

SCRATCH=$(mktemp -d /tmp/opencode/createdeco-home.XXXXXX)
export HORIZON_HOME=$SCRATCH/game
export HORIZON_LAUNCHER_HOME=$SCRATCH/launcher
export XDG_DATA_HOME=$SCRATCH/data
export XDG_CONFIG_HOME=$SCRATCH/config
export HORIZON_NO_AUDIO=1
mkdir -p "$(dirname "$SOCK")"
rm -f "$SOCK"
[ -n "$SHOT_DIR" ] || SHOT_DIR=$SCRATCH/shots
mkdir -p "$SHOT_DIR"

ctl() { "$CTL" --socket "$SOCK" "$@"; }

cleanup() {
    rc=$?
    ctl quit >/dev/null 2>&1 || true
    rm -rf "$SCRATCH"
    echo "EXIT:$rc"
}
trap cleanup EXIT

fail() {
    echo "FAIL: $*" >&2
    ctl logs --lines 40 >&2 2>/dev/null || true
    exit 1
}

block_at() { ctl block "$1" "$2" "$3" | jq -r '.block // empty'; }
state_at() { ctl block "$1" "$2" "$3" | jq -r '.state // empty'; }

setblock_end() { ctl command "execute in minecraft:overworld run setblock $*" >/dev/null; }

echo "== launch (world CreateDecoE2E, expect_mod=$EXPECT_MOD selftest=$SELFTEST) =="
ctl launch --game "$GAME" --world CreateDecoE2E --seed 20261216 --creative --offscreen --wait \
    --resources "$RES" >/dev/null || fail "launch failed"
ctl wait-ready 120 >/dev/null || fail "world never became ready"

ctl command "execute in minecraft:overworld run fill -12 99 -6 20 99 6 minecraft:stone" >/dev/null
ctl command "gamemode creative @s" >/dev/null
# Deterministic environment: with hostile mobs and starvation able to kill the
# player mid-leg (a red run lost the coin leg to a player death with no death
# message in the log), peaceful removes both without touching any assertion.
ctl command "difficulty peaceful" >/dev/null
# Spawn-void race: the player can die before the floor lands on a slow start.
# Re-teleport until a live player state in The End answers.
for attempt in 1 2 3 4 5 6; do
    alive=$(ctl state 2>/dev/null | jq -r 'if (.player // null) != null and (.player.death_time == null) and (.player.health // 0) > 0 then "alive" else "dead" end')
    echo "player recovery attempt $attempt: $alive $(ctl state 2>/dev/null | jq -c '.player | {death_time, health, pos: .block_pos}') "
    [ "$alive" = alive ] && break
    ctl respawn >/dev/null 2>&1 || true
    ctl wait 20 >/dev/null
    ctl command "execute in minecraft:overworld run tp @s 0.5 100.0 0.5" >/dev/null
    ctl wait 40 >/dev/null
done

if [ "$EXPECT_MOD" = 0 ]; then
    setblock_end "0 100 0 createdeco:iron_support[facing=north]"
    ctl wait 10 >/dev/null
    got_block=$(block_at 0 100 0)
    echo "control block at 0,100,0: '$got_block'"
    case "$got_block" in
        createdeco:*) fail "control game unexpectedly knows createdeco ids" ;;
    esac
    echo "PASS (control): createdeco ids unknown on the unmodded game"
    exit 0
fi

# Unknown-id refusal inside the modded game.
setblock_end "0 100 5 createdeco:nope[facing=north]"
ctl wait 5 >/dev/null
got_block=$(block_at 0 100 5)
echo "unknown-id block at 0,100,5: '$got_block'"
case "$got_block" in
    createdeco:nope*) fail "unknown id createdeco:nope was accepted" ;;
esac

echo "== stonecutter: every carried red-brick variant cut from minecraft:bricks =="
SELFTEST=$SELFTEST python3 "$PORT/tools/stonecut_check.py" "$SOCK" "$CTL" 6 100 3 \
    || fail "stonecutter leg failed (see FAIL lines above)"

echo "== furnace + blast furnace: bricks cook into cracked_red_bricks =="
python3 "$PORT/tools/furnace_check.py" "$SOCK" "$CTL" 13 100 -3 \
    || fail "furnace leg failed (see FAIL lines above)"

echo "== place cracked_red_bricks and read back its exact id =="
ctl command "clear @s" >/dev/null
ctl give createdeco:cracked_red_bricks 1 >/dev/null || fail "cannot give cracked_red_bricks"
ctl wait 3 >/dev/null
setblock_end "12 100 0 minecraft:air"
ctl wait 3 >/dev/null
ctl command "execute in minecraft:overworld run tp @s 12.5 100.0 2.5" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl place 12 100 0 --item "createdeco:cracked_red_bricks" 2>&1) || true
echo "place createdeco:cracked_red_bricks at 12,100,0: $reply"
ctl wait 5 >/dev/null
st=$(block_at 12 100 0)
echo "readback createdeco:cracked_red_bricks at 12,100,0: $st"
[ "$st" = "createdeco:cracked_red_bricks" ] || fail "placed cracked_red_bricks read back '$st'"

echo "== craft both supports at a crafting table (tools/craft_check.py) =="
SELFTEST=$SELFTEST python3 "$PORT/tools/craft_check.py" "$SOCK" "$CTL" 3 100 3 \
    || fail "craft leg failed (see FAIL lines above)"

echo "== place each crafted support and read back its exact state =="
ctl command "clear @s" >/dev/null
ctl give createdeco:iron_support 1 >/dev/null || fail "cannot give iron_support"
ctl give createdeco:copper_support 1 >/dev/null || fail "cannot give copper_support"
ctl wait 5 >/dev/null
echo "inventory: $(ctl inventory | jq -c '.counts')"

for spec in "iron_support 0" "copper_support 2"; do
    set -- $spec
    id=$1; x=$2
    setblock_end "$x 100 0 minecraft:air"
    ctl wait 3 >/dev/null
    ctl command "execute in minecraft:overworld run tp @s $((x)).5 100.0 2.5" >/dev/null
    ctl wait 5 >/dev/null
    reply=$(ctl place "$x" 100 0 --item "createdeco:$id" 2>&1) || true
    echo "place reply: $reply"
    case "$reply" in
        *'"ok":true'*|*"holds createdeco:$id"*) : ;;
        *) fail "cannot place createdeco:$id" ;;
    esac
    echo "place createdeco:$id at $x,100,0: $reply"
    ctl wait 5 >/dev/null
    st=$(state_at "$x" 100 0)
    echo "readback createdeco:$id at $x,100,0: $st"
    case "$st" in
        "createdeco:$id[facing="*) echo "OK placed $id: $st" ;;
        *) fail "placed createdeco:$id read back '$st', expected createdeco:$id[facing=...]" ;;
    esac
done

echo "== loot: survival-break the placed iron support =="
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl wait 5 >/dev/null
ctl command "execute in minecraft:overworld run tp @s 0.5 101.0 1.5 0 45" >/dev/null
ctl wait 5 >/dev/null
for attempt in 1 2 3; do
    reply=$(ctl break 0 100 0 2>&1) || true
    echo "break attempt $attempt: $reply"
    ctl wait 10 >/dev/null
    [ "$(block_at 0 100 0)" != "createdeco:iron_support" ] && break
    ctl command "execute in minecraft:overworld run tp @s 0.5 101.0 1.5 0 45" >/dev/null
    ctl wait 5 >/dev/null
done
echo "block at 0,100,0 after breaks: $(block_at 0 100 0)"
inv=$(ctl inventory | jq -r '.counts["createdeco:iron_support"] // 0')
for attempt in 1 2 3; do
    [ "$inv" = "1" ] && break
    pos=$(echo "$reply" | jq -r '.on_ground[0].pos // empty | @csv' 2>/dev/null)
    echo "  iron_support not picked up yet (inv=$inv, on_ground=$pos); walking onto it (attempt $attempt)"
    if [ -n "$pos" ]; then
        px=$(echo "$pos" | cut -d, -f1); py=$(echo "$pos" | cut -d, -f2); pz=$(echo "$pos" | cut -d, -f3)
        ctl command "execute in minecraft:overworld run tp @s $px $py $pz" >/dev/null
    else
        ctl command "execute in minecraft:overworld run tp @s 0.5 100.0 0.5" >/dev/null
    fi
    ctl wait 20 >/dev/null
    inv=$(ctl inventory | jq -r '.counts["createdeco:iron_support"] // 0')
done
echo "iron_support items after survival break: $inv"
[ "$inv" = "1" ] || fail "expected exactly 1 iron_support from its loot table, inventory has $inv"
ctl command "gamemode creative" >/dev/null 2>&1 || true

echo "== hulls: place, read back every facing, survival-break for exactly 1 =="
ctl command "gamemode creative" >/dev/null 2>&1 || true
ctl command "clear @s" >/dev/null
x=0
for metal in iron copper; do
    setblock_end "$x 100 4 minecraft:air"
    ctl wait 3 >/dev/null
    ctl give "createdeco:${metal}_hull" 1 >/dev/null || fail "cannot give createdeco:${metal}_hull"
    ctl wait 3 >/dev/null
    ctl command "execute in minecraft:overworld run tp @s $((x)).5 100.0 6.5" >/dev/null
    ctl wait 5 >/dev/null
    reply=$(ctl place "$x" 100 4 --item "createdeco:${metal}_hull" 2>&1) || true
    echo "place createdeco:${metal}_hull at $x,100,4: $reply"
    ctl wait 5 >/dev/null
    st=$(state_at "$x" 100 4)
    echo "readback createdeco:${metal}_hull at $x,100,4: $st"
    case "$st" in
        "createdeco:${metal}_hull[facing="*) echo "OK placed $metal hull: $st" ;;
        *) fail "placed createdeco:${metal}_hull read back '$st', expected createdeco:${metal}_hull[facing=...]" ;;
    esac
    x=$((x + 1))
done

echo "== hulls: the template expresses the jar's six facing variants =="
for metal in iron copper; do
    for facing in down up north south east west; do
        setblock_end "4 100 4 createdeco:${metal}_hull[facing=$facing]"
        ctl wait 3 >/dev/null
        st=$(state_at 4 100 4)
        case "$st" in
            "createdeco:${metal}_hull["*"facing=$facing"*"]") echo "OK $metal facing=$facing: $st" ;;
            *) fail "createdeco:${metal}_hull[facing=$facing] read back '$st'" ;;
        esac
    done
done
# The facing loop leaves a hull at 4,100,4 - the cell the shapes loop teleports
# the player into (x=4 -> 4.5,100,4.5). Clear it so the next leg starts from air.
setblock_end "4 100 4 minecraft:air"
ctl wait 3 >/dev/null

echo "== screenshot: hull row (same run, offscreen) =="
ctl command "execute in minecraft:overworld run tp @s 0.5 101.0 6.5 180 30" >/dev/null
ctl wait 10 >/dev/null
ctl screenshot "$SHOT_DIR/hulls.png" >/dev/null 2>&1 || echo "screenshot command failed (parsed states above remain primary)"
if [ -f "$SHOT_DIR/hulls.png" ]; then
    sha256sum "$SHOT_DIR/hulls.png"
    echo "SHOT:$SHOT_DIR/hulls.png"
fi

echo "== loot: survival-break each placed hull =="
ctl command "clear @s" >/dev/null
ctl give minecraft:iron_pickaxe 1 >/dev/null
ctl wait 5 >/dev/null
ctl select minecraft:iron_pickaxe >/dev/null || fail "cannot select the iron pickaxe"
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl wait 5 >/dev/null
x=0
for metal in iron copper; do
    ctl command "execute in minecraft:overworld run tp @s $((x)).5 101.0 5.5 0 45" >/dev/null
    ctl wait 5 >/dev/null
    for attempt in 1 2 3; do
        reply=$(ctl break "$x" 100 4 2>&1) || true
        echo "break ${metal}_hull attempt $attempt: $reply"
        ctl wait 10 >/dev/null
        [ "$(block_at "$x" 100 4)" != "createdeco:${metal}_hull" ] && break
        ctl command "execute in minecraft:overworld run tp @s $((x)).5 101.0 5.5 0 45" >/dev/null
        ctl wait 5 >/dev/null
    done
    inv=$(ctl inventory | jq -r --arg id "createdeco:${metal}_hull" '.counts[$id] // 0')
    for attempt in 1 2 3; do
        [ "$inv" = "1" ] && break
        pos=$(echo "$reply" | jq -r '.on_ground[0].pos // empty | @csv' 2>/dev/null)
        echo "  ${metal}_hull not picked up yet (inv=$inv, on_ground=$pos); walking onto it (attempt $attempt)"
        if [ -n "$pos" ]; then
            px=$(echo "$pos" | cut -d, -f1); py=$(echo "$pos" | cut -d, -f2); pz=$(echo "$pos" | cut -d, -f3)
            ctl command "execute in minecraft:overworld run tp @s $px $py $pz" >/dev/null
        else
            ctl command "execute in minecraft:overworld run tp @s $((x)).5 100.0 4.5" >/dev/null
        fi
        ctl wait 20 >/dev/null
        inv=$(ctl inventory | jq -r --arg id "createdeco:${metal}_hull" '.counts[$id] // 0')
    done
    echo "${metal}_hull items after survival break: $inv"
    [ "$inv" = "1" ] || fail "expected exactly 1 ${metal}_hull from its loot table, inventory has $inv"
    x=$((x + 1))
done
ctl command "gamemode creative" >/dev/null 2>&1 || true

echo "== place each red-brick variant and read back its exact id =="
ctl command "clear @s" >/dev/null
BRICK_IDS="corner_red_bricks long_red_bricks short_red_bricks tiled_red_bricks"
for id in $BRICK_IDS; do
    ctl give "createdeco:$id" 1 >/dev/null || fail "cannot give createdeco:$id"
done
ctl wait 5 >/dev/null
x=8
for id in $BRICK_IDS; do
    setblock_end "$x 100 0 minecraft:air"
    ctl wait 3 >/dev/null
    ctl command "execute in minecraft:overworld run tp @s $((x)).5 100.0 2.5" >/dev/null
    ctl wait 5 >/dev/null
    reply=$(ctl place "$x" 100 0 --item "createdeco:$id" 2>&1) || true
    echo "place createdeco:$id at $x,100,0: $reply"
    ctl wait 5 >/dev/null
    st=$(block_at "$x" 100 0)
    echo "readback createdeco:$id at $x,100,0: $st"
    [ "$st" = "createdeco:$id" ] || fail "placed createdeco:$id read back '$st'"
    x=$((x + 1))
done

echo "== screenshot: red-brick row (same run, offscreen) =="
ctl command "execute in minecraft:overworld run tp @s 9.5 102.0 4.5 0 30" >/dev/null
ctl wait 10 >/dev/null
ctl screenshot "$SHOT_DIR/bricks.png" >/dev/null 2>&1 || echo "screenshot command failed (parsed states above remain primary)"
if [ -f "$SHOT_DIR/bricks.png" ]; then
    sha256sum "$SHOT_DIR/bricks.png"
    echo "SHOT:$SHOT_DIR/bricks.png"
fi

echo "== loot: survival-break each placed red-brick variant =="
ctl command "clear @s" >/dev/null
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl wait 5 >/dev/null
ctl give minecraft:iron_pickaxe 1 >/dev/null
ctl wait 5 >/dev/null
ctl select minecraft:iron_pickaxe >/dev/null || fail "cannot select the iron pickaxe"
held=$(ctl inventory | jq -r '.held.item // empty')
echo "held before the brick loot leg: $held"
[ "$held" = minecraft:iron_pickaxe ] || fail "iron pickaxe not held (held=$held) - a tool-gated block drops nothing"
x=8
for id in $BRICK_IDS; do
    ctl command "execute in minecraft:overworld run tp @s $((x)).5 101.0 1.5 0 45" >/dev/null
    ctl wait 5 >/dev/null
    for attempt in 1 2 3; do
        reply=$(ctl break "$x" 100 0 2>&1) || true
        echo "break $id attempt $attempt: $reply"
        ctl wait 10 >/dev/null
        [ "$(block_at "$x" 100 0)" != "createdeco:$id" ] && break
        ctl command "execute in minecraft:overworld run tp @s $((x)).5 101.0 1.5 0 45" >/dev/null
        ctl wait 5 >/dev/null
    done
    echo "block at $x,100,0 after breaks: $(block_at "$x" 100 0)"
    inv=$(ctl inventory | jq -r --arg id "createdeco:$id" '.counts[$id] // 0')
    for attempt in 1 2 3; do
        [ "$inv" = "1" ] && break
        # The drop can land offset from the player and stay on the ground:
        # stand on the reported item position and let the pickup happen.
        pos=$(echo "$reply" | jq -r '.on_ground[0].pos // empty | @csv' 2>/dev/null)
        echo "  $id not picked up yet (inv=$inv, on_ground=$pos); walking onto it (attempt $attempt)"
        if [ -n "$pos" ]; then
            px=$(echo "$pos" | cut -d, -f1); py=$(echo "$pos" | cut -d, -f2); pz=$(echo "$pos" | cut -d, -f3)
            ctl command "execute in minecraft:overworld run tp @s $px $py $pz" >/dev/null
        else
            ctl command "execute in minecraft:overworld run tp @s $((x)).5 100.0 0.5" >/dev/null
        fi
        ctl wait 20 >/dev/null
        inv=$(ctl inventory | jq -r --arg id "createdeco:$id" '.counts[$id] // 0')
    done
    echo "$id items after survival break: $inv"
    [ "$inv" = "1" ] || fail "expected exactly 1 $id from its loot table, inventory has $inv"
    x=$((x + 1))
done

echo "== loot: survival-break the placed cracked_red_bricks =="
ctl command "execute in minecraft:overworld run tp @s 12.5 101.0 1.5 0 45" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl break 12 100 0 2>&1) || true
echo "break cracked_red_bricks: $reply"
ctl wait 10 >/dev/null
inv=$(ctl inventory | jq -r '.counts["createdeco:cracked_red_bricks"] // 0')
for attempt in 1 2 3; do
    [ "$inv" = "1" ] && break
    pos=$(echo "$reply" | jq -r '.on_ground[0].pos // empty | @csv' 2>/dev/null)
    echo "  cracked_red_bricks not picked up yet (inv=$inv, on_ground=$pos); walking onto it (attempt $attempt)"
    if [ -n "$pos" ]; then
        px=$(echo "$pos" | cut -d, -f1); py=$(echo "$pos" | cut -d, -f2); pz=$(echo "$pos" | cut -d, -f3)
        ctl command "execute in minecraft:overworld run tp @s $px $py $pz" >/dev/null
    else
        ctl command "execute in minecraft:overworld run tp @s 12.5 100.0 0.5" >/dev/null
    fi
    ctl wait 20 >/dev/null
    inv=$(ctl inventory | jq -r '.counts["createdeco:cracked_red_bricks"] // 0')
done
echo "cracked_red_bricks items after survival break: $inv"
[ "$inv" = "1" ] || fail "expected exactly 1 cracked_red_bricks from its loot table, inventory has $inv"
ctl command "gamemode creative" >/dev/null 2>&1 || true

echo "== derived shapes: place each, read back the exact state =="
ctl command "gamemode creative" >/dev/null 2>&1 || true
ctl command "clear @s" >/dev/null
SHAPE_SPECS="corner_red_brick_slab:type=bottom corner_red_brick_stairs:half=bottom corner_red_brick_wall:up=true long_red_brick_slab:type=bottom long_red_brick_stairs:half=bottom long_red_brick_wall:up=true short_red_brick_slab:type=bottom short_red_brick_stairs:half=bottom short_red_brick_wall:up=true tiled_red_brick_slab:type=bottom tiled_red_brick_stairs:half=bottom tiled_red_brick_wall:up=true cracked_red_brick_slab:type=bottom cracked_red_brick_stairs:half=bottom cracked_red_brick_wall:up=true mossy_red_brick_slab:type=bottom mossy_red_brick_stairs:half=bottom mossy_red_brick_wall:up=true"
x=0
for spec in $SHAPE_SPECS; do
    id=${spec%%:*}; propval=${spec#*:}; prop=${propval%%=*}; val=${propval#*=}
    placed=0
    # The place step can miss transiently (a give that has not landed yet, or
    # an entity in the cell): retry the exact same placement, never a weaker
    # assertion. One item at a time: `place --item` searches the hotbar only,
    # and the hotbar fills after nine gives.
    for attempt in 1 2 3; do
        setblock_end "$x 100 3 minecraft:air"
        ctl wait 3 >/dev/null
        ctl command "execute in minecraft:overworld run tp @s $((x)).5 100.0 4.5" >/dev/null
        ctl command "clear @s" >/dev/null
        ctl give "createdeco:$id" 1 >/dev/null || fail "cannot give createdeco:$id"
        ctl wait 5 >/dev/null
        reply=$(ctl place "$x" 100 3 --item "createdeco:$id" 2>&1) || true
        echo "place createdeco:$id at $x,100,3 (attempt $attempt): $reply"
        ctl wait 5 >/dev/null
        st=$(state_at "$x" 100 3)
        echo "readback createdeco:$id at $x,100,3: $st"
        case "$st" in
            "createdeco:$id["*) placed=1; break ;;
        esac
    done
    [ "$placed" = 1 ] || fail "placed createdeco:$id read back '$st'"
    case "$st" in
        *"$prop=$val"*) echo "OK placed $id: $st" ;;
        *) fail "placed createdeco:$id read back '$st', expected $prop=$val" ;;
    esac
    case "$st" in
        *waterlogged=true*) fail "placed createdeco:$id is waterlogged in dry air: $st" ;;
    esac
    x=$((x + 1))
done

echo "== screenshot: derived-shape row (same run, offscreen) =="
ctl command "execute in minecraft:overworld run tp @s 7.5 106.0 13.5 180 40" >/dev/null
ctl wait 10 >/dev/null
ctl screenshot "$SHOT_DIR/shapes.png" >/dev/null 2>&1 || echo "screenshot command failed (parsed states above remain primary)"
if [ -f "$SHOT_DIR/shapes.png" ]; then
    sha256sum "$SHOT_DIR/shapes.png"
    echo "SHOT:$SHOT_DIR/shapes.png"
fi

echo "== loot: survival-break each placed shape =="
ctl command "kill @e[type=minecraft:item]" >/dev/null 2>&1 || true
ctl command "clear @s" >/dev/null
ctl give minecraft:iron_pickaxe 1 >/dev/null
ctl wait 5 >/dev/null
ctl select minecraft:iron_pickaxe >/dev/null || fail "cannot select the iron pickaxe"
# The screenshot vantage is off the stone floor (it must look at the row from
# the front): come back over the floor BEFORE switching out of creative, or
# the player falls into the void while the next ctl calls run. Ten seconds off
# the floor is a long fall; slow falling keeps the creative -> survival switch
# damage-free (falling is never asserted in this leg) instead of racing the
# accumulated fall distance (run 50965043684 died here).
ctl command "execute in minecraft:overworld run tp @s 0.5 100.0 4.5 0 45" >/dev/null
ctl wait 10 >/dev/null
ctl command "effect give @s minecraft:slow_falling 20 0 true" >/dev/null
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl wait 5 >/dev/null
alive=$(ctl state 2>/dev/null | jq -r 'if (.player // null) != null and (.player.death_time == null) and (.player.health // 0) > 0 then "alive" else "dead" end')
[ "$alive" = alive ] || fail "the player died at the shapes survival switch: $(ctl state 2>/dev/null | jq -c '.player | {death_time, health}')"
x=0
for spec in $SHAPE_SPECS; do
    id=${spec%%:*}
    ctl command "execute in minecraft:overworld run tp @s $((x)).5 101.0 4.5 0 45" >/dev/null
    ctl wait 5 >/dev/null
    reply=$(ctl break "$x" 100 3 2>&1) || true
    echo "break $id: $reply"
    ctl wait 10 >/dev/null
    inv=$(ctl inventory | jq -r --arg id "createdeco:$id" '.counts[$id] // 0')
    for attempt in 1 2 3; do
        [ "$inv" = "1" ] && break
        pos=$(echo "$reply" | jq -r '.on_ground[0].pos // empty | @csv' 2>/dev/null)
        echo "  $id not picked up yet (inv=$inv, on_ground=$pos); walking onto it (attempt $attempt)"
        if [ -n "$pos" ]; then
            px=$(echo "$pos" | cut -d, -f1); py=$(echo "$pos" | cut -d, -f2); pz=$(echo "$pos" | cut -d, -f3)
            ctl command "execute in minecraft:overworld run tp @s $px $py $pz" >/dev/null
        else
            ctl command "execute in minecraft:overworld run tp @s $((x)).5 100.0 3.5" >/dev/null
        fi
        ctl wait 20 >/dev/null
        inv=$(ctl inventory | jq -r --arg id "createdeco:$id" '.counts[$id] // 0')
    done
    echo "$id items after survival break: $inv"
    [ "$inv" = "1" ] || fail "expected exactly 1 $id from its loot table, inventory has $inv"
    x=$((x + 1))
done

echo "== double slab: type=double loots two =="
ctl command "gamemode creative" >/dev/null 2>&1 || true
ctl command "clear @s" >/dev/null
setblock_end "16 100 3 createdeco:corner_red_brick_slab[type=double]"
ctl wait 5 >/dev/null
st=$(state_at 16 100 3)
echo "readback double slab at 16,100,3: $st"
case "$st" in
    *"type=double"*) ;;
    *) fail "double slab read back '$st'" ;;
esac
ctl give minecraft:iron_pickaxe 1 >/dev/null
ctl wait 5 >/dev/null
ctl select minecraft:iron_pickaxe >/dev/null || fail "cannot select the iron pickaxe"
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl command "execute in minecraft:overworld run tp @s 16.5 101.0 4.5 0 45" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl break 16 100 3 2>&1) || true
echo "break double slab: $reply"
ctl wait 10 >/dev/null
inv=$(ctl inventory | jq -r '.counts["createdeco:corner_red_brick_slab"] // 0')
for attempt in 1 2 3; do
    [ "$inv" = "2" ] && break
    pos=$(echo "$reply" | jq -r '.on_ground[0].pos // empty | @csv' 2>/dev/null)
    echo "  double slab not picked up yet (inv=$inv, on_ground=$pos); walking onto it (attempt $attempt)"
    if [ -n "$pos" ]; then
        px=$(echo "$pos" | cut -d, -f1); py=$(echo "$pos" | cut -d, -f2); pz=$(echo "$pos" | cut -d, -f3)
        ctl command "execute in minecraft:overworld run tp @s $px $py $pz" >/dev/null
    fi
    ctl wait 20 >/dev/null
    inv=$(ctl inventory | jq -r '.counts["createdeco:corner_red_brick_slab"] // 0')
done
echo "corner_red_brick_slab items after double-slab break: $inv"
[ "$inv" = "2" ] || fail "expected exactly 2 corner_red_brick_slab from the double slab loot, inventory has $inv"
ctl command "gamemode creative" >/dev/null 2>&1 || true

echo "== locked copper door: place, read halves, loot only from the lower half =="
ctl command "gamemode creative" >/dev/null 2>&1 || true
for x in 18 19; do
    setblock_end "$x 100 0 minecraft:air"
    setblock_end "$x 101 0 minecraft:air"
done
ctl command "clear @s" >/dev/null
ctl give createdeco:locked_copper_door 1 >/dev/null || fail "cannot give locked_copper_door"
ctl wait 5 >/dev/null
ctl command "execute in minecraft:overworld run tp @s 17.5 100.0 2.5" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl place 18 100 0 --item "createdeco:locked_copper_door" 2>&1) || true
echo "place locked_copper_door at 18,100,0: $reply"
ctl wait 5 >/dev/null
lower=$(state_at 18 100 0)
upper=$(state_at 18 101 0)
echo "readback lower 18,100,0: $lower"
echo "readback upper 18,101,0: $upper"
case "$lower" in *"half=lower"*) ;; *) fail "placed door lower half read back '$lower'" ;; esac
case "$upper" in *"half=upper"*) ;; *) fail "placed door upper half read back '$upper'" ;; esac
# Creative placement does not consume the hotbar stack: clear it so the loot
# count below is exactly what the break drops.
ctl command "clear @s" >/dev/null
ctl give minecraft:iron_axe 1 >/dev/null
ctl wait 3 >/dev/null
ctl select minecraft:iron_axe >/dev/null || fail "cannot select the iron axe"
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl wait 5 >/dev/null
ctl command "execute in minecraft:overworld run tp @s 18.5 100.0 1.5 0 45" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl break 18 100 0 2>&1) || true
echo "break lower half: $reply"
ctl wait 10 >/dev/null
inv=$(ctl inventory | jq -r '.counts["createdeco:locked_copper_door"] // 0')
for attempt in 1 2 3; do
    [ "$inv" = "1" ] && break
    pos=$(echo "$reply" | jq -r '.on_ground[0].pos // empty | @csv' 2>/dev/null)
    echo "  locked_copper_door not picked up yet (inv=$inv, on_ground=$pos); walking onto it (attempt $attempt)"
    if [ -n "$pos" ]; then
        px=$(echo "$pos" | cut -d, -f1); py=$(echo "$pos" | cut -d, -f2); pz=$(echo "$pos" | cut -d, -f3)
        ctl command "execute in minecraft:overworld run tp @s $px $py $pz" >/dev/null
    fi
    ctl wait 20 >/dev/null
    inv=$(ctl inventory | jq -r '.counts["createdeco:locked_copper_door"] // 0')
done
echo "locked_copper_door items after lower-half break: $inv"
[ "$inv" = "1" ] || fail "expected exactly 1 locked_copper_door from the lower-half loot, inventory has $inv"
drops=$(echo "$reply" | jq -r '.drops["createdeco:locked_copper_door"] // 0')
echo "lower-half break drops: $drops"
[ "$drops" = "1" ] || fail "the lower-half break dropped $drops doors, expected exactly 1"
[ "$(block_at 18 101 0)" = "minecraft:air" ] || fail "the upper half survived the lower-half break: $(block_at 18 101 0)"

# Second door: breaking the UPPER half must drop nothing.
ctl command "gamemode creative" >/dev/null 2>&1 || true
ctl command "clear @s" >/dev/null
ctl give createdeco:locked_copper_door 1 >/dev/null || fail "cannot give locked_copper_door"
ctl wait 5 >/dev/null
ctl command "execute in minecraft:overworld run tp @s 18.5 100.0 2.5" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl place 19 100 0 --item "createdeco:locked_copper_door" 2>&1) || true
echo "place locked_copper_door at 19,100,0: $reply"
ctl wait 5 >/dev/null
lower=$(state_at 19 100 0)
upper=$(state_at 19 101 0)
echo "readback lower 19,100,0: $lower"
echo "readback upper 19,101,0: $upper"
case "$lower" in *"half=lower"*) ;; *) fail "second door lower half read back '$lower'" ;; esac
# Same creative-placement clear: the upper half must drop nothing.
ctl command "clear @s" >/dev/null
ctl give minecraft:iron_axe 1 >/dev/null
ctl wait 3 >/dev/null
ctl select minecraft:iron_axe >/dev/null || fail "cannot select the iron axe"
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl wait 5 >/dev/null
ctl command "execute in minecraft:overworld run tp @s 19.5 101.0 1.5 0 45" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl break 19 101 0 2>&1) || true
echo "break upper half: $reply"
ctl wait 10 >/dev/null
inv=$(ctl inventory | jq -r '.counts["createdeco:locked_copper_door"] // 0')
ground=$(echo "$reply" | jq -r '[.on_ground[]? | select(.item=="createdeco:locked_copper_door") | .count] | add // 0')
drops=$(echo "$reply" | jq -r '.drops["createdeco:locked_copper_door"] // 0')
echo "upper-half break: drops=$drops inventory=$inv on_ground=$ground"
# One door total, never two: the broken upper half drops nothing itself; the
# lower half pops off with its own single drop (its loot table matches
# half=lower). The condition is what keeps this from being a double drop.
[ "$drops" = "1" ] || fail "the upper-half break dropped $drops doors, expected exactly 1 (no double drop)"
[ "$((inv + ground))" = "1" ] || fail "after the upper-half break $((inv + ground)) doors exist (inventory $inv + ground $ground), expected exactly 1"
[ "$(block_at 19 100 0)" = "minecraft:air" ] || fail "the lower half survived the upper-half break: $(block_at 19 100 0)"

echo "== vanilla differential: the same upper-half break on minecraft:copper_door =="
setblock_end "20 100 0 minecraft:air"
setblock_end "20 101 0 minecraft:air"
ctl command "clear @s" >/dev/null
ctl give minecraft:copper_door 1 >/dev/null || fail "cannot give minecraft:copper_door"
ctl wait 5 >/dev/null
ctl command "gamemode creative" >/dev/null 2>&1 || true
ctl command "execute in minecraft:overworld run tp @s 19.5 100.0 2.5" >/dev/null
ctl wait 5 >/dev/null
reply=$(ctl place 20 100 0 --item "minecraft:copper_door" 2>&1) || true
echo "place minecraft:copper_door at 20,100,0: $reply"
ctl wait 5 >/dev/null
vl=$(state_at 20 100 0)
vu=$(state_at 20 101 0)
echo "readback vanilla lower 20,100,0: $vl"
echo "readback vanilla upper 20,101,0: $vu"
case "$vl" in *"half=lower"*) ;; *) fail "vanilla door lower half read back '$vl'" ;; esac
ctl command "clear @s" >/dev/null
ctl give minecraft:iron_axe 1 >/dev/null
ctl wait 3 >/dev/null
ctl select minecraft:iron_axe >/dev/null || fail "cannot select the iron axe"
ctl command "gamemode survival" >/dev/null 2>&1 || true
ctl wait 5 >/dev/null
ctl command "execute in minecraft:overworld run tp @s 20.5 101.0 1.5 0 45" >/dev/null
ctl wait 5 >/dev/null
vreply=$(ctl break 20 101 0 2>&1) || true
echo "vanilla copper door upper-half break: $vreply"
ctl wait 10 >/dev/null
vdrops=$(echo "$vreply" | jq -r '.drops["minecraft:copper_door"] // 0')
echo "vanilla copper door upper-half break drops: $vdrops (ours: $drops)"
[ "$vdrops" = "$drops" ] || fail "vanilla copper door dropped $vdrops from its upper half, ours dropped $drops"
ctl command "gamemode creative" >/dev/null 2>&1 || true

echo "== coins: layered coinstack placement and loot (tools/coin_check.py) =="
python3 "$PORT/tools/coin_check.py" "$SOCK" "$CTL" 6 100 -3 "$SHOT_DIR" \
    || fail "coin leg failed (see FAIL lines above)"

echo "== windows: craft through the port's c: tags, place, silk-touch loot (tools/window_check.py) =="
python3 "$PORT/tools/window_check.py" "$SOCK" "$CTL" 3 100 3 "$SHOT_DIR" \
    || fail "window leg failed (see FAIL lines above)"

echo "== leftovers: place/read back/loot each carried metal-leftover block (tools/leftover_check.py) =="
python3 "$PORT/tools/leftover_check.py" "$SOCK" "$CTL" -10 100 5 "$SHOT_DIR" \
    || fail "leftover leg failed (see FAIL lines above)"

echo "== screenshot (same run, offscreen) =="
ctl command "execute in minecraft:overworld run tp @s 1.5 102.0 4.5" >/dev/null
ctl wait 10 >/dev/null
ctl screenshot "$SHOT_DIR/supports.png" >/dev/null 2>&1 || echo "screenshot command failed (parsed states above remain primary)"
if [ -f "$SHOT_DIR/supports.png" ]; then
    sha256sum "$SHOT_DIR/supports.png"
    echo "SHOT:$SHOT_DIR/supports.png"
fi

echo "PASS: createdeco red-brick shapes stonecut/placed/looted exact, base variants cut/placed/looted exact, supports crafted exact, placed with facing state, loot drops 1, locked copper door placed and looted from its lower half only, coinstacks placed and looted 4/32 coins by layer, metal leftovers placed/read back/looted exact, hulls placed/read back for all six facings/looted exactly 1"
exit 0
