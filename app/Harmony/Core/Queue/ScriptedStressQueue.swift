#if DEBUG
import Foundation

/// Debug builds only, for the presentation video: with Debug › Video › "Scripted Stress queue" on,
/// Stress plays these library songs in this order instead of a computed queue. Picked from the
/// library export of 1 Dec 2026 so that their energy follows the Stress plan (0.99 → 0.30) and
/// their positivity stays at 0.5 or more. Three songs, so the video stays short.
enum ScriptedStressQueue {
    /// `UserDefaults` key of the Debug switch.
    static let key = "scriptedStressQueue"

    static var isOn: Bool { UserDefaults.standard.bool(forKey: key) }

    /// Spotify IDs, in queue order (energy and positivity in the export).
    static let spotifyIds = [
        "4HeCFqiB1rBqGqvE10rF1a", // Side To Side – Ariana Grande, Nicki Minaj (0.99, 0.91)
        "2WBL9IOMvkG1D2auywV5Og", // DIFFERENT – LE SSERAFIM (0.60, 0.67)
        "4O2vmdmZlmBitzo5adyUrZ", // Fix You – Coldplay (0.33, 0.51)
    ]

    /// The plan of `count` songs, as strategy S1: the first place at `e0`, then even steps down to
    /// `goal`, the last one at it.
    static func targets(e0: Double, goal: Double, count: Int) -> [Double] {
        [e0] + (0..<max(count - 1, 0)).map { step in
            let t = Double(step + 1) / Double(count - 1)
            return e0 * (1 - t) + goal * t
        }
    }
}
#endif
