#!/bin/sh
# Build the Dabao firmware, pack it, and copy it onto a board that is in its bootloader.
#
#   ./flash.sh            build with the bench feature, flash, start
#   FEATURES= ./flash.sh  build the release firmware (no bench feature)
#
# The board must show a BAOCHIP drive: hold PROG and tap RESET. A board already running a
# bench build is sent there for you.
set -eu
cd "$(dirname "$0")"
FEATURES="${FEATURES-bench}"
ELF=target/riscv32imac-unknown-xous-elf/release/cahoots-dabao

cargo build --release ${FEATURES:+--features "$FEATURES"}
xous-app-uf2 --elf "$ELF" >/dev/null
echo "apps.uf2: $(wc -c < apps.uf2) bytes"

port() { ls /dev/cu.usbmodem* 2>/dev/null | head -1; }
say() { python3 -I - "$1" "$2" <<'PY'
import os, sys, termios, time
fd = os.open(sys.argv[1], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd); a[0] = 0; a[1] = 0; a[3] = 0
a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
termios.tcsetattr(fd, termios.TCSANOW, a)
os.write(fd, sys.argv[2].encode().decode('unicode_escape').encode())
time.sleep(0.5)
os.close(fd)
PY
}

if [ ! -d /Volumes/BAOCHIP ]; then
    P="$(port)"
    [ -n "$P" ] || { echo "no board on USB"; exit 1; }
    echo "asking the badge on $P for its bootloader"
    say "$P" 'cahoots-dabao:bootloader\n' || true
    for _ in $(seq 1 20); do [ -d /Volumes/BAOCHIP ] && break; sleep 1; done
fi
[ -d /Volumes/BAOCHIP ] || { echo "no BAOCHIP drive: hold PROG and tap RESET, then run this again"; exit 1; }

cp -X apps.uf2 /Volumes/BAOCHIP/
sync
sleep 2
# Spotlight sometimes holds a new drive for a moment.
diskutil unmount /Volumes/BAOCHIP >/dev/null 2>&1 || { sleep 2; diskutil unmount force /Volumes/BAOCHIP >/dev/null; }
say "$(port)" 'boot\r' 2>/dev/null || true
for _ in $(seq 1 20); do
    P="$(port)"
    case "$P" in *3) echo "badge running on $P"; exit 0 ;; esac
    sleep 1
done
echo "the board did not come back as a badge"; exit 1
