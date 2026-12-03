import Foundation
import SwiftData
import Testing
@testable import Harmony

/// TODO 3.2–3.8 put together on a stored library.
@MainActor
struct QueueMakerTests {
    private let now = Date(timeIntervalSince1970: 1_790_050_000)

    private func state(_ e0: Double, mode: StateEstimate.Mode = .body) -> CurrentState {
        CurrentState(date: now, features: ["z_sleep_min": -1.5, "z_hr_30": nil], estimate: StateEstimate(value: e0, mode: mode))
    }

    /// `count` library songs with energies spread over 0…1, each by its own artist.
    private func addLibrary(_ context: ModelContext, count: Int) throws {
        for index in 0..<count {
            let id = "lib\(index)"
            context.insert(Track(spotifyId: id, title: "Song \(index)", artists: ["Artist \(index)"],
                                 coverURL: URL(string: "https://example.com/\(id).jpg"), source: .saved, addedAt: now))
            context.insert(SongScore(spotifyId: id, energy: Double(index) / Double(max(count - 1, 1)),
                                     positivity: 0.7, origin: index % 3 == 0 ? .llm : .muse))
        }
        try context.save()
    }

    @Test func preparesAndRecordsALibraryQueue() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let context = container.mainContext
        try addLibrary(context, count: 40)
        // A track without score is never picked.
        context.insert(Track(spotifyId: "unscored", title: "X", artists: ["Y"], coverURL: nil, source: .top, addedAt: now))
        // Shadow mode: S1 with probability 1, whatever `PersonalMode.current` is.
        let maker = QueueMaker(context: context, catalog: nil, music: LookUpOnlyProvider(), mode: .shadow)

        let queue = try await maker.prepare(.windDown, state: state(0.8))
        #expect(queue.entries.count == 5)
        #expect(queue.songs.map(\.spotifyId) == queue.entries.map(\.song.spotifyId))
        #expect(queue.songs.allSatisfy { $0.coverURL != nil })
        #expect(!queue.entries.contains { $0.song.spotifyId == "unscored" })
        #expect(queue.reason.hasPrefix("Short night"))
        #expect(queue.e0 == 0.8)

        let record = try maker.record(queue, at: now)
        let items = record.items.sorted { $0.position < $1.position }
        #expect(items.map(\.spotifyId) == queue.entries.map(\.song.spotifyId))
        #expect(items.map(\.targetEnergy) == QueueTargets.targets(e0: 0.8, situation: .windDown))
        #expect(record.reason == queue.reason && record.startEnergy == 0.8)
        #expect(record.stateMode == .body)
        // TODO 6.12: the design v2 log of every queue (shadow mode: S1 with probability 1).
        #expect(record.strategy == .s1 && record.strategyProbability == 1)
        #expect(record.e0Source == .raw && record.pCommon == 0.8 && record.pPersonal == 0.8 && record.v0 == nil)

