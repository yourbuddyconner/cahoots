# V2: the circuit, first pass

V2 is the card built on the Baochip-1x. There is no board design here yet. This page says what the circuit has to contain, which chip pads it uses, and which NFC part and antenna it should carry, so the next step is a schematic and not another round of questions.

Three kinds of statement are on this page, and they are marked:

- **Run**: seen working on the Dabao on the bench. See [crates/dabao](../../crates/dabao/README.md).
- **Read**: taken from a datasheet or Baochip's documentation, and not tried.
- **Open**: not known.

## Parked, 2026-11-29

A board of our own for the Baochip is parked until V1, the Pico 2 board, is ordered and brought up. The firmware work on the Dabao in [crates/dabao](../../crates/dabao/README.md) is not part of this: what waits is a board.

One idea is kept here for when it resumes. The Dabao has the Pico's outline, with its power, ground and RUN pins on the same pin numbers, so V1's board could carry a Dabao in the Pico's place. It cannot be the same board, because the signals do not line up:

| Signal | Pico 2 pins on V1 | Dabao pins |
|---|---|---|
| e-paper | 21, 22, 24 to 27 | 7, 9 to 12, 14 |
| buttons | 19, 20 | 34, 35 |
| I2C | 11, 12 | 27, 26 |
| pile links | 1, 2 and 6, 7 | 15, 16 only, the Xous console |

Pin 25 is the panel's data line on V1 and ground on a Dabao. Pins 17 to 24 are not fitted on a Dabao. Pin 1 must stay unconnected on a Dabao, and V1 puts a link there. V1 is drawn from one table ([design.py](../v1/design.py)), so a board for the Dabao would be a second pin table and a second generated board, with the panel, the boost circuit, the buttons, the cell, the outline and the case kept.

Before that board is drawn:

