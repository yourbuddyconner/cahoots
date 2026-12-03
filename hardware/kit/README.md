# The kit board: a badge you solder by hand from bought modules

A 54 × 86 mm two-layer board with nothing on it but holes and labels. Three bought modules do what V1 does with small parts: a Raspberry Pi Pico 2 on its pin headers, a Waveshare 1.54" e-Paper Module, and a MikroE SE051 Plug&Trust Click (the secure element with its NFC antenna). The rest is two buttons, a transistor, four resistors, a diode, a slide switch and a battery socket, all through-hole. The fab makes the bare board; everything on it goes on with a soldering iron.

The pin map is V1's, so the firmware is V1's.

![front](front.png) ![back](back.png)

## Status

Drawn and quoted on 2026-12-01. Nothing has been ordered and no part has been held against it: every module dimension comes from a maker's drawing or a photograph. Print the board at 1:1 and lay the real modules on it before paying (see What has not been checked).

Quoted through ProvenMetal on 2026-12-01, bare boards from JLCPCB, lead-free HASL, green, delivered to the US by DHL with duty paid:

| Boards | Total | Of which the boards |
|---|---|---|
| 5 | $73.29 | $7.71 |
| 10 | $75.41 | $9.01 |

Shipping and the import charge are about $64 of either total. A slower carrier takes about $50 off and collects the duty at the door. ENIG adds $28.

## How it stacks

Heights are from the board's own faces.

| Where | What | Height |
|---|---|---|
| Front | Display module on four 6 mm standoffs, its glass on top | 8.8 mm |
| Front | Pogo pin half on the upper riser: its body, and its pins | 9.0 mm, 10.0 mm |
| Front | Buttons | 8.5 mm |
| Back | Pogo pad half, on the lower riser | 9.0 mm |
| Back | Click board on its header strips, its switches underneath | 6.6 mm |
| Back | Pico 2 on its header strips | about 6.3 mm |

With a 2 mm floor and a lid level with the glass, a cased badge would be about 19.6 mm thick. V1 in its case is 13.4 mm.

**The risers.** Each half of the magnetic pogo pair is 4 mm tall, and the pair is made to close until the two bodies touch: the pins stand 1 mm above their body and travel 0.9. So each body has to end level with its face of the badge, the pin half with the top of the lid, 9 mm above the board, and the pad half with the underside of the floor, 9 mm below it. Each half stands on a riser: a strip of this same board on pin headers, mounted the way the Pico and the Click board are. Two strips are drawn above the top edge on tabs, and they are the same strip.

- The upper riser carries the pin half and sits on a five-pin header (J2).
- The lower riser carries the pad half, underneath it, and hangs on two two-pin headers (J3) either side of J2. The pads end up directly under the pins.
- A header's plastic is 2.54 mm and a riser must stand 3.4 mm off the board, so each riser is soldered on a 0.86 mm spacer. The header's pins are long enough.

There are no wires. The tray needs only a window for the pad half, and the board lifts out of it whole.

**Under the modules.** The Pico and the Click board stand 2.54 mm off the back on their header strips. The solder joints of the front parts, and the heads of two of the display's screws, sit in that gap. `check.py` confirms none of them lands where a header strip is.

**The antenna.** The Click board's loop is at the bottom left of the back, facing out through the tray floor. Neither layer has copper pour behind or beside it. Button A stands over it on the front, so its two tracks cross it; no other track does.

## Parts

`bom.csv` lists what goes in the bag with each board. Nothing in it is an exact-fit part except the three modules, the pogo pair (Adafruit 5413, one pair a badge), the slide switch (C&K OS102011MA1QN1) and the battery socket (JST S2B-PH-K-S).

- **Battery thickness.** A flat LiPo on the back lies over two screw heads and has 7 mm in all: 4 mm thick at most.
- **Battery.** V1 has a coin cell holder; this board has a two-pin JST PH socket. A coin cell cannot run a Pico 2, a lit Click board and a display module. Use a flat LiPo or two or three AAA cells. D1 keeps USB power out of the battery and makes a reversed plug harmless. Batteries with this plug come wired both ways round: check that red meets the + on the board.
- **Screws.** The four screws through the display module need low heads, 1.3 mm or less, to stay under the lid. An ordinary pan head is 2 mm and is fine on the bench.

## Building one

Work from short parts to tall ones. Anything soldered under a module has to be trimmed before the module goes on.

