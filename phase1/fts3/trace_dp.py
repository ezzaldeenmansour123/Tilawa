#!/usr/bin/env python3
"""Instrument the DP on 5:99 to find why dp[n][m] is INF or which step fails."""
import sys
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase1/fts3')
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')
import build_lexicon as bl
from fts_test import norm
import sqlite3
from collections import defaultdict

HERE = '/home/hatch/workspace/tilawa/phase1/fts3'
con = sqlite3.connect('file:%s/quran_rebuilt.db?mode=ro' % HERE, uri=True)
toks = None
for gid, s, a, ncol in con.execute(
        'SELECT ayahs_fts.rowid, ayahs.surah, ayahs.ayah, ayahs_fts.norm FROM ayahs_fts '
        'JOIN ayahs ON ayahs.id = ayahs_fts.rowid WHERE ayahs.surah=5 AND ayahs.ayah=99'):
    toks = bl.reconstruct_originals(ncol)
qac = defaultdict(list)
with open(HERE + '/quran-morphology.txt', encoding='utf-8') as f:
    for line in f:
        if line.startswith('#') or not line.strip():
            continue
        loc, form, tag, feats = line.rstrip('\n').split('\t')
        s, a, w, _seg = (int(x) for x in loc.split(':'))
        if (s, a) == (5, 99) and form != '':
            qac[w].append({'form': form, 'tag': tag, 'feats': feats})
qw = [qac[w] for w in sorted(qac)]

# replicate the DP with prints
INF = float('inf')
n, m = len(qw), len(toks)
qw_key = [bl.key(''.join(norm(x['form']) for x in segs)) for segs in qw]
qw_key2 = [bl.key2(''.join(norm(x['form']) for x in segs)) for segs in qw]
ft_key = [bl.key(t) for t in toks]
ft_key2 = [bl.key2(t) for t in toks]
print('qw_key :', qw_key)
print('ft_key :', ft_key)
print('qw_key2:', qw_key2)
print('ft_key2:', ft_key2)
# check every c11
for i in range(n):
    k = qw_key[i] == ft_key[i]
    k2 = qw_key2[i] == ft_key2[i]
    print(i, repr(''.join(norm(x['form']) for x in qw[i])), 'key_eq=', k, 'key2_eq=', k2,
          'qw_key=', repr(qw_key[i]), 'ft_key=', repr(ft_key[i]),
          'qw_key2=', repr(qw_key2[i]), 'ft_key2=', repr(ft_key2[i]))
