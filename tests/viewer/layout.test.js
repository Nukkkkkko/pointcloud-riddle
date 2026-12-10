import test from 'node:test';
import assert from 'node:assert/strict';

import { applyTransform, fitRigidTransform, identityTransform } from '../../site/js/align.js';
import { displayTransform, placeScans, placementOf, scanBounds } from '../../site/js/layout.js';
import { assertClose, makeTransform } from './helpers.js';

// 置き場所(平行移動)を当てたあとの外形。
const placed = (bounds, p) => ({ min: bounds.min.map((v, i) => v + p[i]), max: bounds.max.map((v, i) => v + p[i]) });
const center = (b, i) => (b.min[i] + b.max[i]) / 2;

// スキャナ座標のまま、離れた所にある外形。幅も位置もスキャンごとに違う。
const BOUNDS = new Map([
  ['T', { min: [10, -1, 20], max: [12, 1.3, 23] }], // 幅 2
  ['S', { min: [-5, -1, -4], max: [-1, 1.2, 0] }], // 幅 4
  ['A', { min: [30, -1, 30], max: [31, 1, 35] }],
]);
const STAGE = { base: 'T', moving: 'S', reveal: ['A'] };
const GAP = 0.5;

test('scanBounds は、点の位置の最小と最大を返す', () => {
  const positions = new Float32Array([1, 2, 3, -1, 5, 0, 0, 0, 7]);
  assert.deepEqual(scanBounds(positions), { min: [-1, 0, 0], max: [1, 5, 7] });
  assert.throws(() => scanBounds(new Float32Array(0)), /点がありません/);
});

test('置き場所:TはSの左で、外形の横が設定の幅だけあいて並ぶ(幅を変えればそのとおりに変わる)。全体が原点を中心にそろい、底が床(y = 0)に付く', () => {
  for (const gap of [GAP, 0.1, 2]) {
    const places = placeScans(BOUNDS, STAGE, gap);
    const t = placed(BOUNDS.get('T'), places.get('T'));
    const s = placed(BOUNDS.get('S'), places.get('S'));
    assert.ok(Math.abs(s.min[0] - t.max[0] - gap) < 1e-9, `TとSの横のあき ${gap}`);
    assert.ok(Math.abs((t.min[0] + s.max[0]) / 2) < 1e-9, '2つの全体が x = 0 を中心にそろう');
    for (const b of [t, s]) {
      assert.ok(Math.abs(b.min[1]) < 1e-9, '底が床');
      assert.ok(Math.abs(center(b, 2)) < 1e-9, '奥行きの中心が z = 0');
    }
  }
});

test('置き場所:現れるスキャン(A)は、基準(T)の右に、設定のすきまをあけて置く。奥行きの中心は0、底は床(FR12.1、AC7)', () => {
  for (const gap of [GAP, 0.1, 2]) {
    const places = placeScans(BOUNDS, STAGE, gap);
    const t = placed(BOUNDS.get('T'), places.get('T'));
    const a = placed(BOUNDS.get('A'), places.get('A'));
    assert.ok(Math.abs(a.min[0] - t.max[0] - gap) < 1e-9, `TとAの横のあき ${gap}`);
    assert.ok(Math.abs(a.min[1]) < 1e-9, 'Aの底が床');
    assert.ok(Math.abs(center(a, 2)) < 1e-9, 'Aの奥行きの中心が z = 0');
  }
});

test('置き場所:段にないスキャンは、Tの外形の中心に重ねる', () => {
  const bounds = new Map([...BOUNDS, ['X', { min: [0, 0, 0], max: [3, 1, 3] }]]);
  const places = placeScans(bounds, STAGE, GAP);
  const t = placed(bounds.get('T'), places.get('T'));
  const x = placed(bounds.get('X'), places.get('X'));
  assert.ok(Math.abs(center(x, 0) - center(t, 0)) < 1e-9, 'x');
  assert.ok(Math.abs(center(x, 2) - center(t, 2)) < 1e-9, 'z');
  assert.ok(Math.abs(x.min[1]) < 1e-9, '底が床');
});

