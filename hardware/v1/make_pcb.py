"""Build v1.kicad_pcb from design.py. Run with KiCad's own Python, which has pcbnew:
/Applications/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 make_pcb.py
Placement comes from design.py; routing is done afterwards (see README)."""
import math
import os
import sys

import pcbnew
from pcbnew import VECTOR2I, VECTOR2I_MM as MM

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

FP_DIR = "/Applications/KiCad.app/Contents/SharedSupport/footprints"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "v1.kicad_pcb")

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)

def P(x, y):
    """Design coordinates (mm, y up, origin at board centre) to KiCad (y down, origin at 100,100)."""
    return MM(100.0 + x, 100.0 - y)

# ---- nets ----
nets = {}
for name in D.nets():
    n = pcbnew.NETINFO_ITEM(board, name)
    board.Add(n)
    nets[name] = n

# ---- custom footprints ----
def lset(*layers):
    ls = pcbnew.LSET()
    for l in layers:
        ls.addLayer(l)
    return ls

def custom_footprint(name):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("cahoots", name))
    pad = pcbnew.PAD(fp)
    if name == "Pad_D3.5mm":
        pad.SetNumber("1"); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        pad.SetSize(MM(3.5, 3.5)); pad.SetLayerSet(lset(pcbnew.F_Cu, pcbnew.F_Mask))
        fp.Add(pad)
    elif name == "Pogo_SMD_D2.4mm":
        pad.SetNumber("1"); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        pad.SetSize(MM(2.4, 2.4)); pad.SetLayerSet(lset(pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste))
        fp.Add(pad)
    elif name == "Pogo_MG005_1x05":
        # Weilichuang MG005 straight pin half: five 1.0 mm pins on 2.54, the body 1.75 behind and 2.45 ahead of the pin row (design +y)
        for i in range(5):
            pad = pcbnew.PAD(fp); pad.SetNumber(str(i + 1)); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            pad.SetSize(MM(2.0, 2.0)); pad.SetDrillSize(MM(1.0, 1.0))
            ls = pcbnew.LSET.AllCuMask(); ls.addLayer(pcbnew.F_Mask); ls.addLayer(pcbnew.B_Mask); pad.SetLayerSet(ls)
            pad.SetPosition(MM((i - 2) * 2.54, 0)); fp.Add(pad)
        for layer in (pcbnew.F_Fab, pcbnew.F_CrtYd):
            body = pcbnew.PCB_SHAPE(fp); body.SetShape(pcbnew.SHAPE_T_RECT); body.SetLayer(layer)
            body.SetStart(MM(-10.04, -2.45)); body.SetEnd(MM(10.04, 1.75)); body.SetWidth(pcbnew.FromMM(0.1)); fp.Add(body)   # KiCad's y points down
        m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KIPRJMOD}/models/pogo_pins.wrl"; fp.Models().push_back(m)
        return fp
    elif name == "Pogo_MG005_tray":
        # the pad half, not on this board: it sits in the tray floor under the pin half, face down and flush with the floor's outside
        body = pcbnew.PCB_SHAPE(fp); body.SetShape(pcbnew.SHAPE_T_RECT); body.SetLayer(pcbnew.F_Fab)
        body.SetStart(MM(-10.04, -2.45)); body.SetEnd(MM(10.04, 1.75)); body.SetWidth(pcbnew.FromMM(0.1)); fp.Add(body)
        c = D.CASE
        m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KIPRJMOD}/models/pogo_pads.wrl"
        m.m_Rotation.x = 180.0                                  # face down
        m.m_Offset.z = -(c["board_t"] + c["below"] + c["floor"]) + D.POGO["tall"]   # face flush with the floor's outside
        fp.Models().push_back(m)
        return fp
    elif name == "FPC_05FB_24P":
        # XUNPU FPC-05FB-24PH20 (LCSC C2856831), 24 contacts on 0.5 mm, contacts on both faces of the flex.
        # JLCPCB's own land pattern for the part, with the same origin, so the placement file needs no offset:
        # pads 1 to 24 from +5.75 to -5.75 on the row at y -1.625, two hold-downs at (+-7.3, +1.625), the body
        # from y -1.52 to +3.88, and the flex goes in at +3.88. KiCad's y points down.
        for n in range(1, 25):
            pad = pcbnew.PAD(fp); pad.SetNumber(str(n)); pad.SetShape(pcbnew.PAD_SHAPE_RECT); pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetSize(MM(0.3, 1.2)); pad.SetLayerSet(lset(pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste))
            pad.SetPosition(MM(5.75 - (n - 1) * 0.5, -1.625)); fp.Add(pad)
        for sx in (-1, 1):
            pad = pcbnew.PAD(fp); pad.SetNumber("MP"); pad.SetShape(pcbnew.PAD_SHAPE_RECT); pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetSize(MM(2.0, 1.8)); pad.SetLayerSet(lset(pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste))
            pad.SetPosition(MM(sx * 7.3, 1.625)); fp.Add(pad)
        for layer, (x0, y0, x1, y1) in ((pcbnew.F_Fab, (-7.75, -1.52, 7.75, 3.88)), (pcbnew.F_CrtYd, (-8.8, -4.3, 8.8, 4.3))):   # the courtyard is even about the origin, so placing by its centre places by the origin
            body = pcbnew.PCB_SHAPE(fp); body.SetShape(pcbnew.SHAPE_T_RECT); body.SetLayer(layer)
            body.SetStart(MM(x0, y0)); body.SetEnd(MM(x1, y1)); body.SetWidth(pcbnew.FromMM(0.05 if layer == pcbnew.F_CrtYd else 0.1)); fp.Add(body)
        for (ax, ay), (bx, by) in (((-7.75, 2.76), (-7.75, 3.88)), ((-7.75, 3.88), (7.75, 3.88)), ((7.75, 3.88), (7.75, 2.76)), ((6.3, -2.6), (6.3, -3.2))):   # the opening's edge, and a tick at pin 1
            t = pcbnew.PCB_SHAPE(fp); t.SetShape(pcbnew.SHAPE_T_SEGMENT); t.SetLayer(pcbnew.F_SilkS)
            t.SetStart(MM(ax, ay)); t.SetEnd(MM(bx, by)); t.SetWidth(pcbnew.FromMM(0.12)); fp.Add(t)
        fp.SetAttributes(pcbnew.FP_SMD)
        return fp
    elif name == "NFC_loop":
        # The loop's two ends are pads: 1 the outer end at the footprint origin, 2 the inner end; plated, so
        # the inner end reaches the chip on the back without a via of its own. The turns are copper lines of
        # the footprint itself, and the footprint is a net tie between its two pads: the loop is the one piece
        # of copper that joins the ANT net (the switch side) to the LB net (the chip side).
        pts = D.antenna_path(); x0, y0 = pts[0]; xi, yi = pts[-1]
        for num, (x, y) in (("1", (0.0, 0.0)), ("2", (xi - x0, -(yi - y0)))):    # KiCad's y points down
            pad = pcbnew.PAD(fp); pad.SetNumber(num); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            pad.SetSize(MM(0.8, 0.8)); pad.SetDrillSize(MM(0.35, 0.35))
            ls = pcbnew.LSET.AllCuMask(); ls.addLayer(pcbnew.F_Mask); ls.addLayer(pcbnew.B_Mask); pad.SetLayerSet(ls)
            pad.SetPosition(MM(x, y)); fp.Add(pad)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            t = pcbnew.PCB_SHAPE(fp); t.SetShape(pcbnew.SHAPE_T_SEGMENT); t.SetLayer(pcbnew.F_Cu)
            t.SetStart(MM(ax - x0, -(ay - y0))); t.SetEnd(MM(bx - x0, -(by - y0))); t.SetWidth(pcbnew.FromMM(D.ANTENNA["width"])); fp.Add(t)
        fp.AddNetTiePadGroup("1,2")
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
        return fp
    elif name == "Magnet_NPTH_D5.1mm":
        pad.SetNumber(""); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        pad.SetSize(MM(5.1, 5.1)); pad.SetDrillSize(MM(5.1, 5.1)); pad.SetLayerSet(pcbnew.LSET.AllCuMask())
        fp.Add(pad)
        # keep copper away from the hole
        ring = pcbnew.PCB_SHAPE(fp); ring.SetShape(pcbnew.SHAPE_T_CIRCLE); ring.SetLayer(pcbnew.F_SilkS)
        ring.SetStart(MM(0, 0)); ring.SetEnd(MM(2.9, 0)); ring.SetWidth(pcbnew.FromMM(0.15)); fp.Add(ring)
    return fp

