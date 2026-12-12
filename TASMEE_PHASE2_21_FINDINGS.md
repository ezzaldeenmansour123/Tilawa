# نتائج البند 2.1 — مطابقة diff poc-14 وفحص APK poc-14 وسجل CI رقم 14

**التاريخ:** 2026-11-25 (مساءً، بتوقيت UTC ‏18:23–18:35 ≈ 21:23–21:35 Asia/Aden) — **قراءة فقط؛ لم يُعدَّل أي ملف كود في هذه المهمة.**
**المرجع:** `TASMEE_PHASE1_REPORT_2026-11-25.md` (§2.5 والبند 2.1 في §5) + اللقطة `~/workspace/user/files/91623_1_86on.jpg` (أُعيدت قراءتها هنا مباشرةً).
**المستودع:** https://github.com/ezzaldeenmansour123/Tilawa-PoC (عام — فُحص عبر GitHub API العام و`raw.githubusercontent.com`، بلا مصادقة).

---

## 0. الخلاصة التنفيذية — تصحيح مهم لتقرير المرحلة 1

| السؤال | الجواب المثبت |
|---|---|
| هل أضاف poc-14 حارس فحص للجسر؟ | **لا. لا يوجد أي commit لحارس الجسر بعد poc-13.** أحدث commit على `main` هو `587a0c3` (وهو نفسه tag `poc-14`)، والفرق الوحيد بينه وبين رأس poc-13 (`4b71dd3`) هو **سطر واحد في ملف اختبار** (إزالة cast). |
| هل نص الخطأ موجود في كود poc-14؟ | **لا، في أي مكان.** بحثٌ في كل الملفات ذات الصلة عند `587a0c3` (Dart + JS + HTML) أعطى صفر نتيجة. |
| هل APK poc-14 المنشور يحتوي `bundle.js` سليماً؟ | **نعم.** موجود، 1,040,578 بايت، `node --check` ناجح، ويُقيَّم في Node (مع stubs) دون رمي استثناء ويعرّف `window.TilawaPoc` بدواله الأربع. و`tilawa.html` موجود ومطابق لنسخة المستودع. |
| هل APK poc-14 المنشور يحتوي نص الحارس أصلاً؟ | **لا.** بحثٌ في `libapp.so` (UTF-8 وUTF-16LE وUTF-16BE) عن «جسر المحرك غير موجود» أعطى صفر نتيجة، بينما نص «انتهت مهلة تحميل النموذج» موجود (UTF-16LE) — أي أن طريقة البحث سليمة والنتيجة السلبية حقيقية. **APK poc-14 المنشور يستحيل أن ينتج رسالة الخطأ الظاهرة في اللقطة.** |
| هل نفّذ CI رقم 14 خطوتي بناء الويب ونجحتا؟ | **نعم.** التشغيل 14 (`587a0c3`، ‏`workflow_dispatch`) ناجح؛ الوظيفتان `node-smoke` و`build` ناجحتان؛ خطوة «Build web bundle» ناجحة. سجلات الخطوات التفصيلية (مخرجات `ls -lh`) غير متاحة دون مصادقة (403). |
| إذن من أين جاء نص الخطأ في اللقطة؟ | نص الخطأ موجود في مكان واحد فقط في كل الأشجار المفحوصة: **Tilawa Pro** — `~/workspace/tilawa-pro-full/lib/features/recitation/webview_engine.dart:186–189` (فحص `window.TilawaPro`). وهو الآن موجود أيضاً في الشجرة المحلية للـPoC، لكن ذلك **تعديل متزامن أثناء هذه المهمة** (انظر §4)، وليس كود poc-14. |
| سبب فشل poc-14 محدداً؟ | **لا يمكن تحديده — لأن الفشل المبلَّغ لا ينتمي إلى poc-14 أصلاً.** اللقطة (9:06 مساءً) صدرت على الأرجح من **Tilawa Pro v1.1.0+1 (pro-build-24)** المثبَّت على الهاتف، لا من APK poc-14. التفصيل في §5. |

---

