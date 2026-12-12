# Upload handoff — Tasmee' engine root fix (2026-11-26)

**For the parent agent (browser upload + build). Read the final report first:** `~/workspace/tilawa/TASMEE_ENGINE_REPAIR_REPORT_2026-11-26.md`.

## Repo HEADs — re-checked via GitHub connector 2026-11-26 ~01:05 Asia/Aden

| Repo | HEAD (main) | Message | Date |
|---|---|---|---|
| `ezzaldeenmansour123/Tilawa-Pro` | `c6f02dde180d3566230d76a9ea4f29af43317b06` | Root fix: allow cleartext to localhost so recitation WebView loads (ERR_CLEARTEXT_NOT_PERMITTED) | 2026-11-25 20:47:11Z |
| `ezzaldeenmansour123/Tilawa-PoC` | `9642a0f039e07fb90533bf17287024af4fe0bdb7` | Root fix: allow cleartext to localhost so recitation WebView loads (ERR_CLEARTEXT_NOT_PERMITTED) | 2026-11-25 20:47:08Z |

**Re-check HEAD again immediately before uploading** — a parallel worker may push concurrently. The upload must land on top of the current HEAD.

## PRO — Tilawa-Pro (7 repair files + 1 icon file, separate commit)

Local tree: `~/workspace/tilawa-pro-full/`

### Commit 1 — the repair (exact message)

```
Tasmee' engine root fix: serve registry model paths + staged load + pre-flight
```

| # | Repo path | Local file | What changed |
|---|---|---|---|
| 1 | `lib/features/recitation/local_server.dart` | same | Registry→flat model mapping (`spliced-clean/1-int8/model.onnx` → `model-full.onnx`, `spliced-clean-lite/1-int8/model.onnx` → `model-lite.onnx`); 404 body names the requested path. |
| 2 | `lib/features/recitation/webview_engine.dart` | same | Pre-flight (flat + registry model URLs + reference, exact sizes); stage tracking; `probe` + persisted `modelLoadMs`; tier validation on `ready`; session-log meta (`loadStages`, `probePassed`, `modelLoad`, `network`, `appVersion`, `os`, `osVersion`, `coldStart`). |
| 3 | `web/src/bridge.js` | same | Passes `tier: opts.tier` to `loadWebModel`; posts `stage` + `probe` events; `ready` reports the actually-loaded model. |
| 4 | `lib/features/recitation/screens/recitation_screen.dart` | same | Failed-load engine row wording (neutral-grey row before any attempt preserved). |
| 5 | `web/check_onnx_io.mjs` | same | **NEW** — ONNX I/O check script (real `onnxruntime-node` InferenceSession + warmup probe). |
| 6 | `.github/workflows/build-pro.yml` | same | Model-assets step now downloads lite + full (check-only); new step "ONNX I/O check (both tiers)". |
| 7 | `test/local_server_test.dart` | same | +8 tests (server mapping + pre-flight contract). |

### Commit 2 — the icon (separate commit, exact message)

```
Change Tilawa Pro launcher icon to the mushaf+microphone icon
```

| # | Repo path | Local file | What changed |
|---|---|---|---|
| 1 | `tools/icon-mushaf.png` | same | **User-ordered icon change, NOT a repair file** — new mushaf+microphone icon (PNG 1254×1254 RGBA, 1,070,058 bytes), verified 4/4 in the report §12. Upload it in its own commit so the repair commit stays clean. |

### Do NOT upload (Pro)

- `assets/web/bundle.js` — rebuilt locally for verification only (1,040,811 bytes); **git-ignored**; CI rebuilds it in the "Build web bundle" step.
- `web/node_modules/` — created by `npm ci`; never uploaded.

### Build (Pro)

- `build-pro.yml` runs on **push to main** — the upload itself triggers the build. **Do NOT dispatch it manually.** Follow the push-triggered run to completion.
- Expected release: **"Tilawa Pro build 28"**, tag `pro-build-28`.
- Expected APK link: `https://github.com/ezzaldeenmansour123/Tilawa-Pro/releases/download/pro-build-28/Tilawa-Pro.apk` — verify HTTP 200 with a full download before delivering.
- Note: the new "ONNX I/O check (both tiers)" step downloads the full 67.8 MB model in CI (check-only, never bundled — `assets/models/` is not in `pubspec.yaml`).

## POC — Tilawa-PoC (9 files, one commit)

Local tree: `~/workspace/tilawa-poc/`

### Commit (exact message)

```
Tasmee' engine root fix (PoC): serve registry model paths + staged load + pre-flight
```

| # | Repo path | Local file | What changed |
|---|---|---|---|
| 1 | `lib/local_server.dart` | same | Same registry→flat mapping + 404 body with path. |
| 2 | `lib/webview_engine.dart` | same | Same pre-flight, stages, probe/`modelLoadMs` evidence, ready tier validation, identity meta. |
| 3 | `web/src/bridge.js` | same | Same tier pass-through, stage + probe posts (`window.TilawaPoc`). |
| 4 | `lib/screens/recitation_screen.dart` | same | Failed-load row wording. |
| 5 | `lib/model_manager.dart` | same | Pinned reference/WASM hashes; `referenceOk()` / `ortWasmVerified()`; strict `status()` (model + reference + WASM). |
| 6 | `lib/speech_engine.dart` | same | `ModelInfo` gains `referenceOk` / `wasmOk` fields. |
| 7 | `web/check_onnx_io.mjs` | same | **NEW** — identical to Pro. |
| 8 | `.github/workflows/poc.yml` | same | `node-smoke` downloads lite + full; new step "ONNX I/O check (both tiers)". |
| 9 | `test/local_server_test.dart` | same | +8 tests (same as Pro). |

### Do NOT upload (PoC)

- `assets/web/bundle.js` — rebuilt locally for verification only (1,040,811 bytes); **git-ignored**; CI rebuilds it.
- `web/node_modules/` — created by `npm ci`; never uploaded.
- No icon files — PoC has no icon tooling; its icon is untouched.

### Build (PoC)

- `poc.yml` is **workflow_dispatch only** — it does NOT run on push. After the upload, dispatch it manually on main with **tier = lite**.
- Expected release: **"Tilawa PoC 18 (lite)"**, tag `poc-18`.
- Expected APK link: `https://github.com/ezzaldeenmansour123/Tilawa-PoC/releases/download/poc-18/app-arm64-v8a-release.apk` — verify HTTP 200 with a full download before delivering.

## What to report back (per repo)

Commit SHA, run number + result (Success/Failed with the failing step), release tag, APK size + SHA-256, and the verified direct APK link. If a build fails, report the failing step and log excerpt — do not retry the same upload unchanged.

## Honest caveats for the parent's delivery message

- `flutter analyze` / `flutter test` were **NOT run locally** in this repair (no Flutter/Dart SDK on this machine — a prior claim that analyze ran clean is false). CI runs both before building; a CI failure there is a real gate, not a formality.
- The 16 new tests were added but **never executed** anywhere yet — CI executes them.
- The rebuilt `bundle.js` files were verified locally (tier fix present, smoke PASS), but the shipped bundle is whatever CI builds — the CI "Verify bundle.js inside APK" step is the final check.
- Nothing here proves tasmee' works on the phone. The phone protocol (§10 of the report) is still the gate: full-then-lite Al-Fatiha, a deliberate error, restart + airplane mode, then the 30-session protocol and a documented GO/NO-GO.
