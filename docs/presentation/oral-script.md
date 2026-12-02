# Harmony oral presentation

*15:00 total · 4:30 live demo · 1,435 spoken words by whitespace count.*

One presenter throughout, phone mirrored for the demo. Speak the plain paragraphs. In the demo, each ▶ line is what you do on the iPhone, and the paragraph under it is what you say while doing it. Slide titles, times and italic cues are for rehearsal.

## Slide 1 · Harmony · 0:00–0:45 · 0:45

*On screen — Harmony, the hook line, the four moments in the app's colours, and Apple Watch → iPhone → your Spotify library.*

*Presenter cue — Start without looking at the slide. Point at the four moments on the second paragraph. On “Let me show you”, switch the projection to the mirrored iPhone, already open on Home.*

Right now, my heart is racing. My Apple Watch knows it. Spotify has no idea.

We all live these moments: the alarm at seven, the stress before an exam, the afternoon crash, the night you can't fall asleep. The right music helps. But that's exactly when nobody wants to dig through a playlist.

So we built Harmony. It reads your watch, picks songs from your own Spotify library, and plays a short queue that takes you where you want to be. And the more you use it, the better it knows you. Let me show you, live, stage nerves included.

*Switch the projection to the mirrored iPhone at 0:45.*

## Live demo · Harmony on my iPhone · 0:45–1:05 · 0:20

*On screen — Home*

> ▶ Home is open on the mirrored iPhone. Point at the **Watch up to date** badge, then sweep over the four tiles.

Here's Harmony on my iPhone, connected to my Apple Watch: it has my heart rate from the last half hour. I pick a moment: wake-up, stress, low energy or wind-down. And the music comes from…

## Live demo · My own music · 1:05–1:45 · 0:40

*On screen — Library*

> ▶ Tap the **Library** tab. Scroll slowly through the covers.

…my own library. These are my liked songs on Spotify, about two thousand of them.

> ▶ Stop on a screen that shows both badges. Point at a blue **MUSE** badge, then an orange **Estimated** badge.

To pick the right song, Harmony needs to know how energetic and how positive each one is. The blue ones come from MuSe, a public dataset tagged by listeners: about one song in nine. For all the others, our AI estimates it: that's the orange tag. I'll show you how in a minute.

*If it fails — In **Demo mode** the list shows made-up titles without covers and **80% found in MUSE.** Say: "In demo mode this is a prepared set of fifty songs; on a real library, only about one song in nine is in MuSe."*

## Live demo · How I feel right now · 1:45–2:15 · 0:30

*On screen — Home → Energy right now?*

> ▶ Tap the **Home** tab, then **Energy right now?**. Tap the sixth of the seven steps, one below **High**.

Now, honestly: presenting in front of you, I'm stressed. Harmony asks me now and then how I feel. Energy? Pretty high.

> ▶ Leave **How does right now feel?** empty. Under **How stressed are you right now?**, tap the last step, **Very**. Tap **Save**.

Stressed? Very. That one tap teaches Harmony what normal looks like for me.

## Live demo · A queue for this moment · 2:15–3:05 · 0:50

*On screen — Home → Stress → player*

> ▶ If a tile shows **For you**, point at it. Then tap **Stress**.

So I tap Stress.

> ▶ Wait for the player. Let two or three seconds of music play, then turn the volume down. Point at the song and the artist.

The queue is ready in a third of a second: a song I know, from my own library, playing through Spotify.

> ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot.

This curve is the plan. It starts from where Harmony thinks my energy is right now, and brings me down, step by step. Each circle is the song it picked for that step.

> ▶ Point at the sentence under the controls.

And this sentence tells me why, written right here on the phone by Apple Intelligence.

*If it fails — Spotify shows **Can't play this**, or no song 8 seconds after tapping **Stress**: switch to the recording and say: "Playback goes through Spotify, and it isn't responding. Here's the same flow, recorded on this phone."*

## Live demo · Why this estimate · 3:05–3:35 · 0:30

*On screen — Player → What counts now*

> ▶ Tap that sentence, the one ending with a chevron.

Why does it think I'm this energetic? I tap here.

> ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends. Tap **Back to player**.

Each bar is one signal, time of day, heart rate, steps, sleep, my answers, and how much it pushes my estimate up or down. Fully explainable, and it never shows my raw health data.

## Live demo · Did it fit? · 3:35–4:10 · 0:35

*On screen — Player → Up next → Did it fit?*

> ▶ Tap the **Up next** icon, right of the sentence. Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song.

Here's the whole queue; the last song is the goal, where it wants to leave me. Let's jump to the end.

> ▶ Tap **Next**. On **Did it fit?**, tap **Yes**.

Did it fit? Yes. That answer, my skips and my likes are how Harmony learns the pace I like.

