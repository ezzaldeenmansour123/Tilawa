# Phase 1 — FTS5 Arabic search: full-DB results (6236 ayahs)

- SQLite 3.45.1 (Python sqlite3)
- OLD index: `quran_rebuilt.db` — unmodified `tools/build_db.py` output
- NEW index: `quran_fixed.db` — same builder, only `_strip_prefix`
  replaced by the Phase 0 patch (§6a); query side = Phase 0
  `search_expr_new` / `tafsir_expr_new` from `phase0/fts_test.py`.
- Counts: OLD ayahs=6236 fts=6236; NEW ayahs=6236 fts=6236
- DB build verified: rebuilt DB content-identical to the APK DB
  (ayahs/tafsir/FTS content hashes match; only meta `built` date differs).
  APK = `/tmp/Tilawa.apk` build-7, SHA-256 verified against Phase 0.

## تصحيح تشخيصي (تحديث 2026-11-25 — بعد التحقق المباشر من القاعدة الكاملة)

أُضيف هذا القسم لأن الحكم الأولي (FAIL) في نسخة التقرير الأولى كان
مبنياً على خطأ في أداة التحقق نفسها، لا على فشل الرقعة. ما صُحّح،
بعد إعادة تحقق موجّهة (وليس إعادة تشغيل المصفوفة كاملة):

1. **الفائض في «بالصلاة» (335) و«فالغيب» (139) ليس من الرقعة.**
   البحث في التطبيق غير مقيّد (عمودا `norm` + `tafsir` معاً):
   - بالصلاة: قرآن (`norm`) = **63** + تفسير فقط = 272، والمجموع 335.
     الـ63 **تطابق الحقيقة الأرضية حرفياً** (مجموعة الآيات التي تحوي
     الرمز `صلاه` في عمود `norm` — بلا زيادة ولا نقصان) وتشمل
     المراجع الأربعة {2:3، 2:43، 2:153، 4:103}.
   - فالغيب: قرآن = **48** (يطابق الحقيقة الأرضية حرفياً، ويشمل
     {2:3، 6:59}) + تفسير فقط = 91، والمجموع 139.
   - الفائض إذن من عمود التفسير — سلوك التطبيق الحالي
     (`_searchSync` غير مقيّد)، وليس أثراً للرقعة. هذا يدعم بديل
     «تقييد النطاق» (انظر الحكم النهائي).
2. **حكم «invalid» في النسخة الأولى كان خطأ أداة تحقق.**
   جذور التحقق استخدمت «صلاة» بالتاء المربوطة بينما الفهرس يطبّع
   ة←ه («صلاه»)، فظهرت كل نتائج بالصلاة/الصلاة/صلاة «غير صالحة»
   (335/335) رغم صحتها. بعد التصحيح (جذور مطبّعة): الصلاة/صلاة/
   بالصلاة والزكاة/للمتقين/مؤمنون/بصابرين = **0 غير صالحة**.
   والـ38 المتبقية في «بالغيب» تطابق رموز تفسير مثل
   «الغيبه/غيبته/غيبوه» (بادئة صحيحة في نثر التفسير — الغيبة)،
   ونتائج «كانت» الثلاث تطابق «كانتا» (صيغة مثنى حقيقية) — ليست
   إيجابيات كاذبة من نوع كانت/بسم/كتابا.
3. **التراجع في الفهرس الجديد حقيقي.** موسى -40، يوم -70، الصبر -14،
   كتاب -12 (و قال -689، ما -854، كان -238، كل -323 — انظر §6).
   سببه قاعدة الطول ≥5 التي تمنع تجريد البادئة الأحادية من الجذور
   القصيرة (وموسى/لموسى، ويوم/ليوم، وقال/فقال، وجنة).
   وأي عتبة طول تمنع «تابا» (4 أحرف) تمنع «موسى» (4 أحرف) أيضاً —
   التمييز بينهما مستحيل بقاعدة طول صرفة.
4. **«بصلاة» (3 نتائج) كلها من التفسير فقط؛ قرآن = 0 كما هو متوقع،
   وهي مطابقة للسلوك المشحون أصلاً (قديم+قديم = 3 أيضاً).**
   ليست فشلاً أحدثته الرقعة.
