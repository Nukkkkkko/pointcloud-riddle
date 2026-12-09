// 点群の描画(Three.js)。色の切り替え、点サイズ、表示切り替え、中心の点、点の選択、選んだ点の印を扱う。
// 位置合わせのルールは session.js が、点の選び方の規則は pick.js が持ち、ここは描画と当たり判定だけを受け持つ。

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { choosePick } from './pick.js';

const DEFAULT_POINT_SIZE = 0.02;
// 点をクリック・タップで選ぶときの当たり判定の半径(画面上のピクセル)。タッチは指が太いので広げる。
const PICK_RADIUS_PX = { mouse: 10, pen: 14, touch: 28 };
// 一番手前の当たりから、この奥行き(m)の範囲にある中心の点を優先して選ぶ(なければ、範囲内の点のうちポインタにいちばん近いもの)。
// 仮の値(FR9.1 の5 cm)。manifest にはまだ渡す口がない。
const PICK_DEPTH_BAND_M = 0.05;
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

export class PointViewer {
  constructor(container) {
    this.container = container;
    this.entries = new Map(); // name -> { group, points, centers, rgb, intensity }
    this.pickMarkers = [];
    this.needsRender = true;
    this.pointSize = DEFAULT_POINT_SIZE;
    this.centerPointScale = 1; // 中心の点の大きさ(ほかの点の何倍か)。setScans で受け取る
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

  // scans: loader.js の戻り値(scans)。座標は保存されたまま(スキャナ座標)で表示する。
  // centerPointScale: 中心の点の大きさ。点サイズの何倍か(loader.js の戻り値の centerPointScale)。
  setScans(scans, centerPointScale) {
    this.centerPointScale = centerPointScale;
    for (const scan of scans) {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.BufferAttribute(scan.positions, 3));
      const rgb = new Uint8Array(scan.colors);
      const intensity = new Uint8Array(scan.count * 3);
      scan.intensity.forEach((v, i) => intensity.set(intensityColor(v), i * 3));
      geometry.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(rgb), 3, true));
      geometry.computeBoundingSphere();
      const points = new THREE.Points(
        geometry,
        new THREE.PointsMaterial({ size: this.pointSize, vertexColors: true, sizeAttenuation: true }),
      );
      // 中心の点は、スキャンと同じグループに入れる(つないだときに一緒に動く)。色は印の色で、色の切り替えの対象外。
      const centerGeometry = new THREE.BufferGeometry();
      centerGeometry.setAttribute(
        'position',
        new THREE.Float32BufferAttribute(
          scan.centers.flatMap((c) => c.position),
          3,
        ),
      );
      centerGeometry.setAttribute(
        'color',
        new THREE.Uint8BufferAttribute(
          scan.centers.flatMap((c) => c.color),
          3,
          true,
        ),
      );
      const centers = new THREE.Points(
        centerGeometry,
        new THREE.PointsMaterial({
          size: this.pointSize * centerPointScale,
          vertexColors: true,
          sizeAttenuation: true,
        }),
      );
      const group = new THREE.Group();
      group.matrixAutoUpdate = false;
      group.add(points, centers);
      this.scene.add(group);
      this.entries.set(scan.name, { group, points, centers, rgb, intensity });
    }
    this.#frameAll();
    this.setColorMode(this.colorMode);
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

  // transform: { rotation, translation }(スキャナ座標 → 画面の座標)
  setTransform(name, transform) {
    const { group } = this.#entry(name);
    group.matrix.copy(toMatrix4(transform));
    group.matrixWorldNeedsUpdate = true;
    this.requestRender();
  }

  // 選んだ点に番号付きの小さな球を出す。markers: [{ point, number, side: 'base' | 'moving' }]
  setPickMarkers(markers) {
    for (const m of this.pickMarkers) {
      this.scene.remove(m);
      m.traverse((o) => {
        o.geometry?.dispose();
        o.material?.map?.dispose();
        o.material?.dispose();
      });
    }
    this.pickMarkers = markers.map(({ point, number, side }) => {
      const group = new THREE.Group();
      group.position.set(...point);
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

  // 画面上の位置から、スキャン name の点を1つ選び、いま画面に出ている座標 [x, y, z] を返す。当たらなければ null。
  pickPoint(name, clientX, clientY, pointerType = 'mouse') {
    const entry = this.#entry(name);
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndc = new THREE.Vector2(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      -((clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(ndc, this.camera);
    const distance = this.camera.position.distanceTo(this.controls.target);
    const worldPerPixel = (2 * distance * Math.tan((this.camera.fov * Math.PI) / 360)) / rect.height;
    this.raycaster.params.Points.threshold = (PICK_RADIUS_PX[pointerType] ?? PICK_RADIUS_PX.mouse) * worldPerPixel;
    entry.group.updateMatrixWorld(true);
    const best = choosePick(
      this.raycaster.intersectObject(entry.points, false),
      this.raycaster.intersectObject(entry.centers, false),
      PICK_DEPTH_BAND_M,
    );
    if (!best) return null;
    // 当たった頂点そのもの(レイ上の最近点ではなく)の座標を返す。
    const vertex = new THREE.Vector3()
      .fromBufferAttribute(best.object.geometry.getAttribute('position'), best.index)
      .applyMatrix4(entry.group.matrixWorld);
    return [vertex.x, vertex.y, vertex.z];
  }

  #entry(name) {
    const entry = this.entries.get(name);
    if (!entry) throw new Error(`知らないスキャン名です:${name}`);
    return entry;
  }

  #frameAll() {
    const sphere = new THREE.Sphere();
    const box = new THREE.Box3();
    for (const { points } of this.entries.values()) {
      box.union(new THREE.Box3().setFromBufferAttribute(points.geometry.getAttribute('position')));
    }
    box.getBoundingSphere(sphere);
    this.controls.target.copy(sphere.center);
    const distance = (sphere.radius / Math.sin((this.camera.fov * Math.PI) / 360)) * 1.1;
    this.camera.position.copy(sphere.center).add(new THREE.Vector3(0.4, 0.5, 1).normalize().multiplyScalar(distance));
    this.camera.far = Math.max(200, distance * 10);
    this.camera.updateProjectionMatrix();
    this.controls.update();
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
