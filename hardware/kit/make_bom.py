"""bom.csv: what goes in the bag with each board, from design.py. Plain python3.
Nothing here is fitted by the fab: the board is ordered bare and soldered by hand."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

rows = {}
for ref, p in D.PARTS.items():
    if not p["fit"] or p["buy"].startswith("no part"):
        continue
    key = (p["value"], p["buy"])
    rows.setdefault(key, []).append(ref)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bom.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Quantity", "Part", "What to buy"])
    for (value, buy), refs in sorted(rows.items(), key=lambda kv: kv[1][0]):
        w.writerow([",".join(refs), len(refs), value, buy])
    for n, what, why in D.HARDWARE:
        w.writerow(["", n, what, why])
print("wrote", out)
for row in csv.reader(open(out)):
    print("  " + " | ".join(row))
