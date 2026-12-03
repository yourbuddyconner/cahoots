"""Cross-check the kit board. Run with KiCad's Python.
1. The nets in design.py, in the schematic KiCad exports, and on the board must agree.
2. What KiCad's own checks cannot see, because parts sit under the three modules on purpose:
   nothing soldered under a module may stand where the module's header strips or parts are,
   the parts on the back may not overlap, and the antenna's window in the copper must be open."""
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D

CLI = "/Applications/KiCad.app/Contents/MacOS/kicad-cli"
xml_path = os.path.join(tempfile.mkdtemp(prefix="cahoots-kit-"), "kit-netlist.xml")
subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadxml", "-o", xml_path, os.path.join(HERE, "kit.kicad_sch")], check=True, capture_output=True)
sch = {}
for net in ET.parse(xml_path).getroot().iter("net"):
    name = net.get("name").lstrip("/")
    if not name.startswith("unconnected-"):
        sch[name] = frozenset((n.get("ref"), n.get("pin")) for n in net.findall("node"))
design = {n: frozenset(p) for n, p in D.nets().items()}

board = pcbnew.LoadBoard(os.path.join(HERE, "kit.kicad_pcb"))
def XY(v):
    return (pcbnew.ToMM(v.x) - 100.0, 100.0 - pcbnew.ToMM(v.y))
brd, pads = {}, {}
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNumber():
            pads[(fp.GetReference(), pad.GetNumber(), len(pads))] = (XY(pad.GetPosition()), pcbnew.ToMM(max(pad.GetSize().x, pad.GetSize().y)) / 2)
        if pad.GetNetname():
            brd.setdefault(pad.GetNetname(), set()).add((fp.GetReference(), pad.GetNumber()))
brd = {n: frozenset(p) for n, p in brd.items()}

def compare(a_name, a, b_name, b):
    ok = True
    for net in sorted(set(a) | set(b)):
        if a.get(net) != b.get(net):
            ok = False
            print(f"  {net}: {a_name} {sorted(a.get(net, []))} vs {b_name} {sorted(b.get(net, []))}")
    return ok

ok = True
r = compare("sch", sch, "design", design); ok &= r; print("schematic vs design:", "match" if r else "DIFFER")
r = compare("board", brd, "design", design); ok &= r; print("board vs design:    ", "match" if r else "DIFFER")

# every pad that takes solder is open in the mask on both faces (a pad saved without its mask layers
# comes back from the fab painted over)
covered = [f"{fp.GetReference()}.{pad.GetNumber()}" for fp in board.GetFootprints() for pad in fp.Pads()
           if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and not (pad.IsOnLayer(pcbnew.F_Mask) and pad.IsOnLayer(pcbnew.B_Mask))]
print("solder mask:        ", "open over every plated pad" if not covered else f"COVERS {len(covered)} pads: {' '.join(covered[:12])}")
ok &= not covered

# ---- the stack ----
def hits(pt, radius, rect):
    (x, y), (x0, y0, x1, y1) = pt, rect
    return x0 - radius < x < x1 + radius and y0 - radius < y < y1 + radius
problems = []
c, p = D.CLICK, D.PICO
strip = 1.27 + 0.2     # half a header strip's plastic, and room for a soldering iron's fillet
click_pins = D.click_pads()
ys = [y for _, y in click_pins.values()]
strips = {"U2": [(c["x"] + s * c["rows"] / 2 - strip, min(ys) - strip, c["x"] + s * c["rows"] / 2 + strip, max(ys) + strip) for s in (-1, 1)],
          "U1": [(p["x"] + s * p["rows"] / 2 - strip, D.PICO_PIN1[1] - strip, p["x"] + s * p["rows"] / 2 + strip, D.PICO_PIN1[1] + 48.26 + strip) for s in (-1, 1)]}
front_tht = [ref for ref, q in D.PARTS.items() if q["side"] == "front" and q["symbol"]]
for (ref, num, _), (pt, radius) in pads.items():
    if ref in front_tht:
        for mod, rects in strips.items():
            for rect in rects:
                if hits(pt, radius, rect):
                    problems.append(f"{ref}.{num} at ({pt[0]:.2f}, {pt[1]:.2f}) is soldered where {mod}'s header strip sits")
