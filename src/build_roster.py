"""
Construit config/roster.csv en fusionnant trois sources, par ordre de priorité :
  1. config/senateurs.csv  — ODSEN_GENERAL (Sénat, latin-1)
  2. config/deputes.csv    — Datan / données ouvertes AN (17e législature)
  3. config/roster_manuel.csv — entrées manuelles (16e législature, fallback)

La priorité est donnée aux sources officielles ; les entrées manuelles ne
comblent que les lacunes. Cette hiérarchie est documentée dans le mémoire.

Usage : python src/build_roster.py
"""
import csv, io, unicodedata, re
from pathlib import Path

OUT = Path("config/roster.csv")


def norm(s):
    if not s:
        return ""
    s = s.lower().strip()
    s = "".join(c for c in unicodedata.normalize("NFD", s)
                if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s)


def detect_col(header, candidates):
    for col in header:
        if norm(col) in candidates:
            return col
    return None


rows = {}   # nom_cle_normé -> parti_brut
sources = []


# ── 1. Sénateurs (ODSEN_GENERAL, latin-1) ────────────────────────────────────
f_sen = Path("config/senateurs.csv")
if f_sen.exists():
    raw = f_sen.read_text(encoding="latin-1", errors="replace").splitlines()
    h_idx = next((i for i, l in enumerate(raw)
                  if not l.strip().startswith("%")
                  and ("Nom usuel" in l or "Matricule" in l)), None)
    if h_idx is None:
        print(f"  ! senateurs.csv — en-tête introuvable. Premières lignes :")
        for l in raw[:5]: print(f"    {l[:80]}")
    else:
        csv_block = "\n".join(raw[h_idx:])
        # détection automatique du séparateur (; ou ,)
        sep = ";" if csv_block.count(";") > csv_block.count(",") else ","
        print(f"  i senateurs.csv : séparateur détecté = '{sep}'")
        reader = csv.DictReader(io.StringIO(csv_block), delimiter=sep)
        h = [c.strip().strip('"') for c in (reader.fieldnames or [])]
        reader.fieldnames = h          # noms nettoyés
        print(f"  i colonnes : {h[:8]}")
        c_nom    = detect_col(h, {"nom usuel", "nom"})
        c_prenom = detect_col(h, {"prenom usuel", "prénom usuel", "prenom"})
        c_grp    = detect_col(h, {"groupe politique", "groupe_politique", "groupe"})
        if not c_nom or not c_grp:
            print(f"  ! colonnes attendues introuvables. Colonnes disponibles : {h}")
        else:
            n = 0
            for r in reader:
                nom   = norm(str(r.get(c_nom, "") or ""))
                prenom = norm(str(r.get(c_prenom, "") or "")) if c_prenom else ""
                grp   = str(r.get(c_grp, "") or "").strip()
                if nom and grp:
                    rows[nom] = grp
                    if prenom:
                        rows[f"{prenom} {nom}"] = grp
                    n += 1
            sources.append(f"senateurs.csv : {n} sénateurs (sep='{sep}')")
else:
    print("  ! config/senateurs.csv absent")


# ── 2. Députés actifs (UTF-8, Datan) ─────────────────────────────────────────
f_dep = Path("config/deputes.csv")
if f_dep.exists():
    with open(f_dep, encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)
        h = reader.fieldnames or []
        c_nom    = detect_col(h, {"nom"})
        c_prenom = detect_col(h, {"prenom", "prénom"})
        c_grp    = detect_col(h, {"groupeabrev", "groupe_abrev",
                                  "groupe", "nuancepol", "groupe_politique"})
        n = 0
        for r in reader:
            nom    = norm(r.get(c_nom, ""))
            prenom = norm(r.get(c_prenom, "")) if c_prenom else ""
            grp    = r.get(c_grp, "").strip()
            if nom and grp:
                rows[nom] = grp
                if prenom:
                    rows[f"{prenom} {nom}"] = grp
                n += 1
        sources.append(f"deputes.csv : {n} députés actifs (17e lég.)")
else:
    print("  ! config/deputes.csv absent")


# ── 3. Roster manuel — fallback uniquement pour les absents ──────────────────
f_man = Path("config/roster_manuel.csv")
if f_man.exists():
    n_added = 0
    with open(f_man, encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            nom_cle = r.get("nom_cle", "").strip()
            parti   = r.get("parti_brut", "").strip()
            if nom_cle.startswith("#") or not parti:
                continue
            key = norm(nom_cle)
            if key not in rows:   # seulement si absent des sources officielles
                rows[key] = parti
                n_added += 1
    sources.append(f"roster_manuel.csv : {n_added} entrées ajoutées en fallback")
else:
    print("  i config/roster_manuel.csv absent (optionnel)")


# ── Écriture ──────────────────────────────────────────────────────────────────
with open(OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["nom_cle", "parti_brut"])
    for k, v in sorted(rows.items()):
        w.writerow([k, v])

print()
for s in sources:
    print(f"  + {s}")
print(f"\nroster.csv écrit : {len(rows)} entrées totales → {OUT}")
print("Lance ensuite : python src/build_csv.py")