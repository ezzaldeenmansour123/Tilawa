// ─────────────────────────────────────────────────────────────────────
// PROPOSED Dart — Tilawa FTS v2 (OLD index + new query + scoping +
// post-filter).  «لم يُختبر بعد» على جهاز حقيقي — NOT TESTED on a real
// device. Python-validated only:
//   ~/workspace/tilawa/phase1/fts2/fts_v2_test.py  (specified filter)
//   ~/workspace/tilawa/phase1/fts2/repair_probe.py (this token source)
//
// What it does (mirrors the tested Python literally):
//   (a) OLD index, no rebuild. (b) Phase 0 query variants.
//   (c) Quran search matches the {norm} column ONLY; tafsir search the
//       {tafsir} column ONLY. (d) Post-filter: a candidate is valid iff
//       for EVERY query term some ORIGINAL token of the ayah has
//       safeStem(token).startsWith(safeStem(term)), where safeStem strips
//       ONLY وال/فال/بال/لل/كال and «ال» — NO single-letter stripping.
//
// Why the token source is the FTS column, NOT normalizeAr(a.text):
//   The ayah text the app holds is UTHMANI; the index was built from
//   SIMPLE-clean text, and norm() does NOT reconcile them:
//   الرحمٰن -> "الرحمان" vs index "الرحمن"; ذٰلك -> "ذالك" vs "ذلك";
//   يَٰمُوسَىٰ -> "ياموسي" vs index "يا"+"موسي". Measured on the full DB
//   (specified filter on Uthmani text): الرحمن 58 -> 2, ذلك 416 -> 0,
//   يا ايها 144 -> 1. The FTS-column reconstruction below fixes that
//   (الرحمن 58, ذلك 312, يا ايها 143) — see repair_probe.py §5.
//   Do NOT "simplify" this back to normalizeAr(a.text).
//
// What v2 still costs (measured, full DB — this is why the verdict is
// NOT READY, see FTS_V2_RESULTS.md):
//   L1 — the safe rule cannot tell a junk single-letter strip
//   (كانت -> انت, بسم -> سم, كتابا -> تابا) from a real single-letter-
//   prefixed form (لموسى, ويوم, وقالوا, فقالوا, وانتم, بمؤمنين, ...).
//   Killing the FP kills those too: يوم 411 -> 360, قالوا 315 -> 236,
//   موسى 131 -> 124, انت loses وانتم 42 + وانت 12 (while killing
//   كانت 28 + كانتا 3), سم loses 5 (while killing بسم 3).
//   L2 — a query term carrying its own single-letter prefix is never
//   stripped by the safe rule: بصابرين 15 -> 0 (Quran) and 24 -> 0
//   (tafsir); بصلاة stays 0 in Quran (correct) but 3 in tafsir.
//   L3 — fixed by this token source (see above).
//
// Reconstruction edge cases (verified in repair_probe.py §0):
//   Re-running the old search_norm on the reconstructed originals
//   reproduces the stored column exactly for 6235/6236 ayahs (norm) and
//   6231/6236 (tafsir). Known failures, where a stripped token itself
//   strips to the next original word (ولكنا -> لكنا -> كنا):
//   norm: 28:45.  tafsir: 3:59, 7:21, 9:95, 28:45, 34:27.
//   No matrix query was affected (missing = 0 everywhere).
//
// Performance: candidates are fetched WITHOUT a LIMIT before filtering
// (the current LIMIT 50 would discard valid hits: rank is computed
// before the filter). Worst matrix case is الذين (~927 Quran rows) and
// tafsir انت (~1329 rows); filtering is plain string work on rows the
// query already returned. The 50 / 30 caps are applied AFTER filtering.
// ─────────────────────────────────────────────────────────────────────

