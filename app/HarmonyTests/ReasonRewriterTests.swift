import Foundation
import SwiftData
import Testing
@testable import Harmony

/// A model that gives a fixed answer, or fails.
private struct StubModel: PhoneTextModel {
    var answer: String?
    func respond(instructions: String, prompt: String) async throws -> String {
        guard let answer else { throw CancellationError() }
        return answer
    }
}

/// TODO 7.20 (D1): the reason in other words, filtered, with the fixed sentence as fallback.
@MainActor
struct ReasonRewriterTests {
    @Test func filterKeepsOnlyAPlainSentence() {
        #expect(TextFilter.accepts("Short night and a slow morning: the queue starts calm, then builds up."))
        #expect(!TextFilter.accepts(""))
        #expect(!TextFilter.accepts(String(repeating: "a", count: 141)))
        #expect(!TextFilter.accepts("First line\nsecond line"))
        #expect(!TextFilter.accepts("Your heart rate is 72 beats a minute, so calm songs first."))
        #expect(!TextFilter.accepts("Calm songs to help you relax tonight."))
        #expect(!TextFilter.accepts("Feeling slow? More energy is coming."))
        #expect(!TextFilter.accepts("Good for your health."))
    }

    @Test func filterUsesTheListOfTheTests() {
        #expect(TextFilter.forbidden == ExplainerTests.forbidden)
    }

    @Test func withoutModelOrWithAFailureTheFixedSentenceStays() async {
        let reason = "Morning: calm songs first, then more energy."
        #expect(await ReasonRewriter.rewrite(reason, model: nil) == nil)
        #expect(await ReasonRewriter.rewrite(reason, model: StubModel(answer: nil)) == nil)
        #expect(await ReasonRewriter.rewrite(reason, model: StubModel(answer: "Relax with calm songs.")) == nil)
        #expect(await ReasonRewriter.rewrite(reason, model: StubModel(answer: "  \"A calm start this morning, then more energy.\"\n"))
                == "A calm start this morning, then more energy.")
    }

    /// The prompt is the fixed sentence only: no number, so no raw health value.
    @Test func promptHoldsNoRawValue() {
        let context = Explainer.Context(date: Date(timeIntervalSince1970: 1_790_000_000), mode: .body,
                                        zSleep: -2.37, zHeartRate: 1.84, zHRV: -1.21, energyOffset: 0.93)
        let reason = Explainer.reason(situation: .lowEnergy, e0: 0.27, context: context)
        let prompt = ReasonRewriter.prompt(for: reason)
        #expect(prompt == "Sentence to rewrite: " + reason)
        let hasDigit = prompt.contains { $0.isNumber }
        #expect(!hasDigit)
        #expect(prompt.contains("heart rate higher than usual"))
    }

    @Test func playerShowsTheFixedReasonThenTheRephrasedOne() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let controller = PlayerController()
        controller.textModel = { StubModel(answer: "A calm start this morning, then more energy.") }
        let entry = QueueEntry(song: QueueCandidate(spotifyId: "a", title: "a", artists: ["A"], energy: 0.5,
                                                    positivity: 0.5, origin: .muse), target: 0.5, info: nil)
        let queue = PreparedQueue(situation: .wakeUp, e0: 0.4, reason: "Morning: calm songs first, then more energy.",
                                  entries: [entry], songs: [TrackInfo(spotifyId: "a", title: "", artists: [], coverURL: nil)])
        await controller.play(queue, playback: FakePlayback(), music: SavingProvider(), context: container.mainContext)
        for _ in 0..<200 where controller.rephrasedReason == nil {
            try await Task.sleep(for: .milliseconds(5))
        }
        #expect(controller.reason == "A calm start this morning, then more energy.")
        // The stored queue keeps the fixed sentence.
        #expect(try container.mainContext.fetch(FetchDescriptor<QueueRecord>()).first?.reason == queue.reason)
    }
}
