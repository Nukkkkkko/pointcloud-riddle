// 点を選ぶ規則。描画(Three.js)に依存しない。
// 当たり(hit)は { distance: カメラからの奥行き, distanceToRay: レイからの距離 } を持つ任意のオブジェクトで、選んだ当たりをそのまま返す。

const closestToRay = (hits) => hits.reduce((a, b) => (b.distanceToRay < a.distanceToRay ? b : a));

// pointHits: スキャンの点の当たり。centerHits: 中心の点の当たり。depthBand: いちばん手前の当たりからの奥行きの幅(m)。
// いちばん手前の当たりから depthBand 以内の中心の点があれば、レイにいちばん近いもの。なければ、同じ幅の中の点のうちレイにいちばん近いもの。
// 何も当たらなければ null。
export function choosePick(pointHits, centerHits, depthBand) {
  const nearest = Math.min(...pointHits.map((h) => h.distance), ...centerHits.map((h) => h.distance));
  const inBand = (hits) => hits.filter((h) => h.distance <= nearest + depthBand);
  const candidates = inBand(centerHits);
  if (candidates.length === 0) candidates.push(...inBand(pointHits));
  return candidates.length === 0 ? null : closestToRay(candidates);
}
