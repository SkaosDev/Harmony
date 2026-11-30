import Charts
import SwiftData
import SwiftUI

/// `V2-Semaine` (6.7 Your week, TODO 7.19 B2, 7.9 M9, 7.11 E2, 7.20 D1), opened from Settings: the
/// last 7 days from the store (`WeekSummary`), how often the estimate matched the answers
/// (`AnswerMatch`) and the energy rhythm of the 14-day grid (`EnergyRhythm`). The design is 1400 pt
/// high: the cards scroll under the title. Everything is computed on the phone; only the summary
/// sentence may be rephrased, by Apple Intelligence on the phone, from counts and situation names.
struct YourWeekView: View {
    @AppStorage(DemoMode.key) private var demoMode = false
    @Environment(\.dismiss) private var dismiss
    @Query private var queues: [QueueRecord]
    @Query private var feedback: [FeedbackEvent]
    @Query private var nights: [NightSummary]
    @Query private var checkIns: [CheckIn]
    /// The summary in other words, when the phone's model gives one that passes the filter.
    @State private var rephrased: String?
    /// The watch line of the energy chart, from the grid of the current state.
    @State private var watchRhythm: [Double?] = EnergyRhythm.hours.map { _ in nil }

    var body: some View {
        let now = Date.now
        let summary = WeekSummary.make(queues: queues, feedback: feedback, nights: nights, now: now)
        VStack(alignment: .leading, spacing: 16) {
            VStack(alignment: .leading, spacing: 8) {
                HStack(spacing: 8) {
                    BackButton { dismiss() }
                    PageTitle(WeekTexts.title)
                }
                Text(WeekTexts.subtitle)
                    .font(Theme.font(size: 13))
                    .designLineHeight(13 * 1.4)
                    .foregroundStyle(Theme.textSecondary)
            }
            // The cards scroll under the title, as the list of Library.
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    VStack(alignment: .leading, spacing: 8) {
                        CardLabel(text: WeekTexts.thisWeek)
                        Headline(text: rephrased ?? summary.sentence)
                    }
                    .card()
                    matches(AnswerMatch.dots(answers: checkIns, now: now))
                    queuesCard(summary)
                    eachDay(summary)
                    sleep(summary)
                    energy(answers: EnergyRhythm.answers(checkIns, now: now))
                    SmallText(text: WeekTexts.footer)
                        .multilineTextAlignment(.center)
                        .frame(maxWidth: .infinity)
                }
                .padding(.bottom, 24)
            }
        }
        .padding(EdgeInsets(top: 56, leading: 16, bottom: 0, trailing: 16))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(Theme.background)
        .ignoresSafeArea(edges: .top)
        .toolbar(.hidden, for: .navigationBar)
        .task(id: summary.prompt) {
            // The fixed sentence first; the rephrased one replaces it only if it passes the filter.
            rephrased = nil
            rephrased = await summary.rephrased(model: ReasonRewriter.phoneModel())
        }
        .task { await computeRhythm() }
    }

    // MARK: What Harmony knows about you (M9)

    private func matches(_ dots: [Bool]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            CardLabel(text: WeekTexts.knows)
            if let sentence = AnswerMatch.sentence(dots) {
                VStack(alignment: .leading, spacing: 8) {
                    Headline(text: sentence)
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 10, maximum: 10), spacing: 6)], alignment: .leading, spacing: 6) {
                        ForEach(dots.indices, id: \.self) { index in
                            if dots[index] {
                                Circle().fill(Theme.accent).frame(width: 10, height: 10)
                            } else {
                                Circle().strokeBorder(Theme.outline, lineWidth: 1.5).frame(width: 10, height: 10)
                            }
                        }
                    }
                    .accessibilityHidden(true)
                    SmallText(text: WeekTexts.dotsCaption)
                }
            } else {
                CardText(text: AnswerMatch.fewText)
            }
        }
        .card()
    }

    // MARK: Queues

    private func queuesCard(_ summary: WeekSummary) -> some View {
        let most = max(summary.queuesBySituation.values.max() ?? 0, 1)
        return VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                CardLabel(text: WeekTexts.queues)
                Spacer(minLength: 0)
                SmallText(text: WeekTexts.queueCount(summary.queueCount))
            }
            VStack(spacing: 8) {
                ForEach(Situation.allCases, id: \.self) { situation in
                    let count = summary.queuesBySituation[situation] ?? 0
                    HStack(spacing: 10) {
                        RoundedRectangle(cornerRadius: 3).fill(situation.color).frame(width: 12, height: 12)
                        Text(situation.title)
                            .font(Theme.font(size: 13, bold: true))
                            .designLineHeight(13 * 1.2)
                            .foregroundStyle(Theme.textPrimary)
                            .lineLimit(1)
                            .frame(width: 84, alignment: .leading)
                        RoundedRectangle(cornerRadius: 4)
                            .fill(Theme.tile)
                            .frame(height: 8)
                            .overlay(alignment: .leading) {
                                GeometryReader { geometry in
                                    RoundedRectangle(cornerRadius: 4)
                                        .fill(situation.color)
                                        .frame(width: geometry.size.width * Double(count) / Double(most))
                                }
                            }
                            .clipShape(RoundedRectangle(cornerRadius: 4))
                        Text("\(count)")
                            .font(Theme.font(size: 13))
                            .designLineHeight(13 * 1.2)
                            .foregroundStyle(Theme.textSecondary)
                            .frame(width: 20, alignment: .trailing)
                    }
                    .frame(height: 24)
                }
            }
        }
        .card()
    }

    // MARK: Each day

    private func eachDay(_ summary: WeekSummary) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            CardLabel(text: WeekTexts.eachDay)
            VStack(alignment: .leading, spacing: 6) {
                ChartHeader(title: WeekTexts.fit, value: WeekTexts.of(summary.fitYes, summary.fitAnswered))
                DayBars(heights: summary.days.map { $0.fitShare.map { $0 * 56 } }, height: 56, color: Theme.accent)
            }
            VStack(alignment: .leading, spacing: 6) {
                ChartHeader(title: WeekTexts.skipped, value: WeekTexts.of(summary.skipped, summary.heard))
                DayBars(heights: summary.days.map { $0.skipShare.map { $0 * 56 } }, height: 56, color: Theme.textSecondary)
                DayLabels(days: summary.days)
            }
            SmallText(text: WeekTexts.noQueue)
        }
        .card()
    }

    // MARK: Sleep

    private func sleep(_ summary: WeekSummary) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                CardLabel(text: WeekTexts.sleep)
                Spacer(minLength: 0)
                SmallText(text: WeekTexts.nightBefore)
            }
            VStack(alignment: .leading, spacing: 6) {
                SmallText(text: WeekTexts.timeAsleep, bold: true)
                // 64 pt for 10 hours, as in the design (7:10 → 46 pt); at most what fits under the label.
                DayBars(heights: summary.days.map { $0.sleepMinutes.map { min($0 / 600 * 64, 62) } }, height: 80,
                        color: Theme.blue, labels: summary.days.map { $0.sleepMinutes.map(Self.duration) })
                DayLabels(days: summary.days)
            }
            VStack(alignment: .leading, spacing: 6) {
                SmallText(text: WeekTexts.wokeUp, bold: true)
                HStack(spacing: 0) {
                    ForEach(summary.days, id: \.date) { day in
                        Group {
                            if let wokeUp = day.wokeUp { WhiteSmall(text: Self.clock(wokeUp)) } else { GapMark() }
                        }
                        .frame(maxWidth: .infinity)
                    }
                }
            }
            SmallText(text: WeekTexts.noWatch)
        }
        .card()
    }

    // MARK: Your energy over the day (E2)

    private func energy(answers: [Double?]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            CardLabel(text: WeekTexts.energy)
            HStack(spacing: 16) {
                HStack(spacing: 6) {
                    RoundedRectangle(cornerRadius: 2).fill(Theme.accent).frame(width: 16, height: 3)
                    SmallText(text: WeekTexts.watch, bold: true)
                }
                HStack(spacing: 6) {
                    Circle().fill(Theme.textPrimary).frame(width: 7, height: 7)
                    SmallText(text: WeekTexts.yourAnswers, bold: true)
                }
            }
            VStack(alignment: .leading, spacing: 4) {
                RhythmChart(watch: watchRhythm, answers: answers)
                    .frame(height: 96)
                    .overlay(alignment: .topLeading) { SmallText(text: CheckInTexts.moreEnergy) }
                    .overlay(alignment: .bottomLeading) { SmallText(text: CheckInTexts.lessEnergy) }
                    .overlay(alignment: .topTrailing) { SmallText(text: CheckInTexts.yourUsual).padding(.top, 34) }
                HourAxis().frame(height: 14)
            }
            SmallText(text: WeekTexts.energyNote)
        }
        .card()
    }

    /// The grid of the current state; without health data, the time-of-day state has no grid and
    /// the watch line stays empty (all gaps).
    private func computeRhythm() async {
        do {
            let state = try await CurrentState.computeOrTimeOnly(provider: DemoMode.healthProvider(demoMode),
                                                                 estimator: StateEstimator.bundled())
            watchRhythm = EnergyRhythm.watch(times: state.gridTimes, probabilities: state.gridProbabilities)
        } catch {
            print("Energy rhythm not computed: \(error)")
        }
    }

    /// "7:10" for 7 h 10 min asleep.
    static func duration(_ minutes: Double) -> String {
        let total = Int(minutes.rounded())
        return "\(total / 60):" + String(format: "%02d", total % 60)
    }

    /// "7:05", local time.
    static func clock(_ date: Date, calendar: Calendar = .current) -> String {
        let parts = calendar.dateComponents([.hour, .minute], from: date)
        return "\(parts.hour!):" + String(format: "%02d", parts.minute!)
    }
}

