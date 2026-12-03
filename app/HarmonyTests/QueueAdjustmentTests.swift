import Foundation
import SwiftData
import Testing
@testable import Harmony

/// TODO 7.14 (A2): after two skips in a row, the rest of the queue is planned again.
@MainActor
struct QueueAdjustmentTests {
    private let container: ModelContainer
    private let context: ModelContext
    private let playback = FakePlayback()
    private let controller = PlayerController()
    private let start = Date(timeIntervalSince1970: 1_790_050_000)

    init() throws {
        container = try HarmonyStore.container(inMemory: true)
        context = container.mainContext
        controller.textModel = { nil }
        controller.adjustsAfterSkips = true
        let begin = start
        controller.now = { begin }
        // The library the rest is picked from: 40 songs, energy 0…1, one artist each.
        for index in 0..<40 {
            let id = "lib\(index)"
            context.insert(Track(spotifyId: id, title: "Song \(index)", artists: ["Artist \(index)"],
                                 coverURL: nil, source: .saved, addedAt: start - 86400))
            context.insert(SongScore(spotifyId: id, energy: Double(index) / 39, positivity: 0.7, origin: .muse))
        }
        try context.save()
    }

    /// A Wind-down queue from 0.9: q0 has energy 0.5, the others the energy of their place.
    private func windDown() -> PreparedQueue {
        let targets = QueueTargets.targets(e0: 0.9, situation: .windDown)
        let entries = targets.enumerated().map { position, target in
            QueueEntry(song: QueueCandidate(spotifyId: "q\(position)", title: "Q\(position)", artists: ["Band \(position)"],
                                            energy: position == 0 ? 0.5 : target, positivity: 0.7, origin: .muse),
                       target: target, info: nil)
        }
        return PreparedQueue(situation: .windDown, e0: 0.9, reason: "Evening: calmer and calmer songs.", entries: entries,
                             songs: entries.map { TrackInfo(spotifyId: $0.song.spotifyId, title: "", artists: [], coverURL: nil) })
    }

    private func send(_ id: String, at seconds: TimeInterval) {
        let time = start + seconds
        controller.now = { time }
        playback.send(id)
    }

    private func record() throws -> QueueRecord {
        try #require(try context.fetch(FetchDescriptor<QueueRecord>()).first)
    }

    @Test func adjustedTargetsKeepTheirDirectionAndEndAtTheGoal() {
        for situation in Situation.allCases {
            for strategy in QueueStrategy.allCases {
                for e0 in stride(from: 0.0, through: 1.0, by: 0.1) {
                    let targets = QueueTargets.targets(e0: e0, situation: situation, strategy: strategy)
                    let goal = QueueTargets.goal(e0: e0, situation: situation)
                    for position in targets.indices {
                        for start in stride(from: 0.0, through: 1.0, by: 0.1) {
                            let adjusted = QueueTargets.adjusted(targets, from: position, start: start, e0: e0, situation: situation)
                            let label = "\(situation) \(strategy) e0 \(e0) from \(position) start \(start)"
                            #expect(adjusted.count == targets.count, "\(label)")
                            #expect(Array(adjusted[..<position]) == Array(targets[..<position]), "\(label)")
                            #expect(abs(adjusted.last! - goal) < 1e-12, "\(label)")
                            let steps = zip(adjusted, adjusted.dropFirst()).map { $1 - $0 }
                            switch situation.direction {
                            case .up: #expect(steps.allSatisfy { $0 >= -1e-12 }, "\(label)")
                            case .down: #expect(steps.allSatisfy { $0 <= 1e-12 }, "\(label)")
                            }
                        }
                    }
                }
            }
        }
        // Wind-down from 0.9 after a finished song at 0.95: it never goes back up.
        let targets = QueueTargets.targets(e0: 0.9, situation: .windDown)
        let adjusted = QueueTargets.adjusted(targets, from: 3, start: 0.95, e0: 0.9, situation: .windDown)
        #expect(adjusted[3] == targets[2])
        #expect(QueueTargets.adjusted(targets, from: 3, start: 0.5, e0: 0.9, situation: .windDown)[3...] == [0.5, 0.2])
    }

