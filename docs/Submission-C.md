# Harmony: Your Own Music at the Right Moment

*On-device learning from Apple Watch signals and your Spotify library*

**ROYER, Clément** · **VANDEN ABEELE, Cyprien** · **MISKULIN, Lucas** · **MEKIDECHE, Riad**  
Dept. Computer Science, Hanyang University, Seoul, S. Korea

Group G02 "FireStarter" — Repository: <https://github.com/SkaosDev/Harmony>

*Submissions C and D, Dec. 4, 2026: architecture design, implementation and use cases (Sections V–VI), with Sections I–IV revised, the evaluation (VII) and the discussion (VIII). Markdown version of `Submission-C.pdf`, generated from `main.tex`.*

**Abstract —** Waking up, a stressful hour, the afternoon dip and falling asleep are moments when the right music helps, but nobody wants to search for it then. **Harmony** is an iPhone app that plays a short queue from the user's own **Spotify** library, planned to lead from the person's current state to the goal of the moment. It rests on three AI blocks that run on the phone. (1) An interpretable model, trained on 53,139 moments from 282 Korean students (EmoPhone), reads **Apple Watch** heart rate, steps and sleep against the person's own two-week baseline; on a held-out wave of people it reaches an AUROC of 0.60, the level of the best published work. (2) A model trained on other people cannot know *you*, so a **Bayesian online layer** learns each user from one-tap check-ins, and a **contextual Thompson-sampling bandit** learns the pace of the queue from skips, likes and feedback. Replayed in time order, the energy estimate rises from 0.52 to 0.82 AUROC within a week. (3) Every song gets an energy and a positivity score from the MuSe dataset, **on-device sentence embeddings** and a few-shot **language model**. In a ten-day pilot with a real user, the personal layer gained +0.18 AUROC over the shared model, 71 % of the queues fit the moment, and a queue is ready 0.34 s after the tap. Health data never leave the phone.

**Index Terms —** music recommendation, wearable sensing, on-device learning, Bayesian personalization, Thompson sampling, sentence embeddings, Core ML

## Role Assignments

Table I gives the roles. The group has no leader: every member develops, every pull request is reviewed by another member, and decisions are taken together each week. Clément owns the team's only Mac, which an iPhone app requires, so Clément writes the app in Swift while the other members work on the AI model and the design.

**Table I — Role Assignments**

| **Role** | **Name** | **Task description** |
|---|---|---|
| User | Cyprien | Uses the app every day with Spotify and an Apple Watch during the pilot; reports bugs. The others use demo mode. |
| Customer | Cyprien | Checks each feature against the needs (Section I-B); reviews every text and screen; approves demos; decides trade-offs. |
| Software developer | Clément | Builds the iPhone app in Swift (Spotify, Apple Health, state estimate, self-learning, queue, screens, tests); repository and documents. |
| Software developer | Cyprien | Builds the AI model: datasets, song-score table, training and evaluation of the state model. |
| Software developers | Lucas, Riad | Work on parts of the AI model and design the screens of the app. |

## I. Introduction

### A. Motivation

Poor sleep and stress are common in Korea: average sleep is 30 minutes below the OECD average, only 41 % of Koreans are satisfied with their sleep, and stress is the first cause of disturbed sleep [1]. Music is a simple aid: a Cochrane review of 13 randomised trials (1,007 adults) found that listening to music improves sleep quality [2]. This is evidence about music in general; Harmony makes no health claim.

Yet streaming apps ignore the listener's body, and the moments when music helps most are the moments when nobody wants to browse playlists. Our users, the four of us included, are students and young workers who listen on their phone, wear a smartwatch and want the music they already like, in one tap.

### B. Problem Statement (User Needs)

Given the time of day and the person's body signals, compared with their own usual values, which songs from their library should play, and in which order, to lead them through the moment? Table II lists the four moments.

**Table II — Target Situations**

| **Situation** | **Typical moment** | **Goal of the music** |
|---|---|---|
| Wake-up | Morning, after sleep | Gently more energetic |
| Stress | Any time of day | Calmer |
| Low energy | Afternoon slump | More energetic |
| Wind-down | Evening, night | Calm and sleepy |

- **N1. No effort:** one tap starts suitable music.
- **N2. My own music:** songs come from the user's library, never from generated audio.
- **N3. Fit to my body and my day:** history and time of day alone ignore how the person is doing.
- **N4. Control of my data:** heart rate and sleep are sensitive; the user sees what is read and can delete it.

### C. Existing Solutions

Table III compares the closest products, from their public pages. **Endel** reacts to the body but generates its own audio [3]; **Spotify** personalises from history and context, with no wearable [4], [5]. A review of 100 papers finds body signals rarely used in music recommenders, partly for lack of datasets [6]. We found no product that combines body signals with the user's own library.

**Table III — Comparison With Related Software**

| **Solution** | **Body signals?** | **User's own songs?** | **Notes** |
|---|---|---|---|
| Endel [3] | Yes: heart rate, time, weather | No: generates its own sounds | Paid; iOS, Android, Watch |
| Spotify daylist [4] | No: habits and time of day | Yes, through history | Updated several times a day |
| Spotify Prompted Playlists [5] | No: typed prompt and history | Yes, through history | Premium, US and Canada, beta |
| **Harmony** | **Yes: heart rate, steps, sleep, time** | **Yes: the saved library** | **Learns each user on the phone** |

### D. Proposed Solution

![Fig. 1](figures/overview.svg)

*Fig. 1. How Harmony works. Everything in the green box runs on the iPhone; only song titles and artists go to the cloud. Dashed: what Harmony learns from the user.*

Harmony answers with three AI blocks and a planner (Fig. 1).

**① Reading your body.** A model trained on EmoPhone [9] (282 Korean students who wore a Fitbit for a month and answered short mood questions several times a day) estimates whether the person is *more or less energetic than their own usual*, from the time of day and the heart rate, steps and sleep compared with the last 14 days. It never names an emotion.

**② Learning you.** A model trained on other people cannot know what is usual for *you*: the best published models on EmoPhone stay near an AUROC of 0.58. On EmoPhone, the person alone accounts for about a third of the variance that the shared model leaves unexplained (Fig. 2). Harmony therefore learns on the phone, in two loops. One-tap check-ins (“energy right now?”) train a Bayesian personal layer on top of the shared model; skips, likes and “Did it fit?” train a bandit that chooses the pace of the queue.

![Fig. 2](figures/m5-icc.svg)

*Fig. 2. How much of the answers belongs to the person, on EmoPhone waves 1–2 (191 participant-waves, 30,329 labelled answers): intraclass correlation of a random-intercept model fitted on top of the shared model, on the latent scale. $\sigma$: spread of the person effect, in log-odds.*

**③ Knowing your songs.** Spotify removed its audio features for new apps in 2024 [7], so every song gets an energy and a positivity score from MuSe [8], a public set of 90,408 songs, or, for the songs MuSe lacks, from on-device sentence embeddings and a language model (LLM).

**Queue engine.** It plans 3 to 5 target energies from where the person is to the goal of the moment, following the *iso principle* of music therapy [10]: start at the listener's level, then move step by step. It picks one library song per step.

**Contributions.**

- A watch-based estimate on a **personal baseline**, as good as the best published model on EmoPhone (0.60 AUROC on a held-out wave), small enough to explain exactly and to run in 0.14 s on the phone.
- **On-device personalisation**: a Bayesian offset learned from one-tap answers (0.52 → 0.82 AUROC after a week of replay), a personal stress model, and a contextual Thompson-sampling bandit for the shape of the queue.
- **Hybrid song scoring** for libraries that Spotify no longer describes: MuSe, sentence-embedding neighbours on the phone and a few-shot LLM.
- A **privacy-first native app** with 649 automated tests, and a ten-day pilot with a real user: +0.18 AUROC from the personal layer, 71 % of queues fit.

## II. Requirements

Requirements keep their numbers from Submission A; “rev.” marks a change and “new” an addition. Table IV lists them with their priority, the module that implements them (Section V) and how each is verified: a use case (UC, Section VI), a measure or tests (Section VII). Every Must and Should requirement is implemented; FR14 is prepared through two interfaces.

**Table IV — Requirements, Priority, Module and Verification**