def load_footprint(spec):
    lib, name = spec.split(":")
    if lib == "cahoots":
        return custom_footprint(name)
    fp = pcbnew.FootprintLoad(os.path.join(FP_DIR, lib + ".pretty"), name)
    if fp is None:
        print(f"MISSING footprint {spec}; candidates:")
        for f in sorted(os.listdir(os.path.join(FP_DIR, lib + ".pretty"))):
            if name.split("_")[0].lower() in f.lower() or name[:6].lower() in f.lower():
                print("   ", f)
        sys.exit(1)
    return fp

missing_pads = []
for ref, p in D.PARTS.items():
    fp = load_footprint(p["footprint"])
    fp.SetReference(ref)
    fp.SetValue(p["value"])
    board.Add(fp)
    x, y = p["at"]
    fp.SetPosition(P(x, y))
    if p["side"] == "back":
        fp.SetLayerAndFlip(pcbnew.B_Cu)
    fp.SetOrientationDegrees(p["rot"] if p["side"] == "front" else -p["rot"])
    # Place by the courtyard's centre, not the footprint origin, so (x, y) means the middle of the part.
    bb = fp.GetCourtyard(pcbnew.F_CrtYd if p["side"] == "front" else pcbnew.B_CrtYd).BBox()
    if bb.GetWidth() > 0:
        c = bb.Centre()
        fp.Move(VECTOR2I(P(x, y).x - c.x, P(x, y).y - c.y))
    # references on the fab layer: the silkscreen stays clean
    fp.Reference().SetLayer(pcbnew.F_Fab if p["side"] == "front" else pcbnew.B_Fab)
    if ref == "BT1":
        # the BS-07 footprint names a model the library does not ship; the Keystone 3034 is the same shape of holder
        fp.Models().clear()
        m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KICAD10_3DMODEL_DIR}/Battery.3dshapes/BatteryHolder_Keystone_3034_1x20mm.step"
        # The BS-07 footprint's origin is its pin 1, and the pick-and-place file gives a part's origin. JLCPCB's
        # own origin for this holder is midway between its two pads, 10.4 mm from pin 1 (seen in its placement
        # preview: with the origin at pin 1 the holder was drawn 10.4 mm off, with it at the cell's centre 2 mm
        # off). Move the origin there and put the copper back where it was. The model's origin is the cell's
        # centre, 2 mm further along.
        pad1 = next(pd for pd in fp.Pads() if pd.GetNumber() == "1"); before = pad1.GetPosition()
        fp.MoveAnchorPosition(VECTOR2I(pcbnew.FromMM(-10.4), 0))
        shift = pad1.GetPosition() - before
        fp.Move(VECTOR2I(-shift.x, -shift.y))
        assert pad1.GetPosition() == before and abs(abs(pcbnew.ToMM(fp.GetPosition().x - before.x)) - 10.4) < 0.01
        m.m_Offset.x = 2.0
        fp.Models().push_back(m)
    if ref in ("J2", "J3", "J5", "J6", "C14", "R7", "R8"):
        for pad in fp.Pads():
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)   # solid into the pour: the sockets at the edge and the decoupling capacitor, whose ground pads sit where the pour has room for one spoke
    if ref in ("SW2", "SW3"):
        # the XKB footprint ships without a 3D model; borrow the 6 x 6 x 5 switch's for the renders
        m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KICAD10_3DMODEL_DIR}/Button_Switch_SMD.3dshapes/SW_Push_1TS009xxxx-xxxx-xxxx_6x6x5mm.step"; fp.Models().push_back(m)
    if p["symbol"] is None:
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    pads = {pad.GetNumber(): pad for pad in fp.Pads()}
    for num, net in p["pins"].items():
        if num not in pads:
            missing_pads.append((ref, num))
            continue
        pads[num].SetNet(nets[net])
    for pad in fp.Pads():
        if pad.GetNumber() and pad.GetNumber() not in p["pins"] and pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            pass  # unconnected pins stay unconnected (NC, test points)
