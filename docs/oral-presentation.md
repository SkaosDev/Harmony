# Harmony — 15-minute oral presentation

*The headings and timestamps are speaking cues.*

## Introduction · 0:00–0:55

Imagine it’s late at night. You want to wind down, and you already have hundreds of songs you like. But finding the right first track, and then deciding what should follow it, takes more effort than you want to spend at that moment.

That’s the problem we tackled with Harmony, an iPhone prototype developed for our software engineering course at Hanyang University. It builds a short queue from your Spotify library for four situations: waking up, feeling stressed, running low on energy, or winding down. When Apple Watch data is available, Harmony uses it to decide where the queue should start. I’ll follow a wind-down queue from that first tap through to playback, then explain what our evaluation tells us about the value of the watch.

## Architecture and data flow · 0:55–2:50

When you tap Wind-down, Harmony has two pieces of information to work with. It has a goal, which is to move toward calmer music, and it has an estimate of where to start. Those are separate decisions. The situation you choose sets the direction. The estimate helps decide how calm the first track should be and how gradually the queue should change.

We organized the app around two interfaces, one for music and one for health data. The music provider handles Spotify sign-in, library import and playback. The health provider reads the signals the user has authorized through HealthKit. The recommendation logic works with the data returned by those interfaces. That means we can swap in demo providers with synthetic data and run the same recommendation flow in the simulator. We can reproduce a particular evening or a missing watch signal without waiting for either to happen on a real device.

The iPhone handles the state estimate, track selection and feedback storage. Harmony keeps hourly and nightly health summaries locally and uses raw readings temporarily when it computes the estimate. The one cloud component we operate is a Cloudflare Worker for scoring tracks that our local catalog cannot identify. To score a track, the language model receives its title and artist metadata. The Worker holds the model’s API key, and the health readings stay on the phone.

## Estimating a starting point · 2:50–5:35

The hardest part of estimating a starting point is deciding what a watch reading means for a particular person. The same heart rate might be routine for one person and unusually high for another. Harmony compares recent readings with the user’s own history over the previous fourteen days. For heart rate, that personal reference needs data from at least seven separate days. While the reference is still being built, the app can use recent readings and fill missing comparison values with medians from training. If it has no heart-rate reading from the last thirty minutes, it uses a separate time-only model.

The watch-based model has seventeen inputs. They describe the time of day, recent heart rate and steps, and the previous night’s sleep. The model sees both recent measurements and, when available, how far those measurements are from the user’s usual values. One detail that mattered was the difference between the training device and the device we actually use. The Fitbit in our training data sampled heart rate roughly every five seconds. An Apple Watch can sample much less often at rest. In our initial tests, using one reading per five-minute interval gave practically the same performance, so we built the features around sparser data.

We trained a logistic regression on EmoPhone, a dataset that pairs wearable readings with how participants said they felt at the time. Our target was whether the participant reported feeling more activated than their own average. Harmony turns that estimate into a starting energy target for the queue. The user still chooses Stress explicitly. Our experiments found too little evidence to suggest that situation automatically.

Training happens offline in Python, and energy inference runs on the iPhone through Core ML. The important engineering question was whether Swift and Python meant the same thing by a feature. For example, the two implementations need to agree on what a recent window contains and how missing readings are handled. We generated shared synthetic cases in Python, then used them to check the Swift inputs and predictions. The probabilities matched to within one millionth. That gives us a way to catch changes in the phone implementation that would otherwise quietly alter the model’s behavior.

## Scoring the Spotify library · 5:35–7:55

Once we have a starting point for the listener, we need a way to compare it with the tracks in their library. Harmony gives each track two scores, energy and positivity. Energy determines how closely it matches a position in the queue. Positivity helps distinguish between tracks with similar energy when the user chooses Stress or Low Energy.

The first source is MuSe, a public music dataset based on listener tags. We ship a reduced copy as a local SQLite database and look for a match by Spotify ID or by title and artist. We convert the original values to percentile ranks. The raw scores clustered in the middle, which left very few tracks near the calm end of our scale. With percentiles, an energy of point two has a concrete meaning. It puts a track among the calmer twenty percent of the MuSe catalog.

Coverage was the main difficulty. In a team member’s library of just over two thousand tracks, MuSe matched about eleven percent. For the rest, Harmony requests estimates from a language model and caches the scores locally. On that library, the first scoring pass took about two and a half minutes in the background. Later passes can reuse the stored scores and focus on new tracks.

