"""The kit board: a Cahoots badge soldered by hand from bought modules. The single source for the
schematic, the board and the case.

A 54 x 86 mm two-layer board with nothing on it but holes. Three modules do the work the V1 board
does with small parts: a Raspberry Pi Pico 2 on its pin headers, a Waveshare 1.54" e-Paper Module
(the panel, its flex connector and its boost circuit on one board), and a MikroE SE051 Plug&Trust
Click (the secure element, its antenna and the antenna switch). The rest is two buttons, a
transistor, four resistors, a diode, a slide switch and a battery socket, all through-hole.

The pin map is V1's, so the firmware is V1's (hardware/v1/design.py, GPIO).

Front: the display module on four 6 mm standoffs with its tail edge down, two tactile switches
below it, the small parts beside and under it, and at the top end a five-pin header that carries a
riser. A riser is a strip that breaks off this same board. There are two, alike: the one above the
board carries the pin half of the magnetic pogo pair up to the lid, and the one below it carries the
pad half down to the tray floor, on two two-pin headers either side of the first.
Back: the Pico 2 lengthwise on the right with its USB socket at the bottom edge, the Click board
lengthwise on the left with its antenna at the bottom, the power switch and the battery socket at
the top right. Both modules stand 2.54 mm off the board on their header strips, so the solder
joints of the front parts and the heads of the display's screws fit under them.

Coordinates are millimetres from the board centre, x to the right, y up, as seen from the front.
KiCad's y runs down; make_pcb.py flips it.

Sources: Waveshare 1.54inch e-Paper Module outline drawing (48 x 33 mm, four holes 2.5 mm in from
the corners) and product photographs, measured 2026-12-01 (connector, glass and picture positions);
MikroE SE051 Plug&Trust Click schematic v100 and photographs (57.15 x 25.4 mm, header rows 22.86
apart, the first pin 3.81 mm from the header end, the antenna 1.9 to 22.1 mm from the other end);
Raspberry Pi Pico 2 datasheet; hardware/v1/design.py for the pogo pair. Nothing here has been
checked against a part in the hand.
"""

BOARD_W, BOARD_H, CORNER_R = 54.0, 86.0, 3.0

# ---- the Pico's pins and what each does: V1's table, unchanged ----
PICO_PINS = {
    1: "GP0", 2: "GP1", 3: "GND", 4: "GP2", 5: "GP3", 6: "GP4", 7: "GP5", 8: "GND", 9: "GP6",
    10: "GP7", 11: "GP8", 12: "GP9", 13: "GND", 14: "GP10", 15: "GP11", 16: "GP12", 17: "GP13",
    18: "GND", 19: "GP14", 20: "GP15", 21: "GP16", 22: "GP17", 23: "GND", 24: "GP18", 25: "GP19",
    26: "GP20", 27: "GP21", 28: "GND", 29: "GP22", 30: "RUN", 31: "GP26", 32: "GP27", 33: "AGND",
    34: "GP28", 35: "ADC_VREF", 36: "3V3", 37: "3V3_EN", 38: "GND", 39: "VSYS", 40: "VBUS",
}
GPIO = {
    "EPD_SCK": "GP18", "EPD_MOSI": "GP19", "EPD_CS": "GP17", "EPD_DC": "GP16",
    "EPD_RST": "GP20", "EPD_BUSY": "GP21",
    "BTN_A": "GP14", "BTN_B": "GP15",
    "UP_TX": "GP0", "UP_RX": "GP1",     # UART0, the badge above
    "DN_TX": "GP4", "DN_RX": "GP5",     # UART1, the badge below
    "I2C_SDA": "GP8", "I2C_SCL": "GP9", # I2C0: the Click board and the I2C holes
    "SE_ENA": "GP2",                    # the chip's enable: low at rest
    "SE_PWR": "GP3",                    # the base of Q1: low powers the Click board, high cuts it for a tap
}
HEADER = ["3V3", "GND", "GP6", "GP7", "GP10", "GP11", "GP12", "GP13", "GP22", "GP26"]   # the spare-pin holes J7, pin 1 to 10

def pico_pin(name):
    return next(n for n, v in PICO_PINS.items() if v == name)

