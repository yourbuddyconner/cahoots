#!/bin/sh
# One-time setup for building the Dabao firmware: the pinned Rust, the Xous standard
# library for it, and the tool that packs an app as a UF2. Safe to run again.
set -eu
cd "$(dirname "$0")"
RUST="$(sed -n 's/^channel = "\(.*\)"/\1/p' rust-toolchain.toml)"
XOUS=riscv32imac-unknown-xous-elf

# riscv32imac-unknown-none-elf is what the Xous loader and kernel build for.
rustup toolchain install "$RUST" --profile minimal -t riscv32imac-unknown-none-elf

# Xous is a tier 3 target, so rustup has no standard library for it. Baochip publishes one
# per Rust version; it unpacks into the toolchain it was built for and no other.
SYSROOT="$(rustc "+$RUST" --print sysroot)"
if [ "$(cat "$SYSROOT/lib/rustlib/$XOUS/RUST_VERSION" 2>/dev/null || true)" = "$RUST" ]; then
    echo "Xous standard library for Rust $RUST: already installed"
else
    TMP="$(mktemp -d)"
    trap 'rm -rf "$TMP"' EXIT
    URL="https://github.com/betrusted-io/rust/releases/download/$RUST.1/riscv32imac-unknown-xous_$RUST.zip"
    echo "fetching $URL"
    curl -fsSL -o "$TMP/std.zip" "$URL"
    # The archive holds lib/rustlib/riscv32imac-unknown-xous-elf/ and nothing else.
    if unzip -Z1 "$TMP/std.zip" | grep -qv "^lib/rustlib/$XOUS/"; then
        echo "unexpected paths in the archive, not unpacking"; exit 1
    fi
    rm -rf "$SYSROOT/lib/rustlib/$XOUS"
    unzip -q "$TMP/std.zip" -d "$SYSROOT"
    echo "Xous standard library for Rust $RUST: installed"
fi

command -v xous-app-uf2 >/dev/null || cargo "+$RUST" install xous-tools
echo "ready: ./flash.sh builds and flashes"
