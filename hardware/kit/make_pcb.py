"""Build kit.kicad_pcb from design.py. Run with KiCad's own Python, which has pcbnew:
/Applications/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 make_pcb.py
Placement comes from design.py; routing is done afterwards (make.sh)."""
import os
import sys

import pcbnew
from pcbnew import VECTOR2I, VECTOR2I_MM as MM

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D

FP_DIR = "/Applications/KiCad.app/Contents/SharedSupport/footprints"
OUT = os.path.join(HERE, "kit.kicad_pcb")

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)

def P(x, y):
    """Design coordinates (mm, y up, origin at board centre) to KiCad (y down, origin at 100,100)."""
    return MM(100.0 + x, 100.0 - y)

def XY(v):
    """KiCad position back to design coordinates."""
    return (pcbnew.ToMM(v.x) - 100.0, 100.0 - pcbnew.ToMM(v.y))

nets = {}
for name in D.nets():
    n = pcbnew.NETINFO_ITEM(board, name)
    board.Add(n)
    nets[name] = n

def lset(*layers):
    ls = pcbnew.LSET()
    for l in layers:
        ls.addLayer(l)
    return ls

def all_cu():
    """Every copper layer and both mask layers: a through-hole pad, open in the mask on both faces.
    Built layer by layer. LSET.AllCuMask() hands back KiCad's own shared set, and adding the mask
    layers to that makes the file writer drop the mask from every through-hole pad on the board."""
    ls = pcbnew.LSET()
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask):
        ls.addLayer(layer)
    return ls

def fp_rect(fp, layer, x0, y0, x1, y1, w=0.1):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_RECT); s.SetLayer(layer)
    s.SetStart(MM(x0, y0)); s.SetEnd(MM(x1, y1)); s.SetWidth(pcbnew.FromMM(w)); fp.Add(s)

def fp_circle(fp, layer, x, y, r, w=0.12):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetLayer(layer)
    s.SetStart(MM(x, y)); s.SetEnd(MM(x + r, y)); s.SetWidth(pcbnew.FromMM(w)); fp.Add(s)

def th_pad(fp, num, x, y, size, drill, shape=pcbnew.PAD_SHAPE_CIRCLE):
    pad = pcbnew.PAD(fp); pad.SetNumber(num); pad.SetShape(shape); pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetSize(MM(size, size)); pad.SetDrillSize(MM(drill, drill)); pad.SetLayerSet(all_cu())
    pad.SetPosition(MM(x, y)); fp.Add(pad)
    return pad

def npth(fp, x, y, d):
    pad = pcbnew.PAD(fp); pad.SetNumber(""); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    pad.SetSize(MM(d, d)); pad.SetDrillSize(MM(d, d)); pad.SetLayerSet(all_cu()); pad.SetPosition(MM(x, y)); fp.Add(pad)

def model(fp, path, **kw):
    m = pcbnew.FP_3DMODEL(); m.m_Filename = path
    for k, v in kw.items():
        if k == "z": m.m_Offset.z = v
        if k == "rx": m.m_Rotation.x = v
    fp.Models().push_back(m)

def pogo_outline(fp, fab):
    """A pogo half's body on a riser. On the silkscreen it is three sides only: the fourth runs along the
    strip's edge, where the tabs' holes are. No courtyard, for the same reason."""
    x0, x1, y0, y1 = 5.08 - 10.04, 5.08 + 10.04, -D.POGO["d"] / 2, D.POGO["d"] / 2
    fp_rect(fp, fab, x0, y0, x1, y1, 0.05)
    for layer in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        for (ax, ay, bx, by) in ((x0, y0 + 0.9, x0, y1), (x0, y1, x1, y1), (x1, y1, x1, y0 + 0.9)):
            s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
            s.SetStart(MM(ax, ay)); s.SetEnd(MM(bx, by)); s.SetWidth(pcbnew.FromMM(0.15)); fp.Add(s)

