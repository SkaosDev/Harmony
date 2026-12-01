# Vidéo de présentation YouTube — script de la partie démo

> Une seule vidéo pour ITE351 (Task 2 : « explaining your tech blog contents and demo », moins de
> ~10 min) et CSE 406 (« demo video » du 4 déc., liens repris pour LG le 11 déc.).
> Structure : mise en scène (~1 min, pas dans ce script) puis cette partie : **~8 min 30 de voix
> off** (~1 050 mots à ~125 mots/min), un peu plus avec les manipulations. Total : **~10 min**.
> Si c'est trop long au montage, couper d'abord la section 9, puis la section 6 (~50 s de gagnées).
> Chiffres tirés de `docs/main.tex` (état du 1er déc. 2026) ; ne pas en citer d'autres.

## Avant de filmer

- **Switch de la mise en scène.** Settings › Debug › Video › « Scripted Stress queue » : le laisser
  allumé pour la mise en scène, puis **le couper** avant la démo, pour que les files montrées
  soient de vraies files calculées par l'app.
- **Données du pilote.** Le pilote tourne jusqu'au 2 déc. Le like, le skip, le « Did it fit? » et
  le check-in faits pendant le tournage entrent dans les données du pilote. Filmer après
  l'export du pilote, ou faire les sections 7 et 8 en Demo mode.
- **« Your week »** montre tes vraies heures de sommeil et de réveil. À toi de voir si tu veux
  les publier ; sinon, filmer cet écran en Demo mode (Settings › Demo mode).
- **Musique.** Baisser le son de Spotify sous la voix off : Content ID réclame les morceaux, même
  sur une vidéo non répertoriée.
- **Tournage.** Enregistrement d'écran iOS (Centre de contrôle) pour l'app, voix off
  enregistrée à part puis calée au montage. Les inserts « figure du blog » sont des captures
  des figures du rapport/blog.
- **Mots à éviter** (règles du projet) : ne jamais dire que l'app « détecte le stress » ou « une
  émotion », ni qu'elle « réduit le stress » ou « soigne ». Dire *energy*, *more activated than
  usual*.

## Script

Durées estimées à ~125 mots par minute (lecture posée, avec des chiffres).

### 1. Transition après la mise en scène · ~0:25

**À l'écran :** l'app sur l'onglet Home (enregistrement d'écran de l'iPhone).

**Actions :**
1. Ouvrir Harmony sur Home, ne rien toucher.

**Voix off :**
> So that's Harmony. We're team FireStarter, and Harmony is an iPhone app that plays a short
> queue from your own Spotify library, picked for the moment you're in: waking up, stress, low
> energy or winding down. It reads your Apple Watch for that: heart rate, steps and sleep.

### 2. Comment ça marche · ~0:40

**À l'écran :** figure du blog « System overview » (Fig. 1), puis figure « Overall architecture ».

**Actions :**
1. Plan fixe sur « System overview », zoom sur les trois cases (Song scores, State estimate, Song choice).
2. Passer à « Overall architecture », zoom sur la case Cloudflare Worker.

**Voix off :**
> There are three parts. Every song gets two scores, energy and positivity. A small model
> estimates whether you're more or less activated than your usual. And a set of rules turns those
> two into a queue. On top of that, the app keeps learning about you, on the phone. One rule
> shaped everything: health data never leave the iPhone. Our only server is a Cloudflare Worker
> that only sees song titles and artists, and it's the only place our LLM key lives.

### 3. Bibliothèque et scores des morceaux · ~1:25

**À l'écran :** onglet Library, puis insert de la figure du blog « Song scores predicted for
2,000 MuSe songs » (Fig. E3).

**Actions :**
1. Taper l'onglet **Library**, taper « Fix You » dans **Search**.
2. Pendant « two numbers for every song » : surimpression au montage à côté du morceau,
   « Energy 0.33 · Positivity 0.51 » (ses vraies notes).
3. Effacer la recherche. Rester 2 s sur la ligne du haut (« … % found in MUSE ») pendant
   « only about 11% ».
