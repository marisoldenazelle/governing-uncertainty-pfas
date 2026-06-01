import csv
from pathlib import Path
from collections import defaultdict

f = Path("data/processed/corpus_pfas.csv")
if not f.exists():
    print("Lance d'abord build_csv.py")
    raise SystemExit

rows = list(csv.DictReader(open(f, encoding="utf-8-sig")))
seen = defaultdict(lambda: {"role": "", "parti": "", "n": 0})

for r in rows:
    key = (r["locuteur"], r["pays"])
    seen[key]["role"] = r["role"]
    seen[key]["parti"] = r["parti"]
    seen[key]["n"] += 1

print(f"\n{'LOCUTEUR':40} {'PAYS':4} {'ROLE':14} {'PARTI':16} {'N':>4}")
print("-" * 80)
for (loc, pays), v in sorted(seen.items(), key=lambda x: (x[0][1], x[0][0])):
    flag = "  <-- MANQUE" if v["role"] == "parlementaire" and not v["parti"] else ""
    print(f"{loc:40} {pays:4} {v['role']:14} {v['parti']:16} {v['n']:4d}{flag}")