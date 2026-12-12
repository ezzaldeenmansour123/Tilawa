#!/usr/bin/env python3
"""Debug helper for fts3 alignment: trace specific ayahs, find the
ayah where QAC has more words than FTS, and locate MULTI minority votes."""
import sys
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase1/fts3')
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')
from build_lexicon import key, reconstruct_originals, base_from_qac  # noqa
from fts_test import norm  # noqa
import sqlite3
from collections import defaultdict, Counter

HERE = '/home/hatch/workspace/tilawa/phase1/fts3'
con = sqlite3.connect('file:%s/quran_rebuilt.db?mode=ro' % HERE, uri=True)
ayahs = {}
for gid, s, a, ncol in con.execute(
        'SELECT ayahs_fts.rowid, ayahs.surah, ayahs.ayah, ayahs_fts.norm FROM ayahs_fts '
        'JOIN ayahs ON ayahs.id = ayahs_fts.rowid ORDER BY ayahs_fts.rowid'):
    ayahs[(s, a)] = (gid, reconstruct_originals(ncol))

qac = defaultdict(list)
with open(HERE + '/quran-morphology.txt', encoding='utf-8') as f:
    for line in f:
        if line.startswith('#') or not line.strip():
            continue
        loc, form, tag, feats = line.rstrip('\n').split('\t')
        s, a, w, _seg = (int(x) for x in loc.split(':'))
        qac[(s, a)].append((w, {'form': form, 'tag': tag, 'feats': feats}))
qac_words = {}
for (s, a), items in qac.items():
    by_w = defaultdict(list)
    for w, sg in items:
        by_w[w].append(sg)
    qac_words[(s, a)] = [by_w[w] for w in sorted(by_w)]

# 1. trace 2:54 word by word
for (s, a) in [(2, 54), (2, 98), (2, 102), (2, 29)]:
    gid, toks = ayahs[(s, a)]
    qw = qac_words[(s, a)]
    print('\n== %d:%d  QAC words=%d FTS toks=%d' % (s, a, len(qw), len(toks)))
    for i, (segs, t) in enumerate(zip(qw, toks)):
        qn = norm(''.join(x['form'] for x in segs))
        mark = '' if key(qn) == key(t) else '   <-- KEY MISMATCH'
        print('  %2d QAC %-12s key=%-10s | FTS %-12s key=%-10s%s' % (
            i, qn, key(qn), t, key(t), mark))
    if len(qw) != len(toks):
        print('  (length differs; extra QAC: %s | extra FTS: %s)' % (
            [norm(''.join(x['form'] for x in segs)) for segs in qw[len(toks):]],
            toks[len(qw):]))

# 2. ayah where QAC has MORE words than FTS
print('\n== ayahs where QAC words > FTS tokens ==')
for (s, a), (gid, toks) in sorted(ayahs.items()):
    if len(qac_words[(s, a)]) > len(toks):
        print('%d:%d QAC=%d FTS=%d' % (s, a, len(qac_words[(s, a)]), len(toks)))
        print('  QAC:', [norm(''.join(x['form'] for x in segs)) for segs in qac_words[(s, a)]])
        print('  FTS:', toks)
