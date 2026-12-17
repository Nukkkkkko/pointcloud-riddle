// 点群の描画(Three.js)。色の切り替え、点サイズ、表示切り替え、中心の点、点の選択、選んだ点の印、
// 視点(スキャンへ戻る、マウスの位置への寄り)、地面の格子を扱う。
// 位置合わせのルールは session.js が、点の選び方の規則は pick.js が持ち、ここは描画と当たり判定だけを受け持つ。

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { choosePick } from './pick.js';

const DEFAULT_POINT_SIZE = 0.02;
// タップとみなす、指やマウスの移動量(px)と時間(ms)の上限。
const TAP_MAX_MOVE_PX = 8;
const TAP_MAX_MS = 500;
// 反射強度の最大値(距離2.5 m、正面)。これを色の最大にそろえる。
const INTENSITY_FULL_SCALE = 204;
const INTENSITY_STOPS = [
  [68, 1, 84],
  [59, 82, 139],
  [33, 145, 140],
  [94, 201, 98],
  [253, 231, 37],
];
const PICK_COLORS = { base: 0x00e5ff, moving: 0xff4081 };

export function intensityColor(value) {
  const t = Math.min(1, Math.max(0, value / INTENSITY_FULL_SCALE)) * (INTENSITY_STOPS.length - 1);
  const i = Math.min(INTENSITY_STOPS.length - 2, Math.floor(t));
  const f = t - i;
  return INTENSITY_STOPS[i].map((c, k) => Math.round(c + (INTENSITY_STOPS[i + 1][k] - c) * f));
}

function makeNumberTexture(number, cssColor) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 64;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = cssColor;
  ctx.beginPath();
  ctx.arc(32, 32, 30, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#000';
  ctx.font = 'bold 40px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(String(number), 32, 34);
  return new THREE.CanvasTexture(canvas);
}

// prettier-ignore
function toMatrix4({ rotation: r, translation: t }) {
  return new THREE.Matrix4().set(
    r[0][0], r[0][1], r[0][2], t[0],
    r[1][0], r[1][1], r[1][2], t[1],
    r[2][0], r[2][1], r[2][2], t[2],
    0, 0, 0, 1,
  );
}

// 点の配列(Float32Array の位置、Uint8Array の色)から、頂点色の THREE.Points を作る。
function makePoints(position, color, size) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(color, 3, true));
  geometry.computeBoundingSphere();
  return new THREE.Points(geometry, new THREE.PointsMaterial({ size, vertexColors: true, sizeAttenuation: true }));
}

// 色の切り替えに従う点の層。points は描く点(大きさは、点サイズの scale 倍)、rgb と intensity は、それぞれの表示のときの頂点色。
function makeLayer(position, rgb, intensity, pointSize, scale) {
  return { points: makePoints(position, new Uint8Array(rgb), pointSize * scale), rgb, intensity, scale };
}

// 点群(loader の scans、finale.scans の1つ)の層。反射強度の表示では、スキャンの点と同じ色の付け方にする。
function pointLayer({ count, positions, colors, intensity }, pointSize) {
  const shades = new Uint8Array(count * 3);
  intensity.forEach((v, i) => shades.set(intensityColor(v), i * 3));
  return makeLayer(positions, colors, shades, pointSize, 1);
}

