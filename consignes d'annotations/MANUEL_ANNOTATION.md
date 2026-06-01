# Manuel d'annotation — Mobilisation de la science et de l'incertitude dans les débats parlementaires sur les PFAS

Version 1.0 — corpus France/États-Unis

Ce manuel définit la grille de codage appliquée aux prises de parole du corpus
`corpus_pfas.csv`. Il sert deux usages : guider l'annotation manuelle du
sous-corpus de référence (gold standard), et servir de jeu d'exemples (*few-shot*)
pour la classification automatique. Il est un livrable du dépôt.

---

## 1. Unité d'analyse

L'unité codée est **la prise de parole** (une ligne du CSV, colonne `texte`).
On ne segmente pas en sous-phrases : on code la prise de parole dans son ensemble,
selon son **argument dominant**.

Certaines prises de parole ne contiennent aucun argument sur le rapport
science/incertitude/décision (procédure, remerciements, annonce de vote). Elles
reçoivent les codes `A0` et `B0` et sont exclues de l'analyse principale, mais
restent dans le corpus.

---

## 2. Principe bidimensionnel

Chaque prise de parole reçoit **deux codes obligatoires et indépendants** :

- **Dimension A — Direction temporelle de la décision face à l'incertitude.**
  Que fait l'orateur de l'incertitude scientifique ? Pousse-t-il à agir, à
  attendre, à déléguer, ou à trancher politiquement ?

- **Dimension B — Type d'autorité invoquée.**
  Sur quelle source de légitimité l'orateur appuie-t-il sa position ?

Plus **deux drapeaux transversaux optionnels** (présents / absents) :

- **C1 — argument de niveau juridictionnel** (fédéral vs État aux USA ; UE vs
  national en France).
- **C2 — argument de responsabilité par le contentieux** (la réparation passe
  par les procès / la responsabilité civile des pollueurs).

A et B sont **orthogonaux** : toutes les combinaisons sont possibles. Un même
orateur peut invoquer la science académique (B1) pour demander d'attendre (A2)
ou pour agir tout de suite (A1).

---

## 3. Dimension A — Direction temporelle

### A0 — Aucun argument décisionnel
Procédure, remerciements, présentation factuelle neutre sans implication d'action.
> *« La parole est à M. le ministre. »* / *« Je remercie le rapporteur. »*

### A1 — Agir maintenant sous incertitude
L'incertitude (ou l'absence de certitude parfaite) **ne doit pas retarder**
l'action. Registre de la précaution, de la prévention, de l'irréversibilité du
dommage, de l'urgence sanitaire.
> *« Nous ne pouvons pas attendre une certitude parfaite pour agir. »*
> *« We cannot wait for perfect certainty while people get sick. »*

**Règle de décision :** l'orateur reconnaît une incertitude OU une menace, et en
tire la conclusion qu'il faut agir **sans attendre** davantage de preuves.

### A2 — Différer l'action en attendant des preuves
L'action doit être **suspendue** ou allégée tant que les preuves scientifiques
sont jugées insuffisantes, incomplètes, ou non consolidées.
> *« Légiférer avant que la science ne soit complète, c'est aller trop vite. »*
> *« We should let the data come in before we regulate. »*

