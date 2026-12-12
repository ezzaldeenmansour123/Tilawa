# Tasmee' UI Redesign — Upload Handoff

**Date:** 2026-11-26 ~18:35 Asia/Aden · **Tree:** `~/workspace/tilawa-pro-full/` → repo `ezzaldeenmansour123/Tilawa-Pro`, branch `main`
**Report:** `~/workspace/tilawa/TASMEE_UI_REDESIGN_REPORT_2026-11-26.md` (read before uploading)
**Expected build:** **pro-build-40** (push-triggered run #40; last successful build was pro-build-39, run #39 — if run #40 fails, the next success takes the next number)

## Files to upload (14 — repo paths)

### New files (7)
| Local path | Repo path |
|---|---|
| `lib/features/recitation/screens/quiz_screen.dart` | `lib/features/recitation/screens/quiz_screen.dart` |
| `lib/features/recitation/screens/tasmee_progress_screen.dart` | `lib/features/recitation/screens/tasmee_progress_screen.dart` |
| `lib/features/recitation/screens/ayah_review_screen.dart` | `lib/features/recitation/screens/ayah_review_screen.dart` |
| `lib/features/recitation/screens/daily_review_screen.dart` | `lib/features/recitation/screens/daily_review_screen.dart` |
| `lib/features/recitation/screens/mistakes_screen.dart` | `lib/features/recitation/screens/mistakes_screen.dart` |
| `lib/features/recitation/tasmee_progress.dart` | `lib/features/recitation/tasmee_progress.dart` |
| `lib/features/recitation/session_starter.dart` | `lib/features/recitation/session_starter.dart` |
| `test/tasmee_ui_test.dart` | `test/tasmee_ui_test.dart` |

### Modified files (7)
| Local path | Repo path |
|---|---|
| `lib/features/recitation/screens/results_screen.dart` | `lib/features/recitation/screens/results_screen.dart` |
| `lib/features/recitation/screens/session_screen.dart` | `lib/features/recitation/screens/session_screen.dart` |
| `lib/features/recitation/screens/recitation_screen.dart` | `lib/features/recitation/screens/recitation_screen.dart` |
| `lib/features/recitation/session_logic.dart` | `lib/features/recitation/session_logic.dart` |
| `lib/features/recitation/progress_store.dart` | `lib/features/recitation/progress_store.dart` |
| `lib/main.dart` | `lib/main.dart` |

## Pre-upload checks (already done locally)
- Delimiter balance 14/14 OK; all relative imports resolve; no mockup numbers hardcoded; off-limits files untouched (engine, native mic, bridge.js, pubspec, workflow, DB).
- **NOT run:** `flutter analyze` / `flutter test` (no SDK here) — CI is the gate. New tests: 13 in `test/tasmee_ui_test.dart`.

## Suggested commit message (one commit)
```
Redesign tasmee' UI per 6-screen mockup (quiz, progress, results, ayah review, daily review, mistakes)

- Quiz entry (5 complete-the-ayah questions from real error/review history,
  voice via the shared session gate, answer-without-voice never scored)
- Progress: real juz/7-day/streak/goal/hifz-map/recent sessions
- Results: text-match ring + tabs, ayah tap opens ayah review
- Mistakes log with the real 3-correct-in-a-row rule (progress.json)
- Shared session gate extracted to session_starter.dart (setup + quiz)
- No engine/mic/JS/DB/appId/signing change; no invented numbers
```

## After the build
1. Verify the release `pro-build-40` + direct APK link by full download (size + SHA-256 vs the release page), per `~/workspace/tilawa/APK_DELIVERY_CHECKLIST.md`.
2. Deliver to the user with the report summary + phone-test protocol (quiz voice session, mistakes counter 1/3 → 3/3, progress numbers vs his real history).
3. **Do NOT declare the redesign complete** before the phone test.
