# Tilawa Pro — FULL UI/UX REDESIGN, Phase A Inspection Report

**Date:** 2026-11-26 · **Scope:** redesign ONLY — no function changes · **Mode:** read-only inspection (no file was edited in this phase)
**Tree inspected:** `~/workspace/tilawa-pro-full/` (NOT the PoC tree, NOT the original Tilawa repo, NOT FULL MARK, NOT SUNNATI — none touched)
**Reference design:** `~/workspace/tilawa/REDESIGN_REFERENCE_2026-11-26.png` (1254×1254, 8 screens: home, Al-Fatiha recitation, test, results, model management, statistics, settings, surah picker — light warm-cream / teal / gold, minimal ornamentation)
**Verification limits:** no Flutter/Dart SDK exists locally — nothing was compiled, run, or screenshot-compared. All findings are from reading source + the mockup image. Verification in later phases is delimiter balance + read-through; **CI is the gate**.

---

## 0. STRICT RULES — repeated verbatim for Phase B workers

1. **No function deleted.** Every button stays wired to its real function.
2. **No recitation-engine logic changed.** `lib/features/recitation/*.dart` EXCEPT the `screens/*` UI files, plus `web/`, `tools/download_assets.py`, and workflows are **OFF-LIMITS**.
3. **No ONNX / WASM / download-system / DB / appId / signing changes.**
4. **No user logs deleted** (session logs under `EventLog` are user data).
5. **No tasmee' behaviour change.** No real function replaced with decorative/demo elements.
6. **Presentation-only edits in entangled files** (see §6): callbacks, state, and data flow byte-identical.
7. **`/tmp` is 100% FULL** (358 MB `sunnati-data` + 155 MB `phase5-work.db` belong to ANOTHER chat — **DO NOT delete them**). Use a `TMPDIR` under `~/workspace` if temp space is needed.

---

## (a) Screen map

### a.1 How the app is structured

- `lib/main.dart` — **4,663 lines**, the whole classic app: app bootstrap, settings/user/audio services, `TilawaApp`, shared helpers, and **25 page widgets**. One file, one owner in Phase B (see §e).
- Feature screens (all under `lib/features/`): **8 pages**.
- **Total: 33 screens/pages** + 4 dialogs/bottom-sheets (see a.4).
- Navigation is `MaterialPageRoute` push everywhere (no named routes); the root is `BootPage` → `Shell` (3-tab `NavigationBar` + `IndexedStack`).
- **There is NO dedicated statistics screen in the app** — mockup screen 6 («إحصائياتي») has no counterpart (see a.5 gap).

### a.2 `lib/main.dart` — every page (class, lines, purpose, wired actions)

Line ranges are start-of-class → line before the next top-level declaration (verified against the `^class` grep).

