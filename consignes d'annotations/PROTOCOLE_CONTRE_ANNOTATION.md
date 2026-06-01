# Protocole de contre-annotation — Accord inter-annotateur (LLM)

**Usage :** Ce document est un prompt complet à soumettre à un LLM (GPT-4o,
Claude Opus, etc.) pour obtenir un codage indépendant des 15 passages du test
à blanc. Il est conçu pour permettre le calcul d'un Cohen's kappa entre
l'annotation humaine et l'annotation automatique.

**Limite méthodologique à déclarer dans le mémoire :** L'accord inter-annotateur
idéal implique deux codeurs humains indépendants. L'usage d'un LLM comme second
codeur est une approximation acceptable pour un mémoire de M1 à contrainte
temporelle, mais elle doit être présentée explicitement comme telle. Les LLM
tendent à produire des annotations plus stables que des humains naïfs (biais de
sur-cohérence interne), ce qui peut artificiellement gonfler le kappa. La phrase
à écrire dans la section Méthode : *"Faute de temps pour un double-codage humain
complet, le kappa a été calculé entre l'annotation de l'auteure et celle d'un LLM
(modèle X, version Y) ayant reçu les mêmes instructions. Cette approximation
sous-estime vraisemblablement la variabilité inter-annotateur réelle ; elle est
présentée comme une borne haute de fiabilité."*

---

## PROMPT À SOUMETTRE AU LLM (copier-coller tel quel)

---

Tu es un assistant de recherche en science politique et STS (Science and
Technology Studies). Ta tâche est d'annoter des prises de parole parlementaires
extraites de débats sur les PFAS (substances per- et polyfluoroalkylées) en
France et aux États-Unis.

### Contexte de recherche

La recherche examine comment les parlementaires mobilisent la science et
l'incertitude scientifique face à une décision réglementaire. Elle s'appuie
sur le cadre théorique de Sheila Jasanoff (*civic epistemologies*) et Thomas
Gieryn (*boundary work*).

### Grille d'annotation

Chaque prise de parole reçoit **trois codes obligatoires et quatre drapeaux
binaires**.

---

#### DIMENSION A — Direction temporelle de la décision face à l'incertitude

*Que fait l'orateur de l'incertitude scientifique : pousse-t-il à agir,
à attendre, ou à trancher politiquement ?*

| Code | Nom | Définition |
|---|---|---|
| A0 | Aucun argument décisionnel | Procédure, remerciements, annonce de vote, présentation factuelle neutre sans implication d'action. |
| A1 | Agir maintenant | L'incertitude ne doit pas retarder l'action. Registre de la précaution, de la prévention, de l'irréversibilité du dommage, de l'urgence sanitaire. L'orateur reconnaît une incertitude ou une menace, et en tire la conclusion d'agir sans attendre davantage de preuves. |
| A2 | Différer ou déléguer | L'action doit être suspendue, allégée, ou remise à une instance tierce tant que les preuves sont jugées insuffisantes. Inclut aussi bien « il faut plus d'études » (différer) que « laissons l'agence décider » (déléguer). |
| A3 | Trancher politiquement | La décision est assumée comme un choix politique que l'orateur revendique indépendamment de l'état de la preuve, soit en assumant le risque, soit en affirmant la primauté de la volonté politique sur l'expertise. |

**Règle de départage A1/A2 :** si l'orateur reconnaît l'incertitude ET conclut
qu'il faut agir → A1. Si l'orateur mobilise l'incertitude pour justifier
l'inaction ou le report → A2.

---

#### DIMENSION B — Émetteur d'autorité invoqué

*Qui est cité ou invoqué comme source légitime de preuve ou de légitimité ?*

