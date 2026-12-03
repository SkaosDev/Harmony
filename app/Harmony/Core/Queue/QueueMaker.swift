import Foundation
import SwiftData

/// A queue ready to play.
struct PreparedQueue: Equatable {
    let situation: Situation
    /// State the queue starts from, 0…1.
    let e0: Double
    let reason: String
    let entries: [QueueEntry]
    /// Title, artists and cover of each entry, in queue order.
    let songs: [TrackInfo]
    /// Estimate the queue really started from: time only when the watch gave no recent heart rate.
    var stateMode: EstimateMode = .body
    /// How `e0` was chosen, with the common and personal probabilities (TODO 6.11, 6.12).
    var start: QueueStart? = nil
    /// The targets' strategy and the probability it had of being chosen (TODO 6.12).
    var strategy: QueueStrategy = .s1
    var strategyProbability = 1.0
    /// Pleasantness and stress the strategy was chosen from (R1, TODO 7.17), nil when unknown.
    var banditValence: Double? = nil
    var banditStress: Double? = nil
    /// What moved the energy guess (E1, TODO 7.10): "What counts now", opened from the reason.
    var contributions: StateContributions? = nil
    /// The Debug scripted Stress queue (`ScriptedStressQueue`): never re-picked after skips.
    var isScripted = false
}

/// Builds a queue from what is stored on the phone (TODO 3.2–3.8): library songs with a score,
/// earlier queues and feedback, the state, and the MuSe table; records it once it plays.
struct QueueMaker {
    let context: ModelContext
    /// Nil: no MuSe suggestion.
    let catalog: MuseCatalog?
    /// Checks the suggestions (TODO 3.6).
    let music: any MusicProvider
    var calendar: Calendar = .current
    var mode: PersonalMode = .current
    #if DEBUG
    /// Debug › Video, for the presentation video: Stress plays `ScriptedStressQueue`.
    var scriptsStress = false
    #endif

    /// The queue for a situation, from the library (at most two MuSe suggestions).
    func prepare(_ situation: Situation, state: CurrentState) async throws -> PreparedQueue {
        #if DEBUG
        if situation == .stress, scriptsStress, let scripted = try scriptedStress(state: state) { return scripted }
        #endif
        let tracks = try context.fetch(FetchDescriptor<Track>())
        let scores = Dictionary(try context.fetch(FetchDescriptor<SongScore>()).map { ($0.spotifyId, $0) },
                                uniquingKeysWith: { first, _ in first })
        var library: [QueueCandidate] = []
        var genres = Set<String>()
        for track in tracks {
            guard let score = scores[track.spotifyId] else { continue }
            library.append(QueueCandidate(spotifyId: track.spotifyId, title: track.title, artists: track.artists,
                                          energy: score.energy, positivity: score.positivity, origin: score.origin))
            if score.origin == .muse,
               let genre = catalog?.genre(spotifyId: track.spotifyId, title: track.title, artists: track.artists) {
                genres.insert(genre)
            }
        }
        let suggestions = catalog.map {
            MuseSuggestions(catalog: $0, artistKeys: Set(tracks.map { SongKey.artist($0.artists.first ?? "") }), genres: genres)
        }
        return try await prepare(situation, state: state, library: library, suggestions: suggestions,
                                 maxSuggestions: QueueBuilder.maxSuggestions, tracks: tracks)
    }

    /// "Use suggested tracks" on the empty Home: MuSe songs only, each one checked, when the
    /// library has no score yet.
    func prepareMuseOnly(_ situation: Situation, state: CurrentState) async throws -> PreparedQueue {
        let suggestions = catalog.map { MuseSuggestions(catalog: $0, artistKeys: [], genres: [], anySong: true) }
        return try await prepare(situation, state: state, library: [], suggestions: suggestions,
                                 maxSuggestions: .max, tracks: [])
    }

    /// Stores the queue once it plays (`QueueRecord`, TODO 1.11), with the estimate it really
    /// used (TODO 4.4) and the design v2 log (TODO 6.12).
    @discardableResult
    func record(_ queue: PreparedQueue, id: UUID = UUID(), at date: Date = .now) throws -> QueueRecord {
        let items = queue.entries.enumerated().map { position, entry in
            QueueItem(position: position, spotifyId: entry.song.spotifyId, targetEnergy: entry.target,
                      isSuggestion: entry.song.isSuggestion)
        }
        let record = QueueRecord(id: id, createdAt: date, situation: queue.situation, startEnergy: queue.e0,
                                 stateMode: queue.stateMode, strategy: queue.strategy,
                                 strategyProbability: queue.strategyProbability, e0Source: queue.start?.e0Source,
                                 pCommon: queue.start?.pCommon, pPersonal: queue.start?.pPersonal, v0: queue.start?.v0,
                                 banditValence: queue.banditValence, banditStress: queue.banditStress,
                                 reason: queue.reason, items: items)
        context.insert(record)
        try context.save()
        return record
    }

