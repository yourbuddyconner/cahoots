"""Build kit.kicad_sch from design.py. Plain python3.

Every part is a block with a net label on each pin it uses; labels with the same name are one
net. The net names are the table the board is built from, and check.py proves the schematic
KiCad reads back matches it. The drawing helpers are V1's (hardware/v1/make_sch.py)."""
import math
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

SYM_DIR = "/Applications/KiCad.app/Contents/SharedSupport/symbols"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit.kicad_sch")
ROOT = "8e3d2c5a-0000-4000-8000-0000000c0b17"
G = 2.54  # the grid

# ---------- s-expressions ----------
def parse(text):
    tok = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', text)
    pos = 0
    def rd():
        nonlocal pos
        t = tok[pos]; pos += 1
        if t == "(":
            out = []
            while tok[pos] != ")":
                out.append(rd())
            pos += 1
            return out
        return t
    return rd()

def dump(node, ind=0):
    if isinstance(node, str):
        return node
    if all(isinstance(x, str) for x in node) and len(node) <= 8:
        return "(" + " ".join(node) + ")"
    parts = ["(" + dump(node[0])]
    for x in node[1:]:
        if isinstance(x, str):
            parts[-1] += " " + x
        else:
            parts.append("\n" + "  " * (ind + 1) + dump(x, ind + 1))
    return "".join(parts) + ")"

def q(s):
    return '"' + str(s).replace('"', '\\"') + '"'

def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]

# ---------- symbols ----------
_libcache = {}
def lib_symbol(lib, name):
    if lib == "cahoots":
        return {"Pico2": pico_symbol, "Click": click_symbol}[name]()
    if lib not in _libcache:
        _libcache[lib] = parse(open(os.path.join(SYM_DIR, lib + ".kicad_sym")).read())
    syms = {s[1].strip('"'): s for s in find(_libcache[lib], "symbol")}
    s = syms[name]
    ext = find(s, "extends")
    if ext:
        parent = syms[ext[0][1].strip('"')]
        body = [x for x in parent if not (isinstance(x, list) and x and x[0] == "property")]
        props = {p[1]: p for p in find(parent, "property")}
        for p in find(s, "property"):
            props[p[1]] = p
        s = rename_units(body[:2] + list(props.values()) + body[2:], ext[0][1].strip('"'), name)
    s = list(s)
    s[1] = q(f"{lib}:{name}")
    return s

def rename_units(node, old, new):
    if isinstance(node, str):
        return node
    out = [rename_units(x, old, new) for x in node]
    if out and out[0] == "symbol" and len(out) > 1 and isinstance(out[1], str) and out[1].startswith(f'"{old}_'):
        out[1] = '"' + new + out[1][1 + len(old):]
    return out

def pico_symbol():
    pins = []
    for n in range(1, 41):
        name = D.PICO_PINS[n]
        kind = "power_out" if name == "3V3" else "power_in" if name in ("GND", "AGND", "VSYS", "VBUS") else "bidirectional"
        if n <= 20:
            x, y, ang = -17.78, 24.13 - (n - 1) * G, 0
        else:
            x, y, ang = 17.78, 24.13 - (40 - n) * G, 180
        pins.append(parse(f'(pin {kind} line (at {x} {y} {ang}) (length 5.08) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{n}" (effects (font (size 1.27 1.27)))))'))
    body = parse('(symbol "Pico2_1_1" (rectangle (start -12.7 27.94) (end 12.7 -27.94) (stroke (width 0.254) (type default)) (fill (type background))))')
    body += pins
    sym = parse('(symbol "cahoots:Pico2" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
                ' (property "Reference" "U" (at 0 30 0) (effects (font (size 1.27 1.27))))'
                ' (property "Value" "Pico2" (at 0 -30 0) (effects (font (size 1.27 1.27))))'
                ' (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
                ' (property "Datasheet" "https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)))')
    sym.append(body)
    return sym

