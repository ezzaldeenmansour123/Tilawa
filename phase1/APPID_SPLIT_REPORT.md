# تقرير تصحيح applicationId + تجهيز دمج تقسيم main.dart — تلاوة

- **المستودع:** https://github.com/ezzaldeenmansour123/Tilawa — v1.0.0+1، التزام `07204f14`
- **التاريخ:** 2026-11-25
- **الأساس:** تقرير Phase 1 (`PHASE1_REPORT_2026-11-25.md` §1 و§3) + `phase1/SPLIT_PROGRESS.md` + قرارا المستخدم الملزمان (أ) اعتماد `com.tilawa.app.tilawa`، (ب) دمج التقسيم تدريجياً بعد اختبارات خضراء
- **النطاق:** فحص وتصحيح المعرّف + فحص نصي للنقل + تجهيز اختبارات وCI — **محلي فقط: لا دفع إلى GitHub، لا تعديل في المستودع الأصلي المتعقَّب، لا إنشاء keystore، لا تغيير توقيع، لا تغيير المعرّف الصحيح نفسه**

> قاعدة الصدق: «مصحَّح» = عُدّل الملف فعلاً وفُحص بعد التعديل. «صحيح أصلاً» = فُحص حرفياً ولا يحتاج تغييراً. «مجهَّز ولم يُشغَّل» = كُتبت الاختبارات وسير العمل لكن لا Flutter/Dart SDK في هذه البيئة فلم يُشغَّل `flutter analyze` ولا `flutter test` إطلاقاً. لا يُدَّعى نجاح أي اختبار لم يُشغَّل.

---

## 1. تصحيح applicationId — `com.tilawa.app.tilawa`

### 1.1 طريقة الفحص

بحث حرفي شامل (PCRE negative lookahead — يطابق `com.tilawa.app` كقيمة مستقلة فقط، لا كجزء من الصحيح):

```
grep -rPn 'com\.tilawa\.app(?!\.tilawa)' <tree>
```

النطاقات المفحوصة: `~/workspace/tilawa/` (كاملاً: `lib/`، `tools/`، `.github/workflows/build.yml`، `pubspec.yaml`، كل `.md`)، `~/workspace/tilawa-split/`، `~/workspace/tilawa-mushaf/`، `~/workspace/tilawa-poc/` (كاملاً: الكود، `.github/workflows/poc.yml`، `README.md`، `docs/`). استُثني `~/workspace/tilawa/phase1-venv/` (بيئة Python افتراضية — ملفات ثنائية/مكتبات، لا تحوي معرّف تطبيق) و`.git`.

**النتيجة قبل التصحيح:** موضعان خاطئان فعلياً فقط (سطر واحد في نسختين من ملف التدقيق) + 19 سطراً كلها في سياقات صحيحة (انظر §1.3). **لا يوجد أي ظهور للمعرّف الخاطئ — ولا للصحيح — في `lib/` أو `tools/` أو `pubspec.yaml` في أي نسخة** (صفر ظهور، خروج grep ‏1).

### 1.2 جدول التصحيحات (كل ملف)

| # | الملف | السطر | القيمة قبل | القيمة بعد | الحكم |
|---|---|---|---|---|---|
| 1 | `~/workspace/tilawa/AUDIT_2026-11-25.md` | 8 | `applicationId الحالي \`com.tilawa.app\`` | `applicationId الحالي \`com.tilawa.app.tilawa\`` | **مصحَّح في هذه الجولة** |
| 2 | `~/workspace/tilawa-mushaf/AUDIT_2026-11-25.md` | 8 | `applicationId الحالي \`com.tilawa.app\`` | `applicationId الحالي \`com.tilawa.app.tilawa\`` | **مصحَّح في هذه الجولة** |
| 3 | `~/workspace/tilawa-split/AUDIT_2026-11-25.md` | 8 | `com.tilawa.app.tilawa` | — (بلا تغيير) | صحيح أصلاً (صُحح في Phase 1) |

