# Harmony presentation sources and verification

The talk sells one idea: *a model trained on other people can't know you, so Harmony learns you, on your phone.* It runs in four parts:
- a 0:45 hook (slide 1): the racing heart the watch sees and the music app ignores, the four moments, and what Harmony is;
- a 5:00 live demo, from Home through the Library, a check-in, a Stress queue, What counts now, Did it fit?, the **Your answers** card and **Your week**;
- how it works: the architecture (slide 2), then the three AI parts: ① reading your body (slide 3), ② learning you, with the personal layer, the replay and the queue bandit (slides 4–6), and ③ knowing your songs (slide 7);
- ten days of real life (slide 8) and a closing slide with four results and the slogan (slide 9).

## What changed from the previous version

- **Order.** The demo now comes right after the hook. The architecture comes right after the demo, so the audience has seen the app before its parts are named.
- **Cut.**
  - The announcement of the outline.
  - The pipeline overview slide.
  - The software-quality slide: tests, Swift matching Python.
  - The "how we kept it honest" slide.
  - The within-person replay caveat.
  - The song-score agreement numbers.
  - The pilot caveats: learning switched on from day four, no queue on the clock model, the interval of the difference.
  - The medical disclaimer.

  These details stay in the report and the blog.
- **Added.**
  - A personal-layer slide: shared model + offset, Bayesian prior, online learning, uncertainty. Its results are the confidence gate, 0.776 → 0.828, and stress, 0.560 → 0.775.
  - A bandit slide with the three queue shapes and their mean reward in the pilot.
  - A step-by-step songs slide.
- **Words.** No "logistic regression" in the talk. The model is described as an explainable model with a personal baseline, benchmarked against boosted trees, neural networks and ensembles.
- **Tone and screens (last pass).**
  - The speech is written for a class that knows nothing of the project: casual, each term explained in one breath (AUROC as "0.5 is a coin flip, 1 is perfect", the bandit as a slot machine with three arms).
  - Each slide keeps only its message and one or two numbers.
  - There are no sources, blog references, footer lines or slide numbers on screen. The evidence is in the table below.
  - On screen, numbers are rounded to two decimals.
  - Each slide is one chart or diagram, its legend and its key figures. The "For you" confidence result is no longer in the talk.
  - No analogies (coin flip, slot machine): terms are explained directly.

## Where to verify

