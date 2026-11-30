import Foundation
import NaturalLanguage
import SwiftData
import Testing
@testable import Harmony

/// TODO 7.12 (E3): the MuSe neighbours against `ml/fixtures/embed_cases.json` (made by
/// `python ml/phase7_embed.py --export-app`), the text and genre rules, and the blend in the scorer.
@MainActor
struct MuseNeighboursTests {
    private struct Fixture: Decodable {
        let k: [String: Int]
        let reference: [[Float]]
        let energy: [Double]
        let positivity: [Double]
        let queries: [[Float]]
        let expected: [[String: Double]]
        let texts: [String]
        let textVectors: [[Float]]
    }

    private func fixture() throws -> Fixture {
        let url = try #require(Bundle(for: BundleToken.self).url(forResource: "embed_cases", withExtension: "json"))
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try decoder.decode(Fixture.self, from: Data(contentsOf: url))
    }

    private func neighbours(_ rows: [[Float]], energy: [Double], positivity: [Double], k: (Int, Int),
                            genres: [String: String] = [:]) -> MuseNeighbours {
        let halves = rows.flatMap { $0.map { Float16($0) } }
        return MuseNeighbours(rows: halves.withUnsafeBytes { Data($0) }, dimension: rows[0].count, energy: energy,
                              positivity: positivity, kEnergy: k.0, kPositivity: k.1, genres: genres)
    }

    /// The model is missing on the simulator: those checks run where it is (the iPhone).
    nonisolated private static let hasSentenceModel = NLEmbedding.sentenceEmbedding(for: .english) != nil