export class PointViewer {
  constructor(container) {
    this.container = container;
    // name -> { group, points: スキャンの点、rgb: その元の色、values: その反射強度の値、
    //           layers: 色の切り替えに従う層(スキャンの点、中心の点、反射強度でだけ見える印の中心の点)、
    //           intensityOnly: 反射強度の表示のときだけ見せる中心の点、finale: 答えのあとに出す点(setFinale。当たりの対象にしない)、centers: 当たりの判定用の中心の点(loader の centers)、placement: 置き場所 [x, y, z] }
    this.entries = new Map();
    this.pickMarkers = [];
    this.needsRender = true;
    this.pointSize = DEFAULT_POINT_SIZE;
    this.colorMode = 'rgb';
    this.onTap = null; // ({ clientX, clientY, pointerType }) => void

    this.renderer = new THREE.WebGLRenderer({ antialias: false });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x0d1117);
    container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(50, 1, 0.01, 200);
    this.camera.position.set(0, 3, 8);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.12;
    this.controls.zoomToCursor = true; // ホイールの寄りは、回転の中心ではなく、マウスの位置に向かう(近づけなくなるのを防ぐ)
    this.controls.addEventListener('change', () => this.requestRender());
    this.controls.addEventListener('start', () => (this.orbit = null)); // 自分で動かしたら、1周の動きを止める
    this.orbit = null; // orbitFinale の動き。{ center, offset, start, duration }
    this.snaps = new Map(); // setTransform で動かしている途中のスキャン。名前 → { from, to, start, duration }
    this.raycaster = new THREE.Raycaster();

