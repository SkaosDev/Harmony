# Phase 7 — une IA d'état plus forte, explicable et montrée (design)

> **Statut (30 nov. 2026)** : plan validé par Clément, **rien n'est implémenté**. Tâches : `docs/TODO.md`,
> Phase 7. **Échéance unique : 4 déc. 2026** (présentation interne, article, Submission D). Rien n'est
> prévu pour le 11 déc.
> **Lecteur visé** : la session Claude Code (ou le membre de l'équipe) qui implémente la Phase 7.
> **Base** : modèle v3 et couche personnelle (spec `2026-11-23-modele-etat-v2-design.md`), « For you »
> depuis l'état détecté (TODO 6.18).

---

## 0. Avant de commencer

1. Lire `CLAUDE.md`, puis `docs/PROJECT.md` aux sections suivantes :
   - §3 (décisions) ;
   - §6.5 à §6.8 (modèle, résultats, export, v2) ;
   - §8 (file, suggestion) ;
   - §11 (confidentialité).

   Lire ensuite ce document en entier, puis la spec v2 §2 (preuves) et §4 (formules).
2. Règles dures inchangées :
   - données de santé seulement sur le téléphone (les réponses aux questions en font partie) ;
   - le Worker ne reçoit que des titres, des artistes et des notes MuSe publiques ;
   - jamais d'émotion nommée, aucune promesse médicale ;
   - personnes entières tenues à part ; couche personnelle évaluée chronologiquement ;
   - inconnu ≠ zéro ;
   - aucune donnée EmoPhone, UC Irvine ou LifeSnaps dans Git (agrégats seulement) ;
   - aucune mention de Claude dans les commits ;
   - tout écran vient d'abord du canvas de design (`docs/design/`).
3. **Rien n'est adopté d'avance.** Une piste change l'app seulement si son critère (écrit ici, avant
   les résultats) est satisfait. Une piste qui échoue garde ses figures et son résultat dans le
   rapport, mais ne change pas l'app.
4. **Pilote (26 nov. – 2 déc.).** Ce qui change la construction des files (A1, A2, A4, M7 sur la
   suggestion, R1) est codé et testé, mais n'est installé sur l'iPhone qu'**après l'export du pilote
   du 2 déc.** On installe en mise à jour (`devicectl install`, sans désinstaller), pour que les
   données restent.
   *Remplacé le 30 nov. 2026 (décision de Clément, PROJECT.md §3) : tout est installé dès que c'est
   codé et testé, en mise à jour, chaque installation datée dans `docs/pilot-protocol.md` §10.7.*
5. Organisation :
   - une branche par item TODO ;
   - commits progressifs en rotation Lucas → Riad → Cyprien, auteur = committer ;
   - tests verts avant chaque commit ;
   - case TODO cochée seulement quand sa ligne ✔ est vérifiée ;
   - push et PR sur demande.

---

## 1. Intention

Le cœur de Harmony est de **bien estimer l'état de la personne** (énergie, agrément, stress) pour lui
proposer la bonne musique. La Phase 7 a trois buts :
1. **Rendre l'estimation plus forte**, là où il reste un levier mesurable : la personne elle-même,
   son état récent, sa propre échelle, des signaux bruts que nous n'avons jamais essayés.
2. **La rendre explicable et honnête** : ce qui pèse dans l'estimation, la confiance du modèle et une
   mesure sur données réelles.
3. **La montrer** : figures pour l'article et la présentation du 4 déc., graphiques dans l'app,
   Apple Intelligence sur le téléphone.

---

## 2. Ce qui est déjà su : ne pas refaire

Ces résultats viennent de la spec v2 §2 et de PROJECT.md §6.5 et §6.8. Ils ont été mesurés sur
EmoPhone D-1 + D-2, en 5 groupes de participants entiers.

