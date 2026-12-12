# Tilawa Pro — Tasmee' Engine Repair Inspection

**Date:** 2026-11-26, ~00:33–00:42 Asia/Aden (snapshot frozen 21:40:57 UTC)
**Scope:** `~/workspace/tilawa-pro-full/` (primary), `~/workspace/tilawa-poc/` (secondary). Read-only inspection; no file was edited by this worker.
**Trees inspected:** Pro `lib/features/recitation/*`, `web/`, `assets/web/`, `.github/workflows/build-pro.yml`, `tools/make_icon.py`, `tools/download_assets.py`; PoC `lib/*`, `web/`, `assets/web/`, `.github/workflows/poc.yml`. The original Tilawa repo, FULL MARK, SUNNATI and all other projects were not touched.
**Environment limits:** no Android SDK, no Flutter/Dart, no device here. Nothing in this report is an on-device result. `/tmp` is 100% full, so no temp files were written there; scratch was limited to in-memory greps. One `browser.open` call (jsDelivr flat file listing for `onnxruntime-web@1.30.0`) failed at the tool level; it was not retried and the one fact it would have settled (the exact `.wasm` filename the loader requests) is marked unresolved below.

## 0. CRITICAL CONTEXT — the code changed under this inspection

The parallel implementation worker edited files **during** this inspection. Files I read at ~00:34 +03 (pre-fix) were re-written at 00:37–00:38 +03, and at least two more (`tilawa-poc/lib/webview_engine.dart` 21:38:43 UTC, `tilawa-pro-full/lib/features/recitation/screens/recitation_screen.dart` 21:38:36 UTC) changed after my last full read of them. Snapshot frozen 21:40:57 UTC (00:40:57 +03).

Files changed mid-inspection (mtime, UTC 2026-11-25):

| File | mtime (UTC) | Change observed |
|---|---|---|
| `tilawa-pro-full/lib/features/recitation/local_server.dart` | 21:37:06 | Added `_registryModelPaths` map + `_resolveModelFile()` (§7) |
| `tilawa-poc/lib/local_server.dart` | 21:37:13 | Same registry map (PoC copy) |
| `tilawa-pro-full/web/src/bridge.js` (6,347 → 7,949 B) | 21:37:26 | Added `tier: opts.tier` to `loadWebModel`, `stage` events, loaded-model identity (§1, §6) |
| `tilawa-poc/web/src/bridge.js` (6,341 → 7,943 B) | 21:37:29 | Same bridge fix (PoC copy, `TilawaPoc` naming) |
| `tilawa-pro-full/lib/features/recitation/webview_engine.dart` (21,771 → 27,857 B) | 21:38:22 | Model+reference pre-flight with exact sizes, `stage` handler, tier-truth validation on `ready` (§3) |
| `tilawa-pro-full/lib/features/recitation/screens/recitation_screen.dart` | 21:38:36 | Stage display (only grep-verified, not fully re-read) |
| `tilawa-poc/lib/webview_engine.dart` (21,165 → 22,190 B) | 21:38:43 | Same pre-flight + `stage` handler as Pro (grep-verified) |

Consequences for reading this report:

- **§A and the "pre-fix" column of §B describe the code as it was when inspection started** — that is the code that produced the user's 00:17 model-404 screenshot. The diagnosis in the task brief was verified against that code.
- **The "post-fix (00:37+)" notes describe the new code**, verified statically (read + logic-checked). No test was run here, no `flutter analyze/test`, no bundle rebuild, no device run.
- **`assets/web/bundle.js` was NOT rebuilt in either tree** (mtimes still 2026-11-25 18:40 Pro / 18:42 PoC, 1,040,578 bytes). The `bridge.js` fix therefore exists only in source; the shipped bundle still contains the old bridge. It takes effect only after `npm run build` (CI `build-pro.yml` / `poc.yml` "Build web bundle" step) regenerates it.
- **No test covers the new registry mapping yet**: `grep "spliced-clean"` in `tilawa-pro-full/test/local_server_test.dart` and `tilawa-poc/test/local_server_test.dart` returns nothing.

---

## A. Diagnosis verification (task brief §1–2)

### A1. `ERR_CLEARTEXT_NOT_PERMITTED` fix — VERIFIED present, mechanism correct

- `tilawa-pro-full/.github/workflows/build-pro.yml:261-286` and `tilawa-poc/.github/workflows/poc.yml:183-208`: after `flutter create`, a Python patch inserts `android:networkSecurityConfig="@xml/network_security_config"` into the generated manifest (replacing the `android:label` line; asserted present) and writes `android/app/src/main/res/xml/network_security_config.xml`:
  ```xml
  <network-security-config>
    <domain-config cleartextTrafficPermitted="true">
      <domain includeSubdomains="true">127.0.0.1</domain>
      <domain includeSubdomains="true">localhost</domain>
    </domain-config>
  </network-security-config>
  ```
  Scoped to loopback only. `LocalServer` binds `InternetAddress.loopbackIPv4` only (`local_server.dart`, `LocalServer.start`), so the scope matches the only cleartext peer.
- The user's 00:17 screenshot showing the error move from cleartext to a model 404 is consistent with this fix (page now loads). The screenshot itself is not in the workspace, so the screenshot-to-code link is corroboration, not independent proof.
- `android:usesCleartextTraffic="true"` (broad cleartext): **absent as an attribute everywhere**. The string occurs only twice in the whole of both trees, both times inside a code comment explaining why it is deliberately NOT used (`build-pro.yml:270`, `poc.yml:192`). There is no `android/` directory in either workspace tree (generated by `flutter create` in CI only), so the manifest itself cannot be inspected locally — only the patch that produces it.

### A2. The model 404 — VERIFIED EXACTLY, plus one further bug the brief did not name

Verified end-to-end against the shipped `bundle.js` (see §1 for the loader internals). The fetch chain, pre-fix:

1. `LocalServer` serves the page at `http://127.0.0.1:<port>/tilawa.html`; relative fetches resolve against that URL.
2. The loader fetches `t.base + t.manifest.file` = `models/spliced-clean/1-int8/model.onnx` (relative) → `http://127.0.0.1:<port>/models/spliced-clean/1-int8/model.onnx`.
3. Pre-fix `LocalServer._handle` (`/models/` branch) mapped it generically to `<modelDir>/spliced-clean/1-int8/model.onnx`, which does not exist (ModelManager stores the flat file `model-full.onnx`).
4. The loader throws `` `${n.status} fetching ${t.base+t.manifest.file}` `` → `404 fetching models/spliced-clean/1-int8/model.onnx` — exactly the user's error string.

