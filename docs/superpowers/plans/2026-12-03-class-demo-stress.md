# Class demo: scripted Stress — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** With Debug › Video › "Scripted Stress queue" on, "For you" is always Stress and Stress always plays the same five library songs on the real Stress plan, never re-picked, falling back to simulated playback if Spotify fails.

**Architecture:** Extends the existing Debug-only `ScriptedStressQueue` path (`QueueMaker.scriptedStress`). The plan comes from `QueueTargets.targets` (the app's own S1). A `PreparedQueue.isScripted` flag turns off A2 in `PlayerController`. A new `FallbackPlayback` wraps the Spotify playback for the scripted queue.

**Tech Stack:** Swift 6, SwiftUI, SwiftData, Swift Testing.

**Spec:** `docs/superpowers/specs/2026-12-03-class-demo-stress-design.md`

## Global Constraints

- The switch stays Debug-only (`#if DEBUG`), key `scriptedStressQueue`; nothing changes with it off.
- Script IDs, in order: `2N9miXnewVmUrgl6JSK1FI` (SPAGHETTI – LE SSERAFIM, j-hope, 0.85/0.71), `4Z5KKoBGxpJo8YbDcGQXd5` (Secondhand – Don Toliver, Rema, 0.79/0.60), `1iRIdATb1I276VdKK7JVAB` (F.T.S. – JENNIE, 0.65/0.66), `6HszFW6X5wM8DKX1SO0LaK` (Flying High – Travis Scott, Toro y Moi, 0.48/0.69), `69hA2PT4SxQp4UMulVkwet` (Speed of Sound – Coldplay, 0.34/0.71).
- No Claude co-author trailer in commits (CLAUDE.md).
- Tests: `xcodebuild test -project app/Harmony.xcodeproj -scheme Harmony -destination 'id=9E7DAA6F-5CA9-463D-9A77-C71D14E3D823' -parallel-testing-enabled NO` (iOS 26.5 simulator; 27.2 hangs), with `-only-testing:HarmonyTests/<Suite>` per task.

## Review Focus

- A script song missing from the library (re-import): the others keep the target of their place, not a shifted one → Task 1 test.
- Spotify throws at start → the queue plays in the fallback, the player never shows "Can't play this" → Task 3 test.
- Spotify sends a late update after the fallback took over → ignored → Task 3 test.
- Two skips in a row on the scripted queue (jump to the Goal, then Next) → no re-pick → Task 2 test.
- Switch off → Stress is computed as before → Task 1 test (existing assertions kept).

---

### Task 1: Script plan on the real S1 plan

**Files:**
- Modify: `app/Harmony/Core/Queue/ScriptedStressQueue.swift`, `app/Harmony/Core/Queue/QueueMaker.swift` (`PreparedQueue`, `scriptedStress`), `app/Harmony/Features/Debug/VideoDebugSection.swift`
- Test: `app/HarmonyTests/QueueMakerTests.swift` (the scripted Stress test)

**Interfaces:**
- Produces: `ScriptedStressQueue.plan(energies: [String: Double]) -> [(spotifyId: String, target: Double)]`: the script songs `energies` has, in order, each with `QueueTargets.targets(e0: <first found energy>, situation: .stress)[<its place in the script>]`. `PreparedQueue.isScripted: Bool` (default `false`, `true` from `scriptedStress`). `ScriptedStressQueue.targets(e0:goal:count:)` is removed.

- [ ] **Step 1: Update the test** — energies `[0.85, 0.79, 0.65, 0.48, 0.34]` for the five IDs; expect the five IDs in order, `e0 == 0.85`, targets ≈ `[0.85, 0.85, 0.85 - 0.55/3, 0.85 - 2*0.55/3, 0.3]` (= `QueueTargets.targets(e0: 0.85, situation: .stress)`), `isScripted == true`; with `ids[1]` removed: entries `[ids[0], ids[2], ids[3], ids[4]]` with targets `[t[0], t[2], t[3], t[4]]`; switch off → `isScripted == false` and targets `QueueTargets.targets(e0: 0.8, situation: .stress)`.
- [ ] **Step 2: Run, expect FAIL** (`-only-testing:HarmonyTests/QueueMakerTests`).
- [ ] **Step 3: Implement** the IDs, `plan(energies:)`, `isScripted`, and use `plan` in `QueueMaker.scriptedStress` and `VideoDebugSection` (footer: "Stress plays these library songs in this order on the Stress plan (energy / plan), and \"For you\" is always Stress. A missing song is left out.").
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** "Scripted Stress: five songs on the app's S1 plan".

### Task 2: No re-pick for a scripted queue

**Files:**
- Modify: `app/Harmony/Features/Player/PlayerController.swift` (`adjust()` guard)
- Test: `app/HarmonyTests/QueueAdjustmentTests.swift`

**Interfaces:** Consumes `PreparedQueue.isScripted`.

- [ ] **Step 1: Write `scriptedQueueIsNeverAdjusted`** — same set-up as the existing two-skips test but the queue has `isScripted = true`; after two skips, `controller.adjusting` finishes, the queue's IDs are unchanged and `record().adjustedAt == nil`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** — `adjust()` returns early when `queue.isScripted`.
- [ ] **Step 4: Run, expect PASS** (whole `QueueAdjustmentTests`).
- [ ] **Step 5: Commit** "Scripted Stress: never re-picked after skips".

### Task 3: FallbackPlayback

**Files:**
- Create: `app/Harmony/Services/Music/FallbackPlayback.swift`
- Test: `app/HarmonyTests/FallbackPlaybackTests.swift` (uses `FakePlayback` of `PlayerControllerTests.swift`)

**Interfaces:**
- Produces: `final class FallbackPlayback: Playback { init(primary: any Playback, fallback: any Playback); private(set) var usesFallback: Bool }`. `start` tries the primary; if it throws, the primary's `onChange` is cleared and it is paused (errors ignored), and the fallback starts the same IDs and receives every later call. `onChange` is forwarded to the playback in use.

- [ ] **Step 1: Write tests** — `primaryPlaysWhenItStarts` (commands go to the primary, fallback untouched, `usesFallback == false`); `fallbackPlaysWhenThePrimaryFails` (primary `fails = true` → fallback gets `start a,b`, `next` goes to the fallback, `usesFallback == true`); `lateUpdatesOfThePrimaryAreIgnored` (after the switch, a state sent by the primary does not reach `onChange`; one sent by the fallback does).
- [ ] **Step 2: Run, expect FAIL** (type missing).
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit** "Scripted Stress: simulated playback when Spotify fails".

### Task 4: Home — For you on Stress, fallback playback

**Files:**
- Modify: `app/Harmony/Features/Home/HomeView.swift` (`suggestion`, `start`)

- [ ] **Step 1: Implement** — Debug-only `@AppStorage(ScriptedStressQueue.key)` in `HomeView`; `suggestion` returns `.stress` when on; in `start`, for Stress with the switch on (not MuSe-only), play through `FallbackPlayback(primary: DemoMode.playback(demoMode), fallback: DemoPlayback())`.
- [ ] **Step 2: Verify** — full test suite passes; build and run on the 26.5 simulator in Demo mode with the switch on: the "For you" badge is on Stress (screenshot).
- [ ] **Step 3: Commit** "Scripted Stress: For you is Stress".

### Task 5: Demo docs

**Files:**
- Modify: `docs/presentation/demo-preflight.txt`, `docs/presentation/demo-guide.md` (same text, generated from the preflight; do not run `build.py`: the deck was edited by hand after the last build)

- [ ] **Step 1:** Preflight: turn **Scripted Stress queue** on; check Debug › Video shows the five songs with no "Missing"; wear the watch (the badge needs heart rate from the last 30 minutes). Guide's Spotify-failure row: with the switch on the queue goes on without sound.
- [ ] **Step 2: Commit** "Demo guide: scripted Stress queue on".
