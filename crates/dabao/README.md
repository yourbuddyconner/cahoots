# Dabao badge firmware

The Cahoots badge on a Dabao: the Baochip-1x (RISC-V, 4 MiB of on-chip RRAM, a hardware random source), running as an app on the Xous operating system. It is the same `cahoots-badge` code the desktop simulator, the Nano and the Pico run. This crate is the board under it (`src/board.rs`) and the drivers: the Waveshare 1.54" V2 e-paper over SPI, two buttons, the chip's random source, the chip's own memory for the pad, and the USB port as the link to a laptop.

## Status

Run on one Dabao (serial HY6B64) on 2026-11-16, with nothing wired to it:

- It boots, passes its self-test, and joins a pile over USB.
- It completed a three-card ceremony with the laptop as the other two cards and showed the same six check words as they did.
- It kept the circle, and the circle was still there after a restart.

Not yet run on hardware: the e-paper and the buttons. Their drivers are written and build, and the badge runs without them, with the laptop pressing its buttons. Wire them as below to try them.

Not built yet:

- **A link to a second board.** The Dabao's header has one UART, and Xous uses it as its console. See [Limits](#limits).
- **NFC.** The pins are kept free. The part and the antenna are in [hardware/v2](../../hardware/v2/README.md).

## The board must be a developer board

A Baochip runs only software signed with a key it trusts. A new chip trusts Baochip's keys and one public "developer" key. This firmware is signed with the developer key, like everything `cargo xtask dabao` builds.

The first time the chip starts developer-signed software, it erases the secrets it made at the factory and marks itself a developer board. **That cannot be undone.** After it, anyone holding the board can load software that reads everything stored on it, so a developer board is for the bench and holds no real circle.