def click_symbol():
    """The Click board as a box in the mikroBUS order: pins 1-8 down the left, 9-16 up the right."""
    pins = []
    for n in range(1, 17):
        name = D.CLICK_NAMES[n]
        if n <= 8:
            x, y, ang = -15.24, 8.89 - (n - 1) * G, 0
        else:
            x, y, ang = 15.24, 8.89 - (16 - n) * G, 180
        pins.append(parse(f'(pin passive line (at {x} {y} {ang}) (length 5.08) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{n}" (effects (font (size 1.27 1.27)))))'))
    body = parse('(symbol "Click_1_1" (rectangle (start -10.16 12.7) (end 10.16 -12.7) (stroke (width 0.254) (type default)) (fill (type background))))')
    body += pins
    sym = parse('(symbol "cahoots:Click" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
                ' (property "Reference" "U" (at 0 15 0) (effects (font (size 1.27 1.27))))'
                ' (property "Value" "Click" (at 0 -15 0) (effects (font (size 1.27 1.27))))'
                ' (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
                ' (property "Datasheet" "https://www.mikroe.com/se051-plugtrust-click" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)))')
    sym.append(body)
    return sym

def pin_positions(sym):
    out = {}
    for unit in find(sym, "symbol"):
        for pin in find(unit, "pin"):
            at = find(pin, "at")[0]
            num = find(pin, "number")[0][1].strip('"')
            out[num] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0)
    return out

# ---------- drawing primitives ----------
items = []
lib_symbols = {}

def uid():
    return str(uuid.uuid4())

def wire(a, b):
    items.append(f'(wire (pts (xy {a[0]:.2f} {a[1]:.2f}) (xy {b[0]:.2f} {b[1]:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')

def route(*pts):
    for a, b in zip(pts, pts[1:]):
        wire(a, b)

def junction(p):
    items.append(f'(junction (at {p[0]:.2f} {p[1]:.2f}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')

def label(net, p, angle):
    """A global label at p. angle 0: text runs right of p; 180: left; 270: up; 90: down."""
    just = "left" if angle in (0, 270) else "right"
    items.append(f'(global_label {q(net)} (shape input) (at {p[0]:.2f} {p[1]:.2f} {angle}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uid()}") '
                 f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {p[0]:.2f} {p[1]:.2f} 0) (effects (font (size 1.27 1.27)) hide)))')

def netname(net, p):
    items.append(f'(label {q(net)} (at {p[0]:.2f} {p[1]:.2f} 0) (fields_autoplaced yes) (effects (font (size 1.0 1.0)) (justify left bottom)) (uuid "{uid()}"))')

def text(t, x, y, size=1.5):
    items.append(f'(text {q(t)} (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid "{uid()}"))')

def no_connect(p):
    items.append(f'(no_connect (at {p[0]:.2f} {p[1]:.2f}) (uuid "{uid()}"))')

def place(ref, x, y, rot=0, mirror=None, ref_at=None, val_at=None):
    """Put a part at (x, y) with rotation rot (degrees, counter-clockwise in symbol space).
    Returns pin number -> sheet point and its free direction in degrees (0 right, 90 up, ...)."""
    p = D.PARTS[ref]
    lib, name = p["symbol"].split(":")
    sym = lib_symbol(lib, name)
    lib_symbols[p["symbol"]] = sym
    pins = pin_positions(sym)
    rx, ry = (ref_at or (3.0, -2.5))
    vx, vy = (val_at or (3.0, 0.5))
    mir = f" (mirror {mirror})" if mirror else ""
    props = [
        f'(property "Reference" {q(ref)} (at {x + rx:.2f} {y + ry:.2f} { {0: 0, 90: 270, 180: 0, 270: 90}[rot] }) (effects (font (size 1.27 1.27)) (justify left)))',
        f'(property "Value" {q(p["value"])} (at {x + vx:.2f} {y + vy:.2f} { {0: 0, 90: 270, 180: 0, 270: 90}[rot] }) (effects (font (size 1.27 1.27)) (justify left)))',
        f'(property "Footprint" {q(p["footprint"])} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        f'(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        f'(property "Buy" {q(p["buy"])} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
    ]
    pin_uuids = " ".join(f'(pin "{n}" (uuid "{uid()}"))' for n in pins)
    items.append(f'(symbol (lib_id {q(p["symbol"])}) (at {x:.2f} {y:.2f} {rot}){mir} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}") '
                 + " ".join(props) + f' {pin_uuids} (instances (project "kit" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))')
    out = {}
    a = math.radians(rot)
    for num, (px, py, ang) in pins.items():
        sx, sy = px, py
        if mirror == "x":
            sy = -sy
        if mirror == "y":
            sx = -sx
        rx_, ry_ = sx * math.cos(a) - sy * math.sin(a), sx * math.sin(a) + sy * math.cos(a)
        free = (ang + 180 + rot) % 360
        if mirror == "y":
            free = (180 - free) % 360
        if mirror == "x":
            free = (-free) % 360
        out[num] = ((x + rx_, y - ry_), round(free) % 360)
    return out

def stub(p, free, net, length=G):
    """A short wire out of a pin in its free direction, ending in a label."""
    dx, dy = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}[free]
    e = (p[0] + length * dx, p[1] + length * dy)
    wire(p, e)
    label(net, e, {0: 0, 180: 180, 90: 270, 270: 90}[free])
    return e