| # | Class | Lines | Purpose | Key buttons/actions → function / target |
|---|---|---|---|---|
| 1 | `TilawaApp` (StatelessWidget) | 669–689 | Root `MaterialApp`: `theme: buildTheme(false)`, `darkTheme: buildTheme(true)`, `themeMode: settings.mode`, RTL `Directionality`, `home: BootPage` | — (no buttons; owns theme wiring — W0/W1 boundary) |
| 2 | `BootPage` | 877–1008 | Splash + DB install/update (`Repo.i.isInstalled()/needsUpdate()`, progress, error + retry) | `FilledButton` «إعادة المحاولة» → `_start()` (re-run install). **Entangled: do not touch install logic.** |
| 3 | `Shell` | 1009–1040 | 3-tab shell, `IndexedStack` | `NavigationBar.onDestinationSelected` → `go(i)`: 0 الرئيسية `HomePage`, 1 المكتبة `SurahsPage`, 2 المزيد `MorePage` |
| 4 | `MorePage` | 1041–1141 | Hub: 14 rows (`_row` → `softCard` + `CircleAvatar` icon + chevron) + app card (`LogoMark` + `FloralCorner`) | Rows → `FavsPage`, `SearchPage`, `RecitationsPage`, `TafsirBrowserPage`, `TajweedPage`, `IjazPage`, `QiraatPage`, `WirdPage`, `HifzPage(store: hifz)`, `RecitationScreen` (**gated**: only if `recitationReady`, else SnackBar «التسميع غير متاح…»), `HistoryPage`, `LibraryPage`, `SettingsPage`, `OurWorksPage` |
| 5 | `OurWorksPage` | 1142–1244 | «تعرف على أعمالنا»: «عز السنة» card + version chip | `FilledButton.icon` «تحميل التطبيق» → `_open(_releaseUrl)` (`launchUrl`, GitHub release `Ezz-alsonah/releases/tag/build-1`); `OutlinedButton.icon` → `_open(_repoUrl)` (GitHub repo) |
| 6 | `HomePage` | 1245–1545 | Home: AppBar «تلاوة» + dark-mode toggle + assistant icon; search bar; hero card; «تدبّر اليوم»; «متابعة القراءة»; «ختمة القرآن»; «أقسام التطبيق» (7 tiles); «سور مختارة» list | AppBar: dark toggle → `settings.setMode(...)`; assistant icon → `AssistantPage`. Search bar tap → `SearchPage`. Hero «تصفح السور» → `widget.onTab(1)`. Daily-ayah card tap → `AyahDetailPage(_daily.id)`; «اسأل عن هذه الآية» → `AssistantPage(ayah: _daily)`. «متابعة القراءة» → last-read ayah. «ختمة القرآن» → `WirdPage`. Tiles → `RecitationsPage` / `onTab(1)` (القرآن الكريم) / `MushafPage` / `TafsirBrowserPage` / `FavsPage` / `AssistantPage` / `onTab(2)` (المزيد). «سور مختارة» cards → `SurahReaderPage(id)` |
| 7 | `SurahsPage` | 1546–1643 | Surah list (114, search field, per-surah `softCard` row) | Search field filters; row tap → `SurahReaderPage(s.id)`; AppBar action → `MushafPage` (per grep L1580–1582) |
| 8 | `SurahReaderPage` | 1644–1971 | Per-surah reader + persistent audio player bar | AppBar download `IconButton` → `_download()` (disabled when `_downloaded`); play `IconButton` → `audio.playSurah(surahId)`; ayah tap / long-press → `AyahDetailPage` / `showAyahActions`. Player bar: `skip_next` → `audio.next`, play/pause → `audio.togglePlayPause`, `skip_previous` → `audio.previous`, close → `audio.stop`, speed → `audio.cycleSpeed`, repeat → `audio.cycleRepeat`, sleep timer → bottom sheet → `audio.setSleepTimer(Duration)` / cancel |
| 9 | `MushafPage` | 1972–2271 | Mushaf page view (604 pages, `PageView`-style, go-to-page dialog) | Go-to dialog: «إلغاء» → pop false, «انتقال» → pop true → `_goTo(page)`; bottom bar prev/next → `_goTo(_page ± 1)` (disabled at 1 / 604); ayah tap → `AyahDetailPage`; AppBar action → `TajweedPage` |
| 10 | `TajweedPage` | 2272–2329 | Tajweed rules key (static cards; colouring «قيد التحقق» per MorePage subtitle) | No actions (display only) |
| 11 | `AyahDetailPage` | 2330–2594 | Ayah detail: text (Amiri), tafsir (الميسر/الجلالين/السعدي), note, tag, fav star; prev/next ayah | AppBar star → `user.toggle(_a.id)`; «استماع» → `audio.playAyah(_a)`; «اسأل عن هذه الآية» → `AssistantPage(ayah: _a)`; «مشاركة» → `Share.share(...)`; «نسخ» → `Clipboard.setData(...)`; «ملاحظة» → `askText(...)` → `user.setNote`; «وسم» → `askText(...)` → requires fav first (`user.toggle` if needed); «الآية السابقة/التالية» → `_go(∓1)` (`Navigator.pushReplacement` → `AyahDetailPage(id)`); Ijaz link → `IjazDetailPage` |
| 12 | `SearchPage` | 2595–2788 | Search, 3 tabs (`TabBar`/`TabBarView`): الآيات / التفسير / السور | Tab tap → `setState` (switch tab); search field → live search; result tap → `AyahDetailPage(h.ayah.id)`; `_SurahSearchTab` row tap → `SurahReaderPage(s.id)`; filter/clear `IconButton`s → `setState` |
| 13 | `FavsPage` | 2874–3006 | Favorites + tags + notes | Empty state button «تصفح السور» → `widget.onTab(1)`; ayah card tap → `AyahDetailPage(a.id)` |
| 14 | `HistoryPage` | 3007–3046 | Reading history list | AppBar delete `IconButton` → `user.clearHistory` |
| 15 | `AssistantPage` | 3059–3472 | Smart assistant (local search over Quran + tafsir, «لا يفتي»); suggestion chips; chat input | Suggestion `ActionChip`s → `_send(s)`; send button / `onSubmitted` → `_send(_ctl.text)` (disabled while `_busy`); result ayah tap → `AyahDetailPage(m.ayah.id)`; result surah tap → `SurahReaderPage(m.surahId)`; «اسأل عن هذه الآية» entry → `AyahDetailPage(a.id)` |
| 16 | `_WirdPlannerCard` | 3473–3541 | (helper widget used by Home/Wird) | «عرض الورد» → `WirdPage`; plan button → `wirdPlanFor(minutes)` computation + SnackBar |
| 17 | `RecitationsPage` | 3542–3683 | Reciters list (حفص), sample play, default-reciter star | «تشغيل عينة» → `_playSample(r)`; star → `setState(() => user.toggleReciter(r.id))` |
| 18 | `TafsirBrowserPage` | 3684–3723 | Tafsir surah browser | Row tap → `TafsirSurahPage(s.id)` |
| 19 | `TafsirSurahPage` | 3724–3794 | Tafsir of one surah | Ayah row tap → `AyahDetailPage(a.id)` |
| 20 | `IjazPage` | 3795–3832 | «الإعجاز القرآني» — 10 sourced articles | Article tap → `IjazDetailPage(e.id)` |
| 21 | `IjazDetailPage` | 3833–3867 | One Ijaz article | Ayah link tap → `AyahDetailPage(ayah.id)` (when present) |
| 22 | `QiraatPage` | 3868–3991 | Readings: حفص (default) / ورش (optional package ~1.6 MB) | حفص card tap → `SurahsPage`; «فتح قارئ ورش» → `WarshReaderPage` (only when downloaded); «حذف الحزمة» → delete + `setState(_downloaded=false)`; «تنزيل نص ورش» → `_download()` (progress % shown) |
| 23 | `WarshReaderPage` | 3992–4042 | Warsh surah list | Row tap → `WarshSurahPage(w)` |
| 24 | `WarshSurahPage` | 4043–4081 | Warsh surah text (6,214 ayahs, Hafs number shown) | Display only (no actions found) |
| 25 | `WirdPage` | 4082–4178 | «وردي وختمتي»: khatmah progress + today's wird | «بدء ختمة جديدة» → reset + SnackBar «بدأت ختمة جديدة»; «أتممت الورد» → mark done + SnackBar «تقبّل الله…»; ayah tap → `AyahDetailPage` |
| 26 | `LibraryPage` | 4179–4263 | «المكتبة والمصادر»: content, sources/licences, safety check | «فحص السلامة (quick_check + SHA-256)» → `_runCheck()` |
| 27 | `SettingsPage` | 4264–4663 (EOF) | Settings (see a.3) | See a.3 |

Non-page top-level declarations in `main.dart` (OFF-LIMITS for presentation edits — logic, not UI): `AppSettings` L35, `UserData` L107, `NotificationService` L248, `AudioService` L317, `WarshVerse` L560 / `WarshSurah` L567 / `WarshService` L573, `main()` L622, `fmtDur` L663, `surahVirtues` const, `tadabburQuestions` + `tadabburQuestion()`, `wirdPlanFor()`.

Shared helpers in `main.dart` (presentation, owned by the main.dart worker): `softCard()` L690 (rounded-24 white/dark card + shadow + `InkWell` — **~50 call sites**, the single most-used style primitive), `quranStyle()` L716 (`fontFamily: settings.amiri ? 'Amiri' : null`), `askText()` L718 (dialog), `ayahCard()` L743, `showAyahActions()` L761 (bottom sheet: copy/share/tafsir/fav/play), `emptyState()` L821, `_arDigits()` L755.

### a.3 `SettingsPage` detail (L4264–4663) — mockup screen 7 target

