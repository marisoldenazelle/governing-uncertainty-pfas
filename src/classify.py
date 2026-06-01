"""
Classification automatique few-shot des interventions du corpus PFAS.

Principe :
  - Le gold standard (gold_120.csv) est scindé en deux :
      * N_FEWSHOT exemples montrés au LLM (few-shot, "vus")
      * le reste = jeu d'évaluation (jamais montré, pour mesurer le F1)
  - Le LLM classe : (a) les items d'évaluation du gold, (b) tout le reste du corpus.
  - Sortie : corpus_classified.csv avec A, B, D + 4 drapeaux + colonne `source`
    ('gold_eval' pour les items d'évaluation, 'auto' pour le reste).

Le script est REPRISE-SÛR (resumable) : si l'API échoue à mi-parcours, relancer
reprend où il s'est arrêté grâce au checkpoint sur disque.

Prérequis :
    pip install anthropic
    Variable d'environnement : ANTHROPIC_API_KEY
    (Windows PowerShell : setx ANTHROPIC_API_KEY "sk-ant-...")

Usage :
    python src/classify.py
    python src/classify.py --modele claude-sonnet-4-6 --n-fewshot 16 --limite 50
        (--limite : pour un test sur les 50 premiers items avant le run complet)
"""
from __future__ import annotations
import argparse, csv, json, os, random, sys, time
from pathlib import Path

CORPUS = Path("data/processed/corpus_pfas.csv")
GOLD = Path("data/processed/gold_120.csv")
OUT = Path("data/processed/corpus_classified.csv")
CKPT = Path("data/processed/.classify_checkpoint.jsonl")

ANNOT_COLS = ["A", "B", "D", "delegation", "demarcation",
              "jurisdiction", "litigation"]

# ── Définitions de la grille (résumé compact pour le prompt) ─────────────────
GRILLE = """\
DIMENSION A — Direction temporelle face à l'incertitude :
  A0 = aucun argument décisionnel (procédure, remerciements, annonce de vote)
  A1 = agir maintenant malgré l'incertitude (précaution, urgence, irréversibilité)
  A2 = différer OU déléguer (attendre plus de preuves, ou renvoyer à une instance)
  A3 = trancher politiquement (revendique explicitement le choix politique sur la preuve)

DIMENSION B — Émetteur d'autorité invoqué :
  B0 = aucun émetteur (ou simple mention sans mobiliser ses conclusions)
  B1 = science académique (chercheurs, études, publications)
  B2 = agence publique (Anses, SpF, EPA, ATSDR, CDC)
  B3 = industrie / acteurs privés
  B4 = société civile / habitants / victimes / ONG
  B5 = institutions politiques-juridiques (précaution constit., REACH, TSCA, CERCLA)

DIMENSION D — Registre de justification dominant :
  D0 = aucun registre substantiel
  D1 = sanitaire / scientifique
  D2 = juridique / normatif
  D3 = économique (coût, compétitivité, emploi)
  D4 = moral / politique (valeurs, justice, responsabilité)

DRAPEAUX (0 ou 1, indépendants) :
  delegation = un régulateur précis est nommé comme destinataire de la décision
  demarcation = trace une frontière science légitime/illégitime (disqualifie une source)
  jurisdiction = mobilise les niveaux de compétence (fédéral/État, UE/national)
  litigation = réparation via procès / responsabilité civile / contentieux

RÈGLES :
  - B0/D0 si l'autorité ou le registre est seulement nommé, pas mobilisé comme argument.
  - A3 est rare : en cas de doute entre A3 et A1/A2, choisir A1 ou A2.
  - Coder le dominant (ce vers quoi conduit la conclusion de l'intervention)."""

PROMPT_SYS = (
    "Tu es un assistant de recherche en science politique et STS. "
    "Tu annotes des interventions parlementaires (France et États-Unis) sur les PFAS "
    "selon une grille à trois dimensions et quatre drapeaux.\n\n" + GRILLE +
    "\n\nRéponds UNIQUEMENT par un objet JSON, sans texte autour, de la forme : "
    '{"A":"A1","B":"B5","D":"D2","delegation":0,"demarcation":0,'
    '"jurisdiction":0,"litigation":0}'
)


