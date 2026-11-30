import Foundation
import SwiftData
import Testing
@testable import Harmony

/// TODO 7.16 (A4): songs without an estimate and neutral ones are tried again at most once a day,
/// and a failure of the Worker loses nothing.
@MainActor
struct DailyRescoreTests {
    private let now = Date(timeIntervalSince1970: 1_790_000_000)   // 14:13 UTC
    private let store = makeTestStore()
    private let server = StubHTTP()
    private let container = try! HarmonyStore.container(inMemory: true)
    private var context: ModelContext { container.mainContext }
    private let suite = "DailyRescoreTests-\(UUID().uuidString)"
    private var utc: Calendar {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(identifier: "UTC")!
        return calendar
    }

    private func scorer() throws -> SongScorer {
        let auth = try makeSignedInAuth(server: server, store: store, now: now, expiresAt: now.addingTimeInterval(3600))
        let worker = WorkerClient(baseURL: URL(string: "https://worker.example.dev")!, auth: auth, send: server.send)
        return SongScorer(muse: try MuseCatalog(url: makeMuseFile([])), worker: worker)
    }

    private func add(_ id: String, score origin: ScoreOrigin?) {
        context.insert(Track(spotifyId: id, title: "Song \(id)", artists: ["Band \(id)"], coverURL: nil, source: .saved, addedAt: now))
        if let origin {
            let pair = origin == .neutral ? (0.5, 0.5) : (0.9, 0.1)
            context.insert(SongScore(spotifyId: id, energy: pair.0, positivity: pair.1, origin: origin))
        }
    }

    private func scores() throws -> [String: (ScoreOrigin, Double, Double)] {
        Dictionary(uniqueKeysWithValues: try context.fetch(FetchDescriptor<SongScore>()).map {
            ($0.spotifyId, ($0.origin, $0.energy, $0.positivity))
        })
    }

    private var scoreRequests: Int { server.requests.filter { $0.url?.path() == "/score" }.count }

    @Test func atMostOnceADay() async throws {
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { try? store.delete(); defaults.removePersistentDomain(forName: suite) }
        add("neutral", score: .neutral)
        try context.save()
        let sync = LibrarySync(defaults: defaults)
        let scorer = try scorer()

        server.on("/score", body: #"{"scores":[null]}"#)
        await sync.rescoreIfDue(with: scorer, context: context, now: now, calendar: utc)
        #expect(scoreRequests == 1)
        #expect(try scores()["neutral"]?.0 == .neutral)

        // Later the same day: nothing is sent.
        await sync.rescoreIfDue(with: scorer, context: context, now: now + 3600, calendar: utc)
        #expect(scoreRequests == 1)

        // The next day the neutral song goes again, and its new estimate replaces the neutral one.
        server.on("/score", body: #"{"scores":[{"energy":0.7,"positivity":0.2}]}"#)
        await sync.rescoreIfDue(with: scorer, context: context, now: now + 86400, calendar: utc)
        #expect(scoreRequests == 2)
        let score = try #require(try scores()["neutral"])
        #expect(score.0 == .llm && score.1 == 0.7 && score.2 == 0.2)
        #expect(try context.fetchCount(FetchDescriptor<SongScore>()) == 1)
        #expect(sync.scoringProblem == nil)
    }

    @Test func aFailureLosesNothingAndIsShown() async throws {
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { try? store.delete(); defaults.removePersistentDomain(forName: suite) }
        add("llm", score: .llm)
        add("neutral", score: .neutral)
        add("none", score: nil)
        try context.save()
        let before = try scores()
        let sync = LibrarySync(defaults: defaults)

        server.on("/score", status: 502)
        await sync.rescoreIfDue(with: try scorer(), context: context, now: now, calendar: utc)

        #expect(scoreRequests == 1)
        let after = try scores()
        #expect(after.count == 2 && after["none"] == nil)
        for id in ["llm", "neutral"] {
            #expect(after[id]?.0 == before[id]?.0 && after[id]?.1 == before[id]?.1 && after[id]?.2 == before[id]?.2)
        }
        #expect(sync.scoringProblem == "Harmony could not estimate 2 songs yet. " + UserMessage.other)
    }

    /// The import's own scoring still never sends a neutral song again (TODO 2.34).
    @Test func onlyTheDailyRetrySendsNeutralSongs() async throws {
        defer { try? store.delete() }
        add("neutral", score: .neutral)
        try context.save()
        let tracks = try context.fetch(FetchDescriptor<Track>())
        let summary = try await scorer().score(tracks, in: context)
        #expect(summary.alreadyScored == 1 && scoreRequests == 0)
    }
}
