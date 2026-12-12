# JSEP / WASM forensics — Tilawa recitation engine backend failure

- **Date:** 2026-11-26
- **Observed failure (user, pro-build-28, lite tier):** `No onnxruntime-web provider could run the model (webgpu: no available backend found. ERR: [webgpu] TypeError: Failed to fetch dynamically imported module: http://127.0.0.1:41651/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs; wasm: no available backend found. ERR: [wasm] Error: previous call to 'initWasm()' failed.)`
- **Versions:** onnxruntime-web **1.30.0**, @tilawa/core **1.0.0-rc.1** (`web/package.json`), built bundle `assets/web/bundle.js` (1,040,811 bytes, esbuild IIFE, minified).
- **Method / sourcing note:** read-only inspection. The upstream TypeScript was read from the **pinned local copy** in `web/node_modules/onnxruntime-web@1.30.0` and `web/node_modules/@tilawa/core@1.0.0-rc.1` (same versions as `package.json` and as the bundle's own version string `uy="1.30.0"`, bundle offset ~3,100), and every claim was cross-checked against the minified code in `assets/web/bundle.js`. Fetching the same files from unpkg/jsDelivr via the browser tool was attempted and failed with a local browser-service error (not a source failure), so no unpkg/jsDelivr copy was read; line references below are to the local npm copies, bundle offsets to `bundle.js`. Nothing was edited.

## Verdict up front

The failure is **not** a WebGPU problem and **not** a cross-origin-isolation problem. It is a **missing-file problem compounded by a poisoned retry**:

1. The 1.30.0 "all" build loads **only** the JSEP build: `ort-wasm-simd-threaded.jsep.mjs` (+ `ort-wasm-simd-threaded.jsep.wasm`). The app downloads and serves only the **non-JSEP** pair (`ort-wasm-simd-threaded.mjs` / `.wasm`), which this build **never requests** (0 occurrences of either non-JSEP filename in `bundle.js`).
2. The webgpu attempt therefore dies in the **shared, provider-agnostic** WASM initialisation, on the dynamic `import()` of the missing `.jsep.mjs`. That failure sets a module-level `aborted` flag.
3. The wasm attempt never re-tries anything: it throws immediately from the `aborted` guard — `previous call to 'initWasm()' failed`. The two error segments in the user's message are **one root cause + its poisoned shadow**, not two independent failures.
4. Even without the poisoning, the wasm attempt would fail identically on the same missing `.jsep.mjs` (and then on the missing `.jsep.wasm`).

---

## 1. `initWasm()`: when it runs, what it does, what produces "previous call to 'initWasm()' failed"

There are **two stacked layers** with near-identical guard flags. The error string in the user's log comes from the **outer** layer.

### 1a. Outer layer — `initializeWebAssemblyAndOrtRuntime()` ("initWasm")

Source: `web/node_modules/onnxruntime-web/lib/wasm/proxy-wrapper.ts:81-160` (bundle `gI`, offset ~855,858).

Call order, per provider attempt (`lib/backend-wasm.ts:69-76`, `OnnxruntimeWebAssemblyBackend.init`):

```ts
async init(backendName: string): Promise<void> {
  initializeFlags();
  await initializeWebAssemblyAndOrtRuntime();  // <-- "initWasm", runs FIRST
  await initializeOrtEp(backendName);          // <-- EP-specific init, runs SECOND
}
```

So `initWasm` runs **before** any provider-specific work (before the `navigator.gpu` check, before `requestAdapter`, before JSEP init) and **once per `InferenceSession.create()` call**, via `resolveBackendAndExecutionProviders` (see §2). The guard, `proxy-wrapper.ts:81-92`:

```ts
export const initializeWebAssemblyAndOrtRuntime = async (): Promise<void> => {
  if (initialized) { return; }
  if (initializing) { throw new Error("multiple calls to 'initWasm()' detected."); }
  if (aborted) { throw new Error("previous call to 'initWasm()' failed."); }
  initializing = true;
```

The flag `aborted` (module-level `let aborted = false`, line ~15) is set in exactly two places:

- Non-proxy path, `proxy-wrapper.ts:150-158` — the path taken here (see below):
  ```ts
  try {
    await initializeWebAssembly(env.wasm);
    await core.initRuntime(env);
    initialized = true;
  } catch (e) { aborted = true; throw e; } finally { initializing = false; }
  ```
- Proxy-worker path, `proxy-wrapper.ts:50-53`: the worker's `init-wasm` message arrives with `err`, setting `aborted = true`.

**The proxy path is NOT taken in this app.** `isProxy()` (`proxy-wrapper.ts:24`) is `!!env.wasm.proxy && typeof document !== 'undefined'`, and `initializeFlags()` (`lib/backend-wasm.ts:32-34`) defaults `env.wasm.proxy` to `false` when unset. Nothing in the bridge or @tilawa/core sets `proxy`. Bundle confirms: `Ni=()=>!!ut.wasm.proxy&&typeof document<"u"` (offset ~855,263) and `Qd()` sets `ut.wasm.proxy=!1` (offset ~860,300). So the observed failure ran the non-proxy branch, and `aborted` was set by the `catch` at `proxy-wrapper.ts:156` when the inner `initializeWebAssembly` threw.

### 1b. Inner layer — `initializeWebAssembly()` (bundle `np`, offset ~519,034)

Source: `web/node_modules/onnxruntime-web/lib/wasm/wasm-factory.ts:96-248`. Its own guards (`wasm-factory.ts:97-106`):

```ts
if (initialized) { return Promise.resolve(); }
if (initializing) { throw new Error("multiple calls to 'initializeWebAssembly()' detected."); }
if (aborted) { throw new Error("previous call to 'initializeWebAssembly()' failed."); }
initializing = true;
```

Step by step, in order:

1. **SIMD check** (`wasm-factory.ts:115-129`). `flags.simd === false` skips the check; `'relaxed'` validates relaxed SIMD; otherwise fixed SIMD is validated via `WebAssembly.validate` on a SIMD probe module. Failure throws `WebAssembly SIMD is not supported in the current environment.` / `Relaxed WebAssembly SIMD is not supported…`. (@tilawa never sets `simd`, so the fixed-SIMD check runs. On any modern Chrome/WebView this passes; it is not the observed failure.)
2. **JSPI check** (`wasm-factory.ts:131-135`) — only `if (BUILD_DEFS.ENABLE_JSPI)`. Not applicable to this build: the bundle's `np` contains no JSPI check. (UNVERIFIED from the bundle alone whether the `ort/all` build defines `ENABLE_JSPI=false`; the minified code simply has no such branch.)
3. **Multi-thread check** (`wasm-factory.ts:131-149`). `isMultiThreadSupported()` returns false if `typeof SharedArrayBuffer === 'undefined'`, or if a SAB cannot be posted through a `MessageChannel`, or if a shared-memory WASM module fails `WebAssembly.validate`. If `numThreads > 1` and multi-threading is unsupported, it does **not** throw — it warns twice and forces `flags.numThreads = numThreads = 1` (see §4).
4. **Module import** — `await importWasmModule(mjsPathOverride, wasmPrefixOverride, numThreads > 1, …)` (`wasm-factory.ts:160-165`). This is where the observed failure happens: the dynamic `import()` of `ort-wasm-simd-threaded.jsep.mjs` (see §3). A fetch 404 surfaces as `TypeError: Failed to fetch dynamically imported module: <url>`. If no script source URL can be determined at all, it throws `cannot determine the script source URL.`
5. **Module instantiation** — `ortWasmFactory(config)` (`wasm-factory.ts:185-241`). `config.locateFile` resolves the `.wasm` filename (see §4). On rejection the handler sets `initializing = false; aborted = true;` (`wasm-factory.ts:230-236`) — i.e. a `.wasm` 404 / corrupt bytes / worker-spawn failure also poisons this layer. On success it sets `initialized = true`.
6. **Timeout race** — `await Promise.race(tasks)` with an optional timeout task (`wasm-factory.ts:167-248`). `initTimeout` defaults to `0` (disabled) via `initializeFlags()` (`lib/backend-wasm.ts:18-20`); @tilawa never sets it, so no timeout applies here. Note: a timeout throw does **not** itself set `aborted` in this layer (only the factory-rejection handler does), but the in-flight factory promise may later set `initialized` or `aborted` — a latent race, not relevant here.

### 1c. Every condition that can make initWasm fail

| # | Condition | Layer / outcome |
|---|---|---|
| 1 | `ort-wasm-simd-threaded.jsep.mjs` missing / 404 / non-200 (or cross-origin fetch blocked) | **Observed.** `importWasmModule` → dynamic `import()` rejects → `initializeWebAssembly` throws → outer `aborted=true`. |
| 2 | `ort-wasm-simd-threaded.jsep.wasm` missing / 404 / HTML error page served as wasm | Factory instantiation rejects (`wasm streaming compile failed… falling back to ArrayBuffer instantiation`, then reject) → both layers' `aborted=true`. Would be the *next* failure after fixing (1). |
| 3 | WebAssembly SIMD unsupported (`WebAssembly.validate` of the SIMD probe fails) | Throws before any fetch: `WebAssembly SIMD is not supported in the current environment.` → `aborted=true`. |
| 4 | `SharedArrayBuffer` undefined / SAB not transferable / shared-memory validate fails, with `numThreads > 1` | **Not a failure.** Warns and falls back to `numThreads = 1` (§4). |
| 5 | `crossOriginIsolated === false` | **Not a failure by itself.** Only matters via (4): it is the usual reason SAB is undefined in Chrome. @tilawa additionally forces `numThreads = 1` in that case before ORT runs. |
| 6 | A previous call already failed (`aborted === true` in either layer) | Throws immediately — `previous call to 'initWasm()' failed.` (outer) / `previous call to 'initializeWebAssembly()' failed.` (inner) — **without retrying the fetch**. This is the wasm segment of the user's error. |
| 7 | Two concurrent calls (`initializing === true`) | `multiple calls to 'initWasm()' detected.` — not observed; @tilawa awaits each provider attempt sequentially. |
| 8 | `_OrtInit(numThreads, logLevel)` returns non-zero (`core.initRuntime`, `wasm-core-impl.ts` `initOrt`) | Throws `Can't initialize onnxruntime.` → outer `aborted=true`. Not observed. |
| 9 | PThread worker spawn failure (threads > 1, worker construction blocked) | Surfaces as factory rejection → `aborted=true` in the inner layer. Not observed (init died at the `.mjs` import, before workers). |
| 10 | `initTimeout` exceeded (if ever set > 0) | Throws `WebAssembly backend initializing failed due to timeout: …ms`. Disabled here (`initTimeout = 0`). |

**Not** a failure cause: `navigator.gpu` absent, `requestAdapter()` returning null, or any WebGPU-specific error — those can only happen in `initializeOrtEp`, which runs **after** `initWasm` succeeds and therefore never ran in the observed failure.

## 2. Provider fallback: yes, the failed webgpu attempt poisons the wasm attempt

### 2a. @tilawa/core's loop (outer fallback)

Source: `web/node_modules/@tilawa/core/dist/runtime/web.js:29-55` (`loadWebModel`; bundle `Lu`, offset ~1,020,165–1,020,656):

```ts
const providers = o.providers ?? ["webgpu", "wasm"];
const errors = [];
for (const p of providers) {
  if (p === "webgpu" && !("gpu" in navigator)) { errors.push("webgpu: navigator.gpu missing"); continue; }
  try {
    const backend = await ortBackend(ort, bytes, `onnxruntime-web/${p}`, { executionProviders: [p] });
    await warmup(backend, tier.manifest);
    return { manifest: tier.manifest, backend, supported: tier.supported, fromCache, fallbacks: errors };
  } catch (e) { errors.push(`${p}: ${e.message}`); }
}
throw new Error(`No onnxruntime-web provider could run the model (${errors.join("; ")})`);
```

`ortBackend` (`@tilawa/core/dist/runtime/ort.js`) is a thin wrapper: `ort.InferenceSession.create(model, { graphOptimizationLevel: "all", ...options })`. So each provider is a **separate** `InferenceSession.create()` call with a single-element `executionProviders` list. The default order is `["webgpu", "wasm"]` — confirmed in source and in the bundle (`let l=e.providers??["webgpu","wasm"]`, offset ~1,020,500).

### 2b. onnxruntime-web's internal aggregation (inner fallback)

Source: `web/node_modules/onnxruntime-common/lib/backend-impl.ts:120-138` (`resolveBackendAndExecutionProviders`; bundle `sy`, offset ~1,739–2,939):

```ts
for (const backendName of backendNames) {
  const resolveResult = await tryResolveAndInitializeBackend(backendName);
  if (typeof resolveResult === 'string') { errors.push({ name: backendName, err: resolveResult }); }
  else { if (!backend) { backend = resolveResult; } if (backend === resolveResult) { availableBackendNames.add(backendName); } }
}
if (!backend) {
  throw new Error(`no available backend found. ERR: ${errors.map((e) => `[${e.name}] ${e.err}`).join(', ')}`);
}
```

`tryResolveAndInitializeBackend` (`backend-impl.ts:74-101`) caches failure **per backend name**:

```ts
if (backendInfo.initialized) { return backendInfo.backend; }
else if (backendInfo.aborted) { return backendInfo.error!; }
```

### 2c. The poisoning mechanism — two levels, and which one bit here

- **Registration:** `lib/index.ts:39-45` registers **one shared singleton** (`wasmBackend`, `new OnnxruntimeWebAssemblyBackend()`) under four names: `registerBackend('webgpu', wasmBackend, 5)`, `('webnn', …, 5)`, `('cpu', …, 10)`, `('wasm', …, 10)`. Bundle confirms: `Li("webgpu",e,5),Li("webnn",e,5),Li("cpu",e,10),Li("wasm",e,10)` (offset ~860,900).
- **Per-name cache (backend-impl):** the `webgpu` entry is marked `aborted` after its failure, so a *repeat* webgpu attempt would return the cached error without re-running init. This does **not** affect the `wasm` entry — it has its own `BackendInfo`.
- **Shared singleton flags (the actual poison):** `wasmBackend.init("webgpu")` and `wasmBackend.init("wasm")` both call the **same module-level** `initializeWebAssemblyAndOrtRuntime()` / `initializeWebAssembly()`, whose `initialized` / `initializing` / `aborted` flags live in module scope (`proxy-wrapper.ts`, `wasm-factory.ts`), not per backend name. The webgpu attempt set `aborted = true` in both layers (§1). The wasm attempt therefore throws at the guard (`proxy-wrapper.ts:89`) before any fetch, before `initializeFlags` could matter, before `initEp`. **The two failures are not independent: the wasm failure is a deterministic echo of the webgpu failure.**
- **Independent doom, on top of the poisoning:** even if the flags were reset, the wasm attempt runs the same `initializeWebAssembly` with the same `wasmPaths` and the same hardcoded JSEP filename, so it would 404 on `ort-wasm-simd-threaded.jsep.mjs` exactly as webgpu did. And `initEp('wasm')` has no wasm-specific branch (`wasm-core-impl.ts`, `initEp`: only `webgpu` and `webnn` branches) — the wasm EP contributes no separate initialisation that could succeed where webgpu failed. There is no code path in which the wasm attempt could have succeeded with the files as served.

### 2d. Reconstructing the user's exact error string

1. `loadWebModel` tries `webgpu`: `InferenceSession.create(bytes, {executionProviders: ["webgpu"]})` → `resolveBackendAndExecutionProviders` tries backend `webgpu` → `backend.init("webgpu")` → `initWasm` → `initializeWebAssembly` → `importWasmModule` dynamic `import()` of `…/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs` → 404 → `TypeError: Failed to fetch dynamically imported module: …`. Inner error string: `no available backend found. ERR: [webgpu] TypeError: Failed to fetch dynamically imported module: http://127.0.0.1:41651/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs`. @tilawa prefixes `webgpu: `.
2. `loadWebModel` tries `wasm`: `InferenceSession.create(bytes, {executionProviders: ["wasm"]})` → backend `wasm` is a different `BackendInfo` (not aborted) → `backend.init("wasm")` → `initializeWebAssemblyAndOrtRuntime()` → guard throws `Error: previous call to 'initWasm()' failed.` Inner string: `no available backend found. ERR: [wasm] Error: previous call to 'initWasm()' failed.` @tilawa prefixes `wasm: `.
3. `loadWebModel` throws `No onnxruntime-web provider could run the model (webgpu: …; wasm: …)` — matching the user's message verbatim in structure.

## 3. WebGPU provider: files, URL construction, and whether it can work in this WebView

### 3a. What the WebGPU provider dynamically imports — nothing WebGPU-specific

The `.jsep.mjs` import is **not** a WebGPU step. It happens in `initializeWebAssembly` (§1b step 4), which runs identically for every EP. Source: `lib/wasm/wasm-utils-import.ts:280-305` (`importWasmModule`):

```ts
const wasmModuleFilename = !BUILD_DEFS.DISABLE_JSEP
  ? 'ort-wasm-simd-threaded.jsep.mjs'
  : BUILD_DEFS.ENABLE_JSPI ? 'ort-wasm-simd-threaded.jspi.mjs'
  : !BUILD_DEFS.DISABLE_WEBGPU ? 'ort-wasm-simd-threaded.asyncify.mjs'
  : 'ort-wasm-simd-threaded.mjs';
const wasmModuleUrl = urlOverride ?? normalizeUrl(wasmModuleFilename, prefixOverride);
```

`normalizeUrl` is `new URL(filename, baseUrl).href` with `baseUrl = prefixOverride ?? scriptSrc`. With the bridge's string `wasmPaths`, the URL is `wasmPaths + "ort-wasm-simd-threaded.jsep.mjs"` — i.e. `http://127.0.0.1:<port>/ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs`, exactly the URL in the user's error. The import itself is `dynamicImportDefault` (`wasm-utils-import.ts:168-170`): `(await import(url)).default`, with `webpackIgnore` / `@vite-ignore` so the bundler does not inline it. Bundle confirms: the only `import(` in `bundle.js` is `Eg=async e=>(await import(e)).default` (offset ~517,570), called from `pv` (offset ~517,832) with the hardcoded filename `ort-wasm-simd-threaded.jsep.mjs`.

The `.wasm` file the glue then fetches is `ort-wasm-simd-threaded.jsep.wasm` — via the glue's `locateFile` (bundle offset ~478,472–478,578: `t.locateFile("ort-wasm-simd-threaded.jsep.wasm", …)` then `fetch(O, {credentials: "same-origin"})` + `WebAssembly.instantiateStreaming`, with an ArrayBuffer fallback). **So the WebGPU path needs the JSEP pair (`.jsep.mjs` + `.jsep.wasm`); it does not need any additional WebGPU-specific file.** The non-JSEP pair the app ships is never referenced by this build (0 occurrences in `bundle.js`; the npm package does contain all 8 files in `dist/`, including both pairs — the app simply downloaded the wrong two).

### 3b. What the WebGPU step itself requires (never reached here)

After `initWasm` succeeds, `initializeOrtEp("webgpu")` → `core.initEp` (`lib/wasm/wasm-core-impl.ts`, `initEp`):

```ts
if (epName === 'webgpu') {
  if (typeof navigator === 'undefined' || !navigator.gpu) {
    throw new Error('WebGPU is not supported in current environment');
  }
  …
  webgpuAdapter = await navigator.gpu.requestAdapter({ powerPreference, forceFallbackAdapter });
  if (!webgpuAdapter) {
    throw new Error('Failed to get GPU adapter. ' + 'You may need to enable flag "--enable-unsafe-webgpu" if you are using Chrome.');
  }
}
…
if (!BUILD_DEFS.DISABLE_JSEP) {
  const initJsep = require('./jsep/init').init;
  if (epName === 'webgpu') { await initJsep('webgpu', getInstance(), env, webgpuAdapter); }
}
```

`jsep/init.ts` (`init`, "Initialize JSEP with WebGPU backend… will be called after the WebAssembly module is loaded") then constructs the `WebGpuBackend`, calls `backend.initialize(env, gpuAdapter)`, and wires `module.jsepInit('webgpu', […])`; it throws `Failed to initialize JSEP. The WebAssembly module is not built with JSEP support.` if the loaded module has no `jsepInit`. None of this ran in the observed failure: the error was raised two steps earlier.

### 3c. Can WebGPU plausibly work in this Android WebView?

Evidence from the failure itself: **yes, at least the first gate passed.** @tilawa skips webgpu with `webgpu: navigator.gpu missing` when `!("gpu" in navigator)` (`runtime/web.js:40`); the user's log shows webgpu was *attempted* and failed on the `.mjs` fetch, so `"gpu" in navigator` was true in this WebView. That is consistent with published compatibility data: WebGPU (`navigator.gpu`) shipped in Chrome 121 for Android, and browser-compat-data lists Android WebView 121 as supporting it; a December 2025 blink-dev intent-to-ship notes WebGPU as already supported on "Android, Android WebView" (search results, 2026-11-26). The user's phone is a Samsung Galaxy S22 Ultra, which runs a current WebView — but **the WebView version on the device and the `requestAdapter()` result were never measured in this incident, so both are UNVERIFIED**. Remaining WebGPU risks after the JSEP files are fixed, in order: `requestAdapter()` returning `null` (no suitable adapter / GPU blocklist / SwiftShader fallback unavailable in WebView — the code's own error message points at `--enable-unsafe-webgpu`, a flag that cannot be set from inside a WebView), and JSEP kernel failures at warmup (the warmup probe exists precisely because ticket 02 hit a WebGPU Concat bug). **WebGPU is therefore not dead on arrival, but it is unproven on this device; the wasm fallback is the path that must work, and it is currently broken by the same missing files.**

## 4. WASM backend requirements

### 4a. Exact file list the wasm backend fetches

With `wasmPaths` set to a **string** prefix (the bridge's case), the 1.30.0 "all" build fetches exactly two files, both resolved against that prefix:

| File | Fetched by | URL in this app |
|---|---|---|
| `ort-wasm-simd-threaded.jsep.mjs` | `importWasmModule` → dynamic `import()` (`wasm-utils-import.ts:284,305`) | `<base>ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs` |
| `ort-wasm-simd-threaded.jsep.wasm` | Emscripten glue `locateFile` → `fetch` + `WebAssembly.instantiateStreaming` (ArrayBuffer fallback) | `<base>ort/1.30.0/ort-wasm-simd-threaded.jsep.wasm` |

`wasmPaths` forms (`lib/wasm/wasm-factory.ts:156-159`): a **string** is a path prefix for both files; an **object** `{mjs, wasm}` overrides each file's full URL individually (documented in `onnxruntime-common/lib/env.ts`, `WasmFilePaths`: `ort-wasm-simd-threaded.jsep.wasm` for JSEP build, `ort-wasm-simd-threaded.jsep.mjs` for JSEP build). The bridge passes a string (`webview_engine.dart:315`: `'wasmPaths': '${_server!.baseUrl}ort/$kOrtWebVersion/'`), so prefix resolution applies. When `wasmPaths` is a string, `initializeWebAssembly` builds `config.locateFile = (fileName) => wasmPathOverride ?? wasmPrefixOverride + fileName` (`wasm-factory.ts:191-194`) — that is how the `.wasm` URL is formed.

**Not fetched:** `ort-wasm-simd-threaded.mjs` / `.wasm` (non-JSEP) — 0 occurrences in `bundle.js`. The app's `kOrtWasmFiles` (`model_manager.dart:113-116`) and `tools/download_assets.py:76-77` (`ORT_WASM_FILES`) list exactly those two non-JSEP files, with pinned sizes/SHA-256. Both the download check and the Dart pre-flight (§6) therefore validate files the loader never asks for, while the two files it does ask for are absent — which is why every gate passed and the phone still 404'd.

### 4b. Threaded build, SharedArrayBuffer, and cross-origin isolation

- The threaded build requires multi-threading support as defined by `isMultiThreadSupported()` (`wasm-factory.ts:13-38`): `typeof SharedArrayBuffer !== 'undefined'`, plus a SAB transferable through `MessageChannel`, plus `WebAssembly.validate` of a shared-memory module. In Chrome, `SharedArrayBuffer` is defined only in a cross-origin-isolated context (or with a force-enable flag); `lib/backend-wasm.ts:41-49` states this explicitly: "when crossOriginIsolated is false, SharedArrayBuffer is not available so WebAssembly threads will not work."
- **If `numThreads > 1` but SAB is unavailable, it is not an error.** `wasm-factory.ts:131-149`:
  ```ts
  if (numThreads > 1 && !multiThreadSupported) {
    if (typeof self !== 'undefined' && !self.crossOriginIsolated) {
      console.warn('env.wasm.numThreads is set to ' + numThreads + ', but this will not work unless you enable crossOriginIsolated mode. …');
    }
    console.warn('WebAssembly multi-threading is not supported in the current environment. Falling back to single-threading.');
    flags.numThreads = numThreads = 1;
  }
  ```
  Initialisation proceeds single-threaded.
- **If the page is NOT cross-origin isolated**, two things happen before ORT even runs: @tilawa forces `ort.env.wasm.numThreads = 1` (`runtime/web.js:37`, see §5), and `initializeFlags()` would force `numThreads = 1` anyway if unset (`lib/backend-wasm.ts:48-50`). The load then proceeds single-threaded — **but still fetches the same JSEP files** (filename selection does not depend on thread count). So `crossOriginIsolated === false` cannot produce the observed error, and `=== true` cannot fix it. (The COOP+COEP headers in `local_server.dart` are still worth keeping: they are what allow threads > 1 at all. Whether they actually yield `crossOriginIsolated === true` in this WebView is **UNVERIFIED** — see §6.)
- With `numThreads === 1`, no PThread workers are spawned (`config.numThreads` = 1; "If it is 1, no worker will be created", `wasm-factory.ts:179-184`). With threads > 1, Emscripten spawns workers from the already-imported `.mjs` (same-origin: direct URL; cross-origin: blob URL preloaded by `preload`, `wasm-utils-import.ts:301-304`) — no additional filename is fetched.

## 5. What @tilawa/core passes to onnxruntime-web

Readable source: `web/node_modules/@tilawa/core/dist/runtime/web.js:29-55` (`loadWebModel`) and `dist/web.js` (`createTilawa` → `loadModel`). Bundle cross-check: `Lu` at offset ~1,020,165–1,020,656.

```ts
// runtime/web.js:35-38 — everything @tilawa sets on ort.env, before the provider loop
if (o.wasmPaths) ort.env.wasm.wasmPaths = o.wasmPaths;
ort.env.wasm.numThreads = globalThis.crossOriginIsolated ? (o.threads ?? 1) : 1;
const providers = o.providers ?? ["webgpu", "wasm"];
```

Bundle (minified `Lu`): `e.wasmPaths&&(ut.wasm.wasmPaths=e.wasmPaths),ut.wasm.numThreads=globalThis.crossOriginIsolated?e.threads??1:1;let l=e.providers??["webgpu","wasm"]` (offset ~1,020,430). Per-provider call: `let d=await CI($u,r,`onnxruntime-web/${c}`,{executionProviders:[c]})` (offset ~1,020,600), where `CI` is the `ortBackend` wrapper (`dist/runtime/ort.js`: `ort.InferenceSession.create(model, { graphOptimizationLevel: "all", ...options })`) and `$u` is the `onnxruntime-web/all` namespace (bundle offset ~353). Warmup: `await zk(d,t.manifest)` (bundle `zk`, offset ~1,020,700) runs a real session `run()` on silence-shaped inputs before returning.

What the bridge passes (`web/src/bridge.js:66-81`):

```js
const threads = Math.max(2, Math.min(4, navigator.hardwareConcurrency || 4));
const model = await loadWebModel({
  tier: opts.tier, model: opts.modelUrl, reference,
  wasmPaths: opts.wasmPaths, threads,
});
```

And Dart passes `wasmPaths: '<base>ort/1.30.0/'` (`webview_engine.dart:315`). So, in the failing run:

| Setting | Value actually applied | Source |
|---|---|---|
| `executionProviders` | `["webgpu", "wasm"]` (default; **never wasm-only**) | `runtime/web.js:38`; bridge passes no `providers` |
| `env.wasm.wasmPaths` | `http://127.0.0.1:<port>/ort/1.30.0/` (string prefix) | `runtime/web.js:36`; bridge `wasmPaths: opts.wasmPaths` |
| `env.wasm.numThreads` | `threads` (2–4) if `crossOriginIsolated`, else `1` | `runtime/web.js:37`; bridge `threads = max(2, min(4, hardwareConcurrency \|\| 4))` |
| `env.wasm.simd` | untouched (`undefined` → fixed-SIMD check) | nowhere set |
| `env.wasm.proxy` | untouched (`false` by default) | nowhere set; `backend-wasm.ts:32-34` |
| `env.wasm.wasmBinary` / `initTimeout` / `trace` | untouched | nowhere set |
| `createTilawa({ model, reference })` | no provider/thread/wasm options at all; backend comes from `loadWebModel`'s result | `bridge.js:89`; `dist/web.js` `loadModel` forwards `o.providers / o.threads / o.wasmPaths` (all unset by the bridge) |

Two consequences worth stating plainly:

- **No wasm-only path exists in the shipped code.** Nothing ever sets `providers` to `["wasm"]`; the default always tries webgpu first. That ordering is harmless once the JSEP files exist, but it means every load pays for a webgpu attempt (and its `initWasm`, which is where the shared failure lives) before wasm is tried.
- **Setting `wasmPaths` disables the embedded-module escape hatch.** `importWasmModule` uses the embedded JSEP module only when no URL/prefix override is given (`wasm-utils-import.ts:206-214`, `useEmbeddedModule = embeddedWasmModule && !(urlOverride || prefixOverride)`; bundle `pv`, offset ~517,832: `let l=Ll&&!(e||t)` where `Ll` is the embedded module, offset ~471,567). Because the bridge always passes a `wasmPaths` string, the loader is forced onto the network fetch — which 404s. (Even the embedded path would still need `ort-wasm-simd-threaded.jsep.wasm` via `locateFile`, resolved against the bundle URL — i.e. `http://127.0.0.1:<port>/ort-wasm-simd-threaded.jsep.wasm` — which the server does not serve either. So removing `wasmPaths` alone would not fix the load; it would only move the 404 from the `.mjs` to the `.wasm`.)

## 6. Diagnostics gap — confirmed

**Confirmed:** the only `crossOriginIsolated` report in the shipped code is posted **after** `loadWebModel` succeeds.

- `web/src/bridge.js:105` (inside `init()`, after `loadWebModel` at :75–81, the probe post at :86, and `createTilawa` at :89):
  ```js
  post({ type: 'modelLoadMs', ms, backend: 'unknown-yet', crossOriginIsolated: globalThis.crossOriginIsolated, threads });
  ```
- The `catch` (`bridge.js:125-131`) posts only:
  ```js
  post({ type: 'error', message: 'فشل تحميل النموذج: ' + (err && err.message ? err.message : String(err)), reason: err && err.reason ? err.reason : undefined });
  ```
  No `crossOriginIsolated`, no `typeof SharedArrayBuffer`, no `navigator.gpu`, no `threads`, no provider attempted, no failing URL. Dart therefore received the error string and nothing else that could distinguish a missing file from a missing SAB from a missing GPU.
- `assets/web/tilawa.html` posts only `page-loaded` (plus `bundle-error` / `page-error` for bundle load/eval failures) — no capability probe of any kind.
- `webview_engine.dart` has no early probe either: the `modelLoadMs` handler (`:512-531`) stores `_lastModelLoad` (including `crossOriginIsolated` and `threads`) only when that event arrives, i.e. only on success; the pre-flight (`:234-256`) fetches `bundle.js` and then `kOrtWasmFiles` — the **wrong two non-JSEP files** — over HTTP, so it passed while the loader's real files 404'd. The one place the cause *was* visible is the server request log (`local_server.dart`, `_log`: `GET /ort/1.30.0/ort-wasm-simd-threaded.jsep.mjs -> 404`), which goes only to `debugPrint`/`onLog`, not to Dart state or the UI.

**What early checks would have named the cause, and where they must run:**

All in the page, **before** `loadWebModel`, posted to Dart via `TilawaBridge` (so they survive a load failure), plus the matching Dart pre-flight fetches:

1. `globalThis.crossOriginIsolated` (boolean) — settles the COI/SAB question before any inference.
2. `typeof SharedArrayBuffer` and a live multi-thread probe (post a `SharedArrayBuffer(1)` through a `MessageChannel`, as `isMultiThreadSupported` does) — distinguishes "no SAB" from "SAB present".
3. `"gpu" in navigator`, and `await navigator.gpu?.requestAdapter()` returning null vs an adapter — distinguishes "WebGPU absent" from "WebGPU present but adapter refused". (Must be awaited; presence of `navigator.gpu` alone proves nothing about the adapter.)
4. HTTP fetches (or the existing `_checkServed` pattern) of the **exact files the loader requests** — `ort-wasm-simd-threaded.jsep.mjs` and `ort-wasm-simd-threaded.jsep.wasm` under `wasmPaths` — expecting 200 + non-empty. A 404 here names the root cause in Dart before the bridge runs. The current `_checkServed` list (`kOrtWasmFiles`) must be replaced, not extended with the old names kept as the gate.
5. The provider list actually attempted (`["webgpu","wasm"]` default) and the `threads` value actually applied (`crossOriginIsolated ? threads : 1`) — so a failure log can say which EP and thread count were in play.
6. After a failure, the bridge `catch` should also post `crossOriginIsolated`, `typeof SharedArrayBuffer`, `"gpu" in navigator`, and the failing provider — the error string alone is ambiguous by construction (§2d: the webgpu label is attached to a provider-agnostic failure).

## Fix list (derived strictly from the above — no file was edited)

1. **Download and serve the JSEP pair**: `ort-wasm-simd-threaded.jsep.mjs` + `ort-wasm-simd-threaded.jsep.wasm` (1.30.0, from the npm package `dist/`), into `<modelDir>/ort/1.30.0/`, alongside or instead of the non-JSEP pair. Pin sizes + SHA-256 as is already done for the other files. (The non-JSEP pair is never requested by this build and can be dropped; keeping it is harmless but misleading.)
2. **Fix the gates to check the files the loader requests**: `kOrtWasmFiles` / `kOrtWasmAssets` (`model_manager.dart:113-145`), `ORT_WASM_FILES` (`tools/download_assets.py:76-77`), and the `_checkServed` pre-flight loop (`webview_engine.dart:249-256`) must list the `.jsep` filenames. Until then every check is green while the load 404s.
3. **Consider wasm-first or wasm-only** for this app: pass `providers: ["wasm"]` (or `["wasm", "webgpu"]`) from the bridge. WebGPU is unproven on this device and the model is a small phoneme model; the wasm path is the one that must work. Note this does **not** avoid the JSEP files — the wasm EP uses the same JSEP build — it only removes the wasted webgpu attempt and its misleading error label.
4. **Add the §6 early probe** (page-side, before `loadWebModel`, posted to Dart) and include the JSEP files in the Dart pre-flight. This is what would have named the cause on the first phone test instead of the third.
5. **Do not "fix" this by chasing `crossOriginIsolated` or `navigator.gpu`.** Neither can produce or fix the observed error (§1c rows 4–5, §4b). COI work is only relevant to enabling threads > 1 after the files exist.

## UNVERIFIED items

- **WebView version on the user's S22 Ultra and the `requestAdapter()` result.** `navigator.gpu` was present (webgpu was attempted, not skipped), but no adapter was ever requested because `initWasm` failed first. WebGPU on this device remains unproven.
- **Whether `crossOriginIsolated === true` is actually achieved** by the COOP+COEP+CORP headers in this WebView. No successful load has ever reported it (the only reporter runs post-success). The early probe in §6 would settle it.
- **Whether the installed `ort-wasm-simd-threaded.jsep.wasm` (once downloaded) instantiates cleanly** in this WebView (SIMD support, worker spawn, `_OrtInit`). The SIMD check and the `.wasm` fetch are the next two gates after the `.mjs` import; neither has been exercised on-device yet.
- **Upstream `.ts` line numbers vs the npm tarball:** sources were read from the pinned local `node_modules` copy (1.30.0), not from unpkg/jsDelivr (browser fetch failed locally). The bundle cross-check (offsets cited above) confirms the same code is what shipped.

## Sources read (all local, read-only)

- `web/node_modules/onnxruntime-web/lib/wasm/wasm-factory.ts` — `initializeWebAssembly`, `isMultiThreadSupported`, `isSimdSupported`
- `web/node_modules/onnxruntime-web/lib/wasm/proxy-wrapper.ts:81-160` — `initializeWebAssemblyAndOrtRuntime` ("initWasm"), `isProxy`, `aborted` flag
- `web/node_modules/onnxruntime-web/lib/wasm/wasm-utils-import.ts:206-305` — `importWasmModule`, JSEP filename selection, dynamic import, preload rule
- `web/node_modules/onnxruntime-web/lib/wasm/wasm-core-impl.ts` — `initEp` (WebGPU adapter check, `initJsep`), `initRuntime`/`_OrtInit`, 4-step init comment
- `web/node_modules/onnxruntime-web/lib/wasm/jsep/init.ts:172-303` — JSEP WebGPU initialisation (runs after the wasm module loads)
- `web/node_modules/onnxruntime-web/lib/backend-wasm.ts:18-76` — `initializeFlags` (proxy=false, numThreads/COI rule), `init` order
- `web/node_modules/onnxruntime-web/lib/index.ts:39-45` — shared `wasmBackend` registered as `webgpu`/`webnn`/`cpu`/`wasm`
- `web/node_modules/onnxruntime-common/lib/backend-impl.ts:74-138` — per-name abort cache, `no available backend found. ERR: …` construction
- `web/node_modules/onnxruntime-common/lib/env.ts` — `WasmFilePaths` (JSEP filenames)
- `web/node_modules/@tilawa/core/dist/runtime/web.js:29-55` — `loadWebModel` (providers default, `numThreads`, `wasmPaths`, outer error)
- `web/node_modules/@tilawa/core/dist/runtime/ort.js` — `ortBackend` (`InferenceSession.create` wrapper)
- `web/node_modules/@tilawa/core/dist/web.js` — `createTilawa`/`loadModel` forwarding (`providers`/`threads`/`wasmPaths`)
- `web/package.json` — `onnxruntime-web@1.30.0`, `@tilawa/core@1.0.0-rc.1`
- `assets/web/bundle.js` (1,040,811 bytes) — offsets cited inline: `np` ~519,034; `pv`/`Eg` ~517,570–517,832; JSEP glue `locateFile` ~478,472; `gI` ~855,858; `Qd` ~860,300; backend registration ~860,900; `Lu` ~1,020,165–1,020,656; `sy`/`tf` ~1,739–2,939
- `web/src/bridge.js:35,66-105,125-131` — bridge call, `threads`, `modelLoadMs` (success-only), error catch
- `assets/web/tilawa.html` — `page-loaded` only, no capability probe
- `lib/features/recitation/webview_engine.dart:234-256,315,394-400,512-531` — pre-flight (wrong files), `wasmPaths`, `modelLoadMs` handler
- `lib/features/recitation/local_server.dart` — COOP/COEP/CORP on every response, `/ort/` serving, request log (the 404 line)
- `lib/features/recitation/model_manager.dart:95-145,191` — `kOrtWebVersion = '1.30.0'`, non-JSEP `kOrtWasmFiles`/`kOrtWasmAssets`
- `tools/download_assets.py:69-88` — non-JSEP `ORT_WASM_FILES` with pinned sizes/SHA-256
- Web search (2026-11-26): WebGPU in Android WebView — Chrome 121+ / BCD lists WebView Android 121; corroborating GitHub issues showing the identical `[webgpu] … fetch …; [wasm/cpu] previous call to 'initWasm()' failed` pattern in other projects.
