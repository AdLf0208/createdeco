#!/usr/bin/env bash
# In-game check for Create Deco slice 1 (the vanilla-material supports).
#
#   tools/e2e.sh             # GAME=<launcher-built game> CTL=<horizon-ctl>
#   SELFTEST=1 tools/e2e.sh  # inverts the iron-craft expectation: MUST exit 1
#                            # naming the observed slot-200 stack.
#   EXPECT_MOD=0 tools/e2e.sh  # control leg on the unmodded game: the mod's
#                            # ids must be unknown.
#
# Legs (all in the Overworld on a stone floor at y=99, player at y=100;
# the End spawn platform races the void fall on slow starts):
#   craft   — tools/craft_check.py: corner-filled grid empty, iron plus ->
#             4 createdeco:iron_support (4 iron_ingot consumed), copper plus
#             -> 4 createdeco:copper_support (4 copper_ingot consumed),
#             create_reborn:zinc_ingot refused (parent differential).
#   place   — give both supports, place each with `ctl place`, read back the
#             exact block state (`facing=...` on the dispenser template).
#   loot    — survival-break the placed iron support: exactly 1 item drops.
#
# Screenshots are taken inside this same run (--offscreen) after the parsed
# assertions pass; the caller read-opens them and records verdict + sha256,
# then deletes the PNGs (they never ship).
set -uo pipefail

SELFTEST=${SELFTEST:-0}
EXPECT_MOD=${EXPECT_MOD:-1}

PORT=/home/adlf/Desktop/all_the_mods_10_rust_rewrite/ports/createdeco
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

ctl command "execute in minecraft:overworld run fill -12 99 -6 14 99 6 minecraft:stone" >/dev/null
ctl command "gamemode creative @s" >/dev/null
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
echo "iron_support items after survival break: $inv"
[ "$inv" = "1" ] || fail "expected exactly 1 iron_support from its loot table, inventory has $inv"
ctl command "gamemode creative" >/dev/null 2>&1 || true

echo "== screenshot (same run, offscreen) =="
ctl command "execute in minecraft:overworld run tp @s 1.5 102.0 4.5" >/dev/null
ctl wait 10 >/dev/null
ctl screenshot "$SHOT_DIR/supports.png" >/dev/null 2>&1 || echo "screenshot command failed (parsed states above remain primary)"
if [ -f "$SHOT_DIR/supports.png" ]; then
    sha256sum "$SHOT_DIR/supports.png"
    echo "SHOT:$SHOT_DIR/supports.png"
fi

echo "PASS: createdeco supports crafted exact, placed with facing state, loot drops 1"
exit 0
