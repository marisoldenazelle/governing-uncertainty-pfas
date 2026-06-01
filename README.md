# Corpus PFAS France–États-Unis — acquisition, annotation et analyse

Pipeline reproductible pour un mémoire d'humanités numériques comparant la
manière dont l'**incertitude scientifique** autour des PFAS est mobilisée dans
les débats parlementaires français et états-uniens.

Le projet teste l'hypothèse des *civic epistemologies* (Jasanoff) comme
hypothèse falsifiable, avec une hypothèse nulle explicite (H3 : la composition
partisane explique les écarts observés, indépendamment du pays).

- **Unité d'analyse :** la prise de parole d'un·e parlementaire.
- **Genre unique retenu :** délibération entre élus (examen en commission +
  séance publique / *floor debate*). Auditions, rapports et avis d'agences sont
  hors corpus primaire (genres non comparables terme à terme).

## Chaîne de traitement

```
fetch ──▶ parse ──▶ build_roster ──▶ build_csv ──▶ sample_gold
                                                         │
                          (annotation humaine du gold)   │
                                                         ▼
                                                    compute_kappa
                                                         │
                                                         ▼
classify (few-shot LLM) ──▶ evaluate ──▶ analyse / analyse_robuste ──▶ figures
```

## Installation

```bash
pip install -r requirements.txt
```

Dépendances : `requests`, `beautifulsoup4`, `pyyaml`, `pdfplumber` (acquisition) ;
`openai` (client OpenRouter, classification) ; `pandas`, `numpy`, `matplotlib`
(analyse et figures) ; `pytest` (tests).

## Utilisation

### 1. Acquisition et construction du corpus

```bash
# Télécharger les bruts (À LANCER SUR TA MACHINE : les sites .gouv ne sont pas
# accessibles depuis l'environnement de l'assistant). Sortie -> data/raw/
python src/fetch.py

# Construire l'annuaire nom -> parti (fusion Sénat / AN / fallback manuel)
# Sortie -> config/roster.csv
python src/build_roster.py

# Construire le CSV unifié (filtre PFAS + seuil de mots + jointure annuaire)
# Sortie -> data/processed/corpus_pfas.csv
python src/build_csv.py --min-words 15 --roster config/roster.csv

# Tests
pytest -q
```

### 2. Échantillonnage et annotation du gold standard

```bash
# Échantillon stratifié, équilibré par pays (quotas FR/US)
# Sortie -> data/processed/pilote_40.csv (double-codage) et gold_120.csv
python src/sample_gold.py
```

L'annotation humaine se fait **à la main** sur `gold_120.csv`, selon
`consignes d'annotations/MANUEL_ANNOTATION.md` et le
`PROTOCOLE_CONTRE_ANNOTATION.md`. Le pilote (40 items) est double-codé pour
mesurer l'accord inter-annotateur.

### 3. Accord inter-annotateur (Cohen's kappa)

```bash
python src/compute_kappa.py annotateur1.csv annotateur2.csv
```

Le kappa est calculé **avant** toute classification automatique, par dimension,
avec matrice de confusion des désaccords pour repérer les catégories litigieuses.

### 4. Classification automatique (few-shot)

```bash
# Définir la clé OpenRouter (PowerShell Windows) :
#   setx OPENROUTER_API_KEY "sk-or-..."   puis rouvrir le terminal
python src/classify.py --modele claude-sonnet-4-6 --n-fewshot 16
# Sortie -> data/processed/corpus_classified.csv
```

