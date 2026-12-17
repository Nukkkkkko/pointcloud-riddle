import test from 'node:test';
import assert from 'node:assert/strict';

import { applyTransform, identityTransform, invertTransform } from '../../site/js/align.js';
import { AlignSession } from '../../site/js/session.js';
import { assertClose, GROUND_TRUTH, JUNCTION_POINTS, localPoint } from './helpers.js';

const NAMES = ['A', 'B', 'C', 'D'];
const THRESHOLD_MM = 20;
const newSession = (thresholdMm = THRESHOLD_MM) => new AlignSession(NAMES, thresholdMm);

// 接合部 "X-Y" を、正解の対応点で3組選んでつなぐ。X が基準、Y が動かすスキャン。
// skew を渡すと、動かす側の1組目の点をその分(m)ずらして選ぶ。
function connectWithGroundTruth(session, junction, skew = [0, 0, 0]) {
  const [baseName, movingName] = junction.split('-');
  session.select(baseName, movingName);
  let last;
  for (const [i, common] of JUNCTION_POINTS[junction].entries()) {
    // 画面に出ている座標 = スキャナ座標に、そのスキャンの現在の変換をかけたもの
    const onScreen = (name) => applyTransform(session.getTransform(name), localPoint(name, common));
    assert.equal(session.pickPoint(baseName, onScreen(baseName)).ok, true);
    const moving = onScreen(movingName);
    last = session.pickPoint(movingName, i === 0 ? moving.map((v, k) => v + skew[k]) : moving);
    assert.equal(last.ok, true, last.reason);
  }
  return last;
}

function connectChain(session) {
  return ['A-B', 'B-C', 'C-D'].map((j) => connectWithGroundTruth(session, j));
}

test('正解の対応点でA-B、B-C、C-Dとつなぐと、全スキャンが共通の座標にそろう(FR3.7)', () => {
  const session = newSession();
  const results = connectChain(session);
  results.forEach((r) => {
    assert.equal(r.applied, true);
    assert.ok(r.errorMm < 1e-6, `ずれ ${r.errorMm} mm`);
  });

  // 全スキャンがAのスキャナ座標にそろっている(共通座標をAのスキャナ座標に直したものと一致する)。
  const toAFrame = invertTransform(GROUND_TRUTH.A);
  for (const [junction, points] of Object.entries(JUNCTION_POINTS)) {
    for (const name of junction.split('-')) {
      for (const common of points) {
        const onScreen = applyTransform(session.getTransform(name), localPoint(name, common));
        assertClose(assert, onScreen, applyTransform(toAFrame, common), 1e-6, `${name}`);
      }
    }
  }
});

test('次に選ぶ点は、基準、動かす、の順に交互に案内される(FR3.2)', () => {
  const session = newSession();
  assert.equal(session.expectedPick(), null); // 基準と動かすを決める前
  session.select('A', 'B');
  assert.deepEqual(session.expectedPick(), { side: 'base', scans: ['A'], pair: 1, total: 3 });
  assert.equal(session.pickPoint('A', [0, 0, 0]).ok, true);
  assert.deepEqual(session.expectedPick(), { side: 'moving', scans: ['B'], pair: 1, total: 3 });
  assert.equal(session.pickPoint('B', [1, 0, 0]).ok, true);
  assert.deepEqual(session.expectedPick(), { side: 'base', scans: ['A'], pair: 2, total: 3 });
});

test('基準の側が組のとき、案内の scans は組全体。動かす側の scans は動かすスキャンだけ(FR12.1)', () => {
  const session = newSession();
  connectWithGroundTruth(session, 'A-B');
  session.select('B', 'C');
  assert.deepEqual(session.expectedPick().scans, ['B', 'A']);
  session.pickPoint('A', [0, 0, 0]);
  assert.deepEqual(session.expectedPick().scans, ['C']);
});

