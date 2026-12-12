import test from 'node:test';
import assert from 'node:assert/strict';

import { choosePick } from '../../site/js/pick.js';

// カメラの原点から +z へ向かうレイ。点の当たりは { distance: 奥行き, distanceToRay: レイからの距離, color: 元の RGB }。
const RAY = { origin: [0, 0, 0], direction: [0, 0, 1] };
const RED = [230, 25, 75];
const WHITE = [255, 255, 255];
const BASE = [90, 150, 235];
const hit = (color, distance, distanceToRay = 0) => ({ color, distance, distanceToRay });
// 中心の点。レイからの横のずれ x と奥行き z で置く。
const center = (color, x, z) => ({ color, position: [x, 0, z] });
// 画面上の幅が奥行き1 mで 1 cm。奥行き2 mなら 2 cm。
const PX_WORLD = 0.01;
const pick = (pointHits, centers, minWidthM = 0) =>
  choosePick(RAY, pointHits, centers, { pxWorld: PX_WORLD, minWidthM });

const redCenter = center(RED, 0.03, 2.05); // 中心の点は、塗った点の平均なので、面より少し奥にも入る
const whiteCenter = center(WHITE, -0.1, 2.05);

test('いちばん手前の点が印の色なら、その色の中心の点を選ぶ。中心の点がレイから離れていても、奥の面に入っていても選ぶ', () => {
  assert.equal(pick([hit(RED, 2.0)], [redCenter, whiteCenter]), redCenter);
  assert.equal(pick([hit(WHITE, 2.0, 0.01)], [redCenter, whiteCenter]), whiteCenter);
});

test('いちばん手前の点がベース色(印の色でない)なら、中心の点が近くにあっても null', () => {
  assert.equal(pick([hit(BASE, 2.0)], [redCenter, whiteCenter]), null);
  assert.equal(pick([hit(BASE, 2.0), hit(RED, 2.01)], [redCenter]), null); // 同じ面でも、手前がベース色なら当たらない
});

test('手前に別の点があって、奥に印があるなら null(隠れた印は選べない)', () => {
  assert.equal(pick([hit(BASE, 1.0, 0.005), hit(RED, 2.0)], [redCenter]), null);
  assert.equal(pick([hit(WHITE, 1.0), hit(RED, 2.0)], [redCenter, whiteCenter]), whiteCenter); // 手前が別の印なら、その印
});

test('いちばん手前で決める。当たりの並びの順にも、レイからの近さにも頼らない', () => {
  const nearBase = hit(BASE, 1.5, 0.002);
  const farRed = hit(RED, 2.0, 0);
  assert.equal(pick([farRed, nearBase], [redCenter]), null);
  assert.equal(pick([nearBase, farRed], [redCenter]), null);
  const nearRed = hit(RED, 1.5, 0.009); // レイから遠くても、手前なら手前
  assert.equal(pick([hit(BASE, 1.6, 0), nearRed], [redCenter]), redCenter);
  assert.equal(pick([nearRed, hit(BASE, 1.6, 0)], [redCenter]), redCenter);
});

test('中心の点そのものを押したら当たる。手前に別の色の点が先に当たるなら、そちらを優先する', () => {
  const direct = center(RED, 0.01, 2.0); // 画面上の幅(2 cm)の中
  assert.equal(pick([], [direct]), direct);
  assert.equal(pick([hit(BASE, 1.9)], [direct]), null);
  assert.equal(pick([hit(BASE, 2.1)], [direct]), direct); // 奥の点は、中心の点を隠さない
  assert.equal(pick([], [center(RED, 0.03, 2.0)]), null); // 幅の外
});

test('当たりの幅は、その点の奥行きでの画面上の幅。幅の外の点は「いちばん手前」に数えない', () => {
  // 奥行き 4 m なら 4 cm の幅。レイから 3 cm は幅の中、奥行き 2 m なら 2 cm なので外。
  assert.equal(pick([hit(BASE, 4.0, 0.03), hit(RED, 4.5)], [redCenter]), null);
  assert.equal(pick([hit(BASE, 2.0, 0.03), hit(RED, 4.5)], [redCenter]), redCenter);
  assert.equal(pick([hit(BASE, 2.0, 0.02), hit(RED, 4.5)], [redCenter]), null); // ちょうど幅の端は含む
});

test('色は整数の RGB が全部合ったときだけ同じとみなす。何も当たらなければ null', () => {
  assert.equal(pick([hit([230, 25, 76], 2.0)], [redCenter]), null);
  assert.equal(pick([hit(RED, 2.0)], []), null);
  assert.equal(pick([], []), null);
});

test('カメラの後ろの中心の点は選ばない。点の色は Uint8Array でもよい', () => {
  assert.equal(pick([], [center(RED, 0, -2)]), null);
  assert.equal(pick([hit(new Uint8Array(RED), 2.0)], [redCenter]), redCenter);
});

test('レイが斜めでも、レイからの距離で判定する', () => {
  const s = Math.SQRT1_2;
  const ray = { origin: [1, 1, 0], direction: [s, s, 0] };
  const near = { color: RED, position: [3, 3.01, 0] }; // レイ(y = x)から 0.01 / √2 ≈ 0.007、奥行きは約 2.8 で幅は約 2.8 cm
  const away = { color: RED, position: [3, 3.1, 0] }; // 0.1 / √2 ≈ 0.071 離れている
  assert.equal(choosePick(ray, [], [near], { pxWorld: PX_WORLD, minWidthM: 0 }), near);
  assert.equal(choosePick(ray, [], [away], { pxWorld: PX_WORLD, minWidthM: 0 }), null);
});

test('当たりの幅は、点の見えている大きさ(minWidthM)より狭くならない。近づいて画面上の幅が小さくなっても、見えている点を押せる', () => {
  // 奥行き 0.5 m の画面上の幅は 0.5 cm。点は半径 1 cm で描かれているので、レイから 0.8 cm 離れた点も見えている。
  const covered = [hit(RED, 0.5, 0.008)];
  assert.equal(pick(covered, [redCenter], 0.01), redCenter);
  assert.equal(pick(covered, [redCenter]), null); // 最小の幅がなければ、画面上の幅の外
  assert.equal(pick([hit(BASE, 0.5, 0.011), hit(RED, 0.6)], [redCenter], 0.01), redCenter); // 描かれた点の外は、手前でも覆わない
});