| **ID** | **Requirement** | **Priority** | **Module** | **Verified by** |
|---|---|---|---|---|
| FR1 | Sign in with Spotify (OAuth with PKCE); sign out at any time | Must | 5 | UC1 |
| FR2 | Import the saved songs, top tracks and recent plays | Must | 5 | UC1, UC6; 2,045 songs in 14.3 s |
| FR3 | Read heart rate, heart-rate variability, steps and sleep from Apple Health, one consent per signal | Must (rev.) | 4 | UC1, UC2; pilot: 217 of 220 hours |
| FR4 | Personal baseline: usual values over 7 to 14 days | Must | 3 | UC2; golden files (VII-A) |
| FR5 | Four one-tap situations; one marked “For you” from the detected state | Must | 1, 2 | UC2 |
| FR6 | An energy and a positivity score for every song | Must | 6 | UC6; Section VII-D |
| FR7 | Estimate whether the person is more or less energetic than usual | Must (rev.) | 3 | UC2, UC3; Section VII-B |
| FR8 | A queue of 3 to 5 songs from the current state to the goal | Must | 2 | UC2; queue tests |
| FR9 | Play the queue in Spotify, with a fallback to the Spotify app | Must | 5 | UC2 |
| FR10 | Record skips, likes and “Did it fit?”; learn the pace of the queue | Must (rev.) | 2, 3 | UC4; Section VII-C |
| FR11 | A one-line reason for each queue, and what counts in the estimate | Should | 2, 3 | UC2, UC3 |
| FR12 | Demo mode on recorded data, without a watch | Should | 1, 4, 5 | UC8 |
| FR13 | View, export and delete all stored data | Must | 7 | UC8 |
| FR14 | Other music services or watches through the same interfaces | Could | 4, 5 | prepared (two Swift protocols) |
| FR15 | Optional one-tap check-ins that tune the estimate to the person | Should (new) | 3 | UC5, UC7; Sections VII-C, VII-G |
| NFR1 | Health data and answers stay on the phone; only titles and artists reach the LLM | – | all | UC8; Worker tests |
| NFR2 | Tokens in the Keychain; no API key in the app; HTTPS only | – | 5, 8 | Worker tests |
| NFR3 | A queue within 2 s of the tap; 2,000 songs imported in under 60 s | – | 2, 5 | 0.28–0.37 s; 14.3 s (VII-F) |
| NFR4 | Unknown is never zero; the app works without watch data | – | 3, 4 | “60 % rule” tests |
| NFR5 | At most two taps from launch to music | – | 1 | UC2 |
| NFR6 | Spotify rules: cover art unaltered, logo, link | – | 1 | UC2 |
| NFR7 | No named emotion, no medical claim; the user can always stop or change the music | – | all | text tests (banned words) |
| NFR8 | Core logic covered by automated tests on recorded data | – | all | 649 tests (VII-A) |
| NFR9 | EmoPhone data stay on team computers, never in Git or in the app | – | 9 | `data/` git-ignored |

## III. Development Environment

### A. Choice of Software Development Platform

Harmony is a native **iOS app**: Apple Watch data are only readable on the iPhone, through **HealthKit**, and the **Spotify iOS SDK** plays music there. It is written in **Swift** with Xcode on the team's only Mac. The AI is built in **Python** on the other members' Windows computers; the trained model runs on the phone with **Core ML**, and the personal layer and the bandit learn there too, so no server ever stores health data (NFR1). The only cloud part is a **Cloudflare Worker**, a serverless function that keeps the LLM key out of the app; its free plan allows 100,000 requests a day [18]. Table V explains each choice.

**Table V — Tools and Language Choice**

| **Tool / language** | **Reason** |
|---|---|
| **Swift 6, SwiftUI, Swift Charts** | Apple's language for HealthKit and Core ML; screens and charts with little code. |
| **HealthKit** | Only access to Apple Watch data, with one consent per signal. |
| **Spotify Web API + iOS SDK** | Library import; playback in the Spotify app. |
| **SwiftData, Keychain** | Storage on the phone, no server; tokens kept encrypted. |
| **Core ML + coremltools** | Runs the trained model offline on the phone. |
| **NaturalLanguage** | 512-dimension sentence embeddings, computed on the phone [23]. |
| **Foundation Models** | Apple Intelligence's on-device language model rephrases the explanations [24]. |
| **Python, pandas, scikit-learn** | Datasets, training, evaluation on people kept apart, simulations. |
| **Claude Haiku 5.5 via Cloudflare Workers** | Scores the songs MuSe lacks; fast and cheap; the key stays in the Worker. |
| **Design canvas, GitHub, LaTeX** | Screens drawn once and reproduced exactly; a review for every pull request; IEEE documents. |

### B. Development Environment

Table VI gives the machines and versions. scikit-learn stays at 1.5, the latest version that coremltools 8 converts [16].

**Table VI — Development Environment**

| **Item** | **Version or resources** |
|---|---|
| Mac (app) | MacBook Air M3, 24 GB RAM; macOS 27.2 |
| Xcode, Swift | Xcode 27.2, Swift 6 language mode; tests on the iOS 26.5 simulator |
| App target | iOS 18.0 minimum (SwiftData, current HealthKit APIs) |
| iPhone, Apple Watch | iPhone 16 (iOS 27.2); Apple Watch Series 9 (watchOS 27.2) |
| Computer (data and AI) | Windows 11, 32 GB RAM |
| Python and libraries | Python 3.12; pandas, scikit-learn 1.5.2, coremltools 8.3 (conversion on the Mac) |
| Spotify iOS SDK | 5.0.1, through Swift Package Manager |
| Cloud | Cloudflare Workers (free plan), TypeScript, deployed with Wrangler |

### C. Cost Estimation

The team uses its own Macs, iPhones and watches, and the development tools are free (Table VII). One **Apple Developer Program** membership (US\$99 a year [13]) avoids apps that expire after 7 days [14]. **Spotify Premium** is required for playback and for the app owner in development mode [11], [15]. Scoring about 6,000 songs with the LLM at the batch price [19] costs under US\$1.

**Table VII — Cost Estimation (prices checked Nov. 4, 2026)**

| **Item** | **Cost** |
|---|---|
| Apple Developer Program (one for the team) | US\$99 per year |
| Spotify Premium, per account not yet subscribed | KRW 11,990 / month (KRW 6,600 student) |
| LLM song scores | under US\$1 in total |
| Claude Pro for development (4 members, 2 months) [17] | 4 × 2 × US\$20 = US\$160 |
| Cloudflare Workers (LLM proxy) | free plan |
| Hardware and software tools | already owned or free |

### D. Software in Use

- **MuSe** [8]: valence and arousal for 90,408 songs, built from Last.fm tags (CC BY 4.0); our song scores start from it.
- **EmoPhone and its benchmark** [9]: three waves (2020–2022) of Korean students, our training data, and its evaluation method (people or whole waves kept apart). Its best models reach an AUROC of about 0.58 for energy on unseen people, with thousands of phone and watch features.
- **WatchAnxiety** [12]: 60.4 % balanced accuracy from smartwatch heart rate; shared models stay modest.
- **Algorithms**: Thompson sampling [20] and its linear contextual form [21]; split-conformal calibration [22]; the iso principle [10].

**Gap.** Endel uses the body but not the user's songs; Spotify uses the songs but not the body. Shared models stay near 0.58 AUROC. Harmony combines body and library, gives each queue a goal and a reason, and learns each user on the phone.

### E. Task Distribution

The work done by each member is given in Table IX (Section V-M).

## IV. Specifications

This section gives the algorithm behind each group of requirements, with pseudo-code. Section V maps them onto the code.

### A. Spotify Connection and Library (FR1, FR2, FR9, NFR2, NFR6)

Sign-in uses OAuth with PKCE, made for apps that cannot keep a secret; tokens go to the Keychain. The import reads the saved songs page by page, plus top tracks and recent plays, merged by Spotify ID (the February 2026 Web API keeps these endpoints [11]). A queue is written into a private playlist, “Harmony”, and started in the Spotify app through App Remote; if App Remote cannot connect, the playlist opens in Spotify. The player shows the cover art unaltered, the Spotify logo and a link (NFR6).

### B. Watch Data and Personal Baseline (FR3, FR4, NFR4)

When the app comes to the front, it reads only the new HealthKit samples (Apple Health is unreadable while the phone is locked), turns them into hourly and nightly summaries, and drops the raw samples. The **personal baseline** is the mean and standard deviation of each signal per 3-hour block over the last 14 days, ready after 7 days: every input of the model is a deviation from *this person's* usual. Sleep comes from the Apple Watch only. A night counts only if heart-rate samples cover at least 60 % of the 21:00–12:00 window; otherwise its sleep is *unknown*, never zero (NFR4).

### C. ① Reading the Body: State Estimate (FR7, FR11, NFR7)

**Data and label.** EmoPhone gives 53,139 mood answers with the Fitbit data around them. An answer is labelled 1 when its arousal (energy) is above the person's own mean. Energy follows the day: on average, the answers sit 0.40 below the person's mean at 10:00 and 0.19 above it at 22:00–23:00 (Fig. 3).

![Fig. 3](figures/e2-rhythm.svg)

*Fig. 3. EmoPhone energy answers by hour, minus each participant's mean (waves 1–2, aggregates only). Hours with fewer than 10 participants are left out, not set to 0. Band: the middle half of the participants.*

![Fig. 4](figures/e1-importances.svg)

![Fig. 4](figures/e1-hour.svg)

