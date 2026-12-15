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
// manifest の色の印と同じ形(intensity は反射強度の表示で描く値。色の印では、当たりに使わない)。
const center = (color, x, z) => ({ color, intensity: 120, match: 'color', position: [x, 0, z] });
// 画面上の幅が奥行き1 mで 1 cm。奥行き2 mなら 2 cm。
const PX_WORLD = 0.01;
// frontBandM: 面(押した所を覆う点のうちいちばん手前、覆う点がなければレイにいちばん近い点の奥行き)から、印を拾う奥行きの幅。
const pick = (pointHits, centers, minWidthM = 0, frontBandM = 0) =>
  choosePick(RAY, pointHits, centers, { pxWorld: PX_WORLD, minWidthM, frontBandM, colorMode: 'rgb' });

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

// 描かれている点の半径(minWidthM)。押した所を覆っている点は、レイからこの距離までの点。
const DRAWN = 0.01;

test('押した所を覆う点が手前にあって、奥に印があるなら null(隠れた印は選べない)', () => {
  assert.equal(pick([hit(BASE, 1.0, 0.005), hit(RED, 2.0)], [redCenter], DRAWN), null);
  assert.equal(pick([hit(WHITE, 1.0), hit(RED, 2.0)], [redCenter, whiteCenter]), whiteCenter); // 手前が別の印なら、その印
});

test('押した所を覆う点のうち、いちばん手前で面を決める。当たりの並びの順にも、覆う点どうしのレイからの近さにも頼らない', () => {
  const nearBase = hit(BASE, 1.5, 0.002);
  const farRed = hit(RED, 2.0, 0);
  assert.equal(pick([farRed, nearBase], [redCenter], DRAWN), null);
  assert.equal(pick([nearBase, farRed], [redCenter], DRAWN), null);
  const nearRed = hit(RED, 1.5, 0.009); // レイから遠くても、覆っていて手前なら手前
  assert.equal(pick([hit(BASE, 1.6, 0), nearRed], [redCenter], DRAWN), redCenter);
  assert.equal(pick([nearRed, hit(BASE, 1.6, 0)], [redCenter], DRAWN), redCenter);
});

test('当たりの幅の中でも、押した所を覆っていない手前の点(遠くから見た枝や葉の縁など)は、奥の印を隠さない', () => {
  assert.equal(pick([hit(BASE, 1.5, 0.012), hit(RED, 2.0)], [redCenter], DRAWN), redCenter);
  assert.equal(pick([hit(BASE, 1.0, DRAWN), hit(RED, 2.0)], [redCenter], DRAWN, 0.05), null); // ちょうど覆う境目は覆う
});

test('押した所を覆う点がなければ(点のまばらな所)、レイにいちばん近い点の奥行きで面を決める', () => {
  assert.equal(pick([hit(BASE, 2.0, 0.01), hit(RED, 2.04, 0.015)], [redCenter], 0, 0.05), redCenter);
  assert.equal(pick([hit(BASE, 1.0, 0.008), hit(RED, 2.0, 0.015)], [redCenter], 0, 0.05), null); // 近い点が手前なら隠れている
  assert.equal(pick([hit(BASE, 1.9, 0.015), hit(RED, 2.0, 0.005)], [redCenter], 0.001, 0.05), redCenter); // 手前の点でなく、近い点で決める
  assert.equal(pick([hit(BASE, 1.0, 0.015), hit(RED, 2.0, 0.018)], [redCenter], 0, 0.05), redCenter); // 幅の外の点は、レイに近くても面を決めない
});

test('中心の点そのものを押したら当たる。手前に別の色の点が先に当たるなら、そちらを優先する', () => {
  const direct = center(RED, 0.01, 2.0); // 画面上の幅(2 cm)の中
  assert.equal(pick([], [direct]), direct);
  assert.equal(pick([hit(BASE, 1.9)], [direct]), null);
  assert.equal(pick([hit(BASE, 2.1)], [direct]), direct); // 奥の点は、中心の点を隠さない
  assert.equal(pick([], [center(RED, 0.03, 2.0)]), null); // 幅の外
});

test('当たりの幅は、その点の奥行きでの画面上の幅。幅の外の点は数えない', () => {
  // 奥行き 4 m なら 4 cm の幅。レイから 3 cm は幅の中、奥行き 2 m なら 2 cm なので外。
  assert.equal(pick([hit(RED, 4.0, 0.03)], [redCenter]), redCenter);
  assert.equal(pick([hit(RED, 2.0, 0.03)], [redCenter]), null);
  assert.equal(pick([hit(RED, 2.0, 0.02)], [redCenter]), redCenter); // ちょうど幅の端は含む
  assert.equal(pick([hit(BASE, 2.0, 0.03), hit(RED, 2.5, 0.02)], [redCenter]), redCenter); // 幅の外の点は、手前でも面を決めない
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
  const near = { ...redCenter, position: [3, 3.01, 0] }; // レイ(y = x)から 0.01 / √2 ≈ 0.007、奥行きは約 2.8 で幅は約 2.8 cm
  const away = { ...redCenter, position: [3, 3.1, 0] }; // 0.1 / √2 ≈ 0.071 離れている
  const opts = { pxWorld: PX_WORLD, minWidthM: 0, frontBandM: 0, colorMode: 'rgb' };
  assert.equal(choosePick(ray, [], [near], opts), near);
  assert.equal(choosePick(ray, [], [away], opts), null);
});

