import Foundation

/// "Your energy over the day" in "Your week" (TODO 7.11, E2): for each hour from 08:00 to 23:00,
/// the mean personal rank of the watch's grid points of the last 14 days in that hour (the grid of
/// `PersonalRank`, every 30 min, 08:00–23:30), and the mean rank of the answers given in that hour.
/// 0.5 is the person's usual. An hour without data is nil, a gap in the chart, never 0.
enum EnergyRhythm {
    /// The hours of the chart: those of the reference grid.
    static let hours = Array(8...23)

    /// One value per hour of `hours`: the mean, over the grid points of that hour, of their rank
    /// among all the grid points (`PersonalRank.e0`). All nil below 32 points, where `e0` is not a
    /// rank, or when the times do not go with the probabilities.
    static func watch(times: [Date], probabilities: [Double], calendar: Calendar = .current) -> [Double?] {
        guard probabilities.count >= PersonalRank.minimumRows, times.count == probabilities.count else {
            return hours.map { _ in nil }
        }
        let ranks = zip(times, probabilities).map {
            (hour: calendar.component(.hour, from: $0), rank: PersonalRank.e0(probability: $1, grid: probabilities))
        }
        return hours.map { hour in mean(ranks.filter { $0.hour == hour }.map(\.rank)) }
    }

    /// One value per hour of `hours`: the mean, over the answers of [now − 14 days, now] given in
    /// that hour, of their rank among all those answers. Equal answers count half, so a person who
    /// always gives the same answer sits at the usual, 0.5.
    static func answers(_ answers: [CheckIn], now: Date, calendar: Calendar = .current) -> [Double?] {
        let recent = answers.filter { now - PersonalLayer.window <= $0.answeredAt && $0.answeredAt <= now }
        let values = recent.map(\.energy)
        let ranks = recent.map { answer in
            let below = values.filter { $0 < answer.energy }.count
            let equal = values.filter { $0 == answer.energy }.count
            return (hour: calendar.component(.hour, from: answer.answeredAt),
                    rank: (Double(below) + Double(equal) / 2) / Double(values.count))
        }
        return hours.map { hour in mean(ranks.filter { $0.hour == hour }.map(\.rank)) }
    }

    private static func mean(_ values: [Double]) -> Double? {
        values.isEmpty ? nil : values.reduce(0, +) / Double(values.count)
    }
}
