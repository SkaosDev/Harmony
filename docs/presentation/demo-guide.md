# Harmony live demo guide

**Runtime 4:30** · from 1:30 to 6:00 in the 15-minute talk, right after slide 2 (the pipeline). Use an independent timer, and keep the last 10 seconds of the demo for the return to slide 3.

## Prepare the device and the story

- Install the final build. In **Debug › Video**, turn **Scripted Stress queue** off: the demo shows the normal recommendation path. Leave the app on **Home**, with no queue playing.
- Watch paired and worn, phone unlocked. Home shows **Watch up to date** and the **Energy right now?** row; that row only appears when learning is active.
- No queue in the hour before the talk: an answer given during a queue or in the hour after is not used for learning. Rehearse the check-in before the queue, as in the script.
- **Library:** note the share on the **… % found in MUSE.** line; if it is far from one in ten, change "about one song in ten" to match. If the library is far from two thousand songs, change "over two thousand" too. Pick one artist whose songs show both a **MUSE** and an **Estimated** badge, and rehearse typing the name. Optional: like one new song on Spotify shortly before the talk, so it appears at the top after **refresh**; skip that line if it is not there after two seconds.
- **About & privacy** shows the two-curve **Your answers** card, and **Your week** shows **Harmony matched … of your last … answers**, only after 6 check-ins in the last 14 days. Otherwise, use the fallback lines of those steps.
- Apple Intelligence on, in English, with its model downloaded. Without it, the player's reason and the **Your week** summary keep their fixed sentences, and the script still holds.
- Spotify Premium logged in on Harmony and on the Spotify app; network and audio checked; Spotify **Autoplay** off, so nothing plays after the queue. Rehearse one **Stress** queue: at least three playable songs, and a **Goal** song in Up next.
- Focus mode on (no notifications on the projector), volume low until the first song, text size small enough for the whole screen to fit, mirroring tested both ways.
- Use the presenter's own account and history, or a demo profile. The new check-in and the **Yes** are demonstration events: keep them out of the pilot data.

## Recovery cues

| Trigger | Switch and action | Exact English line |
|---|---|---|
| Missing history, expired Spotify session or unreliable Wi-Fi before the talk | Start on **Home** with the bundled **Demo mode** already on. It seeds two weeks of check-ins and a week of listening in a separate store, and replaces Apple Health and Spotify with synthetic input and simulated playback. Its Library is 50 made-up songs without covers. Walk the same route. | "I'm on Harmony's built-in demo profile today. The watch data, songs and earlier answers are prepared, and they go through exactly the same code." |
| Home shows **Watch not synced** | Say the line, then, in What counts now, explain the time or answers bar instead of the heart-rate bar. | "The watch hasn't synced in the last 30 minutes, so Harmony falls back to its time-of-day model. It still makes the queue." |
| Spotify shows **Can't play this**, or no song 8 seconds after tapping **Stress** | Switch to the local recording of the rehearsed flow if there is one, otherwise to Demo mode or to backup slide 12. Keep the time cues. | "Playback goes through Spotify, and it isn't responding. Here's the same Harmony flow, recorded on this phone." |
| The jump to **Goal** or the **Did it fit?** prompt fails | Stop by 4:55, close the player, tap **Settings**. | "At the end of every queue, Harmony asks: did it fit? That answer is the reward for the next queue." |
| Mirroring disconnects | Play the recording at the cue. Without one, use Presenter View → See all slides → **12 Demo fallback**, then go straight to slide 3. Rehearse this navigation. | "The mirroring dropped, so here are captures of the app from an earlier build. The answer history is an example." |

For the recording, capture the same eight steps on the final build, with audio optional, and note the eight chapter times from the table. Save it locally and test that it opens without network access. CSE 406 recommends a pre-recorded demo and asks for the demo video on the LMS, so the recording is worth making even if the live demo works.

## Running order

### 1:30–1:50 · 0:20 · Pick a moment

*Écran — Home · Message clé — Harmony runs on my iPhone with my Apple Watch; I only pick a moment.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Home is open on the mirrored iPhone. Point at the **Watch up to date** badge, then the four tiles. | This is Harmony on my iPhone. Watch up to date: it has my heart rate from the last half hour. Four moments to pick from. And speaking in front of you right now, I'm a bit stressed: perfect test case. |

### 1:50–2:40 · 0:50 · My own library ③

*Écran — Library · Message clé — Harmony plays my own Spotify library; every song needs an energy and a positivity score, from MuSe or estimated.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Library** tab. Scroll slowly through a few covers. | First, the raw material: my own Spotify library, over two thousand liked songs, imported in about fifteen seconds. |
| ▶ Point at the line **… % found in MUSE.** | Each song needs two scores, energy and positivity: that's problem three. Only about one song in ten is in MuSe, a public dataset scored from listener tags. |
| ▶ Tap **Title or artist**, type the prepared artist, and point at a **MUSE** badge, then an **Estimated** badge. | Blue: the score comes from MuSe. Orange, Estimated: similar MuSe songs found on the phone, plus a language model that gets only the title and the artist. |
| ▶ Clear the search. Tap the **refresh** arrow next to the Spotify logo, then point at the top of the list. | Refresh imports what I liked since; new songs are scored in the background, a whole library in under three minutes. |

