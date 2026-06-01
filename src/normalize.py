"""
Normalisation des prises de parole.

Deux opérations :
  1. role : role_brut -> famille normalisée (presidence/rapporteur/gouvernement/
     parlementaire) via config/party_mapping.yaml.
  2. parti : le parti n'est PAS présent dans les comptes rendus (AN comme CR).
     Il est enrichi par jointure avec un ANNUAIRE (roster) nom -> groupe :
       - FR : open data Assemblée nationale / Sénat (liste des membres + groupe) ;
       - US : congress.gov member list / Bioguide (surname -> party).
     Le roster est un CSV optionnel ; en son absence, parti reste vide et un
     avertissement est émis (le champ devra être complété pour le test H4).
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

import yaml


def load_mappings(path="config/party_mapping.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _norm_name(name: str) -> str:
    """Clé de jointure : minuscule, sans accents, sans honorifique."""
    name = re.sub(r"^(M\.|Mme|MM\.|Mr|Mrs|Ms|Miss)\.?\s+", "", name.strip())
    name = name.lower()
    name = "".join(c for c in unicodedata.normalize("NFD", name)
                   if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", name).strip()


def _surname(name: str) -> str:
    """Pour le CR américain : 'PALLONE' / 'RODGERS of Washington' -> 'pallone'."""
    n = _norm_name(name)
    n = re.sub(r"\s+of\s+.*$", "", n)   # retire 'of <State>'
    return n.split()[-1] if n else n


def normalize_role(pays: str, role_brut: str, mappings: dict) -> str:
    table = mappings.get("roles", {}).get(pays, {})
    return table.get(role_brut, "autre")


def normalize_party(pays: str, parti_brut: str, mappings: dict) -> str:
    if not parti_brut:
        return ""
    table = mappings.get("partis", {}).get(pays, {})
    # correspondance exacte puis insensible à la casse
    if parti_brut in table:
        return table[parti_brut]
    low = {k.lower(): v for k, v in table.items()}
    return low.get(parti_brut.lower(), "autre")


def load_roster(path: str | None) -> dict:
    """
    Charge un annuaire CSV optionnel.
    Colonnes attendues : nom_cle,parti_brut   (nom_cle = nom normalisable)
    La clé interne est _norm_name(nom_cle) ET _surname(nom_cle) (double index,
    pour gérer le CR qui ne fournit que le nom de famille en capitales).
    """
    roster = {}
    if not path or not Path(path).exists():
        return roster
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cle, parti = row["nom_cle"], row["parti_brut"]
            roster[_norm_name(cle)] = parti
            roster.setdefault(_surname(cle), parti)
    return roster


def enrich_and_normalize(turns, pays, mappings, roster=None):
    """Remplit role + parti (via roster) sur une liste de SpeechTurn."""
    roster = roster or {}
    n_missing = 0
    for t in turns:
        t.role = normalize_role(pays, t.role_brut, mappings)
        if not t.parti_brut:
            key = _surname(t.locuteur) if pays == "US" else _norm_name(t.locuteur)
            t.parti_brut = roster.get(key, "")
        t.parti = normalize_party(pays, t.parti_brut, mappings)
        if t.role == "parlementaire" and not t.parti:
            n_missing += 1
    return turns, n_missing
