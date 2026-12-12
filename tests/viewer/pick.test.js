import test from 'node:test';
import assert from 'node:assert/strict';

import { choosePick } from '../../site/js/pick.js';

const BAND = 0.05;
// レイの当たり。distance はカメラからの奥行き(m)、distanceToRay はレイからの距離(m)。
const hit = (id, distance, distanceToRay) => ({ id, distance, distanceToRay });

test('いちばん手前の当たりから奥行きの幅の中に中心の点があれば、レイに近い点があっても中心の点を選ぶ(FR9)', () => {
  const near = hit('点', 2.0, 0.001);
  const center = hit('中心', 2.03, 0.02);
  assert.equal(choosePick([near], [center], BAND), center);
});

test('奥行きの幅の外の中心の点(手前の面の奥や、さらに奥)は選ばず、幅の端はちょうど含む(FR9.1)', () => {
  const near = hit('点', 2.0, 0.01);
  assert.equal(choosePick([near], [hit('奥', 2.0 + BAND + 0.001, 0.0)], BAND), near);
  const edge = hit('端', 2.0 + BAND, 0.02);
  assert.equal(choosePick([near], [edge], BAND), edge);
});

test('幅の中の中心の点が2つ以上あれば、レイにいちばん近い方を選ぶ(FR9.2)', () => {
  const a = hit('a', 2.0, 0.015);
  const b = hit('b', 2.02, 0.004);
  assert.equal(choosePick([hit('点', 2.0, 0.0)], [a, b], BAND), b);
  assert.equal(choosePick([hit('点', 2.0, 0.0)], [b, a], BAND), b);
});

test('いちばん手前は、点と中心の点の両方の当たりから数える(点だけで数えると、奥の中心の点が選ばれてしまう)(FR9.1)', () => {
  const c1 = hit('手前の中心', 1.0, 0.02);
  const c2 = hit('奥の中心', 1.52, 0.001);
  assert.equal(choosePick([hit('点', 1.5, 0.0)], [c2, c1], BAND), c1);
});

test('中心の点がなければ、いちばん手前から幅の中の点のうち、レイにいちばん近いものを選ぶ(いままでと同じ)(FR9.2)', () => {
  const front = hit('手前', 2.0, 0.01);
  const close = hit('レイに近い', 2.04, 0.002);
  const behind = hit('奥', 2.2, 0.0001);
  assert.equal(choosePick([front, behind, close], [], BAND), close);
});

test('何も当たらなければ null。中心の点だけが当たったときは、その中心の点を選ぶ', () => {
  assert.equal(choosePick([], [], BAND), null);
  const center = hit('中心', 3.0, 0.01);
  assert.equal(choosePick([], [center], BAND), center);
});
