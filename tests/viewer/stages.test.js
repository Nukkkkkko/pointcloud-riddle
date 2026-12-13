import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { applyTransform, identityTransform } from '../../site/js/align.js';
import { StageFlow, statusText } from '../../site/js/stages.js';
import { assertClose } from './helpers.js';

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
// ずれの共通の正解(tests/fixtures/align-case.json)の1つ目。どの点も50 mm ずれる組。
const FIFTY_MM = JSON.parse(readFileSync(new URL('../fixtures/align-case.json', import.meta.url), 'utf8')).cases[0];

// 動かす側の1組目を x 方向に dx(m)ずらした3点。
const skewed = (dx) => MOVING.map(([x, y, z], i) => [i === 0 ? x + dx : x, y, z]);

// 3組を、基準(Blue)、動かす(Green)、の順に選んで、最後の結果を返す。
function pickThree(flow, moving = MOVING, base = BASE) {
  let last;
  for (const i of [0, 1, 2]) {
    assert.equal(flow.pick('Blue', base[i]).ok, true);
    last = flow.pick('Green', moving[i]);
  }
  return last;
}

const newFlow = (stage = STAGE) => new StageFlow(NAMES, [stage]);

test('最初はTとSだけが表示され、案内は段の hint、次に選ぶのはTの1組目(FR6、FR7.1)', () => {
  const flow = newFlow();
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
  assert.equal(flow.hint(), STAGE.hint);
  assert.deepEqual(flow.nextPick(), { side: 'base', scan: 'Blue', scans: ['Blue'], pair: 1, total: 3 });
  assert.match(flow.guide(), /次に選ぶ点.*Blue.*1\/3/);
});

test('説明文の {base} と {moving} は、段の設定のスキャン名に入れ替わる。知らない名前はそのまま残す(FR7.1)', () => {
  const hint = (text, stage = STAGE) => newFlow({ ...stage, hint: text }).hint();
  assert.equal(
    hint('{base}と{moving}の両方にある印を、{base}、{moving}の順に'),
    'BlueとGreenの両方にある印を、Blue、Greenの順に',
  );
  // 設定の名前を変えれば、説明文の名前も変わる
  assert.equal(hint('{base}→{moving}', { ...STAGE, base: 'Green', moving: 'Blue' }), 'Green→Blue');
  // 知らない名前、組み込みの名前(constructor)、スキャン名そのものは触らない
  assert.equal(hint('{reveal}{constructor}{Blue}{}'), '{reveal}{constructor}{Blue}{}');
});

test('基準と動かすは段の設定の名前に従う(FR7)', () => {
  const flow = newFlow({ ...STAGE, base: 'Red', moving: 'Blue', reveal: ['Green'] });
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Red']);
  assert.equal(flow.nextPick().scan, 'Red');
  assert.equal(flow.pick('Red', BASE[0]).ok, true);
  assert.equal(flow.nextPick().scan, 'Blue');
});

test('reveal が空の段では、全部のスキャンが表示される(FR6)', () => {
  assert.deepEqual(newFlow({ ...STAGE, reveal: [] }).visibleScans(), NAMES);
});

test('つながったら「つながりました(ずれ X.X mm)。」と出て、Sが動いてTに重なり、Aは元の位置で表示に入る(FR12、FR12.1)', () => {
  const flow = newFlow();
  const result = pickThree(flow);
  assert.equal(result.applied, true);
  assert.equal(result.message, 'つながりました(ずれ 0.0 mm)。');
  MOVING.forEach((p, i) => assertClose(assert, applyTransform(flow.session.getTransform('Green'), p), BASE[i], 1e-9));
  assert.deepEqual(flow.session.getTransform('Red'), identityTransform());
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green', 'Red']);
});

test('クリアしたら案内が「段1クリア。続きの段は、まだありません。」になり、そのあと点を押しても選ばれず案内も変わらない(FR12.2)', () => {
  const flow = newFlow();
  pickThree(flow);
  assert.equal(flow.guide(), CLEARED);
  assert.equal(flow.nextPick(), null);

  const transform = flow.session.getTransform('Green');
  assert.equal(flow.pick('Blue', [5, 5, 5]).ok, false);
  assert.equal(flow.session.picks.length, 0);
  assert.deepEqual(flow.session.getTransform('Green'), transform);
  assert.equal(flow.guide(), CLEARED);
});

test('つながらなかったら「つながりませんでした(ずれ XX.X mm)。点を選び直してください。」と出てAは出ず、何度でも選び直せて、つながればクリアになる(FR13)', () => {
  const flow = newFlow();
  for (let i = 0; i < 2; i++) {
    const result = pickThree(flow, FIFTY_MM.moving, FIFTY_MM.base);
    assert.equal(result.applied, false);
    assert.equal(result.message, 'つながりませんでした(ずれ 50.0 mm)。点を選び直してください。');
    assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
  }
  assert.equal(pickThree(flow).applied, true);
  assert.equal(flow.guide(), CLEARED);
});

test('境の値は段の設定から受け取る: ずれ約1.2 mm の組は、境の値が1 mm の段ではつながらず、20 mm の段ではつながる(FR11、FR15)', () => {
  assert.equal(pickThree(newFlow({ ...STAGE, thresholdMm: 1 }), skewed(0.003)).applied, false);
  assert.equal(pickThree(newFlow({ ...STAGE, thresholdMm: 20 }), skewed(0.003)).applied, true);
});

// 状態の行(FR6.1)。点数が違う3つのスキャンで、どれを数えたかが合計から分かるようにする。
const SCANS = [
  { name: 'Blue', count: 1000 },
  { name: 'Green', count: 20000 },
  { name: 'Red', count: 300000 },
];

test('状態の行は、渡した名前のスキャンだけを数える。SCANS にない名前は数えない(FR6.1)', () => {
  assert.equal(statusText(SCANS, ['Blue', 'Green']), '2 つのスキャン、合計 21,000 点');
  assert.equal(statusText(SCANS, NAMES), '3 つのスキャン、合計 321,000 点');
  assert.equal(statusText(SCANS, ['Blue', 'Nobody']), '1 つのスキャン、合計 1,000 点');
});

test('全部戻すと、Sは元の位置に戻り、Aが隠れ、段1の最初に戻る(FR14)', () => {
  const flow = newFlow();
  pickThree(flow);
  flow.resetAll();
  assert.deepEqual(flow.session.getTransform('Green'), identityTransform());
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
  assert.deepEqual(flow.nextPick(), { side: 'base', scan: 'Blue', scans: ['Blue'], pair: 1, total: 3 });
  assert.equal(pickThree(flow).applied, true); // もう一度つなげる
});
