import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:indonesia_vocab/services/progress_store.dart';

/// 现在的规则：复习列表 = 这一册里「学过」的词。
/// 复习一次之后词不会从列表消失，可以反复练；SRS 只记盒子/到期时间。
void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('复习答对后仍是「学过」，不会被移出复习列表', () async {
    final store = ProgressStore();
    await store.load();

    await store.record('w:a', true); // 新学
    expect(store.statFor('w:a').learned, isTrue);

    await store.record('w:a', true, isReview: true); // 复习答对
    final s = store.statFor('w:a');
    expect(s.learned, isTrue, reason: '复习后仍然算学过，复习列表不该少词');
    expect(s.reviews, 1);
    expect(s.isDue, isFalse, reason: '到期时间照旧往后推');
  });

  test('复习答错也留在复习列表里', () async {
    final store = ProgressStore();
    await store.load();
    await store.record('w:b', true);
    await store.record('w:b', false, isReview: true);
    expect(store.statFor('w:b').learned, isTrue);
    expect(store.statFor('w:b').isDue, isTrue);
  });

  test('学过的词数就是复习列表长度（不按批次数裁剪）', () async {
    final store = ProgressStore();
    await store.load();
    for (var i = 0; i < 40; i++) {
      await store.record('w:x$i', true);
    }
    final learned = List.generate(40, (i) => 'w:x$i')
        .where((id) => store.statFor(id).learned)
        .length;
    expect(learned, 40);
  });
}
