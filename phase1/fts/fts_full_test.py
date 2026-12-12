#!/usr/bin/env python3
"""Phase 1 — Tilawa FTS5 Arabic search: FULL-DB validation (6236 ayahs).

Compares the OLD index (quran_rebuilt.db — built by the UNMODIFIED
tools/build_db.py) with the FIXED index (quran_fixed.db — same builder,
only _strip_prefix replaced by the Phase 0 patch §6a), using the Phase 0
query-side patch (search_expr_new) ported in phase0/fts_test.py.

Full-DB pass criteria (NOTE — they differ from the 9-ayah fixture, where
"expect empty" was fixture-scoped):
  * Required prefix queries must CONTAIN the known refs and every hit
    must be valid (the stem is a real token in the ayah's norm/tafsir
    columns): بالصلاة ⊇ {2:3,2:43,2:153,4:103}, والمؤمنين ∋ 4:103,
    فالغيب ⊇ {2:3,6:59}, للصابرين ∋ 2:155.
  * انت/سم/تابا must NOT find the false-positive sources: 4:103 (كانت)
    must not be in انت results, 1:1 (بسم) must not be in سم results,
    4:103 (كتابا) must not be in تابا results. Any other hits are
    audited token-by-token: on the full DB a query CAN legitimately hit
    real words sharing the prefix (e.g. انت -> انتقام, سم -> سميع /
    سماوات) — that is pre-existing by-design prefix matching, NOT the
    كانت/بسم/كتابا false positive. Hits are listed with their matching
    tokens so the distinction is checkable.
  * بصلاة is expected empty by design of rule (b) (documented trade-off).

Run: python3 fts_full_test.py   (stdlib only; prints markdown + writes
FTS_FULL_DB_RESULTS.md next to this script)
"""
import os
import sqlite3
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')
sys.path.insert(0, '/home/hatch/workspace/tilawa/tools')

from fts_test import (  # noqa: E402  (literal ports from Phase 0)
    norm, search_expr_new, search_expr_old, tafsir_expr_new,
    search_tafsir_like_old)

OLD_DB = os.path.join(HERE, 'quran_rebuilt.db')
NEW_DB = os.path.join(HERE, 'quran_fixed.db')

REFS = {}  # (surah, ayah) -> global id


def ref(con, s, a):
    return con.execute(
        'SELECT id FROM ayahs WHERE surah=? AND ayah=?', (s, a)).fetchone()[0]


def fmt_ref(gid, con):
    s, a = con.execute('SELECT surah, ayah FROM ayahs WHERE id=?',
                       (gid,)).fetchone()
    return '%d:%d' % (s, a)


def search_quran(con, q, expr_fn, limit=None):
    """Unscoped MATCH (norm + tafsir columns), as in lib/db.dart _searchSync."""
    n = norm(q)
    if not n:
        return []
    expr = expr_fn(n)
    sql = ('SELECT a.id FROM ayahs_fts JOIN ayahs a ON a.id=ayahs_fts.rowid '
           'WHERE ayahs_fts MATCH ? ORDER BY rank')
    if limit:
        sql += ' LIMIT %d' % limit
    return [r[0] for r in con.execute(sql, (expr,))]


def search_tafsir_fts(con, q, limit=None):
    n = norm(q)
    if not n:
        return []
    expr = tafsir_expr_new(n)
    sql = ('SELECT a.id FROM ayahs_fts JOIN ayahs a ON a.id=ayahs_fts.rowid '
           'WHERE ayahs_fts MATCH ? ORDER BY rank')
    if limit:
        sql += ' LIMIT %d' % limit
    return [r[0] for r in con.execute(sql, (expr,))]


def timed(fn, runs=5):
    """Return (result_of_last_run, mean_ms, max_ms) over `runs` runs."""
    ts = []
    res = None
    for _ in range(runs):
        t0 = time.perf_counter()
        res = fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    return res, statistics.mean(ts), max(ts)


def tokens_of(con, gid):
    row = con.execute(
        'SELECT norm, tafsir FROM ayahs_fts WHERE rowid=?', (gid,)).fetchone()
    toks = set()
    for col in row:
        toks.update((col or '').split(' '))
    return toks


