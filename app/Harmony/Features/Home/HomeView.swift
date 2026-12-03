import SwiftData
import SwiftUI

/// Home tab (TODO 3.17): the four situations, the suggested one marked "For you"
/// (`docs/design/V2-Accueil.dc.html`), or "Nothing to play yet" while no song has a score
/// (`V2-AccueilVide.dc.html`). One tap on a situation starts its queue (NFR5: ≤ 2 taps). In
/// active mode only, the optional "Energy right now?" row comes above them (`V2-AccueilEnergie`,
/// TODO 6.9); the pilot's Home stays `V2-Accueil`.
struct HomeView: View {
    @AppStorage(DemoMode.key) private var demoMode = false
    #if DEBUG
    /// Debug › Video (class demo): "For you" is always Stress.
    @AppStorage(ScriptedStressQueue.key) private var scriptsStress = false
    #endif
    @Environment(\.modelContext) private var context
    @Environment(PlayerController.self) private var player
    @Environment(LibrarySync.self) private var library
    @Query private var scores: [SongScore]
    @Query(sort: \CheckIn.answeredAt, order: .reverse) private var checkIns: [CheckIn]
    @State private var asksEnergy = false
    @State private var state: CurrentState?
    /// The start (`e0`, `v0`) of a queue started now, for the suggestion (TODO 6.11, 6.18).
    @State private var queueStart: QueueStart?
    @State private var problem: String?
    /// Why "Retry the import" failed (TODO 3.22).
    @State private var importProblem: String?

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            if scores.isEmpty { empty } else { situations }
        }
        .padding(EdgeInsets(top: 56, leading: 16, bottom: 0, trailing: 16))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(Theme.background)
        .ignoresSafeArea(edges: .top)
        .task { await computeState() }
        .sheet(isPresented: $asksEnergy) {
            CheckInSheet(last: checkIns.first?.energy) { energy, pleasantness, stress in
                Task { await saveCheckIn(energy: energy, pleasantness: pleasantness, stress: stress) }
            }
        }
        .alert("Can't start the queue", isPresented: .constant(problem != nil)) {
            Button("OK") { problem = nil }
        } message: {
            Text(problem ?? "")
        }
        .alert("The import did not finish", isPresented: .constant(importProblem != nil)) {
            Button("OK") { importProblem = nil }
        } message: {
            Text(importProblem ?? "")
        }
    }

    // MARK: V2-Accueil

    /// The title, then the grid 20 pt below. The design centres the grid in the free space;
    /// Clément asked for it at the top (23 Nov.).
    private var situations: some View {
        VStack(alignment: .leading, spacing: 20) {
            VStack(alignment: .leading, spacing: 16) {
                header
                Text("What’s your moment?")
                    .font(Theme.font(size: 36, bold: true))
                    .tracking(-1.2)
                    .designLineHeight(36 * 1.08)
                    .foregroundStyle(Theme.textPrimary)
            }
            if PersonalMode.current == .active {
                EnergyRow { asksEnergy = true }
            }
            VStack(alignment: .leading, spacing: 12) {
                Text("Pick a situation")
                    .font(Theme.font(size: 12, bold: true))
                    .designLineHeight(12 * 1.2)
                    .foregroundStyle(Theme.textSecondary)
                LazyVGrid(columns: [GridItem(.flexible(), spacing: 12), GridItem(.flexible(), spacing: 12)], spacing: 12) {
                    ForEach(Situation.allCases, id: \.self) { situation in
                        SituationTile(situation: situation, isSuggested: situation == suggestion) {
                            Task { await start(situation) }
                        }
                    }
                }
            }
        }
    }

    // MARK: V2-AccueilVide

    private var empty: some View {
        VStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 20) {
                header
                VStack(spacing: 16) {
                    NoMusicIcon()
                        .stroke(Theme.textSecondary, style: StrokeIcon.style(2, size: 56))
                        .frame(width: 56, height: 56)
                    Text("Nothing to play yet")
                        .font(Theme.font(size: 26, bold: true))
                        .tracking(-0.6)
                        .designLineHeight(26 * 1.15)
                        .foregroundStyle(Theme.textPrimary)
                    Text("Your songs have no scores yet.")
                        .font(Theme.font(size: 16))
                        .designLineHeight(16 * 1.4)
                        .foregroundStyle(Theme.textSecondary)
                }
                .multilineTextAlignment(.center)
                .frame(maxWidth: .infinity)
                .padding(.top, 60)
            }
            Spacer(minLength: 20)
            VStack(spacing: 12) {
                PillButton("Retry the import") { Task { await retryImport() } }
                PillButton("Use suggested tracks", style: .outline) {
                    Task { await start(suggestion ?? queueStart.map { SituationSuggester.fallback(energy: $0.e0) } ?? .lowEnergy,
                                       museOnly: true) }
                }
            }
            .padding(.bottom, 12)
        }
    }

    /// "Harmony" and the watch badge: up to date when the estimate uses the watch (heart rate in
    /// the last 30 minutes), else "Watch not synced". The badge is centred on the capitals of
    /// "Harmony", as in the design (iOS sets the text lower than CSS in its 27 pt line).
    private var header: some View {
        HStack(spacing: 12) {
            Text("Harmony")
                .font(Theme.font(size: 27, bold: true))
                .tracking(-1)
                .designLineHeight(27)
                .foregroundStyle(Theme.textPrimary)
                .alignmentGuide(VerticalAlignment.center) {
                    $0[.firstTextBaseline] - (UIFont(name: "HelveticaNeue-Bold", size: 27)?.capHeight ?? 19) / 2
                }
            Spacer(minLength: 0)
            if state?.estimate.mode == .body {
                Badge("Watch up to date", background: Theme.accent, foreground: .black)
            } else {
                Badge("Watch not synced", background: Situation.lowEnergy.color)
            }
        }
    }

    // MARK: Logic

    /// The situation of `SituationSuggester` (TODO 3.8, 6.18), from the detected state: the energy
    /// and pleasantness the queue would start from (the valence rank without answers) and the stress
    /// from the answers (TODO 7.2), else the stress rank.
    private var suggestion: Situation? {
        #if DEBUG
        if scriptsStress { return .stress }
        #endif
        guard let state, let queueStart else { return nil }
        return SituationSuggester.suggestion(hoursSinceWake: state.features["hours_since_wake"] ?? nil,
                                             energy: queueStart.e0, pleasantness: queueStart.v0 ?? state.valenceRank,
                                             stress: queueStart.s0 ?? state.stressRank, energyIsConfident: queueStart.isConfident)
    }

    private func computeState() async {
        do {
            let state = try await CurrentState.computeOrTimeOnly(provider: DemoMode.healthProvider(demoMode), estimator: StateEstimator.bundled())
            self.state = state
            queueStart = try QueueStart.make(state: state, context: context)
        } catch {
            print("State not computed: \(error)")
        }
    }

    /// The state is computed again at each tap: Home can stay open for hours (heart rate and time
    /// of day). Without recent heart rate the queue starts from the time of day only (TODO 2.21).
    private func start(_ situation: Situation, museOnly: Bool = false) async {
        let tap = ContinuousClock.now
        do {
            await computeState()
            guard let state else { throw CocoaError(.featureUnsupported) }
            let music = try DemoMode.musicProvider(demoMode)
            var maker = QueueMaker(context: context, catalog: try? MuseCatalog.bundled(), music: music)
            #if DEBUG
            maker.scriptsStress = ScriptedStressQueue.isOn
            #endif
            let queue = museOnly ? try await maker.prepareMuseOnly(situation, state: state)
                                 : try await maker.prepare(situation, state: state)
            guard !queue.entries.isEmpty else {
                problem = "No song fits this moment yet."
                return
            }
            // `play` shows the queue before its first wait (TODO 3.21).
            player.queueDelay = ContinuousClock.now - tap
            print("Queue on screen \(player.queueDelay!) after the tap on \(situation.rawValue), estimate \(queue.stateMode.rawValue), e0 from \(queue.start?.e0Source.rawValue ?? "-")")
            await player.play(queue, playback: DemoMode.playback(demoMode), music: music, context: context)
        } catch {
            problem = UserMessage.text(for: error)
        }
    }

    /// The answer before the music: stored at once, completed with the state at its time, and the
    /// suggestion follows it.
    private func saveCheckIn(energy: Int, pleasantness: Int?, stress: Int?) async {
        do {
            try CheckInRecorder(context: context).record(energy: energy, pleasantness: pleasantness, stress: stress,
                                                         channel: .sheet, at: .now, common: nil)
            try await CheckInNotifications.shared.complete(context: context)
            if let state { queueStart = try QueueStart.make(state: state, context: context) }
        } catch {
            print("Check-in not stored: \(error)")
        }
    }

    private func retryImport() async {
        guard let music = try? DemoMode.musicProvider(demoMode) else { return }
        await library.run(music: music, scorer: DemoMode.scorer(demoMode), context: context)
        importProblem = library.problem
    }
}