/// Safe stem: strips ONLY the compound prefixes وال/فال/بال/لل/كال and
/// «ال» (same length guards as the old stripper's compound/ال branches).
/// No single-letter stripping — that is the whole point of the filter.
String _safeStem(String w) {
  for (final p in ['وال', 'فال', 'بال', 'لل', 'كال']) {
    if (w.startsWith(p) && w.length - p.length >= 2) {
      return w.substring(p.length);
    }
  }
  if (w.startsWith('ال') && w.length - 2 >= 3) {
    return w.substring(2);
  }
  return w;
}

/// Literal port of tools/build_db.py _strip_prefix (UNRESTRICTED).
/// Used ONLY to recognise stripped copies inside an FTS column value —
/// never to validate a hit.
String? _stripPrefixOld(String w) {
  for (final p in ['وال', 'فال', 'بال', 'لل', 'كال']) {
    if (w.startsWith(p) && w.length - p.length >= 2) {
      return w.substring(p.length);
    }
  }
  if (w.startsWith('ال') && w.length - 2 >= 3) {
    return w.substring(2);
  }
  for (final p in ['و', 'ف', 'ب', 'ل', 'ك']) {
    if (w.startsWith(p) && w.length - 1 >= 2) {
      return w.substring(1);
    }
  }
  return null;
}

/// Original tokens of one FTS column value. search_norm() always emits
/// each original word immediately followed by its stripped copy, so a
/// column token is a stripped copy iff it equals
/// _stripPrefixOld(previous column token). Mirrors repair_probe.py
/// reconstruct_originals() exactly (including its known edge cases).
List<String> _reconstructOriginals(String column) {
  final toks = column.split(' ').where((t) => t.isNotEmpty).toList();
  final orig = <String>[];
  for (var i = 0; i < toks.length; i++) {
    if (i > 0 && _stripPrefixOld(toks[i - 1]) == toks[i]) {
      continue; // stripped copy of the previous original
    }
    orig.add(toks[i]);
  }
  return orig;
}

/// Post-filter predicate (mirrors fts_v2_test.py valid_tokens):
/// for EVERY query stem, some original token's safe stem must start
/// with it. Prefix matching is by design (انت -> انتقام, سم -> سميع).
bool _postFilterValid(List<String> originalTokens, List<String> stems) {
  for (final s in stems) {
    if (s.isEmpty) return false;
    var ok = false;
    for (final w in originalTokens) {
      if (_safeStem(w).startsWith(s)) {
        ok = true;
        break;
      }
    }
    if (!ok) return false;
  }
  return true;
}

// --- Query side: Phase 0 term variants, unchanged (ported literally
// from phase0/fts_test.py term_variants_new / search_expr_new). ---

String? _stripCompound(String t) {
  for (final p in ['وال', 'فال', 'بال', 'لل', 'كال']) {
    if (t.startsWith(p) && t.length - p.length >= 2) {
      return t.substring(p.length);
    }
  }
  return null;
}

String? _stripAl(String t) {
  if (t.startsWith('ال') && t.length - 2 >= 3) {
    return t.substring(2);
  }
  return null;
}

String? _stripSingle(String t) {
  for (final p in ['و', 'ف', 'ب', 'ل', 'ك']) {
    if (t.startsWith(p)) {
      final rest = t.substring(1);
      if (rest.length >= 2 &&
          ((rest.startsWith('ال') && rest.length >= 3) ||
              rest.length >= 5)) {
        return rest;
      }
    }
  }
  return null;
}

/// Per-term variants (audit §3a) + preserved bare-term «ال»+t.
Set<String> _termVariantsNew(String t) {
  final variants = <String>{t};
  var strippedAny = false;
  for (final f in [_stripCompound, _stripAl, _stripSingle]) {
    final v = f(t);
    if (v != null && v != t) {
      variants.add(v);
      strippedAny = true;
    }
  }
  if (!strippedAny && !t.startsWith('ال')) {
    variants.add('ال$t');
  }
  return variants;
}

List<String> _queryStems(String normed) =>
    normed.split(' ').where((t) => t.isNotEmpty).map(_safeStem).toList();

