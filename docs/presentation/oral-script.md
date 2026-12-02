# Harmony oral presentation

*15:00 total · 4:35 live demo · 1,818 spoken words by whitespace count.*

Use one presenter throughout, as in the previous script. If someone else drives the demo, keep the narration with the presenter and use the same cues. Speak the unlabelled paragraphs. The slide titles, times, and italicized cues are for rehearsal.

## Slide 1 · Harmony learns from you · 0:00–0:45 · 0:45

*On screen — Harmony title, smartwatch → iPhone → music library, and the privacy line.*

*Presenter cue — Point to the smartwatch first. On the last line, switch to the mirrored iPhone with Settings open.*

What if your smartwatch could help pick the right first song? And what if the next queue could learn from this one?

Harmony turns heart rate, movement and sleep into a starting point for a short queue from your own music library. You choose where the music should take you. Over time, your check-ins and listening choices help Harmony learn how to get you there. The health processing and learning happen on the iPhone.

The implementation you’ll see uses an Apple Watch and Spotify. Let’s try it at the end of a busy day. I want to wind down, but I’m still wide awake.

## Live demo · The authorized inputs · 0:45–1:25 · 0:40

*On screen — Settings → Health data → Home*

*Presenter cue — Start on Settings. Tap **Health data**. Point at **Heart rate**, **Steps** and **Sleep**, their permission badges and day counts. Tap the back arrow and then **Home**. Pause briefly on the watch-status badge.*

Here I’ve already given Harmony permission to read heart rate, steps, and sleep through Apple Health. The watch recorded that history before the demo. These counts tell me what’s available. Harmony uses those readings on this phone to work out what’s usual for me.

The watch gives Harmony a starting point. I can give it a better idea of how I’m doing with a quick answer.

*Transition — On Home, point at the check-in row.*

## Live demo · Give it a check-in · 1:25–2:05 · 0:40

*On screen — Home → Energy right now*

*Presenter cue — Tap **Energy right now?**. Tap the sixth of the seven energy positions and leave the optional questions blank. Tap **Save** before starting a queue. Wait until the sheet closes.*

I’ll say my energy is fairly high. The mark shows my previous answer. I can leave the other questions blank. I’m doing this before starting the music, so this answer describes how I feel going in.

That answer is stored on the iPhone. The personalization you’ll see comes from a history of earlier answers. Now I’ll tell Harmony what I want from the music.

*Transition — Point to **Wind-down** when the sheet closes.*

## Live demo · Play music that meets the moment · 2:05–3:00 · 0:55

*On screen — Home → Wind-down player*

*Presenter cue — Tap **Wind-down** once. Wait for the track and queue chart. If audio is routed, let it play for about three seconds under silence. Point at track and artist, then the dashed **Plan**, the **Songs** dots and the **Now** dot. Keep an eye on the track timer.*

I choose Wind-down. Here’s the first track it chose. Harmony starts with my library. The dashed line is the energy Harmony is aiming for at each position, and the dots are the scores of the songs it chose. The green dot shows where we are now.

I set the direction when I tapped Wind-down. Harmony picked a place to start and looked for songs close to that plan. A good first song can still have some energy. The rest of the queue can take me somewhere calmer.

*Transition — Point at the reason beneath the controls.*

## Live demo · Explain the recommendation · 3:00–3:45 · 0:45

*On screen — Player → What counts now*

*Presenter cue — Tap the reason row with the chevron. Point to one visible contribution bar, then **Your answers** if displayed. Tap **Back to player** and leave the player visible.*

I can tap the reason to see what counts right now. These bars show how groups of inputs moved the estimate. A bar can push it toward more energy or less energy. The screen keeps the underlying readings private while still giving me a way to understand why the queue starts here.

The estimate is only part of the story. I can also tell Harmony whether the music actually fit.

*Transition — On return, point to **Up next**; the next step demonstrates explicit feedback.*

## Live demo · Give feedback on the music · 3:45–4:25 · 0:40

*On screen — Player → Up next → Did it fit?*

*Presenter cue — Tap **Up next**. Tap the last track row, then **Back to player**. Wait for the last track to be current, tap **Next** once and, on **Did it fit?**, tap **Yes** for this demonstration. If the last track is already current, omit the jump. If feedback fails to appear by 4:10, pause and close, then use the fallback line.*

These are the songs Harmony lined up. I’ll jump to the last one so we can see what the app asks when the queue ends. A fit answer gives Harmony a direct signal. Skips and likes also give it feedback over time. That helps it learn the way I like the music to change.

*Transition — From the tab bar, open **Settings**. Fallback line: “At the end of a queue, Harmony asks whether it fit. That answer helps choose the pace next time.”*

## Live demo · See what several days of answers changed · 4:25–5:20 · 0:55

*On screen — Settings → About & privacy → Your answers*