/// A situation tile of `V2-Accueil`: 150 pt high, radius 8, 12 pt padding, title 19 pt 800, the
/// "For you" badge at the bottom left, and the situation's shape in black at 35 %, 84 pt, turned
/// 25°, 14 pt past the right edge and 10 pt past the bottom.
private struct SituationTile: View {
    let situation: Situation
    let isSuggested: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            ZStack(alignment: .topLeading) {
                situation.shape
                    .fill(.black)
                    .frame(width: 84, height: 84)
                    .rotationEffect(.degrees(25))
                    .opacity(0.35)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing)
                    .offset(x: 14, y: 10)
                Text(situation.title)
                    .font(Theme.font(size: 19, bold: true))
                    .tracking(-0.4)
                    .designLineHeight(19 * 1.1)
                    .foregroundStyle(Theme.textPrimary)
                    .frame(maxWidth: 100, alignment: .leading)
                    .padding(12)
                if isSuggested {
                    Badge("For you")
                        .padding(12)
                        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
                }
            }
            .frame(height: 150)
            .frame(maxWidth: .infinity)
            .background(situation.color)
            .clipShape(RoundedRectangle(cornerRadius: 8))
            .contentShape(RoundedRectangle(cornerRadius: 8))
        }
        .buttonStyle(.plain)
    }
}