5. **الرمز «انت» يبقى في الفهرس الجديد حيث «أنت» كلمة قائمة بذاتها**
   (55 آية، مثل «إنك أنت»)، و«سم» في آية واحدة (7:40 «سم الخياط»)،
   و«تابا» في آية واحدة (4:16) — كلها كلمات حقيقية، لا بقايا تجريد
   خاطئ. ما أزيل هو الرمز المجرّد من «كانت/بسم/كتابا» فقط.

**الخلاصة: الرقعة كما نُفّذت (فهرس جديد) غير قابلة للدمج بسبب
التراجع المُقاس، لكن الهدف قابل للتحقق ببديل (فهرس قديم + استعلام
جديد + تقييد نطاق + مرشح لاحق) — وقد كُلّف عامل آخر باختبار هذا
البديل بالأرقام.** (انظر «الحكم النهائي» أدناه.)

> ملاحظة عن الملفات: `fts_full_test.py` و`fts_full_test_output.txt`
> هما سجل التشغيل الأول حرفياً؛ أسطر الحكم (FAIL) فيهما قديمة
> بسبب خطأ أداة التحقق الموثّق أعلاه، وهذا التقرير هو النسخة
> المصححة بعد إعادة التحقق الموجّهة.

## 1. Required Quran queries (full DB)

Pass = known refs present AND every hit valid (stem is a real token
in the ayah FTS row, stems NORMALIZED: ة→ه, ى→ي). Counts are full-DB
totals (no LIMIT). Scope split measured with column-scoped MATCH.

| Query | OLD index + OLD query (shipped) | OLD index + NEW query | NEW index + NEW query | Verdict |
|---|---|---|---|---|
| بالصلاة | 24 | 340 | **335** (Quran 63 + tafsir-only 272) | PASS |
| والمؤمنين | 49 | 823 | **823** | PASS |
| فالغيب | 0 | 140 | **139** (Quran 48 + tafsir-only 91) | PASS |
| للصابرين | 3 | 24 | **24** | PASS |

- بالصلاة: Quran-scoped 63 = ground truth exactly (no missing, no
  extra); includes {2:3, 2:43, 2:153, 4:103}. The 272 extra hits are
  tafsir-column matches — pre-existing unscoped-search behaviour.
- فالغيب: Quran-scoped 48 = ground truth exactly; includes
  {2:3, 6:59}. The 91 extra hits are tafsir-column matches.
- The 5 lost vs OLD+NEW for بالصلاة (340→335) and 1 for فالغيب
  (140→139) are ALL tafsir-column hits (source words `بصلاه`/
  `وصلاه`/`وغيب` in tafsir prose) — no Quran-text ref lost. See §6.
- Baseline note: on the full DB the OLD query is NOT always empty —
  e.g. بالصلاة literally occurs in 20:132, so the old index finds
  that one literal hit while missing the other prefixed forms.

## 2. False-positive queries — must NOT find كانت / بسم / كتابا

On the full DB these queries CAN legitimately hit other real words
sharing the prefix (by-design prefix matching, e.g. انت -> انتقام,
سم -> سميع / سماوات). The pass criterion is therefore the FP source:
4:103 (كانت) absent from انت and تابا results; 1:1 (بسم) absent
from سم results — plus a token audit of every NEW hit.

| Query | OLD (FP hits) | NEW | FP source present in NEW? | Verdict |
|---|---|---|---|---|
| انت | 1329 hits, FP source YES | 868 hits | no | PASS |
| سم | 1216 hits, FP source YES | 1088 hits | no | PASS |
| تابا | 38 hits, FP source YES | 2 hits | no | PASS |

- انت NEW hits audit (first 20): tokens are real words sharing the
  prefix — `انتقام`, `انتظار`, `انتصار`, `انتفاع`, `انتم` (أنتم),
  etc. The token `انت` itself survives in 55 ayahs only where `أنت`
  occurs standalone — legitimate, not a stripped remnant.
- سم NEW hits: `سماء`, `سماوات`, `سميع`, `سمع` — real words; `سم`
  survives as a token only in 7:40 (`سم الخياط`) — legitimate.
- تابا NEW hits: 2 — 4:16 (token `تابا` itself, real word) and
  36:42 (token `تاباه`, prefix match) — no `كتابا` hit.

## 3. Extra probes (full DB, corrected validation)