        // Songs of the queue just played are left out of the next one.
        let next = try await maker.prepare(.windDown, state: state(0.8))
        #expect(Set(next.entries.map(\.song.spotifyId)).isDisjoint(with: items.map(\.spotifyId)))
    }

    /// TODO 4.4: without recent heart rate the queue starts from the time of day, and records it.
    @Test func recordsTheTimeOfDayFallback() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let context = container.mainContext
        try addLibrary(context, count: 40)
        let maker = QueueMaker(context: context, catalog: nil, music: LookUpOnlyProvider(), mode: .shadow)

        let fallback = try await maker.prepare(.wakeUp, state: state(0.3, mode: .timeOnly))
        #expect(fallback.stateMode == .timeOnly)
        let fallbackRecord = try maker.record(fallback, at: now)
        #expect(fallbackRecord.stateMode == .timeOnly)
        #expect(fallbackRecord.strategy == .s1 && fallbackRecord.e0Source == .raw && fallbackRecord.pCommon == 0.3)
    }

    /// Debug › Video (class demo): Stress plays the scripted library songs in their order, on the
    /// app's own Stress plan (S1) from the first one's energy; a missing song is left out and the
    /// others keep the target of their place; the rest is unchanged.
    @Test func scriptedStressQueuePlaysItsSongsInOrder() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let context = container.mainContext
        try addLibrary(context, count: 40)
        let ids = ScriptedStressQueue.spotifyIds
        let energies = [0.85, 0.79, 0.65, 0.48, 0.34]
        #expect(ids.count == energies.count)
        for (index, id) in ids.enumerated() {
            context.insert(Track(spotifyId: id, title: "Scripted \(index)", artists: ["Band \(index)"], coverURL: nil,
                                 source: .saved, addedAt: now))
            context.insert(SongScore(spotifyId: id, energy: energies[index], positivity: 0.6, origin: .blend))
        }
        try context.save()
        var maker = QueueMaker(context: context, catalog: nil, music: LookUpOnlyProvider(), mode: .shadow)
        maker.scriptsStress = true

        let plan = QueueTargets.targets(e0: 0.85, situation: .stress)
        #expect(plan.count == 5)
        let queue = try await maker.prepare(.stress, state: state(0.2))
        #expect(queue.entries.map(\.song.spotifyId) == ids)
        #expect(queue.songs.map(\.title) == (0..<5).map { "Scripted \($0)" })
        #expect(queue.e0 == 0.85)
        #expect(queue.entries.map(\.target) == plan)
        #expect(queue.isScripted)
        #expect(queue.reason.hasPrefix("Short night"))

        // A song missing from the library is left out; the others keep their place's target.
        for score in try context.fetch(FetchDescriptor<SongScore>()) where score.spotifyId == ids[1] {
            context.delete(score)
        }
        try context.save()
        let shorter = try await maker.prepare(.stress, state: state(0.2))
        #expect(shorter.entries.map(\.song.spotifyId) == [ids[0], ids[2], ids[3], ids[4]])
        #expect(shorter.entries.map(\.target) == [plan[0], plan[2], plan[3], plan[4]])

        // Other situations, and Stress without the switch, are computed as usual.
        let wakeUp = try await maker.prepare(.wakeUp, state: state(0.2))
        #expect(wakeUp.entries.map(\.target) == QueueTargets.targets(e0: 0.2, situation: .wakeUp))
        #expect(!wakeUp.isScripted)
        maker.scriptsStress = false
        let stress = try await maker.prepare(.stress, state: state(0.8))
        #expect(stress.entries.map(\.target) == QueueTargets.targets(e0: 0.8, situation: .stress))
        #expect(!stress.isScripted)
    }

    /// A library with none of the scripted songs (Demo mode's made-up songs) gets the usual Stress
    /// queue, not an empty one.
    @Test func scriptedStressWithoutItsSongsIsComputed() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let context = container.mainContext
        try addLibrary(context, count: 40)
        var maker = QueueMaker(context: context, catalog: nil, music: LookUpOnlyProvider(), mode: .shadow)
        maker.scriptsStress = true

        let stress = try await maker.prepare(.stress, state: state(0.8))
        #expect(stress.entries.map(\.target) == QueueTargets.targets(e0: 0.8, situation: .stress))
        #expect(!stress.isScripted)
    }

    @Test func museOnlyQueueUsesCheckedSuggestions() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let rows = (0..<10).map { index in
            MuseRow(spotifyId: "m\(index)", title: "Muse \(index)", artists: "Band \(index)", genre: "pop",
                    energy: Double(index) / 10, positivity: 0.8,
                    matchKey: SongKey.match(title: "Muse \(index)", artist: "Band \(index)"))
        }
        let catalog = try MuseCatalog(url: makeMuseFile(rows))
        let known = Dictionary(uniqueKeysWithValues: rows.map {
            ($0.spotifyId, TrackInfo(spotifyId: $0.spotifyId, title: $0.title, artists: [$0.artists], coverURL: nil))
        })
        let maker = QueueMaker(context: container.mainContext, catalog: catalog, music: LookUpOnlyProvider(songs: known))

        let queue = try await maker.prepareMuseOnly(.wakeUp, state: state(0.1))
        #expect(queue.entries.count == 5)
        #expect(queue.entries.allSatisfy { $0.song.isSuggestion })
        #expect(queue.songs.map(\.title).allSatisfy { $0.hasPrefix("Muse") })
    }

    @Test func twoThousandSongsQueueIsQuick() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let context = container.mainContext
        try addLibrary(context, count: 2000)
        let maker = QueueMaker(context: context, catalog: try? MuseCatalog.bundled(), music: LookUpOnlyProvider())

        let start = Date()
        let queue = try await maker.prepare(.lowEnergy, state: state(0.3))
        let seconds = Date().timeIntervalSince(start)
        print("Queue of \(queue.entries.count) songs from 2,000 built in \(String(format: "%.3f", seconds)) s")
        #expect(queue.entries.count == 5)
        #expect(seconds < 2)
    }
}
