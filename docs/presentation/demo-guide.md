# Harmony live demo guide

**Runtime 5:00** · from 0:45 to 5:45 in the 15-minute talk, right after slide 1 (the hook). Use an independent timer, and keep the last 10 seconds of the demo for the return to slide 2.

## Prepare the device and the story

- Install the final Debug build. In **Debug › Video**, turn **Scripted Stress queue** on and check that its five songs (SPAGHETTI, Secondhand, F.T.S., Flying High, Speed of Sound) each show an energy, none **Missing**. With it on, **For you** is always on **Stress**, and Stress always plays these five songs on the Stress plan, never re-picked. Leave the app on **Home**, with no queue playing.
- Watch paired and worn, phone unlocked. Home shows **Watch up to date** and the **Energy right now?** row; that row only appears when learning is active.
- No queue in the hour before the talk: an answer given during a queue or in the hour after is not used for learning. Rehearse the check-in before the queue, as in the script.
- **Library:** note the share on the **… % found in MUSE.** line; if it is far from one in nine, change "about one song in nine" to match. If the library is far from two thousand songs, change "about two thousand of them" too. Rehearse the scroll: know where a blue **MUSE** badge and an orange **Estimated** badge are on screen together, and stop there. No search and no refresh during the talk.
- **About & privacy** shows the two-curve **Your answers** card, and **Your week** shows **Harmony matched … of your last … answers**, only after 6 check-ins in the last 14 days. Otherwise, use the fallback lines of those steps.
- Apple Intelligence on, in English, with its model downloaded. Without it, the player's reason and the **Your week** summary keep their fixed sentences, and the script still holds.
- Spotify Premium logged in on Harmony and on the Spotify app; network and audio checked; Spotify **Autoplay** off, so nothing plays after the queue. Rehearse the **Stress** queue: SPAGHETTI plays first and **Speed of Sound** is the **Goal** in Up next. Spotify gets 10 seconds per try to start the first song.
- Focus mode on (no notifications on the projector), volume low until the first song, text size small enough for the whole screen to fit, mirroring tested both ways.
- Use the presenter's own account and history, or a demo profile. The new check-in and the **Yes** are demonstration events: keep them out of the pilot data.

## Recovery cues

| Trigger | Switch and action | Exact English line |
|---|---|---|
| Missing history, expired Spotify session or unreliable Wi-Fi before the talk | Start on **Home** with the bundled **Demo mode** already on. It seeds two weeks of check-ins and a week of listening in a separate store, and replaces Apple Health and Spotify with synthetic input and simulated playback. Its Library is 50 made-up songs without covers. Walk the same route. | "I'm on Harmony's built-in demo profile today. The watch data, songs and earlier answers are prepared, and they go through exactly the same code." |
| Home shows **Watch not synced** | Say the line, then, in What counts now, explain the time or answers bar instead of the heart-rate bar. | "The watch hasn't synced in the last 30 minutes, so Harmony falls back to its time-of-day model. It still makes the queue." |
| Spotify shows **Can't play this**, or no song 12 seconds after tapping **Stress** | Switch to the local recording of the rehearsed flow if there is one, otherwise to Demo mode or to backup slide 10. Keep the time cues. | "Playback goes through Spotify, and it isn't responding. Here's the same Harmony flow, recorded on this phone." |
| The jump to **Goal** or the **Did it fit?** prompt fails | Stop by 4:30, close the player, tap **Settings**. | "At the end of every queue, Harmony asks: did it fit? That answer is the reward for the next queue." |
| Mirroring disconnects | Play the recording at the cue. Without one, use Presenter View → See all slides → **10 Demo fallback**, then go straight to slide 2. Rehearse this navigation. | "The mirroring dropped, so here are captures of the app from an earlier build. The answer history is an example." |

For the recording, capture the same eight steps on the final build, with audio optional, and note the eight chapter times from the table. Save it locally and test that it opens without network access. CSE 406 recommends a pre-recorded demo and asks for the demo video on the LMS, so the recording is worth making even if the live demo works.

## Running order

### 0:45–1:05 · 0:20 · Harmony on my iPhone

*Écran — Home · Message clé — Harmony is connected to my Apple Watch; I only pick a moment.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Home is open on the mirrored iPhone. Point at the **Watch up to date** badge, then sweep over the four tiles. | So this is Harmony, on my phone. It's connected to my watch, so it knows my heart rate from the last half hour. I just pick a moment: wake-up, stress, low energy, wind-down. And the songs come from… |

### 1:05–1:55 · 0:50 · My own music

