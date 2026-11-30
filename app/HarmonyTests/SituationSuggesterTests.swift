import Foundation
import Testing
@testable import Harmony

/// TODO 3.8, 6.18: the suggestion follows the detected state, never the clock.
@MainActor
struct SituationSuggesterTests {
    private func suggest(wake: Double? = nil, energy: Double = 0.5, pleasantness: Double? = 0.5,
                         stress: Double? = 0.5) -> Situation? {
        SituationSuggester.suggestion(hoursSinceWake: wake, energy: energy, pleasantness: pleasantness, stress: stress)
    }

    @Test func wakeUpWithinTwoHoursOfTheEndOfSleepComesFirst() {
        #expect(suggest(wake: 0) == .wakeUp)
        #expect(suggest(wake: 2) == .wakeUp)
        #expect(suggest(wake: 2.1) == nil)
        #expect(suggest(wake: 1, energy: 0.1, pleasantness: 0.1, stress: 0.9) == .wakeUp)
        #expect(suggest(wake: -1) == nil)
    }

    @Test func stressNeedsHighStressAndLowPleasantness() {
        #expect(suggest(pleasantness: 0.5, stress: 0.7) == .stress)
        #expect(suggest(pleasantness: 0.1, stress: 0.95) == .stress)
        #expect(suggest(pleasantness: 0.1, stress: 0.69) == nil)
        #expect(suggest(pleasantness: 0.51, stress: 0.9) == nil)
        // Unknown pleasantness does not block a high stress.
        #expect(suggest(pleasantness: nil, stress: 0.9) == .stress)
    }

    @Test func unknownStressIsNeverStress() {
        for energy in stride(from: 0.0, through: 1.0, by: 0.1) {
            for wake in [nil, 5.0, 15.0] {
                #expect(suggest(wake: wake, energy: energy, pleasantness: 0, stress: nil) != .stress)
            }
        }
    }

    @Test func windDownAfterALongDayAwakeWhenTheEnergyIsNotHigh() {
        #expect(suggest(wake: 14, energy: 0.59) == .windDown)
        #expect(suggest(wake: 18, energy: 0.1) == .windDown)
        #expect(suggest(wake: 13.9, energy: 0.5) == nil)
        #expect(suggest(wake: 15, energy: 0.6) == nil)
        // Unknown night: the day length is unknown, so no Wind-down.
        #expect(suggest(wake: nil, energy: 0.5) == nil)
        // A high stress comes before it.
        #expect(suggest(wake: 15, energy: 0.3, pleasantness: 0.2, stress: 0.8) == .stress)
    }

    @Test func lowEnergyWhateverTheTime() {
        #expect(suggest(wake: 5, energy: 0.39) == .lowEnergy)
        #expect(suggest(energy: 0.1) == .lowEnergy)
        #expect(suggest(energy: 0.4) == nil)
    }

    /// TODO 7.7 (M7): when Harmony is not sure of the energy, the rules that read it stay quiet;
    /// Wake-up and Stress do not read it.
    @Test func notSureOfTheEnergyKeepsWindDownAndLowEnergyQuiet() {
        func unsure(wake: Double? = nil, energy: Double, pleasantness: Double? = 0.5, stress: Double? = 0.5) -> Situation? {
            SituationSuggester.suggestion(hoursSinceWake: wake, energy: energy, pleasantness: pleasantness,
                                          stress: stress, energyIsConfident: false)
        }
        #expect(unsure(wake: 15, energy: 0.3) == nil)
        #expect(unsure(energy: 0.1) == nil)
        #expect(unsure(wake: 1, energy: 0.1) == .wakeUp)
        #expect(unsure(energy: 0.1, pleasantness: 0.2, stress: 0.9) == .stress)
    }

    @Test func nothingDetectedGivesNoSuggestion() {
        #expect(suggest(wake: 6, energy: 0.5, pleasantness: 0.7, stress: 0.3) == nil)
        #expect(suggest(energy: 0.9, pleasantness: nil, stress: nil) == nil)
    }

    @Test func fallbackTakesTheClosestGoal() {
        #expect(SituationSuggester.fallback(energy: 0.9) == .lowEnergy)
        #expect(SituationSuggester.fallback(energy: 0.45) == .lowEnergy)
        #expect(SituationSuggester.fallback(energy: 0.44) == .windDown)
        #expect(SituationSuggester.fallback(energy: 0.1) == .windDown)
    }
}
