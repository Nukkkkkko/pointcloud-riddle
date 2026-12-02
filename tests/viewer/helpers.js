// テスト用の補助。回転行列の作成など。

import { applyTransform, invertTransform } from '../../site/js/align.js';

// 軸と角度(度)から、変換 { rotation, translation } を作る(Rodriguesの式)。
export function makeTransform(axis, angleDeg, translation) {
  const n = Math.hypot(...axis);
  const [x, y, z] = axis.map((a) => a / n);
  const t = (angleDeg * Math.PI) / 180;
  const c = Math.cos(t);
  const s = Math.sin(t);
  const k = 1 - c;
  return {
    rotation: [
      [c + x * x * k, x * y * k - z * s, x * z * k + y * s],
      [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
      [z * x * k - y * s, z * y * k + x * s, c + z * z * k],
    ],
    translation,
  };
}

export function assertClose(assert, actual, expected, tolerance, label = '') {
  const a = [actual].flat(3);
  const e = [expected].flat(3);
  assert.equal(a.length, e.length, `${label} 長さが違う`);
  a.forEach((v, i) => assert.ok(Math.abs(v - e[i]) <= tolerance, `${label} [${i}] ${v} != ${e[i]}`));
}

// スキャン名ごとの「スキャナ座標→共通座標」の正解(テスト用の固定値)。
export const GROUND_TRUTH = {
  A: makeTransform([0, 1, 0], 30, [2.5, 1.0, 0.0]),
  B: makeTransform([0, 1, 0], 140, [0.0, 1.0, 2.5]),
  C: makeTransform([0, 1, 0], 250, [-2.5, 1.0, 0.0]),
  D: makeTransform([0, 1, 0], 320, [0.0, 1.0, -2.5]),
};

// 接合部ごとの、共通座標での対応点(離れていて一直線でない3点)。
export const JUNCTION_POINTS = {
  'A-B': [
    [0.9, 0.3, 0.6],
    [0.5, 1.0, 0.4],
    [0.7, 0.5, 0.9],
  ],
  'B-C': [
    [-0.4, 0.2, 0.7],
    [-0.8, 0.9, 0.3],
    [-0.2, 0.6, 0.8],
  ],
  'C-D': [
    [-0.7, 0.3, -0.5],
    [-0.3, 1.0, -0.8],
    [-0.9, 0.6, -0.2],
  ],
};

// 共通座標の点を、スキャン name のスキャナ座標にしたもの。
export function localPoint(name, commonPoint) {
  return applyTransform(invertTransform(GROUND_TRUTH[name]), commonPoint);
}
