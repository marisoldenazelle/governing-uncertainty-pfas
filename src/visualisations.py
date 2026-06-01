#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script unique de production des visualisations du mémoire PFAS.

Lit les CSV produits par le pipeline et génère quatre figures (PNG 300 dpi + PDF)
dans le dossier figures/ :

  fig1_A1_par_bloc      : % "agir maintenant" (A1) par famille politique, FR vs US
                          → figure phare de H3 (le clivage est partisan, pas national)
  fig2_autorites_pays   : émetteurs d'autorité (dim. B) par pays
                          → H2 / Jasanoff (US agency-centric vs FR juridico-politique)
  fig3_forest_OR        : odds ratios de la régression logistique P(A1) ~ pays + bloc
                          → H3/H4 (le bloc politique prédit, pas le pays)
  fig4_heatmap_A        : heatmap direction temporelle (A) × famille politique
                          → vue d'ensemble du dégradé idéologique
  fig5_A_par_pays       : direction temporelle (A) par PAYS seulement (vue agrégée)
                          → figure "naïve" : FR et US semblent identiques, à déconstruire
                            par la figure 1 (la moyenne nationale masque le clivage partisan)
  fig6_autorites_bloc   : émetteurs d'autorité (B) par bloc politique, dans chaque pays
                          → montre que B reste structuré par le PAYS, pas par le bloc
                            (symétrique inverse de la dimension A)

Sources :
  - data/processed/corpus_classified.csv : dimensions A (codes fiables) + parti + pays
  - data/processed/gold_120.csv          : dimension B (codes humains fiables)

Usage :
    python src/visualisations.py
    python src/visualisations.py --gold data/processed/gold_final.csv
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl

# ── Style global cohérent ────────────────────────────────────────────────────
mpl.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "figure.dpi": 110,
})

# Palette pays
C_FR = "#2B6CB0"   # bleu
C_US = "#C53030"   # rouge
# Palette blocs (du plus à gauche au plus à droite)
PALETTE_BLOC = {
    "gauche_radicale": "#9B2226",
    "gauche":          "#BB3E03",
    "ecologiste":      "#2D6A4F",
    "centre":          "#E9C46A",
    "droite":          "#457B9D",
    "droite_radicale": "#1D3557",
}

# Ordre idéologique gauche → droite (FR), puis US
ORDRE_BLOC_FR = ["gauche_radicale", "gauche", "ecologiste", "centre", "droite", "droite_radicale"]
LABELS_A = {"A0": "A0\naucun", "A1": "A1\nagir", "A2": "A2\ndifférer", "A3": "A3\npolitiser"}
LABELS_B = {"B0": "B0\naucun", "B1": "B1\nscience", "B2": "B2\nagence",
            "B3": "B3\nindustrie", "B4": "B4\nsociété civ.", "B5": "B5\njuridique"}

FIGDIR = Path("figures")


def charger(corpus_path, gold_path):
    corpus = pd.read_csv(corpus_path, encoding="utf-8-sig", dtype=str)
    corpus = corpus[corpus["A"].notna() & (corpus["A"].str.strip() != "")]
    gold = pd.read_csv(gold_path, encoding="utf-8-sig", dtype=str)
    gold = gold[gold["A"].notna() & (gold["A"].str.strip() != "")]
    return corpus, gold


def sauver(fig, nom):
    FIGDIR.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FIGDIR / f"{nom}.{ext}", dpi=300, bbox_inches="tight")
    print(f"  ✓ figures/{nom}.png et .pdf")


