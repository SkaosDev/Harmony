import CoreML
import Foundation
import SwiftData

/// TODO 7.8 (M8, Phase 7 spec §3, PROJECT.md §6.9): the energy LR v3 fine-tuned on the phone by
/// Core ML (`MLUpdateTask`) on the labelled energy answers of the last 14 days. SHADOW ONLY: it runs
/// from the Debug button, its result is logged and shown in Debug, and only Debug reads it: never
/// the estimate, the suggestion or the queues (its simulation lost to the offset b_E in 5/5 folds).
///
/// The update of `ml/phase7_sgd.py`, variant (b): Core ML cannot learn the bias of a dense layer
/// alone, so bias and weights move. Same answers and labels as `PersonalLayer`; each answer's 17
/// features rebuilt at its time from the watch data and given with the shift to its stored logit
/// (so it starts from the app's own logit, the time model's when there was no heart rate); 20
/// full-batch gradient steps of 0.05 on the log-loss; the forgetting exp(−age / 2 days) as repeated
/// rows, since Core ML has no sample weights. Every run starts again from the shipped
/// `EnergyShadowModel.mlmodel` (`ml/phase7_coreml.py`), as the simulation refits from the LR at each
/// answer, so no model is saved; only the last result is kept, removed by "Reset what Harmony
/// learned" and "Delete everything".
enum EnergyShadow {
    /// The last run, for Debug.
    struct Run: Codable, Equatable {
        let date: Date
        /// The answers that entered the update, and their rows once repeated.
        let answers: Int
        let rows: Int
        /// P(energy high) at `date`: the updated Core ML model, the common model and the personal
        /// layer σ(z + b_E) (the app's `e0` from 5 labelled answers, `QueueStart`).
        let shadow: Double
        let common: Double
        let personal: Double
    }

    /// One input of the model: the 17 LR inputs (imputed, standardized) and the shift to the app's
    /// logit; for training, the label and the number of copies.
    nonisolated struct Row: Sendable, Equatable {
        let features: [Double]
        let logitShift: Double
        var label = false
        var copies = 1
    }

    nonisolated struct MissingOutput: Error {}

    static let lastRunKey = "personal.energyShadow"
    /// Copies of an answer of forgetting weight 1: weight w gives round(1000·w) rows, so the mean
    /// loss of the batch is the weighted mean of the simulation up to the rounding (< 1e-3 on the
    /// probability on synthetic answers); the oldest answer of the window (w = e^−7) keeps one row.
    static let copiesAtWeightOne = 1000.0

    static func lastRun(_ defaults: UserDefaults = .standard) -> Run? {
        defaults.data(forKey: lastRunKey).flatMap { try? JSONDecoder().decode(Run.self, from: $0) }
    }

    /// Fine-tunes a copy of the shipped model on the answers before `state.date`, then gives its
    /// probability at `state.date`; keeps and logs the result. Never changes the stored answers.
    @discardableResult
    static func run(state: CurrentState, provider: any HealthProvider, context: ModelContext,
                    defaults: UserDefaults = .standard, calendar: Calendar = .current,
                    bundle: Bundle = .main) async throws -> Run {
        let now = state.date
        let params = try ModelParams.bundled(bundle).energy
        let rows = try await rows(before: now, context: context, provider: provider, calendar: calendar, params: params)
        let shadow = try await probability(after: rows, at: try row(state.features, z: PersonalLayer.logit(state.estimate.value),
                                                                        params: params), modelAt: try modelURL(bundle))
        let personal = try CheckInRecorder(context: context, defaults: defaults, calendar: calendar)
            .personal(at: now, common: state.estimate)
        let run = Run(date: now, answers: rows.count, rows: rows.reduce(0) { $0 + $1.copies }, shadow: shadow,
                      common: state.estimate.value, personal: personal.energy.probability)
        defaults.set(try JSONEncoder().encode(run), forKey: lastRunKey)
        print("M8 shadow (not used): \(run.answers) answers, \(run.rows) rows, p shadow \(run.shadow), "
              + "p personal \(run.personal), p common \(run.common)")
        return run
    }

    static func modelURL(_ bundle: Bundle = .main) throws -> URL {
        guard let url = bundle.url(forResource: "EnergyShadowModel", withExtension: "mlmodelc") else {
            throw CocoaError(.fileNoSuchFile)
        }
        return url
    }