if missing_pads:
    print("pads not found:", missing_pads)
    sys.exit(1)

# ---- hand routes from design.MANUAL, locked so the autorouter keeps them ----
def pad_of(ref, num):
    for fp in board.GetFootprints():
        if fp.GetReference() == ref:
            for pad in fp.Pads():
                if pad.GetNumber() == num:
                    return pad
    raise KeyError((ref, num))

def layer_of(pad):
    return pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu

for net, steps in getattr(D, "MANUAL", {}).items():
    net = net.split("@")[0]
    cur = None   # (VECTOR2I, layer)
    last_x = None
    for step in steps:
        if step[0] == "pad":
            pad = pad_of(step[1], step[2]); pos = pad.GetPosition(); layer = layer_of(pad)
            last_x = pcbnew.ToMM(pos.x) - 100.0
            nxt = (pos, layer)
        elif step[0] == "via":
            x = step[1] if step[1] is not None else last_x
            pos = P(x, step[2]); last_x = x
            v = pcbnew.PCB_VIA(board); v.SetPosition(pos); v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets[net]); v.SetLocked(True); board.Add(v)
            # a via joins both layers: the track to it stays on the current layer, the next starts on the other
            if cur is not None and cur[0] != pos:
                t = pcbnew.PCB_TRACK(board); t.SetStart(cur[0]); t.SetEnd(pos); t.SetLayer(cur[1]); t.SetWidth(pcbnew.FromMM(0.25)); t.SetNet(nets[net]); t.SetLocked(True); board.Add(t)
            cur = (pos, pcbnew.F_Cu if cur is None or cur[1] == pcbnew.B_Cu else pcbnew.B_Cu)
            continue
        else:
            x = step[2]
            if isinstance(x, tuple):
                x = pcbnew.ToMM(pad_of(*x).GetPosition().x) - 100.0
            elif x is None:
                x = last_x
            pos = P(x, step[3]); last_x = x
            nxt = (pos, pcbnew.F_Cu if step[1] == "F" else pcbnew.B_Cu)
        if cur is not None:
            t = pcbnew.PCB_TRACK(board); t.SetStart(cur[0]); t.SetEnd(nxt[0]); t.SetLayer(nxt[1]); t.SetWidth(pcbnew.FromMM(0.25)); t.SetNet(nets[net]); t.SetLocked(True); board.Add(t)
        cur = nxt