*Fig. 4. What the shared model weighs, read from the weights shipped in the app. Top: standardised weights of the energy, pleasantness and stress models (change of the log-odds for one standard deviation of the input). Bottom: chance of being above one's usual over a weekday, other inputs at their mean, for the watch model and the clock-only model. EmoPhone answers cover about 10:00–23:00; the night part of the curves is the model's extension.*

**17 inputs.** Heart rate and steps over the 15, 30 and 60 minutes before the moment, as $z$-scores against the personal baseline; the heart rate against its 3-hour block; last night's sleep and the hours since waking; the time of day (sine and cosine) and the weekend; the raw heart rate and log steps of the last 30 and 60 minutes. EmoPhone has no measured sleep, so for training we estimate it as watches do: the longest period of at least 2 hours between 21:00 and 12:00 with the watch worn, no steps and a heart rate in the person's lowest 30 % (34 % of nights stay unknown).

**Model.** An interpretable linear model: an L2-regularised logistic regression on median-imputed, standardised inputs, $p = \sigma(\mathbf{w}^\top\mathbf{x} + c)$. We chose it after a benchmark (Table X): gradient-boosted trees, neural networks, ensembles and stacking did not beat it, and only a linear model lets the app show exactly why it decided. It is converted to Core ML and runs in 0.14 s. Models of the same form estimate pleasantness and stress, ranked among the person's own values, for the “For you” mark. Without a heart rate in the last 30 minutes, a time-of-day model takes over.

**Exact attributions.** The log-odds split exactly into one term per input, $w_j (x_j - \mu_j)/s_j$. The app sums them into five groups (time of day, heart rate, steps, sleep, your answers) and draws one bar per group in “What counts now” (UC3): a direction and a relative size, never a health value (NFR7).

```text
# offline, Python
y = arousal > mean arousal of this participant
for fold in GroupKFold(5, groups=participant):
  fit impute -> scale -> LogisticRegression(L2)
  report AUROC, balanced accuracy
export -> StateModel.mlmodel + model_params.json
# on the phone
if no heart rate in last 30 min: return prior(hour)
z = w . standardize(x17) + c       # log-odds
parts = group(w_j * (x_j - mu_j) / s_j)   # sum = z
return sigmoid(z), parts
```

**What it learned.** The inputs are standardised, so each weight is the change of the log-odds for one standard deviation of its input (Fig. 4, top). For energy, the heart rate of the last 30 minutes weighs most, in beats per minute (+0.21) and against the person's usual (−0.19); for stress, the weekend and the time of day weigh most. With the other inputs at their mean, the energy estimate is lowest around 08:00 (0.39) and highest around 20:00 (0.47), and stress peaks around 15:00 (Fig. 4, bottom). The heart rate moves energy much more than stress: from 50 to 130 bpm, the energy estimate goes from 0.31 to 0.65, the stress one only from 0.46 to 0.56 (Fig. 5).

![Fig. 5](figures/e1-hr.svg)

*Fig. 5. Chance of being above one's usual against the heart rate of the last 30 and 60 minutes, at 15:00 on a weekday, other inputs at their mean.*

### D. ② Learning You (FR10, FR15)

**Check-ins.** If the user agrees, the app asks at most twice a day, in two time windows the user sets, “Quick check: energy right now?” (Low, Medium, High or Not now), answered from the lock screen or the watch; ignoring it changes nothing. Home also opens a sheet with a 7-step energy scale and two optional questions, pleasantness and stress (UC5). An answer is labelled “above the usual” when it is above the mean of the person's answers of the previous 14 days (at least 5 of them).

**Bayesian personal layer.** The phone learns one number per person, an offset $b$ added to the log-odds $z$ of the shared model: $p = \sigma(z + b)$. Its maximum a posteriori estimate is

$$
\begin{aligned}
\hat b = \arg\max_b \Big[&\log \mathcal{N}(b; 0, \tau^2)\\
&+ \textstyle\sum_i w_i \log \mathrm{Bern}\big(y_i \mid \sigma(z_i + b)\big)\Big],
\end{aligned}
$$

where $w_i = e^{-a_i/T}$, $a_i$ is the age of answer $i$ in days, $T = 2$ days (recent answers weigh more) and $\tau = 2$; five Newton steps solve it. With no answer $b = 0$, so day one is the shared model; when the answers stop, $b$ drifts back to 0 (Fig. 6). From five labelled answers, queues start from $\sigma(z + b)$. The prior keeps a few answers from swinging the estimate: with little evidence, $\hat b$ stays near 0 and moves away only as answers add up, as the person effects measured on EmoPhone do (Fig. 7). The same layer, with its own offset, learns pleasantness ($\tau = 1.32$, the spread of the person effect measured on EmoPhone) and stress. For stress, no model built from other people beats the time of day, so the person's own answers carry it.

![Fig. 6](figures/example.svg)

*Fig. 6. The personal layer at work on a made-up user, computed with the code of the app. Top: chance of being above the usual, from the shared watch model and from the personal estimate. Bottom: the answers, two a day; the first five have no label yet. The estimate learns, drifts back to the shared model while no answer comes (grey band), then learns again.*

![Fig. 7](figures/m5-shrinkage.svg)

*Fig. 7. Why a prior. Dots: personal energy intercepts of EmoPhone participants (posterior modes of the random-intercept model of Fig. 2) against their number of labelled answers. Curve: the spread these estimates can reach after $n$ answers (normal approximation), up to $\pm\sigma$; with few answers, an estimate is pulled toward 0, the shared model.*

**Uncertainty gating.** The Laplace approximation gives the posterior variance $v$ of $b$. The app moderates $p$ by $v$, $\tilde p = \sigma\big(\mathrm{logit} p / \sqrt{1 + \pi v / 8}\big)$, and trusts the estimate only when $|\tilde p - \frac12| \ge 0.1524$, a threshold set by split-conformal calibration [22] to keep 60 % of the answers. When it is not confident, “For you” ignores the energy.

**Queue bandit.** A queue can move toward its goal in three ways (Fig. 8): gradually, half-way at once, or after staying longer at the current level. For each way and situation, a Bayesian linear regression predicts the reward from the context $\mathbf{x} = [1, \text{energy}, \text{pleasantness}, \text{stress}]$, with prior $\mathcal{N}(\mathbf{0}, I)$ and noise variance 0.01. Before each queue, linear Thompson sampling [21] draws coefficients from each posterior and plays the way with the highest predicted reward; with probability 0.45 it draws a way uniformly instead, so each way keeps a probability of at least 0.15 and the bandit never stops exploring.

```text
on answer a (one of 7 steps, or Low/Medium/High):
  label = a > mean(answers of last 14 days) if >= 5
  save(a, z = shared log-odds now, label)
b = MAP offset (Eq. 1)          # 5 Newton steps
p = sigmoid(z + b); v = 1 / Hessian
after a queue:
  r = Yes 1, Nope 0, else 1 - share of skips
      (+0.2 per like, at most 1)
  add (context x, r) to the posterior of its way
next queue: with prob. 0.45 a uniform way, else
  way = argmax_k  x . beta_k,  beta_k ~ N(m_k, A_k^-1)
```

![Fig. 8](figures/queue-shapes.svg)

*Fig. 8. The three ways a Stress queue can move from an energy of 0.75 to its goal of 0.3, among which the bandit chooses. Numbers: mean reward of each way in the pilot (7 queues each, Section VII-G).*

### E. ③ Knowing the Songs (FR6)

**MuSe first.** The app ships an SQLite table of 89,269 MuSe songs, rescaled to 0–1, and matches each song by Spotify ID, then by normalised title and first artist (lower case, no accents, no “feat.”).

**Two estimates for the rest, averaged.** (i) On the phone, Apple's sentence-embedding model turns “title — artists — genre” into a 512-dimension vector; the $k$ nearest MuSe songs by cosine similarity ($k = 5$ for energy, 10 for positivity) give a weighted mean. (ii) In the cloud, batches of 50 titles and artists go to the Worker, which prompts the LLM with up to three MuSe songs of the same artist and their scores as worked examples (few-shot prompting). An invalid answer gives the neutral 0.5, and neutral songs are sent again once a day.

```text
for t in tracks without score:
  m = muse.byId(t.id) or muse.byTitleArtist(norm(t))
  if m: save(t, m.energy, m.positivity, "MuSe")
for batch in chunks(missing, 50):     # titles, artists
  llm = POST worker/score {batch, sameArtistAnchors}
  knn = kNN(NLEmbedding("title - artists - genre"))
  save(batch, mean(llm, knn) or 0.5, "Estimated")
```

### F. Queue Planner (FR5, FR8, FR11, NFR3, NFR5)

**“For you”.** Home marks one situation from the detected state, never the clock: Wake-up within 2 hours of the measured wake-up; Stress when the stress is in the person's top 30 % and the pleasantness is not high; Wind-down after 14 hours awake with an energy below 0.6; Low energy below 0.4. An unknown value, or an energy the app is not confident about, triggers nothing.

