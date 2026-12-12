# JSEP / WASM follow-up repair — Tilawa PRO implementation report

- **Date:** 2026-11-26 (Asia/Aden)
- **Tree:** `~/workspace/tilawa-pro-full/` ONLY. The original Tilawa repo, FULL MARK, SUNNATI and the PoC tree were not touched (PoC is a parallel worker's brief).
- **Trigger:** pro-build-28, lite tier — `No onnxruntime-web provider could run the model (webgpu: Failed to fetch dynamically imported module: http://127.0.0.1:41651/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs; wasm: previous call to 'initWasm()' failed.)`
- **Sources read first:** `~/workspace/tilawa/JSEP_WASM_FORENSICS_2026-11-26.md`, `~/workspace/tilawa/JSEP_WASM_TREE_AUDIT_2026-11-26.md`, `~/workspace/tilawa/TASMEE_ENGINE_REPAIR_REPORT_2026-11-26.md` (§3–§5). Every finding below was re-verified against the source it cites before being implemented.
- **Status: implemented + verified locally (dev environment only). Phone test still pending — nothing here proves tasmee' works on the S22 Ultra.**

## 1. Provider decision — KEEP the default `["webgpu", "wasm"]`; WebGPU is optional-only by construction

**Decision: do NOT force `providers: ["wasm"]`.** The bridge still passes no `providers`, so `@tilawa/core` uses its default `["webgpu", "wasm"]` (`web/node_modules/@tilawa/core/dist/runtime/web.js:38`, `const providers = o.providers ?? ["webgpu", "wasm"]`; the option exists in the type — `dist/runtime/web.d.ts:10,14`, `providers?: WebProvider[]` — it is deliberately left unset).

**Why a post-initWasm WebGPU failure cannot poison the wasm attempt** (decision procedure from the task, executed against `web/node_modules/onnxruntime-web/dist/` source + the built bundle):

1. Backend init order is initWasm FIRST, EP init SECOND — `lib/backend-wasm.ts:69-76` (`OnnxruntimeWebAssemblyBackend.init`): `initializeFlags(); await initializeWebAssemblyAndOrtRuntime(); await initializeOrtEp(backendName);`
2. The sticky `aborted` flag is set ONLY by the initWasm catch — `lib/wasm/proxy-wrapper.ts:81-92` (guard) and `:150-158` (non-proxy path: `catch (e) { aborted = true; throw e; }`). `initializeOrtEp` / `initEp` never sets it. A WebGPU failure inside `initEp` (no `navigator.gpu`, `requestAdapter()` null, `initJsep('webgpu')` throwing — `lib/wasm/wasm-core-impl.ts:120-165`) therefore leaves `initialized = true` and no poison behind.
3. The per-backend abort cache is per NAME — `onnxruntime-common/lib/backend-impl.ts:74-101` (`tryResolveAndInitializeBackend`: `backendInfo.aborted` is stored on the `webgpu` entry only). The `wasm` entry has its own `BackendInfo`; its `init("wasm")` re-enters `initializeWebAssemblyAndOrtRuntime()`, which returns immediately on `initialized`, then runs `initEp("wasm")` — which has no webgpu/webnn branch and never calls `initJsep` (`wasm-core-impl.ts`: JSEP init runs only for `epName === 'webgpu'` / `'webnn'`).
4. One shared singleton is registered under all four names (`lib/index.ts:39-45`: `registerBackend('webgpu', wasmBackend, 5)` … `('wasm', wasmBackend, 10)`), which is exactly why the OBSERVED failure poisoned: the webgpu attempt died inside the shared `initializeWebAssembly` (the missing `.jsep.mjs` dynamic import, `lib/wasm/wasm-utils-import.ts:284`), setting the module-level `aborted` before `initEp` ever ran. Once the JSEP files are served, `initializeWebAssembly` succeeds and that poisoning path is gone.

**Consequence:** with the JSEP files present, a webgpu failure can only happen after a successful initWasm, and the wasm attempt then proceeds cleanly. WebGPU stays tried-when-available (the phone's WebView does expose `navigator.gpu` — the pro-build-28 error proves a webgpu attempt happened, not a `navigator.gpu missing` skip) and wasm is the guaranteed fallback. Forcing `["wasm"]` would remove a working-when-available path for no safety gain. Documented in `web/src/bridge.js` (header comment) and in the env probe, which reports the provider list actually used (`["webgpu","wasm"]`).

## 2. Single-thread-path verdict — there is no separate single-threaded build; threads=1 on the same JSEP files

**Verdict, with evidence:**

- `web/node_modules/onnxruntime-web/dist/` contains ONLY threaded builds: `ort-wasm-simd-threaded.{jsep,asyncify,jspi,plain}.mjs/.wasm`. There is no `ort-wasm-simd.wasm`, no `ort-wasm.wasm`, no non-threaded file of any kind.
- `@tilawa/core` peer dependency blocks a downgrade: `web/node_modules/@tilawa/core/package.json:79-83` — `"peerDependencies": { "onnxruntime-node": ">=1.20.0", "onnxruntime-react-native": ">=1.20.0", "onnxruntime-web": ">=1.19.0" }`. Versions before 1.19 (which shipped single-threaded builds) would violate the peer range; 1.19+ ships threaded-only (verified for 1.30.0 from the dist listing above).
- The single-thread path is threads=1 on the SAME JSEP files: `lib/wasm/wasm-factory.ts:131-149` — `if (numThreads > 1 && !multiThreadSupported)` warns twice and sets `flags.numThreads = numThreads = 1`; initialisation proceeds. Filename selection (`wasm-utils-import.ts:284`) does not depend on thread count.
- `@tilawa/core` already forces that path when the page is not isolated: `dist/runtime/web.js:37` — `ort.env.wasm.numThreads = globalThis.crossOriginIsolated ? (o.threads ?? 1) : 1`.
- **Therefore a missing SharedArrayBuffer cannot produce a load failure** — only the missing JSEP files could, and did. `crossOriginIsolated` on the S22 Ultra WebView remains UNMEASURED; the bridge no longer assumes it (the old bridge.js comment claiming "the page IS cross-origin isolated" was removed as an unverified assumption) and the new env probe measures it before every load.

All JS/WASM files are onnxruntime-web 1.30.0, matching `web/package.json` (`onnxruntime-web: 1.30.0`, `@tilawa/core: 1.0.0-rc.1`, `onnxruntime-node: 1.30.0` dev).

## 3. JSEP pins — verified against jsDelivr, not the vendored copy alone

**Verification method (2026-11-26):** downloaded both files with curl from `https://cdn.jsdelivr.net/npm/onnxruntime-web@1.30.0/dist/<file>` into a scratch dir under `~/workspace` (`/tmp` is 100% full), computed size + SHA-256, and compared with the vendored `web/node_modules/onnxruntime-web/dist/` copies. Both matched byte-for-byte.

| File | Bytes | SHA-256 |
|---|---|---|
| `ort-wasm-simd-threaded.jsep.mjs` | 46,851 | `709853412fd1ffc34247af1e73569227b5b79629c5ca3f59cc39cf7e500e4947` |
| `ort-wasm-simd-threaded.jsep.wasm` | 28,312,028 | `3ad23231b5bd6d9dda55a7f84606315e0bf35b6750c28ee993c987c54cacab0f` |
| **Pair total** | **28,358,879 (~28.4 MB)** | — |

**REPLACE, not add:** the non-JSEP pair (`ort-wasm-simd-threaded.mjs` 24,381 B / `.wasm` 14,239,897 B) is never requested by the 1.30.0 "all" build (0 occurrences in `assets/web/bundle.js`; filename hardcoded in `wasm-utils-import.ts:284`), so it was replaced everywhere. Keeping both would have cost ~42.6 MB of runtime files for ~14.3 MB the loader never reads. New per-tier install totals (model + ref + runtime): lite 57,758,214 B (~57.8 MB, was ~43.7 MB), full 100,867,904 B (~100.9 MB, was ~86.8 MB) — a +14.1 MB increase per install, all of it files the loader actually requests.

## 4. Files changed (9 files + 2 new)

| File | What / why |
|---|---|
| `lib/features/recitation/model_manager.dart` | `kOrtWasmFiles` + `kOrtWasmAssets` REPLACED with the JSEP pair (pinned sizes + SHA-256 above). `download()` / `status()` / `ortWasmReady()` / `ortWasmVerified()` / `ortBytes()` all loop over `kOrtWasmAssets`, so they now download, gate and verify the JSEP files with no further code change. Header + `kOrtWasmFiles` comments rewritten: JSEP-only file list, REPLACE rationale, single-thread verdict (same files, threads=1), removal of the wrong "no SAB ⇒ engine cannot load" claim. |
| `tools/download_assets.py` | `ORT_WASM_FILES` + `ORT_WASM` REPLACED with the JSEP pair (same pins). Header comment updated with the same correction. Verified end-to-end: the script downloaded both JSEP files from jsDelivr and passed its own size+SHA checks (see §6). |
| `lib/features/recitation/webview_engine.dart` | Pre-flight loop now iterates `kOrtWasmAssets` and demands **HTTP 200 + exact pinned size per JSEP file** (was 200 + non-empty — a truncated `.wasm` passed the old check). New `case 'env-probe'`: stores the probe in `_lastEnvProbe`, debugPrints it, appends it to the session log. `case 'error'` now appends a one-line `_envProbeSummary` (isolation, SAB, GPU adapter, providers, threads, per-file JSEP statuses) to the failure so a failed load names its cause. `beginLog` records `'envProbe': _lastEnvProbe` in the session meta. `_lastEnvProbe` reset per `load()`. |
| `web/src/bridge.js` | Imports `runEnvProbe`; runs the probe BEFORE `loadWebModel` and posts `{type:'env-probe', probe}`; a genuinely unexpected probe throw is posted as `{type:'error', reason:'env-probe-failed'}` and aborts the load (a failed CHECK is data, an exploding probe is a named error). Load-error post now also carries `crossOriginIsolated`, `sharedArrayBuffer`, `gpuInNavigator`, `providers`, `threadsApplied`, `envProbe` (covers the case where the probe never posted). Header comment documents the provider decision + single-thread verdict; the stale "page IS isolated" comment is removed. `envProbe` is declared outside `try` so the `catch` can attach it. No `providers` passed (decision §1). |
| `web/src/env_probe.js` | **NEW.** `runEnvProbe({wasmPaths, threads, timeouts?})` — crossOriginIsolated; `typeof SharedArrayBuffer` + a LIVE check mirroring upstream `isMultiThreadSupported` exactly (`wasm-factory.ts:13-38`: construct, post through MessageChannel with NO transfer list, `WebAssembly.validate` the same shared-memory probe bytes); `"gpu" in navigator` + `requestAdapter()` guarded with a 3 s timeout (never hangs the load); provider list `["webgpu","wasm"]`; `threadsApplied` (isolated ? threads : 1); HEAD status of both JSEP files under `wasmPaths`. Each check is defensive (status strings, never throws); only a missing `wasmPaths` throws. Imports nothing — testable in Node. |
| `web/test-env-probe.mjs` | **NEW.** 8 Node unit tests for the probe with shims (no WebView): all-good env; not-isolated ⇒ threads 1; SAB absent; adapter null; adapter never resolves ⇒ timeout; JSEP 404 per file; fetch throwing; missing wasmPaths throws. Exit 0 = all pass. |
| `web/check_onnx_io.mjs` | Extended with a **chained second inference run** (step 5): same silence-shaped `x` (padValue), states fed from run 1's `new_<state>` outputs — exactly how the listener chains steps — with outputs re-verified; plus **log_probs probability validity** (step 6, both runs): finite, ≤ 0, per-frame exp() sums ≈ 1, and proof the chained states moved from zero (real stateful computation). Header now states explicitly that this validates the MODEL via onnxruntime-node/CPU, NOT the WebView backend (never loads onnxruntime-web, never touches wasmPaths/JSEP/WebView/SAB/`navigator.gpu`), and that the script makes no network requests (local `--model`/`--manifest` only; runtime likewise loads everything from the localhost server). Note, honestly: the pre-existing script ALREADY ran a real inference (warmup probe + output verification); this change extends it to chained multi-step inference, it does not introduce real inference. |
| `lib/features/recitation/local_server.dart` | **No code change** (verified: the `/ort/` branch is generic — `File('${_modelDir.path}$path')` — so it serves the JSEP pair the moment the files exist; the pro-build-28 404 was a missing FILE, not a missing route). Comments only: `/ort/` comment names the JSEP pair and records the verification; the COOP/COEP comment's wrong claim ("the loader 404s whenever numThreads == 1") is corrected to the 2026-11-26 position (isolation enables threads > 1, it is not what makes the engine load). |
| `.github/workflows/build-pro.yml` | Node-smoke step now also runs `node test-env-probe.mjs` (gates the build like the smoke test). No change to the ONNX I/O step (already runs both tiers) or to the network-security-config step. |
| `test/model_manager_test.dart` | Pinned-constants test updated to the JSEP names/sizes/full SHA-256 values + `kOrtWasmTotalBytes == 28358879`. The `ortWasmReady`/`ortWasmVerified` groups loop over `kOrtWasmAssets`, so they now exercise the JSEP list (28 MB fixture writes). |
| `test/local_server_test.dart` | setUp writes both JSEP files. NEW: "serves the JSEP pair from /ort/<version>/" (200 + right bytes + MIME `text/javascript`/`application/wasm` + COOP header) and "missing JSEP file is a clean 404 naming the path". NEW in the pre-flight-contract group: JSEP 200 + exact-size pass, JSEP wrong-size failure naming URL + expected/actual, JSEP 404 failure naming URL + status. The old non-JSEP `/ort/` fixtures stay as generic-branch fixtures. |
| `assets/web/bundle.js` | Rebuilt (`npm run build`): 1,043,511 bytes, SHA-256 `98639212bc80d530ca9261643a4bf48cadc8bafd4d82bd2b592a1b4d27e36688` (was 1,040,811). Git-ignored, rebuilt by CI — not a file to upload. |

**Untouched, as required:** applicationId, signing/keystore, Quran DB/text, icon (already changed in pro-build-28), `pubspec.yaml`, no `android:usesCleartextTraffic` anywhere (the only occurrence in the tree is a comment in `build-pro.yml` explaining why it is NOT used; the scoped loopback network config is unchanged), no UI redesign, no deleted features.

## 5. Verification results (all local, dev environment only)

| Check | Result |
|---|---|
| JSEP pins vs jsDelivr | `.jsep.mjs` 46,851 B / SHA `70985341…` and `.jsep.wasm` 28,312,028 B / SHA `3ad23231…` — byte-identical to the vendored `node_modules` copies (curl from `cdn.jsdelivr.net/npm/onnxruntime-web@1.30.0/dist/`, SHA-256 compared). |
| `tools/download_assets.py --tier lite` + `--tier full` | Exit 0. Both tiers downloaded + SHA-verified, incl. both JSEP files from jsDelivr (`OK …jsep.mjs (46851 bytes, sha256 709853412fd1…)`, `OK …jsep.wasm (28312028 bytes, sha256 3ad23231b5bd…)`). Second tier run re-used the cached verified files. Files landed in local `assets/models/` (dev verification only; not in `pubspec.yaml`, never in the APK). |
| `npm run build` (web/) | Exit 0. `bundle.js` 1,043,511 bytes (was 1,040,811; +2,700 from the probe code). |
| `node web/smoke-bundle.mjs` | **PASS** (exit 0): bundle evaluated cleanly; `window.TilawaPro` exposes `init, startSession, stopSession, dispose`. |
| `node web/test-env-probe.mjs` | **ALL 8 PASS** (exit 0): all-good env; not-isolated ⇒ threads 1; SAB absent; adapter null; adapter timeout; JSEP 404 per file; fetch throwing; missing wasmPaths throws. |
| `node --check` | OK on all 6 JS files (bridge, env_probe, build, smoke-bundle, check_onnx_io, test-env-probe). |
| `node check_onnx_io.mjs --tier lite` | **PASS** (exit 0). Session creation 1,045 ms; 75/75 I/O match (`x` [1,45,80] + 74 states; `log_probs` + 74 `new_*`); warmup probe run 25 ms, `log_probs` [1,8,43] (8 frames × vocab 43); **chained run 21 ms**, `log_probs` [1,8,43]; warmup log_probs finite, max −0.0005, worst per-frame exp-sum error 1.52e-7; chained max −0.0004, error 1.35e-7; chained states moved from zero inputs. Warnings 0, failures 0. |
| `node check_onnx_io.mjs --tier full` | **PASS** (exit 0). Session creation 1,568 ms; 99/99 I/O match (`x` + 98 states); warmup probe run 38 ms, `log_probs` [1,8,43]; **chained run 43 ms**, `log_probs` [1,8,43]; warmup log_probs finite, max −0.0004, error 1.52e-7; chained max −0.0016, error 1.65e-7; chained states moved from zero. Warnings 0, failures 0. |
| `flutter analyze` / `flutter test` | **NOT RUN — no Flutter/Dart SDK exists on this machine** (`which flutter`/`which dart` find nothing). The 5 new Dart tests (2 JSEP serving + 3 JSEP pre-flight) and the updated pinned-constants test are added but unexecuted; CI (`flutter analyze` + `flutter test` in `build-pro.yml`) is the gate. This is stated honestly, as required. |
| Bundle content check | Rebuilt bundle contains the `env-probe` post and the JSEP filenames; no remaining references to the retired non-JSEP files in app source except deliberate comments (retirement notes in `model_manager.dart`) and the generic `/ort/` fixtures in `test/local_server_test.dart`. |

## 6. What is still untested (phone test required)

- **Everything on the device.** No real tasmee' session, no WebView load of the JSEP files, no `crossOriginIsolated`/`requestAdapter()` measurement on the S22 Ultra, no microphone session, no offline/airplane-mode run. The env probe exists precisely to report the first three on the next phone test.
- Whether the WebView actually reports `crossOriginIsolated === true` (determines threads 1 vs 2–4; either way the same JSEP files load, per §2).
- Whether `requestAdapter()` returns an adapter in this WebView (determines webgpu vs wasm backend; wasm is the guaranteed fallback either way, per §1).
- Whether the downloaded JSEP `.wasm` instantiates cleanly in this WebView (SIMD check, worker spawn, `_OrtInit`) — the next gates after the `.mjs` import; never exercised on-device.
- The 5 new + 1 updated Dart tests have not run anywhere yet (no SDK locally); CI must run them before the build is trusted.
- Phone protocol (from the earlier repair report, still the acceptance bar): Al-Fatiha full then lite, deliberate error, restart + airplane mode, 6 engine questions — acceptance is real voice tasmee' working offline, not just no error messages.

## 7. Notes / caveats for the coordinator

- The local `assets/models/` download (models + manifests + ref + JSEP pair, ~121 MB) was created only to run the I/O check here. It is not in `pubspec.yaml` and is never shipped in the APK; CI downloads its own copy. Leave it or delete it at upload time — it does not affect the build.
- The probe's per-file JSEP HEAD fetch runs inside the page on every `init()`; the `.wasm` HEAD is cheap (no body). Dart's pre-flight (full GET + exact size) remains the load gate; the probe is diagnostic only and never blocks a load when it succeeds.
- If the probe itself throws unexpectedly, the bridge posts it as an error and aborts the load — this is the task's specified behaviour ("post the failure as the error"), chosen over proceeding blind. Each individual check is defensive, so this path should only trigger on genuine breakage.
- `~/workspace/tmp-jsep` (jsDelivr verification scratch) was deleted after verification; its contents duplicated `assets/models/ort/1.30.0/`.