**Additional bug found (not in the brief): the tier is ignored by the engine.** Pre-fix `bridge.js` passed only `model: opts.modelUrl` to `loadWebModel`; `loadWebModel` (`Lu`, bundle offset 1019975) reads `e.tier ?? "full"` and never reads `e.model`. So a user who downloaded **lite** still got the **full** registry path fetched (and would have received the full 67 MB model had the server mapping existed). The `tier` value was used only cosmetically, in the `ready` capabilities label. The `modelUrl` Dart passes (`.../models/model-<tier>.onnx`) was dead in both tiers.

**Post-fix (00:37+, static verification only):** the fix addresses both halves — server-side registry→flat mapping (`local_server.dart:89-99,118,132`) and bridge-side explicit `tier: opts.tier` (`bridge.js:73`). Both mappings are correct against the registry extracted from `bundle.js` (§1, §7). The Pro `webview_engine.dart` now also pre-flights both the flat URL and the registry URL with exact expected sizes (§3). **Not yet proven:** no rebuilt bundle, no test, no device run (§0).

---

## B. The 13 items

### 1. `bundle.js` — EXISTS, correct size, bridge defined; loader ignores `modelUrl`

- `tilawa-pro-full/assets/web/bundle.js`: **1,040,578 bytes**, SHA-256 `34c5acbe9cb57b56…` (first 16 hex). `tilawa-poc/assets/web/bundle.js`: same size, SHA-256 `ed8d3a22ac9cdf93…`. The two files are byte-identical except for the bridge namespace string: first difference at offset 1,035,236, `TilawaPro` vs `TilawaPoc` (and the console tag `[TilawaPro]` / `[TilawaPoc]`). Everything else — including the loader bug — is identical in both trees.
- Built by esbuild (`web/build.mjs`: IIFE, browser platform, `chrome110`, minified, no sourcemap) from `web/src/bridge.js` + `@tilawa/core/web` + `onnxruntime-web` glue. `web/package.json`: `@tilawa/core 1.0.0-rc.1`, `onnxruntime-web 1.30.0`, esbuild `^0.25.0`. The bundle contains the `ONNX Runtime Web v1.30.0` license header (bundle offset ~1,037,317).
- Bridge defined at the end of the bundle (offset ~1,035,374): `window.TilawaPro = { async init(e){...}, startSession, stopSession, dispose }`. CI smoke test `web/smoke-bundle.mjs` evaluates the bundle in Node and asserts the four methods exist (it explicitly does NOT prove model/WASM/mic behaviour).
- **How the loader derives the tier and builds the fetch URL (pinned down from the minified bundle, not guessed).** All offsets are into the current `assets/web/bundle.js`:
  - Registry `Cu`: two tiers. Lite (offset 865247): `base:"models/spliced-clean-lite/1-int8/"`, `bytes:24650054`, `sha256:"4974de78…"`, `manifest:{schema:1, id:"spliced-clean-lite", …, file:"model.onnx", …}`. Full (offset 870645): `base:"models/spliced-clean/1-int8/"`, `bytes:67759744`, `sha256:"714e98ad…"`, `manifest:{…, id:"spliced-clean", file:"model.onnx", …}`. Sizes/hashes match `ModelManager`'s pins exactly.
  - `Tu(e)` — the model fetcher (offset 860973): finds `e.registry.tiers.find(p => p.tier === e.tier)`; cache key `TI(t)` (offset 860925) = `` `${id}@${version}/${manifest.file}` `` (e.g. `spliced-clean@1-int8/model.onnx`); on cache miss fetches `(e.fetch ?? (p => fetch(p)))(t.base + t.manifest.file)` and throws `` `${n.status} fetching ${t.base+t.manifest.file}` `` on non-OK; then verifies exact byte count and SHA-256 (via `crypto.subtle`) before caching.
  - `Lu(e)` — `loadWebModel` (offset 1019975): `Tu({tier: e.tier ?? "full", registry: e.registry ?? Cu, storage: e.storage ?? Jp(), allowOverBudget, onProgress})`. **`e.model` is never read. `e.assetBase` is never read.** Default storage `Jp()` (offset ~1020098) is the Cache Storage API: `caches.open("tilawa-models")`, keys `https://tilawa.models/<TI>`.
  - `HE(e,t)` — `createTilawa` (offset 1029193): if `t.model` is given it is used as-is (`Promise.resolve({model: t.model, info: Vk(t.model, u.registry)})` — `Vk`, offset 1028962, reads `e.manifest.id`/`e.manifest.sha256`, so a URL string passed as `model` would throw a TypeError there); otherwise it calls the adapter `qk.loadModel`. Defaults `Xr` are `assetBase:"https://tilawa.dev/v1/"`, `tier:"auto"`. `kI` (offset 877610) prefixes relative registry bases with `assetBase` — but only on the `createTilawa` path, which the bridge bypasses for the model.
  - `qk.loadModel` (offset ~1031920, the documented path the bridge does NOT use): runs `Tu` first, then calls `Lu` with an in-memory single-entry storage (`JE`) pre-seeded with the fetched bytes, so the second `Lu` returns from cache and never fetches. The bridge instead calls `Lu` directly with `{model, reference, wasmPaths, threads}` — no `tier`, no `registry`, no `storage` — so `Lu` falls back to tier `"full"`, the bundled registry `Cu` with relative bases, Cache Storage, and the default `fetch`, i.e. a plain relative fetch against the page URL.
  - **Net, pre-fix:** tier always `"full"`; fetch URL always the relative registry path; `modelUrl`, `assetBase` and the Dart tier are all ignored by the engine. The reference fetch in the bridge (`fetch(opts.referenceUrl)`) is the only URL that is actually honoured.

### 2. `tilawa.html` — correct, with one PoC/Pro diagnostics asymmetry

- Pro `assets/web/tilawa.html` (3,836 bytes): `<script src="/bundle.js" onerror="window.__tilawaBundleError()">`, a `window.onerror` listener, an inline bridge-missing check (`window.TilawaPro === undefined` → `bundle-error` / `bridge-missing`), and a `page-loaded` post to `TilawaBridge`. The page shows almost nothing by design; Flutter is the UI.
- PoC `assets/web/tilawa.html` (2,779 bytes): same skeleton, but different message types — `js-error` (eval error, only if `TilawaPoc` undefined) and `bundle-load-error` (script `onerror`), and **no** bridge-missing check. The PoC Dart side (current `webview_engine.dart:342,347,356`) now handles `page-loaded`, `bundle-load-error`, `js-error` — matching its page. The Pro page posts `bundle-error`/`page-error`, and the Pro Dart side handles those (`webview_engine.dart:368-369`). Each tree is internally consistent; the two trees simply use different diagnostic type names.
- Page URL basis: `LocalServer` serves `/` and `/tilawa.html` from `assets/web/tilawa.html` (`local_server.dart`, `_serveAsset`), so all relative fetches (`/bundle.js`, `models/…`, `ort/…`) resolve against `http://127.0.0.1:<port>/`. No `<base>` tag, no absolute asset URLs. Correct.