def custom_footprint(name):
    """Footprints the libraries lack. Local coordinates are KiCad's: y points down."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("cahoots", name))
    if name == "Pogo_MG005_1x05":
        # Weilichuang MG005 straight pin half: five 1.0 mm holes on 2.54, origin at pin 1, the row down the
        # middle of the body
        for i in range(5):
            th_pad(fp, str(i + 1), i * 2.54, 0, 2.0, 1.0, pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        # the outline is on both faces: the two risers are one strip, and the part goes on top of one
        # and underneath the other
        pogo_outline(fp, pcbnew.F_Fab)
        model(fp, "${KIPRJMOD}/../v1/models/pogo_pins.wrl")
        fp.Models()[0].m_Offset.x = 5.08
    elif name == "Pogo_MG005_pads":
        # the pad half: the same holes and outline, the part on the strip's other face
        for i in range(5):
            th_pad(fp, str(i + 1), i * 2.54, 0, 2.0, 1.0, pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        pogo_outline(fp, pcbnew.B_Fab)
        model(fp, "${KIPRJMOD}/../v1/models/pogo_pads.wrl", rx=180.0, z=-D.CASE["board_t"])
        fp.Models()[0].m_Offset.x = 5.08
    elif name == "Holes_riser":
        # a riser's header row: the middle five holes, then the outer four, which share pogo pins 1, 2, 4, 5
        # (pcbnew lists a footprint's pads newest first, and the placement goes by the first pad 1 it
        # finds: the outer four are added first so that the middle five are the ones found)
        for num, x in zip(("1", "2", "4", "5"), D.RISER["outer"]):
            th_pad(fp, num, x + 5.08, 0, 1.7, 1.0, pcbnew.PAD_SHAPE_CIRCLE)
        for i in range(5):
            th_pad(fp, str(i + 1), i * 2.54, 0, 1.7, 1.0, pcbnew.PAD_SHAPE_CIRCLE)
    elif name == "Header_2x02_split":
        # the lower riser's two two-pin headers on the board, either side of J2: origin at pin 1
        x1 = D.RISER["outer"][0]
        for num, x in zip(("1", "2", "4", "5"), D.RISER["outer"]):
            th_pad(fp, num, x - x1, 0, 1.7, 1.0, pcbnew.PAD_SHAPE_RECT if num == "1" else pcbnew.PAD_SHAPE_CIRCLE)
        for a, b in ((0, 1), (2, 3)):
            fp_rect(fp, pcbnew.B_SilkS, D.RISER["outer"][a] - x1 - 1.33, -1.33, D.RISER["outer"][b] - x1 + 1.33, 1.33, 0.12)
            fp_rect(fp, pcbnew.B_Fab, D.RISER["outer"][a] - x1 - 1.27, -1.27, D.RISER["outer"][b] - x1 + 1.27, 1.27)
    elif name == "Click_L":
        # The MikroE Click board, size L, drawn where it sits: on the back, parts away from the board. The
        # footprint is not flipped: its pads are placed straight from design.click_pads(), which is the view
        # from the front, and its drawing goes on the back layers. Origin: the Click board's centre.
        c = D.CLICK; cx, cy = c["x"], c["bottom"] + c["h"] / 2
        for num, (x, y) in D.click_pads().items():
            th_pad(fp, num, x - cx, -(y - cy), 1.6, 1.0, pcbnew.PAD_SHAPE_RECT if num == "1" else pcbnew.PAD_SHAPE_CIRCLE)
        hw, hh = c["w"] / 2, c["h"] / 2
        for layer, w in ((pcbnew.B_Fab, 0.1), (pcbnew.B_SilkS, 0.15)):
            fp_rect(fp, layer, -hw, -hh, hw, hh, w)
        # the courtyard is the two header strips, not the whole board: parts on the front put their joints
        # under the Click board, between the strips, and that is meant
        y_top = -(D.CLICK_TOP - c["first_pin"] - cy) - 1.27
        for sx in (-1, 1):
            fp_rect(fp, pcbnew.B_CrtYd, sx * c["rows"] / 2 - 1.27, y_top, sx * c["rows"] / 2 + 1.27, y_top + 8 * 2.54, 0.05)
        # the antenna, on the back silkscreen, so the builder sees which end is which
        ax0, ay0, ax1, ay1 = D.ANTENNA_RECT
        for k in range(3):
            fp_rect(fp, pcbnew.B_SilkS, ax0 - cx + k * 1.2, -(ay1 - cy) + k * 1.2, ax1 - cx - k * 1.2, -(ay0 - cy) - k * 1.2, 0.15)
        for (sx, sy, _name) in c["switches"]:
            x, y = -hw + sx, -(c["bottom"] + sy - cy)
            fp_rect(fp, pcbnew.B_Fab, x - 3.2, y - 1.6, x + 3.2, y + 1.6)
        model(fp, "${KIPRJMOD}/models/click.wrl")
    elif name == "Display_WS154":
        # The Waveshare module: four holes for its standoffs, its outline, its glass and its socket. No
        # courtyard: parts sit under it, between the standoffs.
        d = D.DISPLAY; hw, hh = d["w"] / 2, d["h"] / 2; hx, hy = d["holes"]
        for sx in (-1, 1):
            for sy in (-1, 1):
                npth(fp, sx * hx, sy * hy, 2.7)
                fp_circle(fp, pcbnew.F_SilkS, sx * hx, sy * hy, 2.9)
                fp_circle(fp, pcbnew.B_SilkS, sx * hx, sy * hy, 2.9)
        fp_rect(fp, pcbnew.F_Fab, -hw, -hh, hw, hh)
        gw, gh, g0 = d["glass"]; fp_rect(fp, pcbnew.F_Fab, -gw / 2, hh - g0 - gh, gw / 2, hh - g0)
        aw, ah, a0 = d["active"]; fp_rect(fp, pcbnew.F_Fab, -aw / 2, hh - a0 - ah, aw / 2, hh - a0)
        sw, sd = d["socket"]; fp_rect(fp, pcbnew.F_Fab, -sw / 2, -hh, sw / 2, -hh + sd)
        # corner marks of the outline on the silkscreen, clear of the standoff rings
        L = 4.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                for (ax, ay, bx, by) in ((sx * hw, sy * hh, sx * (hw - L), sy * hh), (sx * hw, sy * hh, sx * hw, sy * (hh - L))):
                    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS)
                    s.SetStart(MM(ax, ay)); s.SetEnd(MM(bx, by)); s.SetWidth(pcbnew.FromMM(0.15)); fp.Add(s)
        model(fp, "${KIPRJMOD}/models/display.wrl")
    elif name == "MouseBite":
        d, pitch = D.RISER["bite"]
        for k in (-1, 0, 1):
            npth(fp, k * pitch, 0, d)
    return fp

def load_footprint(spec):
    lib, name = spec.split(":")
    if lib == "cahoots":
        return custom_footprint(name)
    fp = pcbnew.FootprintLoad(os.path.join(FP_DIR, lib + ".pretty"), name)
    if fp is None:
        print(f"MISSING footprint {spec}")
        sys.exit(1)
    return fp

def pad_of(fp, num):
    return next(pd for pd in fp.Pads() if pd.GetNumber() == num)

footprints = {}
missing_pads = []
for ref, p in D.PARTS.items():
    fp = load_footprint(p["footprint"])
    if ref == "U1":
        # as for the Click board: the Pico's courtyard becomes its two header strips
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() == pcbnew.F_CrtYd:
                g.SetLayer(pcbnew.F_Fab)      # moved, not removed: removing through the API crashes the save
        for x in (0.0, D.PICO["rows"]):
            fp_rect(fp, pcbnew.F_CrtYd, x - 1.27, -1.27, x + 1.27, 19 * 2.54 + 1.27, 0.05)
    fp.SetReference(ref)
    fp.SetValue(p["value"])
    board.Add(fp)
    footprints[ref] = fp
    x, y = p["at"]
    fp.SetPosition(P(x, y))
    drawn_in_place = p["footprint"].startswith("cahoots:Click")
    back = p["side"] == "back" and not drawn_in_place
    if back:
        fp.SetLayerAndFlip(pcbnew.B_Cu)
    fp.SetOrientationDegrees(p["rot"] if not back else -p["rot"])
    if p["anchor"] == "pad1" and not p["footprint"].startswith("cahoots:Pogo_MG005_tray"):
        at = pad_of(fp, "1").GetPosition()
        fp.Move(VECTOR2I(P(x, y).x - at.x, P(x, y).y - at.y))
    elif p["anchor"] == "center" and not p["footprint"].startswith("cahoots:"):
        bb = fp.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox()
        if bb.GetWidth() > 0:
            c = bb.Centre()
            fp.Move(VECTOR2I(P(x, y).x - c.x, P(x, y).y - c.y))
    # references on the fab layer; what the builder reads is the value, written beside the part below
    fp.Reference().SetLayer(pcbnew.B_Fab if back or drawn_in_place else pcbnew.F_Fab)
    fp.Value().SetLayer(pcbnew.B_Fab if back or drawn_in_place else pcbnew.F_Fab)
    if drawn_in_place:
        fp.Reference().SetMirrored(True); fp.Value().SetMirrored(True)
        fp.Value().SetPosition(VECTOR2I(fp.GetPosition().x, fp.GetPosition().y + pcbnew.FromMM(3)))
    if ref in ("SW2", "SW3"):
        fp.Models().clear()          # the library has no model of the 8.5 mm switch
        model(fp, "${KIPRJMOD}/models/button.wrl")
    if p["symbol"] is None:
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    if not p["fit"] or ref in ("J1", "J5", "J10"):
        fp.Models().clear()          # holes: nothing stands in them in the drawings
    pads = {}
    for pad in fp.Pads():
        pads.setdefault(pad.GetNumber(), []).append(pad)
    for num, net in p["pins"].items():
        if num not in pads:
            missing_pads.append((ref, num))
            continue
        for pad in pads[num]:
            pad.SetNet(nets[net])
if missing_pads:
    print("pads not found:", missing_pads)
    sys.exit(1)

# ---- every pad that matters is where design.py says ----
bad = []
for (ref, num), (ex, ey) in D.EXPECT.items():
    gx, gy = XY(pad_of(footprints[ref], num).GetPosition())
    if abs(gx - ex) > 0.02 or abs(gy - ey) > 0.02:
        bad.append(f"{ref}.{num} is at ({gx:.2f}, {gy:.2f}), wanted ({ex:.2f}, {ey:.2f})")
for num, (ex, ey) in D.click_pads().items():
    gx, gy = XY(pad_of(footprints["U2"], num).GetPosition())
    if abs(gx - ex) > 0.02 or abs(gy - ey) > 0.02:
        bad.append(f"U2.{num} is at ({gx:.2f}, {gy:.2f}), wanted ({ex:.2f}, {ey:.2f})")
if bad:
    print("\n".join(bad)); sys.exit(1)

# ---- each riser's tracks, drawn here and locked: pogo pin k straight to middle hole k on the back, and
# pogo pins 1, 2, 4, 5 round to the outer holes on the front ----
def strip_track(which, net, pts, layer, w):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetStart(P(*D.on_panel(which, *a))); t.SetEnd(P(*D.on_panel(which, *b)))
        t.SetLayer(layer); t.SetWidth(pcbnew.FromMM(w)); t.SetNet(nets[net]); t.SetLocked(True); board.Add(t)
hy_, py_ = D.RISER["header_y"], D.POGO_Y
for which, prefix in (("up", "RISER"), ("dn", "RISERDN")):
    for i in range(1, 6):
        x = -5.08 + (i - 1) * 2.54
        strip_track(which, f"{prefix}{i}", [(x, py_), (x, hy_)], pcbnew.B_Cu, 0.8)
    for s, far, near in ((-1, "1", "2"), (1, "5", "4")):
        strip_track(which, prefix + far, [(s * 10.16, hy_), (s * 10.16, hy_ + 2.0), (s * 8.66, py_), (s * 5.08, py_)], pcbnew.F_Cu, 0.5)
        strip_track(which, prefix + near, [(s * 7.62, hy_), (s * 6.0, hy_ + 1.68), (s * 3.6, hy_ + 1.68), (s * 2.54, py_)], pcbnew.F_Cu, 0.5)

# ---- tracks drawn by hand, from design.MANUAL ----
for net, steps in D.MANUAL.items():
    cur = None
    for step in steps:
        if step[0] == "pad":
            pos, layer = pad_of(footprints[step[1]], step[2]).GetPosition(), None
        else:
            pos, layer = P(step[2], step[3]), (pcbnew.F_Cu if step[1] == "F" else pcbnew.B_Cu)
        if cur is not None:
            t = pcbnew.PCB_TRACK(board); t.SetStart(cur[0]); t.SetEnd(pos); t.SetLayer(layer or cur[1]); t.SetWidth(pcbnew.FromMM(0.4))
            t.SetNet(nets[net]); t.SetLocked(True); board.Add(t)
        cur = (pos, layer or (cur[1] if cur else pcbnew.B_Cu))

# ---- outline: the card, and above its top edge the riser on two tabs ----
W, H, R = D.BOARD_W, D.BOARD_H, D.CORNER_R
hw, hh = W / 2, H / 2
def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetWidth(pcbnew.FromMM(w)); board.Add(s)
def arc(center, start, angle_deg, layer=pcbnew.Edge_Cuts):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(layer)
    s.SetCenter(P(*center)); s.SetStart(P(*start)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle_deg, pcbnew.DEGREES_T), False)
    s.SetWidth(pcbnew.FromMM(0.1)); board.Add(s)
def path(*pts, layer=pcbnew.Edge_Cuts, w=0.1):
    for a, b in zip(pts, pts[1:]):
        seg(a, b, layer, w)
r = D.RISER; dy = r["panel_dy"]; ry0, ry1 = r["y0"] + dy, r["y1"] + dy
half = (r["x1"] - r["x0"]) / 2
STRIPS = [(cx - half, cx + half, sorted((cx - b, cx - a) for a, b in r["tabs"])) for cx in sorted(r["panel"].values())]
TABS = [t for s in STRIPS for t in s[2]]
# the card's top edge, broken by the four tabs
xs = [-hw + R] + [v for t in TABS for v in t] + [hw - R]
for a, b in zip(xs[0::2], xs[1::2]):
    seg((a, hh), (b, hh))
seg((hw, hh - R), (hw, -hh + R)); seg((hw - R, -hh), (-hw + R, -hh)); seg((-hw, -hh + R), (-hw, hh - R))
arc((hw - R, hh - R), (hw - R, hh), 90); arc((hw - R, -hh + R), (hw, -hh + R), 90)
arc((-hw + R, -hh + R), (-hw + R, -hh), 90); arc((-hw + R, hh - R), (-hw, hh - R), 90)
# the tabs' sides, and each riser round them
for sx0, sx1, ((t1a, t1b), (t2a, t2b)) in STRIPS:
    path((t1a, hh), (t1a, ry0), (sx0, ry0), (sx0, ry1), (sx1, ry1), (sx1, ry0), (t2b, ry0), (t2b, hh))
    path((t1b, hh), (t1b, ry0), (t2a, ry0), (t2a, hh))
# mouse bites: three 0.5 mm holes across each end of each tab, a quarter of a millimetre inside the edge
# they weaken, so the break leaves a scallop in the edge and no nub that would foul the tray
for i, (ta, tb) in enumerate(TABS):
    for j, y in enumerate((hh - 0.25, ry0 + 0.25)):
        mb = custom_footprint("MouseBite"); mb.SetReference(f"MB{i * 2 + j + 1}"); mb.Reference().SetLayer(pcbnew.F_Fab); mb.Value().SetLayer(pcbnew.F_Fab)
        mb.SetAttributes(mb.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
        board.Add(mb); mb.SetPosition(P((ta + tb) / 2, y))

# ---- the case, when case.py has made it ----
case_dir = os.path.join(HERE, "case")
if os.path.exists(os.path.join(case_dir, "lid.wrl")):
    case = pcbnew.FOOTPRINT(board); case.SetFPID(pcbnew.LIB_ID("cahoots", "Case")); case.SetReference("CASE1"); case.SetValue("tray and lid")
    case.Reference().SetLayer(pcbnew.F_Fab); case.Value().SetLayer(pcbnew.F_Fab)
    for name in ("tray", "lid"):
        m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KIPRJMOD}/case/" + name + ".wrl"
        m.m_Scale.x = m.m_Scale.y = m.m_Scale.z = 1 / 2.54
        case.Models().push_back(m)
    case.SetAttributes(case.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
    board.Add(case); case.SetPosition(P(0, 0))

# ---- silkscreen: labels only. What a part is, which pin is which, which way round. How to build it is the README's job. ----
def silk(text, x, y, layer, size=1.0, bold=False, angle=0, just=None):
    size = max(size, 0.8)       # the fab's smallest readable silkscreen: 0.8 mm tall, 0.15 mm lines
    t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetLayer(layer); t.SetPosition(P(x, y)); t.SetTextSize(MM(size, size))
    t.SetTextThickness(pcbnew.FromMM(max(size * (0.2 if bold else 0.15), 0.15))); t.SetMirrored(layer == pcbnew.B_SilkS)
    if angle:
        t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    if just == "left":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT if layer == pcbnew.B_SilkS else pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if just == "right":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if layer == pcbnew.B_SilkS else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)
    LABELLED.append(t)
    return t

LABELLED = []     # every label, so no via is drilled through one

def logo(x, y, r_, layer):
    k = r_ / 22.0
    for rr, w, filled in ((22, 3, False), (13, 3, False), (4, 0, True)):
        c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetLayer(layer)
        c.SetCenter(P(x, y)); c.SetEnd(P(x + rr * k, y)); c.SetWidth(pcbnew.FromMM(max(w * k, 0.15))); c.SetFilled(filled); board.Add(c)

F, B = pcbnew.F_SilkS, pcbnew.B_SilkS
for text, x, y, turned in D.LABELS:
    silk(text, x, y, F, 0.8, angle=turned)

# front: the name, the buttons, the display, the rows of holes
logo(-2.6, -23.6, 2.6, F); silk("cahoots", -2.6, -28.3, F, 1.5, True); silk("kit", -2.6, -30.8, F, 1.0)
silk("A", -14, -35.6, F, 1.4, True); silk("B", 14, -35.6, F, 1.4, True)
dc = D.DISPLAY["center"]
silk("DISPLAY", -9.4, -4.0, F, 1.0, True)
for i, name in enumerate(("BUSY", "RST", "DC", "CS", "CLK", "DIN", "GND", "VCC")):
    silk(name, -8.89 + i * 2.54, 29.0, F, 0.8, angle=90)
silk("UP", 0, D.RISER["header_y"] + 2.2, F, 0.8, True)
for x in (-8.89, 8.89):
    silk("DN", x, D.RISER["header_y"] + 2.2, B, 0.8, True)
ix, iy = D.I2C_AT
for i, name in enumerate(("G", "3V", "SDA", "SCL")):
    silk(name, ix + i * 2.54, iy + 2.2, F, 0.8)
silk("I2C", ix + 3.81, iy - 2.4, F, 0.8, True)
for i, name in enumerate(("3V3", "GND", "6", "7", "10", "11", "12", "13", "22", "26")):
    silk(name, -22.9, 39.6 - i * 2.54, F, 0.7, just="left")

# back: the modules, the switch and the battery socket
silk("PICO 2", D.PICO["x"], -10.0, B, 1.4, True)
silk("USB", D.PICO["x"], -36.5, B, 1.2, True)
silk("CLICK", -9.6, 4.6, B, 1.2, True)
silk("ANT", D.CLICK["x"], D.ANTENNA_RECT[1] + 10.1, B, 0.9, True)
silk("POWER", 17.5, 21.6, B, 0.8, angle=90); silk("BAT", 22.6, 36.6, B, 0.8)
silk("+", 16.0, 31.0, B, 1.3, True); silk("-", 16.0, 33.0, B, 1.3, True)
logo(0.0, 26.0, 2.6, B); silk("cahoots.network", 0.0, 40.6, B, 0.8)

# ---- ground pours on both layers, on the card only ----
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(nets["GND"]); z.SetIsFilled(False)
    outline = z.Outline(); outline.NewOutline()
    for x, y in [(-hw, hh), (hw, hh), (hw, -hh), (-hw, -hh)]:
        outline.Append(P(x, y))
    z.SetLocalClearance(pcbnew.FromMM(0.3)); z.SetMinThickness(pcbnew.FromMM(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    board.Add(z)

def rule_area(rect, layers, fills=True, vias=False, tracks=False):
    k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetDoNotAllowTracks(tracks); k.SetDoNotAllowVias(vias)
    k.SetDoNotAllowZoneFills(fills); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    k.SetLayerSet(lset(*layers)); o = k.Outline(); o.NewOutline()
    x0, y0, x1, y1 = rect
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(P(x, y))
    board.Add(k)

# No pour behind the Click board's antenna or beside it, on either layer: a plate there carries the current
# that cancels a phone's field. Tracks may cross it: the two to button A do.
ax0, ay0, ax1, ay1 = D.ANTENNA_RECT; k = D.ANTENNA_CLEAR
rule_area((max(ax0 - k, -hw), ay1 + k, ax1 + k, max(ay0 - k, -hh)), (pcbnew.F_Cu, pcbnew.B_Cu))
# Tracks stay off the loop too, but for the two that reach button A, which come in from the right
bx, by = D.PARTS["SW2"]["at"]
for rect in [(ax0 - 1, ay1 + 1, ax1 + 1, by + 3.7), (ax0 - 1, by - 3.7, ax1 + 1, ay0 - 1), (ax0 - 1, by + 3.7, bx - 4.9, by - 3.7)]:
    rule_area(rect, (pcbnew.F_Cu, pcbnew.B_Cu), fills=True, vias=True, tracks=True)
# No pour runs into a tab: the break would leave bare copper at the edge
for (ta, tb) in TABS:
    rule_area((ta - 0.6, D.BOARD_H / 2 + 2.6, tb + 0.6, D.BOARD_H / 2 - 1.2), (pcbnew.F_Cu, pcbnew.B_Cu), fills=True, vias=True, tracks=True)
# No via under a label: a via's hole takes the ink with it
for t in LABELLED:
    bb = t.GetBoundingBox()
    (x0, y1), (x1, y0) = XY(bb.GetOrigin()), XY(bb.GetEnd())
    rule_area((x0 - 0.2, y1 + 0.2, x1 + 0.2, y0 - 0.2), (pcbnew.F_Cu, pcbnew.B_Cu), fills=False, vias=True, tracks=False)
# No copper where a standoff or a screw head sits
hx, hy = D.DISPLAY["holes"]
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = dc[0] + sx * hx, dc[1] + sy * hy
        rule_area((x - 3.3, y + 3.3, x + 3.3, y - 3.3), (pcbnew.F_Cu, pcbnew.B_Cu), fills=True, vias=True, tracks=True)
# Routing stays 0.45 mm in from the card's edge, and off the tabs
BAND = 0.45
for rect in [(-hw, hh, hw, hh - BAND), (-hw, -hh + BAND, hw, -hh), (-hw, hh, -hw + BAND, -hh), (hw - BAND, hh, hw, -hh),
             ] + [q for sx0, sx1, _ in STRIPS for q in
                  ((sx0 - 1, ry0 + BAND, sx1 + 1, hh), (sx0, ry1, sx0 + BAND, ry0), (sx1 - BAND, ry1, sx1, ry0), (sx0, ry1, sx1, ry1 - BAND))]:
    rule_area(rect, (pcbnew.F_Cu, pcbnew.B_Cu), fills=False, vias=True, tracks=True)

# ---- rules: the fab's floor is far below anything here; a hand-soldered board wants fat tracks ----
ds.m_MinClearance = pcbnew.FromMM(0.2); ds.m_TrackMinWidth = pcbnew.FromMM(0.2)
ds.m_ViasMinSize = pcbnew.FromMM(0.6); ds.m_MinThroughDrill = pcbnew.FromMM(0.3); ds.m_CopperEdgeClearance = pcbnew.FromMM(0.3)
board.Save(OUT)
print("wrote", OUT, "with", len(list(board.GetFootprints())), "footprints and", len(nets), "nets")
for ref, p in D.PARTS.items():
    fp = footprints[ref]; back = p["side"] == "back" and not p["footprint"].startswith("cahoots:Click")
    bb = fp.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() > 0:
        (x0, y1), (x1, y0) = XY(bb.GetOrigin()), XY(bb.GetEnd())
        print(f"  {ref:4s} {p['side']:5s} x {x0:6.2f} {x1:6.2f}  y {y0:6.2f} {y1:6.2f}   " + " ".join(f"{pd.GetNumber()}@({XY(pd.GetPosition())[0]:.2f},{XY(pd.GetPosition())[1]:.2f})" for pd in list(fp.Pads())[:3]))