# ---- where the modules sit ----
# The display module, portrait, its tail edge (the notch the flex wraps round) down, as the raw panel
# sits on V1, so the picture is the same way up. Its socket is on its back along the top edge.
DISPLAY = dict(
    center=(0.0, 4.5), w=33.0, h=48.0,
    holes=(14.0, 21.5),            # the four mounting holes, from the centre: 28 x 43 apart
    standoff=6.0,                  # the module stands this far off the board: its socket is about 5 mm tall
    board_t=1.6, glass_t=1.2,
    glass=(31.8, 37.3, 5.3),       # glass width, height, and its bottom edge above the module's bottom edge
    active=(27.6, 27.6, 13.1),     # the picture: width, height, bottom edge above the module's bottom edge
    socket=(21.0, 9.2),            # the socket and its leads on the back: width, depth from the top edge
)
DISPLAY_TOP = DISPLAY["center"][1] + DISPLAY["h"] / 2          # 28.5
DISPLAY_BOTTOM = DISPLAY["center"][1] - DISPLAY["h"] / 2       # -19.5

# The Click board, on the back, lengthwise at the left, its antenna end at the bottom.
CLICK = dict(
    x=-12.6, bottom=-42.5, w=25.4, h=57.15,
    rows=22.86, first_pin=3.81,            # header rows apart; the first pin from the header end
    antenna=(20.6, 1.9, 22.1),             # the loop: width, and from the antenna end, where it starts and stops
    switches=((5.2, 27.6, "ENA SEL"), (18.0, 27.6, "ANTENNA")),   # from the left edge and the antenna end, seen from the front
    tall=6.6,                              # header strip 2.54, board 1.6, the switches about 2.5
)
CLICK_TOP = CLICK["bottom"] + CLICK["h"]                       # 14.65
ANTENNA_RECT = (CLICK["x"] - CLICK["antenna"][0] / 2, CLICK["bottom"] + CLICK["antenna"][1],
                CLICK["x"] + CLICK["antenna"][0] / 2, CLICK["bottom"] + CLICK["antenna"][2])   # x0, y0, x1, y1
ANTENNA_CLEAR = 3.0     # no copper pour this close to the loop, on either layer

# The Pico 2, on the back, lengthwise at the right, its USB end on the bottom edge.
PICO = dict(x=14.5, usb_edge=-43.0, w=21.0, h=51.0, rows=17.78, first_pin=1.37, tall=6.3)

# The pile link. Dimensions from the maker's two drawings (Weilichuang MG005, C-8100389-5 pins and
# C-8200121-5 pads, the ones Adafruit links from product 5413), read 2026-12-01: each half is 20.08 x 4.2
# and 4.0 tall, its row of five on 2.54 down the middle of the body, tails 0.8 across and 1.75 long, a
# magnet at each end (N at one, S at the other, so the halves mate one way round). The pins stand about
# 1.0 above their body and travel 0.9, so the pair is made to close until the two bodies touch.
# So each body must end level with its face of the badge: the pin half's top with the lid's top, 9 mm
# above the board, and the pad half's face with the floor's underside, 9 mm below it. Each half stands
# on a riser: a strip of this board, broken off, on pin headers. A header's plastic is 2.54 mm; the
# strip is soldered 0.86 higher up the pins than that, on a spacer, which makes the 5.0 it needs with
# its own 1.6. The two strips are the same strip. Each has the pogo part's five holes and a row of nine
# header holes: the middle five take the upper riser's header (J2), the outer two pairs take the lower
# riser's (J3), so the two headers pass through the board side by side and the two halves sit one
# above the other. The pin row is where V1 has it.
POGO_Y = 40.0
POGO = dict(w=20.08, d=4.2, tall=4.0, pitch=2.54, pins=1.0, stroke=0.9, tail=1.75)
RISER = dict(x0=-11.5, x1=11.5, y0=35.0, y1=42.6,   # where a riser sits once fitted, above or below the board
             header_y=36.5,                         # its header row, on the riser and on the board
             outer=(-10.16, -7.62, 7.62, 10.16),    # the lower riser's four header pins: pogo pins 1, 2, 4, 5
             plastic=2.54, spacer=0.86, t=1.6,      # the header's plastic, the spacer on it, the riser's own thickness
             panel_dy=10.0,                         # how far up the risers are drawn on the panel, beyond the top edge
             panel=dict(up=-13.0, dn=13.0),         # and where across it: each strip's centre
             tabs=((-10.0, -7.0), (7.0, 10.0)),   # the two tabs on its pogo edge that hold it until it is snapped off
             bite=(0.5, 1.0))                       # the holes across each end of a tab: diameter, pitch