    /// The training rows at `now`: the usable labelled energy answers of [now − 14 days, now), as
    /// `PersonalLayer` takes them, each repeated by its forgetting weight exp(−age / 2 days).
    static func rows(before now: Date, context: ModelContext, provider: any HealthProvider, calendar: Calendar,
                     params: LogisticParams) async throws -> [Row] {
        let answers = try context.fetch(FetchDescriptor<CheckIn>(predicate: #Predicate { $0.answeredAt < now }))
        let used = CheckInRecorder.energyObservations(answers).filter {
            $0.usable && $0.label != nil && now - PersonalLayer.window <= $0.answeredAt
        }
        let features = try await features(at: used.map(\.answeredAt), provider: provider, calendar: calendar)
        return try zip(used, features).map { answer, features in
            var row = try Self.row(features, z: answer.z, params: params)
            row.label = answer.label!
            let ageDays = now.timeIntervalSince(answer.answeredAt) / 86400
            row.copies = Int((copiesAtWeightOne * exp(-ageDays / PersonalLayer.decayDays)).rounded())
            return row
        }
    }

    /// The model input of a moment: its features as the LR sees them (unknown = training median,
    /// never 0) and `z` − the LR logit, so that the untrained model gives σ(z).
    static func row(_ features: [String: Double?], z: Double, params: LogisticParams) throws -> Row {
        let values = try FeatureBuilder.row(features, order: params.features)
        let inputs = values.indices.map { ((values[$0] ?? params.medians[$0]) - params.means[$0]) / params.scales[$0] }
        let logit = zip(params.coefficients, inputs).reduce(params.intercept) { $0 + $1.0 * $1.1 }
        return Row(features: inputs, logitShift: z - logit)
    }

    /// The 17 features at each instant, as `CurrentState.compute` builds them at its `now` (without
    /// the rank grid), from one read of the watch data.
    static func features(at times: [Date], provider: any HealthProvider,
                         calendar: Calendar) async throws -> [[String: Double?]] {
        guard let first = times.min() else { return [] }
        let firstDay = calendar.date(byAdding: .day, value: -BaselineCalculator.referenceDays, to: calendar.startOfDay(for: first))!
        let since = HealthSummaries.nightWindow(wakeDay: firstDay, calendar: calendar).start
        let allHeartRate = try await provider.samples(.heartRate, since: since)
        let allSteps = try await provider.samples(.steps, since: since)
        let sleep = try await provider.samples(.sleep, since: since)
        return times.map { t in
            let heartRate = allHeartRate.filter { $0.start <= t }
            let today = calendar.startOfDay(for: t)
            let nights = (0...BaselineCalculator.referenceDays).compactMap {
                HealthSummaries.night(wakeDay: calendar.date(byAdding: .day, value: -$0, to: today)!, heartRate: heartRate,
                                      sleep: sleep, now: t, calendar: calendar)
            }
            let series = WatchSeries(heartRate: heartRate, steps: allSteps.filter { $0.start <= t })
            return FeatureBuilder.features(at: t, series: series, nights: nights, calendar: calendar)
        }
    }

    /// P(energy high) of `now` after `MLUpdateTask` on `rows` (the shipped model when there is none),
    /// off the main thread. Mini-batch = every row: one step per epoch, as in the simulation.
    @concurrent
    nonisolated static func probability(after rows: [Row], at now: Row, modelAt url: URL) async throws -> Double {
        let configuration = MLModelConfiguration()
        configuration.computeUnits = .cpuOnly
        let count = rows.reduce(0) { $0 + $1.copies }
        guard count > 0 else {
            return try probability(MLModel(contentsOf: url, configuration: configuration), now)
        }
        configuration.parameters = [.miniBatchSize: Int64(count)]
        let examples = try rows.flatMap { row in Array(repeating: try provider(row, training: true), count: row.copies) }
        return try await withCheckedThrowingContinuation { continuation in
            do {
                let task = try MLUpdateTask(forModelAt: url, trainingData: MLArrayBatchProvider(array: examples),
                                            configuration: configuration) { @Sendable context in
                    if let error = context.task.error {
                        continuation.resume(throwing: error)
                    } else {
                        continuation.resume(with: Result { try probability(context.model, now) })
                    }
                }
                task.resume()
            } catch {
                continuation.resume(throwing: error)
            }
        }
    }

    nonisolated private static func probability(_ model: MLModel, _ row: Row) throws -> Double {
        let output = try model.prediction(from: provider(row, training: false))
        guard let probabilities = output.featureValue(for: "probabilities")?.multiArrayValue else { throw MissingOutput() }
        return probabilities[1].doubleValue
    }

    /// The model's inputs, with the target class (`probabilities_true`) for training.
    nonisolated private static func provider(_ row: Row, training: Bool) throws -> MLFeatureProvider {
        var values = ["features": MLFeatureValue(multiArray: try array(row.features)),
                      "logitShift": MLFeatureValue(multiArray: try array([row.logitShift]))]
        if training {
            let target = try MLMultiArray(shape: [1], dataType: .int32)
            target[0] = row.label ? 1 : 0
            values["probabilities_true"] = MLFeatureValue(multiArray: target)
        }
        return try MLDictionaryFeatureProvider(dictionary: values)
    }

    nonisolated private static func array(_ values: [Double]) throws -> MLMultiArray {
        let array = try MLMultiArray(shape: [NSNumber(value: values.count)], dataType: .double)
        for (index, value) in values.enumerated() {
            array[index] = NSNumber(value: value)
        }
        return array
    }
}