/// Scoped MATCH expression: every term ORs its variants on ONE column.
/// Terms are ANDed (FTS5 rejects implicit AND between groups).
String _scopedExpr(String normed, String column) {
  final groups = <String>[];
  for (final t in normed.split(' ')) {
    if (t.isEmpty) continue;
    final vs = _termVariantsNew(t).toList()..sort();
    groups.add('(${vs.map((v) => '{$column} : "$v"*').join(' OR ')})');
  }
  return groups.join(' AND ');
}

/// Quran search v2: scoped to {norm}, post-filtered on reconstructed
/// originals, capped at 50 AFTER filtering. Replaces _searchSync's
/// unscoped MATCH + LIMIT 50 for the Quran path. (The "2:255" direct-ref
/// branch of _searchSync is unchanged and stays before this.)
List<Ayah> _searchQuranV2(String p, String q) {
  final db = sqlite3.open(p, mode: OpenMode.readOnly);
  try {
    final n = normalizeAr(q);
    if (n.isEmpty) return [];
    final expr = _scopedExpr(n, 'norm');
    final stems = _queryStems(n);
    // No LIMIT here: rank is computed before the filter, so limiting
    // first could discard valid hits.
    final rs = db.select(
        'SELECT $_cols, ayahs_fts.norm AS fnorm FROM ayahs_fts '
        'JOIN ayahs a ON a.id=ayahs_fts.rowid $_join '
        'WHERE ayahs_fts MATCH ? ORDER BY rank',
        [expr]);
    final out = <Ayah>[];
    for (final r in rs) {
      if (out.length >= 50) break;
      final originals = _reconstructOriginals(r['fnorm'] as String);
      if (_postFilterValid(originals, stems)) {
        out.add(_a(r));
      }
    }
    return out;
  } finally {
    db.dispose();
  }
}

/// Tafsir search v2: scoped to {tafsir}, post-filtered on reconstructed
/// originals of the tafsir column, capped at 30 hits AFTER filtering.
/// Returns one TafsirHit per (ayah, source) with the stored snippet,
/// as _searchTafsirSync does today (LIKE on raw text is replaced by
/// this FTS + post-filter path).
List<TafsirHit> _searchTafsirV2(String p, String q) {
  final db = sqlite3.open(p, mode: OpenMode.readOnly);
  try {
    final n = normalizeAr(q);
    if (n.isEmpty) return [];
    final expr = _scopedExpr(n, 'tafsir');
    final stems = _queryStems(n);
    final rs = db.select(
        'SELECT a.id AS id, ayahs_fts.tafsir AS ftafsir FROM ayahs_fts '
        'JOIN ayahs a ON a.id=ayahs_fts.rowid '
        'WHERE ayahs_fts MATCH ? ORDER BY rank',
        [expr]);
    final names = {for (final (id, name) in offlineTafsirs) id: name};
    final out = <TafsirHit>[];
    for (final r in rs) {
      if (out.length >= 30) break;
      final originals = _reconstructOriginals(r['ftafsir'] as String);
      if (!_postFilterValid(originals, stems)) continue;
      final gid = r['id'] as int;
      final arows = db.select(
          'SELECT $_cols FROM ayahs a $_join WHERE a.id=?', [gid]);
      if (arows.isEmpty) continue;
      final ayah = _a(arows.first);
      final rows = db.select(
          'SELECT source, text FROM tafsir WHERE surah=? AND ayah=?',
          [ayah.surah, ayah.ayah]);
      for (final t in rows) {
        if (out.length >= 30) break;
        final text = t['text'] as String;
        out.add(TafsirHit(
          ayah,
          t['source'] as String,
          names[t['source'] as String] ?? (t['source'] as String),
          (text.length > 200 ? text.substring(0, 200) : text).trim(),
        ));
      }
    }
    return out;
  } finally {
    db.dispose();
  }
}