**Règle de décision :** l'incertitude est mobilisée comme **raison de ne pas agir
maintenant** (ou d'agir moins).

### A3 — Déléguer la décision à l'expertise / au régulateur
La décision est renvoyée à une instance technique ou réglementaire (agence,
nouvelle étude commandée, processus de *rulemaking* en cours). Distinct de A2 :
l'orateur ne réclame pas « plus de preuves » mais **déplace la compétence
décisionnelle** vers un autre acteur.
> *« Laissons l'EPA terminer son processus réglementaire. »*
> *« C'est à l'Anses de fixer les valeurs, pas au législateur. »*

**Règle de décision :** la solution proposée est *qui décide* (un expert/régulateur),
pas *quand* on décide.

### A4 — Trancher politiquement
La décision est assumée comme un **choix politique** que l'orateur revendique
indépendamment de l'état de la preuve — soit en assumant le risque, soit en
affirmant la primauté de la volonté politique sur l'expertise.
> *« C'est un choix de société, pas une question technique. »*
> *« Le Parlement doit prendre ses responsabilités, point. »*

**Règle de décision :** l'orateur revendique explicitement la décision comme
politique, au-delà (ou contre) l'arbitrage de l'expertise.

### Départage A1 / A2 / A3 / A4 (cas ambigus)
- Si l'orateur dit « la science est claire, agissons » → **A1** (pas A4 : l'action
  s'appuie sur la science, pas contre elle).
- Si l'orateur dit « attendons l'agence » → A3 si l'instance est nommée/identifiable ;
  A2 si c'est un vague « il faut plus d'études ».
- Si plusieurs directions coexistent, coder la **dominante** en principal, l'autre
  en secondaire.

---

## 4. Dimension B — Type d'autorité invoquée

### B0 — Aucune autorité invoquée
Aucune source de légitimité mobilisée (procédure, opinion personnelle sans appui).

### B1 — Autorité scientifique académique
Chercheurs, publications, études scientifiques, universités, communauté
scientifique en général, « la science » comme corpus de connaissances.
> *« Les études épidémiologiques montrent un lien avec certains cancers. »*

### B2 — Autorité d'agence publique
Agences et institutions publiques d'expertise : Anses, Santé publique France,
HCSP, INERIS ; EPA, ATSDR, CDC.
> *« L'Anses a recommandé d'abaisser les seuils. »*
> *« The EPA's own assessment confirms the risk. »*

### B3 — Autorité juridique / normative
Le droit comme source d'autorité : principe de précaution (norme
constitutionnelle française), REACH et droit de l'Union, TSCA, CERCLA/Superfund,
jurisprudence citée comme norme, engagements internationaux.
> *« Le principe de précaution a valeur constitutionnelle. »*
> *« CERCLA already gives EPA this authority. »*

**Distinction B3 / C2 :** B3 = le droit/la norme est invoqué comme *fondement* de
légitimité. C2 = le *contentieux* est proposé comme *mécanisme* de réparation
(voir §6).

### B4 — Autorité économique / coût-bénéfice
Compétitivité industrielle, faisabilité économique, coût pour les entreprises ou
les collectivités, analyse coût-bénéfice formelle, emploi.
> *« Vous menacez la compétitivité de notre industrie chimique. »*
> *« This bill will hamstring our small businesses and water utilities. »*

### B5 — Autorité empirique territoriale / expérientielle
Cas de contamination concret, territoire affecté, témoignage de victimes ou
d'habitants, expérience vécue de la circonscription.
> *« Les riverains de Pierre-Bénite vivent un drame sanitaire. »*
> *« Families in my district have been exposed for years. »*

