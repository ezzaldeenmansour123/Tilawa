# Upload handoff 2 — JSEP/WASM backend repair (2026-11-26)

**For the parent agent (browser upload + build). Read the updated report first:** `~/workspace/tilawa/TASMEE_ENGINE_REPAIR_REPORT_2026-11-26.md` (§16 is the new JSEP/WASM section; §11 carries a pointer to it).

**What this handoff covers:** only the JSEP/WASM follow-up repair (the pro-build-28 failure: missing `ort-wasm-simd-threaded.jsep.*` + poisoned `initWasm()` retry). The first repair (model-404 + cleartext) was uploaded in handoff 1 and is already on main — do NOT re-upload it.

## Repo HEADs — re-checked via GitHub connector 2026-11-26 ~02:00 Asia/Aden

| Repo | HEAD (main) | Message | Date |
|---|---|---|---|
| `ezzaldeenmansour123/Tilawa-Pro` | `61b064f92e6308f235a86d98be08e52f818fd151` | Change Tilawa Pro launcher icon to the mushaf+microphone icon | 2026-11-25 22:19:46Z |
| `ezzaldeenmansour123/Tilawa-PoC` | `b4533f7ffb84c91b454972a94488266a4c754b13` | Tasmee' engine root fix (PoC): serve registry model paths + staged load + pre-flight | 2026-11-25 22:21:15Z |

Both HEADs are **unchanged** from handoff 1 — no parallel worker pushed in between. **Re-check HEAD again immediately before uploading** — a parallel worker may push concurrently. The upload must land on top of the current HEAD.

Local trees are NOT git repos (no `git diff` available); the file lists below were confirmed from file modification times in the JSEP work window (2026-11-26 01:44–01:54 Asia/Aden) against the implementation reports, and every file was re-verified by an independent re-run (see report §16.ج).

## PRO — Tilawa-Pro (11 files, one commit)

Local tree: `~/workspace/tilawa-pro-full/`

### Commit (exact message)

```
Tasmee' engine: serve JSEP files + fix WASM backend init
```

| # | Repo path | What changed |
|---|---|---|
| 1 | `lib/features/recitation/model_manager.dart` | `kOrtWasmFiles` + `kOrtWasmAssets` REPLACED with the JSEP pair (pinned sizes + full SHA-256: `.jsep.mjs` 46,851 B / `70985341…e4947`, `.jsep.wasm` 28,312,028 B / `3ad23231…cab0f`); `download()` / `status()` / `ortWasmReady()` / `ortWasmVerified()` / `ortBytes()` now gate on the files the loader actually requests. Header comments rewritten (JSEP-only list, REPLACE rationale, single-thread verdict). |
| 2 | `tools/download_assets.py` | `ORT_WASM_FILES` + `ORT_WASM` REPLACED with the JSEP pair (same pins). Verified end-to-end (cached re-run exit 0, both JSEP files `OK` with pinned size+SHA). |
| 3 | `web/src/env_probe.js` | **NEW** — early environment probe (`runEnvProbe`): `crossOriginIsolated`, live SharedArrayBuffer probe (mirrors upstream `isMultiThreadSupported` exactly, incl. `WebAssembly.validate`), `navigator.gpu` + `requestAdapter()` with 3 s timeout, providers `["webgpu","wasm"]`, `threadsRequested`/`threadsApplied`, per-file JSEP HEAD status. Imports nothing; testable in Node. |
| 4 | `web/test-env-probe.mjs` | **NEW** — 8 Node unit tests for the probe (all-good, not-isolated, SAB absent, adapter null, adapter timeout, JSEP 404 per file, fetch throwing, missing wasmPaths). Re-run here: **ALL 8 PASS**, exit 0. |
| 5 | `lib/features/recitation/webview_engine.dart` | Pre-flight iterates `kOrtWasmAssets` demanding **HTTP 200 + exact pinned size per JSEP file**; new `case 'env-probe'` (stores, logs, appends to session log); `case 'error'` appends a one-line env-probe summary; `beginLog` records `'envProbe'`; `_lastEnvProbe` reset per `load()`. |
| 6 | `web/src/bridge.js` | Imports `runEnvProbe`; runs the probe BEFORE `loadWebModel`, posts `{type:'env-probe', probe}`; a genuinely unexpected probe throw posts `{type:'error', reason:'env-probe-failed'}` and aborts the load. Load-error post also carries environment facts. Header documents the provider decision + single-thread verdict; stale "page IS isolated" comment removed. No `providers` passed (default kept deliberately). |
| 7 | `lib/features/recitation/local_server.dart` | **Comments only, no code change** (the `/ort/` branch is generic and serves the JSEP pair once the files exist). `/ort/` comment names the JSEP pair; the COOP/COEP comment's wrong claim is corrected. |
| 8 | `web/check_onnx_io.mjs` | Extended: chained second inference run (states from run 1 fed back, as the listener chains steps) + `log_probs` probability-validity checks on both runs. Header states explicitly it validates the MODEL via onnxruntime-node/CPU, NOT the WebView backend. Re-run here: lite **PASS** (75/75, session 1,241 ms, probe 25 ms, chained 22 ms), full **PASS** (99/99, session 1,986 ms, probe 39 ms, chained 35 ms), exit 0. |
| 9 | `.github/workflows/build-pro.yml` | Node-smoke step now also runs `node test-env-probe.mjs` (gates the build like the smoke test). |
| 10 | `test/local_server_test.dart` | setUp writes both JSEP files; NEW: serves the JSEP pair from `/ort/<version>/` (200 + bytes + MIME + COOP) and missing-JSEP clean 404; pre-flight group gains 3 JSEP contract tests (exact-size pass, wrong-size failure, 404 failure). Old non-JSEP `/ort/` fixtures stay as generic-branch fixtures. |
| 11 | `test/model_manager_test.dart` | Pinned-constants test updated to JSEP names/sizes/full SHAs + `kOrtWasmTotalBytes == 28358879`. |

