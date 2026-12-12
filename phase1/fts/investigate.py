#!/usr/bin/env python3
"""Phase 1 — follow-up investigation of full-DB anomalies.

Questions raised by the first full-DB run (fts_full_test.py):
  A. Regression losses (old+new-query vs new+new-query): which ayahs are
     lost for موسى/يوم/قال/الصبر/كتاب/الجنة/ربنا/الارض, and which old
     tokens matched them? Quran-text column vs tafsir column?
  B. بالصلاة: which 5 ayahs are lost (340 -> 335)? فالغيب: which 1 (140 -> 139)?
  C. بصلاة: which 3 ayahs hit, which column/token?
  D. Prefix-extension hits: فالغيب -> غيبة? كانت -> كانتا? (exact tokens)
  E. Tafsir LIKE counts were inflated by duplicate ayah ids (one row per
     tafsir source) — recompute with DISTINCT and diff sets vs FTS.
  F. Do the FP stems occur standalone? انت (أنت), سم, تابا as bare tokens?
  G. Proper OLD+OLD timings (the first run recorded 0.00 for some rows).

Stdlib only. Prints findings; does not write the report (the main test
script is updated afterwards with the corrected logic).
"""
import os
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')
from fts_test import (norm, search_expr_new, search_expr_old,
                      tafsir_expr_new, search_tafsir_like_old,
                      term_variants_new)

OLD = sqlite3.connect(os.path.join(HERE, 'quran_rebuilt.db'))
NEW = sqlite3.connect(os.path.join(HERE, 'quran_fixed.db'))


def ref(con, gid):
    s, a = con.execute('SELECT surah, ayah FROM ayahs WHERE id=?',
                       (gid,)).fetchone()
    return '%d:%d' % (s, a)


def q(con, query, expr_fn):
    n = norm(query)
    expr = expr_fn(n)
    return [r[0] for r in con.execute(
        'SELECT a.id FROM ayahs_fts JOIN ayahs a ON a.id=ayahs_fts.rowid '
        'WHERE ayahs_fts MATCH ? ORDER BY rank', (expr,))]


def cols(con, gid):
    return con.execute(
        'SELECT norm, tafsir FROM ayahs_fts WHERE rowid=?', (gid,)).fetchone()


def match_tokens(norm_col, tafsir_col, query):
    """(token, column) pairs the query variants prefix-match."""
    out = []
    for t in norm(query).split(' '):
        for v in term_variants_new(t):
            for tok in (norm_col or '').split(' '):
                if tok.startswith(v):
                    out.append((tok, 'norm'))
            for tok in (tafsir_col or '').split(' '):
                if tok.startswith(v):
                    out.append((tok, 'tafsir'))
    return sorted(set(out))


print('=== A. Regression: lost ayahs (old-index+new-query MINUS new-index+new-query) ===')
for query in ['موسى', 'يوم', 'قال', 'الصبر', 'كتاب', 'الجنة', 'ربنا',
              'الارض', 'ما', 'كان', 'كل']:
    o_old = set(q(OLD, query, search_expr_old))   # shipped behaviour
    o_new = set(q(OLD, query, search_expr_new))
    n_new = set(q(NEW, query, search_expr_new))
    lost = sorted(o_new - n_new)
    gained = sorted(n_new - o_new)
    print('\n%s: shipped(old+old)=%d  old+new=%d  new+new=%d  lost=%d gained=%d'
          % (query, len(o_old), len(o_new), len(n_new), len(lost),
             len(gained)))
    # mechanism: for up to 6 lost ayahs, show the OLD tokens that matched
    for gid in lost[:6]:
        on, ot = cols(OLD, gid)
        nn, nt = cols(NEW, gid)
        old_hits = match_tokens(on, ot, query)
        new_hits = match_tokens(nn, nt, query)
        gone = sorted(set(t for t, _ in old_hits) -
                      set(t for t, _ in new_hits))
        print('  lost %s  old-match=%s  gone-tokens=%s'
              % (ref(OLD, gid), old_hits, gone))