## 1. قائمة diff الموثقة — commits على `main` بعد `4b71dd3`

### 1.1 حالة الفرع والوسوم

- الفروع: فرع واحد فقط — `main` عند `587a0c3`.
- الوسوم: `poc-14 → 587a0c3`، `poc-12 → d8c3840`، `poc-11 → ae06ac9`، `poc-10 → bb3d452`، `poc-9 → bdb13b5`. لا يوجد وسم `poc-13` إطلاقاً.
- أحدث 5 commits على `main` (من GitHub API):
  - `587a0c3` — 2026-11-25T12:47:54Z — `poc-13 fix: remove unnecessary cast in session_logic_test.dart (Analyze)`
  - `4b71dd3` — 2026-11-25T12:33:04Z — `poc-13: session logic tests`
  - `96ee6c2` — 2026-11-25T12:32:42Z — `poc-13: setup screen, session screen, results screen`
  - `94e41e5` — 2026-11-25T12:32:12Z — `poc-13: session logic, progress store, surah names, engine segments, main wiring`
  - `d8c3840` — 2026-11-25T12:12:41Z — `Fix silent start: loading indicator + catch-all error in recitation screen (poc-12)`

### 1.2 الـdiff الوحيد بعد poc-13: `4b71dd3...587a0c3`

نتيجة `GET /repos/.../compare/4b71dd3...587a0c3`: الحالة `ahead`، ‏`ahead_by: 1`، ملف واحد فقط:

| الملف | إضافات | حذف | التغيير |
|---|---|---|---|
| `test/session_logic_test.dart` | 1 | 2 | إزالة cast زائد في اختبار JSON round-trip فقط |

```diff
@@ -216,8 +216,7 @@ void main() {
     test('SessionResult JSON round-trip preserves the numbers', () {
       final r = _sampleResult();
-      final back = SessionResult.fromJson(
-          r.toJson() as Map<String, dynamic>);
+      final back = SessionResult.fromJson(r.toJson());
       expect(back.matchedWords, r.matchedWords);
```

**لا يوجد أي تغيير آخر بعد poc-13: لا `lib/webview_engine.dart`، لا `web/src/bridge.js`، لا `assets/web/tilawa.html`، لا `.github/workflows/poc.yml`، لا `lib/local_server.dart`.** أي أن «poc-14» = كود poc-13 نفسه + إصلاح Analyze في اختبار واحد. وهذا يفسّر أيضاً لماذا فشل تشغيل CI رقم 13 (عند `4b71dd3`) ونجح رقم 14 (عند `587a0c3`): الفرق الوحيد بينهما هو إصلاح الـAnalyze هذا.

### 1.3 البحث عن نص الخطأ في شجرة `587a0c3` (نُسخة raw من GitHub)

نُزّلت الملفات التالية من `raw.githubusercontent.com/.../587a0c3...` وفُحصت بـgrep:

- `lib/webview_engine.dart` (14,013 بايت)، `lib/speech_engine.dart`، `lib/screens/recitation_screen.dart`، `lib/local_server.dart`، `assets/web/tilawa.html`، `web/src/bridge.js`، `web/build.mjs`، `.github/workflows/poc.yml`

نتيجة البحث عن `جسر المحرك` / `لم تُحمَّل` / `غير موجود في الصفحة` / `أعد بناء`: **صفر نتيجة في كل الملفات.**

ما يوجد فعلاً في `webview_engine.dart` عند `587a0c3` (تدفق `load()`، الأسطر 118–160 تقريباً كما في تقرير المرحلة 1):

1. `onPageFinished` يكمل `_pageLoaded`، ثم مهلة صفحة 30 ث برسالة `انتهت مهلة تحميل صفحة المحرك`.
2. **بلا أي فحص للجسر** يستدعي مباشرة `window.TilawaPoc.init({...})` (السطر 145).
3. مهلة نموذج 120 ث برسالة `انتهت مهلة تحميل النموذج (120 ثانية)`.

