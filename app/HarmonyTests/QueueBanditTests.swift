import Foundation
import SwiftData
import Testing
@testable import Harmony

/// TODO 6.12b: the strategies S1/S2/S3 and their choice (design v2 §4.6).
@MainActor
struct QueueBanditTests {
    /// SplitMix64: the same draws on every run.
    private struct SeededGenerator: RandomNumberGenerator {
        var state: UInt64
        mutating func next() -> UInt64 {
            state &+= 0x9E37_79B9_7F4A_7C15
            var z = state
            z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
            z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
            return z ^ (z >> 31)
        }
    }

    @Test func everyStrategyGoesMonotonicallyFromE0ToTheGoal() {
        for strategy in QueueStrategy.allCases {
            for situation in Situation.allCases {
                for e0 in stride(from: 0.0, through: 1.0, by: 0.05) {
                    let targets = QueueTargets.targets(e0: e0, situation: situation, strategy: strategy)
                    let goal = QueueTargets.goal(e0: e0, situation: situation)
                    #expect(targets.count == (abs(e0 - goal) > QueueTargets.longGap ? 5 : 3))
                    #expect(targets.first == e0)
                    expectClose(targets.last, goal, "\(strategy) \(situation) \(e0)")
                    let steps = zip(targets, targets.dropFirst()).map { $1 - $0 }
                    switch situation.direction {
                    case .up: #expect(steps.allSatisfy { $0 >= -1e-12 }, "\(strategy) \(situation) \(e0)")
                    case .down: #expect(steps.allSatisfy { $0 <= 1e-12 }, "\(strategy) \(situation) \(e0)")
                    }
                }
            }
        }
        // Wind-down from 0.9 (goal 0.2): the three shapes.
        #expect(QueueTargets.targets(e0: 0.9, situation: .windDown, strategy: .s3).prefix(3) == [0.9, 0.9, 0.9])
        let s2 = QueueTargets.targets(e0: 0.9, situation: .windDown, strategy: .s2)
        expectClose(s2[1], 0.55, "S2 half step")
    }

    @Test func rewardFollowsTheAnswerThenTheSkips() {
        #expect(QueueBandit.reward([.skip, .finish, .fitYes]) == 1)
        #expect(QueueBandit.reward([.finish, .finish, .fitNo]) == 0)
        #expect(QueueBandit.reward([.skip, .finish, .finish, .skip]) == 0.5)
        expectClose(QueueBandit.reward([.skip, .finish, .like]), 0.7, "like bonus")
        #expect(QueueBandit.reward([.finish, .like, .like]) == 1)
        #expect(QueueBandit.reward([.like]) == nil)
        #expect(QueueBandit.reward([]) == nil)
    }

    @Test func everyStrategyKeepsAtLeastFifteenPercent() {
        var rng = SeededGenerator(state: 2026)
        // S1 always fitted, the others never, all in the same context: S1 wins most, the others keep 0.15.
        let x = QueueBandit.context(e0: 0.5, valence: nil, stress: nil)
        #expect(x == [1, 0.5, 0.5, 0.5])
        let history = (0..<30).flatMap { _ in
            [(strategy: QueueStrategy.s1, context: x, reward: 1.0), (.s2, x, 0.0), (.s3, x, 0.0)]
        }
        let posteriors = QueueBandit.posteriors(history)
        var chosen: [QueueStrategy: Int] = [:]
        for _ in 0..<200 {
            let choice = QueueBandit.choose(posteriors, context: x, using: &rng)
            #expect(choice.probability >= 0.15 && choice.probability <= 1)
            chosen[choice.strategy, default: 0] += 1
            if choice.strategy == .s1 {
                #expect(choice.probability > 0.65)
            } else {
                #expect(choice.probability < 0.2)
            }
        }
        #expect(chosen[.s2, default: 0] > 10 && chosen[.s3, default: 0] > 10 && chosen[.s1, default: 0] > 100)

        // No history: a third each.
        let fresh = QueueBandit.choose(QueueBandit.posteriors([]), context: x, using: &rng)
        #expect(abs(fresh.probability - 1.0 / 3) < 0.03)
    }

    /// One queue: A = I + x xᵀ/σ², so the mean is x · r / (σ² + |x|²) (Sherman–Morrison).
    @Test func posteriorMeanMatchesTheClosedForm() {
        let x = [1, 0.8, 0.3, 0.6]
        let posteriors = QueueBandit.posteriors([(strategy: .s2, context: x, reward: 0.7)])
        let norm = x.reduce(0) { $0 + $1 * $1 }
        for (value, expected) in zip(posteriors[.s2]!.mean, x.map { $0 * 0.7 / (QueueBandit.noiseVariance + norm) }) {
            #expect(abs(value - expected) < 1e-12)
        }
        #expect(posteriors[.s1]!.mean == [0, 0, 0, 0])
    }

