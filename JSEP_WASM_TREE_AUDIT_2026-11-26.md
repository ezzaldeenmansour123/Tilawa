# JSEP / WASM runtime wiring audit — Tilawa recitation engine

**Date:** 2026-11-26 (Asia/Aden) · **Auditor:** read-only audit, no project files edited
**Trees audited:** `~/workspace/tilawa-pro-full/` (primary, "Pro") and `~/workspace/tilawa-poc/` (lab, "PoC")
**Trigger (verified, not re-derived):** user on pro-build-28, lite tier:
`No onnxruntime-web provider could run the model (webgpu: Failed to fetch dynamically imported module: http://127.0.0.1:41651/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs; wasm: previous call to 'initWasm()' failed.)`
**Versions:** onnxruntime-web 1.30.0, `@tilawa/core` 1.0.0-rc.1 (both trees: `web/package.json`).
**Prior repair read first:** `~/workspace/tilawa/TASMEE_ENGINE_REPAIR_REPORT_2026-11-26.md` (§1 model-404 fix, §4 sources, §11 JSEP noted as "not downloaded, non-fatal").

## Verdict up front

1. **The JSEP pair appears NOWHERE in app code** — not in either `ModelManager` download list, not in either `status()` check, not in either pre-flight, not in either `LocalServer` file list, not in either workflow, test, or doc (outside the bundled `bundle.js` and the vendored `node_modules`). The only JSEP occurrences in the whole source trees are inside the minified `assets/web/bundle.js` (30× `jsep`, Pro and PoC) — i.e. inside onnxruntime-web itself.
2. **The server route for JSEP exists generically, the files do not.** `LocalServer`'s `/ort/` branch serves *any* path under `<modelDir>/ort/` — so `GET /ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs` routes to `<modelDir>/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs`, which was never downloaded, so it 404s with body `model file not found: /ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs`. This is a **missing-file 404, not a missing-route 404** — the fix is a download-list addition, not a server change.
3. **The webgpu-first provider order is an un-overridden library default.** Neither bridge passes `providers`; `@tilawa/core` defaults to `["webgpu", "wasm"]` (`web/node_modules/@tilawa/core/dist/runtime/web.js:38`). Because the phone's WebView exposes `navigator.gpu`, webgpu is attempted first, its JSEP dynamic import 404s, and that failure **poisons the wasm fallback**: the bundled ORT `initWasm()` guard (`assets/web/bundle.js`, minified, offset ≈855858: `if(Js)throw new Error("previous call to 'initWasm()' failed.")`) throws on the second attempt without retrying — so the wasm provider never even tries to load the threaded WASM files that *are* present and verified. The error text is therefore two linked failures, not two independent ones. (Call-chain detail marked INFERRED in §2.3 — consistent with the bundle code and the verbatim error, but not observed in a live trace.)
4. **No early diagnostic exists.** `crossOriginIsolated`, `typeof SharedArrayBuffer`, `navigator.gpu`, and the provider list are never measured before `loadWebModel` runs, and on a failed load Dart never receives any of them: `modelLoadMs` is posted only after success (§3).
5. **The ONNX I/O check could not have caught this.** It runs `onnxruntime-node` with `executionProviders: ['cpu']` on a dev machine — no WebView, no onnxruntime-web, no wasmPaths, no JSEP, no `navigator.gpu`, no COOP/COEP (§4).

---

## 1. Runtime fetch inventory

Conventions: `<port>` = random loopback port (`LocalServer.start` binds `loopbackIPv4, 0`); `<modelDir>` = `<support>/tilawa-models`; base URL `http://127.0.0.1:<port>/`. "Pre-flight" = `WebViewEngine._checkServed` (Dart `HttpClient`, 10 s timeout, 200 + non-empty, or 200 + exact bytes when `expectedBytes` is given). "Downloaded" = `ModelManager.download()` (pinned size + SHA-256, see §6). Both trees are identical in this inventory except for the bridge global name (`TilawaPro` vs `TilawaPoc`) and the Pro-only `bundleAvailable` gate; differences are called out per row where they exist.

### 1.1 Pro (`~/workspace/tilawa-pro-full/`)

