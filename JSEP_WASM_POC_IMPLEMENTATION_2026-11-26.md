# JSEP / WASM follow-up repair — Tilawa PoC implementation report

- **Date:** 2026-11-26 Asia/Aden
- **Tree:** `~/workspace/tilawa-poc/` ONLY. The original Tilawa repo, FULL MARK,
  SUNNATI, and the Pro tree were not touched (a parallel worker handles Pro
  with the same brief; a verifier cross-checks both trees afterward).
- **Trigger:** pro-build-28, lite tier:
  `No onnxruntime-web provider could run the model (webgpu: Failed to fetch
  dynamically imported module: http://127.0.0.1:41651/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs;
  wasm: previous call to 'initWasm()' failed.)`
- **Status: implemented and verified locally; phone test still pending.**
  Nothing here proves tasmee' works on the S22 Ultra — that needs the
  on-device protocol (see §8).
- **Sources read first:** `~/workspace/tilawa/JSEP_WASM_FORENSICS_2026-11-26.md`,
  `~/workspace/tilawa/JSEP_WASM_TREE_AUDIT_2026-11-26.md`,
  `~/workspace/tilawa/TASMEE_ENGINE_REPAIR_REPORT_2026-11-26.md` (§3–§5).
  Every finding below was re-verified against the PoC source before acting
  on it; file:line citations are to the PoC tree unless stated otherwise.

---

## 1. Provider decision: KEEP the default `["webgpu", "wasm"]` — WebGPU optional-by-design

**Decision: do NOT force `providers: ["wasm"]`.** The bridge deliberately
passes no `providers` option, so `@tilawa/core`'s default
`["webgpu", "wasm"]` runs. WebGPU is tried first when `navigator.gpu`
exists; wasm is the guaranteed fallback; tasmee' must work with WebGPU
absent — and it does, because a webgpu failure *after* successful WASM
initialisation cannot poison the wasm attempt.

### 1a. The question, split in two

The task's decision procedure hinges on one distinction the forensics
report already drew but which decides the fix: **where** does the webgpu
attempt fail?

- **Failure INSIDE `initializeWebAssembly` (shared, provider-agnostic) —
  POISONS.** This is the observed failure: the dynamic `import()` of the
  missing `.jsep.mjs` threw, the outer `aborted` flag was set, and the
  wasm attempt threw `previous call to 'initWasm()' failed` at the guard
  without retrying.
- **Failure in `initializeOrtEp('webgpu')` AFTER `initializeWebAssembly`
  succeeded — DOES NOT POISON.** This is the case the procedure asks
  about, and the source reading says it is clean.

### 1b. Evidence (read from `web/node_modules/onnxruntime-web/`, 1.30.0)

1. **Init order is shared-then-EP-specific** —
   `lib/backend-wasm.ts:69-76` (`OnnxruntimeWebAssemblyBackend.init`):
   `initializeFlags()` → `initializeWebAssemblyAndOrtRuntime()` ("initWasm")
   → `initializeOrtEp(backendName)`. The EP step runs only after initWasm
   succeeds.
2. **The poison flag lives only in the initWasm path** —
   `lib/wasm/proxy-wrapper.ts:81-92` (guards: `if (aborted) throw new
   Error("previous call to 'initWasm()' failed.")`) and `:150-158`
   (non-proxy branch: `aborted = true` set **only** in the `catch` around
   `initializeWebAssembly(env.wasm)` / `core.initRuntime(env)`). Once
   `initialized` is true, later calls return immediately at `:82-84`.
   Nothing in `initializeOrtEp` touches `aborted` or `initialized`.
3. **The wasm EP has no JSEP/WebGPU branch** —
   `lib/wasm/wasm-core-impl.ts:104-160` (`initEp`): `initJsep` is called
   only for `epName === 'webgpu'` (`:152-155`) and `'webnn'` (`:157-159`).
   For `'wasm'`, `initEp` runs `getInstance().asyncInit?.()` and returns —
   a failed `requestAdapter()`, a null adapter, or a failed JSEP WebGPU
   init cannot affect it, because that code never runs on the wasm path.
