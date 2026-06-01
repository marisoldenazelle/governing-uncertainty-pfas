"""
Évaluation de la classification automatique contre l'annotation humaine.

Compare les codes prédits par le LLM (dans corpus_classified.csv, lignes
source=gold_eval) aux codes humains du gold standard (gold_120.csv), sur les
items que le LLM n'a JAMAIS vus comme exemples few-shot.

Calcule, par dimension : accuracy, précision/rappel/F1 macro, et le détail
par code. Affiche aussi la matrice de confusion des erreurs.

Usage :
    python src/evaluate.py
"""
from __future__ import annotations
import csv
from pathlib import Path
from collections import Counter, defaultdict

GOLD = Path("data/processed/gold_120.csv")
CLASSIFIED = Path("data/processed/corpus_classified.csv")

DIMS = ["A", "B", "D", "delegation", "demarcation", "jurisdiction", "litigation"]


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def f1_macro(gold, pred, ids, col):
    """Précision/rappel/F1 macro + accuracy sur une dimension."""
    y_true = [gold[i].get(col, "") for i in ids]
    y_pred = [pred[i].get(col, "") for i in ids]
    n = len(ids)
    acc = sum(t == p for t, p in zip(y_true, y_pred)) / n if n else 0

    labels = sorted(set(y_true) | set(y_pred))
    f1s = []
    detail = {}
    for lab in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p == lab)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != lab and p == lab)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p != lab)
        prec = tp / (tp + fp) if (tp + fp) else 0
        rec = tp / (tp + fn) if (tp + fn) else 0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0
        support = sum(1 for t in y_true if t == lab)
        if support > 0:
            f1s.append(f1)
            detail[lab] = (prec, rec, f1, support)
    macro = sum(f1s) / len(f1s) if f1s else 0
    return acc, macro, detail


def confusion(gold, pred, ids, col):
    conf = Counter()
    for i in ids:
        t, p = gold[i].get(col, ""), pred[i].get(col, "")
        if t != p:
            conf[(t, p)] += 1
    return conf


def main():
    gold = load(GOLD)
    clf = load(CLASSIFIED)

    # items d'évaluation = source gold_eval ET annotés humainement
    eval_ids = sorted(
        i for i, r in clf.items()
        if r.get("source") == "gold_eval"
        and i in gold and gold[i].get("A")
    )
    if not eval_ids:
        print("Aucun item d'évaluation trouvé.")
        print("Vérifie que gold_120.csv est annoté et que classify.py a tourné.")
        return

    print(f"Évaluation sur {len(eval_ids)} interventions (LLM vs humain, non vues)\n")
    print(f"{'Dimension':14} {'accuracy':>9} {'F1 macro':>9}")
    print("-" * 36)
    macros = {}
    for col in DIMS:
        acc, macro, detail = f1_macro(gold, clf, eval_ids, col)
        macros[col] = macro
        print(f"{col:14} {acc:9.0%} {macro:9.3f}")

    princ = [macros[c] for c in ("A", "B", "D")]
    print("-" * 36)
    print(f"{'MOYENNE A/B/D':14} {'':>9} {sum(princ)/len(princ):9.3f}")

    # détail par code pour les 3 dimensions principales
    print("\n=== Détail par code (précision / rappel / F1 / support) ===")
    for col in ("A", "B", "D"):
        _, _, detail = f1_macro(gold, clf, eval_ids, col)
        print(f"\n  Dimension {col} :")
        for lab, (p, r, f, s) in sorted(detail.items()):
            print(f"    {lab:4}  P={p:.2f}  R={r:.2f}  F1={f:.2f}  (n={s})")

    # erreurs principales
    print("\n=== Erreurs principales (humain → LLM) ===")
    for col in ("A", "B", "D"):
        conf = confusion(gold, clf, eval_ids, col)
        if conf:
            top = ", ".join(f"{t or '∅'}→{p or '∅'} ({n}x)"
                            for (t, p), n in conf.most_common(5))
            print(f"  {col} : {top}")

    print("\n  À documenter dans le mémoire : F1 par dimension, codes les plus")
    print("  difficiles, et cohérence avec le kappa inter-annotateur humain.")


if __name__ == "__main__":
    main()
