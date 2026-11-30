import Foundation
import Testing
@testable import Harmony

/// TODO 7.10 (E1): the contributions add up to the logit of the energy guess, an unknown input
/// counts as its median, and the screen's sentence names the two largest groups.
@MainActor
struct StateContributionsTests {
    private let params = try! ModelParams.bundled()

    private func logit(_ p: Double) -> Double { log(p / (1 - p)) }

    @Test func contributionsAddUpToTheLogit() throws {
        let fixtures = try StateFixtures.load()
        #expect(!fixtures.cases.isEmpty)
        for item in fixtures.cases {
            for (mode, model) in [(EstimateMode.body, params.energy), (.timeOnly, params.timeOnly)] {
                let row = try FeatureBuilder.row(item.features, order: model.features)
                let contributions = try StateContributions(features: item.features, mode: mode, params: params, offset: nil)
                let direct = model.features.indices.reduce(model.intercept) {
                    $0 + model.coefficients[$1] * ((row[$1] ?? model.medians[$1]) - model.means[$1]) / model.scales[$1]
                }
                #expect(abs(contributions.logit - direct) < 1e-12, "\(item.name) \(mode)")
                #expect(abs(contributions.logit - logit(model.probability(row))) < 1e-9, "\(item.name) \(mode)")
            }
            // The fixture's probabilities, from Python.
            let body = try StateContributions(features: item.features, mode: .body, params: params, offset: nil)
            #expect(abs(1 / (1 + exp(-body.logit)) - item.probability) < 1e-6, "\(item.name)")
        }
    }

    @Test func theOffsetIsTheFifthBar() throws {
        let features = try StateFixtures.load().cases[0].features
        let without = try StateContributions(features: features, mode: .body, params: params, offset: nil)
        let with = try StateContributions(features: features, mode: .body, params: params, offset: 0.8)
        #expect(without.values[.answers] == 0 && with.values[.answers] == 0.8)
        #expect(abs(with.logit - without.logit - 0.8) < 1e-12)
    }

    @Test func anUnknownInputCountsAsItsMedian() throws {
        var features = try StateFixtures.load().cases[0].features
        features["z_sleep_min"] = .some(nil)
        let unknown = try StateContributions(features: features, mode: .body, params: params, offset: nil)
        let index = try #require(params.energy.features.firstIndex(of: "z_sleep_min"))
        features["z_sleep_min"] = .some(params.energy.medians[index])
        let median = try StateContributions(features: features, mode: .body, params: params, offset: nil)
        #expect(unknown.values == median.values)
    }

    @Test func everyInputHasItsGroup() {
        let groups = params.energy.features.map(StateContributions.Group.of(feature:))
        #expect(Set(groups) == [.timeOfDay, .heartRate, .steps, .sleep])
        #expect(params.timeOnly.features.allSatisfy { StateContributions.Group.of(feature: $0) == .timeOfDay })
    }

    @Test func timeOnlyShowsNoWatchBar() throws {
        let features = try StateFixtures.load().cases[0].features
        let contributions = try StateContributions(features: features, mode: .timeOnly, params: params, offset: -0.3)
        #expect(contributions.shown == [.timeOfDay, .answers])
        #expect(contributions.values[.heartRate] == nil)
        #expect(contributions.headline == "No recent watch data: only the time of day and your answers count.")
    }

    @Test func barsAreRelativeAndTheSentenceNamesTheLargest() throws {
        var contributions = try StateContributions(features: StateFixtures.load().cases[0].features, mode: .body,
                                                   params: params, offset: nil)
        let largest = contributions.shown.map { abs(contributions.share($0)) }.max()
        #expect(largest == 1)
        #expect(contributions.shown.allSatisfy { abs(contributions.share($0)) <= 1 })

        contributions = StateContributions(mode: .body, intercept: 0, values: [.timeOfDay: 0.3, .heartRate: 0.1, .steps: -0.05, .sleep: -0.4, .answers: 0])
        #expect(contributions.headline == "Sleep and the time of day count most.")
        #expect(contributions.share(.sleep) == -1 && abs(contributions.share(.timeOfDay) - 0.75) < 1e-12)
        contributions = StateContributions(mode: .body, intercept: 0, values: [.timeOfDay: 0.5, .heartRate: 0, .steps: 0, .sleep: 0, .answers: 0])
        #expect(contributions.headline == "The time of day counts most.")
        contributions = StateContributions(mode: .body, intercept: 0, values: [.timeOfDay: 0, .heartRate: 0, .steps: 0.2, .sleep: 0, .answers: 0])
        #expect(contributions.headline == "Steps count most.")
    }

    @Test func noForbiddenWord() {
        var texts = ["What counts now", "What moves Harmony’s energy guess for this queue.", "Right now",
                     "A longer bar counts more. The bars show a direction only, never your heart rate, steps or sleep.",
                     "Less energy", "Your usual", "More energy", "Not used: no recent watch data", "Back to player",
                     "No recent watch data: only the time of day and your answers count.",
                     "Nothing moves the guess away from your usual."]
        texts += StateContributions.Group.allCases.map(\.title)
        for text in texts {
            for word in ExplainerTests.forbidden {
                #expect(!text.lowercased().contains(word), "\(text): \(word)")
            }
        }
    }
}
