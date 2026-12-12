# Upload handoff — Tasmee' native mic capture (record + pushAudio)

**Prepared:** 2026-11-26 ~17:05 Asia/Aden
**Full detail:** `~/workspace/tilawa/TASMEE_NATIVE_MIC_REPORT_2026-11-26.md`
(read it before uploading — it holds the evidence, the numbers, and
the phone protocol).

## Repo HEADs (LAST VERIFIED — re-check before uploading!)

- **Tilawa-Pro `main`: `350ab91`** (pro-build-36, verified 2026-11-26
  ~16:02). A parallel worker may push concurrently — land on top of
  the CURRENT head, whatever it is.
- **Tilawa-PoC `main`: `2e5e9f3`** (poc-22, verified 2026-11-26
  ~16:02). Same re-check rule.

## Pro upload — 8 paths (7 files + 1 deletion)

Local tree: `~/workspace/tilawa-pro-full/`
Commit message (exact): **"Native mic capture: record + pushAudio (abandon WebView getUserMedia)"**

| # | Repo path | Local path | Change |
|---|---|---|---|
| 1 | `web/src/bridge.js` | `web/src/bridge.js` (336 lines) | Modified — `pushPcm`, no `listen()` |
| 2 | `web/smoke-bundle.mjs` | `web/smoke-bundle.mjs` (98 lines) | Modified — expects `pushPcm` |
| 3 | `lib/features/recitation/native_mic.dart` | same (336 lines) | NEW |
| 4 | `lib/features/recitation/webview_engine.dart` | same (1001 lines) | Modified — pump, no permission handler |
| 5 | `test/native_mic_test.dart` | same (297 lines) | NEW — 20 tests |
| 6 | `test/webview_mic_permission_test.dart` | — | DELETED |
| 7 | `pubspec.yaml` | same (66 lines) | Modified — `record: ^6.1.1`, no `webview_flutter_android` |
| 8 | `.github/workflows/build-pro.yml` | same (407 lines) | Modified — minSdk 23 bump |

Then follow the **push-triggered** run of "Build Tilawa Pro APK".
Expected: run **#37** → release **pro-build-37**.
Verify the APK link by full download (HTTP 200) and report size +
SHA-256:
`https://github.com/ezzaldeenmansour123/Tilawa-Pro/releases/download/pro-build-37/Tilawa-Pro.apk`

## PoC upload — 8 paths (7 files + 1 deletion)

Local tree: `~/workspace/tilawa-poc/`
Commit message (exact): **"Native mic capture: record + pushAudio (PoC)"**

| # | Repo path | Local path | Change |
|---|---|---|---|
| 1 | `web/src/bridge.js` | `web/src/bridge.js` (473 lines) | Modified — `pushPcm`, no `listen()` |
| 2 | `web/smoke-bundle.mjs` | `web/smoke-bundle.mjs` (145 lines) | Modified — expects `pushPcm` |
| 3 | `lib/native_mic.dart` | same (336 lines) | NEW (byte-identical to Pro's) |
| 4 | `lib/webview_engine.dart` | same (999 lines) | Modified — pump, no permission handler |
| 5 | `test/native_mic_test.dart` | same (297 lines) | NEW — 20 tests |
| 6 | `test/webview_mic_permission_test.dart` | — | DELETED |
| 7 | `pubspec.yaml` | same (44 lines) | Modified — `record: ^6.1.1`, no `webview_flutter_android` |
| 8 | `.github/workflows/poc.yml` | same (306 lines) | Modified — minSdk 23 bump |

Then dispatch `poc.yml` manually, tier **lite** (`poc.yml` is
workflow_dispatch only).
Expected: run **#23** → release **poc-23** (lite).
Verify the APK link by full download (HTTP 200) and report size +
SHA-256:
`https://github.com/ezzaldeenmansour123/Tilawa-PoC/releases/download/poc-23/app-arm64-v8a-release.apk`

## Exclusions (do NOT upload)

- `assets/web/bundle.js` (both trees) — git-ignored, rebuilt in CI
  from `web/src/bridge.js`. Locally rebuilt + smoke-tested only
  (Pro 1,043,827 bytes, PoC 1,043,421 bytes).
- `web/node_modules/`, `assets/models/`, `.dart_tool/`.
- `pubspec.lock` (both trees) — NOT hand-edited; CI's `flutter pub
  get` regenerates it (adds `record` + `uuid` + `record_android` +
  `record_platform_interface`, drops `webview_flutter_android`).
  If `flutter pub get` fails to resolve `record ^6.1.1`, that is a
  CI failure to report with the resolver log — do NOT bump the
  Flutter pin or switch to record 7.x without asking.

## What CI must prove (the gate — nothing here was run locally)

1. `flutter pub get` resolves (record 6.1.1 + minSdk 23).
2. `flutter test` — incl. the 20 new `native_mic_test.dart` tests.
3. `flutter analyze` — zero issues (note: the `record` import and
   the new engine code were never analyzed locally — no SDK here).
4. Bundle smoke test passes with `pushPcm` in the method list
   (already proven locally; CI re-proves it on the runner).
5. APK builds and contains `assets/web/bundle.js` (existing check).

## If a build fails

Diagnose from the failing step's log, fix locally in the same trees,
and launch a follow-up upload + build (next numbers → pro-build-38 /
poc-24). Do NOT retry the same upload unchanged. Do NOT declare the
engine repair complete — acceptance is still real voice tasmee'
working offline on the user's phone (report §8 protocol).
