import Foundation
import SwiftData
import Testing
@testable import Harmony

/// A model that gives a fixed answer, or fails, and keeps the prompt it got.
private final class WeekStubModel: PhoneTextModel, @unchecked Sendable {
    let answer: String?
    var prompt: String?
    init(answer: String?) { self.answer = answer }
    func respond(instructions: String, prompt: String) async throws -> String {
        self.prompt = prompt
        guard let answer else { throw CancellationError() }
        return answer
    }
}

/// TODO 7.19 (B2): the numbers of "Your week" from the store; unknown days and nights are gaps.
/// TODO 7.20 (D1): its sentence, rephrased on the phone only from counts, names and the trend.
@MainActor
struct WeekSummaryTests {
    private let calendar = StateFixtures.calendar
    private let container: ModelContainer
    private let context: ModelContext
    /// Sunday 29 Nov. 2026, 16:00 in Seoul: the week runs from Monday 23 to today.
    private let now: Date

    init() throws {
        container = try HarmonyStore.container(inMemory: true)
        context = container.mainContext
        now = StateFixtures.calendar.date(from: DateComponents(year: 2026, month: 11, day: 29, hour: 16))!
    }

    private func day(_ daysAgo: Int, hour: Int = 9) -> Date {
        calendar.date(byAdding: .day, value: -daysAgo, to: calendar.startOfDay(for: now))! + Double(hour) * 3600
    }

    /// A queue of `heard` songs, the first `skips` skipped, and its "Did it fit?" answer if any.
    @discardableResult
    private func queue(_ situation: Situation, at date: Date, heard: Int = 5, skips: Int = 0, fits: Bool? = nil) -> QueueRecord {
        let record = QueueRecord(createdAt: date, situation: situation, startEnergy: 0.5, reason: "", items: [])
        context.insert(record)
        for index in 0..<heard {
            context.insert(FeedbackEvent(queueId: record.id, spotifyId: "s\(index)", event: index < skips ? .skip : .finish,
                                         seconds: 10, time: date + Double(index + 1) * 60))
        }
        if let fits {
            context.insert(FeedbackEvent(queueId: record.id, spotifyId: nil, event: fits ? .fitYes : .fitNo, seconds: nil,
                                         time: date + 1200))
        }
        return record
    }

    private func night(_ daysAgo: Int, minutes: Double?, wake: Int? = nil) {
        let date = day(daysAgo, hour: 0)
        context.insert(NightSummary(date: date, sleepMinutes: minutes, sleepEnd: wake.map { date + Double($0) * 60 },
                                    wornFraction: minutes == nil ? 0.1 : 0.9))
    }

    private func summary() throws -> WeekSummary {
        try context.save()
        return try WeekSummary.load(from: context, now: now, calendar: calendar)
    }

    @Test func emptyWeekHasSevenUnknownDays() throws {
        let week = try summary()
        #expect(week.days.count == 7)
        #expect(week.days.map { WeekSummary.shortWeekdayNames[$0.weekday - 1] } == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
        #expect(week.days.last?.date == calendar.startOfDay(for: now))
        #expect(week.days.allSatisfy { $0.queues == 0 && $0.fitShare == nil && $0.skipShare == nil })
        #expect(week.days.allSatisfy { $0.sleepMinutes == nil && $0.wokeUp == nil })
        #expect(week.queueCount == 0 && week.queuesBySituation.isEmpty && week.topSituation == nil && week.trend == nil)
        #expect(week.sentence == "No queue this week.")
        #expect(WeekTexts.of(week.fitYes, week.fitAnswered) == "–")
        #expect(WeekTexts.of(week.skipped, week.heard) == "–")
    }

    @Test func unknownNightsAreGapsNeverZero() throws {
        night(3, minutes: 430, wake: 7 * 60 + 5)
        night(2, minutes: nil)
        // No row at all for the other nights; one before the week.
        night(7, minutes: 480, wake: 8 * 60)
        let week = try summary()
        #expect(week.days.map(\.sleepMinutes) == [nil, nil, nil, 430, nil, nil, nil])
        #expect(week.days[3].wokeUp == day(3, hour: 0) + Double(7 * 60 + 5) * 60)
        #expect(week.days[4].wokeUp == nil)
        #expect(YourWeekView.duration(430) == "7:10")
        #expect(YourWeekView.clock(week.days[3].wokeUp!, calendar: calendar) == "7:05")
    }

