"""
Construction du CSV unifié du corpus PFAS.

Chaîne : manifeste -> lecture du brut (HTML/PDF) -> dispatch vers le parser
-> normalisation (role + parti via roster) -> filtre des prises de parole
substantielles -> écriture du CSV unifié.

Colonnes du CSV (exigées) :
    id, pays, date, chambre, genre, locuteur, parti, role, texte, nb_mots
Colonnes de provenance ajoutées (recommandées pour la reproductibilité) :
    doc_id, parti_brut, role_brut, source_url, ordre

Usage :
    python src/build_csv.py [--min-words 15] [--roster config/roster.csv]
"""

from __future__ import annotations

import argparse
import csv
import importlib
from pathlib import Path

import yaml

from normalize import load_mappings, load_roster, enrich_and_normalize
from parsers.base import is_substantive

RAW = Path("data/raw")
OUT = Path("data/processed/corpus_pfas.csv")

CSV_COLUMNS = [
    "id", "pays", "date", "chambre", "genre", "locuteur",
    "parti", "role", "texte", "nb_mots",
    # provenance
    "doc_id", "parti_brut", "role_brut", "source_url", "ordre",
]


def load_manifest(path="config/sources.yaml") -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)["documents"]


def read_raw(doc: dict) -> str | None:
    """Lit le brut téléchargé (HTML décodé, ou texte extrait d'un PDF)."""
    html = RAW / f"{doc['doc_id']}.html"
    pdf = RAW / f"{doc['doc_id']}.pdf"
    if html.exists():
        return html.read_text(encoding="utf-8", errors="replace")
    if pdf.exists():
        try:
            import pdfplumber
        except ImportError:
            print(f"  ! pdfplumber requis pour {doc['doc_id']}")
            return None
        with pdfplumber.open(pdf) as p:
            return "\n".join((pg.extract_text() or "") for pg in p.pages)
    print(f"  ! brut absent pour {doc['doc_id']} (lance d'abord fetch.py)")
    return None


def parse_doc(doc: dict, raw: str):
    mod = importlib.import_module(f"parsers.{doc['parser']}")
    return mod.parse(raw, doc)


def build(min_words: int, roster_path: str | None):
    mappings = load_mappings()
    roster = load_roster(roster_path)
    rows, stats = [], []

    for doc in load_manifest():
        raw = read_raw(doc)
        if raw is None:
            stats.append((doc["doc_id"], 0, 0, 0))
            continue
        turns = parse_doc(doc, raw)
        turns, n_missing = enrich_and_normalize(turns, doc["pays"], mappings, roster)
        kept = [t for t in turns if is_substantive(t, min_words)]
        if not doc.get("pfas_only", True):
            PFAS_TERMS = {"pfas","pfoa","pfos","polyfluor","perfluor",
                          "forever chemical","polluant éternel","chimiques éternels"}
            kept = [t for t in kept
                    if any(term in t.texte.lower() for term in PFAS_TERMS)]
        for t in kept:
            r = t.as_row()
            r["id"] = f"{t.doc_id}#{t.ordre:04d}"
            rows.append({c: r.get(c, "") for c in CSV_COLUMNS})
        stats.append((doc["doc_id"], len(turns), len(kept), n_missing))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig : ouverture correcte des accents dans Excel Windows
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        w.writerows(rows)

    _report(stats, len(rows))


def _report(stats, total):
    print(f"\n{'doc_id':32} {'brut':>5} {'gardé':>6} {'parti?':>7}")
    print("-" * 56)
    for doc_id, raw_n, kept_n, miss in stats:
        flag = f"-{miss}" if miss else "ok"
        print(f"{doc_id:32} {raw_n:5d} {kept_n:6d} {flag:>7}")
    print("-" * 56)
    print(f"TOTAL prises de parole retenues : {total}")
    print(f"CSV écrit : {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-words", type=int, default=15,
                    help="seuil de filtrage des interventions non argumentatives")
    ap.add_argument("--roster", default="config/roster.csv",
                    help="annuaire nom->parti (FR open data / US Bioguide)")
    a = ap.parse_args()
    build(a.min_words, a.roster)