**ملاحظة على الملف رقم 1:** ملف `AUDIT_2026-11-25.md` في `~/workspace/tilawa/` **غير متعقَّب في git** (`git status` يظهره `??`؛ و`git diff --stat` فارغ بعد التعديل — لم يُمسّ أي ملف متعقَّب). تصحيحه هنا هو تنفيذ القرار (أ) في هذه المهمة صراحةً، وهو ما ينسخ قيد Phase 1 («الملف الأصلي ما زال يحمل القيمة الخاطئة، ونقله يحتاج قراراً صريحاً» — `SPLIT_PROGRESS.md` §2.1 و§7.1): القرار الصريح صدر الآن ونُفّذ. لم يُعَد كتابة التاريخ في `SPLIT_PROGRESS.md` نفسه — سجله يبقى كما كان، وهذا التقرير يوثّق النسخ.

### 1.3 ما بقي فيه `com.tilawa.app` حرفياً — وكلّه صحيح (لا يُغيَّر)

34 سطراً بعد التصحيح، كلها في أحد السياقات الصحيحة الثلاثة (19 في الملفات السابقة + 15 ظهرت مع مخرجات هذه الجولة وعمل موازٍ — انظر آخر صفين). أي «تصحيح» لها كان سيُفسد المعنى أو يكسر البناء:

| السياق | الملفات والأسطر | لماذا صحيح |
|---|---|---|
| قيمة `--org` في `flutter create` | `tilawa/.github/workflows/build.yml:80`، `tilawa-split/.github/workflows/build.yml:80`، `tilawa-mushaf/.github/workflows/build.yml:80` — `--org com.tilawa.app --project-name tilawa` | `--org` + `.` + اسم المشروع = `com.tilawa.app.tilawa`. تغييرها كان سيُنتج معرّفاً خاطئاً جديداً |
| قيمة `--org` لمشروع PoC | `tilawa-poc/README.md:60`، `tilawa-poc/.github/workflows/poc.yml:114` — `--org com.tilawa.app --project-name tilawa_poc` | تُنتج `com.tilawa.app.tilawa_poc` — معرّف PoC المستقل الصحيح، لا يستبدل «تلاوة» |
| سياق النفي/التوثيق في تقرير Phase 0 | `PHASE0_REPORT_2026-11-25.md:57` («الفعلي … وليس `com.tilawa.app`») و`:63` (شرح `--org`) — في النسخ الثلاث (الأصل + split + mushaf) | يذكر الخاطئة كخطأ موثّق، ويذكر الصحيح `com.tilawa.app.tilawa` في الأسطر 59–61 و425 و440 |
| توثيق التصحيح نفسه (تاريخ) | `phase1/SPLIT_PROGRESS.md:28، 36، 38، 39، 51، 52` و`PHASE1_REPORT_2026-11-25.md:29، 30` و`phase1/APPID_SPLIT_REPORT.md` (هذا التقرير، 9 أسطر) | تقتبس القيمة «قبل» في جدول التصحيح أو تشرح `--org`؛ تغييرها يزوّر سجل ما كان خاطئاً |
| ذكر مقصود في حارس CI الجديد | `tilawa-split/.github/workflows/split-check.yml` (4 أسطر: تعليق + نمط `grep` + رسالتا الخطأ/النجاح) | الحارس يجب أن يسمّي السلسلة التي يحرس ضدها — ذكرها هنا هو موضوع الفحص نفسه، لا معرّف مستخدم |
| سياق `--org` صحيح لـ PoC (ملف ظهر أثناء العمل) | `tilawa-poc/BUILD_READINESS.md:26، 126–127` — ملف لم يكن موجوداً عند بدء الفحص (أُنشئ 03:41 UTC من عمل موازٍ)؛ فُحص في نهاية الجولة | يقتبس `--org com.tilawa.app --project-name tilawa_poc` ويذكر الصحيح `com.tilawa.app.tilawa_poc` — صحيح، لا تصحيح مطلوب |

