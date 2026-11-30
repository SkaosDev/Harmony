import Foundation
import SwiftData

/// Demo mode (TODO 1.17, FR12), switched on in the Debug screen: the app runs on the synthetic
/// files of `Resources/demo/` instead of Spotify and Apple Health, in its own in-memory store,
/// so demo songs never mix with the user's real data.
enum DemoMode {
    /// `UserDefaults` key of the switch.
    static let key = "demoMode"

    /// The health provider of the mode: demo files, or Apple Health.
    static func healthProvider(_ isOn: Bool) throws -> any HealthProvider {
        isOn ? try DemoHealthProvider() : HealthKitProvider.live
    }

    /// The music provider of the mode: demo songs, or Spotify.
    static func musicProvider(_ isOn: Bool) throws -> any MusicProvider {
        isOn ? try DemoMusicProvider() : SpotifyProvider.live
    }

    /// Playback of the mode: simulated, or the Spotify app (TODO 3.11).
    static func playback(_ isOn: Bool) -> any Playback {
        isOn ? DemoPlayback() : SpotifyRemote.shared
    }

    /// Scores new songs: MuSe, then the LLM through the Worker (none in demo mode, TODO 2.34).
    static func scorer(_ isOn: Bool) -> SongScorer? {
        guard let muse = try? MuseCatalog.bundled() else { return nil }
        return SongScorer(muse: muse, worker: isOn ? nil : WorkerClient.live(), neighbours: { MuseNeighbours.bundled })
    }

    /// An in-memory store holding the demo library and its scores.
    static func container() throws -> ModelContainer {
        let container = try HarmonyStore.container(inMemory: true)
        let music = try DemoMusicProvider()
        music.tracks().forEach(container.mainContext.insert)
        music.scores().forEach(container.mainContext.insert)
        try container.mainContext.save()
        try seedAnswers(in: container.mainContext, now: .now)
        // After the answers: a queue near an answer would make it not usable for learning.
        try seedWeek(in: container.mainContext, now: .now)
        return container
    }

    /// Made-up queues of the last 7 days, with their songs heard or skipped and their "Did it
    /// fit?" answers, stored as the player stores them, so that "Your week" shows a real-looking
    /// week (TODO 7.19): 14 queues, none 4 days ago, 11 "Yes" of 14, 13 songs skipped of 70. The
    /// songs are not in the demo library, so later demo queues are not changed. The nights come
    /// from the demo health file (`SummaryStore`), whose night 4 days ago is unknown.
    static func seedWeek(in context: ModelContext, now: Date, calendar: Calendar = .current) throws {
        let today = calendar.startOfDay(for: now)
        for (index, queue) in demoWeek.enumerated() {
            let day = calendar.date(byAdding: .day, value: -queue.daysAgo, to: today)!
            let start = queue.daysAgo == 0 ? now - 3600 : day + Double(queue.hour) * 3600 + Double(queue.minute) * 60
            let record = QueueRecord(createdAt: start, situation: queue.situation, startEnergy: 0.5, reason: "Demo queue.",
                                     items: (0..<5).map {
                                         QueueItem(position: $0, spotifyId: "demo.week.\(index).\($0)", targetEnergy: 0.5,
                                                   isSuggestion: false)
                                     })
            context.insert(record)
            for position in 0..<5 {
                let skipped = position < queue.skips
                context.insert(FeedbackEvent(queueId: record.id, spotifyId: "demo.week.\(index).\(position)",
                                             event: skipped ? .skip : .finish, seconds: skipped ? 12 : 200,
                                             time: start + Double(position + 1) * 210))
            }
            context.insert(FeedbackEvent(queueId: record.id, spotifyId: nil, event: queue.fits ? .fitYes : .fitNo,
                                         seconds: nil, time: start + 6 * 210))
        }
        try context.save()
    }

    /// Days before today, start time (today: an hour ago), situation, songs skipped of 5, "Did it fit?".
    private static let demoWeek: [(daysAgo: Int, hour: Int, minute: Int, situation: Situation, skips: Int, fits: Bool)] = [
        (6, 7, 30, .wakeUp, 1, true), (6, 22, 0, .windDown, 1, true),
        (5, 7, 45, .wakeUp, 2, true), (5, 14, 0, .stress, 2, false),
        (3, 7, 20, .wakeUp, 1, true), (3, 15, 0, .lowEnergy, 2, false), (3, 22, 30, .windDown, 1, true),
        (2, 8, 0, .wakeUp, 1, true), (2, 22, 10, .windDown, 0, true),
        (1, 9, 40, .wakeUp, 1, true), (1, 13, 0, .stress, 0, false), (1, 16, 0, .lowEnergy, 1, true),
        (1, 23, 0, .windDown, 0, true),
        (0, 0, 0, .lowEnergy, 0, true),
    ]

    /// Made-up answers to "Energy right now?" over the last two weeks, two a day, recorded through
    /// the real personal layer so that the "Your answers" card of About shows a curve (TODO 6.16,
    /// 4.13). Its own `UserDefaults` suite keeps the user's day of use untouched.
    static func seedAnswers(in context: ModelContext, now: Date) throws {
        let suite = "demoMode.answers"
        let defaults = UserDefaults(suiteName: suite)!
        defaults.removePersistentDomain(forName: suite)
        let recorder = CheckInRecorder(context: context, defaults: defaults)
        for (index, energy) in demoAnswers.enumerated() {
            let date = now - 2 * 3600 - Double(demoAnswers.count - 1 - index) * 12 * 3600
            try recorder.record(energy: energy, channel: .notification, at: date,
                                common: StateEstimate(value: 0.5 + 0.04 * sin(Double(index)), mode: .body))
        }
    }

    /// Mixed at first, then more often above the usual.
    private static let demoAnswers = [0, -2, 2, 0, 0, 2, -2, 0, 2, 2, 0, 2, 2, 2, 2, 0, 2, 2, 0, 2, 2, 2, 2, 0, 0, 2, 2, 2]
}
