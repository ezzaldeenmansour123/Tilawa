# Tilawa Pro — FULL UI/UX REDESIGN, Implementation Report

**Date:** 2026-11-26 · **Scope:** redesign ONLY — no function changes · **Tree:** `~/workspace/tilawa-pro-full/` (Pro only; PoC, original Tilawa, FULL MARK, SUNNATI untouched)
**Base:** Pro main `6679d25` (pro-build-29, JSEP engine fix) · **Expected build:** pro-build-30 (push-triggered)
**Reference:** `~/workspace/tilawa/REDESIGN_REFERENCE_2026-11-26.png` (8-screen mockup, light cream/teal/gold)
**Supporting docs:** `~/workspace/tilawa/REDESIGN_INSPECTION_2026-11-26.md` (Phase A) · `~/workspace/tilawa/REDESIGN_VERIFICATION_2026-11-26.md` (Phase C)

## 1. What was done — in one paragraph

All 33 screens of Tilawa Pro (25 page widgets in `lib/main.dart` + 8 feature screens) were restyled onto a single central design system — warm off-white سكري background, petrol/teal primary buttons, calm light blue, very light pink, calm green for success/progress, light gold for emphasis — with a new shared-widget library so no screen carries one-off styles. Every button stayed wired to its real function; no engine logic, download system, database, appId, signing, or user data was touched. Phase C independent verification verdict: **GO for upload, 0 defects**.

## 2. Design system (W0 foundation)

**New tokens in `lib/core/theme.dart`** (all 14 original palette constants kept byte-identical; light scaffold deliberately changed `cream 0xFFF6FAFC` → `bgCream 0xFFFBF7F1`; dark values unchanged):

| Token | Hex | Use |
|---|---|---|
| `bgCream` | `0xFFFBF7F1` | Light scaffold / page background (warm سكري) |
| `brandPrimary` / `brandPrimaryDark` | `0xFF276D87` / `0xFF1B5566` | Primary buttons, mic button |
| `pinkSoft` | `0xFFFFE9E4` | Error-detail / very-light-pink cards |
| `success` / `successLight` (= `mintLight`) | `0xFF4C9D62` / `0xFFE2F4EB` | Success / progress |
| `error` / `errorBg` | `0xFFC62828` / `0xFFFDECEA` | Errors (replaces ad-hoc `Colors.red`) |
| `warning` | `0xFFB7791F` | Needs-review / paused states |
| `muted` | `0xFF6B7A76` | Secondary text (replaces ad-hoc `Colors.grey`) |
| `wordMatchedBg` / `wordErrorBg` / `wordReviewBg` | `0xFFC8E6C9` / `0xFFFFCDD2` / `0xFFFFF9C4` | Word-highlight shades ONLY — the word-state → colour mapping is unchanged |
| `surfaceCard` | `0xFFFFFFFF` | Card surface |

Radii: `radiusCard 24.0`, `radiusCardSmall 16.0`, `radiusChip 20.0`, `radiusButton 14.0`. Spacing: `spacePage 16.0`, `spaceCard 16.0`, `spaceSection 12.0`.
`ThemeData` additions in both brightnesses: `cardTheme`, `filledButtonTheme` (bg `brandPrimary`, min height 52, radius 14), `outlinedButtonTheme`, `textButtonTheme`, `segmentedButtonTheme`, `switchTheme`/`checkboxTheme`, `progressIndicatorTheme`, `chipTheme`, `inputDecorationTheme`, `dividerTheme`, `textTheme` (title 20 w800, section 18 w800, body 13–14, caption 12 `muted`). Disabled buttons go through `_enabledOnly` helpers returning `null` when disabled, so a disabled button can never look enabled.

**New shared widgets in `lib/core/widgets.dart`** (436 lines): `TilawaCard`, `PrimaryButton` / `SecondaryButton` (incl. tonal variant), `SectionHeader`, `StatTile`, `TilawaProgressBar`, `StatusChip` (tones `ok/warn/error/info/neutral` only — no free-form colours), `ErrorCard` + `InfoNote`, `AyahText` (text passed through verbatim, never altered), `EmptyState`. `LogoMark` / `FloralCorner` / `OrnateFrame` / `MonogramAvatar` / `RobotAvatar` kept as-is; ornament was toned down in main flows instead (8 of 9 `FloralCorner`s removed, `OrnateFrame` removed from SurahReader/Mushaf) — no new ornament added.

**Fonts:** only Amiri (Regular + Bold) is bundled; there is NO Arabic UI font and NO separate mushaf font in the project, and no image assets at all (logo/florals are code-drawn). No new font or asset was introduced — that would need a font asset + licence check and explicit approval.

## 3. Screens redesigned (all 33 — no screen left in the old design)