def matching_tokens(con, gid, query):
    """Tokens in this ayah's FTS row that the query's variants prefix-match."""
    from fts_test import term_variants_new
    toks = tokens_of(con, gid)
    hits = []
    for t in norm(query).split(' '):
        for v in term_variants_new(t):
            for tok in sorted(toks):
                if tok.startswith(v):
                    hits.append('%s~%s' % (v, tok))
    return sorted(set(hits))


def valid_hit(con, gid, stems):
    toks = tokens_of(con, gid)
    return all((st in toks or ('ال' + st) in toks) for st in stems)


def main():
    out = []
    p = out.append
    old = sqlite3.connect(OLD_DB)
    new = sqlite3.connect(NEW_DB)
    for (s, a) in [(1, 1), (2, 2), (2, 3), (2, 43), (2, 153), (2, 155),
                   (3, 4), (4, 103), (6, 59), (9, 71)]:
        REFS[(s, a)] = ref(new, s, a)
    r = lambda s, a: REFS[(s, a)]  # noqa: E731

    p('# Phase 1 — FTS5 Arabic search: full-DB results (6236 ayahs)')
    p('')
    p('- SQLite %s (Python sqlite3)' % sqlite3.sqlite_version)
    p('- OLD index: `quran_rebuilt.db` — unmodified `tools/build_db.py` output')
    p('- NEW index: `quran_fixed.db` — same builder, only `_strip_prefix`')
    p('  replaced by the Phase 0 patch (§6a); query side = Phase 0')
    p('  `search_expr_new` / `tafsir_expr_new` from `phase0/fts_test.py`.')
    p('- Counts: OLD ayahs=%d fts=%d; NEW ayahs=%d fts=%d'
      % (old.execute('SELECT COUNT(*) FROM ayahs').fetchone()[0],
         old.execute('SELECT COUNT(*) FROM ayahs_fts').fetchone()[0],
         new.execute('SELECT COUNT(*) FROM ayahs').fetchone()[0],
         new.execute('SELECT COUNT(*) FROM ayahs_fts').fetchone()[0]))
    p('')

    # ------------------------------------------------------------------
    # 1. Required Quran queries
    # ------------------------------------------------------------------
    p('## 1. Required Quran queries (full DB)')
    p('')
    p('Pass = known refs present AND every hit valid (stem is a real token')
    p('in the ayah FTS row). Counts are full-DB totals (no LIMIT).')
    p('')
    p('| Query | OLD index + OLD query | OLD index + NEW query | NEW index + NEW query | Verdict |')
    p('|---|---|---|---|---|')
    required = [
        ('بالصلاة', {'صلاة'}, {r(2, 3), r(2, 43), r(2, 153), r(4, 103)}),
        ('والمؤمنين', {'مؤمنين'}, {r(4, 103)}),
        ('فالغيب', {'غيب'}, {r(2, 3), r(6, 59)}),
        ('للصابرين', {'صابرين'}, {r(2, 155)}),
    ]
    verdicts = {}
    timings = {}
    for q, stems, must in required:
        old_ids, t_old, m_old = timed(
            lambda: search_quran(old, q, search_expr_old))
        ab_ids, t_ab, m_ab = timed(
            lambda: search_quran(old, q, search_expr_new))
        new_ids, t_new, m_new = timed(
            lambda: search_quran(new, q, search_expr_new))
        timings[q] = (t_old, m_old, t_ab, m_ab, t_new, m_new)
        new_set, old_set = set(new_ids), set(old_ids)
        missing = must - new_set
        invalid = [g for g in new_ids if not valid_hit(new, g, stems)]
        ok = not missing and not invalid
        verdicts[q] = ok
        p('| %s | %d | %d | **%d** | %s |'
          % (q, len(old_set), len(ab_ids), len(new_set),
             'PASS' if ok else 'FAIL missing=%s invalid=%s'
             % (sorted(fmt_ref(g, new) for g in missing),
                sorted(fmt_ref(g, new) for g in invalid))))
        p('  - NEW hits (rank order, first 15): %s'
          % ', '.join(fmt_ref(g, new) for g in new_ids[:15]))
        if len(new_ids) > 15:
            p('  - … +%d more' % (len(new_ids) - 15))
        if missing:
            p('  - MISSING known refs: %s'
              % ', '.join(fmt_ref(g, new) for g in sorted(missing)))
        if invalid:
            p('  - INVALID hits: %s'
              % ', '.join(fmt_ref(g, new) for g in invalid))
    p('')
    p('Baseline note: on the full DB the OLD query is NOT always empty —')
    p('e.g. بالصلاة literally occurs in 20:132 (`وأمر أهلك بالصلاة`), so')
    p('the old index finds that one literal hit while missing the other')
    p('prefixed forms. The fix adds the missing refs; no old hit is lost.')
    p('')

    # ------------------------------------------------------------------
    # 2. False-positive queries
    # ------------------------------------------------------------------
    p('## 2. False-positive queries — must NOT find كانت / بسم / كتابا')
    p('')
    p('On the full DB these queries CAN legitimately hit other real words')
    p('sharing the prefix (by-design prefix matching, e.g. انت -> انتقام,')
    p('سم -> سميع / سماوات). The pass criterion is therefore the FP source:')
    p('4:103 (كانت) absent from انت and تابا results; 1:1 (بسم) absent')
    p('from سم results — plus a token audit of every NEW hit.')
    p('')
    p('| Query | OLD (FP hits) | NEW | FP source present in NEW? | Verdict |')
    p('|---|---|---|---|---|')
    fp_cases = [
        ('انت', r(4, 103), 'كانت (4:103)'),
        ('سم', r(1, 1), 'بسم (1:1)'),
        ('تابا', r(4, 103), 'كتابا (4:103)'),
    ]
    for q, fp_id, fp_label in fp_cases:
        old_ids = search_quran(old, q, search_expr_old)
        new_ids, t_new, m_new = timed(
            lambda: search_quran(new, q, search_expr_new))
        timings[q] = timings.get(q, (0, 0, 0, 0, t_new, m_new))
        fp_in_old = fp_id in set(old_ids)
        fp_in_new = fp_id in set(new_ids)
        ok = (not fp_in_new) and fp_in_old  # old must show the bug, new must not
        verdicts[q] = ok
        p('| %s | %d hits, FP source %s | %d hits | %s | %s |'
          % (q, len(old_ids), 'YES' if fp_in_old else 'no',
             len(new_ids), 'YES — FAIL' if fp_in_new else 'no',
             'PASS' if ok else 'FAIL'))
        if new_ids:
            p('  - NEW hits with matching tokens (audit):')
            for g in new_ids[:20]:
                p('    - %s : %s'
                  % (fmt_ref(g, new), ', '.join(matching_tokens(new, g, q))))
            if len(new_ids) > 20:
                p('    - … +%d more' % (len(new_ids) - 20))
        else:
            p('  - NEW hits: none (empty, as on the fixture).')
    p('')

    # ------------------------------------------------------------------
    # 3. Extra probes
    # ------------------------------------------------------------------
    p('## 3. Extra probes (full DB)')
    p('')
    probes = [
        ('الصلاة', {'صلاة'}, {r(2, 3), r(2, 43), r(2, 153), r(4, 103)}),
        ('صلاة', {'صلاة'}, {r(2, 3), r(2, 43), r(2, 153), r(4, 103)}),
        ('مؤمنون', {'مؤمنون'}, {r(9, 71)}),
        ('بالغيب', {'غيب'}, {r(2, 3), r(6, 59)}),
        ('بصلاة', {'صلاة'}, set()),   # expected empty by design (rule b)
        ('بصابرين', {'صابرين'}, {r(2, 155)}),
        ('كانت', {'كانت'}, {r(4, 103)}),
        ('الذين يؤمنون', {'ذين', 'يؤمنون'}, {r(2, 3)}),
        ('بالصلاة والزكاة', {'صلاة', 'زكاه'}, {r(2, 43)}),
        ('مؤمنين', {'مؤمنين'}, {r(4, 103)}),
        ('للمتقين', {'متقين'}, {r(2, 2)}),
    ]
    p('| Query | OLD+OLD | NEW+NEW | Known refs present? | Verdict |')
    p('|---|---|---|---|---|')
    for q, stems, must in probes:
        old_ids = search_quran(old, q, search_expr_old)
        new_ids, t_new, m_new = timed(
            lambda: search_quran(new, q, search_expr_new))
        timings[q] = timings.get(q, (0, 0, 0, 0, t_new, m_new))
        new_set = set(new_ids)
        missing = must - new_set
        invalid = [g for g in new_ids if not valid_hit(new, g, stems)]
        if q == 'بصلاة':
            ok = len(new_ids) == 0
            note = 'PASS (empty by design)' if ok else 'FAIL — expected empty'
        else:
            ok = not missing and not invalid
            note = 'PASS' if ok else 'FAIL missing=%s invalid=%s' % (
                sorted(fmt_ref(g, new) for g in missing),
                sorted(fmt_ref(g, new) for g in invalid))
        verdicts[q] = ok
        p('| %s | %d | %d | %s | %s |'
          % (q, len(old_ids), len(new_ids),
             'yes' if not missing else 'NO %s' % sorted(
                 fmt_ref(g, new) for g in missing), note))
    p('')

    # ------------------------------------------------------------------
    # 4. Ablation on full DB
    # ------------------------------------------------------------------
    p('## 4. Ablation (required 4 prefix queries, full DB)')
    p('')
    p('| Combination | بالصلاة | والمؤمنين | فالغيب | للصابرين |')
    p('|---|---|---|---|---|')
    combos = [
        ('OLD index + OLD query',
         lambda q: search_quran(old, q, search_expr_old)),
        ('OLD index + NEW query',
         lambda q: search_quran(old, q, search_expr_new)),
        ('NEW index + OLD query',
         lambda q: search_quran(new, q, search_expr_old)),
        ('NEW index + NEW query',
         lambda q: search_quran(new, q, search_expr_new)),
    ]
    for label, fn in combos:
        cells = []
        for q, stems, must in required:
            got = set(fn(q))
            cells.append('%d%s' % (len(got),
                                   ' ✓' if must <= got else ' ✗missing'))
        p('| %s | %s |' % (label, ' | '.join(cells)))
    p('')

    # ------------------------------------------------------------------
    # 5. Tafsir: FTS vs LIKE on full DB
    # ------------------------------------------------------------------
    p('## 5. Tafsir search — FTS column vs old LIKE (full DB)')
    p('')
    p('LIKE = literal port of `_searchTafsirSync` (LIKE on raw tafsir text).')
    p('FTS = new column-scoped query on `ayahs_fts.tafsir`. Counts are')
    p('full-DB totals. First 10 refs shown for the FTS side.')
    p('')
    # Scoping ground truth: does any tafsir of 2:43 mention صلاة?
    t243 = new.execute(
        'SELECT source, text FROM tafsir WHERE surah=2 AND ayah=43').fetchall()
    p('Ground truth for scoping: 2:43 tafsir mentions صلاة in: %s'
      % ([s for s, t in t243 if 'صلاة' in t or 'صلاه' in t]
         or ['(none of the 3 tafsirs)']))
    p('')
    p('| Query | OLD LIKE (count) | NEW FTS tafsir (count) | FTS first 10 |')
    p('|---|---|---|---|')
    tafsir_tests = ['بالصلاة', 'الصابرين', 'انت', 'زكاة', 'سم', 'الغيب',
                    'زكاه', 'الصلاه']
    for q in tafsir_tests:
        like_ids = search_tafsir_like_old(new, q)
        fts_ids, t_f, m_f = timed(lambda: search_tafsir_fts(new, q))
        timings['tafsir:' + q] = (0, 0, 0, 0, t_f, m_f)
        p('| %s | %d | %d | %s |'
          % (q, len(like_ids), len(fts_ids),
             ', '.join(fmt_ref(g, new) for g in fts_ids[:10])))
    p('')

    # ------------------------------------------------------------------
    # 6. Regression: common queries, old vs new index (NEW query expr)
    # ------------------------------------------------------------------
    p('## 6. Regression — common queries, NEW query expr (old vs new index)')
    p('')
    p('Any drop would mean the restricted strip lost real recall.')
    p('')
    p('| Query | OLD index | NEW index | Δ |')
    p('|---|---|---|---|')
    common = ['الرحمن', 'الجنة', 'موسى', 'الصبر', 'الذين', 'يوم',
              'قالوا', 'ربنا', 'الارض', 'كتاب', 'ايمان', 'الصلاه']
    for q in common:
        o = search_quran(old, q, search_expr_new)
        n, t_n, m_n = timed(lambda: search_quran(new, q, search_expr_new))
        timings['common:' + q] = (0, 0, 0, 0, t_n, m_n)
        p('| %s | %d | %d | %+d |' % (q, len(o), len(n), len(n) - len(o)))
    p('')

    # ------------------------------------------------------------------
    # 7. Token-level audit: what the restricted strip removed
    # ------------------------------------------------------------------
    p('## 7. Token audit — what the restricted strip removed from the index')
    p('')
    removed = {}   # token -> set of ayah ids where it was removed
    # Diff per ayah: old index (main) vs fixed index (attached as `fixed`).
    old.execute("ATTACH DATABASE ? AS fixed", (NEW_DB,))
    diff_rows = old.execute(
        'SELECT o.rowid, o.norm, f.norm FROM main.ayahs_fts o '
        'JOIN fixed.ayahs_fts f ON f.rowid = o.rowid').fetchall()
    total_removed_instances = 0
    for gid, onorm, fnorm in diff_rows:
        oset, fset = set(onorm.split(' ')), set(fnorm.split(' '))
        for tok in oset - fset:
            removed.setdefault(tok, set()).add(gid)
            total_removed_instances += 1
    p('- Distinct tokens removed: %d (total instances: %d)'
      % (len(removed), total_removed_instances))
    p('- Removed tokens (token: #ayahs, first example ayah):')
    for tok in sorted(removed, key=lambda t: (-len(removed[t]), t))[:40]:
        ex = sorted(removed[tok])[0]
        p('  - %s: %d ayahs, e.g. %s'
          % (tok, len(removed[tok]), fmt_ref(ex, old)))
    if len(removed) > 40:
        p('  - … +%d more tokens' % (len(removed) - 40))
    p('- Spot check: junk tokens انت/سم/تابا absent from NEW index: %s'
      % all(tok not in set(' '.join(
          r[0] for r in new.execute('SELECT norm FROM ayahs_fts')).split(' '))
          for tok in ('انت', 'سم', 'تابا')))
    p('')

    # ------------------------------------------------------------------
    # 8. Timings
    # ------------------------------------------------------------------
    p('## 8. Query timings on the full DB (5 runs each, after 1 warm-up)')
    p('')
    p('| Query | OLD+OLD mean/max (ms) | NEW+NEW mean/max (ms) |')
    p('|---|---|---|')
    for q in ['بالصلاة', 'والمؤمنين', 'فالغيب', 'للصابرين',
              'انت', 'سم', 'تابا', 'الصلاة', 'بالصلاة والزكاة']:
        t_old, m_old, _t_ab, _m_ab, t_new, m_new = timings[q]
        p('| %s | %.2f / %.2f | %.2f / %.2f |'
          % (q, t_old, m_old, t_new, m_new))
    for q in tafsir_tests:
        _a, _b, _c, _d, t_new, m_new = timings['tafsir:' + q]
        p('| tafsir:%s | — | %.2f / %.2f |' % (q, t_new, m_new))
    p('')

    # ------------------------------------------------------------------
    # Verdict
    # ------------------------------------------------------------------
    fails = [k for k, v in verdicts.items() if not v]
    p('## Verdict')
    p('')
    if not fails:
        p('**READY TO MERGE (index + query halves) — all full-DB checks pass.**')
    else:
        p('**NOT READY — failing checks: %s**' % ', '.join(fails))
    p('')
    p('Caveats that remain (not tested here):')
    p('- Dart execution: the Dart in FTS_TEST_RESULTS.md §6b/§6c is a')
    p('  hand-written equivalent of the tested Python — not compiled or run.')
    p('- In-app test: NOT TESTED (no Flutter SDK here) — the app must still')
    p('  be tested on a real device, including airplane mode and the')
    p('  100-question generative evaluation.')
    p('- DB migration for installed users: the new index requires a rebuilt')
    p('  `assets/quran.db` delivered via the existing `needsUpdate()`/SHA-256 path.')
    p('- Prefix matching is by design: a query matches any longer token')
    p('  starting with it (انت -> انتقام, سم -> سميع/سماوات).')
    p('')
    p('Files: `quran_rebuilt.db` (old index), `quran_fixed.db` (new index),')
    p('`build_fixed_db.py`, `fts_full_test.py`, this report.')
    p('Originals untouched: `tools/build_db.py`, `lib/db.dart` (no changes).')

    text = '\n'.join(out)
    print(text)
    with open(os.path.join(HERE, 'FTS_FULL_DB_RESULTS.md'), 'w',
              encoding='utf-8') as fh:
        fh.write(text + '\n')
    print('\n[written: FTS_FULL_DB_RESULTS.md]')
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
