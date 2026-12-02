# Harmony live demo guide

**Runtime 4:40** · from 0:40 to 5:20 in the 15-minute talk. Preview slide 2 before switching the projection to the phone. Use an independent timer, and keep the last 10 seconds of the demo for the return to slides.

## Prepare the device and the story

- Install the final build. In **Debug › Video**, turn **Scripted Stress queue** off: the demo shows the normal recommendation path. Leave the app on **Home**, with no queue playing.
- Watch paired and worn, phone unlocked. Home shows **Watch up to date** and the **Energy right now?** row; that row only appears when learning is active.
- No queue in the hour before the talk: an answer given during a queue or in the hour after is not used for learning. Rehearse the check-in before the queue, as in the script.
- Apple Intelligence on, in English, with its model downloaded. Without it, the player's reason and the **Your week** summary keep their fixed sentences, and the script still holds.
- Spotify Premium logged in on Harmony and on the Spotify app; network and audio checked; Spotify **Autoplay** off, so nothing plays after the queue. Rehearse one **Stress** queue: at least three playable songs, and a **Goal** song in Up next.
- In **Library**, note the share on the **… % found in MUSE.** line. If it is far from one in ten, change "about one song in ten" to match.
- **Your week** shows **Harmony matched … of your last … answers** only after 6 labelled check-ins in the last 14 days. Otherwise, use the fallback line of the last step.
- Focus mode on (no notifications on the projector), volume low until the first song, text size small enough for the whole screen to fit, mirroring tested both ways.
- Use the presenter's own account and history, or a demo profile. The new check-in and the **Yes** are demonstration events: keep them out of the pilot data.

## Recovery cues

| Trigger | Switch and action | Exact English line |
|---|---|---|
| Missing history, expired Spotify session or unreliable Wi-Fi before the talk | Start on **Home** with the bundled **Demo mode** already on. It seeds two weeks of check-ins and a week of listening in a separate store, and replaces Apple Health and Spotify with synthetic input and simulated playback. Walk the same route. | "I'm on Harmony's built-in demo profile today. The watch data, songs and earlier answers are prepared, and they go through exactly the same code." |
| Home shows **Watch not synced** | Say the line, then, in What counts now, explain the time or answers bar instead of the heart-rate bar. | "The watch hasn't synced in the last 30 minutes, so Harmony falls back to its time-of-day model. It still makes the queue." |
| Spotify shows **Can't play this**, or no song 8 seconds after tapping **Stress** | Switch to the local recording of the rehearsed flow if there is one, otherwise to Demo mode or to backup slide 11. Keep the time cues. | "Playback goes through Spotify, and it isn't responding. Here's the same Harmony flow, prepared in advance." |
| The jump to **Goal** or the **Did it fit?** prompt fails | Stop by 3:30, close the player, tap **Library**. | "At the end of every queue, Harmony asks: did it fit? That answer helps it pick the pace next time." |
| Mirroring disconnects | Play the recording at the cue. Without one, use Presenter View → See all slides → **11 Demo fallback**, then go straight to slide 2. Rehearse this navigation. | "The mirroring dropped, so here are captures of the app from an earlier build. The answer history is an example." |

For the recording, capture the same six steps on the final build, with audio optional, and note the six chapter times from the table. Save it locally and test that it opens without network access. The PowerPoint includes an archived screenshot fallback, so the recording is optional for delivery and useful for rehearsal.

## Running order

### 0:40–1:20 · 0:40 · One quick answer

*Écran — Home → Energy right now · Message clé — Check-ins give Harmony personal labels for energy and, since Phase 7, stress.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Home is open. Point at the **Watch up to date** badge. | Here's Harmony on my iPhone, paired with my Apple Watch. Watch up to date means a heart-rate reading from the last 30 minutes. And presenting in front of you right now, I'm a bit stressed. Perfect test case. |
| ▶ Tap **Energy right now?**, then the sixth of the seven steps, one below **High**. | First, a quick check-in: energy right now? Pretty high. |
| ▶ Leave **How does right now feel?** empty. Under **How stressed are you right now?**, tap the last step, **Very**. Tap **Save**. | And a question we added in Phase 7: how stressed am I? Very. These answers teach Harmony my own usual, on the phone only. |