### Do NOT upload (Pro)

- `assets/web/bundle.js` — rebuilt locally for verification only (1,043,511 bytes, SHA-256 `98639212bc80d530ca9261643a4bf48cadc8bafd4d82bd2b592a1b4d27e36688` — reproduced exactly on re-run); **git-ignored** (`.gitignore:68`); CI rebuilds it in the "Build web bundle" step.
- `assets/models/` (model-full.onnx, model-lite.onnx, manifests, ref-v2.json, `ort/1.30.0/*.jsep.*`) — dev verification downloads only; not in `pubspec.yaml`, never in the APK.
- `web/node_modules/` — created by `npm ci`; never uploaded.

### Build (Pro)

- `build-pro.yml` runs on **push to main** — the upload itself triggers the build. **Do NOT dispatch it manually.** Follow the push-triggered run to completion.
- Expected release: **"Tilawa Pro build 29"**, tag `pro-build-29`. (Tag is `pro-build-${{ github.run_number }}` in the workflow — confirm the actual tag from the run; 29 is the expected next number after pro-build-28.)
- Expected APK link: `https://github.com/ezzaldeenmansour123/Tilawa-Pro/releases/download/pro-build-29/Tilawa-Pro.apk` — verify HTTP 200 with a full download before delivering.
- CI gates that must pass first: `flutter analyze` + `flutter test` (incl. the 5 new + 1 updated Dart tests, never executed anywhere yet), `node test-env-probe.mjs`, smoke, ONNX I/O check (both tiers).

## POC — Tilawa-PoC (9 files, one commit)

Local tree: `~/workspace/tilawa-poc/`

### Commit (exact message)

```
Tasmee' engine: serve JSEP files + fix WASM backend init (PoC)
```

| # | Repo path | What changed |
|---|---|---|
| 1 | `lib/model_manager.dart` | `kOrtWasmFiles` + `kOrtWasmAssets` REPLACED with the JSEP pair (same pins as Pro). `download()` / `ortWasmReady()` / `ortWasmVerified()` / `status()` now gate on the JSEP files. Stale comments rewritten (same-files-with-threads=1 verdict). |
| 2 | `tools/download_assets.py` | `ORT_WASM_FILES` replaced with the JSEP pair; new `ORT_WASM` dict pins sizes + SHAs; new `check_ort_file()` (size + SHA); download loop now verifies a cached file instead of trusting existence. Cached re-run exit 0, both JSEP files `OK`. |
| 3 | `lib/webview_engine.dart` | Pre-flight iterates `kOrtWasmAssets` demanding **HTTP 200 + exact pinned size per JSEP file**; new `case 'env-probe'` (stores in `_lastEnvProbe`, logs, appends to session log); `_envProbeSummary()` appended to load failures; `beginLog` meta gains `'envProbe'`; public getter `lastEnvProbe`. |
| 4 | `web/src/bridge.js` | New `probeEnvironment()` + `checkServedFile()` + `JSEP_FILES` + `PROVIDERS`; `init()` runs the probe BEFORE `loadWebModel` and posts `{type:'env-probe'}`. If the probe itself fails, the failure is recorded as `probeError` and `init()` continues. Exposed as `window.TilawaPoc.probeEnvironment`. **Includes one verifier fix (2026-11-26):** the live SAB probe now also runs the `WebAssembly.validate` shared-memory step (third upstream step, same probe bytes as Pro) — previously it only constructed + posted the SAB. Rebuilt + re-smoked after the fix (see below). |
| 5 | `lib/local_server.dart` | **Comments only, no code change** (generic `/ort/` branch already serves the JSEP pair once downloaded). Two comments corrected (isolation claim + `/ort/` branch). |
| 6 | `web/check_onnx_io.mjs` | Extended: chained second inference run + all-finite `log_probs` checks on both runs. Header states it validates the MODEL on onnxruntime-node/cpu, NOT the WebView backend. Re-run here: lite **PASS** (75/75, session 971 ms, probe 43 ms, chained 21 ms), full **PASS** (99/99, session 1,488 ms, probe 47 ms, chained 48 ms), exit 0. |
| 7 | `web/smoke-bundle.mjs` | `probeEnvironment` added to expected bridge methods; new probe-shape assertion (runs the real probe in Node and checks keys/values). Re-run here: **PASS**, exit 0, clean exit (no hang — the MessageChannel fix is confirmed). |
| 8 | `test/jsep_contract_test.dart` | **NEW** — pure-constant assertions: `kOrtWasmFiles` is exactly the JSEP pair (non-JSEP names absent), pinned sizes + SHAs, pair total 28,358,879 B, version 1.30.0 + base URL. |
| 9 | `test/local_server_test.dart` | Fixtures replaced with the JSEP pair; WASM test fetches the JSEP files (MIME + COOP); new test: missing JSEP file 404s cleanly; pre-flight group gains 3 JSEP contract tests (exact-size pass, wrong-size failure, missing-file 404). |