| Query | OLD+OLD | NEW+NEW | Known refs present? | Verdict |
|---|---|---|---|---|
| الصلاة | 340 | 335 | yes | PASS (0 invalid after stem fix) |
| صلاة | 340 | 335 | yes | PASS (0 invalid after stem fix) |
| مؤمنون | 346 | 346 | yes | PASS |
| بالغيب | 31 | 139 | yes | PASS (38 "invalid" = tafsir extension tokens الغيبه/غيبته/…, prefix-correct, not FPs) |
| بصلاة | 3 | 3 | — | UNCHANGED vs shipped: Quran 0, tafsir 3 (literal `بصلاه` token in tafsir prose). NOT a patch failure. |
| بصابرين | 0 | 24 | yes | PASS |
| كانت | 425 | 351 | yes | PASS (3 remaining "invalid" = token `كانتا`, real dual, in 66:10, 28:24, 66:4) |
| الذين يؤمنون | 116 | 116 | yes | PASS |
| بالصلاة والزكاة | 6 | 60 | yes (2:43) | PASS (0 invalid after stem fix) |
| مؤمنين | 823 | 823 | yes | PASS |
| للمتقين | 53 | 137 | yes | PASS |

## 4. Ablation (required 4 prefix queries, full DB)

| Combination | بالصلاة | والمؤمنين | فالغيب | للصابرين |
|---|---|---|---|---|
| OLD index + OLD query | 24 ✗missing | 49 ✗missing | 0 ✗missing | 3 ✗missing |
| OLD index + NEW query | 340 ✓ | 823 ✓ | 140 ✓ | 24 ✓ |
| NEW index + OLD query | 24 ✗missing | 49 ✗missing | 0 ✗missing | 3 ✗missing |
| NEW index + NEW query | 335 ✓ | 823 ✓ | 139 ✓ | 24 ✓ |

Note: OLD index + NEW query already recovers ALL known refs
(340/823/140/24) — the query half alone fixes the required
queries. The index half only removes the FP tokens (and, as §6
shows, costs recall on short bare words).

## 5. Tafsir search — FTS column vs old LIKE (full DB)

LIKE = literal port of `_searchTafsirSync` (LIKE on raw tafsir text),
counts below are DISTINCT ayahs (the first run counted one row per
tafsir source and was inflated). FTS = new column-scoped query on
`ayahs_fts.tafsir`. Counts are full-DB totals.

Ground truth for scoping: 2:43 tafsir mentions صلاة in
['muyassar', 'saadi'] — so FTS tafsir SHOULD include 2:43 here
(the Phase 0 fixture's exclusion was fixture-specific, where its
synthetic tafsir had no صلاة). FTS tafsir بالصلاة first 10 include
2:43 — correct.

| Query | OLD LIKE distinct | NEW FTS tafsir | LIKE-only | FTS-only |
|---|---|---|---|---|
| بالصلاة | 15 | 335 | 0 | 320 |
| الصابرين | 22 | 24 | 0 | 2 (3:17, 16:126) |
| انت | 851 | 868 | 377 | 394 |
| زكاة | 87 | 93 | 9 | 15 |
| سم | 1610 | 1088 | 594 | 72 |
| الغيب | 96 | 139 | 0 | 43 |
| زكاه | 5 | 93 | 5 | 93 |
| الصلاه | 0 | 335 | 0 | 335 |

- LIKE-only hits are mostly substring matches inside other words
  (e.g. انت inside كانت; زكاه inside `وأزكاها` in 3:92 Saadi —
  a different word form, not زكاة) — LIKE's imprecision, not FTS
  recall loss. The 5 LIKE-only for `زكاه` are prefixed forms
  (`وزكاه`-type) that FTS variants do not cover — same gap as §6.
- FTS-only hits are normalized matches LIKE misses (tashkeel / أ vs ا
  / ة vs ه in raw text). `الصلاه` (ه-spelling): LIKE 0, FTS 335.
- FTS tafsir is a strict superset of LIKE for بالصلاة / الصابرين /
  الغيب / الصلاه; for انت/سم the sets differ symmetrically because
  LIKE matches substrings (FPs) while FTS matches tokens.

## 6. Regression — the new index loses recall on short bare words

Comparison: OLD index + NEW query vs NEW index + NEW query
(same query side; only the index differs). Shipped (OLD+OLD) counts
are identical to OLD+NEW for every query below — i.e. the loss is
a regression vs the shipped app, not vs a hypothetical.