def labelled_block(ref, x, y, ref_at, val_at):
    pins = place(ref, x, y, ref_at=ref_at, val_at=val_at)
    nets = D.PARTS[ref]["pins"]
    for num, (p, free) in pins.items():
        if num in nets:
            stub(p, free, nets[num])
        else:
            no_connect(p)

def power(kind, p, up=True):
    """A power symbol (GND below a point, +3V3 above) wired to p."""
    name = "GND" if kind == "GND" else "+3V3"
    sym = lib_symbol("power", name); lib_symbols["power:" + name] = sym
    pins = pin_positions(sym)
    (px, py, ang) = pins["1"]
    # the symbol's pin sits at (0,0); GND hangs below its point, +3V3 stands above
    y = p[1] + (G if kind == "GND" else -G)
    x = p[0]
    ref = f"#PWR_{len(items)}"
    items.append(f'(symbol (lib_id {q("power:" + name)}) (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}") '
                 f'(property "Reference" {q(ref)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide)) (property "Value" {q(name)} (at {x:.2f} {y + (3 if kind == "GND" else -3):.2f} 0) (effects (font (size 1.27 1.27)))) '
                 f'(property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide)) (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide)) '
                 f'(pin "1" (uuid "{uid()}")) (instances (project "kit" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))')
    wire(p, (x, y))

def pwr_flag(p):
    sym = lib_symbol("power", "PWR_FLAG"); lib_symbols["power:PWR_FLAG"] = sym
    x, y = p[0], p[1] - G
    ref = f"#FLG_{len(items)}"
    items.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}") '
                 f'(property "Reference" {q(ref)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide)) (property "Value" "PWR_FLAG" (at {x:.2f} {y - 4:.2f} 0) (effects (font (size 1.0 1.0)))) '
                 f'(property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide)) (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide)) '
                 f'(pin "1" (uuid "{uid()}")) (instances (project "kit" (path "/{ROOT}" (reference {q(ref)}) (unit 1)))))')
    wire(p, (x, y))

# ---------- the sheet ----------
def stubbed(ref, x, y, rot=0, mirror=None, ref_at=None, val_at=None):
    """Place a part; every pin gets a ground symbol, a labelled stub, or a no-connect mark."""
    pins = place(ref, x, y, rot=rot, mirror=mirror, ref_at=ref_at, val_at=val_at)
    nets = D.PARTS[ref]["pins"]
    for num, (p, free) in pins.items():
        net = nets.get(num)
        if net == "GND" and free in (90, 270):
            power("GND", p) if free == 270 else stub(p, free, net)
        elif net:
            stub(p, free, net)
        else:
            no_connect(p)
    return pins

text("Pico 2 on its headers. Module pin numbers outside, GPx inside. The pin map is V1's.", 25.4, 45, 1.3)
labelled_block("U1", 55.88, 91.44, ref_at=(-6, -32), val_at=(-12, 32))

text("SE051 Click board, mikroBUS pins. Its 3.3 V pin is the switched rail SE_VIN. RST stays open.", 104.14, 45, 1.3)
text("Its ENA SEL switch goes to EN, so pin 3 is the chip's enable.", 104.14, 48.8, 1.3)
labelled_block("U2", 134.62, 68.58, ref_at=(-6, -17), val_at=(-12, 17))