test('当たりの幅は、点の見えている大きさ(minWidthM)より狭くならない。近づいて画面上の幅が小さくなっても、見えている点を押せる', () => {
  // 奥行き 0.5 m の画面上の幅は 0.5 cm。点は半径 1 cm で描かれているので、レイから 0.8 cm 離れた点も見えている。
  const covered = [hit(RED, 0.5, 0.008)];
  assert.equal(pick(covered, [redCenter], 0.01), redCenter);
  assert.equal(pick(covered, [redCenter]), null); // 最小の幅がなければ、画面上の幅の外
  assert.equal(pick([hit(BASE, 0.5, 0.011), hit(RED, 0.6)], [redCenter], 0.01), redCenter); // 描かれた点の外は、手前でも覆わない
});

test('手前の面の幅(frontBandM)の中に印の色の点があれば、いちばん手前がベース色でも選ぶ。段差や、点のまばらな所でも押せる', () => {
  const band = 0.05;
  assert.equal(pick([hit(BASE, 2.0), hit(RED, 2.04)], [redCenter], 0, band), redCenter);
  assert.equal(pick([hit(BASE, 2.0), hit(RED, 2.05)], [redCenter], 0, band), redCenter); // ちょうど幅の端は含む
  assert.equal(pick([hit(BASE, 2.0), hit(RED, 2.06)], [redCenter], 0, band), null); // 幅より奥は、隠れているとみなす
  const direct = center(RED, 0.01, 1.94);
  assert.equal(pick([hit(BASE, 1.9)], [direct], 0, band), direct); // 中心の点そのものも同じ
});

test('手前の面の幅の中に、印の色が2つあれば、レイにいちばん近い点の色を選ぶ。並びの順に頼らない', () => {
  const band = 0.05;
  const nearWhite = hit(WHITE, 2.03, 0.001);
  const farRed = hit(RED, 2.0, 0.008);
  assert.equal(pick([farRed, nearWhite], [redCenter, whiteCenter], 0, band), whiteCenter);
  assert.equal(pick([nearWhite, farRed], [redCenter, whiteCenter], 0, band), whiteCenter);
});

// 反射強度でだけ見える印(♦)。色はベース色で、match は 'intensity'、反射強度は 250。鼻の点は反射強度 255、色はベース色。
const DIAMOND_INTENSITY = 250;
const NOSE_INTENSITY = 255;
const diamond = { color: BASE, intensity: DIAMOND_INTENSITY, match: 'intensity', position: [0.03, 0, 2.05] };
const intensityHit = (intensity, distance, distanceToRay = 0) => ({ ...hit(BASE, distance, distanceToRay), intensity });
const redHit = (distanceToRay) => ({ ...hit(RED, 2.0, distanceToRay), intensity: 77 });
const pickIn = (colorMode, pointHits, centers) =>
  choosePick(RAY, pointHits, centers, { pxWorld: PX_WORLD, minWidthM: 0, frontBandM: 0.05, colorMode });

test('反射強度の表示では、反射強度の値が同じ点から、反射強度でだけ見える印の中心の点を選べる。鼻の値の点からは選べない(FR13、AC2)', () => {
  assert.equal(pickIn('intensity', [intensityHit(DIAMOND_INTENSITY, 2.0)], [diamond]), diamond);
  assert.equal(pickIn('intensity', [intensityHit(DIAMOND_INTENSITY - 1, 2.0)], [diamond]), null); // 値が違えば当たらない
  assert.equal(pickIn('intensity', [intensityHit(NOSE_INTENSITY, 2.0)], [diamond]), null); // 鼻の点を押しても、♦は選ばれない
});

test('RGBの表示では、反射強度でだけ見える印の中心の点は選べない。点が同じ値でも、中心の点そのものを押しても選べない(FR13)', () => {
  const direct = { ...diamond, position: [0.01, 0, 2.0] };
  assert.equal(pickIn('rgb', [intensityHit(DIAMOND_INTENSITY, 2.0)], [diamond]), null);
  assert.equal(pickIn('rgb', [], [direct]), null);
  assert.equal(pickIn('intensity', [], [direct]), direct); // 反射強度の表示なら、中心の点そのものは当たる
});

test('普通の印は、どちらの表示でも元の色で選べる。反射強度が違う点でも色が合えば選び、ベース色なら選ばない(いまのまま)', () => {
  for (const mode of ['rgb', 'intensity']) {
    assert.equal(pickIn(mode, [redHit(0)], [redCenter, diamond]), redCenter);
    assert.equal(pickIn(mode, [intensityHit(77, 2.0)], [redCenter, diamond]), null);
  }
});

test('反射強度の表示で、反射強度でだけ見える印と普通の印が同じ面にあるときは、レイにいちばん近い点の印を選ぶ', () => {
  const centers = [redCenter, diamond];
  assert.equal(pickIn('intensity', [redHit(0.004), intensityHit(DIAMOND_INTENSITY, 2.0, 0.001)], centers), diamond);
  assert.equal(pickIn('intensity', [redHit(0.001), intensityHit(DIAMOND_INTENSITY, 2.0, 0.004)], centers), redCenter);
});

test('同じ色の印が2つのスキャンにあるときは、押した点と同じスキャンの中心の点を選ぶ(複数のスキャンの点をまとめて当てはめる。FR12.1)', () => {
  const tRed = { ...center(RED, 0.003, 2.0), scan: 'T' };
  const sRed = { ...center(RED, 0.008, 2.0), scan: 'S' };
  const sHit = { ...hit(RED, 2.0, 0.002), scan: 'S' };
  assert.equal(pick([sHit], [tRed, sRed], 0, 0.05), sRed);
  assert.equal(pick([{ ...sHit, scan: 'T' }], [tRed, sRed], 0, 0.05), tRed);
});
