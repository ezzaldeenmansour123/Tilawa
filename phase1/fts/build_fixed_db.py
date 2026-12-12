#!/usr/bin/env python3
"""Phase 1 — build the FIXED-index DB from source parquet.

Simulates EXACTLY the real index-side patch (FTS_TEST_RESULTS.md §6a):
replace `_strip_prefix` in tools/build_db.py with the restricted version,
then rebuild. The original tools/build_db.py is NOT modified: we import
it and monkey-patch the one function, then call its build().

Run:  python3 build_fixed_db.py   (uses the venv python for pandas/pyarrow)
Produces: quran_fixed.db (+ .sha256) next to this script.
"""
import hashlib
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), '..', 'tools'))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), '..', '..', 'tools'))
# tools dir is ~/workspace/tilawa/tools
sys.path.insert(0, '/home/hatch/workspace/tilawa/tools')

import build_db  # noqa: E402


def _strip_prefix_new(w):
    """PATCH §6a (verbatim from phase0/FTS_TEST_RESULTS.md)."""
    for p in ('وال', 'فال', 'بال', 'لل', 'كال'):
        if w.startswith(p) and len(w) - len(p) >= 2:
            return w[len(p):]
    if w.startswith('ال') and len(w) - 2 >= 3:
        return w[2:]
    for p in ('و', 'ف', 'ب', 'ل', 'ك'):
        if w.startswith(p):
            rest = w[1:]
            if len(rest) >= 2 and ((rest.startswith('ال') and len(rest) >= 3)
                                   or len(rest) >= 5):
                return rest
    return None


def main():
    snapshot = os.path.join(HERE, 'snapshot')
    out = os.path.join(HERE, 'quran_fixed.db')
    # Sanity: old function must be the unrestricted one we are replacing.
    assert build_db._strip_prefix('كانت') == 'انت', 'unexpected baseline _strip_prefix'
    assert build_db._strip_prefix('بسم') == 'سم', 'unexpected baseline _strip_prefix'
    build_db._strip_prefix = _strip_prefix_new
    assert build_db._strip_prefix('كانت') is None
    assert build_db._strip_prefix('بسم') is None
    assert build_db._strip_prefix('والصلاة') == 'صلاة'
    assert build_db._strip_prefix('بالصبر') == 'صبر'
    assert build_db._strip_prefix('والمؤمنون') == 'مؤمنون'
    build_db.build(snapshot, out, build_db.QURAN_REV, build_db.TAFSIR_REV)
    con = sqlite3.connect(out)
    print('fixed db: ayahs=%d tafsir=%d fts=%d integrity=%s' % (
        con.execute('SELECT COUNT(*) FROM ayahs').fetchone()[0],
        con.execute('SELECT COUNT(*) FROM tafsir').fetchone()[0],
        con.execute('SELECT COUNT(*) FROM ayahs_fts').fetchone()[0],
        con.execute('PRAGMA integrity_check').fetchone()[0]))
    h = hashlib.sha256()
    for row in con.execute('SELECT * FROM ayahs ORDER BY id'):
        h.update(repr(row).encode())
    print('ayahs content hash (must equal apk/rebuilt):', h.hexdigest()[:16])
    con.close()


if __name__ == '__main__':
    main()