text("The chip's power: GP3 low turns Q1 on and powers the Click board; high cuts it, so a phone's field starts the chip.", 104.14, 99.06, 1.3)
stubbed("Q1", 127.0, 119.38, ref_at=(5, -2), val_at=(5, 1.5))
stubbed("R1", 152.4, 119.38, ref_at=(2, -1.5), val_at=(2, 1.5))
stubbed("R2", 172.72, 119.38, ref_at=(2, -1.5), val_at=(2, 1.5))

text("Display module: its eight wires, in the order of its socket.", 205.74, 45, 1.3)
labelled_block("J1", 226.06, 68.58, ref_at=(4, -14), val_at=(4, 14))

text("Power: battery socket, switch, Schottky into VSYS. USB powers the Pico by itself.", 25.4, 149.86, 1.3)
labelled_block("J8", 35.56, 167.64, ref_at=(4, -6), val_at=(4, 6))
sw1 = stubbed("SW1", 68.58, 165.1, mirror="y", ref_at=(-3, -5), val_at=(-3, 5))
d1 = stubbed("D1", 99.06, 165.1, rot=180, ref_at=(-3, -3), val_at=(-3, 3.5))
flag = (119.38, 170.18); pwr_flag(flag); power("GND", flag)
vs = (132.08, 167.64); pwr_flag(vs); wire(vs, (vs[0], vs[1] + G)); label("VSYS", (vs[0], vs[1] + G), 90)

text("Buttons to ground. A next, B confirm.", 152.4, 149.86, 1.3)
for i, (ref, net) in enumerate([("SW2", "BTN_A"), ("SW3", "BTN_B")]):
    s_ = place(ref, 165.1 + i * 30.48, 165.1, ref_at=(-6, -4), val_at=(-6, 4))
    a, b = s_["1"][0], s_["2"][0]
    route(a, (a[0] - G, a[1])); label(net, (a[0] - G, a[1]), 180)
    power("GND", b)

text("Pile links. Two risers, the same strip twice. Upper: header J2 through the strip's holes J5, pogo pin half J4. Lower: headers J3 through J10, pogo pad half J9.", 25.4, 195.58, 1.3)
text("So RISERn is J2's pin n, and RISERDNn is J3's pin n, once the headers are soldered: 1 and 5 GND, 2 and 4 the two data lines.", 25.4, 199.4, 1.3)
for i, ref in enumerate(("J2", "J5", "J4", "J3")):
    labelled_block(ref, 35.56 + i * 38.1, 218.44, ref_at=(4, -9), val_at=(4, 9))
for i, ref in enumerate(("J10", "J9")):
    labelled_block(ref, 73.66 + i * 38.1, 243.84, ref_at=(4, -9), val_at=(4, 9))
for i, ref in enumerate(("R3", "R4")):
    stubbed(ref, 190.5 + i * 20.32, 218.44, ref_at=(2, -1.5), val_at=(2, 1.5))

text("Holes for whatever else: I2C0 in the Qwiic order, and the Pico's spare pins.", 236.22, 149.86, 1.3)
labelled_block("J6", 246.38, 167.64, ref_at=(4, -8), val_at=(4, 8))
labelled_block("J7", 246.38, 213.36, ref_at=(4, -15), val_at=(4, 15))

text("Cahoots badge, the kit board: a board with holes for bought modules, soldered by hand. 54 x 86 mm, two layers. Labels with the same name are one net.", 25.4, 262, 1.5)
text("design.py is the source; make_sch.py and make_pcb.py draw it; check.py confirms the schematic, the table and the board agree.", 25.4, 266.4, 1.5)

lib_block = "(lib_symbols\n" + "\n".join(dump(s, 1) for s in lib_symbols.values()) + "\n)"
sheet = f"""(kicad_sch (version 20231120) (generator "cahoots_make_sch") (generator_version "2")
  (uuid "{ROOT}")
  (paper "A3")
  (title_block (title "Cahoots badge, the kit board") (date "2026-12-01") (rev "A") (company "cahoots.network"))
  {lib_block}
  {chr(10).join("  " + i for i in items if i)}
  (sheet_instances (path "/" (page "1")))
)
"""
open(OUT, "w").write(sheet)
print("wrote", OUT)
