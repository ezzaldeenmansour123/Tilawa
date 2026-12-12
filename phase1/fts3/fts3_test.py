#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tilawa FTS3 — اختبار القاعدة المعجمية (lexicon) على القاعدة الكاملة.

التصميم المُختبَر هنا (انظر LEXICON_RESULTS.md للتفصيل):
  * لكل رمز في النص قاعدةٌ مجردة (base) من المعجم: القرآن من تحليل
    القرآن العربي (QAC v0.4)، والتفسير من المعجم القرآني + قاعدة
    احتياطية (fallback) موثقة.
  * الاستعلام: Bq = base(مصطلح الاستعلام)؛ المرشحون من FTS =
    variants(المصطلح) ∪ variants(Bq) (يحلّ L2: بصابرين كان 0).
  * المرشّح اللاحق: تُقبل الآية iff لكل مصطلح يوجد رمز أصلي w فيها
    يحقق w.startswith(Bq) أو base(w).startswith(Bq) (يحلّ L1: كانت/
    بسم/كتابا تُستبعد لأن قواعدها كانت/اسم/كتابا، بينما لموسى/ويوم/
    وقالوا/بمؤمنين تُقبل لأن قواعدها موسي/يوم/قالوا/مؤمنين).
  * مصدر الرموز: عمود FTS نفسه مع إعادة البناء (يحلّ L3: لا قراءة
    للنص العثماني في المرشح).

الأساسيات (baselines) كما في تقارير v2/Phase 1:
  * (A) unscoped old+new = اتحاد {norm} و {tafsir} باستعلام
    search_expr_new/tafsir_expr_new على الفهرس القديم.
  * (B) scoped raw = الاستعلام نفسه مقيداً بالعمود.
  * GT = مسح مباشر (direct scan) لكل الآيات برموزها الأصلية
    وبنفس مسند المرشح — يتحقق من اكتمال المرشحين (missing) لا من
    صحة المعجم نفسه (صحة المعجم موثقة بأصوات QAC في build_lexicon).