PILE_PINS_UP = {"1": "GND", "2": "UP_TX", "4": "UP_RX", "5": "GND"}     # pin 3 stays spare
PILE_PINS_DN = {"1": "GND", "2": "DN_RX", "4": "DN_TX", "5": "GND"}     # the pad under pin n of the badge below

def on_panel(which, x, y):
    """A point on a fitted riser, to where it is drawn on the panel: turned half round, so the edge
    that joins the board is the pogo edge, which has no holes near the tabs."""
    return (RISER["panel"][which] - x, RISER["y0"] + RISER["y1"] - y + RISER["panel_dy"])

# Magnets in the case, not in the board: 5 x 2 mm discs in the lid's top and the tray's floor. The top
# two are where V1's are. The bottom two are both right of centre: V1's bottom-left one would sit on
# the corner of the Click board's antenna, between the loop and the phone.
MAGNETS = [(-21, 39), (21, 39), (2, -39), (21, -39)]

PARTS = {}

def part(ref, symbol, footprint, value, buy, side, at, rot, pins, anchor="center", fit=True):
    """anchor: "center" puts the courtyard's centre at `at`; "pad1" puts pad 1 there.
    fit False: holes only, nothing is soldered in by the kit's instructions."""
    PARTS[ref] = dict(symbol=symbol, footprint=footprint, value=value, buy=buy, side=side, at=at, rot=rot, pins=pins,
                      anchor=anchor, fit=fit)

# ---- U1, the Pico 2 ----
pico_nets = {str(n): "GND" for n, v in PICO_PINS.items() if v in ("GND", "AGND")}
for signal, gp in GPIO.items():
    pico_nets[str(pico_pin(gp))] = signal
pico_nets[str(pico_pin("3V3"))] = "3V3"
pico_nets[str(pico_pin("VSYS"))] = "VSYS"
for gp in HEADER:
    if gp.startswith("GP"):
        pico_nets[str(pico_pin(gp))] = gp
PICO_PIN1 = (PICO["x"] - PICO["rows"] / 2, PICO["usb_edge"] + PICO["first_pin"])     # (5.61, -41.63)
part("U1", "cahoots:Pico2", "Module:RaspberryPi_Pico_Common_THT", "Raspberry Pi Pico 2 with headers",
     "Raspberry Pi Pico 2 with headers (or a Pico 2 and two 1x20 pin headers)", "back", PICO_PIN1, 0, pico_nets, anchor="pad1")

# ---- U2, the SE051 Click board: mikroBUS pin numbers, 1 to 8 down the AN side, 9 to 16 up the other ----
# 2 RST is left open, as on the bench. 3 is the chip's enable once the board's ENA SEL switch is on EN.
# 7 is the board's 3.3 V, which here is the switched rail SE_VIN: the chip, its capacitor, the power light
# and the two I2C pull-ups all hang off it, so nothing feeds the chip while Q1 has cut it.
part("U2", "cahoots:Click", "cahoots:Click_L", "MikroE SE051 Plug&Trust Click",
     "MikroE MIKROE-5392. Set its ENA SEL switch to EN and leave ANTENNA on.", "back", (CLICK["x"], CLICK["bottom"] + CLICK["h"] / 2), 0,
     {"3": "SE_ENA", "7": "SE_VIN", "8": "GND", "9": "GND", "11": "I2C_SDA", "12": "I2C_SCL"})

