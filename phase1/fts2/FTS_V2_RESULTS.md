# Phase 1 — FTS5 Arabic search: v2 ALTERNATIVE results (full DB)

- SQLite 3.45.1 (Python sqlite3)
- Index: `quran_rebuilt.db` — OLD index, UNMODIFIED `tools/build_db.py`
  output (no rebuild). SHA-256 `2d7b9378524cb7f854b796c0a14f5862f1ad6921c00601cd0daa0261726fa926`
- Counts: ayahs=6236 fts=6236
- Query: Phase 0 `search_expr_new` / `term_variants_new`.
- Scoping: Quran search on `{norm}` only; tafsir search on `{tafsir}` only.
- Post-filter: valid iff for EVERY query term some ORIGINAL token w
  in norm(ayahs.text) has safe_stem(w).startswith(safe_stem(term)),
  where safe_stem strips only وال/فال/بال/لل/كال and «ال» — NO
  single-letter stripping. Ground truth (GT) = the same predicate
  applied directly to all 6236 ayahs (Quran) / joined tafsir texts.

## 0. Sanity — normalized Uthmani text vs FTS norm column

- Ayahs where a norm(ayahs.text) token is absent from the FTS norm
  column (simple-clean vs Uthmani divergence, filter side): 2623 / 6236
- Ayahs where the FTS norm column holds a token that is neither an
  original token nor an old-strip of one (index side): 2622 / 6236
  - 1:1: ['الرحمن', 'رحمن']
  - 1:3: ['الرحمن', 'رحمن']
  - 2:2: ['ذلك']
  - 2:5: ['اولئك', 'واولئك']
  - 2:6: ['اانذرتهم']
- Top norm(Uthmani text)-only tokens (ayahs): {'ذالك': 270, 'ءامنوا': 254, 'هاذا': 182, 'ياايها': 142, 'اولائك': 130, 'ولاكن': 110, 'كذالك': 85, 'شيا': 76, 'الاه': 67, 'ءايات': 51, 'اليل': 51, 'فاولائك': 46, 'الرحمان': 45, 'هاذه': 45, 'ءايه': 44}
- Top FTS-norm-only tokens (ayahs): {'ذلك': 370, 'يا': 358, 'امنوا': 257, 'هذا': 204, 'اولئك': 187, 'ايها': 142, 'كذلك': 123, 'لكن': 116, 'ولكن': 110, 'شيئا': 76, 'اله': 69, 'ليل': 64, 'قران': 57, 'رحمن': 56, 'الليل': 51}
- Cause: dagger alef (الرحمٰن -> "الرحمان" vs index "الرحمن",
  ذٰلك -> "ذالك" vs "ذلك"), hamza-on-line (ءامنوا vs امنوا), and يا
  joined to the next word in Uthmani (يَٰمُوسَىٰ -> "ياموسي" vs
  index "يا" + "موسي"). The filter reads Uthmani text; the index
  was built from simple-clean text — norm() does not reconcile them.
  This is loss mechanism L3 (see Verdict); the repair probe
  (FTS_V2_REPAIR_PROBE.md) tests the FTS-column token source.

## 1. Required Quran queries — scoped {norm} + post-filter (full DB)

Columns: unscoped old+new (Phase 1 §4, for reference) | scoped raw
| GT (direct scan) | filtered (= raw ∩ GT) | missing (GT − raw) |
removed by filter (raw − filtered) | known refs present? | verdict.

| Query | Unscoped old+new | Scoped raw | GT | Filtered | Missing | Removed | Refs? | Verdict |
|---|---|---|---|---|---|---|---|---|
| بالصلاة | 340 | 63 | 63 | 63 | — | 0 | yes | PASS |
  - Filtered hits (first 15 by surah:ayah): 2:3, 2:43, 2:45, 2:83, 2:110, 2:153, 2:177, 2:238, 2:277, 4:43, 4:77, 4:101, 4:102, 4:103, 4:142
| والمؤمنين | 823 | 137 | 131 | 131 | — | 6 | yes | FAIL removed=6 |
  - Filtered hits (first 15 by surah:ayah): 2:91, 2:93, 2:97, 2:223, 2:248, 2:278, 3:28, 3:49, 3:68, 3:121, 3:124, 3:139, 3:152, 3:164, 3:166
  - Removed by filter (6): top original tokens {'بمؤمنين': 6}
