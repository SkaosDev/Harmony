---
layout: default
title: "Harmony: Your Own Music at the Right Moment"
description: "On-device learning from Apple Watch signals and your Spotify library"
---

> **Course:** ITE 351 - AI & Applications, Hanyang University  
> **Track:** Option B - Prototype service using AIML techniques  
> **Version:** final blog, December 8, 2026

---

## Group Members

- **Clément Royer**, Dept. of Computer Science, Hanyang University, clement.royer@edu.devinci.fr
- **Cyprien Vanden Abeele**, Dept. of Computer Science, Hanyang University, cyprien.vanden_abeele@edu.devinci.fr
- **Lucas Miskulin**, Dept. of Computer Science, Hanyang University, lucas.miskulin@edu.ece.fr
- **Riad Mekideche**, Dept. of Computer Science, Hanyang University, riad.mekideche@edu.devinci.fr

**Video presentation (Task 2):** [https://youtu.be/-_afVFuvV3Y](https://youtu.be/-_afVFuvV3Y)

**Final paper (IEEE format, 17 pages):** [main.pdf](https://github.com/SkaosDev/Harmony/blob/main/docs/main.pdf) · LaTeX source: [main.tex](https://github.com/SkaosDev/Harmony/blob/main/docs/main.tex)

**Presentation slides (Dec. 4):** [Harmony.pptx](https://github.com/SkaosDev/Harmony/blob/main/docs/presentation/Harmony.pptx) · spoken text: [oral script](https://github.com/SkaosDev/Harmony/blob/main/docs/presentation/oral-script.md)

**In short.** Harmony is an iPhone app that plays a short queue of three to five songs from your own Spotify library, ordered to lead you from how you seem now to what the moment needs. Three AI blocks run on the phone. A small model reads your Apple Watch against your own two-week usual: on a wave of people it never saw, it reaches an AUROC of 0.60, the level of the best published work. A Bayesian layer and a bandit learn you from one-tap answers, skips and likes: replayed on real student data, the estimate rises from 0.52 to 0.82 AUROC within a week. Every song gets an energy and a positivity score from the MuSe dataset, sentence embeddings and a language model. In a ten-day pilot with a real user, the personal layer gained +0.18 AUROC over the shared model, 15 of 21 queues fit the moment, and a queue is ready 0.34 s after the tap. Health data never leave the phone.

---

## Table of Contents

- [I. Introduction](#i-introduction)
  - [A. Harmony in One Minute](#a-harmony-in-one-minute)
  - [B. Motivation](#b-motivation)
  - [C. What We Want to See at the End](#c-what-we-want-to-see-at-the-end)
- [II. Datasets](#ii-datasets)
  - [A. EmoPhone: Watch Data and Mood Answers](#a-emophone-watch-data-and-mood-answers)
  - [B. UC Irvine: A Second Test Set](#b-uc-irvine-a-second-test-set)
  - [C. MuSe: Mood Scores for Songs](#c-muse-mood-scores-for-songs)
- [III. Methodology](#iii-methodology)
  - [A. How the Whole System Works](#a-how-the-whole-system-works)
  - [B. Reading Your Body: The State Model](#b-reading-your-body-the-state-model)
  - [C. From Python to the iPhone With Core ML](#c-from-python-to-the-iphone-with-core-ml)
  - [D. Knowing Your Songs: MuSe, Embeddings and a Language Model](#d-knowing-your-songs-muse-embeddings-and-a-language-model)
  - [E. From a Number to a Queue](#e-from-a-number-to-a-queue)
  - [F. Learning You: The Personal Layer and the Queue Bandit](#f-learning-you-the-personal-layer-and-the-queue-bandit)
- [IV. Evaluation & Analysis](#iv-evaluation--analysis)
  - [A. How We Test](#a-how-we-test)
  - [B. Results of the State Model](#b-results-of-the-state-model)
  - [C. What the Model Looks At](#c-what-the-model-looks-at)
  - [D. Learning You, Replayed on EmoPhone](#d-learning-you-replayed-on-emophone)
  - [E. How Good Are the Song Scores](#e-how-good-are-the-song-scores)
  - [F. The App on a Real iPhone](#f-the-app-on-a-real-iphone)
  - [G. Pre-Registered Experiments](#g-pre-registered-experiments)
  - [H. The Pilot: Ten Days of Real Life](#h-the-pilot-ten-days-of-real-life)
  - [I. Limitations](#i-limitations)
- [V. Related Work](#v-related-work)
  - [A. Existing Studies and Products](#a-existing-studies-and-products)
  - [B. Tools and Libraries](#b-tools-and-libraries)
- [VI. Conclusion: Discussion](#vi-conclusion-discussion)
- [References](#references)
- [Progress Log](#progress-log)

---

## I. Introduction

### A. Harmony in One Minute

Harmony is an iPhone app that picks music for the moment you are in. You open it, tap one of four moments (waking up, stress, low energy or winding down), and it starts a short queue of three to five songs from **your own Spotify library**.

The order of the songs is the point. The first song matches how activated you seem right now, and the next ones move step by step toward what the moment needs: calmer before sleep, more energetic in the morning. To guess how activated you seem, Harmony reads your Apple Watch data on the phone (heart rate, steps and last night's sleep), compares them with your usual values and adds the time of day; a small machine-learning model turns all this into one number between 0 and 1. Each song has an energy and a positivity score, so the app can line songs up from where you are to where you want to go.

The player shows the plan as a small curve (the energy aimed at for each song, and the energy of the song chosen) and one short sentence that explains it, for example *"Evening: medium songs first, then a little calmer."* A tap on the sentence opens "What counts now", which shows what moved the estimate. The music plays in Spotify as usual. You can skip a song, like it, and at the end answer "Did it fit?".

**Harmony learns you.** A model trained on other people cannot know what is usual for you, so Harmony learns it on the phone. Twice a day at most, a notification asks *"Quick check: energy right now?"* (Low, Medium or High); Home also opens a sheet with a 7-step energy scale and two optional questions, on pleasantness and stress. Each answer teaches the phone how your energy compares with what the watch suggests, and each skip, like and "Did it fit?" teaches it how you like a queue to move. This learning is the core of the project (Sections III-F and IV-D), and nothing of it leaves the iPhone.

**An example.** It is 11:30 p.m. and you tap *Wind-down*. Your heart rate is higher than your usual evening value, so Harmony does not jump straight to sleepy music: the first two songs have a medium energy, and the next three get calmer one after the other.

<p align="center">
  <img src="docs/figures/screens/home.jpg" width="170" alt="Home with the four moments and the For you mark">
  <img src="docs/figures/screens/checkin.jpg" width="170" alt="Check-in sheet with the 7-step energy scale">
  <img src="docs/figures/screens/player.jpg" width="170" alt="Player with the plan curve and the reason">
  <img src="docs/figures/screens/upnext.jpg" width="170" alt="Up next, from the current state to the goal">
  <br>
  <img src="docs/figures/screens/whatcounts.jpg" width="170" alt="What counts now, one bar per group of inputs">
  <img src="docs/figures/screens/didfit.jpg" width="170" alt="Did it fit? at the end of a queue">
  <img src="docs/figures/screens/library.jpg" width="170" alt="Library with the origin of each song score">
  <img src="docs/figures/screens/yourweek.jpg" width="170" alt="Your week, with how often Harmony matched the answers">
</p>

*Fig. 1. Harmony on a real iPhone. Top: Home with the "For you" mark, the check-in sheet, the player (dashed: the target energy of each step; circles: the chosen songs; green: the song playing) and "Up next". Bottom: "What counts now", "Did it fit?", the Library with the origin of each score, and "Your week".*

**Three AI blocks.** Harmony rests on three AI blocks and a planner, all on the iPhone (Fig. 2):

1. **Reading your body** (Sections III-B and III-C). A model trained on 53,139 moments of 282 Korean students estimates whether you are more or less energetic than your own usual, from the watch and the clock. It never names an emotion.
2. **Learning you** (Section III-F). One-tap answers train a Bayesian personal layer on top of that model; skips, likes and "Did it fit?" train a bandit that chooses the pace of the queue.
3. **Knowing your songs** (Section III-D). Each song gets its scores from the MuSe dataset or, for the songs MuSe lacks, from sentence embeddings on the phone and a language model in the cloud.

The **queue engine** (Section III-E) plans a path from the estimate to the goal of the moment and picks one library song per step.

<p align="center">
  <img src="docs/figures/overview.svg" width="460" alt="Overview: Apple Watch and Spotify library feed three AI blocks on the iPhone">
</p>

*Fig. 2. How Harmony works. Everything in the green box runs on the iPhone; only song titles and artists go to the cloud. Dashed: what Harmony learns from the user.*

**Table I - The Four Moments**

| **Moment** | **Typical time** | **What the music should do** | **Energy at the end of the queue** |
|---|---|---|---|
| Wake-up | morning, after sleep | get gently more energetic | about 0.7 |
| Stress | any time | get calmer, with rather positive songs | about 0.3 |
| Low energy | afternoon slump | get more energetic, with rather positive songs | about 0.7 |
| Wind-down | evening, night | get calm, ready for sleep | about 0.2 |

Harmony never tells you "you are stressed" and never names an emotion. It makes no medical claim either: it only offers calmer or more energetic music, and you can always pick the moment yourself and skip any song.

### B. Motivation

Poor sleep and stress are an everyday problem in Korea. A report based on a KB Financial Group study gives an average sleep time of 471 minutes per day, 30 minutes below the OECD average. In a Philips survey cited by the same report, only 41% of Koreans were satisfied with their sleep, and stress was the first cause of disturbed sleep [1].

Music can help. A Cochrane review of 13 randomised trials (1,007 adults) found that listening to music improved sleep quality [2]. This is evidence about music in general: it does not show that our app improves well-being, and we do not claim it.

Yet music apps ignore the body of the listener: a smartwatch measures heart rate, steps and sleep all day, but streaming platforms choose songs from the listening history and the time of day only. And the moments when music helps most are the moments when nobody wants to browse playlists. Our users, like us, are students and young workers who wear a smartwatch and want the music they already like, at the right moment, with one tap.

For an AI course, the project raises a real question: can a cheap wrist sensor tell how activated a person feels in daily life, well enough to choose music? Published results are modest [3], [9], so we measure honestly how far simple models go, run them on the phone, and let the app learn from each user.

### C. What We Want to See at the End

1. **A state model** that tells, from the watch and the clock, whether a person is more or less activated than usual. It is tested on people it has never seen, and it must beat a model that only knows the time of day.
2. **All the AI on the phone.** The model is converted to Core ML, so heart rate and sleep never leave the iPhone.
3. **Scores for any song**, even songs that no dataset knows, using a large language model (LLM).
4. **An app that learns from each user.** One-tap answers ("energy right now?"), skips and likes adjust the estimate and the way queues are built for that person, on the phone.
5. **A pilot** with real Apple Watch data used every day, to see how the app holds up in daily life and how often its songs are skipped.

**What we got.** All five are done, on an iPhone 16 with a real Apple Watch and a real Spotify library:

1. The state model reaches an AUROC of 0.572 in cross-validation and **0.597 on a held-out wave** of 106 people, against 0.534 for the time of day, the level of the best published models (Section IV-B).
2. It runs on the phone with Core ML in 0.14 s; the personal layer and the bandit also learn there. Only song titles and artists leave the phone (Sections III-C and IV-F).
3. Song scores combine MuSe, sentence-embedding neighbours on the phone and a language model with same-artist examples: their rank agreement with MuSe rose from 0.258 / 0.316 for the language model alone to **0.368 / 0.423** (Section IV-E).
4. Replayed on EmoPhone, two answers a day lift the AUROC from 0.52 to **about 0.82 after a week** (Section IV-D). Ten experiments, each with its rule written first, kept six changes and dropped four (Section IV-G). All 649 automated tests pass (Section IV-F).
5. A ten-day pilot (November 23 to December 2) gave 21 queues on all ten days, 15 of them "fit", and **+0.18 AUROC** for the personal layer over the shared model, though not yet by a proven margin (Section IV-H).

---

## II. Datasets

Harmony needs two kinds of data: examples of people's watch signals together with how they felt at that moment, to train the state model, and mood scores for songs. No single dataset has both, so we use three.

### A. EmoPhone: Watch Data and Mood Answers

We train the state model on **EmoPhone** [3], a dataset from KAIST shared on Harvard Dataverse. Its authors granted us access to the complete data but not the right to share it, so the files stay on our computers: this blog only shows our method and aggregate results.

EmoPhone has three waves (D-1, D-2 and D-3). In each wave, students of a Korean university used an Android phone and wore a **Fitbit Inspire HR** for about four weeks, and answered short questions about how they felt about seven times a day (Table II).

**Table II - EmoPhone Waves**

| **Wave** | **Period of the answers** | **Participants** | **Mood answers** |
|---|---|---|---|
| D-1 | Feb. 8 - Apr. 2, 2020 | 92 | 10,259 |
| D-2 | Dec. 7, 2020 - Jan. 27, 2021 | 99 | 21,042 |
| D-3 | Nov. 24, 2021 - Jan. 11, 2022 | 106 | 21,838 |
| **Total** | | **297** | **53,139** |

The 297 participant-waves are 282 different people (14 students took part in more than one wave); their codes are not linked across waves, so each wave and code counts as a separate person.

**What we use.** The **heart rate** (about one reading every 5 seconds), the **steps** per minute, and from each mood answer the time, the **arousal** (how calm or activated the person feels, from -3 to +3; we call it *energy*), the **pleasantness** and the **stress**. We leave out the phone sensors and questionnaires, because the app only reads the watch and the clock.

**Cleaning.** Timestamps are converted from UTC to Korean time, because the time of day is an input. A night or a period without watch data is **unknown**, never zero sleep or zero steps. People with sensor files but no mood answer are left out.

**The label.** For each answer, the label is 1 when the energy is above the person's own average, and 0 otherwise. People use the scale differently: one student answers +1 on an ordinary day, another only on a very lively day. A label relative to each person is fairer, and it is exactly what the app needs: "more or less activated than usual".

**Energy follows the day.** On average, the answers sit 0.40 below the person's own mean at 10:00 and 0.19 above it at 22:00-23:00 (Fig. 3). The clock alone therefore carries some signal, which is why a time-of-day model is the baseline every result must beat.

<p align="center">
  <img src="docs/figures/e2-rhythm.svg" width="480" alt="EmoPhone energy answers by hour, minus each participant's mean">
</p>

*Fig. 3. EmoPhone energy answers by hour, minus each participant's mean (waves D-1 and D-2, aggregates only). Hours with fewer than 10 participants are left out, not set to 0. Band: the middle half of the participants.*

### B. UC Irvine: A Second Test Set

To see whether the model works outside EmoPhone, we test it on a public dataset from UC Irvine [4]: students in Southern California wore a **Samsung smartwatch** and an **Oura ring** around the 2020 COVID-19 lockdown and rated their mood once a day (24 participant folders, 3,949 answers). There is no arousal question, so we average six items (active, alert, excited, enthusiastic, jittery, nervous) and use the same "above your own average" label. We never train on this dataset: it only tells us whether the model transfers to other people, devices and countries.

### C. MuSe: Mood Scores for Songs

Spotify removed the audio features (energy, valence) from its Web API for new apps in November 2024 [5], so we use **MuSe** [6], a public dataset (CC BY 4.0) in which each song has a valence and an arousal score computed from listeners' Last.fm tags. Version 3, published by the authors on Kaggle, has 90,001 songs, 68.5% of them with a Spotify ID and 92.6% with a genre.

- **Scale.** The raw scores are packed in a small range, so we use percentile ranks. The **energy** comes from the arousal and the **positivity** from the valence: an energy of 0.2 means "calmer than 80% of MuSe songs".
- **Duplicates.** We remove Spotify IDs that point to several songs and keep one row per normalised title and artist: 89,269 songs remain, 59,679 of them with a Spotify ID. The app ships these 89,269 songs as an SQLite table, with one sentence vector of 512 numbers per song (Section III-D).
- **Limits.** The scores of a single song are rough: the median song has only 2 emotion tags, and 28.6% of the songs have only one.

MuSe mostly covers older Western songs. On the 2,045 songs of a team member's library, only 233 (11.4%) are in MuSe: 102 found by Spotify ID and 131 by title and first artist. This is why the app needs other ways to score songs (Section III-D).

---

## III. Methodology

### A. How the Whole System Works

<p align="center">
  <a href="https://github.com/SkaosDev/Harmony/blob/main/docs/figures/app-architecture.svg"><img src="docs/figures/app-architecture.svg" width="760" alt="Architecture of the Harmony app: interface, AI and data layers on the iPhone, each module with its technology, and the outside services around it"></a>
</p>

*Fig. 4. Architecture of the app (click to enlarge). Inside the iPhone, three layers: what you see and hear, the AI, and the data. Each card gives a module's simple name, the technology it uses (grey tag) and what it does. Dashed cards are outside the phone, each next to the module it talks to: the cloud sees only song titles and artists, and the model and the song table are built once on our computers. Green dashed arrow: what Harmony learns from you.*

1. **Once, on our computers.** We build the inputs from EmoPhone, train the state model in Python with scikit-learn, evaluate it and convert it to Core ML; we also build the MuSe table and its sentence vectors, and the test files that Swift must reproduce. All of this ships inside the app.
2. **At the first launch.** The user signs in with Spotify (OAuth with PKCE; tokens in the iOS Keychain), chooses which Apple Health data the app may read, and allows the two daily questions or not. Harmony imports the saved, top and recent songs (2,045 songs in 14.3 s) and scores each one for energy and positivity, in the background.
3. **Each time the app opens.** It reads the new watch samples from HealthKit, keeps hourly and nightly summaries and drops the raw samples.
4. **When the user taps a moment.** The phone computes the 17 model inputs from the last 14 days of watch data, runs the model, corrects the estimate with what it has learned about the person, lets the bandit choose how the queue moves, builds the queue, writes it into a private "Harmony" playlist and plays it in Spotify.
5. **After each queue and each answer.** Skips, likes and "Did it fit?" update the queue bandit and the person's song preferences; each answer to "energy right now?" updates the personal layer.

Three design choices shape the app:

- **On-device by design.** Every module that touches health data runs on the iPhone. Health data never leave the phone.
- **Interfaces at the edges.** The core never calls Spotify or Apple Health directly: it sees two Swift protocols, `MusicProvider` and `HealthProvider`, each with a real and a demo version. This gives a demo mode on synthetic data, tests on recorded data, and room for other services.
- **Train offline, learn online.** The shared model is trained once on our computers and shipped in the app; the personal layer and the bandit keep learning on the phone.

The only cloud part is a small **Cloudflare Worker** that holds the API key of the language model: it receives song titles and artists, nothing else. Since Spotify allows only five accounts for an app in development mode [13], Harmony is a demonstrator for a few users, not a store app.

The app combines three kinds of AI: a **classical machine-learning model** for the state (Sections III-B and III-C), **sentence embeddings and a large language model** for song scores (III-D), and **on-device learning** from each user, with a Bayesian personal layer and a contextual Thompson-sampling bandit (III-F). Simple rules connect them (III-E).

### B. Reading Your Body: The State Model

We frame the problem as a **binary classification**: from what the watch and the clock say just before a moment, the model gives the probability that the person feels more activated than usual.

**Inputs.** The model has 17 inputs (Table III). Most compare a signal with the person's **usual** value, because a heart rate of 80 means something different for each of us. The usual value is the mean and spread of the person's own values over the **14 days before** the moment, every 30 minutes from 8 a.m. to midnight when the watch is worn, with at least 7 days of data. An input of +1 then means "one usual spread above your usual" (a z-score).

**Table III - The 17 Inputs of the State Model**

| **Group** | **Input** | **In plain words** |
|---|---|---|
| Time | hour (sine and cosine) | the time of day on a circle, so 11 p.m. is close to 1 a.m. |
| Time | weekend | Saturday or Sunday |
| Heart rate | last 15, 30 and 60 min vs. usual | is your heart rate higher than usual right now? |
| Heart rate | last 30 min vs. usual for this time of day | same question, compared with your usual for this 3-hour block, since heart rate changes during the day |
| Steps | last 15, 30 and 60 min vs. usual | have you moved more than usual? (log of the step count) |
| Raw values | heart rate and steps of the last 30 and 60 min | the same signals without the comparison with your usual |
| Sleep | last night vs. usual | did you sleep more or less than usual? |
| Sleep | hours since waking up | how long you have been awake |
| Sleep | sleep unknown | the watch was not worn last night |

**From Fitbit to Apple Watch.** The Fitbit of EmoPhone measures the heart rate every 5 seconds, the Apple Watch only every few minutes (a median gap of 4.2 to 4.6 minutes on our own watch). So the inputs use **one heart-rate reading every 5 minutes**, which costs almost nothing in accuracy (Section IV-B).

**Unknown is not zero.** A window without watch data is **unknown**, not 0 steps or 0 heart rate. Unknown inputs are replaced by the median of the training data, and the model also knows when last night's sleep is unknown.

**Sleep.** EmoPhone has no measured sleep, so we estimate it as watches do: the longest period between 9 p.m. and noon, of at least 2 hours, with the watch worn, no steps and a heart rate close to the person's lowest 30%. A night counts only if heart-rate samples cover at least 60% of that window; otherwise its sleep is unknown (34% of EmoPhone nights). In the app, we read the sleep measured by the Apple Watch, with the same 60% rule.

**The model.** A **logistic regression** with L2 regularisation (scikit-learn 1.5.2), after median filling and standardisation: `p = sigmoid(w · x + c)`. The labels are noisy and come from a few hundred people, so a simple model is hard to overfit; its weights can be read directly (Section IV-C); and it is tiny, 17 weights and one intercept. Models of the same form, trained on the pleasantness and stress answers, estimate those too; the app ranks them among the person's own values and uses them only to suggest a moment (Section III-E).

**Why not deep learning?** Before choosing, we compared seven model families on waves D-1 and D-2, with the same five folds of people kept apart (Table IV). None beat the plain logistic regression by more than the spread between folds. The GLOBEM benchmark [8] found the same on student phone and Fitbit data: deep sequence models (1D-CNN, LSTM) did not beat hand-made features. With a few hundred training people, a deep model on raw heart-rate series adds cost for a gain smaller than the noise (we tried it later: track M4, Section IV-G), and only a linear model lets the app explain its estimate exactly. So we put our effort into learning each person instead (Section III-F).

**Table IV - Model Selection: Waves D-1 + D-2, 13 Inputs, 5 Folds of People Kept Apart (Run of Nov. 23)**

| **Model** | **AUROC (mean ± s.d.)** |
|---|---|
| Time of day only (reference) | 0.534 ± 0.009 |
| **Logistic regression, L2 (kept)** | **0.563 ± 0.012** |
| Logistic regression, tuned regularisation | 0.562 ± 0.011 |
| Logistic regression with all pairwise interactions | 0.560 ± 0.011 |
| Gradient-boosted trees (HistGradientBoosting) | 0.558 ± 0.012 |
| Neural network (MLP, tuned) | 0.562 ± 0.011 |
| Ensemble mean (linear, trees, MLP) | 0.562 ± 0.011 |
| Stacking (meta-model on the three) | 0.563 ± 0.011 |

**Exact explanations.** Because the model is linear, its log-odds split exactly into one part per input, `w_j · (x_j − μ_j) / s_j`, where `μ_j` and `s_j` are the training mean and scale (an unknown value takes the median). The app adds the parts into five groups (time of day, heart rate, steps, sleep, your answers) and draws one bar per group in "What counts now" (Fig. 1): a direction and a relative size, never a health value.

```
# offline, Python
y = energy > mean energy of this participant
for fold in GroupKFold(5, groups=participant):
    fit impute -> scale -> LogisticRegression(L2)
    report AUROC, balanced accuracy
export -> StateModel.mlmodel + model_params.json

# on the phone
if no heart rate in the last 30 min: return prior(hour)
z = w . standardize(x17) + c              # log-odds
parts = group(w_j * (x_j - mu_j) / s_j)   # sum = z
return sigmoid(z), parts
```

**Fallback.** A second logistic regression uses the 3 time inputs only. The app uses it when there is no heart rate in the last 30 minutes or when the usual values are not ready yet (the first week). It is also the baseline our model must beat.

**Final training.** After the evaluation of Section IV, the final model is trained once on all three waves (53,139 answers).

### C. From Python to the iPhone With Core ML

Training happens in Python, but the model runs in Swift on the phone.

**Converting the model.** The scikit-learn pipeline (median filling, standardisation, logistic regression) is converted with **coremltools** into `StateModel.mlmodel`: 17 inputs, a missing value passed as NaN, and one probability out. On 100 rows of D-1, half with unknown values, Core ML and scikit-learn give the same probabilities (largest difference about 1e-16). A small JSON file (`model_params.json`) gives the app the order of the inputs, the time-only model and what the explanations need.

**Computing the same inputs.** The hard part is the 17 inputs: Swift must compute exactly what Python computed from the raw watch samples, or the model silently receives wrong values. We use **golden tests**: Python generates 10 synthetic watch histories (a weekend, a night, less than 7 days of history, a watch removed for an hour, an unknown night...) with the expected inputs and probability, and a Swift test must find the same values within 1e-6. The personal layer, the song-title normalisation and the LLM prompt are checked the same way, with test cases shared by Python, Swift and TypeScript, and a test checks that the explanation parts add up to the log-odds within 1e-12.

**On the phone.** At each tap, the app reads the last 14 days of heart rate and steps from HealthKit in memory, computes the inputs and runs Core ML on the CPU. On an iPhone 16 with real watch data, one estimate takes 0.13 to 0.15 s. Raw samples are never stored and never sent.

### D. Knowing Your Songs: MuSe, Embeddings and a Language Model

Every imported song gets an energy and a positivity score between 0 and 1, in this order:

1. **MuSe.** The app looks for the song in the MuSe table shipped inside the app, by Spotify ID, then by normalised title and first artist (lower case, no accents, "feat." and "Remastered 2011" removed).
2. **Two estimates for the other songs, averaged.**
   - **Neighbours, on the phone.** Apple's NaturalLanguage framework [18] turns "title — artists — genre" into a sentence vector of 512 numbers. The app finds the MuSe songs with the most similar vectors (cosine similarity), the 5 nearest for energy and the 10 nearest for positivity, and takes their weighted mean.
   - **Language model, in the cloud.** Titles and artists go to our Cloudflare Worker in batches of 50, which asks **Claude Haiku 5.5** (Anthropic) for the two scores. The prompt describes each scale as a percentile among a broad mix of songs and gives 48 reference songs from MuSe with their scores. Under each song, it adds up to three MuSe songs of the same artist with their public scores, as worked examples (few-shot prompting). Structured output makes the answer always valid JSON.

   The song's score is the mean of the two estimates.
3. **Neutral.** If the Worker fails or a pair is invalid, the song gets 0.5 and 0.5, and the queue only uses it when nothing better is available. Once a day, the neutral songs are sent again; a failure loses no score.

```
for t in tracks without score:
    m = muse.byId(t.id) or muse.byTitleArtist(norm(t))
    if m: save(t, m.energy, m.positivity, "MuSe")
for batch in chunks(missing, 50):          # titles, artists
    llm = POST worker/score {batch, sameArtistExamples}
    knn = kNN(NLEmbedding("title - artists - genre"))
    save(batch, mean(llm, knn) or 0.5, "Estimated")
```

Each song is scored once and the score is kept on the phone. On the 2,045-song library of Section II-C, the first scoring took 158 s, in the background. The Worker accepts only titles and artists (at most 50 songs a request), checks the user's Spotify token against the five allowed accounts, keeps the API key secret and limits each user to 50 requests a day. The language model only sees titles, artists and public MuSe scores, so its scores are estimates (Section IV-E); the Library tab shows whether each score comes from MuSe or is estimated.

### E. From a Number to a Queue

The queue follows the **iso principle** of music therapy [7]: start with music that matches the current state, then move step by step toward the target. We call `g` the energy goal of the moment (Table I) and `e0` the start point, between 0 and 1. The model's numbers vary little (90% of them between 0.32 and 0.58), so `e0` is the **rank** of the current estimate among the person's own estimates of the last 14 days (calmest 0, most activated 1); once the app has learned the person, `e0` is the personal estimate (Section III-F).

- **Length.** 5 songs when `e0` is far from `g` (more than 0.3 apart), otherwise 3.
- **Three ways to move.** The targets go from `e0` to `g` in one of three ways (Fig. 5): *gradual* (the first one or two songs aim at `e0`, the next targets are spread evenly up to `g`), *half-way at once* from the second song, or *stay longer* at the current level before moving. The last target is exactly the goal, and a queue never moves away from it: a Wind-down queue never ends more energetic than it starts, and a Wake-up queue never gets calmer. The bandit of Section III-F chooses the way.
- **Choosing each song.** For each target, the library song with the lowest cost: the distance to the target energy, +0.2 for a rather negative song (positivity below 0.5) in Stress or Low energy, +0.3 if the artist is already in the queue, and what the person did with this song in this moment: a like -0.10, a song heard to the end -0.05, a skip +0.15, fading over 14 days and capped at ±0.3 (provisional values, chosen without data). Songs played in the last 72 hours, and songs skipped twice in the same moment, are left out. Estimated songs get no penalty: any fixed penalty we tried left almost only MuSe songs in the queues.
- **Suggestions.** If no library song is within 0.15 of a target, the app may add at most 2 MuSe songs by an artist or in a genre of the library, after checking with Spotify that the ID is that song.
- **Two skips.** After two skips in a row, the rest of the queue is planned again from the energy of the last song heard in full, once per queue.
- **The reason.** The player's sentence is built from fixed parts: the time of day, a short or long night, a heart rate higher or lower than usual, *"your answers show more energy than usual"* once the app has learned it, then the plan. When Apple Intelligence is ready, its on-device model (Foundation Models [19]) rephrases it; a filter keeps the new text only if it is one line of at most 140 characters, with no number and no banned word, otherwise the fixed sentence stays. A test goes through every possible sentence and checks that none contains an emotion or a medical word.
- **The suggested moment ("For you").** Home may highlight one moment, from what the watch detects and never from the clock: Wake-up within 2 hours of the measured wake-up; Stress when the stress is in the person's own top 30% and the pleasantness is not high; Wind-down after 14 hours awake with an energy below 0.6; Low energy with an energy below 0.4. An unknown value, or an energy the app is not confident about (Section III-F), triggers nothing. The user always chooses.

<p align="center">
  <img src="docs/figures/queue-shapes.svg" width="440" alt="Three ways a Stress queue can move from 0.75 to 0.3">
</p>

*Fig. 5. The three ways a Stress queue can move from an energy of 0.75 to its goal of 0.3, among which the bandit chooses. Numbers: mean reward of each way in the pilot (7 queues each, Section IV-H).*

```
buildQueue(moment, state):
    g = goal[moment]; e0 = state.energy
    n = 5 if |e0 - g| > 0.3 else 3
    way = bandit.choose(moment, context(state))
    for e in targets(way, e0, g, n):
        c = argmin cost(song, e)       # energy, positivity, history, repeats
        if |energy(c) - e| > 0.15 and fillers < 2:
            c = museSuggestion(e)      # checked on Spotify
        queue.add(c)
    return queue, rephrase(explain(state, plan))
```

### F. Learning You: The Personal Layer and the Queue Bandit

The watch model works from the first day without asking anything, but it is weak (Section IV-B), and more inputs or bigger models barely change it. On EmoPhone, about a third of what the shared model leaves unexplained belongs to the person who answers (Fig. 6, left): a model trained on other people cannot know what is usual for *this* person. So Harmony learns it on the phone, in two loops, with no server.

<p align="center">
  <img src="docs/figures/m5-icc.svg" width="380" alt="Share of the variance that belongs to the person">
  <img src="docs/figures/m5-shrinkage.svg" width="380" alt="Personal intercepts against the number of answers">
</p>

*Fig. 6. Why learn the person, and why a prior (EmoPhone waves D-1 and D-2, 191 participant-waves, 30,329 labelled answers). Left: share of the variance that belongs to the person (intraclass correlation of a random-intercept model fitted on top of the shared model; σ: spread of the person effect, in log-odds). Right: the personal energy intercepts against their number of labelled answers, and the spread these estimates can reach after n answers: with few answers, an estimate is pulled toward 0, the shared model.*

**The questions.** At most twice a day, at a random time in two windows the user chooses, a notification asks *"Quick check: energy right now?"*: Low, Medium, High or Not now, from the lock screen or the watch. Home also opens a sheet with a 7-step energy scale, the last answer marked, and two optional questions, pleasantness and stress. Ignoring a question changes nothing (no answer is never read as "low"), and the questions can be turned off. Answers stay 30 days on the phone.

**Loop 1: the personal layer (on-device online learning).** An answer is labelled 1 if it is above the mean of the person's answers of the previous 14 days (at least 5 of them), 0 otherwise. The phone fits one number, an offset `b` added to the log-odds `z` of the watch model:

```
p_personal = sigmoid(z + b)

b = argmax over b of   log N(b; 0, tau^2)
                     + sum_i  w_i * log P(label_i | sigmoid(z_i + b))
w_i = exp(-age_i / T),   T = 2 days,   tau = 2
```

`b` goes up when the person's answers are more often above their usual than the watch model expects, and down otherwise. It is the maximum a posteriori estimate of a small Bayesian logistic model: the Gaussian prior keeps `b` near 0 while there are few answers, as the person effects measured on EmoPhone do (Fig. 6, right), and the weights forget old answers (an answer counts half after about 1.4 days), so the layer follows changes in the person's life and drifts back to the watch model when the answers stop (Fig. 7). With no answer, `b = 0`: day 1 is the shared model. Five Newton steps on a few dozen answers solve it, with no server and no background training. From five labelled answers, the queue starts from the personal estimate and the player says *"your answers show more energy than usual"*.

The same layer, with its own offset, learns **pleasantness** (prior spread 1.32, the spread of the person effect measured on EmoPhone) and **stress**. For stress, no model built from other people beats the time of day (Section IV-D), so the person's own stress answers carry it; the stress answer is never shown back.

<p align="center">
  <img src="docs/figures/example.svg" width="560" alt="Made-up user: the personal estimate against the watch model over three weeks">
</p>

*Fig. 7. The personal layer at work on a made-up user, computed with the code of the app (an illustration, not real data). Top: chance of being above the usual, from the shared watch model and from the personal estimate. Bottom: the answers, two a day; the first five have no label yet. The estimate learns, drifts back to the shared model while no answer comes (grey band), then learns again.*

**Knowing when it is unsure.** The curvature of the objective at `b` (a Laplace approximation) gives the variance `v` of the offset: large with few or contradictory answers, small with many consistent ones. The app shrinks the probability toward 0.5 accordingly, and trusts the estimate only when it stays far enough from 0.5:

```
p_tilde = sigmoid( logit(p) / sqrt(1 + pi * v / 8) )
trust the estimate if |p_tilde - 0.5| >= 0.1524
```

The threshold 0.1524 was set by split-conformal calibration [17] to keep 60% of the answers. When the app is not confident, the "For you" suggestion ignores the energy.

**What the user sees.** The About screen shows what Harmony learned over the last 14 days: at each answer, the estimate of the watch alone and the one with the answers, and a sentence from the offset (Fig. 8). The curve appears at the sixth answer, the first that can be compared with the usual. Settings → "Your week" gives the queues of the last seven days by moment, the "Did it fit?" answers and skips per day, sleep with its gaps (an unknown night is a gap, never 0), the energy over the day, and how often Harmony matched the person's last answers ("Harmony matched 14 of your last 21 answers").

<p align="center">
  <img src="docs/blog/learned.png" width="374" alt="The Your answers card with the learned curve">
</p>

*Fig. 8. The "Your answers" card of the About screen, in demo mode (made-up answers). Grey: watch only; green: with your answers. Each mark is one answer: up, above the usual; down, below; ring, not compared yet.*

**Loop 2: the queue bandit (reinforcement learning).** A queue can move toward its goal in three ways (Fig. 5). After each queue, the reward is 1 for "Did it fit?" Yes and 0 for Nope; with no answer, 1 minus the share of songs skipped before 30 s; plus 0.2 per like, at most 1. For each moment and way, a Bayesian linear regression predicts the reward from the context `x = [1, energy, pleasantness, stress]`, with prior `N(0, I)` and noise variance 0.01. Before each queue, **linear Thompson sampling** [15], [16] draws coefficients from each posterior and plays the way with the highest predicted reward; with probability 0.45 it draws a way at random instead, so each way keeps at least a 15% chance and the bandit never stops exploring. The chosen probability is logged for a fair comparison afterwards, and the state model is never trained on "Did it fit?".

```
on answer a (one of 7 steps, or Low/Medium/High):
    label = a > mean(answers of the last 14 days)   if >= 5 answers
    save(a, z = shared log-odds now, label)
b = MAP offset                       # 5 Newton steps
p = sigmoid(z + b);  v = 1 / Hessian
after a queue:
    r = 1 if Yes, 0 if Nope, else 1 - share of skips  (+0.2 per like, at most 1)
    add (context x, r) to the posterior of its way
next queue: with prob. 0.45 a uniform way, else
    way = argmax_k  x . beta_k,   beta_k ~ N(m_k, A_k^-1)
```

**Shadow and active mode.** One switch decides whether the loops change the queues (active) or are only computed and saved (shadow, always with the gradual way). The pilot was planned in shadow mode with two questions a day; on the evening of November 26, its fourth day, we switched it to active mode with four a day, for the pilot only (Section IV-H).

---

## IV. Evaluation & Analysis

### A. How We Test

- **Whole people are kept apart.** The model is always tested on people it has never seen, with a 5-fold `GroupKFold` grouped by participant; a random split would put answers of the same person in training and test and flatter the results.
- **Three levels of test.** Cross-validation on waves D-1 and D-2 (31,301 answers, 191 participant-waves); then **one single test on wave D-3** (21,838 answers, 106 participants), run once after the code was frozen; then one test of the final model on UC Irvine, without retraining.
- **A baseline to beat.** Every result is compared with a model that only knows the time of day.
- **Metrics.** The **AUROC** is the probability that a random "more activated" moment gets a higher score than a random "less activated" one: 0.5 is a coin flip, 1 is perfect. The **balanced accuracy** is the mean of the correct rates on the two classes. The **expected calibration error** says how far the predicted probabilities are from the observed shares.
- **The personal layer** is evaluated in time order: each answer is predicted from earlier answers only.
- **Rules written first.** For the experiments of Section IV-G, the success criterion and every setting were written down before any result.

### B. Results of the State Model

<p align="center">
  <img src="docs/figures/eval.svg" width="560" alt="AUROC of four sets of inputs in cross-validation and on wave D-3">
</p>

*Fig. 9. Shared state model on people kept apart: cross-validation on waves D-1 and D-2 (mean ± s.d. over 5 folds) and one test on the held-out wave D-3.*

**Table V - State Model Evaluation (people never seen in training)**

| **Test and inputs** | **AUROC** | **Balanced accuracy** |
|---|---|---|
| *Waves D-1 + D-2, 5 folds by participant (31,301 answers)* | | |
| Time of day only | 0.534 ± 0.014 | 0.507 |
| Time + heart rate | 0.554 ± 0.012 | 0.513 |
| Time + heart rate + steps + sleep (13 inputs) | 0.563 ± 0.008 | 0.538 |
| **+ raw heart rate and steps (17 inputs, final)** | **0.572 ± 0.018** | **0.545** |
| *Wave D-3, held out and tested once (21,838 answers)* | | |
| Time of day only | 0.534 | 0.511 |
| Time + heart rate | 0.570 | 0.537 |
| Time + heart rate + steps + sleep (13 inputs) | 0.576 | 0.541 |
| **+ raw heart rate and steps (17 inputs, final)** | **0.597** | **0.556** |
| *UC Irvine, final model tested once (3,949 answers)* | 0.496 | |

- **The model beats the time of day**: 0.572 against 0.534 in cross-validation, 0.597 against 0.534 on the wave it never saw. Each group of inputs adds a little, in the same direction in both tests, though each step is of the order of the spread between folds.
- **The level is that of the literature.** The best EmoPhone benchmark models reach about 0.58 for arousal on unseen people, with thousands of phone and watch features [3]; we reach it with 17 inputs that an Apple Watch can provide.
- **It does not transfer.** On UC Irvine (other students, devices and mood scale), the model is at chance (0.496), and a model trained on UC Irvine gets 0.528 on D-3: each model only works on its own data.
- **Stress is barely predictable** from other people (0.54 on D-1, no better than the time of day), so the app uses the shared stress model only, ranked among the person's own values, to mark the Stress moment.

**Which inputs matter.** On wave D-1 alone (92 participants, 10,259 answers), the heart rate does most of the work: added to the time of day, it lifts the AUROC from 0.532 to 0.577, while sleep and steps add nothing on this wave (Fig. 10). One heart-rate reading every 5 minutes, as the Apple Watch may give, keeps 0.575. The best published result on this wave is 0.576, with thousands of phone and watch inputs and a slightly different label [3].

<p align="center">
  <img src="docs/figures/wave1-inputs.svg" width="560" alt="AUROC on wave D-1 for each set of inputs and model">
</p>

*Fig. 10. Which inputs matter, on EmoPhone wave D-1 (5 folds of people kept apart). Each row adds or changes inputs; our 17-input model in blue. Dashed line: best published result on this wave (0.576).*

This is the ceiling of a model that only knows other people, and the reason why Harmony learns each person (Sections III-F and IV-D).

### C. What the Model Looks At

For a logistic regression on standardised inputs, the weights are the explanation: a weight of +0.13 means that one standard deviation more on this input raises the log-odds of "more activated than usual" by 0.13. Table VI gives the largest weights of the final energy model; Fig. 11 shows them next to those of the pleasantness and stress models.

**Table VI - Largest Weights of the Final Energy Model**

| **Input** | **Weight** | **Meaning** |
|---|---|---|
| Heart rate, last 30 min (raw) | +0.21 | a high heart rate points to "more activated" |
| Heart rate, last 30 min vs. usual | -0.19 | strongly linked to the raw value: read the two together |
| Heart rate, last 15 min vs. usual | +0.13 | a heart rate above usual right now points to "more activated" |
| Sleep unknown | +0.11 | see the warning below |
| Steps, last 30 and 60 min (raw) | +0.06, +0.05 | moving points to "more activated" |
| Time of day (sine, cosine) | -0.06, +0.06 | together: lowest around 08:00, highest around 20:00 |
| Steps, last 15 min vs. usual | +0.06 | moving more than usual points to "more activated" |
| Heart rate vs. usual for this time of day | +0.04 | |
| Heart rate, last 60 min vs. usual | +0.03 | |
| Hours since waking up | +0.03 | |
| Steps, last 30 and 60 min vs. usual | -0.02, -0.03 | linked to the raw steps: read them together |
| Last night's sleep vs. usual | +0.02 | |

All weights are small: the model is cautious, which is expected with noisy labels. The weekend and the raw heart rate of the last 60 minutes weigh almost nothing (0.01 or less). Inputs that measure almost the same thing share their weight, sometimes with opposite signs, so they must be read together. One warning: "sleep unknown" has one of the largest weights, but it mostly reflects a habit of EmoPhone participants, who did not wear the Fitbit on about a third of the nights. It is not a signal from the body, and Apple Watch users who wear their watch at night will rarely have it.

**Energy and stress do not weigh the same things.** For energy, the heart rate of the last 30 minutes weighs most; for stress, the weekend and the time of day. With the other inputs at their mean, the energy estimate is lowest around 08:00 (0.39) and highest around 20:00 (0.47), and stress peaks around 15:00 (Fig. 11, bottom). The heart rate moves energy much more than stress: from 50 to 130 bpm, the energy estimate goes from 0.31 to 0.65, the stress one only from 0.46 to 0.56 (Fig. 12).

<p align="center">
  <img src="docs/figures/e1-importances.svg" width="720" alt="Standardized weights of the energy, pleasantness and stress models">
  <br>
  <img src="docs/figures/e1-hour.svg" width="720" alt="Chance of being above one's usual over a weekday">
</p>

*Fig. 11. What the shared model weighs, read from the weights shipped in the app. Top: standardised weights of the energy, pleasantness and stress models (change of the log-odds for one standard deviation of the input). Bottom: chance of being above one's usual over a weekday, other inputs at their mean, for the watch model and the clock-only model. EmoPhone answers cover about 10:00 to 23:00; the night part of the curves is the model's extension.*

<p align="center">
  <img src="docs/figures/e1-hr.svg" width="460" alt="Chance of being above one's usual against the recent heart rate">
</p>

*Fig. 12. Chance of being above one's usual against the heart rate of the last 30 and 60 minutes, at 15:00 on a weekday, other inputs at their mean.*

### D. Learning You, Replayed on EmoPhone

How fast does the personal layer learn? We replayed EmoPhone in time order, as the app would live it: two answers a day drawn among each student's real answers (three seeds, 24,166 labelled predictions), each predicted from the earlier ones only. The forgetting time (2 days) and the prior (standard deviation 2) were chosen by nested cross-validation on people kept apart.

<p align="center">
  <img src="docs/figures/learning.svg" width="720" alt="AUROC by days of use: shared model against the personal layer">
</p>

*Fig. 13. Learning you, replayed on EmoPhone in time order. (a) AUROC by days of use, shared model against the personal layer with 1, 2 or 4 answers a day. (b) Whole period at 2 answers a day: with the app's 3-level question, with a finer 7-step answer, and with a clock-only shared model.*

**Table VII - AUROC by Days of Use (replay, pooled over people)**

| **Days of use** | **1-3** | **4-7** | **8-14** | **15+** |
|---|---|---|---|---|
| Shared watch model | 0.511 | 0.534 | 0.516 | 0.507 |
| Personal layer, 1 answer a day | – | 0.637 | 0.760 | 0.769 |
| **Personal layer, 2 answers a day** | **0.511** | **0.736** | **0.820** | **0.810** |
| Personal layer, 4 answers a day | 0.694 | 0.784 | 0.831 | 0.833 |

- **The answers make the difference.** At two answers a day, days 1 to 3 equal the shared model (a label needs 5 earlier answers). Then the personal estimate reaches 0.736 on days 4 to 7 against 0.534, and about 0.82 from day 8 against 0.52; over the whole period, 0.514 to 0.797.
- **What these numbers do not say.** They come from EmoPhone students paid to answer about seven times a day, not from our users. The AUROC pools all people: within one person the gain is smaller (0.560 to 0.596 in an earlier replay). A finer 7-step answer gives a harder label and a smaller gain (0.544 to 0.657). And the same layer on a clock-only model also reaches 0.797 (Fig. 13b): the watch makes day 1 better than chance, the answers make the estimate personal.
- **When the answers stop, the app falls back to the watch.** The offset forgets on purpose. In an earlier research simulation, the personal AUROC falls from 0.693 on the day of the last answer to 0.554 a week later, the level of the shared model (0.546, Fig. 14).

<p align="center">
  <img src="docs/figures/stop.svg" width="520" alt="Personal AUROC by days since the last answer">
</p>

*Fig. 14. When the answers stop: AUROC of the personal estimate by days since the last answer, against the shared model (research simulation on EmoPhone, earlier model, 7-step answers, two a day).*

**Stress needs the person's own answers.** No estimate built from other people predicts a person's stress answers (AUROC 0.50 to 0.57 after day 4), but an offset learned from the person's own stress answers does: 0.73 on days 4 to 7 and 0.78 on days 8 to 14; on wave D-3, **0.775 against 0.560** (Fig. 15, left).

**The probabilities can be read as probabilities.** When the model says 0.6, about 60% of those moments are above the usual: the expected calibration error is 0.012 for the shared model and for the personal layer (Fig. 15, right).

<p align="center">
  <img src="docs/figures/m2-stress.svg" width="380" alt="Stress AUROC by days of use for four candidates">
  <img src="docs/figures/m7-reliability.svg" width="380" alt="Calibration of the shared model and of the personal layer">
</p>

*Fig. 15. Left: predicting a person's stress answers, by days of use (waves D-1 and D-2, people kept apart, each answer predicted from the past only). Only an offset learned from the person's own stress answers (c) predicts them; the shared stress rank (a), the personal pleasantness (b) and pleasantness with energy (d) stay near chance. Right: share of answers above the usual against the predicted probability, in 10 bins (dot size: number of answers), for the shared model out of fold (a) and the personal layer in the replay (b); dotted: perfect calibration.*

**Knowing when it is unsure.** Keeping the 60% of estimates the app is most confident about raises the AUROC to **0.828**, against 0.776 on all answers (wave D-3: 0.805 against 0.749; Fig. 16, left).

**The queue bandit.** The pace a user likes cannot be replayed from EmoPhone, so we tested the bandit in a made-up world in which the best way depends on the context. After 500 queues, the contextual bandit's regret (the reward lost against always choosing the best way) is 49.8, against 55.8 for the same bandit without context: **11% less** (Fig. 16, right). This shows that the method works, not that it suits real users; the pilot gives a first look (Section IV-H).

<p align="center">
  <img src="docs/figures/m7-coverage.svg" width="380" alt="AUROC on the answers kept, by share of answers kept">
  <img src="docs/figures/r1-regret.svg" width="380" alt="Cumulative regret of the two bandits in a made-up world">
</p>

*Fig. 16. Left: AUROC on the answers kept against the share kept, when the app keeps only its most confident estimates (waves D-1 and D-2, pooled); the app keeps 60%, the share chosen by split-conformal calibration in all 5 folds. Right: cumulative regret over 500 queues in a made-up world where the best way depends on the context (mean of 200 runs, 95% band); grey, the earlier bandit without context; blue, linear Thompson sampling with the context, the one in the app. An illustration, not data from users.*

### E. How Good Are the Song Scores

To check the language model, we gave it 2,000 MuSe songs with only the title and the artist, and compared its scores with the hidden MuSe scores. Before the first check, we wrote down a rule: for each score, a Spearman correlation of at least 0.4 and a mean error in percentiles below 0.25 (the error of a constant 0.5 is 0.25).

**Table VIII - Song Scores vs. MuSe on 2,000 Songs**

| **Trial** | **Energy: Spearman / error** | **Positivity: Spearman / error** |
|---|---|---|
| Claude Haiku 4.5, simple prompt | 0.277 / 0.275 | 0.336 / 0.263 |
| Claude Haiku 5.5, prompt describing the scales | 0.279 / 0.273 | 0.324 / 0.266 |
| Claude Haiku 5.5, + 48 reference songs | 0.258 / 0.280 | 0.316 / 0.267 |
| Same, + up to 3 MuSe songs of the same artist (A3) | 0.313 / 0.251 | 0.375 / 0.231 |
| Mean of the language model and the MuSe neighbours (E3) | 0.346 / 0.227 | 0.392 / 0.222 |
| **Mean of the language model with A3 and the MuSe neighbours (used in the app)** | **0.368 / 0.221** | **0.423 / 0.213** |

The first three rows, the first check, do not pass the rule. Better prompts fixed the scale of the scores (their spread went from 0.13-0.17 to about 0.23, closer to MuSe's 0.29) but not the ranking. Part of the problem is MuSe itself: 65% of its songs have three tags or fewer, and the agreement grows with the number of tags (up to 0.39 for energy and 0.44 for positivity on songs with 4 to 9 tags). The check measures the noise of MuSe as much as the error of the model. We still used the language model for songs missing from MuSe, because without it almost 90% of a real library would get the neutral score: a team decision, not a validated result.

Two additions then raised the agreement on the same 2,000 songs, each with its rule written before the run (Section IV-G; the errors of the last three rows are on a different scale from the first three, which used percentiles):

- **Neighbours (E3).** The sentence vectors of Section III-D find the most similar of the 86,269 MuSe songs left after setting aside the 3,000 songs used to tune and test them. The mean of their estimate and the language model's beats the language model alone (Fig. 17).
- **Same-artist examples (A3).** The Worker also sends up to three public MuSe songs of the same artist with their scores, so the language model can place the song next to known ones.

Together they reach **0.368 for energy and 0.423 for positivity**. Both gains come mostly from songs whose artist has other songs in MuSe (1,669 of the 2,000); for the others they are small or absent, and how many of a real library's songs have such an artist is not measured. The energy score still misses the 0.4 of the first rule, but each addition beat the version before it, which was its own rule.

<p align="center">
  <img src="docs/figures/e3-embeddings.svg" width="720" alt="Predicted against MuSe scores for the language model, the MuSe neighbours and their mean">
</p>

*Fig. 17. Song scores predicted for 2,000 MuSe songs given without their scores, against MuSe: the language model alone, the MuSe neighbours found by sentence vectors on the phone, and their mean (E3). ρ: Spearman correlation; MAE: mean absolute error.*

### F. The App on a Real iPhone

- **Speed.** On an iPhone 16 with a library of 2,459 songs, the queue is on screen 0.28 to 0.37 s after the tap (median 0.34 s over 12 queues; our requirement is under 2 s); one state estimate takes 0.13 to 0.15 s, and a queue that also computes a fresh estimate took 0.54 s in one measure (Fig. 18). 2,045 songs are imported in 14.3 s (requirement: under 60 s).
- **Effort.** Music starts two taps after opening the app.
- **When something is missing.** Without recent heart rate, the queue uses the time of day and Home shows "Watch not synced"; without network or the Spotify app, the app says what happens in one sentence and does not crash.
- **Tests.** On December 3, all **649 automated tests** pass: 370 Swift tests in 72 suites, 202 Python tests and 77 Worker tests. Besides the golden tests of Section III-C, they cover the 60% rule, every queue rule (for example, a Wind-down queue never ends more energetic than it starts), the bandit's floor, the Worker limits, data deletion (all tables are empty afterwards) and the banned words in every text.

<p align="center">
  <img src="docs/figures/latency.svg" width="520" alt="Time from the tap to the queue on an iPhone 16">
</p>

*Fig. 18. Time from the tap to the queue on screen, on the iPhone 16 (bars: median or single measure; whiskers: range), against our 2 s requirement.*

### G. Pre-Registered Experiments

From November 30 to December 1, we ran ten experiments to improve the AI: seven on the estimate (M2 to M8), two on the song scores (E3, A3) and one on the bandit (R1). For each, the success criterion and every setting were written in the project log **before** any result. The simulation is that of Section IV-D (waves D-1 and D-2, five folds of whole participants, three seeds, two answers a day, the 3-level answer); wave D-3 was opened once, only for a candidate that had already passed, and reported without deciding. A track that fails keeps its figure and its result, and does not change the app. Six changed the app, four did not (Table IX).

**Table IX - Pre-Registered Experiments (waves D-1 and D-2, people kept apart)**

| **Track** | **What we tried** | **Rule written first** | **Result** | **Decision** |
|---|---|---|---|---|
| M2 | Personal stress model from one's own stress answers | AUROC +0.05 on days 4-14 in 4 of 5 folds | +0.14 to +0.32 in 5 of 5 folds (D-3: 0.775 vs 0.560) | Kept, with an optional stress question |
| M7 | Knowing when the estimate is unsure (posterior variance) | AUROC on kept answers +0.02 | 0.828 on the 60% kept vs 0.776 on all (D-3: 0.805 vs 0.749) | Kept |
| M5 | Prior spread learned by a random-intercept model | no loss (mean ≥ -0.005) | person = 27-35% of the variance; pleasantness -0.001, energy -0.006 | Kept for pleasantness (1.32); energy stays at 2 |
| R1 | Contextual bandit (linear Thompson sampling), in a made-up world | regret not higher | 49.8 vs 55.8 after 500 queues | Kept |
| E3 | Sentence-embedding neighbours on the phone | better than the language model alone | Spearman 0.346 / 0.392 vs 0.258 / 0.316 | Kept |
| A3 | Same-artist examples in the prompt | better than without | 0.313 / 0.375 alone, 0.368 / 0.423 with E3 | Kept |
| M3 | Extra short-lived term for the last answer | +0.01 in 4 of 5 folds | weight 0 chosen in 5 of 5 folds; gain 0.000 | Dropped |
| M4 | Minute-by-minute heart rate and steps (MLP, fixed filters) | +0.01 in 4 of 5 folds, then D-3 | 0.534 and 0.567 vs 0.572 for the 17 inputs | Dropped; D-3 stays closed |
| M6 | Ordinal layer on the 7 levels | +0.01 on days 4-7 in 4 of 5 folds | -0.016 to +0.029, gain in 3 of 5 folds | Dropped |
| M8 | Core ML model retrained on the phone by gradient steps | +0.01 in 4 of 5 folds | -0.05 to -0.10 in 5 of 5 folds | Dropped |

**What changed in the app.** The optional stress question in the check-in sheet, with its own offset (M2; never asked in the notification, never shown back); the confidence test of Section III-F (M7); the measured prior for pleasantness (M5); the contextual bandit (R1, shown to help only in a made-up world, so the 15% floor per way stays); and the neighbours and same-artist examples for the song scores (E3, A3).

**What did not, and why** (Fig. 19).

- **Training on the phone with Core ML (M8).** Core ML updates a whole layer with small gradient steps; with 20 steps and no prior, the bias barely moves and the weights overfit fewer than 28 answers. The offset, solved by Newton steps with a prior, stays. The Core ML model only runs in shadow, from a Debug button, and nothing else reads it.
- **Ordinal layer (M6).** It starts better with few answers and falls behind later, gaining in only 3 of 5 folds on the 7 levels. On the 3-level answers of the app it gains in all five, but that was not the rule; it is left as a new test to write down first.
- **Recent state (M3).** The offset forgets in about two days, so it already weighs the last answers; a second term counts them twice.
- **Minute-by-minute heart rate (M4).** The sequence does not beat the 17 inputs, but it shows where the signal is: the last five minutes before the answer weigh most (Fig. 20). The Apple Watch measures heart rate only every 4 to 5 minutes, though, so most of those minutes would be unknown in the app.

<p align="center">
  <img src="docs/figures/m8-sgd.svg" width="380" alt="Core ML training on the phone against the current offset">
  <img src="docs/figures/m6-ordinal.svg" width="380" alt="Ordinal against binary layer by number of earlier answers">
  <br>
  <img src="docs/figures/m3-recent.svg" width="380" alt="Gain of the recent-state term">
  <img src="docs/figures/m4-folds.svg" width="380" alt="Minute-by-minute heart rate against the current model, by fold">
</p>

*Fig. 19. The four tracks we dropped (waves D-1 and D-2, people kept apart). Top left: a Core ML model retrained on the phone stays below the current offset at every period (M8). Top right: the ordinal layer on the 7 levels starts better with few answers and falls behind later (M6). Bottom left: nested selection gives the recent-answer term a weight of 0, and every fixed weight loses (M3). Bottom right: minute-by-minute heart rate against the 17-input model, fold by fold (M4).*

<p align="center">
  <img src="docs/figures/m4-minutes.svg" width="520" alt="AUROC drop when one 5-minute block is shuffled">
</p>

*Fig. 20. Where the signal is in the hour before an answer: AUROC drop of the fixed-filter model of M4 when the heart rate and steps of one 5-minute block are shuffled across answers (5 folds pooled, 22,729 answers with a recent heart rate).*

### H. The Pilot: Ten Days of Real Life

*November 23 to December 2, 2026 (ten days); protocol written before any analysis; one participant.*

One participant, a team member, used the app with an iPhone, an Apple Watch and a personal Spotify account. The pilot was planned for one week from November 26; the participant started three days early, on November 23, and kept going until the export on December 2, so the pilot lasted ten days, all analysed. A dated amendment, made on November 26 (day 4) before any analysis, switched both learning loops to active mode with four questions a day, for the pilot only, so that the app could learn during the pilot; a second one let the build with the pre-registered changes be installed on day 9, as an update over the pilot app. On day 10 the phone exported one anonymous file, with no song name, health value or date: for each queue, its context, way of moving, start point and feedback; for each energy answer, the shared and personal estimates computed just before it. Table X gives the measures set in advance, with 95% intervals from 2,000 bootstrap resamples of the days (`ml/pilot_analysis.py`; figures by `ml/pilot_figures.py`).

**Table X - Pilot Results (one participant, 95% intervals, days resampled)**

| **Measure** | **Value** |
|---|---|
| Queues (days with a queue) | 21 (10 of 10) |
| Songs skipped before 30 s, of the 80 skipped or finished | 0.20 [0.12, 0.28] |
| "Did it fit?" answered; "Yes" | 21 of 21; 0.71 [0.53, 0.89] |
| Queues with a MuSe suggestion | 0 of 21 |
| Nights with known sleep; hours with a heart rate | 9 of 10; 217 of 220 |
| Queues from the time of day only | 0 of 21 |
| Questions sent: answered / ignored / declined | 41: 33 / 8 / 0 |
| Energy answers; with a label (above the usual) | 33; 28 (12) |
| AUROC, shared vs personal, days 1-3 (4 labelled answers) | 1.00 vs 0.75 |
| AUROC, shared vs personal, days 4-7 (12) | 0.72 [0.44, 1.00] vs 0.81 [0.40, 1.00] |
| AUROC, shared vs personal, whole pilot (28) | 0.58 [0.41, 0.80] vs 0.76 [0.61, 0.88] |
| Personal minus shared, whole pilot | +0.18 [-0.03, 0.38] |
| Mean reward: gradual / half-way / stay longer (queues) | 0.60 / 0.77 / 0.89 (7 / 7 / 7) |

<p align="center">
  <img src="docs/figures/pilot-m1.svg" width="380" alt="Pilot AUROC of the shared model and the personal layer by days of use">
  <img src="docs/figures/pilot-week.svg" width="380" alt="Pilot skip rate and Did it fit answers over the pilot">
</p>

*Fig. 21. The pilot. Left: AUROC of the shared model and of the personal layer for the energy answers, each predicted from the earlier ones only, by days of use; dashed, the replay of Section IV-D (EmoPhone, two answers a day); n: labelled answers. Right: songs skipped before 30 s and "Yes" to "Did it fit?" over the pilot. Bars: 95% intervals (days resampled).*

**Harmony learned the participant.** Over the ten days the shared model reached an AUROC of 0.58, its level offline, and the personal estimate **0.76: +0.18**, the gain the replay predicts (days 4-7: 0.72 against 0.81, close to the 0.736 of the replay). With one participant and 28 labelled answers, the interval of the difference, from -0.03 to 0.38, is wide and still touches zero: probably a real gain, not yet a proven one. Pleasantness was not measured, since the export keeps the energy answers only.

**Used every day, and most queues fit.** The 21 queues came on all 10 days, one to four a day, and covered the four moments. "Did it fit?" was answered for every queue: **15 of the 21 got a "Yes"** (71%). Of the 80 songs skipped or played to the end, 16 were skipped before 30 s, and 18 songs got a like. No queue needed a MuSe suggestion: the library was enough. The watch data and the questions worked every day (Fig. 22, left): sleep was known for 9 of the 10 nights and a heart rate for 217 of the 220 hours, so no queue fell back to the time of day; of the 41 questions sent, 33 were answered, 8 were ignored and none was declined. With no comparison queue, these numbers say how well Harmony's queues suited this one participant, not whether they beat another way of choosing songs.

**Pace.** Staying longer at the current level earned the highest mean reward (0.89), then half-way (0.77) and gradual (0.60), with 7 queues each: a first sign of this user's preferred pace, but the intervals overlap widely (Fig. 22, right), too few queues to rank the ways. Queues that started from the personal estimate got a higher reward than those that started from the person's rank (0.83 against 0.64), but they all came after the switch to active mode on day 4 and the others before it, so this comparison stays exploratory.

<p align="center">
  <img src="docs/figures/pilot-watch.svg" width="420" alt="Pilot watch data over the ten days">
  <img src="docs/figures/pilot-strategies.svg" width="340" alt="Pilot mean reward of each way of moving a queue">
</p>

*Fig. 22. Left: watch data over the ten days; sleep was known for 9 of 10 nights and a heart rate for 217 of 220 hours, so no queue had to fall back to the time of day. Right: mean reward of the queues of each way, with 95% intervals (days resampled); S1: gradual, S2: half-way at once, S3: stay longer.*

**Deviations.** The pilot lasted ten days instead of seven, and the mid-pilot point was not held; both are written down in the protocol (Section 10.8).

### I. Limitations

- **One participant.** The pilot has one participant, a team member, for ten days, and no comparison queue: it shows that the system works on a real user, not that it beats another way of choosing songs.
- **Replayed, not lived.** Most gains are measured on EmoPhone students or MuSe songs, not on Apple Watch users. The replayed AUROC pools all people; within one person the gain is smaller (0.560 to 0.596 in an earlier replay).
- **Shared model.** An AUROC of 0.57 to 0.60 matches the best published result but is low in absolute terms, and it does not transfer to UC Irvine. Unknown sleep has a large weight: it reflects EmoPhone participants not wearing the watch at night.
- **Song scores.** The estimates agree only moderately with MuSe, and their gains come mostly from artists MuSe knows.

---

## V. Related Work

### A. Existing Studies and Products

**Table XI - Comparison With Related Products (from their public pages)**

| **Solution** | **Body signals?** | **User's own songs?** | **Notes** |
|---|---|---|---|
| Endel [11] | Yes: heart rate, time, weather | No: generates its own sounds | Paid; iOS, Android, Watch |
| Spotify daylist [12] | No: habits and time of day | Yes, through history | Updated several times a day |
| Spotify Prompted Playlists [14] | No: typed prompt and history | Yes, through history | Premium, US and Canada, beta |
| **Harmony** | **Yes: heart rate, steps, sleep, time** | **Yes: the saved library** | **Learns each user on the phone** |

- **EmoPhone benchmark** [3]: gives our training data and our evaluation method (features from the minutes before each answer, labels relative to each person, tests on unseen people). Its best models reach an AUROC of about 0.58 for arousal.
- **UC Irvine dataset** [4]: Samsung watch, Oura ring and daily mood of students around the 2020 lockdown; our second test set.
- **WatchAnxiety** [9]: predicts a yes/no anxiety state from smartwatch heart rate with transfer learning, with 60.4% balanced accuracy: shared models stay modest.
- **GLOBEM** [8]: a multi-year benchmark of student phone and Fitbit data, where deep models (1D-CNN, LSTM, Transformer) did not beat hand-made features and all methods dropped when tested on another year.
- **Context-aware music recommenders** [10]: a systematic review of 100 papers finds that body signals are little studied, partly because suitable datasets are lacking.
- **Iso principle** [7]: a controlled experiment on mood after a sad film clip supports this principle of music therapy, which our queue follows.
- **Endel** [11] adapts generated soundscapes to heart rate, time and weather: it uses the body, but not the user's own songs. **Spotify** personalises from the listening history, the time of day [12] or a typed prompt [14]: it plays the user's music, but ignores the body. We found no product that combines body signals with the user's own library.
- **Algorithms**: Thompson sampling [15] and its linear contextual form [16] for the queue bandit; split-conformal calibration [17] for the confidence threshold.
- **MuSe** [6]: gives our song scores, the reference songs of the prompt and the neighbours of the sentence vectors.

### B. Tools and Libraries

All our code is on GitHub: <https://github.com/SkaosDev/Harmony>. The data are never in the repository, only the scripts and aggregate results.

| **Tool** | **What we use it for** |
|---|---|
| Python 3.12, pandas, NumPy | Reading EmoPhone, UC Irvine and MuSe, building the 17 inputs, simulating the personal layer and the bandit |
| matplotlib | The charts of this blog and of the final paper |
| scikit-learn 1.5.2 | Logistic regression, gradient-boosted trees, MLP, `GroupKFold`, AUROC and balanced accuracy |
| coremltools 8.3, Core ML | Converting the model and running it on the iPhone |
| Swift 6, SwiftUI, Swift Charts, SwiftData | The iPhone app, its charts and its local storage |
| HealthKit | Apple Watch heart rate, steps and sleep (heart-rate variability is only used in the explanation) |
| NaturalLanguage (Apple) [18] | 512-number sentence vectors of songs, computed on the phone |
| Foundation Models (Apple Intelligence) [19] | On-device rephrasing of the player's reason and the week summary |
| Spotify Web API, Spotify iOS SDK 5.0.1 | The user's library and playback |
| Cloudflare Workers, Workers KV (TypeScript) | The proxy that holds the LLM key, checks the user and counts requests |
| Anthropic API, Claude Haiku 5.5 | Song scores; the Message Batches API for the offline checks |
| Xcode 27.2, XcodeBuildMCP | Building, testing, simulator screenshots |
| iPhone 16 (iOS 27.2), Apple Watch Series 9 | The test device and the pilot |
| GitHub | Code, pull requests reviewed by another member, this blog |
| Claude Code (Anthropic) | AI coding assistant used during development |

---

## VI. Conclusion: Discussion

Can a cheap wrist sensor tell how activated a person feels, well enough to choose music? From other people's data, only a little: with 17 inputs and a logistic regression, the shared model beats the time of day on people and on a wave it has never seen (AUROC 0.57 to 0.60), at the level of the best published models, but it does not transfer to another population.

**Our main lesson is that learning the person matters more than a bigger model.** Gradient boosting, neural networks, ensembles, minute-by-minute heart rate and retraining on the phone all stayed at the level of a simple linear model on a personal baseline. What moved the result was a single offset per person, learned from one-tap answers: from 0.52 to 0.82 AUROC in a week of replay, and +0.18 on a real user. The design follows: the watch gives a reasonable first day, and the answers, skips and likes make Harmony personal. Everything runs on the iPhone, and golden tests make sure that Swift computes the same inputs, probabilities and offsets as Python. Song scores come mostly from estimates whose agreement with MuSe is moderate; the app shows where each score comes from.

**The second lesson is about method.** Writing each success criterion before the run is what let us drop four ideas we liked (more detail from the watch, more structure in the answer, a second use of the last answer, training on the phone with Core ML) and keep six that worked. The failures all point the same way: the person's own answers carry the information, and a simple offset with a prior uses them well.

The pilot, with both loops on, checked this on a real Apple Watch user for ten days (Section IV-H). Its answers to our three open questions:

- *Does the personal layer learn as fast with a real user as in simulation?* It seems so, but it is not proven: with 28 labelled answers, the personal estimate reached 0.76 against 0.58 for the shared model over the ten days, close to the replay, and the interval of the difference still touches zero.
- *How often are songs skipped, and how often does a queue fit?* 16 of the 80 songs that were skipped or finished were skipped within 30 s, and 15 of the 21 queues fit; with no comparison queue, these numbers describe this participant's ten days, not a gain over another way of choosing songs.
- *Which way of moving does the bandit favour?* None for sure: 21 queues, 7 for each way, are too few to rank the three ways, even if staying longer scored highest (0.89).

**As a team**, our first difficulty was that only one of us had a Mac, which an iPhone app requires. Clément therefore wrote the app, while Cyprien, Lucas and Riad built the model, the datasets and the screens and reviewed every text (Table XII). To make the two halves meet, Python writes golden files that the Swift tests must reproduce to 10⁻⁶; this caught several silent mismatches in the inputs. The screens were drawn once in a shared design canvas and copied exactly, which avoided long debates about details. A second difficulty came from outside: Spotify removed the audio features of its Web API and limits development mode to five accounts, so we built the song scores from MuSe, embeddings and a language model, and could only run a one-person pilot. A third was the data: EmoPhone gives Korean students wearing a Fitbit, not Apple Watch users, which is why so much of this work is replay and why every test keeps whole participants apart. Finally, a single participant gave only 21 queues and 28 labelled answers, too few to rank the three paces or to prove the personal gain. With more time, we would start the pilot earlier, with the five accounts Spotify allows and a comparison queue, so that the personal layer is measured on real users and not only replayed.

**Table XII - Who Did What**

| **Member** | **Main tasks** |
|---|---|
| Clément | iPhone app in Swift: data model, Spotify, Apple Health, state estimate, personal layer and bandit on the phone, song scores, queue, screens, check-ins, tests; Cloudflare Worker; conversion of the model to Core ML; pre-registered experiments; pilot tools; repository, documents, Apple and Spotify accounts. |
| Cyprien | AI model: comparison of the EmoPhone waves, MuSe table and title normalisation, training and evaluation of the state model (held-out people, held-out wave, UC Irvine). Review of every text of the app. Pilot participant. |
| Lucas | AI model: input features in Python (personal baselines, heart rate, sleep estimate). App design: screens in the design canvas. |
| Riad | AI model: time-of-day baseline and comparison of inputs. App design: screens in the design canvas (check-in), demo screenshots. |

---

## References

[1] Y. Whan-woo, "Sleep market in Korea reaches W3 tril. says report," *The Korea Times*, Apr. 10, 2024. [Online]. Available: <https://www.koreatimes.co.kr/www/biz/2024/04/126_372435.html>

[2] K. V. Jespersen, V. Pando-Naude, J. Koenig, P. Jennum, and P. Vuust, "Listening to music for insomnia in adults," *Cochrane Database Syst. Rev.*, no. 8, Art. no. CD010459, 2022, doi: 10.1002/14651858.CD010459.pub3.

[3] P. Zhang, M. Park, S. Kang *et al.*, "EmoPhone: A multi-wave dataset for in-the-wild mobile and wearable affect sensing," arXiv:2609.16581, 2026. Data: Harvard Dataverse, doi: 10.7910/DVN/QGRVU8.

[4] S. Labbaf *et al.*, "Physiological and emotional assessment of college students using wearable and mobile devices during the 2020 COVID-19 lockdown: An intensive, longitudinal dataset," *Data in Brief*, vol. 54, Art. no. 110228, 2024, doi: 10.1016/j.dib.2024.110228. Data: Dryad, doi: 10.7280/D1WH6T.

[5] Spotify for Developers, "Introducing some changes to our Web API," Nov. 27, 2024. [Online]. Available: <https://developer.spotify.com/blog/2024-11-27-changes-to-the-web-api>

[6] C. Akiki and M. Burghardt, "MuSe: The Musical Sentiment Dataset," *J. Open Humanit. Data*, vol. 7, 2021, doi: 10.5334/johd.33.

[7] K. Starcke, J. Mayr, and R. von Georgi, "Emotion modulation through music after sadness induction—the iso principle in a controlled experimental study," *Int. J. Environ. Res. Public Health*, vol. 18, no. 23, Art. no. 12486, 2021.

[8] X. Xu *et al.*, "GLOBEM dataset: Multi-year datasets for longitudinal human behavior modeling generalization," in *Proc. NeurIPS Datasets and Benchmarks Track*, 2022, arXiv:2211.02733.

[9] M. S. Ahmed *et al.*, "WatchAnxiety: a transfer learning approach for state anxiety prediction from smartwatch data," arXiv:2509.13725, 2025.

[10] Á. Lozano Murciego, D. M. Jiménez-Bravo, A. Valera Román, J. F. De Paz Santana, and M. N. Moreno-García, "Context-aware recommender systems in the music domain: a systematic literature review," *Electronics*, vol. 10, no. 13, Art. no. 1555, 2021.

[11] Endel, "Endel: personalized soundscapes." [Online]. Available: <https://endel.io/> (accessed Oct. 20, 2026).

[12] "Spotify launches ever-changing 'Daylist' playlist that adapts to users' moods," *Music Business Worldwide*, 2023. [Online]. Available: <https://musicbusinessworldwide.com/spotify-launches-ever-changing-daylist-playlist-that-adapts-to-users-moods>

[13] Spotify for Developers, "Web API changes, February 2026" and "February 2026 dev mode changes: migration guide." [Online]. Available: <https://developer.spotify.com/documentation/web-api/references/changes/february-2026> (accessed Nov. 4, 2026).

[14] "Spotify brings AI-powered Prompted Playlists to the U.S. and Canada," *TechCrunch*, Jan. 22, 2026. [Online]. Available: <https://techcrunch.com/2026/01/22/spotify-brings-ai-powered-prompted-playlists-to-the-u-s-and-canada/>

[15] D. J. Russo, B. Van Roy, A. Kazerouni, I. Osband, and Z. Wen, "A tutorial on Thompson sampling," *Found. Trends Mach. Learn.*, vol. 11, no. 1, pp. 1-96, 2018.

[16] S. Agrawal and N. Goyal, "Thompson sampling for contextual bandits with linear payoffs," in *Proc. 30th Int. Conf. Mach. Learn. (ICML)*, 2013, pp. 127-135.

[17] A. N. Angelopoulos and S. Bates, "A gentle introduction to conformal prediction and distribution-free uncertainty quantification," arXiv:2107.07511, 2021.

[18] Apple, "NLEmbedding," Natural Language framework documentation. [Online]. Available: <https://developer.apple.com/documentation/naturallanguage/nlembedding>

[19] Apple, "Foundation Models," framework documentation. [Online]. Available: <https://developer.apple.com/documentation/foundationmodels>

---

## Progress Log

- **October 29, 2026.** Full access to the EmoPhone dataset granted by its authors.
- **November 10.** The three EmoPhone waves explored; on each wave, time + heart rate beats the time of day.
- **Mid-November.** Spotify sign-in, library import and Apple Watch reading work on a real iPhone; demo mode with synthetic data.
- **November 20.** First model with 13 inputs: cross-validation on D-1 + D-2, single test on D-3; model trained on the three waves and converted to Core ML.
- **November 22.** UC Irvine tested: the EmoPhone model is kept. The model runs in the app, and the golden tests pass on the iPhone.
- **November 23.** Song scores (MuSe, then Claude Haiku 5.5 through the Cloudflare Worker), queue, player and all screens working on an iPhone 16. Personal layer and queue bandit designed and simulated. Pilot protocol written. The pilot starts on the participant's phone, in shadow mode.
- **November 25.** The 17-input model passes the two criteria written down before the results (0.572 in cross-validation, 0.597 on wave D-3) and replaces the 13-input one in the app. The personal layer, the one-tap questions, the queue bandit and the start from the person's rank are built in the app and checked against Python. Blog in progress submitted.
- **November 26.** On the pilot's fourth evening, both learning loops are switched to active mode, with four questions a day for the pilot only.
- **November 30 to December 1.** Ten pre-registered experiments, each with its rule written first (Section IV-G). Kept: the stress question, knowing when the estimate is unsure, a measured prior for pleasantness, a bandit that sees the context, and the sentence-embedding neighbours and same-artist examples for the song scores. New screens: "What counts now", the queue's plan in the player, "Your week", and the stress question in the check-in sheet.
- **December 2.** The pilot ends after ten days: the watch data and the questions worked every day, 15 of 21 queues fit, and the personal estimate is ahead of the shared one (0.76 against 0.58), but not yet by a proven margin (Section IV-H).
- **December 3.** Final paper (IEEE format, 17 pages); all 649 automated tests pass; slides for the December 4 presentation, oral script and video linked at the top of this blog.
- **December 8.** Final version of this blog, aligned with the final paper.