# ---- outline: rounded rectangle ----
W, H, R = D.BOARD_W, D.BOARD_H, D.CORNER_R
def seg(a, b, layer=pcbnew.Edge_Cuts):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetWidth(pcbnew.FromMM(0.1)); board.Add(s)
def arc(center, start, angle_deg, layer=pcbnew.Edge_Cuts):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(layer)
    s.SetCenter(P(*center)); s.SetStart(P(*start)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle_deg, pcbnew.DEGREES_T), False)
    s.SetWidth(pcbnew.FromMM(0.1)); board.Add(s)
hw, hh = W / 2, H / 2
seg((-hw + R, hh), (hw - R, hh)); seg((hw, hh - R), (hw, -hh + R)); seg((hw - R, -hh), (-hw + R, -hh)); seg((-hw, -hh + R), (-hw, hh - R))
# corner arcs, drawn as quarter circles; KiCad's y is flipped so the sweep sign flips too
arc((hw - R, hh - R), (hw - R, hh), 90); arc((hw - R, -hh + R), (hw, -hh + R), 90)
arc((-hw + R, -hh + R), (-hw + R, -hh), 90); arc((-hw + R, hh - R), (-hw, hh - R), 90)
# ---- the panel as a part with no pads, so the 3D view shows it ----
panel = pcbnew.FOOTPRINT(board); panel.SetFPID(pcbnew.LIB_ID("cahoots", "Panel_GDEY0154D67")); panel.SetReference("DS1"); panel.SetValue("GDEY0154D67")
panel.Reference().SetLayer(pcbnew.F_Fab); panel.Value().SetLayer(pcbnew.F_Fab)
m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KIPRJMOD}/models/panel.wrl"
m.m_Offset.z = D.CASE["above"] + D.CASE["lid_t"] - 1.0   # glued into the lid's window, glass flush with the top
panel.Models().push_back(m)
panel.SetAttributes(panel.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
board.Add(panel); panel.SetPosition(P(*D.PANEL["center"]))

# ---- the case, when case.py has made it: two transparent models so the 3D view shows the badge whole ----
case_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "case")
if os.path.exists(os.path.join(case_dir, "lid.wrl")):
    case = pcbnew.FOOTPRINT(board); case.SetFPID(pcbnew.LIB_ID("cahoots", "Case")); case.SetReference("CASE1"); case.SetValue("tray and lid")
    case.Reference().SetLayer(pcbnew.F_Fab); case.Value().SetLayer(pcbnew.F_Fab)
    for name in ("tray", "lid"):
        m = pcbnew.FP_3DMODEL(); m.m_Filename = "${KIPRJMOD}/case/" + name + ".wrl"
        m.m_Scale.x = m.m_Scale.y = m.m_Scale.z = 1 / 2.54   # case.py writes millimetres; KiCad reads VRML as 0.1 inch
        case.Models().push_back(m)
    case.SetAttributes(case.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    board.Add(case); case.SetPosition(P(0, 0))

# ---- panel outline and flex on the front silkscreen ----
pc = D.PANEL["center"]; pw, ph = D.PANEL["w"], D.PANEL["h"]
for a, b in [((pc[0]-pw/2, pc[1]+ph/2), (pc[0]+pw/2, pc[1]+ph/2)), ((pc[0]+pw/2, pc[1]+ph/2), (pc[0]+pw/2, pc[1]-ph/2)),
             ((pc[0]+pw/2, pc[1]-ph/2), (pc[0]-pw/2, pc[1]-ph/2)), ((pc[0]-pw/2, pc[1]-ph/2), (pc[0]-pw/2, pc[1]+ph/2))]:
    seg(a, b, pcbnew.F_SilkS)
fx, fw = D.PANEL["flex_x"], D.PANEL["flex_w"]
fl = D.FLEX_LEN - D.FLEX_IN - 0.6   # the flex's edges, down to just short of the connector's opening
seg((fx - fw/2, pc[1]-ph/2), (fx - fw/2, pc[1]-ph/2 - fl), pcbnew.F_SilkS); seg((fx + fw/2, pc[1]-ph/2), (fx + fw/2, pc[1]-ph/2 - fl), pcbnew.F_SilkS)
# The Cahoots mark, site/assets/mark.svg: three rings and a dot, scaled to an outer radius r.
def logo(x, y, r, layer):
    k = r / 22.0
    for rr, w, filled in ((22, 3, False), (13, 3, False), (4, 0, True)):
        c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetLayer(layer)
        c.SetCenter(P(x, y)); c.SetEnd(P(x + rr * k, y)); c.SetWidth(pcbnew.FromMM(max(w * k, 0.15))); c.SetFilled(filled); board.Add(c)

def silk(text, x, y, layer, size=1.2, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetLayer(layer); t.SetPosition(P(x, y)); t.SetTextSize(MM(size, size))
    t.SetTextThickness(pcbnew.FromMM(size * (0.2 if bold else 0.15))); t.SetMirrored(layer == pcbnew.B_SilkS); board.Add(t)

logo(-5.5, -30.5, 3.5, pcbnew.F_SilkS)
silk("cahoots", 2.5, -30.5, pcbnew.F_SilkS, 1.6, True)
silk("V1", 9.5, -30.5, pcbnew.F_SilkS, 1.2)
silk("A", -14, -29, pcbnew.F_SilkS); silk("B", 14, -29, pcbnew.F_SilkS)
silk("UP", D.PORTS["UP"], -33.5, pcbnew.F_SilkS, 1.4, True); silk("DN", D.PORTS["DN"], -33.5, pcbnew.F_SilkS, 1.4, True)
# the back has room above the Pico for the mark at full size
# On the back the mark sits in the clear field above the Pico, small enough to miss the chip's capacitors,
# and the name sits below the Pico beside the cell. Neither is under the Pico or on its pads (they were
# until 2026-11-30: the name ran along the Pico's upper pad row and the rings crossed C13 and C14).
logo(-3.5, 29.5, 5.5, pcbnew.B_SilkS)
silk("cahoots", -8.5, -27.0, pcbnew.B_SilkS, 2.0, True)

# ---- ground pours on both layers ----
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(nets["GND"]); z.SetIsFilled(False)
    pts = [(-hw, hh), (hw, hh), (hw, -hh), (-hw, -hh)]
    outline = z.Outline(); outline.NewOutline()
    for x, y in pts:
        outline.Append(P(x, y))
    z.SetLocalClearance(pcbnew.FromMM(0.3)); z.SetMinThickness(pcbnew.FromMM(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    board.Add(z)

# ---- escape stubs out of fine-pitch pads, from design.STUBS ----
for ref, nums in getattr(D, "STUBS", {}).items():
    fp = next(f for f in board.GetFootprints() if f.GetReference() == ref)
    c = fp.GetPosition()
    sides = {}
    for num in nums:
        pad = pad_of(ref, num); pos = pad.GetPosition()
        dx, dy = pos.x - c.x, pos.y - c.y
        if abs(dx) > abs(dy): dx, dy = (1 if dx > 0 else -1), 0
        else: dx, dy = 0, (1 if dy > 0 else -1)
        sides.setdefault((dx, dy), []).append((pos.y if dx else pos.x, pad))
    for (dx, dy), pads in sides.items():
        for i, (_, pad) in enumerate(sorted(pads, key=lambda q: q[0])):
            pos = pad.GetPosition(); L = pcbnew.FromMM(D.STUB_LEN0 + i * D.STUB_STEP)
            end = VECTOR2I(pos.x + dx * L, pos.y + dy * L)
            t = pcbnew.PCB_TRACK(board); t.SetStart(pos); t.SetEnd(end); t.SetLayer(layer_of(pad)); t.SetWidth(pcbnew.FromMM(D.STUB_W)); t.SetNet(pad.GetNet()); t.SetLocked(True); board.Add(t)

# ---- the loop's keep-outs: no pour under or beside the turns on either layer, and no pour inside the
# loop at all, so the only copper plates inside it are the Pico's own and the cell. Fills only: the Pico's
# castellations sit in the side bands and need their vias, and the turns themselves leave no room for one ----
_a = D.ANTENNA; _k = _a["keepout"]; _in = _a["turns"] * (_a["width"] + _a["gap"]) + _k
_ox0, _oy0, _ox1, _oy1 = _a["x0"] - _k, _a["y0"] - _k, _a["x1"] + _k, _a["y1"] + _k
_ix0, _iy0, _ix1, _iy1 = _a["x0"] + _in, _a["y0"] + _in, _a["x1"] - _in, _a["y1"] - _in
def rule_area(rect, layers, fills=True, vias=False, tracks=False):
    k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetDoNotAllowTracks(tracks); k.SetDoNotAllowVias(vias)
    k.SetDoNotAllowZoneFills(fills); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    k.SetLayerSet(lset(*layers)); o = k.Outline(); o.NewOutline()
    x0, y0, x1, y1 = rect
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(P(x, y))
    board.Add(k)
# each fiducial's mask opening is 2 mm across with bare board around the dot: no tracks, vias or pour in it
for _ref, _p in D.PARTS.items():
    if _ref.startswith("FID"):
        _x, _y = _p["at"]; _h = 1.35
        rule_area((_x - _h, _y + _h, _x + _h, _y - _h), (pcbnew.F_Cu if _p["side"] == "front" else pcbnew.B_Cu,), fills=True, vias=True, tracks=True)
for band in [(_ox0, _oy1, _ox1, _iy1), (_ox0, _iy0, _ox1, _oy0), (_ox0, _oy1, _ix0, _oy0), (_ix1, _oy1, _ox1, _oy0)]:
    rule_area(band, (pcbnew.F_Cu, pcbnew.B_Cu))
# Inside the loop there is no pour on either layer (the back had one until 2026-11-30, over 44% of the
# loop's inside): a plate there carries the current that cancels a phone's field. Ground is tracks.
rule_area((_ix0, _iy1, _ix1, _iy0), (pcbnew.F_Cu, pcbnew.B_Cu))
# and the turns themselves, exactly: no tracks or vias on the front where the loop's copper is, so the
# router (which does not see a footprint's copper lines) keeps out of it
_t = _a["turns"] * (_a["width"] + _a["gap"]) - _a["gap"] + _a["width"]   # the band of turns, outer edge to inner edge
_tx0, _ty0, _tx1, _ty1 = _a["x0"] - _a["width"] / 2, _a["y0"] - _a["width"] / 2, _a["x1"] + _a["width"] / 2, _a["y1"] + _a["width"] / 2
for band in [(_tx0, _ty1, _tx1, _ty1 - _t), (_tx0, _ty0 + _t, _tx1, _ty0), (_tx0, _ty1, _tx0 + _t, _ty0), (_tx1 - _t, _ty1, _tx1, _ty0)]:
    rule_area(band, (pcbnew.F_Cu,), fills=True, vias=True, tracks=True)

# ---- keep-out bands along the edge, so routing stays 0.45 mm in: the fab's minimum is 0.3 ----
BAND = 0.45
for (x0, y0, x1, y1) in [(-hw, hh, hw, hh - BAND), (-hw, -hh + BAND, hw, -hh), (-hw, hh, -hw + BAND, -hh), (hw - BAND, hh, hw, -hh)]:
    k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True)
    k.SetDoNotAllowZoneFills(False); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    k.SetLayerSet(lset(pcbnew.F_Cu, pcbnew.B_Cu))
    o = k.Outline(); o.NewOutline()
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(P(x, y))
    board.Add(k)

# ---- rules: minimums here, the default net class in v1.kicad_pro ----
ds.m_MinClearance = pcbnew.FromMM(0.127); ds.m_TrackMinWidth = pcbnew.FromMM(0.127)   # JLCPCB's floor; the net class in v1.kicad_pro keeps routing at 0.25 / 0.2
ds.m_ViasMinSize = pcbnew.FromMM(0.5); ds.m_MinThroughDrill = pcbnew.FromMM(0.3); ds.m_CopperEdgeClearance = pcbnew.FromMM(0.3)
board.Save(OUT)

# The library footprint is the Pico 1's; the Pico 2 has no castellated debug pads. Strip them
# from the saved file, since removing pads through the API does not stick.
def strip_pads(text, names):
    out, i = [], 0
    while True:
        j = text.find("(pad ", i)
        if j < 0:
            out.append(text[i:]); break
        name = text[j + 5:].split()[0].strip('"')
        if name in names:
            depth, k = 0, j
            while True:
                if text[k] == "(": depth += 1
                elif text[k] == ")":
                    depth -= 1
                    if depth == 0: break
                k += 1
            out.append(text[i:j]); i = k + 1
        else:
            out.append(text[i:j + 5]); i = j + 5
    return "".join(out)
with open(OUT) as f:
    text = f.read()
with open(OUT, "w") as f:
    f.write(strip_pads(text, {"D1", "D2", "D3"}))
print("wrote", OUT, "with", len(list(board.GetFootprints())), "footprints and", len(nets), "nets")
