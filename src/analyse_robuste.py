"""
Analyse statistique ROBUSTE des hypothèses H1-H4 du mémoire PFAS.

Répond aux objections méthodologiques classiques :
  1. Dépendance intra-locuteur : test de robustesse en agrégeant par locuteur
     (1 orateur = 1 observation = sa position dominante).
  2. Fiabilité des sources : les codes peu fiables en auto (A3, B3, B5, D2)
     sont rapportés UNIQUEMENT sur le gold standard.
  3. Test formel de H3/H4 : régression logistique pays + parti sur P(agir|A1),
     pour voir lequel garde un effet en contrôlant l'autre.
  4. Tests multiples : correction de Bonferroni signalée.

Sources :
  - corpus_classified.csv : fréquences sur codes FIABLES (A0,A1,A2,B0,B1,B2,D0,D1)
  - gold_120.csv          : tous codes, y compris rares

Usage :
    python src/analyse_robuste.py
"""
from __future__ import annotations
import argparse
import pandas as pd
import numpy as np
from pathlib import Path
from scipy.stats import chi2_contingency

CORPUS = Path("data/processed/corpus_classified.csv")
GOLD = Path("data/processed/gold_120.csv")

SEUIL_CELLULE = 10
# codes jugés non fiables en classification auto (F1 < 0.40 à l'évaluation)
CODES_FAIBLES = {"A": ["A3"], "B": ["B3", "B5"], "D": ["D2"]}
N_TESTS = 4  # H1, H2, H3-FR, H3-US → pour Bonferroni


def cramers_v(tab):
    chi2 = chi2_contingency(tab)[0]
    n = tab.sum().sum()
    r, k = tab.shape
    return (chi2 / n / max(min(k - 1, r - 1), 1)) ** 0.5


def interpret_v(v):
    return ("négligeable" if v < 0.1 else "faible" if v < 0.3
            else "modéré" if v < 0.5 else "fort")


def test_croise(df, ligne, colonne, titre, alpha=0.05):
    print(f"\n{'='*64}\n{titre}\n{'='*64}")
    tab = pd.crosstab(df[ligne], df[colonne])
    prop = pd.crosstab(df[ligne], df[colonne], normalize="index") * 100
    print("\nProportions par ligne (%) :")
    print(prop.round(1).to_string())

    petites = int((tab < SEUIL_CELLULE).sum().sum())
    if petites:
        print(f"\n  [!] {petites} cellule(s) < {SEUIL_CELLULE} (prudence)")

    if tab.shape[0] >= 2 and tab.shape[1] >= 2:
        chi2, p, dof, _ = chi2_contingency(tab)
        v = cramers_v(tab)
        alpha_bonf = alpha / N_TESTS
        sig = p < alpha
        sig_bonf = p < alpha_bonf
        print(f"\n  χ²({dof})={chi2:.1f}  p={p:.4f}  V de Cramér={v:.3f} ({interpret_v(v)})")
        print(f"  Significatif à 0,05 : {'OUI' if sig else 'non'}"
              f"  |  après Bonferroni (0,05/{N_TESTS}={alpha_bonf:.3f}) : "
              f"{'OUI' if sig_bonf else 'non'}")
        return p, v
    return None, None


def robustesse_locuteur(df, titre):
    """Réduit chaque locuteur à sa position A dominante, puis re-teste pays×A."""
    print(f"\n{'-'*64}\nTEST DE ROBUSTESSE — 1 locuteur = 1 observation\n{'-'*64}")
    # position dominante de chaque locuteur
    dom = (df.groupby(["pays", "locuteur"])["A"]
             .agg(lambda s: s.value_counts().index[0])
             .reset_index())
    print(f"  Locuteurs uniques : {len(dom)} "
          f"(FR={sum(dom.pays=='FR')}, US={sum(dom.pays=='US')})")
    tab = pd.crosstab(dom["pays"], dom["A"])
    prop = pd.crosstab(dom["pays"], dom["A"], normalize="index") * 100
    print("\n  Position dominante par pays (%) :")
    print(prop.round(1).to_string())
    if tab.shape[0] >= 2 and tab.shape[1] >= 2:
        chi2, p, dof, _ = chi2_contingency(tab)
        v = cramers_v(tab)
        print(f"\n  χ²({dof})={chi2:.1f}  p={p:.4f}  V={v:.3f} ({interpret_v(v)})")
        print("  → Si l'effet survit ici, il n'est pas un artefact "
              "d'orateurs prolixes.")


