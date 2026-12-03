# Build a badge

Cahoots runs on any board that can do four things: make random numbers, store the pad and erase parts of it for real, show six words, and talk to the next badge over a wire. Those four are the HAL (`crates/hal`). A board that implements them and completes a ceremony is a Cahoots badge, and its README says which [tier](tiers.md) it reaches and why.

Three boards exist or are drawn.

| Board | What it is | Tier | Status |
|---|---|---|---|
| **The DIY Arduino build** | An Arduino Nano ESP32, a Waveshare 1.54" e-paper module and two buttons on jumper wires. The firmware runs here. | T1 | On the bench. Runs the pile and the ceremony with a laptop standing in for the other cards. |
| **V1** | A 54 × 86 mm board that a Raspberry Pi Pico 2 solders onto, with the raw panel, two switches, a coin cell, magnets and pogo pins for the pile, in a printed tray. | T1 today, chip being wired | Drawn and checked in KiCad, with the NXP SE051 on the board. None ordered yet: reviewed, revised and quoted again on 2026-11-30. |
| **V2** | The card: the Baochip-1x on a credit-card board about 3 mm thick, the e-paper glass on top, magnets and pads for the pile. | T3; T4 for anyone who inspects the chip | Designed once the power and chip questions are answered. Baochip boards ship 15 December 2026. |

All three run the same Rust core and the same ceremony. The four trait implementations are the only part that belongs to a board.

## What every board shares

- **An e-paper screen.** Every board uses a 1.54" 200 × 200 e-paper panel. It holds the six words with no power, it is readable in sunlight, and it never needs to animate. A single code fits on it, and the reveal, which is too big for a single code, travels over the wire or the USB cable instead. A 200 × 200 panel shows a version 4 code at 6 pixels per module, which a phone reads at arm's length.
- **Two buttons.** The left button (A) goes to the previous page. The right button (B) goes to the next. Both together within 80 ms select, keep or allow. On a question, both buttons say yes and either one alone says no. That is enough for every screen, with no joystick. The badge draws each screen itself, so every board shows the same picture.
- **A wire to the next badge.** This is the touch link, one per neighbour. It is a UART between two boards, or the pogo pins and pads of the pile. Reveals are sealed to every member before they go on the wire, so the wire carries no secret and needs no handshake of its own. No radio is used during a ceremony on any board.
- **USB to a phone or laptop.** The browser app connects over WebUSB or WebSerial and becomes the badge's camera: it scans the other members' codes with the phone camera and passes them down the cable, and it can mirror the badge's screen. The secret never goes up the cable. Only commitments, reveals, sealed messages, and the ledger position do. This is roadmap item M4d. Today the USB link carries the pile protocol to a laptop running `cahoots-host`.

## Build it yourself

Three boards you can build today on a breadboard or with jumper wires, with the same panel and the same two buttons. The Arduino Nano ESP32 is the one the firmware runs on now. The Raspberry Pi Pico 2 is wired the way V1 is, so the firmware port for V1 will run on this build unchanged.

### Parts for either build

- A Waveshare 1.54" e-Paper Module V2 (200 × 200, SSD1681 controller, SPI). It comes with an 8-wire cable: an 8-pin plug for the module and eight single female sockets at the other end. The same panel goes on V1 and V2.
- Two 6 mm tactile switches, the square four-leg kind. Each goes between a pin and GND; the chip's internal pull-up does the rest, so there are no resistors.
- A breadboard and jumper wires, or push the cable's sockets straight onto the header pins.
- A USB cable that carries data. Many USB-C cables carry power only, and the symptom is no serial port at all.

Read the labels printed on the module's driver board, not the wire colours. Power the module from 3V3, so every signal matches the board's logic level. Leave the two solder-pad settings on the back of the module as shipped; 4-wire SPI is what the firmware uses.

### Arduino Nano ESP32


This is the board on the bench, and the firmware runs here first. The parts are an Arduino Nano ESP32 (an ESP32-S3 with 16 MB of flash and 8 MB of PSRAM, USB-C, 3.3 V logic), a Waveshare 1.54" e-Paper Module V2 (200 × 200, SSD1681 controller, SPI, the 8-pin cable), and two 6 mm tactile switches. Everything joins with jumper wires. The wiring, with a diagram and the pin positions on the Nano's headers, is in [hardware/nano-esp32-epaper](../hardware/nano-esp32-epaper/README.md). That directory also holds the Arduino sketch that checked the panel before the firmware existed.

