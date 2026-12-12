#!/usr/bin/env python3
"""Diagnose the remaining alignment failures: for each failed ayah,
print positional word pairs where exact key AND key2 both differ."""
import sys
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase1/fts3')
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')
from build_lexicon import (key, key2, reconstruct_originals, align_ayah)
from fts_test import norm
import sqlite3
from collections import defaultdict

HERE = '/home/hatch/workspace/tilawa/phase1/fts3'
con = sqlite3.connect('file:%s/quran_rebuilt.db?mode=ro' % HERE, uri=True)
ayahs = {}
for gid, s, a, ncol in con.execute(
        'SELECT ayahs_fts.rowid, ayahs.surah, ayahs.ayah, ayahs_fts.norm FROM ayahs_fts '
        'JOIN ayahs ON ayahs.id = ayahs_fts.rowid ORDER BY ayahs_fts.rowid'):
    ayahs[(s, a)] = reconstruct_originals(ncol)
qac = defaultdict(list)
with open(HERE + '/quran-morphology.txt', encoding='utf-8') as f:
    for line in f:
        if line.startswith('#') or not line.strip():
            continue
        loc, form, tag, feats = line.rstrip('\n').split('\t')
        s, a, w, _seg = (int(x) for x in loc.split(':'))
        if form == '':
            continue
        qac[(s, a)].append((w, {'form': form, 'tag': tag, 'feats': feats}))
qac_words = {}
for (s, a), items in qac.items():
    by_w = defaultdict(list)
    for w, sg in items:
        by_w[w].append(sg)
    qac_words[(s, a)] = [by_w[w] for w in sorted(by_w)]

failed = []
for (s, a), toks in sorted(ayahs.items()):
    if align_ayah(qac_words[(s, a)], toks) is None:
        failed.append((s, a))
print('failed ayahs:', len(failed))
for (s, a) in failed:
    toks = ayahs[(s, a)]
    qw = [''.join(norm(x['form']) for x in segs) for segs in qac_words[(s, a)]]
    print('\n== %d:%d  QAC=%d FTS=%d' % (s, a, len(qw), len(toks)))
    for i in range(max(len(qw), len(toks))):
        q = qw[i] if i < len(qw) else '∅'
        t = toks[i] if i < len(toks) else '∅'
        if key(q) != key(t) and key2(q) != key2(t):
            print('   pos %d QAC %-12s key=%-10s k2=%-10s | FTS %-12s key=%-10s k2=%-10s' % (
                i, q, key(q), key2(q), t, key(t), key2(t)))