وما يوجد في `bridge.js` عند `587a0c3`: `window.TilawaPoc = {` في السطر 45، بعد `import { createTilawa, loadWebModel } from '@tilawa/core/web'` (السطر 31). رسائل الخطأ الوحيدة التي يرسلها الجسر عبر `TilawaBridge` هي: `فشل تحميل النموذج: …`، `تعذّر فتح الميكروفون: …`، `المحرك غير محمّل بعد` — **لا رسالة عن الجسر نفسه.**

وما يوجد في `recitation_screen.dart` عند `587a0c3`: التقاط `on SpeechEngineException` (سطر 184) يعرض نص الاستثناء كما هو، و`catch` عام (سطر 186–187) يعرض `خطأ غير متوقع: $e`. فلو كان الجسر غائباً في هذا الكود لظهر `خطأ غير متوقع: …TypeError…` لا `SpeechEngineException: جسر المحرك…`.

### 1.4 أين يوجد نص الخطأ فعلاً؟ — Tilawa Pro فقط

البحث الموجَّه في الأشجار المحلية (Dart/JS/HTML/MD) وجد النص في موضع كود واحد فقط:

**`~/workspace/tilawa-pro-full/lib/features/recitation/webview_engine.dart:186–189`** (الأسطر 161–202 كاملةً أدناه):

```dart
// PRE-FLIGHT (added 2026-11-25 after the poc-12 phone failure).
// ... before calling init, fetch each served file over HTTP and
// demand 200 + non-empty, and verify the bridge object exists.
setStage('جارٍ التحقق من حزمة المحرك (bundle.js)…');
await _checkServed(
  '${_server!.baseUrl}bundle.js',
  'حزمة المحرك (bundle.js)',
);
setStage('جارٍ التحقق من ملفات التشغيل عبر الخادم المحلي…');
for (final name in kOrtWasmFiles) {
  await _checkServed(
    '${_server!.baseUrl}ort/$kOrtWebVersion/$name',
    'ملف التشغيل $name',
  );
}
setStage('جارٍ التحقق من جسر المحرك…');
final bridge = await _controller!.runJavaScriptReturningResult(
  "window.TilawaPro ? 'yes' : 'no'",
);
if (!bridge.toString().contains('yes')) {
  throw SpeechEngineException(
      'جسر المحرك غير موجود في الصفحة — حزمة المحرك (bundle.js) لم '
      'تُحمَّل. أعد بناء الحزمة أو أعد تشغيل التطبيق.');
}
```

**منطق الحارس في Pro بالضبط:**
1. `_checkServed(bundle.js)`: طلب HTTP من الخادم المحلي، يشترط رمز 200 + جسم غير فارغ، وإلا يرمي رسالة مختلفة (`… غير متاح من الخادم المحلي (HTTP …)` / `… وصل فارغاً …`).
2. `_checkServed` لكل ملف WASM (`ort/1.30.0/<name>`) بنفس الشرط.
3. `runJavaScriptReturningResult("window.TilawaPro ? 'yes' : 'no'")` — فحص لمرة واحدة بلا إعادة محاولة؛ إن لم يحتوِ الرد `yes` رمى رسالة الخطأ الظاهرة في اللقطة حرفياً.
4. ملاحظة مهمة: هذا الحارس يفحص `window.TilawaPro` لا `window.TilawaPoc` — فهو خاص بشجرة برو، ولا يمكن أن يصدر عن شجرة PoC إطلاقاً.

---

## 2. فحص APK poc-14 المنشور

- الرابط: https://github.com/ezzaldeenmansour123/Tilawa-PoC/releases/download/poc-14/app-arm64-v8a-release.apk
- نُزّل إلى `/tmp/poc-14.apk`: **17,393,222 بايت**، مطابق لحجم الأصل في Release API (17,393,222).
- SHA-256 (محسوب محلياً): `e623d43de2891e6fcbd3e511237226149d46187890643d53b5f55dc943755e75`
- النوع: `Android package (APK), with gradle app-metadata.properties`.

### 2.1 محتويات `flutter_assets` (من `unzip -l`)