    @Test func dayWithoutQueueIsAGap() throws {
        queue(.wakeUp, at: day(6), skips: 1, fits: true)
        // Answered, nothing skipped: a known 0, not a gap.
        queue(.windDown, at: day(4, hour: 22), skips: 0, fits: false)
        // Not answered: the skip share is known, the fit share is not.
        queue(.stress, at: day(3, hour: 14), skips: 2)
        let week = try summary()
        #expect(week.days.map(\.queues) == [1, 0, 1, 1, 0, 0, 0])
        #expect(week.days.map(\.fitShare) == [1, nil, 0, nil, nil, nil, nil])
        #expect(week.days.map(\.skipShare) == [0.2, nil, 0, 0.4, nil, nil, nil])
    }

    @Test func countsComeFromTheQueuesOfTheSevenDays() throws {
        queue(.wakeUp, at: day(0, hour: 8), skips: 1, fits: true)
        queue(.wakeUp, at: day(1, hour: 8), skips: 1, fits: true)
        queue(.stress, at: day(1, hour: 15), heard: 4, skips: 3, fits: false)
        // Before the week, and after now: left out.
        queue(.lowEnergy, at: day(7, hour: 20), skips: 5, fits: false)
        queue(.lowEnergy, at: now + 600, skips: 5, fits: false)
        // A queue answered twice keeps its last answer.
        let changed = queue(.windDown, at: day(2, hour: 22), heard: 0, fits: false)
        context.insert(FeedbackEvent(queueId: changed.id, spotifyId: nil, event: .fitYes, seconds: nil, time: day(2, hour: 23)))
        let week = try summary()
        #expect(week.queuesBySituation == [.wakeUp: 2, .stress: 1, .windDown: 1])
        #expect(week.queueCount == 4)
        #expect(week.fitYes == 3 && week.fitAnswered == 4)
        #expect(week.skipped == 5 && week.heard == 14)
        #expect(WeekTexts.of(week.fitYes, week.fitAnswered) == "3 of 4")
        #expect(week.topSituation == .wakeUp)
    }

    /// The demo week gives the numbers and the sentence of the design.
    @Test func demoWeekGivesTheDesignSentence() throws {
        try DemoMode.seedWeek(in: context, now: now, calendar: calendar)
        let week = try summary()
        #expect(week.queueCount == 14)
        #expect(week.queuesBySituation == [.wakeUp: 5, .stress: 2, .lowEnergy: 3, .windDown: 4])
        #expect(WeekTexts.of(week.fitYes, week.fitAnswered) == "11 of 14")
        #expect(WeekTexts.of(week.skipped, week.heard) == "13 of 70")
        #expect(week.days[2].queues == 0 && week.days[2].skipShare == nil)
        #expect(week.trend == .fewerSkips(after: 3))
        #expect(week.sentence == "14 queues, most of them Wake-up. You skipped fewer songs after Tuesday.")
    }

    @Test func sentenceWithoutATopSituationOrATrend() throws {
        queue(.wakeUp, at: day(5), skips: 1)
        queue(.lowEnergy, at: day(4), skips: 2)
        let tie = try summary()
        #expect(tie.topSituation == nil)
        // Two days with songs: too few for a trend.
        #expect(tie.trend == nil)
        #expect(tie.sentence == "2 queues this week.")
    }

    @Test func oneQueueAndMoreSkipsLater() throws {
        queue(.windDown, at: day(5, hour: 22), skips: 0)
        #expect(try summary().sentence == "1 queue, Wind-down.")
        queue(.windDown, at: day(4, hour: 22), skips: 1)
        queue(.windDown, at: day(2, hour: 22), skips: 3)
        let week = try summary()
        #expect(week.trend == .moreSkips(after: 3))
        #expect(week.sentence == "3 queues, most of them Wind-down. You skipped more songs after Tuesday.")
    }