**ملفات فُحصت وصفر ظهور فيها للسلسلة أصلاً:** `PLAN_2026-11-25.md` (يذكر `applicationId` بلا قيمة)، `MIGRATION_PLAN_2026-11-25.md`، `MUSHAF_IMAGES_VERIFICATION_2026-11-25.md`، `POC_YAZINSAI_DESIGN_2026-11-25.md`، `SPLIT_PLAN_2026-11-25.md`، `README.md` (الأصل)، وكل ملفات `phase1/` الأخرى (`EXPORT_IMPORT.md`، `MUSHAF_TEXT_UI.md`، `POC_STATUS.md`، `RECITERS_PACKAGES.md`، `fts/`، `fts2/`، `packages/`، `export/`) — ما عدا `POC_STATUS.md` الذي يذكر الصحيح `com.tilawa.app.tilawa_poc` فقط.

**المعرّف الصحيح لم يُغيَّر أبداً** — كل ظهور لـ `com.tilawa.app.tilawa` (في `PHASE0_REPORT` أسطر 57/59–61/63/425/440، وفي التدقيق المصحَّح، وفي `PHASE1_REPORT`) بقي حرفياً، ولا يوجد `android/` أصلاً ليُغيَّر فيه شيء. **لا توقيع غُيّر ولا keystore أُنشئ.**

### 1.4 التحقق بعد التصحيح

- إعادة بحث `grep -rPn 'com\.tilawa\.app(?!\.tilawa)'` على النطاقات الأربعة: **صفر مواضع خاطئة متبقية** — كل النتائج الـ34 هي السياقات الصحيحة في §1.3 (19 سابقة + 9 في هذا التقرير نفسه + 4 في حارس CI الجديد + 2 في `BUILD_READINESS.md` من عمل موازٍ).
- `grep -c 'com\.tilawa\.app\.tilawa'` على نسخ التدقيق الثلاث: **1 في كل منها** (السطر 8 صحيح في الثلاث).
- `git diff --stat` في `~/workspace/tilawa/` فارغ — **لا ملف متعقَّب مُسّ**.

---

## 2. الفحص النصي لنقل التقسيم (إعادة تحقق مستقلة)

أُعيد فحص النقل في `~/workspace/tilawa-split/` من الصفر (لا اعتماد على ادعاء Phase 1 وحده):