| Function | Nano pin | GPIO |
|---|---|---|
| e-paper CLK, DIN | D13, D11 | 48, 38 |
| e-paper CS, DC, RST, BUSY | D10, D9, D8, D7 | 21, 18, 17, 10 |
| button A (left), B (right), to GND | D2, D3 | 5, 6 |
| link to the laptop | USB-C | USB-Serial-JTAG |

The firmware is [`crates/esp32s3`](../crates/esp32s3/README.md), `no_std` Rust on `esp-hal`, and its design is in [docs/superpowers/specs/2026-10-23-esp32s3-firmware-design.md](superpowers/specs/2026-10-23-esp32s3-firmware-design.md). The display driver is `epd-waveshare`'s `epd1in54_v2` over SPI at 1 MHz, because 10 MHz does not get through the module's level shifter on jumper wires. The pad lives in a 1 MiB region of the flash, the ledger in 64 KiB after it, and the circle record in 4 KiB after that.

What it proves: the four HAL traits work on real hardware, the panel shows the badge's screens, and a board completes a pile and a ceremony with a laptop standing in for the other cards. The board is the top card. When its seat appears on the screen, press both buttons and it counts the pile. The six words appear; both buttons keep the circle; either one alone asks "discard this circle?", and both buttons there discard it. The laptop prints each simulated card's words and they match the glass.

What it does not prove: the pad is plaintext on flash, so a reader with physical access can copy it. Flash encryption and secure boot are one-way eFuse operations and wait for sign-off. The radio is present on the chip and no radio code is linked. That makes this board T1. A UART link to a second Nano, PIN entry and the QR screen are listed in the crate README under "Not yet".

Step by step:

1. Wire the module and the buttons as in the table. The [bring-up README](../hardware/nano-esp32-epaper/README.md) has a wiring diagram and says which physical header pin is which.
2. Check the panel first with the Arduino sketch in [hardware/nano-esp32-epaper](../hardware/nano-esp32-epaper/README.md). It draws the badge's screens and the QR code sizes, and it needs only the Arduino IDE or `arduino-cli` with the ESP32 core and GxEPD2. Start SPI at 1 MHz; the module's level shifter and jumper wires drop frames at the library's default 10 MHz.
3. Build and flash the Rust firmware from [`crates/esp32s3`](../crates/esp32s3/README.md). The first flash needs the chip in ROM download mode (B1 to GND while plugging in), because the board ships with Arduino's bootloader. The README has the exact steps, and how to put the Arduino bootloader back.
4. Run a ceremony with the laptop standing in for the other cards: `cargo run -p cahoots-host -- pile --cards 3 --serial /dev/cu.usbmodem* --name bench --state /tmp/pile`. The board is the top card. Press both buttons when its seat appears, watch the commits and reveals arrive, read the six words, and press both to keep the circle.

### Raspberry Pi Pico 2

Use a plain Pico 2 (RP2350, no wireless). The Pico 2 W works for tinkering, but the point of this build is a board with no radio, and V1 uses the plain one. The pins below are V1's pin map from [hardware/v1/design.py](../hardware/v1/design.py). Wire the DIY build the same way and the V1 firmware will run on it without a different pin table.

| Module wire | Signal | Pico GPIO | Physical pin |
|---|---|---|---|
| VCC | 3.3 V | 3V3 (OUT) | 36 |
| GND | ground | GND | 38 (or any GND: 3, 8, 13, 18, 23, 28) |
| DIN | SPI MOSI | GP19 | 25 |
| CLK | SPI SCK | GP18 | 24 |
| CS | chip select | GP17 | 22 |
| DC | data / command | GP16 | 21 |
| RST | reset | GP20 | 26 |
| BUSY | busy, high while the panel refreshes | GP21 | 27 |
| Qwiic SDA (optional) | I2C0 data | GP8 | 11 |
| Qwiic SCL (optional) | I2C0 clock | GP9 | 12 |

| Button | Pico GPIO | Physical pin | Meaning |
|---|---|---|---|
| A | GP14 | 19 | left, previous page |
| B | GP15 | 20 | right, next page |

Each button goes between its GPIO and a GND pin. The firmware enables the pull-ups.

