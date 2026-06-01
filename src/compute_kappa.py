"""
Calcul du Cohen's kappa entre deux annotations du gold standard.

Compare deux fichiers CSV annotés (mêmes id, colonnes A/B/D + drapeaux) et
calcule l'accord inter-annotateur par dimension. Affiche aussi la matrice de
confusion des désaccords pour identifier les catégories litigieuses à réviser.

Usage :
    python src/compute_kappa.py annotateur1.csv annotateur2.csv
"""
from __future__ import annotations
import csv, sys
from collections import Counter, defaultdict

DIMENSIONS = ["A", "B", "D", "delegation", "demarcation",
              "jurisdiction", "litigation"]

SEUILS = [(0.80, "presque parfait"), (0.61, "substantiel"),
          (0.41, "modéré"), (0.21, "passable"), (0.0, "faible")]


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def cohen_kappa(a, b):
    """a, b : listes de codes appariés."""
    n = len(a)
    if n == 0:
        return float("nan")
    cats = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[c] / n) * (cb[c] / n) for c in cats)
    if pe >= 1.0:
        return 1.0
    return (po - pe) / (1 - pe)


def label(k):
    for seuil, nom in SEUILS:
        if k >= seuil:
            return nom
    return "faible"


def desaccords(ann1, ann2, ids, col):
    """Retourne les paires de codes en désaccord, comptées."""
    pairs = Counter()
    for i in ids:
        v1, v2 = ann1[i].get(col, ""), ann2[i].get(col, "")
        if v1 != v2:
            pairs[(v1, v2)] += 1
    return pairs


def main(path1, path2):
    ann1, ann2 = load(path1), load(path2)
    ids = sorted(set(ann1) & set(ann2))
    if not ids:
        print("Aucun id commun entre les deux fichiers. Vérifie la colonne 'id'.")
        return

    n_only1, n_only2 = len(set(ann1) - set(ann2)), len(set(ann2) - set(ann1))
    print(f"Interventions appariées : {len(ids)}")
    if n_only1 or n_only2:
        print(f"  (ignorées : {n_only1} seulement dans fichier 1, "
              f"{n_only2} seulement dans fichier 2)")

    print(f"\n{'Dimension':14} {'kappa':>7}  {'accord':>7}  interprétation")
    print("-" * 50)
    kappas = {}
    for col in DIMENSIONS:
        a = [ann1[i].get(col, "") for i in ids]
        b = [ann2[i].get(col, "") for i in ids]
        if not any(a) and not any(b):
            print(f"{col:14} {'—':>7}  {'—':>7}  (non codé)")
            continue
        k = cohen_kappa(a, b)
        po = sum(x == y for x, y in zip(a, b)) / len(ids)
        kappas[col] = k
        print(f"{col:14} {k:7.3f}  {po:6.0%}   {label(k)}")

    # kappa moyen sur les 3 dimensions principales
    principales = [kappas[c] for c in ("A", "B", "D") if c in kappas]
    if principales:
        moy = sum(principales) / len(principales)
        print("-" * 50)
        print(f"{'MOYENNE A/B/D':14} {moy:7.3f}  {'':>7}  {label(moy)}")

    # désaccords détaillés sur les 3 dimensions principales
    print("\n=== Désaccords par dimension (code annotateur1 → annotateur2) ===")
    for col in ("A", "B", "D"):
        if col not in kappas:
            continue
        d = desaccords(ann1, ann2, ids, col)
        if not d:
            print(f"\n  {col} : accord parfait")
            continue
        print(f"\n  {col} : {sum(d.values())} désaccords")
        for (v1, v2), n in d.most_common(8):
            print(f"     {v1 or '∅':>4} → {v2 or '∅':<4}  ({n}x)")

    print("\n  Les catégories aux désaccords récurrents sont à clarifier dans")
    print("  le manuel d'annotation avant de compléter le gold standard.")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage : python src/compute_kappa.py annotateur1.csv annotateur2.csv")
        raise SystemExit
    main(sys.argv[1], sys.argv[2])