*Presenter cue — Tap **Settings**, then **About & privacy**. Find the **Your answers** card below **Your data**. Point to the grey **Watch only** line and the green **With your answers** line, then the answer markers. At 5:20 return projection to slide 2.*

This is the history I prepared before the demo. The grey line shows what the shared estimate gave us. The green line adds what Harmony had learned from this person’s previous answers. The gap shows how those answers can change the starting point.

One answer can join the history, and the recent ones gradually count more. That gives us a queue that can adapt across sessions, with the learning happening on this phone. Let’s look at how we built that.

*Transition — On “Let’s look at how we built that”, unmirror or switch input, then show slide 2.*

## Slide 2 · Health AI stays on the iPhone · 5:20–6:30 · 1:10

*On screen — Device boundary with HealthKit and local storage, state and learning, and queue selection. Separate arrows for the watch, Spotify and the scoring Worker.*

*Presenter cue — Switch back to PowerPoint on this slide. Trace the health path inside the phone, then point to the two music-service arrows.*

What you just saw comes from two data paths. With permission, HealthKit gives Harmony access to readings from the watch. We process raw samples in memory and keep hourly and nightly summaries. SwiftData also stores the check-ins and playback events used by the local learning code. The shared model was trained offline on research data and ships with the app. Using it and adapting it to this listener requires no AI server.

There are network calls on the music side. Spotify handles sign-in, library access and playback. When a song needs a score, our Cloudflare Worker receives its title and artist metadata and may receive public catalog examples from the same artist. Health readings and check-ins stay out of those requests.

The two provider interfaces let us plug real or demo data into the same recommendation logic. That made missing-watch and playback cases reproducible in testing. We also kept the active fit small and avoided a training job running in the background. That limits the computation we add to each interaction.

*Advance to slide 3 at 6:30.*

## Slide 3 · From watch readings to an energy estimate · 6:30–7:40 · 1:10

*On screen — EmoPhone training path above a four-step runtime path. A clock-only branch handles missing recent heart rate.*

*Presenter cue — Start with the paired watch data and self-reports, then follow the live pipeline and its fallback.*

To build the first estimate, we used EmoPhone. It pairs Fitbit recordings with short answers that students gave about how they felt at the time. Our target was whether someone reported being more activated than their own usual level. On the phone, we turn the watch readings into seventeen inputs. These include time of day, recent heart rate and steps, and last night’s sleep. Where history allows, we compare recent readings with the person’s previous fourteen days. The same heart rate can mean very different things for two people.

Our training watch sampled more often than the Apple Watch, so we tested using one reading every five minutes. On the first wave the result barely moved. The app can fill missing features with training medians. With no heart-rate reading in the last thirty minutes it uses the clock-only model. Shared test cases check that Swift builds the same inputs and predictions as Python.

*Advance to slide 4 at 7:40.*

## Slide 4 · The watch adds a modest signal · 7:40–8:55 · 1:15

*On screen — Held-out EmoPhone wave results for clock, clock plus heart rate, and the 17-input model. Cross-validation and external-transfer results alongside.*

*Presenter cue — Read across the three benchmark rows. Use the external result to motivate the personal layer.*

The first experiment asked how much the watch adds beyond the clock. We kept each person’s answers together in cross-validation, then tested on a whole wave of data we’d held back. We used AUROC. Think of it this way. Pick one answer above someone’s usual and one below. How often does the model rank the above-usual answer higher? A score of point five is chance.

On the held-out wave, the clock alone scored point five three four. Adding heart rate brought it to point five seven zero. The final seventeen-input logistic regression got to point five nine seven. Boosted trees and a small neural network offered no clear gain across the validation splits. Minute-by-minute inputs also missed the criterion for replacing the shipped model.

On a separate UC Irvine dataset with different people, devices and reporting scales, the model scored around chance. That modest and fragile signal is why we built a second way to learn from the person holding the phone.

*Advance to slide 5 at 8:55.*

## Slide 5 · Each session feeds two learning loops · 8:55–10:30 · 1:35

*On screen — Circular loop from observe to recommend to respond to learn, with separate check-in and listening-feedback branches.*

*Presenter cue — Follow the loop clockwise. Point to the check-in and listening branches separately before returning to Recommend.*

Harmony works on day one with the shared estimate. Given enough watch history, it uses the current estimate’s rank among your recent estimates as the queue’s starting energy. Otherwise, it uses the shared probability directly. Once you’ve answered enough check-ins, the personal layer can take over that starting point.

Here’s what it learns. Each new energy answer is compared with your earlier answers, once there are at least five in the previous fourteen days. That comparison gives us a label for above your usual. For the queue to use the personal estimate, it needs five usable labelled answers. Check-ins recorded near a queue can be kept without being used for learning, so the music itself is less likely to bias the fit.

