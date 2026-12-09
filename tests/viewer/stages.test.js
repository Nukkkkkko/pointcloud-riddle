import test from 'node:test';
import assert from 'node:assert/strict';

import { identityTransform } from '../../site/js/align.js';
import { StageFlow } from '../../site/js/stages.js';

const NAMES = ['Blue', 'Green', 'Red'];
const STAGE = {
  base: 'Blue',
  moving: 'Green',
  reveal: ['Red'],
  thresholdMm: 20,
  hint: '同じ印の中心を3組選んでください',
};
const CLEARED = '段1クリア。続きの段は、まだありません。';

// 基準の3点と、それを (1, 1, 1) だけ動かした動かす側の3点。ぴったり重なるので、ずれは0 mm。
const BASE = [
  [0, 0, 0],
  [0.5, 0, 0],
  [0, 0.5, 0.1],
];
const MOVING = BASE.map(([x, y, z]) => [x + 1, y + 1, z + 1]);

// 3組を、基準、動かす、の順に選んで、最後の結果を返す。skew は動かす側の1組目をずらす量(m)。
function pickThree(flow, skew = 0) {
  let last;
  for (const i of [0, 1, 2]) {
    assert.equal(flow.pick('Blue', BASE[i]).ok, true);
    const [x, y, z] = MOVING[i];
    last = flow.pick('Green', i === 0 ? [x + skew, y, z] : [x, y, z]);
  }
  return last;
}

const newFlow = () => new StageFlow(NAMES, [STAGE]);

test('最初はTとSだけが表示され、案内は段の hint、次に選ぶのはTの1組目(FR6、FR7.1)', () => {
  const flow = newFlow();
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
  assert.equal(flow.hint, STAGE.hint);
  assert.deepEqual(flow.nextPick(), { side: 'base', scan: 'Blue', pair: 1, total: 3 });
  assert.match(flow.guide(), /次に選ぶ点.*Blue.*1\/3/);
  assert.equal(flow.pick('Green', MOVING[0]).ok, false); // まずTの点
});

test('3組選んで、ずれが境の値以内なら「つながりました(ずれ X.X mm)。」と出て、Sが動き、Aが表示に入る(FR12、FR12.1)', () => {
  const flow = newFlow();
  const result = pickThree(flow, 0.003);
  assert.equal(result.applied, true);
  assert.match(result.message, /^つながりました\(ずれ \d+\.\d mm\)。$/);
  assert.notDeepEqual(flow.session.getTransform('Green'), identityTransform());
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green', 'Red']);
});

test('つながったあとの案内は「段1クリア。続きの段は、まだありません。」になる(FR12.2)', () => {
  const flow = newFlow();
  pickThree(flow);
  assert.equal(flow.guide(), CLEARED);
  assert.equal(flow.nextPick(), null);
});

test('ずれが境の値を超えたら、Sは動かず組が消え、「つながりませんでした(ずれ XX.X mm)。点を選び直してください。」と出る(FR13)', () => {
  const flow = newFlow();
  const result = pickThree(flow, 0.2);
  assert.equal(result.applied, false);
  assert.match(result.message, /^つながりませんでした\(ずれ \d+\.\d mm\)。点を選び直してください。$/);
  assert.deepEqual(flow.session.getTransform('Green'), identityTransform());
  assert.equal(flow.session.picks.length, 0);
  assert.deepEqual(flow.nextPick(), { side: 'base', scan: 'Blue', pair: 1, total: 3 });
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
});

test('つながらなくても、何度でも1組目から選び直せて、つながればクリアになる(FR13)', () => {
  const flow = newFlow();
  assert.equal(pickThree(flow, 0.2).applied, false);
  assert.equal(pickThree(flow, 0.2).applied, false);
  assert.equal(pickThree(flow).applied, true);
  assert.equal(flow.guide(), CLEARED);
});

test('クリアしたあとに点を押しても選ばれず、案内も変わらない(FR12.2)', () => {
  const flow = newFlow();
  pickThree(flow);
  const transform = flow.session.getTransform('Green');
  const result = flow.pick('Blue', [5, 5, 5]);
  assert.equal(result.ok, false);
  assert.equal(result.reason, undefined);
  assert.equal(flow.session.picks.length, 0);
  assert.deepEqual(flow.session.getTransform('Green'), transform);
  assert.equal(flow.guide(), CLEARED);
});

test('全部戻すと、Sは元の位置に戻り、Aが隠れ、段1の最初に戻る(FR14)', () => {
  const flow = newFlow();
  pickThree(flow);
  flow.resetAll();
  assert.deepEqual(flow.session.getTransform('Green'), identityTransform());
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
  assert.deepEqual(flow.nextPick(), { side: 'base', scan: 'Blue', pair: 1, total: 3 });
  assert.equal(pickThree(flow).applied, true); // もう一度つなげる
});
