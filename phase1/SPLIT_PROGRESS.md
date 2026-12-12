# تقرير تقدّم تقسيم main.dart — Phase 1 (الخطوتان 1 و2)

- **التاريخ:** 2026-11-25
- **المستودع:** https://github.com/ezzaldeenmansour123/Tilawa — v1.0.0+1، التزام `07204f14`
- **نسخة العمل:** `~/workspace/tilawa-split/` (مستقلة، بلا `.git`، قابلة للتراجع)
- **الأصل:** `~/workspace/tilawa/` — **لم يُمسّ** (باستثناء هذا التقرير نفسه في `phase1/`، وهو المخرج المطلوب)
- **الحالة العامة: مسودة غير موثَّقة التجميع — لم يُتحقق من التجميع.** لا Flutter SDK ولا Dart SDK في هذه البيئة (`which flutter dart` → غير موجود). كل ما أدناه نقل ميكانيكي حرفي موثَّق بالفحص النصي فقط، وليس تقسيماً مكتملاً ومُتحققاً.

> قاعدة الصدق: «نُقل حرفياً» = النص في الملف الجديد مطابق حرفياً لنص الأصل في النطاق المذكور (فُحص بـ `diff` ومطابقة نصية). «لم يُتحقق من التجميع» = لم يُشغَّل `flutter analyze` ولا `flutter test` ولا أي بناء. لا يُدَّعى أن التطبيق يعمل بعد التقسيم حتى يُتحقق في بيئة فيها Flutter SDK.

---

## 1. نسخة العمل والتراجع

| البند | القيمة |
|---|---|
| نسخة العمل | `~/workspace/tilawa-split/` — نسخة كاملة من `~/workspace/tilawa/` (الكود + التقارير + الأدوات)، بدون `.git` وبدون `phase1/` و`phase1-venv/` (مجلدان لعمل موازٍ آخر، أُزيلا من النسخة فقط — انظر §5) |
| الأصل قبل النسخ | `lib/main.dart`: 3959 سطراً، SHA-256 `6511794d92ac31a4…` — `lib/db.dart`: 549 سطراً، SHA-256 `f8611aecc349e423…` |
| الأصل بعد العمل | البصمتان نفسيهما حرفياً — لم يتغيّر أي ملف في الأصل |
| نسخ التراجع في نسخة العمل | `lib/main.dart.orig` (3959 سطراً، نفس بصمة الأصل) + `lib/db.dart.orig` (549 سطراً، نفس بصمة الأصل) |
| التراجع | `cp lib/main.dart.orig lib/main.dart && cp lib/db.dart.orig lib/db.dart && rm -rf lib/data lib/core` يعيد نسخة العمل إلى حالة الأصل تماماً |
| ما لم يُفعل | لا دفع إلى GitHub، لا بناء APK، لا حذف من الأصل، لا keystore، لا تغيير توقيع، لا تغيير applicationId في أي كود (لا يوجد `android/` أصلاً) |

---

## 2. تصحيح applicationId — `com.tilawa.app.tilawa`

الصحيح الموثَّق من `AndroidManifest.xml` في APK (Phase 0): **`com.tilawa.app.tilawa`** — وليس `com.tilawa.app` (قيمة `--org` فقط).

### 2.1 أين طُبّق التصحيح؟ (مهم)

طُبّق التصحيح **في نسخة العمل فقط** (`~/workspace/tilawa-split/`)، التزاماً بشرط المهمة «كل تعديلاتك في النسخة فقط — الأصل لا يُمس». **الملف الأصلي `~/workspace/tilawa/AUDIT_2026-11-25.md` ما زال يحمل القيمة الخاطئة** (سطر 8). نقل هذا السطر الواحد إلى الأصل يحتاج قراراً صريحاً من المنسّق — التصحيح جاهز وموثَّق أدناه، ولم يُطبَّق على الأصل عمداً.

### 2.2 جدول البحث والتصحيح (كل ملفات `.md` في نسخة العمل)