| Worker | Files | Screens |
|---|---|---|
| W0 foundation | `lib/core/theme.dart`, NEW `lib/core/widgets.dart`, `test/theme_test.dart` | Design system + tests |
| W1 | `lib/main.dart` (4,663 → 4,629 lines) | BootPage, Shell/NavigationBar, MorePage, OurWorksPage, HomePage, SurahsPage, SurahReaderPage + audio bar, MushafPage, TajweedPage, AyahDetailPage, SearchPage, FavsPage, HistoryPage, AssistantPage, RecitationsPage, Tafsir pages, Ijaz pages, Qiraat/Warsh pages, WirdPage, LibraryPage, SettingsPage |
| W2 | 5 recitation screens | RecitationScreen (setup/gate), SessionScreen (live session), ResultsScreen, ModelScreen, LogsScreen |
| W3 | `lib/features/memorization/hifz_page.dart`, `lib/features/data/export_page.dart` | Hifz plans + spaced repetition, backup/restore |
| W4 | `lib/features/packages/packages_page.dart` | Packages/downloads |

**Home (mockup screen 1):** hero «ابدأ التسميع» primary button added next to tonal «تصفح السور» — wired to the EXISTING `RecitationScreen` gate, copied verbatim from `MorePage` (only if `recitationReady`, else the identical SnackBar «التسميع غير متاح على هذا الجهاز حالياً — أعد تشغيل التطبيق وحاول مجدداً»). No «آخر جلساتك» list was added (omitted rather than invented). Surah lists now use gold number medallions (pure presentation).

**Tasmee' (mockup screen 2, `SessionScreen`):** ayah cards, zoom row, pause/resume/end controls, live stat chips (`StatusChip`), recording dot, errors/notes lists restyled. Current-ayah border is now `brandPrimary` 2px; current-word border unchanged in meaning. Word-highlight colours are token shades only — mapping frozen (see §5).

**Memorization (`RecitationScreen` / `SessionScreen` hidden-text mode):** text hidden via the existing `_hidden` toggle; position/progress shown without revealing the answer; errors shown after the test per existing flow. No behaviour change.

**Model/download (mockup screen 5, `ModelScreen` + `PackagesPage`):** status card + `StatusChip`, tier selector, download/cancel/refresh buttons, progress bar (`brandPrimary` for downloads), offline explainer. NEW display-only distinction: a second `StatusChip` reads the existing `engine.isLoaded`/`loadedTier` — «المحرك يعمل بنجاح (tier)» vs «المحرك لم يُحمَّل بعد…» — so "model downloaded" and "engine running successfully" are now visually distinct with no new logic. No model-delete button was added (it does not exist in the app).

**All other screens:** session logs, test results, settings, surah/ayah picker, model management, statistics surfaces (the 7-day Hifz stats card, rebuilt as a `StatTile` grid from real `HifzStore` data), help/about pages — all restyled with the same tokens/widgets.

**Icons + navigation:** unified line-icon style via the theme (consistent `IconData` usage, `StatusChip`/`SectionHeader` everywhere); `NavigationBar` destinations and `go(i)` untouched — its look comes from `buildTheme`'s `NavigationBarTheme`.

## 4. Files changed (11)

| # | Repo path | Lines (before → after) |
|---|---|---|
| 1 | `lib/core/theme.dart` | 255 → 394 |
| 2 | `lib/core/widgets.dart` | NEW, 436 |
| 3 | `test/theme_test.dart` | 139 → 319 (deliberate updates + new-token/widget tests, 108 `expect(`s) |
| 4 | `lib/main.dart` | 4,663 → 4,629 |
| 5 | `lib/features/recitation/screens/recitation_screen.dart` | 640 → 627 |
| 6 | `lib/features/recitation/screens/session_screen.dart` | 713 → 716 |
| 7 | `lib/features/recitation/screens/results_screen.dart` | 294 → 288 |
| 8 | `lib/features/recitation/screens/model_screen.dart` | 192 → 216 |
| 9 | `lib/features/recitation/screens/logs_screen.dart` | 93 → 104 |
| 10 | `lib/features/memorization/hifz_page.dart` | 478 → 509 |
| 11 | `lib/features/packages/packages_page.dart` | 475 → 520 |

## 5. Functions preserved — the honest statement

**Every function is preserved.** Phase C verified this independently (not on worker claims) by full diff against pre-redesign baselines where they exist (`main.dart` backup, W2 screen backups) and by targeted grep elsewhere:

- `lib/main.dart` lines 1–668 byte-identical except the one added `core/widgets.dart` import; callback inventory 120 → 121 lines (only the `softCard`/`emptyState` alias forwarding + the new hero button differ). All audio-bar calls intact (`audio.next/togglePlayPause/previous/stop/cycleSpeed/cycleRepeat/setSleepTimer/playSurah/playAyah`), `BootPage._start` install logic untouched, notification scheduling untouched.
- `softCard()` and `emptyState()` kept as thin forwarding aliases to `TilawaCard`/`EmptyState` (same signatures, ~50 call sites unified with no rewrite).
- **Recitation gate:** `_start()` 6-step order intact (model → WASM → mic → engine load → passage words → push `SessionScreen`); `_engineLoadAttempted`/`_engineLoadFailed` semantics, mic permanently-denied → app-settings path, all error strings unchanged.
- **Live session:** `_onEvent`/`_tracker`, `_wordBackground()` mapping (green→`wordMatchedBg`, red→`wordErrorBg`, yellow→`wordReviewBg`; conf ≥ 0.6), `_pause()`/`_resume()` segment bookkeeping, `_begin()` `beginLog`, `dispose()` ending the engine session (mic release), `_scrollToAyah` + `_ayahKeys`, `_end()` → `computeSessionResult` → `pushReplacement(ResultsScreen)`, 18–36 font clamp, 1 s ticker — all intact.
- **Results:** `initState` → `_save()` → `recordSession` exactly once; match % still «لا توجد بيانات» when no ayah reviewed — never a fake 0%.
- **Model/download:** download/cancel/resume + per-chunk progress `setState` identical; packages download/pause/resume/verify/delete + SHA-256 verification identical; «قيد الإعداد» cards still have no download button.
- **Hifz:** `store.createPlan/setPlanActive/markMemorized/reviewAyah` arguments identical; self-assessment disclaimer verbatim; file still self-contained (no `main.dart` import).
- **Export:** import flow intact (dry-run `previewImport` → dialog merge-default/replace + explicit checkbox → `importFile(mode, confirmReplace)`); v1 export-scope text verbatim; `Share.shareXFiles` identical.
- **Logs:** `EventLog.listLogs()`, per-log `Share.shareXFiles`, no log deleted.

## 6. What was deliberately NOT done

- **No statistics screen.** Mockup screen 6 («إحصائياتي») has no counterpart screen in the app; stats live only in the Hifz 7-day card, the recitation resume card, and LogsScreen summaries. The mockup's 28 / 175 / 100% / 4.5 h / 96% were NEVER hardcoded (whole-tree grep: 0 hits). Options for the parent: (A) keep it deferred (restyle existing stats surfaces only — what this redesign did); (B) compose a read-only statistics view from real data (`ProgressStore` + `EventLog` + `HifzStore`) — a small new function needing explicit approval.
- **No model-delete button** (does not exist for AI models — only the Fatiha package has delete).
- **No «إظهار التشكيل» / «تفعيل التقييم الصوتي» toggles** (they do not exist — inventing them as working switches would be a fake function).
- No new font/asset, no new screen, no dark-theme value changes, no engine/technical file touched.

## 7. Verification performed (Phase C, independent worker)

Verdict: **GO for upload — 0 defects.** 7/7 checks PASS: (1) changed-file set exactly the 11 expected (mtimes 02:37–02:44 Asia/Aden); (2) off-limits untouched — zero off-limits files modified, engine constants (`kOrtWasmFiles`, `ort-wasm-simd-threaded.jsep`) present in pre-window files; (3) Dart-aware delimiter balance 11/11 OK, imports within the allowlist (only `core/widgets.dart` added, in `main.dart:18`); (4) frozen contracts (detail in §5, verified by diff/grep); (5) forbidden inventions 0 hits; (6) W0 contracts — all 14 original constants byte-identical, light scaffold `bgCream`, dark unchanged, all 11 widget exports with spec signatures, `theme_test.dart`'s only weakened assertion is the deliberate scaffold one with its §d.1/§d.2 comment; (7) hero button copies the `MorePage` gate verbatim, no sessions list added.

Non-blocking observations (no fix required before upload): (O1) model_screen's new read-only engine-status chip presents pre-existing state; (O2) `AyahText` takes a plain `amiri=true` bool instead of reading `settings.amiri` (its single call site previously rendered Amiri directly — cosmetic spec deviation, behaviour preserved); (O3) session current-ayah card shape change is visually equivalent.

## 8. What is still untested — honestly

- **`flutter analyze` / `flutter test` were NOT run anywhere in this redesign.** No Flutter/Dart SDK exists on this machine. CI is the gate — in particular: (a) the `material_ui` export caveat (all symbols assumed to arrive via `package:material_ui/material_ui.dart`; if any is missing, CI fails at first run and the documented fix is a direct `package:flutter/material.dart` import); (b) the `CardTheme` API vintage (if CI's Flutter is ≥3.29, `CardTheme`/`AppBarTheme` are deprecated aliases — still compiling, fix is a mechanical rename to `*ThemeData`); (c) the updated `theme_test.dart` (new-token + widget smoke tests never executed).
- **No device test ran.** No screenshot comparison, no phone test of any screen, no light/dark visual check on a real device, no one-handed-use check. The redesign is verified statically only.
- **No visual regression comparison** (no before/after screenshots exist).
- The engine phone test (Al-Fatiha full/lite, two controlled errors, restart + airplane mode) is still the gate for the ENGINE repair and is unaffected by this redesign — but it has not run either.

## 9. Constraints kept

No appId/signing/Quran DB or text changes, no deleted features, no deleted user logs, no UI element that does nothing, icon untouched, scoped localhost network config kept, `/tmp` left alone (the other chat's files untouched). Original Tilawa repo, PoC, FULL MARK, SUNNATI untouched.

## 10. Next step

Upload the 11 files (see `~/workspace/tilawa/TILAWA_REDESIGN_UPLOAD_HANDOFF.md`) → push-triggered build → expected **pro-build-30** → verify the release + APK link → deliver to the user with this report. Then the phone test (engine protocol + a visual pass over the new screens) on the S22 Ultra.
