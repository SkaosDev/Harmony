import Foundation
import SwiftData

/// The numbers of "Your week" (TODO 7.19, B2, `docs/design/V2-Semaine.dc.html`): the last 7 days,
/// today last, from the store only. Unknown is not zero: a day without a queue has no "Did it fit?"
/// share and no skip share, and an unknown night has no sleep (nil, drawn "–").
struct WeekSummary: Equatable {
    struct Day: Equatable {
        /// Start of the day, local time.
        let date: Date
        /// `Calendar` weekday, 1 = Sunday.
        let weekday: Int
        let queues: Int
        /// "Yes" answers to "Did it fit?" and queues answered, among the day's queues.
        let fitYes: Int
        let fitAnswered: Int
        /// Songs skipped, and songs skipped or played to the end, in the day's queues.
        let skipped: Int
        let heard: Int
        /// The night before the day (`NightSummary.date` is the wake-up day); nil when unknown.
        let sleepMinutes: Double?
        let wokeUp: Date?

        /// Nil without an answered queue: a gap, never 0.
        var fitShare: Double? { fitAnswered > 0 ? Double(fitYes) / Double(fitAnswered) : nil }
        /// Nil without a song skipped or heard to the end: a gap, never 0.
        var skipShare: Double? { heard > 0 ? Double(skipped) / Double(heard) : nil }
    }

    /// The skips went down (up) after a day: that day had the highest (lowest) skip share, and the
    /// two or more later days with songs all had less (more). `Calendar` weekday, 1 = Sunday.
    enum Trend: Equatable {
        case fewerSkips(after: Int)
        case moreSkips(after: Int)
    }

    static let dayCount = 7
    static let weekdayNames = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    static let shortWeekdayNames = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

    let days: [Day]
    /// Queues of the 7 days by situation; a situation without a queue is absent.
    let queuesBySituation: [Situation: Int]
    let trend: Trend?

    var queueCount: Int { days.reduce(0) { $0 + $1.queues } }
    var fitYes: Int { days.reduce(0) { $0 + $1.fitYes } }
    var fitAnswered: Int { days.reduce(0) { $0 + $1.fitAnswered } }
    var skipped: Int { days.reduce(0) { $0 + $1.skipped } }
    var heard: Int { days.reduce(0) { $0 + $1.heard } }

    /// The situation with the most queues; nil without queues or on a tie.
    var topSituation: Situation? {
        guard let most = queuesBySituation.values.max(),
              queuesBySituation.values.filter({ $0 == most }).count == 1 else { return nil }
        return queuesBySituation.first { $0.value == most }?.key
    }

    static func load(from context: ModelContext, now: Date = .now, calendar: Calendar = .current) throws -> WeekSummary {
        make(queues: try context.fetch(FetchDescriptor<QueueRecord>()),
             feedback: try context.fetch(FetchDescriptor<FeedbackEvent>()),
             nights: try context.fetch(FetchDescriptor<NightSummary>()), now: now, calendar: calendar)
    }

    /// The 7 days ending today. A queue counts on the day it started, with all its feedback.
    static func make(queues: [QueueRecord], feedback: [FeedbackEvent], nights: [NightSummary], now: Date,
                     calendar: Calendar = .current) -> WeekSummary {
        let today = calendar.startOfDay(for: now)
        let starts = (0..<dayCount).reversed().map { calendar.date(byAdding: .day, value: -$0, to: today)! }
        let recent = queues.filter { starts[0] <= $0.createdAt && $0.createdAt <= now }
        let events = Dictionary(grouping: feedback, by: \.queueId)
        let nightByDay = Dictionary(nights.map { (calendar.startOfDay(for: $0.date), $0) }, uniquingKeysWith: { first, _ in first })
        let days = starts.map { start in
            let dayQueues = recent.filter { calendar.isDate($0.createdAt, inSameDayAs: start) }
            var fitYes = 0, fitAnswered = 0, skipped = 0, heard = 0
            for queue in dayQueues {
                let queueEvents = (events[queue.id] ?? []).sorted { $0.time < $1.time }
                if let fit = queueEvents.last(where: { $0.event == .fitYes || $0.event == .fitNo }) {
                    fitAnswered += 1
                    if fit.event == .fitYes { fitYes += 1 }
                }
                skipped += queueEvents.filter { $0.event == .skip }.count
                heard += queueEvents.filter { $0.event == .skip || $0.event == .finish }.count
            }
            let night = nightByDay[start]
            return Day(date: start, weekday: calendar.component(.weekday, from: start), queues: dayQueues.count,
                       fitYes: fitYes, fitAnswered: fitAnswered, skipped: skipped, heard: heard,
                       sleepMinutes: night?.sleepMinutes, wokeUp: night?.sleepEnd)
        }
        return WeekSummary(days: days, queuesBySituation: Dictionary(grouping: recent, by: \.situation).mapValues(\.count),
                           trend: trend(days))
    }