*If it fails — No **Did it fit?** by 4:05: close the player and go on to Settings, saying: "At the end of every queue, Harmony asks: did it fit? That's how it learns the pace I like."*

## Live demo · It learns me · 4:10–4:40 · 0:30

*On screen — Settings → About & privacy → Your answers*

> ▶ Tap the **Settings** tab, then **About & privacy**. Scroll down to the **Your answers** card.

So, does it actually learn me?

> ▶ Point at the grey **Watch only** line, then the green **With your answers** line.

Grey is what the watch alone says. Green is after learning from my answers. That gap is Harmony getting to know me, on this phone only.

*If it fails — The card shows **Not enough answers yet.**: point at it and say: "After six check-ins, this card shows the watch alone against the estimate tuned by my answers."*

## Live demo · It grades itself · 4:40–5:15 · 0:35

*On screen — Settings → Your week*

> ▶ Tap back, then **Your week**. Point at **Harmony matched … of your last … answers** and its dots.

And here, in Your week, it grades itself. Each dot is one of my answers; a filled dot means Harmony had guessed right, before I answered.

> ▶ On the last sentence, switch the projection back to PowerPoint, slide 2.

That's Harmony. Now let's look under the hood.

*If it fails — The card shows **After 6 check-ins…** instead of the matched sentence: point at it and say: "After six check-ins, this card shows how often Harmony guessed right."*

## Slide 2 · How Harmony works · 5:15–6:35 · 1:20

*On screen — Architecture: a green “On your iPhone” box with ① your energy → queue engine → player, ③ song scores above, ② personal learning and your feedback below. Apple Watch, Spotify and the cloud scorer outside. Privacy-first line and 0.34 s from tap to queue at the bottom.*

*Presenter cue — Follow the middle row left to right, then up to ③, then down to your feedback and ②. End on the bottom line.*

So how does it work? Everything you just saw runs inside this green box, on the iPhone.

The watch data go into block one, the energy estimate: how energetic you are compared with your usual. That sets where the queue starts. Block three gives every song in your library an energy and a positivity score. The queue engine brings the two together: for each step from where you are to where you want to be, it picks the closest song, and the player shows you why.

Then everything you do, check-ins, skips, likes, did it fit, goes into block two, the personal learning, which tunes both the estimate and the queue.

We designed it privacy-first: your health data and your answers never leave the phone. Only song titles and artists go to the cloud, to be scored. And because it all runs on the device, the queue is ready a third of a second after the tap.

*Advance to slide 3 at 6:35.*

## Slide 3 · ① Reading your body · 6:35–8:10 · 1:35

*On screen — Four steps from EmoPhone to an explainable model on the phone, then the AUROC of four feature sets on people the model never saw: grey for cross-validation, green diamonds for the held-out wave. Cards for the best published result and the models we also tested.*

*Presenter cue — Top row left to right. Then the 0.50 chance line, grey and green, down the green diamonds, and end on the two cards.*

Block one: reading your body. We trained on EmoPhone, a Korean study: 282 students wore a Fitbit for four weeks and said how they felt several times a day. That's 53,000 labelled moments. The question for the model: is this person more energetic than their usual, right now?

The key is the personal baseline. Heart rate, steps and sleep are compared with your own last 14 days, because the same heart rate means something different for each of us. That gives 17 features. We benchmarked gradient-boosted trees, neural networks and ensembles: none beat a compact, explainable model that runs on the phone with Core ML, in 0.14 seconds. That's what What counts now showed you.

We score it with AUROC: the chance of ranking a high-energy moment above a low one, where 0.5 is a coin flip. Always on people the model never saw: the clock alone gets 0.534; with the watch, 0.597, at the level of the best published results. A solid start, but a model trained on other people can't know you.

*Advance to slide 4 at 8:10.*

## Slide 4 · ② A personal layer that learns you · 8:10–9:35 · 1:25

*On screen — Shared model + your offset = your estimate, with the formula underneath. Three properties: Bayesian prior, online on the phone, knows its uncertainty. Two results: 0.776 → 0.828 when it speaks, 0.560 → 0.775 on stress.*

*Presenter cue — The equation left to right, the three cards, then the two numbers.*

Block two: learning you. Every check-in becomes a label: were you above or below your own usual? From those labels, the phone learns one personal number, an offset added to the shared model's score.

It's Bayesian online learning. A prior holds the offset near zero, so on day one you get the shared model, and each answer moves it a little. Recent answers count more, so it follows you when your life changes. And the shared model is never modified, so it can't drift.

Because it's Bayesian, it also knows how sure it is. When it's unsure, it stays quiet: that's one reason For you doesn't always light up. On the moments where it does speak, AUROC goes from 0.776 to 0.828. And the same layer learns your stress: from 0.560 with the shared model to 0.775 with your own answers.