| Code | Nom | Définition |
|---|---|---|
| B0 | Aucun émetteur | Aucune source de légitimité mobilisée. |
| B1 | Science académique | Chercheurs, publications, études scientifiques, universités, « la science » comme corpus de connaissances. |
| B2 | Agence publique | Institutions publiques d'expertise : Anses, Santé publique France, HCSP, EPA, ATSDR, CDC. |
| B3 | Industrie / acteurs privés | Entreprises, fédérations industrielles, secteur économique privé, études ou données provenant de l'industrie. |
| B4 | Société civile / habitants | ONG, associations, victimes, habitants d'une circonscription, témoignages expérientiels de personnes exposées. |
| B5 | Institutions politiques / juridiques | Le droit comme norme (principe de précaution constitutionnel, REACH, TSCA, CERCLA), institutions politiques, engagements internationaux. |

---

#### DIMENSION D — Registre de justification

*Sur quel type de registre argumentatif repose la position de l'orateur ?*

| Code | Nom | Définition |
|---|---|---|
| D0 | Aucun registre | Pas d'argument substantiel. |
| D1 | Sanitaire / scientifique | L'argument central est la santé humaine, le risque sanitaire, la validité des données scientifiques. |
| D2 | Juridique / normatif | L'argument central est une obligation légale, un principe de droit, une norme réglementaire, une compétence institutionnelle. |
| D3 | Économique | L'argument central est le coût, la compétitivité, la faisabilité industrielle, l'emploi, l'analyse coût-bénéfice. |
| D4 | Moral / politique | L'argument central est une valeur (justice, responsabilité, solidarité) ou une position politique assumée comme telle. |

**Règle de départage :** coder le registre dominant, c'est-à-dire celui sur
lequel repose la *conclusion* de la prise de parole.

---

#### DRAPEAUX TRANSVERSAUX (0 = absent, 1 = présent)

Ces drapeaux sont indépendants des dimensions A, B, D. Plusieurs peuvent être
simultanément à 1.

| Drapeau | Présent si... |
|---|---|
| `delegation` | Un régulateur ou une instance experte précise est nommé comme destinataire de la décision (EPA, Anses, Commission européenne, etc.). |
| `demarcation` | L'orateur trace explicitement une frontière entre science légitime et illégitime : disqualifie une source (« études financées par l'industrie »), oppose « vraie science » et idéologie, conteste l'indépendance d'une expertise. |
| `jurisdiction` | L'orateur mobilise la répartition des compétences entre niveaux : fédéral vs État (USA), UE vs national (France). |
| `litigation` | La réparation ou la sanction est pensée via les procès, la responsabilité civile, le contentieux judiciaire. |

---

### Exemples annotés (références)

| Extrait | A | B | D | del | dem | jur | lit |
|---|---|---|---|---|---|---|---|
| « Nous ne pouvons pas attendre une certitude parfaite ; le principe de précaution impose d'agir. » (FR, rapporteur) | A1 | B5 | D2 | 0 | 0 | 0 | 0 |
| « The science is clear that these forever chemicals accumulate; we can't delay. » (US, démocrate) | A1 | B1 | D1 | 0 | 0 | 0 | 0 |
| « Families in my district have been exposed for years. We cannot wait for perfect certainty. » (US, démocrate) | A1 | B4 | D1 | 0 | 0 | 0 | 0 |
| « En fixant des seuils irréalistes, vous menacez la compétitivité. Attendons les conclusions de REACH. » (FR, ministre) | A2 | B3 | D3 | 0 | 0 | 1 | 0 |
| « Let the EPA finish its rulemaking based on sound science rather than legislating specific outcomes. » (US, républicain) | A2 | B2 | D2 | 1 | 1 | 0 | 0 |
| « Les riverains de Pierre-Bénite vivent un drame. Appliquons le principe pollueur-payeur. » (FR, LFI) | A1 | B4 | D4 | 0 | 0 | 0 | 1 |
| « These studies aren't settled science; we need more data before we act. » (US, républicain) | A2 | B1 | D1 | 0 | 1 | 0 | 0 |
| « C'est à l'échelon européen, via REACH, que la régulation doit se construire. » (FR, gouvernement) | A2 | B5 | D2 | 1 | 0 | 1 | 0 |

---

### Ta tâche