### 3. SpeechEngine JS + Dart — load flow sound except the pre-flight gap (now fixed in Pro/PoC, statically)

Pre-fix `webview_engine.dart` `load()` (as read 00:34 +03):

- Gates: `modelManager.status(tier)` must be `ready`; `ortWasmReady()` must be true; reference parsed from disk and must contain exactly 6,236 ayahs (words map `surah:ayah → words` built from the engine's own `ref-v2.json`).
- Server started once (`LocalServer.start(Directory(modelManager.referenceFile.parent.path))` — i.e. the model dir), page loaded with a **30 s** timeout on `onPageFinished`, model-load timeout **60 s** (`kModelLoadTimeout`).
- Pre-flight `_checkServed` (10 s per request, HTTP 200 + non-empty body): `bundle.js` + the two `/ort/1.30.0/` files only. **The model URL and the reference URL were NOT pre-flighted** — the one fetch that 404'd was the one no gate checked. Disk-side checks (`status()`/`ortWasmReady()`) cannot see a server mapping bug, which is exactly what happened.
- Bridge check: 5 attempts, 500 ms apart, `typeof window.TilawaPro !== 'undefined' && typeof window.TilawaPro.init === 'function'`.
- `init()` called with `assetBase`, `tier`, `modelUrl: <base>models/model-<tier>.onnx`, `referenceUrl: <base>models/ref-v2.json`, `wasmPaths: <base>ort/1.30.0/` (json-encoded).
- Diagnostics: `setOnConsoleMessage` (errors kept in `lastConsoleError`), `NavigationDelegate.onWebResourceError` (kept in `lastResourceError`, included in the bridge-missing error). No `WebViewClient.onPermissionRequest` handling — `webview_flutter` 4.x exposes none (the code comments say so); mic permission is requested by the UI (`permission_handler`) before `load()` (§10). No `setWebContentsDebuggingEnabled` — `webview_flutter` exposes no such API; JS console is the only debug channel, and it is wired.
- `speech_engine.dart`: clean contract — `EngineCapabilities.fromJson`, `PositionEvent`/`CheckerEvent`, `SpeechEngineException{message, reason}`, `ModelStatus{notInstalled, downloading, ready, failed}`. `load()` must verify SHA-256 before reporting ready (it does, via `status()`).
- **Post-fix (00:38, Pro `webview_engine.dart:211-247`, PoC mirrored):** pre-flight now also fetches `models/model-<tier>.onnx`, `models/<id>/<version>/model.onnx` and `models/ref-v2.json`, each with `expectedBytes` (exact size match); `_checkServed` gained an `expectedBytes` parameter and names the URL + expected/actual size in the error. A `stage` handler (`:385`) advances the timeout stage from the bridge's `load-onnx`/`create-session` messages, and `ready` now validates the loaded model id/tier against the requested tier and fails loudly on mismatch (`:399-419`, logic checked correct — including the `startsWith('$expectedId@')` guard, which correctly rejects `spliced-clean-lite` when `full` was requested). `_stage`/`_loadStages` are now fields, recorded into the session log by `beginLog` (`:551`). **Cost note:** the new pre-flight streams the full model file twice over loopback (flat + registry path, same bytes) before the engine fetches it a third time into Cache Storage — ~200 MB of loopback traffic for a full-tier load. Not a bug, but wasteful; a size-only HEAD-style check would suffice (Dart `HttpClient` has no cheap equivalent here — the body must be read to count bytes).
- `bridge.js` (post-fix, `:71-79,89-91`): posts `stage` events, passes `tier: opts.tier`, and reports the actually-loaded model from `model.manifest.id` instead of the requested tier.

### 4. WASM files — two files, paths consistent; one filename question left open

- Files (pinned in Pro `model_manager.dart:134-150` as `kOrtWasmAssets`, in `tools/download_assets.py` as `ORT_WASM`): `ort-wasm-simd-threaded.mjs` (24,381 B, SHA-256 `e13f7f94…`) and `ort-wasm-simd-threaded.wasm` (14,239,897 B, SHA-256 `3398c10d…`), onnxruntime-web 1.30.0, from the jsDelivr CDN mirror (`https://cdn.jsdelivr.net/npm/onnxruntime-web@1.30.0/dist`). Stored at `<modelDir>/ort/1.30.0/<file>`, served by the `/ort/` branch as `File('<modelDir>' + path)` — correct, and the old missing-`/` bug from poc-12 is gone (regression-tested, `test/local_server_test.dart:60-74`).
- The `.mjs` is genuinely needed at runtime, not dead weight: the bundle's proxy-worker loader (`dv`/`pv`, bundle offsets ~517,832–518,011) fetches the `.mjs` URL, turns it into a blob URL and dynamically imports it (`jl` → `fetch(...,{credentials:"same-origin"})` → `URL.createObjectURL` → `import()`).
- **Open point (not resolved — the jsDelivr listing fetch failed at the tool level and was not retried):** the literal string `ort-wasm-simd-threaded.wasm` occurs **0 times** in `bundle.js`; the only `simd-threaded` literals (5 occurrences) are the JSEP (WebGPU) variants `ort-wasm-simd-threaded.jsep.mjs/.wasm`. The wasm-backend init sets `locateFile = y => n ?? u+y`, i.e. whatever filename the Emscripten module requests is resolved under the `wasmPaths` base string — which is consistent with the served layout — but the exact requested filename is not visible as a literal in the bundle (it lives in the separately fetched `.mjs` / Emscripten glue). The served path is therefore *consistent with* the documented 1.30.0 layout and with the pre-flight checks, but the precise runtime `.wasm` request URL was not observed in a live run (no device). This is a minor residual uncertainty, not a suspected bug: the pre-flight proves both files are served 200 + non-empty from exactly the URLs the bridge advertises as `wasmPaths`.

### 5. ONNX Runtime settings — 1.30.0, threaded, COOP/COEP on every response

- `onnxruntime-web 1.30.0` (bundle: `uy="1.30.0"`, license header; `web/package.json` pins the same; `kOrtWebVersion = '1.30.0'`).
- Threads: bridge computes `threads = clamp(2..4, navigator.hardwareConcurrency || 4)`; `Lu` sets `ut.wasm.numThreads = globalThis.crossOriginIsolated ? e.threads ?? 1 : 1`. So threads > 1 **only** when the page is cross-origin isolated; otherwise the loader falls back to 1 thread — and the single-threaded builds do not exist in 1.30.0 (the poc-9 failure mode).
- Providers: `Lu` defaults to `["webgpu", "wasm"]` and tries each in order, collecting fallbacks. `navigator.gpu` is normally absent in Android WebView, so `webgpu` is skipped and `wasm` runs. If `navigator.gpu` were present, the WebGPU/JSEP path would need `ort-wasm-simd-threaded.jsep.wasm/.mjs` — **neither file is downloaded by `download_assets.py` nor served by `LocalServer`** (the default JSEP URL resolves against the bundle URL → `http://127.0.0.1:<port>/ort-wasm-simd-threaded.jsep.wasm` → 404). Non-fatal: the provider loop catches the failure and falls back to `wasm`. Worth knowing, not a blocker.
- COOP/COEP: `LocalServer._isolationHeaders` adds `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Embedder-Policy: require-corp`, `Cross-Origin-Resource-Policy: same-origin` to **every** response, including 404s and the asset routes. Correct and complete as far as the server is concerned. Whether the S22 Ultra's WebView actually reports `crossOriginIsolated === true` is **unmeasured** (no device); the bridge reports it in the `modelLoadMs` event, and that event is currently dropped before any log exists (§E, Q1).

### 6. Model loading mechanism — init args documented, registry is the truth

- `init({assetBase, tier, modelUrl, referenceUrl, wasmPaths})` — Dart passes all five; pre-fix the engine honoured only `referenceUrl` (direct `fetch` in the bridge) and `wasmPaths` (passed to `Lu` → `ut.wasm.wasmPaths`); `assetBase` was dead (only `HE` uses it, and the bridge never takes the `HE` model path); `modelUrl` was dead (§1); `tier` was passed but unused by the engine pre-fix. Post-fix `tier` is passed through to `loadWebModel` (`bridge.js:73`).
- Registry bases (bundled in `bundle.js`, not fetched): `models/spliced-clean/1-int8/` and `models/spliced-clean-lite/1-int8/`, `manifest.file = "model.onnx"` in both. The per-tier `manifest.json` files that `download_assets.py` downloads for CI smoke tests (lite 8,534 B / full 11,045 B, pinned SHA) are **not used by the app at runtime** — the runtime registry is the one baked into `bundle.js`.
- The `reference` is passed to `createTilawa` as already-parsed JSON, so `loadReference` never runs at runtime either. The only runtime network (loopback) fetches in `init()` are: reference JSON (direct), model bytes (registry path, via `Tu`), WASM files (via ORT's loader from `wasmPaths`).

### 7. `models/` paths — every fetch, resolved (pre-fix vs post-fix)

| Fetch (as the engine makes it) | Pre-fix server mapping → on-disk file | Pre-fix result | Post-fix (00:37) |
|---|---|---|---|
| `GET /tilawa.html` | `_serveAsset('assets/web/tilawa.html')` | 200 | unchanged |
| `GET /bundle.js` | `_serveAsset('assets/web/bundle.js')` | 200 | unchanged |
| `GET /models/spliced-clean/1-int8/model.onnx` (full tier, always — §1) | `<modelDir>/spliced-clean/1-int8/model.onnx` | **404** | `_registryModelPaths` → `<modelDir>/model-full.onnx` → 200 (if full downloaded) |
| `GET /models/spliced-clean-lite/1-int8/model.onnx` (lite tier, only post-fix) | `<modelDir>/spliced-clean-lite/1-int8/model.onnx` | **404** (never fetched pre-fix) | → `<modelDir>/model-lite.onnx` → 200 (if lite downloaded) |
| `GET /models/model-full.onnx` (Dart's `modelUrl`, pre-fix never fetched by engine) | `<modelDir>/model-full.onnx` | 200 (pre-flighted post-fix) | 200 |
| `GET /models/model-lite.onnx` | `<modelDir>/model-lite.onnx` | 200 | 200 |
| `GET /models/ref-v2.json` | `<modelDir>/ref-v2.json` | 200 | 200 |
| `GET /ort/1.30.0/ort-wasm-simd-threaded.wasm` | `<modelDir>/ort/1.30.0/ort-wasm-simd-threaded.wasm` | 200 | unchanged |
| `GET /ort/1.30.0/ort-wasm-simd-threaded.mjs` | `<modelDir>/ort/1.30.0/ort-wasm-simd-threaded.mjs` | 200 | unchanged |
| `GET /ort-wasm-simd-threaded.jsep.wasm` (only if WebGPU present) | no route | 404 (falls back to wasm, §5) | unchanged — still unserved |
| `GET /no-such-route` | — | 404 with isolation headers | unchanged |

- Post-fix mapping code (`local_server.dart:89-99`): `_registryModelPaths = {'spliced-clean/1-int8/model.onnx': 'model-full.onnx', 'spliced-clean-lite/1-int8/model.onnx': 'model-lite.onnx'}`, `_resolveModelFile` strips `/models/` and looks the remainder up; unknown paths keep the generic mapping and 404 in `_serveFile` (whose 404 body now includes the requested path). Logic verified correct for all rows above, including the fallback for `ref-v2.json` and `model-<tier>.onnx`.
- Note the design consequence that survives the fix: the model bytes cross loopback **three times** per load (two pre-flight full-body reads + the engine's own fetch into Cache Storage) and are stored **twice** on the device (flat file + WebView Cache Storage entry `https://tilawa.models/spliced-clean@1-int8/model.onnx`). The Cache Storage copy is what the engine actually runs; the flat file is what Dart verifies. Deleting the flat file after a successful load would break `status()`; deleting Cache Storage forces a re-fetch over loopback.

### 8. Full model download (ModelManager) — verified, pinned, resumable (Pro only)

- Pro `model_manager.dart:74-83` (`kFullModel`): id `spliced-clean`, version `1-int8`, URL `https://tilawa.dev/v1/models/spliced-clean/1-int8/model.onnx`, **67,759,744 bytes**, SHA-256 `714e98addee73b1b8781ad7d99b6d3c745acd9116638baf4e12891f53a15af1b`. Destination `<support>/tilawa-models/model-full.onnx`.
- `download({tier})` (`:339-…`): model → reference → WASM, in that order, with overall 0..1 progress. Every file goes through `ResumableDownload.downloadChecked` (`.part` file + `Range: bytes=N-` resume, 2 attempts, HTTP 416 handling, size + SHA-256 verified before atomic rename; `cancelDownload()` keeps `.part`). A file already present with correct size + SHA is skipped without re-downloading.
- Reference: `https://tilawa.dev/v1/reference/ref-v2.json`, 4,749,281 B, SHA-256 `f236384e…`, re-verified (size + SHA + 6,236 ayahs) on every `status()` and re-downloaded on mismatch.
- WASM: from `https://cdn.jsdelivr.net/npm/onnxruntime-web@1.30.0/dist/<file>`, size + SHA verified; corrupt cached files are deleted and re-downloaded.
- `status(tier)` is strict in Pro: bundle presence (`bundleAvailable`, set at startup in `main.dart:639` from `rootBundle.load('assets/web/bundle.js')`), model size + SHA, reference size + SHA + ayah count, WASM size + SHA — all must pass for `ready`. A corrupt reference or WASM can no longer hide behind «جاهز».

### 9. Lite model download — same mechanism, independent of full (Pro); weaker in PoC

- Pro: identical code path with `kLiteModel` (`model_manager.dart:65-73`): `spliced-clean-lite`, `1-int8`, `https://tilawa.dev/v1/models/spliced-clean-lite/1-int8/model.onnx`, **24,650,054 bytes**, SHA-256 `4974de78d3c35d2542e7a24d99b747e1160d6e31e366fb68492b74a789890f1b`, destination `model-lite.onnx`. Fully independent: downloading lite does not touch the full file, and `status('lite')` checks only the lite file (+ shared reference/WASM). The pre-fix engine bug (§1) meant lite was never actually *used* by the engine despite being correctly downloaded and verified — the post-fix bridge `tier` passing is what makes lite real.
- **PoC is materially weaker** (`tilawa-poc/lib/model_manager.dart`, no `ResumableDownload`, no pinned reference/WASM hashes): downloads are non-resumable (stream to `.tmp`, no `Range`, restart from zero on interruption); the reference is verified only by ayah count (6,236) with no size/SHA pin; WASM files are verified only present + non-empty (`ortWasmReady` checks `length() == 0`); `status()` checks the model size + SHA only and does not check reference/WASM integrity at all; `download_assets.py` (PoC) trusts cached WASM with a blind `OK (cached)`. The PoC's `download()` also has no cancel support and no overall progress across the three phases. None of this affects the Pro app, but any PoC phone result about "download works" does not transfer to Pro's stricter path, and vice versa.

### 10. Android WebView settings — minimal, correct, with two known platform limits

- `WebViewController` (`webview_engine.dart`, `load()`): `setJavaScriptMode(JavaScriptMode.unrestricted)`; `setOnConsoleMessage(_onConsoleMessage)`; `NavigationDelegate(onPageFinished, onWebResourceError)`; `addJavaScriptChannel('TilawaBridge', onMessageReceived: _onBridgeMessage)`. The controller is created once and reused across `load()` calls (`_controller ??=`); the server is likewise started once.
- **No WebView debugging flag**: there is no `setWebContentsDebuggingEnabled` call — `webview_flutter` 4.x exposes no such API. Remote inspection of the WebView from a desktop is therefore not available through this code; JS console messages are the only debug channel and they are wired (and retained as `lastConsoleError`).
- **No `onPermissionRequest`**: `webview_flutter` has no such API (stated in the code comment at `load()`). Whether the WebView grants `getUserMedia` after the app-level `RECORD_AUDIO` grant is therefore **unproven and unprovable from this code** — it is the largest remaining on-device unknown after the 404. The bridge reports mic failure with reasons `denied | unavailable | insecure-context`, and `load()` fails loudly rather than hanging.
- Mic permission itself is requested by the UI before `load()`: `recitation_screen.dart:91,142,145,212` (status check, request, `openAppSettings` on permanent denial), with matching logic in PoC (`screens/recitation_screen.dart:84,135,138`).

### 11. Gradle + AndroidManifest — generated in CI, patch verified, no broad cleartext

- No `android/` directory exists in either workspace tree. It is generated in CI by `flutter create --platforms=android --org com.tilawa.app --project-name tilawa_pro .` (`build-pro.yml:249`; PoC: `poc.yml:170`, `--project-name tilawa_poc`). The generated default `test/widget_test.dart` is deleted (it references a non-existent `MyApp`).
- Manifest patch (Python, `build-pro.yml:261-299`): inserts `android:networkSecurityConfig="@xml/network_security_config"` (asserted), writes the scoped XML (§A1), and appends permissions before `</manifest>`. Pro adds five permissions: `INTERNET`, `RECORD_AUDIO`, `POST_NOTIFICATIONS`, `SCHEDULE_EXACT_ALARM`, `RECEIVE_BOOT_COMPLETED`. PoC adds two: `INTERNET`, `RECORD_AUDIO` (`poc.yml:209-211`). Label: Pro `تلاوة برو`, PoC `Tilawa PoC`.
- `android:usesCleartextTraffic="true"`: **nowhere as an attribute** (§A1). Gradle: Java 21 (AGP 9.3.1 `lintVital` needs it), `compileSdk` = Flutter default (36), core-library desugaring enabled (`desugar_jdk_libs:2.1.5`) for the notifications plugin; `flutter_local_notifications` pinned to 22.3.3 (23.x needs SDK 37).
- Signing: stable debug keystore (`tools/debug.keystore`, public debug credentials) committed by CI on first run and reused — fixes the pro-25/poc-14/15 signature churn. Debug-signed trial builds only; no release keystore. `build-pro.yml` also verifies `bundle.js` is inside the APK (`assets/flutter_assets/assets/web/bundle.js`, ≥512,000 B) before publishing.

### 12. Storage + permissions — locations confirmed

- Models live in `getApplicationSupportDirectory()` + `/tilawa-models` (`model_manager.dart:157-158`, both trees). That is app-private internal storage; it survives app restarts and updates, is deleted on uninstall or Clear Data. No external-storage use; no `MANAGE_EXTERNAL_STORAGE` or similar permission.
- Event logs: `<support>/recitation-logs/<sessionId>.jsonl` (`event_log.dart`); progress: `<support>/recitation-progress/progress.json` (`progress_store.dart`).
- Permissions in the manifest: §11. `RECORD_AUDIO` is requested at runtime via `permission_handler` before any session (§10); `INTERNET` is needed only for the one-time model download (the engine itself never leaves the device afterwards, except loopback).

### 13. Model persistence — kept across restarts; reinstall/update rules

- Across restarts: yes — flat files + Cache Storage copy persist; `status()` re-verifies (size + SHA) on every call, so a corrupt file is detected, not trusted.
- Across updates: yes, provided the applicationId is unchanged (`com.tilawa.app.tilawa_pro`) **and** the signing key is unchanged. The stable debug keystore (since pro-build-26 / poc-16) makes this true going forward. The known exception: pro-build-24 was signed with a lost per-run key, so one uninstall (after exporting data) is unavoidable for users on pro-24.
- On reinstall / Clear Data: everything is lost — models, logs, progress — and must be re-downloaded. There is no backup/export of the model files themselves (progress can be exported as JSON; logs can be shared as files).
- Second copy caveat (§7): the engine's Cache Storage copy is tied to the WebView profile. Clearing app data removes both copies; clearing only the WebView cache (not directly user-accessible) would force a loopback re-fetch, not a re-download.

---

## C. WebViewAssetLoader study — verdict: DO NOT ADOPT for this repair

Question: can AndroidX WebKit `WebViewAssetLoader` (`https://appassets.androidplatform.net/`) replace the scoped cleartext config?

Findings (Android developer docs + AOSP `WebViewAssetLoader.java`, via web search):

1. **COOP/COEP headers — the strong prior was wrong on this point.** `WebViewAssetLoader`'s built-in handlers (`AssetsPathHandler`, `ResourcesPathHandler`, `InternalStoragePathHandler`) set **no** COOP/COEP/CORP headers. BUT `WebResourceResponse` has a public constructor `WebResourceResponse(mimeType, encoding, statusCode, reasonPhrase, responseHeaders, data)` and a `setResponseHeaders(Map)` method (Android API reference, confirmed). A **custom `PathHandler`** that wraps the built-in handler's response and rebuilds it with `COOP: same-origin`, `COEP: require-corp`, `CORP: same-origin` can therefore set the required headers. Cross-origin isolation over `https://appassets.androidplatform.net` is achievable in principle.
2. **Serving runtime-downloaded model files — possible in principle.** `InternalStoragePathHandler` serves from app internal storage, and a custom `PathHandler` can be pointed at any directory, including `<support>/tilawa-models`. So the downloaded `.onnx`/`.json`/`.wasm` files can be served without embedding them in the APK.
3. **But it cannot be done without native code.** `webview_flutter` 4.x (both pubspecs: `^4.0.0`) exposes no `shouldInterceptRequest`, no custom `WebViewClient`, and no `WebViewAssetLoader` hook — its `WebViewController` surface is `setJavaScriptMode` / `setNavigationDelegate` / `addJavaScriptChannel` / `loadRequest` / `runJavaScript`. Adopting `WebViewAssetLoader` means writing a native Android plugin (Kotlin/Java `WebViewClient.shouldInterceptRequest` + `PathHandler` + a Dart platform channel), plus handling `WebViewAssetLoader` threading (interception runs off the main thread) and the `WebResourceResponse` input-stream contract. The current stack is pure Dart + JS; this would be a new native layer.
4. **It solves nothing the current design doesn't already solve, and leaves the real unknowns untouched.** The 404 is a path-mapping bug, not a transport problem. `LocalServer` already provides a secure context (`http://127.0.0.1` is a potentially trustworthy origin) **and** full header control (COOP/COEP/CORP on every response, §5). `WebViewAssetLoader` would not change the microphone-permission question (§10) at all — `getUserMedia` from an `https` origin still depends on the WebView granting it after the app-level permission, with the same absence of an `onPermissionRequest` API in `webview_flutter`.
5. **New unknowns it would introduce:** Cache Storage behaviour under intercepted `https` responses (the loader's `Jp()` cache keys are synthetic `https://tilawa.models/` URLs; same-origin under the asset-loader origin, but unproven); `Range`/streaming behaviour of `InternalStoragePathHandler` for 67 MB files; and COEP `require-corp` interaction with the `blob:` URLs the ORT loader creates for the `.mjs` (§4).

**Verdict: do not adopt.** The prior's conclusion stands but for a narrower reason than stated: headers *can* be set and downloaded files *can* be served, but only with a custom native plugin, for zero benefit over the working `LocalServer` + scoped cleartext config. Keep the current transport; the fix belongs in the registry/server mapping (§7), which the implementation worker has already made.

---

## D. Icon verification (user's mushaf+microphone icon)

Source: `~/workspace/user/files/91840_1_jice.png` — JPEG, 1254×1254, RGB, 152,847 bytes, SHA-256 `cb69f7c0…`. Target: `~/workspace/tilawa-pro-full/tools/icon-mushaf.png` — PNG, 1254×1254, **RGBA**, 1,070,058 bytes, SHA-256 `e9512b68…`.

| Check | Result |
|---|---|
| (a) `tools/icon-mushaf.png` is the new mushaf+microphone icon | **PASS.** Viewed directly: open mushaf (book) on a rehal-style stand, microphone centred above it, deep petrol blue + warm ivory + matte gold with limited pink — the user's sent image. Pixel comparison against the source JPEG: identical RGB at 5 sampled points (differences 0,0,0). Corners: all four 100×100 corner regions fully transparent (mean alpha 0.0; corner pixels `(0,0,0,0)`); 307,838 px with alpha < 10, 1,264,678 fully opaque. The JPEG's corners are black RGB; the PNG conversion made them transparent (rounded-corner mask). |
| (b) `tools/make_icon.py` handles RGBA correctly | **PASS, with two caveats.** It does `Image.open(SOURCE).convert('RGBA')` (no-op for RGBA, preserves alpha), centre-crops if non-square, Lanczos-resizes to 48/72/96/144/192 px and saves PNG (alpha preserved). Caveat 1: the docstring is stale — it still describes the old icon ("gold ornament on deep green", "صورة مصحف" 2026-11-25); the new icon has no green. Caveat 2: it writes **only** legacy `ic_launcher.png` per density. It generates no adaptive-icon foreground/background and no `mipmap-anydpi-v26` XML, so on Android 8+ the launcher may fall back to the `flutter create` default adaptive icon; that behaviour was not verified (no `android/` tree locally, no CI artifact inspected). |
| (c) `build-pro.yml` still calls `make_icon.py` | **PASS.** `build-pro.yml:317`: `python3 tools/make_icon.py android/app/src/main/res`, at the end of the "Create Android project files" step (after the manifest patch). Also called by the older `build.yml:118`. |
| (d) PoC has no icon tooling; its icon untouched | **PASS.** `~/workspace/tilawa-poc/tools/` contains only `check_ref_schema.py`, `download_assets.py`, `score_sessions.py`; no `*icon*` file exists anywhere in the PoC tree outside `build/`; `poc.yml` contains no `make_icon`/icon step and only sets the label `Tilawa PoC`. PoC keeps the `flutter create` default icon. |

---

## E. Evidence-trail audit — the 6 questions (user directive 2026-11-26 00:38)

What the app records/shows **today** (snapshot 00:40 +03), per question. File:line references are to the Pro tree unless marked PoC.

### Q1. Did Inference Session creation succeed?
**Verdict: EVIDENCE EXISTS — but only inside a started session, and the load-time evidence is dropped.**

What exists:
- The engine reports readiness twice: the bridge's provisional `ready` (from `loadWebModel`'s own manifest) and the engine's real `capabilities` event on the first session (`webview_engine.dart`, `_onBridgeMessage`, case `ready`). `EngineCapabilities` carries `modelVersion`, `modelRelease`, `referenceVersion`, `sdkVersion`, `modelSha256`, `tier`, `backend`, `supported`/`unsupported`.
- The session JSONL (`<support>/recitation-logs/rec-<epoch>.jsonl`) gets a first `meta` line from `beginLog` (`webview_engine.dart:538+`) with `sessionStartedWallMs`, `tier`, `backend`, `modelVersion`, `modelSha256`, `loadStages` (post-fix), plus passage/mode/segments/conditions from `session_screen.dart:128-140`. The first session's `capabilities` event is appended as a `capabilities` line (same switch, case `ready`) — that is the closest thing to an "InferenceSession created" record, since `createTilawa` + the loader's warmup probe (`zk`, a real session run on zeroed inputs inside `loadWebModel`) must both succeed before `ready` is posted.
- On screen, the session header shows `النموذج: <tier> (<modelVersion>)` and `المحرك: <backend>` (`session_screen.dart`, `_buildHeader`).

What is missing (gaps):
- **The load-time `modelLoadMs` event is dropped.** The bridge posts `{type:'modelLoadMs', ms, backend, crossOriginIsolated, threads}` during `load()`, but `_onBridgeMessage` appends it to `_log`, which is `null` until `beginLog()` is called by the session screen *after* `load()` returns. So model load time, `crossOriginIsolated`, and WASM thread count — the three numbers that prove the ORT session actually initialised on the device — are never written to any file. The Dart-side wall-clock load time (`loadMs`, measured in `recitation_screen.dart:160-186`) is shown as a chip on the session screen but is **not** put into the log meta either.
- **A bare `load()` with no session leaves no file at all.** If the engine loads but the user never starts a session, there is zero persistent evidence the load succeeded.
- There is no explicit `inference-session-created` / `warmup-ok` log line; success is inferred from the `capabilities` event, not stated.

### Q2. Did audio analysis succeed?
**Verdict: EVIDENCE EXISTS.**

- Every engine `position` event is appended to the JSONL as a `position` line with `audioMs` (engine audio clock) and `wallMs` (wall clock) (`event_log.dart`, `append`; `webview_engine.dart`, case `position`). `LogMetrics.highlightLatenciesMs` computes per-word speech-to-highlight latency from `wallMs - (sessionStartedWallMs + audioMs)`.
- The logs screen (`screens/logs_screen.dart`, `_summary`) counts `position` lines per file and shows median highlight latency.
- Live on screen: word highlighting (green = matched), tracking-state + confidence chips, last-latency chip (`session_screen.dart`, `_buildLiveStats`, `_onEvent`). A session with zero `position` lines is visibly "not reviewed" everywhere — the honesty rules in `session_logic.dart` forbid showing unobserved words as correct.
- Gap (minor): position events are only logged while a session is open; there is no separate "mic is delivering audio" signal (e.g. audio-level / first-sample timestamp) distinct from the first `position` event, so a silent mic and a silent user look the same in the log until the first word is observed.

### Q3. Did the engine return the words the user spoke?
**Verdict: EVIDENCE EXISTS — counts on screen and in storage; the word list itself only in the JSONL.**

- `WordTracker.observe` (`session_logic.dart`): a word counts as matched only on a `position` event with state `locked` and confidence ≥ 0.6 (`kMinConfidence`). The results screen (`results_screen.dart`, `_statGrid`) shows `كلمات مطابقة X / Y` and the text-match percentage (or `لا توجد بيانات` when nothing was reviewed — never a fake 0%).
- `SessionResult.toJson` (persisted in `<support>/recitation-progress/progress.json`, last 50 sessions) stores `matchedWords`, `totalWords`, `matchPercent`, `reviewedAyahs` and `confidenceByWord` (keyed `"surah:ayah:word"`), but **not** the matched word list itself. The words are recoverable only from the JSONL `position` lines (`observed[0]` refs + the reference words).
- Gap (minor): no single "words returned" artifact — the result file has counts, the JSONL has the refs; nothing joins them into a human-readable transcript of what the engine heard.

### Q4. Did it detect a deliberate error in a word?
**Verdict: EVIDENCE EXISTS for detection + the correct word; GAP for "deliberate".**

What exists:
- Only a `confirmed` checker event counts as an error (`session_logic.dart`, `WordTracker.applyChecker`; `suspected` ignored, `uncertain` → needs-review, `resolved` → self-correction note, never an error). Confirmed errors are de-duplicated by the engine's stable checker `id`.
- Both the session screen (`session_screen.dart`, `_buildErrors`) and the results screen (`results_screen.dart`, `_errorsSection`) show, per confirmed error: error class, ayah, word number, **the correct word from the reference** («…»), and the confidence when the word was observed. The JSONL carries the full `checker` lines; the logs screen counts confirmed/uncertain/resolved per file.
- Ground-truth scoring exists offline: `tilawa-poc/tools/score_sessions.py` scores a JSONL log against a `--truth` manifest (`tilawa-poc/test_data/ground_truth_example.json`: `passage`, `planted_errors[{class, id, location{surah,ayah,word}}]`, `conditions{noise, speed}`, `session_id`). It reports detection/false-warning rates and latency. **There is no scoring script in the Pro tree** — Pro logs must be scored with the PoC tool.

What is missing (gap):
- **The app never records that an error was deliberate.** There is no in-app "I am about to misread word X" marker, no planted-error input, and no ground-truth capture in the UI. Whether a confirmed error was a planted test error or a genuine slip can only be established by correlating the log with an externally kept truth file (the phone-test protocol in `~/workspace/tilawa/TASMEE_PHONE_TEST_2026-11-25.md`). For the test protocol, that correlation step is currently manual.
- The `conditions` meta is **hardcoded**, not measured or entered: `session_screen.dart` writes `'conditions': 'غرفة هادئة — سرعة عادية (عدّلها في السجل إن تغيّرت)'` ("quiet room, normal speed — edit it in the log if it changed"). The app asserts test conditions it did not observe, and the only way to correct them is hand-editing the JSONL.

### Q5. Did it work after phone restart without internet?
**Verdict: GAP — persistence exists, proof does not.**

What exists (partial support):
- The mechanism is real: models, logs and progress live in app-private internal storage and survive a restart; the engine makes no network request after the one-time download except to `127.0.0.1` (the model/WASM/reference fetches are loopback). `status()` re-verifies size + SHA on every launch.
- The session JSONL's `wallMs` epoch timestamps and file names (`rec-<epoch>`) let an analyst infer *when* a session happened, and the file's presence after a restart proves the log survived.

What is missing:
- **No connectivity/airplane-mode recording anywhere.** There is no `connectivity_plus` (or equivalent) dependency in either pubspec, no airplane-mode check, no "offline" flag in any log line, and no record of whether the device was online at session time. Nothing in the app can distinguish "worked offline" from "worked while online".
- **No restart/reboot marker.** No boot detection, no "cold start" flag, no install timestamp for the model files (only size + SHA are checked), no app version/build tag in the log (see Q6). A session after a restart is indistinguishable in the log from a session before it.
- **No offline assertion at session start.** Nothing verifies (or logs) that the engine can load with no network before the user starts; the offline property is by design, not by test.

### Q6. Did the test succeed on the device or only in dev?
**Verdict: GAP — the log's provenance is the only distinguisher, and it is indirect.**

What exists:
- Session logs exist **only on the device**: `<support>/recitation-logs/rec-<epoch>.jsonl` (Pro) / `poc-<epoch>.jsonl` (PoC — the `poc-` vs `rec-` prefix does distinguish the two apps). `flutter test` never creates these files, and CI never runs a session; a log file can only have come from a real run of the installed app (or a local `flutter run`, which for this WebView engine effectively means a phone/emulator). Export is local-file share only (`logs_screen.dart`, `Share.shareXFiles`).
- Device-specific values *can* appear in a log: the session `capabilities` line carries the real `backend` (`wasm`/`webgpu`/`cpu`) and `modelVersion` from the on-device engine — values a dev-machine run could not produce identically.

What is missing:
- **No device identity in any log:** no device model (e.g. S22 Ultra), no Android version, no WebView version, no app version (`1.1.0+1`), no build tag (`pro-build-N`), no `crossOriginIsolated`/thread count (dropped — Q1), no `loadMs` (not logged — Q1). A Pro log file, detached from the phone that exported it, cannot be tied to a device, a build, or a run environment from its contents alone.
- **No run-environment marker:** nothing records "phone" vs "emulator" vs "CI" vs "local dev". The phone-test protocol (`~/workspace/tilawa/TASMEE_PHONE_TEST_2026-11-25.md`) is a human process document, not app evidence.

**What the implementation worker must add (from this audit):** (1) create the `EventLog` *before* `init()` so `modelLoadMs` (load ms, `crossOriginIsolated`, threads) and the load-time `capabilities` are persisted, and include Dart `loadMs` in the session meta; (2) record app version + build tag + device model + Android/WebView version in the first meta line; (3) record a connectivity/airplane-mode snapshot at session start and a restart/cold-start marker; (4) replace the hardcoded `conditions` string with UI-entered test conditions (noise/speed) plus an optional planted-error list that the scorer can consume as ground truth; (5) add a `score_sessions.py`-equivalent for Pro logs (or document that the PoC tool is the scorer); (6) add an explicit `inference-session-created`/`warmup-ok` meta line so Q1 is answered by a stated fact, not inferred from a `capabilities` event.

---

## F. Summary

### Diagnosis: VERIFIED (with one addition)
1. Cleartext fix — **verified**: scoped `networkSecurityConfig` (127.0.0.1/localhost only) in both workflows; no broad `usesCleartextTraffic` anywhere except two comments explaining why it is not used.
2. Model 404 — **verified exactly**: the loader ignores `modelUrl`, defaults to tier `full`, and fetches the relative registry path `models/spliced-clean/1-int8/model.onnx`, which the pre-fix server mapped to a non-existent nested file. **Addition:** the tier was also ignored — lite users would have received the full model even with a working mapping.

### WebViewAssetLoader: DO NOT ADOPT
Headers *can* be set (custom `PathHandler` + `WebResourceResponse` headers constructor) and downloaded files *can* be served — the strong prior was too broad — but only with a new native Android plugin, since `webview_flutter` 4.x exposes no interception API; it would not help the mic-permission unknown and adds unproven Cache Storage/`Range` behaviour. Keep `LocalServer` + the scoped cleartext config.

### Icon: 4/4 PASS (with 2 minor caveats)
(a) new mushaf+microphone icon confirmed by viewing + pixel checks (RGBA 1254×1254, transparent corners); (b) `make_icon.py` RGBA handling correct, but its docstring is stale (mentions the old green icon) and it writes legacy icons only (no adaptive-icon assets); (c) `build-pro.yml:317` still calls it; (d) PoC has no icon tooling and is untouched.

### Evidence trail: 3 exist, 1 partial, 2 gaps
Q1 session creation — **exists, with load-time evidence dropped**; Q2 audio analysis — **exists**; Q3 words returned — **exists** (counts; word list only in JSONL); Q4 deliberate error — **exists for detection, gap for "deliberate"** (no in-app ground truth; hardcoded `conditions`); Q5 restart-without-internet — **gap** (no connectivity/airplane/restart recording); Q6 device-vs-dev — **gap** (no device/app/build identity in logs).

### Single most important broken thing
Pre-fix, the engine **never used anything Dart passed it for the model**: `loadWebModel` ignored `modelUrl` and the tier, defaulted to `full`, and fetched a registry-relative path the server could not serve — so **every** tasmee' load 404'd no matter what the user had downloaded and verified, while `status()` still showed «مثبَّت — جاهز» because it only checks the flat files. The parallel worker's 00:37–00:38 fix addresses both halves (server registry→flat mapping + explicit `tier`), and the new pre-flight checks both URLs with exact sizes — but as of this snapshot **the bundle has not been rebuilt, no test covers the mapping, and nothing has run on a device**, so the fix is statically plausible, not proven.

### Still unverified (needs device/CI, not claimable here)
- Whether the S22 Ultra WebView reports `crossOriginIsolated === true` (threads > 1 path).
- Whether the WebView grants `getUserMedia` after app-level `RECORD_AUDIO`.
- The exact runtime `.wasm` request URL (the literal filename is absent from `bundle.js`; consistent with the layout, not observed live).
- The rebuilt `bundle.js` containing the 00:37 bridge fix, and any `flutter test`/`analyze` result for the edited files.
- Adaptive-icon behaviour of the new launcher icon on Android 8+.
