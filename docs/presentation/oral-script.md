# Harmony oral presentation

*15:00 total · 4:30 live demo · 1,786 spoken words by whitespace count.*

One presenter throughout, phone mirrored for the demo. Speak the plain paragraphs. In the demo, each ▶ line is what you do on the iPhone, and the paragraph under it is what you say while doing it. Slide titles, times and italic cues are for rehearsal.

## Slide 1 · Harmony · 0:00–0:45 · 0:45

*On screen — Harmony title, the problem in one line, Apple Watch → iPhone → your Spotify library, and the privacy line.*

*Presenter cue — Point to the problem line, then the watch, the iPhone and the library.*

Think of the moments when music could really help: waking up, a stressful afternoon, an energy dip, falling asleep. Those are exactly the moments when nobody wants to scroll through Spotify.

Harmony does it for you. Your Apple Watch reads your heart rate, steps and sleep, you pick the moment, and Harmony plays a short queue from your own Spotify library that starts where you are and moves you where you want to be.

In fifteen minutes: how it works, a live demo, the three AI problems inside, the software that holds them together, and ten days of real use.

*Advance to slide 2 at 0:45.*

## Slide 2 · One pipeline, three AI problems · 0:45–1:30 · 0:45

*On screen — The whole system: the watch feeds ① state, ③ scores the songs from Spotify, the plan picks a song per step, you respond, ② learns you. Green runs on the iPhone, blue is outside. Guiding line at the bottom.*

*Presenter cue — Follow the middle row left to right, go up to ③, down to the answers, left to ②, and end on the green line. On the last sentence, switch the projection to the mirrored iPhone, already open on Home.*

Here's the whole system. The watch feeds problem one: estimate your energy right now, compared with your own usual. That sets where the queue starts; the moment you pick sets where it ends. Problem three: every song in your library needs an energy and a positivity score, so Harmony can pick the right song for each step.

Then you listen, skip and answer, and that feeds problem two: learning you. Why does that loop matter so much? Because a model trained on other people can't know you. So Harmony learns you, on your phone. Watch for these three in the demo.

*Switch the projection to the mirrored iPhone at 1:30.*

## Live demo · Pick a moment · 1:30–1:50 · 0:20

*On screen — Home*

> ▶ Home is open on the mirrored iPhone. Point at the **Watch up to date** badge, then the four tiles.

This is Harmony on my iPhone. Watch up to date: it has my heart rate from the last half hour. Four moments to pick from. And speaking in front of you right now, I'm a bit stressed: perfect test case.

## Live demo · My own library ③ · 1:50–2:40 · 0:50

*On screen — Library*

> ▶ Tap the **Library** tab. Scroll slowly through a few covers.

First, the raw material: my own Spotify library, over two thousand liked songs, imported in about fifteen seconds.

> ▶ Point at the line **… % found in MUSE.**

Each song needs two scores, energy and positivity: that's problem three. Only about one song in ten is in MuSe, a public dataset scored from listener tags.

> ▶ Tap **Title or artist**, type the prepared artist, and point at a **MUSE** badge, then an **Estimated** badge.

Blue: the score comes from MuSe. Orange, Estimated: similar MuSe songs found on the phone, plus a language model that gets only the title and the artist.

> ▶ Clear the search. Tap the **refresh** arrow next to the Spotify logo, then point at the top of the list.

Refresh imports what I liked since; new songs are scored in the background, a whole library in under three minutes.

*If it fails — In **Demo mode** the list shows made-up titles without covers and **80% found in MUSE.** Say: "In demo mode this is a prepared set of fifty songs; on my real library, only about one song in ten is in MuSe."*

## Live demo · One quick answer ② · 2:40–3:05 · 0:25

*On screen — Home → Energy right now?*

> ▶ Tap the **Home** tab, then **Energy right now?**, then the sixth of the seven steps, one below **High**.

Back home, a quick check-in: energy right now? Pretty high.

> ▶ Leave **How does right now feel?** empty. Under **How stressed are you right now?**, tap the last step, **Very**. Tap **Save**.

Stressed? Very. Each answer becomes a label, above or below my own usual: that's what problem two learns from.

## Live demo · A queue for this moment ① · 3:05–3:55 · 0:50

*On screen — Home → Stress → player*

