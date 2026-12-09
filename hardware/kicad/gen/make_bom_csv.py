"""BOM grouped by value + footprint + MPN, from design.py:  make_bom_csv.py OUT.csv"""
import csv, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
import design
rows = collections.OrderedDict()
for p in design.PARTS:
    if p["ref"].startswith("H"):
        continue
    k = (p["value"], p["fp"].split(":")[1], p["mpn"], p["dnp"])
    rows.setdefault(k, []).append(p["ref"])
with open(sys.argv[1], "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Refs", "Qty", "Value", "Footprint", "MPN", "Fit"])
    for (v, fp, mpn, dnp), refs in rows.items():
        w.writerow([" ".join(refs), len(refs), v, fp, mpn, "DNP" if dnp else "yes"])
print(len(rows), "lines,", sum(len(r) for r in rows.values()), "parts")