# ---- J1, the display's eight wires ----
# The module's own cable, cut short, soldered in from the front. The holes are in the order of the
# socket's pins as they come off the module's top edge, left to right seen from the front, so no wire
# crosses another.
part("J1", "Connector_Generic:Conn_01x08", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", "display wires",
     "the 8-wire cable that comes with the display module, cut to about 35 mm", "front", (-8.89, 32.3), 90,
     {"1": "EPD_BUSY", "2": "EPD_RST", "3": "EPD_DC", "4": "EPD_CS", "5": "EPD_SCK", "6": "EPD_MOSI", "7": "GND", "8": "3V3"}, anchor="pad1")

# ---- the pile: J2 carries the upper riser, J3 the lower ----
part("J2", "Connector_Generic:Conn_01x05", "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", "UP: riser header",
     "1x5 pin header, 2.54 mm, the ordinary kind with 2.54 mm of plastic", "front", (-5.08, RISER["header_y"]), 90, PILE_PINS_UP, anchor="pad1")
part("J3", "Connector_Generic:Conn_01x05", "cahoots:Header_2x02_split", "DN: riser headers",
     "two 1x2 pin headers, 2.54 mm, cut from an ordinary strip", "front", (RISER["outer"][0], RISER["header_y"]), 0, PILE_PINS_DN, anchor="pad1")
# The two risers, drawn above the top edge until they are snapped off. Each strip's copper is its own
# five nets: they become J2's, or J3's, when its header is soldered through it.
part("J4", "Connector_Generic:Conn_01x05", "cahoots:Pogo_MG005_1x05", "UP: magnetic pogo pins",
     "Adafruit 5413, magnetic pogo connector pair, 5 pins: the half with the pins", "front", on_panel("up", -5.08, POGO_Y), 180, {str(i): f"RISER{i}" for i in range(1, 6)}, anchor="pad1")
part("J5", "Connector_Generic:Conn_01x05", "cahoots:Holes_riser", "upper riser: J2's pins come up through the middle five",
     "no part: the pins of J2", "front", on_panel("up", -5.08, RISER["header_y"]), 180, {str(i): f"RISER{i}" for i in range(1, 6)}, anchor="pad1")
part("J9", "Connector_Generic:Conn_01x05", "cahoots:Pogo_MG005_pads", "DN: magnetic pogo pads",
     "the other half of the Adafruit 5413 pair: the half with the pads", "front", on_panel("dn", -5.08, POGO_Y), 180, {str(i): f"RISERDN{i}" for i in range(1, 6)}, anchor="pad1")
part("J10", "Connector_Generic:Conn_01x05", "cahoots:Holes_riser", "lower riser: J3's pins come down through the outer four",
     "no part: the pins of J3", "front", on_panel("dn", -5.08, RISER["header_y"]), 180, {str(i): f"RISERDN{i}" for i in range(1, 6)}, anchor="pad1")

# A pull-down on each link's RX, as on V1: on early RP2350 chips a released pin can stay high. They lie
# under the display, above the Pico's end: the strip between the Pico and the Click board is the one
# way up the board for fourteen tracks and has no room to give.
part("R3", "Device:R", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "8.2k", "8.2 kOhm 1/4 W", "front", (6.5, 13.1), 0, {"1": "UP_RX", "2": "GND"})
part("R4", "Device:R", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "8.2k", "8.2 kOhm 1/4 W", "front", (6.5, 10.0), 0, {"1": "DN_RX", "2": "GND"})

# ---- the chip's power: Q1 between 3V3 and the Click board's 3.3 V pin, as on the bench ----
# S8550, TO-92: flat face towards you, legs down, E B C from left to right; pads 1, 2, 3. It stands
# in the top left corner, where nothing is above it but the lid: beside the display it would touch
# the module's edge.
part("Q1", "Transistor_BJT:S8550", "Package_TO_SOT_THT:TO-92_Inline_Wide", "S8550", "S8550 PNP, TO-92 (legs E B C)", "front", (-16.2, 35.4), 0,
     {"1": "3V3", "2": "SE_BASE", "3": "SE_VIN"})
part("R1", "Device:R", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "1k", "1 kOhm 1/4 W", "front", (-21.5, 6.0), 90, {"1": "SE_PWR", "2": "SE_BASE"})
part("R2", "Device:R", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "100k", "100 kOhm 1/4 W", "front", (-18.3, 6.0), 90, {"1": "SE_ENA", "2": "GND"})

