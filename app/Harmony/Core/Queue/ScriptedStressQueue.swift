#if DEBUG
import Foundation

/// Debug builds only, for the presentation video: with Debug › Video › "Scripted Stress queue" on,
/// Stress plays these library songs in this order instead of a computed queue. Picked from the
/// library export of 1 Dec 2026 so that their energy follows the Stress plan (0.61 → 0.30) and
/// their positivity stays at 0.5 or more.
enum ScriptedStressQueue {
    /// `UserDefaults` key of the Debug switch.
    static let key = "scriptedStressQueue"

    static var isOn: Bool { UserDefaults.standard.bool(forKey: key) }

    /// Spotify IDs, in queue order (energy and positivity in the export).
    static let spotifyIds = [
        "5Ohxk2dO5COHF1krpoPigN", // Sign of the Times – Harry Styles (0.61, 0.62)
        "5oidljiMjeJTWUGZ4TfFea", // Under Pressure – Queen, David Bowie (0.59, 0.66)
        "16wkWX9XRAlmeKhlApAP1A", // Ma Meilleure Ennemie ft. Coldplay – Stromae, Pomme (0.51, 0.51)
        "74X2u8JMVooG2QbjRxXwR8", // Perfect Night – LE SSERAFIM (0.52, 0.69)
        "4O2vmdmZlmBitzo5adyUrZ", // Fix You – Coldplay (0.33, 0.51)
    ]

    /// The plan of `count` songs, as strategy S1 with five: the first two places at `e0`, then
    /// even steps down to `goal`, the last one at it.
    static func targets(e0: Double, goal: Double, count: Int) -> [Double] {
        let matching = min(2, count - 1)
        let steps = count - matching
        return Array(repeating: e0, count: matching) + (1...steps).map { step in
            let t = Double(step) / Double(steps)
            return e0 * (1 - t) + goal * t
        }
    }
}
#endif
