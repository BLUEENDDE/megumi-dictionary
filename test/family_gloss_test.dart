import 'package:flutter_test/flutter_test.dart';

import 'package:indonesia_vocab/services/dictionary.dart';
import 'package:indonesia_vocab/services/family_store.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('词族里的释义跟随词典最新值，不是数据快照', () async {
    await Dictionary.load();
    await FamilyStore.load();

    final family = FamilyStore.familyOf('ajar');
    expect(family, isNotNull, reason: 'ajar 应该有词族');

    var checked = 0;
    for (final m in family!.members) {
      final latest = Dictionary.entryOf(m.form)?.gloss;
      if (latest == null || latest.trim().isEmpty) continue;
      expect(m.gloss, latest, reason: '${m.form} 的释义应与词典一致');
      checked++;
    }
    expect(checked, greaterThan(0));
  });

  test('词根释义也跟随词典', () async {
    await Dictionary.load();
    await FamilyStore.load();

    final family = FamilyStore.familyOf('ajar');
    final latest = Dictionary.entryOf(family!.root)?.gloss;
    if (latest != null && latest.trim().isNotEmpty) {
      expect(family.rootGloss, latest);
    }
  });
}
