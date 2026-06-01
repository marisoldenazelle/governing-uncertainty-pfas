"""
Parser des comptes rendus de l'Assemblée nationale (séance ET commission).

Trois structures coexistent selon la source :

  1. div.crs-inter + p.orateur  — pages dyn (assemblee-nationale.fr/dyn)
     Prises de parole dans des <div class="crs-inter">, locuteur dans
     <p class="orateur"><span>NOM</span><span class="italique">, ROLE</span>

  2. p > b/strong (locuteur en gras en tête de paragraphe)
     — ancien format HTML ou commission classique

  3. Repli regex texte brut  — PDF aplatis ou pages non reconnues

Détection automatique : on essaie dans l'ordre 1 → 2 → 3.
"""
from __future__ import annotations
import re
from .base import SpeechTurn, clean_text, count_words

_SPK = re.compile(r"^(M\.|Mme|MM\.)\s")


def _flat(s: str) -> str:
    s = s.replace("\xa0", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()


def _role_brut(role_text: str, name: str) -> str:
    low = (role_text + " " + name).lower()
    if "président" in low or "presidente" in low or "president" in low:
        return "presidence"
    if "rapporteur" in low:
        return "rapporteur"
    if "ministre" in low or "secrétaire" in low or "secretaire" in low:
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
        return _parse_regex(raw, meta)

    soup = BeautifulSoup(raw, "html.parser")

    # ── Stratégie 1 : pages dyn (div.crs-inter + p.orateur) ──────────────────
    turns = _parse_crs_inter(soup, meta)
    if len(turns) >= 3:
        return turns

    # ── Stratégie 2 : ancien format HTML (p > b/strong) ──────────────────────
    turns = _parse_bold(soup, meta)
    if len(turns) >= 3:
        return turns

    # ── Stratégie 3 : repli regex sur texte brut ─────────────────────────────
    return _parse_regex(raw, meta)


# ── Stratégie 1 : div.crs-inter ──────────────────────────────────────────────

# Texte parasite injecté par les boutons JS dans les pages dyn
_CHROME_RE = re.compile(
    r"Partager l'intervention\s*partager|"
    r"Partager\s*partager|"
    r"partager\s+[A-Za-z]"
)


def _parse_crs_inter(soup, meta) -> list[SpeechTurn]:
    divs = soup.find_all("div", class_="crs-inter")
    if not divs:
        return []
    turns = []
    ordre = 0
    for div in divs:
        orat = div.find("p", class_="orateur")
        if not orat:
            continue
        spans = orat.find_all("span")
        name = _flat(spans[0].get_text(" ", strip=True)) if spans else _flat(orat.get_text(" ", strip=True))
        role = ""
        if len(spans) > 1:
            role = _flat(spans[1].get_text(" ", strip=True)).lstrip(",").strip()
        if not _SPK.match(name):
            continue
        # corps = tous les <p> sauf l'orateur + le titre de section
        paras = [_flat(p.get_text(" ", strip=True))
                 for p in div.find_all("p")
                 if p.get("class") not in (["orateur"], ["titre-seance"])
                 and len(_flat(p.get_text(" ", strip=True))) > 10]
        body = " ".join(paras)
        # retirer les artefacts de boutons JS
        body = _CHROME_RE.sub(" ", body)
        body = re.sub(r"\s+", " ", body).strip()
        turns.append(_mk(meta, name, role, body, ordre))
        ordre += 1
    return turns


# ── Stratégie 2 : ancien format p > b/strong ─────────────────────────────────

def _parse_bold(soup, meta) -> list[SpeechTurn]:
    for lead_tag in ("b", "strong"):
        def _collect(tag):
            blocks = []
            for el in soup.find_all("p"):
                lead = el.find(tag)
                if not lead:
                    continue
                sr = _flat(lead.get_text(" ", strip=True))
                if not _SPK.match(sr):
                    continue
                # ignorer les conteneurs
                if any(
                    c is not el and c.find(tag)
                    and _SPK.match(_flat(c.find(tag).get_text(" ", strip=True)))
                    for c in el.find_all("p")
                ):
                    continue
                blocks.append((el, sr))
            return blocks

        blocks = _collect(lead_tag)
        if len(blocks) >= 3:
            turns = []
            for i, (el, sr) in enumerate(blocks):
                full = _flat(el.get_text(" ", strip=True))
                body = full[len(sr):] if full.startswith(sr) else full
                name, role = (sr.split(",", 1) + [""])[:2]
                turns.append(_mk(meta, name.strip(), role.strip(), body, i))
            return turns
    return []


# ── Stratégie 3 : repli regex ────────────────────────────────────────────────

_SPK_RE = re.compile(
    r"""(?P<speaker>
        (?:M\.|Mme|MM\.)\s+
        (?:le?a?\s+pr[ée]sident(?:e)?
         | [A-ZÀ-Ý][\wÀ-ÿ''-]+(?:\s+[A-ZÀ-Ý][\wÀ-ÿ''-]+){0,3})
        (?:,\s+[^.]{3,120}?)?)
    \.\s""",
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
        name, role = (sr.split(",", 1) + [""])[:2]
        turns.append(_mk(meta, name.strip(), role.strip(), body, i))
    return turns