**Targets.** Each situation has a goal energy: 0.7 for Wake-up and Low energy, 0.3 for Stress, 0.2 for Wind-down. The queue has 5 songs if the start is more than 0.3 from the goal, else 3, shaped by the way the bandit chose (Fig. 8). A queue never moves away from its goal: Wind-down never ends more energetic.

**Cost-based track selection.** For each target, the app takes the library song of lowest cost: the distance to the target energy, a preference for positive songs in Stress and Low energy, and the person's history in this situation (a like −0.10, a song heard to the end −0.05, a skip +0.15, fading over 14 days, at most ±0.3). It avoids repeating an artist, songs of the last 72 hours and songs skipped twice. When no song is within 0.15 of the target, at most two MuSe songs of a shared artist or genre fill the gap, after a check on Spotify. After two skips in a row, the rest of the queue is planned again from the last song heard in full.

**Reason.** A one-line reason is built from fixed sentence parts (“Evening: medium songs first, then a little calmer”). When Apple Intelligence is ready, its on-device model rephrases it; a filter keeps the new text only if it is one line of at most 140 characters, with no number and no banned word, else the fixed sentence stays.

```text
buildQueue(situation, state):
  g = goal[situation]; e0 = state.energy
  n = 5 if |e0 - g| > 0.3 else 3
  way = bandit.choose(situation, context(state))
  for e in targets(way, e0, g, n):
    c = argmin cost(song, e)     # energy, positivity,
                                 # history, repeats
    if |energy(c) - e| > 0.15 and fillers < 2:
      c = museSuggestion(e)      # checked on Spotify
    queue.add(c)
  return queue, rephrase(explain(state, plan))
```

### G. Feedback, Data Control, Security and Demo Mode (FR10, FR12–FR14, NFR1, NFR2, NFR8, NFR9)

A song left before 30 s is a skip; “+” saves it to the Spotify library; “Did it fit?” closes the queue. “My data” shows the 10 tables, exports them as JSON and deletes everything after a confirmation; answers are kept 30 days. The Worker accepts only titles and artists (at most 50 songs), checks the user's Spotify token against the five allowed accounts and allows 50 requests per user per day. The core logic never calls Spotify or Apple Health directly: it sees two Swift protocols, `MusicProvider` and `HealthProvider`, each with a real and a demo implementation, which gives demo mode, tests and room for other services (FR14). EmoPhone stays in the git-ignored `data/` folder (NFR9).

## V. Architecture Design and Implementation

### A. Overall Architecture

Fig. 9 shows the nine modules, their main classes and how they use each other. Three design choices shape it.

- **On-device by design.** Every module that touches health data runs on the iPhone. The only server, the Cloudflare Worker, receives song titles and artists, nothing else.
- **Interfaces at the edges.** The core sees Spotify and Apple Health only through two protocols, each with a real and a demo version: demo mode, tests and other services come for free.
- **Train offline, learn online.** The shared model is trained once on the team computers and shipped in the app; the personal layer and the bandit keep learning on the phone. Golden files written by Python check that both sides compute the same numbers.

![Fig. 9](figures/architecture.svg)

*Fig. 9. Overall architecture. Each box is a module: number of its subsection, folder, what it does and main classes. Grey boxes are outside services; arrows show which module uses or sends data to which, with what passes along them. ①–③: the AI blocks of Fig. 1. The dashed box runs offline: it trains the model and builds the tables shipped in the app.*

### B. Directory Organization

Table VIII lists the folders of the repository, their main files and their module.

**Table VIII — Directory Organization (109 Swift Files in the App)**

| **Directory** | **Main files** | **Module** | **Notes** |
|---|---|---|---|
| `app/Harmony/App` | `HarmonyApp`, `RootView`, `TabBar`, `Theme`, `DemoMode` | 1. Screens | start, three tabs, colours, fonts |
| `app/Harmony/Features/` `Onboarding, Home, Player, Library, Settings, Shared` | `HomeView`, `CheckInSheet`, `PlayerView`, `QueueCurveView`, `WhatCountsView`, `YourWeekView` and 17 more | 1. Screens | one folder per part of the design |
| `app/Harmony/Features/Debug` | `DebugView` and nine sections | 1. Screens | Debug builds only |
| `app/Harmony/Core/Queue` | `QueueMaker`, `QueueTargets`, `QueueBandit`, `TrackPicker`, `ReasonRewriter` and nine more | 2. Queue engine | pure functions; bandit |
| `app/Harmony/Core/State` | `BaselineCalculator`, `FeatureBuilder`, `StateEstimator`, `StateContributions` and two more | 3. State | runs the Core ML model; attributions |
| `app/Harmony/Core/Personal` | `PersonalLayer`, `CheckInRecorder`, `QueueStart`, `AnswerMatch` and five more | 3. State | personal learning (FR15) |
| `app/Harmony/Services/Health`, `app/Harmony/Core/Summaries` | `HealthKitProvider`, `DemoHealthProvider`; `HealthSummaries`, `WeekSummary` | 4. Health | HealthKit; summaries; “Your week” |
| `app/Harmony/Services/Music` (and `Spotify/`) | `MusicProvider`, `SpotifyAuth`, `SpotifyAPI`, `SpotifyRemote` and ten more | 5. Music | Spotify Web API and iOS SDK |
| `app/Harmony/Core/Scoring`, `app/Harmony/Services` | `MuseCatalog`, `MuseNeighbours`, `SongKey`, `SongScorer`, `LibraryFigures`; `WorkerClient`, `CheckInNotifications` | 6. Song scores | MuSe, neighbours, LLM via the Worker; notifications (3.) |
| `app/Harmony/Core/Models`, `Core`, `Core/Pilot` | 10 SwiftData models (`Track`, `QueueRecord`, `CheckIn`…); `DataControl`, `LibrarySync`; `PilotExport` | 7. Local data | export, delete; anonymous pilot file |
| `app/Harmony/Resources` | `StateModel.mlmodel`, `model_params.json`, `muse.sqlite`, `muse_vectors.f16`, `demo/` | 3., 6. | built by the AI pipeline |
| `app/HarmonyTests` | 57 test files, e.g. `QueueTargetsTests`, `PersonalLayerTests`, `DataControlTests` | all app modules | 370 Swift tests |
| `worker/src`, `worker/test` | `index.ts`, `validate.ts`, `spotify.ts`, `limit.ts`, `llm.ts`, `prompt.ts` | 8. Cloud scorer | TypeScript; 77 tests |
| `ml/`, `ml/tests`, `ml/fixtures`, `ml/prompts` | 38 scripts, e.g. `train.py`, `export_coreml.py`, `personal_layer.py`, `pilot_analysis.py` | 9. AI pipeline | Python; 202 tests; golden files |
| `docs/`; `data/` | `main.tex`, `PROJECT.md`, `TODO.md`, `pilot-protocol.md`, `design/`; datasets (not in Git) | – | paper, plan, screen designs; data on team computers only (NFR9) |

Each module below gives its purpose, what it does, where its code is and its main classes, and what it is built on and why; the algorithms are in Section IV.

### C. Module 1 – Screens

**Purpose.** Show the app exactly as designed and bring the user to music in two taps (NFR5). **Functions.** A six-page onboarding, then three tabs. *Home*: the four situations with the “For you” mark and the “Energy right now?” row. *Player*: cover, Spotify logo, the queue's plan as a curve (target energy of each step, and the chosen songs), the reason, “Up next”, “What counts now” and “Did it fit?”. *Library*: songs with the origin of their scores. *Settings*: account, consents, questions, “Your week”, “My data”, “About & privacy” with the “Your answers” card, demo mode. **Code.** `app/Harmony/App`, `app/Harmony/Features`; classes in Fig. 9. **Built on.** SwiftUI and Swift Charts. Lucas and Riad drew every screen in a shared design canvas, copied into `docs/design`; the app takes its colours, fonts, sizes and texts from it. Cyprien reviewed every text (NFR7).

### D. Module 2 – Queue Engine

**Purpose.** Turn a situation and a state into 3 to 5 songs and a reason, and learn the user's pace (FR5, FR8, FR10, FR11). **Functions.** “For you” mark, targets for the three ways, the contextual bandit, cost-based track choice with song preference, MuSe fillers, re-planning after two skips, reasons and their on-device rephrasing (Section IV-F). **Code.** `app/Harmony/Core/Queue`: `SituationSuggester`, `QueueTargets`, `QueueBandit`, `TrackPicker`, `SongPreference`, `QueueHistory`, `SuggestionCheck`, `Explainer`, `ReasonRewriter`, `QueueBuilder`, `QueueMaker`, `PlaybackTracker`. **Built on.** Our own code, written as pure functions and tested first, so each rule has a test; Apple's Foundation Models for the rephrasing.

### E. Module 3 – State Estimate and Personal Learning