# ---- buttons, front, below the display ----
part("SW2", "Switch:SW_Push", "Button_Switch_THT:SW_PUSH_6mm_H8.5mm", "A: next", "6 x 6 mm tactile switch, 8.5 mm tall", "front", (-14.0, -30.0), 0, {"1": "BTN_A", "2": "GND"})
part("SW3", "Switch:SW_Push", "Button_Switch_THT:SW_PUSH_6mm_H8.5mm", "B: confirm", "6 x 6 mm tactile switch, 8.5 mm tall", "front", (14.0, -30.0), 0, {"1": "BTN_B", "2": "GND"})

# ---- power: battery socket -> switch -> Schottky -> VSYS ----
# V1 has a coin cell holder here. A CR2032 cannot run a Pico 2, a lit Click board and a display module,
# so the kit has a two-pin socket instead: a small LiPo, two or three AAA cells, or a coin cell holder
# on leads for the measurement. The diode keeps USB power out of the battery and stops a battery
# plugged in backwards from doing anything.
part("J8", "Connector_Generic:Conn_01x02", "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal", "battery", "JST S2B-PH-K-S (2-pin PH, side entry)", "back", (24.0, 31.0), 270,
     {"1": "BAT+", "2": "GND"}, anchor="pad1")
part("SW1", "Switch:SW_SPDT", "Button_Switch_THT:SW_Slide_SPDT_Angled_CK_OS102011MA1Q", "power", "C&K OS102011MA1QN1 (slide switch, right angle)", "back", (24.0, 24.0), 90,
     {"1": "BAT+", "2": "BAT_SW"}, anchor="pad1")