Le gold est scindé : `N_FEWSHOT` exemples montrés au LLM, le reste sert de jeu
d'évaluation (jamais montré). Le script est **reprise-sûr** : relancer après une
panne d'API reprend où il s'est arrêté. La clé API n'est **jamais** stockée dans
le dépôt (variable d'environnement uniquement).

### 5. Évaluation, analyse et figures

```bash
python src/evaluate.py          # accuracy, précision/rappel/F1 macro vs gold
python src/analyse.py           # tests H1-H4 sur le corpus complet
python src/analyse_robuste.py   # robustesse : agrégation par locuteur,
                                #   régression logistique pays+parti, Bonferroni
python src/visualisations.py    # figures du mémoire -> figures/
```

## Sortie principale

`data/processed/corpus_pfas.csv` — une ligne par prise de parole :

| colonne | description |
|---|---|
| `id` | identifiant unique `doc_id#ordre` |
| `pays` | `FR` / `US` |
| `date` | date de la séance/commission (ISO) |
| `chambre` | `assemblee_nationale` / `senat` / `house` |
| `genre` | `commission` / `seance` |
| `locuteur` | nom tel qu'imprimé (brut conservé) |
| `parti` | famille normalisée (enrichie via annuaire) |
| `role` | `presidence`/`rapporteur`/`gouvernement`/`parlementaire` |
| `texte` | intervention nettoyée |
| `nb_mots` | nombre de mots |
| `doc_id`, `parti_brut`, `role_brut`, `source_url`, `ordre` | provenance / reproductibilité |

`corpus_classified.csv` ajoute les dimensions de la grille (A, B, D + drapeaux)
et une colonne `source` (`gold_eval` / `auto`).

## Corpus (manifeste : `config/sources.yaml`)

**France (loi Thierry, 2024-2025)** : examen commission AN 27/03/2024 ;
séances AN 04/04/2024 (1re et 2e) ; commission Sénat 20/05/2024 ; séance Sénat
30/05/2024 ; commission AN 12/02/2025 (PDF) ; séance AN 20/02/2025.

**États-Unis (PFAS Action Act)** : *floor debates* House H.R. 2467 des
20 et 21/07/2021 (117e Congrès) ; House H.R. 535 du 10/01/2020 (116e Congrès).

URLs exactes dans `config/sources.yaml`.

## Architecture

```
config/sources.yaml        manifeste des documents (métadonnées + URL)
config/party_mapping.yaml  normalisation parti/rôle FR↔US
config/roster.csv          annuaire nom -> parti (généré par build_roster.py)
config/{senateurs,deputes,roster_manuel}.csv  sources de l'annuaire

src/fetch.py               téléchargement -> data/raw/
src/parsers/base.py        SpeechTurn + nettoyage partagé
src/parsers/an_seance.py   moteur AN/Sénat (DOM + repli regex)
src/parsers/congressional_record.py  parser CR (segmentation par locuteur)
src/normalize.py           rôle + parti (jointure annuaire)
src/build_roster.py        fusion des trois sources d'annuaire
src/build_csv.py           orchestration -> corpus_pfas.csv

src/sample_gold.py         échantillon stratifié équilibré par pays
src/compute_kappa.py       accord inter-annotateur (Cohen's kappa)
src/classify.py            classification few-shot (OpenRouter, reprise-sûr)
src/evaluate.py            métriques classif. auto vs gold
src/analyse.py             tests H1-H4 (corpus complet)
src/analyse_robuste.py     analyse robuste (objections méthodologiques)
src/visualisations.py      figures du mémoire -> figures/

consignes d'annotations/   manuel + protocole de contre-annotation
tests/                     fixtures réalistes + suite pytest
```

## Choix et limites documentés

- **Genre unique** : commission et séance partagent la même convention de
  locuteur (un seul moteur côté FR) ; la variable `genre` permet de contrôler
  le sous-genre dans l'analyse.
- **Parti non inline** : ni l'AN ni le *Congressional Record* ne donnent le
  parti dans le texte ; il est reconstitué par appariement (`build_roster.py`,
  priorité aux sources officielles, fallback manuel). Sans annuaire, `parti`
  reste vide et `build_csv` signale le nombre de parlementaires non résolus.
- **Taxonomie avant calcul** : la grille bidimensionnelle (direction temporelle
  A × type d'autorité B, plus catégories US-spécifiques) est stabilisée et
  double-codée avant toute classification automatique.
- **Fiabilité différenciée** : les codes rares/difficiles (A3, B3, B5, D2) sont
  rapportés **uniquement** sur le gold standard humain ; les fréquences globales
  s'appuient sur le corpus auto.
- **Asymétries assumées** : écart temporel FR 2024-2025 / US 2020-2021 ; US
  limité à la Chambre (texte mort au Sénat) ; asymétrie juridique du principe de
  précaution. Discutées dans le mémoire.
- **Secrets** : aucune clé API dans le dépôt ; `OPENROUTER_API_KEY` via variable
  d'environnement, `.env` ignoré par git.

## Reproductibilité

Les bruts (`data/raw/`) sont ignorés par git car régénérables via `fetch.py`.
Les CSV traités (`data/processed/`) et les figures (`figures/`) sont versionnés
pour permettre de rejouer l'analyse sans re-télécharger ni re-appeler le LLM.