**Purpose.** Say how energetic the person is compared with their usual, and learn it for this person (FR4, FR7, FR11, FR15, NFR7). **Functions.** At each tap it computes the personal baseline, builds the 17 inputs, runs the shared model or the time-of-day model and splits the log-odds into attributions. It plans the check-ins, stores each answer with the shared and personal estimates computed just before it, refits the offsets and their variance, and decides whether the queue starts from the personal estimate. Without answers, the queue starts from the rank of the estimate among the person's own of the last 14 days, since the shared numbers vary little (90 % between 0.32 and 0.58). It also counts how often Harmony matched the person's last answers, for “Your week”. **Code.** `app/Harmony/Core/State`, `app/Harmony/Core/Personal`: `BaselineCalculator`, `FeatureBuilder`, `StateEstimator`, `StateContributions`, `PersonalRank`, `QueueStart`, `CheckInSchedule`, `CheckInRecorder`, `PersonalLayer`, `AnswerMatch`, `LearnedCurve`. **Built on.** Core ML runs the model trained by Module 9; the personal layer is plain Swift, matched to Python by golden files.

### F. Module 4 – Health Connector

**Purpose.** Read the watch data with consent and keep only summaries (FR3, NFR1, NFR4). **Functions.** Reads new heart-rate, variability, steps and sleep samples when the app comes to the front; keeps hourly and nightly summaries with the 60 % rule; builds the week summary. **Code.** `app/Harmony/Services/Health`, `app/Harmony/Core/Summaries`: `HealthProvider`, `HealthKitProvider`, `DemoHealthProvider`, `HealthSummaries`, `SummaryStore`, `WeekSummary`. **Built on.** Apple HealthKit, one consent per signal.

### G. Module 5 – Music Connector

**Purpose.** Everything that talks to Spotify (FR1, FR2, FR9, NFR2). **Functions.** Sign-in, import of saved songs, top tracks and recent plays, the private “Harmony” playlist, playback and the current song, saving liked songs. **Code.** `app/Harmony/Services/Music`: `MusicProvider`, `SpotifyAuth`, `PKCE`, `KeychainTokenStore`, `SpotifyAPI`, `SpotifyProvider`, `SpotifyPlaylist`, `SpotifyRemote`, `DemoMusicProvider`. **Built on.** Spotify Web API and iOS SDK 5.0.1; a playlist plays the whole queue in one call and still opens in Spotify when App Remote cannot connect.

### H. Module 6 – Song Scores

**Purpose.** An energy and a positivity score for every song (FR6). **Functions.** MuSe lookup, sentence-embedding neighbours, batches to the Worker, average of the two estimates, neutral score and daily retry; the share found in MuSe for the Library. **Code.** `app/Harmony/Core/Scoring`, `app/Harmony/Services/WorkerClient.swift`: `SongKey`, `MuseCatalog`, `MuseNeighbours`, `SongScorer`, `WorkerClient`, `LibraryFigures`. **Built on.** MuSe (CC BY 4.0), turned into an SQLite file and a Float16 vector file by Module 9; Apple's NaturalLanguage framework; the same normalisation in Python and Swift.

### I. Module 7 – Local Data

**Purpose.** Keep all app data on the phone and let the user see, export and delete it (FR13, NFR1). **Functions.** Ten tables: songs, scores, hourly and nightly summaries, queues and their songs, feedback, consents, check-ins and the log of questions sent. “My data” counts, exports (JSON) and deletes everything. For the pilot it writes one anonymous file: no song name, health value or date. **Code.** `app/Harmony/Core/Models`, `app/Harmony/Core`, `app/Harmony/Core/Pilot`: `Track`, `SongScore`, `HourSummary`, `NightSummary`, `QueueRecord`, `FeedbackEvent`, `Consent`, `CheckIn`, `PromptLog`; `DataControl`, `PilotExport`. **Built on.** SwiftData, a database inside the app; no server.

### J. Module 8 – Cloud Scorer (Cloudflare Worker)

**Purpose.** Keep the LLM key out of the app (NFR1, NFR2). **Functions.** One address, `POST /score`: checks the request and the user's Spotify token, applies the daily limit, builds the prompt with the same-artist examples, calls the LLM and validates the scores. **Code.** `worker/src`; the prompt is in `ml/prompts`, shared with the offline check. **Built on.** Cloudflare Workers (TypeScript) and the Anthropic SDK; the key is a Worker secret.

### K. Module 9 – Offline AI Pipeline

**Purpose.** Build and check, on the team computers, everything the app learns from data (FR6, FR7, FR15, NFR9). **Functions.** Computes the 17 inputs of every EmoPhone answer, trains and tests the models on people kept apart, converts them to Core ML; builds the MuSe table and its sentence vectors; checks the LLM; replays EmoPhone in time order to tune and test the personal layer; runs the pre-registered experiments; analyses the pilot file; draws the figures of this paper; writes the golden files. **Code.** `ml/` (Table VIII). **Built on.** Python 3.12, pandas, scikit-learn 1.5, coremltools 8; datasets stay outside Git.

### L. Implementation Status and Changes From the Specification

On Dec. 3, 2026, every requirement is implemented except FR14, which is prepared through the two interfaces. Since Submissions A and B:

- EmoPhone replaced UC Irvine and PMData (larger, in-the-moment labels, Korean students); the weather input was removed.
- The check-ins, the personal layer and the bandit come from a new design of the state model (Nov. 23); the bandit became contextual and the stress model personal after the pre-registered experiments (Section VII-E).
- Song scores gained the sentence-embedding neighbours and the same-artist examples; LLM songs get no penalty, since any fixed penalty left almost only MuSe songs.
- A queue plays as a private playlist; the “For you” mark follows the detected state instead of fixed hours.

### M. Task Distribution

Table IX gives the work actually done.

**Table IX — Task Distribution (Work Done)**

| **Member** | **Main tasks** |
|---|---|
| Clément | iPhone app in Swift: data model, Spotify, Apple Health, state estimate, personal layer and bandit on the phone, song scores, queue, screens, check-ins, tests; Cloudflare Worker; conversion of the model to Core ML; pre-registered experiments; pilot tools; repository, documents, Apple and Spotify accounts. |
| Cyprien | AI model: comparison of the EmoPhone waves, MuSe table and title normalisation, training and evaluation of the state model (held-out people, held-out wave, UC Irvine). Customer: review of every text of the app. Pilot participant. |
| Lucas | AI model: input features in Python (personal baselines, heart rate, sleep estimate). App design: screens in the design canvas. |
| Riad | AI model: time-of-day baseline and comparison of inputs. App design: screens in the design canvas (check-in), demo screenshots. |

## VI. Use Cases

Each use case gives the requirements it satisfies, its steps and its result. Figs. 10 and 11 show the screens, recorded on a real iPhone, except (a) and (k), taken in demo mode.

| <img src="figures/welcome.png" width="120" alt="(a) Welcome (UC1)"> | <img src="figures/screens/home.jpg" width="120" alt="(b) Home (UC2)"> | <img src="figures/screens/checkin.jpg" width="120" alt="(c) Check-in (UC5)"> | <img src="figures/screens/player.jpg" width="120" alt="(d) Player (UC2, UC4)"> | <img src="figures/screens/upnext.jpg" width="120" alt="(e) Up next (UC2)"> | <img src="figures/screens/whatcounts.jpg" width="120" alt="(f) What counts now (UC3)"> |
|---|---|---|---|---|---|
| (a) Welcome (UC1) | (b) Home (UC2) | (c) Check-in (UC5) | (d) Player (UC2, UC4) | (e) Up next (UC2) | (f) What counts now (UC3) |

*Fig. 10. Screens of Harmony (1/2). (d) The plan curve: dashed, the target energy of each step; circles, the chosen songs; green, the song playing. Below it, the reason; tapping it opens (f).*

| <img src="figures/screens/didfit.jpg" width="120" alt="(g) Did it fit? (UC4)"> | <img src="figures/screens/library.jpg" width="120" alt="(h) Library (UC6)"> | <img src="figures/screens/yourweek.jpg" width="120" alt="(i) Your week (UC7)"> | <img src="figures/screens/mydata.jpg" width="120" alt="(j) My data (UC8)"> | <img src="blog/learned.png" width="260" alt="(k) “Your answers” card (UC7)"> |
|---|---|---|---|---|
| (g) Did it fit? (UC4) | (h) Library (UC6) | (i) Your week (UC7) | (j) My data (UC8) | (k) “Your answers” card (UC7) |

*Fig. 11. Screens of Harmony (2/2). (k) Grey, the watch alone; green, with the person's answers; marks, the answers above or below the usual.*

**UC1 – First launch.** *Requirements:* FR1–FR3, FR6, FR15, NFR1, NFR2. *Result:* library imported and scored, Home ready.