| # | Runtime fetch (browser request) | Who fetches it | LocalServer route → on-disk file | Downloaded by ModelManager? | Pre-flight `_checkServed`? |
|---|---|---|---|---|---|
| 1 | `GET /tilawa.html` | Dart `loadRequest` (`webview_engine.dart:231`, 30 s page timeout) | `path == '/' \|\| '/tilawa.html'` → `_serveAsset('assets/web/tilawa.html')` (`local_server.dart:121-122`) | No — Flutter asset in APK | No (the page load itself is the check) |
| 2 | `GET /bundle.js` | `tilawa.html` `<script src="/bundle.js">` (`assets/web/tilawa.html:50`) | `path == '/bundle.js'` → `_serveAsset('assets/web/bundle.js')` (`local_server.dart:123-124`) | No — built by CI (`web/build.mjs`), 1,040,811 bytes locally; SHA-256 `cf55f32d…` (Pro) | **Yes** — 200 + non-empty only, no exact size (`webview_engine.dart:242-245`) |
| 3 | `GET /models/ref-v2.json` | Bridge `fetch(opts.referenceUrl)` (`web/src/bridge.js:55`); URL built in Dart (`webview_engine.dart:313-316`) | `/models/` → `_resolveModelFile` generic mapping → `<modelDir>/ref-v2.json` (`local_server.dart:125-145, 109-118`) | **Yes** — 4,749,281 B, SHA-256 `f236384e…` (`model_manager.dart:79-82, 91-96`) | **Yes** — 200 + exact 4,749,281 B (`webview_engine.dart:275-279`) |
| 4 | `GET /models/spliced-clean/1-int8/model.onnx` (full) **or** `GET /models/spliced-clean-lite/1-int8/model.onnx` (lite) | `@tilawa/core` `fetchModel`: `tier.base + tier.manifest.file`, relative to the page (`web/node_modules/@tilawa/core/dist/runtime/models.js`, `fetchFn(tier.base + tier.manifest.file)`; registry `base` in `models-v1.json`: `models/spliced-clean/1-int8/` / `models/spliced-clean-lite/1-int8/`) | `/models/` → `_registryModelPaths` (`local_server.dart:108-112`) → `<modelDir>/model-full.onnx` / `model-lite.onnx` | **Yes** — full 67,759,744 B SHA `714e98ad…`; lite 24,650,054 B SHA `4974de78…` (`model_manager.dart:51-71`) | **Yes** — 200 + exact tier bytes (`webview_engine.dart:270-274`); the flat URL in row 5 is *also* checked |
| 5 | `GET /models/model-<tier>.onnx` | **Nobody at runtime** — only the pre-flight fetches it. The bridge passes it as `modelUrl` but `loadWebModel` ignores `model` and fetches the registry path (row 4) instead (repair report §1; `bridge.js:67-72` comment) | `/models/` generic mapping → `<modelDir>/model-<tier>.onnx` (same file as row 4) | Yes (same file as row 4) | **Yes** — 200 + exact tier bytes (`webview_engine.dart:265-269`) |
| 6 | `GET /ort/1.30.0/ort-wasm-simd-threaded.mjs` | onnxruntime-web Emscripten glue, resolved against `wasmPaths` (bridge passes `'http://127.0.0.1:<port>/ort/1.30.0/'`, `webview_engine.dart:313-316` → `bridge.js:79`) | `/ort/` → `File('<modelDir>/ort/1.30.0/ort-wasm-simd-threaded.mjs')` (`local_server.dart:146-149`) | **Yes** — 24,381 B, SHA `e13f7f94…` (`model_manager.dart:127-137`) | **Yes** — 200 + non-empty only, **no exact size** (`webview_engine.dart:247-252`, loop over `kOrtWasmFiles`) |
| 7 | `GET /ort/1.30.0/ort-wasm-simd-threaded.wasm` | Same glue, same `wasmPaths` base | `/ort/` → `<modelDir>/ort/1.30.0/ort-wasm-simd-threaded.wasm` (`local_server.dart:146-149`) | **Yes** — 14,239,897 B, SHA `3398c10d…` (`model_manager.dart:127-137`) | **Yes** — 200 + non-empty only, no exact size (same loop) |
| 8 | `GET /ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs` | **onnxruntime-web, dynamically imported when the `webgpu` provider is attempted** — filename literal in bundle (`assets/web/bundle.js`, minified offset ≈518034: `u="ort-wasm-simd-threaded.jsep.mjs"` resolved against `wasmPaths`) | Route **EXISTS** (`/ort/` generic branch, `local_server.dart:146-149`) → file `<modelDir>/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs` **does not exist** → 404, body `model file not found: /ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs` (`local_server.dart:164-172`) | **NO — nowhere** (§6) | **NO** |
| 9 | `GET /ort/1.30.0/ort-wasm-simd-threaded.jsep.wasm` | Emscripten glue inside the JSEP module itself, via `locateFile("ort-wasm-simd-threaded.jsep.wasm", …)` (bundle offset ≈478495) — only reachable *after* row 8 succeeds, so on this phone it is never requested | Route **EXISTS** (`/ort/` generic) → file **does not exist** → would 404 the same way | **NO — nowhere** | **NO** |
| 10 | Cache Storage `https://tilawa.models/spliced-clean@1-int8/model.onnx` (or `-lite`) | `@tilawa/core` `cacheStorage().put(key, bytes)` after the row-4 fetch (`web/node_modules/@tilawa/core/dist/runtime/web.js:8-22`, `models.js: fetchModel` `storage.put`) — **not** an HTTP fetch from the server; a second on-device copy of the model | N/A (Cache API, not LocalServer) | N/A (derived from row 4 at runtime) | No |
| 11 | `getUserMedia` + AudioWorklet `blob:` URL | `@tilawa/core` `startMicrophone` (`web/node_modules/@tilawa/core/dist/runtime/web.js:75+`) — microphone straight into the engine, no server traffic | N/A | N/A | No |

Notes on the table:
- The `/models/` branch has no JSEP involvement at all; the JSEP 404 comes through the `/ort/` branch, whose mapping is purely generic (`File('${_modelDir.path}$path')`, `local_server.dart:149`) — it will serve a JSEP file the moment one is downloaded, with MIME `text/javascript` for `.mjs` / `application/wasm` for `.wasm` (`local_server.dart:58-66`) and COOP/COEP/CORP on every response (`local_server.dart:91-96`).
- Pre-flight asymmetry worth recording: model and reference are checked with **exact expected bytes**, but `bundle.js` and both WASM files are checked **200 + non-empty only** (`webview_engine.dart:335-379`, `_checkServed`). A truncated WASM file would pass pre-flight (disk-side `ortWasmReady()` size check is what would catch it — and it runs earlier in `load()`, `webview_engine.dart:160-166`).
- Pre-flight uses Dart `HttpClient`, not the WebView — it proves the server mapping, not that the WebView's fetch (under COEP `require-corp`) succeeds.