# ── Figure 1 : % A1 par famille politique, FR vs US (figure phare H3) ────────
def fig1_a1_par_bloc(corpus):
    df = corpus.copy()
    # % de A1 par (pays, parti)
    grp = (df.assign(estA1=(df["A"] == "A1").astype(int))
             .groupby(["pays", "parti"])
             .agg(pct=("estA1", "mean"), n=("estA1", "size"))
             .reset_index())
    grp["pct"] *= 100
    grp.to_csv(FIGDIR / "fig1_A1_par_bloc.csv", encoding="utf-8-sig", index=False)

    fig, ax = plt.subplots(figsize=(11, 5.5))

    # FR : ordonné idéologiquement
    fr = grp[grp["pays"] == "FR"].set_index("parti").reindex(ORDRE_BLOC_FR).dropna(subset=["pct"])
    x_fr = np.arange(len(fr))
    ax.bar(x_fr, fr["pct"], color=[PALETTE_BLOC.get(b, "#999") for b in fr.index],
           width=0.7, edgecolor="white")
    for xi, (b, row) in zip(x_fr, fr.iterrows()):
        ax.text(xi, row["pct"] + 1.5, f'{row["pct"]:.0f}%', ha="center", fontsize=9)
        ax.text(xi, -6, f'n={int(row["n"])}', ha="center", fontsize=7, color="#666")

    # US : à droite, séparé visuellement
    us = grp[grp["pays"] == "US"]
    us = us[us["parti"].isin(["gauche", "droite"])].set_index("parti").reindex(["gauche", "droite"]).dropna(subset=["pct"])
    x_us = np.arange(len(us)) + len(fr) + 1
    ax.bar(x_us, us["pct"], color=[PALETTE_BLOC.get(b, "#999") for b in us.index],
           width=0.7, edgecolor="white", hatch="//")
    for xi, (b, row) in zip(x_us, us.iterrows()):
        ax.text(xi, row["pct"] + 1.5, f'{row["pct"]:.0f}%', ha="center", fontsize=9)
        ax.text(xi, -6, f'n={int(row["n"])}', ha="center", fontsize=7, color="#666")

    # séparateur FR | US
    ax.axvline(len(fr) + 0.0, color="#ccc", linestyle="--", linewidth=1)
    ax.text(len(fr)/2 - 0.5, 92, "FRANCE", ha="center", fontweight="bold", color="#444")
    ax.text(len(fr) + 1.5, 92, "ÉTATS-UNIS\n(hachuré)", ha="center", fontweight="bold", color="#444")

    labels = [b.replace("_", "\n") for b in fr.index] + [b for b in us.index]
    ax.set_xticks(list(x_fr) + list(x_us))
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(-9, 100)
    ax.set_ylabel("% d'interventions « agir maintenant » (A1)")
    ax.set_title("Disposition à agir face à l'incertitude, par famille politique\n"
                 "La gauche des deux pays se ressemble ; la droite des deux pays aussi")
    sauver(fig, "fig1_A1_par_bloc")
    plt.close(fig)


# ── Figure 2 : émetteurs d'autorité par pays (H2 / Jasanoff) ─────────────────
def fig2_autorites_pays(gold):
    codes_B = ["B0", "B1", "B2", "B3", "B4", "B5"]
    prop = (pd.crosstab(gold["pays"], gold["B"], normalize="index") * 100)
    prop = prop.reindex(columns=codes_B, fill_value=0)
    prop.to_csv(FIGDIR / "fig2_autorites_pays.csv", encoding="utf-8-sig")

    x = np.arange(len(codes_B))
    w = 0.38
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(x - w/2, prop.loc["FR"], w, label="France", color=C_FR, edgecolor="white")
    ax.bar(x + w/2, prop.loc["US"], w, label="États-Unis", color=C_US, edgecolor="white")

    # mise en valeur des deux écarts clés
    for i, code in enumerate(codes_B):
        if code in ("B2", "B5"):
            ax.axvspan(i - 0.5, i + 0.5, color="#FFF3CD", alpha=0.5, zorder=0)

    for i, code in enumerate(codes_B):
        ax.text(i - w/2, prop.loc["FR", code] + 1, f'{prop.loc["FR", code]:.0f}', ha="center", fontsize=8, color=C_FR)
        ax.text(i + w/2, prop.loc["US", code] + 1, f'{prop.loc["US", code]:.0f}', ha="center", fontsize=8, color=C_US)

    ax.set_xticks(x)
    ax.set_xticklabels([LABELS_B[c] for c in codes_B], fontsize=9)
    ax.set_ylabel("% d'interventions (gold standard)")
    ax.set_title("Émetteur d'autorité invoqué, par pays\n"
                 "États-Unis : centré sur les agences (B2) ; France : registre juridique (B5)")
    ax.legend(frameon=False)
    sauver(fig, "fig2_autorites_pays")
    plt.close(fig)


