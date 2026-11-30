# Design des écrans

**Source de vérité :** le canvas claude.ai « Harmony — brand identity + screens »
https://claude.ai/code/artifact/0daa5d2a-f709-49a4-b443-88a879845319 (privé, compte de Clément).

Ce dossier en est une **copie** (version `1796062559-efa3`, copiée le 1er déc. 2026) pour que toute
l'équipe, et son Claude Code, puisse lire le design sans accès au canvas.
L'app doit reproduire ces écrans **à l'identique** : couleurs, police, tailles, espacements,
rayons, textes, icônes.

## Lire un écran

- Un fichier `.dc.html` = un écran iPhone de 390 × 844 pt (sauf l'icône, 1024 × 1024). Tout est
  en styles en ligne : les valeurs exactes (px → pt, 1 pour 1) se lisent directement dans le
  fichier. Toujours partir du fichier, jamais de mémoire ni du résumé ci-dessous.
- Ces fichiers ont besoin du moteur du canvas (`support.js`, absent ici) pour s'afficher
  correctement : pour **voir** un écran, ouvrir le canvas ; pour **coder**, lire le fichier.
- Les liens `<a href="V2-….dc.html">` donnent la navigation entre écrans.
- `canvas.json` : titres et position des écrans dans le canvas.

## Écrans

| Fichier | Titre | Tâche TODO |
|---|---|---|
| `V2-Icone.dc.html` | 0.1 App icon | 3.19c (copie SVG : `AppIcon.svg`) |
| `V2-Main.dc.html` | 1.1 Launch | 3.16 |
| `V2-Onb1-Bienvenue.dc.html` | 2.1 Welcome | 3.16 |
| `V2-Onb2-Comment.dc.html` | 2.2 How it works | 3.16 |
| `V2-Onb3-Spotify.dc.html` | 2.3 Connect Spotify | 3.16 |
| `V2-Onb4-Sante.dc.html` | 2.4 Health data | 3.16 |
| `V2-Onb4b-Questions.dc.html` | 2.4b Quick questions | 6.13 |
| `V2-Onb5-Import.dc.html` | 2.5 Library import | 3.16 |
| `V2-Accueil.dc.html` | 3.1 Home | 1.6 (barre d'onglets), 3.17 |
| `V2-AccueilVide.dc.html` | 3.2 Home – empty | 3.17 |
| `V2-AccueilEnergie.dc.html` | 3.3 Home – energy row | 6.9 |
| `V2-Lecture.dc.html` | 4.1 Now playing | 3.18 |
| `V2-File.dc.html` | 4.2 Up next | 3.18 |
| `V2-Feedback.dc.html` | 4.3 Did it fit? | 3.15 |
| `V2-LectureImpossible.dc.html` | 4.5 Can't play | 3.13, 3.18 |
| `V2-Bibliotheque.dc.html` | 5.1 My library | 3.19b (onglet Library créé en 1.6) |
| `V2-Reglages.dc.html` | 6.1 Settings | 3.19, 7.19 (ligne « Your week ») |
| `V2-CompteSpotify.dc.html` | 6.2 Spotify account | 1.26, 3.19 |
| `V2-Sante.dc.html` | 6.3 Health & consents | 3.19 |
| `V2-MesDonnees.dc.html` | 6.4 My data | 3.19 |
| `V2-APropos.dc.html` | 6.5 About & privacy | 3.19, 6.13, 6.16 |
| `V2-Questions.dc.html` | 6.6 Questions | 6.13 |
| `V2-Notification.dc.html` | 7.1 Check-in notification | 6.10 |
| `V2-CheckIn.dc.html` | 7.2 Check-in | 6.9, 7.2 (question de stress, M2) |
| `V2-LectureCourbe.dc.html` | 4.1b Now playing – queue curve | 7.18 (B1), 7.20 (D1 : variante « Apple Intelligence » de la raison) |
| `V2-CeQuiCompte.dc.html` | 4.6 What counts now | 7.10 (E1) |
| `V2-Semaine.dc.html` | 6.7 Your week | 7.19 (B2), 7.9 (M9), 7.11 (E2), 7.20 (résumé D1) |

Check-ins du pilote (TODO 6.6, rangée « Check-ins (v2) » du canvas) : la notification, l'étape
d'onboarding 2.4b (entre 2.4 et 2.5 ; l'onboarding passe à 6 segments), la sous-page
Settings › Questions (plages 10:00–13:00 et 15:00–19:00, « Reset what Harmony learned »), la
ligne « Questions » de 6.1 et la ligne « Check-ins » de 6.4. Ces écrans sont **en avance sur
l'app** jusqu'à 6.10 et 6.13 : l'app actuelle n'a ni l'étape 2.4b ni la ligne « Questions ».
« Kept for 30 days » est une proposition, à confirmer avec le protocole (6.14). Dans la
notification, « Not now » vient en premier : le double tap de l'Apple Watch déclenche la
première action.

Après le pilote (TODO 6.6b) : 3.3 est la variante de Home avec la ligne facultative « Energy
right now? » et le compteur de réponses ; elle ouvre la feuille 7.2 (énergie sur 7 crans avec le
repère « Last », agrément facultatif). 3.1 reste le Home du pilote ; 6.9 fusionnera 3.3 dans 3.1.
6.5 gagne la carte « Your answers » (apprentissage local).

Phase 7 (rangée « Phase 7 » du canvas, validée par Clément le 1er déc. 2026, TODO 7.0) : 4.1b est
le lecteur réel de l'app (chevron vers le bas, logo Spotify à côté du titre, « Up next » sous Next)
avec la courbe de la file sous la barre de progression ; sa raison ouvre 4.6 « What counts now ».
6.7 « Your week » s'ouvre depuis la ligne ajoutée à 6.1. 7.2 gagne la question de stress de M2
(TODO 7.2), facultative comme l'agrément.

Navigation : 3 onglets **Home / Library / Settings** ; le lecteur s'ouvre depuis Home (une
situation) ; l'écran Debug n'est pas dans le design (accessible depuis Settings, build Debug
seulement, cf. TODO 1.6).

