"""
Téléchargement des documents bruts vers data/raw/.

IMPORTANT : à exécuter sur TA machine. Les domaines gouvernementaux
(assemblee-nationale.fr, senat.fr, govinfo.gov, congress.gov) ne sont pas
accessibles depuis l'environnement d'analyse de l'assistant.

Pour les PDF (ex. compte rendu 17e lég.), le fichier est enregistré tel quel ;
l'extraction texte est faite par les parsers (via pdfplumber) en amont.

Usage :
    python src/fetch.py                 # télécharge tout le manifeste
    python src/fetch.py FR_AN_SEANCE1_2024-04-04   # un seul document
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import requests
import yaml

RAW = Path("data/raw")
HEADERS = {"User-Agent": "memoire-HN-PFAS/1.0 (recherche academique)"}


def load_manifest(path="config/sources.yaml") -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)["documents"]


def ext_for(url: str) -> str:
    return ".pdf" if url.lower().endswith(".pdf") else ".html"


def fetch_one(doc: dict) -> Path | None:
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"{doc['doc_id']}{ext_for(doc['url'])}"
    if out.exists():
        print(f"  = déjà présent : {out.name}")
        return out
    try:
        r = requests.get(doc["url"], headers=HEADERS, timeout=30)
        r.raise_for_status()
    except Exception as e:  # noqa: BLE001
        print(f"  ! échec {doc['doc_id']} : {e}")
        return None
    out.write_bytes(r.content)
    print(f"  + {out.name}  ({len(r.content)//1024} Ko)")
    return out


def main(argv):
    docs = load_manifest()
    if argv:
        docs = [d for d in docs if d["doc_id"] in set(argv)]
    print(f"Téléchargement de {len(docs)} document(s) vers {RAW}/")
    for d in docs:
        fetch_one(d)
        time.sleep(1.0)   # politesse
    print("Terminé. Vérifie data/raw/ avant de lancer build_csv.py")


if __name__ == "__main__":
    main(sys.argv[1:])