/// Every text of `V2-Semaine` that is not built from the data, for the forbidden-word test.
enum WeekTexts {
    static let title = "Your week"
    static let subtitle = "The last 7 days with Harmony."
    static let thisWeek = "This week"
    static let knows = "What Harmony knows about you"
    static let dotsCaption = "Your check-ins of the last 14 days, oldest first."
    static let queues = "Queues"
    static let eachDay = "Each day"
    static let fit = "“Yes” to Did it fit?"
    static let skipped = "Songs skipped"
    static let noQueue = "– no queue that day"
    static let sleep = "Sleep"
    static let nightBefore = "The night before each day"
    static let timeAsleep = "Time asleep"
    static let wokeUp = "Woke up"
    static let noWatch = "– no watch data that night"
    static let energy = "Your energy over the day"
    static let watch = "Watch"
    static let yourAnswers = "Your answers"
    static let energyNote = "From the last 14 days. A gap: no data at that hour."
    static let footer = "Everything on this page stays on your iPhone."

    static let all = [title, subtitle, thisWeek, knows, dotsCaption, queues, eachDay, fit, skipped, noQueue, sleep,
                      nightBefore, timeAsleep, wokeUp, noWatch, energy, watch, yourAnswers, energyNote, footer,
                      AnswerMatch.fewText]

