"""
Parser dédié aux comptes rendus du Sénat — commission ET séance plénière.

Détecte automatiquement le format :
  - COMMISSION : <p class="sh_justify"> avec <strong> (. - comme séparateur)
  - SÉANCE      : <p id="par_N"> avec <span class="orateur_nom">

Les deux formats co-existent dans le même fichier si c'est un CR hebdomadaire.
"""

from __future__ import annotations
import re
from .base import SpeechTurn, clean_text, count_words

_SEP = re.compile(r"\.\s*[-–—]\s*")
_SPK = re.compile(r"^(M\.|Mme|MM\.)\s")


def _flat(s: str) -> str:
    s = s.replace("\xa0", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()


def _role_brut(role_text: str, name: str) -> str:
    low = (role_text + " " + name).lower()
    if "président" in low or "president" in low:
        return "presidence"
    if "rapporteur" in low:
        return "rapporteur"
    if "ministre" in low or "secrétaire" in low:
        return "ministre"
    return "depute"


def _mk(meta, name, role_text, body, ordre) -> SpeechTurn:
    t = SpeechTurn(
        doc_id=meta["doc_id"], pays=meta["pays"], date=str(meta["date"]),
        chambre=meta["chambre"], genre=meta["genre"],
        locuteur=name, parti="", role="",
        parti_brut="", role_brut=_role_brut(role_text, name),
        source_url=meta.get("url", ""), ordre=ordre, texte=body,
    )
    t.texte = clean_text(body, lang="fr")
    t.nb_mots = count_words(t.texte)
    return t


def parse(raw: str, meta: dict) -> list[SpeechTurn]:
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return []
    soup = BeautifulSoup(raw, "html.parser")

    turns = _parse_seance(soup, meta)
    if turns:
        return turns
    turns = _parse_commission(soup, meta)
    if turns:
        return turns
    return _parse_regex(raw, meta)


# ── Format SÉANCE (span.orateur_nom + p#par_N) ─────────────────────────────

def _parse_seance(soup, meta) -> list[SpeechTurn]:
    pars = [p for p in soup.find_all("p", id=re.compile(r"^par_\d+"))
            if p.find("span", class_="orateur_nom")]
    if not pars:
        return []
    turns = []
    for ordre, p in enumerate(pars):
        sp = p.find("span", class_="orateur_nom")
        speaker = _flat(sp.get_text(" ", strip=True)).rstrip(".")
        if not _SPK.match(speaker):
            continue
        full = _flat(p.get_text(" ", strip=True))
        sp_text = _flat(sp.get_text(" ", strip=True))
        body = full[len(sp_text):].strip().lstrip(".")
        # le rôle peut être en tête de corps (ex. "rapporteur de la commission…")
        role_text = ""
        if body and not body[0].isupper():
            parts = body.split(".", 1)
            if len(parts) == 2:
                role_text, body = parts[0].strip(), parts[1].strip()
        turns.append(_mk(meta, speaker, role_text, body, ordre))
    return turns


# ── Format COMMISSION (p.sh_justify + strong + ". -") ──────────────────────

def _parse_commission(soup, meta) -> list[SpeechTurn]:
    turns = []
    for ordre, p in enumerate(soup.find_all("p")):
        strong = p.find("strong")
        if not strong:
            continue
        speaker = _flat(strong.get_text(" ", strip=True))
        if not _SPK.match(speaker):
            continue
        full = _flat(p.get_text(" ", strip=True))
        m = _SEP.search(full)
        if m:
            header, body = full[:m.start()], full[m.end():]
        else:
            header, body = speaker, full[len(speaker):]
        role_text = header.split(",", 1)[1].strip() if "," in header else ""
        turns.append(_mk(meta, speaker, role_text, body, ordre))
    return turns


# ── Repli regex texte brut ──────────────────────────────────────────────────

_SPK_RE = re.compile(
    r"(?P<speaker>(?:M\.|Mme|MM\.)\s+(?:le?a?\s+pr[ée]sident(?:e)?"
    r"|[A-ZÀ-Ý][\wÀ-ÿ''-]+(?:\s+[A-ZÀ-Ý][\wÀ-ÿ''-]+){0,3})"
    r"(?:,\s+[^.]{3,120}?)?)\.\s",
    re.VERBOSE,
)


def _parse_regex(raw: str, meta: dict) -> list[SpeechTurn]:
    if "<" in raw and ">" in raw:
        try:
            from bs4 import BeautifulSoup
            raw = BeautifulSoup(raw, "html.parser").get_text("\n")
        except ImportError:
            raw = re.sub(r"<[^>]+>", " ", raw)
    turns = []
    matches = list(_SPK_RE.finditer(raw))
    for i, m in enumerate(matches):
        sr = re.sub(r"\s+", " ", m.group("speaker")).strip()
        body = raw[m.end(): matches[i+1].start() if i+1 < len(matches) else len(raw)]
        n, r = (sr.split(",", 1) + [""])[:2]
        turns.append(_mk(meta, n.strip(), r.strip(), body, i))
    return turns