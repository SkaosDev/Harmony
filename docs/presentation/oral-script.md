# Harmony oral presentation

*15:00 total · 4:35 live demo · 1,805 spoken words by whitespace count.*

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

*On screen — Seven iPhone modules adapted from Submission C, Fig. 3. The watch, offline training, Spotify and the scoring Worker sit outside the iPhone boundary.*

*Presenter cue — Switch back to PowerPoint. Start with Apple Watch → Health connector → State estimate → Queue engine. Point to the store and screens, then trace the two separate paths out to the music services.*

Follow the watch readings across the top. The health connector reads them through HealthKit, keeps raw samples in memory while it processes them, and saves hourly and nightly summaries. The state module combines the shipped Core ML model with local check-ins. The queue engine uses that estimate, your chosen situation and stored feedback to select tracks and return a reason to the player. The same store keeps each session’s feedback so it is available when we build the next queue.

On the right, two separate modules handle music. The music connector imports the library and hands playback to Spotify. The song scorer uses MuSe locally. If it needs the Worker, it sends song metadata and any public reference tracks. The phone keeps health readings and check-ins inside this boundary.

We train the shared model offline and ship it with the app. The active personal fit is small enough to run when it’s needed. Separate health and music interfaces let us test the same logic with real or demo data.

*Advance to slide 3 at 6:30.*

## Slide 3 · From watch readings to an energy estimate · 6:30–7:40 · 1:10

*On screen — EmoPhone training path above a four-step runtime path. A clock-only branch handles missing recent heart rate.*

*Presenter cue — Start with the paired watch data and self-reports, then follow the live pipeline and its fallback.*

To build the first estimate, we used EmoPhone. It pairs Fitbit recordings with short answers that students gave about how they felt at the time. Our target was whether someone reported being more activated than their own usual level. On the phone, we turn the watch readings into seventeen inputs. These include time of day, recent heart rate and steps, and last night’s sleep. Where history allows, we compare recent readings with the person’s previous fourteen days. The same heart rate can mean very different things for two people.

Our training watch sampled more often than the Apple Watch, so we tested using one reading every five minutes. On the first wave the result barely moved. The app can fill missing features with training medians. With no heart-rate reading in the last thirty minutes it uses the clock-only model. Shared test cases check that Swift builds the same inputs and predictions as Python.

*Advance to slide 4 at 7:40.*

## Slide 4 · The watch adds a modest signal · 7:40–8:55 · 1:15

*On screen — Blog Fig. 5 shows all four feature sets. Grey points and whiskers are cross-validation results, blue diamonds are the held-out wave, and the UC Irvine transfer result is separate.*

*Presenter cue — Point to the chance line at 0.50 and explain the two series. Follow the blue diamonds down the four rows. Finish on the separate UC Irvine card.*

This graph asks how much the watch adds beyond the clock. AUROC measures how often an above-usual answer ranks higher than a below-usual one. Point five is chance. The grey dots show the mean of five validation folds that kept whole participants together. The whiskers show how much the scores varied across folds. Each blue diamond is a score from a separate wave we held back and tested once.

Follow the blue diamonds. The clock scored point five three four. Heart rate brought it to point five seven. Adding steps and sleep gave us a smaller gain. Keeping four unnormalized heart-rate and step features brought the final logistic model to point five nine seven. Larger models offered no clear validation gain.

On a separate UC Irvine dataset with different people, devices and rating scales, performance was around chance. The watch gives us a starting point. To learn the listener’s usual, we needed their answers.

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

*On screen — Blog Fig. 7 shows learning at one, two or four answers a day and whole-period comparisons for two answers a day. A separate callout covers the Debug Core ML challenger.*

*Presenter cue — Say “offline replay” first. On the left, compare the thick blue line with the grey baseline. On the right, point to the app question versus the clock-only starting model. Finish on the Debug callout.*

In this offline replay, each prediction could use only earlier EmoPhone answers. On the left, grey is the shared model and thick blue is the personal fit with two answers a day. Both start around point five one. Blue rises to point seven four on days four to seven and point eight two on days eight to fourteen. With four answers a day it learns sooner. With one it takes longer.

On the right, the personal fit reaches nearly point eight across the full period even from a clock-only model. That points to the answers as the main source of the gain. These scores pool participants in the replay. An earlier analysis within individuals found a smaller gain.

We also tried updating the energy model’s weights. It lost to the offset in all five offline folds. The iPhone can run that experiment from Debug. Everyday queues use the lightweight refit.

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