| فالغيب | 140 | 48 | 48 | 48 | — | 0 | yes | PASS |
  - Filtered hits (first 15 by surah:ayah): 2:3, 2:33, 3:44, 3:179, 4:34, 5:94, 6:50, 6:59, 6:73, 7:188, 9:94, 9:105, 10:20, 11:31, 11:49
| للصابرين | 24 | 15 | 15 | 15 | — | 0 | yes | PASS |
  - Filtered hits (first 15 by surah:ayah): 2:153, 2:155, 2:177, 2:249, 3:17, 3:142, 3:146, 8:46, 8:66, 16:126, 21:85, 22:35, 33:35, 37:102, 47:31

Overlap check (OLD index, required queries): norm-scoped ∩ tafsir-scoped:
- بالصلاة: norm=63 tafsir=340 union=340 (unscoped check: 340) overlap=63
- والمؤمنين: norm=137 tafsir=823 union=823 (unscoped check: 823) overlap=137
- فالغيب: norm=48 tafsir=140 union=140 (unscoped check: 140) overlap=48
- للصابرين: norm=15 tafsir=24 union=24 (unscoped check: 24) overlap=15

## 2. False-positive queries — must NOT find كانت / بسم / كتابا

| Query | Scoped raw | GT | Filtered | FP source in raw? | FP source in filtered? | Verdict |
|---|---|---|---|---|---|---|
| انت | 252 | 143 | 143 | YES | no | PASS |
  - FP source كانت (4:103): in FTS raw=True, in GT=False, in filtered=False
  - Removed by filter: 109 ayahs; top original tokens {'وانتم': 43, 'كانت': 27, 'وانت': 12, 'فانتقمنا': 4, 'كانتا': 3, 'فانتشروا': 2, 'لانت': 2, 'فانت': 2}; labels {'single-letter-token': 107, 'uthmani-spelling': 2}
  - Filtered hits (first 10 by surah:ayah): 2:32, 2:35, 2:85, 2:127, 2:128, 2:129, 2:145, 2:192, 2:193, 2:286
| سم | 409 | 400 | 400 | YES | no | PASS |
  - FP source بسم (1:1): in FTS raw=True, in GT=False, in filtered=False
  - Removed by filter: 9 ayahs; top original tokens {'بسم': 3, 'لسميع': 2, 'بسمعهم': 1, 'وسمعهم': 1, 'وسمعنا': 1}; labels {'single-letter-token': 8, 'uthmani-spelling': 1}
  - Filtered hits (first 10 by surah:ayah): 2:7, 2:19, 2:22, 2:29, 2:33, 2:59, 2:93, 2:107, 2:116, 2:117
| تابا | 13 | 1 | 1 | YES | no | PASS |
  - FP source كتابا (4:103): in FTS raw=True, in GT=False, in filtered=False
  - Removed by filter: 12 ayahs; top original tokens {'كتابا': 12}; labels {'single-letter-token': 12}
  - Filtered hits (first 10 by surah:ayah): 4:16

## 3. Extra probes — Quran scope (scoped raw | GT | filtered)

| Query | Scoped raw | GT | Filtered | Known refs present? | Verdict |
|---|---|---|---|---|---|
| الصلاة | 63 | 63 | 63 | yes | PASS |
| صلاة | 63 | 63 | 63 | yes | PASS |
| مؤمنون | 34 | 34 | 34 | yes | PASS |
| بالغيب | 48 | 48 | 48 | yes | PASS |
| بصلاة | 0 | 0 | 0 | yes | PASS (Quran 0, as expected) |
  - Removed by filter: 0 ayahs; top original tokens {}; tafsir-scoped raw for comparison: 3
| بصابرين | 15 | 0 | 0 | NO ['2:155'] | FAIL missing=[] removed=15 |
  - Removed by filter: 15 ayahs; top original tokens {'الصابرين': 10, 'والصابرين': 4, 'للصابرين': 1}; tafsir-scoped raw for comparison: 24
| كانت | 39 | 30 | 30 | yes | FAIL missing=[] removed=9 |
  - Removed by filter: 9 ayahs; top original tokens {'فكانت': 5, 'وكانت': 4}; tafsir-scoped raw for comparison: 425
| الذين يؤمنون | 42 | 41 | 41 | yes | FAIL missing=[] removed=1 |
  - Removed by filter: 1 ayahs; top original tokens {'ويؤمنون': 1}; tafsir-scoped raw for comparison: 116