extension Situation {
    /// The names of the design.
    var title: String {
        switch self {
        case .wakeUp: "Wake-up"
        case .stress: "Stress"
        case .lowEnergy: "Low energy"
        case .windDown: "Wind-down"
        }
    }

    /// Colours of the design.
    var color: Color {
        switch self {
        case .wakeUp: Theme.wakeUp
        case .stress: Theme.stress
        case .lowEnergy: Color(hex: 0xE13300)
        case .windDown: Color(hex: 0x477D95)
        }
    }

    /// Shapes of the tiles, in the design's 100 × 100 box.
    var shape: AnyShape {
        switch self {
        case .wakeUp: AnyShape(BoxPolygon(points: [(50, 8), (94, 88), (6, 88)]))
        case .stress: AnyShape(BoxPolygon(points: [(14, 14), (86, 14), (86, 86), (14, 86)]))
        case .lowEnergy: AnyShape(BoxPolygon(points: [(50, 4), (60, 32), (90, 30), (66, 48), (76, 76), (50, 60),
                                                      (24, 76), (34, 48), (10, 30), (40, 32)]))
        case .windDown: AnyShape(Circle().inset(by: 10))
        }
    }
}

/// A closed polygon in a 100 × 100 box.
private nonisolated struct BoxPolygon: Shape {
    let points: [(CGFloat, CGFloat)]

    func path(in rect: CGRect) -> Path {
        let scale = min(rect.width, rect.height) / 100
        var path = Path()
        path.addLines(points.map { CGPoint(x: rect.minX + $0.0 * scale, y: rect.minY + $0.1 * scale) })
        path.closeSubpath()
        return path
    }
}

/// `V2-AccueilVide`'s icon: a note crossed out (`M9 18V5l11-2v13`, circles at 6,18 and 17,16 of
/// radius 3, `M2 2l20 20`), in a 24 × 24 box.
private nonisolated struct NoMusicIcon: Shape {
    func path(in rect: CGRect) -> Path {
        let scale = min(rect.width, rect.height) / 24
        func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: rect.minX + x * scale, y: rect.minY + y * scale) }
        var path = Path()
        path.addLines([point(9, 18), point(9, 5), point(20, 3), point(20, 16)])
        path.addEllipse(in: CGRect(x: rect.minX + 3 * scale, y: rect.minY + 15 * scale, width: 6 * scale, height: 6 * scale))
        path.addEllipse(in: CGRect(x: rect.minX + 14 * scale, y: rect.minY + 13 * scale, width: 6 * scale, height: 6 * scale))
        path.addLines([point(2, 2), point(22, 22)])
        return path
    }
}
