import Foundation
import SwiftData

/// What the user did with a song in the queues of one situation, added to its cost in
/// `TrackPicker` (TODO 7.13, A1, PROJECT.md §8): a like or a song played to the end brings it
/// forward, a skip pushes it back. Each event weighs exp(−age / 14 days) and a song's total stays
/// within ±0.3. Provisional constants.
nonisolated struct SongPreference: Equatable, Sendable {
    static let like = -0.10
    static let finish = -0.05
    static let skip = 0.15
    static let timeScale: TimeInterval = 14 * 86400
    static let bound = 0.3

    /// Cost added for each Spotify ID; a song without events is not in it.
    var adjustments: [String: Double] = [:]

    static let none = SongPreference()

    func adjustment(_ spotifyId: String) -> Double { adjustments[spotifyId] ?? 0 }

    /// From the events of one situation's queues at `now`; later events and "Did it fit?" count
    /// for nothing.
    static func make(events: [(spotifyId: String, event: FeedbackType, time: Date)], now: Date) -> SongPreference {
        var sums: [String: Double] = [:]
        for item in events where item.time <= now {
            let value: Double
            switch item.event {
            case .like: value = like
            case .finish: value = finish
            case .skip: value = skip
            case .fitYes, .fitNo: continue
            }
            sums[item.spotifyId, default: 0] += value * exp(-now.timeIntervalSince(item.time) / timeScale)
        }
        return SongPreference(adjustments: sums.mapValues { min(max($0, -bound), bound) })
    }

    /// `make` with the events of the stored queues of `situation`.
    static func load(for situation: Situation, now: Date, in context: ModelContext) throws -> SongPreference {
        let queueIds = Set(try context.fetch(FetchDescriptor<QueueRecord>()).filter { $0.situation == situation }.map(\.id))
        let events = try context.fetch(FetchDescriptor<FeedbackEvent>()).compactMap { event in
            queueIds.contains(event.queueId)
                ? event.spotifyId.map { (spotifyId: $0, event: event.event, time: event.time) } : nil
        }
        return make(events: events, now: now)
    }
}