| بالصلاة والزكاة | 26 | 26 | 26 | yes | PASS |
| مؤمنين | 137 | 131 | 131 | yes | FAIL missing=[] removed=6 |
  - Removed by filter: 6 ayahs; top original tokens {'بمؤمنين': 6}; tafsir-scoped raw for comparison: 823
| للمتقين | 43 | 43 | 43 | yes | PASS |

## 4. Regression — common queries (OLD index)

Baselines: (A) unscoped old+new from Phase 1 §6 (norm+tafsir together);
(B) scoped {norm} raw (this is what v2 starts from — the (A)→(B) drop
is the INTENDED scoping effect: tafsir-only matches leave Quran search).
The filter loss is (B) → filtered; any loss there is a v2 regression.

| Query | (A) Unscoped old+new | (B) Scoped raw | GT | Filtered | Filter loss (B−filtered) | Verdict |
|---|---|---|---|---|---|---|
| الرحمن | 249 | 58 | 2 | 2 | 56 | FAIL |
  - Lost 56 ayahs, e.g. 1:1, 1:3, 2:163, 13:30, 17:110, 19:18, 19:26, 19:44; top rejected original tokens {}; labels {'uthmani-spelling': 56}
| الجنة | 556 | 75 | 73 | 73 | 2 | FAIL |
  - Lost 2 ayahs, e.g. 3:133, 57:21; top rejected original tokens {'وجنه': 2}; labels {'single-letter-token': 2}
| موسى | 452 | 131 | 101 | 101 | 30 | FAIL |
  - Lost 30 ayahs, e.g. 2:55, 2:61, 5:22, 5:24, 6:84, 7:115, 7:131, 7:134; top rejected original tokens {'وموسي': 5, 'لموسي': 1, 'بموسي': 1}; labels {'single-letter-token': 7, 'uthmani-spelling': 23}
| الصبر | 219 | 36 | 32 | 32 | 4 | FAIL |
  - Lost 4 ayahs, e.g. 6:34, 12:18, 12:83, 16:110; top rejected original tokens {'فصبر': 2, 'وصبروا': 1, 'فصبروا': 1}; labels {'single-letter-token': 4}
| الذين | 1916 | 927 | 927 | 927 | 0 | PASS |
| يوم | 1235 | 411 | 360 | 360 | 51 | FAIL |
  - Lost 51 ayahs, e.g. 2:85, 3:9, 3:25, 4:159, 6:22, 6:128, 9:25, 10:28; top rejected original tokens {'ويوم': 34, 'ليوم': 7, 'بيوم': 5, 'فيومئذ': 4, 'ويومئذ': 1}; labels {'single-letter-token': 51}
| قالوا | 621 | 315 | 236 | 236 | 79 | FAIL |
  - Lost 79 ayahs, e.g. 2:80, 2:88, 2:111, 2:116, 2:135, 2:285, 3:156, 3:173; top rejected original tokens {'وقالوا': 58, 'فقالوا': 18, 'لقالوا': 3}; labels {'single-letter-token': 79}
| ربنا | 171 | 98 | 93 | 93 | 5 | FAIL |
  - Lost 5 ayahs, e.g. 6:30, 20:73, 21:112, 46:34, 72:2; top rejected original tokens {'وربنا': 3, 'بربنا': 2}; labels {'single-letter-token': 5}
| الارض | 1058 | 444 | 441 | 441 | 3 | FAIL |
  - Lost 3 ayahs, e.g. 2:68, 11:44, 39:10; top rejected original tokens {'فارض': 1, 'وارض': 1}; labels {'single-letter-token': 2, 'uthmani-spelling': 1}
| كتاب | 604 | 231 | 223 | 223 | 8 | FAIL |
  - Lost 8 ayahs, e.g. 7:52, 27:1, 27:28, 28:49, 37:157, 41:41, 46:4, 52:2; top rejected original tokens {'بكتاب': 3, 'وكتاب': 2, 'لكتاب': 1, 'بكتابكم': 1, 'بكتابي': 1}; labels {'single-letter-token': 8}
| ايمان | 1186 | 74 | 69 | 69 | 5 | FAIL |
  - Lost 5 ayahs, e.g. 2:224, 3:77, 10:9, 52:21, 60:10; top rejected original tokens {'لايمانكم': 1, 'بايمانهن': 1, 'وايمانهم': 1, 'بايمان': 1, 'بايمانهم': 1}; labels {'single-letter-token': 5}
| الصلاه | 340 | 63 | 63 | 63 | 0 | PASS |