| الملف | المواضع التي تحوي `com.tilawa.app` | المصحَّح | ما لم يُغيَّر ولماذا |
|---|---|---|---|
| `AUDIT_2026-11-25.md` | 1 (سطر 8) | **1** — `applicationId الحالي \`com.tilawa.app\`` ← `applicationId الحالي \`com.tilawa.app.tilawa\`` | — |
| `PHASE0_REPORT_2026-11-25.md` | 7 أسطر (57، 59–61، 63، 425، 440) | **0** — كلها صحيحة أصلاً: تذكر القيمة الصحيحة، أو تقتبسها من الـ Manifest، أو تذكر الخاطئة في سياق النفي («وليس `com.tilawa.app`»)، أو تذكر `--org` | تغيير أي منها كان سيُفسد المعنى |
| `PLAN_2026-11-25.md` | 0 مواضع تحوي السلسلة | **0** — يذكر `applicationId` بلا قيمة (سطر 244) فلا شيء يُصحَّح فيه حرفياً | ملاحظة صادقة: ادعاء Phase 0 أن «الخطة خلطت قيمة `--org` بالـ applicationId» لا يظهر حرفياً في نص الخطة — الخطة لا تذكر أي قيمة؛ الخطأ الموثَّق نصاً هو في التدقيق فقط |
| `MIGRATION_PLAN_2026-11-25.md` | 0 | 0 | — |
| `MUSHAF_IMAGES_VERIFICATION_2026-11-25.md` | 0 | 0 | — |
| `POC_YAZINSAI_DESIGN_2026-11-25.md` | 0 (يذكر `applicationId` بلا قيمة، سطر 126) | 0 | — |
| `README.md` | 0 | 0 | — |
| `SPLIT_PLAN_2026-11-25.md` | 0 | 0 | — |
| `phase0/FTS_TEST_RESULTS.md` | 0 | 0 | — |
| **المجموع** | **8 أسطر** | **1 موضع في ملف واحد** | |

### 2.3 ما لم يُغيَّر عمداً (خارج `.md`)

- `.github/workflows/build.yml` سطر 80: `flutter create --platforms=android --org com.tilawa.app --project-name tilawa .` — قيمة `--org` صحيحة كما هي؛ هي التي تُنتج `com.tilawa.app.tilawa` بإلحاق اسم المشروع. **لم تُغيَّر.**
- لا يوجد أي ظهور لـ `com.tilawa.app` في `lib/` أو `tools/` أو `pubspec.yaml` — فلا تصحيح كود مطلوب في هذه الجولة أصلاً.

---

## 3. التقسيم — الملفان المنقولان (الأقل خطراً، حسب خطة التقسيم)

### 3.1 جدول الملفات المنقولة

| # | الملف الجديد | المصدر (الأصل، التزام `07204f14`) | المحتوى المنقول | أسطر الملف الجديد | النقل |
|---|---|---|---|---|---|
| 1 | `lib/data/models.dart` | `lib/db.dart` الأسطر **46–100** | `Surah`، `Ayah`، `Ijaz`، `Reciter` + `reciters` (7) + `offlineTafsirs` (3) + `onlineTafsirs` (14/15/90) | **60** (55 سطر كود + 5 أسطر ترويسة توثيق) | حرفي، بلا أي تغيير في النص |
| 2 | `lib/core/theme.dart` | `lib/main.dart` الأسطر **19–33** + **509–541** + **649–843** | 14 ثابت لون + `buildTheme` + `LogoMark`، `_LogoPainter`، `_FloralPainter`، `FloralCorner`، `OrnateFrame`، `MonogramAvatar`، `RobotAvatar` | **255** (243 سطر كود + 12 سطر ترويسة/استيرادات) | حرفي، بلا أي تغيير في القيم أو الأسماء أو السلوك |

### 3.2 التعديلات على الملفين الأصليين (في نسخة العمل فقط)