    static func queueCount(_ count: Int) -> String { "\(count) this week" }

    /// "11 of 14"; "–" when nothing was answered or heard (unknown, not 0 of 0).
    static func of(_ part: Int, _ total: Int) -> String { total > 0 ? "\(part) of \(total)" : "–" }
}

/// A grey 11 pt bold title and its count at the right, on one baseline.
private struct ChartHeader: View {
    let title: String
    let value: String

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 8) {
            SmallText(text: title, bold: true)
            Spacer(minLength: 0)
            SmallText(text: value)
        }
    }
}

/// One bar per day, 20 pt wide, on a 1 pt `#4D4D4D` base line; "–" for an unknown day. A known 0
/// is a 2 pt stub, as the design's last skip bar. `labels`: white 11 pt text 4 pt above each bar.
private struct DayBars: View {
    let heights: [Double?]
    let height: CGFloat
    let color: Color
    var labels: [String?] = []

    var body: some View {
        VStack(spacing: 0) {
            HStack(alignment: .bottom, spacing: 0) {
                ForEach(heights.indices, id: \.self) { index in
                    Group {
                        if let value = heights[index] {
                            let bar = max(value, 2)
                            VStack(spacing: 4) {
                                if index < labels.count, let label = labels[index] { WhiteSmall(text: label) }
                                UnevenRoundedRectangle(topLeadingRadius: min(3, bar / 2), topTrailingRadius: min(3, bar / 2))
                                    .fill(color)
                                    .frame(width: 20, height: bar)
                            }
                        } else {
                            GapMark()
                        }
                    }
                    .frame(maxWidth: .infinity)
                }
            }
            .frame(height: height, alignment: .bottom)
            Rectangle().fill(Theme.track).frame(height: 1)
        }
        .accessibilityHidden(true)
    }
}

