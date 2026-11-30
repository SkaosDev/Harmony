import Charts
import SwiftUI

/// `V2-CeQuiCompte` (4.6, E1, TODO 7.10): what moved the energy guess of the queue, one bar per
/// group of inputs around "Your usual", green towards more energy, blue towards less. A direction
/// and a relative size only, never a health value. Opened from the player's reason.
struct WhatCountsView: View {
    let contributions: StateContributions
    let onBack: () -> Void

    /// Width of the label column and of the bars, from the design (100 + 8 + 218 = 326).
    private static let labelWidth: CGFloat = 100
    private static let chartWidth: CGFloat = 218

    var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            VStack(alignment: .leading, spacing: 8) {
                HStack(spacing: 8) {
                    BackButton(action: onBack)
                    PageTitle("What counts now")
                }
                Text("What moves Harmony’s energy guess for this queue.")
                    .font(Theme.font(size: 13))
                    .designLineHeight(13 * 1.4)
                    .foregroundStyle(Theme.textSecondary)
            }
            card
            Text("A longer bar counts more. The bars show a direction only, never your heart rate, steps or sleep.")
                .font(Theme.font(size: 13))
                .designLineHeight(13 * 1.4)
                .foregroundStyle(Theme.textSecondary)
            Spacer(minLength: 0)
            PillButton("Back to player", style: .outline, action: onBack)
        }
        .padding(EdgeInsets(top: 56, leading: 16, bottom: 24, trailing: 16))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(Theme.background)
        .ignoresSafeArea()
    }

    private var card: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Right now")
                .font(Theme.font(size: 12, bold: true))
                .designLineHeight(12 * 1.2)
                .foregroundStyle(Theme.textSecondary)
            Text(contributions.headline)
                .font(Theme.font(size: 13, bold: true))
                .designLineHeight(13 * 1.4)
                .foregroundStyle(Theme.textPrimary)
            VStack(alignment: .leading, spacing: 4) {
                axis
                ForEach(StateContributions.Group.allCases, id: \.self) { group in
                    row(group)
                }
            }
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Theme.card, in: RoundedRectangle(cornerRadius: 8))
    }

    /// "Less energy", "Your usual" over the middle line, "More energy".
    private var axis: some View {
        HStack(spacing: 8) {
            Color.clear.frame(width: Self.labelWidth, height: 14)
            ZStack {
                Text("Less energy").frame(maxWidth: .infinity, alignment: .leading)
                Text("Your usual").fixedSize()
                Text("More energy").frame(maxWidth: .infinity, alignment: .trailing)
            }
            .font(Theme.font(size: 11))
            .foregroundStyle(Theme.textSecondary)
            .frame(width: Self.chartWidth, height: 14)
        }
        .accessibilityHidden(true)
    }

    private func row(_ group: StateContributions.Group) -> some View {
        let isShown = contributions.shown.contains(group)
        let share = contributions.share(group)
        return HStack(spacing: 8) {
            Text(group.title)
                .font(Theme.font(size: 13, bold: true))
                .foregroundStyle(Theme.textPrimary)
                .frame(width: Self.labelWidth, alignment: .leading)
            if isShown {
                bar(share, group: group)
            } else {
                Text("Not used: no recent watch data")
                    .font(Theme.font(size: 11))
                    .foregroundStyle(Theme.textSecondary)
                    .frame(width: Self.chartWidth)
            }
        }
        .frame(height: 32)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(group.title)
        .accessibilityValue(!isShown ? "Not used" : share > 0 ? "More energy" : share < 0 ? "Less energy" : "Your usual")
    }

    /// The middle line (`#4D4D4D`, 1 pt) and a 12 pt bar from it, corner radius 3.
    private func bar(_ share: Double, group: StateContributions.Group) -> some View {
        Chart {
            RuleMark(x: .value("Your usual", 0))
                .foregroundStyle(Theme.track)
                .lineStyle(StrokeStyle(lineWidth: 1))
            if share != 0 {
                BarMark(xStart: .value("From", min(0, share)), xEnd: .value("To", max(0, share)),
                        y: .value("Group", group.title), height: .fixed(12))
                    .foregroundStyle(share > 0 ? Theme.accent : Theme.blue)
                    .cornerRadius(3)
            }
        }
        .chartXScale(domain: -1...1, range: .plotDimension(padding: 0))
        .chartXAxis(.hidden)
        .chartYAxis(.hidden)
        .chartLegend(.hidden)
        .frame(width: Self.chartWidth, height: 32)
    }
}