| الملف | قبل | بعد | الفرق |
|---|---|---|---|
| `lib/main.dart` | 3959 سطراً | **3717 سطراً** | −243 سطراً منقولاً + 1 سطر استيراد جديد: `import 'core/theme.dart';` بعد `import 'db.dart';` |
| `lib/db.dart` | 549 سطراً | **497 سطراً** | −55 سطراً منقولاً + 3 أسطر: تعليق توثيق + `import 'data/models.dart';` + `export 'data/models.dart';` |

انحراف واحد موثَّق عن خطة التقسيم: الخطة اقترحت في `db.dart` التصدير وحده (`export`) مؤقتاً. أُضيف **الاستيراد أيضاً** (`import` + `export`) لأن `db.dart` نفسه يستخدم `Surah`/`Ayah`/`Ijaz`/`Reciter` داخلياً (19+5+5+1 ظهوراً) — والاستيراد يضمن توفر الأسماء محلياً بغض النظر عن سلوك التصدير وحده. الأثر نفسه، والأمان أعلى؛ يُراجَع في بيئة Flutter.

### 3.3 استيرادات الملفين الجديدين

- **`models.dart`: صفر استيرادات** — كود نقي 100% (لا Flutter، لا `async`، لا IO). الإشارتان إلى كلمة «Flutter» فيه هما في ترويسة التعليق فقط، لا في الكود.
- **`theme.dart`: استيرادان** — `import 'dart:math' as math;` (يستخدمه `_FloralPainter`: `math.cos`/`math.sin`) + `import 'package:material_ui/material_ui.dart';` (كل رموز Flutter: `Color`، `Colors`، `ThemeData`، `Widget`… — كما في `main.dart` الأصلي).

---

## 4. التحقق الذي أُجري — وما لم يُتحقق منه

### 4.1 فحوصات نصية ناجحة (في نسخة العمل)

- النص المنقول مطابق حرفياً للأصل: جسم `models.dart` == `db.dart.orig` الأسطر 46–100؛ وأجسام `theme.dart` الثلاثة == `main.dart.orig` الأسطر 19–33 و509–541 و649–843 (مطابقة نصية آلية).
- لا تعريفات مكررة: كل صنف/ثابت منقول يظهر **مرة واحدة** في ملفه الجديد و**صفر** في `main.dart`/`db.dart` (7 أصناف رسم/أفاتار + 4 نماذج + 3 ثوابت قوائم + 14 لوناً + `buildTheme`).
- مواقع الاستخدام بقيت وتُغذَّى بالاستيراد الجديد: `main.dart` ما زال يستخدم `buildTheme(` مرتين، `teal` 21 مرة، `LogoMark` 5، `RobotAvatar` 2؛ و`offlineTafsirs`/`onlineTafsirs` ما زالتا مستخدمتين في `main.dart` عبر `db.dart` (الذي يعيد تصديرهما).
- `theme.dart` لا يشير إلى أي حالة تطبيق: صفر ظهور لـ `settings`/`user`/`audio`/`navKey`/`Repo.i`/`AppSettings`/`UserData`.
- توازن الأقواس (عدّ ساذج، لا يُغني عن المترجم): `models.dart` 4/4، `theme.dart` 24/24، `main.dart` 457/457 — كلها متوازنة. `db.dart` 88/88 للأقواس المعقوفة والمنحنية متوازنة، لكن عدّ الأقواس الهلالية 387 مقابل 389 — **وهو اختلال موجود أصلاً في `db.dart` الأصلي (405 مقابل 407)** قبل أي تعديل، من نصوص/تعليقات تحوي أقواساً (النقل أزال كتلة متوازنة 18/18 فحافظ على الفرق نفسه). ليس دليل خلل من النقل، وليس بديلاً عن `flutter analyze`.
- `diff` يؤكد أن `main.dart` تغيّر فقط بحذف 243 سطراً + سطر استيراد واحد، وأن `db.dart` تغيّر فقط باستبدال الكتلة المنقولة بـ 3 أسطر.

### 4.2 ما لم يُتحقق منه — صراحةً (لا يُدَّعى)