| الفحص | النتيجة |
|---|---|
| `lib/data/models.dart` (60 سطراً) — الجسم (أسطر 6–60) مقابل `lib/db.dart.orig` الأسطر 46–100 | **مطابق حرفياً 55/55 سطراً** (diff فارغ) |
| `lib/core/theme.dart` (255 سطراً) — الكود (أسطر 12–255) مقابل `main.dart.orig` الأسطر 19–33 + 509–541 + 649–843 | **مطابق حرفياً 244/244 سطراً** — الفروق الوحيدة تجميلية: سطر تعليق القسم نُقل إلى ترويسة الملف (سطر 11)، وسطر فارغ واحد عند كل وصلة بين المقاطع الثلاثة |
| تعريفات مكررة | **صفر**: كل رمز منقول يظهر مرة واحدة في ملفه الجديد وصفراً كتعريف في الملف القديم — 4 نماذج + 3 قوائم (`models.dart`)، 14 لوناً + `buildTheme` + 7 أصناف رسم/أفاتار (`theme.dart`) |
| مواقع الاستخدام بقيت وتُغذَّى بالاستيراد | `main.dart`: `buildTheme(` ‏2، `teal` ‏26، `LogoMark` ‏5، `FloralCorner` ‏9، `RobotAvatar` ‏2، `MonogramAvatar` ‏1، `OrnateFrame` ‏1، `offlineTafsirs` ‏4، `onlineTafsirs` ‏1، `reciters` ‏6 — والاستيرادان موجودان: `main.dart:18` ‏`import 'core/theme.dart';`، `db.dart:47–48` ‏`import` + `export 'data/models.dart';` |
| توازن الأقواس (عدّ ساذج، لا يُغني عن المترجم) | `models.dart` ‏22/22، 6/6، 4/4؛ `theme.dart` ‏180/180، 22/22، 24/24؛ `main.dart` ‏2864/2864، 250/250، 457/457 — كلها متوازنة |
| اختلال الأقواس الهلالية في `db.dart` ‏387 مقابل 389 | **موجود أصلاً قبل النقل** (`db.dart.orig` ‏405 مقابل 407) — النقل أزال كتلة متوازنة 18/18 فحافظ على الفرق نفسه؛ من نصوص/تعليقات، وليس دليل خلل من النقل، وليس بديلاً عن `flutter analyze` |
| تسرّب حالة التطبيق إلى `theme.dart` | صفر ظهور لـ `settings` / `user` / `audio` / `navKey` / `Repo.i` / `AppSettings` / `UserData` |
| الاستيرادات | `models.dart`: صفر استيرادات (كود نقي)؛ `theme.dart`: `dart:math` ‏+ `package:material_ui/material_ui.dart` فقط |
| أحجام الملفات | `main.dart` ‏3959 ← **3717** سطراً (−242 صافياً: 243 منقولاً + 1 استيراد)؛ `db.dart` ‏549 ← **497** سطراً (−52 صافياً: 55 منقولاً + 3 أسطر)؛ التراجع محفوظ (`lib/main.dart.orig` 3959، `lib/db.dart.orig` 549، بصمتاهما مطابقة للأصل) |

**الخطر الأول المتبقي (غير موثَّق):** قائمة صادرات `material_ui` — لا `pubspec.lock` ولا cache حزم في هذه البيئة (`~/.pub-cache/hosted/pub.dev/` لا يحوي `material_ui`)، فلم يمكن التحقق أن `material_ui` يُصدّر كل رموز `theme.dart` (`Color`، `ColorScheme`، `ThemeData`، `CustomPainter`، `Widget`…). أول `flutter analyze` سيكشفه؛ والإصلاح الجاهز حينها: استيراد مباشر من `package:flutter/material.dart` في `theme.dart`.

---

## 3. الاختبارات المجهَّزة + أوامر التشغيل + CI

### 3.1 ملفات الاختبارات الجديدة (في نسخة العمل فقط — `~/workspace/tilawa-split/test/`)

لم يكن يوجد مجلد `test/` أصلاً. كُتب ملفان (278 سطراً) — **لم يُشغَّلا بعد** (لا Flutter/Dart SDK هنا؛ `which flutter dart` → غير موجود):

| الملف | الأسطر | التغطية | العدد |
|---|---|---|---|
| `test/models_test.dart` | 147 | `Surah`/`Ayah`/`Ijaz`/`Reciter` (ترتيب الحقول الموضعي + `sajda` + `fallbackEdition` الاختياري)؛ `reciters` ‏7 بالترتيب والمجلدات والـ fallback كما نُقلت؛ `offlineTafsirs` ‏3؛ `onlineTafsirs` ‏[14، 15، 90]؛ وصول النماذج عبر `export` ‏`db.dart` (ومنها `identical(db.reciters, reciters)`) | 9 اختبارات (groups ‏7) |
| `test/theme_test.dart` | 131 | الألوان الـ14 بقيم hex الحرفية؛ `buildTheme(false/true)` (السطوع، `primary`، `secondary`، `surface`، `scaffoldBackgroundColor`، `useMaterial3`، `centerTitle`، `elevation`، ألوان شريط التنقل)؛ اختبارات عرض (pump) ‏`LogoMark` (حجم `CustomPaint` ‏48×48)، `FloralCorner` بالاتجاهين، `OrnateFrame` (يعرض الابن + الوضع الليلي)، `MonogramAvatar` (الحرف الأول / `؟` للفارغ)، `RobotAvatar` (أيقونة `smart_toy_rounded`) | 3 اختبارات قيم + 7 اختبارات عرض |

