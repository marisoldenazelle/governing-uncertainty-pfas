"""
Socle commun des parsers.

Définit :
- SpeechTurn : la structure de données d'une prise de parole (unité d'analyse) ;
- des fonctions de nettoyage de texte partagées par toutes les sources ;
- l'interface attendue d'un parser (fonction parse(raw, meta) -> list[SpeechTurn]).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field, asdict


# --- Marqueurs de procédure à retirer du texte des interventions -------------
# (didascalies, applaudissements, mentions de scrutin, etc.)
# On les SUPPRIME du champ `texte` analysé mais on pourra, dans une version
# ultérieure, les conserver comme variable séparée (cf. taxonomie des stage).
_FR_PROCEDURE = [
    r"\(Applaudissements[^)]*\)",
    r"\(Exclamations[^)]*\)",
    r"\(Sourires[^)]*\)",
    r"\(Murmures[^)]*\)",
    r"\(M\. [^)]*applaudit[^)]*\)",
    r"\(L[ae] (?:proposition|amendement)[^)]*\)",
    r"\(Le scrutin[^)]*\)",
    r"\(Il est procédé au scrutin[^)]*\)",
]
_EN_PROCEDURE = [
    r"\(Applause[^)]*\)",
    r"\b(?:Mr|Madam)\.?\s+Speaker\s*,?\s*",   # apostrophe rhétorique non informative
]

_PROCEDURE_RE = {
    "fr": re.compile("|".join(_FR_PROCEDURE), re.IGNORECASE),
    "en": re.compile("|".join(_EN_PROCEDURE), re.IGNORECASE),
}


@dataclass
class SpeechTurn:
    """Une prise de parole nettoyée, prête pour le CSV unifié."""
    doc_id: str
    pays: str
    date: str
    chambre: str
    genre: str
    locuteur: str          # nom tel qu'imprimé (brut, conservé)
    parti: str             # famille normalisée (rempli en aval par normalize.py)
    role: str              # famille normalisée (rempli en aval par normalize.py)
    texte: str
    nb_mots: int = 0
    # provenance / champs auxiliaires (utiles pour la repro, non exigés mais recommandés)
    parti_brut: str = ""
    role_brut: str = ""
    source_url: str = ""
    ordre: int = 0         # position de la prise de parole dans le document

    def finalize(self) -> "SpeechTurn":
        self.texte = clean_text(self.texte)
        self.nb_mots = count_words(self.texte)
        return self

    def as_row(self) -> dict:
        return asdict(self)


# --- Fonctions de nettoyage ---------------------------------------------------

def clean_text(text: str, lang: str = "fr") -> str:
    """Nettoyage minimal et conservateur du texte d'une intervention."""
    if not text:
        return ""
    # normalisation unicode (é composés, espaces insécables, tirets typographiques)
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = text.replace("``", '"').replace("''", '"')   # guillemets ASCII du CR
    # retrait des marqueurs de procédure
    rx = _PROCEDURE_RE.get(lang)
    if rx is not None:
        text = rx.sub(" ", text)
    # césures de fin de ligne (PDF/CR) : "déci-\nsion" -> "décision"
    text = re.sub(r"(\w)[\u00ad-]\s*\n\s*(\w)", r"\1\2", text)
    # espaces multiples et sauts de ligne -> espace simple
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    # ponctuation résiduelle en tête (ex. virgule laissée après "Mr. Speaker,")
    text = re.sub(r"^[\s,;:.\-]+", "", text)
    return text.strip()


def count_words(text: str) -> int:
    return len(re.findall(r"\b\w[\w'-]*\b", text, flags=re.UNICODE))


def is_substantive(turn: SpeechTurn, min_words: int = 15) -> bool:
    """
    Filtre des prises de parole non argumentatives.
    Écarte les formules de procédure pures ("La séance est ouverte",
    "I yield the floor", annonces de vote) trop courtes pour être codées.
    """
    return turn.nb_mots >= min_words


# --- Détection de présidence (commun FR) -------------------------------------

_FR_PRESIDENCE_RE = re.compile(
    r"^(M\.|Mme)\s+le?a?\s+pr[ée]sident", re.IGNORECASE
)

def looks_like_presidence_fr(locuteur: str) -> bool:
    return bool(_FR_PRESIDENCE_RE.match(locuteur.strip()))
