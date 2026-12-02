# Harmony oral presentation

*15:00 total · 4:40 live demo · 1,791 spoken words by whitespace count.*

One presenter throughout, phone mirrored for the demo. Speak the plain paragraphs. In the demo, each ▶ line is what you do on the iPhone, and the paragraph under it is what you say while doing it. Slide titles, times and italic cues are for rehearsal.

## Slide 1 · Harmony learns from you · 0:00–0:40 · 0:40

*On screen — Harmony title, Apple Watch → iPhone → Spotify library, and the privacy line.*

*Presenter cue — Point to the watch, the iPhone, then the library. On "let's go to the demo", switch the projection to the mirrored iPhone, already open on Home.*

Your Apple Watch knows your heart rate. Spotify knows your music. But the two never talk to each other. Harmony is what happens when they do.

It reads heart rate, steps and sleep from your watch and estimates your energy compared with your usual. You pick a moment, like waking up or winding down, and it plays a short queue from your own library to get you there. And it learns from your answers and skips, all on the iPhone.

Now, let's go to the demo.

## Live demo · One quick answer · 0:40–1:20 · 0:40

*On screen — Home → Energy right now*

> ▶ Home is open. Point at the **Watch up to date** badge.

Here's Harmony on my iPhone, paired with my Apple Watch. Watch up to date means a heart-rate reading from the last 30 minutes. And presenting in front of you right now, I'm a bit stressed. Perfect test case.

> ▶ Tap **Energy right now?**, then the sixth of the seven steps, one below **High**.

First, a quick check-in: energy right now? Pretty high.

> ▶ Leave **How does right now feel?** empty. Under **How stressed are you right now?**, tap the last step, **Very**. Tap **Save**.

And a question we added in Phase 7: how stressed am I? Very. These answers teach Harmony my own usual, on the phone only.

## Live demo · A queue for this moment · 1:20–2:20 · 1:00

*On screen — Home → Stress → player*

> ▶ If a tile shows **For you**, point at it. Then tap **Stress**.

When Harmony is sure enough, it marks one tile For you; since Phase 7, when it's unsure of my energy, it doesn't guess. I know what I need anyway: Stress.

> ▶ Wait for the player. Let two or three seconds of music play, then turn the volume down. Point at the song and the artist.

Ready in about a third of a second, playing through Spotify, from my own library.

> ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot.

The dashed line is the plan: the energy Harmony aims for at each song, starting from my estimated energy now and stepping down, with positive songs. The circles are the songs it picked; the green dot is where we are.

> ▶ Point at the sentence under the controls.

This sentence says why the queue starts here. Apple Intelligence rewords it on the phone, and a filter rejects any number or feeling word.

## Live demo · What counts now · 2:20–2:55 · 0:35

*On screen — Player → What counts now*

> ▶ Tap that sentence, the one ending with a chevron.

Tap it, and you see what counts now.

> ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends.

Each bar is a group of inputs: time of day, heart rate, steps, sleep and my answers. Right means more energy than my usual, left means less, and each bar is that group's exact share of the estimate. It shows a direction, never my heart rate.

> ▶ Tap **Back to player**.

Back to the music.

## Live demo · Did it fit? · 2:55–3:40 · 0:45

*On screen — Player → Up next → Did it fit?*

> ▶ Tap the **Up next** icon, right of the sentence.

Up next shows the whole queue. The last song is marked Goal: that's where the queue should leave me.

> ▶ Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song before tapping anything else.

No time to listen to everything, so let's jump to the end.

> ▶ Tap **Next**. On **Did it fit?**, tap **Yes**.

At the end, Harmony asks: did it fit? That answer, plus my skips and likes, teaches it the pace I like for each moment. And since Phase 7, if I skip two songs in a row, it re-plans the rest of the queue on the spot.

*If it fails — No **Did it fit?** by 3:30: close the player, tap the **Library** tab, and say: "At the end of every queue, Harmony asks: did it fit? That answer helps it pick the pace next time."*

## Live demo · Where song scores come from · 3:40–4:20 · 0:40

*On screen — Library*

> ▶ Tap the **Library** tab.

This is my Spotify library inside Harmony, over two thousand songs. To build a queue, each song needs two scores: energy and positivity.

> ▶ Point at the line **… % found in MUSE.**, then at a **MUSE** badge and an **Estimated** badge.

Only about one song in ten is in MuSe, a public dataset scored from listener tags. The others are Estimated: the phone finds similar MuSe songs, and a language model gets just the title and the artist. A 2,000-song library is scored in under three minutes, in the background.

## Live demo · Your week · 4:20–5:20 · 1:00

*On screen — Settings → Your week*

> ▶ Tap the **Settings** tab, then **Your week**.

Last stop, a screen we added in Phase 7: Your week.

> ▶ Point at the **This week** sentence.

This line sums up my week of queues. Apple Intelligence writes it on the phone, from counts only.

> ▶ Point at **Harmony matched … of your last … answers** and its dots.