test('最後に選んだ点から1つずつ取り消せる(FR3.5)', () => {
  const session = newSession();
  session.select('A', 'B');
  session.pickPoint('A', [0, 0, 0]);
  session.pickPoint('B', [0, 0, 1]);
  session.pickPoint('A', [1, 0, 0]);
  assert.equal(session.picks.length, 3);

  assert.equal(session.undo().ok, true);
  assert.deepEqual(
    session.picks.map((p) => p.scan),
    ['A', 'B'],
  );
  assert.deepEqual(session.expectedPick(), { side: 'base', scans: ['A'], pair: 2, total: 3 });
  assert.equal(session.undo().ok, true);
  assert.equal(session.undo().ok, true);
  assert.equal(session.picks.length, 0);
  assert.deepEqual(session.undo(), { ok: false, reason: '取り消せるマークがありません。' }); // 画面の言葉は「マーク」(点は見せない)
});

test('1 cm以内の点は拒否され、理由が返り、記録されない(FR3.5)', () => {
  const session = newSession();
  session.select('A', 'B');
  session.pickPoint('A', [0, 0, 0]);
  session.pickPoint('B', [5, 5, 5]);

  const tooClose = session.pickPoint('A', [0.005, 0, 0]);
  assert.equal(tooClose.ok, false);
  assert.match(tooClose.reason, /すでに選んだマークとほぼ同じ場所/);
  assert.equal(session.picks.length, 2);
  assert.equal(session.pickPoint('A', [0.02, 0, 0]).ok, true); // 2 cm なら受け付ける
});

