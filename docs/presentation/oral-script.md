# Harmony oral presentation

*15:00 total · 4:35 live demo · 1,816 spoken words by whitespace count.*

One presenter throughout, phone mirrored for the demo. Speak the plain paragraphs. In the demo, each ▶ line is what you do on the iPhone, and the paragraph under it is what you say while doing it. Slide titles, times and italic cues are for rehearsal.

## Slide 1 · Harmony learns from you · 0:00–0:45 · 0:45

*On screen — Harmony title, smartwatch → iPhone → music library, and the privacy line.*

*Presenter cue — Point to the smartwatch, the iPhone, then the library. On "Let me show you", switch the projection to the mirrored iPhone, already open on Settings.*

Hi everyone, we're team FireStarter. When you're tired or stressed, you don't want to scroll through playlists, and your music app knows nothing about how your body is doing.

Harmony reads heart rate, steps and sleep from your smartwatch and guesses whether you're more or less energetic than usual. Then it plays a short queue from your own library, toward the moment you pick, and it learns from your answers and skips, all on the iPhone.

Let me show you. It's the end of a long day: I want to wind down, but I'm still wide awake.

## Live demo · What Harmony can read · 0:45–1:20 · 0:35

*On screen — Settings → Health data → Home*

> ▶ Settings is open. Tap **Health data**.

Here's Harmony on an iPhone paired with an Apple Watch. Health data shows what it's allowed to read: heart rate, steps and sleep, and how many days of each it has.

> ▶ Tap the back arrow, then the **Home** tab. Point at the **Watch up to date** badge.

Watch up to date means there's a heart-rate reading from the last 30 minutes. All of this is read from Apple Health, on the phone.

## Live demo · One quick answer · 1:20–1:55 · 0:35

*On screen — Home → Energy right now*

> ▶ Tap **Energy right now?**.

Before the music, a quick question: energy right now? Harmony also asks it by notification, twice a day at most.

> ▶ Tap the sixth of the seven positions, one step below **High**. Leave the two optional questions empty. Tap **Save**.

I'm still pretty wired, so I'll go high. The small mark shows my last answer. I answer before the music on purpose: Harmony doesn't learn from answers given during a queue or in the hour after, so the music can't bias them.

## Live demo · A queue for this moment · 1:55–2:55 · 1:00

*On screen — Home → Wind-down → player*

> ▶ Point at the tile marked **For you**, then tap **Wind-down** once.

One tile is marked For you: that's Harmony's suggestion for right now. But I choose, and tonight it's Wind-down.

> ▶ Wait for the player. Stay quiet for two or three seconds while the music starts, then turn the volume down. Point at the song and the artist.

The queue was ready in about a third of a second. It plays through Spotify, and every song comes from my own library.

> ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot.

The dashed line is the plan: the energy Harmony aims for at each song. It starts from its guess of my energy now and moves down toward calm. The circles are the songs it picked, as close to the plan as my library allows, and the green dot is where we are.

> ▶ Point at the sentence under the controls.

This sentence says why the queue starts here.

## Live demo · What counts now · 2:55–3:35 · 0:40

*On screen — Player → What counts now*

> ▶ Tap that sentence, the one ending with a chevron.

If I tap it, I see what counts now.

> ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends.

Each bar is a group of inputs: time of day, heart rate, steps, sleep, and my answers once there are enough. Right means more energy than my usual, left means less. The model is a logistic regression, so each bar is that group's exact share of the score. And it never shows my heart rate or my sleep, only a direction.

> ▶ Tap **Back to player**.

Back to the player.

## Live demo · Did it fit? · 3:35–4:25 · 0:50

*On screen — Player → Up next → Did it fit?*

> ▶ Tap the **Up next** icon, right of the sentence.

Up next shows the whole queue, three to five songs. The first one is playing, and the last one is marked Goal: that's where the queue should leave me.

> ▶ Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song before tapping anything else.

I won't make you wait for every song, so let's jump to the end.

> ▶ Tap **Next**. On **Did it fit?**, tap **Yes**.

At the end, Harmony asks: did it fit? It also counts skips in the first 30 seconds, songs played to the end, and likes, and learns the pace I like for each moment: move gradually, move early, or stay with my energy a bit longer.

*If it fails — No **Did it fit?** by 4:15: close the player, open **Settings**, and say: "At the end of every queue, Harmony asks: did it fit? That answer helps it pick the pace next time."*

## Live demo · What my answers changed · 4:25–5:20 · 0:55

*On screen — Settings → About & privacy → Your answers*

> ▶ Tap the **Settings** tab, then **About & privacy**.

Last stop, About & privacy. It says it plainly: health data stays on the phone, and only song titles and artists go to our scoring service.

> ▶ Scroll down to the **Your answers** card. Point at the grey **Watch only** line, then the green **With your answers** line.