1. The welcome page (Fig. 10a) and “How it works” present the app.
2. “Connect Spotify” opens Spotify's sign-in page; tokens go to the Keychain.
3. The health page explains each signal; iOS asks for each one; the answers are stored as consents.
4. “Two quick questions a day” explains the check-ins; “Allow notifications” plans them, “Not now” turns them off.
5. The library is imported (2,045 songs in 14.3 s) and scored in the background while Home opens.

**UC2 – Music for the moment.** *Requirements:* FR3–FR5, FR7–FR9, FR11, NFR3, NFR5, NFR6. *Result:* a short queue plays in Spotify.

1. The app becomes active and summarises the new watch samples (“Watch up to date”).
2. Home marks Stress “For you” from the detected state (Fig. 10b).
3. The user taps Stress, the second tap after launch. The state is computed and the bandit picks a way.
4. The start is close to the goal, so the queue has three songs; the player shows the cover, the Spotify logo, the plan curve and the reason “Short night, afternoon, heart rate higher than usual …: medium songs first, then a little calmer” (Fig. 10d), 0.34 s after the tap.
5. “Up next” lists the queue, the last song marked “Goal” (Fig. 10e); the queue plays in Spotify.

**UC3 – Why this estimate.** *Requirements:* FR7, FR11, NFR7. *Result:* the user sees what moved the estimate.

1. In the player, the user taps the reason.
2. “What counts now” (Fig. 10f) draws one bar per group, from “Less energy” to “More energy”; here, the answers and sleep count most. No health value is shown.

**UC4 – Giving feedback.** *Requirements:* FR10. *Result:* the next queues use the feedback.

1. “+” saves the song to the Spotify library; a song left before 30 s is a skip. Both change the song's cost in this situation.
2. After two skips in a row, the rest of the queue is planned again.
3. After the last song, “Did it fit?” offers Yes, Nope or Skip (Fig. 11g); the reward updates the bandit.

**UC5 – Teaching Harmony one's usual.** *Requirements:* FR15, NFR1, NFR7. *Result:* the personal layer learns from the answer, on the phone.

1. A notification asks “Quick check: energy right now?”, answered from the lock screen or the watch; or the user taps “Energy right now?” on Home.
2. The sheet (Fig. 10c) asks the energy on 7 steps, the last answer marked, then two optional questions; “Save”.
3. The answer is stored with the estimates of that moment and the offsets are refitted. “Reset what Harmony learned” erases them.

**UC6 – Browsing the library.** *Requirements:* FR2, FR6. *Result:* the user sees the songs and where their scores come from.

1. The Library tab lists the songs with cover, title and artists (Fig. 11h); the top line gives the share found in MuSe (here 11 %).
2. A badge says “MUSE” or “Estimated”; search filters by title or artist; refresh imports again.

**UC7 – Seeing what Harmony learned.** *Requirements:* FR10, FR15. *Result:* the user sees the personal layer at work.

1. Settings → “Your week” (Fig. 11i) gives the queues by situation, the “Did it fit?” answers and skips per day, sleep with its gaps and the energy over the day, and grades Harmony: “Harmony matched 14 of your last 21 answers”, one dot per answer.
2. Settings → “About & privacy” shows the “Your answers” card (Fig. 11k): the watch alone against the estimate with the answers, from 6 check-ins.

**UC8 – Data control and demo mode.** *Requirements:* FR12, FR13, NFR1, NFR8. *Result:* the user controls the data; the app runs without a watch.

1. Settings → “My data” counts songs, scores, health summaries, queues, feedback and check-ins (Fig. 11j).
2. “Export as JSON” shares the whole store; “Delete everything”, after a confirmation, empties the 10 tables, removes the planned questions and tokens, and restarts the onboarding.
3. Settings → Demo mode switches to synthetic songs and watch data in a separate store; everything works as above, with simulated playback.

## VII. Testing and Evaluation

### A. Automated Tests

On Dec. 3, 2026, all 649 automated tests pass: 370 Swift tests (72 suites), 202 Python tests and 77 Worker tests. They cover, for example, the 60 % rule, every queue rule, the bandit's floor, the Worker limits, the banned words and “Delete everything”. Golden files written by Python check that the app computes the same inputs, probabilities and personal offsets (difference below $10^{-6}$), and that the attributions add up to the log-odds (to $10^{-12}$).

### B. ① Shared Model on Unseen People

The AUROC is the chance that the model gives a higher number to a moment when the person was above their usual than to one when they were below: 0.5 is random guessing, 1 is perfect. Every test keeps whole people apart: 5-fold cross-validation on waves 1 and 2 (191 participant-waves, 31,301 answers), then a single test on wave 3 (106 participants, 21,838 answers), kept apart from every choice. The final model reaches 0.572 in cross-validation and **0.597 on wave 3** (balanced accuracy 0.545 and 0.556), above the time of day alone (0.534) and at the level of the best published models, about 0.58 [9] (Fig. 13). More complex models do no better (Table X). Trained on other people, the model does not transfer to another population either: on UC Irvine (24 participants, Samsung watch and Oura ring) it gives 0.496. This is the ceiling that the personal layer lifts.

**Which inputs matter.** On wave 1 alone (92 participants, 10,259 answers), the heart rate does most of the work: added to the time of day, it lifts the AUROC from 0.532 to 0.577, while sleep and steps add nothing on this wave (Fig. 12). One heart-rate reading every 5 minutes, as the Apple Watch may give, keeps 0.575. The best published result on this wave is 0.576, with thousands of phone and watch inputs and a slightly different label [9].

![Fig. 12](figures/wave1-inputs.svg)

*Fig. 12. Which inputs matter, on EmoPhone wave 1 (5 folds of people kept apart). Each row adds or changes inputs; our 17-input model in blue. Dashed line: best published result on this wave.*

![Fig. 13](figures/eval.svg)

*Fig. 13. Shared model on people kept apart: cross-validation on waves 1 and 2 (mean ± s.d. over 5 folds) and one test on the held-out wave 3.*

**Table X — Model Selection: Waves 1–2, 13 Inputs, 5 Folds of People Kept Apart (Run of Nov. 23)**

| **Model** | **AUROC (mean ± s.d.)** |
|---|---|
| Time of day only (reference) | 0.534 ± 0.009 |
| **Linear (logistic, L2) — kept** | **0.563 ± 0.012** |
| Linear, tuned regularisation | 0.562 ± 0.011 |
| Linear with all pairwise interactions | 0.560 ± 0.011 |
| Gradient-boosted trees (HistGradientBoosting) | 0.558 ± 0.012 |
| Neural network (MLP, tuned) | 0.562 ± 0.011 |
| Ensemble mean (linear, trees, MLP) | 0.562 ± 0.011 |
| Stacking (meta-model on the three) | 0.563 ± 0.011 |

![Fig. 14](figures/learning.svg)

*Fig. 14. Learning you, replayed on EmoPhone in time order: each answer is predicted from the earlier answers only. (a) AUROC by days of use, shared model against the personal layer with 1, 2 or 4 answers a day. (b) Whole period at 2 answers a day: with the app's 3-level question, a finer 7-step answer, and a clock-only shared model.*

### C. ② Learning You

**Replay.** We replay EmoPhone in time order, as the app would live it: two answers a day are drawn among each person's real answers (three seeds, 24,166 labelled predictions), and each answer is predicted from the earlier ones only. The forgetting time and the prior were chosen by nested cross-validation on people kept apart. Days 1–3 equal the shared model, since five earlier answers are needed for a label. On days 4–7 the personal estimate reaches an AUROC of 0.736, against 0.534 for the shared model; from day 8 on, about **0.82 against 0.52** (Fig. 14a). Four answers a day learn faster, one a day slower. The same layer on a clock-only model also reaches 0.797 (Fig. 14b): the watch makes the first days better than chance, and the answers make the estimate personal.

**When the answers stop.** The offset forgets on purpose. In an earlier research simulation (7-step answers, two a day), the personal AUROC falls from 0.693 on the day of the last answer to 0.554 a week later, the level of the shared model (0.546; Fig. 15): without answers, the app is back to the watch.

![Fig. 15](figures/stop.svg)

*Fig. 15. When the answers stop: AUROC of the personal estimate by days since the last answer, against the shared model (research simulation on EmoPhone with an earlier model, 7-step answers, two a day).*

**Stress and uncertainty.** No estimate built from other people predicts a person's stress answers (AUROC 0.50–0.57 after day 4), but an offset learned from the person's own stress answers does: 0.73 on days 4–7 and 0.78 on days 8–14; on wave 3, **0.775 against 0.560** (Fig. 16). The probabilities are well calibrated: the expected calibration error is 0.012 for the shared model and for the personal layer (Fig. 17). Keeping the 60 % of estimates the app is most confident about raises the AUROC to 0.828, against 0.776 on all answers (wave 3: 0.805 against 0.749; Fig. 18).

![Fig. 16](figures/m2-stress.svg)