![Wiring a Pico 2: the module's eight wires to pins 21 to 27, 36 and 38 on the right column, the two buttons to pins 19 and 20 with their ground on pin 18](diagrams/pico2-wiring.svg)

Physical pin numbers count from pin 1 at the USB end, down the left column with the USB at the top and the component side up, then up the right column. GP16 to GP21 sit together at the bottom of the right column, 3V3 and a GND near its top, and the two button pins at the bottom of the left column, so the whole build takes one short run of jumpers. On a breadboard, put the Pico across the centre channel with the USB hanging off one end, so every pin lands on its own row.

**The first board.** Before the pile, check one Pico and one panel. Wire only the module and the buttons. The Nano's bring-up sketch does not build for the Pico, because its QR code generator comes from the ESP32 board package, so use the `GxEPD2_HelloWorld` example that ships with the GxEPD2 library instead, with the Pico core (`arduino-cli core install rp2040:rp2040`, board `rp2040:rp2040:rpipico2`) and this display line, which is the pin table in code: `GxEPD2_BW<GxEPD2_154_D67, GxEPD2_154_D67::HEIGHT> display(GxEPD2_154_D67(17, 16, 20, 21));`. The core's SPI0 defaults are GP18 for CLK and GP19 for DIN, the same as the table. Keep SPI at 1 MHz on jumper wires, as the Nano notes say. If the panel draws the hello text, the panel side of the wiring is right. Then flash the Rust firmware from [`crates/rp2350`](../crates/rp2350/README.md): hold BOOTSEL while plugging in, `cargo run --release`. Its self-test screen shows the buttons' state, and `cahoots-host pile --serial` on the laptop stands in for the rest of the pile for a first ceremony on one board.

Any Qwiic or STEMMA QT board plugs into V1's socket, and on the breadboard into GP8 and GP9 with 3V3 and GND, so a peripheral tried here works on V1 unchanged.

**The chip on the bench.** The secure element is an NXP SE051 on a MikroE SE051 Plug&Trust Click board, on the same I2C pins. Two more Pico pins go to it. GP2 is the chip's enable, which the firmware holds low at rest and raises only while the badge talks to the chip. GP3 drives a PNP transistor in the Click board's 3.3 V: low passes the power through, high cuts it. The badge cuts it whenever a phone may tap, because the chip picks its interface when it powers up, and a chip the badge powers boots onto the wire and never takes the antenna. A phone's field then powers the chip for the tap on its own, reads and writes included. Without the transistor the chip stays powered and no tap reaches it.

| Click board pin | Pico GPIO | Physical pin | Note |
|---|---|---|---|
| SDA | GP8 | 11 | I2C0 data |
| SCL | GP9 | 12 | I2C0 clock |
| EN | GP2 | 4 | the chip's enable, low at rest |
| GND | GND | 13 (or any GND) | |
| 3.3V | the transistor's collector | | not straight to 3V3 |

| Transistor leg (S8550, PNP) | Goes to |
|---|---|
| E, emitter | Pico 3V3 (OUT), pin 36 |
| C, collector | the Click board's 3.3V pin |
| B, base | about 1 kΩ (three 330 Ω in series) to GP3, pin 5 |

With the flat face of the S8550 towards you and the legs down, the legs are E, B, C from left to right. Set the Click board's SW2 ENA SEL switch to EN, so the EN pin reaches the chip. On ON the board ties the enable high itself and GP2 does nothing. Leave SW1 ANTENNA on. Put no pull-up resistors on the Pico side of SDA and SCL: the Click board has its own, and a pull-up on the Pico would feed the chip through its data pins while its power is cut.

![Wiring the SE051 Click board to the Pico 2: SDA, SCL, EN and GND straight to pins 11, 12, 4 and 13, the board's 3.3V from the collector of an S8550 whose emitter is on pin 36 and whose base goes through 1 kΩ to pin 5](diagrams/pico2-chip.svg)

A quick check once it is wired: boot the badge and the self-test line says `se051: applet 7.x.y`. Then press the left button on the home screen to open a tap window, and the Click board's power light goes out for two minutes. If it stays on, the transistor is not in the 3.3 V path. If the self-test says `se051: not found` with the light on, check SW2 and the EN wire. The firmware's probes for this are in [`crates/rp2350`](../crates/rp2350/README.md#the-chip).

**A pile on the bench.** Two or more Picos form a pile over UART, which is what V1's connectors carry. On every board UART0 (GP0 TX, pin 1; GP1 RX, pin 2) is its link up, towards the card above it, and UART1 (GP4 TX, pin 6; GP5 RX, pin 7) is its link down. Join each board to the one above it with three wires, crossed: the lower board's GP0 to the upper board's GP5, the lower board's GP1 to the upper board's GP4, and GND to GND. The bottom board's link down is its USB port, where the laptop stands in for the rest of the pile with `cahoots-host pile --serial`, as on the Nano. Every board keeps its own USB for power and flashing, which is fine as long as all the grounds are joined; the UARTs are 3.3 V on every Pico, so nothing else is shared. A Pico 2 W does the job of a Pico 2 here, since the firmware never turns its radio on. On V1 the same signals run through the pogo pair and the JST-SH sockets.

![Three Pico 2s as a pile: each board's UART0 crossed to the next board's UART1, grounds joined, the laptop on the bottom board's USB](diagrams/pico2-pile.svg)

Firmware: [`crates/rp2350`](../crates/rp2350/README.md), the four board modules (`display.rs`, `link.rs`, `store.rs`, `entropy.rs`) under the same badge code as the Nano and the simulator, on V1's pins. On 2026-10-27 it ran a ceremony on a breadboard Pico 2 with the laptop as the rest of the pile, kept the circle and read it back from flash. Flashing is the usual Pico way: hold BOOTSEL while plugging in, then `cargo run --release` in the crate, or drag the `.uf2` it can make onto the drive that appears.

What the Pico build adds over the Nano: no radio on the chip, a flash chip that holds the pad, and the exact pin map of the board you can order.

### Dabao

The Dabao is the Baochip-1x, the chip V2 is built on, on an evaluation board the shape of a Pico. Build this one to work on V2's firmware, not to carry a circle: the board has to be put in the chip's developer mode, which cannot be undone and lets anyone holding the board read what it stores.

| Module pin | Dabao pin | Chip pad |
|---|---|---|
| VCC | 36 | 3V3 |
| GND | 13 | GND |
| DIN | 12 | PC1 |
| CLK | 14 | PC0 |
| CS | 10 | PC3 |
| DC | 11 | PC2 |
| RST | 9 | PC7 |
| BUSY | 7 | PC8 |

Button A (left) goes between pin 34 (PB4) and GND, button B (right) between pin 35 (PB5) and GND; pin 33 is the ground beside them. Leave pins 1, 15 and 16 unconnected: the bootloader and the Xous console use them.

![Wiring a Dabao: the module's signals to pins 7, 9 to 12 and 14 on the left column with ground on pin 13, its VCC to 3V3 on pin 36, and the two buttons to pins 34 and 35 with their ground on pin 33](diagrams/dabao-wiring.svg)

Firmware: [`crates/dabao`](../crates/dabao/README.md), which has the build, the flashing steps and what has been run. On a bare board, with no panel and no buttons, it completed a ceremony with the laptop as the other cards over USB and kept the circle in the chip's own memory. The panel and the buttons are not wired yet. There is no link to a second board: the Dabao's one UART is the Xous console.

What the Dabao build adds over the Pico: the pad is in the chip that does the arithmetic on it, with no flash chip and no bus between them. What it lacks today is everything that would make that matter: a locked boot chain, a link to another card, and NFC.

## V1

V1 is the first badge anyone can order: a complete badge, designed with low risk, and not a thin one. It is a 54 × 86 mm two-layer board that a Raspberry Pi Pico 2 solders onto flat through its castellations. The Pico 2 brings its own crystal, flash, regulator, micro-USB and ROM bootloader, so no chip-level question lands on V1. The RP2350 has no radio, so "no radio during the ceremony" is a fact about the silicon.

On the board: the raw 1.54" panel (Good Display GDEY0154D67) on its 24-pin flex with the boost circuit from the panel's reference schematic, two tactile switches, a CR2032 holder behind a slide switch, a five-pin magnetic pogo pair (Adafruit 5413) for the pile, and two JST-SH UART sockets at the bottom edge for a cable to a badge on the bench or a laptop. The pin half of the pogo pair stands on the board with its pins up through the lid, and the pad half sits in the tray floor. Stack two badges and the lower one's pins meet the upper one's pads, with the magnets holding them. The case is a clear PETG tray and a snap-fit lid, printed from the same part table. The badge is 13.4 mm thick, and 15 mm in its case.

V1 carries the NXP SE051 secure element on I2C0, with an NFC loop round the board's edge; see [the board's README](../hardware/v1/README.md). The firmware does not yet use the chip to hold the pad's key or to attest, so V1 is T1 today and the chip is being wired. It has no flash encryption of its own.

The design, the pin map, the case and the review list before ordering are in [hardware/v1](../hardware/v1/README.md). The plan it belongs to, with the costs and the order of work, is [docs/manufacturing.md](manufacturing.md). The firmware is [`crates/rp2350`](../crates/rp2350/README.md), already on V1's pin map; the display driver and the pile and ceremony code are shared with the Nano and the simulator.

## V2: the card

V2 is the product. The chip is the Baochip-1x: a 350 MHz VexRiscv RV32-IMAC core with an MMU, four 700 MHz PicoRV I/O cores, 4 MiB of on-chip RRAM, 2 MiB of SRAM, USB as a high-speed device, and no radio. It has its own true random number generator and a key store with one-way counters, which is why it is T3 on its own. Most of the chip's RTL is published, and its package lets an owner compare the die with the design under an infrared microscope, which is T4. The Dabao is the chip on a small evaluation board, $12 from Crowd Supply. The firmware for it, [`crates/dabao`](../crates/dabao/README.md), is a Xous app that runs on the board today: see [Dabao](#dabao) above. The circuit for the card, with the NFC part and its antenna, is a first pass in [hardware/v2](../hardware/v2/README.md).

The card is designed once the power and chip questions in [docs/manufacturing.md](manufacturing.md) are answered. The rest of this section is the benchmark it is designed to.

The badge is a card: 54 × 86 mm, 3 mm thick, clear polycarbonate, with a slot at one end for a lanyard. It is the model on the landing page. Nothing is stacked inside except on the board; the display, the chip and the battery sit side by side.

| Part | How | mm |
|---|---|---|
| Bottom tray | moulded polycarbonate floor, 0.6 mm walls | 0.8 |
| Board | thin FR4, cutouts for the cell and the magnets | 0.4 |
| Display | 1.54" glass e-paper on the board, its own top surface | 1.1 |
| Chip and passives | any normal package, beside the display | 0.9 |
| Battery | CR2016 coin cell in a board cutout, on the floor | 1.6 |
| Buttons | two metal domes under the top sheet | 0.3 |
| Contacts | spring fingers under the card, gold pads on the face | 1.0 |
| Top sheet | clear film, printed on its underside | 0.3 |

The tallest column is the battery's, and with adhesive and tolerance the card comes out at 2.9 to 3.2 mm: four credit cards. A pile of eight is 25 mm. Whether a coin cell can power a ceremony and a refresh is the open measurement in the manufacturing plan; a thin rechargeable pouch cell is the alternative, and the thickness follows that answer.

**Cards stack instead of lining up.** Four magnets in the floor line a card up on the one below and hold it a fraction of a millimetre above it, with opposite poles so it only snaps on one way round. Four gold pads on the face at the contacts end meet four spring fingers under the card above. A pile is a line of links, so each card has one link up and one down. The firmware for it is in `crates/hal`: the ceremony driver floods each new frame on every link except the one it came from, which its dedupe makes correct on a line, a ring, or a pair. The pile layer (`hal::pile`) gives each card its seat from the card below it, with the bottom card naming the circle, and sends the count down from the top card when both its buttons are pressed. Nobody says a seat number out loud. The ritual: press both buttons on the top card, wait for the six words to appear on each screen, then press both to keep the circle, or either one alone and then both to discard it. V1 tests this ritual with real magnets and pogo pins before the card is drawn.

**What 3 mm costs.** No USB-C: the receptacle alone needs about 3.2 mm of device, so the phone link runs through the same pads over a small dock with a USB-C socket on it. A coin cell instead of a charger: e-paper draws only when it changes, a ceremony is a few seconds of compute, and sleep is microamps, so a CR2016 would run the badge for a year or more and is replaceable anywhere. Glass in the card: the e-paper is glass, so it hangs on a lanyard and should not ride in a back pocket.

Two millimetres would need a flexible e-paper, a thin-film cell, a wafer-level chip package and a laminated card build. That is a card manufacturer's process, and nobody could build the same thing on a bench, so it is not the first target.

## Adding a board

Implement the four HAL traits (`Entropy`, `PadStore`, `Display`, `Link`) in a crate for the board. The `host` and `hal` crates have in-process tests that run a ceremony over a pile of simulated cards, and `cahoots-host pile --serial` runs the same simulated cards against a real board over a serial port. A device suite that runs the tests against a real board on its own is planned. A board passes by completing a ceremony and producing the same six words as the simulated cards. Write the crate's README with the tier the board earns and why, judged by what its storage and boot chain can do, not by what the crate claims. The ESP32-S3 crate is the first to run on real hardware; its four implementations (`display.rs`, `link.rs`, `store.rs`, `entropy.rs`) are the template for V1's Pico 2 and for the Dabao.

## Open questions

1. Whether a coin cell survives a ceremony and a refresh. One afternoon with a current meter on the Nano decides the battery and the thickness of V2.
2. How a Baochip badge links to the card above and below it. The Dabao's SPI pins are settled ([crates/dabao](../crates/dabao/README.md#wiring)), but its one UART is the Xous console ([hardware/v2](../hardware/v2/README.md#links)).
3. Whether the PIN is entered on the badge's two buttons or on the phone over USB. On the badge is the point of a PIN.