4. Défiler lentement. Montrer un badge **MUSE**, puis un badge **Estimated**.
5. Insert de la figure E3 à partir de « To check it ».

**Voix off :**
> Let's start with the songs. To build a queue, Harmony needs two numbers for every song,
> between zero and one: how much energy it has, and how positive it sounds. Spotify used to give
> apps that, but it stopped for new apps in 2024. So we use MuSe, a public dataset of about
> 90,000 songs that already have those two scores, built from the tags people put on Last.fm. If
> one of my songs is in MuSe, we just take its scores from there: that's the MuSe badge. But
> that's only about 11% of my library. For the rest, marked Estimated, Claude Haiku guesses the
> two scores from the title and the artist. To check it, we hid the scores of 2,000 MuSe songs:
> the LLM's scores only matched MuSe with a Spearman correlation of 0.26 for energy, below the
> 0.4 we'd set beforehand. So the phone now also finds the most similar MuSe songs with sentence
> vectors, and the LLM gets a few songs by the same artist as examples. That brings energy up to
> about 0.37.

### 4. Accueil et estimation de l'état · ~1:10

**À l'écran :** onglet Home, puis insert de la figure du blog « Shared state model on people
kept apart ».

**Actions :**
1. Taper l'onglet **Home**. Montrer « Watch up to date ».
2. Montrer le badge **For you** sur une situation (ne pas taper encore).
3. Insert de la figure d'évaluation pendant la phrase sur l'AUROC.

**Voix off :**
> Now Home. There are four situations, and one is marked For you. That comes from the state
> estimate, a logistic regression trained on EmoPhone: 282 Korean students who wore a Fitbit for
> four weeks and answered short mood questions several times a day. The app outputs the chance
> that you're more activated than your usual. Never an emotion, nothing medical. The inputs are
> the time of day, heart rate, steps and last night's sleep, each compared to your own last two
> weeks, and no watch data means unknown, never zero. We always tested on people the model had
> never seen: it gets an AUROC of 0.57 in cross-validation and 0.60 on a held-out group, against
> 0.53 for the time of day alone. That's low, but it's about the best published result on this
> dataset. A model that only knows other people can't know what's normal for you.

### 5. File et lecteur · ~0:40

**À l'écran :** lecteur avec la courbe de la file, puis « Up next ».

**Actions :**
1. Taper la situation marquée **For you**. La file s'affiche, Spotify démarre.
2. Montrer la pochette, le logo Spotify et la ligne de raison sous la pochette.
3. Montrer la courbe (**Plan** = la ligne, **Songs** = les points).
4. Taper **Up next**, montrer la liste, revenir au lecteur.

**Voix off :**
> Let's tap it. The queue shows up in about a third of a second and plays in Spotify as a
> private playlist. It's three to five songs, following what music therapy calls the iso
> principle: the first song matches where you are now, and each next one moves a step toward the
> goal. That's this curve: the line is the plan, the dots are the songs. Under the cover there's a
> one-line reason. Apple Intelligence can rephrase it on the device, and a filter checks every
> new sentence.

### 6. « What counts now » · ~0:25

**À l'écran :** écran What counts now.

**Actions :**
1. Taper la ligne de raison sous la pochette.
2. Rester sur les barres (Time of day, Heart rate, Steps, Sleep, Your answers).
3. Taper **Back to player**.

**Voix off :**
> Tap the reason and you get What counts now. Since it's a logistic regression, the output
> splits exactly into the part of each input, grouped here into time of day, heart rate,
> steps, sleep and your answers. The bars only show a direction and a size, never your actual
> heart rate or sleep.

### 7. Retours et bandit · ~0:40

**À l'écran :** lecteur, puis « Did it fit? ».

**Actions :**
1. Taper **+** sur le morceau en cours (« Added to Liked Songs »).
2. Taper **Next** avant 30 s (compte comme un skip).
3. Aller au bout de la file (Next), écran **Did it fit?**, taper **Yes**.