| المسار داخل APK | الحجم (بايت) |
|---|---|
| `assets/flutter_assets/assets/web/bundle.js` | **1,040,578** |
| `assets/flutter_assets/assets/web/tilawa.html` | 1,518 |
| `assets/flutter_assets/AssetManifest.bin` | 221 |
| `assets/flutter_assets/FontManifest.json` | 82 |
| `assets/flutter_assets/NOTICES.Z` | 103,499 |
| `assets/flutter_assets/NativeAssetsManifest.json` | 45 |

**`bundle.js` موجود وغير فارغ، و`tilawa.html` موجود.** لا أصول نماذج في APK (كما هو متوقع: النموذج/المرجع/WASM تنزيل runtime).

### 2.2 فحص `bundle.js` المستخرج من APK

- SHA-256: `ed8d3a22ac9cdf93c498d8be8b0e60ea816b8f4df0809ff04d18ab99fe4e9097`
- `node --check bundle.js`: **ناجح (OK)** — لا خطأ نحوي.
- البحث عن `TilawaPoc` في الملف المضغّط: موضع واحد — `window.TilawaPoc={async init(e){let t=performance.now()…` — أي أن التعريف موجود في الحزمة.
- **تقييم فعلي في Node** (مع stubs دنيا: `window=self=globalThis`، ‏`navigator.hardwareConcurrency=4`، ‏`document.getElementById`، ‏`location=http://127.0.0.1/`): **لا استثناء في المستوى الأعلى**، و`typeof window.TilawaPoc === 'object'` بمفاتيح `init,startSession,stopSession,dispose`.
  - قيد: هذا اختبار Node مع stubs، لا WebView على Android؛ يثبت أن الحزمة سليمة نحوياً ولا ترمي فور تقييمها في بيئة شبيهة، ولا يثبت سلوكها داخل WebView مع `onnxruntime-web` الحقيقي.
- `tilawa.html` المستخرج **مطابق بايتاً** لنسخة المستودع عند `587a0c3` (`diff` بلا فرق) — `<script src="/bundle.js"></script>` في السطر 20، بلا `onerror`.

### 2.3 فحص `libapp.so` — هل يحتوي APK نص الحارس؟

`lib/arm64-v8a/libapp.so` (5,112,792 بايت) فُحص بحثاً عن سلاسل بثلاثة ترميزات (UTF-8 وUTF-16LE وUTF-16BE):

| السلسلة | النتيجة |
|---|---|
| `جسر المحرك غير موجود` | **غير موجود بأي ترميز** |
| `جارٍ التحقق من جسر المحرك` | **غير موجود بأي ترميز** |
| `onStage` | غير موجود |
| `انتهت مهلة تحميل النموذج` | **موجود (UTF-16LE)** — شاهد ضبط: سلاسل Dart العربية تُخزَّن UTF-16LE في اللقطة وقابلة للكشف، فالنتيجتان السلبيتان أعلاه حقيقيتان لا قصور بحث |
| `window.TilawaPoc` | موجود (UTF-8) |

**الاستنتاج: APK poc-14 المنشور مبني من كود بلا حارس جسر، ويحتوي حزمة ويب سليمة. لا يمكن لهذا الـAPK أن يعرض رسالة الخطأ الظاهرة في اللقطة.**

---

## 3. سجل تشغيل CI رقم 14

- التشغيل: `id 45617299994`، ‏`run_number 14`، الاسم `Build Tilawa PoC APK`، المسار `.github/workflows/poc.yml`، الحدث `workflow_dispatch`، الفاعل `ezzaldeenmansour123`.
- `head_sha: 587a0c3b3af42abaa55eb5a74b7a4d0a39f56173` (مطابق لـtag poc-14)، الفرع `main`.
- أُنشئ 2026-11-25T12:48:23Z، اكتمل 12:55:13Z، الحالة `completed`، النتيجة **`success`**.
- للمقارنة: التشغيل 13 (عند `4b71dd3`) نتيجته **`failure`**؛ 12 و11 و10 ناجحة.

### 3.1 الوظائف والخطوات (من Jobs API — كلها `success`)

