# Harmony oral presentation

*15:00 total · 5:00 live demo · 1,402 spoken words by whitespace count.*

One presenter throughout, phone mirrored for the demo. Speak the plain paragraphs. In the demo, each ▶ line is what you do on the iPhone, and the paragraph under it is what you say while doing it. Slide titles, times and italic cues are for rehearsal.

## Slide 1 · Harmony · 0:00–0:45 · 0:45

*On screen — Harmony, the hook line, and the four moments in the app's colours.*

*Presenter cue — Start without looking at the slide. On “let's go”, switch the projection to the mirrored iPhone, already open on Home.*

Hi everyone! Quick confession: right now, my heart is racing. My Apple Watch knows it. Spotify? No idea.

We all have moments like this: waking up, stress before an exam, the afternoon slump, a night you can't sleep. Music helps, but that's exactly when you don't feel like scrolling through playlists.

So we built Harmony. It reads your watch, picks songs from your own Spotify, and plays a short queue that gets you where you want to be. And the more you use it, the better it knows you. Easier to show than to explain, so let's go!

*Switch the projection to the mirrored iPhone at 0:45.*

## Live demo · Harmony on my iPhone · 0:45–1:05 · 0:20

*On screen — Home*

> ▶ Home is open on the mirrored iPhone. Point at the **Watch up to date** badge, then sweep over the four tiles.

So this is Harmony, on my phone. It's connected to my watch, so it knows my heart rate from the last half hour. I just pick a moment: wake-up, stress, low energy, wind-down. And the songs come from…

## Live demo · My own music · 1:05–1:55 · 0:50

*On screen — Library*

> ▶ Tap the **Library** tab. Scroll slowly through the covers.

…my own library. These are my liked songs on Spotify, around two thousand of them.

> ▶ Stop on a screen that shows both badges. Point at a blue **MUSE** badge, then an orange **Estimated** badge.

To pick the right song, Harmony needs to know two things about each one: how energetic it is, and how happy it sounds. For the blue ones, we found that in a public dataset called MuSe. That's only about one song in nine. For all the orange ones, our AI guessed it. I'll show you how in a bit.

*If it fails — In **Demo mode** the list shows made-up titles without covers and **80% found in MUSE.** Say: "In demo mode this is a prepared set of fifty songs; on a real library, only about one song in nine is in MuSe."*

## Live demo · How I feel right now · 1:55–2:25 · 0:30

*On screen — Home → Energy right now?*

> ▶ Tap the **Home** tab, then **Energy right now?**. Tap the sixth of the seven steps, one below **High**.

Now, honestly? Standing here, I'm stressed. Every now and then, Harmony asks me how I feel. Energy? Pretty high.

> ▶ Leave **How does right now feel?** empty. Under **How stressed are you right now?**, tap the last step, **Very**. Tap **Save**.

Stress? Very. That one tap helps Harmony learn what's normal for me.

## Live demo · A queue for this moment · 2:25–3:25 · 1:00

*On screen — Home → Stress → player*

> ▶ If a tile shows **For you**, point at it. Then tap **Stress**.

So: Stress.

> ▶ Wait for the player. Let two or three seconds of music play, then turn the volume down. Point at the song and the artist.

Boom, the queue is ready in a third of a second, with a song I actually know, playing through Spotify.

> ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot.

This curve is the plan. It starts where Harmony thinks my energy is right now, and brings me down, step by step. Each circle is the song it picked for that step.

> ▶ Point at the sentence under the controls.

And this little sentence explains why. It's written right here on the phone, by Apple Intelligence.

*If it fails — Spotify shows **Can't play this**, or no song 12 seconds after tapping **Stress**: switch to the recording and say: "Playback goes through Spotify, and it isn't responding. Here's the same flow, recorded on this phone."*

## Live demo · Why this estimate · 3:25–3:55 · 0:30

*On screen — Player → What counts now*

> ▶ Tap that sentence, the one ending with a chevron.

Why does it think I'm that energetic? I just tap here.

> ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends. Tap **Back to player**.

Each bar is one signal, time of day, heart rate, steps, sleep, my answers, and how much it pushes my energy up or down. And notice: it never shows my actual health numbers.

## Live demo · Did it fit? · 3:55–4:35 · 0:40

*On screen — Player → Up next → Did it fit?*

> ▶ Tap the **Up next** icon, right of the sentence. Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song.

Here's the whole queue. The last song is the goal, where it wants to leave me. Let's skip to the end.