القاعدة: quran_lexicon.db (نسخة من quran_rebuilt.db + جداول المعجم).
القراءة read-only فقط؛ نص أي آية لا يُعدَّل أبداً (يُتحقق بالـhash).
"""
import hashlib
import json
import sqlite3
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, '.')
from build_lexicon import norm, _strip_prefix_old, reconstruct_originals  # noqa: E402

DB = 'quran_lexicon.db'

# ---------------------------------------------------------------------------
# VERBATIM ports from ~/workspace/tilawa/phase0/fts_test.py
# (term variants + old query expression). Copied, not re-derived.
# ---------------------------------------------------------------------------
COMPOUND = ('وال', 'فال', 'بال', 'لل', 'كال')
SINGLE = ('و', 'ف', 'ب', 'ل', 'ك')


def _strip_compound(t):
    for p in COMPOUND:
        if t.startswith(p) and len(t) - len(p) >= 2:
            return t[len(p):]
    return None


def _strip_al(t):
    if t.startswith('ال') and len(t) - 2 >= 3:
        return t[2:]
    return None


def _strip_single(t):
    for p in SINGLE:
        if t.startswith(p):
            rest = t[1:]
            if len(rest) >= 2 and ((rest.startswith('ال') and len(rest) >= 3)
                                   or len(rest) >= 5):
                return rest
    return None


def term_variants_new(t):
    variants = {t}
    stripped_any = False
    for f in (_strip_compound, _strip_al, _strip_single):
        v = f(t)
        if v and v != t:
            variants.add(v)
            stripped_any = True
    if not stripped_any and not t.startswith('ال'):
        variants.add('ال' + t)
    return variants


def search_expr_old(normed):
    """Literal port of lib/db.dart _searchExpr (the shipped app query)."""
    groups = []
    for t in normed.split(' '):
        if not t:
            continue
        variants = {t}
        if t.startswith('ال') and len(t) > 4:
            variants.add(t[2:])
        else:
            variants.add('ال' + t)
        groups.append('(' + ' OR '.join('"%s"*' % v for v in sorted(variants)) + ')')
    return ' AND '.join(groups)


def scoped_group(term, col):
    """One FTS5 group for one term, scoped to one column, with the
    lexicon candidate expansion: variants(term) ∪ variants(base)."""
    vs = term_variants_new(term)
    return '(' + ' OR '.join('{%s} : "%s"*' % (col, v) for v in sorted(vs)) + ')'


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------
def main():
    con = sqlite3.connect('file:%s?mode=ro' % DB, uri=True)
    assert con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    db_sha_before = hashlib.sha256(open(DB, 'rb').read()).hexdigest()

    lex_q = dict(con.execute('SELECT surface, base FROM lexicon'))
    lex_t = dict(con.execute('SELECT surface, base FROM lexicon_tafsir'))
    bases = set(lex_q.values()) | set(lex_t.values())
    print('lexicon Quran surfaces=%d bases=%d; tafsir surfaces=%d' % (
        len(lex_q), len(set(lex_q.values())), len(lex_t)))

    ayahs = {}   # gid -> (surah, ayah, quran_originals, tafsir_originals)
    text_hash = hashlib.sha256()
    for gid, s, a, ncol, tcol, text in con.execute(
            'SELECT ayahs_fts.rowid, ayahs.surah, ayahs.ayah, ayahs_fts.norm, '
            'ayahs_fts.tafsir, ayahs.text FROM ayahs_fts '
            'JOIN ayahs ON ayahs.id = ayahs_fts.rowid ORDER BY ayahs_fts.rowid'):
        ayahs[gid] = (s, a, reconstruct_originals(ncol),
                      reconstruct_originals(tcol))
        text_hash.update(text.encode('utf-8'))
    print('ayahs=%d  text_sha256=%s' % (len(ayahs), text_hash.hexdigest()))
    # absorbed QAC words the FTS reconstruction dropped (2:1 moves):
    # real tokens of the ayah (e.g. 28:45 كنا) that no FTS token
    # spells — appended to the ayah's originals for filter and GT
    n_extra = 0
    for gid, tok in con.execute('SELECT ayah_id, token FROM lexicon_extra'):
        ayahs[gid][2].append(tok)
        n_extra += 1
    print('extra originals (absorbed QAC words): %d' % n_extra)

    # ---- query-side base: lexicon, else the builder's fallback verbatim
    # (non-recursive; compound/ال unconditional; single-letter only if
    # the remainder is a known base and the surface is not one) ----
    def fallback_base(w):
        for p in COMPOUND:
            if w.startswith(p) and len(w) - len(p) >= 2:
                return w[len(p):]
        if w.startswith('ال') and len(w) - 2 >= 3:
            return w[2:]
        for p in SINGLE:
            if w.startswith(p) and len(w) - 1 >= 2:
                r = w[1:]
                if r in bases and w not in bases:
                    return r
        return w

    def query_base(term, scope):
        t = norm(term)
        if scope == 'tafsir' and t in lex_t:
            return lex_t[t]
        if t in lex_q:
            return lex_q[t]
        if t in lex_t:
            return lex_t[t]
        return fallback_base(t)

    def base_of_q(w):
        return lex_q.get(w, fallback_base(w))

    def base_of_t(w):
        return lex_t.get(w, fallback_base(w))

    # ---- predicate: one term matches one ayah's originals ----
    def term_matches(originals, bq, base_of):
        for w in originals:
            if w.startswith(bq) or base_of(w).startswith(bq):
                return True
        return False

    def ayah_matches(gid, terms_bq, scope):
        _, _, qtoks, ttoks = ayahs[gid]
        if scope == 'quran':
            return all(term_matches(qtoks, bq, base_of_q) for bq in terms_bq)
        if scope == 'tafsir':
            return all(term_matches(ttoks, bq, base_of_t) for bq in terms_bq)
        raise ValueError(scope)

    # ---- FTS candidates: variants(term) ∪ variants(base), scoped,
    # plus the lexicon-driven expansion below ----
    by_base_q = defaultdict(list)
    for _s, _b in lex_q.items():
        by_base_q[_b].append(_s)
    by_base_t = defaultdict(list)
    for _s, _b in lex_t.items():
        by_base_t[_b].append(_s)

    def candidates(terms, scope):
        col = 'norm' if scope == 'quran' else 'tafsir'
        by_base = by_base_q if scope == 'quran' else by_base_t
        groups = []
        for term in terms:
            t = norm(term)
            bq = query_base(term, scope)
            allv = term_variants_new(t) | term_variants_new(bq)
            # Lexicon-driven expansion: the old index stores only ONE
            # strip level and never strips أ, so a surface whose base
            # starts with Bq can be invisible to the plain variants:
            # multi-prefix tokens (وبالمؤمنين، وللمؤمنين، فبما، فليمدد…)
            # whose one-level copy (بالمؤمنين، للـمؤمنين، بما، ليمدد…)
            # starts with no variant, and أ-prefixed tokens (أفلا،
            # أأنتم، أيمسكه) which have no stripped copy at all. Add
            # exactly those surfaces' variants; surfaces the plain
            # variants already cover are skipped, so the FTS expression
            # stays small.
            needed = set()
            for b, surfs in by_base.items():
                if not b.startswith(bq):
                    continue
                for s in surfs:
                    if any(s.startswith(v) for v in allv):
                        continue
                    st = _strip_prefix_old(s)
                    if st and any(st.startswith(v) for v in allv):
                        continue
                    needed.add(s)
            vs = set(allv)
            for s in needed:
                vs |= term_variants_new(s)
            groups.append('(' + ' OR '.join(
                '{%s} : "%s"*' % (col, v) for v in sorted(vs)) + ')')
        expr = ' AND '.join(groups)
        return {r[0] for r in con.execute(
            'SELECT rowid FROM ayahs_fts WHERE ayahs_fts MATCH ?', (expr,))}

    def new_search(query, scope):
        terms = [t for t in norm(query).split(' ') if t]
        bqs = [query_base(t, scope) for t in terms]
        cands = candidates(terms, scope)
        return {gid for gid in cands if ayah_matches(gid, bqs, scope)}, len(cands)

    # ---- ground truth: direct scan of ALL ayahs with the predicate ----
    def gt_scan(query, scope):
        terms = [t for t in norm(query).split(' ') if t]
        bqs = [query_base(t, scope) for t in terms]
        return {gid for gid in ayahs if ayah_matches(gid, bqs, scope)}

    # ---- baselines (v2 definitions, no LIMIT) ----
    def old_scoped(query, scope):
        col = 'norm' if scope == 'quran' else 'tafsir'
        n = norm(query)
        groups = []
        for t in n.split(' '):
            if not t:
                continue
            vs = term_variants_new(t)
            groups.append('(' + ' OR '.join(
                '{%s} : "%s"*' % (col, v) for v in sorted(vs)) + ')')
        expr = ' AND '.join(groups)
        return {r[0] for r in con.execute(
            'SELECT rowid FROM ayahs_fts WHERE ayahs_fts MATCH ?', (expr,))}

    def old_app_query(query):
        """The shipped app query (search_expr_old), unscoped MATCH."""
        expr = search_expr_old(norm(query))
        return {r[0] for r in con.execute(
            'SELECT rowid FROM ayahs_fts WHERE ayahs_fts MATCH ?', (expr,))}

    # ---- matrix ----
    REQUIRED_Q = ['بالصلاه', 'والمؤمنين', 'فالغيب', 'للصابرين', 'بصابرين']
    FP_Q = ['انت', 'سم', 'تابا']
    PROBES_Q = ['الصلاه', 'صلاه', 'مؤمنون', 'بالغيب', 'بصلاه', 'كانت',
                'الذين يؤمنون', 'بالصلاه والزكاه', 'مؤمنين', 'للمتقين',
                'تاب', 'عد', 'رد', 'لا', 'يم', 'ذين', 'كنا']
    COMMON_Q = ['الرحمن', 'الجنه', 'موسي', 'الصبر', 'الذين', 'يوم',
                'قالوا', 'ربنا', 'الارض', 'كتاب', 'ايمان', 'الصلاه']
    SHORT_Q = ['موسي', 'يوم', 'قال', 'ما']
    TAFSIR_Q = ['بالصلاه', 'الصابرين', 'انت', 'زكاه', 'سم', 'الغيب',
                'زكاه', 'الصلاه', 'بصلاه', 'بصابرين', 'كانت']
    ALL_Q = list(dict.fromkeys(REQUIRED_Q + FP_Q + PROBES_Q + COMMON_Q
                               + SHORT_Q + TAFSIR_Q))
    OLD_A = {'موسي': 452, 'يوم': 1235, 'قال': 3079, 'ما': 5230,
             'بالصلاه': 340, 'والمؤمنين': 823, 'فالغيب': 140,
             'للصابرين': 24}
    results = {}

    def name(gid):
        s, a, _, _ = ayahs[gid]
        return '%d:%d' % (s, a)

    for q in ALL_Q:
        r = {}
        # old baselines
        oq = old_scoped(q, 'quran')
        ot = old_scoped(q, 'tafsir')
        r['old_quran'] = len(oq)
        r['old_tafsir'] = len(ot)
        r['old_unscoped'] = len(oq | ot)
        r['old_app_unscoped'] = len(old_app_query(q))
        # GT + new, Quran scope
        gq = gt_scan(q, 'quran')
        nq, cq = new_search(q, 'quran')
        r['gt_quran'] = len(gq)
        r['new_quran'] = len(nq)
        r['cand_quran'] = cq
        r['missing_quran'] = sorted(name(g) for g in gq - nq)
        r['removed_quran'] = sorted(name(g) for g in oq - nq)
        r['new_only_quran'] = sorted(name(g) for g in nq - oq)
        # GT + new, tafsir scope
        gt = gt_scan(q, 'tafsir')
        nt, ct = new_search(q, 'tafsir')
        r['gt_tafsir'] = len(gt)
        r['new_tafsir'] = len(nt)
        r['cand_tafsir'] = ct
        r['missing_tafsir'] = sorted(name(g) for g in gt - nt)
        r['removed_tafsir'] = sorted(name(g) for g in ot - nt)
        r['new_unscoped'] = len(nq | nt)
        # timings: 5 runs after 1 warm-up, new search only
        for scope, fn in (('quran', lambda: new_search(q, 'quran')),
                          ('tafsir', lambda: new_search(q, 'tafsir'))):
            fn()
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                fn()
                ts.append((time.perf_counter() - t0) * 1000)
            r['time_%s_mean_ms' % scope] = round(sum(ts) / len(ts), 2)
            r['time_%s_max_ms' % scope] = round(max(ts), 2)
        results[q] = r
        print('%-18s oldQ=%-5d oldT=%-5d oldU=%-5d | GTq=%-5d newQ=%-5d '
              'missQ=%d remQ=%d | GTt=%-5d newT=%-5d missT=%d | '
              'newU=%-5d tQ=%.2f/%.2f tT=%.2f/%.2f ms' % (
                  q, r['old_quran'], r['old_tafsir'], r['old_unscoped'],
                  r['gt_quran'], r['new_quran'], len(r['missing_quran']),
                  len(r['removed_quran']), r['gt_tafsir'], r['new_tafsir'],
                  len(r['missing_tafsir']), r['new_unscoped'],
                  r['time_quran_mean_ms'], r['time_quran_max_ms'],
                  r['time_tafsir_mean_ms'], r['time_tafsir_max_ms']))

    # ---- FP-source absence checks ----
    print()
    fp_checks = {}
    for q, gid_s, label in [('انت', (4, 103), 'كانت 4:103'),
                            ('سم', (1, 1), 'بسم 1:1'),
                            ('تابا', (4, 103), 'كتابا 4:103')]:
        gid = next(g for g, (s, a, _, _) in ayahs.items() if (s, a) == gid_s)
        nq, _ = new_search(q, 'quran')
        fp_checks[q] = {'source': label, 'in_new_quran': gid in nq,
                        'in_gt_quran': gid in gt_scan(q, 'quran')}
        print('FP %s: %s in new=%s in GT=%s' % (
            q, label, fp_checks[q]['in_new_quran'], fp_checks[q]['in_gt_quran']))

    # ---- required-refs presence ----
    print()
    for q, refs in [('بالصلاه', [(2, 3), (2, 43), (2, 153), (4, 103)]),
                    ('بصابرين', [(2, 155)])]:
        nq, _ = new_search(q, 'quran')
        have = {(s, a) for g in nq for (s, a, _, _) in [ayahs[g]]}
        print('REFS %s: %s' % (q, {str(r): (r in have) for r in refs}))

    # ---- short words vs old (A) ----
    print()
    for q in SHORT_Q:
        r = results[q]
        print('SHORT %s: old(A)=%d new_unscoped=%d diff=%+d '
              '(newQ=%d newT=%d, oldQ=%d oldT=%d)' % (
                  q, OLD_A[q], r['new_unscoped'],
                  r['new_unscoped'] - OLD_A[q], r['new_quran'],
                  r['new_tafsir'], r['old_quran'], r['old_tafsir']))

    # ---- integrity: DB file untouched (read-only session) ----
    db_sha_after = hashlib.sha256(open(DB, 'rb').read()).hexdigest()
    print()
    print('integrity: db_sha_before=%s' % db_sha_before)
    print('integrity: db_sha_after =%s unchanged=%s' % (
        db_sha_after, db_sha_before == db_sha_after))
    con.close()

    with open('fts3_results.json', 'w', encoding='utf-8') as f:
        json.dump({'results': results, 'fp_checks': fp_checks,
                   'old_A': OLD_A,
                   'text_sha256': text_hash.hexdigest(),
                   'db_sha256': db_sha_after}, f, ensure_ascii=False, indent=1)
    print('WROTE fts3_results.json')


if __name__ == '__main__':
    main()
