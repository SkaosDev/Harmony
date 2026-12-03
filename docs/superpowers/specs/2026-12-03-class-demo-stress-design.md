# Class demo: scripted Stress (design, 3 Dec 2026)

## Why

For the live demo in class, Clément plays someone stressed. The demo must run on his real
iPhone with his real Spotify library and real playback, but the Stress part must be scripted so
that nothing can go wrong: "For you" always on Stress, and always the same queue, chosen from his
own library so that its energy falls along the app's real Stress plan while its positivity rises.

## Goals

- With the Debug switch on: "For you" is always on Stress, and Stress always plays the same five
  library songs, in order.
- The curve looks exactly like a real Stress queue: the plan is the app's own S1 plan
  (`QueueTargets.targets`, five songs since |e0 − 0.30| > 0.3), starting at the first song's
  energy, so each song's circle sits on its step.
- The queue cannot change during the demo: no re-pick after two skips (A2, TODO 7.14).
- Spotify gets more time to start the first song: 10 s per try instead of 5 (3 tries), for
  every queue. No silent fallback (Clément's call). As before, "Can't play this" appears only
  when Spotify cannot connect or refuses a command; a first song that never starts is only logged.
- With the switch on but none of the five songs in the library (Demo mode's made-up songs),
  Stress is computed as usual instead of failing.

## Non-goals

- The Settings "Demo mode" (synthetic songs and watch data, no Spotify) is unchanged; it stays
  the offline fallback.
- Everything else stays real: watch badge, reason, "What counts now", check-in, "Did it fit?",
  "Your answers", "Your week".
- Release builds: the switch stays Debug-only, as it is today.

## Anti-goals

- A switch visible to the audience (Settings is shown during the demo).
- A queue whose curve goes up, or whose songs sit far from the plan.

## The queue (from the library export of 2 Dec 2026)

| # | Song | Energy | Positivity | Plan |
|---|---|---|---|---|
| 1 | SPAGHETTI – LE SSERAFIM, j-hope | 0.85 | 0.71 | 0.85 |
| 2 | Secondhand – Don Toliver, Rema | 0.79 | 0.60 | 0.85 |
| 3 | F.T.S. – JENNIE | 0.65 | 0.66 | 0.67 |
| 4 | Flying High – Travis Scott, Toro y Moi | 0.48 | 0.69 | 0.48 |
| 5 | Speed of Sound – Coldplay | 0.34 | 0.71 | 0.30 |

Chosen with Clément: K-pop opener with the highest energy, Don Toliver, JENNIE, Travis Scott,
then Coldplay as the calm end (the only calm and positive songs in his taste). Energy falls at
every step; positivity dips after the opener, then rises back to 0.71.

## Approaches considered

- **A. Offline demo mode** (synthetic data, simulated playback): nothing can fail, but no music
  and not his library. Rejected: the demo plays on Spotify.
- **B. Real app, scripted Stress, real Spotify** (picked), extending the existing Debug ›
  Video › "Scripted Stress queue" switch.
- **C. B with a fallback to simulated playback** when Spotify fails: dropped by Clément, who
  preferred giving Spotify more time (`SpotifyRemote.firstSongTimeout` 5 s → 10 s).

## Design

- `ScriptedStressQueue`: the five IDs above; the plan is `QueueTargets.targets(e0:situation:)`
  for Stress, S1, with `e0` = the first song's energy. A song missing from the library is left
  out and the others keep the target of their place.
- Home: with the switch on, the suggestion is Stress.
- `PlayerController`: no adjustment for a scripted queue.
- Playback: unchanged, except `SpotifyRemote.firstSongTimeout` 5 s → 10 s.
- Debug › Video lists the five songs with their place in the plan, and whether the library has
  them (the preflight check).
- Docs: the demo guide and preflight say to switch it on.

## Left to the builder

Names, tests, and the exact wording of the Debug footer.