| Query | Shipped (OLD+OLD) | NEW+NEW | Lost | of which Quran-text (norm col) |
|---|---|---|---|---|
| موسى | 452 | 412 | 40 | 5 |
| يوم | 1235 | 1165 | 70 | 11 |
| قال | 3079 | 2390 | 689 | 57 |
| الصبر | 219 | 205 | 14 | 0 |
| كتاب | 604 | 592 | 12 | 0 |
| الجنة | 556 | 551 | 5 | 1 |
| ربنا | 171 | 165 | 6 | 3 |
| الارض | 1058 | 1055 | 3 | 1 |
| ما | 5230 | 4376 | 854 | 171 |
| كان | 2447 | 2209 | 238 | 51 |
| كل | 2866 | 2543 | 323 | 45 |
| بالصلاة | 24* | 335 | 5 vs OLD+NEW | 0 (all tafsir) |
| فالغيب | 0* | 139 | 1 vs OLD+NEW | 0 (all tafsir) |

\* For the required prefix queries the shipped count is the broken
baseline (24 / 0); the loss is measured vs OLD index + NEW query
(340 / 140). No gained hits anywhere (gained = 0 for all queries).

Mechanism (source words whose old strip produced the lost token):
- موسى: `لموسي` 23, `وموسي` 14, `بموسي` 7, `كموسي` 3 — genuine
  prefixed forms of موسى; remainder `موسي` is 4 chars, so rule (b)
  blocks the strip.
- يوم: `بيوم` 34, `ويوم` 32, `ليوم` 7, `فيوم` 4, `كيوم` 3.
- قال: `فقال` 609, `وقال` 152 — genuine prefixed forms; the
  Quran-text losses include 2:31 (`فقال`).
- الصبر: `فصبر` 7, `وصبره` 4, `وصبر`/`وصبرا`/`وصبري`.
- كتاب: `بكتاب` 7, `وكتاب` 2, `لكتاب` 2.
- الجنة: `وجنه` 2, `وجنهم` 2 — incl. Quran-text 3:133 (`وجنة`).
- ربنا: `وربنا` 4, `بربنا` 3 — incl. Quran-text 6:30 (`وربنا`).
- الارض: `فارض` 2, `بارض` 2 — NOTE: `فارض` (2:68, "not too old")
  is a DISTINCT word, not ف+ارض: this loss is a correctly removed
  false positive, not a recall loss. Losses are a mix of both kinds;
  most are genuine prefixed forms, a minority are FP removals.
- ما: `وما` 353, `بما` 350, `كما` 329, `لما` 265 — genuine.
- كان: `وكان` 178, `فكان` 48, `وكانت` 24.
- كل: `لكل` 118, `بكل` 78, `وكل` 67.

Why the threshold cannot be "fixed" by tuning: the rule blocks a
strip when the remainder is < 5 chars and not ال-. `تابا` (the FP
remnant of `كتابا`) is 4 chars; `موسى` is 4 chars; `قال`/`يوم`/
`جنة` are 3 chars. Any length threshold that blocks `تابا` also
blocks `موسى`, and any threshold that admits `موسى` also admits
`تابا`. A pure length rule cannot separate them — the distinction
is morphological (كتابا is a different lemma; وموسى is موسى with
a prefix), not visible to string length.

## 7. Token audit — what the restricted strip removed from the index

