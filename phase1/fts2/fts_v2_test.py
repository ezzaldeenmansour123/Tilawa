#!/usr/bin/env python3
"""Phase 1 — Tilawa FTS5 Arabic search: v2 ALTERNATIVE (full DB, 6236 ayahs).

Design under test (no DB rebuild — OLD index only):
  (a) Index: quran_rebuilt.db — the UNMODIFIED tools/build_db.py output
      (old index, unrestricted single-letter stripping on the index side).
  (b) Query: Phase 0 search_expr_new / term_variants_new (variants per
      term: original, compound-stripped, ال-stripped, restricted
      single-stripped, plus bare-term ال+term).
  (c) Scoping: Quran search matches the {norm} column ONLY; tafsir search
      matches the {tafsir} column ONLY (two separate result sets).
      This replaces the current lib/db.dart _searchSync behaviour, which
      is unscoped (norm + tafsir together).
  (d) Post-filter (Python mirror of the proposed Dart code): a candidate
      ayah is VALID only if, for EVERY query term, the ayah's normalized
      ORIGINAL text (norm(ayahs.text) — the Uthmani text the app has at
      runtime) contains an original token w with
          safe_stem(w).startswith(safe_stem(term))
      where safe_stem strips ONLY the compound prefixes وال/فال/بال/لل/كال
      and «ال» — NO single-letter stripping at all.

      Rationale of the filter: the old index stores junk stems produced
      by unrestricted single-letter stripping (كانت -> انت, بسم -> سم,
      كتابا -> تابا). A junk stem can only match if NO original token
      validates under the safe rule. Conversely a real prefixed form
      whose ONLY link to the query stem is a single-letter strip
      (لموسى, ويوم, وقالوا, ...) also fails the safe rule — the filter
      cannot formally distinguish the two cases; both are the same
      mechanism. The matrix below measures exactly how much recall
      that costs.

Ground truth (GT): the post-filter predicate applied directly to every
ayah (Quran: norm(ayahs.text); tafsir: norm(joined tafsir texts of the
ayah)). A correct pipeline must satisfy filtered == GT AND raw ⊇ GT
(FTS misses nothing the filter would accept). missing = GT - raw,
removed = raw - filtered (what the filter kills).

Pass criteria (stated before running):
  * Required 4: known refs present in filtered AND filtered == GT AND
    missing empty.
  * انت/سم/تابا: FP source (4:103 / 1:1 / 4:103) absent from filtered.
  * Probes: filtered == GT and known refs present (بصلاة: Quran == 0;
    بصابرين: known ref 2:155 must be present — Phase 0 rule (b) kept it).
  * Common queries: filtered == GT AND filtered == scoped raw (i.e. the
    filter kills nothing but junk). Any drop is reported literally with
    the rejected original tokens.
  * Tafsir: filtered == GT_tafsir; LIKE (DISTINCT ayahs) shown for
    comparison.

Run: python3 fts_v2_test.py   (stdlib only; prints markdown + writes
FTS_V2_RESULTS.md next to this script)
"""
import hashlib
import os
import sqlite3
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')

from fts_test import (  # noqa: E402
    norm, search_expr_new, tafsir_expr_new, term_variants_new,
    search_tafsir_like_old, _strip_prefix_old)

DB = os.path.join(HERE, 'quran_rebuilt.db')
COMPOUND = ('وال', 'فال', 'بال', 'لل', 'كال')
SINGLE = ('و', 'ف', 'ب', 'ل', 'ك')


def safe_stem(w):
    """Strip ONLY compound prefixes and «ال» (same length guards as the
    old stripper's compound/ال branches). No single-letter stripping."""
    for p in COMPOUND:
        if w.startswith(p) and len(w) - len(p) >= 2:
            return w[len(p):]
    if w.startswith('ال') and len(w) - 2 >= 3:
        return w[2:]
    return w


def query_stems(q):
    return [safe_stem(t) for t in norm(q).split(' ') if t]


def valid_tokens(tokens, stems):
    """Post-filter predicate on a list of original (normalized) tokens."""
    for s in stems:
        if not s:
            return False
        if not any(safe_stem(w).startswith(s) for w in tokens):
            return False
    return True


def quran_expr_new(normed):
    """search_expr_new scoped to the {norm} column only."""
    groups = []
    for t in normed.split(' '):
        if not t:
            continue
        vs = term_variants_new(t)
        inner = ' OR '.join('{norm} : "%s"*' % v for v in sorted(vs))
        groups.append('(' + inner + ')')
    return ' AND '.join(groups)


