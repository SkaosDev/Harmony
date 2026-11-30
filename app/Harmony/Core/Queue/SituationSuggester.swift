import Foundation

/// The situation highlighted on Home ("For you", TODO 3.8, 6.18, FR5, PROJECT.md §8), from the
/// detected state only, never the clock. In order:
/// - Wake-up within 2 hours after the end of last night's sleep, as the watch measured it;
/// - Stress when the stress is in the person's top 30 % and the pleasantness is not high;
/// - Wind-down after 14 hours awake when the energy is not high;
/// - Low energy when the energy is below 0.4;
/// - else none. An unknown value never triggers a rule, and the two rules that read the energy
///   wait until Harmony is sure enough of it (TODO 7.7, M7).
enum SituationSuggester {
    static let wakeUpHours = 2.0
    static let stressFrom = 0.7
    static let pleasantStressAbove = 0.5
    static let windDownAwakeHours = 14.0
    static let windDownBelow = 0.6
    static let lowEnergyBelow = 0.4

    /// - Parameters:
    ///   - hoursSinceWake: the `hours_since_wake` feature; nil when last night is unknown.
    ///   - energy: the state the queue starts from (`QueueStart.e0`, TODO 6.11).
    ///   - pleasantness: `QueueStart.v0` from the answers, else the valence rank; nil if unknown.
    ///   - stress: the stress rank among the person's own (`CurrentState.stressRank`); nil if unknown.
    ///   - energyIsConfident: `QueueStart.isConfident`; false keeps Wind-down and Low energy quiet.
    static func suggestion(hoursSinceWake: Double?, energy: Double, pleasantness: Double?, stress: Double?,
                           energyIsConfident: Bool = true) -> Situation? {
        if let hours = hoursSinceWake, hours >= 0, hours <= wakeUpHours { return .wakeUp }
        if let stress, stress >= stressFrom, (pleasantness ?? 0) <= pleasantStressAbove { return .stress }
        guard energyIsConfident else { return nil }
        if let hours = hoursSinceWake, hours >= windDownAwakeHours, energy < windDownBelow { return .windDown }
        if energy < lowEnergyBelow { return .lowEnergy }
        return nil
    }

    /// "Use suggested tracks" with no suggestion: Low energy or Wind-down, whichever goal is closer
    /// to the energy now.
    static func fallback(energy: Double) -> Situation {
        abs(energy - Situation.lowEnergy.goal) <= abs(energy - Situation.windDown.goal) ? .lowEnergy : .windDown
    }
}