This card shows what Harmony learned from my answers over two weeks. Grey is the watch model alone. Green is the same estimate after learning from my answers, and the gap is the personal part.

> ▶ Point at the marks under the chart, then at the right end, **Today**.

Each mark is one answer, above or below my usual, and the answer I just gave is now part of it. Recent answers count most; older ones fade within a few days.

> ▶ On the last sentence, switch the projection back to PowerPoint, slide 2.

That's the app. Now let's look inside.

## Slide 2 · Health AI stays on the iPhone · 5:20–6:30 · 1:10

*On screen — Seven iPhone modules adapted from Submission C, Fig. 3. The watch, offline training, Spotify and the scoring Worker sit outside the iPhone boundary.*

*Presenter cue — Back on PowerPoint. Trace the top row from Apple Watch to State estimate, go down to Queue engine and Local store, then follow the blue arrows out to Spotify and the Worker.*

Here's what you just saw, from the inside. The model and the song table are built offline in Python; everything in the green box runs on the iPhone, in Swift.

Along the top, the health connector reads heart rate, steps and sleep through HealthKit. Raw samples stay in memory; we only store hourly and nightly summaries. The state estimate runs our Core ML model on 17 features and adjusts it with your check-ins. The queue engine turns that estimate, your moment and your past feedback into a queue and its reason.

On the right, music. Spotify gives us the library and plays the songs. Songs missing from the MuSe table go to our Cloudflare Worker, which holds the language-model key. It gets titles and artists, plus a few public reference songs, never health data.

Health and music sit behind interfaces, so the same logic runs on real data, demo data and in our tests.

*Advance to slide 3 at 6:30.*

## Slide 3 · From watch readings to an energy estimate · 6:30–7:40 · 1:10

*On screen — EmoPhone training path above a four-step runtime path. A clock-only branch handles missing recent heart rate.*

*Presenter cue — Start top left with the training data, follow the four steps of the bottom row, and end on the amber fallback line.*

Let's zoom in on that estimate. We trained it on EmoPhone: 282 Korean students wore a Fitbit for four weeks and answered short questions about how they felt, about seven times a day. The label: was this answer above or below that person's usual?

On the phone, it's four steps: read heart rate, steps and sleep; compare them with your own last 14 days, because the same heart rate means different things for different people; build 17 inputs, including the time of day; and estimate the chance that you're above your usual energy.

The Fitbit measures heart rate every 5 seconds, the Apple Watch every few minutes, so we trained on one reading every 5 minutes, and the score barely moved. With no heart rate in the last 30 minutes, the app falls back to a clock-only model. Shared test files check that Swift and Python give the same inputs and predictions.

*Advance to slide 4 at 7:40.*

## Slide 4 · The watch adds a modest signal · 7:40–8:55 · 1:15

*On screen — Redrawn from blog Fig. 5 and Table IV. Four feature sets, grey points and whiskers for cross-validation, green diamonds for the held-out wave, and a separate UC Irvine result.*

*Presenter cue — Point at the 0.50 chance line first. Explain grey and green, go down the green diamonds row by row, and finish on the amber Transfer test card.*

Does the watch help? We measure with AUROC. Take one moment above your usual and one below: AUROC is how often the model ranks them the right way round. 0.5 is a coin flip, 1 is perfect. Every test uses people the model never saw. Grey is cross-validation over five folds. Green is a third wave we kept closed and opened only once, at the end.

Follow the green diamonds. The clock alone gets 0.534, because energy follows the time of day. Heart rate brings it to 0.570, and steps and sleep add a little. The final model, with 17 inputs, reaches 0.597. A neural network on minute-by-minute heart rate and steps didn't beat it, so we kept a small logistic regression we can explain.

On another dataset, UC Irvine, with other people and devices, it scores 0.496, which is chance. So the watch gives a modest head start on day one. To learn your usual, Harmony needs your answers.

*Advance to slide 5 at 8:55.*

## Slide 5 · Each session feeds two learning loops · 8:55–10:30 · 1:35

*On screen — Circular loop from observe to recommend to respond to learn, with separate check-in and listening-feedback branches.*

*Presenter cue — Follow the loop clockwise from Observe. At Respond, go down to the green check-in card, then the blue playback card, and end on Use it next time.*

That's why Harmony has two learning loops. On day one, with no answers, the queue starts from your rank: how today's estimate compares with your own estimates over the past two weeks. Without enough watch history, it uses the shared probability directly.

Loop one is the check-ins, like the one I just gave. Each energy answer is compared with the average of your answers from the last 14 days, once there are at least five. That gives a label: above or below your usual. Answers given during a queue or in the hour after are left out, and after five labels, the personal estimate sets the starting point.

