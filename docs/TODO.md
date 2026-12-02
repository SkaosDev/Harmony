# Harmony — TODO (ordre d'implémentation)

> À lire avec `docs/PROJECT.md`. Les tâches sont **dans l'ordre** : une tâche ne dépend que de
> tâches situées au-dessus (ou dans une piste parallèle déjà terminée).
> Chaque tâche a une ligne **✔** : c'est le critère pour la cocher. Pas de ✔ vérifié → pas de case cochée.
>
> Pistes parallèles après la phase 0 : **APP** (Riad, Clément) · **ML** (Lucas, Clément) ·
> **CLOUD** (Clément) · **DOC** (tous). Initiales indicatives : R, L, C, Cy.
> Jalons : M1 15 nov. · M2 29 nov. · M3 6 déc. · M4 pilote du 26 nov. au 2 déc. → fin du projet le 4 déc.

---

## Phase 0 — Mise en place (5 → 9 nov.)

### 0.A Équipe et organisation
- [x] **0.A1** Décider qui code l'app et sur quel Mac (un seul MacBook Air déclaré). — ✔ décision écrite dans PROJECT.md §13.
- [x] **0.A2** Choisir un créneau de réunion hebdomadaire fixe. — ✔ créneau dans le README.
- [x] **0.A3** Confirmer qui prend Claude Pro (160 $ annoncés dans le rapport). — ✔ liste des 4 abonnés.
- [x] **0.A4** Lire ensemble PROJECT.md §3 (décisions) et §6 (contrat des features). — ✔ chacun a validé ou posé ses questions.

### 0.B Dépôt GitHub
- [x] **0.B1** Pousser le contenu de ce dépôt sur `SkaosDev/Harmony`. — ✔ `docs/`, `ml/`, `CLAUDE.md` visibles sur GitHub.
- [x] **0.B2** Ajouter les 3 autres membres comme collaborateurs. — ✔ invitations acceptées.
- [x] **0.B3** Protéger `main` : PR obligatoire, 1 relecture. — ✔ un push direct sur `main` est refusé.
- [x] **0.B4** Vérifier que `data/` est ignoré. — ✔ `git ls-files data/` n'affiche que `data/README.md`.
- [x] **0.B5** Créer un modèle de PR court (quoi, tâche TODO, comment vérifié). — ✔ `.github/pull_request_template.md`.

### 0.C Comptes et accès (C)
- [x] **0.C1** Acheter l'Apple Developer Program (99 $/an). — ✔ compte actif dans developer.apple.com.
- [x] **0.C2** Enregistrer l'identifiant d'app (ex. `com.firestarter.harmony`) avec la capacité HealthKit. — ✔ App ID visible avec HealthKit coché.
- [x] **0.C3** Enregistrer les iPhone de l'équipe (UDID). — ✔ appareils listés dans le compte.
- [x] **0.C4** Créer l'app sur le dashboard Spotify for Developers (propriétaire Premium). — ✔ Client ID obtenu.
- [x] **0.C5** Ajouter le bundle ID iOS et l'URI de redirection (ex. `harmony://callback`). — ✔ enregistrés dans le dashboard.
- [x] **0.C6** Ajouter les e-mails Spotify des membres (≤ 5) comme utilisateurs. — ✔ 4 utilisateurs listés.
- [x] **0.C7** Créer un compte Cloudflare (offre gratuite). — ✔ connexion OK.
- [x] **0.C8** Créer un compte API (Console) et acheter un petit crédit. — ✔ une clé API existe, stockée dans un gestionnaire de mots de passe, **pas** dans le dépôt.

### 0.D Postes de travail
- [x] **0.D1** Mac : Xcode 27.2 + outils en ligne de commande. — ✔ `xcodebuild -version`.
- [x] **0.D2** Mac : Node 18+ (pour XcodeBuildMCP et wrangler). — ✔ `node -v`.
- [x] **0.D3** Installer XcodeBuildMCP dans Claude Code. — ✔ `/mcp` le liste comme connecté.
- [x] **0.D4** PC Windows : Python 3.12, venv, `pip install -r ml/requirements.txt`. — ✔ `python -c "import sklearn; print(sklearn.__version__)"` → 1.5.2.
- [x] **0.D5** Copier les vagues EmoPhone (D1, D2, D3) dans `data/emophone/` sur la machine ML. — ✔ dossier présent, absent de `git status`.
- [x] **0.D6** Lancer `python ml/explore_d1.py --data data/emophone/D1`. — ✔ mêmes chiffres que le Table VII.

---

## Phase 1 — Fondations (→ M1, 15 nov.)

### 1.APP-a Projet Xcode (R/C)
- [x] **1.1** Créer le projet `Harmony` dans `app/` (SwiftUI, SwiftData, tests unitaires, iOS 18.0). — ✔ l'app vide se lance sur le simulateur.
- [x] **1.2** Activer les *synchronized folders* et créer les dossiers `App/ Features/ Core/ Services/ Resources/`. — ✔ un fichier ajouté sur disque apparaît dans Xcode sans modifier `project.pbxproj`.
- [x] **1.3** Capacité HealthKit + `NSHealthShareUsageDescription` dans Info.plist. — ✔ build signé sur un iPhone réel.
- [x] **1.4** Schéma d'URL `harmony` et `LSApplicationQueriesSchemes` = `spotify`. — ✔ ouvrir `harmony://test` dans Safari ouvre l'app.
- [x] **1.5** Fichier de config non versionné pour le Client ID Spotify et l'URL du Worker (`Config.xcconfig` ignoré + exemple versionné). — ✔ `git status` ne montre pas le vrai fichier.
- [x] **1.6** Écran racine avec les 3 onglets du design (Home, Library, Settings), contenus vides ; écran Debug accessible depuis Settings, en build Debug seulement. — ✔ navigation OK sur simulateur ; barre d'onglets conforme à `docs/design/V2-Accueil.dc.html`.

### 1.APP-b Modèle de données SwiftData (C)
- [x] **1.7** `Track` (spotifyId, title, artists, coverURL, source, addedAt). — ✔ test : insertion + lecture.
- [x] **1.8** `SongScore` (spotifyId, energy, positivity, origin). — ✔ test unitaire.
- [x] **1.9** `HourSummary` (hourStart, meanHR, hrCount, sdnnHRV, steps). — ✔ test unitaire.
- [x] **1.10** `NightSummary` (date, sleepMinutes, sleepEnd, wornFraction). — ✔ test unitaire.
- [x] **1.11** `QueueRecord`, `QueueItem`, `FeedbackEvent`, `Consent`. — ✔ tests unitaires.
- [x] **1.12** Conteneur SwiftData en mémoire pour les tests. — ✔ les tests ne laissent aucune donnée.

### 1.APP-c Protocoles et mode démo (C)
- [x] **1.13** Protocole `MusicProvider` (signIn, importLibrary, lookUp, play, save). — ✔ compile.
- [x] **1.14** Protocole `HealthProvider` (requestConsent, samples(type, since)). — ✔ compile.
- [x] **1.15** Fichiers démo synthétiques (`Resources/demo/`) : 14 jours de FC/pas/sommeil + 50 morceaux scorés. — ✔ générés par un script, aucune donnée réelle.
- [x] **1.16** `DemoMusicProvider` et `DemoHealthProvider` lisant ces fichiers. — ✔ test : renvoient les données attendues.
- [x] **1.17** Interrupteur « mode démo » dans Debug. — ✔ l'app fonctionne entièrement sur simulateur en mode démo.