part("D1", "Device:D_Schottky", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", "1N5817", "1N5817 Schottky", "front", (20.0, 15.0), 90, {"1": "VSYS", "2": "BAT_SW"})

I2C_AT = (12.8, 38.8)      # top right, clear of the riser and the display, so the holes stay reachable
# ---- holes for whatever else: I2C in the Qwiic order, and the Pico's spare pins, as V1's J5 and J6 ----
part("J6", "Connector_Generic:Conn_01x04", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "I2C", "holes only", "front", I2C_AT, 90,
     {"1": "GND", "2": "3V3", "3": "I2C_SDA", "4": "I2C_SCL"}, anchor="pad1", fit=False)
part("J7", "Connector_Generic:Conn_01x10", "Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical", "spare pins", "holes only", "front", (-24.6, 39.6), 0,
     {str(i + 1): net for i, net in enumerate(HEADER)}, anchor="pad1", fit=False)

# ---- the display module's four holes, and the module itself for the drawings ----
part("DS1", None, "cahoots:Display_WS154", "Waveshare 1.54inch e-Paper Module",
     "Waveshare 1.54inch e-Paper Module, 200x200, black and white (the module on its blue board, not the bare panel)", "front", DISPLAY["center"], 0, {})

# What the silkscreen says beside each small part, where it can still be read once the part is in:
# (text, x, y, turned). The display's own notes sit under the module.
LABELS = [
    ("R1", -21.5, -0.9, 0), ("1k", -21.8, 12.8, 0), ("R2", -18.3, -0.9, 0), ("100k", -18.5, 12.8, 0),
    ("Q1 S8550", -16.2, 39.0, 0),
    ("R3", -1.6, 13.3, 0), ("R4", 1.4, 8.2, 0), ("8k2", 14.0, 13.1, 0), ("8k2", 14.0, 10.0, 0),
    ("D1 1N5817", 22.6, 12.4, 90),
]

# Where each pad must end up, checked after the board is built: (ref, pad) -> (x, y).
EXPECT = {
    ("U1", "1"): PICO_PIN1, ("U1", "20"): (PICO_PIN1[0], PICO_PIN1[1] + 48.26),
    ("U1", "40"): (PICO_PIN1[0] + PICO["rows"], PICO_PIN1[1]), ("U1", "21"): (PICO_PIN1[0] + PICO["rows"], PICO_PIN1[1] + 48.26),
    ("J1", "1"): (-8.89, 32.3), ("J1", "8"): (8.89, 32.3),
    ("J2", "1"): (-5.08, RISER["header_y"]), ("J2", "5"): (5.08, RISER["header_y"]),
    ("J3", "1"): (RISER["outer"][0], RISER["header_y"]), ("J3", "5"): (RISER["outer"][3], RISER["header_y"]),
    ("J4", "1"): on_panel("up", -5.08, POGO_Y), ("J4", "5"): on_panel("up", 5.08, POGO_Y),
    ("J5", "1"): on_panel("up", -5.08, RISER["header_y"]), ("J5", "5"): on_panel("up", 5.08, RISER["header_y"]),
    ("J9", "1"): on_panel("dn", -5.08, POGO_Y), ("J9", "5"): on_panel("dn", 5.08, POGO_Y),
    ("J10", "1"): on_panel("dn", -5.08, RISER["header_y"]), ("J10", "5"): on_panel("dn", 5.08, RISER["header_y"]),
    ("J6", "1"): I2C_AT, ("J6", "4"): (I2C_AT[0] + 7.62, I2C_AT[1]),
    ("J7", "1"): (-24.6, 39.6), ("J7", "10"): (-24.6, 39.6 - 22.86),
    ("SW1", "1"): (24.0, 24.0), ("SW1", "3"): (24.0, 20.0),
    ("J8", "1"): (24.0, 31.0), ("J8", "2"): (24.0, 33.0),
}

# Tracks drawn before the autorouter runs, locked. VSYS: the router leaves it out, so it runs from the
# Pico's pin 39 up the strip between the pin row and the board's edge, then in past the Pico's end to D1.
# Each entry is a list of ("pad", ref, number) or ("pt", layer, x, y); neighbours are joined by a track.
_vx = PICO_PIN1[0] + PICO["rows"] + 2.35
_vy = 15.0 - 5.08                              # D1's pad 1
MANUAL = {"VSYS": [("pad", "U1", "39"), ("pt", "B", _vx, PICO_PIN1[1] + 2.54), ("pt", "B", _vx, _vy), ("pad", "D1", "1")]}

# What else goes in the bag: (quantity, what, why)
HARDWARE = [
    (4, "M2.5 x 6 mm standoff, threaded through (female-female)", "the display module stands on these"),
    (4, "M2.5 x 4 mm screw, pan head", "from the back of the board into the standoffs; two of them end up under the Pico and the Click board"),
    (4, "M2.5 x 4 mm screw, low head (1.3 mm or less)", "through the display module into the standoffs; an ordinary pan head stands proud of the lid"),
    (1, "battery with a JST PH 2-pin plug, 1.8 to 5.5 V", "a flat 3.7 V LiPo no more than 4 mm thick and 35 x 20 mm lies on the back above the Click board, over two screw heads; or two or three AAA cells in a holder outside"),
    (2, "spacer, 0.86 mm thick, about 20 x 2.5 mm", "one under each riser while it is soldered, and left there: printed with the case, or cut from card"),
]

def click_pads():
    """The Click board's sixteen pins in board coordinates, seen from the front. The board is on the back
    with its parts facing away, antenna end down, so from the front it is the maker's photograph of its
    top turned upside down: the AN column on the left, AN lowest; the PWM column on the right."""
    c = CLICK; out = {}
    y_gnd = CLICK_TOP - c["first_pin"]
    for i in range(8):
        out[str(i + 1)] = (c["x"] - c["rows"] / 2, y_gnd - (7 - i) * 2.54)       # 1 AN (lowest) .. 8 GND (highest)
        out[str(16 - i)] = (c["x"] + c["rows"] / 2, y_gnd - (7 - i) * 2.54)      # 16 PWM (lowest) .. 9 GND (highest)
    return out
CLICK_NAMES = {1: "AN", 2: "RST", 3: "EN", 4: "SCK", 5: "MISO", 6: "MOSI", 7: "3V3", 8: "GND",
               9: "GND", 10: "5V", 11: "SDA", 12: "SCL", 13: "TX", 14: "RX", 15: "INT", 16: "PWM"}

def nets():
    out = {}
    for ref, p in PARTS.items():
        for pad, net in p["pins"].items():
            out.setdefault(net, []).append((ref, pad))
    return out

# ---- the case: a tray the board drops into face up, and a lid that clicks over it, as V1's ----
# Heights are from the board's top face. On the front the display's glass ends 8.8 mm up (standoff 6.0,
# module 1.6, glass 1.2) and the lid's top is 0.2 above it, so the pins on the riser (9.54 up) stand
# about half a millimetre proud. The four screws through the display module must have heads no taller
# than 1.3 mm to stay under the lid's top; an ordinary pan head is 2.0. On the back the Click board ends
# 6.6 mm down. Each pogo half's body ends 9.0 from the board (2.54, 0.86, 1.6, 4.0): level with the
# lid's top on the front, and with the underside of a 2 mm floor on the back.
SCREW_HEAD = dict(d=5.0, front_max=1.3, back_max=2.3)     # the back ones sit under the Pico and the Click board, 2.54 off the board
_front = DISPLAY["standoff"] + DISPLAY["board_t"] + DISPLAY["glass_t"]         # 8.8
CASE = dict(
    board_t=1.6, gap=0.3,
    wall=1.6, floor=2.0, lid_t=1.3,
    below=7.0,                        # under the board: the Click board on its header
    above=_front + 0.2 - 1.3,         # the lid plate's underside, a tenth above the display module's board, which it holds down; its top is 0.2 above the glass
    skirt=7.0, skirt_t=1.2, skirt_gap=0.15,
    snap_z=-3.2, snap=0.45, snap_w=8.0,
    button_hole=9.0, button_tall=8.5,
    pogo_win=(20.6, 4.7),
    usb=(PICO["x"], 12.0, 8.0),       # x of the socket, and the width and height of the notch in the bottom wall for a plug
    magnet_d=5.2, magnet_t=2.2,
    corner_r=3.0, ledge=1.2,
    glass_gap=0.4,                    # around the glass in the lid's window
    antenna_floor=0.8,                # the floor's thickness over the Click board's antenna
)

if __name__ == "__main__":
    for net, pins in sorted(nets().items()):
        print(f"{net:10s} {' '.join(f'{r}.{p}' for r, p in pins)}")
    pins_in_use = list(GPIO.values()) + [n for n in HEADER if n.startswith("GP")]
    assert len(pins_in_use) == len(set(pins_in_use)), "a Pico pin is used twice"
    import importlib.util, os
    spec = importlib.util.spec_from_file_location("v1design", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v1", "design.py"))
    v1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v1)
    assert GPIO == v1.GPIO and HEADER == v1.HEADER and PICO_PINS == v1.PICO_PINS, "the pin map is V1's: one firmware runs on both"
    assert PARTS["U2"]["pins"]["7"] == "SE_VIN" and "3V3" not in PARTS["U2"]["pins"].values(), "the Click board's 3.3 V comes through Q1 only"
    assert "3" not in PARTS["J2"]["pins"] and "3" not in PARTS["J3"]["pins"], "pogo pin 3 stays spare"
    riser_top = RISER["plastic"] + RISER["spacer"] + RISER["t"]
    tips = riser_top + POGO["tall"] + POGO["pins"]
    lid_top = CASE["above"] + CASE["lid_t"]
    print(f"front: glass {_front:.1f} up, lid top {lid_top:.1f}, pogo tips {tips:.2f}: {tips - lid_top:.2f} proud")
    pads, under = riser_top + POGO["tall"], CASE["below"] + CASE["floor"]
    print(f"back: pads {pads:.2f} down, floor's underside {under:.2f}: {under - pads:.2f} inside it")
    assert abs(pads - under) < 0.05 and abs(riser_top + POGO["tall"] - lid_top) < 0.05, "each pogo body ends level with its face, so the pair closes"
    assert RISER["t"] < POGO["tail"], "the pogo tails must come through the riser to be soldered"
    print(f"badge thickness {CASE['floor'] + CASE['below'] + CASE['board_t'] + lid_top:.1f} mm")
    print(len(PARTS), "parts,", len(nets()), "nets")