## 5. Tafsir search — scoped {tafsir} FTS + post-filter vs old LIKE

LIKE = literal port of `_searchTafsirSync` (LIKE on raw tafsir text);
LIKE-distinct = distinct ayahs (the raw row count is inflated: one row
per tafsir source). FTS = scoped `{tafsir}` query on the OLD index;
GT_tafsir = post-filter predicate on the joined normalized tafsir text.

| Query | LIKE rows | LIKE distinct ayahs | FTS scoped raw | GT_tafsir | FTS filtered | LIKE-only | FTS-only | Verdict |
|---|---|---|---|---|---|---|---|---|
| بالصلاة | 16 | 15 | 340 | 335 | 335 | 0 | 320 | PASS |
  - FTS filtered first 10: 2:3, 2:40, 2:43, 2:45, 2:46, 2:67, 2:79, 2:83, 2:110, 2:114
| الصابرين | 32 | 22 | 24 | 24 | 24 | 0 | 2 | PASS |
  - FTS filtered first 10: 2:153, 2:155, 2:156, 2:157, 2:177, 2:214, 2:246, 2:249, 3:17, 3:142
| انت | 953 | 851 | 1329 | 726 | 726 | 504 | 379 | PASS |
  - FTS filtered first 10: 2:2, 2:17, 2:18, 2:22, 2:23, 2:28, 2:29, 2:32, 2:35, 2:36
| زكاة | 106 | 87 | 97 | 92 | 92 | 9 | 14 | PASS |
  - FTS filtered first 10: 2:3, 2:40, 2:43, 2:83, 2:110, 2:148, 2:177, 2:189, 2:254, 2:267
| سم | 2233 | 1610 | 1216 | 1078 | 1078 | 603 | 71 | PASS |
  - FTS filtered first 10: 2:4, 2:6, 2:7, 2:18, 2:19, 2:20, 2:22, 2:29, 2:32, 2:33
| الغيب | 120 | 96 | 140 | 137 | 137 | 0 | 41 | PASS |
  - FTS filtered first 10: 2:3, 2:23, 2:33, 2:83, 2:102, 2:137, 2:142, 2:196, 3:44, 3:179
| زكاه | 5 | 5 | 97 | 92 | 92 | 5 | 92 | PASS |
  - FTS filtered first 10: 2:3, 2:40, 2:43, 2:83, 2:110, 2:148, 2:177, 2:189, 2:254, 2:267
| الصلاه | 0 | 0 | 340 | 335 | 335 | 0 | 335 | PASS |
  - FTS filtered first 10: 2:3, 2:40, 2:43, 2:45, 2:46, 2:67, 2:79, 2:83, 2:110, 2:114
| بصلاة | 1 | 1 | 3 | 3 | 3 | 0 | 2 | PASS |
  - FTS filtered first 10: 9:107, 20:2, 48:9
| بصابرين | 0 | 0 | 24 | 0 | 0 | 0 | 0 | PASS |
  - FTS filtered first 10: 

Ground-truth scoping note (Phase 1 §5): 2:43 tafsir mentions صلاة in: ['muyassar', 'saadi']

## 6. Missing audit — every query: GT ayahs the scoped FTS missed

- None: for every matrix query the scoped FTS is a superset of GT.

## 7. Timings — scoped FTS raw (5 runs each, after 1 warm-up)

| Query | Scoped FTS mean/max (ms) | GT full-scan (ms, once) |
|---|---|---|
| بالصلاة | 0.65 / 1.68 | 65.28 |
| والمؤمنين | 0.68 / 0.80 | 64.09 |
| فالغيب | 0.31 / 0.36 | 62.95 |
| للصابرين | 0.17 / 0.21 | 64.40 |
| انت | 1.03 / 1.16 | 63.42 |
| سم | 1.81 / 2.22 | 61.77 |
| تابا | 0.21 / 0.41 | 64.19 |
| الرحمن | 0.62 / 0.84 | — |
| الجنة | 0.49 / 0.73 | — |
| موسى | 0.56 / 0.80 | — |
| الصبر | 0.32 / 0.52 | — |
| الذين | 3.68 / 5.11 | — |
| يوم | 3.07 / 8.62 | — |
| قالوا | 1.84 / 4.93 | — |
| ربنا | 1.21 / 4.38 | — |
| الارض | 2.97 / 8.27 | — |
| كتاب | 1.06 / 1.31 | — |
| ايمان | 1.82 / 7.05 | — |
| الصلاه | 0.39 / 0.58 | — |
| tafsir:بالصلاة | 12.15 / 55.27 | — |
| tafsir:الصابرين | 2.51 / 11.62 | — |
| tafsir:انت | 16.38 / 42.12 | — |
| tafsir:زكاة | 0.61 / 1.22 | — |
| tafsir:سم | 7.14 / 15.19 | — |
| tafsir:الغيب | 2.07 / 7.36 | — |
| tafsir:زكاه | 0.60 / 1.23 | — |
| tafsir:الصلاه | 13.07 / 59.91 | — |
| tafsir:بصلاة | 1.60 / 7.30 | — |
| tafsir:بصابرين | 2.61 / 11.74 | — |

