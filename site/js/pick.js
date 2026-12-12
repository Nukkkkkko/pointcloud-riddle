// 点を選ぶ規則。描画(Three.js)に依存しない。選べるのは、印の中心の点だけ。
// 押した所で、いちばん手前にある点を求める。その点が印の色なら、その色の中心の点。印の色でなければ(ベース色など)、当たらない。

const sameColor = (a, b) => a.every((v, i) => v === b[i]);

// ray: { origin: [x, y, z], direction: [x, y, z](長さ1) }。
// pointHits: スキャンの普通の点の当たり。{ distance: カメラからの奥行き, distanceToRay: レイからの距離, color: 元の RGB(反射強度の表示でも元の色) }。
// centers: 中心の点。{ position: [x, y, z](画面に出ている座標), color: [r, g, b] }。1つのスキャンで同じ色の印は1つだけ。
// pxWorld: 画面上の当たりの幅(px)が、奥行き1 m で何 m になるか。minWidthM: 当たりの幅の下限(m)。描かれている点の半径にする。
// どの点も、その点の奥行きでの幅(pxWorld x 奥行き。ただし minWidthM 以上)の中だけを当たりにする。
// 中心の点そのものも、その幅の中なら点と同じように数える。選んだ中心の点をそのまま返す。なければ null。
export function choosePick(ray, pointHits, centers, { pxWorld, minWidthM }) {
  const widthAt = (depth) => Math.max(minWidthM, pxWorld * depth);
  let front = null; // いちばん手前の当たり。{ depth, center: 選ぶ中心の点(印の色でなければ null) }
  for (const h of pointHits) {
    if (h.distanceToRay > widthAt(h.distance) || (front && h.distance >= front.depth)) continue;
    front = { depth: h.distance, center: centers.find((c) => sameColor(c.color, h.color)) ?? null };
  }
  for (const c of centers) {
    const rel = c.position.map((v, i) => v - ray.origin[i]);
    const depth = rel.reduce((sum, v, i) => sum + v * ray.direction[i], 0);
    const offset = Math.hypot(...rel.map((v, i) => v - depth * ray.direction[i]));
    if (depth > 0 && offset <= widthAt(depth) && (!front || depth < front.depth)) front = { depth, center: c };
  }
  return front?.center ?? null;
}