- **لم يُتحقق من التجميع.** لا `flutter analyze` ولا `flutter test` ولا بناء — لا Flutter/Dart SDK هنا. الملفان الجديدان مسودتان موثقتان حتى يُتحقق منهما.
- **قائمة صادرات `material_ui` غير موثَّقة**: `theme.dart` يفترض أن كل رموز Flutter تصل عبر `material_ui` كما في `main.dart` الأصلي — لم يُتحقق (لا `pubspec.lock` ولا cache حزم). إن كان `material_ui` لا يُصدّر رمزاً ما (مثلاً `CustomPainter` أو `ColorScheme`)، فسيظهر خطأ استيراد عند أول `flutter analyze` — ويُصلَّح حينها بإضافة `package:flutter/material.dart` أو الاستيراد المباشر.
- **لا اختبارات كتبت**: خطة التقسيم تشترط `test/models_test.dart` + `test/theme_test.dart` وبوابة `flutter test` في CI (الخطوة 0) قبل أي نقل — لم تُنفَّذ هنا لأنها تتطلب Flutter SDK؛ وهي أول ما يجب عمله في بيئة فيها SDK قبل اعتبار النقل مكتملاً.
- **لا مقارنة لقطات (screenshots) قبل/بعد** على جهاز — التحقق البصري للهوية ما زال معلقاً.
- **معرّف القرطبي 90 غير موثَّق** (Phase 0): القيمة نُقلت كما هي في `onlineTafsirs` مع تعليق في ترويسة `models.dart` — التثبيت لا يدّعي صحتها.

---

## 5. ما بقي في `main.dart` — جدول المتبقي

بعد هذه الجولة: `main.dart` = **3717 سطراً**، **50 صنفاً** (كان 57 — نُقل 7: `LogoMark`، `_LogoPainter`، `_FloralPainter`، `FloralCorner`، `OrnateFrame`، `MonogramAvatar`، `RobotAvatar`).

### 5.1 الكود العام الباقي في `main.dart`

| البند | الحالة |
|---|---|
| `navKey`، `settings`، `user`، `audio` (العموميات الأربعة) | باقية — لا تُنقل إلا مع خدماتها (الخطوات 4–8 في خطة التقسيم) |
| `main()` + `TilawaApp` | باقية — ستبقى في `main.dart` النهائي (bootstrap) |
| `fmtDur`، `softCard`، `quranStyle`، `askText`، `ayahCard`، `emptyState` | باقية — التالي: `lib/core/widgets.dart` (مع تغيير توقيع `quranStyle` وحلقة `ayahCard` → القارئ، حسب الخطة) |
| `surahVirtues`، `tadabburQuestions`، `tadabburQuestion`، `wirdPlanFor` | باقية — التالي: `features/assistant/assistant_data.dart` |

### 5.2 الأصناف الباقية في `main.dart` (50 صنفاً — حسب ترتيب خطة التقسيم)

| المجموعة التالية (الخطة) | الأصناف الباقية |
|---|---|
| خدمات/حالة (الخطوات 4–8) | `AppSettings`، `UserData`، `NotificationService`، `AudioService`، `WarshVerse`، `WarshSurah`، `WarshService` |
| صفحات المستخدم (12–13) | `FavsPage`، `HistoryPage`، `LibraryPage`، `WirdPage`، `_WirdPlannerCard`، `MorePage`، `OurWorksPage`، `SettingsPage` (+ حالاتها) |
| التفسير (11) | `TafsirBrowserPage`، `TafsirSurahPage`، `IjazPage`، `IjazDetailPage` (+ حالة) |
| القارئ (14–16) | `SurahsPage`، `SurahReaderPage`، `AyahDetailPage` (+ حالاتها) |
| البحث (17) | `SearchPage`، `_SurahSearchTab` (+ حالاتهما) |
| الصوت/القراءات (17–18) | `RecitationsPage`، `QiraatPage`، `WarshReaderPage`، `WarshSurahPage` (+ حالاتها) |
| الرئيسية (19) | `HomePage` (+ حالتها) |
| المساعد (20 — الأكبر، 405 أسطر) | `AssistantPage`، `_AssistantPageState`، `_Msg` — يُفصل إلى 3 ملفات إجبارياً |
| البنية (21) | `BootPage`، `Shell` (+ حالتاهما) — ثم `main.dart` النهائي ≈ 60–120 سطراً |

