// اختبارات مدير التنزيلات — تلاوة
//
// الحالة: مكتوبة في 2026-11-25 ولم تُنفَّذ بعد.
// لا Dart/Flutter SDK في هذه البيئة، فلم يُشغَّل `dart test`
// ولم يُترجَم هذا الملف. تُشغَّل في بيئة فيها Flutter SDK
// (أو Dart SDK) قبل أي دمج، مع خادم HTTP محلي يخدم ملفات
// اختبار ويحترم Range — لا اختبار حي ضد everyayah/cdn إطلاقاً.
//
// منطق الاستئناف والتحقق نفسه اختُبر بمحاكاة Python محلية
// (tools/simulate_download.py — نُفّذت فعلاً ونجحت).

import 'dart:io';

import 'package:test/test.dart';

import '../lib/download_manager.dart';
import '../lib/package_models.dart';

void main() {
  group('PackageManifest.validate', () {
    test('يرفض مساراً فيه ..', () {
      final m = PackageManifest(
        id: 'x',
        kind: PackageKind.reciter,
        version: '1',
        titleAr: 'اختبار',
        sourceNote: '',
        files: [
          const PackageFile(
            path: '../escape.mp3',
            sizeBytes: 3,
            sha256: '0' * 64,
            sourceUrl: 'https://example.com/a.mp3',
          ),
        ],
      );
      expect(() => m.validate(), throwsFormatException);
    });

    test('يرفض رابطاً غير https', () {
      final m = PackageManifest(
        id: 'x',
        kind: PackageKind.reciter,
        version: '1',
        titleAr: 'اختبار',
        sourceNote: '',
        files: [
          const PackageFile(
            path: '001001.mp3',
            sizeBytes: 3,
            sha256: '0' * 64,
            sourceUrl: 'http://example.com/a.mp3',
          ),
        ],
      );
      expect(() => m.validate(), throwsFormatException);
    });

    test('يقبل manifest سليماً ويحسب الحجم الكلي', () {
      final m = PackageManifest(
        id: 'x',
        kind: PackageKind.reciter,
        version: '1',
        titleAr: 'اختبار',
        sourceNote: '',
        files: [
          const PackageFile(
            path: '001001.mp3',
            sizeBytes: 10,
            sha256: '0' * 64,
            sourceUrl: 'https://example.com/a.mp3',
          ),
          const PackageFile(
            path: '001002.mp3',
            sizeBytes: 20,
            sha256: '1' * 64,
            sourceUrl: 'https://example.com/b.mp3',
          ),
        ],
      );
      expect(() => m.validate(), returnsNormally);
      expect(m.totalBytes, 30);
    });
  });

  group('PackageRecord.availableOffline', () {
    test('مثبّت + متحقق = متوفر دون إنترنت', () {
      final m = PackageManifest(
        id: 'x',
        kind: PackageKind.reciter,
        version: '1',
        titleAr: 'اختبار',
        sourceNote: '',
        files: const [],
      );
      final r = PackageRecord(
        manifest: m,
        status: PackageStatus.installed,
        verifiedAt: DateTime.now(),
      );
      expect(r.availableOffline, isTrue);
    });

    test('غير مكتمل = غير متوفر دون إنترنت', () {
      final m = PackageManifest(
        id: 'x',
        kind: PackageKind.reciter,
        version: '1',
        titleAr: 'اختبار',
        sourceNote: '',
        files: const [],
      );
      final r = PackageRecord(
        manifest: m,
        status: PackageStatus.incomplete,
      );
      expect(r.availableOffline, isFalse);
    });
  });

  group('DownloadManager (يحتاج خادماً محلياً — لم يُنفَّذ بعد)', () {
    test('تنزيل + إيقاف + استئناف + تحقق SHA-256 + حذف', () async {
      // يُنفَّذ في بيئة Flutter: خادم HttpServer محلي يخدم
      // 3 ملفات اختبار مع دعم Range، ثم:
      // 1. download() حتى اكتمال ملف واحد ثم pause().
      // 2. التحقق أن الحالة paused وأن ملف .part موجود.
      // 3. resume() حتى الاكتمال.
      // 4. verify() يعيد true، وisAvailableOffline() يعيد true.
      // 5. إفساد ملف → verify() يعيد false.
      // 6. delete() يزيل المجلد والسجل.
      fail('لم يُنفَّذ بعد — يحتاج Dart/Flutter SDK وخادماً محلياً');
    }, skip: true);
  });

  group('globalAyahToSurahAyah (من reciters.dart)', () {
    test('حدود الترقيم العام', () async {
      // 1 → 1:1، 6236 → 114:6، 7 → 1:7، 8 → 2:1.
      // يُنفَّذ مع استيراد reciters.dart في بيئة Dart.
      fail('لم يُنفَّذ بعد — يحتاج Dart SDK');
    }, skip: true);
  });
}