test('placementOf:つなぐ前は自分の置き場所、つないだSはつなぎ先(T)の置き場所', () => {
  const places = placeScans(BOUNDS, STAGE, GAP);
  assert.deepEqual(placementOf('S', places, []), places.get('S'));
  assert.deepEqual(placementOf('S', places, [{ base: 'T', moving: 'S' }]), places.get('T'));
  assert.deepEqual(placementOf('T', places, [{ base: 'T', moving: 'S' }]), places.get('T'));
  assert.deepEqual(placementOf('A', places, [{ base: 'T', moving: 'S' }]), places.get('A'));
});

test('表示の変換は「置き場所 × 位置合わせの変換」。つなぐ前は置き場所だけ、つないだSはTに重なる', () => {
  const places = placeScans(BOUNDS, STAGE, GAP);
  const tPoints = [
    [10.2, 0, 21],
    [11.5, 0.9, 22],
    [10.8, -0.5, 22.5],
  ];
  // Sのスキャナ座標は、Tのスキャナ座標を別の向きと位置に置いたもの
  const toS = makeTransform([0.2, 1, 0.1], 70, [-3, 0.2, 5]);
  const sPoints = tPoints.map((p) => applyTransform(toS, p));
  const a = fitRigidTransform(sPoints, tPoints); // Sのスキャナ座標 → Tのスキャナ座標(位置合わせの計算は、スキャナ座標のまま)

  const before = displayTransform(placementOf('S', places, []), identityTransform());
  assertClose(
    assert,
    applyTransform(before, sPoints[0]),
    sPoints[0].map((v, i) => v + places.get('S')[i]),
    1e-9,
  );

  const connections = [{ base: 'T', moving: 'S' }];
  const onS = displayTransform(placementOf('S', places, connections), a);
  const onT = displayTransform(placementOf('T', places, connections), identityTransform());
  sPoints.forEach((p, i) => assertClose(assert, applyTransform(onS, p), applyTransform(onT, tPoints[i]), 1e-6));
});

test('placementOf:つなぎ先を根までたどる。Sにつないだ A も、つなぐとTの置き場所になる。つなぐ順は関係ない(FR12.4)', () => {
  const places = placeScans(BOUNDS, STAGE, GAP);
  const connections = [
    { base: 'T', moving: 'S' },
    { base: 'S', moving: 'A' },
  ];
  assert.deepEqual(placementOf('A', places, connections), places.get('T'));
  assert.deepEqual(placementOf('A', places, [...connections].reverse()), places.get('T'));
  assert.deepEqual(placementOf('A', places, connections.slice(0, 1)), places.get('A')); // Aはまだつないでいない
});

test('ステージ2が済むと、AはTの置き場所に置かれ、表示した点がTの点に重なる(AC7)', () => {
  const places = placeScans(BOUNDS, STAGE, GAP);
  const tPoints = [
    [10.2, 0, 21],
    [11.5, 0.9, 22],
    [10.8, -0.5, 22.5],
  ];
  const toA = makeTransform([1, 0.3, 0], 40, [20, -0.4, 9]);
  const aPoints = tPoints.map((p) => applyTransform(toA, p));
  // ステージ2の基準の点は、ステージ1でつないだ座標(Tのスキャナ座標)で選ぶので、AもTの座標に合う
  const aToT = fitRigidTransform(aPoints, tPoints);

  const connections = [
    { base: 'T', moving: 'S' },
    { base: 'S', moving: 'A' },
  ];
  const onA = displayTransform(placementOf('A', places, connections), aToT);
  const onT = displayTransform(placementOf('T', places, connections), identityTransform());
  aPoints.forEach((p, i) => assertClose(assert, applyTransform(onA, p), applyTransform(onT, tPoints[i]), 1e-6));
});
