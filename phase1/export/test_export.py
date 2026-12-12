#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبار محلي لنظام تصدير/استيراد بيانات المستخدم — «تلاوة» (Phase 1).

مرآة Python حرفية لمنطق Dart في:
  phase1/export/user_export.dart  (المنطق النقي)
  phase1/export/user_export_io.dart (المحوّل: prefs + ملفات)

يعمل حصرياً على مخزن محاكى (dict في الذاكرة + ملفات عينة في /tmp فقط)،
ولا يمسّ أي ملف حقيقي أو كود التطبيق الأصلي.

التشغيل:  python3 test_export.py
الخروج:   0 إن نجحت كل الحالات، 1 إن فشلت أي حالة.

قاعدة الصدق: هذا السكربت يختبر المنطق المنسوخ هنا، لا كود Dart نفسه —
كود Dart «لم يُختبر بعد» على جهاز حقيقي (لا Flutter/Dart SDK هنا).
"""
import copy
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime

# ── الثوابت (مطابقة user_export.dart حرفياً) ──────────────────────────────
EXPORT_FORMAT = "tilawa-user-export"
EXPORT_FORMAT_VERSION = 1
MIN_AYAH, MAX_AYAH = 1, 6236
MIN_KHATMAH, MAX_KHATMAH = 1, 241
MAX_HISTORY = 100
KNOWN_RECITERS = {"afasy", "husary", "basit", "minshawi",
                  "sudais", "muaiqly", "shuraym"}

USER_KEYS = ["favs", "history", "tags", "notes", "khatmah_q",
             "warsh_ready", "fav_reciters"]
# مفاتيح إعدادات يجب ألا تُمسّ أبداً (main.dart AppSettings 46–107).
SETTINGS_KEYS = ["mode", "font", "amiri", "reciter", "reminder",
                 "rem_hour", "rem_min", "wird_q"]
LIB_SHA = "lib_sha"  # بصمة مكتبة — ليست بيانات مستخدم (db.dart:372,378).

# بيانات العينة (مطابقة لخطة الترحيل MIGRATION_PLAN §6).
SAMPLE = {
    "favorites": [2, 255, 7],
    "history": [255, 2, 7],
    "tags": {2: "تجويد", 7: "حفظ"},
    "notes": {2: "ملاحظة أولى", 255: "ملاحظة ثانية"},
    "khatmah_q": 42,
    "fav_reciters": ["afasy", "husary"],
    "warsh_ready": True,
}


# ── التمثيل القانوني + البصمة (مطابق user_export.dart) ───────────────────
def canonical_data(data):
    """يبني خريطة data القانونية: مفاتيح عليا أبجدية، ومفاتيح
    الوسوم/الملاحظات رقمية تصاعدية (2، 7، 255 — لا معجمياً)."""
    out = {}
    for k in ["favorites", "fav_reciters", "history", "khatmah_q",
              "notes", "tags", "warsh_ready"]:
        if k not in data:
            continue
        v = data[k]
        if k in ("notes", "tags") and isinstance(v, dict):
            out[k] = {str(i): v[i] for i in sorted(v.keys())}
        else:
            out[k] = v
    return out


def canonical_json(data):
    return json.dumps(canonical_data(data), ensure_ascii=False,
                      separators=(",", ":"))


def sha256_hex(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ── مخزن محاكى لـ SharedPreferences (القيم الخام كما في UserData) ─────────
def sample_store():
    return {
        "favs": ["2", "255", "7"],
        "history": ["255", "2", "7"],
        "tags": json.dumps({"2": "تجويد", "7": "حفظ"}, ensure_ascii=False),
        "notes": json.dumps({"2": "ملاحظة أولى", "255": "ملاحظة ثانية"},
                            ensure_ascii=False),
        "khatmah_q": 42,
        "warsh_ready": True,
        "fav_reciters": ["afasy", "husary"],
        # إعدادات + بصمة مكتبة — يجب أن تبقى سليمة بعد كل عملية.
        "mode": 0, "font": 26.0, "amiri": True, "reciter": "afasy",
        "reminder": False, "rem_hour": 7, "rem_min": 0, "wird_q": 1,
        "lib_sha": "a" * 64,
    }


def empty_store():
    s = sample_store()
    for k in USER_KEYS:
        s.pop(k, None)
    return s


def read_current(store):
    """قراءة متسامحة للحالة الحالية (كما في UserExportService.readCurrent)."""
    q = []
    favs, hist = [], []
    for key, out in (("favs", favs), ("history", hist)):
        for s in store.get(key) or []:
            try:
                i = int(s)
            except (TypeError, ValueError):
                q.append((key, s, "not-an-int"))
                continue
            if not (MIN_AYAH <= i <= MAX_AYAH):
                q.append((key, s, "ayah-out-of-range"))
            elif i not in out:
                out.append(i)
    maps = {}
    for key in ("tags", "notes"):
        raw = store.get(key)
        m = {}
        if raw is not None:
            try:
                parsed = json.loads(raw)
                for kk, vv in parsed.items():
                    try:
                        i = int(kk)
                    except (TypeError, ValueError):
                        q.append((key, kk, "bad-ayah-key"))
                        continue
                    if not (MIN_AYAH <= i <= MAX_AYAH) or not isinstance(vv, str):
                        q.append((key, kk, "bad-entry"))
                    else:
                        m[i] = vv
            except json.JSONDecodeError:
                q.append((key, raw, "corrupt-json"))
        maps[key] = m
    khatmah = store.get("khatmah_q", 1)
    if not isinstance(khatmah, int) or not (MIN_KHATMAH <= khatmah <= MAX_KHATMAH):
        khatmah = 1
    reciters = [r for r in (store.get("fav_reciters") or [])
                if r in KNOWN_RECITERS]
    return {
        "favorites": favs, "history": hist,
        "tags": maps["tags"], "notes": maps["notes"],
        "khatmah_q": khatmah, "fav_reciters": reciters,
        "warsh_ready": bool(store.get("warsh_ready", False)),
    }


def save(store, data):
    """كتابة بالشكل الخام نفسه الذي يكتبه UserData._save() (main.dart:135–143)."""
    store["favs"] = [str(e) for e in data["favorites"]]
    store["history"] = [str(e) for e in data["history"]]
    store["tags"] = json.dumps({str(k): v for k, v in data["tags"].items()},
                               ensure_ascii=False)
    store["notes"] = json.dumps({str(k): v for k, v in data["notes"].items()},
                                ensure_ascii=False)
    store["khatmah_q"] = data["khatmah_q"]
    store["warsh_ready"] = data["warsh_ready"]
    store["fav_reciters"] = list(data["fav_reciters"])


def data_equal(a, b):
    return (a["favorites"] == b["favorites"] and a["history"] == b["history"]
            and a["tags"] == b["tags"] and a["notes"] == b["notes"]
            and a["khatmah_q"] == b["khatmah_q"]
            and a["fav_reciters"] == b["fav_reciters"]
            and a["warsh_ready"] == b["warsh_ready"])


# ── التصدير ───────────────────────────────────────────────────────────────
def build_export(data, app_version=None):
    payload = canonical_data(data)
    doc = {
        "format": EXPORT_FORMAT,
        "format_version": EXPORT_FORMAT_VERSION,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
    }
    if app_version:
        doc["app_version"] = app_version
    doc["sha256"] = sha256_hex(json.dumps(payload, ensure_ascii=False,
                                          separators=(",", ":")))
    doc["data"] = payload
    return doc


def export_text(store, app_version="1.0.0+1"):
    return json.dumps(build_export(read_current(store), app_version),
                      ensure_ascii=False)


# ── التحقق المسبق (dry-run) ───────────────────────────────────────────────
def validate_export_text(text):
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as e:
        return {"valid": False, "reason": f"ملف JSON غير صالح: {e}"}
    if not isinstance(doc, dict):
        return {"valid": False, "reason": "ملف التصدير ليس كائن JSON."}
    return validate_export(doc)


def validate_export(doc):
    if doc.get("format") != EXPORT_FORMAT:
        return {"valid": False,
                "reason": f"صيغة غير معروفة: {doc.get('format')}"}
    version = doc.get("format_version")
    if not isinstance(version, int):
        return {"valid": False, "reason": "حقل format_version مفقود أو ليس عدداً."}
    if version > EXPORT_FORMAT_VERSION:
        return {"valid": False,
                "reason": f"ملف التصدير من إصدار أحدث ({version}) — حدِّث التطبيق أولاً."}
    if version < EXPORT_FORMAT_VERSION:
        return {"valid": False,
                "reason": f"ملف التصدير من إصدار قديم غير مدعوم ({version})."}
    data_raw = doc.get("data")
    if not isinstance(data_raw, dict):
        return {"valid": False, "reason": "حقل data مفقود أو ليس كائناً."}

    warnings, quarantined = [], []
    claimed = doc.get("sha256")
    if isinstance(claimed, str):
        recomputed = sha256_hex(json.dumps(
            canonical_data(data_raw), ensure_ascii=False, separators=(",", ":")))
        if claimed.lower() != recomputed:
            return {"valid": False,
                    "reason": "بصمة SHA-256 لا تطابق محتوى الملف — الملف تالف أو معدل."}
    else:
        warnings.append("الملف بلا بصمة SHA-256 (صيغة قديمة) — تم التحقق البنيوي فقط.")

    def valid_id_list(raw, field):
        if raw is None:
            warnings.append(f"حقل {field} غائب — استُخدمت قائمة فارغة.")
            return []
        if not isinstance(raw, list):
            quarantined.append((field, raw, "not-a-list"))
            return []
        out = []
        for v in raw:
            if isinstance(v, int) and MIN_AYAH <= v <= MAX_AYAH:
                out.append(v)
            else:
                quarantined.append((field, v, "ayah-out-of-range"))
        return out

    def dedup(ids, field):
        seen, out = set(), []
        for i in ids:
            if i in seen:
                quarantined.append((field, i, "duplicate"))
            else:
                seen.add(i)
                out.append(i)
        return out

    favs = dedup(valid_id_list(data_raw.get("favorites"), "favorites"), "favorites")
    hist = dedup(valid_id_list(data_raw.get("history"), "history"), "history")
    if len(hist) > MAX_HISTORY:
        warnings.append(f"السجل في الملف أطول من {MAX_HISTORY} — قُصّ إلى {MAX_HISTORY}.")
        hist = hist[:MAX_HISTORY]

    def valid_str_map(raw, field):
        if raw is None:
            warnings.append(f"حقل {field} غائب — استُخدمت خريطة فارغة.")
            return {}
        if not isinstance(raw, dict):
            quarantined.append((field, raw, "not-an-object"))
            return {}
        out = {}
        for kk, vv in raw.items():
            try:
                i = int(kk)
            except (TypeError, ValueError):
                quarantined.append((field, kk, "bad-ayah-key"))
                continue
            if not (MIN_AYAH <= i <= MAX_AYAH):
                quarantined.append((field, kk, "ayah-out-of-range"))
            elif not isinstance(vv, str) or not vv.strip():
                quarantined.append((field, kk, "empty-or-not-a-string"))
            else:
                out[i] = vv.strip()
        return out

    tags = valid_str_map(data_raw.get("tags"), "tags")
    notes = valid_str_map(data_raw.get("notes"), "notes")

    khatmah = 1
    kq = data_raw.get("khatmah_q")
    if kq is None:
        warnings.append("حقل khatmah_q غائب — استُخدم الافتراضي 1.")
    elif isinstance(kq, int) and MIN_KHATMAH <= kq <= MAX_KHATMAH:
        khatmah = kq
    else:
        quarantined.append(("khatmah_q", kq, "out-of-range-or-not-int"))

    reciters = []
    rr = data_raw.get("fav_reciters")
    if rr is None:
        warnings.append("حقل fav_reciters غائب — استُخدمت قائمة فارغة.")
    elif isinstance(rr, list):
        for r in rr:
            if isinstance(r, str) and r in KNOWN_RECITERS:
                if r not in reciters:
                    reciters.append(r)
            else:
                quarantined.append(("fav_reciters", r, "unknown-reciter"))
    else:
        quarantined.append(("fav_reciters", rr, "not-a-list"))

    warsh = False
    wr = data_raw.get("warsh_ready")
    if wr is None:
        warnings.append("حقل warsh_ready غائب — استُخدم false.")
    elif isinstance(wr, bool):
        warsh = wr
    else:
        quarantined.append(("warsh_ready", wr, "not-a-bool"))

    return {
        "valid": True,
        "data": {"favorites": favs, "history": hist, "tags": tags,
                 "notes": notes, "khatmah_q": khatmah,
                 "fav_reciters": reciters, "warsh_ready": warsh},
        "quarantined": quarantined,
        "warnings": warnings,
    }


# ── الدمج الآمن (مطابق UserExportData.mergeWith) ──────────────────────────
def merge_data(current, incoming):
    favs = list(current["favorites"])
    for i in incoming["favorites"]:
        if i not in favs:
            favs.append(i)
    hist = list(incoming["history"])
    for i in current["history"]:
        if i not in hist:
            hist.append(i)
    hist = hist[:MAX_HISTORY]
    tags = {**current["tags"], **incoming["tags"]}
    notes = {**current["notes"], **incoming["notes"]}
    return {
        "favorites": favs, "history": hist, "tags": tags, "notes": notes,
        "khatmah_q": max(current["khatmah_q"], incoming["khatmah_q"]),
        "fav_reciters": current["fav_reciters"] + [
            r for r in incoming["fav_reciters"]
            if r not in current["fav_reciters"]],
        "warsh_ready": current["warsh_ready"] or incoming["warsh_ready"],
    }


# ── الاستيراد (مطابق UserExportService.importFile) ────────────────────────
class ImportRejected(Exception):
    pass


def import_text(store, text, mode="merge", confirm_replace=False,
                backup_dir=None):
    """يستورد نص ملف تصدير إلى المخزن. يرمي ImportRejected دون أي كتابة
    عند رفض الملف أو غياب تأكيد الاستبدال."""
    v = validate_export_text(text)
    if not v.get("valid"):
        raise ImportRejected(v["reason"])
    incoming = v["data"]
    if mode == "replace" and not confirm_replace:
        raise ImportRejected("الاستبدال الكامل يتطلب تأكيداً صريحاً — لم يُكتب شيء.")
    backup_path = None
    if mode == "replace":
        os.makedirs(backup_dir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_path = os.path.join(backup_dir, f"pre-import-{stamp}.json")
        with open(backup_path, "w", encoding="utf-8") as f:
            f.write(export_text(store))
        # تحقق من النسخة الاحتياطية بإعادة قراءتها.
        with open(backup_path, encoding="utf-8") as f:
            bv = validate_export_text(f.read())
        if not bv.get("valid") or not data_equal(bv["data"], read_current(store)):
            raise ImportRejected("فشل كتابة النسخة الاحتياطية — أُلغي الاستيراد.")
    current = read_current(store)
    target = merge_data(current, incoming) if mode == "merge" else incoming
    save(store, target)
    if not data_equal(read_current(store), target):
        raise ImportRejected("فشل التحقق بعد الكتابة.")
    return {"mode": mode, "imported": incoming,
            "quarantined": v["quarantined"], "warnings": v["warnings"],
            "backup_path": backup_path}


# ── إطار الاختبار ─────────────────────────────────────────────────────────
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}"
          + (f" — {detail}" if detail else ""))


def settings_intact(before, after):
    return all(after.get(k) == before.get(k)
               for k in SETTINGS_KEYS + [LIB_SHA])


def main():
    tmp = tempfile.mkdtemp(prefix="tilawa_export_test_")
    backup_dir = os.path.join(tmp, "backups")
    print(f"مجلد الاختبار المؤقت: {tmp} (بيانات عينة فقط، لا ملفات حقيقية)")
    print(f"الحمولة القانونية للعينة:\n  {canonical_json(SAMPLE)}")
    print(f"  sha256 = {sha256_hex(canonical_json(SAMPLE))}\n")

    # ── 1. تصدير → استيراد في مخزن فارغ: تطابق سجلاً بسجلاً ──────────────
    print("== 1. تصدير → استيراد (مخزن فارغ) ==")
    src = sample_store()
    text = export_text(src)
    dst = empty_store()
    r = import_text(dst, text, mode="merge")
    check("التطابق سجلاً بسجلاً بعد الاستيراد",
          data_equal(read_current(dst), read_current(src)),
          f"favs={read_current(dst)['favorites']} khatmah={read_current(dst)['khatmah_q']}")
    check("لا ملف .tmp متبقٍ (الكتابة ذرية في المحوّل)",
          not any(f.endswith(".tmp") for f in os.listdir(tmp)))

    # ── 2. محاكاة إعادة التثبيت: مسح المخزن ثم الاستعادة من ملف التصدير ──
    print("== 2. محاكاة إعادة التثبيت (مسح ثم استعادة) ==")
    export_path = os.path.join(tmp, "tilawa-user-export-20261125-054500.json")
    with open(export_path, "w", encoding="utf-8") as f:
        f.write(text)
    wiped = sample_store()
    for k in USER_KEYS:  # إلغاء التثبيت يمسح بيانات التطبيق كلها.
        wiped.pop(k, None)
    check("المسح أزال بيانات المستخدم وأبقى الإعدادات",
          all(k not in wiped for k in USER_KEYS) and "mode" in wiped)
    with open(export_path, encoding="utf-8") as f:
        import_text(wiped, f.read(), mode="merge")
    check("الاستعادة بعد المسح مطابقة سجلاً بسجلاً",
          data_equal(read_current(wiped), read_current(src)),
          f"tags={read_current(wiped)['tags']} notes={len(read_current(wiped)['notes'])}")

    # ── 3–7. ملفات مرفوضة: يجب أن تُرفض دون مسح بيانات ──────────────────
    print("== 3–7. ملفات مرفوضة (بلا أي كتابة) ==")
    cases = {
        "ملف JSON تالف (نص غير JSON)": "{not json,,",
        "صيغة خاطئة": json.dumps({"format": "other-app", "format_version": 1,
                                   "data": {}}, ensure_ascii=False),
        "إصدار أحدث (2)": json.dumps(
            {"format": EXPORT_FORMAT, "format_version": 2, "data": {}},
            ensure_ascii=False),
        "حقل data مفقود": json.dumps(
            {"format": EXPORT_FORMAT, "format_version": 1}, ensure_ascii=False),
    }
    tampered = build_export(SAMPLE)
    tampered["data"]["tags"]["2"] = "معدَّل"  # تعديل دون إعادة حساب البصمة.
    cases["بصمة SHA-256 لا تطابق (تلاعب)"] = json.dumps(
        tampered, ensure_ascii=False)
    for name, bad in cases.items():
        store = sample_store()
        before = copy.deepcopy(store)
        try:
            import_text(store, bad, mode="merge")
            check(name, False, "قُبل الملف وكان يجب رفضه!")
        except ImportRejected as e:
            check(name, store == before, f"رُفض: {e}")

    # ── 8. حقل اختياري غائب (notes) مع بصمة معاد حسابها ─────────────────
    print("== 8. حقل غائب + ملف قديم بلا بصمة ==")
    partial = build_export(SAMPLE)
    del partial["data"]["notes"]
    partial["sha256"] = sha256_hex(json.dumps(
        canonical_data(partial["data"]), ensure_ascii=False,
        separators=(",", ":")))
    store = empty_store()
    r = import_text(store, json.dumps(partial, ensure_ascii=False), mode="merge")
    got = read_current(store)
    check("غياب notes يُقبل مع تحذير وباقي الحقول تُستورَد",
          got["notes"] == {} and got["favorites"] == [2, 255, 7]
          and any("notes" in w for w in r["warnings"]),
          f"warnings={r['warnings']}")
    legacy = build_export(SAMPLE)
    del legacy["sha256"]  # ملف قديم من خطة الترحيل §4.2 بلا بصمة.
    store = empty_store()
    r = import_text(store, json.dumps(legacy, ensure_ascii=False), mode="merge")
    check("ملف قديم بلا sha256 يُقبل مع تحذير",
          data_equal(read_current(store), SAMPLE) and len(r["warnings"]) == 1,
          f"warnings={r['warnings']}")

    # ── 9–12. الحجر الصحي: الفاسد يُعزَل ولا يوقف الاستيراد ──────────────
    print("== 9–12. الحجر الصحي ==")
    dirty = build_export(SAMPLE)
    dirty["data"]["favorites"] = [2, 255, 7, 99999, 2]      # خارج النطاق + تكرار
    dirty["data"]["history"] = [255, 2, 7, 88888]           # خارج النطاق
    dirty["data"]["tags"] = {"2": "تجويد", "7": "حفظ", "99999": "تالف"}
    dirty["data"]["fav_reciters"] = ["afasy", "unknown_reader"]
    dirty["sha256"] = sha256_hex(json.dumps(
        canonical_data(dirty["data"]), ensure_ascii=False, separators=(",", ":")))
    store = empty_store()
    r = import_text(store, json.dumps(dirty, ensure_ascii=False), mode="merge")
    got = read_current(store)
    check("معرّفات خارج النطاق تُعزَل والصالح يُستورَد",
          got["favorites"] == [2, 255, 7] and got["history"] == [255, 2, 7]
          and got["tags"] == {2: "تجويد", 7: "حفظ"},
          f"quarantined={len(r['quarantined'])}")
    check("قارئ غير معروف يُعزَل والمعروف يُستورَد",
          got["fav_reciters"] == ["afasy"]
          and any(q[0] == "fav_reciters" for q in r["quarantined"]))
    check("التكرار يُحفظ أول ظهور فقط",
          got["favorites"].count(2) == 1)

    bad_k = build_export(SAMPLE)
    bad_k["data"]["khatmah_q"] = 300
    bad_k["sha256"] = sha256_hex(json.dumps(
        canonical_data(bad_k["data"]), ensure_ascii=False, separators=(",", ":")))
    store = sample_store()
    store["khatmah_q"] = 42
    r = import_text(store, json.dumps(bad_k, ensure_ascii=False), mode="merge")
    check("ختمة خارج النطاق تُعزَل وتبقى الحالية (42)",
          read_current(store)["khatmah_q"] == 42
          and any(q[0] == "khatmah_q" for q in r["quarantined"]))

    # ── 13–14. الدمج الآمن: لا يمسح بيانات موجودة ────────────────────────
    print("== 13–14. الدمج الآمن ==")
    store = sample_store()
    store["favs"] = ["1"]
    store["tags"] = json.dumps({"1": "مراجعة"}, ensure_ascii=False)
    store["khatmah_q"] = 100
    incoming_text = export_text(sample_store())  # favs 2,255,7 + khatmah 42
    import_text(store, incoming_text, mode="merge")
    got = read_current(store)
    check("الدمج يبقي المفضلة الموجودة (1) ويضيف الجديدة",
          got["favorites"] == [1, 2, 255, 7], f"favs={got['favorites']}")
    check("الدمج يبقي وسم الآية 1 الموجود",
          got["tags"].get(1) == "مراجعة", f"tags={got['tags']}")
    check("الدمج يأخذ أكبر ختمة (100 لا 42 — التقدم لا يتراجع)",
          got["khatmah_q"] == 100)
    store2 = sample_store()
    store2["khatmah_q"] = 42
    import_text(store2, incoming_text, mode="merge")  # الملف فيه 42 أيضاً
    big = build_export({**SAMPLE, "khatmah_q": 100})
    import_text(store2, json.dumps(big, ensure_ascii=False), mode="merge")
    check("الدمج يرفع الختمة عند ملف أحدث (42 ← 100)",
          read_current(store2)["khatmah_q"] == 100)

    # ── 15–16. الاستبدال: بلا تأكيد يُرفض، وبتأكيد يستبدل + نسخة احتياطية ──
    print("== 15–16. الاستبدال ==")
    store = sample_store()
    before = copy.deepcopy(store)
    try:
        import_text(store, export_text(empty_store()), mode="replace",
                    confirm_replace=False, backup_dir=backup_dir)
        check("استبدال بلا تأكيد يُرفض", False, "قُبل دون تأكيد!")
    except ImportRejected:
        check("استبدال بلا تأكيد يُرفض دون كتابة", store == before)
    r = import_text(store, export_text(empty_store()), mode="replace",
                    confirm_replace=True, backup_dir=backup_dir)
    check("استبدال بتأكيد يمسح البيانات القديمة كلياً",
          read_current(store)["favorites"] == []
          and read_current(store)["khatmah_q"] == 1)
    check("نسخة احتياطية تلقائية كُتبت قبل الاستبدال",
          r["backup_path"] is not None and os.path.exists(r["backup_path"]),
          f"backup={r['backup_path']}")
    with open(r["backup_path"], encoding="utf-8") as f:
        bv = validate_export_text(f.read())
    check("النسخة الاحتياطية نفسها صالحة وتحتوي البيانات القديمة",
          bv.get("valid") and data_equal(bv["data"], read_current(
              {**sample_store()})),
          f"backup favs={bv['data']['favorites'] if bv.get('valid') else '—'}")

    # ── 17. السجل أطول من 100 يُقصّ ──────────────────────────────────────
    print("== 17. سقف السجل ==")
    big_hist = build_export({**SAMPLE, "history": list(range(1, 151))})
    store = empty_store()
    r = import_text(store, json.dumps(big_hist, ensure_ascii=False), mode="merge")
    got = read_current(store)
    check("السجل يُقصّ إلى 100 مع حفظ الأحدث أولاً",
          len(got["history"]) == 100 and got["history"][0] == 1
          and got["history"][-1] == 100)

    # ── 18. وسم بقيمة فارغة يُسقَط وباقي الوسوم تُستورَد ──────────────────
    print("== 18. قيمة فارغة ==")
    empty_tag = build_export(SAMPLE)
    empty_tag["data"]["tags"] = {"2": "تجويد", "7": "   "}
    empty_tag["sha256"] = sha256_hex(json.dumps(
        canonical_data(empty_tag["data"]), ensure_ascii=False,
        separators=(",", ":")))
    store = empty_store()
    r = import_text(store, json.dumps(empty_tag, ensure_ascii=False), mode="merge")
    check("وسم فارغ يُعزَل والوسم الصالح يُستورَد",
          read_current(store)["tags"] == {2: "تجويد"})

    # ── 19. الإعدادات وبصمة المكتبة لا تُمسّ في أي عملية ─────────────────
    print("== 19. الإعدادات وبصمة المكتبة ==")
    store = sample_store()
    before = copy.deepcopy(store)
    txt = export_text(store)
    import_text(store, txt, mode="merge")
    import_text(store, txt, mode="replace", confirm_replace=True,
                backup_dir=backup_dir)
    check("الإعدادات + lib_sha سليمة بعد تصدير واستيراد واستبدال",
          settings_intact(before, store),
          f"mode={store['mode']} lib_sha[:8]={store['lib_sha'][:8]}")

    # ── 20. خمول الاستيراد: استيراد الملف نفسه مرتين = نفس النتيجة ───────
    print("== 20. خمول الاستيراد ==")
    store = sample_store()
    txt = export_text(store)
    import_text(store, txt, mode="merge")
    once = read_current(store)
    import_text(store, txt, mode="merge")
    check("استيراد الملف نفسه مرتين يعطي النتيجة نفسها (بلا تكرار)",
          data_equal(read_current(store), once)
          and read_current(store)["favorites"] == [2, 255, 7])

    # ── النتيجة ───────────────────────────────────────────────────────────
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    print(f"\n== النتيجة: {passed} ناجح، {failed} فاشل (من {len(RESULTS)}) ==")
    if failed == 0:
        print("ALL EXPORT/IMPORT TESTS PASSED")
        return 0
    print("SOME TESTS FAILED")
    return 1


if __name__ == "__main__":
    sys.exit(main())
