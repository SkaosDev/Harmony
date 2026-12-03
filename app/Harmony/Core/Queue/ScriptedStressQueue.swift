#if DEBUG
import Foundation

/// Debug builds only, for the presentation video and the class demo: with Debug › Video ›
/// "Scripted Stress queue" on, "For you" is always Stress, and Stress plays these library songs
/// in this order instead of a computed queue, never re-picked after skips. Picked with Clément
/// from the library export of 2 Dec 2026 so that their energy follows the app's own Stress plan
/// (S1 from 0.85 down to 0.30) and the queue goes from K-pop to a calm end.
enum ScriptedStressQueue {
    /// `UserDefaults` key of the Debug switch.
    static let key = "scriptedStressQueue"

    static var isOn: Bool { UserDefaults.standard.bool(forKey: key) }

    /// Spotify IDs, in queue order (energy and positivity in the export).
    static let spotifyIds = [
        "2N9miXnewVmUrgl6JSK1FI", // SPAGHETTI – LE SSERAFIM, j-hope (0.85, 0.71)
        "4Z5KKoBGxpJo8YbDcGQXd5", // Secondhand – Don Toliver, Rema (0.79, 0.60)
        "1iRIdATb1I276VdKK7JVAB", // F.T.S. – JENNIE (0.65, 0.66)
        "6HszFW6X5wM8DKX1SO0LaK", // Flying High – Travis Scott, Toro y Moi (0.48, 0.69)
        "69hA2PT4SxQp4UMulVkwet", // Speed of Sound – Coldplay (0.34, 0.71)
    ]

    /// The script songs that `energies` has, in order, each with the target of its place in the
    /// Stress plan (`QueueTargets.targets`, S1) from the first one's energy. A missing song is
    /// left out; the others keep their place's target.
    static func plan(energies: [String: Double]) -> [(spotifyId: String, target: Double)] {
        guard let e0 = spotifyIds.lazy.compactMap({ energies[$0] }).first else { return [] }
        let targets = QueueTargets.targets(e0: e0, situation: .stress)
        return spotifyIds.enumerated().compactMap { place, id in
            energies[id] != nil && place < targets.count ? (id, targets[place]) : nil
        }
    }
}
#endif