def regression_h3(df):
    """
    Régression logistique : P(A1 = agir maintenant) ~ pays + bloc politique.
    Montre lequel du pays ou du bloc garde un effet en contrôlant l'autre.
    """
    print(f"\n{'='*64}\nH3/H4 — TEST FORMEL : régression logistique\n{'='*64}")
    try:
        import statsmodels.formula.api as smf
    except ImportError:
        print("  statsmodels non installé : pip install statsmodels")
        return

    d = df.copy()
    d["agir"] = (d["A"] == "A1").astype(int)
    # bloc politique simplifié (gauche/droite) pour comparabilité FR/US
    gauche = {"gauche", "gauche_radicale", "ecologiste"}
    droite = {"droite", "droite_radicale", "centre"}
    d["bloc"] = d["parti"].apply(
        lambda p: "gauche" if p in gauche else "droite" if p in droite else np.nan)
    d = d.dropna(subset=["bloc"])
    d["pays"] = pd.Categorical(d["pays"], categories=["US", "FR"])
    d["bloc"] = pd.Categorical(d["bloc"], categories=["droite", "gauche"])

    print(f"  N = {len(d)} (référence : US, droite)")
    try:
        m = smf.logit("agir ~ pays + bloc", data=d).fit(disp=0)
        print("\n  Coefficients (log-odds) :")
        for nom, coef, p in zip(m.params.index, m.params.values, m.pvalues.values):
            star = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
            odds = np.exp(coef)
            print(f"    {nom:22} β={coef:+.2f}  OR={odds:4.2f}  p={p:.3f} {star}")
        print("\n  Lecture : comparer l'ampleur (OR) et la significativité du")
        print("  coefficient PAYS vs celui du BLOC politique. Le plus fort")
        print("  des deux est le meilleur prédicteur de la disposition à agir.")
    except Exception as e:
        print(f"  Régression impossible : {e}")


def main():
    corpus = pd.read_csv(CORPUS, encoding="utf-8-sig", dtype=str)
    corpus = corpus[corpus["A"].notna() & (corpus["A"].str.strip() != "")]
    gold = pd.read_csv(GOLD, encoding="utf-8-sig", dtype=str)
    gold = gold[gold["A"].notna() & (gold["A"].str.strip() != "")]

    print(f"Corpus auto : {len(corpus)} | Gold : {len(gold)}")
    print(f"Tests planifiés : {N_TESTS} (correction Bonferroni appliquée)")

    # H1 sur corpus, MAIS en masquant A3 (code faible)
    print("\n\n########## H1 — DIRECTION TEMPORELLE ##########")
    corpus_h1 = corpus[~corpus["A"].isin(CODES_FAIBLES["A"])]
    test_croise(corpus_h1, "pays", "A",
                "H1 sur corpus auto (codes fiables A0/A1/A2 seulement)")
    robustesse_locuteur(corpus_h1, "H1")
    print("\n  >> A3 (politiser) rapporté sur le GOLD uniquement :")
    g = pd.crosstab(gold["pays"], gold["A"], normalize="index") * 100
    print(g.round(1).to_string())

    # H2 sur gold (codes B peu fiables en auto)
    print("\n\n########## H2 — ÉMETTEUR D'AUTORITÉ ##########")
    test_croise(gold, "pays", "B",
                "H2 sur GOLD standard (B fiable uniquement ici)")

    # H3/H4 test formel
    print("\n\n########## H3/H4 — PARTI vs PAYS ##########")
    regression_h3(corpus)

    print(f"\n{'='*64}\nNOTE MÉTHODOLOGIQUE À CITER\n{'='*64}")
    print("  - p-values gonflées par la dépendance intra-locuteur :")
    print("    voir le test de robustesse (1 locuteur = 1 obs).")
    print("  - codes A3/B3/B5/D2 non fiables en auto (F1<0.40) :")
    print("    rapportés sur le gold standard uniquement.")
    print("  - correction de Bonferroni appliquée aux tests principaux.")


if __name__ == "__main__":
    main()