Sections in order: **المظهر** (`SwitchListTile` الوضع الليلي → `settings.setMode(dark/light)`; `ListTile` «اتباع النظام» → `settings.setMode(ThemeMode.system)`); **القراءة** (font-size A−/A+ → `settings.setFontSize`, value display, Basmala preview in Amiri, `SwitchListTile` «خط أميري» → `settings.setAmiri`); **التلاوة الصوتية** (row → `RecitationsPage`); **اللغة** (static row «العربية — التطبيق بالعربية حاليًا», no action); **تذكير الورد** (`SwitchListTile` → `settings.setReminder`, time picker row, wird-size chips); **المكتبة والقراءات** (rows → `QiraatPage` ×2, `PackagesPage`, `LibraryPage`, `IjazPage`); **بياناتك** (rows → `_exportData()` / `_importData()` — import shows mode dialog merge/replace + replace-confirm dialog — then `ExportPage.create(appVersion: '1.1.0+1')` pushed, L4605–4607); **حول التطبيق** card (version row). Mockup settings shows toggles for «الوضع الليلي / إظهار التشكيل / تفعيل التقييم الصوتي» + language/riwaya/data rows — the app has dark-mode + Amiri toggles and a reminder toggle, but **no «إظهار التشكيل» toggle and no «تفعيل التقييم الصوتي» toggle exist**; do not invent them as working switches (a decorative switch that does nothing violates rule 5).

### a.4 Feature screens (8 files)

| File | Class | Lines | Purpose | Buttons/actions → function / target |
|---|---|---|---|---|
| `lib/features/recitation/screens/recitation_screen.dart` | `RecitationScreen` (+ `PresetPassage`, `kPresets`: الفاتحة 1:1–7، آية الكرسي 2:255، الإخلاص 112:1–4، الملك 67:1–5) | 640 | **Tasmee' setup/gate — mockup screen 3 («اختبار التسميع»)**. NEVER starts a session itself. `_start()` runs a 6-step gated checklist: (1) model ready `modelManager.status(tier)`, (2) WASM `ortWasmReady()`, (3) mic permission (request once; permanently-denied → open app settings), (4) engine `load(tier, onStage:)`, (5) passage words `engine.passageWords(passage)`, (6) push `SessionScreen`. Every failure → visible error card. | Checklist card (model / WASM / engine / mic rows + `TextButton.icon` «تحديث الحالة» → `_refreshStatus()`); mode `SegmentedButton` (`RecitationMode` lookUp / byHeart — text-hidden behaviour); tier `SegmentedButton` lite 24.7 MB / full 67.8 MB; passage `DropdownButton` presets + custom surah/from/to dropdowns (1–114, `surahAyahCount`); resume card: «استئناف آخر مراجعة» → `_applyResume()` (from `ProgressStore.lastPassage`), «تسميع آيات الأخطاء» → `_applyErrorAyahs()` (top-10 error ayahs); `FilledButton.icon` «ابدأ التسميع» → `_start()` (spinner + stage label while loading, disabled only while loading); `OutlinedButton.icon` «النموذج والتنزيل» → `ModelScreen`; `OutlinedButton.icon` «سجلات الجلسات» → `LogsScreen`; error card «فتح إعدادات التطبيق» → `_openSettings()` (`openAppSettings()`) when mic permanently denied. Footer note: offline after first download, audio never leaves device |
| `lib/features/recitation/screens/session_screen.dart` | `SessionScreen` (+ `SessionPhase`: starting/recording/paused/ended/failed) | 713 | **Live tasmee' session — mockup screen 2 (Al-Fatiha recitation)**. Words from `engine.passageWords()` only. Word colour rule (HARD): green ONLY if engine observed it (locked, conf ≥ 0.6); red ONLY for CONFIRMED checker event; yellow = `uncertain`; else unmarked. Pause = end engine segment + new segment on resume (`endSegment`/`appendLogMeta`, de-dup across segments). | AppBar back → `_end()` if recording/paused else pop (dispose also calls `engine.endSession()` if left mid-session); «إظهار/إخفاء الآيات» (`FilledButton.tonalIcon`) → toggle `_hidden`; «إيقاف مؤقت» → `_pause()` / «استئناف» → `_resume()`; «إنهاء الجلسة» (`OutlinedButton.icon`) → `_end()` → `computeSessionResult(...)` → `pushReplacement(ResultsScreen)`; zoom − / + → `_fontSize ± 2` (clamped 18–36); «الآية السابقة/التالية» → `_focusedAyah ± 1` + `_scrollToAyah` (`Scrollable.ensureVisible`, `_ayahKeys`); live stat `Chip`s (tracking state/confidence, matched, confirmed errors, needs-review, load ms, last latency, segments); recording dot (`AnimatedOpacity` pulse, 1 s `Timer`); current-ayah card border `Colors.teal` 2px; current-word border `Colors.teal` 2px; word backgrounds via `_wordBackground()` (`Colors.green/red/yellow.shade200` — **these three colours are semantic, not decorative: keep the mapping, restyle only the shades via tokens**); errors list + notes list; error card «رجوع إلى الإعداد» → pop |
| `lib/features/recitation/screens/results_screen.dart` | `ResultsScreen` | 294 | **Session results — mockup screen 4 («نتيجة التسميع»)**. All numbers computed from engine events (`session_logic.dart`); match % shown as «لا توجد بيانات» when no ayah reviewed (never a fake 0%). `initState` → `_save()` → `progressStore.recordSession(result)`. | 6-stat grid (`_statGrid`: reviewed ayahs, matched words x/y, errors, needs-review, match %, ayahs to re-recite); errors section; needs-review section; notes section; `FilledButton.icon` «إعادة تسميع الأخطاء» → `_reReciteErrors()` → `engine.passageWords(range)` → push `SessionScreen` (same mode/tier; SnackBar if passage load fails); `OutlinedButton.icon` «رجوع إلى الإعداد» → `popUntil(route.isFirst)` |
| `lib/features/recitation/screens/model_screen.dart` | `ModelScreen` | 192 | **Model management — mockup screen 5 («إدارة النماذج»)**. Status card: not installed / downloading n% (x of y MB) / installed (tier, version, size, short SHA-256) / load failed. | Tier `SegmentedButton` lite/full; `FilledButton.icon` «تنزيل النموذج + ملفات التشغيل والتحقق منها» → `_download()` (`manager.download(tier, onProgress:)`; progress % in label; cancelled keeps `.part` for resume); «إلغاء التنزيل» → `_cancel()` (`manager.cancelDownload()`); `TextButton.icon` «تحديث الحالة» → `_refresh()`; offline explainer card (static text) |
| `lib/features/recitation/screens/logs_screen.dart` | `LogsScreen` | 93 | Session logs: list, per-log summary, export (local file only, no upload) | Pull-to-refresh → `_refresh()` (`EventLog.listLogs()`); per-log share `IconButton` → `Share.shareXFiles([XFile(f.path)])`; empty state «لا سجلات بعد — نفّذ جلسة تسميع أولاً.»; summary line computed by `_summary()` (positions / confirmed / uncertain / self-corrected / median highlight latency) |
| `lib/features/packages/packages_page.dart` | `PackagesPage` | 475 | **Packages/downloads — second half of mockup screen 5.** Only ready package: Afasy Fatiha (`reciter-afasy-fatiha-64`, manifest in `assets/packages/`, 7 files, EveryAyah 64kbps). Other 10 catalog entries have no published manifest → shown «قيد الإعداد» with NO download button (no fake buttons). AI-model cards show LIVE `ModelManager` status. | `_fatihaCard`: «تنزيل» → `_download()` (`DownloadManager.download` + `verify()` SHA-256); «إيقاف مؤقت» → `_pause()`; «استئناف» → `_resume()`; «تحقق من البصمات» → `_verify()`; «حذف» → `_delete()` (confirm dialog: إلغاء / حذف); `LinearProgressIndicator` while downloading/paused/verifying. AI-model cards: «فتح صفحة النموذج والتنزيل» → `_openModelPage(tier)` (pushes `Scaffold` + `ModelScreen(manager, engine: WebViewEngine(modelManager: mm), initialTier: tier)`; refreshes AI status on return). Pending cards: `Chip` «قيد الإعداد — لا يوجد manifest منشور بعد» (no button) |
| `lib/features/memorization/hifz_page.dart` | `HifzPage` (+ `_SelfAssessmentNote`, `_PlanProgressCard`, `_TodaySection`, `_DueSection`, `_DueAyahCard`, `_StatsCard`, `_CreatePlanSheet`) | 478 | Memorization plans + spaced repetition. Self-contained by design (does NOT import `main.dart` — no import cycle); ayah text in Amiri direct from DB via `Repo.i`; uses theme colours from `core/theme.dart`. Assessment is explicitly self-rated (سهل/صعب/أعد) — NO automatic voice correction here. | «إنشاء خطة حفظ» / «خطة جديدة (توقف الحالية)» → `_openCreatePlan()` → `_CreatePlanSheet` bottom sheet (name, start/end surah dropdowns, start/end ayah, daily goal; «حفظ الخطة» → `store.createPlan(...)`, error text inline, pop on success); «تفعيل» (past plans) → `store.setPlanActive(p.id, true)`; «حفظتها» → `store.markMemorized(plan, ids)` + SnackBar; due cards: «أعد» → `store.reviewAyah(plan, id, HifzRating.again)`, «صعب» → `...hard`, «سهل» → `...easy`. Local `_hifzCard()` (radius 24, shadow — a DUPLICATE of `softCard`; see §d) and `_ayahTile()` (Amiri 17, gold surah line) |
| `lib/features/data/export_page.dart` | `ExportPage` (+ `ExportPage.create` factory) | 501 | Backup/restore (format v1 `tilawa-user-export`): favorites, history, tags, notes, khatmah quarter, fav reciters, Warsh readiness. Explicitly NOT exported in v1: settings + hifz plans (stated on the page). | «تصدير نسخة احتياطية الآن» → `_export()` → `service.exportToFile()` → dialog (إغلاق / «مشاركة الملف» → `Share.shareXFiles`); «اختيار ملف نسخة احتياطية من الجهاز» → `_pickAndImport()` (`FilePicker`, JSON only) → `_previewAndImport()` (dry-run validation, counts/warnings/quarantined, mode radio merge [default] / replace + explicit replace-confirm checkbox; «إلغاء» / «استيراد» → `service.importFile(mode, confirmReplace)`); latest auto-backup card tap → `_previewAndImport(_backups.first)`; saved-export rows: tap → preview+import, share `IconButton` → `Share.shareXFiles` |