# ── Figure 3 : forest plot des odds ratios (H3/H4) ───────────────────────────
def fig3_forest_OR(corpus):
    try:
        import statsmodels.formula.api as smf
    except ImportError:
        print("  (statsmodels manquant : figure 3 ignorée)")
        return
    d = corpus.copy()
    d["agir"] = (d["A"] == "A1").astype(int)
    gauche = {"gauche", "gauche_radicale", "ecologiste"}
    droite = {"droite", "droite_radicale", "centre"}
    d["bloc"] = d["parti"].apply(lambda p: "gauche" if p in gauche else "droite" if p in droite else np.nan)
    d = d.dropna(subset=["bloc"])
    d["pays"] = pd.Categorical(d["pays"], categories=["US", "FR"])
    d["bloc"] = pd.Categorical(d["bloc"], categories=["droite", "gauche"])
    m = smf.logit("agir ~ pays + bloc", data=d).fit(disp=0)

    params = m.params
    ci = m.conf_int()
    termes = [t for t in params.index if t != "Intercept"]
    noms = {"pays[T.FR]": "Pays = France\n(réf. États-Unis)",
            "bloc[T.gauche]": "Bloc = gauche\n(réf. droite)"}

    or_vals = np.exp(params[termes])
    or_low = np.exp(ci.loc[termes, 0])
    or_high = np.exp(ci.loc[termes, 1])

    fig, ax = plt.subplots(figsize=(9, 3.6))
    # espacement vertical des lignes avec marge en haut pour le titre
    y = np.arange(len(termes))[::-1].astype(float)
    for yi, t in zip(y, termes):
        col = "#C53030" if "bloc" in t else "#2B6CB0"
        ax.plot([or_low[t], or_high[t]], [yi, yi], color=col, lw=2.5)
        ax.plot(or_vals[t], yi, "o", color=col, ms=11)
        ax.text(or_vals[t], yi + 0.22, f'OR = {or_vals[t]:.2f}', ha="center", fontsize=10, fontweight="bold")
        p = m.pvalues[t]
        sig = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
        ax.text(or_high[t] * 1.15, yi, sig, va="center", fontsize=9, color="#555")

    ax.axvline(1, color="#333", linestyle="--", lw=1)
    ax.text(1, -0.55, "OR = 1 (pas d'effet)", ha="center", fontsize=8, color="#333")
    ax.set_yticks(y)
    ax.set_yticklabels([noms.get(t, t) for t in termes], fontsize=9)
    ax.set_ylim(-0.7, len(termes) - 0.15)
    ax.set_xlabel("Odds ratio de plaider « agir maintenant » (échelle log)")
    ax.set_xscale("log")
    ax.set_title("Ce qui prédit la disposition à agir : le bloc politique, pas le pays",
                 pad=16)
    pd.DataFrame({
        "terme": termes,
        "OR": or_vals.values,
        "CI_bas": or_low.values,
        "CI_haut": or_high.values,
        "p_valeur": [m.pvalues[t] for t in termes]
    }).to_csv(FIGDIR / "fig3_forest_OR.csv", encoding="utf-8-sig", index=False)
    sauver(fig, "fig3_forest_OR")
    plt.close(fig)


# ── Figure 4 : heatmap direction temporelle × famille politique ──────────────
def fig4_heatmap_A(corpus):
    codes_A = ["A0", "A1", "A2", "A3"]
    # familles ordonnées : FR gauche→droite puis US
    df = corpus.copy()
    df["cle"] = df["pays"] + " · " + df["parti"]
    ordre = ([f"FR · {b}" for b in ORDRE_BLOC_FR] +
             ["US · gauche", "US · droite"])
    prop = pd.crosstab(df["cle"], df["A"], normalize="index") * 100
    prop = prop.reindex(index=[o for o in ordre if o in prop.index],
                        columns=codes_A, fill_value=0)
    prop.to_csv(FIGDIR / "fig4_heatmap_A.csv", encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(prop.values, cmap="RdYlGn_r", aspect="auto", vmin=0, vmax=80)
    ax.set_xticks(range(len(codes_A)))
    ax.set_xticklabels([LABELS_A[c] for c in codes_A])
    ax.set_yticks(range(len(prop.index)))
    ax.set_yticklabels(prop.index, fontsize=9)
    for i in range(prop.shape[0]):
        for j in range(prop.shape[1]):
            v = prop.values[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center",
                    color="white" if v > 45 else "black", fontsize=9)
    cbar = fig.colorbar(im, ax=ax, shrink=0.7)
    cbar.set_label("% des interventions de la famille")
    ax.set_title("Direction temporelle par famille politique\n"
                 "Le dégradé gauche→droite traverse les deux pays")
    sauver(fig, "fig4_heatmap_A")
    plt.close(fig)


# ── Figure 5 : direction temporelle par PAYS seulement (vue naïve à déconstruire) ──
def fig5_A_par_pays(corpus):
    codes_A = ["A0", "A1", "A2", "A3"]
    prop = pd.crosstab(corpus["pays"], corpus["A"], normalize="index") * 100
    prop = prop.reindex(index=["FR", "US"], columns=codes_A, fill_value=0)
    prop.to_csv(FIGDIR / "fig5_A_par_pays.csv", encoding="utf-8-sig")

    x = np.arange(len(codes_A))
    w = 0.38
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(x - w/2, prop.loc["FR"], w, label="France", color=C_FR, edgecolor="white")
    ax.bar(x + w/2, prop.loc["US"], w, label="États-Unis", color=C_US, edgecolor="white")
    for i, code in enumerate(codes_A):
        ax.text(i - w/2, prop.loc["FR", code] + 1, f'{prop.loc["FR", code]:.0f}', ha="center", fontsize=8, color=C_FR)
        ax.text(i + w/2, prop.loc["US", code] + 1, f'{prop.loc["US", code]:.0f}', ha="center", fontsize=8, color=C_US)
    # souligner la quasi-égalité sur A1
    ax.axvspan(0.5, 1.5, color="#FFF3CD", alpha=0.5, zorder=0)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS_A[c] for c in codes_A], fontsize=9)
    ax.set_ylabel("% d'interventions")
    ax.set_title("Direction temporelle par pays (vue agrégée)\n"
                 "Au niveau national, FR et US se ressemblent sur « agir » (A1) —\n"
                 "mais cette moyenne masque le clivage partisan (cf. figure 1)")
    ax.legend(frameon=False)
    sauver(fig, "fig5_A_par_pays")
    plt.close(fig)