### 5.3 ما بقي في `db.dart` (497 سطراً)

كل شيء عدا النماذج: `normalizeAr`، `_searchExpr`، `_cols`/`_join`، `_a`، دوال البحث top-level (`_searchSync`، `_askSync`، `_relatedSync`، `_searchTafsirSync`، `_topicWords`، `_stripHtml`، `_sha`، `_quick`، `_stop`)، `TafsirHit`، وصنف `Repo` كاملاً. التالي حسب الخطة: `lib/data/search.dart` ثم `lib/data/repo.dart`، ويصبح `db.dart` barrel مؤقتاً ثم يُحذف.

---

## 6. الخطوات التالية للتقسيم (بالترتيب، في بيئة فيها Flutter SDK)

1. **أولاً: التحقق من هذه الجولة** — `flutter analyze` + `flutter test` أخضر على نسخة العمل؛ والتحقق من صادرات `material_ui`؛ وكتابة `test/models_test.dart` + `test/theme_test.dart` (الخطوة 0 من الخطة)؛ ومقارنة لقطات قبل/بعد للرئيسية والإعدادات على جهاز.
2. **ثم `lib/core/widgets.dart`** (الخطوة 3): `fmtDur`، `softCard`، `askText`، `emptyState` + `quranStyle` بالتوقيع الجديد (`{required bool amiri}`) — بدون `ayahCard`.
3. **ثم الحالة والخدمات** (الخطوات 4–8): `core/settings.dart`، `core/user_data.dart`، `core/notifications.dart` (مع كسر حلقتي الاعتماد أ/ب بالردود)، `features/audio/audio_service.dart`، `features/qiraat/warsh_service.dart`.
4. **ثم `data/search.dart` + `data/repo.dart`** (الخطوات 9–10) — مع إعادة اختبار إصلاح FTS على قاعدة الـ 6236 آية الحقيقية قبل الدمج.
5. **ثم الصفحات** (الخطوات 11–21) من الأقل تشابكاً إلى الأكثر، ملف واحد كل مرة مع `analyze` + `test` أخضر، والمساعد أخيراً بفصله الثلاثي.
6. **لا يُحذف `main.dart.orig` / `db.dart.orig`** إلا بعد أن يصبح `main.dart` الجديد هو الـ bootstrap وحده ويمر البناء والاختبار على جهاز.

---

## 7. ملاحظات للمنسّق (قرارات معلّقة)

1. **تصحيح applicationId في الأصل:** التصحيح (سطر واحد في `AUDIT_2026-11-25.md`) جاهز في نسخة العمل فقط. إن أردت تطبيقه على `~/workspace/tilawa/AUDIT_2026-11-25.md` نفسه، قل ذلك صراحة — لم أفعله التزاماً بشرط «الأصل لا يُمس».
2. **عمل موازٍ في `~/workspace/tilawa/phase1/`:** أثناء هذه المهمة ظهر مجلد `phase1/` (وفيه `export/` فارغ) ومجلد `phase1-venv/` (15 MB) في الأصل — من عمل موازٍ آخر، لم ألمسهما ولم أحذفهما؛ أُزيلت نسختاهما من `tilawa-split/` فقط. هذا التقرير وُضع في `phase1/SPLIT_PROGRESS.md` كما طُلب، بجانب `export/` — إن كان العمل الموازي سيكتب في المجلد نفسه، يُنسَّق لتجنّب التعارض.
3. **لا يُدمج أي نقل قبل التحقق**: الملفان الجديدان مسودتان موثقتان — الدمج أو البناء قبل `flutter analyze` + `flutter test` أخضر يخالف خطة التقسيم §5.