When the app needs a fresh estimate, it refits one number, an offset that adjusts the shared model’s prediction. A prior keeps the shift small when evidence is sparse, and recent answers count more. The fit takes five numerical steps over a short window. The shared weights stay fixed. There’s no scheduled full-model retraining behind this flow.

The other loop listens to what you do with the music. A contextual bandit picks among three ways of shaping a queue. It learns separately by situation from fit answers, skips, completions and likes, and it still tries different approaches. When you come back, both loops have new evidence to work with.

*Advance to slide 6 at 10:30.*

## Slide 6 · A small refit learned more from sparse answers · 10:30–11:40 · 1:10

*On screen — Grouped chart of chronological EmoPhone replay. Shared model and fitted offset at days 4–7 and 8–14, plus a separate callout on the Debug Core ML challenger.*

*Presenter cue — Say “offline replay” before pointing to the bars. Then point to the challenger callout.*

We replayed the EmoPhone answers in time order and simulated two check-ins a day. Each prediction could use only answers that came before it. By days four to seven, the shared estimate scored point five three four and the personal offset scored point seven three six. By days eight to fourteen the scores were point five one six and point eight two zero. These are pooled results across participants. An earlier within-person analysis found a smaller gain, so we treat the replay as evidence for the design choice.

We also built a Core ML version that fine-tunes a copy of the energy model on the phone. The comparable offline weight-update experiment underperformed the offset in all five folds. The implementation is still useful as a feasibility test. In a Debug build, the Train now button fits the copy using recent labelled answers and saves the comparison. Queues continue to use the lightweight refit.

*Advance to slide 7 at 11:40.*

## Slide 7 · The queue adapts while you listen · 11:40–12:55 · 1:15

*On screen — Track-scoring flow from MuSe lookup to estimates. Queue rules below, with the three strategy choices and the guarded two-skip response.*

*Presenter cue — Follow the scoring path first, then trace the two arrows from the listener’s feedback.*

The state tells us where to start. The library tells us what we can play. We score tracks on energy and positivity. MuSe, a public catalog based on listener tags, matched eleven percent of a team member’s roughly two thousand tracks. That gap is why the app requests metadata-based estimates, with same-artist reference tracks when available. It can also find similar MuSe entries locally using text embeddings and blends those estimates with the language model’s score. The blend agreed better with MuSe in the benchmark. The tags and estimates are both imperfect descriptions of the music.

Harmony then finds songs near each step of the energy plan and uses feedback from the same situation to adjust track preferences. Two quick skips in a row can also trigger a one-time rethink of the remaining queue, provided there’s a viable replacement. That’s a response to this session. The offset and the bandit carry information into later ones.

*Advance to slide 8 at 12:55.*

## Slide 8 · What we verified on a real iPhone · 12:55–14:10 · 1:15

*On screen — One-person pilot timeline and separate device-performance measurements from an earlier benchmark build.*

*Presenter cue — Point to the two pilot updates, then to the earlier performance benchmark. Keep the distinction between feasibility and outcome visible.*

We ran a one-week feasibility pilot with one team member using an Apple Watch. Both learning loops became active on the first evening. On day six, we installed the Phase Seven build over the participant’s existing app. The protocol records that the stored counts were preserved and that the Debug training run and the local weekly summary were checked on that phone. That tells us the more recent implementation ran on a real device with its history intact.

We also measured responsiveness on an earlier iPhone sixteen build. The median time to show the queue was point three four seconds across twelve library-only runs. A fresh state estimate was measured separately at about point one five seconds. Spotify playback is a separate step. Those timings come from the earlier benchmark build.

The pilot tracks early skips, fit answers, check-in predictions and watch coverage. We don’t have a verified final aggregate to present here. With one participant and a build change during the week, it is a feasibility check.

*Advance to slide 9 at 14:10.*

## Slide 9 · Harmony learns from you. Your health data stays yours. · 14:10–15:00 · 0:50

*On screen — Three product outcomes, from smartwatch signal to familiar music to feedback that updates the next choice.*

*Presenter cue — Pause briefly between the two closing lines and hold on the slide.*

We started with one question. What should play first when you want to wind down? Harmony answers with music you know, a starting point informed by your smartwatch, and a queue that takes you toward the goal you chose.

What we built is a complete flow from watch readings and check-ins to music, explanations and feedback. Each session can inform the next one. Keeping the state model small and the personal fit local let us put that learning inside the iPhone app, alongside controls for your data.

You choose the moment. Harmony learns from you. Your health data stays yours.

## Untimed backup

Slide 10 is hidden during the normal show. It contains archived app captures. Use it only if the prepared recording and the live or bundled demo are unavailable. Return to slide 2 at 5:20. See the [demo guide](demo-guide.md) for the exact fallback lines.
