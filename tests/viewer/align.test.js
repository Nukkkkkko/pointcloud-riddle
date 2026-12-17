import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import {
  applyTransform,
  composeTransforms,
  fitRigidTransform,
  invertTransform,
  meanErrorMm,
  minTriangleAngleDeg,
} from '../../site/js/align.js';
import { assertClose, makeTransform } from './helpers.js';

const POINTS = [
  [0.1, 0.2, 0.3],
  [0.9, 0.1, 0.5],
  [0.4, 0.8, 0.2],
];

test('既知の回転と移動をかけた3点から、元の回転と移動が求まる(FR3.3)', () => {
  const known = makeTransform([1, 2, 3], 73, [0.5, -1.2, 2.0]);
  const base = POINTS.map((p) => applyTransform(known, p));
  const fit = fitRigidTransform(POINTS, base);
  assertClose(assert, fit.rotation, known.rotation, 1e-9, '回転');
  assertClose(assert, fit.translation, known.translation, 1e-9, '移動');
});

test('求めた回転は鏡映ではなく、右手系の回転になっている', () => {
  const known = makeTransform([0, 0, 1], 180, [0, 0, 0]);
  const fit = fitRigidTransform(
    POINTS,
    POINTS.map((p) => applyTransform(known, p)),
  );
  const r = fit.rotation;
  const det =
    r[0][0] * (r[1][1] * r[2][2] - r[1][2] * r[2][1]) -
    r[0][1] * (r[1][0] * r[2][2] - r[1][2] * r[2][0]) +
    r[0][2] * (r[1][0] * r[2][1] - r[1][1] * r[2][0]);
  assert.ok(Math.abs(det - 1) < 1e-9);
  assertClose(assert, fit.rotation, known.rotation, 1e-9);
});

test('ずれは、変換後の対応点どうしの距離の平均(mm)になる(FR3.4)', () => {
  // 基準の点を 1 mm、2 mm、6 mm だけ動かした対応を、そのまま(変換なしで)比べると平均 3 mm。
  const identity = makeTransform([0, 0, 1], 0, [0, 0, 0]);
  const base = [
    [POINTS[0][0] + 0.001, POINTS[0][1], POINTS[0][2]],
    [POINTS[1][0], POINTS[1][1] + 0.002, POINTS[1][2]],
    [POINTS[2][0], POINTS[2][1], POINTS[2][2] + 0.006],
  ];
  assert.ok(Math.abs(meanErrorMm(identity, POINTS, base) - 3) < 1e-9);
});

test('最小二乗の当てはめの後のずれが、自前で距離を測った平均と一致し、正しい対応なら0になる(FR3.4)', () => {
  const known = makeTransform([0, 1, 0], 40, [1, 0, 0]);
  const exact = POINTS.map((p) => applyTransform(known, p));
  assert.ok(meanErrorMm(fitRigidTransform(POINTS, exact), POINTS, exact) < 1e-6);

  const off = exact.map((p, i) => (i === 0 ? [p[0] + 0.004, p[1], p[2]] : p));
  const fit = fitRigidTransform(POINTS, off);
  const manual =
    (POINTS.reduce((s, p, i) => s + Math.hypot(...applyTransform(fit, p).map((v, k) => v - off[i][k])), 0) / 3) * 1000;
  assert.ok(manual > 0.1 && manual < 4);
  assert.ok(Math.abs(meanErrorMm(fit, POINTS, off) - manual) < 1e-9);
});

test('3点がほぼ一直線だと、向きが決まらないのでエラーになる', () => {
  const line = [
    [0, 0, 0],
    [1, 0, 0],
    [2, 0, 0],
  ];
  assert.throws(() => fitRigidTransform(line, line), { message: '選んだマークがほぼ一直線で、向きが決まりません' });
});

test('点の個数が合わない・3組に満たないときはエラーになる', () => {
  assert.throws(() => fitRigidTransform(POINTS, POINTS.slice(0, 2)), /3組以上/);
  assert.throws(() => fitRigidTransform(POINTS.slice(0, 2), POINTS.slice(0, 2)), /3組以上/);
});

test('変換の合成と逆変換が点の動きと合う', () => {
  const a = makeTransform([1, 0, 0], 30, [0.1, 0.2, 0.3]);
  const b = makeTransform([0, 1, 1], 80, [-1, 0, 2]);
  const p = [0.3, -0.4, 0.5];
  assertClose(assert, applyTransform(composeTransforms(a, b), p), applyTransform(a, applyTransform(b, p)), 1e-12);
  assertClose(assert, applyTransform(invertTransform(a), applyTransform(a, p)), p, 1e-12);
});

test('三角形の最小の角を度で返す', () => {
  assert.ok(Math.abs(minTriangleAngleDeg([0, 0, 0], [1, 0, 0], [0, 1, 0]) - 45) < 1e-9);
  assert.ok(minTriangleAngleDeg([0, 0, 0], [1, 0, 0], [2, 0.01, 0]) < 1);
});

test('ずれの計算が、データ生成のテストと共通の正解(tests/fixtures/align-case.json)と合う(R-09)', () => {
  const { cases } = JSON.parse(readFileSync(new URL('../fixtures/align-case.json', import.meta.url), 'utf8'));
  assert.ok(cases.length >= 3);
  for (const c of cases) {
    const fit = fitRigidTransform(c.moving, c.base);
    assert.ok(Math.abs(meanErrorMm(fit, c.moving, c.base) - c.error_mm) < 1e-6, c.name);
  }
});