**Voix off :**
> Then feedback. Plus saves the song to your Spotify library, leaving before 30 seconds counts
> as a skip, two skips in a row replan the rest of the queue, and at the end it asks: did it fit?
> That feeds one of our two learning loops: a Thompson-sampling bandit. It learns how you like a
> queue to reach its goal, step by step, half-way at once, or staying a bit longer where you are,
> and it always keeps exploring a little.

### 8. Check-in et couche personnelle · ~1:10

**À l'écran :** Home, feuille de check-in, puis insert de la figure du blog « Self-learning,
simulated on EmoPhone » (partie a).

**Actions :**
1. Insert (2 s) : la notification « Quick check: energy right now? » (capture ou vraie notification).
2. Sur Home, taper la ligne **Energy right now?**.
3. Dans la feuille : choisir un niveau d'énergie, montrer « How does right now feel? » et la
   question optionnelle « How stressed are you right now? », taper **Save**.
4. Insert de la figure Self-learning (a) pendant les chiffres.

**Voix off :**
> The other loop is the personal layer. Up to twice a day, a notification asks: energy right
> now? One tap, from the lock screen or the watch, or you just ignore it. You can also answer from
> Home, like this. Each answer updates one number on the phone, an offset added to the shared
> model, with recent answers counting more. It's a small Bayesian model, solved in a few Newton
> steps. We tested it by replaying EmoPhone in time order, predicting each answer only from the
> earlier ones. After four to seven days, the AUROC goes from 0.53 to 0.74, and after a week it's
> around 0.82. That's pooled over many people, and the gain for one person is smaller, but that's
> what makes it personal. For stress, only your own answers predicted it, so there's an optional
> stress question at the end.

### 9. Ta semaine et tes données · ~0:25

**À l'écran :** Settings › Your week, puis Settings › My data.

**Actions :**
1. Taper l'onglet **Settings**, puis **Your week**. Défiler : files par situation, « Did it
   fit? », skips, sommeil (avec un trou s'il y en a un), énergie sur la journée.
2. Revenir, taper **My data**. Montrer les compteurs, **Export as JSON** et **Delete everything**
   (ne pas taper Delete).

**Voix off :**
> In Settings, Your week sums up your queues, how often they fit, your sleep, and how often
> Harmony matched your answers. A night without the watch is a gap, never zero hours. And in
> My data you can see everything that's stored, export it as JSON, or delete it all.

### 10. Côté ingénierie · ~0:55

**À l'écran :** les tests qui passent (navigateur de tests Xcode, ou terminal), la liste des
pull requests GitHub, puis le tableau du blog « Phase 7 tracks ».

**Actions :**
1. Plan sur les tests au vert.
2. Défiler la liste des PR fusionnées (avec les reviews).
3. Plan sur le tableau Phase 7 (colonnes Criterion / Decision).

**Voix off :**
> On the engineering side: Swift and SwiftUI for the app, Python and scikit-learn for
> training, and Core ML on the phone. We have around 650 automated tests, and some test files are
> generated by Python, so the app has to match our training code exactly. Spotify and Apple Health
> sit behind interfaces with a demo version, which gives us a demo mode with no watch or network.
> Every pull request was reviewed by someone else. And for our last improvements, we wrote each
> success criterion before running anything. Ideas that failed, like training a Core ML model on
> the phone, didn't change the app, and their results are in the blog.

### 11. Fin · ~0:35

**À l'écran :** haut du blog (titre et membres), puis l'écran Home pour finir.

**Actions :**
1. Défiler le blog jusqu'au titre.
2. Finir sur Home (ou l'icône de l'app).

**Voix off :**
> We also ran a one-week pilot with one team member, with a protocol written before any data,
> and the results will be in the final paper. The limits are real: five users max in Spotify's
> development mode, rough song scores, and it's a wellness demo, not a medical tool. But the idea
> holds: start where you are, move step by step to where you want to be, and learn what's normal
> for you. Thanks for watching!