**ما تثبته الاختبارات وما لا تثبته:** تثبّت أن النقل لم يغيّر أي قيمة وأن الودجتات تُعرض دون رمي استثناء — لا تثبت صحة المحتوى (معرّف القرطبي 90 مثبَّت كما نُقل مع تعليق أنه غير موثَّق، لا كادعاء صحة؛ وتهجئة fallback السديس `ar.abdulrahmanalsudais` مثبَّتة كما نُقلت مع تنبيه أن الـ API الحي يهجئها `ar.abdurrahmaansudais` — أي «تصحيح» لهما هنا قرار مستقل، لا جزء من التقسيم). لا تقارن لقطات قبل/بعد؛ ولا تستورد `main.dart` مباشرةً عمداً (تهيئة عموميات التطبيق عند الاستيراد خطر غير محسوب — تغطية `main.dart` عبر `flutter analyze` أولاً، ثم اختبار دخان للتطبيق كاملاً لاحقاً).

**فحص نصي للاختبارات نفسها (أُجري):** توازن الأقواس سليم في الملفين (147 سطراً: 127/127، 7/7، 22/22؛ 131 سطراً: 155/155، 2/2، 15/15)؛ كل رمز يستخدمه الاختبار موجود فعلاً في الملف المنقول المقابل (فحص آلي: 7 رموز نماذج + 21 رمز هوية)؛ `db.dart` آمن الاستيراد في الاختبار (أعلى مستوى فيه ثوابت ومجموعة حرفية فقط، لا استدعاء منصة عند الاستيراد).

### 3.2 أوامر التشغيل (في بيئة فيها Flutter SDK — لم تُشغَّل هنا)

```bash
cd ~/workspace/tilawa-split
flutter --version            # المتوقع: Flutter 3.50.1 (المثبَّت في README وCI)
flutter pub get
flutter analyze              # البوابة الأولى: يجب أن يكون أخضر، صفر errors/warnings
flutter test                 # البوابة الثانية: كل اختبارات test/ خضراء
flutter test test/models_test.dart test/theme_test.dart   # تشغيل منفرد للملفين
```

**معيار الأخضر قبل أي دمج:** `flutter analyze` صفر أخطاء/تحذيرات **و** `flutter test` كل الاختبارات ناجحة. أي فشل في `analyze` حول صادرات `material_ui` يُصلَّح بالاستيراد المباشر من `package:flutter/material.dart` ثم تُعاد البوابتان — لا دمج قبل ذلك.

### 3.3 سير عمل CI المنفصل — `~/workspace/tilawa-split/.github/workflows/split-check.yml` (70 سطراً)

