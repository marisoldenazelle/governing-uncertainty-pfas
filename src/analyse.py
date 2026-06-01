"""
Analyse statistique des hypothèses H1-H4 du mémoire PFAS.

Sources combinées :
  - corpus_classified.csv : 1006 interventions (codes auto, fiables sur A/B fréquents)
  - gold_final.csv        : 120 interventions (codes humains, fiables sur tous codes)

Pour les fréquences globales (H1, H2) on utilise le corpus complet.
Pour les codes rares/difficiles (A3, B3, B5, D2) on signale qu'il faut se référer
au gold standard.

Tests :
  H1 : pays (FR/US) × direction temporelle A   → χ², V de Cramér
  H2 : pays (FR/US) × émetteur d'autorité B     → χ², V de Cramér
  H3/H4 : variation partisane vs nationale       → A × famille politique par pays

Règle : toute cellule < 10 occurrences est rapportée mais signalée comme non
robuste statistiquement.

Usage :
    python src/analyse.py
    python src/analyse.py --source gold      (analyse sur le gold uniquement)
"""
from __future__ import annotations
import argparse
import pandas as pd
from pathlib import Path
from scipy.stats import chi2_contingency

CORPUS = Path("data/processed/corpus_classified.csv")
GOLD = Path("data/processed/gold_120.csv")

SEUIL_CELLULE = 10   # en-dessous : rapporté mais non testé


def cramers_v(confusion):
    chi2 = chi2_contingency(confusion)[0]
    n = confusion.sum().sum()
    r, k = confusion.shape
    phi2 = chi2 / n
    return (phi2 / min(k - 1, r - 1)) ** 0.5 if min(k - 1, r - 1) > 0 else 0


def interpret_v(v):
    if v < 0.1: return "négligeable"
    if v < 0.3: return "faible"
    if v < 0.5: return "modéré"
    return "fort"


def croise(df, ligne, colonne, titre):
    print(f"\n{'='*60}\n{titre}\n{'='*60}")
    tab = pd.crosstab(df[ligne], df[colonne])
    print("\nEffectifs :")
    print(tab.to_string())

    # proportions en ligne (%)
    prop = pd.crosstab(df[ligne], df[colonne], normalize="index") * 100
    print("\nProportions par ligne (%) :")
    print(prop.round(1).to_string())

    # cellules trop petites
    petites = (tab < SEUIL_CELLULE).sum().sum()
    if petites:
        print(f"\n  /!\\ {petites} cellule(s) < {SEUIL_CELLULE} occurrences "
              f"(résultats à interpréter avec prudence)")

    # test du chi2 si la table est valide
    if tab.shape[0] >= 2 and tab.shape[1] >= 2:
        chi2, p, dof, _ = chi2_contingency(tab)
        v = cramers_v(tab)
        print(f"\n  χ²({dof}) = {chi2:.1f}   p = {p:.4f}   "
              f"V de Cramér = {v:.3f} ({interpret_v(v)})")
        sig = "SIGNIFICATIF" if p < 0.05 else "NON significatif"
        print(f"  → Lien {sig} au seuil 0,05")
        return p, v
    return None, None


def main(source):
    print(f"Source : {source}")
    if source == "gold":
        df = pd.read_csv(GOLD, encoding="utf-8-sig", dtype=str)
    elif source == "corpus":
        df = pd.read_csv(CORPUS, encoding="utf-8-sig", dtype=str)
    else:  # combine : corpus pour fréquences
        df = pd.read_csv(CORPUS, encoding="utf-8-sig", dtype=str)

    # nettoyage : retirer les lignes sans code
    df = df[df["A"].notna() & (df["A"].str.strip() != "")]
    print(f"Interventions analysées : {len(df)}")
    print(f"  FR : {(df['pays']=='FR').sum()} | US : {(df['pays']=='US').sum()}")

    # ── H1 : pays × direction temporelle A ───────────────────────────────────
    p1, v1 = croise(df, "pays", "A",
                    "H1 — Direction temporelle face à l'incertitude (pays × A)")
    print("\n  Lecture H1 : si FR concentre A1 (agir) et US concentre A2 (différer),")
    print("  l'hypothèse d'une asymétrie nationale est soutenue.")

    # ── H2 : pays × émetteur d'autorité B ─────────────────────────────────────
    p2, v2 = croise(df, "pays", "B",
                    "H2 — Émetteur d'autorité invoqué (pays × B)")
    print("\n  Lecture H2 : des profils d'autorité différents entre pays")
    print("  soutiennent l'idée d'épistémologies civiques distinctes (Jasanoff).")

    # ── H3/H4 : variation partisane vs nationale ─────────────────────────────
    print(f"\n{'='*60}\nH3/H4 — Le parti explique-t-il mieux que le pays ?\n{'='*60}")
    print("\nDirection temporelle A par famille politique, DANS CHAQUE PAYS :")
    for pays in ["FR", "US"]:
        sub = df[df["pays"] == pays]
        print(f"\n--- {pays} ---")
        tab = pd.crosstab(sub["parti"], sub["A"], normalize="index") * 100
        print(tab.round(1).to_string())

    print("\n  Lecture H3/H4 : si la variation entre familles politiques (lignes)")
    print("  est aussi forte que la variation entre pays observée en H1, alors")
    print("  le clivage est (aussi) partisan. Comparer l'amplitude des écarts.")

    # ── Synthèse ─────────────────────────────────────────────────────────────
    print(f"\n{'='*60}\nSYNTHÈSE\n{'='*60}")
    if p1 is not None:
        print(f"  H1 (pays×A) : V={v1:.3f} ({interpret_v(v1)}), "
              f"p={'<0.05 ✓' if p1 < 0.05 else '≥0.05 ✗'}")
    if p2 is not None:
        print(f"  H2 (pays×B) : V={v2:.3f} ({interpret_v(v2)}), "
              f"p={'<0.05 ✓' if p2 < 0.05 else '≥0.05 ✗'}")
    print("\n  Rappel : codes rares (A3, B3, B5, D2) à vérifier sur le gold standard")
    print("  (python src/analyse.py --source gold) car peu fiables en automatique.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["combine", "corpus", "gold"],
                    default="combine")
    a = ap.parse_args()
    main(a.source)
