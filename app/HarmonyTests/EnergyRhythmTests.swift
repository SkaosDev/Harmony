import Foundation
import Testing
@testable import Harmony

/// TODO 7.11 (E2): the energy by hour from the 14-day grid and the answers; an hour without data
/// is a gap (nil), never 0.
@MainActor
struct EnergyRhythmTests {
    private let calendar = StateFixtures.calendar
    private let now = StateFixtures.calendar.date(from: DateComponents(year: 2026, month: 12, day: 1, hour: 10))!

    private func at(daysAgo: Int, hour: Int, minute: Int = 0) -> Date {
        calendar.date(byAdding: .day, value: -daysAgo, to: calendar.startOfDay(for: now))!
            + Double(hour) * 3600 + Double(minute) * 60
    }

    private func answer(daysAgo: Int, hour: Int, energy: Int) -> CheckIn {
        CheckIn(answeredAt: at(daysAgo: daysAgo, hour: hour), channel: .notification, energy: energy,
                usableForLearning: true, dayOfUse: 1)
    }

    @Test func hourWithoutGridPointIsAGapNeverZero() {
        // 16 points at 09:00 at 0.4 and 16 at 15:30 at 0.6, over 8 days.
        let times = (1...8).flatMap { [at(daysAgo: $0, hour: 9), at(daysAgo: $0, hour: 9, minute: 30)] }
            + (1...8).flatMap { [at(daysAgo: $0, hour: 15), at(daysAgo: $0, hour: 15, minute: 30)] }
        let probabilities = Array(repeating: 0.4, count: 16) + Array(repeating: 0.6, count: 16)
        let rhythm = EnergyRhythm.watch(times: times, probabilities: probabilities, calendar: calendar)
        #expect(rhythm.count == 16)
        // Ranks among the 32 points: 16/32 for 0.4, 32/32 for 0.6.
        #expect(rhythm[9 - 8] == 0.5)
        #expect(rhythm[15 - 8] == 1)
        for (index, value) in rhythm.enumerated() where index != 1 && index != 7 {
            #expect(value == nil, "hour \(index + 8)")
        }
    }

    @Test func fewerThanThirtyTwoPointsGiveNoLine() {
        let times = (0..<31).map { at(daysAgo: 1 + $0 / 16, hour: 8 + $0 % 16) }
        let rhythm = EnergyRhythm.watch(times: times, probabilities: Array(repeating: 0.5, count: 31), calendar: calendar)
        #expect(rhythm.count == 16 && rhythm.allSatisfy { $0 == nil })
    }

    @Test func answersAreRankedAmongThoseOfTheFourteenDays() {
        let answers = [
            answer(daysAgo: 1, hour: 9, energy: 2), answer(daysAgo: 2, hour: 9, energy: 0),
            answer(daysAgo: 3, hour: 18, energy: 0), answer(daysAgo: 4, hour: 21, energy: -2),
            // Too old: left out, its hour stays a gap.
            answer(daysAgo: 15, hour: 12, energy: 3),
        ]
        let rhythm = EnergyRhythm.answers(answers, now: now, calendar: calendar)
        // 2 is above 3 answers and equal to 1: (3 + ½) / 4; 0: (1 + 1) / 4; −2: (0 + ½) / 4.
        #expect(rhythm[9 - 8] == (0.875 + 0.5) / 2)
        #expect(rhythm[18 - 8] == 0.5)
        #expect(rhythm[21 - 8] == 0.125)
        #expect(rhythm[12 - 8] == nil)
        #expect(rhythm.compactMap { $0 }.count == 3)
    }

    @Test func theSameAnswerEverywhereSitsAtTheUsual() {
        let answers = (8...23).map { answer(daysAgo: 1, hour: $0, energy: 0) }
        #expect(EnergyRhythm.answers(answers, now: now, calendar: calendar) == Array(repeating: 0.5, count: 16))
        #expect(EnergyRhythm.answers([], now: now, calendar: calendar).allSatisfy { $0 == nil })
    }

    /// The grid of `CurrentState` keeps the time of each point, in the order of its probabilities.
    @Test func demoGridKeepsItsTimes() async throws {
        let now = calendar.date(from: DateComponents(year: 2026, month: 11, day: 18, hour: 16))!
        let provider = try DemoHealthProvider(now: now, calendar: calendar)
        let state = try await CurrentState.compute(provider: provider, estimator: try StateEstimator.bundled(),
                                                   now: now, calendar: calendar)
        #expect(state.gridTimes.count == state.gridProbabilities.count)
        #expect(state.gridTimes.allSatisfy { $0 < now && EnergyRhythm.hours.contains(calendar.component(.hour, from: $0)) })
        let rhythm = EnergyRhythm.watch(times: state.gridTimes, probabilities: state.gridProbabilities, calendar: calendar)
        #expect(rhythm.contains { $0 != nil })
        #expect(rhythm.compactMap { $0 }.allSatisfy { $0 > 0 && $0 <= 1 })
    }
}