    this.#watchTaps();
    new ResizeObserver(() => this.#resize()).observe(container);
    this.#resize();
    this.renderer.setAnimationLoop(() => this.#frame());
  }

  requestRender() {
    this.needsRender = true;
  }

  // scans: loader.js の戻り値(scans)。座標は保存されたまま(スキャナ座標)で持つ。画面に出す位置は setTransform で決める。
  // centerPointScale: 中心の点の大きさ。点サイズの何倍か(loader.js の戻り値の centerPointScale)。
  // pick: 印を押すときの当たり(loader.js の戻り値の pick。{ bandM, px: { mouse, pen, touch } })。
  setScans(scans, centerPointScale, pick) {
    this.pick = pick;
    for (const scan of scans) {
      const main = pointLayer(scan, this.pointSize);
      // 中心の点は、スキャンと同じグループに入れる(つないだときに一緒に動く)。色は表示の切り替えに従う(RGBでは印の色)。
      // 反射強度でだけ見える印の中心の点は、RGBの表示では描かない(ほかの点と同じで、場所が分からないように)。
      const centerLayer = (list) =>
        makeLayer(
          new Float32Array(list.flatMap((c) => c.position)),
          new Uint8Array(list.flatMap((c) => c.color)),
          new Uint8Array(list.flatMap((c) => intensityColor(c.intensity))),
          this.pointSize,
          centerPointScale,
        );
      const centers = centerLayer(scan.centers.filter((c) => c.match !== 'intensity'));
      const intensityOnly = centerLayer(scan.centers.filter((c) => c.match === 'intensity'));
      const group = new THREE.Group();
      group.matrixAutoUpdate = false;
      group.add(main.points, centers.points, intensityOnly.points);
      this.scene.add(group);
      this.entries.set(scan.name, {
        group,
        points: main.points,
        rgb: main.rgb,
        layers: [main, centers, intensityOnly],
        intensityOnly: intensityOnly.points,
        centers: scan.centers,
        values: scan.intensity,
        placement: [0, 0, 0],
      });
    }
    this.setColorMode(this.colorMode);
  }

  // 最後の答えのあとに出す点を、スキャンごとに、そのスキャンのグループに足す(いまの変換と置き場所に従う)。最初は隠す。
  // finaleScans: loader.js の戻り値の finale.scans。層には入れるが entry.points には入れないので、印の当たりの対象にならない。
  setFinale(finaleScans) {
    for (const scan of finaleScans) {
      const entry = this.#entry(scan.name);
      const layer = pointLayer(scan, this.pointSize);
      layer.points.visible = false;
      // スキャンに残した鼻の点と同じ座標の点もあるので、あとから描いて上書きする(深さの比べ方は既定の LessEqual。鼻をモデルの色で出す)
      layer.points.renderOrder = 1;
      entry.group.add(layer.points);
      entry.layers.push(layer);
      entry.finale = layer.points;
    }
    this.setColorMode(this.colorMode);
  }

  showFinale(visible) {
    if (!visible) this.orbit = null; // 全部戻したら、1周の動きも止める
    for (const { finale } of this.entries.values()) if (finale) finale.visible = visible;
    this.requestRender();
  }

  // 足元(床の高さ y = 0。スキャンの底がここにそろう)の格子。grid: loader.js の戻り値の grid({ sizeM, stepM, color })。
  setGrid({ sizeM, stepM, color }) {
    const [r, g, b] = color.map((c) => c / 255);
    const lines = new THREE.Color(r, g, b);
    this.scene.add(new THREE.GridHelper(sizeM, Math.round(sizeM / stepM), lines, lines));
    this.requestRender();
  }

  setVisible(name, visible) {
    this.#entry(name).group.visible = visible;
    this.requestRender();
  }

  isVisible(name) {
    return this.#entry(name).group.visible;
  }

  setColorMode(mode) {
    this.colorMode = mode;
    for (const entry of this.entries.values()) {
      for (const { points, rgb, intensity } of entry.layers) {
        const attr = points.geometry.getAttribute('color');
        attr.array.set(mode === 'intensity' ? intensity : rgb);
        attr.needsUpdate = true;
      }
      entry.intensityOnly.visible = mode === 'intensity';
    }
    this.requestRender();
  }

  setPointSize(size) {
    this.pointSize = size;
    for (const { layers } of this.entries.values()) {
      for (const { points, scale } of layers) points.material.size = size * scale;
    }
    this.requestRender();
  }

  // transform: { rotation, translation }(スキャナ座標 → 画面の座標。layout.js の displayTransform)
  // placement: その中の置き場所 [x, y, z]。選ぶ点の座標は、これを引いた、位置合わせ(スキャナ座標)の座標で扱う。
  // durationMs を渡すと、いまの位置から、その時間をかけて動かす(つながったスキャンが、くっつきに行く動き)。
  setTransform(name, transform, placement, durationMs = 0) {
    const entry = this.#entry(name);
    entry.placement = placement;
    const to = toMatrix4(transform);
    this.snaps.delete(name);
    if (durationMs > 0) {
      this.snaps.set(name, { from: entry.group.matrix.clone(), to, start: performance.now(), duration: durationMs });
    } else {
      entry.group.matrix.copy(to);
    }
    entry.group.matrixWorldNeedsUpdate = true;
    this.requestRender();
  }

  // 点の中心(pivot)を、まっすぐ動かしながら回す(スキャナの原点のまわりに回すと、大きく弧を描いてしまう)。
  #stepSnaps() {
    for (const [name, { from, to, start, duration }] of this.snaps) {
      const t = Math.min((performance.now() - start) / duration, 1);
      const eased = 1 - (1 - t) ** 3; // 速く動き出し、ゆっくり止まる
      const { group, points } = this.#entry(name);
      if (!points.geometry.boundingBox) points.geometry.computeBoundingBox();
      const pivot = points.geometry.boundingBox.getCenter(new THREE.Vector3());
      // 変換は回転と平行移動だけ(大きさは1)。
      const q = new THREE.Quaternion()
        .setFromRotationMatrix(from)
        .slerp(new THREE.Quaternion().setFromRotationMatrix(to), eased);
      const center = pivot.clone().applyMatrix4(from).lerp(pivot.clone().applyMatrix4(to), eased);
      group.matrix.makeRotationFromQuaternion(q).setPosition(center.sub(pivot.applyQuaternion(q)));
      if (t === 1) this.#finishSnap(name);
      group.matrixWorldNeedsUpdate = true;
    }
    this.requestRender();
  }

