# v2 repair probe — post-filter tokens from the FTS column

## 0. Reconstruction check: does re-indexing the reconstructed
originals reproduce the stored FTS column exactly?

- norm column: 6235 / 6236 reproduced exactly; failures: 28:45
- tafsir column: 6231 / 6236 reproduced exactly; failures: 3:59, 7:21, 9:95, 28:45, 34:27
  - norm fail 28:45: stored=[ولكنا لكنا انشانا قرونا فتطاول تطاول عليهم العمر عمر وما ما كنت نت ثاويا في اهل مدين تتلو عليهم اياتنا ولكنا لكنا كنا نا] reconstructed=[ولكنا انشانا قرونا فتطاول عليهم العمر وما كنت ثاويا في اهل مدين تتلو عليهم اياتنا ولكنا مرسلين]
  - tafsir fail 3:59: stored=[ان خلق الله لعيسي عيسي من غير اب مثله كمثل مثل خلق الله لادم ادم من غير اب ولا لا ام اذ خلقه من تراب الارض ارض ثم قال له...] reconstructed=[ان خلق الله لعيسي من غير اب مثله كمثل خلق الله لادم من غير اب ولا ام اذ خلقه من تراب الارض ثم قال له كن بشرا فكان فدعوي ...]
  - tafsir fail 7:21: stored=[واقسم اقسم الشيطان شيطان لادم ادم وحواء حواء بالله له انه ممن ينصح لهما هما في مشورته عليهما بالاكل اكل من الشجره شجره و...] reconstructed=[واقسم الشيطان لادم وحواء بالله انه ممن ينصح لهما في مشورته عليهما بالاكل من الشجره وهو كاذب في ذلك وقاسمهما اي اقسم لهما...]
  - tafsir fail 9:95: stored=[سيحلف لكم كم المنافقون منافقون بالله له كاذبين اذبين معتذرين اذا رجعتم اليهم يهم من الغزو غزو لتتركوهم تتركوهم دون مساءل...] reconstructed=[سيحلف لكم المنافقون بالله كاذبين معتذرين اذا رجعتم اليهم من الغزو لتتركوهم دون مساءله فاجتنبوهم واعرضوا عنهم احتقارا لهم...]

## 1. Required Quran queries (reconstructed token source)

| Query | Scoped raw | GT′ (reconstructed) | Filtered′ | Missing | Removed | Known refs? | Verdict |
|---|---|---|---|---|---|---|---|
| بالصلاة | 63 | 63 | 63 | — | 0 | yes | PASS |
| والمؤمنين | 137 | 131 | 131 | — | 6 | yes | FAIL removed=6 |
| فالغيب | 48 | 48 | 48 | — | 0 | yes | PASS |
| للصابرين | 15 | 15 | 15 | — | 0 | yes | PASS |

## 2. False-positive queries (reconstructed token source)

| Query | Scoped raw | GT′ (reconstructed) | Filtered′ | Missing | Removed | Known refs? | Verdict |
|---|---|---|---|---|---|---|---|
| انت | 252 | 147 | 147 | — | 105 | — (see FP check below) | PASS |
| سم | 409 | 401 | 401 | — | 8 | — (see FP check below) | PASS |
| تابا | 13 | 1 | 1 | — | 12 | — (see FP check below) | PASS |

- انت: FP source كانت (4:103) in filtered′? no (raw: YES)
- سم: FP source بسم (1:1) in filtered′? no (raw: YES)
- تابا: FP source كتابا (4:103) in filtered′? no (raw: YES)

## 3. Extra probes (reconstructed token source)