This is the honest part: each dot is one of my check-ins, and a filled dot means Harmony's guess, made just before I answered, was on the right side of my usual.

> ▶ Scroll down to **Your energy over the day**.

Further down, my energy over the day, from the watch and from my answers. A gap means no data at that hour: unknown never counts as zero.

> ▶ Scroll to the bottom and point at the last line. On the last sentence, switch the projection back to PowerPoint, slide 2.

Everything on this page stays on my iPhone. That's the app. Now let's look inside.

*If it fails — The card shows **After 6 check-ins…** instead of the matched sentence: point at it and say: "After six check-ins, this card shows how often Harmony's guess matched my answers."*

## Slide 2 · Health AI stays on the iPhone · 5:20–6:20 · 1:00

*On screen — Simplified architecture: five blocks inside the green iPhone box; Apple Watch, Spotify and the scoring Worker outside it.*

*Presenter cue — Back on PowerPoint. Follow the top row from Apple Watch to Player, then the two blocks below, then the two links on the right.*

Here's what you just saw, from the inside. Everything in the green box runs on the iPhone, in Swift.

Along the top, the Apple Watch feeds the energy estimate. The estimate sets where the queue starts, the queue engine picks the songs, and the player shows the curve and the reason. Below, your check-ins tune the estimate, and the song scores, from the MuSe table and its neighbours, are stored on the phone.

Only two links go outside. Spotify gives the library and plays the music. And for songs MuSe doesn't know, a Cloudflare Worker asks a language model, sending the title and artist, nothing else. The model and the MuSe table are built offline in Python and ship inside the app.

*Advance to slide 3 at 6:20.*

## Slide 3 · From watch readings to an energy estimate · 6:20–7:25 · 1:05

*On screen — EmoPhone training and the model that runs on the phone, the four on-phone steps, and the clock-only fallback in amber.*

*Presenter cue — Top row first, then the four steps left to right, and end on the amber line.*

Let's zoom in on the estimate. We trained it on EmoPhone: 282 Korean students wore a Fitbit for four weeks and answered short questions about how they felt, about seven times a day. The label: was this answer above or below that person's usual?

On the phone, it's four steps: read heart rate, steps and sleep; compare them with your own last 14 days, because the same heart rate means different things for different people; build 17 inputs, including the time of day; and estimate the chance you have more energy than usual. That takes about 0.15 seconds.

The model is small and transparent on purpose: each input's push on the score is exact, and that's what What counts now showed you. With no heart rate in the last 30 minutes, it falls back to a clock-only model.

*Advance to slide 4 at 7:25.*

## Slide 4 · The watch adds a modest signal · 7:25–8:40 · 1:15

*On screen — Redrawn from blog Fig. 5 and Table IV: four input sets, grey points for cross-validation, green diamonds for the held-out wave. Cards for the Phase 7 neural network and the UC Irvine test.*

*Presenter cue — Point at the 0.50 chance line first. Explain grey and green, go down the green diamonds, then the blue Phase 7 card and the amber Transfer card.*

Does the watch actually help? We measure with AUROC: take one moment above your usual and one below, and count how often the model ranks them the right way round. 0.5 is a coin flip. Every test uses people the model never saw: grey is cross-validation over five folds, green is a third wave we kept closed and opened only once.

Follow the green diamonds. The clock alone gets 0.534, because energy follows the time of day. Heart rate brings it to 0.570, steps and sleep add a little, and the final 17 inputs reach 0.597. In Phase 7 we also tried a neural network on minute-by-minute heart rate and steps: it passed our test in only one fold out of five, so the small model stayed.

On another dataset, UC Irvine, with other people and devices, it scores 0.496, which is chance. So the watch gives a modest head start. To learn your usual, Harmony needs your answers.

*Advance to slide 5 at 8:40.*

## Slide 5 · Each session feeds two learning loops · 8:40–9:50 · 1:10

*On screen — Loop from observe to recommend to respond, then the check-in loop in green and the music loop in blue, back to the next queue.*

*Presenter cue — Follow the top row, go down to the green card, then the blue card, and end on Use it next time.*

That's why Harmony has two learning loops. Loop one is the check-ins, like mine in the demo. Each answer becomes a label, above or below your own average of the last 14 days, and from those labels the phone fits one number: a personal offset added to the shared model's score.

It's a small Bayesian model: a prior keeps the offset near zero while evidence is thin, recent answers weigh more, so it forgets in about two days, and the shared weights never change. Since Phase 7, stress gets its own offset, the same way.

Loop two is the music. A Thompson-sampling bandit picks one of three ways to shape a queue: gradual, early move or longer match. It learns from did-it-fit, skips and likes, and since Phase 7 it also sees where the queue starts. Each way keeps at least a 15% chance, so it never stops exploring.

*Advance to slide 6 at 9:50.*

## Slide 6 · Two answers a day make it personal · 9:50–10:50 · 1:00

*On screen — Redrawn from blog Fig. 7 and Table VI, with the green two-answer curve highlighted. Cards for the overall score and the within-person caveat.*