/// "Mon" … "Sun" under the bars, today last.
private struct DayLabels: View {
    let days: [WeekSummary.Day]

    var body: some View {
        HStack(spacing: 0) {
            ForEach(days, id: \.date) { day in
                SmallText(text: WeekSummary.shortWeekdayNames[day.weekday - 1])
                    .frame(maxWidth: .infinity)
            }
        }
    }
}

/// The design's "–" for an unknown value: 13 pt, `#727272`.
private struct GapMark: View {
    var body: some View {
        Text("–").font(Theme.font(size: 13)).designLineHeight(13 * 1.2).foregroundStyle(Theme.outline)
    }
}

/// White 11 pt value (line height 1.2).
private struct WhiteSmall: View {
    let text: String
    var body: some View {
        Text(text).font(Theme.font(size: 11)).designLineHeight(11 * 1.2).foregroundStyle(Theme.textPrimary)
    }
}

/// The energy by hour, 08:00 at 8 pt from the left, 23:00 at 8 pt from the right: the watch line in
/// green, broken where an hour has no data, the answers as white dots, the usual (0.5) dashed.
private struct RhythmChart: View {
    let watch: [Double?]
    let answers: [Double?]

    private struct Point: Identifiable {
        let hour: Int
        let value: Double
        /// Points of one part are drawn as one line; a gap starts a new part.
        let part: Int
        var id: Int { hour }
    }

    private var watchPoints: [Point] {
        var part = 0
        var points: [Point] = []
        for (index, value) in watch.enumerated() {
            guard let value else {
                part += 1
                continue
            }
            points.append(Point(hour: EnergyRhythm.hours[index], value: value, part: part))
        }
        return points
    }

    private var answerPoints: [Point] {
        answers.enumerated().compactMap { index, value in
            value.map { Point(hour: EnergyRhythm.hours[index], value: $0, part: 0) }
        }
    }

    var body: some View {
        let points = watchPoints
        let lonely = Set(Dictionary(grouping: points, by: \.part).filter { $0.value.count == 1 }.keys)
        Chart {
            RuleMark(y: .value("Usual", 0.5))
                .foregroundStyle(Theme.track)
                .lineStyle(StrokeStyle(lineWidth: 1, dash: [3, 3]))
            ForEach(points) { point in
                LineMark(x: .value("Hour", point.hour), y: .value("Energy", point.value), series: .value("Part", point.part))
                    .foregroundStyle(Theme.accent)
                    .lineStyle(StrokeStyle(lineWidth: 2.5, lineCap: .round, lineJoin: .round))
            }
            // An hour alone between two gaps: the round end of the line.
            ForEach(points.filter { lonely.contains($0.part) }) { point in
                PointMark(x: .value("Hour", point.hour), y: .value("Energy", point.value))
                    .symbol { Circle().fill(Theme.accent).frame(width: 2.5, height: 2.5) }
            }
            ForEach(answerPoints) { point in
                PointMark(x: .value("Hour", point.hour), y: .value("Energy", point.value))
                    .symbol { Circle().fill(Theme.textPrimary).frame(width: 6, height: 6) }
            }
        }
        .chartXScale(domain: EnergyRhythm.hours.first!...EnergyRhythm.hours.last!, range: .plotDimension(startPadding: 8, endPadding: 8))
        .chartYScale(domain: 0...1)
        .chartXAxis(.hidden)
        .chartYAxis(.hidden)
        .chartLegend(.hidden)
        .accessibilityHidden(true)
    }
}

/// "8 h", "12 h", "16 h", "20 h", "23 h" under the chart, at the hours' places.
private struct HourAxis: View {
    var body: some View {
        GeometryReader { geometry in
            ForEach([8, 12, 16, 20, 23], id: \.self) { hour in
                SmallText(text: "\(hour) h")
                    .fixedSize()
                    .position(x: 8 + Double(hour - 8) * (geometry.size.width - 16) / 15, y: 7)
            }
        }
    }
}
