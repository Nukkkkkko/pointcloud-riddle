// 点を選ぶ規則。描画(Three.js)に依存しない。選べるのは、印の中心の点だけ。
// 押した所を覆っている(描かれた点の中に押した所がある)点のうち、いちばん手前の点の奥行きを「面」とする。
// 覆う点がなければ(点のまばらな所)、レイにいちばん近い点の奥行きを面とする。
// 当たりの幅の中で、面から frontBandM の奥行きまでに印の色の点があれば、その色の中心の点を選ぶ(段差や点のまばらな所でも押せるように)。
// 印の色がなければ(ベース色だけなら)、当たらない。覆っていない手前の点(遠くから見た枝や葉の縁など)は、面を決めない。

const sameColor = (a, b) => a.every((v, i) => v === b[i]);

// 点 h(色と反射強度)が、中心の点 c の印の点か。
// match が 'intensity' の印(反射強度でだけ見える印)は、反射強度の値が同じ点。match が 'color' の印は、元の色が同じ点。
// 複数のスキャンをまとめて当てはめるときは、同じ色の印が別のスキャンにもあるので、同じスキャンの点だけを数える(scan を渡さなければ、全部同じ扱い)。
const marks = (c, h) =>
  c.scan === h.scan && (c.match === 'intensity' ? c.intensity === h.intensity : sameColor(c.color, h.color));

// ray: { origin: [x, y, z], direction: [x, y, z](長さ1) }。
// pointHits: スキャンの普通の点の当たり。{ scan, distance: カメラからの奥行き, distanceToRay: レイからの距離, color: 元の RGB(反射強度の表示でも元の色), intensity: 反射強度の値 }。
// centers: 中心の点。{ scan, position: [x, y, z](画面に出ている座標), color: [r, g, b], intensity, match: 'color' | 'intensity' }。1つのスキャンで同じ色の印は1つだけ。
// scan は、その点が属するスキャン名。
// pxWorld: 画面上の当たりの幅(px)が、奥行き1 m で何 m になるか。minWidthM: 当たりの幅の下限(m)。描かれている点が押した所を覆う、レイからの距離にする(四角に描かれる点なら、その外接円の半径)。
// frontBandM: 手前の面とみなす奥行きの幅(m)。colorMode: いまの表示('rgb' か 'intensity')。RGBの表示では、反射強度でだけ見える印は選べない。
// どの点も、その点の奥行きでの幅(pxWorld x 奥行き。ただし minWidthM 以上)の中だけを当たりにする。
// 押した所を覆っているのは、レイから minWidthM までの点。
// 中心の点そのものも、その幅の中なら点と同じように数える。手前の面に印の色が2つあれば、レイにいちばん近い点の色にする。
// 選んだ中心の点をそのまま返す。なければ null。
export function choosePick(ray, pointHits, centers, { pxWorld, minWidthM, frontBandM, colorMode }) {
  const widthAt = (depth) => Math.max(minWidthM, pxWorld * depth);
  // 反射強度でだけ見える印の中心の点は、RGBの表示では描かれない(ほかの点と同じ)ので、選べず、点としても数えない。
  const shown = centers.filter((c) => c.match !== 'intensity' || colorMode === 'intensity');
  const hits = pointHits.map((h) => ({
    depth: h.distance,
    offset: h.distanceToRay,
    center: shown.find((c) => marks(c, h)),
  }));
  for (const c of shown) {
    const rel = c.position.map((v, i) => v - ray.origin[i]);
    const depth = rel.reduce((sum, v, i) => sum + v * ray.direction[i], 0);
    if (depth > 0)
      hits.push({ depth, offset: Math.hypot(...rel.map((v, i) => v - depth * ray.direction[i])), center: c });
  }
  const inside = hits.filter((h) => h.offset <= widthAt(h.depth));
  if (inside.length === 0) return null;
  const covering = inside.filter((h) => h.offset <= minWidthM);
  const surface = covering.length
    ? Math.min(...covering.map((h) => h.depth))
    : inside.reduce((a, b) => (b.offset < a.offset ? b : a)).depth;
  const marked = inside.filter((h) => h.center && h.depth <= surface + frontBandM);
  marked.sort((a, b) => a.offset - b.offset);
  return marked[0]?.center ?? null;
}
