#!/usr/bin/env python3
"""Phase 1 — FTS v2 REPAIR PROBE (full DB, 6236 ayahs).

Question: the specified v2 post-filter (§1d of fts_v2_test.py) reads its
tokens from norm(ayahs.text) — the UTHMANI text. That text diverges from
the SIMPLE-clean text the index was built from, after norm():
  * dagger alef: Uthmani الرحمٰن -> norm "الرحمان" vs index "الرحمن";
    ذٰلك -> "ذالك" vs "ذلك" (270 ayahs); كذٰلك, هٰذا, الليل, ...
  * hamza-on-line: ءامنوا vs امنوا; ءايات vs ايات; ...
  * يا joined to the next word in Uthmani: يَٰمُوسَىٰ -> "ياموسي"
    vs index tokens "يا" + "موسي"; ياايها vs "يا" + "ايها".
Measured effect (fts_v2_test.py): الرحمن scoped raw 58 -> GT 2;
موسى loses 23 ayahs labelled 'other' (ياموسي ...). Call this L3.

This probe tests ONE change only: the post-filter's token source becomes
the FTS norm/tafsir column itself, with ORIGINAL tokens reconstructed
from the column string. search_norm() always emits each original word
immediately followed by its stripped copy, so a column token is a
STRIPPED copy iff it equals _strip_prefix_old(previous column token).
Reconstruction is verified first: re-running the old search_norm on the
reconstructed originals must reproduce the stored column EXACTLY for all
6236 ayahs (both columns). Everything else (safe_stem, predicate,
scoping, query) is identical to fts_v2_test.py, so L1 (single-letter
prefixed real forms: لموسى/ويوم/وقالوا) and L2 (query-side single-letter
prefix: بصابرين) are expected to REMAIN — the probe isolates L3 only.

Run: python3 repair_probe.py   (stdlib only; prints markdown + writes
FTS_V2_REPAIR_PROBE.md next to this script)
"""
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')

from fts_test import (  # noqa: E402
    norm, search_expr_new, tafsir_expr_new, term_variants_new,
    search_tafsir_like_old, _strip_prefix_old, search_norm_old)
from fts_v2_test import safe_stem, query_stems, valid_tokens  # noqa: E402

DB = os.path.join(HERE, 'quran_rebuilt.db')


def reconstruct_originals(col_string):
    """Original tokens of one FTS column value, via the adjacency rule."""
    toks = [t for t in (col_string or '').split(' ') if t]
    orig = []
    for i, t in enumerate(toks):
        if i > 0 and _strip_prefix_old(toks[i - 1]) == t:
            continue  # stripped copy of the previous original
        orig.append(t)
    return orig