### 1.2 PoC (`~/workspace/tilawa-poc/`) — same inventory, three deltas

The PoC table is identical to §1.1 row-for-row, with these deltas (verified by diff):

| Area | Pro | PoC |
|---|---|---|
| Bridge global | `window.TilawaPro` (`web/src/bridge.js:51`); Dart calls `window.TilawaPro.init(…)` (`webview_engine.dart:309-318`) | `window.TilawaPoc` (`web/src/bridge.js:51`); Dart calls `window.TilawaPoc.init(…)` (`lib/webview_engine.dart:299-308`). `bridge.js` files differ only in the name/log tag (5 lines). |
| `bundle.js` | 1,040,811 B, SHA-256 `cf55f32d9280e5e62a86e704cda180ad92af8bb5cc7e7e2d9980321028bbd1e6` | 1,040,811 B, SHA-256 `9f319d745c7aee8b3a94e8a7f5040af88cb7f104adfa19c5bc3ac05d429d0614` (same size, different hash — the bridge-name difference). |
| Pre-flight call sites | `webview_engine.dart:242,247-252,265,270,275` | `lib/webview_engine.dart:237,243-247,260,265,270` — same URLs, same exact-size / non-empty split. |
| Server routes | `lib/features/recitation/local_server.dart:121-149` | `lib/local_server.dart:105-133` — same routes, same `_registryModelPaths` (`lib/local_server.dart:85-89`), same `/ort/` generic mapping (`lib/local_server.dart:133`). Only logging differs (Pro: injectable `onLog`, `local_server.dart:24-38`; PoC: `_logRequest` per response, `lib/local_server.dart:75-79`). |
| `status()` gate | `bundleAvailable` check first (`model_manager.dart:257-270`) | No bundle check at all (`lib/model_manager.dart:228-276`). |
| Download transport | Resumable (`ResumableDownload`, `.part` + Range + SHA before atomic rename) — `model_manager.dart:340-427` | Plain `HttpClient` + `.tmp` + size/SHA before rename — `lib/model_manager.dart:288-419`. Same file lists, same pinned sizes/SHAs. |

**JSEP confirmation (both trees): the JSEP pair appears in NO download list, NO server file list, NO pre-flight, and NO status check in either tree.** (§6, §7.)

---

## 2. Provider configuration

### 2.1 What the bridge passes — and what it does not

`web/src/bridge.js:75-81` (identical in both trees modulo the global name):

```js
const model = await loadWebModel({
  tier: opts.tier,
  model: opts.modelUrl,
  reference,
  wasmPaths: opts.wasmPaths,
  threads,
});
```

- **`providers` is never passed** — in either tree, in `bridge.js`, in Dart, or anywhere else in app source (grep: zero occurrences of `executionProviders` / `providers` in `lib/`, `web/src/`, `assets/web/tilawa.html`, tests, workflows of either tree; the only occurrences are inside `node_modules` and `check_onnx_io.mjs` — see §4).
- **`threads`** is bridge-computed, not Dart-supplied: `bridge.js:66`: `const threads = Math.max(2, Math.min(4, navigator.hardwareConcurrency || 4));` — i.e. 2–4 from `navigator.hardwareConcurrency`, clamped. Dart passes no thread value; the `init` args from Dart are only `{assetBase, tier, modelUrl, referenceUrl, wasmPaths}` (`webview_engine.dart:309-318` Pro / `lib/webview_engine.dart:299-308` PoC). Note `assetBase` is passed but never read by the bridge.
- **`wasmPaths`** is Dart-supplied as a plain string: `'${_server!.baseUrl}ort/$kOrtWebVersion/'` = `http://127.0.0.1:<port>/ort/1.30.0/` (Pro `webview_engine.dart:313-316`; PoC `lib/webview_engine.dart:299-308`).

### 2.2 What `@tilawa/core` does with those options

