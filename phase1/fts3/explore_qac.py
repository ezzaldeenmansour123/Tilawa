#!/usr/bin/env python3
"""fts3 exploration — QAC morphology vs FTS originals (read-only).

Sources (NOT modified):
  - ../fts/quran_rebuilt.db copy (SHA-256 verified 2d7b9378...)
  - quran-morphology.txt: Quranic Arabic Corpus v0.4 (GPL), mirror
    mustafa0x/quran-morphology @ 8f38b39, SHA-256 verified
    742bfac59941b2cb09736d5b7aae694af50792261fb8450cbf6afafcc340645f
  - norm() / _strip_prefix_old() verbatim from tools/build_db.py
  - reconstruct_originals() from phase1/fts2/repair_probe.py

Goal: check whether QAC segmentation can serve as the lexicon's
surface -> base mapping, and inspect the ambiguous particles
(لما/مما/كما/عما/إما/إنما) that decide the ما=5230 criterion.
"""
import re
import sqlite3
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')
from fts_test import norm, _strip_prefix_old  # noqa: E402

HERE = '/home/hatch/workspace/tilawa/phase1/fts3'
DB = HERE + '/quran_rebuilt.db'
QAC = HERE + '/quran-morphology.txt'

COMPOUND = ('وال', 'فال', 'بال', 'لل', 'كال')


def reconstruct_originals(column):
    """From phase1/fts2/repair_probe.py: strip-copies follow their
    original immediately in search_norm() output. Chain rescue (see
    build_lexicon.py): a token equal to its predecessor's strip is a
    copy UNLESS the next token is its own strip, which proves it was
    itself stored as an original (e.g. 7:21 tafsir «لكما كما ما»)."""
    toks = [t for t in (column or '').split(' ') if t]
    orig = []
    for i, t in enumerate(toks):
        if i > 0 and _strip_prefix_old(toks[i - 1]) == t:
            if i + 1 < len(toks) and _strip_prefix_old(t) == toks[i + 1]:
                orig.append(t)
                continue
            continue
        orig.append(t)
    return orig