1. Wire the panel and the buttons to the Dabao on the bench. Their drivers have never run.
2. Check on the Dabao in hand: whether its edges are castellated, how tall it is, and what voltage its VSYS pin accepts. V1 feeds a coin cell through a diode into VSYS.
3. Settle the link between boards (see [Links](#links)). Without it the board talks only over USB.
4. Ask Baochip about a signed bootloader (see [Signing](#signing)), and buy more Dabaos: there is one, and four make a pile.

## What the board carries

| Block | Part | State |
|---|---|---|
| Processor, pad memory, key store, random source | Baochip-1x (BAO1X2S4F-WA), as on the Dabao | Run |
| Screen | 1.54" e-paper, 200 × 200, SSD1681, on SPI master 2 | Read: the driver is written, no panel has been wired |
| Buttons | two metal domes to ground, on the chip's pull-ups | Read: as above |
| Link down and link up | two UARTs to the pads and the spring fingers | Open: see [Links](#links) |
| Phone tap | an NFC part on I2C and a loop antenna | Read: see [NFC](#nfc) |
| USB | for flashing the bootloader and for the bench | Run on the Dabao |
| Power | a cell, a regulator, a switch for the NFC part's supply | Open: see [Power](#power) |

V1 keeps its secrets in a separate secure element. V2 has none: the pad and the keys stay in the chip that does the arithmetic. So V2 also loses what the secure element did for the phone, and the NFC part below replaces only that.

## Pads

The Dabao brings out ports PB and PC. A board of our own can also use PA.

| Signal | Pad | Function | Note |
|---|---|---|---|
| e-paper CLK | PC0 | `SPIM_CLK_B[2]` | Run as a pin map, on the Dabao |
| e-paper DIN | PC1 | `SPIM_SD0_B[2]` | |
| e-paper CS | PC3 | `SPIM_CSN0_B[2]` | the chip drives it |
| e-paper DC | PC2 | output | |
| e-paper RST | PC7 | output | |
| e-paper BUSY | PC8 | input | |
| button A, button B | PB4, PB5 | inputs with pull-ups | |
| NFC SCL, SDA | PB11, PB12 | `I2C_SCL_B[0]`, `I2C_SDA_B[0]` | Read: Xous's own I2C scan uses this bus |
| NFC interrupt | PB1 | input | |
| NFC supply switch | PB2 | output | |
| link A: RX, TX | PB13, PB14 | `UART_RX_B[2]`, `UART_TX_B[2]` | the Xous console today |
| link B: RX, TX | PA3, PA4 | `UART_RX_A[0]`, `UART_TX_A[0]` | Read: not on the Dabao |
| USB switch | PC13 | driven by the bootloader | reserved, see below |

Two things the bootloader fixes, from Baochip's notes for board designers:

- It drives PC13 low and then high before USB starts, for a USB switch such as the EMS4000 that gives the host a clean disconnect. Put the switch there or leave the pad alone.
- It runs a serial console on PB13 and PB14 at 1,000,000 baud. Whatever is on those pads hears it at every start.

## Links

A card in a pile has a link down and a link up. The chip has four UARTs, and two have pads we can reach: UART 2 on PB13 and PB14, and UART 0 on PA3 and PA4.

Open, in the order to settle them:

1. **Whether an app can use UART 0 on PA3 and PA4.** Read from the chip's pin table. It cannot be tried on a Dabao, which does not bring PA out.
2. **Who gets UART 2.** Xous's log service owns it, and the bootloader talks on it. The badge needs the log service built without the console, or the second link on something else.
3. **A UART in the chip's programmable I/O.** The chip has four small I/O cores that can drive any PB or PC pad. A UART written for them would give a link on any pad and settle both questions above. Nobody has written one.

Until one of these is done, a Baochip badge talks only to a laptop, over USB.

## NFC

The phone app talks to V1 as an ISO 14443-4 card and sends ISO 7816 commands to the secure element. On V2 the same commands have to reach firmware on the Baochip, which already has a software version of the secure element's command handler (`crates/chip/src/soft`).

### The part: Infineon OPTIGA Authenticate NBT

`NBT2000A8K0T4`. Read from its datasheet:

- It is a passive ISO 14443-4 tag with an I2C side.
- In its pass-through mode, when the phone selects an application the chip does not hold, the chip hands each command to the I2C host and returns the host's answer to the phone. It handles the framing and asks the phone for more time by itself.
- A command of up to 261 bytes passes through, which covers the app's 160-byte writes and its 256-byte inbox.
- Supply 1.62 to 3.63 V. Standby up to 200 µA, about 10 mA while active.
- 75.6 pF across the antenna pins.

What that means: **the phone app does not change.** Same application identifier, same commands, same secure channel. The firmware needs a driver for the chip's I2C protocol and a loop that takes a command on the interrupt, runs the software handler, and returns the answer.

### The fallback: ST25DV04KC

A dynamic tag with a 256-byte mailbox, I2C, and an interrupt line. It is cheap, it is in stock at LCSC (`C3304276` for the SO8), and its ISO 15693 radio reads from further away. The cost is the phone: iOS and Android would each need a new transport that sends one command per mailbox message and polls for the answer, at about a quarter of the speed.

### What changes from V1 either way

On V1 the secure element answers a tap with the badge asleep or off, on the phone's field alone. On V2 the Baochip has to be awake for every tap. The badge already opens a two-minute window for a tap from its home page, so the window is where the chip wakes.

### The antenna

Resonance is at 13.56 MHz when L × C = 137.8 µH·pF.

For the NBT (75.6 pF in the chip):

| Loop | Turns | Track and gap | L | Added capacitor |
|---|---|---|---|---|
| around the card, about 50 × 80 mm (V1's loop) | 3 | 0.4 / 0.4 mm | about 1.5 µH | 15 pF, and a second empty footprint |
| 25 × 40 mm | 5 | 0.25 / 0.25 mm | about 1.85 µH | none |

For the ST25DV (28.5 pF in the chip, so 4.83 µH): 5 turns around the card at 0.3 / 0.3 mm is about 4.1 µH, trimmed with 4.7 pF.

The inductances come from the same estimate as [V1's design script](../v1/design.py), and are not measured. Draw the loop slightly under its target: metal nearby lowers L, and a capacitor can only pull the frequency down. Keep two capacitor footprints across the antenna pins, one fitted and one empty, as V1's C15 and C16.

Keep clear of the loop:

- No copper pour under or inside the turns.
- The magnets, 3 to 5 mm from the tracks. They are plated and conduct.
- The coin cell. Its can acts as a shorted turn. Put it outside a small loop, or well inside a large one, and tune with the cell in place.
- A ferrite sheet 0.1 to 0.2 mm thick under the loop is the way out if the cell has to sit over it.

An iPhone's antenna is at the top of its back. A small loop goes where the top of a phone lands.

### Open

1. **Whether the Baochip wakes in time.** The phone gives up on a card that does not answer its first command. Measure this before anything else.
2. **The NBT's standby current.** 200 µA would empty a CR2016 in weeks, so its supply has to be switched, as V1 switches the secure element's. Whether the chip can then tell the Baochip that a phone's field has arrived is not known; Infineon's guide shows a separate field detector on the antenna.
3. **Whether pass-through works on the phone's field alone.**
4. **Supply.** One maker, thin stock at distributors, and not at LCSC, so JLCPCB would need it consigned.
5. **The package height**, against a 3 mm card.

### On the breadboard first

The pins for it are kept free on the Dabao: I2C on pins 27 and 26, the interrupt on 29, a supply switch on 31.

| Board | Part | About | What it settles |
|---|---|---|---|
| Infineon `NBT2000A8K0T4 SHLD V1` | NBT | $63 | whether the phone app works unchanged, and the wake time |
| Adafruit 4701 | ST25DV16K | $4 | the fallback's mailbox, if the first fails |

The Infineon shield has 3V3, GND, SDA, SCL and IRQ, answers at I2C address 0x18, and ships with its interrupt off.

## Storage

Open. The chip has 4 MiB of RRAM, but what Xous gives an app to write is the keystore's application slots: 1536 slots of 32 bytes, 48 KiB. The firmware keeps one circle with a 16 KiB pad there (Run). The plans that count on megabytes of pad per card, such as [a card for every gathering](../../docs/gatherings.md), need either an app that writes the RRAM's application region directly, which nobody has tried, or an external memory, which puts the pad back on a bus.

## Power

Open. The card's benchmark is a CR2016. Nothing here has measured what the Baochip draws in a ceremony, asleep, or while it wakes, and a coin cell's pulse current is small. The NBT adds about 10 mA while a phone is on it. Measure the Dabao with a current meter before choosing the cell.

## Signing

A Baochip starts only software signed with a key it trusts, in a chain: a permanent first stage checks the bootloader against Baochip's keys, the bootloader checks the Xous loader against the keys the bootloader lists, and the loader checks the kernel and the app against the keys the loader lists. The stock chain lists Baochip's keys and one public developer key. (Read, from xous-core's `README-baochip.md` and its loader.)

So a board runs our firmware in one of two ways:

- **As a developer board.** Run. It works today and needs nobody's permission. The chip erases its factory secrets on the way in, and anyone holding the board can load software that reads it.
- **With a bootloader Baochip signed for us**, listing our keys in place of theirs. Read. From then on we sign the loader, the kernel and the app, and the chip keeps a set of key slots that software signed by Baochip cannot read. Baochip says it signs such a bootloader after four tests, and that every later change to the bootloader needs its signature again.

The second is what a locked badge needs. Nobody has asked Baochip yet. A prototype run of boards can be developer boards.

## The prototype board

What a first board should have that the card will not:

- A USB-C socket. The card has none, but the bootloader is loaded over USB.
- The PROG and RESET buttons, or pads for them.
- Both capacitor footprints on the antenna, and a U.FL footprint or test pads across it for a network analyser.
- Test pads on PB13 and PB14 for the console.
- A jumper in the cell's supply for a current meter.
