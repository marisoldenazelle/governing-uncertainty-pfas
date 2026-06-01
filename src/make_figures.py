"""
Kappa inter-annotateur + figures du mémoire.

Complète evaluate.py (qui affiche les métriques en console). Ce script :
  1. calcule le kappa de Cohen inter-annotateur (pilote double-codé) ;
  2. régénère les deux figures du mémoire en respectant EXACTEMENT le
     protocole d'evaluate.py (jeu gold_eval, n=104, prédictions vides
     comptées comme erreurs — d'où F1 macro = 0,542).

Usage :
    python src/make_figures.py

Dépendances : matplotlib (voir requirements.txt). Le reste est stdlib.
"""
from __future__ import annotations
import csv
from pathlib import Path
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GOLD = Path("data/processed/gold_120.csv")
CLASSIFIED = Path("data/processed/corpus_classified.csv")
PILOT_A = Path("data/processed/pilote_marisol.csv")
PILOT_B = Path("data/processed/pilote_cannele.csv")
OUTDIR = Path("figures")

DIMS = ["A", "B", "D"]
FLAGS = ["delegation", "demarcation", "jurisdiction", "litigation"]
CODES = {
    "A": ["A0", "A1", "A2", "A3"],
    "B": ["B0", "B1", "B2", "B3", "B4", "B5"],
    "D": ["D0", "D1", "D2", "D3", "D4"],
}


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


# ----------------------------------------------------------------------
# 1. Kappa de Cohen (inter-annotateur)
# ----------------------------------------------------------------------
def cohen_kappa(y1, y2):
    """Kappa de Cohen entre deux listes de codes (stdlib, sans dépendance)."""
    n = len(y1)
    if n == 0:
        return 0.0
    po = sum(a == b for a, b in zip(y1, y2)) / n
    labels = set(y1) | set(y2)
    c1, c2 = Counter(y1), Counter(y2)
    pe = sum((c1[l] / n) * (c2[l] / n) for l in labels)
    return (po - pe) / (1 - pe) if (1 - pe) else 1.0


def kappa_report(pilot_a, pilot_b):
    shared = [i for i in pilot_a if i in pilot_b]
    print(f"== Kappa de Cohen (inter-annotateur, n={len(shared)}) ==")
    abd = []
    for col in DIMS + FLAGS:
        if col not in next(iter(pilot_a.values())):
            continue
        y1 = [pilot_a[i].get(col, "") for i in shared]
        y2 = [pilot_b[i].get(col, "") for i in shared]
        # on ignore les paires où l'un des deux est vide
        pairs = [(a, b) for a, b in zip(y1, y2) if a != "" and b != ""]
        if not pairs:
            continue
        k = cohen_kappa([a for a, _ in pairs], [b for _, b in pairs])
        tag = "" if col in DIMS else "  [drapeau]"
        print(f"   {col:12} {k:6.3f}{tag}")
        if col in DIMS:
            abd.append(k)
    print(f"   {'moyenne A/B/D':12} {sum(abd)/len(abd):6.3f}")


# ----------------------------------------------------------------------
# 2. F1 par code — protocole IDENTIQUE à evaluate.py (n=104, vides inclus)
# ----------------------------------------------------------------------
def eval_ids(gold, clf):
    return sorted(
        i for i, r in clf.items()
        if r.get("source") == "gold_eval" and i in gold and gold[i].get("A")
    )


def f1_per_code(gold, clf, ids, col):
    y_true = [gold[i].get(col, "") for i in ids]
    y_pred = [clf[i].get(col, "") for i in ids]
    out = {}
    for lab in CODES[col]:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p == lab)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != lab and p == lab)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p != lab)
        prec = tp / (tp + fp) if (tp + fp) else 0
        rec = tp / (tp + fn) if (tp + fn) else 0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0
        support = sum(1 for t in y_true if t == lab)
        out[lab] = (f1, support)
    return out


# ----------------------------------------------------------------------
# 3. Figures
# ----------------------------------------------------------------------
def plot_confusion(gold, clf, ids, outpath):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, col in zip(axes, DIMS):
        labels = CODES[col]
        idx = {l: k for k, l in enumerate(labels)}
        m = [[0] * len(labels) for _ in labels]
        for i in ids:
            t, p = gold[i].get(col, ""), clf[i].get(col, "")
            if t in idx and p in idx:
                m[idx[t]][idx[p]] += 1
        mx = max((max(row) for row in m), default=1)
        ax.imshow(m, cmap="Blues")
        ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, fontsize=8)
        ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlabel("Prédit (LLM)", fontsize=9)
        ax.set_ylabel("Réel (gold)", fontsize=9)
        ax.set_title(f"Dimension {col}", fontsize=10)
        for r in range(len(labels)):
            for c in range(len(labels)):
                if m[r][c] > 0:
                    ax.text(c, r, m[r][c], ha="center", va="center", fontsize=8,
                            color="white" if m[r][c] > mx / 2 else "black")
    fig.tight_layout()
    fig.savefig(outpath, bbox_inches="tight")
    plt.close(fig)
    print(f"   écrit : {outpath}")


def plot_f1_bar(gold, clf, ids, outpath):
    codes, vals, sups = [], [], []
    for col in DIMS:
        for lab, (f1, s) in f1_per_code(gold, clf, ids, col).items():
            if s > 0:
                codes.append(lab); vals.append(f1); sups.append(s)
    fig, ax = plt.subplots(figsize=(9, 3.5))
    colors = ["#2c7bb6" if v >= 0.5 else "#d7191c" for v in vals]
    ax.bar(codes, vals, color=colors)
    ax.axhline(0.5, ls="--", color="gray", lw=0.8)
    ax.set_ylabel("F1"); ax.set_ylim(0, 1)
    ax.set_title("F1 par code (jeu d'évaluation réservé, n=%d)" % len(ids))
    for i, (v, s) in enumerate(zip(vals, sups)):
        ax.text(i, v + 0.02, f"{v:.2f}\n(n={s})", ha="center", fontsize=6)
    fig.tight_layout()
    fig.savefig(outpath, bbox_inches="tight")
    plt.close(fig)
    print(f"   écrit : {outpath}")


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    gold = load(GOLD)
    clf = load(CLASSIFIED)

    if PILOT_A.exists() and PILOT_B.exists():
        kappa_report(load(PILOT_A), load(PILOT_B))
    else:
        print("(pilotes introuvables — kappa non calculé)")

    ids = eval_ids(gold, clf)
    print(f"\n== Figures (jeu d'évaluation, n={len(ids)}) ==")
    plot_confusion(gold, clf, ids, OUTDIR / "confusion.pdf")
    plot_f1_bar(gold, clf, ids, OUTDIR / "f1_barplot.pdf")


if __name__ == "__main__":
    main()