*Écran — Library · Message clé — Harmony plays my own Spotify library, and knows how energetic and how positive each song is.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Library** tab. Scroll slowly through the covers. | …my own library. These are my liked songs on Spotify, around two thousand of them. |
| ▶ Stop on a screen that shows both badges. Point at a blue **MUSE** badge, then an orange **Estimated** badge. | To pick the right song, Harmony needs to know two things about each one: how energetic it is, and how happy it sounds. For the blue ones, we found that in a public dataset called MuSe. That's only about one song in nine. For all the orange ones, our AI guessed it. I'll show you how in a bit. |

*If it fails — In **Demo mode** the list shows made-up titles without covers and **80% found in MUSE.** Say: "In demo mode this is a prepared set of fifty songs; on a real library, only about one song in nine is in MuSe."*

### 1:55–2:25 · 0:30 · How I feel right now

*Écran — Home → Energy right now? · Message clé — A one-tap check-in teaches Harmony my own usual.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Home** tab, then **Energy right now?**. Tap the sixth of the seven steps, one below **High**. | Now, honestly? Standing here, I'm stressed. Every now and then, Harmony asks me how I feel. Energy? Pretty high. |
| ▶ Leave **How does right now feel?** empty. Under **How stressed are you right now?**, tap the last step, **Very**. Tap **Save**. | Stress? Very. That one tap helps Harmony learn what's normal for me. |

### 2:25–3:25 · 1:00 · A queue for this moment

*Écran — Home → Stress → player · Message clé — The estimate sets where the queue starts; the moment sets where it goes.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ If a tile shows **For you**, point at it. Then tap **Stress**. | So: Stress. |
| ▶ Wait for the player. Let two or three seconds of music play, then turn the volume down. Point at the song and the artist. | Boom, the queue is ready in a third of a second, with a song I actually know, playing through Spotify. |
| ▶ Trace the dashed **Plan** line from left to right. Point at the **Songs** circles, then the green **Now** dot. | This curve is the plan. It starts where Harmony thinks my energy is right now, and brings me down, step by step. Each circle is the song it picked for that step. |
| ▶ Point at the sentence under the controls. | And this little sentence explains why. It's written right here on the phone, by Apple Intelligence. |

*If it fails — Spotify shows **Can't play this**, or no song 12 seconds after tapping **Stress**: switch to the recording and say: "Playback goes through Spotify, and it isn't responding. Here's the same flow, recorded on this phone."*

### 3:25–3:55 · 0:30 · Why this estimate

*Écran — Player → What counts now · Message clé — The estimate is explainable, and never shows a health value.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap that sentence, the one ending with a chevron. | Why does it think I'm that energetic? I just tap here. |
| ▶ Point at the longest bar, then at the **Less energy** and **More energy** ends. Tap **Back to player**. | Each bar is one signal, time of day, heart rate, steps, sleep, my answers, and how much it pushes my energy up or down. And notice: it never shows my actual health numbers. |

### 3:55–4:35 · 0:40 · Did it fit?

*Écran — Player → Up next → Did it fit? · Message clé — My answer, skips and likes teach Harmony the pace I like.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Up next** icon, right of the sentence. Tap the song marked **Goal**, then **Back to player**. Wait until the player shows that song. | Here's the whole queue. The last song is the goal, where it wants to leave me. Let's skip to the end. |
| ▶ Tap **Next**. On **Did it fit?**, tap **Yes**. | Did it fit? Yes. That answer, plus my skips and likes, is how Harmony learns the pace I like. |

*If it fails — No **Did it fit?** by 4:30: close the player and go on to Settings, saying: "At the end of every queue, Harmony asks: did it fit? That's how it learns the pace I like."*

### 4:35–5:10 · 0:35 · It learns me

*Écran — Settings → About & privacy → Your answers · Message clé — The watch-only estimate against the one tuned by my answers.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap the **Settings** tab, then **About & privacy**. Scroll down to the **Your answers** card. | So, does it actually learn me? |
| ▶ Point at the grey **Watch only** line, then the green **With your answers** line. | The grey line is what the watch alone says. Green is after learning from my answers. That gap is Harmony getting to know me, and it all stays on this phone. |

*If it fails — The card shows **Not enough answers yet.**: point at it and say: "After six check-ins, this card shows the watch alone against the estimate tuned by my answers."*

### 5:10–5:45 · 0:35 · It grades itself

*Écran — Settings → Your week · Message clé — Every week, Harmony checks its guesses against my answers.*

| Action à effectuer | Texte à prononcer |
|---|---|
| ▶ Tap back, then **Your week**. Point at **Harmony matched … of your last … answers** and its dots. | And here, in Your week, it grades itself. Each dot is one of my answers; a filled one means Harmony had guessed right, before I answered. |
| ▶ On the last sentence, switch the projection back to PowerPoint, slide 2. | That's Harmony. Now let's see how it works under the hood. |

*If it fails — The card shows **After 6 check-ins…** instead of the matched sentence: point at it and say: "After six check-ins, this card shows how often Harmony guessed right."*
