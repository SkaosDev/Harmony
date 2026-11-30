import Foundation
import SwiftData

/// Chooses the targets' strategy of a queue in active mode (TODO 6.12b, design v2 §4.6; R1, TODO
/// 7.17): linear Thompson sampling on the rewards of the person's earlier queues of the same
/// situation, given the context the queue starts from, mixed with a uniform draw so each strategy
/// keeps a probability of at least 0.15. The state is the queue history itself: deleting the data,
/// or "Reset what Harmony learned", starts it again. Same model as `LinearThompson` in
/// `ml/phase7_bandit.py`.
nonisolated enum QueueBandit {
    /// Share of uniform draws: 0.45 / 3 = 0.15 per strategy at least.
    static let uniformShare = 0.45
    static let likeBonus = 0.2
    /// Monte-Carlo draws for the logged probability of the chosen strategy.
    static let draws = 2000
    /// Noise variance of the reward around its linear fit (`NOISE_SD` = 0.1 in the simulation).
    static let noiseVariance = 0.01

    struct Choice: Equatable {
        let strategy: QueueStrategy
        /// The probability it had of being chosen.
        let probability: Double
    }

    /// What a strategy is chosen from: [1, e0, pleasantness, stress], each 0…1. An unknown value
    /// is the middle of its scale, 0.5, never 0.
    static func context(e0: Double, valence: Double?, stress: Double?) -> [Double] {
        [1, e0, valence ?? 0.5, stress ?? 0.5]
    }

    /// Bayesian linear regression of r on the context, prior N(0, I): precision
    /// A = I + Σ x xᵀ / σ², target Σ r x / σ²; the mean is A⁻¹ · target, the covariance A⁻¹.
    struct Posterior: Equatable {
        var precision: [[Double]] = (0..<4).map { i in (0..<4).map { $0 == i ? 1 : 0 } }
        var target = [Double](repeating: 0, count: 4)

        mutating func add(_ x: [Double], reward: Double) {
            for i in 0..<4 {
                for j in 0..<4 { precision[i][j] += x[i] * x[j] / QueueBandit.noiseVariance }
                target[i] += reward * x[i] / QueueBandit.noiseVariance
            }
        }

        var mean: [Double] {
            let lower = QueueBandit.cholesky(precision)
            return QueueBandit.solveUpper(lower, QueueBandit.solveLower(lower, target))
        }
    }

    /// r ∈ [0, 1] of a queue: "Did it fit?" Yes 1, Nope 0; without an answer, 1 − share of skips
    /// among the songs skipped or finished; +0.2 per like, at most 1. Nil when the queue has
    /// neither an answer nor a skipped or finished song: nothing to learn.
    static func reward(_ events: [FeedbackType]) -> Double? {
        let likes = Double(events.filter { $0 == .like }.count)
        let decided = events.filter { $0 == .skip || $0 == .finish }
        let base: Double
        if let fit = events.last(where: { $0 == .fitYes || $0 == .fitNo }) {
            base = fit == .fitYes ? 1 : 0
        } else if !decided.isEmpty {
            base = 1 - Double(decided.filter { $0 == .skip }.count) / Double(decided.count)
        } else {
            return nil
        }
        return min(1, base + likeBonus * likes)
    }

    /// One posterior per strategy from its rewarded queues and their contexts.
    static func posteriors(_ history: [(strategy: QueueStrategy, context: [Double], reward: Double)])
        -> [QueueStrategy: Posterior] {
        var posteriors = Dictionary(uniqueKeysWithValues: QueueStrategy.allCases.map { ($0, Posterior()) })
        for item in history { posteriors[item.strategy]!.add(item.context, reward: item.reward) }
        return posteriors
    }

    /// The uniform draw with probability 0.45, else the strategy whose drawn coefficients give the
    /// highest value at `context`; its probability is 0.15 + 0.55 × its Thompson share, estimated
    /// over 2000 draws.
    static func choose(_ posteriors: [QueueStrategy: Posterior], context: [Double],
                       using rng: inout some RandomNumberGenerator) -> Choice {
        let arms = QueueStrategy.allCases
        let fitted = arms.map { arm in
            let lower = cholesky(posteriors[arm]!.precision)
            return (arm: arm, mean: solveUpper(lower, solveLower(lower, posteriors[arm]!.target)), lower: lower)
        }
        let strategy = Double.random(in: 0..<1, using: &rng) < uniformShare
            ? arms.randomElement(using: &rng)!
            : thompson(fitted, context: context, using: &rng)
        var wins = 0
        for _ in 0..<draws where thompson(fitted, context: context, using: &rng) == strategy {
            wins += 1
        }
        let share = Double(wins) / Double(draws)
        return Choice(strategy: strategy,
                      probability: uniformShare / Double(arms.count) + (1 - uniformShare) * share)
    }

    /// The choice for a queue of `situation` starting from `context`, from the queues recorded
    /// since `since` (the last "Reset what Harmony learned"). A queue recorded before R1 has no
    /// logged pleasantness or stress: its `v0` if any, else 0.5.
    @MainActor
    static func choose(for situation: Situation, context: [Double], since: Date?, in modelContext: ModelContext,
                       using rng: inout some RandomNumberGenerator) throws -> Choice {
        let start = since ?? .distantPast
        let queues = try modelContext.fetch(FetchDescriptor<QueueRecord>(predicate: #Predicate { $0.createdAt >= start }))
            .filter { $0.situation == situation && $0.strategy != nil }
        let ids = Set(queues.map(\.id))
        let events = try modelContext.fetch(FetchDescriptor<FeedbackEvent>(predicate: #Predicate { $0.time >= start }))
            .filter { ids.contains($0.queueId) }
        let byQueue = Dictionary(grouping: events, by: \.queueId)
        let history = queues.compactMap { queue -> (strategy: QueueStrategy, context: [Double], reward: Double)? in
            let sorted = (byQueue[queue.id] ?? []).sorted { $0.time < $1.time }.map(\.event)
            let x = Self.context(e0: queue.startEnergy, valence: queue.banditValence ?? queue.v0, stress: queue.banditStress)
            return reward(sorted).map { (queue.strategy!, x, $0) }
        }
        return choose(posteriors(history), context: context, using: &rng)
    }

    /// The strategy with the highest value at `context` for coefficients drawn from N(mean, A⁻¹):
    /// mean + L⁻ᵀ z with A = L Lᵀ and z standard normal.
    private static func thompson(_ fitted: [(arm: QueueStrategy, mean: [Double], lower: [[Double]])],
                                 context: [Double], using rng: inout some RandomNumberGenerator) -> QueueStrategy {
        var best = fitted[0].arm
        var bestValue = -Double.infinity
        for item in fitted {
            var z = [Double](repeating: 0, count: 4)
            for i in 0..<4 { z[i] = normal(using: &rng) }
            let noise = solveUpper(item.lower, z)
            let value = (0..<4).reduce(0) { $0 + (item.mean[$1] + noise[$1]) * context[$1] }
            if value > bestValue {
                best = item.arm
                bestValue = value
            }
        }
        return best
    }

    /// A = L Lᵀ for a symmetric positive definite 4 × 4 matrix (A ⪰ I here).
    private static func cholesky(_ a: [[Double]]) -> [[Double]] {
        var l = [[Double]](repeating: [Double](repeating: 0, count: 4), count: 4)
        for i in 0..<4 {
            for j in 0...i {
                let sum = (0..<j).reduce(a[i][j]) { $0 - l[i][$1] * l[j][$1] }
                l[i][j] = i == j ? sum.squareRoot() : sum / l[j][j]
            }
        }
        return l
    }

    /// y with L y = b.
    private static func solveLower(_ l: [[Double]], _ b: [Double]) -> [Double] {
        var y = [Double](repeating: 0, count: 4)
        for i in 0..<4 { y[i] = (0..<i).reduce(b[i]) { $0 - l[i][$1] * y[$1] } / l[i][i] }
        return y
    }

    /// x with Lᵀ x = y.
    private static func solveUpper(_ l: [[Double]], _ y: [Double]) -> [Double] {
        var x = [Double](repeating: 0, count: 4)
        for i in (0..<4).reversed() { x[i] = (i + 1..<4).reduce(y[i]) { $0 - l[$1][i] * x[$1] } / l[i][i] }
        return x
    }

    /// Box–Muller.
    private static func normal(using rng: inout some RandomNumberGenerator) -> Double {
        let u = Double.random(in: Double.leastNonzeroMagnitude..<1, using: &rng)
        let v = Double.random(in: 0..<1, using: &rng)
        return (-2 * log(u)).squareRoot() * cos(2 * .pi * v)
    }
}
