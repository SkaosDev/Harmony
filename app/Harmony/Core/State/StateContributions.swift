import Foundation

/// E1 (TODO 7.10): what moves the energy guess a queue started from. Each input's logit term,
/// `coefficient × (value − mean) / scale` after the median imputation (`LogisticParams.terms`), is
/// summed by group: time of day, heart rate, steps, sleep. The person's offset `b_E` is the fifth,
/// "your answers" (0 when the answers did not choose `e0`). With the intercept they add up to the
/// logit of σ(z_E + b_E). The screen shows a direction and a relative size, never a health value.
struct StateContributions: Equatable {
    enum Group: CaseIterable, Equatable {
        case timeOfDay, heartRate, steps, sleep, answers

        var title: String {
            switch self {
            case .timeOfDay: "Time of day"
            case .heartRate: "Heart rate"
            case .steps: "Steps"
            case .sleep: "Sleep"
            case .answers: "Your answers"
            }
        }

        /// As a sentence's subject after its first word.
        var inSentence: String {
            self == .timeOfDay ? "the time of day" : title.lowercased()
        }

        var usesWatch: Bool { self == .heartRate || self == .steps || self == .sleep }

        /// The group of one of the 17 inputs (PROJECT.md §6).
        static func of(feature: String) -> Group {
            switch feature {
            case "hour_sin", "hour_cos", "weekend": .timeOfDay
            case let name where name.hasPrefix("z_hr_") || name.hasPrefix("zb_hr_") || name.hasPrefix("raw_hr_"): .heartRate
            case let name where name.hasPrefix("z_log_steps_") || name.hasPrefix("raw_log_steps_"): .steps
            case "z_sleep_min", "hours_since_wake", "sleep_unknown": .sleep
            default: preconditionFailure("no group for \(feature)")
            }
        }
    }

    let mode: EstimateMode
    let intercept: Double
    /// The logit term of each group; no watch group in time-only mode.
    let values: [Group: Double]

    /// The groups the screen shows a bar for, in its order.
    var shown: [Group] { Group.allCases.filter { mode == .body || !$0.usesWatch } }

    /// Intercept plus every term: the logit of the energy guess.
    var logit: Double { Group.allCases.reduce(intercept) { $0 + (values[$1] ?? 0) } }

    /// A bar's length, −1…1 of its half width: the largest term reaches the end.
    func share(_ group: Group) -> Double {
        let largest = shown.map { abs(values[$0] ?? 0) }.max() ?? 0
        return largest > 0 ? (values[group] ?? 0) / largest : 0
    }

    /// The line above the bars: the two groups that move the guess most.
    var headline: String {
        if mode == .timeOnly { return "No recent watch data: only the time of day and your answers count." }
        let top = shown.filter { (values[$0] ?? 0) != 0 }.sorted { abs(values[$0] ?? 0) > abs(values[$1] ?? 0) }.prefix(2)
        guard let first = top.first else { return "Nothing moves the guess away from your usual." }
        let start = first == .timeOfDay ? "The time of day" : first.title
        guard top.count == 2 else {
            return "\(start) \(first == .steps || first == .answers ? "count" : "counts") most."
        }
        return "\(start) and \(top[top.index(after: top.startIndex)].inSentence) count most."
    }
}

extension StateContributions {
    /// From the features and the mode of the estimate (body: the energy model, time only: its
    /// time-of-day model, as `StateEstimator.estimate`), and `b_E` when the answers chose `e0`.
    init(features: [String: Double?], mode: EstimateMode, params: ModelParams, offset: Double?) throws {
        let model = mode == .timeOnly ? params.timeOnly : params.energy
        var values: [Group: Double] = [:]
        for (name, term) in zip(model.features, model.terms(try FeatureBuilder.row(features, order: model.features))) {
            values[Group.of(feature: name), default: 0] += term
        }
        values[.answers] = offset ?? 0
        self.init(mode: mode, intercept: model.intercept, values: values)
    }

    private static let bundledParams = try? ModelParams.bundled()

    /// The contributions of the state a queue starts from; nil without the bundled parameters.
    static func forQueue(state: CurrentState, offset: Double?) -> StateContributions? {
        bundledParams.flatMap { try? StateContributions(features: state.features, mode: state.estimate.mode, params: $0, offset: offset) }
    }
}