Note: the GT full-scan cost above is the cost of filtering ALL 6236
ayahs in Python. The Dart post-filter only runs over FTS candidates
(tens to ~2000 rows), so its on-device cost is a fraction of this.

## 8. Proposed Dart code — post-filter + scoping

Full file: `dart_proposal.dart` (same text). Status: **«لم يُختبر
بعد» على جهاز حقيقي — NOT TESTED on a real device; Python-validated
only (this report + the repair probe). The recommended token source
is the FTS column with reconstruction; the Uthmani-text variant was
tested in Python and REJECTED (L3: الرحمن 58 -> 2) — do not use it.

```dart
// ─────────────────────────────────────────────────────────────────────
// PROPOSED Dart — Tilawa FTS v2 (OLD index + new query + scoping +
// post-filter).  «لم يُختبر بعد» على جهاز حقيقي — NOT TESTED on a real
// device. Python-validated only:
//   ~/workspace/tilawa/phase1/fts2/fts_v2_test.py  (specified filter)
//   ~/workspace/tilawa/phase1/fts2/repair_probe.py (this token source)
//
// What it does (mirrors the tested Python literally):
//   (a) OLD index, no rebuild. (b) Phase 0 query variants.
//   (c) Quran search matches the {norm} column ONLY; tafsir search the
//       {tafsir} column ONLY. (d) Post-filter: a candidate is valid iff
//       for EVERY query term some ORIGINAL token of the ayah has
//       safeStem(token).startsWith(safeStem(term)), where safeStem strips
//       ONLY وال/فال/بال/لل/كال and «ال» — NO single-letter stripping.
//
// Why the token source is the FTS column, NOT normalizeAr(a.text):
//   The ayah text the app holds is UTHMANI; the index was built from
//   SIMPLE-clean text, and norm() does NOT reconcile them:
//   الرحمٰن -> "الرحمان" vs index "الرحمن"; ذٰلك -> "ذالك" vs "ذلك";
//   يَٰمُوسَىٰ -> "ياموسي" vs index "يا"+"موسي". Measured on the full DB
//   (specified filter on Uthmani text): الرحمن 58 -> 2, ذلك 416 -> 0,
//   يا ايها 144 -> 1. The FTS-column reconstruction below fixes that
//   (الرحمن 58, ذلك 312, يا ايها 143) — see repair_probe.py §5.
//   Do NOT "simplify" this back to normalizeAr(a.text).
//
// What v2 still costs (measured, full DB — this is why the verdict is
// NOT READY, see FTS_V2_RESULTS.md):
//   L1 — the safe rule cannot tell a junk single-letter strip
//   (كانت -> انت, بسم -> سم, كتابا -> تابا) from a real single-letter-
//   prefixed form (لموسى, ويوم, وقالوا, فقالوا, وانتم, بمؤمنين, ...).
//   Killing the FP kills those too: يوم 411 -> 360, قالوا 315 -> 236,
//   موسى 131 -> 124, انت loses وانتم 42 + وانت 12 (while killing
//   كانت 28 + كانتا 3), سم loses 5 (while killing بسم 3).
//   L2 — a query term carrying its own single-letter prefix is never
//   stripped by the safe rule: بصابرين 15 -> 0 (Quran) and 24 -> 0
//   (tafsir); بصلاة stays 0 in Quran (correct) but 3 in tafsir.
//   L3 — fixed by this token source (see above).
//
// Reconstruction edge cases (verified in repair_probe.py §0):
//   Re-running the old search_norm on the reconstructed originals
//   reproduces the stored column exactly for 6235/6236 ayahs (norm) and
//   6231/6236 (tafsir). Known failures, where a stripped token itself
//   strips to the next original word (ولكنا -> لكنا -> كنا):
//   norm: 28:45.  tafsir: 3:59, 7:21, 9:95, 28:45, 34:27.
//   No matrix query was affected (missing = 0 everywhere).
//
// Performance: candidates are fetched WITHOUT a LIMIT before filtering
// (the current LIMIT 50 would discard valid hits: rank is computed
// before the filter). Worst matrix case is الذين (~927 Quran rows) and
// tafsir انت (~1329 rows); filtering is plain string work on rows the
// query already returned. The 50 / 30 caps are applied AFTER filtering.
// ─────────────────────────────────────────────────────────────────────

/// Safe stem: strips ONLY the compound prefixes وال/فال/بال/لل/كال and
/// «ال» (same length guards as the old stripper's compound/ال branches).
/// No single-letter stripping — that is the whole point of the filter.
String _safeStem(String w) {
  for (final p in ['وال', 'فال', 'بال', 'لل', 'كال']) {
    if (w.startsWith(p) && w.length - p.length >= 2) {
      return w.substring(p.length);
    }
  }
  if (w.startsWith('ال') && w.length - 2 >= 3) {
    return w.substring(2);
  }
  return w;
}

/// Literal port of tools/build_db.py _strip_prefix (UNRESTRICTED).
/// Used ONLY to recognise stripped copies inside an FTS column value —
/// never to validate a hit.
String? _stripPrefixOld(String w) {
  for (final p in ['وال', 'فال', 'بال', 'لل', 'كال']) {
    if (w.startsWith(p) && w.length - p.length >= 2) {
      return w.substring(p.length);
    }
  }
  if (w.startsWith('ال') && w.length - 2 >= 3) {
    return w.substring(2);
  }
  for (final p in ['و', 'ف', 'ب', 'ل', 'ك']) {
    if (w.startsWith(p) && w.length - 1 >= 2) {
      return w.substring(1);
    }
  }
  return null;
}

/// Original tokens of one FTS column value. search_norm() always emits
/// each original word immediately followed by its stripped copy, so a
/// column token is a stripped copy iff it equals
/// _stripPrefixOld(previous column token). Mirrors repair_probe.py
/// reconstruct_originals() exactly (including its known edge cases).
List<String> _reconstructOriginals(String column) {
  final toks = column.split(' ').where((t) => t.isNotEmpty).toList();
  final orig = <String>[];
  for (var i = 0; i < toks.length; i++) {
    if (i > 0 && _stripPrefixOld(toks[i - 1]) == toks[i]) {
      continue; // stripped copy of the previous original
    }
    orig.add(toks[i]);
  }
  return orig;
}

/// Post-filter predicate (mirrors fts_v2_test.py valid_tokens):
/// for EVERY query stem, some original token's safe stem must start
/// with it. Prefix matching is by design (انت -> انتقام, سم -> سميع).
bool _postFilterValid(List<String> originalTokens, List<String> stems) {
  for (final s in stems) {
    if (s.isEmpty) return false;
    var ok = false;
    for (final w in originalTokens) {
      if (_safeStem(w).startsWith(s)) {
        ok = true;
        break;
      }
    }
    if (!ok) return false;
  }
  return true;
}

// --- Query side: Phase 0 term variants, unchanged (ported literally
// from phase0/fts_test.py term_variants_new / search_expr_new). ---

String? _stripCompound(String t) {
  for (final p in ['وال', 'فال', 'بال', 'لل', 'كال']) {
    if (t.startsWith(p) && t.length - p.length >= 2) {
      return t.substring(p.length);
    }
  }
  return null;
}

String? _stripAl(String t) {
  if (t.startsWith('ال') && t.length - 2 >= 3) {
    return t.substring(2);
  }
  return null;
}

String? _stripSingle(String t) {
  for (final p in ['و', 'ف', 'ب', 'ل', 'ك']) {
    if (t.startsWith(p)) {
      final rest = t.substring(1);
      if (rest.length >= 2 &&
          ((rest.startsWith('ال') && rest.length >= 3) ||
              rest.length >= 5)) {
        return rest;
      }
    }
  }
  return null;
}

/// Per-term variants (audit §3a) + preserved bare-term «ال»+t.
Set<String> _termVariantsNew(String t) {
  final variants = <String>{t};
  var strippedAny = false;
  for (final f in [_stripCompound, _stripAl, _stripSingle]) {
    final v = f(t);
    if (v != null && v != t) {
      variants.add(v);
      strippedAny = true;
    }
  }
  if (!strippedAny && !t.startsWith('ال')) {
    variants.add('ال$t');
  }
  return variants;
}

List<String> _queryStems(String normed) =>
    normed.split(' ').where((t) => t.isNotEmpty).map(_safeStem).toList();

/// Scoped MATCH expression: every term ORs its variants on ONE column.
/// Terms are ANDed (FTS5 rejects implicit AND between groups).
String _scopedExpr(String normed, String column) {
  final groups = <String>[];
  for (final t in normed.split(' ')) {
    if (t.isEmpty) continue;
    final vs = _termVariantsNew(t).toList()..sort();
    groups.add('(${vs.map((v) => '{$column} : "$v"*').join(' OR ')})');
  }
  return groups.join(' AND ');
}

/// Quran search v2: scoped to {norm}, post-filtered on reconstructed
/// originals, capped at 50 AFTER filtering. Replaces _searchSync's
/// unscoped MATCH + LIMIT 50 for the Quran path. (The "2:255" direct-ref
/// branch of _searchSync is unchanged and stays before this.)
List<Ayah> _searchQuranV2(String p, String q) {
  final db = sqlite3.open(p, mode: OpenMode.readOnly);
  try {
    final n = normalizeAr(q);
    if (n.isEmpty) return [];
    final expr = _scopedExpr(n, 'norm');
    final stems = _queryStems(n);
    // No LIMIT here: rank is computed before the filter, so limiting
    // first could discard valid hits.
    final rs = db.select(
        'SELECT $_cols, ayahs_fts.norm AS fnorm FROM ayahs_fts '
        'JOIN ayahs a ON a.id=ayahs_fts.rowid $_join '
        'WHERE ayahs_fts MATCH ? ORDER BY rank',
        [expr]);
    final out = <Ayah>[];
    for (final r in rs) {
      if (out.length >= 50) break;
      final originals = _reconstructOriginals(r['fnorm'] as String);
      if (_postFilterValid(originals, stems)) {
        out.add(_a(r));
      }
    }
    return out;
  } finally {
    db.dispose();
  }
}

/// Tafsir search v2: scoped to {tafsir}, post-filtered on reconstructed
/// originals of the tafsir column, capped at 30 hits AFTER filtering.
/// Returns one TafsirHit per (ayah, source) with the stored snippet,
/// as _searchTafsirSync does today (LIKE on raw text is replaced by
/// this FTS + post-filter path).
List<TafsirHit> _searchTafsirV2(String p, String q) {
  final db = sqlite3.open(p, mode: OpenMode.readOnly);
  try {
    final n = normalizeAr(q);
    if (n.isEmpty) return [];
    final expr = _scopedExpr(n, 'tafsir');
    final stems = _queryStems(n);
    final rs = db.select(
        'SELECT a.id AS id, ayahs_fts.tafsir AS ftafsir FROM ayahs_fts '
        'JOIN ayahs a ON a.id=ayahs_fts.rowid '
        'WHERE ayahs_fts MATCH ? ORDER BY rank',
        [expr]);
    final names = {for (final (id, name) in offlineTafsirs) id: name};
    final out = <TafsirHit>[];
    for (final r in rs) {
      if (out.length >= 30) break;
      final originals = _reconstructOriginals(r['ftafsir'] as String);
      if (!_postFilterValid(originals, stems)) continue;
      final gid = r['id'] as int;
      final arows = db.select(
          'SELECT $_cols FROM ayahs a $_join WHERE a.id=?', [gid]);
      if (arows.isEmpty) continue;
      final ayah = _a(arows.first);
      final rows = db.select(
          'SELECT source, text FROM tafsir WHERE surah=? AND ayah=?',
          [ayah.surah, ayah.ayah]);
      for (final t in rows) {
        if (out.length >= 30) break;
        final text = t['text'] as String;
        out.add(TafsirHit(
          ayah,
          t['source'] as String,
          names[t['source'] as String] ?? (t['source'] as String),
          (text.length > 200 ? text.substring(0, 200) : text).trim(),
        ));
      }
    }
    return out;
  } finally {
    db.dispose();
  }
}
```