> ▶ Tap **Next**. On **Did it fit?**, tap **Yes**.

Did it fit? Yes. That answer, plus my skips and likes, is how Harmony learns the pace I like.

*If it fails — No **Did it fit?** by 4:30: close the player and go on to Settings, saying: "At the end of every queue, Harmony asks: did it fit? That's how it learns the pace I like."*

## Live demo · It learns me · 4:35–5:10 · 0:35

*On screen — Settings → About & privacy → Your answers*

> ▶ Tap the **Settings** tab, then **About & privacy**. Scroll down to the **Your answers** card.

So, does it actually learn me?

> ▶ Point at the grey **Watch only** line, then the green **With your answers** line.

The grey line is what the watch alone says. Green is after learning from my answers. That gap is Harmony getting to know me, and it all stays on this phone.

*If it fails — The card shows **Not enough answers yet.**: point at it and say: "After six check-ins, this card shows the watch alone against the estimate tuned by my answers."*

## Live demo · It grades itself · 5:10–5:45 · 0:35

*On screen — Settings → Your week*

> ▶ Tap back, then **Your week**. Point at **Harmony matched … of your last … answers** and its dots.

And here, in Your week, it grades itself. Each dot is one of my answers; a filled one means Harmony had guessed right, before I answered.

> ▶ On the last sentence, switch the projection back to PowerPoint, slide 2.

That's Harmony. Now let's see how it works under the hood.

*If it fails — The card shows **After 6 check-ins…** instead of the matched sentence: point at it and say: "After six check-ins, this card shows how often Harmony guessed right."*

## Slide 2 · How it works · 5:45–7:00 · 1:15

*On screen — A green “On your iPhone” box: ① your energy → queue engine → player, ③ song scores above, ② personal learning and your feedback below. Apple Watch, Spotify and the cloud scorer outside. One line: your health data never leaves the phone.*

*Presenter cue — Middle row left to right, up to ③, then down to your feedback and ②. End on the green line.*

So, what's going on inside? Everything in this green box runs on the phone.

Block one reads your watch and estimates your energy, compared to what's normal for you. Block three knows every song in your library: how energetic it is, how happy it sounds. The queue engine puts the two together: it plans a path from where you are to where you want to be, and picks one song for each step.

Then everything you do, answering a question, skipping, liking, saying it fit, goes into block two, which learns you and fine-tunes the rest.

And we made it privacy-first: your health data and your answers never leave the phone. The only thing that goes online is song titles and artists, to get them scored.

*Advance to slide 3 at 7:00.*

## Slide 3 · ① Reading your body · 7:00–8:30 · 1:30

*On screen — One bar chart on a 0 to 1 scale, random guessing at 0.5: time of day only 0.53, with your watch 0.60, best published 0.58.*

*Presenter cue — The bars from top to bottom.*

Block one: reading your body. To train it, we used EmoPhone, a Korean study where 282 students wore a Fitbit for a month and said how they felt several times a day. So we have 53,000 moments where we know both the body and the feeling.

The trick is that we never use your raw heart rate. We compare it to your own last two weeks, because the same heart rate doesn't mean the same thing for everyone. We tried big models, boosted trees, neural networks, and none beat a small explainable model that runs on the phone in a split second. Those are the bars you saw in the demo.

How good is it? We measure it with AUROC: 0.5 means random guessing, 1 means perfect. On people it has never seen, our model gets 0.60, as good as the best published work on this data. Not bad, but there's a ceiling: a model trained on other people just can't know you.

*Advance to slide 4 at 8:30.*

## Slide 4 · ② Learning from you · 8:30–9:45 · 1:15

*On screen — Grouped bars on a 0 to 1 scale, after a week of answers: energy 0.52 with the shared model, 0.82 learning from you; stress 0.56 and 0.78.*

*Presenter cue — Energy first, grey then green; then stress.*

Block two: learning from you. Remember the little question in the demo? Each answer tells the phone whether you were above or below your usual. From those answers, it learns a personal correction, just for you, added on top of the shared model.

It's Bayesian learning: on day one the correction is zero, so you start with the shared model, and each answer moves it a little. Recent answers count more, so it follows you when your life changes. And it all runs on the phone.

And it makes a real difference. After a week of answers, the energy estimate goes from 0.52 with the shared model to 0.82. And the same idea learns your stress, from 0.56 to 0.78.

*Advance to slide 5 at 9:45.*

## Slide 5 · ② It learns fast · 9:45–10:30 · 0:45