- **المشغّلات:** `push` إلى فروع `feature/split-*` فقط + `workflow_dispatch` يدوياً. **لا يعمل على `main`، ولا يبني APK، ولا يصدر إصداراً.**
- **الخطوات (8):** checkout ← Flutter 3.50.1 (stable، مع cache) ← `flutter --version` ← `flutter pub get` ← `flutter analyze` ← `flutter test` ← حارس applicationId ← حارس النقل.
- **حارس applicationId (جديد):** يفشل إن ظهر `com.tilawa.app` في `lib/` أو `tools/` أو `pubspec.yaml` (يجب أن يكون صفراً هناك دائماً).
- **حارس النقل (جديد):** يفشل إن بقي أي تعريف منقول في الملف القديم (`Surah`/`Ayah`/`Ijaz`/`Reciter`/`reciters`/`offlineTafsirs`/`onlineTafsirs` في `db.dart`؛ `buildTheme`/`LogoMark`/`FloralCorner`/`OrnateFrame`/`MonogramAvatar`/`RobotAvatar` في `main.dart`).
- **تعارض موثَّق مع `build.yml`:** سير البناء الحالي ينفذ `rm -rf test` (سطر ~81) — **لا يُشغَّل `build.yml` على فرع التقسيم قبل إزالة ذلك السطر**، وإلا حذف الاختبارات الجديدة. إزالته قرار مستقل (نطاق Phase 0) ويجب أن تتم قبل الدمج.
- **فحص نصي للملف:** YAML يُحلَّل بنجاح (ملاحظة: PyYAML يقرأ المفتاح `on:` كمفتاح منطقي `True` — من خصائص YAML 1.1، وGitHub Actions يتعامل معه صحيحاً؛ المحتوى موثَّق: `push: {branches: [feature/split-*]}` + `workflow_dispatch` + 8 خطوات + تثبيت Flutter ‏3.50.1).
- **لم يُشغَّل بعد** — أول تشغيل يكون يدوياً من Actions على فرع `feature/split-models-theme` بعد إنشاء الفرع ودفع نسخة العمل إليه (الدفع نفسه ليس جزءاً من هذه المهمة).

---

## 4. خطة الدمج التدريجي (بعد اختبارات خضراء)

**البوابة العامة لكل خطوة:** `flutter analyze` + `flutter test` أخضر على فرع `feature/split-*` عبر `split-check.yml`، ثم مراجعة، ثم دمج خطوة واحدة فقط. لا تُدمج خطوتان معاً، ولا تُحذف ملفات `.orig` إلا بعد اكتمال التقسيم كاملاً وبناء ناجح على جهاز.

| الخطوة | الملف(ات) | ما يُنقل | شرط الدمج الخاص |
|---|---|---|---|
| **0 — هذه الجولة (جاهزة للتحقق)** | `lib/data/models.dart` + `lib/core/theme.dart` | تم النقل؛ الاختبارات وCI مجهَّزة | `analyze` + `test` أخضر (أول تشغيل في بيئة SDK) + مقارنة لقطات قبل/بعد للرئيسية والإعدادات على جهاز |
| **1** | `lib/core/widgets.dart` | `fmtDur`، `softCard`، `askText`، `emptyState` + `quranStyle` بالتوقيع الجديد (`{required bool amiri}`) — **بدون** `ayahCard` | اختبارات عرض للودجتات المنقولة؛ `quranStyle` يُختبر بالوضعين |
| **2** | الحالة والخدمات (الخطوات 4–8 من خطة التقسيم) | `core/settings.dart`، `core/user_data.dart`، `core/notifications.dart` (مع كسر حلقتي الاعتماد أ/ب بالردود)، `features/audio/audio_service.dart`، `features/qiraat/warsh_service.dart` | اختبارات خدمات (منطق نقي حيث أمكن)؛ لا تغيير في مفاتيح `SharedPreferences` ولا في سلوك الإشعارات/الصوت |
| **3** | `lib/data/search.dart` ثم `lib/data/repo.dart` | دوال البحث top-level + `TafsirHit` ثم صنف `Repo` كاملاً؛ يصبح `db.dart` ‏barrel مؤقتاً ثم يُحذف | **إعادة اختبار إصلاح FTS على قاعدة الـ6236 آية الحقيقية قبل الدمج** (الرقعة غير قابلة للدمج بصيغتها الحالية — انظر تقرير Phase 1 §2) |
| **4** | الصفحات (الخطوات 11–21) من الأقل تشابكاً إلى الأكثر | التفسير، القارئ، البحث، الصوت/القراءات، صفحات المستخدم، الرئيسية، ثم **المساعد أخيراً بفصله الثلاثي** (`AssistantPage` ‏405 أسطر → 3 ملفات إجبارياً)، ثم `BootPage`/`Shell` | ملف واحد كل مرة مع `analyze` + `test` أخضر؛ اختبار تنقّل/عرض لكل صفحة منقولة |
| **5 — النهاية** | `main.dart` النهائي ≈ 60–120 سطراً (bootstrap فقط: `main()` + `TilawaApp`) | حذف `.orig` + حذف `db.dart` بعد اكتمال الـ barrel | بناء APK تجريبي + اختبار جهاز كامل (تقليب، بحث، صوت، وضع الطيران) قبل اعتبار التقسيم مغلقاً |