| Piste | Résultat |
|---|---|
| LR réglée, interactions, HistGB, MLP, ensembles **sur les 17 features** | Rien ne bat la LR simple de plus que l'écart entre groupes |
| Multi-tâche, chaîne, régression centrée | ≤ +0,004 |
| Nouvelles features agrégées (contexte de journée, FC au repos, METs, type d'activité) | ≈ 0 chacune |
| Pentes personnelles | +0,003 |
| Questions « au moment incertain » | Pires que le hasard (0,660 contre 0,665) |
| LifeSnaps | Pas de gain ; effet de l'heure inversé |
| Stress, modèle commun 17 features (6.18) | 0,541 ± 0,019 contre 0,543 ± 0,011 pour l'heure seule |

Leviers déjà mesurés :
- **Personnalisation simulée** (2 réponses par jour) :
  - énergie 0,555 → 0,666 ; jours 4–7 : 0,640 contre 0,571 ;
  - agrément 0,529 → 0,704 ;
  - **stress 0,541 → ≈ 0,67 avec des réponses de stress**.

Ce qui n'a **jamais** été essayé :
- les séries brutes minute par minute ;
- un modèle hiérarchique qui *apprend* la force de l'a priori ;
- l'échelle ordinale des réponses ;
- un terme d'état récent ;
- la calibration et la confiance ;
- une mesure sur un vrai utilisateur (le pilote).

Outils : `.venv` avec scikit-learn 1.5.2 (fixé pour coremltools 8), coremltools 8.3 et matplotlib.
**Pas de PyTorch.** Tout réseau est entraîné avec scikit-learn, et ses poids sont exportés en JSON puis
calculés en Swift, comme `LogisticParams`. Le Core ML updatable (M8) passe par coremltools.

---

## 3. Modèle d'état

Règles communes à §3 :
- groupes de `train.folds` sur D-1 + D-2 ; réglages choisis par sélection imbriquée dans les groupes
  d'entraînement ;
- couche personnelle simulée chronologiquement avec `ml/simulate_wp_b0.py` (étiquette « passé
  seulement », mêmes rythmes de réponse) ;
- **D-3 ouverte une seule fois par candidat final**, résultat écrit dans un nouveau fichier de preuve
  `data/results/phase7-<piste>.json` (création exclusive, comme `--confirm-d3`) ;
- résultats agrégés notés dans PROJECT.md §6.5 et §6.8 ;
- figures en PDF et SVG dans `docs/figures/` (agrégats seulement).

### M1 — Évaluation réelle sur le pilote (P0)
- **But** : la mesure principale de l'IA sur un vrai utilisateur.
- **Méthode** : depuis l'export du pilote (`data/pilot/`), AUROC chronologique de `pCommonBefore`
  contre `pPersonalBefore`, et leur différence, pour l'énergie et l'agrément, sur les jours d'usage
  1–3, 4–7 et la semaine. Bootstrap sur les jours (2 000 tirages, graine fixe), comme le protocole §7.4.
- **Figure** : AUROC commune et personnelle par période, avec intervalles, et la courbe attendue par la
  simulation (0,534 contre 0,736 sur les jours 4–7) en pointillé.
- **Pas de critère d'adoption** : c'est une mesure. Elle est rapportée telle quelle.

### M2 — Stress personnel (P0)
- **But** : rendre le stress utile, puisque le modèle commun ne fait pas mieux que l'heure.
- **Candidats**, simulés chronologiquement sur D-1 + D-2 (étiquette `stress_high`) :
  - a) le modèle stress commun actuel (rang personnel, 6.18) ;
  - b) l'agrément personnel inversé, `1 − σ(z_V + b_V)`, appris des seules réponses d'agrément
    (aucune nouvelle question) ;
  - c) un décalage personnel de stress `b_S`, appris d'une réponse de stress facultative (même forme
    que `b_E`) ;
  - d) b combiné à l'énergie personnelle : `σ(w₁·(−logit p_V) + w₂·logit p_E)`, avec des poids appris
    dans les groupes d'entraînement.
- **Critère** : un candidat est adopté s'il fait ≥ +0,05 d'AUROC sur les jours 4–14 contre a, dans
  ≥ 4/5 groupes. S'il y en a plusieurs, on prend celui qui demande le moins à l'utilisateur
  (b, puis d, puis c).
- **Si seul c passe** : **s'arrêter et demander à Clément**. Ajouter une question de stress revient
  sur la décision « pas de question de stress » (spec v2 §5).
- **Si adopté** : `CurrentState.stressRank` est remplacé par le stress personnel dans le « For you »
  (PROJECT.md §8 mis à jour), avec des fixtures Swift/Python.
