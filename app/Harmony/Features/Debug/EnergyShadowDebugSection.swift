#if DEBUG
import SwiftData
import SwiftUI

/// Debug screen, M8 shadow (TODO 7.8, PROJECT.md §6.9): the energy model fine-tuned on the phone by
/// Core ML on the labelled answers (`EnergyShadow`), next to the probabilities the app uses. Never
/// used by the app; the last run stays until "Reset what Harmony learned" or "Delete everything".
struct EnergyShadowDebugSection: View {
    @AppStorage(DemoMode.key) private var demoMode = false
    @Environment(\.modelContext) private var context
    @State private var run = EnergyShadow.lastRun()
    @State private var duration: String?
    @State private var isWorking = false
    @State private var message: String?

    var body: some View {
        Section {
            Button("Train now") { train() }
            if let run {
                LabeledContent("Last run", value: run.date.formatted(date: .abbreviated, time: .shortened))
                LabeledContent("Answers used", value: "\(run.answers) (\(run.rows) rows)")
                LabeledContent("p shadow (Core ML)", value: format(run.shadow))
                LabeledContent("p personal (b_E)", value: format(run.personal))
                LabeledContent("p common", value: format(run.common))
                if let duration {
                    Text("Trained in \(duration).").font(.caption)
                }
            }
            if isWorking {
                ProgressView()
            }
            if let message {
                Text(message).foregroundStyle(.red)
            }
        } header: {
            Text("On-device model (M8, shadow)")
        } footer: {
            Text("Core ML (MLUpdateTask) fine-tunes a copy of the energy model on the labelled answers of the last 14 days. Shown here only: the app never uses it.")
        }
        .disabled(isWorking)
    }

    private func train() {
        isWorking = true
        message = nil
        Task {
            do {
                let clock = ContinuousClock()
                let start = clock.now
                let provider = try DemoMode.healthProvider(demoMode)
                let state = try await CurrentState.compute(provider: provider, estimator: try StateEstimator.bundled())
                run = try await EnergyShadow.run(state: state, provider: provider, context: context)
                duration = (clock.now - start).formatted(.units(allowed: [.seconds], fractionalPart: .show(length: 2)))
            } catch {
                message = "\(error)"
            }
            isWorking = false
        }
    }

    private func format(_ value: Double) -> String {
        value.formatted(.number.precision(.fractionLength(3)))
    }
}
#endif
