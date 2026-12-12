# حزمة تنفيذ رفع وبناء المرحلة 2 — جاهزة للتنفيذ من الأب (الوكيل الرئيسي)

**التاريخ:** 2026-11-25 ~21:47 Asia/Aden — **المصدر:** تقرير المرحلة 2 `~/workspace/tilawa/TASMEE_PHASE2_REPORT_2026-11-25.md` (§4).
**الحالة:** التحضير مكتمل والملفات متحقق منها. **الرفع والتشغيل لم يُنفَّذا** — المنسّق الفرعي لا يستطيع إطلاق مهام متصفح (browser.browse)، فالتنفيذ عبر المتصفح وتشغيل سيرَي البناء يجب أن يتم من الوكيل الرئيسي مباشرة.

## 1. التحقق المنفذ (قبل الرفع)

- **الدفعة 1 (برو): 18/18 ملفاً موجودة** تحت `~/workspace/tilawa-pro-full/` — القائمة مطابقة تماماً لـ §4 في التقرير.
- **الدفعة 2 (PoC): 9/9 ملفات موجودة** تحت `~/workspace/tilawa-poc/` — مطابقة لـ §4.
- **رأسا المستودعين متحقق منهما عبر موصل GitHub (قراءة فقط)** — لم يتحركا منذ إعداد المرحلة 2:
  - Tilawa-Pro `main`: `a1fc33a` — "Bump file_picker to ^10.3.3 (fix compileSdk 34 vs 36)" (2026-11-25T14:02:39Z) — حالة pro-build-24.
  - Tilawa-PoC `main`: `587a0c3` — "poc-13 fix: remove unnecessary cast in session_logic_test.dart (Analyze)" (2026-11-25T12:47:54Z) — حالة poc-14.
  - **أعد التحقق من HEAD قبل الرفع** (عامل موازٍ قد يدفع التزامات إصلاح بالتزامن).
- **`assets/web/bundle.js` موجود محلياً في الشجرتين (1,040,578 بايت) ويُستثنى من الرفع** — مولَّد محلياً ويُبنى في CI. لا يُمنح في أي مهمة متصفح.

## 2. ملاحظة اختلاف وُجدت أثناء التحقق (للأب — لم تُصلح)

تقرير المرحلة 2 §3.1 يقول إن `bundle.js` «مستثنى في `.gitignore`» — هذا صحيح في PoC فقط (`.gitignore` سطر 3: `assets/web/bundle.js`)، **وليس في برو**: `.gitignore` في `tilawa-pro-full/` يحتوي `web/node_modules/` فقط ولا يحتوي أي سطر لـ`bundle.js`. الرفع عبر المتصفح لا يتأثر (المنح ملف بملف)، لكن أي `git add` جماعي مستقبلي في شجرة برو قد يلتقط الحزمة المولَّدة (1MB). الإصلاح سطر واحد في `.gitignore` — وهو ملف خارج قائمة الرفع المثبتة (18 ملفاً)، فلم أُضِفه؛ يقرر الأب إضافته كالتزام لاحق صغير أو تركه.

## 3. الدفعة 1 — Tilawa-Pro (مهمة متصفح أولى)

- **المستودع:** `ezzaldeenmansour123/Tilawa-Pro` — **الفرع:** `main` — **الحساب:** ezzaldeenmansour123 (المتصفح المسجَّل).
- **رسالة الالتزام:** `Tasmee' Phase 2: permanent diagnostics, resumable downloads, CI hardening`
- **الملفات (نفس المسارات النسبية، كلها تحت `~/workspace/tilawa-pro-full/`):**

| المسار النسبي | الحجم (بايت) |
|---|---|
| lib/features/recitation/local_server.dart | 6,743 |
| lib/features/recitation/resumable_download.dart (جديد) | 7,252 |
| lib/features/recitation/model_manager.dart | 16,210 |
| lib/features/recitation/speech_engine.dart | 7,321 |
| lib/features/recitation/webview_engine.dart | 21,771 |
| lib/features/recitation/screens/recitation_screen.dart | 21,189 |
| lib/features/recitation/screens/model_screen.dart | 7,653 |
| lib/features/packages/packages_page.dart | 19,054 |
| lib/main.dart | 197,702 |
| assets/web/tilawa.html | 3,836 |
| tools/download_assets.py | 10,797 |
| test/resumable_download_test.dart (جديد) | 9,087 |
| test/model_manager_test.dart (جديد) | 5,905 |
| test/local_server_test.dart | 3,878 |
| web/package-lock.json (جديد) | 29,585 |
| web/smoke-bundle.mjs (جديد) | 3,839 |
| .github/workflows/build-pro.yml | 15,983 |
| .gitignore | 1,370 |

- **بعد الرفع:** تحقق من قائمة الالتزامات أن الالتزام الجديد هو HEAD على main.
- **تشغيل البناء:** `build-pro.yml` — `workflow_dispatch` بلا مدخلات، على main.
  - **تنبيه:** السير يُشغَّل أيضاً عند `push` إلى main — فالرفع نفسه يطلق تشغيلاً تلقائياً. لتجنب تشغيلين متزامنين على نفس الالتزام، تابع التشغيل الذي أطلقه الـpush، أو شغّل يدوياً كما في المهمة الأصلية؛ لا تشغّل الاثنين معاً.