    /// A2 (TODO 7.14): the queue with its songs from `position` on picked again for targets that
    /// start from `start` (`QueueTargets.adjusted`): library songs only, none of a queue of the
    /// last 3 days (this one included). Nil when the targets do not change or no song is left.
    func adjusted(_ queue: PreparedQueue, from position: Int, start: Double, now: Date) async throws -> PreparedQueue? {
        let old = queue.entries.map(\.target)
        let targets = QueueTargets.adjusted(old, from: position, start: start, e0: queue.e0, situation: queue.situation)
        guard zip(old, targets).contains(where: { abs($0 - $1) > 1e-9 }) else { return nil }
        let tracks = try context.fetch(FetchDescriptor<Track>())
        let scores = Dictionary(try context.fetch(FetchDescriptor<SongScore>()).map { ($0.spotifyId, $0) },
                                uniquingKeysWith: { first, _ in first })
        let library = tracks.compactMap { track in
            scores[track.spotifyId].map {
                QueueCandidate(spotifyId: track.spotifyId, title: track.title, artists: track.artists,
                               energy: $0.energy, positivity: $0.positivity, origin: $0.origin)
            }
        }
        let kept = Array(queue.entries[..<position])
        let added = await QueueBuilder.build(
            situation: queue.situation, e0: queue.e0, v0: queue.start?.v0, library: library,
            exclusions: try QueueHistory.exclusions(for: queue.situation, now: now, in: context), suggestions: nil,
            preference: try SongPreference.load(for: queue.situation, now: now, in: context),
            targets: targets, from: position, queued: kept.map(\.song)) { _ in nil }
        guard !added.isEmpty else { return nil }
        let byId = Dictionary(tracks.map { ($0.spotifyId, $0) }, uniquingKeysWith: { first, _ in first })
        let songs = added.map { entry in
            byId[entry.song.spotifyId].map {
                TrackInfo(spotifyId: $0.spotifyId, title: $0.title, artists: $0.artists, coverURL: $0.coverURL)
            } ?? TrackInfo(spotifyId: entry.song.spotifyId, title: entry.song.title, artists: entry.song.artists, coverURL: nil)
        }
        return PreparedQueue(situation: queue.situation, e0: queue.e0, reason: queue.reason, entries: kept + added,
                             songs: Array(queue.songs[..<position]) + songs, stateMode: queue.stateMode, start: queue.start,
                             strategy: queue.strategy, strategyProbability: queue.strategyProbability,
                             banditValence: queue.banditValence, banditStress: queue.banditStress,
                             contributions: queue.contributions)
    }