### 1.APP-d Spotify (R)
- [x] **1.18** Prototype d'auth PKCE avec `ASWebAuthenticationSession` (verifier, challenge, échange du code). — ✔ un jeton d'accès obtenu sur un vrai iPhone.
- [x] **1.19** Stocker access/refresh token dans le Keychain. — ✔ le jeton survit à un redémarrage de l'app.
- [x] **1.20** Rafraîchissement automatique du jeton. — ✔ appel réussi après expiration simulée.
- [x] **1.21** Tester chaque endpoint prévu avec un vrai compte : `/me`, `/me/tracks`, `/me/top/tracks`, `/me/player/recently-played`, `/tracks/{id}`. — ✔ tableau OK/KO ajouté à PROJECT.md §9.
- [x] **1.22** Noter les scopes réellement nécessaires. — ✔ liste mise à jour dans PROJECT.md §9.
- [x] **1.23** Import paginé de `/me/tracks` (50 par page) dans `Track`. — ✔ nombre importé = nombre de titres aimés dans Spotify.
- [x] **1.24** Gestion du 429 (attendre `Retry-After`). — ✔ test avec une réponse simulée.
- [x] **1.25** Ajouter top tracks et écoutes récentes (source = top/recent). — ✔ doublons fusionnés.
- [x] **1.26** Déconnexion : supprimer les jetons (et la bibliothèque si l'utilisateur accepte). — ✔ Keychain vide après déconnexion.
- [x] **1.27** Mesurer le temps d'import de 2 000 titres (NFR3 : < 60 s). — ✔ temps noté dans PROJECT.md.

### 1.APP-e HealthKit (R/C)
- [x] **1.28** Demande d'autorisation pour FC, pas, HRV, sommeil, avec écran d'explication. — ✔ la feuille système s'affiche avec les 4 types.
- [x] **1.29** Lecture ancrée (`HKAnchoredObjectQuery`) de la FC depuis la dernière ancre. — ✔ les nouvelles mesures arrivent à chaque ouverture.
- [x] **1.30** Même chose pour les pas et la HRV. — ✔ valeurs cohérentes avec l'app Santé.
- [x] **1.31** Sommeil : seulement source Apple Watch, valeurs asleep*. — ✔ total d'une nuit = celui affiché dans l'app Santé (± 5 min).
- [x] **1.32** Résumés horaires et nocturnes, puis échantillons bruts jetés. — ✔ aucun échantillon brut stocké.
- [x] **1.33** **Mesure terrain** : fréquence réelle de la FC Apple Watch au repos et en journée (2 jours portés). — ✔ médiane de l'intervalle entre mesures notée dans PROJECT.md §6.4.
- [x] **1.34** Taux de port de la montre la nuit sur 3 nuits. — ✔ noté ; règle « 60 % » confirmée ou ajustée.

### 1.ML Données (L) — en parallèle de 1.APP
- [x] **1.35** Explorer D-2 et D-3 : même structure que D-1 ? colonnes ESM, échelles. — ✔ différences listées dans PROJECT.md §5.1.
- [x] **1.36** Vérifier si un participant peut apparaître dans deux vagues. — ✔ résultat noté ; identité inter-vagues non précisée par la documentation, question ouverte dans PROJECT.md §5.1.
- [x] **1.37** Lancer `explore_d1.py` sur D-2 puis D-3 (adapter le préfixe de fichier si besoin). — ✔ tableau de résultats par vague.
- [x] **1.38** Télécharger MuSe (v3, Kaggle) dans `data/muse/` ; afficher colonnes et plages de valeurs. — ✔ échelle de valence/arousal notée dans PROJECT.md §5.2.
- [x] **1.39** Script `ml/muse_build.py` → `muse.sqlite` réduit et reproductible localement (titre, artistes, genre, scores en centiles 0–1 et doublons traités selon PROJECT.md §5.2). — ✔ source retéléchargeable, base régénérable dans `data/` ignoré par Git ; 90 001 lignes lues, 89 269 gardées, taille et limite de 10 Mo documentées dans §5.2.
- [x] **1.40** Fonction de normalisation titre/artiste en Python (minuscules, accents, « feat. », « Remastered »…). — ✔ tests sur 20 cas.

### 1.DOC
- [ ] **1.41** Démo M1 au customer (Cyprien) : connexion, import, données santé, mode démo. — ✔ retours notés dans une issue GitHub.

---

## Phase 2 — Scores et modèle (→ M2, 29 nov.)

### 2.ML-a Features v1 (L/C) — cf. PROJECT.md §6.4
- [x] **2.1** Écrire `ml/features.py` : une seule source de vérité pour les features v1 (ordre fixe). — ✔ fonctions pures, testées.
- [x] **2.2** Moyennes personnelles sur les 14 jours **précédents** (prêtes à 7 jours). — ✔ test : aucune donnée future utilisée.
- [x] **2.3** Référence calculée sur une grille régulière (toutes les 30 min, montre portée). — ✔ même définition écrite dans PROJECT.md §6.
- [x] **2.4** FC rééchantillonnée à 1 mesure / 5 min, seuil 1 mesure par fenêtre. — ✔ test unitaire.
- [x] **2.5** Sommeil estimé + `hours_since_wake` + `sleep_unknown` (repris d'explore_d1). — ✔ avec les règles v0 (couverture minute par minute, fenêtre entière), nuits D-1 identiques à v0 (0 écart) ; avec les règles v1, nombre de nuits qui changent de statut et part de nuits connues notés dans PROJECT.md §6.
- [x] **2.6** Échelles D-3 ramenées sur −3..+3 avant l'étiquette. — ✔ test.
- [x] **2.7** Construire la table v1 pour D-1, D-2, D-3 (fichier local dans `data/`, jamais sur Git). — ✔ nombre de lignes par vague affiché.

### 2.ML-b Entraînement et évaluation (L)
- [x] **2.8** `ml/train.py` : validation croisée 5 groupes par participant sur D-1 + D-2. — ✔ AUROC et balanced accuracy affichées.
- [x] **2.9** Référence « heure seule » calculée de la même façon. — ✔ affichée à côté.
- [x] **2.10** Comparer : heure+FC vs heure+FC+pas+sommeil. — ✔ tableau dans PROJECT.md §6.5.
- [x] **2.11** Test unique sur D-3 (vague tenue à part). — ✔ résultat noté, sans réglage après coup.
- [x] **2.12** (Optionnel) Test sur UC Irvine. — ✔ résultat noté ou tâche abandonnée explicitement. — Fait en Phase 5 (5.6).
- [x] **2.13** Décision en équipe : modèle 4 entrées, modèle heure+FC, ou mode heure seule. — ✔ décision écrite dans PROJECT.md §3.
- [x] **2.14** Entraîner le modèle final sur D-1 + D-2 + D-3. — ✔ fichier modèle produit.

### 2.ML-c Export vers l'app (L/C)
- [x] **2.14b** Confirmer avec les auteurs d'EmoPhone que publier les coefficients du modèle (dans l'app et sur GitHub) est autorisé. — ✔ réponse écrite conservée.
- [x] **2.15** `ml/export.py` : `model_params.json` (ordre des features, médianes, moyennes, écarts-types, coefficients, version). — ✔ fichier < 5 Ko.
- [x] **2.16** Conversion Core ML (coremltools, sur le Mac). — ✔ `StateModel.mlmodel` donne les mêmes probabilités que scikit-learn (écart < 1e-6) sur 100 lignes.
- [x] **2.17** Fixtures golden : 10 séries **synthétiques** + features + probabilité attendues → `ml/fixtures/state_cases.json`. — ✔ fichier versionné, aucune donnée réelle.

### 2.APP-a Features et état dans l'app (C)
- [x] **2.18** `BaselineCalculator` Swift (14 jours, grille 30 min, prêt à 7 jours). — ✔ tests sur fixtures.
- [x] **2.19** `FeatureBuilder` Swift (13 features v1, ordre de `model_params.json`). — ✔ test golden : écart < 1e-6 sur les 10 cas.
- [x] **2.20** `StateEstimator` (Core ML + imputation/standardisation). — ✔ test golden sur la probabilité.
- [x] **2.21** Mode « heure seule » (`prior(heure)`) si pas de référence ou pas de FC sur 30 min. — ✔ test avec données vides.
- [x] **2.22** Écran Debug : features et état actuels. — ✔ valeurs visibles sur un vrai iPhone.

### 2.CLOUD Worker (C)
- [x] **2.23** Créer `worker/` (TypeScript, wrangler). — ✔ `wrangler dev` répond sur `/health`.
- [x] **2.24** Route `POST /score` : valide l'entrée (≤ 50 titres, champs texte courts). — ✔ tests : entrée invalide → 400.
- [x] **2.25** Authentification : jeton Spotify → `GET /v1/me` → ID dans la liste blanche. — ✔ jeton inconnu → 401.
- [x] **2.26** Appel LLM avec la clé en secret (`wrangler secret put`), réponse JSON validée. — ✔ 50 titres → 50 paires de scores entre 0 et 1.
- [x] **2.27** Limite par utilisateur et par jour. — ✔ dépassement → 429.
- [x] **2.28** Déployer. — ✔ URL publique répond ; clé absente du dépôt (`git grep` ne trouve rien).

### 2.ML-d Contrôle du LLM (L)
- [x] **2.29** Écrire le prompt (2 nombres par morceau, JSON strict) dans `ml/prompts/score.txt`, partagé avec le Worker. — ✔ un seul fichier source.
- [x] **2.30** `ml/llm_check.py` : 2 000 morceaux MuSe via l'API Batch, scores cachés au LLM. — ✔ corrélation et erreur moyenne pour énergie et positivité.
- [x] **2.31** Décider si le LLM est assez fiable (sinon : n'utiliser que MuSe + valeur neutre). — ✔ décision écrite.

### 2.APP-b Scores dans l'app (R/C)
- [x] **2.32** Embarquer `muse.sqlite` ; recherche par ID Spotify puis titre + premier artiste. — ✔ tests sur 20 cas (même normalisation que 1.40).
- [x] **2.33** `WorkerClient` : lots de 50, jeton Spotify dans l'en-tête. — ✔ test avec serveur simulé.
- [x] **2.34** `SongScorer` : MuSe → Worker → neutre, cache dans `SongScore`. — ✔ un morceau n'est jamais envoyé deux fois.
- [x] **2.35** Mesurer la couverture MuSe sur les bibliothèques de l'équipe. — ✔ % noté dans PROJECT.md §5.2.

### 2.DOC
- [ ] **2.36** Démo M2 : scores des morceaux, état estimé à l'écran Debug, résultats du modèle. — ✔ retours notés.

---

## Phase 3 — File, lecture, feedback (→ M3, 6 déc.)

### 3.APP-a Logique (C) — fonctions pures, tests d'abord
- [x] **3.1** `Situation` (4 cas, énergie cible, préférence positive). — ✔ test.
- [x] **3.2** Calcul des cibles (n, m, répartition e0 → g). — ✔ tests : wind-down ne finit jamais plus énergique qu'il ne commence.
- [x] **3.3** Choix du morceau le plus proche avec pénalités. — ✔ tests sur une petite bibliothèque.
- [x] **3.4** Exclusions (joué < 3 jours, passé 2 fois dans la situation). — ✔ tests.
- [x] **3.5** Repli MuSe (≤ 2 suggestions, artiste ou genre partagé). — ✔ test : jamais plus de 2.
- [x] **3.6** Vérification de l'ID Spotify d'une suggestion via `GET /tracks/{id}`. — ✔ ID faux → suggestion écartée.
- [x] **3.7** `Explainer` : phrases fixes, aucun mot d'émotion. — ✔ test qui cherche une liste de mots interdits.
- [x] **3.8** `SituationSuggester` (règles PROJECT.md §8, jamais Stress automatiquement). — ✔ tests à heures fixes.

### 3.APP-b Lecture et feedback (R)
- [x] **3.9** Intégrer le SDK Spotify iOS 5.0.1 (Swift Package Manager). — ✔ compile.
- [x] **3.10** App Remote : connexion avec le jeton obtenu en 1.18. — ✔ connexion sur un vrai iPhone.
- [x] **3.11** Jouer le 1er morceau, mettre les suivants en file. — ✔ la file apparaît dans Spotify.
- [x] **3.12** Reconnexion après retour au premier plan. — ✔ testé en sortant/revenant dans l'app.
- [x] **3.13** Repli : ouvrir le morceau dans Spotify si App Remote échoue. — ✔ testé app Spotify fermée.
- [x] **3.14** Événements : skip (< 30 s), like (`PUT /me/library`), fin de morceau. — ✔ `FeedbackEvent` enregistrés.
- [x] **3.15** Question « Ça collait ? » à la fin de la file (design : `V2-Feedback`). — ✔ réponse enregistrée.

### 3.APP-c Écrans (R, textes Cy) — à l'identique de `docs/design/` (voir son README)
- [x] **3.16** Onboarding : connexion Spotify, explications santé, import (design : `V2-Main`, `V2-Onb1` à `V2-Onb5`). — ✔ parcours complet sur iPhone neuf. *(23 nov. : parcours complet sur l'iPhone 16 via Debug › Restart onboarding, scores gardés ; réinstallation évitée, décision de Clément : elle coûterait une journée de quota du Worker.)*
- [x] **3.17** Accueil : 4 grands boutons, suggestion mise en avant (design : `V2-Accueil`, `V2-AccueilVide`). — ✔ ≤ 2 taps entre lancement et musique (NFR5). *(23 nov., iPhone 16 : ouverture de l'app puis tap sur une tuile → Spotify joue. Écart au design voulu par Clément : la grille sous le titre au lieu d'être centrée.)*
- [x] **3.18** Lecteur : pochette non modifiée, logo et lien Spotify, raison de la file, skip/like (design : `V2-Lecture`, `V2-File`, `V2-LectureImpossible`). — ✔ conforme NFR6. *(23 nov., iPhone 16 : pochette Spotify non recadrée, logo vert officiel, « Play on Spotify », skip/like/remove, « Did it fit? », changement de file. Ajouts voulus par Clément : mini-lecteur au-dessus des onglets, pochettes dans « Up next », liste sous l'en-tête ; la file est jouée comme playlist « Harmony », voir PROJECT.md §9.)*
- [x] **3.19** Réglages : données stockées, consentements, export JSON, suppression totale avec confirmation (design : `V2-Reglages`, `V2-CompteSpotify`, `V2-Sante`, `V2-MesDonnees`, `V2-APropos`). — ✔ après suppression, toutes les tables sont vides (FR13). *(23 nov. : test `DataControlTests` (les 8 tables vides, jetons et clés effacés) + sur l'iPhone 16, export JSON et « Delete everything » → retour à l'onboarding. Écarts : liste des Réglages sous le titre, barre d'onglets visible dans les sous-pages.)*
- [x] **3.19b** Bibliothèque (onglet Library, vide depuis 1.6) : titre « My library », logo Spotify, bouton « Refresh the import » (relance l'import comme « Import again » de 3.19), part de la bibliothèque trouvée dans MuSe (« N% found in MUSE. », même calcul que 2.35), recherche par titre ou artiste, liste des morceaux importés (pochette Spotify non modifiée, titre, artiste, pastille d'origine du score « MUSE » ou « Estimated ») (design : `V2-Bibliotheque`). À trancher avant de coder, le design ne le montre pas : pastille des morceaux au score neutre ou pas encore notés. — ✔ sur iPhone : autant de lignes que de `Track`, la recherche filtre, le pourcentage = celui de l'écran Debug, pochettes et logo conformes NFR6 ; textes relus par Cyprien. *(23 nov. : écran fait ; sur l'iPhone 16 de Clément, liste, recherche, pourcentage = Debug, pochettes et logo vérifiés. Textes relus par Cyprien le 23 nov.)*
- [x] **3.19c** Habillage de l'app : icône (absente du design : la dessiner d'abord dans le canvas puis la copier dans `docs/design/`), écran de lancement système sur fond `#121212` (à vérifier : il est généré par défaut, donc clair si l'iPhone est en mode clair), iPhone en portrait seulement (écrans du design en 390 × 844 ; le projet autorise aujourd'hui le paysage). — ✔ icône visible sur l'écran d'accueil de l'iPhone ; pas d'écran blanc au lancement ; l'app ne pivote pas. *(23 nov. : icône dessinée dans le canvas et validée par Clément (`V2-Icone`, `AppIcon.svg`) ; lancement sur `#121212` (`UILaunchScreen` › `LaunchBackground`) ; portrait seulement. Vérifié sur l'iPhone 16 en mode clair : icône, aucun flash blanc, pas de rotation.)*
- [x] **3.20** Textes relus par Cyprien (aucun mot d'émotion, aucune promesse médicale). — ✔ validation dans la PR. *(23 nov. : textes validés par Cyprien.)*

### 3.QA
- [x] **3.21** File affichée en < 2 s après le tap (NFR3). — ✔ mesuré sur iPhone. *(23 nov., iPhone 16 : 12 files, 0,28–0,37 s, médiane 0,34 s ; PROJECT.md §8.)*
- [x] **3.22** Comportement sans montre, sans réseau, sans Spotify installé. — ✔ l'app ne plante jamais et le dit clairement. *(23 nov., iPhone 16 : FC coupée dans Santé, mode avion, Spotify déchargé ; messages en clair au lieu de l'erreur brute, relance de l'import sur l'écran de lancement, repli heure seule si Santé est illisible ; tableau en PROJECT.md §4.5. Nouveaux textes relus par Cyprien.)*
- [x] **3.23** Revue sécurité : aucune clé dans le binaire ni dans Git. — ✔ `git grep` + recherche dans l'app compilée. *(23 nov. : arbre, historique complet et build Release propres ; seuls le Client ID Spotify (public, PKCE) et l'URL du Worker sont dans l'app ; PROJECT.md §11.)*
- [ ] **3.24** Démo M3 au customer. — ✔ retours notés.

---

## Phase 4 — Pilote et rapport final (pilote du 26 nov. au 2 déc. ; fin du projet le 4 déc.)

### 4.A Préparer le pilote
- [x] **4.1** Protocole court (durée 1 semaine, ≤ 5 comptes, consentement écrit simple ; complété par 6.14 pour les check-ins). — ✔ document dans `docs/`. *(23 nov. : `docs/pilot-protocol.md`, en anglais ; un seul participant, Clément (PROJECT.md §3) ; 2 déc., décision de Clément : le participant retenu pour les rendus est Cyprien, dont le pilote a duré 10 jours, du 23 nov. au 2 déc. ; plan d'analyse fixé avant les données ; section check-ins laissée à 6.14. 24 nov., avant toute donnée : une semaine, du 26 nov. au 2 déc., données de la montre tous les jours.)*
- [x] **4.2** Installer l'app sur les iPhone des participants (Xcode/UDID ou TestFlight, à vérifier). — ✔ 5 installations OK. *(Pilote à une personne, décision de Clément du 23 nov. : une seule installation, par Xcode sur l'iPhone 16 de Clément ; l'app y tourne, 23 nov.)*
- [x] **4.3** Ajouter les comptes Spotify des participants (dashboard + liste blanche Worker). — ✔ connexion OK pour chacun. *(Pilote à une personne, décision de Clément du 23 nov. : seul le compte de Clément, déjà dans le dashboard et la liste blanche du Worker ; connexion et scores LLM OK, 23 nov.)*
- [x] **4.4** Retirer du code le tirage quotidien « corps » vs « heure seule » du pilote, **avant le jour 1 (26 nov.)** (décision de Clément du 24 nov. : chaque jour du pilote utilise les données de la montre). À retirer : graine et type du jour dans `Core/Pilot/PilotSchedule.swift` (garder le jour de départ), `QueueKind` et `QueueRecord.kind`, `QueueMaker.kind`, le choix du type dans `HomeView`, son affichage dans `PilotDebugSection` et `PlayerDebugSection`, le champ `kind` de `PilotExport` et de `ml/fixtures/pilot_export_example.json`, les tableaux par type de `ml/pilot_analysis.py`, et les tests qui s'y rapportent (`PilotScheduleTests`, `QueueMakerTests`, `PilotExportTests`, `ml/tests/test_pilot_analysis.py`…). À garder : le repli heure seule sans FC récente (2.21), `QueueRecord.stateMode` et le recalcul de l'état à chaque tap. — ✔ aucune file « heure seule » hors repli sur l'iPhone, pilote lancé dans Debug ; tests Swift et Python verts ; migration de la base vérifiée sur l'iPhone. *(25 nov. : tirage retiré du code (app, export, `ml/pilot_analysis.py`, tests) ; tests Swift et Python verts ; reste la vérification sur l'iPhone. Migration vérifiée sur le simulateur : store créé par `origin/main` avec une file à l'ancien format (`kind`), build de la branche installé par-dessus : l'app s'ouvre, `kind` disparaît, la file et son `stateMode` restent, tables `CheckIn` et `PromptLog` créées. Sur l'iPhone, exporter le JSON (My Data) avant d'installer.)* *(26 nov. : vérifié sur l'iPhone 16, build installé par-dessus après export du JSON : l'app s'ouvre sur la base migrée, files passées présentes, pilote lancé dans Debug ; une file sur l'écran 0,54 s après le tap, estimation « body », `e0` tiré du rang.)*
- [x] **4.5** Export anonyme des feedbacks (sans données de santé brutes), avec les paires (`pCommonBefore`, `pPersonalBefore`, `labelEnergy`, `dayOfUse`) et les comptes `PromptLog` du modèle v2, sous consentement écrit (PROJECT.md §3, D5). — ✔ fichier d'export vérifié. *(23 nov., partiel : export `harmony-pilot-1` dans Debug › Pilot (`Core/Pilot/PilotExport.swift`), files, feedbacks et couverture montre, sans ID, titre, valeur santé ni date ; test contre `ml/fixtures/pilot_export_example.json`. Paires v2 et `PromptLog` : après 6.7/6.8.)* *(26 nov., branche `phase6/pilote` : format `harmony-pilot-2` ; en plus, la stratégie de chaque file, une paire par check-in depuis le jour 1 (`dayOfUse`, `labelEnergy`, `pCommonBefore`, `pPersonalBefore`) et les comptes des questions envoyées (répondues, « Not now », ignorées, en attente) ; jamais la réponse, son heure, `z` ni l'état d'une file. `PilotExportTests` compare le fichier à la fixture partagée et y cherche les mots interdits (protocole §7.2) ; tests Python verts. Build installé sur l'iPhone 16 le 26 nov. à 12 h 19, par-dessus l'app : elle s'ouvre sur ses données (protocole §10.3).)*

### 4.B Mener et analyser
- [ ] **4.6** Point à mi-pilote (bugs, ressentis). — ✔ notes. *(Liste du point du jour 4, 29 nov., dans `docs/pilot-protocol.md` §8.)*
  — 2 déc. : **non tenu** (décision de Clément) : aucune note du jour 4 ; laissée ouverte. Noté au protocole §10.8.
- [x] **4.7** Script d'analyse : taux de skip < 30 s et « ça collait ? » sur la semaine, avec intervalles par bootstrap sur les jours. — ✔ tableau de résultats. *(Script prêt : `ml/pilot_analysis.py`, testé sur l'export synthétique ; tableaux par type de file retirés en 4.4 ; chiffres après le pilote.)*
  — 2 déc. (branche `pilot/resultats`, export de Cyprien dans `data/pilot/cyprien-data-2.json`, 10 jours du 23 nov. au 2 déc.) : 21 files sur les 10 jours ; skip < 30 s **0,20 [0,12 ; 0,28]** (16 des 80 morceaux passés ou finis) ; « Did it fit? » répondu pour les 21 files, « Yes » 15/21 **0,71 [0,53 ; 0,89]**. Tableau dans PROJECT.md §12 et le rapport.
- [x] **4.8** Fréquence du repli MuSe et taux de skip des suggestions. — ✔ chiffres notés. *(Calculé par `ml/pilot_analysis.py` ; chiffres après le pilote.)*
  — 2 déc. : aucune suggestion MuSe (0 file sur 21, 0 morceau sur 87) ; skip des morceaux de la bibliothèque 16/80.
- [x] **4.9** Couverture réelle des données montre (nuits inconnues, FC manquante). — ✔ chiffres notés. *(Calculé par `ml/pilot_analysis.py` ; chiffres après le pilote.)*
  — 2 déc. : nuits avec sommeil connu 9/10 ; heures avec une FC 217/220 (0,99) ; files en heure seule 0/21.

### 4.C Rapport et démo finale
- [x] **4.10** Sections conception : architecture, structure des modules, répartition des tâches. — ✔ dans `docs/main.tex`. *(23 nov. : section Design de `docs/main.tex` (figure d'architecture, table des modules, répartition tirée de Git, à confirmer par l'équipe)  ; compilé avec tectonic, 10 pages.)* *(26 nov., Submissions C et D : section V « Architecture Design and Implementation » refaite selon le sujet (figure des 9 modules avec classes et flèches nommées, table des dossiers, une sous-section par module, écarts avec la spécification, répartition : Clément l'app Swift, Cyprien le modèle, Lucas et Riad modèle et design) ; copie remise dans `docs/Submission-C` (.tex, .pdf, .md) ; 14 pages.)* *(26 nov., soir, avant remise : rapport recentré sur l'auto-apprentissage sur le téléphone. Six graphiques produits par `ml/make_figures.py` (`docs/figures/*.pdf` pour le rapport, `.svg` pour le .md et le blog) remplacent les tables VII et X et ajoutent la courbe commune vs personnelle par jours d'utilisation, un utilisateur inventé et la latence ; nouvelle sous-section VII-C « Self-Learning on the Phone » (couche personnelle bayésienne avec oubli, bandit de Thompson, simulation, réserves) ; Requirement 9 et Modules 2, 3, 9 décrivent les deux boucles ; texte allégé d'environ 15 % (9 860 → 8 360 mots) ; 14 pages ; `Submission-C.md` régénéré depuis le .tex.)* *(3 déc., article final C+D, branche `docs/final-paper` : `main.tex` réécrit en 13 pages (20 avant), puis porté à 17 pages avec 27 figures placées dans leur section, titre « Harmony: Your Own Music at the Right Moment » ; Fig. 1 (les trois blocs IA ① ② ③ sur le téléphone), Fig. 3 architecture à jour (classes Phase 7 : `StateContributions`, `MuseNeighbours`, `SongPreference`, `ReasonRewriter`, `WeekSummary`…), table des dossiers recomptée (109 fichiers Swift), un bloc court par module qui renvoie à la section IV ; exigences en une table de traçabilité (module, UC, preuve).)*
- [x] **4.11** Cas d'usage pas à pas (onboarding, une file, suppression des données). — ✔ dans le rapport. *(23 nov. : section Use Cases, UC1–UC3  ; compilé avec tectonic.)* *(26 nov. : section VI, UC1–UC7, chacun avec ses exigences, et cinq captures en mode démo (`figures/welcome.png`, `blog/`).)* *(26 nov., soir : UC3 et UC4 disent ce que le bandit et la couche personnelle apprennent ; étapes raccourcies.)* *(3 déc. : UC1–UC8, chacun avec exigences, étapes et résultat ; deux bandeaux de onze écrans, neuf tirés des vidéos de l'iPhone réel (`docs/figures/screens/`), deux en mode démo.)*
- [x] **4.12** Résultats (modèle + pilote, dont la courbe commune vs personnelle de 6.15), limites honnêtes, discussion. — ✔ dans le rapport. *(23 nov., partiel : modèle, scores, performances, limites, discussion ; résultats du pilote en `\tbd`.)* *(26 nov., branche `phase6/pilote` : Design, Use Cases et Pilot décrivent le build du pilote (couche personnelle en ombre, questions, rang `e0`, 10 tables, 281 tests Swift et 89 Python) ; mesures des check-ins et tableau « Pilot Check-ins » en `\tbd` ; 11 pages, les références débordent sur la 11e.)* *(26 nov., Submission C : section VII décrit le pilote « en cours » sans `\tbd` ; ses résultats restent à écrire pour le rapport final.)* *(26 nov., soir : décision de Clément, pilote passé en mode actif dès le soir du jour 1, avec 4 questions par jour pour le pilote seul ; le rapport (VII-C, VII-F, Modules 2 et 3, état, écarts, UC3, UC4, limites) le décrit, avec l'amendement daté et l'analyse avant/après en exploratoire. Code, amendement du protocole et export : session à part.)* *(3 déc. : section VII refaite : tests (649), table de sélection de modèle (linéaire vs arbres, MLP, ensemble, stacking), rejeu, M2/M7, bandit, E3, table des dix expériences pré-enregistrées, performances, pilote (+0,18 [−0,03 ; 0,38]), limites ; Discussion avec paragraphe d'équipe de 218 mots.)*
  — 26 nov. (branche `docs/blog-self-learning`) : blog `index.md`, `README.md` et `ml/README.md` alignés sur le rapport : modèle à 17 entrées (0,572 / 0,597), auto-apprentissage au cœur (III-F au présent, IV-D « Self-Learning in Simulation »), pilote en mode actif dès le premier soir ; 9 figures (dont les 6 de `docs/figures/` et la carte « Your answers » de 6.16) ; prose du blog un peu plus courte (≈ 5 700 mots contre 5 900).
  — 2 déc. (branche `pilot/resultats`) : section VII-H « Pilot » écrite avec les chiffres de l'export de Cyprien (tableau X, figure `pilot-m1`), lecture honnête (usage réel, intervalles larges, gain personnel dans le sens de la simulation mais intervalle qui touche zéro), écarts (10 jours au lieu de 7, point à mi-pilote non tenu) ; résumé, statut, limites et discussion mis à jour ; « Results will be in the final paper » retiré ; PDF compilé avec `tectonic` (20 pages).
- [ ] **4.13** Démo finale répétée, couche personnelle en mode actif (PROJECT.md §3, D4). — ✔ fonctionne aussi en mode démo si le réseau tombe. *(Dépend de la couche personnelle, Phase 6.)*
  — 26 nov. (branche `phase6/actif`) : `PersonalMode.current = .active` dès le soir du jour 1 du pilote (amendement `docs/pilot-protocol.md` §10.6, D4 révisée) ; les deux tests de `QueueMakerTests` qui vérifient le journal du mode ombre passent `mode: .shadow` ; 290 tests Swift verts ; installé sur l'iPhone 16 à 18:20 par-dessus l'app du pilote. Reste la démo finale répétée.

---

## Phase 5 — UC Irvine (plus tard, non prioritaire)

> Hors jalons M1–M4, à faire si possible **avant la Phase 4** (avant le pilote du 26 nov.) pour que
> l'éventuel nouveau modèle soit celui du pilote ; sinon plus tard. Ne bloque aucune autre tâche.
> Objectif : refaire avec UC Irvine (Labbaf et al., Dryad doi:10.7280/D1WH6T, 21 étudiants,
> Samsung + Oura) ce qui a été fait avec EmoPhone. Mêmes règles de confidentialité (jamais sur Git,
> aucun contenu collé dans un chat : scripts qui affichent des agrégats seulement). Réalise la tâche 2.12.

### 5.ML UC Irvine
- [x] **5.1** Copier le dataset dans `data/uci/` (dossier prévu par `data/README.md`). — ✔ dossier présent, absent de `git status` ; `git ls-files data/` n'affiche que `data/README.md`.
- [x] **5.2** Explorer la structure : fichiers, colonnes, échelles, fuseau horaire, participants, appareils, fréquence de la FC, sommeil Oura mesuré. — ✔ agrégats seulement, notés dans PROJECT.md §5.3 (équivalent de 1.35–1.37).
- [x] **5.3** Vérifier la licence et les conditions d'usage Dryad. — ✔ conditions notées dans PROJECT.md §5.3.
- [x] **5.4** Définir l'étiquette « arousal haut » à partir des variables d'humeur d'UC Irvine, **s'il existe une variable équivalente**. — ✔ règle écrite dans PROJECT.md §6.2 ; sinon arrêt et question à l'équipe (le contrat §6 ne change pas sans réentraînement).
- [x] **5.5** Construire la table de features v1 pour UC Irvine avec `ml/features.py` (adapter seulement le chargement). — ✔ fichier local `data/features/v1_UCI.csv`, 3 949 lignes / 24 participants affichés, identifiant `UCI_par_N`.
- [x] **5.6** Test unique du modèle final déjà entraîné (2.14), sans réentraînement ni réglage, comparé à « heure seule » et « heure + FC ». — ✔ AUROC et balanced accuracy notées dans PROJECT.md §6.5 (équivalent de 2.11).
- [x] **5.7** (Optionnel) Validation croisée par participant sur UC Irvine seul. — ✔ résultats notés dans PROJECT.md §6.5.
- [x] **5.8** Décision en équipe : UC Irvine donne-t-il de meilleurs résultats qu'EmoPhone ? Critère écrit **avant** de regarder : mêmes métriques (AUROC, balanced accuracy) battent le modèle EmoPhone sur les mêmes données de test, en tenant compte des limites (21 participants, autres appareils, sommeil Oura mesuré et non estimé). — ✔ critère et proposition, à valider en réunion, notés dans PROJECT.md §3.
- [x] **5.9** Si oui : utiliser et implémenter UC Irvine (réentraîner avec ou sur UC Irvine, mettre à jour §6, refaire export/Core ML/fixtures 2.15–2.17 et les tests Swift 2.18–2.21 si l'app est déjà écrite). — ✔ nouveau modèle évalué sans fuite (participants séparés), fixtures golden régénérées, tests passent. Si non : abandon explicite noté. — Non : abandon explicite (22 nov. 2026), modèle EmoPhone gardé ; lu dans les deux sens, chaque modèle ne gagne que sur ses données (PROJECT.md §3, §6.5). Aucun doublon entre les 24 IDs (§5.3).
- [x] **5.10** Mettre à jour PROJECT.md (§5.3, §6.5, §6.6, §12) et le rapport si les résultats y sont utilisés. — ✔ chiffres cohérents partout ; rapport `main.tex` inchangé.

---

## Phase 6 — Modèle d'état v2 : A + B (design `docs/superpowers/specs/2026-11-23-modele-etat-v2-design.md`)

> Avant toute tâche de cette phase : lire la section 0 du design, puis le design en entier.
> Décisions D1–D9 et périmètre du pilote prises le 23 nov. 2026 (PROJECT.md §3) ; résumé en
> PROJECT.md §6.8 et §8 ; preuves dans `docs/research/2026-11-23-modele-etat-v2/`.
> **Build du pilote** (design §15, « collecte seule ») : à faire **avant la Phase 4** (pilote le
> 26 nov.) : 6.1, 6.5, 6.6 (réduit), 6.7, 6.8, 6.10, 6.12 (réduit), 6.13 (réduit), 6.14 ; côté A :
> 6.2–6.4 si prêts avant le 26 nov., 6.11 (rang seulement) si la file (3.2–3.3) existe. Sinon, le
> pilote tourne avec le build actuel, sans check-ins (design §13).
> Le reste (6.6b, 6.9, 6.11 branchement actif, 6.12b, 6.13 complet, 6.15) vient après le pilote. Le modèle commun est
> figé pendant tout le pilote.

### 6.ML
- [x] **6.1** Groupes de validation déterministes dans `ml/train.py` (design §7, WP-0). — ✔ deux machines donnent les mêmes écarts-types ; PROJECT.md §6.5 mis à jour.
  — Implémenté et vérifié sur Windows, y compris après inversion de l'ordre des lignes ; reproduit à l'identique sur Mac le 24 nov. ; tableau §6.5 et rapport mis à jour.
- [x] **6.2** Critères d'adoption v2 et valence écrits avant résultats (design §9). — ✔ notés dans PROJECT.md §3.
- [x] **6.3** Features v2 (17) + valence : CV D-1 + D-2, test unique D-3, décision selon 6.2. — ✔ deux critères satisfaits, chiffres dans PROJECT.md §6.5.
- [x] **6.4** Si adopté : entraînement final, export v3, Core ML, fixtures golden, PROJECT.md §6 (contrat), puis `FeatureBuilder` et `StateEstimator` Swift en v3 (17 features + valence, S9). — ✔ tests Python et Swift passent.
  — Scripts prêts et format JSON v3 testé sur des données synthétiques. Décision de Clément du 25 nov. : tout 6.4 avant le pilote, qui tourne sur v3 (figé du 26 nov. au 2 déc., PROJECT.md §3). 25 nov. : preuve WP-A1 recalculée (mêmes chiffres), modèle final, export v3 et Core ML (écart 1e-16), fixtures golden v3, `FeatureBuilder`/`StateEstimator` en v3 ; tests Python et Swift verts.
- [x] **6.5** Simulation de la règle exacte de l'app (WP-B0) + fixtures de la couche personnelle et du rang. — ✔ hyper-paramètres et courbe notés dans PROJECT.md ; fixtures dans `ml/fixtures/`.
  — Simulation, courbe, sensibilité et fixtures faites (PROJECT.md §6.8). 25 nov. : `T` = 2, `τ_E` = 2, `τ_V` = 1,5, choisis par sélection imbriquée selon la règle écrite avant (§3) ; fixtures et courbes refaites sur le modèle v3.

### 6.DESIGN
- [x] **6.6** Écrans et notification de check-in dessinés dans le canvas, copiés dans `docs/design/` (design §5.4 ; réduit pour le pilote : notification, étape d'onboarding, réglages « Questions » et « Reset », check-ins dans My Data). — ✔ README du design à jour.
  — 25 nov. : canvas version `1795580716-d06c` ; 3 écrans nouveaux (notification, 2.4b, Settings › Questions), 6.1, 6.4 et l'onboarding modifiés ; textes à relire (3.20).
- [x] **6.6b** Après le pilote, dessiner le reste du design §5.4 dans le canvas et le copier dans `docs/design/` : ligne « Energy right now? » sur `V2-Accueil`, feuille de check-in (énergie sur 7 crans avec repère « Last », agrément facultatif), paragraphe sur l'apprentissage local dans `V2-APropos` et, si retenu, l'indicateur « Harmony is learning your usual — N answers this week ». — ✔ README du design à jour, avant 6.9 et 6.13 complet.
  — 25 nov. (avant le pilote) : canvas version `1795581282-7fa3` ; la ligne énergie est dessinée dans la variante `V2-AccueilEnergie` pour que `V2-Accueil` reste le Home du pilote (6.9 les fusionne) ; feuille `V2-CheckIn` ; carte « Your answers » dans `V2-APropos`.

### 6.APP
- [x] **6.7** `CheckIn` + `PromptLog` + export/suppression (S1). — ✔ tables vides après suppression.
  — 25 nov. (branche `phase6/app`) : modèles `CheckIn` et `PromptLog` (champs du design §6), dans l'export JSON, les comptes et « Delete everything » avec les clés `questions.*` et `personal.*` ; `DataControlTests` vérifie les 10 tables vides après suppression.
- [x] **6.8** Couche personnelle (S2 ; énergie seulement au pilote, en mode ombre). — ✔ fixtures 6.5 à 1e-6.
  — 25 nov. : `Core/Personal/PersonalLayer.swift` (étiquette et décalage, fonctions pures) et `CheckInRecorder` (étiquette, utilisabilité, `dayOfUse`, `z` et p avant la réponse, complétion différée, purge à 30 jours, reset) ; `personal_layer_cases.json` reproduit à 1e-6. Mode ombre : `PersonalMode.current = .shadow` (PROJECT.md §6.8).
- [x] **6.9** Ligne énergie + feuille de check-in (S4). — ✔ NFR5 tenu.
  — 25 nov. : `V2-AccueilEnergie` fusionné dans `HomeView` et feuille `V2-CheckIn` (`Features/Home/CheckInSheet.swift`), visibles en mode actif seulement : le Home du pilote reste `V2-Accueil`. Textes dans `CheckInTexts`, testés contre la liste de 3.7 (« feel », « pleasant », « unpleasant » permis dans la seule question d'agrément, D2). NFR5 vérifié sur le simulateur, mode basculé en actif localement : les quatre tuiles restent sur le premier écran, rien ne s'ouvre avant elles, et le tap sur une tuile appelle la même fonction qu'avant. Le tap lui-même n'a pas pu être automatisé (pas d'outil de tap dans l'environnement).
  — 26 nov. : ronds des deux échelles en `#535353` : le `#2A2A2A` du design ne se voyait pas sur la feuille `#282828` (contraste 1,03:1). Canevas (version `1795635347-1efa`) et copie `docs/design/V2-CheckIn.dc.html` corrigés.
- [x] **6.10** Notifications à actions (S5). — ✔ réponse depuis l'écran verrouillé et la montre.
  — 25 nov. : codé (`Core/Personal/CheckInSchedule.swift`, `Services/CheckInNotifications.swift`, catégorie `CHECKIN`, cycle de vie `PromptLog`, replanification au premier plan, après un réglage et au lancement d'une file) ; tests sur simulateur verts. Reste la vérification sur l'iPhone verrouillé et l'Apple Watch : Debug › Personal layer › « Send a test question in 15 s ». Ensuite, avant le 26 nov., Settings › Questions › « Reset what Harmony learned » : sinon les réponses de test fixent le jour 1 (`dayOfUse`) et entrent dans la moyenne qui sert d'étiquette. Deux plans faits en même temps ne gardent plus qu'un jeu de questions (test `overlappingPlansKeepOneSetOfQuestions`).
  — 26 nov. : vérifié sur l'iPhone 16 : une réponse depuis l'écran verrouillé et une depuis l'Apple Watch, enregistrées puis complétées avec leur état (« Answers completed: 1 » deux fois). Le premier essai a fait planter l'app juste après la réponse : les méthodes du délégué étaient `nonisolated`, donc iOS recevait le signal de fin hors du fil principal (« Call must be made on main thread ») ; elles passent sur le main actor (test `iOSHearsBackOnTheMainThread`). Réponses de test effacées (« Reset what Harmony learned »), questions activées : 6 prévues sur 3 jours.
- [x] **6.11** Rang `e0` (S3) et branchement de `e0`/`v0` dans la file, avec la raison de file tirée des réponses (S6). — ✔ tests de file.
  — 25 nov. : `PersonalRank` (`rank_cases` et `rank_grid_cases` reproduits), `QueueStart` (rang ou brut en ombre ; personnel dès 5 réponses étiquetées en actif ; `v0` et terme d'agrément), raison « your answers show more/less energy than usual » ; tests : sans réponse, la file active est la règle A ; wind-down jamais plus énergique ; mots interdits.
- [x] **6.12** Journal de file + modes ombre/actif (S7a). — ✔ champs remplis pour chaque file.
  — 25 nov. : `QueueRecord` gagne `strategy`, `strategyProbability`, `e0Source`, `pCommon`, `pPersonal`, `v0` (optionnels, migration légère), remplis par `QueueMaker` et exportés ; testé dans `QueueMakerTests`.
- [x] **6.12b** Bandit S1/S2/S3, après le pilote (S7b). — ✔ probabilités ≥ 0,15 journalisées.
  — 25 nov. : codé et éteint au pilote (S1, probabilité 1, en mode ombre). `QueueTargets` S1/S2/S3, `Core/Queue/QueueBandit.swift` (récompense, Beta, mélange 0,45, Monte-Carlo) ; tests : cibles monotones, chaque bras ≥ 0,15, stratégie et probabilité journalisées en actif.
- [x] **6.13** Étape d'onboarding des questions (avec la demande d'autorisation des notifications), Réglages (« Questions » on/off et plages horaires, « Reset what Harmony learned »), My Data (check-ins et leur durée de conservation), About, Debug (`b_E`, `b_V`, p commune vs personnelle) (S8 ; réduit au pilote : onboarding, « Questions », « Reset », check-ins dans My Data). — ✔ reset → b = 0 ; textes relus par Cyprien.
  — 25 nov. : tout l'écran S8 est codé, pas seulement la version réduite : onboarding 2.4b (6 étapes), Settings › Questions, My Data, carte « Your answers » dans About, section Debug « Personal layer ». Reset → b = 0 vérifié (`CheckInRecorderTests`). Reste la relecture des textes par Cyprien (tous dans `Features/Home/CheckInTexts.swift`).
  — 26 nov. : textes relus par Cyprien, sans changement.

### 6.PILOTE
- [x] **6.14** Protocole et consentement incluant les check-ins (complète 4.1) ; demander à l'enseignant si un avis éthique est requis. — ✔ document dans `docs/`.
  — 26 nov. (jour 1 du pilote, avant tout export ; branche `phase6/pilote`) : `docs/pilot-protocol.md` §10 (questions, journaux, export, avis éthique), §7.2–7.4 (paires et comptes exportés, mesures WP-P et leurs intervalles, fixés avant les données), consentement §9 (points 6 et 7). Reste : poser la question à l'enseignant et noter sa réponse en §10.4 ; signer le consentement révisé.
  — 26 nov. : réponse de l'enseignant rapportée par Clément : pas d'avis éthique nécessaire (§10.4) ; consentement révisé (points 1–7) accepté par écrit le jour 1, avant tout export (§10.5).
- [x] **6.15** Analyse WP-P. — ✔ tableau d'agrégats dans le rapport.
  — 26 nov. (branche `phase6/pilote`) : `ml/pilot_analysis.py` lit l'export `harmony-pilot-2` et sort les tableaux WP-P fixés au protocole §7.3–7.4 : taux de réponse, réponses étiquetées, AUROC chronologique commune vs personnelle et leur différence pour les jours d'utilisation 1–3, 4–7 et la semaine (bootstrap sur les jours d'utilisation, mêmes tirages), récompense moyenne par stratégie (règle de `QueueBandit.reward`) ; testé sur l'export synthétique (AUROC égale à scikit-learn, égalités comprises). Reste : les chiffres du pilote après le 2 déc.
  — 2 déc. : chiffres du pilote (export de Cyprien, 10 jours). Questions : 41 envoyées, 33 répondues (0,80), 8 ignorées, 0 « Not now » ; 33 réponses, 28 étiquetées. AUROC sur le pilote entier 0,58 commune contre 0,76 personnelle, +0,18 [−0,03 ; 0,38] ; jours 4–7 0,72 contre 0,81. Récompense S1 0,60, S2 0,77, S3 0,89 (7 files chacune). Tableau X du rapport (`docs/main.tex`, VII-H) et PROJECT.md §12.
- [x] **6.16** « Ce que Harmony a appris » : la carte « Your answers » de About montre, sur 14 jours, l'estimation de la montre seule et celle avec les réponses (`pCommonBefore`, `pPersonalBefore`), les réponses au-dessus ou en dessous de l'habitude, et une phrase selon le décalage (même seuil que la raison de la file) ; courbe dès 6 réponses dans les 14 jours, cadre d'attente avant. — ✔ design validé et copié dans `docs/design/` ; série testée (vide, < 6 réponses, purge à 30 jours, vide après « Reset ») ; capture du simulateur conforme au canvas, en mode démo.
  — 26 nov. : design validé par Clément dans le canvas (`V2-APropos`, réglage « variant » : more / less / no clear difference / few answers).
  — 26 nov. (branche `phase6/learned-card`) : `LearnedCurve` (série ; phrase au seuil `Explainer.notableOffset`) et `AnswersCard` (dessin `Canvas`, valeurs du `.dc.html`, caché à VoiceOver comme le SVG du design) ; 7 tests (vide, < 6 réponses, sortie à 14 jours puis purge à 30, « Reset », seuil, démo) ; 288 tests Swift verts. Le mode démo ajoute 28 réponses inventées, enregistrées par la vraie couche personnelle. Rendu `ImageRenderer` sur le simulateur (390×844, états « more » et « few ») conforme au canvas ; carte recadrée dans `docs/blog/learned.png`. Reste : une capture de l'app lancée en mode démo (Settings › About), l'outil de tap de XcodeBuildMCP n'étant pas activé.
  — 26 nov. (branche `phase6/actif`) : capture de l'app elle-même sur le simulateur iPhone 17, lancée avec `-demoMode YES`, navigation Settings › About & privacy par l'outil AXe fourni avec XcodeBuildMCP : la carte (état « more », 28 réponses) est conforme au canvas (textes, couleurs, légende, ligne de l'habitude, marques, bornes « 2 weeks ago » / « Today ») ; l'écran tient sans défilement. Carte recadrée dans `docs/blog/learned.png` (1146×941, @3x).
- [x] **6.17** Pilote seul : jusqu'à 4 questions par jour (amendement `docs/pilot-protocol.md` §10.6). Réglage Settings › Debug › Personal layer « Pilot: 4 questions a day » : fenêtres 09–11, 12–14, 15–17, 18–21 au lieu des deux de Settings › Questions (qui reste inchangé pour les autres) ; l'export du pilote ajoute `e0Source` par file. — ✔ test des 4 fenêtres (4 par jour, 2 h d'écart, jamais la nuit) vert ; réglage activé sur l'iPhone et 4 questions planifiées par jour dans Debug.
  *(26 nov. : code et tests faits, branche `phase6/actif`, 290 tests Swift et 14 tests Python de l'analyse verts ; installé à 18:20. Reste à activer le réglage sur l'iPhone et vérifier les questions planifiées ; la partie exploratoire de `ml/pilot_analysis.py` (rang contre estimation personnelle, avant/après) reste à écrire.)*
  — 2 déc. : réglage actif pendant le pilote : l'export compte 41 questions envoyées en 10 jours (33 répondues, 8 ignorées), plus que les 20 possibles à deux par jour.
- [x] **6.18** « For you » depuis l'état détecté, jamais l'heure : blocs `stress` et `stress_time_only` ajoutés au modèle v3 sans réentraîner énergie ni valence ; stress et valence rangés parmi les valeurs de la personne sur la grille (comme `e0`) ; `SituationSuggester` : Wake-up (≤ 2 h après le réveil mesuré), Stress (rang du stress ≥ 0,7 et agrément ≤ 0,5), Wind-down (≥ 14 h d'éveil et `e0` < 0,6), Low energy (`e0` < 0,4) ; PROJECT.md §6.5–§6.8 et §8, rapport et blog alignés. — ✔ tests Python et Swift verts (fixtures stress à 1e-12) ; `model_params.json` : blocs énergie et valence identiques ; capture du simulateur en mode démo avec la marque sur la situation donnée par l'état.
  — 30 nov. (branche `feat/for-you-etat-detecte`) : validation croisée stress D-1 + D-2 : AUROC 0,541 ± 0,019 contre 0,543 ± 0,011 pour l'heure seule (pas mieux que l'heure, d'où le rang) ; 296 tests Swift verts ; en mode démo à 17:41, « For you » sur Stress. Les valeurs internes de Debug › State n'ont pas été relues à l'écran (taps AXe sans effet sur la barre d'onglets ce jour-là).

---

## Phase 7 — IA d'état plus forte, explicable et montrée (design `docs/superpowers/specs/2026-11-30-phase7-design.md`)

> **Échéance unique : 4 déc. 2026**, rien pour le 11. Avant toute tâche : lire la section 0 de la spec,
> puis la spec en entier.
> - Ordre : P0, puis P1, puis P2 (spec §8). Si le temps manque, demander à Clément quoi couper.
> - Rien n'est adopté d'avance : chaque piste a son critère, écrit avant les résultats.
> - Une piste qui échoue garde ses figures, mais ne change pas l'app.
> - Ce qui change les files (A1, A2, A4, M7, R1) n'est installé sur l'iPhone qu'après l'export du
>   pilote (2 déc.), en mise à jour.

### 7.DESIGN
- [x] **7.0** (P0) Maquettes dans le canvas : B1 courbe de la file, B2 « Your week » (avec M9, E2, résumé D1), E1 « What counts now », D1 raison reformulée. — ✔ validées par Clément ; `.dc.html` copiés dans `docs/design/`, README à jour.

### 7.ML — Modèle d'état
- [x] **7.1** (P0) M1 : AUROC chronologique commune contre personnelle sur le pilote réel (énergie, agrément ; jours 1–3, 4–7, semaine ; bootstrap sur les jours). — ✔ figure dans `docs/figures/` et chiffres dans le rapport et PROJECT.md.
  — 2 déc. : `docs/figures/pilot-m1` ; chiffres dans PROJECT.md §6.9 (M1) et le rapport (VII-H, tableau X, Fig. 15) : jours 1–3 1,00 / 0,75 (4 réponses), jours 4–7 0,72 / 0,81 (12), pilote entier (10 jours) 0,58 / 0,76 (28). Agrément non mesurable : l'export ne garde que l'énergie.
- [x] **7.2** (P0) M2 : stress personnel, quatre candidats simulés (a commun, b agrément inversé, c décalage stress, d combiné). — ✔ critère appliqué (≥ +0,05 sur les jours 4–14, ≥ 4/5 groupes) ; figure ; si adopté, porté en Swift avec fixtures ; si seul c passe, décision de Clément notée.
- [x] **7.3** (P0) M3 : terme d'état récent dans la couche personnelle. — ✔ critère appliqué (≥ +0,01, ≥ 4/5 groupes, aucun < −0,01) ; figure ; si adopté, Swift = Python (fixtures).
- [x] **7.4** (P2) M4 : séquence FC et pas minute par minute (MLP et filtres fixes, scikit-learn). — ✔ critère CV puis D-3 une fois (preuve `phase7-m4.json`) ; figures par groupe et par minute ; si adopté : bloc JSON, Swift, fixtures, état en < 2 s.
- [x] **7.5** (P1) M5 : logistique hiérarchique (effet aléatoire par personne), ICC et τ appris. — ✔ ICC et τ notés ; critère de simulation appliqué ; figures ICC et rétrécissement.
- [x] **7.6** (P1) M6 : couche personnelle ordinale (7 niveaux). — ✔ critère appliqué (≥ +0,01 sur les jours 4–7) ; figures ; si adopté, Swift = Python (fixtures).
- [x] **7.7** (P0) M7 : calibration (fiabilité, ECE), variance a posteriori, conformal, courbe couverture / AUROC ; abstention du « For you ». — ✔ figures ; seuil choisi en simulation ou « pas de changement » noté ; tests du suggesteur.
- [x] **7.8** (P2) M8 : Core ML updatable (`MLUpdateTask`) affiné sur les réponses, en ombre sauf critère. — ✔ simulation contre décalage notée ; mise à jour sur l'appareil vérifiée dans Debug.
- [x] **7.9** (P0) M9 : « Harmony matched N of your last M answers » sur 14 jours, dès 6 réponses étiquetées. — ✔ tests (vide, < 6, purge) ; texte relu, sans mot interdit.

### 7.EXPLAIN — IA explicable
- [x] **7.10** (P0) E1 : contributions par groupe d'entrées (heure, FC, pas, sommeil, réponses) dans l'app, importances et effets dans le rapport. — ✔ somme des contributions = logit (1e-12) ; capture conforme à la maquette ; figures.
- [x] **7.11** (P0) E2 : rythme d'énergie par heure (grille 14 j + réponses) dans « Your week » ; rythmes agrégés EmoPhone dans le rapport. — ✔ trous pour les heures inconnues (test) ; figure agrégée.
- [x] **7.12** (P1) E3 : notes par embeddings (`NLEmbedding` + kNN MuSe) contre LLM et combinaison. — ✔ Spearman et MAE sur le jeu de `llm_check.py` notés ; critère appliqué ; figure.

### 7.MUSIC — Musique et file
- [x] **7.13** (P1) A1 : préférence par morceau et par situation dans `TrackPicker.cost`. — ✔ tests (like, skip, oubli, autre situation).
- [x] **7.14** (P2) A2 : file ajustée après 2 skips de suite. — ✔ tests (monotone, 1 skip sans effet, Wind-down ne remonte pas) ; migration vérifiée si le schéma change.
- [x] **7.15** (P2) A3 : ancres MuSe envoyées au Worker. — ✔ Spearman avant et après noté ; tests Worker verts ; déploiement seulement si meilleur.
- [x] **7.16** (P1) A4 : renotation automatique une fois par jour, erreur du Worker visible dans Library. — ✔ tests (une fois par jour, échec sans perte).
- [x] **7.17** (P2) R1 : bandit contextuel (Thompson linéaire), regret simulé (illustratif). — ✔ figure de regret ; critère appliqué ; tests `QueueBandit` verts.

### 7.SHOW — Vitrine
- [x] **7.18** (P0) B1 : courbe de la file dans le lecteur (Swift Charts). — ✔ capture conforme à la maquette.
- [x] **7.19** (P0) B2 : écran « Your week » (`WeekSummary` testé). — ✔ tests (jours vides, nuits inconnues) ; capture conforme.
- [x] **7.20** (P1) D1 : Apple Intelligence sur le téléphone (raison reformulée, résumé de la semaine), repli sur les phrases fixes. — ✔ tests (filtre, repli, prompt sans valeur brute) ; vérifié sur l'iPhone 16 et en repli sur le simulateur.

### 7.REPORT — Pilote et rapport
- [x] **7.21** (P0) C1 : `ml/pilot_figures.py` (skip et fit avec intervalles, M1, stratégies, couverture). — ✔ figures régénérées depuis l'export, sans donnée brute dans Git.
  — 2 déc. (branche `pilot/resultats`) : export de Cyprien rangé dans `data/pilot/cyprien-data-2.json` (ignoré) ; `python ml/pilot_figures.py` → `docs/figures/pilot-week`, `pilot-m1`, `pilot-strategies`, `pilot-watch` (PDF + SVG, agrégats seulement, aucune date dans les SVG) ; `git ls-files data/` = `data/README.md`.
- [x] **7.22** (P0) C2 : partie exploratoire de `ml/pilot_analysis.py` (`e0Source`, avant et après). — ✔ tests sur l'export synthétique.
- [x] **7.23** (P0) C3 : rapport et blog (pilote, figures M, E et R, Discussion d'équipe ≥ 200 mots, limites) ; PDF compilé avec `tectonic`. — ✔ PDF sans erreur ; « Results will be in the final paper » supprimé.
  — 2 déc. (branche `pilot/resultats`, chiffres de l'export de Cyprien) : rapport VII-H « Pilot » (tableau X, Fig. 15 `pilot-m1`), résumé, statut, limites et Discussion (paragraphe d'équipe de 208 mots, 209 dans le blog, au décompte par espaces) ; blog IV-I « The Pilot » (tableau IX, Fig. 15 `pilot-m1` + `pilot-week`), conclusion VI complétée (réponses aux trois questions ouvertes), journal au 2 déc. ; `Submission-C` (.tex, .pdf, .md) et README alignés. « Results will be in the final paper » et « This section will be completed after the pilot » supprimés ; PDF compilés avec `tectonic`, sans erreur (main 20 pages, Submission C 15).
  — 3 déc. (branche `docs/final-paper`) : article final de 17 pages pour C et D (voir 4.10–4.12) ; `Submission-C` (.tex, .pdf, .md) recopié depuis `main.tex`, le .md régénéré avec les SVG (dont `overview`, `queue-shapes`, `architecture` tirés du TikZ) ; PDF compilés avec `tectonic`, sans erreur ni référence indéfinie.

---

## En continu
- [ ] Chaque PR : tâche TODO citée, vérification décrite, relue par un autre membre.
- [ ] Chaque semaine : PROJECT.md §12 (« où on en est ») mis à jour.
- [ ] Avant chaque rendu : `git ls-files data/` vide, `git grep -i "api[_-]key"` sans secret.
- [ ] Signaler aux auteurs d'EmoPhone le problème de la colonne `altitude`, avec les inexactitudes du papier relevées le 23 nov. 2026 (FC annoncée à 1 Hz, `Light.csv` listé pour D-3, `WifiScan` dit limité à D-1/D-2, `DeviceEvent.csv` absent, `Fitness-*` et `Proximity` non documentés : `docs/research/2026-11-23-modele-etat-v2/rapport-1-exploiter-emophone.md`, section « Corrections à reporter »).