## Verdict

**NOT READY — failing checks: والمؤمنين, بصابرين, كانت, الذين يؤمنون, مؤمنين, common:الرحمن, common:الجنة, common:موسى, common:الصبر, common:يوم, common:قالوا, common:ربنا, common:الارض, common:كتاب, common:ايمان**

Verdict criteria (strict, as the task asks: full recall, no
regression, no كانت/بسم/كتابا false positives): a query passes only
if missing is empty, filtered == GT, known refs are present, AND
the filter removes nothing — except for the three FP queries, where
removals are the point and the criterion is FP-source absent +
filtered == GT. "PASS" in §1–§3 therefore means full recall; any
removal there is a counted loss.

What v2 proves:
- The OLD index + new query + `{norm}` scoping gives the exact
  Quran-only ground truth for 3 of the 4 required queries with NO
  rebuild and NO index change: بالصلاة 63, فالغيب 48, للصابرين 15.
  (والمؤمنين is 137 -> 131: 6 بمؤمنين ayahs lost — see L1.)
- Scoping alone fixes the بصلاة Quran result (0) and separates the
  tafsir flood (e.g. بالصلاة tafsir-scoped 340) from Quran search.
- The post-filter kills every كانت/بسم/كتابا false positive:
  4:103 absent from انت and تابا results, 1:1 absent from سم.