  // くっつく動きを終わりの位置で止める。点を選ぶときと視点を合わせるときは、終わりの位置で計算する。
  #finishSnap(name) {
    const { group } = this.#entry(name);
    group.matrix.copy(this.snaps.get(name).to);
    group.matrixWorldNeedsUpdate = true;
    this.snaps.delete(name);
  }

  // 選んだ点に番号付きの小さな球を出す。markers: [{ scan, point, number, side: 'base' | 'moving' }]
  // point は位置合わせの座標(選んだスキャン scan の置き場所を足した所に出す)。
  setPickMarkers(markers) {
    for (const m of this.pickMarkers) {
      this.scene.remove(m);
      m.traverse((o) => {
        o.geometry?.dispose();
        o.material?.map?.dispose();
        o.material?.dispose();
      });
    }
    this.pickMarkers = markers.map(({ scan, point, number, side }) => {
      const group = new THREE.Group();
      group.position.set(...point.map((v, i) => v + this.#entry(scan).placement[i]));
      const sphere = new THREE.Mesh(
        new THREE.SphereGeometry(0.012, 16, 12),
        new THREE.MeshBasicMaterial({ color: PICK_COLORS[side], depthTest: false }),
      );
      const css = `#${PICK_COLORS[side].toString(16).padStart(6, '0')}`;
      const label = new THREE.Sprite(
        new THREE.SpriteMaterial({ map: makeNumberTexture(number, css), depthTest: false }),
      );
      label.scale.set(0.07, 0.07, 1);
      label.position.set(0, 0.05, 0);
      sphere.renderOrder = label.renderOrder = 10;
      group.add(sphere, label);
      this.scene.add(group);
      return group;
    });
    this.requestRender();
  }

  // 画面上の位置から、スキャン names(基準の側なら、つないだ組の全部)の印の中心の点を、まとめて1つ選ぶ(pick.js)。
  // { scan: 選んだ中心の点があるスキャン名, point: 位置合わせの座標(いまの変換をかけた、置き場所を除く座標)[x, y, z] } を返す。
  // 押した所の手前の面に印の色の点がなければ null。
  pickPoint(names, clientX, clientY, pointerType = 'mouse') {
    if (this.snaps.size > 0) {
      for (const name of [...this.snaps.keys()]) this.#finishSnap(name); // 動いている途中の位置では選ばない
      this.scene.updateMatrixWorld(true);
    }
    const entries = names.map((name) => [name, this.#entry(name)]);
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(ndc, this.camera);
    // 当たりの幅(px)。判定の幅は、これと「描かれている点の半径」の広いほう(pick.js)。
    const px = this.pick.px[pointerType] ?? this.pick.px.mouse;
    const pxWorld = (px * 2 * Math.tan((this.camera.fov * Math.PI) / 360)) / rect.height;
    // 描かれている点が押した所を覆う、レイからの距離(世界の長さ)。Three.js の点は、一辺が サイズ x tan(視野角/2) の四角で
    // 描かれるので、その外接円の半径(半辺 x √2)にする。半辺にすると、四角の角で覆っている手前の点を見落とし、隠れた印を選んでしまう。
    const minWidthM = (this.pointSize / 2) * Math.tan((this.camera.fov * Math.PI) / 360) * Math.SQRT2;
    const hits = [];
    const centers = [];
    for (const [scan, entry] of entries) {
      entry.group.updateMatrixWorld(true);
      // Points の当たりは円柱なので、スキャンの遠い端での幅で広めに集める。奥行きに応じた幅への絞り込みは pick.js が行う。
      const { center, radius } = entry.points.geometry.boundingSphere;
      const reach = this.camera.position.distanceTo(center.clone().applyMatrix4(entry.group.matrixWorld)) + radius;
      this.raycaster.params.Points.threshold = Math.max(pxWorld * reach, minWidthM);
      for (const h of this.raycaster.intersectObject(entry.points, false)) {
        hits.push({
          scan,
          distance: h.distance,
          distanceToRay: h.distanceToRay,
          color: entry.rgb.subarray(3 * h.index, 3 * h.index + 3), // 反射強度の表示でも、元の RGB で判断する
          intensity: entry.values[h.index],
        });
      }
      for (const c of entry.centers) {
        const position = new THREE.Vector3(...c.position).applyMatrix4(entry.group.matrixWorld).toArray();
        centers.push({ ...c, scan, position });
      }
    }
    const { origin, direction } = this.raycaster.ray;
    const ray = { origin: origin.toArray(), direction: direction.toArray() };
    const best = choosePick(ray, hits, centers, {
      pxWorld,
      minWidthM,
      frontBandM: this.pick.bandM,
      colorMode: this.colorMode,
    });
    if (!best) return null;
    const { placement } = this.#entry(best.scan);
    return { scan: best.scan, point: best.position.map((v, i) => v - placement[i]) };
  }

  #entry(name) {
    const entry = this.entries.get(name);
    if (!entry) throw new Error(`知らないスキャン名です:${name}`);
    return entry;
  }

  // 名前のスキャン(いまの置き場所のもの)が画面に収まる位置へ、視点を戻す。
  focus(names) {
    this.orbit = null; // 「見る」で視点を動かしたら、1周の動きを止める
    for (const name of [...this.snaps.keys()]) this.#finishSnap(name);
    this.scene.updateMatrixWorld(true);
    const sphere = new THREE.Sphere();
    const box = new THREE.Box3();
    for (const name of names) box.union(new THREE.Box3().setFromObject(this.#entry(name).points));
    box.getBoundingSphere(sphere);
    this.controls.target.copy(sphere.center);
    const distance = (sphere.radius / Math.sin((this.camera.fov * Math.PI) / 360)) * 1.1;
    this.camera.position.copy(sphere.center).add(new THREE.Vector3(0.4, 0.5, 1).normalize().multiplyScalar(distance));
    this.camera.far = Math.max(200, distance * 10);
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.requestRender();
  }

  // 動かさずに離した(タップ・クリック)ときだけ onTap を呼ぶ。回転や拡大のドラッグは選択にならない。
  #watchTaps() {
    const el = this.renderer.domElement;
    let down = null;
    el.addEventListener('pointerdown', (e) => {
      // 右ボタン(平行移動)や中ボタンで押したときは、選ばない
      const primary = e.isPrimary && (e.pointerType !== 'mouse' || e.button === 0);
      down = primary ? { x: e.clientX, y: e.clientY, t: performance.now() } : null;
    });
    el.addEventListener('pointercancel', () => (down = null));
    el.addEventListener('pointerup', (e) => {
      const start = down;
      down = null;
      if (!start || !this.onTap) return;
      const moved = Math.hypot(e.clientX - start.x, e.clientY - start.y);
      if (moved <= TAP_MAX_MOVE_PX && performance.now() - start.t <= TAP_MAX_MS) {
        this.onTap({ clientX: e.clientX, clientY: e.clientY, pointerType: e.pointerType });
      }
    });
  }

  #resize() {
    const { clientWidth: w, clientHeight: h } = this.container;
    if (w === 0 || h === 0) return;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.requestRender();
  }

  // 表示している、答えのあとに出す点(finale)の中心のまわりを、いまの高さと距離のまま、視点が1周する(durationMs ミリ秒)。
  orbitFinale(durationMs) {
    this.scene.updateMatrixWorld(true);
    const box = new THREE.Box3();
    for (const { group, finale } of this.entries.values()) if (finale && group.visible) box.expandByObject(finale);
    if (box.isEmpty()) return;
    const center = box.getCenter(new THREE.Vector3());
    this.orbit = {
      center,
      offset: this.camera.position.clone().sub(center),
      start: performance.now(),
      duration: durationMs,
    };
    this.controls.target.copy(center);
  }

  #stepOrbit() {
    const { center, offset, start, duration } = this.orbit;
    const t = Math.min((performance.now() - start) / duration, 1);
    const eased = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2; // ゆっくり始まり、ゆっくり止まる
    const angle = eased * Math.PI * 2;
    this.camera.position.copy(center).add(offset.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), angle));
    if (t === 1) this.orbit = null;
    this.requestRender();
  }

  #frame() {
    if (this.orbit) this.#stepOrbit();
    if (this.snaps.size > 0) this.#stepSnaps();
    this.controls.update();
    if (!this.needsRender) return;
    this.needsRender = false;
    this.renderer.render(this.scene, this.camera);
  }
}