*Presenter cue — Say "offline replay" first. Compare green with grey, then point at the 0.797 card, and end on the amber caveat.*

Does loop one work? We replayed EmoPhone offline, in time order, as the app would run: each answer is predicted only from the answers before it.

Grey, the shared model alone, stays around 0.51 to 0.53. Green is Harmony with two answers a day. The first three days are equal, since a label needs five earlier answers. Then green climbs to 0.736 on days 4 to 7, and about 0.82 after a week. More answers a day learn faster.

Over the whole period it reaches 0.797, and the same 0.797 starting from the clock-only model: the watch helps on day one, the answers make it personal. One caveat: these scores pool everyone, and within one person the gain is smaller, 0.56 to 0.60.

*Advance to slide 7 at 10:50.*

## Slide 7 · From song scores to a queue · 10:50–12:00 · 1:10

*On screen — Three steps on the left: look up MuSe, estimate the rest, build the queue. On the right, agreement with MuSe on 2,000 songs for the language model alone, with neighbours, and with artist anchors.*

*Presenter cue — Go down the three steps, then the chart: grey, blue, green for energy, then the same for positivity.*

Now the music side. Every song needs an energy and a positivity score, and Spotify no longer gives those to new apps. So we start from MuSe: about 90,000 songs scored from listener tags. But only 11.4% of a 2,045-song library was in it.

For the rest, Phase 7 added two things: the phone averages the closest MuSe songs, found with sentence vectors of title, artist and genre; and the language model now gets up to three songs by the same artist as references. On 2,000 test songs, agreement with MuSe goes from 0.26 to 0.37 for energy and from 0.32 to 0.42 for positivity. Still rough, but clearly better.

Then the queue engine picks the song closest to each step of the plan. Since Phase 7, likes and full listens favour a song next time, skips push it back, and two skips in a row re-plan the rest of the queue.

*Advance to slide 8 at 12:00.*

## Slide 8 · Phase 7: ten tests, each rule written first · 12:00–13:10 · 1:10

*On screen — Scorecard from blog Table VIII: six adopted tests in green and four dropped in amber, one number each.*

*Presenter cue — Read the line under the title, then the green column top to bottom, then the amber column.*

Phase 7 was our last week of experiments: ten ideas, each with its rule written before any result. Same replay, whole people kept apart, and the held-out wave opened only for a winner.

Six passed and are in the app. Stress gets its own offset: 0.775 on the held-out wave, against 0.560. When the app keeps only the 60% of estimates it's most sure about, AUROC goes from 0.776 to 0.828, so For you now stays quiet when unsure. Plus a measured prior, the song neighbours, the artist anchors, and a bandit that sees context, tested only in simulation.

Four failed, so they're not in the app: a recent-state term got zero weight in every fold, minute-by-minute heart rate passed in one fold out of five, seven-level answers in three out of five, and retraining the Core ML model on the phone lost in all five.

*Advance to slide 9 at 13:10.*

## Slide 9 · What we verified on a real iPhone · 13:10–14:10 · 1:00

*On screen — One-person pilot milestones, device speed from an earlier build, and the amber card with the pilot's numbers.*

*Presenter cue — Top row: the two pilot milestones. Bottom left: speed. End on the amber card: the personal layer pulls ahead, but one person is not a proof.*

Last, the real phone. One of us ran Harmony for ten days from November 23, with an Apple Watch, both loops on from November 26. On day nine, the Phase 7 build went on as an update, data kept.

Speed, on an iPhone 16 with 2,459 songs, measured on an earlier build: the queue is on screen in 0.34 seconds, the median of 12 runs, far below our 2-second target. A fresh estimate adds 0.13 to 0.15 seconds.

The numbers: the watch covered nine nights of ten, 33 of 41 questions answered, one song in five was skipped within 30 seconds, and 15 of 21 queues fit. On 28 answers, personal reached 0.76 against 0.58 shared: our simulation's direction, not yet a proof. Showing that Harmony helps needs more people.

*Advance to slide 10 at 14:10.*

## Slide 10 · Harmony learns from you. Your health data stays yours. · 14:10–15:00 · 0:50

*On screen — Three product outcomes, from smartwatch signal to familiar music to feedback that updates the next choice.*

*Presenter cue — Slow down. Pause before the last three short sentences and hold on the slide.*

So, back to the start: what should play when you're stressed, like me at the beginning of this talk? Songs you already know, a starting point from your watch, and a queue that moves toward the moment you chose.

Then it learns: check-ins tune the estimate, skips and fit answers tune the pace, and it all fits on the iPhone because we kept the model small on purpose. Harmony isn't a medical tool; it's the right music at the right moment.

You choose the moment. Harmony learns from you. Your health data stays yours. Thank you.

## Untimed backup

Slide 11 is hidden during the normal show. It contains archived app captures. Use it only if the prepared recording and the live or bundled demo are unavailable. Return to slide 2 at 5:20. See the [demo guide](demo-guide.md) for the exact fallback lines.