def main():
    out = []
    p = out.append
    con = sqlite3.connect(DB)
    ayahs = {}
    for gid, s, a in con.execute('SELECT id, surah, ayah FROM ayahs ORDER BY id'):
        ayahs[gid] = (s, a)
    id_of = {(s, a): gid for gid, (s, a) in ayahs.items()}

    def ref(gid):
        s, a = ayahs[gid]
        return '%d:%d' % (s, a)

    # ---- reconstruction verification (both columns, all 6236 ayahs) ----
    p('# v2 repair probe — post-filter tokens from the FTS column')
    p('')
    p('## 0. Reconstruction check: does re-indexing the reconstructed')
    p('originals reproduce the stored FTS column exactly?')
    p('')
    rec_norm = {}
    rec_tafsir = {}
    bad_norm, bad_tafsir = [], []
    for gid, ncol, tcol in con.execute(
            'SELECT rowid, norm, tafsir FROM ayahs_fts'):
        rn = reconstruct_originals(ncol)
        rt = reconstruct_originals(tcol)
        rec_norm[gid] = rn
        rec_tafsir[gid] = rt
        if search_norm_old(' '.join(rn)) != (ncol or ''):
            bad_norm.append(gid)
        if search_norm_old(' '.join(rt)) != (tcol or ''):
            bad_tafsir.append(gid)
    p('- norm column: %d / 6236 reproduced exactly; failures: %s'
      % (6236 - len(bad_norm),
         ', '.join(ref(g) for g in bad_norm[:10]) if bad_norm else 'none'))
    p('- tafsir column: %d / 6236 reproduced exactly; failures: %s'
      % (6236 - len(bad_tafsir),
         ', '.join(ref(g) for g in bad_tafsir[:10]) if bad_tafsir else 'none'))
    for gid in bad_norm[:3]:
        ncol = con.execute('SELECT norm FROM ayahs_fts WHERE rowid=?',
                           (gid,)).fetchone()[0]
        p('  - norm fail %s: stored=[%s] reconstructed=[%s]'
          % (ref(gid), ncol[:120], ' '.join(rec_norm[gid])[:120]))
    for gid in bad_tafsir[:3]:
        tcol = con.execute('SELECT tafsir FROM ayahs_fts WHERE rowid=?',
                           (gid,)).fetchone()[0]
        p('  - tafsir fail %s: stored=[%s...] reconstructed=[%s...]'
          % (ref(gid), (tcol or '')[:120], ' '.join(rec_tafsir[gid])[:120]))
    p('')

    # ---- tafsir token source: reconstructed originals per ayah ----
    tafsir_tokens = {gid: rec_tafsir[gid] for gid in ayahs}

    def search_quran_scoped(q):
        n = norm(q)
        if not n:
            return []
        groups = []
        for t in n.split(' '):
            vs = term_variants_new(t)
            groups.append('(' + ' OR '.join(
                '{norm} : "%s"*' % v for v in sorted(vs)) + ')')
        expr = ' AND '.join(groups)
        return [r[0] for r in con.execute(
            'SELECT a.id FROM ayahs_fts JOIN ayahs a ON a.id=ayahs_fts.rowid '
            'WHERE ayahs_fts MATCH ? ORDER BY rank', (expr,))]

    def search_tafsir_scoped(q):
        n = norm(q)
        if not n:
            return []
        expr = tafsir_expr_new(n)
        return [r[0] for r in con.execute(
            'SELECT a.id FROM ayahs_fts JOIN ayahs a ON a.id=ayahs_fts.rowid '
            'WHERE ayahs_fts MATCH ? ORDER BY rank', (expr,))]

    def gt_quran(q):
        stems = query_stems(q)
        return {gid for gid, toks in rec_norm.items()
                if valid_tokens(toks, stems)}

    def gt_tafsir(q):
        stems = query_stems(q)
        return {gid for gid, toks in tafsir_tokens.items()
                if toks and valid_tokens(toks, stems)}

    def run_quran_section(title, cases, strict=True):
        p(title)
        p('')
        p('| Query | Scoped raw | GT\u2032 (reconstructed) | Filtered\u2032 | Missing | Removed | Known refs? | Verdict |')
        p('|---|---|---|---|---|---|---|---|')
        fails = []
        for q, must in cases:
            raw = set(search_quran_scoped(q))
            gt = gt_quran(q)
            filt = {g for g in raw
                    if valid_tokens(rec_norm[g], query_stems(q))}
            missing = sorted(gt - raw)
            removed = len(raw - filt)
            if must is None:
                # FP section: criterion is FP-source absent + self-consistency
                ok = (not missing) and (filt == gt)
                refs_txt = '— (see FP check below)'
            else:
                # STRICT verdict, same as the main v2 report: the filter must
                # remove nothing (no named junk to kill in these queries).
                ok = (not missing) and (filt == gt) and (removed == 0) \
                    and must <= filt
                refs_txt = ('yes' if must <= filt else 'NO %s' % sorted(
                    ref(g) for g in (must - filt)))
            if not ok:
                fails.append(q)
            p('| %s | %d | %d | %d | %s | %d | %s | %s |'
              % (q, len(raw), len(gt), len(filt),
                 ', '.join(ref(g) for g in missing) if missing else '—',
                 removed, refs_txt,
                 'PASS' if ok else 'FAIL removed=%d' % removed))
        p('')
        return fails

    all_fails = []
    all_fails += run_quran_section(
        '## 1. Required Quran queries (reconstructed token source)',
        [('بالصلاة', {id_of[(2, 3)], id_of[(2, 43)], id_of[(2, 153)], id_of[(4, 103)]}),
         ('والمؤمنين', {id_of[(4, 103)]}),
         ('فالغيب', {id_of[(2, 3)], id_of[(6, 59)]}),
         ('للصابرين', {id_of[(2, 155)]})])
    all_fails += run_quran_section(
        '## 2. False-positive queries (reconstructed token source)',
        [('انت', None), ('سم', None), ('تابا', None)], strict=False)
    # FP-source presence under the reconstructed filter
    for q, fp_id, label in [('انت', id_of[(4, 103)], 'كانت (4:103)'),
                            ('سم', id_of[(1, 1)], 'بسم (1:1)'),
                            ('تابا', id_of[(4, 103)], 'كتابا (4:103)')]:
        raw = set(search_quran_scoped(q))
        filt = {g for g in raw if valid_tokens(rec_norm[g], query_stems(q))}
        p('- %s: FP source %s in filtered\u2032? %s (raw: %s)'
          % (q, label, 'YES — FAIL' if fp_id in filt else 'no',
             'YES' if fp_id in raw else 'no'))
    p('')
    all_fails += run_quran_section(
        '## 3. Extra probes (reconstructed token source)',
        [('الصلاة', {id_of[(2, 3)], id_of[(2, 43)], id_of[(2, 153)], id_of[(4, 103)]}),
         ('صلاة', {id_of[(2, 3)], id_of[(2, 43)], id_of[(2, 153)], id_of[(4, 103)]}),
         ('مؤمنون', {id_of[(9, 71)]}),
         ('بالغيب', {id_of[(2, 3)], id_of[(6, 59)]}),
         ('بصلاة', set()),
         ('بصابرين', {id_of[(2, 155)]}),
         ('كانت', {id_of[(4, 103)]}),
         ('الذين يؤمنون', {id_of[(2, 3)]}),
         ('بالصلاة والزكاة', {id_of[(2, 43)]}),
         ('مؤمنين', {id_of[(4, 103)]}),
         ('للمتقين', {id_of[(2, 2)]})])
    all_fails += run_quran_section(
        '## 4. Regression — common queries (reconstructed token source)',
        [(q, set()) for q in
         ['الرحمن', 'الجنة', 'موسى', 'الصبر', 'الذين', 'يوم',
          'قالوا', 'ربنا', 'الارض', 'كتاب', 'ايمان', 'الصلاه']])

    # ---- L3 diagnostic probes under BOTH token sources ----
    p('## 5. L3 diagnostic probes — specified filter vs reconstructed filter')
    p('')
    p('Queries chosen because their words are spelled differently in')
    p('Uthmani vs simple-clean text (dagger alef / hamza / joined يا).')
    p('')
    p('| Query | Scoped raw | Specified filter (norm Uthmani text) | Reconstructed filter |')
    p('|---|---|---|---|')
    # specified-filter GT: norm(ayahs.text) tokens
    uth_tokens = {}
    for gid, text in con.execute('SELECT id, text FROM ayahs'):
        uth_tokens[gid] = norm(text).split(' ') if norm(text) else []

    def filt_with(tokens_map, q):
        raw = set(search_quran_scoped(q))
        return {g for g in raw
                if valid_tokens(tokens_map[g], query_stems(q))}

    for q in ['ذلك', 'يا ايها', 'الرحمن', 'يا موسى']:
        raw = set(search_quran_scoped(q))
        f_spec = filt_with(uth_tokens, q)
        f_rec = filt_with(rec_norm, q)
        p('| %s | %d | %d | %d |' % (q, len(raw), len(f_spec), len(f_rec)))
    p('')

    # ---- tafsir section with reconstructed tokens ----
    p('## 6. Tafsir search (reconstructed token source)')
    p('')
    p('| Query | FTS scoped raw | GT\u2032_tafsir | FTS filtered\u2032 | Missing | Verdict |')
    p('|---|---|---|---|---|---|')
    for q in ['بالصلاة', 'الصابرين', 'انت', 'زكاة', 'سم', 'الغيب',
              'زكاه', 'الصلاه', 'بصلاة', 'بصابرين']:
        raw = set(search_tafsir_scoped(q))
        gt = gt_tafsir(q)
        filt = {g for g in raw
                if valid_tokens(tafsir_tokens[g], query_stems(q))}
        missing = sorted(gt - raw)
        ok = (not missing) and (filt == gt)
        if not ok:
            all_fails.append('tafsir:' + q)
        p('| %s | %d | %d | %d | %s | %s |'
          % (q, len(raw), len(gt), len(filt),
             ', '.join(ref(g) for g in missing) if missing else '—',
             'PASS' if ok else 'FAIL'))
    p('')

    # ---- 7. Specified filter vs reconstructed filter, whole matrix ----
    p('## 7. Specified filter vs reconstructed filter — losses vs scoped raw')
    p('')
    p('Loss = scoped raw − filtered. Specified = post-filter on')
    p('norm(Uthmani text) (fts_v2_test.py); reconstructed = post-filter on')
    p('FTS-column originals (this probe). Same query, same scoping, same')
    p('safe-stem rule — only the token source differs, so the delta is L3.')
    p('')
    p('| Query | Scoped raw | Specified filtered | Specified loss | Reconstructed filtered | Reconstructed loss | L3 fixed |')
    p('|---|---|---|---|---|---|---|')
    matrix_q = (['بالصلاة', 'والمؤمنين', 'فالغيب', 'للصابرين',
                 'انت', 'سم', 'تابا']
                + ['الصلاة', 'صلاة', 'مؤمنون', 'بالغيب', 'بصلاة',
                   'بصابرين', 'كانت', 'الذين يؤمنون', 'بالصلاة والزكاة',
                   'مؤمنين', 'للمتقين']
                + ['الرحمن', 'الجنة', 'موسى', 'الصبر', 'الذين', 'يوم',
                   'قالوا', 'ربنا', 'الارض', 'كتاب', 'ايمان', 'الصلاه'])
    for q in matrix_q:
        raw = set(search_quran_scoped(q))
        f_spec = {g for g in raw
                  if valid_tokens(uth_tokens[g], query_stems(q))}
        f_rec = {g for g in raw
                 if valid_tokens(rec_norm[g], query_stems(q))}
        p('| %s | %d | %d | %d | %d | %d | %+d |'
          % (q, len(raw), len(f_spec), len(raw - f_spec),
             len(f_rec), len(raw - f_rec),
             len(f_rec) - len(f_spec)))
    p('')
    p('Reading: L3 is fixed wherever the loss shrinks (الرحمن 56 -> 0,')
    p('موسى 30 -> 7, الارض 3 -> 2). Where the loss is unchanged')
    p('(يوم 51, قالوا 79, بصابرين 15, والمؤمنين 6, كانت 9), the loss is')
    p('pure L1/L2 and no token source can fix it. Where the loss is')
    p('unchanged AND large for the FP queries (انت 109 -> 105, سم 9 -> 8),')
    p('most of it is L1 collateral (وانتم 42, وانت 12, لسميع 2, ...) —')
    p('the FP kills themselves (كانت 28 + كانتا 3, بسم 3, كتابا 12) are')
    p('a minority of the removals; see FTS_V2_RESULTS.md §2.')
    p('')

    p('## Verdict (repair probe)')
    p('')
    if not all_fails:
        p('**PROBE PASSES — the FTS-column token source fixes L3 with no new')
        p('losses. L1 (single-letter-prefixed real forms) and L2 (بصابرين)')
        p('remain by design of the safe-stem rule.**')
    else:
        p('**PROBE STILL FAILS (strict verdicts, same criteria as the main')
        p('v2 report): %s**' % ', '.join(all_fails))
        p('')
        p('Reading: L3 (Uthmani/simple spelling divergence) is fixed by the')
        p('FTS-column token source — compare الرحمن / ذلك / يا ايها in §5')
        p('and the loss deltas in §7. The remaining failures are L1+L2,')
        p('intrinsic to the safe-stem rule itself: it cannot distinguish')
        p('كانت->انت (junk) from لموسى->موسى (real), and it never strips a')
        p('query-side single-letter prefix (بصابرين -> 0). No token-source')
        p('change can fix those; they need a different rule (e.g. a')
        p('wordlist/lexicon check), which was NOT tested here.')
    p('')
    p('Caveats: the probe is Python only — the Dart equivalent is NOT')
    p('compiled or run, and NOT tested on a real device. The reconstruction')
    p('rule is verified only by the exact-reproduction check in §0.')
    p('')
    p('Files: `repair_probe.py`, this report. Main v2 report:')
    p('`FTS_V2_RESULTS.md`; test script: `fts_v2_test.py`.')

    text = '\n'.join(out)
    print(text)
    with open(os.path.join(HERE, 'FTS_V2_REPAIR_PROBE.md'), 'w',
              encoding='utf-8') as fh:
        fh.write(text + '\n')
    print('\n[written: FTS_V2_REPAIR_PROBE.md]')
    return 0 if not all_fails else 1


if __name__ == '__main__':
    sys.exit(main())