- **Figure** : AUROC du stress par jour d'usage, pour les quatre candidats.

### M3 — État récent (P0)
- **But** : la spec v2 dit que le gain vient « de l'habitude et de l'état récent ». Elle n'a jamais
  testé de terme dédié à l'état récent.
- **Méthode** : dans la couche personnelle, on ajoute `β · z_dernière_réponse · exp(−Δt/h)`, où
  `z_dernière_réponse` est l'écart de la dernière réponse à la moyenne personnelle sur 14 jours.
  h ∈ {1, 3, 6} h et β sont choisis par sélection imbriquée.
- **Critère** : ≥ +0,01 d'AUROC chronologique (énergie, sur la période) dans ≥ 4/5 groupes, et aucun
  groupe en dessous de −0,01.
- **Si adopté** : même calcul en Swift dans `PersonalLayer`, avec des fixtures
  (`ml/make_personal_fixtures.py`).
- **Figure** : gain selon Δt depuis la dernière réponse.

### M4 — Séquence de FC minute par minute (P2)
- **But** : la seule piste « modèle plus puissant » jamais essayée. Les 17 features sont des moyennes
  de fenêtres ; ici, le modèle voit la forme des 60 dernières minutes.
- **Données** : on construit des tables locales depuis les archives capteurs (`data/`, ignoré par Git).
  Pour chaque réponse :
  - FC rééchantillonnée par minute sur `(t−60 min, t]`, z-scorée avec la référence personnelle de 7 à
    14 jours ;
  - log des pas par minute ;
  - un masque « inconnu ». Inconnu reste inconnu, jamais 0.
