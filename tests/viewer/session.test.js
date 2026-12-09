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
  assert.deepEqual(session.selectBase(baseName), { ok: true });
  const m = session.selectMoving(movingName);
  assert.equal(m.ok, true, m.reason);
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

test('点は基準、動かす、の順に交互にしか受け付けない(FR3.2)', () => {
  const session = newSession();
  assert.equal(session.pickPoint('A', [0, 0, 0]).ok, false); // 基準と動かすを選ぶ前
  session.selectBase('A');
  session.selectMoving('B');
  assert.deepEqual(session.expectedPick(), { side: 'base', scan: 'A', pair: 1, total: 3 });

  const wrongScan = session.pickPoint('B', [0, 0, 0]); // 最初は基準
  assert.equal(wrongScan.ok, false);
  assert.match(wrongScan.reason, /基準スキャン A/);
  assert.equal(session.pickPoint('A', [0, 0, 0]).ok, true);

  assert.equal(session.pickPoint('A', [1, 0, 0]).ok, false); // 次は動かす側
  assert.equal(session.pickPoint('C', [1, 0, 0]).ok, false); // 関係ないスキャン
  assert.deepEqual(session.expectedPick(), { side: 'moving', scan: 'B', pair: 1, total: 3 });
  assert.equal(session.pickPoint('B', [1, 0, 0]).ok, true);
  assert.deepEqual(session.expectedPick(), { side: 'base', scan: 'A', pair: 2, total: 3 });
});

test('最後に選んだ点から1つずつ取り消せる(FR3.5)', () => {
  const session = newSession();
  session.selectBase('A');
  session.selectMoving('B');
  session.pickPoint('A', [0, 0, 0]);
  session.pickPoint('B', [0, 0, 1]);
  session.pickPoint('A', [1, 0, 0]);
  assert.equal(session.picks.length, 3);

  assert.equal(session.undo().ok, true);
  assert.deepEqual(
    session.picks.map((p) => p.scan),
    ['A', 'B'],
  );
  assert.deepEqual(session.expectedPick(), { side: 'base', scan: 'A', pair: 2, total: 3 });
  assert.equal(session.undo().ok, true);
  assert.equal(session.undo().ok, true);
  assert.equal(session.picks.length, 0);
  assert.equal(session.undo().ok, false); // もう取り消せる点がない
});

test('1 cm以内の点は拒否され、理由が返り、記録されない(FR3.5)', () => {
  const session = newSession();
  session.selectBase('A');
  session.selectMoving('B');
  session.pickPoint('A', [0, 0, 0]);
  session.pickPoint('B', [5, 5, 5]);

  const tooClose = session.pickPoint('A', [0.005, 0, 0]);
  assert.equal(tooClose.ok, false);
  assert.match(tooClose.reason, /ほぼ同じ場所/);
  assert.equal(session.picks.length, 2);
  assert.equal(session.pickPoint('A', [0.02, 0, 0]).ok, true); // 2 cm なら受け付ける
});

test('一直線に近い3点は拒否され、理由が返り、スキャンは動かない(FR3.5)', () => {
  const session = newSession();
  session.selectBase('A');
  session.selectMoving('B');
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
  assert.match(collinear.reason, /一直線/);
  assert.equal(session.picks.length, 4);

  // 動かす側の3点が一直線のときも拒否される。
  session.pickPoint('A', [0, 0, 3]);
  const collinearMoving = session.pickPoint('B', [0, 2, 0.02]);
  assert.equal(collinearMoving.ok, false);
  assert.match(collinearMoving.reason, /一直線/);
  assert.deepEqual(session.getTransform('B'), identityTransform());
  assert.equal(session.isConnected('B'), false);
});

test('つないであるスキャンは動かすスキャンに選べない(FR3.1)', () => {
  const session = newSession();
  connectWithGroundTruth(session, 'A-B');
  for (const name of ['A', 'B']) {
    const r = session.selectMoving(name);
    assert.equal(r.ok, false);
    assert.match(r.reason, /すでにつないである/);
  }
  assert.equal(session.selectBase('B').ok, true); // 基準はつないだスキャンでもよい
  assert.equal(session.selectMoving('C').ok, true);
  assert.equal(session.selectMoving('B').ok, false);
  assert.equal(session.selectBase('C').ok, false); // 基準と動かすは別
});

test('全部戻すと、つないだスキャンがすべて元の位置と未接続に戻る(FR14)', () => {
  const session = newSession();
  connectChain(session);
  assert.deepEqual(session.resetAll().sort(), ['B', 'C', 'D']);
  for (const name of NAMES) {
    assert.deepEqual(session.getTransform(name), identityTransform());
    assert.equal(session.isConnected(name), false);
  }
  assert.equal(session.connections.length, 0);
});

test('ずれが境の値以内なら、いままでどおりつながる(FR11)', () => {
  const session = newSession();
  const result = connectWithGroundTruth(session, 'A-B', [0.003, 0, 0]);
  assert.equal(result.applied, true);
  assert.ok(result.errorMm > 0.1 && result.errorMm < THRESHOLD_MM, `ずれ ${result.errorMm} mm`);
  assert.notDeepEqual(session.getTransform('B'), identityTransform());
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
  assert.deepEqual(session.expectedPick(), { side: 'base', scan: 'A', pair: 1, total: 3 }); // 1組目から選び直せる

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
  session.selectBase('A');
  session.selectMoving('B');
  let last;
  JUNCTION_POINTS['A-B'].forEach((common, i) => {
    session.pickPoint('A', localPoint('A', common));
    const p = localPoint('B', common);
    last = session.pickPoint('B', i === 0 ? [p[0] + 0.003, p[1], p[2]] : p);
  });
  assert.equal(last.applied, true);
  assert.ok(last.errorMm > 0.1 && last.errorMm < 3.5, `ずれ ${last.errorMm} mm`);
  assert.equal(session.getConnection('B').errorMm, last.errorMm);
});

test('知らないスキャン名と、2つ未満のスキャンは例外になる', () => {
  assert.throws(() => new AlignSession(['A'], THRESHOLD_MM), /2つ以上/);
  for (const bad of [0, -1, NaN, undefined, '20']) assert.throws(() => new AlignSession(NAMES, bad), /境の値/);
  assert.throws(() => newSession().selectBase('Z'), /知らないスキャン名/);
});