### 1:20–2:20 · 1:00 · A queue for this moment

*Écran — Home → Stress → player · Message clé — The estimate sets where the queue starts; my choice sets where it goes.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ If a tile shows **For you**, point at it. Then tap **Stress**. | When Harmony is sure enough, it marks one tile For you; since Phase 7, when it's unsure of my energy, it doesn't guess. I know what I need anyway: Stress. |
| ▶ Wait for the player. Let two or three seconds of music play, then turn the volume down. Point at the song and the artist. | Ready in about a third of a second, playing through Spotify, from my own library. |
| ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot. | The dashed line is the plan: the energy Harmony aims for at each song, starting from my estimated energy now and stepping down, with positive songs. The circles are the songs it picked; the green dot is where we are. |
| ▶ Point at the sentence under the controls. | This sentence says why the queue starts here. Apple Intelligence rewords it on the phone, and a filter rejects any number or feeling word. |

### 2:20–2:55 · 0:35 · What counts now

*Écran — Player → What counts now · Message clé — The app shows which inputs moved the estimate, never a health value.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap that sentence, the one ending with a chevron. | Tap it, and you see what counts now. |
| ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends. | Each bar is a group of inputs: time of day, heart rate, steps, sleep and my answers. Right means more energy than my usual, left means less, and each bar is that group's exact share of the estimate. It shows a direction, never my heart rate. |
| ▶ Tap **Back to player**. | Back to the music. |

### 2:55–3:40 · 0:45 · Did it fit?

*Écran — Player → Up next → Did it fit? · Message clé — Fit answers, skips and likes teach Harmony the pace you like for each moment.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Up next** icon, right of the sentence. | Up next shows the whole queue. The last song is marked Goal: that's where the queue should leave me. |
| ▶ Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song before tapping anything else. | No time to listen to everything, so let's jump to the end. |
| ▶ Tap **Next**. On **Did it fit?**, tap **Yes**. | At the end, Harmony asks: did it fit? That answer, plus my skips and likes, teaches it the pace I like for each moment. And since Phase 7, if I skip two songs in a row, it re-plans the rest of the queue on the spot. |

*If it fails — No **Did it fit?** by 3:30: close the player, tap the **Library** tab, and say: "At the end of every queue, Harmony asks: did it fit? That answer helps it pick the pace next time."*

### 3:40–4:20 · 0:40 · Where song scores come from

*Écran — Library · Message clé — MuSe covers about one song in ten; the rest are estimated on the phone and by a language model.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Library** tab. | This is my Spotify library inside Harmony, over two thousand songs. To build a queue, each song needs two scores: energy and positivity. |
| ▶ Point at the line **… % found in MUSE.**, then at a **MUSE** badge and an **Estimated** badge. | Only about one song in ten is in MuSe, a public dataset scored from listener tags. The others are Estimated: the phone finds similar MuSe songs, and a language model gets just the title and the artist. A 2,000-song library is scored in under three minutes, in the background. |

### 4:20–5:20 · 1:00 · Your week

*Écran — Settings → Your week · Message clé — Phase 7 shows the week, how often Harmony matched my answers, and my energy rhythm, all on the phone.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Settings** tab, then **Your week**. | Last stop, a screen we added in Phase 7: Your week. |
| ▶ Point at the **This week** sentence. | This line sums up my week of queues. Apple Intelligence writes it on the phone, from counts only. |
| ▶ Point at **Harmony matched … of your last … answers** and its dots. | This is the honest part: each dot is one of my check-ins, and a filled dot means Harmony's guess, made just before I answered, was on the right side of my usual. |
| ▶ Scroll down to **Your energy over the day**. | Further down, my energy over the day, from the watch and from my answers. A gap means no data at that hour: unknown never counts as zero. |
| ▶ Scroll to the bottom and point at the last line. On the last sentence, switch the projection back to PowerPoint, slide 2. | Everything on this page stays on my iPhone. That's the app. Now let's look inside. |

*If it fails — The card shows **After 6 check-ins…** instead of the matched sentence: point at it and say: "After six check-ins, this card shows how often Harmony's guess matched my answers."*