- **Modèles** (scikit-learn) :
  - (i) un `MLPClassifier` sur [séquence FC, séquence pas, masque, 3 features d'heure] ;
  - (ii) une « convolution » à filtres fixes : moyennes, pentes et écarts sur des fenêtres glissantes
    de 5, 15 et 30 min, suivie d'une LR.

  Le choix de la taille et de la régularisation se fait par sélection imbriquée. Le repli heure seule
  sans FC reste inchangé.
- **Critère** : ≥ +0,01 d'AUROC contre la LR v3 (règle app), dans ≥ 4/5 groupes, **puis** sur D-3 une
  seule fois : ≥ LR v3.
- **Si adopté** :
  - poids exportés dans `model_params.json` (nouveau bloc), calcul en Swift et fixtures golden
    (séries synthétiques) ;
  - la séquence est construite dans `FeatureBuilder` depuis les échantillons HealthKit déjà lus ;
  - test de latence : l'état reste calculé en moins de 2 s (NFR3) ;
  - la couche personnelle s'applique au logit du nouveau modèle.
- **Figures** : AUROC par groupe LR contre séquence ; importance des minutes par permutation (quelles
  minutes avant la réponse comptent).

### M5 — Modèle bayésien hiérarchique (P1)
- **But** : apprendre des données la force de l'a priori de la couche personnelle (τ_E = 2,0 et
  τ_V = 1,5 aujourd'hui, réglés en 6.5) et mesurer quelle part de l'énergie est propre à la personne.
- **Méthode** : régression logistique à effet aléatoire par participant (intercept ~ N(0, σ²)),
  ajustée sur D-1 + D-2 par approximation de Laplace et maximum de vraisemblance marginale, en numpy.
  On en tire σ, l'ICC sur l'échelle latente (σ² / (σ² + π²/3)), et les τ qui correspondent à σ.
- **Critère** : les τ appris remplacent les τ réglés si la simulation chronologique n'est pas moins
  bonne (différence ≥ −0,005 en moyenne, et pas plus de 1 groupe sous −0,01).
- **Si adopté** : les constantes de `PersonalLayer` (Swift et Python) sont mises à jour, avec des
  fixtures.
- **Figures** : ICC énergie, agrément et stress ; rétrécissement (intercepts estimés selon le nombre
  de réponses).

### M6 — Prédiction ordinale (P1)
- **But** : la couche personnelle n'utilise que « au-dessus / en dessous de l'habitude » alors que la
  réponse a 7 niveaux (−3…+3). L'échelle complète pourrait apprendre plus vite.
- **Méthode** : décalage personnel dans un modèle à lien cumulatif (seuils communs appris sur
  EmoPhone, décalage personnel `b` comme aujourd'hui), estimé par Newton avec le même a priori.
  La sortie reste P(au-dessus de l'habitude), pour ne rien changer en aval.
- **Critère** : ≥ +0,01 d'AUROC chronologique sur les jours 4–7, dans ≥ 4/5 groupes.
- **Si adopté** : `PersonalLayer` et `personal_layer.py` sont modifiés à l'identique, avec des
  fixtures. Les notifications à 3 niveaux (−2/0/+2) passent par le même modèle.
- **Figures** : AUROC selon le nombre de réponses (binaire contre ordinal) ; matrice de confusion des
  niveaux.

### M7 — Calibration et confiance (P0)
- **But** : savoir quand le modèle sait, ne pas suggérer au hasard et le montrer honnêtement.
- **Méthode** :
  - diagramme de fiabilité et erreur de calibration (ECE) du modèle commun et de la couche
    personnelle, en simulation ;
  - variance a posteriori de `b_E` et `b_V` par Laplace (la courbure de Newton est déjà calculée dans
    `PersonalLayer`) ;
  - prédiction conforme (split, dans les groupes d'entraînement) pour un ensemble « sûr / pas sûr » ;
  - courbe couverture / AUROC (prédiction sélective).
- **Critère pour l'app** : on choisit en simulation le seuil d'incertitude qui garde ≥ 60 % de
  couverture et donne le meilleur AUROC sur la part couverte. Le « For you » s'abstient en dessous
  (PROJECT.md §8 mis à jour). Si aucun seuil n'améliore l'AUROC couvert de +0,02, l'app ne change pas
  et seules les figures restent.
- **Figures** : diagrammes de fiabilité ; courbe couverture / AUROC.

### M8 — Entraînement Core ML sur l'iPhone (P2)
- **But** : montrer un apprentissage sur l'appareil avec les outils d'Apple.
- **Méthode** :
  - **lire d'abord la doc Apple de `MLUpdateTask` et des modèles updatable** (mes connaissances
    peuvent dater) ;
  - modèle Core ML updatable : une couche dense 17 → 1 sigmoïde, initialisée avec la LR v3, dont le
    biais (et, en variante, les poids) sont affinés sur les réponses étiquetées, avec SGD, taux et
    nombre d'époques fixés ;
  - même calcul en Python, simulé chronologiquement contre le décalage actuel.
- **Critère** : adopté comme estimation personnelle seulement s'il bat le décalage de ≥ +0,01 dans
  ≥ 4/5 groupes. Sinon, il tourne **en ombre** (calculé, journalisé, visible dans Debug), pour la
  démonstration.
- **Figure** : AUROC chronologique décalage contre Core ML updatable.

### M9 — « Ce que Harmony sait de toi » (P0)
- **But** : montrer dans l'app, sans chiffre médical, si l'estimation colle à la personne.
- **Méthode** : sur 14 jours, part des réponses étiquetées pour lesquelles l'estimation d'avant la
  réponse (`pPersonalBefore`, sinon `pCommonBefore`) était du bon côté de 0,5. On l'affiche dès
  6 réponses étiquetées (même seuil que la carte « Your answers »), avec le nombre de réponses.
- **App** : une ligne dans l'écran « Your week » (B2), avec un texte neutre (« Harmony matched N of
  your last M answers »). Les mots sont relus par Cyprien et passent la liste de mots interdits.

---

## 4. IA explicable

### E1 — « Ce qui pèse maintenant » (P0)
- **App** : pour l'estimation d'énergie courante, contribution de chaque entrée = `coef × (valeur −
  moyenne) / écart`, après imputation. Les contributions sont regroupées en quatre barres : heure,
  fréquence cardiaque, pas, sommeil. Le décalage personnel forme une cinquième barre, « your
  answers ».
  - Graphique en barres (Swift Charts), sans valeur de santé brute ni émotion nommée.
  - Emplacement : maquette à faire (panneau depuis la raison du lecteur, ou dans « Your week »).
- **Rapport** : importances globales (coefficients standardisés, énergie, agrément, stress), effet de
  l'heure (courbe de probabilité sur 24 h) et effet de la FC.
- **Tests** : la somme des contributions et de l'intercept égale le logit (1e-12) ; une entrée
  inconnue a la contribution de sa médiane.

### E2 — Ton rythme d'énergie (P0)
- **App** : profil par heure de la journée, tiré des points de grille des 14 derniers jours (rang
  personnel moyen par tranche horaire) et des réponses quand elles existent. Il est affiché dans
  « Your week ». Les heures sans donnée sont des trous, jamais 0.
- **Rapport** : rythmes agrégés de participants EmoPhone (moyenne et dispersion par heure), jamais un
  participant seul.

### E3 — Notes de morceaux par embeddings (P1)
- **But** : réduire la dépendance au LLM (Spearman 0,26 en énergie, 0,32 en positivité).
- **Méthode** : `NLEmbedding.sentenceEmbedding(for: .english)` sur « titre — artistes — genre MuSe de
  l'artiste s'il est connu », puis les k plus proches voisins parmi les morceaux MuSe notés, en
  moyenne pondérée. Le tout tourne sur le téléphone.
- **Évaluation** : script Swift sur macOS, sur le jeu test de 2 000 morceaux de `ml/llm_check.py`
  (les morceaux test sont exclus des voisins). Spearman et MAE contre MuSe, pour le kNN seul, le LLM
  seul et la moyenne LLM + kNN.
- **Critère** : on adopte la variante qui a le meilleur Spearman, si elle bat le LLM seul de ≥ +0,05
  en énergie ou en positivité sans perdre plus de 0,02 sur l'autre. L'origine du score (`SongScore.
  origin`) gagne la valeur `embed` ou `blend`, avec une migration légère vérifiée sur une copie du
  store.
- **Figure** : prédit contre MuSe pour chaque variante.

---

## 5. Musique et file

- **A1 — Apprentissage par morceau (P1).** Un `SongPreference` pur, calculé depuis `FeedbackEvent`
  et la situation du `QueueRecord`, est ajouté à `TrackPicker.cost` :
  - like −0,10, écoute complète −0,05, skip +0,15 ;
  - poids `exp(−Δt/14 j)` ;
  - total borné à ±0,3, par situation.

  Ces constantes sont provisoires et notées dans PROJECT.md §8.
  Tests : un morceau liké passe devant un égal, un skip récent le fait reculer, l'effet s'efface, une
  autre situation n'est pas touchée.
- **A2 — File ajustée en direct (P2).** Lire d'abord `PlayerController`, `PlaybackTracker` et le
  remplissage de la playlist « Harmony ». Après 2 skips de suite, les cibles restantes repartent de
  l'énergie du dernier morceau écouté en entier (sinon de `e0`) vers le but, avec la même direction.
  Le changement est noté dans `QueueRecord` (champ optionnel, migration vérifiée).
  Tests : 2 skips donnent des cibles monotones ; 1 skip ne change rien ; Wind-down ne remonte jamais.
- **A3 — Notes LLM ancrées sur MuSe (P2).** On joint jusqu'à 3 ancres MuSe (titre, artiste, énergie,
  positivité) du même artiste, sinon du même genre, avec un champ optionnel `anchors` côté Worker
  (validé, borné, compatible avec l'ancienne app). Spearman avant et après sur le jeu de
  `llm_check.py`, ancres sans fuite des morceaux test. Le Worker n'est redéployé avec Wrangler que si
  le résultat est meilleur.
- **A4 — Renotation automatique (P1).** Au lancement, au plus une fois par jour : on retente les
  morceaux sans note et les `neutral`. L'échec du Worker est montré dans Library. Pas de changement
  de schéma.
- **R1 — Bandit contextuel (P2).** Thompson linéaire : récompense ~ stratégie × [1, e0, v0 ou rang
  de valence, rang de stress]. Minimum 0,15 par stratégie, comme aujourd'hui.
  - Simulation de regret dans un environnement synthétique décrit en clair : il est présenté comme
    **illustratif**, car il n'y a pas de données réelles de files.
  - Comparaison avec le bandit actuel. Adopté si le regret simulé n'est pas plus haut **et** si les
    tests de `QueueBandit` (minimum d'exploration, réinitialisation) passent.
  - **Figure** : courbes de regret.

---

## 6. Vitrine (maquettes dans le canvas d'abord)

Avant tout code d'écran :
1. lire le canvas (https://claude.ai/code/artifact/0daa5d2a-f709-49a4-b443-88a879845319) et les
   `.dc.html` existants ;
2. ajouter les maquettes ;
3. republier ;
4. **s'arrêter pour la validation de Clément** ;
5. copier les `.dc.html` dans `docs/design/` et mettre à jour le README.

Les éléments à dessiner :
- **B1 — Courbe de la file (P0)** : dans le lecteur, Swift Charts, cible d'énergie par position
  (`QueueItem.targetEnergy`) et énergie de chaque morceau choisi, morceau en cours mis en évidence.
- **B2 — « Your week » (P0)**, depuis une ligne de Settings :
  - files par situation ;
  - taux « Did it fit? » et part des skips par jour ;
  - réveil et durée de sommeil (nuit inconnue = trou) ;
  - rythme d'énergie (E2) ;
  - M9 ;
  - résumé D1 en tête.

  Les agrégats viennent d'un type pur `WeekSummary`, testé.
- **E1 — « What counts now » (P0)** : voir §4.
- **D1 — Apple Intelligence sur le téléphone (P1)** :
  - **lire d'abord la doc Apple de FoundationModels** (API, disponibilité, garde-fous) ;
  - `if #available(iOS 26, *)` et `SystemLanguageModel.default.availability` ;
  - deux usages : la raison de la file reformulée (la phrase fixe s'affiche d'abord, NFR3 tenu) et le
    résumé de « Your week » ;
  - prompt fait des seuls faits déjà calculés, sans valeur de santé brute ; tout reste sur le
    téléphone ;
  - filtre : liste de mots interdits existante et longueur maximale ; repli sur les phrases fixes ;
  - tests : filtre, repli sans modèle, contenu du prompt.

---

## 7. Pilote et rapport

- **C1** : `ml/pilot_figures.py` produit les figures du pilote depuis l'export (`data/pilot/`,
  ignoré) :
  - skip et fit avec intervalles bootstrap ;
  - M1 ;
  - récompense par stratégie ;
  - couverture de la montre.

  Agrégats seulement, aucune date ni donnée brute dans Git.
- **C2** : partie exploratoire de `ml/pilot_analysis.py` (départ du rang contre départ personnel,
  `e0Source`, avant et après le passage en actif), testée sur l'export synthétique.
- **C3** : rapport (`docs/main.tex`) et blog (`index.md`) :
  - tableaux et figures du pilote (TODO 4.7–4.9, 4.12, 6.15) ;
  - figures des pistes M, E et R, y compris les échecs ;
  - section Discussion (équipe, difficultés) d'au moins 200 mots ;
  - suppression de « Results will be in the final paper » ;
  - PDF compilé avec `tectonic`.

---

## 8. Ordre jusqu'au 4 déc.

| Priorité | Items |
|---|---|
| **P0** (article et démo) | 7.0 maquettes ; M2, M3, M7, E1 (avec leurs figures) ; E2 ; B1 ; B2 + M9 ; dès l'export du 2 déc. : M1, C1, C2, C3 |
| **P1** | M5, M6, E3, A1, A4, D1 |
| **P2** | M4, M8, R1, A2, A3 |

- Les simulations Python (M2, M3, M5, M6, M7) passent avant les écrans : leurs résultats décident de
  ce que les écrans affichent.
- Si le temps manque : **demander à Clément quoi couper**. Ne jamais reporter un item en silence.
- Installation sur l'iPhone après l'export du pilote, en mise à jour. On vérifie que les compteurs de
  « My data » ne bougent pas.

## 9. Vérification

- Python : `.venv/bin/python -m unittest` (tests existants et nouveaux, sur données synthétiques).
- Swift : `test_sim` de XcodeBuildMCP (simulateur iPhone 17), fixtures golden à 1e-6 ou mieux.
- Worker : tests TS (A3).
- Captures du simulateur en mode démo, comparées aux maquettes validées.
- Grep des mots interdits sur tout nouveau texte, y compris le texte généré par D1.
- Chaque résultat chiffré est noté dans PROJECT.md avec la commande qui le reproduit.