It learns one number: an offset added to the shared model's score, fitted as a small Bayesian logistic model. A prior keeps it near zero while evidence is thin, and recent answers weigh more, so it forgets in about two days. Five Newton steps, on the phone; the shared weights never change.

Loop two is the music. A Thompson-sampling bandit picks one of three ways to shape a queue: gradual, early move or longer match. It learns per moment from did-it-fit, skips and likes, and each way keeps at least a 15% chance, so it keeps exploring.

*Advance to slide 6 at 10:30.*

## Slide 6 · A small refit learned more from sparse answers · 10:30–11:40 · 1:10

*On screen — Redrawn from blog Fig. 7 and Table VI. The green two-answer curve is highlighted. Callouts show the whole-period comparison and the Debug Core ML challenger.*

*Presenter cue — Say "offline replay" first. Compare green with grey, then point at the 0.797 card, and end on the amber Core ML card.*

Does loop one work? We replayed EmoPhone offline, in time order, as the app would run: each answer is predicted only from the answers before it.

Grey, the shared model alone, stays around 0.51 to 0.53. Green is Harmony with two answers a day. The first three days are equal, since a label needs five earlier answers. Then green climbs to 0.736 on days 4 to 7, and about 0.82 after a week. More answers a day learn faster.

Over the whole period it reaches 0.797, and the same 0.797 starting from the clock-only model: the watch helps on day one, the answers make it personal. These scores pool everyone; within one person, an earlier simulation found a smaller gain, 0.56 to 0.60.

Retraining the Core ML model itself on the phone lost to the offset in all five folds, so it stays a Debug experiment.

*Advance to slide 7 at 11:40.*

## Slide 7 · The queue adapts while you listen · 11:40–12:55 · 1:15

*On screen — Track-scoring flow from MuSe lookup to estimates. Queue rules below, with the three strategy choices and the guarded two-skip response.*

*Presenter cue — Follow the top row left to right, then the two bottom cards: blue for across sessions, amber for during a session.*

Now the music side. A queue needs an energy and a positivity score for every song. Spotify no longer gives those to new apps, so we start from MuSe, a public dataset of about 90,000 songs scored from listener tags. In one of our libraries, 2,045 songs, only 11.4% were in MuSe.

For the rest, the phone turns title, artist and genre into a sentence vector and averages the closest MuSe songs, and the Worker asks a language model, with up to three songs by the same artist as references. On 2,000 test songs, averaging the two agrees better with MuSe than the language model alone, though it's still rough.

Then the queue engine picks the songs closest to each step of the plan, the dashed line from the demo. Likes and full listens make a song more likely next time in that moment, skips less likely. And two quick skips in a row can trigger one replan of the rest.

*Advance to slide 8 at 12:55.*

## Slide 8 · What we verified on a real iPhone · 12:55–14:10 · 1:15

*On screen — One-person pilot timeline and separate device-performance measurements from an earlier benchmark build.*

*Presenter cue — Top row: the two pilot milestones. Bottom left: speed. End on the amber card: the pilot shows feasibility, not outcomes.*

Last, what did we check on a real phone? One of us used Harmony every day for a week, from November 26, with an Apple Watch. Both learning loops were on from the first evening. On day six, we installed the latest build over the existing app: the stored data was kept, and the on-phone training test and the weekly summary ran on that phone.

Speed, on an iPhone 16 with a 2,459-song library: the queue is on screen in 0.34 seconds, the median of 12 runs, far below our 2-second requirement. A fresh estimate adds 0.13 to 0.15 seconds. These come from an earlier build, and Spotify's own start time comes on top.

What we're not showing yet is outcome numbers. With one person and a build change mid-week, the pilot shows that Harmony holds up day to day; it can't show that the queues work better. The skip and fit numbers will be in our final report.

*Advance to slide 9 at 14:10.*

## Slide 9 · Harmony learns from you. Your health data stays yours. · 14:10–15:00 · 0:50

*On screen — Three product outcomes, from smartwatch signal to familiar music to feedback that updates the next choice.*

*Presenter cue — Slow down. Pause before the last three short sentences and hold on the slide.*

So, back to our question: what should play first when you want to wind down? Harmony's answer is songs you already know, a starting point from your watch, and a queue that moves toward the moment you chose.

Then it learns: your check-ins tune the estimate, and your skips and fit answers tune the pace. We kept the model small on purpose, so all of that learning fits on the iPhone. Harmony isn't a medical tool. It's about the right music at the right moment.

You choose the moment. Harmony learns from you. Your health data stays yours. Thank you.

## Untimed backup

Slide 10 is hidden during the normal show. It contains archived app captures. Use it only if the prepared recording and the live or bundled demo are unavailable. Return to slide 2 at 5:20. See the [demo guide](demo-guide.md) for the exact fallback lines.
