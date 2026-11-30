# Harmony — 15-minute presentation script

*Approximately 1,870 words at 125 words per minute. The headings and timestamps are speaking cues.*

## Introduction — 0:00–1:00

Imagine opening Spotify after a long day. You know you want something calmer, but you still have to scroll through songs, pick a starting track, and decide what should follow. Harmony is the iPhone app we built for our software engineering project to make that choice easier. It creates a short queue from music you already know, using recent Apple Watch data and the situation you select.

We designed it for four situations: waking up, feeling stressed, having low energy, and winding down. The engineering question was how to turn an incomplete picture from a watch and an unevenly described music library into a queue that makes sense. I’ll follow a queue from the first tap to playback, then show how Harmony learns from what happens next.

## Development — 1:00–14:00

### Architecture and song scoring — 1:00–4:00

Harmony needs two things to build a queue. It needs a way to describe the songs it can choose from, and it needs a starting point for the person listening. The iPhone brings those together. We wrote the app in Swift, use HealthKit for watch readings, Core ML to run the energy model, and SwiftData to store scores and feedback. Spotify provides the library and playback. The app talks to Spotify and HealthKit through provider interfaces, so we can run the same queue logic with synthetic data in the simulator. That lets us reproduce a specific watch history or library when we test.

Let’s start with the songs. Each gets two scores between zero and one. Energy describes how calm or energetic the song is, and positivity describes how positive it sounds. Harmony first looks up the track in MuSe, a public dataset built from music tags, using a SQLite table bundled with the app. We look for the Spotify ID first, then try a cleaned-up title and first artist. This second lookup can recover a match when a release has a different ID or its title includes a remaster label.

Even with both lookups, MuSe covered just eleven percent of a team member’s library of about two thousand songs. For the rest, the app sends titles and artist names in batches to a language model through a Cloudflare Worker. The Worker holds the API key and limits requests per user. Health readings and listening feedback stay on the device during normal use. The first scoring run took about two minutes and forty seconds in the background. Scores are saved after each batch, so an interrupted run can resume with the songs still waiting. If the model returns an unusable score for a song, Harmony gives it a neutral score and uses it as a last resort.

That gave us broader coverage, with a clear trade-off. Across three trials, the model’s rankings fell short of our target for agreement with MuSe. Agreement was stronger for songs with more tags, which suggests that the quality of the reference also affects the comparison. We kept the fallback to distinguish among songs that would otherwise all receive the same neutral score. The app shows where each score came from.

### Estimating the listener’s starting state — 4:00–7:05

Now imagine the listener taps Wind-down. Harmony reads heart rate, steps, and sleep from HealthKit and computes a fresh estimate on the phone. Many of the inputs compare a recent measurement with the person’s own history over the previous fourteen days. A heart rate of eighty beats per minute can be normal for one person and unusually high for another. We also compare recent heart rate with what’s usual for that time of day, since the same reading can mean something different in the morning and evening.

Getting those inputs right took work. The Fitbit devices in our training dataset, EmoPhone, recorded heart rate much more often than we observed on the Apple Watch. We tested using one reading per five-minute interval. On the first wave of data, performance was nearly the same as with the full series. We also handle gaps explicitly. The model fills missing inputs with medians from the training data. If there’s no heart-rate reading in the last thirty minutes, Harmony switches to a separate time-of-day model. The app discards the raw watch samples after processing.

We trained a logistic regression in Python to estimate the probability that someone feels more activated than usual. The labels come from how participants rated themselves at the time. We kept whole participants together when splitting the data, so we could test on people the model had never seen. We compared boosted trees and a small neural network on the same splits. Their gains were within the variation between splits, so we kept the simpler model.

With seventeen inputs, it reached an AUROC of about zero point six on a held-out EmoPhone wave. The time-of-day model scored about zero point five three. That means the watch model was a little better at ranking higher-activation moments above lower-activation ones. On a separate UC Irvine dataset with different participants, devices, and a different rating scale, performance was around chance.

A separate challenge was making sure the model received the same inputs on the phone as it did during training. Core ML runs the exported model, while Swift computes the features. Python generates synthetic watch histories with expected features and predictions. Our Swift tests check those values for cases like a night of missing sleep data or an hour when the watch was taken off. That catches differences in how the two implementations interpret the same data.

### Turning an estimate into a queue — 7:05–9:15