def main():
    con = sqlite3.connect('file:%s?mode=ro' % DB, uri=True)
    print('integrity:', con.execute('PRAGMA integrity_check').fetchone()[0])
    ayahs = {}   # gid -> (surah, ayah, [original tokens])
    id_of = {}
    for gid, s, a, ncol in con.execute(
            'SELECT ayahs_fts.rowid, ayahs.surah, ayahs.ayah, ayahs_fts.norm FROM ayahs_fts '
            'JOIN ayahs ON ayahs.id = ayahs_fts.rowid ORDER BY ayahs_fts.rowid'):
        toks = reconstruct_originals(ncol)
        ayahs[gid] = (s, a, toks)
        id_of[(s, a)] = gid
    n_tok = sum(len(t) for _, _, t in ayahs.values())
    print('ayahs=%d  FTS-norm original tokens total=%d  distinct=%d' % (
        len(ayahs), n_tok, len({t for _, _, ts in ayahs.values() for t in ts})))

    # ---- parse QAC ----
    words = {}   # (s,a,w) -> list of segments {form, tag, feats}
    n_seg = 0
    with open(QAC, encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.rstrip('\n').split('\t')
            if len(parts) != 4:
                print('ODD LINE:', repr(line[:120])); continue
            loc, form, tag, feats = parts
            s, a, w, _seg = (int(x) for x in loc.split(':'))
            words.setdefault((s, a, w), []).append(
                {'form': form, 'tag': tag, 'feats': feats})
            n_seg += 1
    print('QAC words=%d segments=%d ayahs covered=%d' % (
        len(words), n_seg, len({(s, a) for (s, a, w) in words})))
    qac_per_ayah = Counter((s, a) for (s, a, w) in words)
    fts_per_ayah = Counter()
    for gid, (s, a, toks) in ayahs.items():
        fts_per_ayah[(s, a)] = len(toks)
    diff = Counter()
    for k in sorted(set(qac_per_ayah) | set(fts_per_ayah)):
        diff[qac_per_ayah.get(k, 0) - fts_per_ayah.get(k, 0)] += 1
    print('per-ayah word-count diff (QAC - FTS originals):', dict(sorted(diff.items())))
    print('ayahs where QAC has MORE words than FTS:', sum(1 for k in qac_per_ayah if qac_per_ayah[k] > fts_per_ayah.get(k, 0)))
    print('ayahs where QAC has FEWER words than FTS:', sum(1 for k in qac_per_ayah if qac_per_ayah[k] < fts_per_ayah.get(k, 0)))

    def qac_word_norm(segs):
        return norm(''.join(sg['form'] for sg in segs))

    def show(s, a, note=''):
        gid = id_of[(s, a)]
        print('\n== %d:%d %s  FTS originals: %s' % (s, a, note, ' '.join(ayahs[gid][2])))
        for (ss, aa, w), segs in sorted(words.items()):
            if (ss, aa) == (s, a):
                print('  w%d %s | %s' % (w, qac_word_norm(segs),
                      ' + '.join('%s[%s|%s]' % (norm(sg['form']), sg['tag'], sg['feats']) for sg in segs)))

    show(1, 1, '(بسم)')
    show(4, 103, '(كانت / كتابا)')
    show(7, 40, '(سم الخياط)')
    show(4, 16, '(تابا)')
    show(2, 68, '(فارض)')

    # ---- ambiguous particles: how does QAC segment them? ----
    targets = ['لما', 'مما', 'كما', 'عما', 'اما', 'انما', 'كلما', 'مهما',
               'وعد', 'ورد', 'فارض', 'كتابا', 'بسم', 'كانت']
    print('\n== QAC segmentation distribution for ambiguous surfaces ==')
    for tgt in targets:
        analyses = Counter()
        examples = []
        for (s, a, w), segs in words.items():
            if qac_word_norm(segs) == tgt:
                key = ' + '.join(
                    '%s:%s' % (norm(sg['form']),
                               'PREF' if 'PREF' in sg['feats'] else ('SUFF' if 'SUFF' in sg['feats'] else 'STEM'))
                    for sg in segs)
                analyses[key] += 1
                if len(examples) < 3:
                    examples.append('%d:%d:w%d' % (s, a, w))
        print('%-8s total=%-4d analyses=%s  e.g. %s' % (
            tgt, sum(analyses.values()), dict(analyses), examples))

    # ---- يا+موسى joined words ----
    print('\n== QAC words containing موسى (first 12) ==')
    shown = 0
    for (s, a, w), segs in sorted(words.items()):
        nf = qac_word_norm(segs)
        if 'موس' in nf and nf != 'موسي':
            print('  %d:%d:w%d %s | %s' % (s, a, w, nf,
                  ' + '.join('%s[%s|%s]' % (norm(sg['form']), sg['tag'], sg['feats']) for sg in segs)))
            shown += 1
            if shown >= 12:
                break
    # count QAC words whose norm contains موسى but is not exactly موسي
    c = Counter()
    for (s, a, w), segs in words.items():
        nf = qac_word_norm(segs)
        if 'موس' in nf:
            c[nf] += 1
    print('QAC موسى-form distribution:', dict(c))

    # ---- distinct QAC word forms vs FTS surfaces ----
    qac_forms = Counter()
    for (s, a, w), segs in words.items():
        qac_forms[qac_word_norm(segs)] += 1
    fts_forms = Counter()
    for _, _, toks in ayahs.values():
        for t in toks:
            fts_forms[t] += 1
    print('\ndistinct QAC word forms=%d distinct FTS surfaces=%d' % (len(qac_forms), len(fts_forms)))
    print('QAC forms not in FTS surfaces: %d e.g. %s' % (
        len(set(qac_forms) - set(fts_forms)),
        sorted(set(qac_forms) - set(fts_forms))[:20]))
    print('FTS surfaces not in QAC forms: %d e.g. %s' % (
        len(set(fts_forms) - set(qac_forms)),
        sorted(set(fts_forms) - set(qac_forms))[:20]))


if __name__ == '__main__':
    main()