    static func trend(_ days: [Day]) -> Trend? {
        let known = days.compactMap { day in day.skipShare.map { (weekday: day.weekday, share: $0) } }
        guard let highest = known.map(\.share).max(), let lowest = known.map(\.share).min() else { return nil }
        let top = known.firstIndex { $0.share == highest }!
        if known.count - top > 2, known[(top + 1)...].allSatisfy({ $0.share < highest }) {
            return .fewerSkips(after: known[top].weekday)
        }
        let bottom = known.firstIndex { $0.share == lowest }!
        if known.count - bottom > 2, known[(bottom + 1)...].allSatisfy({ $0.share > lowest }) {
            return .moreSkips(after: known[bottom].weekday)
        }
        return nil
    }

    // MARK: "This week"

    /// The fixed sentence of "This week", made of the facts above only.
    var sentence: String {
        let count = queueCount
        guard count > 0 else { return "No queue this week." }
        var text = count == 1 ? "1 queue" : "\(count) queues"
        if let top = topSituation {
            text += count == 1 ? ", \(top.title)." : ", most of them \(top.title)."
        } else {
            text += " this week."
        }
        switch trend {
        case .fewerSkips(let weekday)?: text += " You skipped fewer songs after \(Self.weekdayNames[weekday - 1])."
        case .moreSkips(let weekday)?: text += " You skipped more songs after \(Self.weekdayNames[weekday - 1])."
        case nil: break
        }
        return text
    }

    // MARK: Apple Intelligence (TODO 7.20, D1)

    static let instructions = """
        You write one short sentence that sums up a listener's week of music queues from the facts \
        given. Keep to these facts and add none. Answer with one plain English sentence of at most 25 \
        words, friendly and simple. Never name a feeling, never give advice about health, and use no \
        number other than the counts given.
        """

    /// The facts of the fixed sentence and the queues of each situation: counts, situation names
    /// and the skip trend, never a health value.
    var prompt: String {
        var facts = ["Queues this week: \(queueCount)."]
        for situation in Situation.allCases {
            if let count = queuesBySituation[situation] { facts.append("\(situation.title) queues: \(count).") }
        }
        if let top = topSituation { facts.append("Most queues: \(top.title).") }
        switch trend {
        case .fewerSkips(let weekday)?: facts.append("Fewer songs skipped after \(Self.weekdayNames[weekday - 1]).")
        case .moreSkips(let weekday)?: facts.append("More songs skipped after \(Self.weekdayNames[weekday - 1]).")
        case nil: break
        }
        return "Facts:\n" + facts.joined(separator: "\n")
    }

    /// The numbers the prompt gives, the only ones the answer may use.
    var promptNumbers: Set<Int> { Set([queueCount] + queuesBySituation.values) }

    /// The summary in other words by the phone's model, or nil (no model, no queue, failure, or an
    /// answer refused by `TextFilter`): the fixed sentence then stays.
    func rephrased(model: (any PhoneTextModel)?) async -> String? {
        guard queueCount > 0 else { return nil }
        return await ReasonRewriter.answer(instructions: Self.instructions, prompt: prompt, model: model,
                                           numbers: promptNumbers)
    }
}
