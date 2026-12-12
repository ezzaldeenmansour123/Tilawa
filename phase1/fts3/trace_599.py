#!/usr/bin/env python3
"""Debug the DP aligner on 5:99 (all words match positionally, yet None)."""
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
print('QAC words:', [''.join(norm(x['form']) for x in segs) for segs in qw])
print('FTS toks :', toks)
print('keys qac :', [bl.key(''.join(norm(x['form']) for x in segs)) for segs in qw])
print('keys fts :', [bl.key(t) for t in toks])
print('align    :', bl.align_ayah(qw, toks))