*On screen — EmoPhone replayed in time order: the shared model in grey around 0.52, Harmony with two answers a day in green, 0.74 then 0.82. One card: 0.52 → 0.82 in one week.*

*Presenter cue — Grey first, then green, then the card.*

And it learns fast. Here's the same test, day by day: we replayed the EmoPhone study in time order, the way the app would live it, each answer predicted only from the ones before.

Grey is the shared model: it stays around 0.52. Green is Harmony with just two answers a day: 0.74 after a few days, 0.82 after a week. In one week, it really learns you.

*Advance to slide 6 at 10:30.*

## Slide 6 · ② Learning your pace · 10:30–12:00 · 1:30

*On screen — One chart: the energy plan of a 5-song Stress queue for the three actions (gradual, half-way at once, stay longer). Legend with the mean reward of each action in the pilot: 0.60, 0.77, 0.89. Key figure: −11% regret with context, 500 simulated queues.*

*Presenter cue — The three lines one by one, then the legend, then −11%.*

The second thing Harmony learns is your pace. For each queue, it has three possible actions: come down gradually, jump half-way from the second song, or stay at your level longer before coming down.

To choose, it uses a contextual bandit with Thompson sampling. The context is where you start: your energy, how you feel, how stressed you are. For each action, the bandit estimates the reward it can expect in that context, and how sure it is. Before each queue, it draws a plausible reward for each action and plays the best one. After the queue, your feedback, did it fit, skips, likes, becomes the reward and updates that action.

In a simulation of 500 queues, using the context cuts the regret, the reward lost against the best choice, by 11%. And in our pilot, staying longer earned the most: 0.89 on average, against 0.77 and 0.60.

*Advance to slide 7 at 12:00.*

## Slide 7 · ③ Knowing your songs · 12:00–13:20 · 1:20

*On screen — 1 in 9 of your songs are in MuSe → for the other 8, semantic neighbours on the phone + a language model in the cloud → every song gets energy + positivity. One line: only titles and artists leave the phone.*

*Presenter cue — Left to right, then the green line.*

Block three: knowing your songs. For each song, Harmony needs two numbers: energy and positivity. Spotify used to share those, but stopped for new apps in 2024. So we start from MuSe, a public dataset of 90,000 songs. The catch: in a real library, only one song in nine is in there.

For the other eight, two AIs make a guess, and we average them. On the phone, we turn the title, artist and genre into a vector and look for the closest MuSe songs. In the cloud, a language model guesses, using three songs by the same artist as examples. And that's the only thing that ever leaves the phone: titles and artists.

Then the queue engine picks the closest song for each step of the plan. Like a song and it moves up; skip twice in a row and the queue re-plans on the spot.

*Advance to slide 8 at 13:20.*

## Slide 8 · Ten days of real life · 13:20–14:15 · 0:55

*On screen — Two bars on a 0 to 1 scale: shared model 0.58, with the personal layer 0.76, and +0.18 AUROC. On the right: 21 queues on all 10 days, 33 of 41 questions answered, 71% of queues fit.*

*Presenter cue — The right column top to bottom, then the two bars, and end on +0.18.*

Last thing: real life. Cyprien, one of us, used Harmony every day for ten days, with his own watch and his own Spotify.

He actually used it: 21 queues, every single day, and he answered 33 of 41 questions. And it worked: 71% of the time, he said yes, it fit.

And the learning? We tried to predict each of his answers before he gave it. The shared model: 0.58. With the personal layer: 0.76. So in just ten days, Harmony gained 0.18 AUROC, just by learning him.

*Advance to slide 9 at 14:15.*

## Slide 9 · Harmony. Your own music, at the right moment. · 14:15–15:00 · 0:45

*On screen — Three tiles: +0.18 AUROC in ten days of real life, 71% of queues fit, 0.34 s from tap to queue. Then Harmony and the slogan.*

*Presenter cue — The three tiles, then slow down and say the slogan looking at the room.*

So, back to my racing heart. Harmony read my watch, picked songs I love, and planned a way down. It learns me with every answer, plus 0.18 in ten days, it finds my pace, and it all runs on my phone, in a third of a second.

Harmony: your own music, at the right moment. And what it learns about you stays on your phone. Thanks for listening, happy to take your questions!

## Untimed backup

Slide 10 is hidden during the normal show. It contains archived app captures. Use it only if the prepared recording and the live or bundled demo are unavailable. Return to slide 2 at 5:45. See the [demo guide](demo-guide.md) for the exact fallback lines.