# the display's socket hangs 5 mm down from the module, a millimetre off the board: nothing may be soldered under it
d = D.DISPLAY; sw, sd = d["socket"]
socket = (d["center"][0] - sw / 2, D.DISPLAY_TOP - sd, d["center"][0] + sw / 2, D.DISPLAY_TOP)
for (ref, num, _), (pt, radius) in pads.items():
    if hits(pt, radius, socket) and ref != "DS1":
        problems.append(f"{ref}.{num} at ({pt[0]:.2f}, {pt[1]:.2f}) is under the display's socket")
# the standoffs' screw heads on the back: clear of every pad and of the two modules' strips
hx, hy = d["holes"]; head = D.SCREW_HEAD["d"] / 2
for sx in (-1, 1):
    for sy in (-1, 1):
        h = (d["center"][0] + sx * hx, d["center"][1] + sy * hy)
        for (ref, num, _), (pt, radius) in pads.items():
            if ref != "DS1" and ((pt[0] - h[0]) ** 2 + (pt[1] - h[1]) ** 2) ** 0.5 < head + radius + 0.2:
                problems.append(f"{ref}.{num} is under the screw head at ({h[0]:.1f}, {h[1]:.1f})")
        for mod, rects in strips.items():
            for rect in rects:
                if hits(h, head, rect):
                    problems.append(f"the screw head at ({h[0]:.1f}, {h[1]:.1f}) meets {mod}'s header strip")
# bodies on the back
def body(ref):
    fp = next(f for f in board.GetFootprints() if f.GetReference() == ref)
    bb = fp.GetCourtyard(pcbnew.B_CrtYd).BBox()
    (x0, y1), (x1, y0) = XY(bb.GetOrigin()), XY(bb.GetEnd())
    return (x0, y0, x1, y1)
bodies = {"U1": (p["x"] - p["w"] / 2, p["usb_edge"], p["x"] + p["w"] / 2, p["usb_edge"] + p["h"]),
          "U2": (c["x"] - c["w"] / 2, c["bottom"], c["x"] + c["w"] / 2, D.CLICK_TOP),
          "SW1": body("SW1"), "J8": body("J8"),
          "the lower riser": (D.RISER["x0"], D.RISER["y0"], D.RISER["x1"], D.RISER["y1"])}
names = sorted(bodies)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        A, B = bodies[a], bodies[b]
        if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
            problems.append(f"{a} and {b} overlap on the back")
for ref, (x0, y0, x1, y1) in bodies.items():
    if ref in ("U1", "U2") and (x0 < -D.BOARD_W / 2 or x1 > D.BOARD_W / 2 or y0 < -D.BOARD_H / 2 or y1 > D.BOARD_H / 2):
        problems.append(f"{ref} hangs over the board's edge")
# the antenna's window: no filled copper inside the loop's rectangle on either layer
ax0, ay0, ax1, ay1 = D.ANTENNA_RECT
window = pcbnew.BOX2I(pcbnew.VECTOR2I_MM(100 + ax0, 100 - ay1), pcbnew.VECTOR2I_MM(ax1 - ax0, ay1 - ay0))
for z in board.Zones():
    if z.GetIsRuleArea():
        continue
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(layer):
            poly = z.GetFilledPolysList(layer)
            for i in range(poly.OutlineCount()):
                if poly.Outline(i).BBox().Intersects(window):
                    o = poly.Outline(i)
                    inside = sum(1 for k in range(o.PointCount()) if window.Contains(o.CPoint(k)))
                    if inside:
                        problems.append(f"the ground pour on {board.GetLayerName(layer)} reaches into the antenna's window ({inside} points)")
tracks_in = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and window.Contains(t.GetStart()) and window.Contains(t.GetEnd())]
nets_in = sorted({t.GetNetname() for t in board.GetTracks() if window.Contains(t.GetStart()) or window.Contains(t.GetEnd())})
print("tracks under the antenna:", ", ".join(nets_in) or "none")
if set(nets_in) - {"BTN_A", "GND"}:
    problems.append("a track other than button A's two runs under the antenna")
# no via under a label
for d in board.GetDrawings():
    if d.GetClass() == "PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        bb = d.GetBoundingBox()
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA" and bb.Contains(t.GetPosition()):
                problems.append(f"a via is drilled through the label '{d.GetText()}'")
for line in problems:
    print("  " + line)
print("the stack:          ", "clear" if not problems else "PROBLEMS")
sys.exit(0 if ok and not problems else 1)