    @Test func guessesMatchPython() throws {
        let fixture = try fixture()
        let index = neighbours(fixture.reference, energy: fixture.energy, positivity: fixture.positivity,
                               k: (try #require(fixture.k["energy"]), try #require(fixture.k["positivity"])))
        let guesses = index.guesses(fixture.queries)
        #expect(guesses.count == fixture.expected.count)
        for (guess, expected) in zip(guesses, fixture.expected) {
            #expect(abs(guess.energy - expected["energy"]!) < 1e-5)
            #expect(abs(guess.positivity - expected["positivity"]!) < 1e-5)
        }
    }

    /// The phone's model gives the vectors the Mac gave to the evaluation.
    @Test(.enabled(if: hasSentenceModel, "Apple's English sentence model is missing here"))
    func embeddingMatchesTheMac() throws {
        let fixture = try fixture()
        let model = try #require(NLEmbedding.sentenceEmbedding(for: .english))
        for (text, expected) in zip(fixture.texts, fixture.textVectors) {
            let vector = try #require(model.vector(for: text))
            #expect(vector.count == expected.count)
            let gap = zip(vector, expected).map { abs($0 - Double($1)) }.max() ?? 1
            #expect(gap < 1e-3, "\(text)")
        }
    }

    @Test func equalCosinesKeepTheEarlierRowAndAZeroQueryTakesThePlainMean() {
        let row = [Float](repeating: 0, count: 3) + [1]
        let index = neighbours([row, row, row, [1, 0, 0, 0]], energy: [0.1, 0.2, 0.3, 0.9], positivity: [0.5, 0.5, 0.5, 0.5], k: (1, 2))
        let near = index.guesses([[0, 0, 0, 2]])[0]
        #expect(near.energy == 0.1)
        let zero = index.guesses([[0, 0, 0, 0]])[0]
        #expect(abs(zero.energy - 0.1) < 1e-12)
        #expect(abs(zero.positivity - 0.5) < 1e-12)
    }

    @Test func textAndGenreFollowTheEvaluation() {
        let genres = MuseNeighbours.genres([("a\tx", "rock"), ("b\tx", "pop"), ("c\tx", " pop "), ("d\ty", "jazz"),
                                            ("e\ty", "blues"), ("f\tz", " "), ("no tab", "rock")])
        #expect(genres == ["x": "pop", "y": "blues"])
        let index = neighbours([[1, 0]], energy: [0.5], positivity: [0.5], k: (1, 1),
                               genres: [SongKey.artist("Daft Punk"): "electronic"])
        #expect(index.text(title: " One  More\tTime ", artists: ["Daft Punk", "Romanthony"])
                == "One More Time — Daft Punk, Romanthony — electronic")
        #expect(index.text(title: "Song", artists: ["Nobody Known"]) == "Song — Nobody Known")
    }

    // MARK: - Scorer

    private let now = Date(timeIntervalSince1970: 1_790_000_000)
    private let store = makeTestStore()
    private let server = StubHTTP()
    private let container = try! HarmonyStore.container(inMemory: true)
    private var context: ModelContext { container.mainContext }

    /// Every reference song has energy 0.4 and positivity 0.6, so any song's guess is exactly that;
    /// a stand-in model gives every text the same vector, except "Unknown Words" (no vector).
    private func flatNeighbours() -> MuseNeighbours {
        let rows = (0..<5).map { i in (0..<512).map { Float(sin(Double($0 * (i + 1)))) } }
        var index = neighbours(rows, energy: Array(repeating: 0.4, count: 5), positivity: Array(repeating: 0.6, count: 5), k: (3, 3))
        index.embed = { texts in texts.map { $0.hasPrefix("Unknown Words") ? nil : (0..<512).map { cos(Double($0)) } } }
        return index
    }

    private func scorer(neighbours: MuseNeighbours?) throws -> SongScorer {
        let auth = try makeSignedInAuth(server: server, store: store, now: now, expiresAt: now.addingTimeInterval(3600))
        let worker = WorkerClient(baseURL: URL(string: "https://worker.example.dev")!, auth: auth, send: server.send)
        return SongScorer(muse: try MuseCatalog(url: makeMuseFile([])), worker: worker, neighbours: { neighbours })
    }

    private func track(_ id: String, _ title: String) -> Track {
        Track(spotifyId: id, title: title, artists: ["Some Artist"], coverURL: nil, source: .saved, addedAt: now)
    }

    @Test func newAndEarlierLLMScoresAreBlendedOnce() async throws {
        defer { try? store.delete() }
        context.insert(SongScore(spotifyId: "old", energy: 0.8, positivity: 0.2, origin: .llm))
        server.on("/score", body: #"{"scores":[{"energy":0.2,"positivity":1.0}]}"#)
        let tracks = [track("old", "Earlier Song"), track("new", "New Song")]
        let scorer = try scorer(neighbours: flatNeighbours())

        let summary = try await scorer.score(tracks, in: context)
        let again = try await scorer.score(tracks, in: context)

        #expect((summary.llm, summary.blended, again.blended) == (1, 2, 0))
        let stored = Dictionary(try context.fetch(FetchDescriptor<SongScore>()).map { ($0.spotifyId, $0) }, uniquingKeysWith: { a, _ in a })
        for (id, energy, positivity) in [("old", 0.6, 0.4), ("new", 0.3, 0.8)] {
            let score = try #require(stored[id])
            #expect(score.origin == .blend)
            #expect(abs(score.energy - energy) < 1e-9 && abs(score.positivity - positivity) < 1e-9, "\(id)")
        }
    }

    @Test func withoutNeighboursOrVectorTheLLMScoreStays() async throws {
        defer { try? store.delete() }
        context.insert(SongScore(spotifyId: "old", energy: 0.8, positivity: 0.2, origin: .llm))
        context.insert(SongScore(spotifyId: "odd", energy: 0.8, positivity: 0.2, origin: .llm))

        let none = try await scorer(neighbours: nil).score([track("old", "Earlier Song")], in: context)
        let missing = try await scorer(neighbours: flatNeighbours()).score([track("odd", "Unknown Words")], in: context)

        #expect((none.blended, missing.blended) == (0, 0))
        for score in try context.fetch(FetchDescriptor<SongScore>()) {
            #expect((score.origin, score.energy, score.positivity) == (.llm, 0.8, 0.2))
        }
    }
}

private final class BundleToken {}
