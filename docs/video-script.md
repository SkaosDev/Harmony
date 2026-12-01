# Vidéo de présentation YouTube — script de la partie démo

> Une seule vidéo pour ITE351 (Task 2 : « explaining your tech blog contents and demo », moins de
> ~10 min) et CSE 406 (« demo video » du 4 déc., liens repris pour LG le 11 déc.).
> Structure : mise en scène (~1 min, pas dans ce script) puis cette partie : **~7 min de voix
> off** (~880 mots à ~125 mots/min), un peu plus avec les manipulations. Total : **~8 min 30**.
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
  émotion », ni qu'elle « réduit le stress » ou « soigne ». Dire *energy*, *more or less energetic
  than usual*.

## Script

Durées estimées à ~125 mots par minute (lecture posée). Ton : on présente l'app à quelqu'un qui
ne la connaît pas ; les détails techniques et les chiffres complets sont dans le blog.

### 1. Transition après la mise en scène · ~0:35

**À l'écran :** l'app sur l'onglet Home (enregistrement d'écran de l'iPhone).

**Actions :**
1. Ouvrir Harmony sur Home, ne rien toucher.

**Voix off :**
> So that's Harmony. We're team FireStarter. When you're tired or stressed, the last thing you
> want is to scroll through playlists, and music apps don't know anything about how your body is
> doing. Harmony does it in one tap: it plays a short queue from your own Spotify library, picked
> for your moment, waking up, stress, low energy or winding down, using your Apple Watch: heart
> rate, steps and sleep.

### 2. L'idée générale · ~0:40

**À l'écran :** figure du blog « System overview » (Fig. 1).

**Actions :**
1. Plan fixe sur la figure, zoom lent sur les trois cases (Song scores, State estimate, Song
   choice) au fil de la phrase.

**Voix off :**
> The idea is pretty simple. First, every song gets a score for its energy and for how positive
> it sounds. Then the app guesses if you're more or less energetic than usual right now, from
> your watch. With that, it builds a queue that starts where you are and slowly takes you where
> you want to be. And the more you use it, the more it learns about you. One important thing:
> your health data never leave your phone.

### 3. Les morceaux et leurs notes · ~1:00

**À l'écran :** onglet Library.

**Actions :**
1. Taper l'onglet **Library**, taper « Fix You » dans **Search**.
2. Pendant « how energetic and how positive » : surimpression au montage à côté du morceau,
   « Energy 0.33 · Positivity 0.51 » (ses vraies notes).
3. Effacer la recherche. Montrer la ligne du haut (« … % found in MUSE »).
4. Défiler lentement. Montrer un badge **MUSE**, puis un badge **Estimated**.

**Voix off :**
> Let's start with the songs. To build a queue, Harmony needs to know how energetic and how
> positive each song is. Spotify doesn't give that to new apps anymore, so we use MuSe, a public
> dataset of about 90,000 songs that already have those two scores. If my song is in it, we take
> its scores from there: that's the MuSe badge. But only about one song in ten from my library
> is in there. For the others, marked Estimated, an AI model guesses the scores from the title
> and the artist, and the phone mixes that guess with the scores of the most similar songs in
> MuSe to make it more reliable. All of this runs in the background, right after you connect
> Spotify.

### 4. L'accueil et la suggestion « For you » · ~1:05

**À l'écran :** onglet Home.

**Actions :**
1. Taper l'onglet **Home**. Montrer « Watch up to date ».
2. Montrer le badge **For you** sur une situation (ne pas taper encore).

**Voix off :**
> Now the Home screen. You get the four situations, and one is marked For you: that's Harmony's
> suggestion for right now. To make it, a small model looks at the time of day, your heart rate,
> your steps and how you slept, each compared to your own normal over the last two weeks. We
> trained it on EmoPhone, a research dataset of 282 students who wore a fitness tracker for a
> month and answered short questions about how they felt, several times a day. It never puts a
> name on an emotion: it only says if you seem more or less energetic than usual. But a model
> trained on other people can only go so far, because it doesn't know what's normal for you.
> That's why Harmony also learns from you, and we'll get back to that.

### 5. La file et le lecteur · ~0:45

**À l'écran :** lecteur avec la courbe de la file, puis « Up next ».

**Actions :**
1. Taper la situation marquée **For you**. La file s'affiche, Spotify démarre.
2. Montrer la pochette, le logo Spotify et la phrase sous la pochette.
3. Montrer la courbe (**Plan** = la ligne, **Songs** = les points).
4. Taper **Up next**, montrer la liste, revenir au lecteur.