*Advance to slide 5 at 9:35.*

## Slide 5 · ② Two answers a day make it personal · 9:35–10:25 · 0:50

*On screen — EmoPhone replayed in time order: the shared model in grey, the personal layer at one, two and four answers a day, the two-answer curve in green. Cards: 0.797 over the whole period, and the strict test.*

*Presenter cue — Say “in time order” first. Compare green with grey, end on the two cards.*

Does it work? We replayed EmoPhone in time order, exactly as the app would live it: each answer predicted only from the answers before it.

Grey, the shared model, stays around 0.52. Green is Harmony with just two answers a day: 0.736 from day four, and 0.82 after a week. More answers a day, faster learning. Over the whole period, 0.797. From almost a coin flip to a model that knows you, in one week.

*Advance to slide 6 at 10:25.*

## Slide 6 · ② Learning your pace · 10:25–11:15 · 0:50

*On screen — The energy plan of a 5-song Stress queue for each of the three ways, with its mean reward in the pilot (0.60, 0.77, 0.89). Below, the contextual bandit: context, reward, exploration.*

*Presenter cue — The three shapes left to right, then the bottom strip, and end on 0.89.*

The second loop learns your pace. A queue can reach its goal three ways: gradually, half-way at once, or staying with you a little longer before moving. Which one suits you? That's a reinforcement-learning problem.

Harmony uses a contextual bandit with Thompson sampling. It looks at the moment, where you start and how stressed you are, and its reward is your did-it-fit, your skips and your likes. It keeps exploring, with at least a 15% chance for each way. In our pilot, staying longer has earned the best reward so far: 0.89, against 0.60 for gradual.

*Advance to slide 7 at 11:15.*

## Slide 7 · ③ Knowing your songs · 11:15–12:35 · 1:20

*On screen — Your Spotify library → MuSe lookup → 1 song in 9 found. The other 8 in 9: semantic neighbours on the phone + a language model in the cloud, averaged. Every song scored → queue engine.*

*Presenter cue — Top row left to right, down to the two AI boxes, across to “every song scored”, then the queue engine at the bottom.*

Block three: knowing your songs. To pick the right song, Harmony needs two numbers per song: energy and positivity. Spotify stopped sharing these with new apps in 2024, so we start from MuSe, a public dataset of 90,000 songs scored from listener tags. But in a real library, only one song in nine is in it.

For the others, two AI estimates are averaged. On the phone, sentence embeddings of the title, artist and genre find the closest MuSe songs. In the cloud, a language model gets the title and the artist, with three songs by the same artist as examples. That's the only data that ever leaves the phone.

Then the queue engine does the rest: for each step of the plan, the closest song. Likes pull a song forward, skips push it back, and two skips in a row re-plan the queue on the spot.

*Advance to slide 8 at 12:35.*

## Slide 8 · Ten days of real life · 12:35–13:55 · 1:20

*On screen — Left: AUROC of the shared model (0.58) and with the personal layer (0.76) on Cyprien's check-ins, and +0.18 AUROC. Right: 21 queues, 33 of 41 check-ins, 71% fit, 4 in 5 songs kept.*

*Presenter cue — The right column top to bottom, then the two bars, and end on +0.18.*

Last step: real life. Cyprien, one of us, used Harmony every day for ten days, with his Apple Watch.

It was used: 21 queues, on all ten days, and 33 of 41 check-ins answered. And it worked: 71% of the queues got a “yes, it fit”, and four songs out of five were kept past the first thirty seconds.

And the learning? Every answer was predicted before it was given. The shared model reached 0.58, right at its level in the lab. With the personal layer: 0.76. That's plus 0.18 AUROC, learned in just ten days, on a real person, with a real watch.

*Advance to slide 9 at 13:55.*

## Slide 9 · Harmony. Your own music, at the right moment. · 13:55–15:00 · 1:05

*On screen — Four results with their units: +0.18 AUROC in ten real days, 0.82 AUROC after one week in the replay, 71% of queues fit, 0.34 s from tap to queue. Then Harmony and the slogan.*

*Presenter cue — Read the four tiles left to right. Slow down, pause, and say the slogan looking at the room.*

So, back to my racing heart. Harmony read my watch, picked songs I already love, and planned a way down. It learns me with every answer: plus 0.18 AUROC in ten days of real life. It finds my pace, and 71% of the time, the queue fit the moment. All of it on my phone, in a third of a second.

Harmony. Your own music, at the right moment. And everything it learns about you stays on your phone. Thank you.

## Untimed backup

Slide 10 is hidden during the normal show. It contains archived app captures. Use it only if the prepared recording and the live or bundled demo are unavailable. Return to slide 2 at 5:15. See the [demo guide](demo-guide.md) for the exact fallback lines.