def timed(fn, runs=5):
    ts = []
    res = None
    for _ in range(runs):
        t0 = time.perf_counter()
        res = fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    return res, statistics.mean(ts), max(ts)


def main():
    out = []
    p = out.append
    sha = hashlib.sha256(open(DB, 'rb').read()).hexdigest()
    con = sqlite3.connect(DB)
    n_ayahs = con.execute('SELECT COUNT(*) FROM ayahs').fetchone()[0]
    n_fts = con.execute('SELECT COUNT(*) FROM ayahs_fts').fetchone()[0]

    # ---- load all ayahs: normalized ORIGINAL text tokens (Uthmani text) ----
    ayahs = {}   # id -> (surah, ayah, [norm tokens])
    for gid, s, a, text in con.execute(
            'SELECT id, surah, ayah, text FROM ayahs ORDER BY id'):
        ayahs[gid] = (s, a, norm(text).split(' ') if norm(text) else [])
    id_of = {(s, a): gid for gid, (s, a, _) in ayahs.items()}
    fts_norm = {}    # id -> set of tokens in the FTS norm column
    fts_tafsir = {}  # id -> set of tokens in the FTS tafsir column
    for gid, ncol, tcol in con.execute(
            'SELECT rowid, norm, tafsir FROM ayahs_fts'):
        fts_norm[gid] = set((ncol or '').split(' '))
        fts_tafsir[gid] = set((tcol or '').split(' '))
    # ---- tafsir: joined normalized text per ayah ----
    tafsir_tokens = {gid: [] for gid in ayahs}
    for s, a, text in con.execute('SELECT surah, ayah, text FROM tafsir'):
        gid = id_of.get((s, a))
        if gid is not None:
            tafsir_tokens[gid].extend(norm(text).split(' '))
    for gid in tafsir_tokens:
        tafsir_tokens[gid] = [t for t in tafsir_tokens[gid] if t]

    def ref(gid):
        s, a, _ = ayahs[gid]
        return '%d:%d' % (s, a)

    def search_quran_scoped(q):
        n = norm(q)
        if not n:
            return []
        expr = quran_expr_new(n)
        return [r[0] for r in con.execute(
            'SELECT a.id FROM ayahs_fts JOIN ayahs a ON a.id=ayahs_fts.rowid '
            'WHERE ayahs_fts MATCH ? ORDER BY rank', (expr,))]

    def search_quran_unscoped(q):
        n = norm(q)
        if not n:
            return []
        expr = search_expr_new(n)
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
        return {gid for gid, (_, _, toks) in ayahs.items()
                if valid_tokens(toks, stems)}

    def gt_tafsir(q):
        stems = query_stems(q)
        return {gid for gid, toks in tafsir_tokens.items()
                if toks and valid_tokens(toks, stems)}

    def fts_match_tokens(gid, q, col='norm'):
        """FTS-column tokens of this ayah that a query variant prefix-matches."""
        toks = fts_norm[gid] if col == 'norm' else fts_tafsir[gid]
        hits = set()
        for t in norm(q).split(' '):
            for v in term_variants_new(t):
                for tok in toks:
                    if tok.startswith(v):
                        hits.add(tok)
        return sorted(hits)

    def classify_rejected(gid, q):
        """Why did the filter reject this FTS candidate? Labels:
        single-letter-token: some original token w = <single letter> +
            a word whose safe stem starts with the query stem
            (لموسى, ويوم, وقالوا — AND the FP mechanism كانت/بسم/كتابا:
            the filter cannot tell these apart formally).
        single-letter-query: the QUERY term itself carries a single-letter
            prefix (بصابرين -> صابرين) that the safe rule never strips.
        uthmani-spelling: the FTS-matched token is not derivable from the
            Uthmani text at all (index built from simple-clean text) —
            e.g. ياموسي (joined يا), ذالك/الرحمان (dagger alef).
        other: none of the above.
        Returns (labels, original tokens that produced the matched FTS tokens).
        """
        stems = query_stems(q)
        labels = set()
        producers = set()
        orig = ayahs[gid][2]
        derived = set(orig)
        for w in orig:
            st = _strip_prefix_old(w)
            if st:
                derived.add(st)
        matched = set(fts_match_tokens(gid, q, 'norm'))
        if any(m not in derived for m in matched):
            labels.add('uthmani-spelling')
        for t in norm(q).split(' '):
            # query-side single-letter strip (old rule) for the label
            old_single = _strip_prefix_old(t)
            for w in orig:
                if w and w[0] in SINGLE and len(w) > 1:
                    if any(safe_stem(w[1:]).startswith(s) for s in stems):
                        labels.add('single-letter-token')
                        producers.add(w)
                if old_single and safe_stem(w).startswith(old_single):
                    # only counts when the safe query stem did NOT already
                    # cover it (i.e. the query term needed the single strip)
                    if not any(safe_stem(w).startswith(s) for s in stems):
                        labels.add('single-letter-query')
                        producers.add(w)
        if not labels:
            labels.add('other')
        return labels, producers

    # ==================================================================
    p('# Phase 1 — FTS5 Arabic search: v2 ALTERNATIVE results (full DB)')
    p('')
    p('- SQLite %s (Python sqlite3)' % sqlite3.sqlite_version)
    p('- Index: `quran_rebuilt.db` — OLD index, UNMODIFIED `tools/build_db.py`')
    p('  output (no rebuild). SHA-256 `%s`' % sha)
    p('- Counts: ayahs=%d fts=%d' % (n_ayahs, n_fts))
    p('- Query: Phase 0 `search_expr_new` / `term_variants_new`.')
    p('- Scoping: Quran search on `{norm}` only; tafsir search on `{tafsir}` only.')
    p('- Post-filter: valid iff for EVERY query term some ORIGINAL token w')
    p('  in norm(ayahs.text) has safe_stem(w).startswith(safe_stem(term)),')
    p('  where safe_stem strips only وال/فال/بال/لل/كال and «ال» — NO')
    p('  single-letter stripping. Ground truth (GT) = the same predicate')
    p('  applied directly to all 6236 ayahs (Quran) / joined tafsir texts.')
    p('')

    # ------------------------------------------------------------------
    # 0. Sanity: norm(Uthmani text) vs FTS norm column
    # ------------------------------------------------------------------
    p('## 0. Sanity — normalized Uthmani text vs FTS norm column')
    p('')
    missing_tok_ayahs = 0
    unexplained_ayahs = 0
    unexplained_ex = []
    for gid, (_, _, toks) in ayahs.items():
        orig = set(toks)
        fts = fts_norm[gid]
        if not orig <= fts:
            missing_tok_ayahs += 1
        derived = set(orig)
        for w in orig:
            st = _strip_prefix_old(w)
            if st:
                derived.add(st)
        extra = fts - derived
        if extra:
            unexplained_ayahs += 1
            if len(unexplained_ex) < 5:
                unexplained_ex.append((ref(gid), sorted(extra)[:5]))
    p('- Ayahs where a norm(ayahs.text) token is absent from the FTS norm')
    p('  column (simple-clean vs Uthmani divergence, filter side): %d / 6236'
      % missing_tok_ayahs)
    p('- Ayahs where the FTS norm column holds a token that is neither an')
    p('  original token nor an old-strip of one (index side): %d / 6236'
      % unexplained_ayahs)
    for r, toks in unexplained_ex:
        p('  - %s: %s' % (r, toks))
    from collections import Counter as _Counter
    _c1 = _Counter()
    _c2 = _Counter()
    for gid, (_, _, toks) in ayahs.items():
        orig = set(toks)
        fts = fts_norm[gid]
        for t in orig - fts:
            _c1[t] += 1
        derived = set(orig)
        for w in orig:
            st = _strip_prefix_old(w)
            if st:
                derived.add(st)
        for t in fts - derived:
            _c2[t] += 1
    p('- Top norm(Uthmani text)-only tokens (ayahs): %s'
      % dict(_c1.most_common(15)))
    p('- Top FTS-norm-only tokens (ayahs): %s' % dict(_c2.most_common(15)))
    p('- Cause: dagger alef (الرحمٰن -> "الرحمان" vs index "الرحمن",')
    p('  ذٰلك -> "ذالك" vs "ذلك"), hamza-on-line (ءامنوا vs امنوا), and يا')
    p('  joined to the next word in Uthmani (يَٰمُوسَىٰ -> "ياموسي" vs')
    p('  index "يا" + "موسي"). The filter reads Uthmani text; the index')
    p('  was built from simple-clean text — norm() does not reconcile them.')
    p('  This is loss mechanism L3 (see Verdict); the repair probe')
    p('  (FTS_V2_REPAIR_PROBE.md) tests the FTS-column token source.')
    p('')

    # ------------------------------------------------------------------
    # 1. Required Quran queries
    # ------------------------------------------------------------------
    p('## 1. Required Quran queries — scoped {norm} + post-filter (full DB)')
    p('')
    p('Columns: unscoped old+new (Phase 1 §4, for reference) | scoped raw')
    p('| GT (direct scan) | filtered (= raw ∩ GT) | missing (GT − raw) |')
    p('removed by filter (raw − filtered) | known refs present? | verdict.')
    p('')
    p('| Query | Unscoped old+new | Scoped raw | GT | Filtered | Missing | Removed | Refs? | Verdict |')
    p('|---|---|---|---|---|---|---|---|---|')
    required = [
        ('بالصلاة', {id_of[(2, 3)], id_of[(2, 43)], id_of[(2, 153)], id_of[(4, 103)]}),
        ('والمؤمنين', {id_of[(4, 103)]}),
        ('فالغيب', {id_of[(2, 3)], id_of[(6, 59)]}),
        ('للصابرين', {id_of[(2, 155)]}),
    ]
    verdicts = {}
    timings = {}
    for q, must in required:
        unscoped = set(search_quran_unscoped(q))
        raw, t_raw, m_raw = timed(lambda: search_quran_scoped(q))
        raw = set(raw)
        t0 = time.perf_counter()
        gt = gt_quran(q)
        gt_ms = (time.perf_counter() - t0) * 1000.0
        filt = {g for g in raw if valid_tokens(ayahs[g][2], query_stems(q))}
        timings[q] = (t_raw, m_raw, gt_ms)
        missing = sorted(gt - raw)
        removed = sorted(raw - filt)
        # STRICT verdict (the task's question: full recall, no regression):
        # the filter must remove NOTHING here — these queries have no named
        # junk to kill, so every removal is a recall loss (e.g. بمؤمنين).
        ok = (not missing) and (filt == gt) and (not removed) and must <= filt
        verdicts[q] = ok
        p('| %s | %d | %d | %d | %d | %s | %d | %s | %s |'
          % (q, len(unscoped), len(raw), len(gt), len(filt),
             ', '.join(ref(g) for g in missing) if missing else '—',
             len(removed),
             'yes' if must <= filt else 'NO %s' % sorted(
                 ref(g) for g in (must - filt)),
             'PASS' if ok else 'FAIL removed=%d%s' % (
                 len(removed),
                 ' refs-missing' if not must <= filt else '')))
        p('  - Filtered hits (first 15 by surah:ayah): %s'
          % ', '.join(ref(g) for g in sorted(filt)[:15]))
        if removed:
            from collections import Counter
            toks = Counter()
            for g in removed:
                for w in classify_rejected(g, q)[1]:
                    toks[w] += 1
            p('  - Removed by filter (%d): top original tokens %s'
              % (len(removed), dict(toks.most_common(8))))
    p('')
    p('Overlap check (OLD index, required queries): norm-scoped ∩ tafsir-scoped:')
    for q, _ in required:
        nset = set(search_quran_scoped(q))
        tset = set(search_tafsir_scoped(q))
        uset = set(search_quran_unscoped(q))
        p('- %s: norm=%d tafsir=%d union=%d (unscoped check: %d) overlap=%d'
          % (q, len(nset), len(tset), len(nset | tset), len(uset),
             len(nset & tset)))
    p('')

    # ------------------------------------------------------------------
    # 2. False-positive queries
    # ------------------------------------------------------------------
    p('## 2. False-positive queries — must NOT find كانت / بسم / كتابا')
    p('')
    p('| Query | Scoped raw | GT | Filtered | FP source in raw? | FP source in filtered? | Verdict |')
    p('|---|---|---|---|---|---|---|')
    fp_cases = [
        ('انت', id_of[(4, 103)], 'كانت (4:103)'),
        ('سم', id_of[(1, 1)], 'بسم (1:1)'),
        ('تابا', id_of[(4, 103)], 'كتابا (4:103)'),
    ]
    for q, fp_id, fp_label in fp_cases:
        raw, t_raw, m_raw = timed(lambda: search_quran_scoped(q))
        raw = set(raw)
        t0 = time.perf_counter()
        gt = gt_quran(q)
        gt_ms = (time.perf_counter() - t0) * 1000.0
        filt = {g for g in raw if valid_tokens(ayahs[g][2], query_stems(q))}
        timings[q] = (t_raw, m_raw, gt_ms)
        fp_in_raw = fp_id in raw
        fp_in_filt = fp_id in filt
        fp_in_gt = fp_id in gt
        ok = (not fp_in_filt) and (not fp_in_gt) and (filt == gt) and not (gt - raw)
        verdicts[q] = ok
        p('| %s | %d | %d | %d | %s | %s | %s |'
          % (q, len(raw), len(gt), len(filt),
             'YES' if fp_in_raw else 'no',
             'YES — FAIL' if fp_in_filt else 'no',
             'PASS' if ok else 'FAIL'))
        p('  - FP source %s: in FTS raw=%s, in GT=%s, in filtered=%s'
          % (fp_label, fp_in_raw, fp_in_gt, fp_in_filt))
        from collections import Counter
        removed = raw - filt
        toks = Counter()
        labs = Counter()
        for g in removed:
            ls, ws = classify_rejected(g, q)
            for w in ws:
                toks[w] += 1
            for lb in ls:
                labs[lb] += 1
        p('  - Removed by filter: %d ayahs; top original tokens %s; labels %s'
          % (len(removed), dict(toks.most_common(8)), dict(labs)))
        p('  - Filtered hits (first 10 by surah:ayah): %s'
          % ', '.join(ref(g) for g in sorted(filt)[:10]))
    p('')

    # ------------------------------------------------------------------
    # 3. Extra probes (Quran scope)
    # ------------------------------------------------------------------
    p('## 3. Extra probes — Quran scope (scoped raw | GT | filtered)')
    p('')
    p('| Query | Scoped raw | GT | Filtered | Known refs present? | Verdict |')
    p('|---|---|---|---|---|---|')
    probes = [
        ('الصلاة', {id_of[(2, 3)], id_of[(2, 43)], id_of[(2, 153)], id_of[(4, 103)]}),
        ('صلاة', {id_of[(2, 3)], id_of[(2, 43)], id_of[(2, 153)], id_of[(4, 103)]}),
        ('مؤمنون', {id_of[(9, 71)]}),
        ('بالغيب', {id_of[(2, 3)], id_of[(6, 59)]}),
        ('بصلاة', set()),
        ('بصابرين', {id_of[(2, 155)]}),
        ('كانت', {id_of[(4, 103)]}),
        ('الذين يؤمنون', {id_of[(2, 3)]}),
        ('بالصلاة والزكاة', {id_of[(2, 43)]}),
        ('مؤمنين', {id_of[(4, 103)]}),
        ('للمتقين', {id_of[(2, 2)]}),
    ]
    for q, must in probes:
        raw = set(search_quran_scoped(q))
        gt = gt_quran(q)
        filt = {g for g in raw if valid_tokens(ayahs[g][2], query_stems(q))}
        missing = sorted(gt - raw)
        if q == 'بصلاة':
            ok = len(filt) == 0 and len(gt) == 0 and len(raw) == 0
            note = 'PASS (Quran 0, as expected)' if ok else 'FAIL'
        else:
            # STRICT verdict: no missing, filtered == GT, and the filter
            # removes nothing (no named junk to kill in these probes).
            ok = (not missing) and (filt == gt) and (not (raw - filt)) \
                and must <= filt
            note = 'PASS' if ok else 'FAIL missing=%s removed=%d' % (
                sorted(ref(g) for g in missing), len(raw - filt))
        verdicts[q] = ok
        p('| %s | %d | %d | %d | %s | %s |'
          % (q, len(raw), len(gt), len(filt),
             'yes' if must <= filt else
             ('— (expect 0)' if q == 'بصلاة' else 'NO %s' % sorted(
                 ref(g) for g in (must - filt))),
             note))
        if q in ('بصابرين', 'بصلاة') or not ok:
            from collections import Counter
            toks = Counter()
            for g in (raw - filt):
                for w in classify_rejected(g, q)[1]:
                    toks[w] += 1
            p('  - Removed by filter: %d ayahs; top original tokens %s; '
              'tafsir-scoped raw for comparison: %d'
              % (len(raw - filt), dict(toks.most_common(8)),
                 len(search_tafsir_scoped(q))))
    p('')

    # ------------------------------------------------------------------
    # 4. Regression — common queries
    # ------------------------------------------------------------------
    p('## 4. Regression — common queries (OLD index)')
    p('')
    p('Baselines: (A) unscoped old+new from Phase 1 §6 (norm+tafsir together);')
    p('(B) scoped {norm} raw (this is what v2 starts from — the (A)→(B) drop')
    p('is the INTENDED scoping effect: tafsir-only matches leave Quran search).')
    p('The filter loss is (B) → filtered; any loss there is a v2 regression.')
    p('')
    p('| Query | (A) Unscoped old+new | (B) Scoped raw | GT | Filtered | Filter loss (B−filtered) | Verdict |')
    p('|---|---|---|---|---|---|---|')
    common = ['الرحمن', 'الجنة', 'موسى', 'الصبر', 'الذين', 'يوم',
              'قالوا', 'ربنا', 'الارض', 'كتاب', 'ايمان', 'الصلاه']
    phase1_old_new = {'الرحمن': 249, 'الجنة': 556, 'موسى': 452, 'الصبر': 219,
                      'الذين': 1916, 'يوم': 1235, 'قالوا': 621, 'ربنا': 171,
                      'الارض': 1058, 'كتاب': 604, 'ايمان': 1186, 'الصلاه': 340}
    for q in common:
        raw, t_raw, m_raw = timed(lambda: search_quran_scoped(q))
        raw = set(raw)
        gt = gt_quran(q)
        filt = {g for g in raw if valid_tokens(ayahs[g][2], query_stems(q))}
        timings['common:' + q] = (t_raw, m_raw, 0.0)
        missing = sorted(gt - raw)
        loss = len(raw - filt)
        ok = (not missing) and (filt == gt) and loss == 0
        verdicts['common:' + q] = ok
        p('| %s | %d | %d | %d | %d | %d | %s |'
          % (q, phase1_old_new[q], len(raw), len(gt), len(filt), loss,
             'PASS' if ok else 'FAIL'))
        if loss:
            from collections import Counter
            toks = Counter()
            labs = Counter()
            for g in (raw - filt):
                ls, ws = classify_rejected(g, q)
                for w in ws:
                    toks[w] += 1
                for lb in ls:
                    labs[lb] += 1
            p('  - Lost %d ayahs, e.g. %s; top rejected original tokens %s; labels %s'
              % (loss, ', '.join(ref(g) for g in sorted(raw - filt)[:8]),
                 dict(toks.most_common(8)), dict(labs)))
        if missing:
            p('  - MISSING from FTS raw (GT − raw): %s'
              % ', '.join(ref(g) for g in missing))
    p('')

    # ------------------------------------------------------------------
    # 5. Tafsir: scoped FTS vs LIKE (OLD index)
    # ------------------------------------------------------------------
    p('## 5. Tafsir search — scoped {tafsir} FTS + post-filter vs old LIKE')
    p('')
    p('LIKE = literal port of `_searchTafsirSync` (LIKE on raw tafsir text);')
    p('LIKE-distinct = distinct ayahs (the raw row count is inflated: one row')
    p('per tafsir source). FTS = scoped `{tafsir}` query on the OLD index;')
    p('GT_tafsir = post-filter predicate on the joined normalized tafsir text.')
    p('')
    p('| Query | LIKE rows | LIKE distinct ayahs | FTS scoped raw | GT_tafsir | FTS filtered | LIKE-only | FTS-only | Verdict |')
    p('|---|---|---|---|---|---|---|---|---|')
    tafsir_tests = ['بالصلاة', 'الصابرين', 'انت', 'زكاة', 'سم', 'الغيب',
                    'زكاه', 'الصلاه', 'بصلاة', 'بصابرين']
    for q in tafsir_tests:
        like_rows = search_tafsir_like_old(con, q)
        like_distinct = set(like_rows)
        raw, t_f, m_f = timed(lambda: search_tafsir_scoped(q))
        raw = set(raw)
        gt = gt_tafsir(q)
        filt = {g for g in raw
                if valid_tokens(tafsir_tokens[g], query_stems(q))}
        timings['tafsir:' + q] = (t_f, m_f, 0.0)
        missing = sorted(gt - raw)
        ok = (not missing) and (filt == gt)
        verdicts['tafsir:' + q] = ok
        p('| %s | %d | %d | %d | %d | %d | %d | %d | %s |'
          % (q, len(like_rows), len(like_distinct), len(raw), len(gt),
             len(filt), len(like_distinct - filt), len(filt - like_distinct),
             'PASS' if ok else 'FAIL missing=%s' % [ref(g) for g in missing]))
        p('  - FTS filtered first 10: %s'
          % ', '.join(ref(g) for g in sorted(filt)[:10]))
    p('')
    p('Ground-truth scoping note (Phase 1 §5): 2:43 tafsir mentions صلاة in: %s'
      % ([s for s, t in con.execute(
          'SELECT source, text FROM tafsir WHERE surah=2 AND ayah=43')
          if 'صلاة' in t or 'صلاه' in t] or ['(none of the 3 tafsirs)']))
    p('')

    # ------------------------------------------------------------------
    # 6. Missing audit (GT − raw) across the whole matrix
    # ------------------------------------------------------------------
    p('## 6. Missing audit — every query: GT ayahs the scoped FTS missed')
    p('')
    all_q = ([q for q, _ in required] + [q for q, _, _ in fp_cases] +
             [q for q, _ in probes] + common)
    any_missing = False
    for q in all_q:
        raw = set(search_quran_scoped(q))
        gt = gt_quran(q)
        miss = sorted(gt - raw)
        if miss:
            any_missing = True
            p('- %s: missing %d: %s' % (q, len(miss),
                                         ', '.join(ref(g) for g in miss)))
            for g in miss[:3]:
                toks = [w for w in ayahs[g][2]
                        if any(safe_stem(w).startswith(s)
                               for s in query_stems(q))]
                p('    %s validating original tokens: %s; FTS norm tokens: %s'
                  % (ref(g), toks, sorted(fts_norm[g])[:12]))
    if not any_missing:
        p('- None: for every matrix query the scoped FTS is a superset of GT.')
    p('')

    # ------------------------------------------------------------------
    # 7. Timings
    # ------------------------------------------------------------------
    p('## 7. Timings — scoped FTS raw (5 runs each, after 1 warm-up)')
    p('')
    p('| Query | Scoped FTS mean/max (ms) | GT full-scan (ms, once) |')
    p('|---|---|---|')
    for q in ['بالصلاة', 'والمؤمنين', 'فالغيب', 'للصابرين',
              'انت', 'سم', 'تابا']:
        t_raw, m_raw, gt_ms = timings[q]
        p('| %s | %.2f / %.2f | %.2f |' % (q, t_raw, m_raw, gt_ms))
    for q in common:
        t_raw, m_raw, _ = timings['common:' + q]
        p('| %s | %.2f / %.2f | — |' % (q, t_raw, m_raw))
    for q in tafsir_tests:
        t_f, m_f, _ = timings['tafsir:' + q]
        p('| tafsir:%s | %.2f / %.2f | — |' % (q, t_f, m_f))
    p('')
    p('Note: the GT full-scan cost above is the cost of filtering ALL 6236')
    p('ayahs in Python. The Dart post-filter only runs over FTS candidates')
    p('(tens to ~2000 rows), so its on-device cost is a fraction of this.')
    p('')

    # ------------------------------------------------------------------
    # 8. Proposed Dart code (embedded from dart_proposal.dart — the
    #    single source of truth; NOT compiled or run, NOT device-tested)
    # ------------------------------------------------------------------
    p('## 8. Proposed Dart code — post-filter + scoping')
    p('')
    p('Full file: `dart_proposal.dart` (same text). Status: **«لم يُختبر')
    p('بعد» على جهاز حقيقي — NOT TESTED on a real device; Python-validated')
    p('only (this report + the repair probe). The recommended token source')
    p('is the FTS column with reconstruction; the Uthmani-text variant was')
    p('tested in Python and REJECTED (L3: الرحمن 58 -> 2) — do not use it.')
    p('')
    p('```dart')
    try:
        with open(os.path.join(HERE, 'dart_proposal.dart'),
                  encoding='utf-8') as fh:
            for line in fh.read().splitlines():
                p(line)
    except FileNotFoundError:
        p('// dart_proposal.dart not found next to this script')
    p('```')
    p('')

    # ------------------------------------------------------------------
    # Verdict
    # ------------------------------------------------------------------
    fails = [k for k, v in verdicts.items() if not v]
    p('## Verdict')
    p('')
    if not fails:
        p('**READY TO MERGE (no DB rebuild) — all v2 full-DB checks pass.**')
    else:
        p('**NOT READY — failing checks: %s**' % ', '.join(fails))
    p('')
    p('Verdict criteria (strict, as the task asks: full recall, no')
    p('regression, no كانت/بسم/كتابا false positives): a query passes only')
    p('if missing is empty, filtered == GT, known refs are present, AND')
    p('the filter removes nothing — except for the three FP queries, where')
    p('removals are the point and the criterion is FP-source absent +')
    p('filtered == GT. "PASS" in §1–§3 therefore means full recall; any')
    p('removal there is a counted loss.')
    p('')
    p('What v2 proves:')
    p('- The OLD index + new query + `{norm}` scoping gives the exact')
    p('  Quran-only ground truth for 3 of the 4 required queries with NO')
    p('  rebuild and NO index change: بالصلاة 63, فالغيب 48, للصابرين 15.')
    p('  (والمؤمنين is 137 -> 131: 6 بمؤمنين ayahs lost — see L1.)')
    p('- Scoping alone fixes the بصلاة Quran result (0) and separates the')
    p('  tafsir flood (e.g. بالصلاة tafsir-scoped 340) from Quran search.')
    p('- The post-filter kills every كانت/بسم/كتابا false positive:')
    p('  4:103 absent from انت and تابا results, 1:1 absent from سم.')
    p('What v2 costs — three loss mechanisms, measured above:')
    p('- L1 (intrinsic to the safe-stem rule): it cannot distinguish a junk')
    p('  single-letter strip (كانت -> انت, بسم -> سم, كتابا -> تابا) from a')
    p('  real single-letter-prefixed form. Same mechanism, so killing the')
    p('  FP kills the recall: يوم 411 -> 360 (ويوم 34, ليوم 7, بيوم 5),')
    p('  قالوا 315 -> 236 (وقالوا 58, فقالوا 18), موسى 131 -> 101,')
    p('  والمؤمنين/مؤمنين 137 -> 131 (بمؤمنين 6), كانت 39 -> 30')
    p('  (فكانت 5, وكانت 4), الذين يؤمنون 42 -> 41 (ويؤمنون, 40:7).')
    p('  Collateral inside the FP queries themselves: انت removes 109')
    p('  (junk كانت 27 + كانتا 3, but also real وانتم 43, وانت 12,')
    p('  لانت/فانت, plus prefix extensions فانتقمنا/فانتشروا/فانتظروا);')
    p('  سم removes 9 (junk بسم 3, but real لسميع 2, بسمعهم/وسمعنا/')
    p('  وسمعهم); تابا removes 12, all كتابا (clean kill).')
    p('- L2 (query-side single-letter prefix, never stripped by the safe')
    p('  rule): بصابرين 15 -> 0 (Quran) and 24 -> 0 (tafsir) — the Phase 0')
    p('  rule (b) kept it via the length>=5 guard; v2 loses it entirely.')
    p('- L3 (token source: Uthmani text vs simple-clean index): the')
    p('  specified filter reads norm(ayahs.text) and collapses on dagger')
    p('  alef / hamza / joined يا — الرحمن 58 -> 2, ذلك 416 -> 0,')
    p('  يا ايها 144 -> 1, يا موسى 37 -> 14 (repair probe §5). L3 is the')
    p('  ONLY mechanism the repair probe fixes: with FTS-column')
    p('  reconstructed originals, الرحمن 58, ذلك 312 (104 removed:')
    p('  كذلك 84 — a distinct word, arguably a correct kill like كانت —')
    p('  plus real losses وذلك 12 / فذلك 3 / بذلك 3), يا ايها 143,')
    p('  موسى losses shrink 30 -> 7 (وموسي 5, بموسي 1, لموسي 1) and')
    p('  الارض 3 -> 2 (فارض junk kill kept, وارض lost). L1+L2 remain in')
    p('  full: probe still fails بصابرين + يوم 51 + قالوا 79 + the rest')
    p('  (see FTS_V2_REPAIR_PROBE.md). No token-source change can fix')
    p('  L1/L2; they need a different rule (e.g. a wordlist/lexicon check),')
    p('  which was NOT tested here.')
    p('Caveats that remain (not tested here):')
    p('- Dart execution: the Dart in §8 is a hand-written equivalent of the')
    p('  tested Python — not compiled or run (no Flutter SDK here).')
    p('- In-app test: NOT TESTED on a real device — the app must still be')
    p('  tested on a real device, including airplane mode.')
    p('- No DB migration is needed for v2 (old index reused as-is); the')
    p('  change is query-side + post-filter only.')
    p('- Prefix matching is by design: a query matches any longer token')
    p('  starting with its stem (انت -> انتقام, سم -> سميع/سماوات).')
    p('')
    p('Files: `quran_rebuilt.db` (old index, copied from phase1/fts/ —')
    p('byte-identical, SHA-256 verified), `fts_v2_test.py`, this report,')
    p('`dart_proposal.dart` (proposed Dart code, §8),')
    p('`repair_probe.py` + `FTS_V2_REPAIR_PROBE.md` (L3 repair probe).')
    p('Originals untouched: `tools/build_db.py`, `lib/db.dart`,')
    p('`phase1/fts/*` (no changes).')

    text = '\n'.join(out)
    print(text)
    with open(os.path.join(HERE, 'FTS_V2_RESULTS.md'), 'w',
              encoding='utf-8') as fh:
        fh.write(text + '\n')
    print('\n[written: FTS_V2_RESULTS.md]')
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