| الوظيفة | الخطوات |
|---|---|
| `node-smoke` (12:48:26–12:48:48Z) | Set up job ✓، checkout ✓، setup-node ✓، **Download lite model + reference (SHA-verified)** ✓، **Install engine + runtime** ✓، **Node smoke test (load model, silence session)** ✓ |
| `build` (12:48:50–12:55:13Z) | Set up job ✓، checkout ✓، Set up Java 21 ✓، Set up Flutter 3.50.1 ✓، Set up Node 20 ✓، **Build web bundle** ✓، **Download model assets (SHA-verified)** ✓، Create Android project files ✓، Get dependencies ✓، **Analyze** ✓، **Test** ✓، **Build release APK (arm64 only)** ✓، Upload APK artifact ✓، **Publish PoC release** ✓ |

**إذن: خطوتا بناء الويب نُفّذتا فعلاً ونجحتا** — `node-smoke` (تبني الحزمة ثم `test -s ../assets/web/bundle.js` ثم اختبار دخان Node يمرّر `@tilawa/core/node` — لا ينفّذ `bundle.js` نفسه) ووظيفة `build` (الخطوة «Build web bundle»: `npm install` ثم `npm run build` ثم `ls -lh ../assets/web/bundle.js` فقط، بلا أي فحص حجم/سلامة).

### 3.2 ما لم يمكن التحقق منه

- **سجلات الخطوات التفصيلية غير متاحة:** `GET .../actions/runs/45617299994/logs` يرجع **403** دون مصادقة. فمخرجات `ls -lh` الفعلية لحجم الحزمة في تشغيل 14 لم تُقرأ من السجل؛ لكن حجم الحزمة داخل APK المنشور (1,040,578 بايت) يثبت أن خطوة البناء أنتجت حزمة كاملة، وهو بديل أقوى من السجل.
- ملاحظة على `poc.yml` عند `587a0c3`: لا يوجد `package-lock.json` في المستودع (الخطوة تستخدم `npm install` لا `npm ci`)؛ وفحص `test -s` موجود فقط في وظيفة `node-smoke` على عدّاء آخر، لا في وظيفة `build` نفسها.

---

## 4. تحذير منهجي: الشجرة المحلية للـPoC تغيّرت أثناء هذه المهمة

أثناء تنفيذ هذه المهمة (نافذة UTC ‏18:23–18:26، أي 21:23–21:26 Asia/Aden) كان وكيل آخر ينفّذ بنود المرحلة 2 (2.2/2.3/2.4) على الشجرة المحلية نفسها `~/workspace/tilawa-poc/`. الدليل بالطوابع الزمنية (UTC):

| الملف | وقت التعديل | التغيير |
|---|---|---|
| `web/package-lock.json` | 18:23:52 | أُنشئ (جديد) |
| `web/node_modules/` | 18:24:05 | ثُبّتت الاعتماديات |
| `assets/web/bundle.js` | 18:24:31 | بُني محلياً |
| `lib/local_server.dart` | 18:25:17 | إصلاح شرطة `/ort/` (`/${path.substring(5)}`) + تسجيل كل طلب `_logRequest` |
| `assets/web/tilawa.html` | 18:25:46 | تعديل |
| `lib/screens/recitation_screen.dart` | 18:25:49 | تعديل |
| `lib/webview_engine.dart` | 18:25:42 / 18:26:24 | **أُضيف الحارس** + مهلة 60 ث + `onStage` + `onConsoleMessage`/`onWebResourceError` + `_checkServed` |
| `test/local_server_test.dart`، `lib/main.dart` | 18:26:02 / 18:26:24 | تعديل |

**أثر ذلك على هذه المهمة:** بحثي الأول عن نص الخطأ في الشجرة المحلية (نحو 18:23) أعطى **صفر نتيجة** — صحيح حينها ومطابق لما قاله تقرير المرحلة 1. وبحث لاحق (بعد 18:26) وجد النص في `lib/webview_engine.dart:213`. **الحارس الموجود الآن محلياً هو عمل المرحلة 2 الجاري، منقول من Pro، وليس كود poc-14.** صيغته المحلية (للتوثيق، لا للاعتماد كدليل على poc-14):