## Écarts voulus dans l'app

L'app suit ces fichiers, sauf les écarts demandés par Clément (à garder, ne pas « corriger ») :

- 23 nov. : mini-lecteur au-dessus des onglets ; pochettes dans « Up next » ; grilles et listes
  sous le titre au lieu d'être centrées.
- 27 nov., `V2-Accueil` : le badge « Watch up to date » est centré sur les capitales de
  « Harmony » (iOS place le texte plus bas que le CSS dans sa ligne de 27 pt).
- 27 nov., `V2-AccueilEnergie` : la ligne « Energy right now? » n'a plus que la question et le
  chevron (52 pt de haut) ; plus de sous-titre ni de « Harmony is learning your usual — … ».
- 27 nov., `V2-Lecture` : le lecteur monte du bas par-dessus les onglets et se ferme d'un
  glissement vers le bas, comme Spotify ; chevron vers le bas au lieu de Back, plus de
  « Change » ; le logo Spotify à côté du titre ouvre Spotify, plus de « Play on Spotify » ;
  « Up next » est une icône de file (triangle et trois lignes) sous Next, à droite de la raison.
- 27 nov., `V2-File` : un tap sur un morceau le joue tout de suite.
- 27 nov., vignettes de couleur vides (`V2-Reglages`, `V2-Sante`, `V2-Onb3-Spotify`,
  `V2-Onb4-Sante`, `V2-Onb4b-Questions`) : une icône SF Symbol blanche dedans, comme Spotify.
  Les vignettes numérotées et les pochettes ne changent pas.

## Aide-mémoire (les valeurs exactes restent dans les fichiers)

- Police : Helvetica Neue ; titres en graisse 800 avec interlettrage négatif.
- Fonds : écran `#121212`, lecteur `#191414`, cartes `#181818`, surfaces `#282828`,
  pastilles `#2A2A2A`, champ de saisie `#242424`, séparateurs `#333333`.
- Ronds des échelles du check-in (`V2-CheckIn`) : `#535353`. Corrigé le 26 nov. 2026 dans
  le canevas et cette copie : `#2A2A2A` sur la feuille `#282828` ne se voyait pas.
- Texte : `#FFFFFF`, secondaire `#B3B3B3` ; bordures `#727272` ; piste de progression `#4D4D4D`.
- Accent : vert `#1ED760` (texte noir dessus) ; destructif `#E91429` ; bleu `#509BF5`.
- Situations : Wake-up `#E8A21A`, Stress `#E8115B`, Low energy `#E13300`, Wind-down `#477D95`.
- Rayons : cartes 8, vignettes 4, boutons et pastilles en pilule (500) ; boutons pleine largeur
  hauteur 52 ; cibles tactiles ≥ 44.
- Marges d'écran : 56 en haut, 16 sur les côtés, 24 en bas.

## Placeholders à remplacer

- « Spotify cover art, unmodified » → la vraie pochette, non modifiée (NFR6).
- « SPOTIFY LOGO » et les cercles en pointillés → le logo Spotify officiel (NFR6).
- `[Account name]`, `[date]`, chiffres d'exemple → les vraies valeurs.
- Les textes (en anglais) passent quand même par la relecture de Cyprien (3.20) : aucun mot
  d'émotion, aucune promesse médicale.

## Mettre à jour

Modifier le canvas d'abord, puis recopier ici **tous** les fichiers modifiés (et `canvas.json`)
dans une PR, en mettant à jour la version et la date ci-dessus.
