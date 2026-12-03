#!/bin/sh
# Run the Dabao badge's bench check with nobody at the buttons: forget the stored circle,
# run a three-card ceremony with the laptop as the other two cards, keep the circle, restart
# the board, and check the same six words come back from the chip's memory.
#
#   scripts/dabao-bench.sh [--flash]
#
# The board must be running a bench build of crates/dabao (./flash.sh there), on USB.
# --flash builds and flashes it first. See crates/dabao/README.md.
set -eu
cd "$(dirname "$0")/.."
export CAHOOTS_SERIAL_PACE="${CAHOOTS_SERIAL_PACE:-256:60}"
STATE="${TMPDIR:-/tmp}/cahoots-dabao-bench"
LOG="$STATE/bench.log"
NAME="bench$(date +%H%M%S)"
PILE=""

say() { echo "dabao bench: $*"; }
fail() { say "FAILED: $*"; exit 1; }
port() { ls /dev/cu.usbmodem*3 2>/dev/null | head -1; }
wait_port() {
    i=0
    while [ $i -lt 30 ]; do
        P="$(port)"; [ -n "$P" ] && return 0
        sleep 1; i=$((i+1))
    done
    fail "no badge on USB (is the board in its bootloader? run crates/dabao/flash.sh)"
}
# Follow the badge's log for up to $2 seconds, until a line matches $1.
watch() {
    : > "$STATE/watch.log"
    "$HOST" logs --serial "$P" --label board > "$STATE/watch.log" 2>&1 &
    W=$!
    i=0; found=1
    while [ $i -lt "$2" ]; do
        if grep -q "$1" "$STATE/watch.log"; then found=0; break; fi
        sleep 1; i=$((i+1))
    done
    kill $W 2>/dev/null; wait $W 2>/dev/null || true
    cat "$STATE/watch.log" >> "$LOG"
    return $found
}
trap '[ -n "$PILE" ] && kill $PILE 2>/dev/null' EXIT

rm -rf "$STATE"; mkdir -p "$STATE"
[ "${1:-}" = "--flash" ] && crates/dabao/flash.sh
cargo build -q -p cahoots-host
HOST=target/debug/cahoots-host

wait_port
say "forgetting the stored circle on $P"
printf 'cahoots-dabao:wipe\n' > "$P"
sleep 4
wait_port
watch "circle: none yet" 40 || fail "the board still holds a circle after the wipe, see $LOG"

say "ceremony as circle $NAME: the laptop is two cards under the badge"
START=$(date +%s)
CAHOOTS_BENCH=new-circle "$HOST" pile --cards 3 --serial "$P" --name "$NAME" --state "$STATE/pile" >> "$LOG" 2>&1 &
PILE=$!
i=0
while kill -0 $PILE 2>/dev/null; do
    i=$((i+1)); [ $i -gt 240 ] && fail "the ceremony did not end in four minutes, see $LOG"
    sleep 1
done
wait $PILE || fail "the ceremony did not complete, see $LOG"
PILE=""
WORDS="$(sed -n 's/^card0 .* words //p' "$LOG" | tail -1)"
[ -n "$WORDS" ] || fail "the laptop's cards printed no words, see $LOG"
say "the laptop's cards finished in $(( $(date +%s) - START )) s: $WORDS"

# The laptop's cards are done before the badge asks to keep the circle.
if ! grep -q "^\[board\] words: $WORDS" "$LOG"; then
    watch "words: $WORDS" 60 || fail "the badge did not show the same words, see $LOG"
fi
say "the badge shows the same words"
"$HOST" chip press both --serial "$P" --until "screen: badge" >> "$LOG" 2>&1 || fail "the badge did not keep the circle, see $LOG"
say "kept"

say "restarting the board"
printf 'cahoots-dabao:bootloader\n' > "$P"
i=0; while [ ! -d /Volumes/BAOCHIP ] && [ $i -lt 20 ]; do sleep 1; i=$((i+1)); done
[ -d /Volumes/BAOCHIP ] || fail "the board did not reach its bootloader"
sleep 2
diskutil unmount /Volumes/BAOCHIP >/dev/null 2>&1 || { sleep 2; diskutil unmount force /Volumes/BAOCHIP >/dev/null; }
printf 'boot\r' > "$(ls /dev/cu.usbmodem*1 | head -1)"
sleep 3
wait_port
watch "words from the record: $WORDS" 60 || fail "the circle did not come back after a restart, see $LOG"
say "ok: circle $NAME is in the chip, words $WORDS"