> ▶ If a tile shows **For you**, point at it. Then tap **Stress**.

When Harmony is confident, it marks one tile For you; when it's unsure, it stays quiet. I know what I need: Stress.

> ▶ Wait for the player. Let two or three seconds of music play, then turn the volume down. Point at the song and the artist.

A third of a second later: a song from my own library, playing through Spotify.

> ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot.

The dashed line is the plan: it starts from my estimated energy now and steps down toward calm. The circles are the songs Harmony picked for each step.

> ▶ Point at the sentence under the controls.

And this sentence says why. Apple Intelligence rewords it on the phone, and a filter rejects any number or feeling word.

*If it fails — Spotify shows **Can't play this**, or no song 8 seconds after tapping **Stress**: switch to the recording and say: "Playback goes through Spotify, and it isn't responding. Here's the same Harmony flow, recorded on this phone."*

## Live demo · What counts now ① · 3:55–4:25 · 0:30

*On screen — Player → What counts now*

> ▶ Tap that sentence, the one ending with a chevron.

Why does it think my energy is high? Tap, and you see what counts now.

> ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends.

Each bar is a group of inputs: time of day, heart rate, steps, sleep and my answers, with its exact share of the estimate, toward more or less energy than my usual. A direction, never my heart rate.

> ▶ Tap **Back to player**.

Back to the music.

## Live demo · Did it fit? ② · 4:25–5:00 · 0:35

*On screen — Player → Up next → Did it fit?*

> ▶ Tap the **Up next** icon, right of the sentence.

Up next shows the whole queue; the last song is the Goal, where the queue should leave me.

> ▶ Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song before tapping anything else.

Let's jump to the end.

> ▶ Tap **Next**. On **Did it fit?**, tap **Yes**.

Did it fit? Yes. That answer, plus skips and likes, is the reward Harmony learns from to shape the next queue. And two skips in a row re-plan the rest of the queue on the spot.

*If it fails — No **Did it fit?** by 4:55: close the player and go on to Settings, saying: "At the end of every queue, Harmony asks: did it fit? That answer is the reward for the next queue."*

## Live demo · What it learned about me ② · 5:00–5:30 · 0:30

*On screen — Settings → About & privacy → Your answers*

> ▶ Tap the **Settings** tab, then **About & privacy**. Scroll down to the **Your answers** card.

So, does it actually learn me?

> ▶ Point at the grey **Watch only** line, the green **With your answers** line, then the row of triangles.

Grey is what the watch alone says. Green is the same estimate tuned by my answers, these triangles, above or below my usual. The gap between the two lines is what Harmony learned about me, on this iPhone only.

*If it fails — The card shows **Not enough answers yet.**: point at it and say: "After six check-ins, this card shows the watch-only estimate against the one tuned by my answers."*

## Live demo · Your week ② · 5:30–6:00 · 0:30

*On screen — Settings → Your week*

> ▶ Tap back, then **Your week**. Point at **Harmony matched … of your last … answers** and its dots.

Your week. Each dot is one of my check-ins; filled means Harmony's guess, made before I answered, was on the right side of my usual.

> ▶ Scroll down to **Your energy over the day**.

My energy over the day: a gap means no data at that hour. Unknown never counts as zero.

> ▶ On the last sentence, switch the projection back to PowerPoint, slide 3.

Everything you've seen ran on this phone. Now let's open the hood.

*If it fails — The card shows **After 6 check-ins…** instead of the matched sentence: point at it and say: "After six check-ins, this card shows how often Harmony's guess matched my answers."*

## Slide 3 · ① Reading your body: a modest, honest signal · 6:00–7:20 · 1:20

*On screen — Four steps from EmoPhone training to the model on the phone, then the AUROC of four input sets on people the model never saw: grey for cross-validation, green diamonds for the held-out wave. Cards for the best published result and the UC Irvine transfer test.*

*Presenter cue — Top row left to right. Then the 0.50 chance line, grey and green, down the green diamonds, and end on the amber card.*

Problem one: reading your body. We trained on EmoPhone: 282 Korean students wore a Fitbit for four weeks and answered short mood questions about seven times a day. Our label: was this answer above or below that person's own usual?