print('\n=== B. Required queries: lost ayahs old+new -> new+new ===')
for query in ['بالصلاة', 'فالغيب']:
    o_new = set(q(OLD, query, search_expr_new))
    n_new = set(q(NEW, query, search_expr_new))
    for gid in sorted(o_new - n_new):
        on, ot = cols(OLD, gid)
        nn, nt = cols(NEW, gid)
        gone = sorted(set(t for t, _ in match_tokens(on, ot, query)) -
                      set(t for t, _ in match_tokens(nn, nt, query)))
        print('%s lost %s  gone-tokens=%s  old-match=%s'
              % (query, ref(OLD, gid), gone, match_tokens(on, ot, query)))

print('\n=== C. بصلاة: the 3 hits ===')
for gid in q(NEW, 'بصلاة', search_expr_new):
    nn, nt = cols(NEW, gid)
    print('%s  match=%s' % (ref(NEW, gid), match_tokens(nn, nt, 'بصلاة')))
print('old+old بصلاة:', len(q(OLD, 'بصلاة', search_expr_old)),
      ' old+new:', len(q(OLD, 'بصلاة', search_expr_new)))

print('\n=== D. Prefix-extension hits (exact matching tokens) ===')
for query, probe_ids in [('فالغيب', None), ('كانت', None)]:
    ids = q(NEW, query, search_expr_new)
    ext = {}
    for gid in ids:
        nn, nt = cols(NEW, gid)
        for tok, col in match_tokens(nn, nt, query):
            # token longer than every variant it matches = extension
            vs = [v for t in norm(query).split(' ')
                  for v in term_variants_new(t) if tok.startswith(v)]
            if all(len(tok) > len(v) for v in vs):
                ext.setdefault(tok, []).append(ref(NEW, gid))
    print('%s: %d hits; extension tokens (token: #ayahs, examples):' %
          (query, len(ids)))
    for tok, refs in sorted(ext.items(), key=lambda kv: -len(kv[1]))[:10]:
        print('  %s: %d e.g. %s' % (tok, len(refs), refs[:5]))

print('\n=== E. Tafsir LIKE (DISTINCT) vs FTS sets ===')
for query in ['بالصلاة', 'الصابرين', 'انت', 'زكاة', 'سم', 'الغيب',
              'زكاه', 'الصلاه']:
    like = set(search_tafsir_like_old(NEW, query))
    n = norm(query)
    fts = set(r[0] for r in NEW.execute(
        'SELECT a.id FROM ayahs_fts JOIN ayahs a ON a.id=ayahs_fts.rowid '
        'WHERE ayahs_fts MATCH ? ORDER BY rank', (tafsir_expr_new(n),)))
    print('%s: LIKE-distinct=%d FTS=%d  LIKE-only=%d FTS-only=%d'
          % (query, len(like), len(fts), len(like - fts), len(fts - like)))
    if like - fts:
        ex = sorted(like - fts)[:5]
        print('   LIKE-only e.g.: %s' % [ref(NEW, g) for g in ex])
    if fts - like and query in ('الصابرين', 'زكاة'):
        ex = sorted(fts - like)[:5]
        print('   FTS-only e.g.: %s' % [ref(NEW, g) for g in ex])

print('\n=== F. Do FP stems occur as standalone original tokens? ===')
for stem in ['انت', 'سم', 'تابا', 'موسى', 'يوم', 'قال']:
    n_old = NEW.execute(
        "SELECT COUNT(*) FROM ayahs_fts WHERE norm LIKE ?",
        ('%' + stem + '%',)).fetchone()[0]
    # exact token count in norm column (space-delimited)
    cnt = 0
    for (nc,) in NEW.execute('SELECT norm FROM ayahs_fts'):
        if stem in nc.split(' '):
            cnt += 1
    print('%s: ayahs with exact token in norm column: %d' % (stem, cnt))

print('\n=== G. Timings OLD+OLD vs NEW+NEW (5 runs, ms) ===')
for query in ['بالصلاة', 'والمؤمنين', 'فالغيب', 'للصابرين', 'انت', 'سم',
              'تابا', 'الصلاة', 'موسى', 'يوم', 'بالصلاة والزكاة']:
    def run_old():
        return q(OLD, query, search_expr_old)
    def run_new():
        return q(NEW, query, search_expr_new)
    for label, fn in (('old+old', run_old), ('new+new', run_new)):
        ts = []
        for _ in range(5):
            t0 = time.perf_counter()
            fn()
            ts.append((time.perf_counter() - t0) * 1000)
        print('%-18s %-8s mean %.2f max %.2f' % (query, label,
              sum(ts) / len(ts), max(ts)))
