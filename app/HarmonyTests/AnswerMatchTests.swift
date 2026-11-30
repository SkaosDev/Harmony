import Foundation
import SwiftData
import Testing
@testable import Harmony

/// TODO 7.9 (M9): "Harmony matched N of your last M answers" from the labelled answers of the last
/// 14 days, from 6 of them; nothing left after "Reset what Harmony learned".
@MainActor
struct AnswerMatchTests {
    private let now = StateFixtures.calendar.date(from: DateComponents(year: 2026, month: 12, day: 1, hour: 10))!

    private func answer(hoursAgo: Double, above: Bool?, personal: Double?, common: Double?) -> CheckIn {
        CheckIn(answeredAt: now - hoursAgo * 3600, channel: .notification, energy: 0, labelEnergy: above,
                usableForLearning: true, pCommonBefore: common, pPersonalBefore: personal, dayOfUse: 1)
    }

    @Test func noAnswerShowsTheWaitingText() {
        #expect(AnswerMatch.dots(answers: [], now: now).isEmpty)
        #expect(AnswerMatch.sentence([]) == nil)
        #expect(AnswerMatch.fewText == "After 6 check-ins, Harmony shows how often it matched your answers.")
    }

    @Test func fewerThanSixLabelledAnswersShowNoShare() {
        let answers = (0..<5).map { answer(hoursAgo: Double($0), above: true, personal: 0.7, common: 0.5) }
            + [answer(hoursAgo: 10, above: nil, personal: 0.6, common: 0.6)]
        let dots = AnswerMatch.dots(answers: answers, now: now)
        #expect(dots == [true, true, true, true, true])
        #expect(AnswerMatch.sentence(dots) == nil)
    }

    /// The personal estimate first, else the common one; 0.5 itself is on neither side; an answer
    /// without its estimate yet is not counted.
    @Test func fromSixAnswersTheShareIsShownOldestFirst() {
        let answers = [
            answer(hoursAgo: 1, above: true, personal: 0.55, common: 0.55),
            answer(hoursAgo: 60, above: true, personal: 0.6, common: 0.4),
            answer(hoursAgo: 50, above: false, personal: nil, common: 0.4),
            answer(hoursAgo: 40, above: true, personal: 0.45, common: 0.7),
            answer(hoursAgo: 30, above: false, personal: 0.5, common: 0.3),
            answer(hoursAgo: 20, above: true, personal: nil, common: nil),
            answer(hoursAgo: 10, above: false, personal: 0.8, common: 0.8),
            answer(hoursAgo: 5, above: true, personal: 0.9, common: 0.5),
        ]
        let dots = AnswerMatch.dots(answers: answers, now: now)
        #expect(dots == [true, true, false, false, false, true, true])
        #expect(AnswerMatch.sentence(dots) == "Harmony matched 4 of your last 7 answers.")
    }

    @Test func answersOlderThanFourteenDaysAreLeftOut() {
        let old = (0..<6).map { answer(hoursAgo: 14 * 24 + 1 + Double($0), above: true, personal: 0.7, common: 0.7) }
        let recent = (0..<5).map { answer(hoursAgo: Double($0), above: false, personal: 0.7, common: 0.7) }
        let dots = AnswerMatch.dots(answers: old + recent, now: now)
        #expect(dots == [false, false, false, false, false])
        #expect(AnswerMatch.sentence(dots) == nil)
    }

    @Test func nothingIsLeftAfterReset() throws {
        let container = try HarmonyStore.container(inMemory: true)
        let suite = "AnswerMatchTests-\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let recorder = CheckInRecorder(context: container.mainContext, defaults: defaults, calendar: StateFixtures.calendar)
        for (index, energy) in [0, -2, 2, 0, 0, 2, -2, 0, 2, 2, 0, 2].enumerated() {
            try recorder.record(energy: energy, channel: .notification, at: now - Double(12 - index) * 12 * 3600,
                                common: StateEstimate(value: 0.5 + 0.04 * sin(Double(index)), mode: .body))
        }
        let stored = try container.mainContext.fetch(FetchDescriptor<CheckIn>())
        // The first 5 answers have no label yet.
        #expect(AnswerMatch.dots(answers: stored, now: now).count == 7)
        #expect(AnswerMatch.sentence(AnswerMatch.dots(answers: stored, now: now)) != nil)
        try recorder.reset(now: now)
        let after = try container.mainContext.fetch(FetchDescriptor<CheckIn>())
        #expect(AnswerMatch.dots(answers: after, now: now).isEmpty)
    }
}
