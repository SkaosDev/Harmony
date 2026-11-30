import Foundation
import SwiftData
import Testing
@testable import Harmony

/// A health provider holding fixed samples (`samples` = those ending at or after `since`).
@MainActor
private struct FixedSamples: HealthProvider {
    var data: [HealthSignal: [HealthSample]] = [:]

    func requestConsent(_ signals: Set<HealthSignal>) async throws {}

    func samples(_ signal: HealthSignal, since: Date) async throws -> [HealthSample] {
        data[signal, default: []].filter { $0.end >= since }
    }

    func newSamples(_ signal: HealthSignal, since: Date) async throws -> [HealthSample] {
        data[signal, default: []].filter { $0.start >= since }
    }
}

/// TODO 7.8 (M8): the energy model updated on the phone by Core ML, in shadow only. The update
/// itself runs here on the simulator (MLUpdateTask works there).
@MainActor
struct EnergyShadowTests {
    private let container: ModelContainer
    private let context: ModelContext
    private let defaults: UserDefaults
    private let suite = "EnergyShadowTests-\(UUID().uuidString)"
    private let calendar = StateFixtures.calendar
    private let now: Date

    init() throws {
        container = try HarmonyStore.container(inMemory: true)
        context = container.mainContext
        defaults = try #require(UserDefaults(suiteName: suite))
        now = calendar.date(from: DateComponents(year: 2026, month: 12, day: 1, hour: 15))!
    }

    /// Labelled answers every 7 hours before `now`, the common model at 0.45, time-only (no watch).
    private func answer(_ labels: [Bool]) throws {
        for (index, label) in labels.enumerated() {
            context.insert(CheckIn(answeredAt: now - Double(index + 1) * 7 * 3600, channel: .notification,
                                   energy: label ? 2 : -2, zEnergy: PersonalLayer.logit(0.45), estimateMode: .timeOnly,
                                   labelEnergy: label, usableForLearning: true, dayOfUse: 1))
        }
        try context.save()
    }

    /// The state now without a watch: time of day only.
    private func state() async throws -> CurrentState {
        try await CurrentState.compute(provider: FixedSamples(), estimator: try StateEstimator.bundled(), now: now,
                                       calendar: calendar)
    }

    @discardableResult
    private func train() async throws -> EnergyShadow.Run {
        try await EnergyShadow.run(state: try await state(), provider: FixedSamples(), context: context,
                                   defaults: defaults, calendar: calendar)
    }

    /// `phase7_sgd.fine_tune` variant (b) in plain Swift: 20 full-batch steps of 0.05 on the mean
    /// log-loss of the repeated rows, from the LR (inputs + shift of weight 1).
    private func reference(_ rows: [EnergyShadow.Row], at row: EnergyShadow.Row, params: LogisticParams) -> Double {
        var weights = params.coefficients + [1]
        var bias = params.intercept
        let count = Double(rows.reduce(0) { $0 + $1.copies })
        for _ in 0..<20 {
            var gradient = [Double](repeating: 0, count: weights.count)
            var biasGradient = 0.0
            for row in rows {
                let inputs = row.features + [row.logitShift]
                let p = PersonalLayer.sigmoid(zip(weights, inputs).reduce(bias) { $0 + $1.0 * $1.1 })
                let residual = Double(row.copies) * (p - (row.label ? 1 : 0))
                for k in inputs.indices { gradient[k] += residual * inputs[k] }
                biasGradient += residual
            }
            for k in weights.indices { weights[k] -= 0.05 * gradient[k] / count }
            bias -= 0.05 * biasGradient / count
        }
        let inputs = row.features + [row.logitShift]
        return PersonalLayer.sigmoid(zip(weights, inputs).reduce(bias) { $0 + $1.0 * $1.1 })
    }

    @Test func untrainedModelIsTheShippedLR() async throws {
        let params = try ModelParams.bundled().energy
        for fixture in try StateFixtures.load().cases {
            let features = Dictionary(uniqueKeysWithValues: params.features.map { ($0, fixture.expected($0)) })
            let lr = try EnergyShadow.row(features, z: 0, params: params)
            let p = try await EnergyShadow.probability(after: [], at: .init(features: lr.features, logitShift: 0),
                                                       modelAt: EnergyShadow.modelURL())
            #expect(abs(p - fixture.probability) < 1e-5, "\(fixture.name)")
            // With the shift, a time-only moment starts from the time model's probability.
            let timeOnly = try EnergyShadow.row(features, z: PersonalLayer.logit(fixture.timeOnlyProbability), params: params)
            let q = try await EnergyShadow.probability(after: [], at: timeOnly, modelAt: EnergyShadow.modelURL())
            #expect(abs(q - fixture.timeOnlyProbability) < 1e-5, "\(fixture.name) time only")
        }
    }

