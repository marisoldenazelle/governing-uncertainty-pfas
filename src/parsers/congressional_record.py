"""
Parser du Congressional Record (séance / floor debate).

Le CR de govinfo.gov est du texte brut (dans une balise <pre>). Les prises de
parole y sont introduites par un marqueur de locuteur en tête de paragraphe :

    Mr. PALLONE.                      -> représentant
    Mrs. RODGERS of Washington.       -> représentante + État
    Mr. PALLONE of New Jersey.
    The SPEAKER pro tempore.          -> présidence
    The PRESIDING OFFICER.
    The ACTING PRESIDENT pro tempore.

Stratégie : on segmente le texte sur ces marqueurs. Le parti n'est PAS présent
dans le CR : il est laissé vide (parti_brut="") et sera enrichi en aval par une
jointure facultative avec un roster (Bioguide / congress.gov member list).
"""

from __future__ import annotations

import re
from .base import SpeechTurn

# Marqueur de locuteur en tête d'intervention.
# Deux familles : honorifique + NOM EN CAPITALES ; ou "The <PRESIDENCE>".
_SPEAKER = re.compile(
    r"""
    (?P<marker>
        (?:Mr|Mrs|Ms|Miss)\.\s+[A-Z][A-Z.'\u2019-]+(?:\s+of\s+[A-Z][a-zA-Z]+)?
      | The\s+(?:SPEAKER(?:\s+pro\s+tempore)?
              | PRESIDING\s+OFFICER
              | ACTING\s+PRESIDENT(?:\s+pro\s+tempore)?
              | Acting\s+CHAIR)
    )
    \.\s
    """,
    re.VERBOSE,
)

_PRESIDENCE_HINT = re.compile(r"^The\s+(SPEAKER|PRESIDING|ACTING)", re.IGNORECASE)


def _strip_cr_chrome(raw: str) -> str:
    """Retire l'en-tête govinfo et les artefacts hors débat les plus courants."""
    # numéros de page type [[Page H3770]]
    raw = re.sub(r"\[\[Page\s+[A-Z]?\d+\]\]", " ", raw)
    # lignes de pied/d'en-tête CR
    raw = re.sub(r"CONGRESSIONAL RECORD\s*[-—]\s*HOUSE.*", " ", raw)
    return raw


def parse(raw: str, meta: dict) -> list[SpeechTurn]:
    """raw = texte brut du CR ; meta = entrée du manifeste (doc_id, pays...)."""
    raw = _strip_cr_chrome(raw)

    turns: list[SpeechTurn] = []
    matches = list(_SPEAKER.finditer(raw))
    for i, m in enumerate(matches):
        marker = re.sub(r"\s+", " ", m.group("marker")).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        body = raw[start:end]

        role_brut = "speaker" if _PRESIDENCE_HINT.match(marker) else "representative"

        turn = SpeechTurn(
            doc_id=meta["doc_id"],
            pays=meta["pays"],
            date=str(meta["date"]),
            chambre=meta["chambre"],
            genre=meta["genre"],
            locuteur=marker,
            parti="",          # enrichi en aval (roster)
            role="",           # normalisé en aval
            texte=body,
            parti_brut="",
            role_brut=role_brut,
            source_url=meta.get("url", ""),
            ordre=i,
        )
        # nettoyage en anglais
        turn.texte = _clean_en(body)
        from .base import count_words
        turn.nb_mots = count_words(turn.texte)
        turns.append(turn)
    return turns


def _clean_en(text: str) -> str:
    from .base import clean_text
    return clean_text(text, lang="en")