1. Snap the two risers off and file the tab ends flat.
2. Front, soldered on the back: R1 to R4, D1 (band at the K), the two buttons, and Q1 with its flat face as the outline shows. Push Q1 down so it stands no more than 7 mm. Trim every lead flush.
3. The four standoffs, each with a screw from the back. Two of those screws end up under the Pico and the Click board, so they go in now.
4. Back, soldered on the front: the battery socket J8, then the power switch SW1.
5. The riser headers, before anything covers their joints. The five-pin header goes in J2 from the front, its plastic on the front. The two two-pin headers go in J3 from the back, in the holes either side of J2, their plastic on the back. Trim the soldered ends to 1 mm.
6. Mate the two pogo halves in the hand before soldering either. They close one way round and push apart the other. Mark the ends that meet.
7. The upper riser. Solder the pogo pin half to one strip, pins up. Its tails are 1.75 mm long and barely come through: hold the part flat against the strip. Put a spacer over J2's plastic, sit the strip on it through its middle five holes with the pogo part towards the top edge, and solder it from above. Cut J2's pins off flush with the solder.
8. The lower riser. Solder the pogo pad half to the other strip, the way round your marks say it meets the pin half above. Put a spacer over J3's plastic, hang the strip on J3's pins through its outer four holes, with the pad half facing down and towards the top edge, and solder it from below. Cut the pins off flush. The two halves now sit one above the other.
9. The Click board. Set its ENA SEL switch to EN and leave ANTENNA on. Solder its two header strips to it, then solder it to the back of the board with its antenna towards the bottom edge. Trim its pins on the front to under 3 mm: the display sits over them.
10. The Pico 2, on the back, USB socket at the bottom edge. Trim the left row of pins on the front to under 3 mm.
11. The display's wires. Cut the cable that comes with the module about 35 mm from its plug and solder each wire into J1 by the name printed on the board. Do not go by colour.
12. The display module on the standoffs, the edge its flex wraps round towards the buttons. Plug it in.

BOOTSEL faces the back. Hold it while plugging in USB to load firmware, as on any Pico.

## Files

| File | What |
|---|---|
| `design.py` | The single source: every part, hole, net and position, the module dimensions and where they came from, the numbers a case needs. |
| `make_sch.py` | Draws `kit.kicad_sch`: each part with a label on every pin it uses. Plain python3. |
| `make_pcb.py` | Builds `kit.kicad_pcb`: parts placed from the table, the outline with the two risers on their tabs, labels, pours, keep-outs. KiCad's Python. |
| `route.py` | Hands the board to Freerouting and takes the result back, then fills the pours. |
| `check.py` | Confirms the schematic, the table and the board agree, that every pad is open in the solder mask, and that the stack is clear. |
| `make_bom.py` | Writes `bom.csv`. |
| `make.sh` | Runs all of it and renders `front.png`, `back.png` and `schematic.svg`. |
| `models/` | Box models of the display module, the Click board and the buttons, for the renders. |

To regenerate: `FREEROUTING=/path/to/freerouting-2.5.0.jar ./make.sh`. The router does not give the same tracks twice. If it takes a track under the antenna, `check.py` fails the run; run it again.

## What has been checked

- KiCad's electrical check: no errors. Its design rule check: no errors, nothing unconnected.
- The schematic, `design.py` and the board carry the same 41 nets.
- Every plated pad is open in the solder mask on both faces.
- No joint of a front part lands under a header strip or under the display's socket; the screw heads on the back clear every pad; the parts on the back do not overlap; the antenna's window has no pour and only button A's two tracks.
- ProvenMetal's design check against JLCPCB's limits: pass, with one thing it did not measure, the copper's distance from the two slots between the tabs (KiCad's own check covers that, and passes). That is an estimate from the fab's published limits. JLCPCB's engineers look at the files again after an order, and they may charge for the two snap-off risers as extra designs; the quote does not.

## What has not been checked

None of this has met a real part. Before ordering, print `kit.kicad_pcb` at 1:1 and check, with the modules in hand:

- The display module's four holes: 28 × 43 mm apart, and that an M2.5 screw fits them.
- The display's socket: no taller than 5 mm. The standoffs are 6.
- The order of the display's eight pins along its socket. J1 has them BUSY to VCC from left to right, seen from the front. If it is the other way round the wires cross, and nothing else changes.
- The Click board: 57.15 mm long, its first header pin 3.81 mm from the header end, and nothing on its underside where a screw head sits.
- The slide switch: which way is on.
- The pogo pair against its drawing: each half 4.0 mm tall, the pins 1.0 mm above the body, the tails 1.75 mm long.
- The battery's plug and lead: they pass beside the lower riser, on the back.

Also untested:

- **A phone's tap through this board.** On the bench the Click board had nothing behind its antenna. Here it has a board with two button tracks and four button legs behind it, and a tray floor in front.
- **Running from a battery.** Measure the current first.

## Not drawn yet

- **The case.** `design.py` holds its numbers (`CASE`, `MAGNETS`). The lid needs a window for the glass, four holes over the screw heads, two for the buttons and one for the pogo pins. The tray needs a window for the pad half, a notch for USB, a slot for the power switch, a hole for BOOTSEL, a way to the Click board's two switches, and a thin floor over the antenna. Draw it after one board is built and measured.

## What it gives up against V1

- It is 6 mm thicker.
- No coin cell.
- No JST-SH or Qwiic sockets: J6 and J7 are rows of holes.
- The antenna is the Click board's own, about 20 mm square, where V1's loop runs round the whole board.