*Fig. 16. Predicting a person's stress answers, by days of use (waves 1–2, people kept apart, each answer predicted from the past only). Only an offset learned from the person's own stress answers (c) predicts them; the shared stress rank (a), the personal pleasantness (b) and pleasantness with energy (d) stay near chance.*

![Fig. 17](figures/m7-reliability.svg)

*Fig. 17. Calibration on waves 1–2: share of answers above the usual against the predicted probability, in 10 bins (dot size: number of answers). (a) Shared model, out of fold. (b) Personal layer in the replay. ECE: expected calibration error; dotted: perfect calibration.*

![Fig. 18](figures/m7-coverage.svg)

*Fig. 18. Uncertainty gating: AUROC on the answers kept against the share kept, when the app keeps only its most confident estimates (waves 1–2, pooled). The app keeps 60 %, the share chosen by split-conformal calibration in all 5 folds.*

**Queue bandit.** The pace a user likes cannot be replayed from EmoPhone, so we tested the bandit in a synthetic world in which the best way depends on the context. After 500 queues, the contextual bandit's regret, the reward lost against always choosing the best way, is 49.8, against 55.8 for the same bandit without context: **11 % less** (Fig. 19). This shows the method works, not that it suits real users; the pilot gives a first look (Section VII-G).

![Fig. 19](figures/r1-regret.svg)

*Fig. 19. Queue bandit in a synthetic world where the best way depends on the context: cumulative regret over 500 queues, mean of 200 runs with a 95 % band. Grey: the earlier bandit, without context; blue: linear Thompson sampling with the context, the one in the app. An illustration, not data from users.*

**Table XI — Pre-Registered Experiments: Result on Waves 1–2 (Five Folds of People Kept Apart) and Decision**

| **Track** | **Idea** | **Result** | **Decision** |
|---|---|---|---|
| M2 | Personal stress model from one's own stress answers | +0.14 to +0.32 AUROC in 5/5 folds; wave 3: 0.775 vs 0.560 | Kept: optional stress question |
| M7 | Posterior-variance gating | 0.828 on the 60 % kept vs 0.776 on all; wave 3: 0.805 vs 0.749 | Kept |
| M5 | Prior learned by a random-intercept model | Person = 27–35 % of the variance; pleasantness −0.001, energy −0.006 | Kept for pleasantness ($\tau = 1.32$) |
| R1 | Contextual bandit (linear Thompson sampling) | Regret 49.8 vs 55.8 after 500 simulated queues | Kept |
| E3 | Sentence-embedding neighbours on the phone | ρ 0.346 / 0.392 vs 0.258 / 0.316 for the LLM | Kept |
| A3 | Same-artist examples in the LLM prompt | ρ 0.313 / 0.375 alone, 0.368 / 0.423 with E3 | Kept |
| M3 | Extra short-lived term for the last answer | Weight 0 chosen in 5/5 folds; gain 0.000 | Dropped: the offset already weighs recent answers |
| M4 | Minute-by-minute heart rate and steps (MLP, fixed filters) | 0.534 and 0.567 vs 0.572 for the 17 inputs | Dropped |
| M6 | Ordinal layer on the 7 levels | −0.016 to +0.029, gain in 3/5 folds | Dropped |
| M8 | Core ML model retrained on the phone by gradient steps | −0.05 to −0.10 in 5/5 folds | Dropped: overfits fewer than 28 answers |

### D. ③ Song Scores

On a 2,045-song library, **11.4 %** of the songs are in MuSe; the others are estimated in the background (158 s). To measure the estimate, we gave 2,000 MuSe songs without their scores. The LLM alone ranks them weakly like MuSe (Spearman ρ 0.258 for energy, 0.316 for positivity), partly because MuSe itself is noisy: 65 % of its songs have at most three tags. Each addition helps (Fig. 20): averaging with the sentence-embedding neighbours gives 0.346 and 0.392; adding the same-artist examples to the prompt gives **0.368 and 0.423**. The gain comes mostly from songs whose artist has other songs in MuSe (1,669 of the 2,000).

![Fig. 20](figures/e3-embeddings.svg)

*Fig. 20. Song scores predicted for 2,000 MuSe songs given without their scores, against MuSe: the LLM alone, the neighbours found by sentence embeddings on the phone, and their mean. ρ: Spearman correlation; MAE: mean absolute error.*

### E. Pre-Registered Experiments

From Nov. 30 to Dec. 1, 2026, we ran ten experiments to improve the AI. For each, the success criterion and every setting were written in the project log *before* any result; wave 3 was opened once, only for a candidate that had already passed. Six changed the app, four did not (Table XI). The failures all point the same way: more detail from the watch, more structure in the answer or training a whole model on the phone do not beat a single offset with a prior. The person's own answers carry the information.

**What did not work.** Fig. 21 shows the four dropped tracks. A Core ML model retrained on the phone by gradient steps stays below the offset at every period (M8): with fewer than 28 answers, it overfits. A separate term for the last answer gets a weight of 0 in every fold, since the offset already weighs recent answers more (M3). An ordinal layer on the 7 levels starts better with few answers and falls behind later (M6). The minute-by-minute heart rate does not beat the 17 inputs (M4), but it shows where the signal is: the last five minutes before the answer weigh most (Fig. 22). The Apple Watch reads the heart rate only every 4–5 minutes, though, so most of those minutes would be unknown in the app.

![Fig. 21](figures/m8-sgd.svg)

![Fig. 21](figures/m6-ordinal.svg)

![Fig. 21](figures/m3-recent.svg)

![Fig. 21](figures/m4-folds.svg)

*Fig. 21. The four pre-registered tracks we dropped (waves 1–2, people kept apart). Top left: a Core ML model retrained on the phone by gradient steps stays below the current offset at every period (M8). Top right: the ordinal layer on the 7 levels starts better with few answers and falls behind later (M6). Bottom left: nested selection gives the recent-answer term a weight of 0, and every fixed weight loses (M3). Bottom right: minute-by-minute heart rate against the current 17-input model, fold by fold (M4).*

![Fig. 22](figures/m4-minutes.svg)

*Fig. 22. Where the signal is in the hour before an answer: AUROC drop of the fixed-filter model of M4 when the heart rate and steps of one 5-minute block are shuffled across answers (5 folds pooled, 22,729 answers with a recent heart rate).*

### F. App Performance

On the iPhone 16 with 2,459 songs, a queue is on screen 0.28 to 0.37 s after the tap (median 0.34 s over 12 queues), far below the 2 s of NFR3; one state estimate takes 0.13–0.15 s, and a queue that also computes a fresh estimate took 0.54 s in one measure (Fig. 23). 2,045 songs are imported in 14.3 s (NFR3: 60 s). Without a watch, network or the Spotify app, the app says what happens in one sentence and does not crash (NFR4).

![Fig. 23](figures/latency.svg)

*Fig. 23. Time from the tap to the queue on screen, on the iPhone 16 (bars: median or single measure; whiskers: range). Dashed: the 2 s limit of NFR3.*

### G. Pilot: Ten Days of Real Life

The pilot followed a protocol written before any analysis (`docs/pilot-protocol.md`). Cyprien used Harmony with an iPhone, an Apple Watch and a personal Spotify account from Nov. 23 to Dec. 2, ten days. Both learning loops were switched on from the evening of day 4 (a dated amendment made before any analysis), with four questions a day for the pilot. On day 10 the phone exported one anonymous file: for each queue, its context, way, start point and feedback; for each answer, the shared and personal estimates computed just before it. Table XII gives the measures fixed in the protocol, with 95 % intervals from 2,000 bootstrap resamples of the days.

**Table XII — Pilot Results: One Participant, Nov. 23 to Dec. 2, 2026 (95 % Intervals, Days Resampled)**

| **Measure** | **Value** |
|---|---|
| Queues (days with a queue) | 21 (10 of 10) |
| “Did it fit?” answered; “Yes” | 21 of 21; 0.71 [0.53, 0.89] |
| Skipped before 30 s, of 80 songs skipped or finished | 0.20 [0.12, 0.28] |
| Nights with known sleep; hours with a heart rate | 9 of 10; 217 of 220 |
| Questions sent: answered / ignored / declined | 41: 33 / 8 / 0 |
| Energy answers; with a label (above the usual) | 33; 28 (12) |
| **AUROC, shared vs personal** (labelled answers) |  |
| Days 1–3 (4) | 1.00 vs 0.75 |
| Days 4–7 (12) | 0.72 [0.44, 1.00] vs 0.81 [0.40, 1.00] |
| Whole pilot (28) | 0.58 [0.41, 0.80] vs 0.76 [0.61, 0.88] |
| Personal − shared, whole pilot | +0.18 [−0.03, 0.38] |
| Mean reward: gradual / half-way / longer (queues) | 0.60 / 0.77 / 0.89 (7 / 7 / 7) |

![Fig. 24](figures/pilot-m1.svg)