What v2 costs — three loss mechanisms, measured above:
- L1 (intrinsic to the safe-stem rule): it cannot distinguish a junk
  single-letter strip (كانت -> انت, بسم -> سم, كتابا -> تابا) from a
  real single-letter-prefixed form. Same mechanism, so killing the
  FP kills the recall: يوم 411 -> 360 (ويوم 34, ليوم 7, بيوم 5),
  قالوا 315 -> 236 (وقالوا 58, فقالوا 18), موسى 131 -> 101,
  والمؤمنين/مؤمنين 137 -> 131 (بمؤمنين 6), كانت 39 -> 30
  (فكانت 5, وكانت 4), الذين يؤمنون 42 -> 41 (ويؤمنون, 40:7).
  Collateral inside the FP queries themselves: انت removes 109
  (junk كانت 27 + كانتا 3, but also real وانتم 43, وانت 12,
  لانت/فانت, plus prefix extensions فانتقمنا/فانتشروا/فانتظروا);
  سم removes 9 (junk بسم 3, but real لسميع 2, بسمعهم/وسمعنا/
  وسمعهم); تابا removes 12, all كتابا (clean kill).
- L2 (query-side single-letter prefix, never stripped by the safe
  rule): بصابرين 15 -> 0 (Quran) and 24 -> 0 (tafsir) — the Phase 0
  rule (b) kept it via the length>=5 guard; v2 loses it entirely.
