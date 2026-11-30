import Foundation
import SwiftData

/// Energy and positivity of each library song (TODO 2.34, PROJECT.md §7): MuSe first, then the
/// LLM through the Worker (with up to 3 MuSe songs of the same artist as anchors, TODO 7.15), then
/// the neutral 0.5 / 0.5. Results are kept in `SongScore`; a song
/// that has one is never looked up or sent again, except a neutral one in the daily retry (TODO 7.16).
/// An LLM score, new or earlier, is averaged with the MuSe neighbours' guess (TODO 7.12, E3).
struct SongScorer {
    struct Summary {
        /// Songs that already had a score: skipped.
        var alreadyScored = 0
        var museBySpotifyId = 0
        var museByTitle = 0
        var llm = 0
        /// LLM scores, new or earlier, averaged with the MuSe neighbours' guess (origin `blend`).
        var blended = 0
        /// No valid LLM pair, a blank title, no artist, or a batch the Worker refused (400).
        var neutral = 0
        /// Left without a score: no Worker (demo mode, no URL) or a failed request. Sent next time.
        var unscored = 0
        /// Why the Worker step stopped early (403, 429, 502, network…), if it did.
        var workerError: (any Error)?
    }

    let muse: MuseCatalog
    /// Nil in demo mode or without a Worker URL: songs missing from MuSe then wait.
    let worker: WorkerClient?
    /// E3: the MuSe neighbours, read at first need; nil keeps the LLM score alone.
    var neighbours: () -> MuseNeighbours? = { nil }

    /// Scores the songs that have none yet. The store is saved after MuSe and after each Worker
    /// batch, so a failed request loses nothing already scored.
    /// - Parameter retryNeutral: also tries the neutral songs again (TODO 7.16, A4): a MuSe match
    ///   or an LLM pair replaces the neutral score, anything else keeps it.
    func score(_ tracks: [Track], in context: ModelContext, retryNeutral: Bool = false) async throws -> Summary {
        var summary = Summary()
        let existing = Dictionary(try context.fetch(FetchDescriptor<SongScore>()).map { ($0.spotifyId, $0) },
                                  uniquingKeysWith: { first, _ in first })
        var seen = Set<String>()
        var toSend: [(track: Track, song: WorkerSong)] = []
        var toBlend: [(score: SongScore, track: Track)] = []
        for track in tracks where seen.insert(track.spotifyId).inserted {
            let old = existing[track.spotifyId]
            if let old, !(retryNeutral && old.origin == .neutral) {
                summary.alreadyScored += 1
                if old.origin == .llm { toBlend.append((old, track)) }
            } else if let match = muse.lookUp(spotifyId: track.spotifyId, title: track.title, artists: track.artists) {
                Self.store(track.spotifyId, energy: match.energy, positivity: match.positivity, origin: .muse, over: old, in: context)
                if match.foundBy == .spotifyId { summary.museBySpotifyId += 1 } else { summary.museByTitle += 1 }
            } else if let song = WorkerSong(title: track.title, artists: track.artists) {
                toSend.append((track, song))
            } else if old == nil {
                context.insert(Self.neutral(track.spotifyId))
                summary.neutral += 1
            } else {
                summary.alreadyScored += 1
            }
        }
        summary.blended += await blend(toBlend)
        try context.save()

        guard let worker else {
            summary.unscored = toSend.count
            return summary
        }
        for start in stride(from: 0, to: toSend.count, by: WorkerClient.batchSize) {
            let batch = toSend[start..<min(start + WorkerClient.batchSize, toSend.count)]
            let pairs: [SongPair?]
            do {
                let anchors = muse.anchors(for: batch.map(\.track.artists))
                pairs = try await worker.score(zip(batch, anchors).map { $0.song.with(anchors: $1) })
            } catch WorkerError.rejected {
                pairs = Array(repeating: nil, count: batch.count)
            } catch {
                summary.unscored = toSend.count - start
                summary.workerError = error
                return summary
            }
            var scored: [(score: SongScore, track: Track)] = []
            for (item, pair) in zip(batch, pairs) {
                let spotifyId = item.track.spotifyId
                if let pair {
                    let score = Self.store(spotifyId, energy: pair.energy, positivity: pair.positivity, origin: .llm,
                                           over: existing[spotifyId], in: context)
                    scored.append((score, item.track))
                    summary.llm += 1
                } else {
                    if existing[spotifyId] == nil { context.insert(Self.neutral(spotifyId)) }
                    summary.neutral += 1
                }
            }
            summary.blended += await blend(scored)
            try context.save()
        }
        return summary
    }

    /// A new score, or the neutral one it replaces.
    @discardableResult
    private static func store(_ spotifyId: String, energy: Double, positivity: Double, origin: ScoreOrigin,
                              over old: SongScore?, in context: ModelContext) -> SongScore {
        if let old {
            old.energy = energy
            old.positivity = positivity
            old.origin = origin
            return old
        }
        let score = SongScore(spotifyId: spotifyId, energy: energy, positivity: positivity, origin: origin)
        context.insert(score)
        return score
    }

    /// E3 (TODO 7.12): each LLM score becomes the mean of itself and the MuSe neighbours' guess,
    /// origin `blend`, so it is never averaged twice. Without neighbours, or for a song the model
    /// cannot embed, the LLM score stays. Returns how many were averaged.
    private func blend(_ items: [(score: SongScore, track: Track)]) async -> Int {
        guard !items.isEmpty, let neighbours = neighbours() else { return 0 }
        let guesses = await neighbours.guesses(for: items.map { ($0.track.title, $0.track.artists) })
        var count = 0
        for (item, guess) in zip(items, guesses) {
            guard let guess, item.score.origin == .llm else { continue }
            item.score.energy = (item.score.energy + guess.energy) / 2
            item.score.positivity = (item.score.positivity + guess.positivity) / 2
            item.score.origin = .blend
            count += 1
        }
        return count
    }

    private static func neutral(_ spotifyId: String) -> SongScore {
        SongScore(spotifyId: spotifyId, energy: 0.5, positivity: 0.5, origin: .neutral)
    }
}