test('一直線に近い3点は拒否され、理由が返り、スキャンは動かない(FR3.5)', () => {
  const session = newSession();
  session.select('A', 'B');
  const base = [
    [0, 0, 0],
    [1, 0, 0],
    [2, 0.01, 0],
  ]; // 3つめは一直線に近い
  const moving = [
    [0, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ];
  session.pickPoint('A', base[0]);
  session.pickPoint('B', moving[0]);
  session.pickPoint('A', base[1]);
  session.pickPoint('B', moving[1]);
  const collinear = session.pickPoint('A', base[2]);
  assert.equal(collinear.ok, false);
  assert.match(collinear.reason, /3つのマークがほぼ一直線/);
  assert.equal(session.picks.length, 4);

  // 動かす側の3点が一直線のときも拒否される。
  session.pickPoint('A', [0, 0, 3]);
  const collinearMoving = session.pickPoint('B', [0, 2, 0.02]);
  assert.equal(collinearMoving.ok, false);
  assert.match(collinearMoving.reason, /一直線/);
  assert.deepEqual(session.getTransform('B'), identityTransform());
  assert.equal(session.isConnected('B'), false);
});

test('全部戻すと、つないだスキャンがすべて元の位置と未接続に戻る(FR14)', () => {
  const session = newSession();
  connectChain(session);
  session.resetAll();
  for (const name of NAMES) {
    assert.deepEqual(session.getTransform(name), identityTransform());
    assert.equal(session.isConnected(name), false);
  }
  assert.equal(session.connections.length, 0);
});

test('基準にしたスキャンがつないだ組の一部なら、基準の側は組全体になる(FR12.1)', () => {
  const session = newSession();
  assert.deepEqual(session.baseScans, []); // 決める前
  connectWithGroundTruth(session, 'A-B');
  assert.deepEqual(session.baseScans, []); // つないだあとは、決め直すまで空
  session.select('B', 'C');
  assert.deepEqual(session.baseScans, ['B', 'A']); // 基準にしたスキャンが先頭
  session.select('A', 'C'); // つないだ組のどちらからでも、同じ組になる
  assert.deepEqual([...session.baseScans].sort(), ['A', 'B']);
  session.select('D', 'C'); // つないでいないスキャンは、1つだけ
  assert.deepEqual(session.baseScans, ['D']);
});

test('つなぎ先のつなぎ先まで、基準の側の組に入る。直接つないだスキャンだけではない(FR12.1)', () => {
  const session = newSession();
  connectWithGroundTruth(session, 'A-B');
  connectWithGroundTruth(session, 'B-C');
  session.select('C', 'D');
  assert.deepEqual(session.baseScans, ['C', 'B', 'A']);
});

test('動かすスキャンが基準の側の組に入っていると、決められない(FR12.1)', () => {
  const session = newSession();
  connectWithGroundTruth(session, 'A-B');
  assert.throws(() => session.select('A', 'B'), /組/);
  assert.throws(() => session.select('B', 'A'), /組/);
  assert.equal(session.base, null); // 失敗したら、何も決まらない
});

test('基準の側の重複(1 cm以内)と一直線の確かめは、スキャン名ではなく、基準の側の点の全体で行う(FR12.1、AC9)', () => {
  const session = newSession();
  connectWithGroundTruth(session, 'A-B');
  session.select('B', 'C'); // 基準の側は、つないだAとBの組
  assert.equal(session.pickPoint('B', [0, 0, 0]).ok, true);
  assert.equal(session.pickPoint('C', [5, 5, 5]).ok, true);

  const same = session.pickPoint('A', [0.005, 0, 0]); // Bの点と同じ場所を、Aから選ぶ
  assert.equal(same.ok, false);
  assert.match(same.reason, /ほぼ同じ場所/);
  assert.equal(session.picks.length, 2);
  assert.equal(session.pickPoint('A', [1, 0, 0]).ok, true); // 離れていれば、Aからも選べる
  assert.equal(session.pickPoint('C', [5, 6, 5]).ok, true);

  const collinear = session.pickPoint('B', [2, 0.01, 0]); // BとAの点をまたいで一直線
  assert.equal(collinear.ok, false);
  assert.match(collinear.reason, /3つのマークがほぼ一直線/);
  assert.equal(session.picks.length, 4);
});

test('動かす側の一直線の確かめは、基準の側の点を混ぜない。動かす側の3点だけで行う', () => {
  const session = newSession();
  session.select('A', 'B');
  // 基準の側の2点 [0,0,0]、[1,0,0] と、動かす側の3点目 [2,0,0] は一直線。混ぜて確かめると断られてしまう。
  for (const [side, point] of [
    ['A', [0, 0, 0]],
    ['B', [0, 0, 1]],
    ['A', [1, 0, 0]],
    ['B', [0, 1, 1]],
    ['A', [0, 1, 0]],
  ]) {
    assert.equal(session.pickPoint(side, point).ok, true);
  }
  assert.equal(session.pickPoint('B', [2, 0, 0]).ok, true);
});

test('全部戻すは、先頭の指定した数のつながりを残し、それ以降のスキャンだけを元の位置と未接続に戻す(FR12.3)', () => {
  const session = newSession();
  connectWithGroundTruth(session, 'A-B');
  connectWithGroundTruth(session, 'B-C');
  const kept = session.getTransform('B');
  session.select('C', 'D'); // 選びかけの状態を作る
  session.pickPoint('C', [0, 0, 0]);

  session.resetAll(1); // A-B だけ残す
  assert.deepEqual(session.getTransform('B'), kept);
  assert.equal(session.isConnected('B'), true);
  assert.deepEqual(session.getTransform('C'), identityTransform());
  assert.equal(session.isConnected('C'), false);
  assert.equal(session.connections.length, 1);
  assert.equal(session.picks.length, 0);
  assert.equal(session.expectedPick(), null);
  assert.deepEqual(session.baseScans, []);

  assert.equal(connectWithGroundTruth(session, 'B-C').applied, true); // 戻したところから、つなぎ直せる
});

test('全部戻すで、つながりの数と同じ数を残すと、選びかけの点だけが消える。ステージの途中の、いちばんよくある戻し方(FR12.3)', () => {
  const session = newSession();
  connectWithGroundTruth(session, 'A-B');
  const kept = session.getTransform('B');
  session.select('B', 'C');
  assert.equal(session.pickPoint('B', [0, 0, 0]).ok, true);

  session.resetAll(1);
  assert.equal(session.picks.length, 0);
  assert.equal(session.expectedPick(), null);
  assert.deepEqual(session.getTransform('B'), kept);
  assert.equal(session.connections.length, 1);
});

// base と moving を、動かす側を base に合わせる平行移動 shift で、3点でつなぐ(正確に合うのでずれは 0)。
function connectByShift(session, base, moving, shift) {
  session.select(base, moving);
  let result;
  for (const p of [
    [0, 0, 0],
    [1, 0, 0],
    [0, 1, 0],
  ]) {
    session.pickPoint(base, p);
    result = session.pickPoint(
      moving,
      p.map((v, i) => v - shift[i]),
    );
  }
  return result;
}

test('全部戻すは、つないだ順の逆に、動かすスキャンを、そのつながりの前の位置に戻す。2回動いたスキャンは1回目の位置に戻る(FR12.3)', () => {
  const session = newSession();
  assert.equal(connectByShift(session, 'A', 'B', [0.5, 0, 0]).applied, true);
  const afterFirst = session.getTransform('B');
  assert.equal(connectByShift(session, 'C', 'B', [0, 0, 0.3]).applied, true);
  assert.notDeepEqual(session.getTransform('B'), afterFirst);

  session.resetAll(1);
  assert.deepEqual(session.getTransform('B'), afterFirst);
  session.resetAll(0);
  assert.deepEqual(session.getTransform('B'), identityTransform());
});

test('ずれの境の値は、あとから(ステージごとに)差し替えられる', () => {
  const session = newSession();
  session.thresholdMm = 1;
  const result = connectWithGroundTruth(session, 'A-B', [0.01, 0, 0]); // 1 cm ずれた1点(境の値が20 mm なら、つながる)
  assert.equal(result.rejected, true);
});

test('ずれが境の値を超えたら、動かさず選んだ組を全部消し、rejected と errorMm を返す(FR11、FR13)', () => {
  const session = newSession();
  const result = connectWithGroundTruth(session, 'A-B', [0.2, 0, 0]);
  assert.equal(result.ok, true);
  assert.equal(result.applied, false);
  assert.equal(result.rejected, true);
  assert.ok(result.errorMm > THRESHOLD_MM, `ずれ ${result.errorMm} mm`);
  assert.deepEqual(session.getTransform('B'), identityTransform());
  assert.equal(session.isConnected('B'), false);
  assert.equal(session.picks.length, 0);
  assert.deepEqual(session.expectedPick(), { side: 'base', scans: ['A'], pair: 1, total: 3 }); // 1組目から選び直せる

  assert.equal(connectWithGroundTruth(session, 'A-B').applied, true); // 選び直せば、つながる
});

test('ずれが境の値ちょうどならつながり、ほんの少しでも超えたらつながらない(FR11)', () => {
  const { errorMm } = connectWithGroundTruth(newSession(), 'A-B', [0.05, 0, 0]);
  assert.equal(connectWithGroundTruth(newSession(errorMm), 'A-B', [0.05, 0, 0]).applied, true);
  assert.equal(connectWithGroundTruth(newSession(errorMm - 1e-9), 'A-B', [0.05, 0, 0]).rejected, true);
});

test('正しい対応点なら、ずれはほぼ0 mm。1点が3 mmずれていれば、ずれが0より大きく報告される(FR3.4)', () => {
  const exact = newSession();
  assert.ok(connectWithGroundTruth(exact, 'A-B').errorMm < 1e-6);

  const session = newSession();
  session.select('A', 'B');
  let last;
  JUNCTION_POINTS['A-B'].forEach((common, i) => {
    session.pickPoint('A', localPoint('A', common));
    const p = localPoint('B', common);
    last = session.pickPoint('B', i === 0 ? [p[0] + 0.003, p[1], p[2]] : p);
  });
  assert.equal(last.applied, true);
  assert.ok(last.errorMm > 0.1 && last.errorMm < 3.5, `ずれ ${last.errorMm} mm`);
  assert.equal(session.connections[0].errorMm, last.errorMm);
});

test('知らないスキャン名と、2つ未満のスキャンは例外になる', () => {
  assert.throws(() => new AlignSession(['A'], THRESHOLD_MM), /2つ以上/);
  for (const bad of [0, -1, NaN, undefined, '20']) assert.throws(() => new AlignSession(NAMES, bad), /境の値/);
  assert.throws(() => newSession().select('Z', 'A'), /知らないスキャン名/); // 基準の名前
  assert.throws(() => newSession().select('A', 'Z'), /知らないスキャン名/); // 動かすの名前
});