4. **The per-backend abort cache is per name** —
   `node_modules/onnxruntime-common/lib/backend-impl.ts:74-101`
   (`tryResolveAndInitializeBackend`): a failed `webgpu` entry is cached
   as `aborted` under the name `'webgpu'` only; the `'wasm'` entry is a
   separate `BackendInfo` with its own flags. The shared singleton
   (`lib/index.ts:39-45`, one `wasmBackend` registered as webgpu/webnn/
   cpu/wasm) is what made the initWasm failure shared — and initWasm is
   exactly what a post-initWasm EP failure does **not** touch.
5. **The core's loop** —
   `node_modules/@tilawa/core/dist/runtime/web.js:38-54` (`loadWebModel`):
   `const providers = o.providers ?? ["webgpu", "wasm"]`, each attempted
   as a separate single-provider `InferenceSession.create`. The bridge
   passes no `providers` (`web/src/bridge.js`, `loadWebModel` call), so
   the default runs.

### 1c. Consequence

- With the JSEP files served, the observed failure mode disappears: the
  webgpu attempt's initWasm succeeds (same files, same loader), and any
  *later* webgpu failure (no adapter, JSEP kernel failure at warmup) is
  contained to the webgpu attempt; the loop then tries wasm on a healthy,
  already-initialised runtime.
- Forcing `["wasm"]` would have removed the (unproven but possible) GPU
  path for no safety gain, and would **not** have fixed the observed
  failure on its own — the wasm attempt uses the same JSEP build and
  would have 404'd identically. The fix for the observed failure is the
  JSEP files (§3), not the provider order.
- Residual, stated honestly: if `initializeWebAssembly` itself fails for
  any *other* reason (e.g. SIMD unsupported in the WebView), the wasm
  attempt is still poisoned — but that is a total runtime failure, not a
  provider-ordering issue, and no provider list can work around it. The
  early probe (§5) is what names that cause on the phone.
- WebGPU on the S22 Ultra remains **unproven** (adapter never requested,
  because initWasm failed first). If the phone test shows webgpu failing
  after initWasm, wasm still runs — that is the design, and the session
  log's `backend` field will show which one actually ran.

---

## 2. Single-thread-path verdict: NO separate single-threaded build exists

**Verdict: there is no single-threaded build to switch to, and none is
needed. The single-thread path is the SAME JSEP files with
`numThreads = 1`.**

### Evidence

1. **Dist listing** (`web/node_modules/onnxruntime-web/dist/`): the only
   WASM pairs are `ort-wasm-simd-threaded.{asyncify,jsep,jspi,}` +
   plain `ort-wasm-simd-threaded` — four variants, **all threaded**.
   No `ort-wasm-simd.wasm`, no `ort-wasm.wasm`, no non-threaded file of
   any name exists in 1.30.0.
2. **Filename selection does not depend on thread count** —
   `lib/wasm/wasm-utils-import.ts:280-305` (`importWasmModule`): the
   filename is chosen from build flags only
   (`!DISABLE_JSEP → 'ort-wasm-simd-threaded.jsep.mjs'`), never from
   `numThreads`. Verified against the built bundle: `bundle.js` contains
   `ort-wasm-simd-threaded.jsep.mjs` (1×) and `.jsep.wasm` (2×), and the
   non-JSEP filenames **0× each**.
3. **The fallback is warn-and-continue, not a different file** —
   `lib/wasm/wasm-factory.ts:131-149`: `if (numThreads > 1 &&
   !multiThreadSupported)` → two `console.warn`s and
   `flags.numThreads = numThreads = 1`. Initialisation proceeds
   single-threaded; with `numThreads === 1` no PThread workers are
   spawned (`wasm-factory.ts:179-184`).
4. **The core forces threads = 1 when not isolated** —
   `node_modules/@tilawa/core/dist/runtime/web.js:37`:
   `ort.env.wasm.numThreads = globalThis.crossOriginIsolated ?
   (o.threads ?? 1) : 1`. So on a non-isolated page the loader already
   runs the JSEP files single-threaded; `crossOriginIsolated === false`
   cannot produce the observed error and `=== true` cannot fix it.