    @Test func twoSkipsInARowPlanTheRestAgainFromTheLastFinishedSong() async throws {
        await controller.play(windDown(), playback: playback, music: SavingProvider(), context: context)
        send("q0", at: 0)
        send("q1", at: 200)      // q0 finished (energy 0.5)
        send("q2", at: 205)      // q1 skipped
        send("q3", at: 210)      // q2 skipped: two in a row, q3 is playing
        await controller.adjusting?.value

        let old = QueueTargets.targets(e0: 0.9, situation: .windDown)
        let queue = try #require(controller.queue)
        #expect(queue.entries.map(\.target) == Array(old[..<3]) + [0.5, 0.2])
        #expect(queue.entries.prefix(3).map(\.song.spotifyId) == ["q0", "q1", "q2"])
        let added = queue.entries[3...].map(\.song)
        #expect(added.allSatisfy { $0.spotifyId.hasPrefix("lib") })
        #expect(zip(added, [0.5, 0.2]).allSatisfy { abs($0.energy - $1) < 0.05 })
        #expect(playback.commands == ["start q0,q1,q2,q3,q4", "start " + added.map(\.spotifyId).joined(separator: ",")])

        let stored = try record()
        #expect(stored.adjustedAt == start + 210 && stored.adjustedFrom == 3)
        let items = stored.items.sorted { $0.position < $1.position }
        #expect(items.map(\.spotifyId) == ["q0", "q1", "q2"] + added.map(\.spotifyId))
        #expect(items.map(\.targetEnergy) == queue.entries.map(\.target))

        // The adjusted queue is followed like any other; once per queue.
        send(added[0].spotifyId, at: 212)
        send(added[1].spotifyId, at: 215)
        send("lib0", at: 216)    // the last song left after 1 s: the queue ends
        await controller.adjusting?.value
        let skipped = try context.fetch(FetchDescriptor<FeedbackEvent>()).filter { $0.event == .skip }.compactMap(\.spotifyId)
        #expect(Set(skipped) == Set(["q1", "q2"] + added.map(\.spotifyId)))
        #expect(playback.commands.count == 2 && controller.phase == .ended)
    }

    @Test func oneSkipChangesNothing() async throws {
        await controller.play(windDown(), playback: playback, music: SavingProvider(), context: context)
        send("q0", at: 0)
        send("q1", at: 10)       // q0 skipped
        send("q2", at: 210)      // q1 finished
        send("q3", at: 215)      // q2 skipped: one in a row again
        await controller.adjusting?.value

        #expect(playback.commands == ["start q0,q1,q2,q3,q4"])
        #expect(controller.queue?.entries.map(\.target) == QueueTargets.targets(e0: 0.9, situation: .windDown))
        #expect(try record().adjustedAt == nil)
    }

    @Test func aSongLeftAfterThirtySecondsBreaksTheRow() async throws {
        await controller.play(windDown(), playback: playback, music: SavingProvider(), context: context)
        send("q0", at: 0)
        send("q1", at: 5)        // q0 skipped
        send("q2", at: 105)      // q1 left at 100 s: neither a skip nor a finish
        send("q3", at: 110)      // q2 skipped
        await controller.adjusting?.value

        #expect(playback.commands == ["start q0,q1,q2,q3,q4"])
        #expect(try record().adjustedAt == nil)
    }

    @Test func shadowModeNeverAdjusts() async throws {
        controller.adjustsAfterSkips = false
        await controller.play(windDown(), playback: playback, music: SavingProvider(), context: context)
        send("q0", at: 0)
        send("q1", at: 5)
        send("q2", at: 10)
        await controller.adjusting?.value

        #expect(playback.commands == ["start q0,q1,q2,q3,q4"])
        #expect(try record().adjustedAt == nil)
    }

    /// The Debug scripted Stress queue (class demo) keeps its songs whatever is skipped.
    @Test func scriptedQueueIsNeverAdjusted() async throws {
        var scripted = windDown()
        scripted.isScripted = true
        await controller.play(scripted, playback: playback, music: SavingProvider(), context: context)
        send("q0", at: 0)
        send("q1", at: 5)
        send("q2", at: 10)
        await controller.adjusting?.value

        #expect(controller.queue?.entries.map(\.song.spotifyId) == ["q0", "q1", "q2", "q3", "q4"])
        #expect(playback.commands == ["start q0,q1,q2,q3,q4"])
        #expect(try record().adjustedAt == nil)
    }
}
