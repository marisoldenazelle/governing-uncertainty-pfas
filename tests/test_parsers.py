"""Tests des parsers et de la normalisation (lancer : pytest -q)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from parsers import an_seance, congressional_record as cr  # noqa: E402
from parsers.base import clean_text, count_words, is_substantive  # noqa: E402
from normalize import (load_mappings, normalize_role, normalize_party,  # noqa: E402
                       _norm_name, _surname, enrich_and_normalize)

FIX = Path(__file__).parent / "fixtures"
META_FR = dict(doc_id="FR_T", pays="FR", date="2024-04-04",
               chambre="assemblee_nationale", genre="seance", url="x")
META_US = dict(doc_id="US_T", pays="US", date="2021-07-21",
               chambre="house", genre="seance", url="x")


def test_cr_speaker_segmentation():
    raw = (FIX / "cr_sample.txt").read_text(encoding="utf-8")
    turns = cr.parse(raw, META_US)
    speakers = [t.locuteur for t in turns]
    assert "Mr. PALLONE" in speakers
    assert "Mrs. RODGERS of Washington" in speakers
    assert any(t.role_brut == "speaker" for t in turns)


def test_cr_strips_mr_speaker():
    raw = (FIX / "cr_sample.txt").read_text(encoding="utf-8")
    turns = cr.parse(raw, META_US)
    rodgers = [t for t in turns if "RODGERS" in t.locuteur][0]
    assert "Mr. Speaker" not in rodgers.texte
    assert rodgers.texte.startswith("I yield")


def test_an_dom_parsing_and_roles():
    raw = (FIX / "an_sample.html").read_text(encoding="utf-8")
    turns = an_seance.parse(raw, META_FR)
    roles = {t.locuteur: t.role_brut for t in turns}
    assert roles["M. Nicolas Thierry"] == "rapporteur"
    assert roles["M. Roland Lescure"] == "ministre"
    assert roles["M. le président"] == "presidence"
    # pas de capture du conteneur (texte géant)
    assert all(t.nb_mots < 120 for t in turns)


def test_an_strips_applause():
    raw = (FIX / "an_sample.html").read_text(encoding="utf-8")
    turns = an_seance.parse(raw, META_FR)
    thierry = [t for t in turns if t.locuteur == "M. Nicolas Thierry"][0]
    assert "Applaudissements" not in thierry.texte


def test_normalization_roles_and_party():
    m = load_mappings()
    assert normalize_role("FR", "ministre", m) == "gouvernement"
    assert normalize_role("US", "speaker", m) == "presidence"
    assert normalize_party("FR", "Écolo-NUPES", m) == "ecologiste"
    assert normalize_party("US", "R", m) == "droite"


def test_roster_join_us_surname():
    m = load_mappings()
    raw = (FIX / "cr_sample.txt").read_text(encoding="utf-8")
    turns = cr.parse(raw, META_US)
    roster = {_surname("Pallone"): "D", _surname("Rodgers"): "R"}
    turns, _ = enrich_and_normalize(turns, "US", m, roster)
    pallone = [t for t in turns if "PALLONE" in t.locuteur][0]
    assert pallone.parti == "gauche"


def test_substantive_filter():
    raw = (FIX / "cr_sample.txt").read_text(encoding="utf-8")
    turns = cr.parse(raw, META_US)
    kept = [t for t in turns if is_substantive(t, 15)]
    assert len(kept) < len(turns)        # certaines procédurales filtrées


def test_clean_text_basics():
    assert count_words("un deux trois") == 3
    assert clean_text("a\u00a0b  c\n d") == "a b c d"