    /// Notes the adjustment in the stored queue (TODO 7.14): its items from `position` on become
    /// the adjusted songs, with `adjustedAt` and `adjustedFrom`.
    func recordAdjustment(_ queue: PreparedQueue, id: UUID, from position: Int, at date: Date) throws {
        guard let record = try context.fetch(FetchDescriptor<QueueRecord>(predicate: #Predicate { $0.id == id })).first
        else { return }
        let replaced = record.items.filter { $0.position >= position }
        record.items.removeAll { $0.position >= position }
        for item in replaced { context.delete(item) }
        for (offset, entry) in queue.entries.enumerated() where offset >= position {
            record.items.append(QueueItem(position: offset, spotifyId: entry.song.spotifyId, targetEnergy: entry.target,
                                          isSuggestion: entry.song.isSuggestion))
        }
        record.adjustedAt = date
        record.adjustedFrom = position
        try context.save()
    }

    private func prepare(_ situation: Situation, state: CurrentState, library: [QueueCandidate],
                         suggestions: SuggestionSource?, maxSuggestions: Int, tracks: [Track]) async throws -> PreparedQueue {
        let start = try QueueStart.make(state: state, context: context, mode: mode)
        let e0 = start.e0
        // Shadow mode (the pilot): always S1, so the pilot's queues stay comparable (design v2 §4.6).
        // The context is logged in both modes, so shadow queues count once the mode is active.
        let valence = start.v0 ?? state.valenceRank
        let stress = start.s0 ?? state.stressRank
        var rng = SystemRandomNumberGenerator()
        let choice = mode == .active
            ? try QueueBandit.choose(for: situation, context: QueueBandit.context(e0: e0, valence: valence, stress: stress),
                                     since: CheckInRecorder(context: context).resetAt, in: context, using: &rng)
            : QueueBandit.Choice(strategy: .s1, probability: 1)
        let exclusions = try QueueHistory.exclusions(for: situation, now: state.date, in: context)
        // Like the personal layer, what was learned per song only acts in active mode (TODO 7.13).
        let preference = mode == .active ? try SongPreference.load(for: situation, now: state.date, in: context) : .none
        let music = music
        let entries = await QueueBuilder.build(situation: situation, e0: e0, v0: start.v0, strategy: choice.strategy, library: library, exclusions: exclusions,
                                               suggestions: suggestions, maxSuggestions: maxSuggestions,
                                               preference: preference) {
            await SuggestionCheck.verify($0, using: music)
        }
        let context = Explainer.Context(date: state.date, mode: state.estimate.mode,
                                        zSleep: state.features["z_sleep_min"] ?? nil,
                                        zHeartRate: state.features["z_hr_30"] ?? nil,
                                        zHRV: try hrvZ(now: state.date), energyOffset: start.energyOffset)
        let byId = Dictionary(tracks.map { ($0.spotifyId, $0) }, uniquingKeysWith: { first, _ in first })
        let songs = entries.map { entry in
            entry.info ?? byId[entry.song.spotifyId].map {
                TrackInfo(spotifyId: $0.spotifyId, title: $0.title, artists: $0.artists, coverURL: $0.coverURL)
            } ?? TrackInfo(spotifyId: entry.song.spotifyId, title: entry.song.title, artists: entry.song.artists, coverURL: nil)
        }
        return PreparedQueue(situation: situation, e0: e0,
                             reason: Explainer.reason(situation: situation, e0: e0, context: context, calendar: calendar),
                             entries: entries, songs: songs, stateMode: state.estimate.mode, start: start,
                             strategy: choice.strategy, strategyProbability: choice.probability,
                             banditValence: valence, banditStress: stress,
                             contributions: StateContributions.forQueue(state: state, offset: start.energyOffset))
    }

    #if DEBUG
    /// The songs of `ScriptedStressQueue` that the library has with a score, in their order (the
    /// others are left out), on the Stress plan from the first one's energy, so the curve starts
    /// where the music starts; the reason is written as for any queue. Nil when the library has
    /// none of them (Demo mode's songs): Stress is then computed as usual.
    private func scriptedStress(state: CurrentState) throws -> PreparedQueue? {
        let tracks = Dictionary(try context.fetch(FetchDescriptor<Track>()).map { ($0.spotifyId, $0) },
                                uniquingKeysWith: { first, _ in first })
        let scores = Dictionary(try context.fetch(FetchDescriptor<SongScore>()).map { ($0.spotifyId, $0) },
                                uniquingKeysWith: { first, _ in first })
        let energies = scores.filter { tracks[$0.key] != nil }.mapValues(\.energy)
        let found = ScriptedStressQueue.plan(energies: energies).compactMap { place in
            tracks[place.spotifyId].flatMap { track in
                scores[place.spotifyId].map { (track: track, score: $0, target: place.target) }
            }
        }
        guard let e0 = found.first?.score.energy else { return nil }
        let start = try QueueStart.make(state: state, context: context, mode: mode)
        let entries = found.map { song in
            QueueEntry(song: QueueCandidate(spotifyId: song.track.spotifyId, title: song.track.title,
                                            artists: song.track.artists, energy: song.score.energy,
                                            positivity: song.score.positivity, origin: song.score.origin),
                       target: song.target, info: nil)
        }
        let explained = Explainer.Context(date: state.date, mode: state.estimate.mode,
                                          zSleep: state.features["z_sleep_min"] ?? nil,
                                          zHeartRate: state.features["z_hr_30"] ?? nil,
                                          zHRV: try hrvZ(now: state.date), energyOffset: start.energyOffset)
        return PreparedQueue(situation: .stress, e0: e0,
                             reason: Explainer.reason(situation: .stress, e0: e0, context: explained, calendar: calendar),
                             entries: entries,
                             songs: found.map { TrackInfo(spotifyId: $0.track.spotifyId, title: $0.track.title,
                                                          artists: $0.track.artists, coverURL: $0.track.coverURL) },
                             stateMode: state.estimate.mode,
                             contributions: StateContributions.forQueue(state: state, offset: start.energyOffset),
                             isScripted: true)
    }
    #endif

    /// The HRV of the last hours against the person's usual (`Explainer.hrvZ`).
    private func hrvZ(now: Date) throws -> Double? {
        let since = now - Double(BaselineCalculator.referenceDays + 1) * 86400
        let hours = try context.fetch(FetchDescriptor<HourSummary>(predicate: #Predicate { $0.hourStart >= since }))
        return Explainer.hrvZ(hours: hours.compactMap { hour in hour.sdnnHRV.map { (hour.hourStart, $0) } },
                              now: now, calendar: calendar)
    }
}