- L3 (token source: Uthmani text vs simple-clean index): the
  specified filter reads norm(ayahs.text) and collapses on dagger
  alef / hamza / joined يا — الرحمن 58 -> 2, ذلك 416 -> 0,
  يا ايها 144 -> 1, يا موسى 37 -> 14 (repair probe §5). L3 is the
  ONLY mechanism the repair probe fixes: with FTS-column
  reconstructed originals, الرحمن 58, ذلك 312 (104 removed:
  كذلك 84 — a distinct word, arguably a correct kill like كانت —
  plus real losses وذلك 12 / فذلك 3 / بذلك 3), يا ايها 143,
  موسى losses shrink 30 -> 7 (وموسي 5, بموسي 1, لموسي 1) and
  الارض 3 -> 2 (فارض junk kill kept, وارض lost). L1+L2 remain in
  full: probe still fails بصابرين + يوم 51 + قالوا 79 + the rest
  (see FTS_V2_REPAIR_PROBE.md). No token-source change can fix
  L1/L2; they need a different rule (e.g. a wordlist/lexicon check),
  which was NOT tested here.
Caveats that remain (not tested here):
- Dart execution: the Dart in §8 is a hand-written equivalent of the
  tested Python — not compiled or run (no Flutter SDK here).
- In-app test: NOT TESTED on a real device — the app must still be
  tested on a real device, including airplane mode.
- No DB migration is needed for v2 (old index reused as-is); the
  change is query-side + post-filter only.
- Prefix matching is by design: a query matches any longer token
  starting with its stem (انت -> انتقام, سم -> سميع/سماوات).

Files: `quran_rebuilt.db` (old index, copied from phase1/fts/ —
byte-identical, SHA-256 verified), `fts_v2_test.py`, this report,
`dart_proposal.dart` (proposed Dart code, §8),
`repair_probe.py` + `FTS_V2_REPAIR_PROBE.md` (L3 repair probe).
Originals untouched: `tools/build_db.py`, `lib/db.dart`,
`phase1/fts/*` (no changes).