| Presentation claim | Repository evidence |
|---|---|
| EmoPhone: 282 Korean students, Fitbit, four weeks, 53,000 labelled moments; 17 inputs against the person's last 14 days | Report §I, Proposed Solution, and §VII-B, blog §III-B, [FeatureBuilder](../../app/Harmony/Core/State/FeatureBuilder.swift) |
| AUROC 0.534 → 0.597 on the held-out wave; best published about 0.58; boosted trees, MLPs and ensembles no better; 0.14 s per estimate | Report §VII-B, blog §III-B and Table IV, `ml/make_figures.py` (`LATENCY`) |
| Personal offset: sigmoid(z + b), MAP under a Gaussian prior, recent answers weigh more | Blog §III-F, [PersonalLayer](../../app/Harmony/Core/Personal/PersonalLayer.swift) |
| Slide 4, energy after a week: 0.52 shared, 0.82 learning from you (days 8–14, two answers a day) | Blog Table VI |
| Slide 4, stress: 0.56 shared, 0.78 learning from you (wave 3, days 4–14: 0.560 vs 0.775; days 8–14 in the simulation: 0.78) | Report §VII-E (M2) and Table of tracks, blog Phase 7 table |
| Replay: about 0.52 shared, 0.736 days 4–7, 0.82 days 8–14, 0.797 overall | Report §VII-C, blog Table VI |
| Slide 6: three actions (gradual, half-way at once, stay longer); linear Thompson sampling on the context [1, energy, pleasantness, stress], the model in the app; −11 % regret = 49.8 vs 55.8 after 500 queues in a synthetic world, against the earlier bandit without context; pilot mean rewards 0.60 / 0.77 / 0.89 (7 queues each) | [QueueTargets](../../app/Harmony/Core/Queue/QueueTargets.swift), [QueueBandit](../../app/Harmony/Core/Queue/QueueBandit.swift), `ml/phase7_bandit.py`, report §VII-E (R1) and Table X |
| MuSe 90,000 songs, 11.4 % of a 2,045-song library (one in nine); sentence-embedding neighbours plus an LLM with three same-artist songs, averaged; Spotify removed audio features in 2024 | Report §I, Proposed Solution, §VI and §VII-D, blog §II-C, [MuseNeighbours](../../app/Harmony/Core/Scoring/MuseNeighbours.swift), [SongScorer](../../app/Harmony/Core/Scoring/SongScorer.swift) |
| 0.34 s from tap to queue (median of 12, iPhone 16, 2,459 songs) | Report §VII-G, `ml/make_figures.py` (`LATENCY`) |
| Pilot: 21 queues on all 10 days, 33 of 41 check-ins, 15 of 21 fit (71 %), early skips 0.20; AUROC 0.58 shared, 0.76 personal, +0.18 | Report §VII-H and Table X, [protocol](../pilot-protocol.md), [analysis](../../ml/pilot_analysis.py) |
| Demo labels | [HomeView](../../app/Harmony/Features/Home/HomeView.swift), [CheckInTexts](../../app/Harmony/Features/Home/CheckInTexts.swift), [PlayerView](../../app/Harmony/Features/Player/PlayerView.swift), [LibraryView](../../app/Harmony/Features/Library/LibraryView.swift), [Settings pages](../../app/Harmony/Features/Settings/SettingsPages.swift), [AnswersCard](../../app/Harmony/Features/Settings/AnswersCard.swift), [YourWeekView](../../app/Harmony/Features/Settings/YourWeekView.swift) |

The +0.18 is a point estimate from one person and 28 labelled answers. Its 95 % interval, [−0.03, 0.38], is in the report and the blog, not on the slides.

## Rehearsal still to do

- Run the 5:00 demo on the actual iPhone and projection setup (TODO 4.13 stays open until then). Check these points:
  - the MuSe share and library size quoted in the Library step;
  - where the MUSE and Estimated badges are on screen together;
  - the jump to Goal and the fit prompt;
  - the Your answers and Your week cards, which need 6 check-ins in 14 days;
  - the time needed to switch the projection.
- Record the demo on the final build. CSE 406 recommends a pre-recorded demo and asks for the video on the LMS.
- Check the pace with the presenter: 1,402 words, about 100 words a minute after the demo, so there is room to point at the slides and breathe.

## Completed checks

- `build.py` asserts a contiguous timeline that ends at 15:00, with a demo of 5 minutes or less (5:00 here).
- Every number in the speech and on the slides was checked against `docs/main.tex`, the blog, `ml/make_figures.py` and the Swift sources above.
- The nine slides and the hidden backup were drawn to PNG from the generated file with the Aptos fonts shipped with PowerPoint, and checked for overflow and overlap. Only the arrow glyphs exceed their boxes, by a few pixels. The circled digits ① ② ③ are not in Aptos and fall back to another font. This version has not yet been opened in PowerPoint itself: open it once before the talk.

## Edit and regenerate

- [presentation.json](presentation.json) is the shared source for speech, timelines and action cues.
- [demo-preflight.txt](demo-preflight.txt) holds the setup and fallback instructions.
- [build.py](build.py) draws the diagrams and charts as editable PowerPoint shapes. `DEMO_AFTER` sets which slide the demo follows.
- The backup images come from [the existing blog captures](../blog/).

```powershell
python -m pip install python-pptx==1.0.2
python docs/presentation/build.py
```

This regenerates `Harmony.pptx`, `oral-script.md` and `demo-guide.md`. The normal show has nine slides and a hidden backup (slide 10). All nine slides include presenter notes, with the live-demo cues on slide 1.
