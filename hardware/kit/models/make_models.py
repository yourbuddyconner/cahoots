"""Box models of the two bought boards, so the 3D view shows the badge whole. KiCad reads VRML in
0.1 inch units with z up from the board's top face; the board is 1.6 mm thick."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import design as D

S = 1 / 2.54
HEAD = "#VRML V2.0 utf8\n"

def box(size, rgb, center, shiny=0.4):
    sx, sy, sz = size; cx, cy, cz = center
    return (f"Transform {{ translation {cx * S:.4f} {cy * S:.4f} {cz * S:.4f} children [ Shape {{ appearance Appearance {{ material Material {{ "
            f"diffuseColor {rgb} specularColor 0.4 0.4 0.4 shininess {shiny} }} }} geometry Box {{ size {sx * S:.4f} {sy * S:.4f} {sz * S:.4f} }} }} ] }}\n")

# The display module: origin at its centre, standing on four standoffs.
d = D.DISPLAY; z0 = d["standoff"]; out = HEAD
out += box((d["w"], d["h"], d["board_t"]), "0.10 0.22 0.55", (0, 0, z0 + d["board_t"] / 2))
gw, gh, g0 = d["glass"]; out += box((gw, gh, d["glass_t"]), "0.86 0.86 0.84", (0, -d["h"] / 2 + g0 + gh / 2, z0 + d["board_t"] + d["glass_t"] / 2), 0.8)
aw, ah, a0 = d["active"]; out += box((aw, ah, 0.05), "0.95 0.95 0.92", (0, -d["h"] / 2 + a0 + ah / 2, z0 + d["board_t"] + d["glass_t"] + 0.03))
sw, sd = d["socket"]; out += box((sw, 6.5, 5.0), "0.93 0.92 0.88", (0, d["h"] / 2 - 3.25, z0 - 2.5))
for sx in (-1, 1):
    for sy in (-1, 1):
        out += box((4.5, 4.5, z0), "0.78 0.62 0.25", (sx * d["holes"][0], sy * d["holes"][1], z0 / 2), 0.8)
open(os.path.join(HERE, "display.wrl"), "w").write(out)

# The Click board: origin at its centre, under the board on its header strips, parts facing down.
c = D.CLICK; zb = -(1.6 + 2.54); out = HEAD
out += box((c["w"], c["h"], 1.6), "0.10 0.50 0.22", (0, 0, zb - 0.8))
y_hdr = c["h"] / 2 - c["first_pin"] - 3.5 * 2.54
for sx in (-1, 1):
    out += box((2.54, 8 * 2.54, 2.54), "0.10 0.10 0.10", (sx * c["rows"] / 2, y_hdr, -1.6 - 1.27))
aw_, a0_, a1_ = c["antenna"]
out += box((aw_, a1_ - a0_, 0.05), "0.80 0.66 0.30", (0, -c["h"] / 2 + (a0_ + a1_) / 2, zb - 1.6 - 0.03))
for (sx, sy, _n) in c["switches"]:
    out += box((6.0, 3.0, 2.5), "0.15 0.15 0.15", (-c["w"] / 2 + sx, -c["h"] / 2 + sy, zb - 1.6 - 1.25))
open(os.path.join(HERE, "click.wrl"), "w").write(out)
# A 6 x 6 mm tactile switch, 8.5 mm to the top of its plunger: origin at the centre of its four legs.
out = HEAD + box((6.0, 6.0, 3.5), "0.12 0.12 0.12", (3.25, -2.25, 1.75)) + box((3.4, 3.4, 5.0), "0.20 0.20 0.22", (3.25, -2.25, 6.0))
open(os.path.join(HERE, "button.wrl"), "w").write(out)
print("models written")