On the phone, heart rate, steps and sleep are compared with your own last fourteen days, because the same heart rate means different things for different people. That gives 17 inputs, including the time of day, into a logistic regression converted to Core ML: 0.15 seconds per estimate. Small on purpose: each input's push is exact, and that's what What counts now showed you.

How good is it? AUROC is the chance that the model ranks a high-energy moment above a low one; 0.5 is a coin flip. Every test uses people the model never saw: grey is cross-validation, green a third wave we opened only once. The clock alone gets 0.534; the final model 0.597, at the level of the best published work. On another dataset, it's chance. That's the ceiling of a model that only knows other people.

*Advance to slide 4 at 7:20.*

## Slide 4 · ② Two learning loops on the phone · 7:20–8:10 · 0:50

*On screen — Observe → recommend → respond, then the check-in loop in green and the music loop in blue, back to the next queue.*

*Presenter cue — Follow the top row, go down to the green card, then the blue card, and end on Use it next time.*

So Harmony learns you, in two loops. Loop one: check-ins. Each answer is a label, above or below your own usual, and the phone fits one number: a personal offset added to the shared model's score. It's Bayesian: a prior keeps it near zero while evidence is thin, recent answers weigh more, and the shared model never changes. Stress gets its own offset, the same way.

Loop two: the music. A Thompson-sampling bandit picks how the queue moves: gradually, half-way at once, or staying longer where you are. Its reward is did-it-fit, skips and likes, and each way keeps at least a 15% chance, so it keeps exploring.

*Advance to slide 5 at 8:10.*

## Slide 5 · ② Two answers a day make it personal · 8:10–9:05 · 0:55

*On screen — EmoPhone replayed in time order: the shared model in grey, the personal layer at one, two and four answers a day, the two-answer curve in green. Cards for the whole period and the within-person caveat.*

*Presenter cue — Say “in time order” first. Compare green with grey, then point at the 0.797 card, and end on the amber caveat.*

Does loop one work? We can't wait months for users, so we replayed EmoPhone in time order, exactly as the app runs: each answer is predicted only from the answers before it.

Grey, the shared model alone, stays around 0.52. Green is Harmony with two answers a day: equal for the first three days, since a label needs five earlier answers, then 0.736 on days four to seven, and about 0.82 after a week. Over the whole period, 0.797. More answers a day learn faster.

One honest caveat: these scores pool everyone. Within one person, the gain is smaller, 0.56 to 0.60.

*Advance to slide 6 at 9:05.*

## Slide 6 · ③ Scoring songs MuSe has never seen · 9:05–10:15 · 1:10

*On screen — Three steps on the left: look up MuSe, estimate the rest, build the queue. On the right, agreement with MuSe on 2,000 songs for the language model alone, with neighbours, and with artist anchors.*

*Presenter cue — Go down the three steps, then the chart: grey, blue, green for energy, then the same for positivity.*

Problem three: song scores. Spotify stopped giving audio features to new apps in 2024, so we start from MuSe, ninety thousand songs scored from listener tags. But on a real 2,045-song library, only 11.4% were in it.

For the rest, two estimates are averaged. On the phone, Apple's sentence vectors of title, artist and genre find the closest MuSe songs. In the cloud, a language model gets the title, the artist, and up to three MuSe songs by the same artist as anchors.

How good? On 2,000 MuSe songs with their scores hidden, agreement goes from 0.26 for the language model alone to 0.37 for energy, and from 0.32 to 0.42 for positivity. Still rough, but clearly better.

Then the queue engine picks the closest song to each step of the plan; likes pull a song forward, skips push it back, and two skips in a row re-plan the rest of the queue.

*Advance to slide 7 at 10:15.*

## Slide 7 · Software: what matters stays on the iPhone · 10:15–11:10 · 0:55

*On screen — Simplified architecture: five blocks inside the green iPhone box; Apple Watch, Spotify and the scoring Worker outside it.*

*Presenter cue — Follow the top row from Apple Watch to Player, then the two blocks below, then the two links on the right.*

Now the software. Everything in the green box runs on the iPhone, in Swift 6 with SwiftUI, SwiftData, HealthKit and Core ML: the estimate, the queue engine, the player, the check-ins and the song scores. The model and the MuSe table are built offline in Python and ship inside the app.

