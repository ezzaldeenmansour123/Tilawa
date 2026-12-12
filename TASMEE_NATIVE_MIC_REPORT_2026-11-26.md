# TASMEE — Native microphone capture (record + pushAudio)

**Date:** 2026-11-26 ~16:15–17:00 Asia/Aden
**Trees:** `~/workspace/tilawa-pro-full/` (primary, HEAD 350ab91 = pro-build-36)
and `~/workspace/tilawa-poc/` (port, HEAD 2e5e9f3 = poc-22)
**Status:** Implemented locally, verified as far as this machine allows.
**NOT uploaded, NOT built in CI** — the parent agent does the upload
and builds (expected **pro-build-37** + **poc-23**).

---

## 1. Why the WebView mic path was abandoned

Evidence chain, all from the user's own S22 Ultra screenshots:

| Build | Error | What it proved |
|---|---|---|
| pro-34 | `Permission denied` (reason `denied`) | No WebView permission handler — the page's `getUserMedia` was denied inside the WebView while setup showed the mic as allowed. |
| pro-35 | `Could not start audio source` (reason `unavailable`) | The grant (pro-35) WORKED — the denial is gone. The audio source itself will not start. |
| pro-36 / poc-22 | `Could not start audio source [NotReadableError]` (screenshot 2026-11-26 16:11) | The exact name now surfaces AND the one 1.5 s retry did NOT help. The audio source genuinely will not start inside the WebView on this phone. |

The user ordered: reprogram the model/engine path from the beginning so
it works, the Misbar Quran way (native app, native audio session,
on-device model). Patching the WebView mic path stops here.

## 2. The pushAudio route — verified from source before building on it

