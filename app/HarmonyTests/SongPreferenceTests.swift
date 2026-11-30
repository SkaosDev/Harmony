import Foundation
import SwiftData
import Testing
@testable import Harmony

/// TODO 7.13 (A1): what the user did with a song in a situation moves it in the queue.
@MainActor
struct SongPreferenceTests {
    private let now = Date(timeIntervalSince1970: 1_796_000_000)

    private func pick(_ songs: [QueueCandidate], _ preference: SongPreference) -> String? {
        TrackPicker.pick(target: 0.5, situation: .wakeUp, from: songs, usedIds: [], artistsInQueue: [],
                         preference: preference)?.spotifyId
    }

    @Test func aLikedSongPassesAheadOfAnEqualOne() {
        // Equal costs: without the like, the smaller ID wins.
        let songs = [candidate("a", energy: 0.5), candidate("b", energy: 0.5)]
        #expect(pick(songs, .none) == "a")
        let liked = SongPreference.make(events: [("b", .like, now - 3600)], now: now)
        #expect(pick(songs, liked) == "b")
    }

    @Test func aRecentSkipPushesASongBack() {
        // "a" is exact, "b" 0.1 away: a skip of "a" an hour ago (+0.15) puts "b" first.
        let songs = [candidate("a", energy: 0.5), candidate("b", energy: 0.6)]
        #expect(pick(songs, .none) == "a")
        #expect(pick(songs, SongPreference.make(events: [("a", .skip, now - 3600)], now: now)) == "b")
    }

    @Test func theEffectFades() {
        let fresh = SongPreference.make(events: [("a", .skip, now)], now: now).adjustment("a")
        let old = SongPreference.make(events: [("a", .skip, now - 14 * 86400)], now: now).adjustment("a")
        #expect(abs(fresh - 0.15) < 1e-12 && abs(old - 0.15 * exp(-1)) < 1e-12)
        // Two months later the skip is forgotten: "a" is first again.
        let songs = [candidate("a", energy: 0.5), candidate("b", energy: 0.6)]
        #expect(pick(songs, SongPreference.make(events: [("a", .skip, now - 60 * 86400)], now: now)) == "a")
    }

    @Test func theTotalStaysWithinBoundsAndFitAnswersDoNotCount() {
        let likes = (0..<10).map { (spotifyId: "a", event: FeedbackType.like, time: now - Double($0) * 60) }
        #expect(SongPreference.make(events: likes, now: now).adjustment("a") == -0.3)
        let skips = (0..<10).map { _ in (spotifyId: "a", event: FeedbackType.skip, time: now) }
        #expect(SongPreference.make(events: skips, now: now).adjustment("a") == 0.3)
        let mixed = SongPreference.make(events: [("a", .like, now), ("a", .finish, now), ("a", .fitYes, now)], now: now)
        #expect(abs(mixed.adjustment("a") + 0.15) < 1e-12)
        #expect(SongPreference.make(events: [("a", .like, now + 60)], now: now).adjustment("a") == 0)
    }

    @Test func anotherSituationIsNotTouched() throws {
        let container = try HarmonyStore.container(inMemory: true)
        let context = container.mainContext
        let wakeUp = QueueRecord(createdAt: now - 7200, situation: .wakeUp, startEnergy: 0.4, reason: "", items: [])
        let stress = QueueRecord(createdAt: now - 7200, situation: .stress, startEnergy: 0.6, reason: "", items: [])
        context.insert(wakeUp)
        context.insert(stress)
        context.insert(FeedbackEvent(queueId: wakeUp.id, spotifyId: "a", event: .like, seconds: nil, time: now - 3600))
        context.insert(FeedbackEvent(queueId: stress.id, spotifyId: "b", event: .skip, seconds: 5, time: now - 3600))
        context.insert(FeedbackEvent(queueId: wakeUp.id, spotifyId: nil, event: .fitYes, seconds: nil, time: now - 3000))
        try context.save()
        let forWakeUp = try SongPreference.load(for: .wakeUp, now: now, in: context)
        #expect(forWakeUp.adjustment("a") < 0 && forWakeUp.adjustment("b") == 0)
        let forStress = try SongPreference.load(for: .stress, now: now, in: context)
        #expect(forStress.adjustment("a") == 0 && forStress.adjustment("b") > 0)
        #expect(try SongPreference.load(for: .windDown, now: now, in: context) == .none)
    }
}