Only two links leave the phone. Spotify gives the library and plays the music. A Cloudflare Worker holds the language-model key, checks the user's Spotify token, and receives titles and artists, nothing else. So the app holds no secret, and health data and answers never leave the phone: privacy by construction, not by promise.

*Advance to slide 8 at 11:10.*

## Slide 8 · Software: tested, identical to Python, fast · 11:10–12:00 · 0:50

*On screen — Three cards: 648 automated tests, Swift matching Python, robustness without data. Below, seconds after the tap on an iPhone 16 against the 2-second requirement.*

*Presenter cue — The three cards left to right, then the bars, and end on the amber requirement line.*

Is it reliable? 648 automated tests: 369 in Swift, 202 in Python and 77 for the Worker. They pin down the rules that matter, like “Wind-down never ends more energetic”.

A classic AI-app bug is a model that behaves differently in the app than in the notebook. So Python writes shared test files, and Swift must reproduce the same inputs, probabilities and personal offset to within one millionth.

And it's fast: on an iPhone 16 with 2,459 songs, the queue is on screen in 0.34 seconds, the median of 12, against our 2-second requirement. No recent heart rate? It falls back to a clock-only model, and a missing night is unknown, never zero.

*Advance to slide 9 at 12:00.*

## Slide 9 · Ten days of real use: it starts to learn · 12:00–13:30 · 1:30

*On screen — Pilot AUROC by period for the shared model and the personal layer, with 95% intervals and the EmoPhone simulation as dashes. On the right, five usage numbers. Amber caveat at the bottom.*

*Presenter cue — The right column first, top to bottom. Then the chart: the whole-pilot pair, grey then green. End on the amber line.*

Finally, real life. One of us, Cyprien, used Harmony for ten days, from November 23 to December 2, with his Apple Watch, following a protocol written before any analysis. Learning was switched on from day four.

The plumbing worked: a heart rate for 217 of 220 hours and sleep for nine nights of ten, so no queue fell back to the clock; 33 of 41 questions answered. The product worked too: 21 queues over all ten days, 15 of them answered “yes, it fit”, and only one song in five skipped in the first 30 seconds.

And the learning: on the 28 answers with a label, each predicted before it was given, the shared model scores 0.58, right at its offline level, and the personal layer 0.76, the direction our simulation predicted.

But careful: one person and 28 answers, so the interval of the difference still touches zero. A signal, not yet a proof. Showing that Harmony helps needs more people.

*Advance to slide 10 at 13:30.*

## Slide 10 · How we kept the results honest · 13:30–14:15 · 0:45

*On screen — Three rules on the left. On the right, two ideas kept and two dropped, one number each. The limits in amber at the bottom.*

*Presenter cue — The three rules top to bottom, then Kept, then Dropped, and end on the amber limits.*

Three rules kept us honest. Whole people are kept apart in every test, and the third wave was opened only once. Every learning result predicts each answer from the past only. And for our last ten ideas, we wrote the success rule before seeing any result.

Six passed and are in the app, like the stress offset, 0.775 against 0.560, or staying quiet when unsure. Four failed and were dropped, even a neural network on minute-by-minute heart rate, which won in only one fold of five.

The limits are real: a modest shared model, rough song scores, and one pilot user.

*Advance to slide 11 at 14:15.*

## Slide 11 · Harmony learns from you. Your health data stays yours. · 14:15–15:00 · 0:45

*On screen — The two closing lines and four results: 0.597 on people never seen, 0.82 after a week in simulation, 0.76 against 0.58 in ten real days, 0.34 s to a queue.*

*Presenter cue — Slow down. Read the four numbers left to right, then pause before the last three short sentences and hold on the slide.*

So, back to the start: what should play when you're stressed, like me at the beginning of this talk? Songs you already know, a starting point from your watch, and a queue that moves toward the moment you chose.

The watch alone gets about 0.6; your answers take it to 0.8 within a week in simulation, and 0.76 in our pilot; all on the phone, in a third of a second. Harmony isn't a medical tool; it's the right music at the right moment.

You choose the moment. Harmony learns from you. Your health data stays yours. Thank you.

## Untimed backup

Slide 12 is hidden during the normal show. It contains archived app captures. Use it only if the prepared recording and the live or bundled demo are unavailable. Return to slide 3 at 6:00. See the [demo guide](demo-guide.md) for the exact fallback lines.
