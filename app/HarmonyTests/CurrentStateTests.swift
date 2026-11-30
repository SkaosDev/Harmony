import Foundation
import Testing
@testable import Harmony

/// A health provider holding fixed samples (`samples` = those ending at or after `since`).
@MainActor
private struct FixedProvider: HealthProvider {
    let data: [HealthSignal: [HealthSample]]

    func requestConsent(_ signals: Set<HealthSignal>) async throws {}

    func samples(_ signal: HealthSignal, since: Date) async throws -> [HealthSample] {
        data[signal, default: []].filter { $0.end >= since }
    }

    func newSamples(_ signal: HealthSignal, since: Date) async throws -> [HealthSample] {
        data[signal, default: []].filter { $0.start >= since }
    }
}

/// A health provider whose reads fail, as HealthKit can (TODO 3.22).
@MainActor
private struct FailingProvider: HealthProvider {
    func requestConsent(_ signals: Set<HealthSignal>) async throws {}

    func samples(_ signal: HealthSignal, since: Date) async throws -> [HealthSample] {
        throw CocoaError(.fileReadUnknown)
    }

    func newSamples(_ signal: HealthSignal, since: Date) async throws -> [HealthSample] {
        throw CocoaError(.fileReadUnknown)
    }
}

/// TODO 2.22: the state now, from what a health provider returns (as the Debug screen does).
@MainActor
struct CurrentStateTests {
    /// TODO 3.22: unreadable health data is the same as no watch: time of day only, never a
    /// failed queue.
    @Test func unreadableHealthDataGivesTheTimeOfDayEstimate() async throws {
        let state = try await CurrentState.computeOrTimeOnly(provider: FailingProvider(), estimator: try StateEstimator.bundled())
        #expect(state.estimate.mode == .timeOnly)
        #expect((state.features["z_hr_30"] ?? nil) == nil)
    }

    /// The time-of-day fallback ignores the watch, even when it has recent heart rate.
    @Test func timeOnlyIgnoresTheWatch() async throws {
        let estimator = try StateEstimator.bundled()
        let fixture = try #require(try StateFixtures.load().cases.first { $0.expected("z_hr_30") != nil })
        let state = try await CurrentState.timeOnly(estimator: estimator, now: fixture.answer, calendar: StateFixtures.calendar)
        #expect(state.estimate.mode == .timeOnly)
        #expect((state.features["z_hr_30"] ?? nil) == nil)
        expectClose(state.estimate.value, fixture.timeOnlyProbability, fixture.name)
    }

    @Test func providerSamplesGiveTheGoldenFeaturesAndState() async throws {
        let estimator = try StateEstimator.bundled()
        for fixture in try StateFixtures.load().cases {
            let provider = FixedProvider(data: [
                .heartRate: fixture.heartRate, .steps: fixture.stepSamples, .sleep: fixture.sleepSamples,
            ])
            let state = try await CurrentState.compute(provider: provider, estimator: estimator,
                                                       now: fixture.answer, calendar: StateFixtures.calendar)
            for name in estimator.params.features {
                expectClose(state.features[name] ?? nil, fixture.expected(name), "\(fixture.name) \(name)")
            }
            let body = fixture.expected("raw_hr_30") != nil
            #expect(state.estimate.mode == (body ? .body : .timeOnly), "\(fixture.name)")
            expectClose(state.estimate.value, body ? fixture.probability : fixture.timeOnlyProbability, fixture.name)
            expectClose(state.estimate.valence, body ? fixture.valenceProbability : fixture.valenceTimeOnlyProbability,
                        "\(fixture.name) valence")
            expectClose(state.estimate.stress, body ? fixture.stressProbability : fixture.stressTimeOnlyProbability,
                        "\(fixture.name) stress")
        }
    }

    @Test func demoDataGiveAStateOnTheirLastDay() async throws {
        let calendar = StateFixtures.calendar
        let now = calendar.date(from: DateComponents(year: 2026, month: 11, day: 18, hour: 16))!
        let provider = try DemoHealthProvider(now: now, calendar: calendar)
        let state = try await CurrentState.compute(provider: provider, estimator: try StateEstimator.bundled(),
                                                   now: now, calendar: calendar)
        #expect(state.features.count == 17)
        #expect(state.estimate.value > 0 && state.estimate.value < 1)
    }

    /// TODO 6.11: `compute` scores the grid of the 14 days before from the same data, and the
    /// rank is the share of those points at or below the current probability.
    @Test func demoDataGiveTheRankAmongTheirOwnFourteenDays() async throws {
        let calendar = StateFixtures.calendar
        let now = calendar.date(from: DateComponents(year: 2026, month: 11, day: 18, hour: 16))!
        let provider = try DemoHealthProvider(now: now, calendar: calendar)
        let state = try await CurrentState.compute(provider: provider, estimator: try StateEstimator.bundled(),
                                                   now: now, calendar: calendar)
        let grid = state.gridProbabilities
        #expect(grid.count >= PersonalRank.minimumRows && grid.count <= 14 * 32)
        #expect(grid.allSatisfy { $0 > 0 && $0 < 1 })
        #expect(state.rank == Double(grid.filter { $0 <= state.estimate.value }.count) / Double(grid.count))
    }

    /// TODO 6.18: the valence and the stress are ranked among the same grid points.
    @Test func demoDataGiveTheValenceAndStressRanks() async throws {
        let calendar = StateFixtures.calendar
        let now = calendar.date(from: DateComponents(year: 2026, month: 11, day: 18, hour: 16))!
        let provider = try DemoHealthProvider(now: now, calendar: calendar)
        let state = try await CurrentState.compute(provider: provider, estimator: try StateEstimator.bundled(),
                                                   now: now, calendar: calendar)
        #expect(state.gridValence.count == state.gridProbabilities.count)
        #expect(state.gridStress.count == state.gridProbabilities.count)
        let stress = try #require(state.estimate.stress)
        let valence = try #require(state.estimate.valence)
        #expect(state.stressRank == Double(state.gridStress.filter { $0 <= stress }.count) / Double(state.gridStress.count))
        #expect(state.valenceRank == Double(state.gridValence.filter { $0 <= valence }.count) / Double(state.gridValence.count))
    }

    /// Below 32 grid points the rank is the raw probability, as for the energy.
    @Test func fewGridPointsKeepTheRawValenceAndStress() {
        let state = CurrentState(date: .now, features: [:],
                                 estimate: StateEstimate(value: 0.5, mode: .body, valence: 0.56, stress: 0.47),
                                 gridProbabilities: [0.4], gridValence: [0.5], gridStress: [0.4])
        #expect(state.valenceRank == 0.56)
        #expect(state.stressRank == 0.47)
        #expect(CurrentState(date: .now, features: [:], estimate: StateEstimate(value: 0.5, mode: .body)).stressRank == nil)
    }
}
