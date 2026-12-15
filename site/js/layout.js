// スキャンの最初の置き場所と、画面に出す変換の組み立て。描画(Three.js)に依存しない。
// スキャンの点は、スキャナ座標のまま持つ(位置合わせの計算もスキャナ座標)。置き場所は、画面に出すときだけ足す平行移動。
// 点は [x, y, z]、変換は { rotation, translation }(align.js)。Y が上。

import { composeTransforms, identityTransform } from './align.js';

// 点の位置(Float32Array の x, y, z, x, y, z, ...)の外形 { min, max }。
export function scanBounds(positions) {
  if (positions.length === 0) throw new Error('点がありません');
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < positions.length; i++) {
    const k = i % 3;
    if (positions[i] < min[k]) min[k] = positions[i];
    if (positions[i] > max[k]) max[k] = positions[i];
  }
  return { min, max };
}

// 最初の置き場所(平行移動 [x, y, z])を、スキャン名ごとに返す。bounds: スキャン名 → scanBounds の戻り値。
// 基準(T)を左、動かす(S)を右に、外形の横(x)が gapM だけあくように並べ、2つ全体の中心を x = 0 にする。
// 奥行き(z)は外形の中心を 0 に、底(y)は床の 0 にそろえる。
// 現れるスキャン(reveal。A)は、基準の右に、同じすきまをあけて置く(ステージ1が済むと、SがTに重なるので、Sが居た場所の近く)。
// すきまは、基準(T)の外形の右端から測る。つないだSの外形はTとほぼ同じ範囲を覆うので、実データではすきまが 0.5 m ではなく約 0.47 m になる。
// どれでもない残りは、Tの外形の中心に重ねる。
export function placeScans(bounds, { base, moving, reveal }, gapM) {
  const width = (name) => bounds.get(name).max[0] - bounds.get(name).min[0];
  const total = width(base) + gapM + width(moving);
  const baseX = -total / 2 + width(base) / 2;
  const movingX = total / 2 - width(moving) / 2;
  const xOf = (name) =>
    name === moving ? movingX : reveal.includes(name) ? baseX + width(base) / 2 + gapM + width(name) / 2 : baseX; // 外形の中心を置く x
  return new Map(
    [...bounds].map(([name, { min, max }]) => [
      name,
      [xOf(name) - (min[0] + max[0]) / 2, -min[1], -(min[2] + max[2]) / 2],
    ]),
  );
}

// いま使う置き場所。つないだスキャンは、つなぎ先(基準)の置き場所に置く。つなぎ先がさらに別のスキャンにつながるときは、根までたどる。
// connections: [{ base, moving }]
export function placementOf(name, placements, connections) {
  let root = name;
  let link;
  while ((link = connections.find((c) => c.moving === root))) root = link.base;
  return placements.get(root);
}

// 画面に出す変換 = 置き場所(平行移動)× 位置合わせの変換。
export function displayTransform(placement, align) {
  return composeTransforms({ ...identityTransform(), translation: placement }, align);
}