Annote chacun des passages ci-dessous. Pour chaque passage :

1. Donne le code A (A0/A1/A2/A3).
2. Donne le code B (B0/B1/B2/B3/B4/B5).
3. Donne le code D (D0/D1/D2/D3/D4).
4. Donne les 4 drapeaux (0 ou 1) : delegation, demarcation, jurisdiction, litigation.
5. En une phrase, explique le code A que tu as attribué (justification).

Réponds **uniquement** sous forme d'un tableau CSV avec les colonnes suivantes,
sans texte introductif ni conclusion :

```
id,A,B,D,delegation,demarcation,jurisdiction,litigation,justification_A
```

Ne devine pas et ne sur-interprète pas. Si un passage ne contient pas
d'argument clair sur la décision sous incertitude, code A0.

---

### Passages à annoter

[COLLER ICI LES 15 LIGNES DU FICHIER pilote_15.csv : colonnes id, locuteur, pays, texte]

---

## APRÈS L'ANNOTATION LLM — calcul du kappa

Une fois que tu as ton propre codage (colonnes A, B, D remplies) ET le codage
du LLM, lance ce script Python depuis le dossier `pfas-corpus` :

```python
# src/compute_kappa.py
"""
Calcule le Cohen's kappa entre deux fichiers d'annotation du pilote.

Usage :
    python src/compute_kappa.py \
        data/processed/pilote_humain.csv \
        data/processed/pilote_llm.csv
"""
import csv, sys
from pathlib import Path

def load(path):
    return {r["id"]: r for r in csv.DictReader(
        open(path, encoding="utf-8-sig"))}

def kappa(ann1, ann2, col):
    ids = sorted(set(ann1) & set(ann2))
    a = [ann1[i][col] for i in ids]
    b = [ann2[i][col] for i in ids]
    n = len(a)
    if n == 0: return float("nan")
    cats = sorted(set(a) | set(b))
    # accord observé
    po = sum(x == y for x, y in zip(a, b)) / n
    # accord attendu par hasard
    pe = sum((a.count(c)/n) * (b.count(c)/n) for c in cats)
    return round((po - pe) / (1 - pe) if pe < 1 else 1.0, 3)

if len(sys.argv) < 3:
    print("Usage: python src/compute_kappa.py humain.csv llm.csv")
    raise SystemExit

h, l = load(sys.argv[1]), load(sys.argv[2])
print(f"\n{'Dimension':12} {'Kappa':>8}  Interprétation")
print("-" * 45)
seuils = [(0.80,"presque parfait"),(0.61,"substantiel"),
          (0.41,"modéré"),(0.21,"passable"),(0,"faible")]
for col in ["A","B","D","delegation","demarcation","jurisdiction","litigation"]:
    k = kappa(h, l, col)
    label = next(l for thr,l in seuils if k >= thr)
    print(f"{col:12} {k:8.3f}  {label}")
```

Les kappas < 0,40 sur une dimension signalent une définition à clarifier avant
de lancer l'annotation complète. Révise la définition incriminée dans le manuel,
re-code les passages litigieux, et redocumente la révision.

---

## Ce qu'on documente dans le mémoire

Dans la section **Méthode / Évaluation de la fiabilité** :

> "La fiabilité de la grille a été évaluée par double-annotation d'un
> sous-corpus de 15 prises de parole (N = 9 françaises, N = 6 américaines),
> stratifié pour représenter les différents pays, chambres et familles
> politiques. Le kappa de Cohen a été calculé séparément pour chacune des
> trois dimensions (A, B, D) et pour les quatre drapeaux transversaux.
> Le second annotateur était un LLM [nom + version], ayant reçu les mêmes
> instructions et exemples que l'annotateur principal ; cette approximation
> surestime vraisemblablement la fiabilité réelle par rapport à un double-
> codage entièrement humain, et est présentée comme borne haute."

Rapporter les kappas obtenus par dimension, les catégories litigieuses, et les
révisions de grille qui en ont découlé.