**Voix off :**
> Let's tap it. The queue is ready in about a third of a second, and it plays right in Spotify.
> It's three to five songs: the first one matches where you are right now, and each next one
> moves a step toward the goal, calmer for wind-down, more energetic for waking up. You can see
> it on this curve: the line is the plan, the dots are the songs. Under the cover, one sentence
> tells you why you got this queue, and on iPhones with Apple Intelligence, it's rewritten on
> the phone to sound more natural.

### 6. « What counts now » · ~0:20

**À l'écran :** écran What counts now.

**Actions :**
1. Taper la phrase sous la pochette.
2. Rester sur les barres (Time of day, Heart rate, Steps, Sleep, Your answers).
3. Taper **Back to player**.

**Voix off :**
> If you tap that sentence, you see what counted for this guess: time of day, heart rate,
> steps, sleep and your own answers, each pushing toward more or less energy. It only shows a
> direction, never your actual health numbers.

### 7. Les retours · ~0:35

**À l'écran :** lecteur, puis « Did it fit? ».

**Actions :**
1. Taper **+** sur le morceau en cours (« Added to Liked Songs »).
2. Taper **Next** avant 30 s (compte comme un skip).
3. Aller au bout de la file (Next), écran **Did it fit?**, taper **Yes**.

**Voix off :**
> You always stay in control. You can skip a song, save it to your Spotify library with the plus
> button, and at the end Harmony asks: did it fit? If you skip two songs in a row, it changes the
> rest of the queue. Harmony uses all of this to learn how you like your queues: getting to the
> goal slowly, quickly, or after staying where you are a bit longer.

### 8. Les questions et l'apprentissage · ~0:55

**À l'écran :** notification, Home, feuille de check-in.

**Actions :**
1. Insert (2 s) : la notification « Quick check: energy right now? » (capture ou vraie notification).
2. Sur Home, taper la ligne **Energy right now?**.
3. Dans la feuille : choisir un niveau d'énergie, taper **Save**.
4. Pendant les chiffres : surimpression au montage, « 0.5 = coin flip · 1 = perfect », puis
   « Other people only: 0.53 → After a week with you: 0.82 ».

**Voix off :**
> The other way Harmony learns is by asking you. Up to twice a day, you get a notification:
> energy right now? Low, medium or high, one tap from the lock screen or your watch, and you can
> always ignore it. You can also answer from Home, like this. Each answer teaches Harmony what's
> normal for you, and it all stays on the phone. We tested this by replaying the students' real
> answers day by day. We rate the guess from 0.5, which is a coin flip, to 1, which is perfect.
> A model that only knows other people stays around 0.53. After a week of answers, Harmony gets
> to 0.82.

### 9. Ta semaine et tes données · ~0:15

**À l'écran :** Settings › Your week, puis Settings › My data.

**Actions :**
1. Taper l'onglet **Settings**, puis **Your week**. Défiler : files par situation, « Did it
   fit? », sommeil.
2. Revenir, taper **My data**. Montrer les compteurs, **Export as JSON** et **Delete everything**
   (ne pas taper Delete).

**Voix off :**
> In Settings, Your week shows your queues, how often they fit, and your sleep. And in My data,
> you can see everything Harmony stores, export it, or delete it all.

### 10. Comment on l'a construite · ~0:35

**À l'écran :** les tests qui passent (navigateur de tests Xcode, ou terminal), puis la liste des
pull requests GitHub.

**Actions :**
1. Plan sur les tests au vert.
2. Défiler la liste des PR fusionnées (avec les reviews).

**Voix off :**
> Under the hood, the app is written in Swift, and the model is trained in Python and runs
> directly on the iPhone. The only server is a small Cloudflare Worker, and it only ever sees
> song titles and artists. We have around 650 automated tests, every change was reviewed by
> another team member, and before each of our final experiments we wrote down what result would
> count as a success, so we only kept what actually worked.

### 11. Fin · ~0:25

**À l'écran :** haut du blog (titre et membres), puis l'écran Home pour finir.

**Actions :**
1. Défiler le blog jusqu'au titre.
2. Finir sur Home (ou l'icône de l'app).

**Voix off :**
> We also ran a one-week pilot, with one of us using Harmony every day, and the results will be
> in our final paper. Harmony isn't a medical tool. It's about the right music at the right
> moment, in one tap. Everything we talked about is in our blog. Thanks for watching!