### a.5 Mockup → app mapping (8 mockup screens)

| Mockup screen | App screen(s) | Fit |
|---|---|---|
| 1. Home (hero, «ابدأ التسميع» primary button, 2 secondary cards, 75% daily progress, «آخر جلساتك») | `HomePage` + `Shell` bottom bar | Partial: app home has no single «ابدأ التسميع» hero button (tasmee' lives in `MorePage` row) and no «آخر جلساتك» section — **Phase B may restyle existing sections and add a hero button wired to the existing `RecitationScreen` gate, but must not invent a sessions list from nothing** (data exists in `ProgressStore`/`EventLog` — use it or omit) |
| 2. Al-Fatiha recitation (ayah cards, mic, prev/next) | `SessionScreen` (+ `SurahReaderPage` for plain reading) | Good: same elements, different visual language |
| 3. Test («اختبار التسميع», test-info card, «بدء الاختبار») | `RecitationScreen` | Good: checklist + mode/tier/passage + start button map 1:1 |
| 4. Results («أحسنت!», 95%, error details, «متابعة / مراجعة الأخطاء») | `ResultsScreen` | Good: stat grid + errors + re-recite map 1:1; mockup «متابعة» = `popUntil(isFirst)` |
| 5. Model management («النموذج جاهز للعمل», lite/full cards, «تحديث/حذف») | `ModelScreen` + `PackagesPage` | Good, with a correction: mockup shows «حذف» for the model — the app has delete only for the Fatiha package (`PackagesPage._delete`), **not** for AI models. Do not add a model-delete button (that would be a new function, not a redesign) |
| 6. Statistics («إحصائياتي»: 28 sessions, 175 ayahs, 100%, 4.5 h, 96%, monthly bars) | **NO dedicated screen exists** | **GAP — scope decision for parent (see §e.4).** Stats today live in three places only: `HifzPage._StatsCard` (last 7 days: reviews easy/hard/again + streak), `RecitationScreen` resume card (last passage + top error ayahs), `LogsScreen` summaries. Any stats screen must be computed from `ProgressStore` + `EventLog` + `HifzStore` — **never hardcode the mockup's 28 / 175 / 100% / 4.5 h / 96%** |
| 7. Settings (toggles, language, riwaya, data, about) | `SettingsPage` | Good, minus two mockup toggles that do not exist (see a.3) |
| 8. Surah picker (tabs ترتيب/الأجزاء/الأحزاب, surah rows with gold number badges) | `SurahsPage` | Partial: app list has no ترتيب/الأجزاء/الأحزاب tabs and no gold number badges — tabs would be a new function; badges are pure presentation and are in scope |

---

## (b) Current theme + test assertions

### b.1 `lib/core/theme.dart` (255 lines) — what exists today

- **Import caveat (documented in the file header, unverified locally):** the file assumes every Flutter symbol (`Color`, `ThemeData`, `CustomPainter`, …) arrives via `package:material_ui/material_ui.dart`, as in the original `main.dart`. No `pubspec.lock`/package cache was checked here. If `material_ui` does not export some symbol, `flutter analyze`/`flutter test` fails at first run — first thing to verify in Phase B; fix then by importing `package:flutter/material.dart` directly.
- **14 palette constants (exact):** `teal 0xFF0E7C6B`, `tealLight 0xFFDFF0EC`, `sky 0xFF4E9BC4`, `skyLight 0xFFE4F1F9`, `skyDeep 0xFF2E6E96`, `pink 0xFFE88AA5`, `pinkLight 0xFFFDE9EE`, `mint 0xFF6FBF9B`, `mintLight 0xFFE2F4EB`, `gold 0xFFC9A227`, `goldSoft 0xFFE8C468`, `goldLight 0xFFFFF3CD`, `cream 0xFFF6FAFC` (cool pale-blue white, **not** the mockup's warm cream), `ink 0xFF1F2E2A`.
- **`buildTheme(bool dark)`:** Material 3. Light: `primary: sky`, `secondary: gold`, `surface: white`, `onSurface: ink`, `scaffoldBackgroundColor: cream`. Dark: `primary: sky`, `secondary: goldSoft`, `surface: 0xFF1C2B33`, `onSurface: 0xFFEAF3F0`, `scaffold: 0xFF101D24`. `AppBarTheme`: transparent bg, elevation 0, `centerTitle: true`, title 20 w700. `NavigationBarTheme`: light bg white / indicator `skyLight`; dark bg `0xFF16242B` / indicator `0xFF24455A`. `ChipTheme`: light bg `skyLight`, `selectedColor: sky`, label `skyDeep` (dark: white on `0xFF24455A`).
- **No `TextTheme`, no `fontFamily`, no button themes, no `CardTheme`, no `InputDecorationTheme`, no radii/spacing/elevation tokens.** Every screen hard-codes its own `TextStyle`s, `BorderRadius.circular(24/18/14/12/4)`, paddings (`EdgeInsets.all(16)` everywhere), and `Colors.grey/red/green/amber` literals (147 colour/font literal hits across `lib/` outside `theme.dart`). That scatter is exactly what Phase B's design layer must centralise.
- **Decorative widgets in theme.dart (keep, restyle only):** `LogoMark` (CustomPaint: gold crescent + lantern + open mushaf + rehal, L61–118), `FloralCorner` + `_FloralPainter` (pink flowers / mint leaves, L120–179), `OrnateFrame` (double gold/teal border + ✦ corners, L181–219 — **note: mockup is minimal-ornament; Phase B should tone this down or retire it from main flows, not add more ornament**), `MonogramAvatar` (first-letter avatar, skyLight/skyDeep, L221–237), `RobotAvatar` (sky gradient + `smart_toy` icon, L239–255).
- **Hard-coded dark surfaces duplicated in 3 places:** `0xFF1C2B33` appears in `theme.dart` (dark surface), `main.dart` `softCard()`, and `hifz_page.dart` `_hifzCard()` — centralise into one token.

### b.2 `test/theme_test.dart` (139 lines) — what Phase B must not silently break

- **Palette test:** all 14 constants equal the exact hexes listed in b.1. **Any token value change (e.g. `cream` → warm cream) requires a deliberate, reasoned test update, not a silent edit.**
- **Light-theme test:** `useMaterial3 == true`, `brightness == light`, `colorScheme.primary == sky`, `secondary == gold`, `surface == white`, `onSurface == ink`, `scaffoldBackgroundColor == cream`, `appBarTheme.centerTitle == true`, `appBarTheme.elevation == 0`, `navigationBarTheme.indicatorColor == skyLight`.
- **Dark-theme test:** `primary == sky`, `secondary == goldSoft`, `surface == 0xFF1C2B33`, `onSurface == 0xFFEAF3F0`, `scaffold == 0xFF101D24`, `navigationBar.backgroundColor == 0xFF16242B`, `indicatorColor == 0xFF24455A`.
- **Light/dark difference test:** primary equal across themes; secondary and scaffold differ.
- **Widget smoke tests (pump, no-throw):** `LogoMark(48)` renders one `CustomPaint` of size 48×48; `FloralCorner` renders in both orientations (2 `CustomPaint`s); `OrnateFrame` renders its child; `MonogramAvatar('أحمد')` shows «أ» + one `CircleAvatar`; `MonogramAvatar('')` / `('   ')` show «؟» ×2; `RobotAvatar` renders `Icons.smart_toy_rounded`; `OrnateFrame` renders under dark theme.
- **Status:** tests were **never run locally** (no SDK); `flutter test test/theme_test.dart` is the Phase B gate for W0. Other test files (9 files, 2,473 lines total: `session_logic_test`, `model_manager_test`, `packages_export_test`, etc.) do **not** touch UI and must keep passing untouched.

---

## (c) Fonts / assets inventory (`pubspec.yaml`)

- **App:** `tilawa_pro` 1.1.0+1, `sdk >=3.3.0 <4.0.0`, `flutter >=3.22.0`. `material_ui ^1.11.1`, `sqlite3`, `path_provider`, `shared_preferences`, `share_plus`, `url_launcher`, `crypto`, `flutter_local_notifications ^22.3.3`, `just_audio`, `http`, `file_picker ^10.3.3`, `webview_flutter ^4.0.0`, `permission_handler ^11.0.0`.
- **Fonts bundled — ONLY ONE family:**
  - `Amiri` — `assets/fonts/Amiri-Regular.ttf` (431 KB) + `Amiri-Bold.ttf` (413 KB), weight 700.
  - **There is NO Arabic UI font bundled** (all UI text uses the default/system font) and **NO separate Quranic/mushaf font beyond Amiri**. The `settings.amiri` toggle switches Quranic text (`quranStyle()`) between Amiri and the default font. **Font gap, stated honestly: the redesign cannot introduce a new UI or mushaf font without adding a font asset (+ licence check) — that is out of redesign scope unless the parent explicitly approves it. Do not invent a font name in code.**
- **Assets declared:** `assets/quran.db` (47 MB) + `.sha256`, `assets/fonts/`, `assets/packages/` (single manifest `reciter-afasy-fatiha-64-manifest.json`, 2 KB), `assets/web/` (`bundle.js` 1 MB + `tilawa.html`).
- **Assets present but NOT in `pubspec.yaml` assets list (on-disk only):** `assets/models/` — **120 MB**: `model-lite.onnx`, `model-full.onnx`, `manifest-lite.json`, `manifest-full.json`, `ort/` (WASM runtime), `ref-v2.json` (6236 ayahs). These are read from the app support directory at runtime, not bundled via `pubspec.yaml` — **Phase B must not touch this directory or its loading code**.
- **No image assets at all** (no PNG/JPG logo or illustration in `assets/`): the logo, floral corners, and robot avatar are all drawn in code (`theme.dart`). The mockup's mosque/illustration header therefore has **no asset to reuse** — Phase B must either reuse the existing `LogoMark`/`FloralCorner` painters or add an approved asset; it must not reference a non-existent image file.

---

## (d) Design-system spec (for Phase B)

### d.1 Palette sampling — honesty note

Hexes below were sampled from the 1254×1254 mockup render with a pixel probe + dominant-colour count. The mockup is a rendered image (gradients, anti-aliasing, JPEG-like blending), so sampled values are **approximate targets (± a few units per channel)**, not pixel-perfect ground truth. Where an existing theme constant already matches the mockup family, the existing constant is kept (no churn). New tokens are marked **NEW**.

| Token | Hex | Source / status |
|---|---|---|
| `cream` (existing, cool) | `0xFFF6FAFC` | Kept only as legacy; **replaced as the light scaffold bg** (see `bgCream`) |
| `bgCream` **NEW** — warm off-white سكري, light scaffold + page bg | `0xFFFBF7F1` | Mockup dominant bg ≈ `#FDF8F4` / `#F9F6F1` (top-12 dominant colours all in `#F9F6F1–#FDF8F4`) |
| `surfaceCard` — card surface | `0xFFFFFFFF` | Existing white surface; mockup cards are white on cream |
| `ink` (existing) | `0xFF1F2E2A` | Kept |
| `brandPrimary` **NEW** — petrol/teal, primary buttons + mic button | `0xFF276D87` | Sampled home primary button `#276D87`; mockup buttons are petrol-blue/teal, darker than existing `teal` |
| `brandPrimaryDark` **NEW** | `0xFF1B5566` | Darker end of the button gradient (derived, document as derived) |
| `teal` (existing) | `0xFF0E7C6B` | Kept as secondary accent (icons, active states) |
| `tealLight` (existing) | `0xFFDFF0EC` | Kept (icon chips, progress track) |
| `sky` / `skyLight` / `skyDeep` (existing) | `0xFF4E9BC4` / `0xFFE4F1F9` / `0xFF2E6E96` | Kept (light-blue chips, links, secondary accents; mockup light-blue ≈ `skyLight`) |
| `pink` / `pinkLight` (existing) | `0xFFE88AA5` / `0xFFFDE9EE` | Kept (very-light-pink cards ≈ `pinkLight`; sampled card `#FFE8E2` is within family) |
| `pinkSoft` **NEW** | `0xFFFFE9E4` | Sampled error-detail card `#FFE8E2` (results screen) |
| `success` **NEW** — calm green, success/progress | `0xFF4C9D62` | Sampled results green check `#4C9D62` |
| `successLight` | `0xFFE2F4EB` | Existing `mintLight`, renamed in use (keep constant name `mintLight` to avoid breaking tests; alias `successLight = mintLight` if desired) |
| `mint` (existing) | `0xFF6FBF9B` | Kept |
| `gold` / `goldSoft` / `goldLight` (existing) | `0xFFC9A227` / `0xFFE8C468` / `0xFFFFF3CD` | Kept (light-gold emphasis, badges, surah number medallions) |
| `error` **NEW** | `0xFFC62828` | Replaces ad-hoc `Colors.red` text; bg `errorBg 0xFFFDECEA` **NEW** (replaces `Colors.red.shade50`) |
| `warning` **NEW** | `0xFFB7791F` | Replaces `Colors.amber.shade800` (results «needs review») and bare `Colors.amber` (paused dot) |
| `muted` **NEW** | `0xFF6B7A76` | Replaces ad-hoc `Colors.grey` body/secondary text (keeps contrast on cream; `Colors.grey` has no single token today) |
| Dark theme (unchanged) | surface `0xFF1C2B33`, scaffold `0xFF101D24`, nav `0xFF16242B`, indicator `0xFF24455A`, onSurface `0xFFEAF3F0` | Kept exactly — **dark theme is out of redesign scope except that new tokens must have a dark value** (dark `bgCream` = scaffold `0xFF101D24`; dark card = `0xFF1C2B33`) |

**Semantic word-highlight colours (session screen) are NOT free design choices:** matched = green, error = red, needs-review = yellow (thresholds in `session_logic.dart`: locked conf ≥ 0.6). Phase B may only restyle the *shades* via tokens: `wordMatchedBg 0xFFC8E6C9`-family (today `Colors.green.shade200`), `wordErrorBg` (today `Colors.red.shade200`), `wordReviewBg` (today `Colors.yellow.shade200`). The mapping word-state → colour must stay identical.

### d.2 Central theme tokens to add in `lib/core/theme.dart` (W0)

- Colours: `bgCream`, `brandPrimary`, `brandPrimaryDark`, `pinkSoft`, `success`, `error`, `errorBg`, `warning`, `muted`, `surfaceCard` (alias of white), word-highlight shades (`wordMatchedBg`, `wordErrorBg`, `wordReviewBg`).
- Radii: `radiusCard = 24.0` (today's `softCard`/`_hifzCard`), `radiusCardSmall = 16.0`, `radiusChip = 20.0`, `radiusButton = 14.0` (mockup buttons are fully rounded pills/capsules — use `StadiumBorder`-equivalent radius 999 for primary buttons only if W0 documents it; default 14 otherwise).
- Spacing: `spacePage = 16.0` (today's universal page padding), `spaceCard = 16.0`, `spaceSection = 12.0`.
- `ThemeData` additions (all inside `buildTheme`, both brightnesses): `cardTheme` (white/`0xFF1C2B33`, radius 24, elevation 0 + shadow via `shadowColor`), `filledButtonTheme` (bg `brandPrimary`, fg white, radius 14, min height 52), `outlinedButtonTheme` (border `brandPrimary`, radius 14), `textButtonTheme`, `segmentedButtonTheme`, `switchTheme`/`checkboxTheme` (track `brandPrimary` when on), `progressIndicatorTheme` (color `success`/`brandPrimary`), `chipTheme` (keep, re-point bg to `skyLight`/`pinkLight` per variant), `inputDecorationTheme` (rounded 14, fill `surfaceCard`), `dividerTheme`, `textTheme` (title 20 w800, section 18 w800, body 13–14 height 1.7–1.9, caption 12 `muted` — codifying the sizes already repeated across screens).
- **Scaffold bg change (deliberate, test-updating):** light `scaffoldBackgroundColor`: `cream 0xFFF6FAFC` → `bgCream 0xFFFBF7F1`. This breaks the light-theme test assertion on purpose; W0 updates `test/theme_test.dart` with a comment citing this report §d.1.

### d.3 Shared widgets — NEW file `lib/core/widgets.dart` (W0 creates; all workers consume)

Single source of truth so Phase B does not scatter one-off styles. All must accept the same parameters the current call sites use (child, onTap, padding) so migration is mechanical:

| Widget | Replaces / consolidates | Notes |
|---|---|---|
| `TilawaCard({child, onTap, padding, gradient})` | `softCard()` (`main.dart` L690, ~50 call sites) + `_hifzCard()` (`hifz_page.dart`, duplicate radius-24/shadow) | Radius 24, white/`0xFF1C2B33`, shadow blur 14 offset (0,4) alpha 0.06/0.25. **Keep `softCard()` as a thin forwarding alias in `main.dart` during Phase B** (avoids a 50-site mechanical rewrite in the same pass; alias removal is a later cleanup, not this redesign) |
| `PrimaryButton` / `SecondaryButton` (filled / outlined, icon variants) | `FilledButton.icon`, `OutlinedButton.icon`, `FilledButton.tonalIcon` scattered across all 8 feature screens + main | Height 52, radius 14, `brandPrimary`; tonal variant uses `tealLight`/`skyLight` bg. Disabled state = framework default (never restyle to look enabled) |
| `SectionHeader({title, actionLabel, onAction})` | Repeated `Text(..., fontSize: 18, FontWeight.w800)` section titles (Home, Packages, Export, Hifz, Settings) | 18 w800 + optional trailing action |
| `StatTile({value, label, color, icon})` | `ResultsScreen._statGrid` local `stat()`, `HifzPage._StatsCard`, session `Chip`s | Value 22 w700, label centred, card-wrapped; colour param only from semantic tokens |
| `TilawaProgressBar({value, trackColor, color})` | `LinearProgressIndicator` in `HifzPage`, `ModelScreen`, `PackagesPage` | Track `tealLight`, bar `success` (progress) / `brandPrimary` (download); minHeight 8, radius 4 |
| `StatusChip({label, tone})` with tones `ok / warn / error / info / neutral` | `Chip(label: ...)` status texts everywhere (model status, package status, «قيد الإعداد», review status) | Tones map to `success`/`warning`/`error`/`sky`/`muted` + light bgs; no free-form colours at call sites |
| `ErrorCard({message, child})` + `InfoNote({message, icon})` | `Card(color: Colors.red.shade50)` error cards (5+ sites) + `Card(color: Colors.green.shade50)` notice cards + `_SelfAssessmentNote` gold note | `errorBg` + `error` text; `goldLight` bg + `gold` icon for info |
| `AyahText({text, fontSize})` | `quranStyle()` + inline `TextStyle(fontFamily: 'Amiri')` | Wraps `settings.amiri` logic; **text content never altered** |
| `EmptyState` | `emptyState()` (`main.dart` L821) + `LogsScreen` empty text | Keep `emptyState()` as alias, same rule as `softCard` |

---

## (e) Phase B implementation plan — file assignment (DISJOINT sets)

**Order:** W0 (foundation) first and alone → then W1–W4 in parallel (disjoint files, no two workers edit the same file) → final CI gate. Home → tasmee' → memorization → model/download → rest.

| Worker | Files (ONLY these) | Work | Depends on |
|---|---|---|---|
| **W0 — Foundation** | `lib/core/theme.dart` + **NEW** `lib/core/widgets.dart` + `test/theme_test.dart` (deliberate updates only, with reasons in comments) | Add §d.1 tokens + §d.2 `ThemeData` additions; build §d.3 widgets; update the light-scaffold assertion (`cream` → `bgCream`) and add tests for every new token + a smoke test per new widget. **No other file.** | — (first) |
| **W1 — Shell / home / rest of main.dart** | `lib/main.dart` ONLY | Restyle `BootPage`, `Shell`/`NavigationBar`, `MorePage`, `OurWorksPage`, `HomePage`, `SurahsPage`, `SurahReaderPage` (+ audio bar), `MushafPage`, `TajweedPage`, `AyahDetailPage`, `SearchPage`, `FavsPage`, `HistoryPage`, `AssistantPage`, `RecitationsPage`, `TafsirBrowserPage`/`TafsirSurahPage`, `IjazPage`/`IjazDetailPage`, `QiraatPage`, `WarshReaderPage`/`WarshSurahPage`, `WirdPage`, `LibraryPage`, `SettingsPage` — using W0 tokens/widgets only. Migrate call sites to `TilawaCard`/`SectionHeader`/`StatTile`/`StatusChip` where mechanical; keep `softCard`/`emptyState` as aliases. Add the Home hero «ابدأ التسميع» button **wired to the existing `RecitationScreen` gate** (same guard as `MorePage` L1095–1110). **Do not touch** L1–668 (services, `main()`, data consts) except the shared helpers L690–876, and never alter a callback body — only widget decoration/text styles. | W0 |
| **W2 — Tasmee'** | `lib/features/recitation/screens/recitation_screen.dart`, `session_screen.dart`, `results_screen.dart`, `model_screen.dart`, `logs_screen.dart` | Mockup screens 2/3/4/5. Restyle checklist/mode/tier/passage cards, session ayah cards + zoom row + controls, results stat grid + error sections, model status card + download button + progress, logs list. **See entangled warnings §e.1 — strictest worker.** | W0 |
| **W3 — Memorization + data** | `lib/features/memorization/hifz_page.dart`, `lib/features/data/export_page.dart` | Replace local `_hifzCard()` with `TilawaCard` (delete the duplicate only after all call sites migrate within this file); restyle plan/progress/today/due/stats cards + create-plan sheet; restyle export/import cards, dialogs' presentation, backup lists. **Never alter** `HifzStore`/`UserExportService` calls, import-mode logic, or the v1 export-scope text. | W0 |
| **W4 — Model / download** | `lib/features/packages/packages_page.dart` | Restyle intro/message/fatiha/pending/AI-model cards + progress + buttons with W0 widgets. **Never alter** download/pause/resume/verify/delete flow, the «قيد الإعداد» no-button rule, or `_openModelPage` (it constructs a `Scaffold` + `ModelScreen` — presentation of that wrapper only). | W0 |

**Files Phase B touches: 11** — 10 existing (`theme.dart`, `main.dart`, 5 recitation screens, `packages_page.dart`, `hifz_page.dart`, `export_page.dart`) + 1 new (`core/widgets.dart`), plus deliberate test updates in `test/theme_test.dart`. **Files explicitly NOT touched:** everything under `lib/features/recitation/` except `screens/*`, `lib/db.dart`, `lib/data/*`, `lib/search/*`, `lib/tajweed.dart`, `web/`, `tools/`, `assets/`, `pubspec.yaml` (no new font/asset without parent approval), all other `test/*` files.

### e.1 Entangled-file warnings (presentation-only edits; callbacks/state/data flow byte-identical)

- **`session_screen.dart` — HIGHEST RISK.** `_onEvent`/`_tracker` (`WordTracker`), `_wordBackground()` colour mapping, `_pause()`/`_resume()` segment bookkeeping (`endSegment`/`appendLogMeta`, `_segments`), `_begin()` log creation (`beginLog` with session id/meta), `dispose()` ending the engine session, `_scrollToAyah` + `_ayahKeys`, `_end()` → `computeSessionResult` → `pushReplacement(ResultsScreen)`. Restyle cards/chips/buttons/zoom row only. **Do not reorder, rename, or re-time any `setState`, subscription, timer (`_ticker` 1 s pulse), or engine call.** Do not change the 18–36 font-size clamp, the 0.6-confidence rule, or the «not reviewed ≠ correct» display.
- **`recitation_screen.dart` — HIGH.** `_start()` 6-step gate order is load-bearing (model → WASM → mic → engine load → passage words → push `SessionScreen`); `_engineLoadAttempted`/`_engineLoadFailed` flags distinguish never-tried vs failed; mic permanently-denied path opens app settings. Restyle checklist rows, pickers, cards, buttons only. Do not change any guard, error string, or navigation condition.
- **`results_screen.dart` — MEDIUM.** `initState` → `_save()` → `recordSession` must still run exactly once; `_reReciteErrors()` range comes from `result.reReciteRange`. Restyle grid/cards only.
- **`model_screen.dart` / `packages_page.dart` — MEDIUM.** Download/cancel/resume/verify/delete + SHA-256 verification + `.part` resume semantics live in the button callbacks; progress callbacks call `setState` per chunk. Restyle buttons/progress/status text only; never gate, debounce, or reorder a download call.
- **`hifz_page.dart` — MEDIUM.** `store.markMemorized` / `reviewAyah` / `setPlanActive` / `createPlan` calls and the 3-day first-review scheduling live in the store, but the page passes ids/ratings — keep every argument identical. The self-assessment disclaimer text must stay verbatim.
- **`export_page.dart` — MEDIUM.** Import flow: dry-run `previewImport` → dialog (merge default / replace + explicit checkbox) → `importFile(mode, confirmReplace)`; replace writes an auto-backup first (service-side). Restyle dialogs/cards only; never change default mode, checkbox gating, or the v1 scope text.
- **`main.dart` — MEDIUM (breadth risk).** 4,663 lines / ~50 `softCard` call sites / audio-player bar wired to a live `AudioService` singleton. Only the page-widget bodies listed for W1; never touch services, `main()`, `BootPage._start`, notification scheduling, or any `onPressed`/`onTap` callback body — decoration and `TextStyle`s only.

### e.2 What Phase B must NOT do (recap of §0, applied)

No new screens with invented data; no fake progress/stat numbers; no decorative switch/button that does nothing; no model-delete button (doesn't exist); no «إظهار التشكيل» / «تفعيل التقييم الصوتي» toggles (don't exist); no new font/asset without approval; no change to dark-theme values except adding dark values for new tokens.

### e.3 Verification (no local SDK)

Each worker: delimiter balance + full read-through of every edited file before handing off; confirm every `onPressed`/`onTap` still references the same function name as in this report's map; confirm no import added outside `package:material_ui/material_ui.dart`, `core/theme.dart`, `core/widgets.dart`, and the file's existing imports. **CI (`flutter analyze` + `flutter test`) is the gate** — in particular the `material_ui` export caveat (§b.1) and the deliberate `theme_test.dart` updates.

### e.4 Open scope decision for the parent (not for Phase B workers to decide alone)

**Mockup screen 6 (statistics) has no app screen.** Options: (A) defer the statistics screen to a later phase (restyle the three existing stats surfaces only); (B) compose a read-only statistics view from real data (`ProgressStore` sessions, `EventLog` logs, `HifzStore.stats`) — a new file + a `MorePage`/`HomePage` entry, which is a small new function, not a pure redesign, and needs explicit approval. **Do not hardcode the mockup's 28 / 175 / 100% / 4.5 h / 96% under any option.**

---

## Summary

- **Screens mapped: 33** (25 page widgets in `lib/main.dart` + 8 feature screens) plus 4 dialogs/bottom-sheets (`askText`, `showAyahActions`, sleep-timer sheet, import dialogs) and the `_CreatePlanSheet`.
- **Files Phase B will touch: 11** (10 existing + 1 new `lib/core/widgets.dart`), plus deliberate updates to `test/theme_test.dart`. Everything else is off-limits.
- **Current theme:** 14 exact palette constants, Material 3, light scaffold cool-cream `0xFFF6FAFC`, dark surfaces `0xFF1C2B33`/`0xFF101D24`; no text/button/card themes — styles are hard-coded per screen (~50 `softCard` call sites + 147 colour/font literals).
- **Fonts/assets:** only Amiri (Regular + Bold) bundled; **no Arabic UI font, no separate mushaf font, no image assets**; models (120 MB) live on-disk outside `pubspec.yaml`.
- **Single biggest risk found: `session_screen.dart` — the live tasmee' session.** Its word-highlighting is a semantic correctness contract, not decoration (green only on engine-observed locked words conf ≥ 0.6, red only on confirmed checker events, yellow only for `uncertain`), and its pause/resume is honest segment bookkeeping (pause ends the engine segment; resume starts a new one with de-dup across segments) plus a `dispose()` that must end the engine session to release the mic. A careless "redesign" that reorders a callback, re-times a `setState`, or recolours a word state would silently corrupt live scoring or leak the microphone — which is why this file gets the strictest presentation-only rule and why the word-state → colour mapping is frozen as tokens, not redesigned.