5. **A downgrade is blocked** — `@tilawa/core` peer dependency
   (`web/node_modules/@tilawa/core/package.json:79-83`):
   `"onnxruntime-web": ">=1.19.0"` (with `onnxruntime-node >=1.20.0`).
   1.19+ ships threaded builds only, so no older onnxruntime-web with
   single-threaded files satisfies the peer range. Downgrading is
   documented here as blocked, not attempted.

### Corrections to stale claims

- The poc-10 comment in `web/src/bridge.js` ("the page IS cross-origin
  isolated and SharedArrayBuffer works") was never measured on-device —
  rewritten to the verified facts, and the probe (§5) now measures it.
- The comment in `lib/local_server.dart` ("the loader 404s on
  [single-threaded files] whenever numThreads == 1") was wrong — the
  loader requests the JSEP pair regardless of thread count. Rewritten.
- All JS/WASM files are onnxruntime-web **1.30.0**, matching
  `web/package.json` (`onnxruntime-web: 1.30.0`,
  `@tilawa/core: 1.0.0-rc.1`, `onnxruntime-node: 1.30.0` dev).

---

## 3. JSEP pair: pinned from jsDelivr, verified byte-identical

### Pins (the contract — also in code)

| File | Bytes | SHA-256 |
|---|---|---|
| `ort-wasm-simd-threaded.jsep.mjs` | 46,851 | `709853412fd1ffc34247af1e73569227b5b79629c5ca3f59cc39cf7e500e4947` |
| `ort-wasm-simd-threaded.jsep.wasm` | 28,312,028 | `3ad23231b5bd6d9dda55a7f84606315e0bf35b6750c28ee993c987c54cacab0f` |
| **Pair total** | **28,358,879 (~28.4 MB)** | — |

### Verification method (not trusting the vendored copy alone)

1. Downloaded both files with `curl` from the jsDelivr source itself:
   `https://cdn.jsdelivr.net/npm/onnxruntime-web@1.30.0/dist/ort-wasm-simd-threaded.jsep.mjs`
   and `.../ort-wasm-simd-threaded.jsep.wasm` (2026-11-26).
2. `sha256sum` + `ls -l` on the downloads: sizes and SHAs as in the table.
3. `cmp` against the vendored copies in
   `web/node_modules/onnxruntime-web/dist/`: **both byte-identical**
   (`MJS-IDENTICAL`, `WASM-IDENTICAL`). The audit's unpinned §6.3 values
   are confirmed exactly.
4. Independent re-verification through the app's own download path:
   `tools/download_assets.py` (updated, §4) downloaded both files from
   the same jsDelivr URLs into `~/workspace/tmp-poc-models/ort/1.30.0/`
   and its new size+SHA check passed; a second run reported both as
   cached-OK via the same check. `sha256sum` on those files matches the
   table again.
5. The downloaded copies persist at
   `~/workspace/tmp-poc-models/ort/1.30.0/` for re-checking. (Note: the
   first scratch dir `~/workspace/tmp-jsep/` disappeared during the
   session — possibly cleaned by another process; the verification output
   was captured in full and the files were re-verified from
   `tmp-poc-models`, so the pins do not depend on it.)

### REPLACE, not add

The non-JSEP pair is **replaced** everywhere (download lists, status
checks, pre-flight). Justification, with citation: the 1.30.0 "all"
build never requests it — filename selection in
`wasm-utils-import.ts:284` yields only the JSEP name, and the built
`bundle.js` contains the non-JSEP `.mjs`/`.wasm` filenames 0 times
each. Keeping both would download ~14.3 MB the loader never asks for
and would re-introduce the exact failure mode of pro-build-28 (gates
checking files the loader never requests). Size impact of the swap:
old pair 14,264,278 B → new pair 28,358,879 B, **net +14,094,601 B**
per install. Per-tier installed totals (model + reference + runtime):
lite 43,663,613 B → **57,758,214 B (~57.8 MB)**; full 86,773,303 B →
**100,867,904 B (~100.9 MB)**.

---

## 4. Files changed (PoC tree only)

| File | What changed and why |
|---|---|
| `lib/model_manager.dart` | `kOrtWasmFiles` and `kOrtWasmAssets` now name the JSEP pair with the §3 pins (sizes + SHA-256). `download()` → `_downloadOrtWasm()`, `ortWasmReady()` (size) and `ortWasmVerified()` (size + SHA) therefore gate on the files the loader actually requests; `status()` can no longer report «جاهز» while the JSEP pair is absent. Stale comments rewritten (the old "threaded build needs SAB / COI" block now states the §2 verdict: same JSEP files run with threads = 1). No logic change beyond the lists — every consumer reads the constants. |
| `tools/download_assets.py` | `ORT_WASM_FILES` replaced with the JSEP pair; new `ORT_WASM` dict pins sizes + SHAs; new `check_ort_file()` (size + SHA); the download loop now **verifies** a cached file instead of trusting existence, and re-downloads on any mismatch. Verified end-to-end (§6). |
| `lib/webview_engine.dart` | Pre-flight loop now iterates `kOrtWasmAssets` and demands **HTTP 200 + the exact pinned size** of EACH JSEP file (was: 200 + non-empty over `kOrtWasmFiles`). New `case 'env-probe'` handler (§5): stores `_lastEnvProbe`, logs it, appends to the session log when open. New `_envProbeSummary()` appended to load-failure messages so a failed load names its cause in the UI-visible error. `beginLog` meta gains `'envProbe': _lastEnvProbe` (null = probe never arrived, i.e. stale bundle — recorded, not assumed). `_lastEnvProbe` reset in `load()`; public getter `lastEnvProbe`. |
| `web/src/bridge.js` | New `probeEnvironment()` + `checkServedFile()` + `JSEP_FILES` + `PROVIDERS` (§5); `init()` runs the probe **before** `loadWebModel` and posts `{type:'env-probe'}`. The `catch` now appends environment facts to the error message. Stale poc-10 comment rewritten with the §2 verdict and the §1 provider decision (no `providers` option passed — default kept, on purpose). `probeEnvironment` exposed as `window.TilawaPoc.probeEnvironment` so it is callable/testable without a model load. |
| `lib/local_server.dart` | **No route change** (verified: the generic `/ort/` branch already serves any path under `<modelDir>/ort/` — the 404 was missing-file, not missing-route). Two comments corrected: the isolation comment (the "404s when numThreads == 1" claim was wrong — see §2) and the `/ort/` branch (notes it serves the JSEP pair as soon as the files are downloaded, with `text/javascript` / `application/wasm` MIME). |
| `web/check_onnx_io.mjs` | Extended (see §6): second **chained** inference run feeding run-1 `new_*` outputs back as state inputs, plus all-finite `log_probs` checks on both runs. Header now states explicitly that this validates the MODEL on onnxruntime-node/cpu, **not** the WebView backend (no WASM, no wasmPaths, no JSEP, no WebView, no `navigator.gpu`). |
| `web/smoke-bundle.mjs` | `probeEnvironment` added to expected bridge methods; new probe-shape assertion after evaluation (runs the real probe in Node and checks keys/values — see §6). |
| `test/local_server_test.dart` | Fixtures replaced with the JSEP pair; WASM test now fetches the JSEP files and checks MIME (`application/wasm`, `text/javascript`) + COOP header; new test: missing JSEP file 404s cleanly; pre-flight group gains 3 JSEP contract tests (exact-size pass, wrong-size failure naming URL + expected/actual, missing-file 404 naming URL + status). |
| `test/jsep_contract_test.dart` | **New.** Pure-constant assertions, no WebView/network/disk: `kOrtWasmFiles` is exactly the JSEP pair (and does NOT contain the non-JSEP names), `kOrtWasmAssets` pins the §3 sizes + SHAs, total 28,358,879 B, version 1.30.0 + base URL. |
| `assets/web/bundle.js` | Rebuilt from the edited bridge (`npm run build`); 1,042,931 bytes. Git-ignored build artifact — CI rebuilds it; committed here only as the locally verified output. |

**Untouched, as required:** applicationId, signing, Quran DB/text,
`pubspec.yaml`, icon (PoC has no icon tooling — left alone), network
security config (still scoped localhost only; no `usesCleartextTraffic`),
all features, all UI. No file outside `~/workspace/tilawa-poc/` (except
the report itself and scratch dirs under `~/workspace/`) was modified.

---

## 5. Early diagnostics (new)

### Bridge side — `web/src/bridge.js`, `probeEnvironment(opts)`

Runs **before** `loadWebModel` in `init()`; posts
`{type: 'env-probe', probe}` to Dart. Fields:

- `crossOriginIsolated` (boolean, `globalThis.crossOriginIsolated`).
- `sharedArrayBuffer`: `typeof SharedArrayBuffer`.
- `sabLive`: live probe — constructs `SharedArrayBuffer(1)` and posts
  it through a `MessageChannel`, the same shape as ORT's
  `isMultiThreadSupported` (`wasm-factory.ts:13-38`). `typeof` alone
  proves nothing; this distinguishes "no SAB" from "SAB present".
  (Found during verification: an unclosed `MessageChannel` keeps a
  Node process alive — the smoke run printed its final line but never
  exited. Both ports are now closed in a `finally`; see §6.)
- `webgpu`: `{inNavigator: 'gpu' in navigator, available:
  typeof navigator.gpu !== 'undefined' && !== null, adapter}` —
  `requestAdapter()` awaited with a 3 s race timeout (`'ok' | 'null' |
  'error:…' | 'timeout' | 'skipped'`). Presence of `navigator.gpu`
  alone proves nothing about the adapter; this measures the adapter.
- `providers`: `['webgpu', 'wasm']` — the list that will be used (§1).
- `threadsRequested` / `threadsApplied`: requested 2–4 from
  `hardwareConcurrency`, applied `crossOriginIsolated ? threads : 1`
  (the core's rule, `web.js:37`).
- `jsep`: per-file `{status, contentLength}` from a **headers-only**
  fetch under `wasmPaths` (fetch resolves on headers; the body is
  cancelled immediately, so the 28 MB `.wasm` is never downloaded by
  the probe). 5 s abort timeout per file; files fetched in parallel.
  `'not-checked (no wasmPaths)'` when no prefix is given.
- `probeError` if the probe itself throws.

The probe never blocks the load path when it succeeds (each sub-check
is guarded/timeout-bounded; the measured probe against a real server
took **47 ms**, §6). If the probe itself fails, the failure is posted
as the probe result and `init()` continues.

### Dart side — `lib/webview_engine.dart`

- `case 'env-probe'`: stores the payload in `_lastEnvProbe`
  (reset per `load()`), `debugPrint`s it, appends it to the open
  session log if any.
- `case 'error'`: appends `_envProbeSummary()` — one line
  (`crossOriginIsolated=… SAB=…(live|not-live) gpu=…/adapter=…
  <jsep file>:HTTP<status> … threads=…`) — to the failure message, so
  the UI-visible error names the cause. If no probe ever arrived, the
  summary says so (stale bundle — itself the diagnosis).
- `beginLog` meta gains `'envProbe'`, so a session log carries the
  pre-load environment. The bridge's `catch` also appends the same
  facts (`crossOriginIsolated`, `SharedArrayBuffer`,
  `gpuInNavigator`, `providers`) to its error string, covering a probe
  that was lost in transit.

---

## 6. Verification results (all run locally, 2026-11-26)

`/tmp` is 100% full (other chats' data — not deleted, per instructions);
all scratch went under `~/workspace/tmp-poc-models`,
`~/workspace/tmp-poc-host`, `~/workspace/tmp-probe-test`.

### Bundle + smoke

- `node --check`: `web/src/bridge.js`, `web/check_onnx_io.mjs`,
  `web/smoke-bundle.mjs` — all OK. Python `ast.parse` on
  `tools/download_assets.py` — OK.
- `npm run build` (web/): **exit 0**, `assets/web/bundle.js`
  **1,042,931 bytes** (was 1,040,811 — the probe code). Bundle
  contains `probeEnvironment`, `env-probe`, and the JSEP filenames.
- `node smoke-bundle.mjs`: **PASS, exit 0** — bundle evaluates cleanly;
  `window.TilawaPoc` exposes `init, startSession, stopSession, dispose,
  probeEnvironment`; the probe ran in Node and returned the expected
  shape:
  `{"crossOriginIsolated":false,"sharedArrayBuffer":"function",
  "sabLive":true,"webgpu":{"inNavigator":true,"available":false,
  "adapter":"skipped"},"providers":["webgpu","wasm"],
  "jsep":"not-checked (no wasmPaths)"}`.
  (`inNavigator:true` here is a shim artifact — the shim defines
  `gpu: undefined`, so the key exists; `available:false` is the true
  signal, and the probe reports both separately for exactly this reason.)
- **Defect found and fixed during verification:** the first smoke run
  printed `PROBE SMOKE OK` but the process never exited (the
  `SMOKE-EXIT=` line never printed; the process had to be killed with
  SIGTERM). Cause: the probe's `MessageChannel` ports were left open,
  which keeps a Node event loop alive. Fix: both ports closed in a
  `finally` in `probeEnvironment()`. Rebuilt + re-ran: **exits cleanly,
  total 2.2 s, exit 0**. In the WebView the page lifetime makes this
  moot, but closing is correct everywhere.

### Probe against a real server (one-off harness, `~/workspace/tmp-probe-test/probe_harness.mjs`)

- Served the real JSEP files from `tmp-poc-models/ort/1.30.0/` over
  `http://127.0.0.1`, called the **built bundle's**
  `probeEnvironment({wasmPaths})`: **PASS, exit 0, probe took 47 ms** —
  both files `HTTP 200` with exact pinned `contentLength`s
  (46,851 / 28,312,028). The 47 ms total proves the probe reads headers
  only and does not download the 28 MB body.

### `download_assets.py` (new JSEP path, exercised for real)

- `--tier lite` then `--tier full` to `~/workspace/tmp-poc-models`:
  **exit 0**. Both JSEP files downloaded from jsDelivr and passed the
  new size+SHA check; the second run reported both as cached-OK via the
  same check. Models + manifests + reference also verified
  (lite 24,650,054 B SHA `4974de78…`, full 67,759,744 B SHA `714e98ad…`,
  ref 4,749,281 B / 6,236 ayahs).

### ONNX I/O check — real inference, both tiers independently

`web/check_onnx_io.mjs` (extended: chained second run + finite checks).
Note: this was already a real inference run before this repair (probe
run + output verification); the extension adds the chained step and the
finite-value checks. It runs onnxruntime-node/cpu — it validates the
**MODEL**, not the WebView backend (stated in the script header).

| Tier | Session | I/O | Probe run (x=padValue, states=0) | Chained run (states from run 1) | `log_probs` | Exit |
|---|---|---|---|---|---|---|
| lite | created OK, 1,002 ms | 75/75 | OK, 29 ms | OK, 31 ms | `[1,8,43]`, 344 values, all finite (both runs) | **0 PASS** |
| full | created OK, 1,529 ms | 99/99 | OK, 38 ms | OK, 37 ms | `[1,8,43]`, 344 values, all finite (both runs) | **0 PASS** |

Both: 0 warnings, 0 failures. Manifests: lite `spliced-clean-lite`,
`window=45 mels=80 padValue=-23.0259 vocab=43 states=74`; full
`spliced-clean`, `states=98`.

### No CDN / external links at runtime

- `bridge.js`: no `http` URL except localhost/127.0.0.1 references
  (all fetches use the Dart-supplied localhost `wasmPaths` /
  `referenceUrl` / `modelUrl`).
- `check_onnx_io.mjs`: no `http` URL at all (reads model + manifest
  from local disk paths).

### Tests added

- `test/jsep_contract_test.dart` (**new**, 4 tests): JSEP file list,
  pinned sizes + SHAs, pair total, version/base URL.
- `test/local_server_test.dart` (+4 tests, fixtures swapped to JSEP):
  JSEP serving + MIME + COOP; missing-JSEP 404; JSEP pre-flight
  exact-size pass / wrong-size failure / missing-file 404.
- `web/smoke-bundle.mjs`: probe-shape assertion (runs the real probe).
- **Not run locally:** `flutter analyze` / `flutter test` — there is
  **no Flutter/Dart SDK on this machine** (`which flutter dart`:
  nothing). This is stated honestly, as before: CI (`poc.yml`, which
  runs `flutter test` + `flutter analyze` + `npm run build` + smoke +
  ONNX I/O) is the gate for the Dart side. The Dart edits are
  constant-list swaps, one new `switch` case, one helper method, and
  one meta field — all reviewed in place (§4), but not compiled here.

---

## 7. What the verifier should cross-check against the Pro tree

- Same provider decision (keep default `["webgpu","wasm"]`) with the
  same citations — the decision procedure must yield the same answer
  from the same library sources.
- Same JSEP pins (sizes + SHA-256, §3) and the same REPLACE (not add)
  of the non-JSEP pair.
- Same single-thread verdict (same JSEP files, threads = 1) and the same
  peer-dependency block on downgrade (`@tilawa/core` requires
  `onnxruntime-web >=1.19.0`).
- Same probe fields and the same pre-flight contract (HTTP 200 + exact
  pinned size per JSEP file).
- Naming deltas are expected: PoC uses `window.TilawaPoc`,
  `lib/webview_engine.dart`, `_failLoad`, flat `lib/` layout; Pro uses
  its own equivalents.

---

## 8. Still untested (phone test required — nothing here closes the repair)

1. **Any real tasmee' session on the S22 Ultra.** No load, no
   `loadWebModel`, no session, no microphone, no WebView behaviour was
   exercised here — there is no Android SDK or device on this machine.
   The acceptance test is the existing phone protocol (Al-Fatiha full
   then lite, deliberate error, restart + airplane mode, 6 engine
   questions) on the next PoC build (poc-19), with the new env-probe
   in the session log as the first thing to read if it fails.
2. **Whether the JSEP `.wasm` instantiates cleanly in this WebView**
   (SIMD check, worker spawn, `_OrtInit`) — the next two gates after
   the `.mjs` import; never exercised on-device.
3. **Whether `crossOriginIsolated === true` is actually achieved** by
   the COOP+COEP+CORP headers in this WebView — the probe now measures
   it; the value is still unknown until a phone load reports it.
4. **Whether `requestAdapter()` returns an adapter** on this device —
   the probe measures it; unproven until a phone load.
5. **Whether a failed dynamic `import()` fires `onWebResourceError`**
   in `webview_flutter`** — still unverified; the probe + pre-flight
   now make that channel non-essential for diagnosis.
6. **`flutter analyze` / `flutter test`** — not run here (no SDK); CI
   is the gate. The 8 new/changed Dart tests are added but unexecuted
   locally.
7. **The old non-JSEP files already on a user's device** (downloaded by
   earlier builds) are now orphaned — harmless (~14.3 MB, never
   requested), but no cleanup step removes them; `status()` no longer
   counts them. Flag for the parent if cleanup is wanted.

---

## 9. Notes for the parent

- Three unrelated `MEMORY.md` changes arrived during this session (SUNNATI
  hadith-kg decision 01:43, an OpenITI condition 01:48, and the user's
  01:50 "prepare, will return in a few hours" note, all from another
  thread). Noted, not acted on — outside this task's scope.
- The first scratch dir `~/workspace/tmp-jsep/` vanished mid-session;
  pins were re-verified from `~/workspace/tmp-poc-models/ort/1.30.0/`
  (§3 step 4). No action needed.
- Scratch dirs kept under `~/workspace/` (not `/tmp`, which is full):
  `tmp-poc-models/` (models + JSEP files, ~120 MB),
  `tmp-poc-host/` (host-layout copies for the I/O check),
  `tmp-probe-test/` (probe harness). Safe to delete after the verifier
  is done; the pins live in code + this report.