We checked the language model against MuSe on songs for which we had both scores. Agreement fell short of the threshold we had set in advance across three trials. The comparison also showed a limitation of the reference itself. Many MuSe tracks had very few tags, and agreement was generally stronger on tracks with more tags. We kept the fallback because it gave us enough coverage to use the listener’s library. That makes actual listening feedback especially important. The scores give us an ordering to try, and the way people respond to the queues is how we can judge whether that ordering works for them.

## From a queue on screen to music in Spotify · 7:55–10:35

Let’s go back to Wind-down. In the gradual strategy, if the estimated starting point is well above the calm target, Harmony builds a five-track queue. The first two tracks aim for the starting level. The next three step down toward the goal. If the gap is small, three tracks are enough. And if the starting point is already below the wind-down target, the queue stays at that calmer level. The same principle works in the other direction for Wake-up.

For each position, Harmony looks for a library track close to the target energy. It also gives some weight to variety, so an artist who already appears in the queue is less likely to appear again. A track that was skipped quickly twice in the same situation is left out of future queues for that situation. If the library has no close match, Harmony can suggest up to two MuSe tracks from familiar artists or genres. It checks the title and artist against Spotify before using a suggestion because some of the catalog’s Spotify IDs point to a different track.

Getting the right sequence onto the screen was one part of the job. Getting Spotify to play it in that order was another. In our iPhone tests, adding tracks directly to Spotify’s queue left tracks from previous Harmony sessions ahead of the new ones. We also tried rewriting a single private playlist, and Spotify sometimes played its previous contents. We solved that by creating a fresh private playlist for each queue and asking Spotify App Remote to play it. Harmony removes its older playlists from the library so they don’t accumulate.

We measured the screen and playback separately. In twelve runs on an iPhone 16, the median time from tapping a situation to having a queue ready on screen was point three four seconds. The measurement was taken before we added a fresh state estimate on each tap, and those runs used tracks already in the library. Spotify starts playback separately. When the queue ends, Harmony asks a short question, “Did it fit?” That answer can help it choose how to shape a future queue.

## Evaluation, personalization and pilot · 10:35–14:00

We started by asking whether watch data improves the state estimate compared with using the time of day alone. We kept each participant’s responses together in cross-validation. A random split of individual responses could put the same person’s habits into both training and testing. We then checked the model on a third wave of data that had been held out for the comparison.

On that wave, the time-only model scored about point five three on a measure called A U R O C. Adding heart rate brought it to point five seven. The final seventeen-input model, which also uses steps and sleep, reached about point six zero. On this scale, point five is chance. Heart rate accounted for most of the gain, and the estimate still had limited ability to distinguish higher-activation moments. When we tested on a separate UC Irvine dataset collected with different devices and a different reporting schedule, performance fell to around chance.

That result motivated a second approach. Harmony can ask an optional one-tap question about the listener’s energy. Earlier answers adjust the shared estimate on the phone, with more weight given to recent answers. The shared model gives the user a starting point on day one, and the adjustment can take over once there are enough labelled answers. To test the idea offline, we replayed answers in time order, giving each prediction access only to answers that came before it. The adjustment improved performance on those historical data.

Harmony also learns from what happens after a queue starts. It can choose among three ways of moving toward the same goal: step down gradually, make a larger move early, or hold the starting level longer. The app uses Thompson sampling to choose a strategy, giving more weight to strategies that worked well in past queues for that situation while still giving the other strategies a chance. The fit answer is the clearest feedback. Skips and likes also help the app learn from playback.

The one-week pilot follows a single team member. Harmony uses watch data each day when available and logs when it falls back to the time-only estimate. The first day began with personalization running in the background for comparison. The team switched it on that evening so the pilot could show how the queues change with use. We track early skips, fit answers, and watch coverage. We also compare the shared and personal estimates recorded just before each check-in answer. Listening results are still pending. The pilot can tell us how reliably the system works for that participant and guide a larger comparison of queue quality.

## Conclusion · 14:00–15:00

Harmony takes a simple choice, like Wind-down, and turns it into a short sequence the user can play in Spotify. The first track is chosen to fit the estimated starting point, and the rest of the queue moves toward the goal the user selected. We built that flow end to end, kept health processing on the iPhone, and gave the app a way to keep working when watch data is missing.

The offline tests showed that watch data adds a modest signal, mostly through heart rate. The pilot tests how well the app works in daily use with personalization active. A larger comparison could then answer the question that matters to someone using Harmony at the end of a long day. When they tap Wind-down, are they more likely to keep listening and say the music fit?

## Sources

- [Course report](main.tex)
- [Technical documentation and evaluation](PROJECT.md)
- [Pilot protocol and amendment](pilot-protocol.md)
- [Implementation status](TODO.md)