A badge that is locked needs a bootloader that Baochip has signed and that lists our keys. That is not done; see [hardware/v2](../../hardware/v2/README.md#signing).

## Wiring

![Wiring a Dabao: the module's signals to pins 7, 9 to 12 and 14 on the left column with ground on pin 13, its VCC to 3V3 on pin 36, and the two buttons to pins 34 and 35 with their ground on pin 33](../../docs/diagrams/dabao-wiring.svg)

Read the labels printed on the module's board, not the wire colours. Physical pins count from 1 at the USB end, down the left side, then up the right side to 40. Pins 17 to 24 are not fitted.

| Function | Chip pad | Dabao pin |
|---|---|---|
| e-paper CLK | PC0 | 14 |
| e-paper DIN | PC1 | 12 |
| e-paper CS | PC3 | 10 |
| e-paper DC | PC2 | 11 |
| e-paper RST | PC7 | 9 |
| e-paper BUSY | PC8 | 7 |
| e-paper VCC | 3V3 | 36 |
| e-paper GND | GND | 13 |
| button A (left), to GND | PB4 | 34 |
| button B (right), to GND | PB5 | 35 |
| the buttons' GND | GND | 33 |
| link to the laptop | USB | |
| kept for NFC: I2C SCL, SDA | PB11, PB12 | 27, 26 |
| kept for NFC: interrupt, power switch | PB1, PB2 | 29, 31 |

Leave three pins unconnected. Pin 1 (PC13) is toggled by the bootloader before USB starts. Pins 15 and 16 (PB14, PB13) are the Xous console and the bootloader's serial port.

CLK, DIN and CS are the chip's SPI master 2, so the chip drives CS itself. The firmware enables the pull-ups on the button pins, so a button needs no resistor. SPI runs at 1 MHz, which the module's level shifter passes on jumper wires.

With no panel wired, the firmware waits eight seconds for the panel's BUSY line, logs `e-paper: BUSY never dropped`, and carries on with no screen.

## Set up once

```sh
cd crates/dabao
./setup.sh
```

This installs Rust 1.100.0 beside your other toolchains, the Xous standard library for it, and `xous-tools`. Xous is not a target `rustup` can install, so Baochip publishes its standard library as an archive per Rust version, and the script unpacks it into that one toolchain. `rust-toolchain.toml` in this directory makes `cargo` use it here.

The crate is outside the workspace because it has its own target and its own Rust version.

## Put Xous on the board

The app runs on a Xous loader and kernel, and all three must come from the same xous-core revision. This crate pins `31fbe2306db5bc2df737b12369e350f1a1eec58b` in `Cargo.toml`. Build the loader and kernel from that revision:

```sh
git clone https://github.com/betrusted-io/xous-core
cd xous-core
git checkout 31fbe2306db5bc2df737b12369e350f1a1eec58b
RUSTUP_TOOLCHAIN=1.100.0 cargo xtask dabao
```

A plain clone has the version tags the build checks; a shallow one does not. The files are `loader.uf2` and `xous.uf2` in `target/riscv32imac-unknown-xous-elf/release/`.

Put the board in its bootloader: hold PROG (the button nearest the USB connector) and tap RESET. A drive named `BAOCHIP` appears. Copy both files onto it. This is the step that makes the board a developer board.

Do this again only when the pinned revision changes.

## Build and flash the badge

```sh
./flash.sh
```

It builds with the `bench` feature, packs `apps.uf2`, copies it to the `BAOCHIP` drive, and starts the board. A board that is already running a bench build is sent to its bootloader for you, so after the first time nobody has to press a button. For the first time, or after a release build, hold PROG and tap RESET.

By hand, the steps are:

```sh
cargo build --release --features bench
xous-app-uf2 --elf target/riscv32imac-unknown-xous-elf/release/cahoots-dabao
cp apps.uf2 /Volumes/BAOCHIP/
```

then eject the drive and press PROG, or type `boot` on the bootloader's serial port.

`FEATURES= ./flash.sh` builds without `bench`. A bench build lets the laptop press the badge's buttons and restart it, which defeats the point of the buttons, so its first log line says `BENCH BUILD`.

The Mac sees two serial ports, one at a time. `/dev/cu.usbmodem*1` is the bootloader. `/dev/cu.usbmodem*3` is the badge.

## Run a ceremony with the laptop as the pile

From the repository root:

```sh
CAHOOTS_SERIAL_PACE=256:60 cargo run -p cahoots-host -- pile --cards 3 --serial /dev/cu.usbmodem*3 --name bench --state /tmp/pile
```

The laptop runs two simulated cards and the board is card 3. Wait for "seat 2" on the screen, press both buttons, watch the commits and reveals count up, read the words, press both to keep the circle. Add `CAHOOTS_BENCH=new-circle` and the laptop presses a bench build's buttons itself. With the pacing below, the laptop's cards finish in about twenty seconds.

The whole check, with nobody at the buttons, is one script. It makes a bench build forget its circle, runs the ceremony, keeps the circle, restarts the board, and checks that the same six words come back from the chip's memory:

```sh
scripts/dabao-bench.sh
```

To follow the badge's log without joining its pile:

```sh
CAHOOTS_SERIAL_PACE=256:60 cargo run -p cahoots-host -- logs --serial /dev/cu.usbmodem*3 --label dabao
```

### Why `CAHOOTS_SERIAL_PACE`

Xous runs the USB port in a service of its own, and at this xous-core revision that service has three habits the laptop has to allow for. The variable turns the allowances on. `256:60` means writes of at most 256 bytes, 60 ms apart.

- **It keeps one received packet at a time.** A second packet that lands before the service has copied the first overwrites it. The byte count stays right and the content is wrong. Measured with the badge idle: writes of 256 bytes or less, 3 ms apart, arrive whole, and 512-byte writes do not. With the badge busy in the ceremony's arithmetic, 3 ms and 12 ms gaps both lost frames and 60 ms did not.
- **Bytes written while no program has the port open arrive torn.** So the badge writes nothing until it hears from the laptop, and the laptop discards what the port delivers in its first 300 ms.
- **A write that fills a whole 512-byte packet did not arrive.** So the badge writes at most 256 bytes at a time, 2 ms apart.

A bench build has a test for this, and two more lines it obeys: `cahoots-dabao:wipe` forgets the circle and restarts, and `cahoots-dabao:bootloader` restarts into the bootloader. `cahoots-dabao:tx <n>` on the badge's port makes it send `n` bytes of a known pattern, and `cahoots-dabao:rx <n>` makes it check the next `n` bytes and log what it found.

## What the board does

The same as the Nano, which [its README](../esp32s3/README.md#what-the-board-does) describes: self-test, the stored circle or the pile, the ceremony, then the menu. The link down is the USB port and there is no link up, so the board is the top card of a pile the laptop stands in for.

A bench build copies each screen's text to the log as one `screen:` line. A screen that shows a key is never copied.

## Where the pad lives

A Dabao has no flash chip and no file system. An app may keep 1536 slots of 32 bytes in the chip's own RRAM, 48 KiB in all, through the Xous keystore service. The badge keeps one circle there (`src/store.rs`):

| Region | First slot | Bytes | Contents |
|---|---|---|---|
| (kept free) | 0 | 4096 | the slots Baochip's demo app uses |
| pad | 128 | 16384 | the circle's pad, spent bytes written to zero |
| circle | 640 | 4096 | the circle's record, `CAH3`, with the seat key and the root |
| ledger | 768 | 4096 | 256 spent-range records of 16 bytes |
| panic | 896 | 512 | the last panic's message, shown at the next boot |
| scratch | 912 | 32 | written and read back by the self-test |

RRAM rewrites a slot in place, so erasing a spent range writes zeros over it. The pad never crosses a bus to a memory part. On a developer board that protects nothing.

Flashing the app again leaves these slots as they are.

## Limits

- **One circle, 16 KiB of pad.** That is what the 48 KiB holds with room to spare.
- **No link to a second board.** The Dabao's header carries one UART, on PB13 and PB14, and the Xous log service owns it. A board of our own can use the chip's other UART on PA3 and PA4, which the Dabao does not bring out. On a Dabao the choices are to take the console away from Xous or to write a UART for the chip's programmable I/O.
- **The random source is conditioned.** The badge takes every pad byte from the kernel's pool, which the chip's ring oscillators feed, and no software generator stretches it. The kernel whitens the pool first, so the health tests here catch a stuck source and not a weak one.
- **Tier 1.** See [device tiers](../../docs/tiers.md). What a locked Baochip badge can claim is not settled.
- **Slow USB.** See above. The fix belongs in the Xous USB service.