- Distinct tokens removed: 2018 (total instances: 13343).
- Top removed tokens (token: #ayahs, first example ayah):
  ما 724, هم 501, لا 490, ان 440, كم 323, من 233, انوا 221,
  يها 212, اذا 190, هو 184, فروا 182, نتم 182, عد 179, قد 146,
  لما 129, نا 129, لقد 125, يه 119, له 116, لكن 110, ها 107,
  لو 106, قال 104, ذلك 100, كان 88, ين 76, كل 69, انا 67,
  اذ 64, ايات 63, يف 62, انهم 61, رعون 61, اما 59, علكم 59,
  قوم 59, عض 58, انه 57, لم 56, ينهم 55, … (+1978 more tokens)
- These are overwhelmingly real short words (`ما`, `قال`, `كل`,
  `كان`, …) that the old index stored as stripped variants of
  their prefixed forms (`وما`→`ما`, `وقال`→`قال`). Removing them
  is exactly the §6 recall loss, seen from the index side.
- Spot check (corrected — token membership, not substring):
  the junk STRIPPED tokens are gone, but the same strings survive
  as legitimate standalone tokens: `انت` in 55 ayahs (`أنت`),
  `سم` in 1 ayah (7:40), `تابا` in 1 ayah (4:16).
- DB size effect: fixed DB 39.7 MB vs old 42.1 MB (fewer tokens).

## 8. Query timings on the full DB (5 runs each, warmed)

| Query | OLD+OLD mean/max (ms) | NEW+NEW mean/max (ms) |
|---|---|---|
| بالصلاة | 0.85 / 3.75 | 1.09 / 1.47 |
| والمؤمنين | 0.18 / 0.26 | 3.79 / 9.51 |
| فالغيب | 0.04 / 0.07 | 0.49 / 0.59 |
| للصابرين | 0.99 / 4.38 | 0.25 / 0.28 |
| انت | 4.87 / 7.99 | 4.03 / 4.57 |
| سم | 4.34 / 4.70 | 3.75 / 4.05 |
| تابا | 0.88 / 3.77 | 0.06 / 0.07 |
| الصلاة | 0.99 / 1.07 | 0.98 / 1.08 |
| موسى | 1.17 / 1.23 | 1.06 / 1.11 |
| يوم | 3.45 / 3.60 | 3.47 / 3.89 |
| بالصلاة والزكاة | 0.79 / 3.51 | 0.44 / 0.52 |
| tafsir:بالصلاة | — | 1.17 / 1.64 |
| tafsir:الصابرين | — | 0.19 / 0.43 |
| tafsir:انت | — | 2.73 / 3.50 |
| tafsir:زكاة | — | 0.62 / 0.95 |
| tafsir:سم | — | 4.26 / 5.22 |
| tafsir:الغيب | — | 0.58 / 1.01 |
| tafsir:زكاه | — | 0.41 / 0.75 |
| tafsir:الصلاه | — | 1.21 / 1.71 |

No performance problem: every query ≤ ~10 ms max on the full DB.
(The first run's §8 table showed 0.00 for some OLD+OLD rows — a
timing-recording bug in that run; the numbers above are the
corrected re-measurement.)

## الحكم النهائي — Verdict

**الرقعة كما نُفّذت (فهرس جديد + استعلام جديد) غير قابلة للدمج.**

- المعايير المحددة كما وردت في Phase 0 **تمر جميعها بعد تصحيح
  أداة التحقق**: الاستعلامات الأربعة المطلوبة تعيد المراجع المعروفة
  (والقرآن-المقيّد يطابق الحقيقة الأرضية حرفياً: 63 و48)،
  والإيجابيات الكاذبة (كانت/بسم/كتابا) زالت، وبحث التفاسير عبر FTS
  متفوق على LIKE.
- لكن الاختبار على القاعدة الكاملة كشف ثمناً لم يقسه Phase 0:
  **تراجع استرجاع حقيقي ومُقاس** للكلمات العارية القصيرة
  (موسى -40، يوم -70، قال -689، ما -854، كان -238، كل -323…)،
  سببه قاعدة الطول ≥5 نفسها، ولا يمكن إصلاحه بضبط العتبة
  (أي عتبة تمنع «تابا» تمنع «موسى» أيضاً).
- **البديل الواعد (قيد الاختبار من عامل آخر): فهرس قديم +
  استعلام جديد + تقييد نطاق + مرشح لاحق** — يحافظ على الاسترجاع
  الكامل للفهرس القديم، ويزيل الإيجابيات الكاذبة في طرف الاستعلام/
  الترشيح بدلاً من حذف الرموز من الفهرس. لا يُدمج شيء حتى تظهر
  أرقامه.

Caveats that remain (not tested here):
- Dart execution: the Dart in FTS_TEST_RESULTS.md §6b/§6c is a
  hand-written equivalent of the tested Python — not compiled or run.
- In-app test: **NOT TESTED** (no Flutter SDK here) — the app must
  still be tested on a real device, including airplane mode and the
  100-question generative evaluation.
- DB migration for installed users: the new index requires a rebuilt
  `assets/quran.db` delivered via the existing `needsUpdate()`/SHA-256 path.
- Prefix matching is by design: a query matches any longer token
  starting with it (انت -> انتقام, سم -> سميع/سماوات, غيب -> غيبه/
  الغيبه). The 38 فالغيب and 3 كانت "extension" hits are that
  behaviour, not false positives.

Files: `quran_rebuilt.db` (old index), `quran_fixed.db` (new index),
`build_fixed_db.py`, `fts_full_test.py`, `fts_full_test_output.txt`
(raw first run — verdict lines stale, see correction above),
`investigate.py`, `investigate_output.txt`, this report.
Originals untouched: `tools/build_db.py`, `lib/db.dart` (no changes).