```dart
// lib/webview_engine.dart (محلي، بعد تعديلات 18:25–18:26 UTC)
setStage('جارٍ التحقق من حزمة المحرك (bundle.js)…');
await _checkServed('${_server!.baseUrl}bundle.js', 'حزمة المحرك (bundle.js)');
setStage('جارٍ التحقق من ملفات التشغيل عبر الخادم المحلي…');
for (final name in kOrtWasmFiles) {
  await _checkServed('${_server!.baseUrl}ort/$kOrtWebVersion/$name', 'ملف التشغيل $name');
}
setStage('جارٍ التحقق من جسر المحرك…');
var bridgeFound = false;
for (var attempt = 0; attempt < 5; attempt++) {
  final bridge = await _controller!.runJavaScriptReturningResult(
    "typeof window.TilawaPoc !== 'undefined' && "
    "typeof window.TilawaPoc.init === 'function' ? 'yes' : 'no'",
  );
  if (bridge.toString().contains('yes')) { bridgeFound = true; break; }
  await Future<void>.delayed(const Duration(milliseconds: 400)); // حارس سباق (فرضية 3 في §2.5)
}
if (!bridgeFound) {
  throw SpeechEngineException(
      'جسر المحرك غير موجود في الصفحة — حزمة المحرك (bundle.js) لم '
      'تُحمَّل. أعد بناء الحزمة أو أعد تشغيل التطبيق.');
}
```

**خلاصة التحذير:** أي فحص مستقبلي يجب أن يفرّق بين ثلاث حالات: (أ) كود المستودع عند tag poc-14 (ثابت — وهو المرجع الصحيح لهذا البند)، (ب) الشجرة المحلية قبل 18:23 UTC (كانت poc-13)، (ج) الشجرة المحلية بعد 18:26 UTC (مرحلة 2 جارية — لا تُستخدم دليلاً على poc-14).

---

## 5. ما سبب فشل poc-14 إذن؟ — الجواب المحدد

### 5.1 ما أمكن تحديده تحديداً لا افتراضاً

1. **اللقطة لا يمكن أن تكون من APK poc-14 المنشور.** الدليل مزدوج ومستقل: (أ) كود المصدر عند tag poc-14 لا يحتوي نص الخطأ في أي ملف؛ (ب) ثنائي APK المنشور (`libapp.so`) لا يحتوي النص بأي ترميز، بينما يحتوي نص مهلة 120 ث — أي أن الـAPK مبني فعلاً من ذلك الكود.
2. **حزمة الويب في APK poc-14 سليمة** (موجودة، 1,040,578 بايت، نحوياً صحيحة، تُقيَّم دون رمي وتعرّف الجسر في Node مع stubs)، وCI رقم 14 بناها ونشرها بنجاح من `587a0c3`.
3. **نص الخطأ مطابق حرفياً لحارس Tilawa Pro** (`webview_engine.dart:186–189`، فحص `window.TilawaPro`)، وشاشة الإعداد في اللقطة مطابقة لشاشة برو أيضاً (نفس سطر «غير محمَّل بعد — يُحمَّل عند بدء التسميع» في `recitation_screen.dart:370` و«تحديث الحالة» في `:385`).

### 5.2 التفسير الأرجح (بدرجة عالية، لا يقينية مطلقة)

**اللقطة المرسلة 9:06 مساءً أُخذت من Tilawa Pro v1.1.0+1 (pro-build-24، نُشر 17:11) المثبَّت على هاتف المستخدم، لا من poc-14** — المستخدم كان يختبر برو في المساء، ونُسبت اللقطة إلى poc-14 خطأً (أُرسلت في شات فُل مارك لا شات تلاوة أصلاً). البديل الوحيد هو APK بُني محلياً من شجرة غير مدفوعة تحتوي الحارس، ولا يوجد أي دليل عليه (فرع واحد، ولا commit بهذا النص في أي مكان في المستودع).

