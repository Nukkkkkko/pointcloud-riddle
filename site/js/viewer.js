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

export class PointViewer {
  constructor(container) {
    this.container = container;
    // name -> { group, points, centers, centerSpecs: 当たりの判定用の中心の点、rgb, intensity: 色の切り替え用、placement: 置き場所 [x, y, z] }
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
    this.centerPointScale = centerPointScale;
    this.pick = pick;
    for (const scan of scans) {
      const rgb = new Uint8Array(scan.colors);
      const intensity = new Uint8Array(scan.count * 3);
      scan.intensity.forEach((v, i) => intensity.set(intensityColor(v), i * 3));
      const points = makePoints(scan.positions, new Uint8Array(rgb), this.pointSize);
      // 暫定:反射強度でだけ見える印(match が 'intensity')の中心の点は描かない。ステップ20で、描き分けに置き換える。
      const drawn = scan.centers.filter((c) => c.match !== 'intensity');
      // 中心の点は、スキャンと同じグループに入れる(つないだときに一緒に動く)。色は印の色で、色の切り替えの対象外。
      const centers = makePoints(
        new Float32Array(drawn.flatMap((c) => c.position)),
        new Uint8Array(drawn.flatMap((c) => c.color)),
        this.pointSize * centerPointScale,
      );
      const group = new THREE.Group();
      group.matrixAutoUpdate = false;
      group.add(points, centers);
      this.scene.add(group);
      const centerSpecs = drawn.map((c) => ({ local: new THREE.Vector3(...c.position), color: c.color }));
      this.entries.set(scan.name, { group, points, centers, centerSpecs, rgb, intensity, placement: [0, 0, 0] });
    }
    this.setColorMode(this.colorMode);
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
      const attr = entry.points.geometry.getAttribute('color');
      attr.array.set(mode === 'intensity' ? entry.intensity : entry.rgb);
      attr.needsUpdate = true;
    }
    this.requestRender();
  }

  setPointSize(size) {
    this.pointSize = size;
    for (const { points, centers } of this.entries.values()) {
      points.material.size = size;
      centers.material.size = size * this.centerPointScale;
    }
    this.requestRender();
  }

  // transform: { rotation, translation }(スキャナ座標 → 画面の座標。layout.js の displayTransform)
  // placement: その中の置き場所 [x, y, z]。選ぶ点の座標は、これを引いた、位置合わせ(スキャナ座標)の座標で扱う。
  setTransform(name, transform, placement) {
    const entry = this.#entry(name);
    entry.placement = placement;
    entry.group.matrix.copy(toMatrix4(transform));
    entry.group.matrixWorldNeedsUpdate = true;
    this.requestRender();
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

  // 画面上の位置から、スキャン name の印の中心の点を1つ選び、位置合わせの座標(いまの変換をかけた、置き場所を除く座標)[x, y, z] を返す(pick.js)。
  // 押した所の手前の面に印の色の点がなければ null。
  pickPoint(name, clientX, clientY, pointerType = 'mouse') {
    const entry = this.#entry(name);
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
    entry.group.updateMatrixWorld(true);
    // Points の当たりは円柱なので、スキャンの遠い端での幅で広めに集める。奥行きに応じた幅への絞り込みは pick.js が行う。
    const { center, radius } = entry.points.geometry.boundingSphere;
    const reach = this.camera.position.distanceTo(center.clone().applyMatrix4(entry.group.matrixWorld)) + radius;
    this.raycaster.params.Points.threshold = Math.max(pxWorld * reach, minWidthM);
    const hits = this.raycaster.intersectObject(entry.points, false).map((h) => ({
      distance: h.distance,
      distanceToRay: h.distanceToRay,
      color: entry.rgb.subarray(3 * h.index, 3 * h.index + 3), // 反射強度の表示でも、元の RGB で判断する
    }));
    const centers = entry.centerSpecs.map(({ local, color }) => ({
      position: local.clone().applyMatrix4(entry.group.matrixWorld).toArray(),
      color,
    }));
    const { origin, direction } = this.raycaster.ray;
    const ray = { origin: origin.toArray(), direction: direction.toArray() };
    const best = choosePick(ray, hits, centers, { pxWorld, minWidthM, frontBandM: this.pick.bandM });
    return best ? best.position.map((v, i) => v - entry.placement[i]) : null;
  }

  #entry(name) {
    const entry = this.entries.get(name);
    if (!entry) throw new Error(`知らないスキャン名です:${name}`);
    return entry;
  }

  // 名前のスキャン(いまの置き場所のもの)が画面に収まる位置へ、視点を戻す。
  focus(names) {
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
      down = e.isPrimary ? { x: e.clientX, y: e.clientY, t: performance.now() } : null;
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

  #frame() {
    this.controls.update();
    if (!this.needsRender) return;
    this.needsRender = false;
    this.renderer.render(this.scene, this.camera);
  }
}