    /// S1 fits low-energy starts, S2 high ones: the same history picks a different strategy.
    @Test func theContextChangesTheChoice() {
        var rng = SeededGenerator(state: 406)
        let low = QueueBandit.context(e0: 0.1, valence: 0.5, stress: 0.5)
        let high = QueueBandit.context(e0: 0.9, valence: 0.5, stress: 0.5)
        let history = (0..<20).flatMap { _ in
            [(strategy: QueueStrategy.s1, context: low, reward: 1.0), (.s1, high, 0.0),
             (.s2, low, 0.0), (.s2, high, 1.0), (.s3, low, 0.5), (.s3, high, 0.5)]
        }
        let posteriors = QueueBandit.posteriors(history)
        func probability(of strategy: QueueStrategy, at x: [Double]) -> Double {
            for _ in 0..<500 {
                let choice = QueueBandit.choose(posteriors, context: x, using: &rng)
                if choice.strategy == strategy { return choice.probability }
            }
            return 0
        }
        #expect(probability(of: .s1, at: low) > 0.65)
        #expect(probability(of: .s2, at: high) > 0.65)
        #expect(probability(of: .s2, at: low) < 0.2)
        #expect(probability(of: .s1, at: high) < 0.2)
    }

    /// Active mode: the queue logs the chosen strategy, its probability and its context; the
    /// history counts only after the last reset.
    @Test func activeQueueLogsTheChosenStrategy() async throws {
        let container = try HarmonyStore.container(inMemory: true)
        let context = container.mainContext
        let now = Date(timeIntervalSince1970: 1_790_050_000)
        for index in 0..<40 {
            let id = "lib\(index)"
            context.insert(Track(spotifyId: id, title: "Song \(index)", artists: ["Artist \(index)"],
                                 coverURL: nil, source: .saved, addedAt: now))
            context.insert(SongScore(spotifyId: id, energy: Double(index) / 39, positivity: 0.7, origin: .muse))
        }
        let old = QueueRecord(createdAt: now - 86400, situation: .windDown, startEnergy: 0.8, strategy: .s3,
                              strategyProbability: 0.15, reason: "", items: [])
        context.insert(old)
        context.insert(FeedbackEvent(queueId: old.id, spotifyId: nil, event: .fitNo, seconds: nil, time: now - 86000))
        try context.save()

        var rng = SeededGenerator(state: 7)
        let x = QueueBandit.context(e0: 0.8, valence: nil, stress: nil)
        let withHistory = try QueueBandit.choose(for: .windDown, context: x, since: nil, in: context, using: &rng)
        let afterReset = try QueueBandit.choose(for: .windDown, context: x, since: now - 3600, in: context, using: &rng)
        // One "Nope" for S3 in this context makes S3 surely near 0 there, while the untried
        // strategies stay uncertain: S3 wins less than a third; after the reset, it is forgotten.
        #expect(abs(afterReset.probability - 1.0 / 3) < 0.03)
        if withHistory.strategy == .s3 { #expect(withHistory.probability < 1.0 / 3) }

        var maker = QueueMaker(context: context, catalog: nil, music: LookUpOnlyProvider())
        maker.mode = .active
        let queue = try await maker.prepare(.windDown, state: CurrentState(
            date: now, features: [:], estimate: StateEstimate(value: 0.8, mode: .body)))
        #expect(queue.strategyProbability >= 0.15 && queue.strategyProbability < 1)
        #expect(queue.entries.map(\.target) == QueueTargets.targets(e0: 0.8, situation: .windDown, strategy: queue.strategy))
        let record = try maker.record(queue, at: now)
        #expect(record.strategy == queue.strategy && record.strategyProbability == queue.strategyProbability)
        // Pleasantness and stress are unknown here: logged as nil, used as 0.5.
        #expect(record.banditValence == nil && record.banditStress == nil)

        // Known: their ranks are logged (no personal v0 or s0 without answers).
        let state = CurrentState(date: now, features: [:],
                                 estimate: StateEstimate(value: 0.8, mode: .body, valence: 0.3, stress: 0.6),
                                 gridValence: [0.1, 0.2, 0.4, 0.5], gridStress: [0.2, 0.5, 0.7, 0.9])
        let known = try maker.record(try await maker.prepare(.windDown, state: state), at: now + 60)
        #expect(known.banditValence != nil && known.banditValence == state.valenceRank)
        #expect(known.banditStress != nil && known.banditStress == state.stressRank)
    }
}