    /// The features of a past answer are those `CurrentState` gave at that time.
    @Test func featuresAreRebuiltAsTheStateComputesThem() async throws {
        let estimator = try StateEstimator.bundled()
        for fixture in try StateFixtures.load().cases {
            let provider = FixedSamples(data: [.heartRate: fixture.heartRate, .steps: fixture.stepSamples,
                                               .sleep: fixture.sleepSamples])
            let times = [fixture.answer, fixture.answer - 5 * 3600]
            let rebuilt = try await EnergyShadow.features(at: times, provider: provider, calendar: calendar)
            for (time, features) in zip(times, rebuilt) {
                let state = try await CurrentState.compute(provider: provider, estimator: estimator, now: time, calendar: calendar)
                #expect(features == state.features, "\(fixture.name) at \(time)")
            }
        }
    }

    @Test func noAnswerMeansNoTraining() async throws {
        defer { defaults.removePersistentDomain(forName: suite) }
        // Three labelled answers; one not usable and one without a label are left out.
        try answer([true, false, true])
        context.insert(CheckIn(answeredAt: now - 3600, channel: .sheet, energy: 3, zEnergy: 0, labelEnergy: true,
                               usableForLearning: false, dayOfUse: 1))
        context.insert(CheckIn(answeredAt: now - 1800, channel: .sheet, energy: 3, zEnergy: 0, usableForLearning: true,
                               dayOfUse: 1))
        let state = try await state()
        let run = try await EnergyShadow.run(state: state, provider: FixedSamples(), context: context, defaults: defaults,
                                             calendar: calendar)
        let trained = try await EnergyShadow.rows(before: now, context: context, provider: FixedSamples(), calendar: calendar,
                                                  params: try ModelParams.bundled().energy)
        #expect(trained.count == 3)

        let empty = try HarmonyStore.container(inMemory: true)
        let none = try await EnergyShadow.run(state: state, provider: FixedSamples(), context: empty.mainContext,
                                              defaults: defaults, calendar: calendar)
        #expect(none.answers == 0 && none.rows == 0)
        #expect(abs(none.shadow - state.estimate.value) < 1e-5)
        #expect(none.personal == state.estimate.value)
        #expect(EnergyShadow.lastRun(defaults) == none)
        #expect(run.answers == 3)
    }

    /// Core ML moves the probability toward the labels, by exactly the simulated update.
    @Test func trainingFollowsTheLabelsAsSimulated() async throws {
        defer { defaults.removePersistentDomain(forName: suite) }
        try answer(Array(repeating: true, count: 8))
        let high = try await train()
        #expect(high.answers == 8 && high.rows > 8)
        #expect(high.shadow > high.common + 0.01)

        try context.delete(model: CheckIn.self)
        try answer(Array(repeating: false, count: 8))
        let low = try await train()
        #expect(low.shadow < low.common - 0.01)

        try context.delete(model: CheckIn.self)
        try answer([true, false, false, true, true, false, true, true, false, true])
        let mixed = try await train()
        let params = try ModelParams.bundled().energy
        let state = try await state()
        let rows = try await EnergyShadow.rows(before: now, context: context, provider: FixedSamples(), calendar: calendar,
                                               params: params)
        let at = try EnergyShadow.row(state.features, z: PersonalLayer.logit(state.estimate.value), params: params)
        #expect(abs(mixed.shadow - reference(rows, at: at, params: params)) < 1e-5)
        #expect(mixed.rows == rows.reduce(0) { $0 + $1.copies })
    }

    /// The shadow is never read: the estimate, the personal layer, the queue start and the stored
    /// answers are the same after a run.
    @Test func shadowNeverChangesTheAppsEstimate() async throws {
        defer { defaults.removePersistentDomain(forName: suite) }
        try answer(Array(repeating: true, count: 8))
        let recorder = CheckInRecorder(context: context, defaults: defaults, calendar: calendar)
        let before = try await state()
        let personalBefore = try recorder.personal(at: now, common: before.estimate)
        let startBefore = try QueueStart.make(state: before, context: context)
        let answersBefore = try context.fetch(FetchDescriptor<CheckIn>()).map { [$0.zEnergy, $0.pPersonalBefore] }

        let run = try await train()
        #expect(abs(run.shadow - run.personal) > 1e-3)

        let after = try await state()
        #expect(after.estimate == before.estimate)
        #expect(try recorder.personal(at: now, common: after.estimate) == personalBefore)
        #expect(try QueueStart.make(state: after, context: context) == startBefore)
        #expect(try context.fetch(FetchDescriptor<CheckIn>()).map { [$0.zEnergy, $0.pPersonalBefore] } == answersBefore)
    }

    @Test func resetAndDeletionForgetTheShadow() async throws {
        defer { defaults.removePersistentDomain(forName: suite) }
        try answer(Array(repeating: true, count: 6))
        try await train()
        #expect(EnergyShadow.lastRun(defaults) != nil)
        try CheckInRecorder(context: context, defaults: defaults, calendar: calendar).reset(now: now)
        #expect(EnergyShadow.lastRun(defaults) == nil)

        try await train()
        #expect(EnergyShadow.lastRun(defaults) != nil)
        try DataControl.deleteAll(in: context, defaults: defaults) {}
        #expect(EnergyShadow.lastRun(defaults) == nil)
    }
}