- **التحقق عند النجاح:** إصدار جديد `pro-build-N` (الأخير كان pro-build-24 — المتوقع pro-build-25، لكن أكّد من صفحة Releases نفسها لا بالافتراض)، الأصل `Tilawa-Pro.apk`. رابط مباشر متوقع: `https://github.com/ezzaldeenmansour123/Tilawa-Pro/releases/download/pro-build-25/Tilawa-Pro.apk` — تحقق أنه يرجع HTTP 200 قبل تسليمه.

## 4. الدفعة 2 — Tilawa-PoC (مهمة متصفح ثانية)

- **المستودع:** `ezzaldeenmansour123/Tilawa-PoC` — **الفرع:** `main`.
- **رسالة الالتزام:** `Tasmee' Phase 2: permanent diagnostics, /ort/ fix, CI hardening`
- **الملفات (كلها تحت `~/workspace/tilawa-poc/`):**

| المسار النسبي | الحجم (بايت) |
|---|---|
| lib/local_server.dart | 6,954 |
| lib/webview_engine.dart | 21,165 |
| lib/screens/recitation_screen.dart | 19,583 |
| lib/main.dart | 5,921 |
| assets/web/tilawa.html | 2,779 |
| test/local_server_test.dart (جديد) | 3,283 |
| web/package-lock.json (جديد) | 29,585 |
| web/smoke-bundle.mjs (جديد) | 3,932 |
| .github/workflows/poc.yml | 9,011 |

- **بعد الرفع:** تحقق من قائمة الالتزامات أن الالتزام الجديد هو HEAD على main.
- **تشغيل البناء:** `poc.yml` — `workflow_dispatch` فقط (الـpush لا يشغّله)، المدخل `tier` = **lite** (مطلوب، خيار lite/full، الافتراضي lite).
- **التحقق عند النجاح:** إصدار جديد `poc-N` (الأخير كان poc-14 — المتوقع poc-15، أكّد من صفحة Releases)، الأصل `app-arm64-v8a-release.apk`. رابط مباشر متوقع: `https://github.com/ezzaldeenmansour123/Tilawa-PoC/releases/download/poc-15/app-arm64-v8a-release.apk` — تحقق أنه يرجع HTTP 200 قبل تسليمه.

## 5. قواعد التنفيذ (من المهمة الأصلية)

- الرفع عبر المتصفح فقط (browser.browse مع منح الملفات — مرّر كل ملف في حقل `files` بمساره في workspace). موصل GitHub يفشل 403 في الرفع.
- **لا ترفع أبداً:** `assets/web/bundle.js` ولا `web/node_modules/` ولا أي ملف خارج القائمتين أعلاه.
- لا تغيّر `applicationId` ولا التوقيع ولا أي ملف آخر.
- إن فشل أي تشغيل CI: اقرأ الخطوة الفاشلة من السجل وحدّد الملف والخطأ بدقة، ولا تعيد التشغيل أكثر من مرة دون إصلاح السبب.
- إن تعذّر منح ملف في المتصفح: أعد إرساله في مهمة متابعة بمنح جديد ولا تخمّن — معرّفات المنح غير مرئية للمساعد، وإن فقدها المتصفح يُعاد إرسال الملف بمنح جديد.
- **لا تبدأ المرحلة 3** (محرك المطابقة) — التسليم هنا روابط APK التجريبية + نتائج التحقق، أو تقرير فشل دقيق.

## 6. سياق سريع للمنفذ

- المرحلة 2 أصلحت جذور أعطال التسميع: شرطة `/ort/` في PoC، تشخيص دائم (تسجيل LocalServer + onerror/window.onerror + onConsoleMessage/onWebResourceError + فحص الجسر بإعادة محاولة 5×)، تقوية CI (`npm ci` + `package-lock.json` + `smoke-bundle.mjs` + فحص bundle.js داخل APK)، وتنزيل قابل للاستئناف في برو (Range + ‎.part + SHA).
- **تصحيح محوري:** لقطة 9:06 مساءً ليست من poc-14 — نص الخطأ موجود فقط في برو (`webview_engine.dart:186–189`)، وAPK poc-14 سليم (bundle.js 1,040,578 بايت). الأرجح أن اللقطة من Tilawa Pro pro-build-24 على الهاتف.
- التحقق المحلي قبل الرفع: برو analyze أخضر + test 148 نجاح/1 تخطّى؛ PoC analyze أخضر + test 33 نجاح؛ بصمتا الحزمة حتميتان ومطابقتان (برو `34c5acbe…`، PoC `ed8d3a22…`).
- ما لم يُختبر بعد: صفر جلسات هاتف؛ CI لم يُشغَّل إطلاقاً بعد هذه التغييرات — أول تشغيل CI هو الاختبار الحقيقي الأول لخطوات 2.4.