*Fig. 24. Pilot: AUROC of the shared model and of the personal layer for the energy answers, each predicted from the earlier ones only, by days of use, with 95 % intervals (days resampled). Dashed: the replay of Fig. 14 (EmoPhone, two answers a day); $n$: labelled answers.*

**Harmony learned the participant.** Over the ten days, the shared model reached an AUROC of 0.58, its level offline, and the personal estimate **0.76: +0.18**, the gain the replay predicts (Fig. 24). With one participant and 28 labelled answers, the interval of the difference is wide and still touches zero.

**Used every day, and most queues fit.** The 21 queues came on all ten days; “Did it fit?” was answered every time, and **15 of 21 queues fit** (71 %). Only 20 % of songs were skipped before 30 s, and 18 got a like (Fig. 25). The watch data and the questions worked every day (Table XII, Fig. 26), so no queue fell back to the time of day.

![Fig. 25](figures/pilot-week.svg)

*Fig. 25. Pilot: songs skipped before 30 s (of 80 songs skipped or finished) and “Yes” to “Did it fit?” (21 queues), with 95 % intervals (days resampled).*

![Fig. 26](figures/pilot-watch.svg)

*Fig. 26. Pilot: watch data over the ten days. Sleep was known for 9 of 10 nights and a heart rate for 217 of 220 hours; no queue had to fall back to the time of day.*

**Pace.** Staying longer at the current level earned the highest mean reward (0.89), then half-way (0.77) and gradual (0.60), with 7 queues each: a first sign of this user's preferred pace. The intervals overlap widely (Fig. 27): too few queues to rank the ways for sure.

![Fig. 27](figures/pilot-strategies.svg)

*Fig. 27. Pilot: mean reward of the queues of each way, with 95 % intervals (days resampled). S1: gradual; S2: half-way at once; S3: stay longer.*

### H. Limitations

- **One participant.** The pilot has one participant, a team member, for ten days, and no comparison queue: it shows that the system works on a real user, not that it beats another way of choosing songs.
- **Replayed, not lived.** Most gains are measured on EmoPhone students or MuSe songs, not on Apple Watch users. The replayed AUROC pools all people; within one person the gain is smaller (0.560 to 0.596 in an earlier replay).
- **Shared model.** An AUROC of 0.57–0.60 matches the best published result but is low in absolute terms, and it does not transfer to UC Irvine. Unknown sleep has a large weight: it reflects EmoPhone participants not wearing the watch at night.
- **Song scores.** The estimates agree only moderately with MuSe, and their gains come mostly from artists MuSe knows.

## VIII. Discussion

Our main lesson is that learning the person matters more than a bigger model. Gradient boosting, neural networks, ensembles, minute-by-minute heart rate and on-phone retraining all stayed at the level of a simple linear model on a personal baseline. What moved the result was a single offset per person, learned from one-tap answers: from 0.52 to 0.82 AUROC in a week of replay, and +0.18 on a real user. The design follows: the watch gives a reasonable first day, and the answers, skips and likes make Harmony personal. The second lesson is about method. Writing each success criterion before the run is what let us drop four ideas we liked and keep six that worked.

As a team, our first difficulty was that only one member had a Mac, which an iPhone app requires. Clément therefore wrote the app, while Cyprien, Lucas and Riad built the model, the datasets and the screens and reviewed every text. To make the two halves meet, Python writes golden files that the Swift tests must reproduce to $10^{-6}$; this caught several silent mismatches in the inputs. The screens were drawn once in a shared design canvas and copied exactly, which avoided long debates about details. A second difficulty came from outside: Spotify removed the audio features of its Web API and limits development mode to five accounts, so we built the song scores from MuSe, embeddings and an LLM, and could only run a one-person pilot. A third was the data: EmoPhone gives Korean students wearing a Fitbit, not Apple Watch users, which is why much of this paper is replay and why every test keeps whole participants apart. Finally, a single participant gave only 21 queues and 28 labelled answers, too few to rank the three paces or to prove the personal gain. With more time, we would start the pilot earlier, with the five accounts Spotify allows and a comparison queue, so that the personal layer is measured on real users and not only replayed.

## References

1. Y. Whan-woo, “Sleep market in Korea reaches W3 tril. says report,” *The Korea Times*, Apr. 10, 2024. [Online]. Available: <https://www.koreatimes.co.kr/www/biz/2024/04/126_372435.html>

2. K. V. Jespersen, V. Pando-Naude, J. Koenig, P. Jennum, and P. Vuust, “Listening to music for insomnia in adults,” *Cochrane Database Syst. Rev.*, no. 8, Art. no. CD010459, 2022, doi: 10.1002/14651858.CD010459.pub3.

3. Endel, “Endel: personalized soundscapes.” [Online]. Available: <https://endel.io/> (accessed Oct. 20, 2026).

4. “Spotify launches ever-changing ‘Daylist’ playlist that adapts to users' moods,” *Music Business Worldwide*, 2023. [Online]. Available: <https://musicbusinessworldwide.com/spotify-launches-ever-changing-daylist-playlist-that-adapts-to-users-moods>

5. “Spotify brings AI-powered Prompted Playlists to the U.S. and Canada,” *TechCrunch*, Jan. 22, 2026. [Online]. Available: <https://techcrunch.com/2026/01/22/spotify-brings-ai-powered-prompted-playlists-to-the-u-s-and-canada/>

6. Á. Lozano Murciego, D. M. Jiménez-Bravo, A. Valera Román, J. F. De Paz Santana, and M. N. Moreno-García, “Context-aware recommender systems in the music domain: a systematic literature review,” *Electronics*, vol. 10, no. 13, Art. no. 1555, 2021.

7. Spotify for Developers, “Introducing some changes to our Web API,” Nov. 27, 2024. [Online]. Available: <https://developer.spotify.com/blog/2024-11-27-changes-to-the-web-api>

8. C. Akiki and M. Burghardt, “MuSe: The Musical Sentiment Dataset,” *J. Open Humanit. Data*, vol. 7, 2021, doi: 10.5334/johd.33.

9. P. Zhang, M. Park, S. Kang *et al.*, “EmoPhone: A multi-wave dataset for in-the-wild mobile and wearable affect sensing,” arXiv:2609.16581, 2026. Data: Harvard Dataverse, doi: 10.7910/DVN/QGRVU8.

10. K. Starcke, J. Mayr, and R. von Georgi, “Emotion modulation through music after sadness induction—the iso principle in a controlled experimental study,” *Int. J. Environ. Res. Public Health*, vol. 18, no. 23, Art. no. 12486, 2021.

11. Spotify for Developers, “Web API changes, February 2026” and “February 2026 dev mode changes: migration guide.” [Online]. Available: <https://developer.spotify.com/documentation/web-api/references/changes/february-2026> (accessed Nov. 4, 2026).

12. M. S. Ahmed *et al.*, “WatchAnxiety: a transfer learning approach for state anxiety prediction from smartwatch data,” arXiv:2509.13725, 2025.

13. Apple, “Apple Developer Program.” [Online]. Available: <https://developer.apple.com/programs/> (accessed Nov. 4, 2026).

14. Apple, “Choosing a membership.” [Online]. Available: <https://developer.apple.com/support/compare-memberships> (accessed Nov. 4, 2026).

15. Spotify, “Premium plans (Korea).” [Online]. Available: <https://www.spotify.com/kr-en/premium> (accessed Nov. 4, 2026).

16. Apple, “coremltools releases.” [Online]. Available: <https://github.com/apple/coremltools/releases> (accessed Nov. 4, 2026).

17. Anthropic, “Plans & pricing.” [Online]. Available: <https://claude.com/pricing> (accessed Nov. 4, 2026).

18. Cloudflare, “Limits,” Cloudflare Workers docs. [Online]. Available: <https://developers.cloudflare.com/workers/platform/limits/> (accessed Nov. 4, 2026).

19. Anthropic, “Pricing,” Claude Platform Docs. [Online]. Available: <https://platform.claude.com/docs/en/about-claude/pricing> (accessed Nov. 4, 2026).

20. D. J. Russo, B. Van Roy, A. Kazerouni, I. Osband, and Z. Wen, “A tutorial on Thompson sampling,” *Found. Trends Mach. Learn.*, vol. 11, no. 1, pp. 1–96, 2018.

21. S. Agrawal and N. Goyal, “Thompson sampling for contextual bandits with linear payoffs,” in *Proc. 30th Int. Conf. Mach. Learn. (ICML)*, 2013, pp. 127–135.

22. A. N. Angelopoulos and S. Bates, “A gentle introduction to conformal prediction and distribution-free uncertainty quantification,” arXiv:2107.07511, 2021.

23. Apple, “NLEmbedding,” Natural Language framework documentation. [Online]. Available: <https://developer.apple.com/documentation/naturallanguage/nlembedding>

24. Apple, “Foundation Models,” framework documentation. [Online]. Available: <https://developer.apple.com/documentation/foundationmodels>
