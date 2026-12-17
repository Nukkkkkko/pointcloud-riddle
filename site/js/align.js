// 3組の対応点から剛体変換(回転と移動)を求める計算。Three.js に依存しない。
// 点は [x, y, z]、回転は 3x3 の行の配列、変換は { rotation, translation } で表す。
// 変換 T は 点 p を  rotation * p + translation  に動かす。

export const IDENTITY = Object.freeze({
  rotation: [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ],
  translation: [0, 0, 0],
});

export function identityTransform() {
  return { rotation: IDENTITY.rotation.map((row) => [...row]), translation: [0, 0, 0] };
}

export function subtract(a, b) {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

export function distance(a, b) {
  return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
}

export function cross(a, b) {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
}

function dot(a, b) {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function mulMatVec(m, v) {
  return [dot(m[0], v), dot(m[1], v), dot(m[2], v)];
}

function mulMat(a, b) {
  const col = (j) => [b[0][j], b[1][j], b[2][j]];
  const cols = [0, 1, 2].map((j) => mulMatVec(a, col(j)));
  return [0, 1, 2].map((i) => [cols[0][i], cols[1][i], cols[2][i]]);
}

function transpose(m) {
  return [0, 1, 2].map((i) => [m[0][i], m[1][i], m[2][i]]);
}

function det3(m) {
  return dot(m[0], cross(m[1], m[2]));
}

export function applyTransform(transform, point) {
  const r = mulMatVec(transform.rotation, point);
  return [r[0] + transform.translation[0], r[1] + transform.translation[1], r[2] + transform.translation[2]];
}

// 先に b を、次に a を当てる変換。
export function composeTransforms(a, b) {
  const rotation = mulMat(a.rotation, b.rotation);
  const moved = mulMatVec(a.rotation, b.translation);
  return {
    rotation,
    translation: [moved[0] + a.translation[0], moved[1] + a.translation[1], moved[2] + a.translation[2]],
  };
}

export function invertTransform(t) {
  const rotation = transpose(t.rotation);
  const back = mulMatVec(rotation, t.translation);
  return { rotation, translation: [-back[0], -back[1], -back[2]] };
}

// 対称な3x3行列のヤコビ法による固有値分解。固有値(降順)と、列が固有ベクトルの行列を返す。
function symmetricEigen3(s) {
  const a = s.map((row) => [...row]);
  const v = [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ];
  for (let sweep = 0; sweep < 50; sweep++) {
    const off = Math.abs(a[0][1]) + Math.abs(a[0][2]) + Math.abs(a[1][2]);
    if (off < 1e-300) break;
    for (const [p, q] of [
      [0, 1],
      [0, 2],
      [1, 2],
    ]) {
      if (Math.abs(a[p][q]) < 1e-300) continue;
      const theta = (a[q][q] - a[p][p]) / (2 * a[p][q]);
      const t = Math.sign(theta || 1) / (Math.abs(theta) + Math.sqrt(theta * theta + 1));
      const c = 1 / Math.sqrt(t * t + 1);
      const sn = t * c;
      for (let k = 0; k < 3; k++) {
        const akp = a[k][p];
        const akq = a[k][q];
        a[k][p] = c * akp - sn * akq;
        a[k][q] = sn * akp + c * akq;
      }
      for (let k = 0; k < 3; k++) {
        const apk = a[p][k];
        const aqk = a[q][k];
        a[p][k] = c * apk - sn * aqk;
        a[q][k] = sn * apk + c * aqk;
      }
      for (let k = 0; k < 3; k++) {
        const vkp = v[k][p];
        const vkq = v[k][q];
        v[k][p] = c * vkp - sn * vkq;
        v[k][q] = sn * vkp + c * vkq;
      }
    }
  }
  const order = [0, 1, 2].sort((i, j) => a[j][j] - a[i][i]);
  return {
    values: order.map((i) => a[i][i]),
    vectors: [0, 1, 2].map((r) => order.map((i) => v[r][i])),
  };
}

function normalize(v) {
  const n = Math.hypot(v[0], v[1], v[2]);
  return [v[0] / n, v[1] / n, v[2] / n];
}

// 3x3行列 h = U * diag(s) * V^T の分解。3点から作る h は階数が2以下なので、
// 3つめの列は外積で補う。階数が2に満たない(3点が一直線)ときは null を返す。
function svd3(h) {
  const { values, vectors: v } = symmetricEigen3(mulMat(transpose(h), h));
  const sigma = values.map((x) => Math.sqrt(Math.max(x, 0)));
  if (sigma[0] <= 0 || sigma[1] <= sigma[0] * 1e-9) return null;
  const column = (m, j) => [m[0][j], m[1][j], m[2][j]];
  const u1 = normalize(mulMatVec(h, column(v, 0)));
  const u2 = normalize(mulMatVec(h, column(v, 1)));
  const u3 = cross(u1, u2);
  const u = [0, 1, 2].map((r) => [u1[r], u2[r], u3[r]]);
  return { u, v };
}

// 動かす点 moving を基準の点 base に最小二乗で重ねる回転と移動を求める(Kabsch法)。
// moving と base は同じ個数(3以上)の点。3点が一直線に近いときは Error を投げる。
export function fitRigidTransform(moving, base) {
  if (moving.length !== base.length || moving.length < 3) {
    throw new Error('対応点は3組以上の同じ個数が必要です');
  }
  const centroid = (pts) =>
    pts.reduce((s, p) => [s[0] + p[0], s[1] + p[1], s[2] + p[2]], [0, 0, 0]).map((x) => x / pts.length);
  const cm = centroid(moving);
  const cb = centroid(base);
  const h = [
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
  ];
  moving.forEach((m, i) => {
    const p = subtract(m, cm);
    const q = subtract(base[i], cb);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) h[r][c] += p[r] * q[c];
  });
  const svd = svd3(h);
  if (!svd) throw new Error('選んだマークがほぼ一直線で、向きが決まりません');
  const d = Math.sign(det3(svd.v) * det3(svd.u)) || 1;
  const vd = svd.v.map((row) => [row[0], row[1], row[2] * d]);
  const rotation = mulMat(vd, transpose(svd.u));
  const rotatedCm = mulMatVec(rotation, cm);
  return { rotation, translation: [cb[0] - rotatedCm[0], cb[1] - rotatedCm[1], cb[2] - rotatedCm[2]] };
}

// 変換後の対応点どうしの距離の平均をミリメートルで返す。
export function meanErrorMm(transform, moving, base) {
  const total = moving.reduce((s, m, i) => s + distance(applyTransform(transform, m), base[i]), 0);
  return (total / moving.length) * 1000;
}

// 3点でできる三角形の最小の角(度)。
export function minTriangleAngleDeg(a, b, c) {
  const angleAt = (p, q, r) => {
    const u = subtract(q, p);
    const w = subtract(r, p);
    const denom = Math.hypot(...u) * Math.hypot(...w);
    if (denom === 0) return 0;
    return (Math.acos(Math.min(1, Math.max(-1, dot(u, w) / denom))) * 180) / Math.PI;
  };
  return Math.min(angleAt(a, b, c), angleAt(b, a, c), angleAt(c, a, b));
}
