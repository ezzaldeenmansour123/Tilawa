#!/usr/bin/env python3
"""Inline copy of align_ayah's DP for 5:99 with tracing."""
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

INF = float('inf')
n, m = len(qw), len(toks)
qw_key = [bl.key(''.join(norm(x['form']) for x in segs)) for segs in qw]
qw_key2 = [bl.key2(''.join(norm(x['form']) for x in segs)) for segs in qw]
ft_key = [bl.key(t) for t in toks]
ft_key2 = [bl.key2(t) for t in toks]

def c11(i, j):
    if qw_key[i] == ft_key[j] and qw_key[i] != '':
        return 0
    if qw_key2[i] == ft_key2[j] and qw_key2[i] != '':
        return 1
    return INF

dp = [[INF] * (m + 1) for _ in range(n + 1)]
bt = [[None] * (m + 1) for _ in range(n + 1)]
dp[0][0] = 0
for i in range(n + 1):
    for j in range(m + 1):
        if dp[i][j] == INF:
            continue
        print('visit', i, j, 'dp=', dp[i][j])
        if i < n and j < m:
            c = c11(i, j)
            print('   c11(%d,%d) = %s' % (i, j, c))
            if c < INF and dp[i][j] + c < dp[i + 1][j + 1]:
                dp[i + 1][j + 1] = dp[i][j] + c
                bt[i + 1][j + 1] = ('11', i, j, c)
print('dp[n][m] =', dp[n][m])
print('bt[n][m] =', bt[n][m])
