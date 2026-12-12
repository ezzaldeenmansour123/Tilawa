# Upload handoff — Tilawa Pro FULL UI/UX REDESIGN (2026-11-26)

**For the parent agent (browser upload + build). Read the implementation report first:** `~/workspace/tilawa/TILAWA_REDESIGN_REPORT_2026-11-26.md` (verification: `~/workspace/tilawa/REDESIGN_VERIFICATION_2026-11-26.md`, verdict GO, 0 defects; inspection: `~/workspace/tilawa/REDESIGN_INSPECTION_2026-11-26.md`).

**What this handoff covers:** only the full UI/UX redesign (SUNNAH-like identity, all 33 screens). The JSEP engine fix is already on main (pro-build-29, commit 6679d25) — do NOT re-upload it.

## Repo HEAD — re-checked via GitHub connector 2026-11-26 ~02:47 Asia/Aden

| Repo | HEAD (main) | Message | Date |
|---|---|---|---|
| `ezzaldeenmansour123/Tilawa-Pro` | `6679d251e5d60390894d5c8879747e88ddb20aff` | Tasmee' engine: serve JSEP files + fix WASM backend init | 2026-11-25 23:06:27Z |

HEAD is **unchanged** from the task brief — no parallel worker pushed in between. **Re-check HEAD again immediately before uploading** — a parallel worker may push concurrently. The upload must land on top of the current HEAD.

Local tree is NOT a git repo (no `git diff` available); the file list below was confirmed from file mtimes in the redesign window (2026-11-26 02:37–02:44 Asia/Aden) by the independent Phase C verifier, and every file was re-checked by line/byte count (see table).

## PRO — Tilawa-Pro (11 files, one commit)

Local tree: `~/workspace/tilawa-pro-full/`

### Commit (exact message)

```
Tilawa Pro UI redesign: SUNNAH-like identity, all screens
```

| # | Repo path | Lines | Bytes | What changed |
|---|---|---|---|---|
| 1 | `lib/core/theme.dart` | 394 | 18,056 | New tokens (bgCream, brandPrimary, success, error, warning, muted, word-highlight shades, radii/spacing) + ThemeData additions both brightnesses; light scaffold cream → bgCream; all 14 original constants byte-identical; dark values unchanged |
| 2 | `lib/core/widgets.dart` | 436 | 14,711 | **NEW** — 9 shared widgets: TilawaCard, PrimaryButton/SecondaryButton, SectionHeader, StatTile, TilawaProgressBar, StatusChip, ErrorCard + InfoNote, AyahText, EmptyState |
| 3 | `test/theme_test.dart` | 319 | 14,208 | Deliberate updates only: light-scaffold assertion cream → bgCream (with §d.1/§d.2 comment); new-token exact-hex tests + one pump smoke test per new widget (108 expects) |
| 4 | `lib/main.dart` | 4,629 | 196,036 | All 25 pages restyled (see report §3); softCard/emptyState now thin aliases to TilawaCard/EmptyState; Home hero «ابدأ التسميع» wired to the existing RecitationScreen gate; gold surah-number medallions; ornament toned down |
| 5 | `lib/features/recitation/screens/recitation_screen.dart` | 627 | 21,954 | Setup/gate restyled; _start() 6-step gate, guards, error strings byte-identical |
| 6 | `lib/features/recitation/screens/session_screen.dart` | 716 | 24,134 | Live session restyled; word-highlight mapping frozen (token shades only), segment bookkeeping, dispose(), 18–36 clamp intact |
| 7 | `lib/features/recitation/screens/results_screen.dart` | 288 | 9,758 | Results restyled; 6-stat grid now StatTile; save-once + «لا توجد بيانات» intact |
| 8 | `lib/features/recitation/screens/model_screen.dart` | 216 | 9,071 | Model management restyled; NEW display-only engine-status chip (reads existing isLoaded/loadedTier); no model-delete button added |
| 9 | `lib/features/recitation/screens/logs_screen.dart` | 104 | 3,357 | Logs restyled; listLogs/shareXFiles intact; no log deleted |
| 10 | `lib/features/memorization/hifz_page.dart` | 509 | 19,256 | Duplicate _hifzCard deleted after migration to TilawaCard; 7-day stats from real HifzStore data only; store calls + disclaimer verbatim |
| 11 | `lib/features/packages/packages_page.dart` | 520 | 20,384 | Packages restyled; download/pause/resume/verify/delete + SHA-256 intact; «قيد الإعداد» cards still buttonless |

