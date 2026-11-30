import Foundation
import SwiftData

/// Energy and positivity of each library song (TODO 2.34, PROJECT.md §7): MuSe first, then the
/// LLM through the Worker, then the neutral 0.5 / 0.5. Results are kept in `SongScore`; a song
/// that has one is never looked up or sent again, except a neutral one in the daily retry (TODO 7.16).
struct SongScorer {
    struct Summary {
        /// Songs that already had a score: skipped.
        var alreadyScored = 0
        var museBySpotifyId = 0
        var museByTitle = 0
        var llm = 0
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

    /// Scores the songs that have none yet. The store is saved after MuSe and after each Worker
    /// batch, so a failed request loses nothing already scored.
    /// - Parameter retryNeutral: also tries the neutral songs again (TODO 7.16, A4): a MuSe match
    ///   or an LLM pair replaces the neutral score, anything else keeps it.
    func score(_ tracks: [Track], in context: ModelContext, retryNeutral: Bool = false) async throws -> Summary {
        var summary = Summary()
        let existing = Dictionary(try context.fetch(FetchDescriptor<SongScore>()).map { ($0.spotifyId, $0) },
                                  uniquingKeysWith: { first, _ in first })
        var seen = Set<String>()
        var toSend: [(spotifyId: String, song: WorkerSong)] = []
        for track in tracks where seen.insert(track.spotifyId).inserted {
            let old = existing[track.spotifyId]
            if let old, !(retryNeutral && old.origin == .neutral) {
                summary.alreadyScored += 1
            } else if let match = muse.lookUp(spotifyId: track.spotifyId, title: track.title, artists: track.artists) {
                Self.store(track.spotifyId, energy: match.energy, positivity: match.positivity, origin: .muse, over: old, in: context)
                if match.foundBy == .spotifyId { summary.museBySpotifyId += 1 } else { summary.museByTitle += 1 }
            } else if let song = WorkerSong(title: track.title, artists: track.artists) {
                toSend.append((track.spotifyId, song))
            } else if old == nil {
                context.insert(Self.neutral(track.spotifyId))
                summary.neutral += 1
            } else {
                summary.alreadyScored += 1
            }
        }
        try context.save()

        guard let worker else {
            summary.unscored = toSend.count
            return summary
        }
        for start in stride(from: 0, to: toSend.count, by: WorkerClient.batchSize) {
            let batch = toSend[start..<min(start + WorkerClient.batchSize, toSend.count)]
            let pairs: [SongPair?]
            do {
                pairs = try await worker.score(batch.map(\.song))
            } catch WorkerError.rejected {
                pairs = Array(repeating: nil, count: batch.count)
            } catch {
                summary.unscored = toSend.count - start
                summary.workerError = error
                return summary
            }
            for (item, pair) in zip(batch, pairs) {
                if let pair {
                    Self.store(item.spotifyId, energy: pair.energy, positivity: pair.positivity, origin: .llm,
                               over: existing[item.spotifyId], in: context)
                    summary.llm += 1
                } else {
                    if existing[item.spotifyId] == nil { context.insert(Self.neutral(item.spotifyId)) }
                    summary.neutral += 1
                }
            }
            try context.save()
        }
        return summary
    }

    /// A new score, or the neutral one it replaces.
    private static func store(_ spotifyId: String, energy: Double, positivity: Double, origin: ScoreOrigin,
                              over old: SongScore?, in context: ModelContext) {
        if let old {
            old.energy = energy
            old.positivity = positivity
            old.origin = origin
        } else {
            context.insert(SongScore(spotifyId: spotifyId, energy: energy, positivity: positivity, origin: origin))
        }
    }

    private static func neutral(_ spotifyId: String) -> SongScore {
        SongScore(spotifyId: spotifyId, energy: 0.5, positivity: 0.5, origin: .neutral)
    }
}