That estimate now has to become a decision about music. Most shared-model probabilities cluster near the middle of the scale. If we used them directly, the opening track would tend to have medium energy, even on a relatively active evening. When there’s enough history, Harmony ranks the current estimate against the person’s own estimates from the previous fourteen days. If it’s higher than roughly eighty percent of them, the opening energy target is around zero point eight. With too little history for that comparison, the app uses the shared probability directly.

For Wind-down, Harmony aims to start near that energy level and move toward calmer music. If the starting point is already calmer than the goal, it keeps the targets flat. A small gap gives us three songs, and a larger one gives us five. In the gradual strategy, the first one or two tracks match the listener’s current level, and the remaining targets are spaced out toward the goal. The same rule works in the other direction for Wake-up.

For each position, Harmony looks for a song close to the energy target. It favors artist variety, avoids recently queued songs, and rules out tracks the user has skipped twice in that situation. Positivity matters especially for Stress and Low Energy. If the library has no close match, Harmony can suggest up to two tracks from MuSe linked to an artist or genre in the library, after checking the tracks on Spotify. The player explains the plan in plain English. For this example, it might say, “Energetic songs first, then calmer.” Harmony passes the finished queue to Spotify as a private playlist so the tracks play in the intended order.

### Learning from check-ins and listening feedback — 9:15–12:35

Harmony has two things to learn from the listener. What counts as unusually high energy for this person? And how do they like a queue to move? A one-tap check-in helps answer the first question. A song skip can help answer the second.

If the user enables check-ins, Harmony asks how their energy feels right now. They can tap Low, Medium, High, or Not now. An answer becomes a training label once there are at least five earlier answers in the previous fourteen days. The app compares the new response with the average of those earlier answers. That gives Harmony a way to interpret what Medium means for this particular user.

The app learns a single number on top of the shared energy model. It’s an offset to the model’s log-odds, which shifts the estimated probability up or down depending on how the person’s answers compare with what the shared model expected. A prior keeps the offset small while evidence is scarce. Recent answers carry more weight, so the adjustment fades if someone stops responding. Once there are five usable labelled answers in the window, the personalized probability can set the queue’s starting point.

We tested the idea by replaying EmoPhone chronologically, simulating two answers per day and making each prediction using earlier answers only. From days eight to fourteen, the personal estimate reached an AUROC of about zero point eight two, compared with zero point five two for the shared estimate. That figure pools predictions across participants. In an earlier analysis that measured improvement within each person, the gain was smaller. The simulation shows that the answers carry a signal and gives us a reason to measure how much they help in everyday use.

The second loop learns the pace of the queue. Harmony can move gradually, jump halfway toward the goal on the second track, or stay near the starting energy longer. It uses feedback from earlier queues in the same situation. A direct answer to “Did it fit?” takes priority. Otherwise, the app uses skips and completed tracks. Likes can add to the reward in either case.

The algorithm is called Thompson sampling. It draws a plausible reward for each strategy based on the feedback so far, then picks the strategy with the highest draw. Harmony also makes some choices uniformly at random, so every strategy keeps a chance to be tried. That matters if, for instance, the gradual strategy gets lucky in the first few Wind-down sessions.

### Performance and the pilot — 12:35–14:00

We also checked whether the system feels responsive on a real phone. On an iPhone 16 with almost twenty-five hundred songs, the queue appeared in about a third of a second at the median, with a fresh state estimate adding about fifteen hundredths of a second. Those measurements cover the time to show the queue. Spotify playback starts in a separate step.

The next check is a one-week pilot with one team member wearing an Apple Watch. Both learning loops were switched on during the first evening. We’re tracking early skips, answers to “Did it fit?”, and how well the shared and personal estimates predict check-ins. We’re also measuring how often watch data are available. The pilot is still in progress. With one participant and no comparison queue, its main purpose is to see whether the workflow holds up in daily use and whether either loop gets enough feedback to adapt.

## Conclusion — 14:00–15:00

Harmony now turns watch readings and a Spotify library into a short queue with a clear direction. The shared model gives the app a starting point and offers a modest improvement over the clock on EmoPhone. The check-ins help it learn the listener’s usual energy, while listening feedback helps it learn how quickly to change the music.

The next step would be to test both loops with more Apple Watch users and a comparison queue. We’d want to see whether people answer often enough for the personal estimate to help, and whether the queues feel more appropriate as the app adapts. For the listener, that comes back to a simple test. When you tap Wind-down, does the first song fit the moment, and does the rest of the queue take you where you wanted to go?

## Sources

- [Project report](main.pdf)
- [Technical blog](../index.md)
- [Architecture and project documentation](PROJECT.md)
- [Pilot protocol](pilot-protocol.md)