    /// No text of the screen names an emotion or makes a medical claim (list of TODO 3.7). The
    /// situation name "Stress" is the design's; everything around it is checked.
    @Test func noTextUsesAForbiddenWord() throws {
        func forbidden(_ text: String) -> [String] {
            text.lowercased().split { !$0.isLetter }.map(String.init).filter { word in
                ExplainerTests.forbidden.contains { word.hasPrefix($0) }
            }
        }
        var texts = WeekTexts.all + [WeekTexts.queueCount(14), WeekTexts.of(11, 14)]
        texts += [AnswerMatch.sentence(Array(repeating: true, count: 12))!]
        texts += WeekSummary.weekdayNames + WeekSummary.shortWeekdayNames
        queue(.wakeUp, at: day(6), skips: 3)
        queue(.wakeUp, at: day(5), skips: 1)
        queue(.windDown, at: day(4), skips: 1)
        queue(.lowEnergy, at: day(3), skips: 0)
        texts.append(try summary().sentence)
        queue(.stress, at: day(1), skips: 0)
        queue(.stress, at: day(0, hour: 8), skips: 5)
        queue(.stress, at: day(0, hour: 9), skips: 5)
        let stressWeek = try summary()
        #expect(stressWeek.topSituation == .stress)
        texts.append(stressWeek.sentence.replacingOccurrences(of: Situation.stress.title, with: ""))
        for text in texts {
            #expect(forbidden(text).isEmpty, "\(text)")
        }
    }

    // MARK: D1

    @Test func withoutModelOrWithARefusedAnswerTheFixedSentenceStays() async throws {
        try DemoMode.seedWeek(in: context, now: now, calendar: calendar)
        let week = try summary()
        #expect(await week.rephrased(model: nil) == nil)
        #expect(await week.rephrased(model: WeekStubModel(answer: nil)) == nil)
        // A word of the list, a number not in the facts, a time, a second line, too long.
        #expect(await week.rephrased(model: WeekStubModel(answer: "A calm week to relax.")) == nil)
        #expect(await week.rephrased(model: WeekStubModel(answer: "You slept 7 hours and had 14 queues.")) == nil)
        #expect(await week.rephrased(model: WeekStubModel(answer: "Wake-up led with 5 queues, at 5:05.")) == nil)
        #expect(await week.rephrased(model: WeekStubModel(answer: "Wake-up led.\nFewer skips.")) == nil)
        #expect(await week.rephrased(model: WeekStubModel(answer: String(repeating: "queue ", count: 30))) == nil)
        let design = "A week of mornings: Wake-up led with 5 queues, and you skipped fewer songs as the days went on."
        #expect(await week.rephrased(model: WeekStubModel(answer: " \"\(design)\"\n")) == design)
    }

    @Test func emptyWeekIsNotRephrased() async throws {
        let model = WeekStubModel(answer: "A quiet week.")
        let week = try summary()
        #expect(await week.rephrased(model: model) == nil)
        #expect(model.prompt == nil)
    }

    /// The prompt holds counts, situation names and the trend: no sleep, no time, no health value.
    @Test func promptHoldsNoRawHealthValue() async throws {
        try DemoMode.seedWeek(in: context, now: now, calendar: calendar)
        night(1, minutes: 437, wake: 7 * 60 + 5)
        night(0, minutes: 391, wake: 6 * 60 + 48)
        let week = try summary()
        let model = WeekStubModel(answer: "Wake-up led the week.")
        #expect(await week.rephrased(model: model) == "Wake-up led the week.")
        let prompt = try #require(model.prompt)
        #expect(prompt == week.prompt)
        #expect(prompt == """
            Facts:
            Queues this week: 14.
            Wake-up queues: 5.
            Stress queues: 2.
            Low energy queues: 3.
            Wind-down queues: 4.
            Most queues: Wake-up.
            Fewer songs skipped after Tuesday.
            """)
        let numbers = prompt.split { !$0.isNumber }.compactMap { Int($0) }
        #expect(Set(numbers) == week.promptNumbers)
        #expect(week.promptNumbers == [14, 5, 2, 3, 4])
        for raw in ["437", "391", "7:05", "6:48", "sleep", "heart", "energy:"] {
            #expect(!prompt.lowercased().contains(raw))
        }
    }

    @Test func filterAcceptsOnlyTheGivenNumbersAsWritten() {
        #expect(TextFilter.accepts("Wake-up led with 5 queues.", numbers: [5, 14]))
        #expect(!TextFilter.accepts("Wake-up led with 6 queues.", numbers: [5, 14]))
        #expect(!TextFilter.accepts("Wake-up led with 05 queues.", numbers: [5, 14]))
        #expect(!TextFilter.accepts("Wake-up led with 5 queues.", numbers: []))
    }
}
