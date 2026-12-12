#!/usr/bin/env python3
"""Trace align_ayah on 2:54 step by step."""
import sys
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase1/fts3')
sys.path.insert(0, '/home/hatch/workspace/tilawa/phase0')
from build_lexicon import key, reconstruct_originals  # noqa
from fts_test import norm  # noqa
import sqlite3
from collections import defaultdict

HERE = '/home/hatch/workspace/tilawa/phase1/fts3'
con = sqlite3.connect('file:%s/quran_rebuilt.db?mode=ro' % HERE, uri=True)
toks = None
for gid, s, a, ncol in con.execute(
        'SELECT ayahs_fts.rowid, ayahs.surah, ayahs.ayah, ayahs_fts.norm FROM ayahs_fts '
        'JOIN ayahs ON ayahs.id = ayahs_fts.rowid WHERE ayahs.surah=2 AND ayahs.ayah=54'):
    toks = reconstruct_originals(ncol)
qac = defaultdict(list)
with open(HERE + '/quran-morphology.txt', encoding='utf-8') as f:
    for line in f:
        if line.startswith('#') or not line.strip():
            continue
        loc, form, tag, feats = line.rstrip('\n').split('\t')
        s, a, w, _seg = (int(x) for x in loc.split(':'))
        if (s, a) == (2, 54):
            qac[w].append({'form': form, 'tag': tag, 'feats': feats})
qw = [qac[w] for w in sorted(qac)]

j = 0
for idx, segs in enumerate(qw):
    wkey = key(''.join(norm(sg['form']) for sg in segs))
    print(idx, 'qac=', ''.join(norm(sg['form']) for sg in segs), 'wkey=', wkey,
          ' j=', j, 'fts[j]=', toks[j] if j < len(toks) else None,
          'key=', key(toks[j]) if j < len(toks) else None)
    if j < len(toks) and key(toks[j]) == wkey:
        j += 1
        continue
    acc = ''
    k = j
    matched = None
    while k < len(toks):
        acc += toks[k]
        print('   acc try:', repr(acc), 'key=', key(acc), 'wkey=', wkey)
        if key(acc) == wkey:
            matched = k
            break
        if len(key(acc)) > len(wkey) + 2:
            print('   break: too long')
            break
        k += 1
    print('   matched=', matched)
    if matched is None:
        print('FAIL at qac idx', idx)
        break
    # segment split
    tk = toks[j:matched + 1]
    print('   toks to split:', tk, 'segs:', [(sg['form'], sg['feats']) for sg in segs])
    j = matched + 1
print('final j=', j, 'len toks=', len(toks))
