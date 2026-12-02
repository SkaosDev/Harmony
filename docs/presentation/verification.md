# Harmony presentation sources and verification

The talk follows one guiding line: *a model trained on other people can't know you, so Harmony learns you, on your phone.* It has three parts:
- a 1:30 framing: the problem, then one pipeline with three numbered AI problems (① read your state, ② learn you, ③ score your songs);
- a 4:30 live demo, each step tagged with its problem;
- the deep dives: each AI problem as method → number, the software (on-device architecture, tests, speed), the pilot, how the results were kept honest, and a closing scoreboard.

The previous version, in Git history before this rewrite, put the demo first and gave every Phase 7 item its own place.

## What changed

- **Order.** The demo moves after slide 2, so the audience knows what to look for. Each technical slide carries a section tracker (① STATE · ② LEARNING · ③ SONGS · SOFTWARE · RESULTS).
- **Demo.** It now covers the full **Library**: the imported Spotify library, the MuSe share, search, MUSE and Estimated badges, and refresh with background scoring. It also covers the **Your answers** card in About & privacy (watch only against with your answers) and **Your week**, around the existing Stress path (check-in, plan curve, reason, What counts now, Did it fit?). The Debug scripted Stress queue stays off.
- **Merged.**
  - The model pipeline and the benchmark (slide 3).
  - The learning loops and the replay (slides 4–5).
  - The architecture and a new quality slide (slides 7–8): tests, Swift matching Python, latency against the 2 s requirement.
  - A new pilot slide with the M1 chart redrawn in shapes (slide 9).
- **Cut.** The Phase 7 scorecard slide; two adopted and two dropped tracks remain as examples on slide 10. Also cut: every "since Phase 7", and the UC Irvine and neural-network cards, which became one line each.
- **Data and timing.** The pilot numbers come from Cyprien's export of Dec. 2, analysed by `ml/pilot_analysis.py` (report §VII-H, Table X). The committed export fixture is synthetic, and no value from it is used. The latency comes from an earlier build (`ml/make_figures.py`, `LATENCY`). It covers neither network playback nor energy and memory use.

## Where to verify

| Presentation claim | Repository evidence |
|---|---|
| Problem, requirements, system overview | [Submission A](../submission-A.pdf), [Submission C](../Submission-C.md), [report](../main.tex) §I-D and §V-A |
| ① 282 students, 17 inputs, 0.534 → 0.597, best published ≈ 0.58, UC Irvine 0.496 | Report §VII-B, blog Table IV, [StateEstimator](../../app/Harmony/Core/State/StateEstimator.swift), [FeatureBuilder](../../app/Harmony/Core/State/FeatureBuilder.swift), [StateContributions](../../app/Harmony/Core/State/StateContributions.swift) |
| ② Personal offset, stress offset, bandit with a 15 % floor; replay 0.51 → 0.736 → ≈ 0.82, 0.797, within-person 0.56–0.60 | Report §VII-C, blog §III-F and Table VI, [PersonalLayer](../../app/Harmony/Core/Personal/PersonalLayer.swift), [CheckInRecorder](../../app/Harmony/Core/Personal/CheckInRecorder.swift), [QueueBandit](../../app/Harmony/Core/Queue/QueueBandit.swift) |
| ③ MuSe 11.4 % of 2,045 songs, import in 14.3 s, scoring in 158 s, Spearman 0.26 → 0.37 and 0.32 → 0.42 | Report §VI and §VII-D, blog §II-C and Table VII, [SongScorer](../../app/Harmony/Core/Scoring/SongScorer.swift), [MuseNeighbours](../../app/Harmony/Core/Scoring/MuseNeighbours.swift), [LibraryView](../../app/Harmony/Features/Library/LibraryView.swift) |
| 369 + 202 + 77 tests, Swift = Python to 10⁻⁶, 0.14 / 0.34 / 0.54 s against 2 s | Report §VII-A and §VII-G, `ml/make_figures.py` (`LATENCY`) |
| Pilot: 21 queues, 15 of 21 fit, 0.20 early skips, 217 of 220 hours, 33 of 41 answers, 0.76 against 0.58, +0.18 [−0.03, 0.38] | Report §VII-H and Table X, [protocol](../pilot-protocol.md), [analysis](../../ml/pilot_analysis.py) |
| Stress offset 0.775 against 0.560; confidence gate 0.828 against 0.776; minute-level network 1 of 5 folds; on-phone retraining lost 5 of 5 | Report §VII-E (tracks M2, M7, M4, M8) |
| Demo labels and seeded history | [HomeView](../../app/Harmony/Features/Home/HomeView.swift), [CheckInTexts](../../app/Harmony/Features/Home/CheckInTexts.swift), [PlayerView](../../app/Harmony/Features/Player/PlayerView.swift), [LibraryView](../../app/Harmony/Features/Library/LibraryView.swift), [Settings pages](../../app/Harmony/Features/Settings/SettingsPages.swift), [AnswersCard](../../app/Harmony/Features/Settings/AnswersCard.swift), [YourWeekView](../../app/Harmony/Features/Settings/YourWeekView.swift), [DemoMode](../../app/Harmony/App/DemoMode.swift) |

## Rehearsal and evidence still to validate

- Run the 4:30 demo on the actual iPhone and projection setup (TODO 4.13 stays open until then). Check these points:
  - the MuSe share and library size quoted in the Library step, and the artist to search;
  - the playback jump and the fit prompt;
  - the two-curve card in About & privacy and the matched-answers card in Your week (each needs 6 check-ins in 14 days);
  - the time needed to switch the projection.
- Record the demo on the final build. CSE 406 recommends a pre-recorded demo and asks for the video on the LMS.
- Check the spoken pace with the presenter: 1,786 words, at most about 136 words a minute outside the demo.

## Completed checks

- `build.py` asserts a contiguous timeline that ends at 15:00, with a demo of 5 minutes or less (4:30 here).
- Every number in the speech and on the slides was checked against `docs/main.tex` (§VII, Table X), the blog and `ml/make_figures.py`.
- Every demo label was found in the Swift sources:
  - Watch up to date, Energy right now?;
  - How stressed are you right now?, How does right now feel?;
  - found in MUSE., Title or artist;
  - Up next, Goal, Did it fit?, What counts now, Back to player;
  - About & privacy, Your answers, Watch only, With your answers;
  - Your week, Harmony matched, Your energy over the day.
- The eleven slides and the hidden backup were drawn to PNG from the generated file with the Aptos fonts shipped with PowerPoint, and checked for overflow and overlap. Only the arrow glyphs exceed their boxes, by a few pixels. The circled digits ① ② ③ are not in Aptos and fall back to another font. This version has not yet been opened in PowerPoint itself: open it once before the talk.

## Edit and regenerate

- [presentation.json](presentation.json) is the shared source for speech, timelines and action cues.
- [demo-preflight.txt](demo-preflight.txt) holds the setup and fallback instructions.
- [build.py](build.py) contains the editable PowerPoint diagrams and charts, including the architecture adapted from Submission C §V-A, Fig. 3. The plots are PowerPoint shapes drawn from the blog's Tables IV and VI, Table VII, the latency data and the report's Table X. Edit the slide data and annotations in `build.py`.
- `DEMO_AFTER` sets which slide the demo follows.
- The backup images come from [the existing blog captures](../blog/).

```powershell
python -m pip install python-pptx==1.0.2
python docs/presentation/build.py
```

This regenerates `Harmony.pptx`, `oral-script.md` and `demo-guide.md`. The normal show has eleven slides and a hidden backup. All eleven regular slides include presenter notes, with the live-demo cues on slide 2.