Package: `@tilawa/core` 1.0.0-rc.1 (both trees' `web/node_modules`).

- **`session.pushAudio(samples: Float32Array, sampleRate: number):
  Promise<EngineEvent[]>`** — `dist/session.d.ts:64`. Doc comment:
  "Audio at any sample rate. Calls run one at a time in call order;
  callers need not await. … Resolves with the events this audio
  produced, which subscribers also get."
- **Resampling is internal.** `dist/session.js` `tapIn` (~line 92):
  if `sampleRate !== rate` (model rate), a `Resampler(sampleRate, rate)`
  is created and used; flushed at `end()`. Independently,
  `dist/runtime/listener.js:106-112` `push(samples, sampleRate)`
  resamples again if `sampleRate !== m.sampleRate` before the feature
  bank. So pushAudio accepts ANY rate; the rate is passed through
  honestly, never assumed. (We still capture at 16 kHz — the model
  rate — so no resampler runs at all, matching the web path exactly.)
- **Job queue is serial and ordered.** `dist/session.js` `pump()`:
  one job at a time, in call order. The queue itself is unbounded in
  code — hence the Dart-side bound in §4 (this is a real property of
  the library, not an assumption).
- **A failed push ends the session.** `dist/session.js` pushAudio catch:
  `failed = true; state = "ended"; close(); throw e`. So a `pcm-error`
  is fatal by construction — Dart treats it as fatal (stops the
  recorder, surfaces the error).
- **Events are transport-independent.** `pushAudio` resolves with the
  events AND subscribers receive them; the bridge's existing
  `session.subscribe` forwarding of `position`/`checker` events is
  unchanged — the same events flow whether the audio came from
  `listen()` or `pushAudio`.
- **VAD: nothing is lost.** `dist/defaults.js:16`: `vad: false`. The
  web path never applied VAD gating either (`dist/web.js:136,149` —
  `vad` is null when the default holds, `gated = pcm`). Pushing raw
  PCM is therefore identical audio semantics.
- **The web listener is only a feeder.** `dist/web.js:152`:
  `pending = session.pushAudio(gated, 16000)`. And the react-native
  entry (`dist/react-native.js:3,40`) says verbatim: "The app pushes
  PCM from its own recorder with `session.pushAudio(samples,
  sampleRate)`" — and its `listen()` throws `MicrophoneError`
  ("No microphone helper on React Native: push PCM with
  session.pushAudio(samples, sampleRate)"). **The pushAudio route is
  usable. No fallback was needed.**

## 3. Recorder choice — `record` 6.1.1 (evidence, not memory)

- **pub.dev, fetched 2026-11-26:** latest is **7.2.0** (published
  2026-11-11) but it requires **SDK `^3.12.0` and Flutter
  `>=3.44.0`**. **6.1.1** (published 2025-08-21) requires **SDK
  `^3.5.0`, Flutter `>=3.24.0`** — compatible with the CI Flutter
  3.50.1 in both trees without touching the Flutter pin. 7.x offers
  no API this work needs, so **6.1.1 is pinned** (`record: ^6.1.1`).
- **API verified from the 6.1.1 docs (pub.dev):**
  `AudioRecorder.startStream(RecordConfig)` →
  `Future<Stream<Uint8List>>`; `pause()`, `resume()`, `stop()`,
  `dispose()`, `isRecording()`, `isPaused()`,
  `hasPermission({request})`. `RecordConfig` fields: `encoder`,
  `bitRate` (128000), `sampleRate` (44100), `numChannels` (2),
  `autoGain`/`echoCancel`/`noiseSuppress` (all false by default),
  `streamBufferSize`, `audioInterruption` (default `pause`).
- **Android support verified from the package README (pub.dev):**
  Android uses AudioRecord/MediaRecorder; **pause/resume ✔️**,
  **pcm16bits ✔️**, num-channels ✔️, auto-gain / echo-cancel /
  noise-suppression ✔️ (footnote: unsupported on the legacy Android
  recorder only). Stream example in the README is exactly
  `startStream(const RecordConfig(encoder: AudioEncoder.pcm16bits))`.
  **min SDK 23** — see §5 for the workflow change this forces.
- **Permission:** the README's `hasPermission()` exists, but the app
  keeps its existing single permission path — `permission_handler`,
  requested by the setup screen before load. The recorder re-checks
  (`hasPermission(request: false)`) and fails named
  (`MicFailureReason.permission`) if it was revoked in settings.
- **Config used** (`NativeMicRecorder.kConfig`): `pcm16bits`,
  `sampleRate: 16000`, `numChannels: 1`, `autoGain: false`,
  `echoCancel: false`, `noiseSuppress: false` — deliberately identical
  to the web path's getUserMedia constraints (mono, all processing
  off), so the engine hears the raw recitation, not a processed
  signal.

## 4. Transport design + numbers

- **Capture:** 16,000 Hz, mono, PCM16 → 32,000 bytes/s.
- **Frame:** 100 ms = 1,600 samples × 2 bytes = **3,200 bytes**.
  The recorder's stream emits variable-size chunks; `PcmFramer`
  re-chunks them into fixed 3,200-byte frames (pure Dart, unit-tested).
- **Encoding:** standard base64 of the raw PCM16 bytes → **4,268
  chars per frame** (33% overhead). 10 frames/s → ~43 KB/s of string
  traffic through `runJavaScript`. JS decodes with `atob` →
  `Int16Array` → `Float32Array` (`/ 32768`), ~1,600 float ops/frame.
  Negligible. (webview_flutter has no binary Dart→JS channel; base64
  over `runJavaScript` is the only transport — the numbers justify it.)
- **Backpressure (the bound):** the engine's job queue is unbounded
  in code, so Dart bounds it. `pending` = frames queued in Dart +
  frames sent but un-acked. **Pause the recorder at pending ≥ 10
  (1 s), resume at ≤ 4, declare the engine stalled at ≥ 30 (3 s)**
  with a named error + session stop. A pause creates a gap in the
  captured audio — it is logged as a `pcm-backpressure-pause` meta
  line in the session log, never hidden. It should never trigger in
  practice: the web path's realtime position events prove the engine
  keeps up on this phone; the valve is a safety net, not the normal
  path.
- **Completion signal:** the bridge posts `pcm-ack` per consumed
  frame. Dart ALSO awaits `runJavaScript` per frame (modern WebView
  resolves `evaluateJavascript` with the JS promise's value) — the
  design works under EITHER semantics: if the WebView awaits, the
  await is the backpressure; if it does not, the ack is. The ack is
  the only place the un-acked counter is decremented, so the
  accounting stays correct in both cases.
- **Ordering:** a strictly-ordered `Future` chain (`_pump`) — frames
  can never overtake each other. A failed send never breaks the
  chain (`_sendPcmFrame` catches everything).
- **Teardown:** `stop()` emits the buffered tail (< 1 frame) as a
  final partial frame; the engine awaits the pump drain (capped at
  10 s so a stuck send can never freeze teardown) before
  `session.end()` — and `end()` is enqueued AFTER pending pushes
  inside the engine, so the last words are never cut off.
- **Segments:** pause = stop recorder + end engine session (log stays
  open); resume = new engine session + fresh recorder stream — the
  same segment semantics as before, only the mic moved.

## 5. What changed per file

### Pro (`~/workspace/tilawa-pro-full/`) — 8 paths

| File | Change |
|---|---|
| `web/src/bridge.js` | `startSession` no longer calls `tilawa.listen()` (deleted: `micErrorText`, `openMic`, the retry, `let mic`). NEW `pushPcm(base64, sampleRate, seq)`: base64 → Float32Array → `session.pushAudio`, posts `pcm-ack` / `pcm-error` (with `err.name`). `stopSession` only ends the session. Header docs updated. |
| `web/smoke-bundle.mjs` | `EXPECTED_METHODS` gains `pushPcm` (now asserts the new method exists). |
| `lib/features/recitation/native_mic.dart` | **NEW** (336 lines): `NativeMicException` + `MicFailureReason` (permission / recorderStart / recorderStream), `MicRecorderBackend` + `RecordBackend` (wraps `AudioRecorder`), `PcmFramer`, `NativeMicRecorder` (start/pause/resume/stop/dispose, 16 kHz mono PCM16, 100 ms frames, permission re-check, named errors, stop flushes the tail). |
| `lib/features/recitation/webview_engine.dart` | Removed: `webview_flutter_android` import, `shouldGrantMicPermission`, the `setOnPlatformPermissionRequest` registration. Added: the mic pump (`_mic`, `_pump` chain, `_unackedPcm`/`_pumpQueued`, watermarks 10/4/30, stall guard), `pcm-ack` / `pcm-error` bridge cases, `_startSessionAndMic` (awaits JS session creation, then starts the recorder; failures surface on the event stream), `_stopNativeMic` (stop + 10 s-capped pump drain), mic stop in `endSegment`/`endSession`, `_mic.dispose()` in `dispose()`, `micTransport: native-record/pushAudio` + `pcmFrameMs: 100` in `beginLog` meta. `startSession` keeps its sync signature (the UI subscribes immediately). |
| `test/native_mic_test.dart` | **NEW** (297 lines, **20 tests**): frame math (2), `PcmFramer` (6), base64 contract (1), recorder state machine with a fake backend (11). |
| `test/webview_mic_permission_test.dart` | **DELETED** — its subject (the WebView permission handler) no longer exists. |
| `pubspec.yaml` | `record: ^6.1.1` added (with the §3 justification comment); `webview_flutter_android: ^4.14.1` removed. |
| `.github/workflows/build-pro.yml` | minSdk bump in the Android patch step: regex `minSdk = .*` → `minSdk = 23` with an assert (record needs minSdk 23; the flutter-create template defaults to 21). |

### PoC (`~/workspace/tilawa-poc/`) — identical design, 8 paths

Same changes at PoC paths: `web/src/bridge.js`, `web/smoke-bundle.mjs`
(also gains `pushPcm`; keeps its existing `probeEnvironment`),
`lib/native_mic.dart` (byte-identical to Pro's), `lib/webview_engine.dart`
(`window.TilawaPoc`, otherwise the same pump), `test/native_mic_test.dart`
(import changed to `package:tilawa_poc/native_mic.dart`),
`test/webview_mic_permission_test.dart` (deleted), `pubspec.yaml`
(record added, webview_flutter_android removed), `.github/workflows/poc.yml`
(minSdk bump added to its Android patch step, which previously did not
touch `build.gradle.kts`).

### Not changed (deliberately)

- No applicationId / signing / keystore change. No Quran DB or Quran
  text change. No model / WASM / JSEP file change. No deleted
  features. No UI redesign — `recitation_screen.dart` and
  `session_screen.dart` are untouched (they only call engine methods;
  the setup screen's mic check already reads the NATIVE permission
  via `permission_handler`, and the session header's «الميكروفون:
  مسموح» still describes that same native permission).
- Permanent diagnostics kept: env-probe, staged load errors, server
  request log, pre-flight checks, `modelLoadMs`/`probe` evidence.
- The `setOnPlatformPermissionRequest` handler was REMOVED (not kept
  as "harmless defense"): it guarded a path that no longer exists,
  and keeping it would mislead the next reader into believing the mic
  still flows through the WebView — the exact confusion behind 27
  rounds of patches. The two remaining mentions are a historical
  comment in each engine's header and a pre-existing JDK-21 comment
  in `poc.yml:120` (kept: it records why JDK 21, which still stands).
- `pubspec.lock` is NOT hand-edited in either tree: CI's `flutter pub
  get` regenerates it (adds `record` + `uuid` + `record_android` +
  `record_platform_interface`, drops `webview_flutter_android`).

## 6. What was verified locally

- `node --check` on all 4 changed JS files (both bridges, both smoke
  files) — pass.
- Bundle rebuilt in both trees (`npm run build`): Pro 1,043,827
  bytes, PoC 1,043,421 bytes. `node smoke-bundle.mjs` **PASS** in both
  — Pro exposes `init, startSession, pushPcm, stopSession, dispose`;
  PoC exposes the same + `probeEnvironment`.
- Delimiter balance 0 on all 6 changed Dart files.
- `pubspec.yaml` + both workflow files parse as YAML; both workflow
  Python heredocs parse (`ast.parse`).
- Grep: no live `tilawa.listen` / `getUserMedia` call in either
  bridge (only explanatory comments); no live
  `shouldGrantMicPermission` / `webview_flutter_android` reference in
  either tree's `lib/` / `test/` / `pubspec.yaml` (only the historical
  header comments + the poc.yml JDK-21 note).
- Bundle `pushPcm` present (proven by the smoke test's method check).

## 7. What was NOT run (honest)

- **`flutter analyze` and `flutter test` ran NOWHERE** — no
  Flutter/Dart SDK exists on this machine. The 20 new unit tests
  were never executed locally. **CI is the gate** (both workflows run
  `flutter pub get` → `flutter test` → `flutter analyze` before
  building).
- **No real tasmee' session, no real recorder run, no phone test.**
  In particular these are UNPROVEN until the phone protocol (§8):
  whether `record`'s `startStream` delivers 16 kHz mono PCM16 on the
  S22 Ultra; whether `evaluateJavascript` awaits the pushPcm promise
  (the design does not depend on it, but the pump latency does);
  whether the ack window behaves under a real session; whether
  `pause()`/`resume()` behave on the device's stream path.
- The `record` 6.1.1 dependency resolution itself is unproven until
  CI's `flutter pub get` runs (the version was chosen for
  compatibility, but resolution is only proven by the run).

## 8. Phone protocol (S22 Ultra — ready to execute)

Install **pro-build-37** as an update over pro-build-36 (same stable
key; no uninstall, no data loss, no model re-download).

1. **Setup:** open التسميع الذكي → confirm the model row still says
   «مثبَّت — جاهز» and the mic row «مسموح» (native permission).
2. **Full model, Al-Fatiha, بالنظر:** press start, recite Al-Fatiha
   normally. EXPECT: the mic opens with NO error card; words
   highlight/lock as recited; position events arrive; session ends
   with a results page (match % > 0, no fake zeros).
3. **Deliberate errors (same passage, new session):** omit «إِيَّاكَ»
   in 1:5; then substitute «الصِّرَاطَ» → «السَّبِيلَ» in 1:6. EXPECT:
   each error is detected, located (surah + ayah + word position),
   and the correct word is shown.
4. **Pause/resume:** pause mid-recitation, resume, finish. EXPECT:
   the segment ends cleanly, resume starts a new segment, no words
   counted twice, no crash.
5. **Lite model:** switch to lite, repeat step 2. EXPECT: same
   behaviour (the tier is independent of the mic path).
6. **Offline:** restart the phone, airplane mode ON, repeat step 2.
   EXPECT: tasmee' works fully offline after download.
7. **If a failure appears:** screenshot the error card (it now names
   the failure: `[permission]` / `[recorderStart]` /
   `[recorderStream]` / `pcm-error [Name]`) AND export the session
   log from the Logs tab — the log carries `micTransport`,
   `pcm-backpressure-pause/resume` lines if any, and the env probe.

**Acceptance (the same six questions):** Q1 session creation — the
ONNX session is created (already proven in dev) AND the native mic
opens on the phone; Q2 audio analysis succeeds; Q3 the engine returns
the recited words; Q4 it detects a deliberate error; Q5 it works
after a phone restart without internet; Q6 proven on the device, not
in the dev environment. **Do not declare the repair complete before
Q2–Q5 are documented from the phone.**

## 9. Known limitations (stated, not hidden)

- **Backpressure pause = audio gap.** If the engine ever runs slower
  than realtime, the recorder pauses and the words spoken during the
  gap are never captured (the tracker may then report them omitted).
  The gap is logged; the stall guard ends the session rather than
  letting it degrade silently. Expected to never trigger (see §4).
- **Audio interruption:** `record`'s default `audioInterruption:
  pause` pauses capture on an interruption (e.g. a phone call) and
  resumes after. A long interruption leaves the session waiting with
  no audio — same exposure the web path had. Not handled specially.
- **Bluetooth:** if a Bluetooth headset is connected, Android routes
  the mic to it (record follows the system route). A broken BT mic
  would fail the same way the WebView did — the error will now be
  named (`recorderStart`/`recorderStream`) instead of a generic card.
- **minSdk bump assumption:** the workflow patch replaces whatever
  `minSdk = ...` line the flutter-create template emits (regex, with
  an assert). If the template ever drops the line, CI fails loudly
  on the assert instead of silently building with minSdk 21.
- **No level meter:** the old web path's mic level (from the
  worklet tap) is gone — the session screen never displayed it (it
  shows «المحرك يستمع» from session state), so nothing visible was
  lost. If a level indicator is wanted later, `record`'s
  `onAmplitudeChanged` can feed it.
