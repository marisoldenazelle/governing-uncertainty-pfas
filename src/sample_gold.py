"""
Échantillonnage stratifié du gold standard, ÉQUILIBRÉ PAR PAYS.

Le gold standard n'a pas vocation à refléter la proportion du corpus complet
(déséquilibré FR/US) mais à valider la grille et entraîner la classification
de façon fiable dans les deux langues. On impose donc des quotas par pays.

Produit deux fichiers prêts à annoter (colonnes A, B, D + 4 drapeaux vides) :
  - pilote_40.csv  : 20 FR + 20 US, pour le double-codage (kappa)
  - gold_120.csv   : 60 FR + 60 US, gold standard complet (inclut le pilote)

À l'intérieur de chaque pays : stratification par chambre × famille politique,
avec ~80% de contenu argumentatif (>= seuil de mots) et ~20% de procédural.

Usage :
    python src/sample_gold.py
    python src/sample_gold.py --min-mots 30 --gold-par-pays 60 --pilote-par-pays 20
"""
from __future__ import annotations
import argparse, csv, random
from pathlib import Path
from collections import defaultdict

SRC = Path("data/processed/corpus_pfas.csv")
OUT_PILOTE = Path("data/processed/pilote_40.csv")
OUT_GOLD = Path("data/processed/gold_120.csv")

ANNOT_COLS = ["A", "B", "D", "delegation", "demarcation",
              "jurisdiction", "litigation", "note"]


def load_rows():
    with open(SRC, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def strate(r):
    """Stratification interne à un pays : chambre + famille politique."""
    return (r["chambre"], r["parti"] or "sans_parti")


def echantillon_pays(rows_pays, n, min_mots, rng):
    """
    Tire n interventions d'UN pays, en couvrant le maximum de strates
    (chambre × parti) et en réservant ~20% de procédural.
    """
    argum = [r for r in rows_pays if int(r["nb_mots"]) >= min_mots
             and r["role"] == "parlementaire"]
    proc = [r for r in rows_pays if int(r["nb_mots"]) < min_mots
            or r["role"] != "parlementaire"]

    par_strate = defaultdict(list)
    for r in argum:
        par_strate[strate(r)].append(r)
    for s in par_strate:
        rng.shuffle(par_strate[s])

    n_proc = max(1, int(n * 0.20))
    n_argum = n - n_proc

    choisis, strates = [], sorted(par_strate.keys())
    i = 0
    while len(choisis) < n_argum and any(par_strate.values()):
        s = strates[i % len(strates)]
        if par_strate[s]:
            choisis.append(par_strate[s].pop())
        i += 1
        if i > n_argum * 50:
            break

    rng.shuffle(proc)
    choisis += proc[:n_proc]

    # si une strate manque de matériel, compléter avec l'argumentatif restant
    if len(choisis) < n:
        reste = [r for s in par_strate.values() for r in s if r not in choisis]
        rng.shuffle(reste)
        choisis += reste[:n - len(choisis)]

    rng.shuffle(choisis)
    return choisis[:n]


def ecrire(rows, path):
    cols = ["id", "pays", "chambre", "genre", "locuteur", "parti", "role",
            "nb_mots", "texte"] + ANNOT_COLS
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            row = {c: r.get(c, "") for c in cols}
            for c in ANNOT_COLS:
                row[c] = ""
            w.writerow(row)


def repartition(rows, label):
    print(f"\n  Répartition {label} :")
    par_pays, par_chambre, par_parti = (defaultdict(int) for _ in range(3))
    n_argum = 0
    for r in rows:
        par_pays[r["pays"]] += 1
        par_chambre[f'{r["pays"]}/{r["chambre"]}'] += 1
        par_parti[f'{r["pays"]}/{r["parti"] or "?"}'] += 1
        if int(r["nb_mots"]) >= 30 and r["role"] == "parlementaire":
            n_argum += 1
    print(f"    par pays    : {dict(par_pays)}")
    print(f"    par chambre : {dict(par_chambre)}")
    print(f"    par parti   : {dict(sorted(par_parti.items()))}")
    print(f"    argumentatif (>=30 mots) : {n_argum}/{len(rows)}")


def main(min_mots, gold_par_pays, pilote_par_pays):
    rows = load_rows()
    print(f"Corpus chargé : {len(rows)} interventions")

    fr = [r for r in rows if r["pays"] == "FR"]
    us = [r for r in rows if r["pays"] == "US"]
    print(f"  FR disponibles : {len(fr)} | US disponibles : {len(us)}")

    if len(us) < gold_par_pays:
        print(f"\n  /!\\ ATTENTION : seulement {len(us)} interventions US disponibles, "
              f"mais {gold_par_pays} demandees. Le gold US sera plafonne a {len(us)}.")

    rng = random.Random(42)
    gold_fr = echantillon_pays(fr, gold_par_pays, min_mots, rng)
    gold_us = echantillon_pays(us, min(gold_par_pays, len(us)), min_mots, rng)

    # le pilote = sous-ensemble equilibre du gold
    pilote = gold_fr[:pilote_par_pays] + gold_us[:pilote_par_pays]
    gold = gold_fr + gold_us
    rng.shuffle(gold)
    rng.shuffle(pilote)

    ecrire(gold, OUT_GOLD)
    ecrire(pilote, OUT_PILOTE)

    repartition(gold, "gold standard")
    repartition(pilote, "pilote (double-codage)")
    print(f"\n  Ecrits : {OUT_GOLD}  ({len(gold)} lignes)")
    print(f"          {OUT_PILOTE}  ({len(pilote)} lignes)")
    print("\n  Etapes suivantes :")
    print("   1. Toi + 2e annotateur codez INDEPENDAMMENT pilote_40.csv (en aveugle)")
    print("   2. python src/compute_kappa.py vos_deux_fichiers")
    print("   3. Si kappa satisfaisant, un annotateur complete gold_120.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-mots", type=int, default=30)
    ap.add_argument("--gold-par-pays", type=int, default=60)
    ap.add_argument("--pilote-par-pays", type=int, default=20)
    a = ap.parse_args()
    main(a.min_mots, a.gold_par_pays, a.pilote_par_pays)