### B6 — Travail de démarcation (boundary-work)
L'orateur **trace une frontière** entre science légitime et illégitime :
disqualifie une source (« études financées par l'industrie »), oppose « vraie
science » et idéologie, conteste la qualité ou l'indépendance d'une expertise.
> *« Ce ne sont pas des études indépendantes, elles sont financées par les
> industriels. »*
> *« Let's base this on sound science, not activism. »*

**Règle de décision :** B6 n'est codé que s'il y a un acte explicite de
*démarcation* (inclure/exclure une source du domaine de la science légitime), pas
un simple appel à la science (qui serait B1).

### Départage B (cas ambigus)
- « La science est claire » sans source précise → **B1**.
- Une agence nommée → **B2** (prioritaire sur B1 si l'agence est l'argument).
- Le principe de précaution → **B3** (norme), même s'il parle de science.
- Si coexistence, coder la **dominante** en principal.

---

## 5. Drapeaux transversaux (0 = absent, 1 = présent)

### C1 — Argument de niveau juridictionnel
Présent si l'orateur mobilise la répartition des compétences entre niveaux :
fédéral vs État (USA), UE vs national / national vs collectivités (France).
> *« This is a matter for the States, not the federal government. »*
> *« C'est à l'échelon européen que cela doit se régler. »*

### C2 — Responsabilité par le contentieux
Présent si la réparation/sanction est pensée via les procès, la responsabilité
civile, le « pollueur-payeur » sous l'angle judiciaire.
> *« Les industriels paieront devant les tribunaux. »*
> *« Companies will be held liable through litigation. »*

C1 et C2 sont indépendants de A et B et peuvent accompagner n'importe quel code.

---

## 6. Règles de codage générales

1. **Deux codes obligatoires** par prise de parole : un A (A0–A4), un B (B0–B6).
2. **Codes secondaires optionnels** (`A_sec`, `B_sec`) pour les passages qui
   portent clairement deux arguments. Le kappa se calcule sur le **principal**.
3. **Drapeaux** C1, C2 : 0 ou 1, indépendamment.
4. **Dominance** : en cas de pluralité, le code principal est celui qui porte la
   *conclusion* de la prise de parole (ce vers quoi l'orateur veut conduire).
5. **Ne pas inférer** au-delà du texte : on code ce qui est dit, pas ce que
   l'orateur « pense probablement ».
6. **Langue** : mêmes définitions en français et en anglais. Les exemples
   bilingues servent de référence.
7. **Cas vraiment indécidable** : coder A0/B0 et signaler en commentaire pour
   discussion d'arbitrage.

---

## 7. Procédure d'annotation et accord inter-annotateur

1. Deux annotateurs codent **indépendamment** un échantillon commun de 40 prises
   de parole (stratifié : France/US, par chambre, par famille politique, par rôle).
2. Calcul du **Cohen's kappa** séparément sur la dimension A et la dimension B.
3. Analyse qualitative des désaccords ; révision des définitions litigieuses.
4. Un annotateur code ensuite le reste du gold standard (~120 prises de parole au
   total) avec la grille stabilisée.
5. Le gold standard sert à évaluer la classification automatique (précision,
   rappel, F1 par code).

Interprétation indicative du kappa (Landis & Koch) : <0,20 faible ; 0,21–0,40
passable ; 0,41–0,60 modéré ; 0,61–0,80 substantiel ; >0,80 presque parfait.
Pour une tâche d'annotation argumentative fine, un kappa modéré à substantiel est
un bon résultat et doit être discuté honnêtement.

---

## 8. Exemples complets annotés (extraits du corpus)

| Orateur (pays) | Extrait abrégé | A | B | C1 | C2 |
|---|---|---|---|---|---|
| Thierry, rapporteur (FR) | « Nous ne pouvons pas attendre une certitude parfaite ; le principe de précaution impose d'agir. » | A1 | B3 | 0 | 0 |
| Pallone, D (US) | « The science is clear that these forever chemicals accumulate; we can't delay. » | A1 | B1 | 0 | 0 |
| Dingell, D (US) | « Families in my district have been exposed for years. We cannot wait. » | A1 | B5 | 0 | 0 |
| Lescure, ministre (FR) | « Vous menacez la compétitivité ; attendons les conclusions de REACH. » | A2 | B4 | 1 | 0 |
| Rodgers, R (US) | « Let the EPA finish its rulemaking based on sound science rather than legislating. » | A3 | B2 | 0 | 0 |
| Stambach-Terrenoir, LFI (FR) | « Les riverains de Pierre-Bénite ; appliquons le pollueur-payeur. » | A1 | B5 | 0 | 1 |
| Shimkus, R (US) | « These studies aren't settled science; we need more data before acting. » | A2 | B6 | 0 | 0 |
| Béchu, gouvernement (FR) | « C'est à l'échelon européen, via REACH, que la régulation doit se construire. » | A3 | B3 | 1 | 0 |

Ces huit lignes constituent le noyau d'exemples *few-shot* pour la classification
automatique. Elles couvrent toutes les valeurs de A, l'essentiel de B, et les deux
drapeaux.
