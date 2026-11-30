import Charts
import SwiftUI

/// `V2-LectureCourbe` (4.1b, B1, TODO 7.18): the queue's plan under the progress bar. The target
/// energy of each place as a dashed line, the energy of each chosen song as a point: played songs
/// grey, the playing one green, the coming ones outlined. 80 pt high, the first and last places
/// 20 pt from the sides; then the legend.
struct QueueCurveView: View {
    /// Target and song energy of each place, in queue order.
    let points: [(target: Double, energy: Double)]
    /// Place of the playing song.
    let current: Int

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            ZStack(alignment: .topLeading) {
                chart
                VStack(alignment: .leading) {
                    Text("More energy")
                    Spacer(minLength: 0)
                    Text("Less energy")
                }
                .font(Theme.font(size: 11))
                .foregroundStyle(Theme.textSecondary)
            }
            .frame(height: 80)
            legend
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("Queue plan")
        .accessibilityValue("Song \(current + 1) of \(points.count)")
    }

    private var chart: some View {
        Chart {
            ForEach(points.indices, id: \.self) { index in
                LineMark(x: .value("Place", index), y: .value("Plan", points[index].target))
                    .foregroundStyle(Theme.outline)
                    .lineStyle(StrokeStyle(lineWidth: 1.5, lineCap: .round, lineJoin: .round, dash: [4, 3]))
            }
            ForEach(points.indices, id: \.self) { index in
                PointMark(x: .value("Place", index), y: .value("Song", points[index].energy))
                    .symbol { dot(index) }
            }
        }
        .chartXScale(domain: 0...max(points.count - 1, 1), range: .plotDimension(startPadding: 20, endPadding: 20))
        .chartYScale(domain: 0...1, range: .plotDimension(startPadding: 8, endPadding: 8))
        .chartXAxis(.hidden)
        .chartYAxis(.hidden)
        .chartLegend(.hidden)
    }

    /// Played: `#B3B3B3`, radius 4. Playing: `#1ED760`, radius 5.5, a 2 pt ring of the background.
    /// Coming: the background, radius 4, a 1.5 pt white ring.
    @ViewBuilder private func dot(_ index: Int) -> some View {
        if index < current {
            Circle().fill(Theme.textSecondary).frame(width: 8, height: 8)
        } else if index == current {
            Circle().fill(Theme.accent).frame(width: 11, height: 11)
                .overlay(Circle().stroke(Theme.player, lineWidth: 2))
        } else {
            Circle().fill(Theme.player).frame(width: 8, height: 8)
                .overlay(Circle().stroke(Theme.textPrimary, lineWidth: 1.5))
        }
    }

    /// "Plan" (16 pt dashed line), "Songs" (8 pt ring), "Now" (9 pt green dot), 16 pt apart.
    private var legend: some View {
        HStack(spacing: 16) {
            item("Plan") {
                Path { $0.move(to: CGPoint(x: 0, y: 1)); $0.addLine(to: CGPoint(x: 16, y: 1)) }
                    .stroke(Theme.outline, style: StrokeStyle(lineWidth: 2, dash: [4, 3]))
                    .frame(width: 16, height: 2)
            }
            item("Songs") {
                Circle().strokeBorder(Theme.textPrimary, lineWidth: 1.5).frame(width: 8, height: 8)
            }
            item("Now") {
                Circle().fill(Theme.accent).frame(width: 9, height: 9)
            }
        }
    }

    private func item(_ title: String, @ViewBuilder mark: () -> some View) -> some View {
        HStack(spacing: 6) {
            mark()
            Text(title)
                .font(Theme.font(size: 11, bold: true))
                .foregroundStyle(Theme.textSecondary)
        }
    }
}