| Query | Scoped raw | GT′ (reconstructed) | Filtered′ | Missing | Removed | Known refs? | Verdict |
|---|---|---|---|---|---|---|---|
| الصلاة | 63 | 63 | 63 | — | 0 | yes | PASS |
| صلاة | 63 | 63 | 63 | — | 0 | yes | PASS |
| مؤمنون | 34 | 34 | 34 | — | 0 | yes | PASS |
| بالغيب | 48 | 48 | 48 | — | 0 | yes | PASS |
| بصلاة | 0 | 0 | 0 | — | 0 | yes | PASS |
| بصابرين | 15 | 0 | 0 | — | 15 | NO ['2:155'] | FAIL removed=15 |
| كانت | 39 | 30 | 30 | — | 9 | yes | FAIL removed=9 |
| الذين يؤمنون | 42 | 41 | 41 | — | 1 | yes | FAIL removed=1 |
| بالصلاة والزكاة | 26 | 26 | 26 | — | 0 | yes | PASS |
| مؤمنين | 137 | 131 | 131 | — | 6 | yes | FAIL removed=6 |
| للمتقين | 43 | 43 | 43 | — | 0 | yes | PASS |

## 4. Regression — common queries (reconstructed token source)

| Query | Scoped raw | GT′ (reconstructed) | Filtered′ | Missing | Removed | Known refs? | Verdict |
|---|---|---|---|---|---|---|---|
| الرحمن | 58 | 58 | 58 | — | 0 | yes | PASS |
| الجنة | 75 | 73 | 73 | — | 2 | yes | FAIL removed=2 |
| موسى | 131 | 124 | 124 | — | 7 | yes | FAIL removed=7 |
| الصبر | 36 | 32 | 32 | — | 4 | yes | FAIL removed=4 |
| الذين | 927 | 927 | 927 | — | 0 | yes | PASS |
| يوم | 411 | 360 | 360 | — | 51 | yes | FAIL removed=51 |
| قالوا | 315 | 236 | 236 | — | 79 | yes | FAIL removed=79 |
| ربنا | 98 | 93 | 93 | — | 5 | yes | FAIL removed=5 |
| الارض | 444 | 442 | 442 | — | 2 | yes | FAIL removed=2 |
| كتاب | 231 | 223 | 223 | — | 8 | yes | FAIL removed=8 |
| ايمان | 74 | 69 | 69 | — | 5 | yes | FAIL removed=5 |
| الصلاه | 63 | 63 | 63 | — | 0 | yes | PASS |

## 5. L3 diagnostic probes — specified filter vs reconstructed filter

Queries chosen because their words are spelled differently in
Uthmani vs simple-clean text (dagger alef / hamza / joined يا).

| Query | Scoped raw | Specified filter (norm Uthmani text) | Reconstructed filter |
|---|---|---|---|
| ذلك | 416 | 0 | 312 |
| يا ايها | 144 | 1 | 143 |
| الرحمن | 58 | 2 | 58 |
| يا موسى | 37 | 14 | 37 |

## 6. Tafsir search (reconstructed token source)

| Query | FTS scoped raw | GT′_tafsir | FTS filtered′ | Missing | Verdict |
|---|---|---|---|---|---|
| بالصلاة | 340 | 335 | 335 | — | PASS |
| الصابرين | 24 | 24 | 24 | — | PASS |
| انت | 1329 | 726 | 726 | — | PASS |
| زكاة | 97 | 92 | 92 | — | PASS |
| سم | 1216 | 1078 | 1078 | — | PASS |
| الغيب | 140 | 137 | 137 | — | PASS |
| زكاه | 97 | 92 | 92 | — | PASS |
| الصلاه | 340 | 335 | 335 | — | PASS |
| بصلاة | 3 | 3 | 3 | — | PASS |
| بصابرين | 24 | 0 | 0 | — | PASS |

## 7. Specified filter vs reconstructed filter — losses vs scoped raw

Loss = scoped raw − filtered. Specified = post-filter on
norm(Uthmani text) (fts_v2_test.py); reconstructed = post-filter on
FTS-column originals (this probe). Same query, same scoping, same
safe-stem rule — only the token source differs, so the delta is L3.

