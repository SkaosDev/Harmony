#if DEBUG
import SwiftData
import SwiftUI

/// Debug screen, presentation video: the switch of the scripted Stress queue (`ScriptedStressQueue`)
/// and, for each of its songs, its energy against the plan, or "Missing" when the library lacks it,
/// to check the queue curve before filming.
struct VideoDebugSection: View {
    @AppStorage(ScriptedStressQueue.key) private var isOn = false
    @Query private var tracks: [Track]
    @Query private var scores: [SongScore]

    var body: some View {
        let titles = Dictionary(tracks.map { ($0.spotifyId, $0.title) }, uniquingKeysWith: { first, _ in first })
        let energies = Dictionary(scores.map { ($0.spotifyId, $0.energy) }, uniquingKeysWith: { first, _ in first })
        let found = ScriptedStressQueue.spotifyIds.filter { titles[$0] != nil && energies[$0] != nil }
        let plan = found.first.flatMap { energies[$0] }.map {
            Dictionary(uniqueKeysWithValues: zip(found, ScriptedStressQueue.targets(e0: $0, goal: Situation.stress.goal,
                                                                                    count: found.count)))
        } ?? [:]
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
            Text("Stress plays these library songs in this order (energy / plan). A missing song is left out.")
        }
    }
}
#endif