### 5.3 إن كانت اللقطة من Pro فعلاً — ماذا يعني الحارس حينها؟

في Pro يمرّ الحارس **بعد** فحص مسبق ناجح (`_checkServed` لـ`bundle.js` ثم لملفي WASM: ‏200 + غير فارغ). ففشل فحص الجسر بعدها يعني تحديداً واحداً من ثلاثة، بهذا الترتيب:

1. **الحزمة وُقدِّمت (200 + غير فارغة) لكن تقييمها رمى استثناءً قبل تعريف `window.TilawaPro`** — فرضية المرحلة 1 (§2.5، رقم 1) تبقى الأقوى، لكنها الآن تخص حزمة **برو** لا PoC، ولم تُفحص حزمة برو في APK برو هنا (خارج نطاق هذا البند).
2. **سباق توقيت**: حارس Pro يفحص مرة واحدة بلا إعادة محاولة، و`onPageFinished` قد يسبق اكتمال تنفيذ السكربت — والنسخة المحلية الجديدة للـPoC (§4) تعالج هذا بخمس محاولات × 400ms، بينما Pro ما زال بلا إعادة محاولة.
3. صفحة مخزّنة/قديمة في WebView أو خادم محلي قدّم `tilawa.html` دون `bundle.js` في تلك المحاولة.

**الإثبات النهائي يحتاج:** تأكيد أي تطبيق كان مثبَّتاً على الهاتف وقت اللقطة (poc-14 أم برو)، ثم `chrome://inspect` (Network: هل طُلب `/bundle.js`؟ وما رمزه؟ Console: هل يوجد استثناء من الحزمة؟)، ثم فكّ APK برو (pro-build-24) وفحص `bundle.js` فيه بالطريقة نفسها المستخدمة هنا.

### 5.4 تصحيح لفرضيات المرحلة 1 (§2.5)

- الفرضية 1 (استثناء أثناء التقييم قبل التعريف) تبقى آلية مفسِّرة **لرسالة الحارس حيثما ظهرت**، لكنها **لا تفسّر poc-14**: حزمة poc-14 تُقيَّم سليمة في Node، ولا يوجد حارس في poc-14 أصلاً ليعرضها.
- الفرضية 2 (404/500 من الخادم) **منفية بالنسبة لـAPK poc-14** (الحزمة موجودة في APK)، وتبقى قائمة فقط إن كانت اللقطة من Pro ولم تُفحص حزمته بعد.
- الفرضية 3 (سباق توقيت) تبقى قائمة لحارس Pro (فحص مرة واحدة)، وقد عولجت في النسخة المحلية الجديدة للـPoC بإعادة المحاولة.

---

## 6. الملفات والأدلة المستخدمة

- المستودع: `GET /repos/ezzaldeenmansour123/Tilawa-PoC/commits?sha=main`، `.../compare/4b71dd3...587a0c3`، `.../branches`، `.../tags`، `.../releases`، `.../actions/runs`، `.../actions/runs/45617299994/jobs` (كلها عبر GitHub API العام، بلا مصادقة).
- كود `587a0c3` من `raw.githubusercontent.com` (نُسخة عمل في `/tmp/poc14-src/` — ملفات مؤقتة، ليست من مخرجات المهمة).
- APK: `/tmp/poc-14.apk` (17,393,222 بايت، SHA-256 ‏`e623d43d…755e75`)؛ `bundle.js` مستخرج في `/tmp/poc14-apk/assets/flutter_assets/assets/web/` (SHA-256 ‏`ed8d3a22…e9097`).
- اللقطة: `~/workspace/user/files/91623_1_86on.jpg` (أُعيدت قراءتها مباشرةً — نص بطاقة الخطأ مطابق حرفياً لنص حارس Pro).
- لم يُرفع شيء، ولم يُشغَّل CI، ولم يُعدَّل أي ملف كود في هذه المهمة. التعديلات المرصودة على `~/workspace/tilawa-poc/` أثناء المهمة صادرة عن وكيل آخر (تنفيذ المرحلة 2 الجاري)، ووثّقت هنا كتحذير منهجي فقط.