### Do NOT upload (Pro)

- `assets/web/bundle.js` — CI rebuilds it; git-ignored.
- `assets/models/` (120 MB ONNX + WASM + ref) — dev verification downloads only; not in `pubspec.yaml`, never in the APK.
- `web/node_modules/` — created by `npm ci`; never uploaded.
- Worker scratch files OUTSIDE the tree (never upload): `~/workspace/w1_redesign.py`, `~/workspace/tilawa-pro-full-main.dart.bak-2026-11-26` (pre-redesign main.dart backup), `~/workspace/tilawa-w2-backup/` (pre-redesign screen backups), `~/workspace/w2-redesign.py`, `~/workspace/w2-verify.py`, `~/workspace/w2-verify2.py`, `~/workspace/tilawa/verify-tmp/` (verification scratch).

### Build (Pro)

- `build-pro.yml` runs on **push to main** — the upload itself triggers the build. **Do NOT dispatch it manually.** Follow the push-triggered run to completion.
- Expected release: **"Tilawa Pro build 30"**, tag `pro-build-30`. (Tag is `pro-build-${{ github.run_number }}` in the workflow — confirm the actual tag from the run; 30 is the expected next number after pro-build-29.)
- Expected APK link: `https://github.com/ezzaldeenmansour123/Tilawa-Pro/releases/download/pro-build-30/Tilawa-Pro.apk` — verify HTTP 200 with a full download before delivering.
- CI gates that must pass first: `flutter analyze` + `flutter test` (incl. the updated `theme_test.dart` — new-token + widget smoke tests never executed anywhere yet — and all other test files untouched).

## What to report back

Commit SHA, run number + result (Success/Failed with the failing step), release tag, APK size + SHA-256, and the verified direct APK link. If a build fails, report the failing step and log excerpt — do not retry the same upload unchanged.

## Honest caveats for the parent's delivery message

- `flutter analyze` / `flutter test` were **NOT run locally** in this redesign (no Flutter/Dart SDK on this machine). CI runs both before building; a CI failure there is a real gate, not a formality. Known CI risk items: (a) the `material_ui` export caveat — all Flutter symbols are assumed to arrive via `package:material_ui/material_ui.dart`; if any is missing, CI fails at first run and the documented fix is a direct `package:flutter/material.dart` import; (b) `CardTheme` API vintage — if CI's Flutter is ≥3.29, `CardTheme`/`AppBarTheme` are deprecated aliases (still compiling); fix is a mechanical rename to `*ThemeData`.
- **No device test ran.** No screenshot comparison, no phone test of any screen, no light/dark visual check on a real device. The redesign is verified statically only (Phase C: delimiter balance + diff/grep against baselines, 0 defects).
- **No statistics screen was created.** Mockup screen 6 has no app counterpart; the mockup's numbers were never hardcoded. The parent still owes a decision: (A) keep it deferred, or (B) compose a read-only statistics view from real `ProgressStore` + `EventLog` + `HifzStore` data (a small new function, needs explicit approval).
- **No model-delete button, no «إظهار التشكيل» / «تفعيل التقييم الصوتي» toggles** were added — those functions do not exist in the app; inventing them would be a fake function.
- Untouched, as required: applicationId, signing/keystore, Quran DB/text, icon, engine files (`lib/features/recitation/` except `screens/*`), `web/`, `tools/download_assets.py`, workflows, `pubspec.yaml`, all other `test/*` files. Original Tilawa repo, PoC, FULL MARK, SUNNATI untouched.
- The engine phone test (Al-Fatiha full/lite, two controlled errors, restart + airplane mode) is still the gate for the ENGINE repair and is unaffected by this redesign — it has not run either.