# ── Figure 6 : émetteurs d'autorité par bloc, dans chaque pays (B reste national) ──
def fig6_autorites_bloc(gold):
    codes_B = ["B0", "B1", "B2", "B3", "B4", "B5"]
    d = gold.copy()
    gauche = {"gauche", "gauche_radicale", "ecologiste"}
    droite = {"droite", "droite_radicale", "centre"}
    d["bloc"] = d["parti"].apply(lambda p: "gauche" if p in gauche else "droite" if p in droite else np.nan)
    d = d.dropna(subset=["bloc"])
    d["groupe"] = d["pays"] + " · " + d["bloc"]
    ordre = ["FR · gauche", "FR · droite", "US · gauche", "US · droite"]

    prop = pd.crosstab(d["groupe"], d["B"], normalize="index") * 100
    prop = prop.reindex(index=[o for o in ordre if o in prop.index],
                        columns=codes_B, fill_value=0)
    prop.to_csv(FIGDIR / "fig6_autorites_bloc.csv", encoding="utf-8-sig")

    x = np.arange(len(codes_B))
    n = len(prop.index)
    w = 0.8 / n
    couleurs = {"FR · gauche": "#2B6CB0", "FR · droite": "#90CDF4",
                "US · gauche": "#C53030", "US · droite": "#FEB2B2"}
    fig, ax = plt.subplots(figsize=(11, 5))
    for k, grp in enumerate(prop.index):
        ax.bar(x + (k - (n-1)/2) * w, prop.loc[grp], w,
               label=grp, color=couleurs.get(grp, "#999"), edgecolor="white")
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS_B[c] for c in codes_B], fontsize=9)
    ax.set_ylabel("% d'interventions (gold standard)")
    ax.set_title("Émetteur d'autorité par bloc politique, dans chaque pays\n"
                 "Le profil d'autorité dépend du PAYS (couleur), pas du bloc :\n"
                 "les deux blocs d'un même pays se ressemblent")
    ax.legend(frameon=False, ncol=2, fontsize=9)
    sauver(fig, "fig6_autorites_bloc")
    plt.close(fig)


def main(corpus_path, gold_path):
    FIGDIR.mkdir(parents=True, exist_ok=True)  
    corpus, gold = charger(corpus_path, gold_path)
    print(f"Corpus : {len(corpus)} | Gold : {len(gold)}")
    print("Génération des figures :")
    fig1_a1_par_bloc(corpus)
    fig2_autorites_pays(gold)
    fig3_forest_OR(corpus)
    fig4_heatmap_A(corpus)
    fig5_A_par_pays(corpus)
    fig6_autorites_bloc(gold)
    print("Terminé. Six figures dans figures/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="data/processed/corpus_classified.csv")
    ap.add_argument("--gold", default="data/processed/gold_120.csv")
    a = ap.parse_args()
    main(a.corpus, a.gold)