**ما يمكن دمجه الآن (بعد البوابة الخضراء فقط):** الخطوة 0 — `models.dart` + `theme.dart` مع اختباراتهما. **ما بقي:** كل شيء آخر في `main.dart` (3717 سطراً، 50 صنفاً) وفي `db.dart` (497 سطراً: `normalizeAr`، دوال البحث، `Repo` كاملاً) — الجدول الكامل في `SPLIT_PROGRESS.md` §5.

---

## 5. ما لم يُختبر بعد — القائمة الكاملة

1. **`flutter analyze` و`flutter test` لم يُشغَّلا إطلاقاً** — لا Flutter/Dart SDK في هذه البيئة؛ الاختبارات وسير العمل مكتوبة وموثَّقة نصياً فقط. أول تشغيل موكول إلى بيئة SDK أو إلى `split-check.yml` على فرع feature.
2. **قائمة صادرات `material_ui` غير موثَّقة** — الخطر الأول على `analyze` (انظر §2).
3. **لا مقارنة لقطات (screenshots) قبل/بعد** على جهاز — التحقق البصري للهوية (الألوان، الشعار، الزخارف، الأفاتارات) ما زال معلقاً.
4. **لا اختبار دخان يستورد `main.dart` كاملاً** — تغطية التطبيق ككل تنتظر `analyze` أخضر أولاً.
5. **`split-check.yml` لم يُشغَّل في CI بعد** — يحتاج فرع `feature/split-*` ودفعاً (خارج نطاق هذه المهمة).
6. **سطر `rm -rf test` في `build.yml`** ما زال قائماً — خطر على الاختبارات الجديدة إن شُغّل البناء على فرع التقسيم (انظر §3.3).
7. **المعرّفات الخارجية المعلقة من Phase 0/1 لم تُمسّ:** معرّف القرطبي 90 غير موثَّق، وتهجئة fallback السديس — مثبَّتان كما نُقلا عمداً، لا كادعاء صحة.
8. **لا keystore أُنشئ، ولا توقيع غُيّر، ولا applicationId غُيّر في الكود** — كما أُمر. الأصل المتعقَّب بلا أي تعديل (`git diff --stat` فارغ؛ HEAD ما زال `07204f14`).

## 6. الملفات المسلمة في هذه الجولة

- [هذا التقرير](sandbox://workspace/tilawa/phase1/APPID_SPLIT_REPORT.md) — `~/workspace/tilawa/phase1/APPID_SPLIT_REPORT.md`
- اختبارات التقسيم (نسخة العمل): `~/workspace/tilawa-split/test/models_test.dart` (147 سطراً)، `~/workspace/tilawa-split/test/theme_test.dart` (131 سطراً)
- سير عمل CI المنفصل (نسخة العمل): `~/workspace/tilawa-split/.github/workflows/split-check.yml` (70 سطراً، 8 خطوات)
- تصحيحان في ملفات تقارير: `~/workspace/tilawa/AUDIT_2026-11-25.md:8` و`~/workspace/tilawa-mushaf/AUDIT_2026-11-25.md:8` (قبل: `com.tilawa.app` ← بعد: `com.tilawa.app.tilawa`)
- الأساس المعاد فحصه: [تقرير Phase 1](sandbox://workspace/tilawa/PHASE1_REPORT_2026-11-25.md) و[تقدم التقسيم](sandbox://workspace/tilawa/phase1/SPLIT_PROGRESS.md) + نسخة العمل `~/workspace/tilawa-split/`