### Do NOT upload (PoC)

- `assets/web/bundle.js` — rebuilt locally for verification only; **git-ignored** (`.gitignore:3`); CI rebuilds it. Final locally verified build after the verifier's bridge fix: **1,043,105 bytes**, SHA-256 `9c48b0555882d901601e02b29b2a2bdba9cb0a5d3559fb51b9743e30b96eb084` (the PoC worker's pre-fix build was 1,042,931 bytes — superseded by the fix; smoke re-run PASS after the rebuild, and the real-server probe harness re-run PASS).
- `web/node_modules/` — created by `npm ci`; never uploaded.
- `.github/workflows/poc.yml` — **NOT changed by this repair** (no JSEP/probe references; its mtime predates the JSEP work window). Do not include it.
- Scratch dirs under `~/workspace/` (`tmp-poc-models/`, `tmp-poc-host/`, `tmp-probe-test/`, `tmp-jsep-verify/`, `tmp-verify-jsep/`) — local verification scratch only, never uploaded. Safe to delete after the upload.
- No icon files — PoC has no icon tooling; its icon is untouched.

### Build (PoC)

- `poc.yml` is **workflow_dispatch only** — it does NOT run on push. After the upload, dispatch it manually on main with **tier = lite**.
- Expected release: **"Tilawa PoC 19 (lite)"**, tag `poc-19`. (Tag is `poc-${{ github.run_number }}` in the workflow — confirm the actual tag from the run; 19 is the expected next number after poc-18.)
- Expected APK link: `https://github.com/ezzaldeenmansour123/Tilawa-PoC/releases/download/poc-19/app-arm64-v8a-release.apk` — verify HTTP 200 with a full download before delivering.
- CI gates that must pass first: `flutter analyze` + `flutter test` (incl. the 8 new/changed Dart tests, never executed anywhere yet), `npm run build` + smoke (incl. probe-shape assertion), ONNX I/O check (both tiers).

## What to report back (per repo)

Commit SHA, run number + result (Success/Failed with the failing step), release tag, APK size + SHA-256, and the verified direct APK link. If a build fails, report the failing step and log excerpt — do not retry the same upload unchanged.

## Honest caveats for the parent's delivery message

- `flutter analyze` / `flutter test` were **NOT run locally** in this repair (no Flutter/Dart SDK on this machine). CI runs both before building; a CI failure there is a real gate, not a formality. The new/updated Dart tests (Pro: 5 new + 1 updated; PoC: 8 new/changed) have never executed anywhere yet.
- **Nothing here proves tasmee' works on the phone.** The WebView backend session — the exact thing that failed in pro-build-28 — is still unproven on device. The phone protocol (report §16.هـ–§16.و: Al-Fatiha full then lite, two pre-specified controlled errors — omission of «إِيَّاكَ» in 1:5 and substitution of «الصِّرَاطَ»→«السَّبِيلَ» in 1:6 — restart + airplane mode, then the 30-session protocol and a documented GO/NO-GO) is still the gate. Acceptance is real voice tasmee' working offline, not the absence of error messages.
- **Divergence flagged, not fixed (needs a decision):** if the env probe itself throws unexpectedly, Pro aborts the load (`{type:'error', reason:'env-probe-failed'}`) while PoC records `probeError` and continues `init()`. Same phone failure would behave differently per tree. The parent should decide which behaviour is canonical before unifying them. Probe payload shapes also differ cosmetically between the trees (flat in Pro, nested `webgpu:{...}` in PoC; PoC reports per-file `contentLength`, Pro reports status only) — session logs are not directly comparable field-for-field.
- The rebuilt `bundle.js` files were verified locally (probe + tier fix present, smoke PASS), but the shipped bundle is whatever CI builds — the CI "Verify bundle.js inside APK" step is the final check.
- The old non-JSEP runtime files already on a user's device (~14.3 MB) are now orphaned — harmless, never requested, no cleanup step removes them.
- Untouched, as required: applicationId, signing/keystore, Quran DB/text, icon, `pubspec.yaml`, no `android:usesCleartextTraffic` anywhere, no UI redesign, no deleted features. Original Tilawa repo, FULL MARK, and SUNNATI were not touched.