| Query | Scoped raw | Specified filtered | Specified loss | Reconstructed filtered | Reconstructed loss | L3 fixed |
|---|---|---|---|---|---|---|
| بالصلاة | 63 | 63 | 0 | 63 | 0 | +0 |
| والمؤمنين | 137 | 131 | 6 | 131 | 6 | +0 |
| فالغيب | 48 | 48 | 0 | 48 | 0 | +0 |
| للصابرين | 15 | 15 | 0 | 15 | 0 | +0 |
| انت | 252 | 143 | 109 | 147 | 105 | +4 |
| سم | 409 | 400 | 9 | 401 | 8 | +1 |
| تابا | 13 | 1 | 12 | 1 | 12 | +0 |
| الصلاة | 63 | 63 | 0 | 63 | 0 | +0 |
| صلاة | 63 | 63 | 0 | 63 | 0 | +0 |
| مؤمنون | 34 | 34 | 0 | 34 | 0 | +0 |
| بالغيب | 48 | 48 | 0 | 48 | 0 | +0 |
| بصلاة | 0 | 0 | 0 | 0 | 0 | +0 |
| بصابرين | 15 | 0 | 15 | 0 | 15 | +0 |
| كانت | 39 | 30 | 9 | 30 | 9 | +0 |
| الذين يؤمنون | 42 | 41 | 1 | 41 | 1 | +0 |
| بالصلاة والزكاة | 26 | 26 | 0 | 26 | 0 | +0 |
| مؤمنين | 137 | 131 | 6 | 131 | 6 | +0 |
| للمتقين | 43 | 43 | 0 | 43 | 0 | +0 |
| الرحمن | 58 | 2 | 56 | 58 | 0 | +56 |
| الجنة | 75 | 73 | 2 | 73 | 2 | +0 |
| موسى | 131 | 101 | 30 | 124 | 7 | +23 |
| الصبر | 36 | 32 | 4 | 32 | 4 | +0 |
| الذين | 927 | 927 | 0 | 927 | 0 | +0 |
| يوم | 411 | 360 | 51 | 360 | 51 | +0 |
| قالوا | 315 | 236 | 79 | 236 | 79 | +0 |
| ربنا | 98 | 93 | 5 | 93 | 5 | +0 |
| الارض | 444 | 441 | 3 | 442 | 2 | +1 |
| كتاب | 231 | 223 | 8 | 223 | 8 | +0 |
| ايمان | 74 | 69 | 5 | 69 | 5 | +0 |
| الصلاه | 63 | 63 | 0 | 63 | 0 | +0 |

Reading: L3 is fixed wherever the loss shrinks (الرحمن 56 -> 0,
موسى 30 -> 7, الارض 3 -> 2). Where the loss is unchanged
(يوم 51, قالوا 79, بصابرين 15, والمؤمنين 6, كانت 9), the loss is
pure L1/L2 and no token source can fix it. Where the loss is
unchanged AND large for the FP queries (انت 109 -> 105, سم 9 -> 8),
most of it is L1 collateral (وانتم 42, وانت 12, لسميع 2, ...) —
the FP kills themselves (كانت 28 + كانتا 3, بسم 3, كتابا 12) are
a minority of the removals; see FTS_V2_RESULTS.md §2.

## Verdict (repair probe)

**PROBE STILL FAILS (strict verdicts, same criteria as the main
v2 report): والمؤمنين, بصابرين, كانت, الذين يؤمنون, مؤمنين, الجنة, موسى, الصبر, يوم, قالوا, ربنا, الارض, كتاب, ايمان**

Reading: L3 (Uthmani/simple spelling divergence) is fixed by the
FTS-column token source — compare الرحمن / ذلك / يا ايها in §5
and the loss deltas in §7. The remaining failures are L1+L2,
intrinsic to the safe-stem rule itself: it cannot distinguish
كانت->انت (junk) from لموسى->موسى (real), and it never strips a
query-side single-letter prefix (بصابرين -> 0). No token-source
change can fix those; they need a different rule (e.g. a
wordlist/lexicon check), which was NOT tested here.

Caveats: the probe is Python only — the Dart equivalent is NOT
compiled or run, and NOT tested on a real device. The reconstruction
rule is verified only by the exact-reproduction check in §0.

Files: `repair_probe.py`, this report. Main v2 report:
`FTS_V2_RESULTS.md`; test script: `fts_v2_test.py`.
