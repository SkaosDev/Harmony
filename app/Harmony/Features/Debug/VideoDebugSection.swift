#if DEBUG
import SwiftData
import SwiftUI

/// Debug screen, presentation video and class demo: the switch of the scripted Stress queue (`ScriptedStressQueue`)
/// and, for each of its songs, its energy against the plan, or "Missing" when the library lacks it,
/// to check the queue curve before filming.
struct VideoDebugSection: View {
    @AppStorage(ScriptedStressQueue.key) private var isOn = false
    @Query private var tracks: [Track]
    @Query private var scores: [SongScore]

    var body: some View {
        let titles = Dictionary(tracks.map { ($0.spotifyId, $0.title) }, uniquingKeysWith: { first, _ in first })
        let energies = Dictionary(scores.map { ($0.spotifyId, $0.energy) }, uniquingKeysWith: { first, _ in first })
        let plan = Dictionary(ScriptedStressQueue.plan(energies: energies.filter { titles[$0.key] != nil })
            .map { ($0.spotifyId, $0.target) }, uniquingKeysWith: { first, _ in first })
        Section {
            Toggle("Scripted Stress queue", isOn: $isOn)
            ForEach(ScriptedStressQueue.spotifyIds, id: \.self) { id in
                if let title = titles[id], let energy = energies[id], let target = plan[id] {
                    LabeledContent(title, value: "\(energy.formatted(.number.precision(.fractionLength(2)))) / plan \(target.formatted(.number.precision(.fractionLength(2))))")
                } else {
                    LabeledContent(id, value: "Missing")
                }
            }
        } header: {
            Text("Video")
        } footer: {
            Text("\"For you\" is always Stress, and Stress plays these library songs in this order on the Stress plan (energy / plan), never re-picked. A missing song is left out.")
        }
    }
}
#endif
