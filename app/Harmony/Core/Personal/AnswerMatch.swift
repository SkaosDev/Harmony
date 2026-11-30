import Foundation

/// "What Harmony knows about you" in "Your week" (TODO 7.9, M9): for each labelled answer of the
/// last 14 days, whether the estimate just before it (`pPersonalBefore`, else `pCommonBefore`) was
/// on the side of 0.5 where the answer fell ("above your usual" or not). Shown from 6 such answers,
/// the threshold of the "Your answers" card. Never a health value, never an emotion.
enum AnswerMatch {
    static let minimumAnswers = LearnedCurve.minimumAnswers

    /// One per labelled answer of [now − 14 days, now] with its estimate, oldest first: true when
    /// the estimate matched. An answer given with the phone locked has no estimate until the next
    /// unlock: not counted yet. "Reset what Harmony learned" deletes the answers, so nothing is left.
    static func dots(answers: [CheckIn], now: Date) -> [Bool] {
        answers.filter { now - PersonalLayer.window <= $0.answeredAt && $0.answeredAt <= now }
            .sorted { $0.answeredAt < $1.answeredAt }
            .compactMap { answer in
                guard let above = answer.labelEnergy,
                      let probability = answer.pPersonalBefore ?? answer.pCommonBefore else { return nil }
                return above ? probability > 0.5 : probability < 0.5
            }
    }

    /// "Harmony matched N of your last M answers.", or nil below 6 answers.
    static func sentence(_ dots: [Bool]) -> String? {
        guard dots.count >= minimumAnswers else { return nil }
        return "Harmony matched \(dots.filter { $0 }.count) of your last \(dots.count) answers."
    }

    /// The text shown below 6 answers.
    static let fewText = "After \(minimumAnswers) check-ins, Harmony shows how often it matched your answers."
}