*If it fails — In **Demo mode** the list shows made-up titles without covers and **80% found in MUSE.** Say: "In demo mode this is a prepared set of fifty songs; on my real library, only about one song in ten is in MuSe."*

### 2:40–3:05 · 0:25 · One quick answer ②

*Écran — Home → Energy right now? · Message clé — Each check-in is a personal label for energy and stress.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Home** tab, then **Energy right now?**, then the sixth of the seven steps, one below **High**. | Back home, a quick check-in: energy right now? Pretty high. |
| ▶ Leave **How does right now feel?** empty. Under **How stressed are you right now?**, tap the last step, **Very**. Tap **Save**. | Stressed? Very. Each answer becomes a label, above or below my own usual: that's what problem two learns from. |

### 3:05–3:55 · 0:50 · A queue for this moment ①

*Écran — Home → Stress → player · Message clé — The estimate sets where the queue starts; my choice sets where it goes.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ If a tile shows **For you**, point at it. Then tap **Stress**. | When Harmony is confident, it marks one tile For you; when it's unsure, it stays quiet. I know what I need: Stress. |
| ▶ Wait for the player. Let two or three seconds of music play, then turn the volume down. Point at the song and the artist. | A third of a second later: a song from my own library, playing through Spotify. |
| ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot. | The dashed line is the plan: it starts from my estimated energy now and steps down toward calm. The circles are the songs Harmony picked for each step. |
| ▶ Point at the sentence under the controls. | And this sentence says why. Apple Intelligence rewords it on the phone, and a filter rejects any number or feeling word. |

*If it fails — Spotify shows **Can't play this**, or no song 8 seconds after tapping **Stress**: switch to the recording and say: "Playback goes through Spotify, and it isn't responding. Here's the same Harmony flow, recorded on this phone."*

### 3:55–4:25 · 0:30 · What counts now ①

*Écran — Player → What counts now · Message clé — The estimate is explainable: each input group's exact share, never a health value.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap that sentence, the one ending with a chevron. | Why does it think my energy is high? Tap, and you see what counts now. |
| ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends. | Each bar is a group of inputs: time of day, heart rate, steps, sleep and my answers, with its exact share of the estimate, toward more or less energy than my usual. A direction, never my heart rate. |
| ▶ Tap **Back to player**. | Back to the music. |

### 4:25–5:00 · 0:35 · Did it fit? ②

*Écran — Player → Up next → Did it fit? · Message clé — Fit answers, skips and likes are the reward of the second learning loop.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Up next** icon, right of the sentence. | Up next shows the whole queue; the last song is the Goal, where the queue should leave me. |
| ▶ Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song before tapping anything else. | Let's jump to the end. |
| ▶ Tap **Next**. On **Did it fit?**, tap **Yes**. | Did it fit? Yes. That answer, plus skips and likes, is the reward Harmony learns from to shape the next queue. And two skips in a row re-plan the rest of the queue on the spot. |

*If it fails — No **Did it fit?** by 4:55: close the player and go on to Settings, saying: "At the end of every queue, Harmony asks: did it fit? That answer is the reward for the next queue."*

### 5:00–5:30 · 0:30 · What it learned about me ②

*Écran — Settings → About & privacy → Your answers · Message clé — The personal layer at work: the watch-only estimate against the one tuned by my answers.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Settings** tab, then **About & privacy**. Scroll down to the **Your answers** card. | So, does it actually learn me? |
| ▶ Point at the grey **Watch only** line, the green **With your answers** line, then the row of triangles. | Grey is what the watch alone says. Green is the same estimate tuned by my answers, these triangles, above or below my usual. The gap between the two lines is what Harmony learned about me, on this iPhone only. |

*If it fails — The card shows **Not enough answers yet.**: point at it and say: "After six check-ins, this card shows the watch-only estimate against the one tuned by my answers."*

### 5:30–6:00 · 0:30 · Your week ②

*Écran — Settings → Your week · Message clé — Harmony measures itself on my own answers, and unknown stays unknown.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap back, then **Your week**. Point at **Harmony matched … of your last … answers** and its dots. | Your week. Each dot is one of my check-ins; filled means Harmony's guess, made before I answered, was on the right side of my usual. |
| ▶ Scroll down to **Your energy over the day**. | My energy over the day: a gap means no data at that hour. Unknown never counts as zero. |
| ▶ On the last sentence, switch the projection back to PowerPoint, slide 3. | Everything you've seen ran on this phone. Now let's open the hood. |

*If it fails — The card shows **After 6 check-ins…** instead of the matched sentence: point at it and say: "After six check-ins, this card shows how often Harmony's guess matched my answers."*