def load_csv(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fewshot_block(examples):
    """Construit le bloc d'exemples few-shot à partir d'items gold annotés."""
    lines = []
    for e in examples:
        codes = {c: e.get(c, "") for c in ANNOT_COLS}
        txt = e["texte"][:400]
        lines.append(f'TEXTE: "{txt}"\nRÉPONSE: {json.dumps(codes, ensure_ascii=False)}')
    return "\n\n".join(lines)


def select_fewshot(gold_rows, n, seed=42):
    """Sélectionne n exemples gold couvrant au mieux les valeurs de A, B, D."""
    coded = [r for r in gold_rows if r.get("A")]   # uniquement les déjà annotés
    rng = random.Random(seed)
    rng.shuffle(coded)
    chosen, seen_A, seen_B, seen_D = [], set(), set(), set()
    # 1er passage : maximiser la diversité des codes
    for r in coded:
        if (r["A"] not in seen_A or r["B"] not in seen_B or r["D"] not in seen_D):
            chosen.append(r); seen_A.add(r["A"]); seen_B.add(r["B"]); seen_D.add(r["D"])
        if len(chosen) >= n:
            break
    # compléter si besoin
    for r in coded:
        if len(chosen) >= n:
            break
        if r not in chosen:
            chosen.append(r)
    return chosen[:n]


def call_llm(client, modele, fewshot, texte, max_retry=4):
    user = (f"Voici des exemples annotés :\n\n{fewshot}\n\n"
            f"Annote maintenant cette intervention :\nTEXTE: \"{texte[:1500]}\"\nRÉPONSE:")
    for attempt in range(max_retry):
        try:
            resp = client.chat.completions.create(
                model=modele, max_tokens=200,
                messages=[
                    {"role": "system", "content": PROMPT_SYS},
                    {"role": "user", "content": user},
                ],
            )
            raw = resp.choices[0].message.content or ""
            raw = raw.strip().replace("```json", "").replace("```", "").strip()
            return json.loads(raw)
        except json.JSONDecodeError:
            # tentative d'extraction du premier objet {...}
            import re
            m = re.search(r"\{[^}]*\}", raw)
            if m:
                try:
                    return json.loads(m.group(0))
                except Exception:
                    pass
            time.sleep(1.5 * (attempt + 1))
        except Exception as e:
            print(f"    API erreur ({e}), retry {attempt+1}/{max_retry}")
            time.sleep(2.0 * (attempt + 1))
    return None


def load_checkpoint():
    done = {}
    if CKPT.exists():
        for line in CKPT.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(line)
                done[d["id"]] = d
            except Exception:
                continue
    return done


def append_checkpoint(rec):
    with open(CKPT, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main(modele, n_fewshot, limite):
    try:
        import openai
    except ImportError:
        print("Installe d'abord : pip install openai")
        return
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("Définis ta clé : setx OPENROUTER_API_KEY \"sk-or-xxxx\" (puis rouvre PowerShell)")
        return
        client = openai.OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.environ["OPENROUTER_API_KEY"],
        )

    client = openai.OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
    )
    corpus = load_csv(CORPUS)
    gold = load_csv(GOLD)

    gold_ids = {r["id"] for r in gold}
    fewshot_ex = select_fewshot(gold, n_fewshot)
    fewshot_ids = {r["id"] for r in fewshot_ex}
    fewshot = fewshot_block(fewshot_ex)
    print(f"Exemples few-shot : {len(fewshot_ex)} (exclus de l'évaluation)")

    # items gold d'évaluation = gold annoté MOINS les exemples few-shot
    gold_eval_ids = {r["id"] for r in gold if r.get("A")} - fewshot_ids

    # à classer : tous les items du corpus sauf les exemples few-shot
    # (on classe aussi les gold_eval pour les comparer ensuite à l'humain)
    a_classer = [r for r in corpus if r["id"] not in fewshot_ids]
    if limite:
        a_classer = a_classer[:limite]

    done = load_checkpoint()
    print(f"À classer : {len(a_classer)} | déjà fait (checkpoint) : {len(done)}")

    for i, row in enumerate(a_classer, 1):
        rid = row["id"]
        if rid in done:
            continue
        codes = call_llm(client, modele, fewshot, row["texte"])
        if codes is None:
            print(f"  [{i}/{len(a_classer)}] ÉCHEC {rid} — passé")
            codes = {c: "" for c in ANNOT_COLS}
        rec = {"id": rid, **{c: codes.get(c, "") for c in ANNOT_COLS}}
        append_checkpoint(rec)
        done[rid] = rec
        if i % 25 == 0:
            print(f"  [{i}/{len(a_classer)}] en cours...")
        time.sleep(0.3)   # politesse API

    # écriture finale : corpus + colonnes classées + source
    cols = (["id", "pays", "chambre", "genre", "locuteur", "parti", "role",
             "nb_mots", "texte"] + ANNOT_COLS + ["source"])
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in corpus:
            rid = row["id"]
            if rid in fewshot_ids:
                continue
            pred = done.get(rid, {})
            out = {c: row.get(c, "") for c in
                   ["id","pays","chambre","genre","locuteur","parti","role","nb_mots","texte"]}
            for c in ANNOT_COLS:
                out[c] = pred.get(c, "")
            out["source"] = "gold_eval" if rid in gold_eval_ids else "auto"
            w.writerow(out)

    print(f"\nClassification terminée → {OUT}")
    print(f"  dont items d'évaluation (gold_eval) : {len(gold_eval_ids)}")
    print("\nÉtape suivante : évaluer le LLM contre l'annotation humaine sur gold_eval.")
    print("  python src/evaluate.py")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", default="claude-sonnet-4-6")
    ap.add_argument("--n-fewshot", type=int, default=16)
    ap.add_argument("--limite", type=int, default=0,
                    help="limiter à N items pour un test (0 = tout)")
    a = ap.parse_args()
    main(a.modele, a.n_fewshot, a.limite)
