# Harmony presentation sources and verification

The new presentation is a 45-second introduction, a 4:35 live walkthrough, a technical explanation and a final product conclusion. The previous script remains at [docs/oral-presentation.md](../oral-presentation.md). The audited remote `main` revision was `c13cd126d54ad78d9b4d4a89249123d2e30426bd`. The local branch differed from it only by the previous script commit at the start of the work.

## What changed

- The Wind-down demo now precedes the technical explanation. It shows the recommendation, the planned and selected song energies, the input contributions, explicit feedback and the effect of prepared check-in history. The demo avoids the optional scripted Stress queue in the video build.
- The presentation centers on the active local offset and the contextual queue bandit. The offset is fitted when the app requests a personal estimate and uses a rolling window. The 17 base weights remain fixed. Full Core ML fine-tuning is a manually triggered shadow experiment in Debug. Its saved comparison is never read by the live recommendation path. The separate once-per-day song rescoring retries eligible tracks and is unrelated to health model training.
- Phase 7 adds grouped explanations, the queue trajectory, the optional stress check-in, uncertainty-aware suggestions, contextual strategy selection, track preferences by situation, guarded in-session replanning, improved song estimates and the weekly view. The demo focuses on the trajectory and explanations. The new slide visuals trace the health and music boundaries and show both learning paths. Where available the app can rephrase explanations with on-device Apple Intelligence, with fixed text as the fallback.
- The feasibility pilot and offline evaluations have distinct roles. A day-six device update and its verification are documented. No final aggregate for skips, fit, personal-model AUROC or watch coverage was present on the audited main, and the committed pilot export fixture is synthetic. No values from it are used. The earlier iPhone latency measurements are labelled separately and do not cover network playback, a current-build benchmark, or energy and memory consumption.

## Where to verify

| Presentation claim | Repository evidence |
|---|---|
| Original problem, requirements and progression | [Submission A](../submission-A.pdf), [Submission B](../Submission-B.md), [Submission C](../Submission-C.md), [project report](../main.tex) |
| Phase 7 decisions and experiments | [TODO Phase 7](../TODO.md), [Phase 7 design](../superpowers/specs/2026-11-30-phase7-design.md), [project notes](../PROJECT.md), [blog tables IV and VI and Phase 7](../../index.md), [SGD experiment](../../ml/phase7_sgd.py) |
| Watch inputs, phone-side inference and contributions | [HealthKitProvider](../../app/Harmony/Services/Health/HealthKitProvider.swift), [CurrentState](../../app/Harmony/Core/State/CurrentState.swift), [FeatureBuilder](../../app/Harmony/Core/State/FeatureBuilder.swift), [StateEstimator](../../app/Harmony/Core/State/StateEstimator.swift), [StateContributions](../../app/Harmony/Core/State/StateContributions.swift), [HarmonyStore](../../app/Harmony/Core/Models/HarmonyStore.swift) |
| Active learning and the Debug-only experiment | [CheckInRecorder](../../app/Harmony/Core/Personal/CheckInRecorder.swift), [PersonalLayer](../../app/Harmony/Core/Personal/PersonalLayer.swift), [QueueStart](../../app/Harmony/Core/Personal/QueueStart.swift), [EnergyShadow](../../app/Harmony/Core/Personal/EnergyShadow.swift), [Debug button](../../app/Harmony/Features/Debug/EnergyShadowDebugSection.swift) |
| Strategy selection, song estimates and playback | [QueueBandit](../../app/Harmony/Core/Queue/QueueBandit.swift), [QueueMaker](../../app/Harmony/Core/Queue/QueueMaker.swift), [PlayerController](../../app/Harmony/Features/Player/PlayerController.swift), [SongScorer](../../app/Harmony/Core/Scoring/SongScorer.swift), [Worker client](../../app/Harmony/Services/WorkerClient.swift), [ReasonRewriter](../../app/Harmony/Core/Queue/ReasonRewriter.swift) |
| Demo labels and seeded history | [HomeView](../../app/Harmony/Features/Home/HomeView.swift), [CheckInSheet](../../app/Harmony/Features/Home/CheckInSheet.swift), [PlayerView](../../app/Harmony/Features/Player/PlayerView.swift), [Settings pages](../../app/Harmony/Features/Settings/SettingsPages.swift), [DemoMode](../../app/Harmony/App/DemoMode.swift) |
| Pilot and limits | [Protocol §7 and amendments §10.6–10.7](../pilot-protocol.md), [pilot export](../../app/Harmony/Core/Pilot/PilotExport.swift), [analysis](../../ml/pilot_analysis.py) |

## Rehearsal and evidence still to validate

- Run the four-minute-thirty-five-second demo on the actual iPhone and projection setup. Verify current watch data, the playback jump, the fit prompt, the visible split in the prepared learning curve, and the time required to switch projection. The screen paths were checked against Swift source.
- Confirm any proposed final pilot numbers against the participant’s approved aggregate export and report before presenting them. Ask the participant to confirm the recorded device-update observation if the class expects first-hand testimony. No outcome comparison is inferred from the upgrade.
- Check the spoken pace with the presenter. The script assigns one narrator, as in the previous version, and leaves timed space for app actions.

## Completed checks

- The final GitHub check returned the same `main` revision as the initial fetch. The local branch and the previous script commit were preserved.
- Microsoft PowerPoint opened the file and rendered the regular slides. The revised architecture, shared-model benchmark and chronological learning replay were exported for visual inspection. The hidden backup was also checked.
- The PowerPoint archive and the hidden-slide flag passed validation. The nine sets of speaker notes and the demo wording were checked against the shared source. The timeline is contiguous and totals 15:00, with 4:35 assigned to the demo.

## Edit and regenerate

[presentation.json](presentation.json) is the shared source for speech, timelines, and action cues. [demo-preflight.txt](demo-preflight.txt) holds setup and fallback instructions. [build.py](build.py) contains the editable PowerPoint diagrams, including the architecture adapted from Submission C §V-A, Fig. 3. Slides 4 and 6 embed high-resolution exports of the original [shared-model benchmark](../figures/eval.svg) and [chronological learning replay](../figures/learning.svg) from the blog. Edit those plots in [ml/make_figures.py](../../ml/make_figures.py) and refresh the copies in [figures](figures/) from the matching PDFs with the commands below. Backup images come from [the existing blog captures](../blog/).

```powershell
pdftoppm -scale-to 2000 -singlefile -png docs/figures/eval.pdf docs/presentation/figures/eval
pdftoppm -scale-to 2400 -singlefile -png docs/figures/learning.pdf docs/presentation/figures/learning
```

```powershell
python -m pip install python-pptx==1.0.2
python docs/presentation/build.py
```

This regenerates `Harmony.pptx`, `oral-script.md` and `demo-guide.md`. The normal show has nine slides and a hidden backup. All nine regular slides include presenter notes, with the live-demo cues in slide 1.