`web/node_modules/@tilawa/core/dist/runtime/web.js:34-54` (`loadWebModel`, same file in both trees' `node_modules`):

```js
if (o.wasmPaths) ort.env.wasm.wasmPaths = o.wasmPaths;          // :35-36
ort.env.wasm.numThreads = globalThis.crossOriginIsolated ? (o.threads ?? 1) : 1;  // :37
const providers = o.providers ?? ["webgpu", "wasm"];              // :38
for (const p of providers) {
  if (p === "webgpu" && !("gpu" in navigator)) { errors.push("webgpu: navigator.gpu missing"); continue; }  // :41-42
  try {
    const backend = await ortBackend(ort, bytes, `onnxruntime-web/${p}`, { executionProviders: [p] });  // :46
    await warmup(backend, tier.manifest);                         // :47
    return { manifest, backend, ... };
  } catch (e) { errors.push(`${p}: ${e.message}`); }
}
throw new Error(`No onnxruntime-web provider could run the model (${errors.join("; ")})`);  // :54
```

So the effective configuration on the phone is the **library default `["webgpu", "wasm"]`**, in that order, each attempted as a single-provider `InferenceSession.create` (`ort.js:1-3`: `ort.InferenceSession.create(model, { graphOptimizationLevel: "all", ...options })`). WebGPU is attempted whenever `'gpu' in navigator` — on the S22 Ultra WebView it evidently is present, since the error shows a webgpu attempt rather than `webgpu: navigator.gpu missing`. `numThreads` is the bridge's 2–4 **only if** `crossOriginIsolated` is true, else forced to 1 (`web.js:37`) — and whether the page actually is isolated on the phone is **unmeasured** (§3).

### 2.3 Why the wasm fallback never runs — the poisoned `initWasm()`

Two bundle facts (minified `assets/web/bundle.js`, single line; offsets measured in the Pro bundle — PoC bundle contains the same code at nearby offsets):

1. **WebGPU needs the JSEP module.** The loader resolves `ort-wasm-simd-threaded.jsep.mjs` against `wasmPaths` and dynamically imports it (offset ≈518034: `u="ort-wasm-simd-threaded.jsep.mjs", c=e??xg(u,t), … a=d?await jl(c):c??Ig(u,t)`). With `wasmPaths = http://127.0.0.1:<port>/ort/1.30.0/`, that import is exactly the URL in the user's error. The `.wasm` twin is located the same way inside the JSEP glue (offset ≈478495: `locateFile("ort-wasm-simd-threaded.jsep.wasm", …)`).
2. **A failed `initWasm()` is sticky.** The ORT init guard (offset ≈855858): `gI=async()=>{if(!Ks){if(ss)throw …"multiple calls to 'initWasm()' detected."; if(Js)throw new Error("previous call to 'initWasm()' failed."); … try{await np(ut.wasm),await yp(ut),Ks=!0}catch(e){throw Js=!0,e}…}}` — once an init attempt fails, `Js` is set and every later `initWasm()` throws immediately **without retrying or re-fetching anything**. The parallel guard exists for the raw WASM init too (`initializeWebAssembly`, offset ≈519034: `if(Gl)throw new Error("previous call to 'initializeWebAssembly()' failed.")`).

Mechanism (INFERRED, not live-traced — no phone trace exists): the webgpu attempt's JSEP import 404s → its `initWasm()` fails → `Js=true` → the loop's wasm attempt calls `initWasm()` again, which throws `previous call to 'initWasm()' failed` before touching the present threaded WASM files. That is why the error lists **both** providers failing even though `ort-wasm-simd-threaded.mjs` + `.wasm` are on disk, SHA-verified, and pre-flighted. The two halves of the message are one causal chain, not two independent defects. UNVERIFIED live: whether the webgpu attempt fails *inside* `initWasm()` (as opposed to at session creation after a successful init) — the bundle code is consistent with the init-failure reading, and no other path in the bundle produces the exact string `previous call to 'initWasm()' failed`.

Consequence for any fix (audit observation, not a change): adding the JSEP pair to the download list would let the webgpu attempt proceed; *alternatively*, passing `providers: ["wasm"]` would skip webgpu entirely and avoid the JSEP fetch — but that changes which backend runs, and the wasm path's own behaviour on this WebView (notably `crossOriginIsolated` / `SharedArrayBuffer`, §3) is still unmeasured. Both options need a phone test; neither is verified here.

---

## 3. Early-diagnostics gap — what Dart knows before `loadWebModel`, and what it never learns on failure

### 3.1 What is reported before the load, and where each value first becomes available

| Value | Earliest point it exists | Reported to Dart before `loadWebModel`? |
|---|---|---|
| `crossOriginIsolated` | In the page, as soon as `tilawa.html` executes (it's a `window` property); also inside the bridge at `init` time. | **No.** First (and only) reporting is `bridge.js:105` — `post({type:'modelLoadMs', …, crossOriginIsolated: globalThis.crossOriginIsolated, threads})` — which runs **only after `loadWebModel` resolves**. `tilawa.html` never reads it; Dart's bridge check (`webview_engine.dart:292-298` Pro) only evaluates `typeof window.TilawaPro.init === 'function'`. |
| `typeof SharedArrayBuffer` | In the page, same point as above; also computable inside the bundle's own feature check (`$g()` in the bundle). | **No — nowhere.** Zero occurrences of the literal `SharedArrayBuffer` as a *runtime read* in app source: it appears only in comments (`bridge.js:64`, `local_server.dart:70-73`, `model_manager.dart:103-106`, and the PoC equivalents). No code evaluates `typeof SharedArrayBuffer`. |
| `navigator.gpu` | In the page from load; read by `@tilawa/core` at `web.js:41` (`"gpu" in navigator`) inside the provider loop. | **No.** Never read by the bridge, `tilawa.html`, or Dart. Its presence on the phone is only *inferred* from the error text (a webgpu attempt happened, so the `navigator.gpu` gate passed). |
| Provider list `["webgpu","wasm"]` | In `@tilawa/core` defaults (`web.js:38`); nowhere in app code. | **No.** Dart never knows which providers will be tried, in which order. The `backend` field Dart eventually sees is `'unknown-yet'` in the provisional `ready` (`bridge.js:105,110-124`) and the real value only arrives with the first session's `capabilities` event (`bridge.js:150-153` → Dart `webview_engine.dart:441+`). |

### 3.2 `modelLoadMs` is success-only — verified

- Bridge: `modelLoadMs` is posted at `bridge.js:105`, **after** `await loadWebModel(…)` (`:75`) and after the warmup `probe` post (`:87`). The `catch` at `bridge.js:125-132` posts only `{type:'error', message:'فشل تحميل النموذج: ' + err.message, reason}` — no `ms`, no `backend`, no `crossOriginIsolated`, no `threads`, no `navigator.gpu`, no `SharedArrayBuffer`.
- Dart: `_onBridgeMessage` `case 'modelLoadMs'` (Pro `webview_engine.dart:512-540`; PoC `lib/webview_engine.dart:482-510`) stores the payload in `_lastModelLoad` for `beginLog` — and `beginLog` is only called when a session starts, i.e. after a successful load. On a failed load `_lastModelLoad` stays `null`, `_probePassed` stays `false`, and **no session log file is created at all** (bare load leaves no file — repair report §7/§11). Dart's `case 'error'` (Pro `:491-510`; PoC `:466-480`) completes the load completer with the bridge's message verbatim and attaches nothing else.
- The only other failure channel that could have named the JSEP URL is `onWebResourceError`: Pro stores it in `lastResourceError` (`webview_engine.dart:101-110, 208-216`) and includes it **only** in the bridge-missing error (`:299-307`); the bridge-`error` path does not attach it. PoC only `debugPrint`s it (`lib/webview_engine.dart:199-203`) and keeps no field. Whether a failed dynamic `import()` of the JSEP module even fires `onWebResourceError` in `webview_flutter` is **UNVERIFIED** — it is a subresource fetch failure, but no live trace confirms the callback fires for module imports.
- Net: on the exact failure the user hit, Dart's entire knowledge is the single `error` string `فشل تحميل النموذج: No onnxruntime-web provider could run the model (webgpu: …; wasm: …)`. `crossOriginIsolated`, `SharedArrayBuffer`, `navigator.gpu`, thread count, and provider list are all unknown to Dart at that moment — and unrecoverable afterwards, since nothing is logged to a file.

### 3.3 What `tilawa.html` does report (both trees)

- **Pro** `assets/web/tilawa.html` (64 lines): inline `__tilawaReport()` + `window.__tilawaBundleError` (fires on `<script src="/bundle.js" onerror=…>`, `:50`); `window.addEventListener('error', …)` forwarding `page-error` with filename:lineno (`:44-48`); posts `{type:'page-loaded'}` (`:54-56`); and an explicit missing-bridge check posting `bundle-error` / `bridge-missing` (`:58-61`). It fetches nothing itself except `/bundle.js` (`:50`). No environment values are read or posted.
- **PoC** `assets/web/tilawa.html` (46 lines): `window.addEventListener('error', …)` forwarding `js-error` only while `window.TilawaPoc` is undefined (`:26-33`); inline `onerror` on the bundle script posting `bundle-load-error` (`:35`); posts `{type:'page-loaded'}` (`:38-41`). No `__tilawaBundleError`, no missing-bridge check, no environment values. It fetches nothing itself except `/bundle.js`.
- In both trees the `page-loaded` message proves only that the inline script ran; it says nothing about the bundle, the model, WASM, or the environment (Dart's own comment: Pro `webview_engine.dart:374-377`).

---

## 4. The ONNX I/O check — what it verifies, and why it could not catch this failure

`web/check_onnx_io.mjs` is **byte-identical in both trees** (391 lines; `diff` clean). Invoked from CI for both tiers: Pro `.github/workflows/build-pro.yml:261-270`, PoC `.github/workflows/poc.yml:100-109`.

What it actually does:

1. **Session creation — with `onnxruntime-node`, provider `cpu` only.** `check_onnx_io.mjs:240-249`: `ort.InferenceSession.create(args.model, { executionProviders: ['cpu'], intraOpNumThreads: args.threads, graphOptimizationLevel: 'all' })` — explicitly documented as "the SAME session options @tilawa/core's Node loader uses" (`:9-11`). Both tiers, both trees, exit 0 in the repair verification (lite 75/75 I/O, full 99/99 I/O).
2. **I/O metadata comparison** against the tier manifest (`:154-232`): inputs `x` float32 `[1, window, mels]` (= `[1,45,80]`) + one feed per manifest `states` entry; outputs `log_probs` float32 with last dim = vocab 43 + `new_<state>` per state. Extra inputs/outputs are failures.
3. **Warmup-probe run** (`:270-300`): feeds built exactly like the web loader's warmup — `x` filled with `fbank.padValue` (-23.0259), states zero-filled — then verifies `log_probs` shape/data length and every `new_<state>` dtype/dims (`:303-340`).
4. **Manifest-vs-file integrity**: model size and SHA-256 vs the manifest (`:196-201`).

What it does **not** do — and why this failure is invisible to it:

| Phone-failure ingredient | Present in `check_onnx_io.mjs`? |
|---|---|
| onnxruntime-web (browser build) | **No** — imports `onnxruntime-node` (`:52`). Different package, different backend, different loader. |
| WebGPU provider / `navigator.gpu` | **No** — provider is hard-coded `['cpu']`; Node has no `navigator.gpu`. |
| WASM files / `wasmPaths` / JSEP pair | **No** — no WASM file is loaded, no `wasmPaths` is set, no `.mjs`/`.wasm` is fetched. The check never touches `<modelDir>/ort/`. |
| WebView / COOP+COEP / `crossOriginIsolated` / `SharedArrayBuffer` | **No** — runs in Node on a dev machine/CI runner; there is no page, no headers, no isolation. |
| `LocalServer` routes / the `/ort/` mapping | **No** — reads the `.onnx` file straight off disk (`--model` path). A wrong server mapping cannot fail it. |
| The model 404 fixed on 2026-11-26 | **No** — same reason: direct disk read, no registry-path fetch. |
| Microphone / `createTilawa` / sessions | **No** — stops after the probe run; no `loadWebModel`, no `createTilawa`, no session. |

The file says so itself (`check_onnx_io.mjs:50-52` and `:1-8`): "DEV ENVIRONMENT ONLY … It NEVER proves tasmee' works on the phone." **Verdict: a PASS here is compatible with the phone failing exactly as observed.** It answers "does the session create and does the I/O match" for the model file — which was never the broken part. The broken part is the *browser runtime's provider bootstrap* (JSEP fetch + poisoned `initWasm()`), which exists only in the WebView path. The `smoke-bundle.mjs` check has the same blind spot by design: it only evaluates `bundle.js` in Node and asserts the four bridge methods exist — `init()` is never called, no WASM is instantiated (`web/smoke-bundle.mjs`, both trees; Pro version's `GLOBAL_NAME = 'TilawaPro'`, PoC's `'TilawaPoc'`).

---

## 5. `tilawa.html` — exact contents (both trees)

Covered in §3.3. Summary table:

| | Pro `assets/web/tilawa.html` (64 lines) | PoC `assets/web/tilawa.html` (46 lines) |
|---|---|---|
| Script tags | One external: `<script src="/bundle.js" onerror="window.__tilawaBundleError()">` (`:50`); two inline scripts (`:27-49`, `:51-62`) | One external: `<script src="/bundle.js" onerror="…postMessage(bundle-load-error)…">` (`:35`); two inline scripts (`:25-34`, `:36-43`) |
| Inline diagnostics | `__tilawaReport()` helper; `window.onerror`-style `error` listener → `page-error` (filename:lineno); `__tilawaBundleError` → `bundle-error`/`bundle-load-failed`; missing-bridge check → `bundle-error`/`bridge-missing` | `error` listener → `js-error` (only while bridge undefined); inline `onerror` → `bundle-load-error`; no missing-bridge check |
| `page-loaded` | Posted `:54-56` | Posted `:38-41` |
| Fetches itself | Only `/bundle.js`. No model, reference, WASM, or JSEP fetch from the HTML. | Same. |
| Environment reads | None (`crossOriginIsolated`, `SharedArrayBuffer`, `navigator.gpu` never read). | None. |

---

## 6. ModelManager — download + status (both trees)

Pinned identities (identical in both trees; Pro `lib/features/recitation/model_manager.dart`, PoC `lib/model_manager.dart`):

| Asset | Size (bytes) | SHA-256 (prefix) | Source URL |
|---|---|---|---|
| full model `model-full.onnx` (`spliced-clean@1-int8`) | 67,759,744 | `714e98ad…` | `https://tilawa.dev/v1/models/spliced-clean/1-int8/model.onnx` |
| lite model `model-lite.onnx` (`spliced-clean-lite@1-int8`) | 24,650,054 | `4974de78…` | `https://tilawa.dev/v1/models/spliced-clean-lite/1-int8/model.onnx` |
| reference `ref-v2.json` | 4,749,281 | `f236384e…` | `https://tilawa.dev/v1/reference/ref-v2.json` (also: exactly 6,236 ayahs) |
| `ort-wasm-simd-threaded.mjs` | 24,381 | `e13f7f94…` | `https://cdn.jsdelivr.net/npm/onnxruntime-web@1.30.0/dist/ort-wasm-simd-threaded.mjs` |
| `ort-wasm-simd-threaded.wasm` | 14,239,897 | `3398c10d…` | `…/dist/ort-wasm-simd-threaded.wasm` |
| `ort-wasm-simd-threaded.jsep.mjs` | — | — | **Not listed anywhere** |
| `ort-wasm-simd-threaded.jsep.wasm` | — | — | **Not listed anywhere** |

### 6.1 `download()` — exact lists

- **Pro** (`model_manager.dart:340-396`): 3 phases, total = model + reference + WASM. (1) Model via `ResumableDownload.downloadChecked` (`.part` + Range + SHA before atomic rename). (2) Reference, re-downloaded only if `referenceOk()` fails. (3) `_downloadOrtWasm` (`:399-427`): loops over the **2-entry** `kOrtWasmAssets` (`:127-137`), each via `downloadChecked` from `$kOrtBaseUrl/<name>`. No JSEP entry, no JSEP URL, no JSEP size/SHA constant.
- **PoC** (`lib/model_manager.dart:288-313`): same 3 phases with plain `HttpClient` + `.tmp` + size/SHA before rename (`_downloadChecked` `:375-404`, `_downloadReference` `:340-373`, `_downloadOrtWasm` `:315-338` looping the same 2-entry `kOrtWasmAssets`, `:127-141`). No JSEP anywhere.
- The dev-side mirror `tools/download_assets.py` agrees: `ORT_WASM_FILES = ["ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"]` (Pro `:75-78`, PoC `:64-67`; Pro also pins sizes/SHAs in `ORT_WASM`, `:79-92`). No JSEP entry there either.

### 6.2 `status()` — exact checks

- **Pro** (`model_manager.dart:253-322`): bundle check (`bundleAvailable`, `:257-270`) → model exists + exact size + SHA (`:271-296`) → `referenceOk()` (size + SHA + 6,236 ayahs, `:197-216`) → `ortWasmVerified()` (both WASM files, size + SHA, `:185-195`). `ready` only if all pass. `ortWasmReady()` (size-only, `:171-181`) is the fast pre-load gate used by `load()`.
- **PoC** (`lib/model_manager.dart:228-276`): same minus the bundle check — model size+SHA → `referenceOk()` → `ortWasmVerified()`. Same 2-file WASM lists.
- **In both trees `status()` can report "ready" while the JSEP pair is absent** — it never looks for it. That is exactly what happened on pro-build-28: lite showed ready, then `loadWebModel` failed on the JSEP import.

### 6.3 Byte/SHA cost of adding the JSEP pair (measured, not fetched by the app)

Measured from the vendored npm package already on disk (`web/node_modules/onnxruntime-web/dist/`, identical sizes in both trees; SHA-256 computed locally 2026-11-26 — these are **not** pinned constants in app code, and must be re-verified against the jsDelivr listing before being pinned):

| File | Bytes | SHA-256 (full, computed from `node_modules`) |
|---|---|---|
| `ort-wasm-simd-threaded.jsep.mjs` | 46,851 | `709853412fd1ffc34247af1e73569227b5b79629c5ca3f59cc39cf7e500e4947` |
| `ort-wasm-simd-threaded.jsep.wasm` | 28,312,028 | `3ad23231b5bd6d9dda55a7f84606315e0bf35b6750c28ee993c987c54cacab0f` |
| **Pair total** | **28,358,879 (~28.4 MB)** | — |

Context: current WASM total is 14,264,278 B; adding the pair roughly triples the runtime download (to ~42.6 MB) and adds ~28.4 MB to the per-tier install (lite total would go from ~43.7 MB to ~72.1 MB; full from ~86.8 MB to ~115.2 MB, model + ref + all runtime files). The `.wasm` alone is ~2× the existing threaded `.wasm`. Whether the JSEP `.wasm` is even needed if the webgpu path is skipped (providers `["wasm"]`) is **UNVERIFIED** — the bundle's init-wasm worker defaults the `wasm` path to the JSEP `.wasm` URL when `wasmPaths` is unset (bundle offset ≈856196), but the bridge *does* set `wasmPaths`, so that default does not apply here; the non-JSEP `.wasm` is what the wasm provider loads.

---

## 7. Every JSEP occurrence in either tree (whole-tree grep)

Method: `grep -r -i -l --exclude-dir=node_modules --exclude-dir=build --exclude-dir=.git "jsep"` over each tree, plus targeted greps of `node_modules`, workflows, docs, and tests. (`/tmp` was 100% full during this audit, so large recursive greps were run as counts/lists only.)

| Location | Occurrences |
|---|---|
| **Pro source** (`lib/`, `web/src/`, `web/*.mjs`, `assets/`, `test/`, `tools/`, `.github/`, `docs/`, `*.md`) | **1 file only: `assets/web/bundle.js`** — 30× `jsep` (minified onnxruntime-web code: `jsepInit`, `jsepRegisterBuffer`, `ort-wasm-simd-threaded.jsep.mjs/.wasm` filename literals, `jsepOnCreateSession`, etc.). Zero in any `.dart`, `.js` source, `.html`, test, workflow, or doc. |
| **PoC source** (same scope) | **1 file only: `assets/web/bundle.js`** — same 30×, same minified code. Zero elsewhere. |
| `web/node_modules/onnxruntime-web/dist/` (both trees) | The npm package **ships** the pair: `ort-wasm-simd-threaded.jsep.mjs` (46,851 B) + `ort-wasm-simd-threaded.jsep.wasm` (28,312,028 B) sit on disk in `node_modules` — but nothing in the build (`web/build.mjs`, both trees) copies them: esbuild bundles only `src/bridge.js` → `assets/web/bundle.js`; the `.wasm`/`.mjs` runtime files are **not** bundled by design (`build.mjs:1-7`) and are instead expected to be downloaded at runtime by `ModelManager`. The JSEP pair is therefore present in the dev tree and absent from the phone. |
| `web/node_modules/@tilawa/core/dist/` (both trees) | **0 files** contain `jsep` — the core library never names the JSEP files; it only triggers them indirectly via onnxruntime-web's webgpu provider. |
| Repair report `~/workspace/tilawa/TASMEE_ENGINE_REPAIR_REPORT_2026-11-26.md` §11 | The only *prose* mention anywhere near the trees: "ملفَا JSEP الخاصان بـ WebGPU (`ort-wasm-simd-threaded.jsep.*`) غير منزّلين ولا مُقدَّمين — غير قاتل (حلقة المزوّدين تنتقل إلى `wasm`)". That parenthetical is now **disproved by the phone error**: the provider loop does *not* cleanly fall through to wasm, because the failed webgpu attempt poisons `initWasm()` (§2.3). |

---

## 8. Consolidated findings

| # | Finding | Evidence |
|---|---|---|
| F1 | JSEP pair is downloaded, served, pre-flighted, and status-checked **nowhere** in either tree. | §1 tables (rows 8–9), §6, §7. |
| F2 | The `/ort/` server route would serve JSEP files if they existed — the 404 is missing-file, not missing-route. | `local_server.dart:146-149` (Pro), `lib/local_server.dart:133` (PoC); 404 body at Pro `:164-172`. |
| F3 | Provider order is the un-overridden `@tilawa/core` default `["webgpu","wasm"]`; the bridge passes no `providers`. | `bridge.js:75-81` (both); `web.js:38` (`@tilawa/core`). |
| F4 | WebGPU is attempted because `'gpu' in navigator` on the phone; its JSEP dynamic import 404s against `wasmPaths`. | `web.js:41-42`; bundle offset ≈518034; user error URL. |
| F5 | The failed webgpu attempt poisons the wasm fallback via the sticky `initWasm()` failure flag — the wasm provider never loads the present threaded WASM. | Bundle offsets ≈855858 (`initWasm` guard) and ≈519034 (`initializeWebAssembly` guard); error text matches verbatim. Mechanism INFERRED (§2.3), not live-traced. |
| F6 | `threads` is bridge-computed (2–4 from `hardwareConcurrency`) but forced to 1 by `@tilawa/core` when `crossOriginIsolated` is false. Whether the phone page is isolated is unmeasured. | `bridge.js:66`; `web.js:37`. |
| F7 | No pre-load diagnostic reads `crossOriginIsolated`, `SharedArrayBuffer`, or `navigator.gpu` anywhere in app code. | §3.1; `SharedArrayBuffer` appears only in comments. |
| F8 | `modelLoadMs` (the only carrier of `crossOriginIsolated`/`threads`) is posted only after successful `loadWebModel`; on failure Dart receives only the `error` string, and no log file is written. | `bridge.js:105` vs `:125-132`; `webview_engine.dart:512-540` vs `:491-510` (Pro); PoC equivalents §3.2. |
| F9 | `status()` "ready" does not imply the engine can load: it verifies model + reference + 2 WASM files only. | §6.2. |
| F10 | `check_onnx_io.mjs` (identical in both trees) uses `onnxruntime-node`/`cpu` and cannot catch a WebView/JSEP/provider failure; neither can `smoke-bundle.mjs`. | §4. |
| F11 | The repair report's §11 claim that missing JSEP is "non-fatal" because the loop "falls through to wasm" is contradicted by the observed error. | §7, last row; §2.3. |
| F12 | Adding the JSEP pair would cost ~28.4 MB download/install per device (sizes/SHAs measured from `node_modules`, §6.3 — **not yet pinned or verified against jsDelivr**). The alternative (providers `["wasm"]`) avoids the JSEP fetch but is itself untested on the phone. | §6.3, §2.3. |

## 9. What was NOT verified (UNVERIFIED items)

- Whether a failed dynamic `import()` of the JSEP module fires `webview_flutter`'s `onWebResourceError` (Pro stores it, PoC only logs it) — no live trace.
- The exact internal call chain webgpu-attempt → JSEP import → `initWasm()` failure (bundle code + error text make it the coherent reading, but it is inferred, not traced on-device).
- Whether `numThreads = 1` (if `crossOriginIsolated` were false) changes which WASM filename ORT 1.30.0 requests — the 1.30.0 package ships only threaded builds, but the filename selection under `numThreads = 1` was not traced.
- Whether the JSEP `.wasm` is required in addition to the `.mjs` if the webgpu path is kept, and whether `providers: ["wasm"]` alone loads cleanly on the S22 Ultra WebView — both need a phone test.
- The JSEP SHA-256 values in §6.3 are computed from the local `node_modules` copy; they have **not** been verified against the jsDelivr listing or the npm tarball, and must not be pinned as constants on this evidence alone.
- `flutter analyze` / `flutter test` were not run (read-only audit; no SDK claim is made either way).

## 10. Files read (audit trail)

Pro: `web/src/bridge.js` (197 lines), `assets/web/tilawa.html` (64), `lib/features/recitation/local_server.dart` (190), `lib/features/recitation/webview_engine.dart` (707), `lib/features/recitation/model_manager.dart` (427), `web/check_onnx_io.mjs` (391), `web/build.mjs`, `web/smoke-bundle.mjs`, `web/package.json`, `tools/download_assets.py` (ORT section), `.github/workflows/build-pro.yml` (ONNX I/O step), `test/local_server_test.dart` (ORT section), `assets/web/bundle.js` (minified, 1,040,811 B — offsets cited, not lines), `web/node_modules/@tilawa/core/dist/runtime/{web,ort,models,registry}.js` + `models-v1.json`, `web/node_modules/onnxruntime-web/dist/` (JSEP file listing/sizes).
PoC: same set under `lib/` (flat layout) + `web/src/bridge.js`, `assets/web/tilawa.html` (46), `web/check_onnx_io.mjs` (identical — `diff` clean), `.github/workflows/poc.yml` (ONNX I/O step), `test/local_server_test.dart` (ORT section). Diffs run: `bridge.js` (name-only), `local_server.dart`, `webview_engine.dart`, `model_manager.dart`, `check_onnx_io.mjs`.
Prior report: `~/workspace/tilawa/TASMEE_ENGINE_REPAIR_REPORT_2026-11-26.md` (read first, per task).
