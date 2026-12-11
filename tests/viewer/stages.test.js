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
  hint: 'つなげたい印を{base}、{moving}の順に選んでください。',
  cleared: 'いちおわり。', // 設定の文を出すことを確かめるため、ふつうの文とは違う文にする(FR14)
  intensitySwitch: false,
};
// ステージ2:基準はステージ1でつないだGreenとBlueの組、動かすのはRed。現れるスキャンはない。
const STAGE2 = {
  base: 'Green',
  moving: 'Red',
  reveal: [],
  thresholdMm: 2,
  hint: 'つなげたい印を{base}、{moving}の順に選んでください。',
  cleared: 'ステージ2クリア。続きのステージは、まだありません。',
  intensitySwitch: true,
};
const STAGE2_HINT = 'つなげたい印をGreen・Blue、Redの順に選んでください。';
const CLEARED = STAGE.cleared;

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
  assert.equal(flow.hint(), 'つなげたい印をBlue、Greenの順に選んでください。');
  assert.deepEqual(flow.nextPick(), { side: 'base', scans: ['Blue'], pair: 1, total: 3 });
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
  assert.deepEqual(flow.nextPick().scans, ['Red']);
  assert.equal(flow.pick('Red', BASE[0]).ok, true);
  assert.deepEqual(flow.nextPick().scans, ['Blue']);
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

test('最後のステージをクリアしたら案内が、そのステージの済んだときの文(設定の cleared)になり、そのあと点を押しても選ばれず案内も変わらない(FR12.2、FR14.2)', () => {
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

test('全部戻すと、Sは元の位置に戻り、Aが隠れ、ステージ1の最初に戻る(FR14)', () => {
  const flow = newFlow();
  pickThree(flow);
  flow.resetAll();
  assert.deepEqual(flow.session.getTransform('Green'), identityTransform());
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
  assert.deepEqual(flow.nextPick(), { side: 'base', scans: ['Blue'], pair: 1, total: 3 });
  assert.equal(pickThree(flow).applied, true); // もう一度つなげる
});

// ---- 2つのステージ(FR12) ----

// ステージ2の動かす側(Red)の3点。基準(BASE)を x 方向に 2 だけ動かしたもの。
const MOVING2 = BASE.map(([x, y, z]) => [x + 2, y, z]);

const twoStageFlow = (stage2 = STAGE2) => new StageFlow(NAMES, [STAGE, stage2]);

// ステージ1をつなぐ。
function clearStage1(flow) {
  const result = pickThree(flow);
  assert.equal(result.applied, true);
  return result;
}

// ステージ2の3組を選んで、最後の結果を返す。基準の点は、GreenとBlueを混ぜて選ぶ(つないだ座標では BASE と同じ場所)。
function pickStage2(flow, moving = MOVING2) {
  let last;
  for (const i of [0, 1, 2]) {
    assert.equal(flow.pick(i === 1 ? 'Green' : 'Blue', BASE[i]).ok, true);
    last = flow.pick('Red', moving[i]);
  }
  return last;
}

test('ステージ1がつながったら、結果の文にステージ1の設定の cleared が付き、Aが現れて、ステージ2(基準はGreenとBlueの組、動かすのはRed)に進む(FR12、FR12.1、FR12.2、FR14.2)', () => {
  const flow = twoStageFlow();
  assert.deepEqual(flow.visibleScans(), ['Blue', 'Green']);
  const result = clearStage1(flow);
  assert.equal(result.message, `つながりました(ずれ 0.0 mm)。${STAGE.cleared}`);
  assert.deepEqual(flow.visibleScans(), NAMES);
  assert.deepEqual(flow.nextPick(), { side: 'base', scans: ['Green', 'Blue'], pair: 1, total: 3 });
  assert.match(flow.guide(), /次に選ぶ点.*GreenとBlue.*1\/3/);
});

test('ステージ2の説明の文の {base} は、組のスキャン名を「・」でつないだものになる。{moving} は動かすスキャン。ステージ3でも変わらない(FR12.1、FR14.1)', () => {
  const flow = twoStageFlow();
  assert.equal(flow.hint(), 'つなげたい印をBlue、Greenの順に選んでください。'); // ステージ1
  clearStage1(flow);
  assert.equal(flow.hint(), STAGE2_HINT);
  pickStage2(flow);
  assert.equal(flow.hint(), STAGE2_HINT); // ステージ3
});

test('表示切替(RGB と反射強度)は、設定で intensitySwitch のステージから出す。ステージ3と、そこからの全部戻すでも出したまま', () => {
  const flow = twoStageFlow();
  assert.equal(flow.intensitySwitch(), false); // ステージ1
  clearStage1(flow);
  assert.equal(flow.intensitySwitch(), true); // ステージ2
  pickStage2(flow);
  assert.equal(flow.intensitySwitch(), true); // ステージ3
  flow.resetAll();
  assert.equal(flow.intensitySwitch(), true); // ステージ2の最初に戻る
});

test('表示切替は、一度出したら、あとのステージの設定が false でも出したまま。どのステージも false なら出さない', () => {
  // ステージ1から出す設定なら、ステージ2の設定が false でも出したまま(反射強度のまま RGB に戻せなくならないように)
  const early = new StageFlow(NAMES, [
    { ...STAGE, intensitySwitch: true },
    { ...STAGE2, intensitySwitch: false },
  ]);
  assert.equal(early.intensitySwitch(), true);
  clearStage1(early);
  assert.equal(early.intensitySwitch(), true);
  const never = twoStageFlow({ ...STAGE2, intensitySwitch: false });
  clearStage1(never);
  pickStage2(never);
  assert.equal(never.intensitySwitch(), false); // ステージ3でも出さない
});

test('ステージ2で、基準の点をGreenとBlueから混ぜて選べて、3組がつながるとクリアになる。Redが動いて基準の点に重なる(FR12、FR12.2)', () => {
  const flow = twoStageFlow();
  clearStage1(flow);
  const result = pickStage2(flow);
  assert.equal(result.applied, true);
  assert.equal(result.message, 'つながりました(ずれ 0.0 mm)。'); // 最後のステージは、済んだときの文を案内に出す
  MOVING2.forEach((p, i) => assertClose(assert, applyTransform(flow.session.getTransform('Red'), p), BASE[i], 1e-9));
  assert.equal(flow.nextPick(), null);
  assert.equal(flow.guide(), STAGE2.cleared);
});

test('ステージ2の基準の点は、GreenとBlueの両方から選べて、選んだスキャンが記録される(FR12.1)', () => {
  const flow = twoStageFlow();
  clearStage1(flow);
  flow.pick('Blue', BASE[0]);
  flow.pick('Red', MOVING2[0]);
  flow.pick('Green', BASE[1]);
  flow.pick('Red', MOVING2[1]);
  assert.deepEqual(
    flow.session.picks.map((p) => p.scan),
    ['Blue', 'Red', 'Green', 'Red'],
  );
});

test('ステージ2をクリアしたあと(ステージ3)は、何も選べず、案内は最後のステージの cleared のまま変わらない(FR12.2、FR14.2)', () => {
  const flow = twoStageFlow({ ...STAGE2, cleared: 'おしまい。' });
  clearStage1(flow);
  pickStage2(flow);
  const transform = flow.session.getTransform('Red');
  assert.equal(flow.pick('Green', [5, 5, 5]).ok, false);
  assert.equal(flow.session.picks.length, 0);
  assert.deepEqual(flow.session.getTransform('Red'), transform);
  assert.equal(flow.guide(), 'おしまい。');
});

test('ステージ2の全部戻すは、選びかけの点を消し、ステージ1のつながりを残す(FR12.3)', () => {
  const flow = twoStageFlow();
  clearStage1(flow);
  const green = flow.session.getTransform('Green');
  flow.pick('Blue', BASE[0]);
  flow.pick('Red', MOVING2[0]);
  assert.equal(flow.session.picks.length, 2);
  flow.resetAll();
  assert.equal(flow.session.picks.length, 0);
  assert.deepEqual(flow.session.getTransform('Green'), green);
  assert.deepEqual(flow.nextPick(), { side: 'base', scans: ['Green', 'Blue'], pair: 1, total: 3 });
  assert.deepEqual(flow.visibleScans(), NAMES);
});

test('ステージ2で1つ取り消しても、ステージ1のつながり(Greenの位置とつないだ数)は変わらない(FR12.3)', () => {
  const flow = twoStageFlow();
  clearStage1(flow);
  const green = flow.session.getTransform('Green');
  flow.pick('Blue', BASE[0]);
  flow.pick('Red', MOVING2[0]);
  assert.equal(flow.session.undo().ok, true);
  assert.equal(flow.session.picks.length, 1);
  assert.deepEqual(flow.session.getTransform('Green'), green);
  assert.equal(flow.session.connections.length, 1);
});

test('ステージ3の全部戻すは、Redだけを元の位置に戻して、ステージ2の最初に戻す。ステージ1のつながりは残る(FR12.3)', () => {
  const flow = twoStageFlow();
  clearStage1(flow);
  const green = flow.session.getTransform('Green');
  pickStage2(flow);
  flow.resetAll();
  assert.deepEqual(flow.session.getTransform('Red'), identityTransform());
  assert.deepEqual(flow.session.getTransform('Green'), green);
  assert.equal(flow.session.connections.length, 1);
  assert.equal(flow.session.thresholdMm, STAGE2.thresholdMm); // ステージ2の境の値のまま
  assert.deepEqual(flow.nextPick(), { side: 'base', scans: ['Green', 'Blue'], pair: 1, total: 3 });
  assert.equal(flow.hint(), STAGE2_HINT);
  assert.equal(pickStage2(flow).applied, true); // もう一度つなげる
});

test('全部戻すを押せるのは、いまのステージで、点を選びかけているか、つないだ分があるとき(ステージ2の最初は押せない)(FR12.3)', () => {
  const flow = twoStageFlow();
  assert.equal(flow.canReset(), false);
  flow.pick('Blue', BASE[0]);
  assert.equal(flow.canReset(), true); // ステージ1の選びかけ
  flow.session.undo();
  clearStage1(flow);
  assert.equal(flow.canReset(), false); // ステージ2の最初。ステージ1のつながりは戻さない
  flow.pick('Blue', BASE[0]);
  assert.equal(flow.canReset(), true); // ステージ2の選びかけ
  flow.session.undo();
  assert.equal(flow.canReset(), false);
  pickStage2(flow);
  assert.equal(flow.canReset(), true); // ステージ3
  flow.resetAll();
  assert.equal(flow.canReset(), false);
});

test('ダミーを混ぜた組(ここでは基準の1組目と2組目を入れ替えた組)はつながらない。選び直せる(FR12、AC1、AC8)', () => {
  const flow = twoStageFlow();
  clearStage1(flow);
  const result = pickStage2(flow, [MOVING2[1], MOVING2[0], MOVING2[2]]);
  assert.equal(result.applied, false);
  assert.equal(result.rejected, true);
  assert.match(result.message, /^つながりませんでした\(ずれ \d+\.\d mm\)。点を選び直してください。$/);
  assert.deepEqual(flow.session.getTransform('Red'), identityTransform());
  assert.equal(flow.nextPick().pair, 1);
  assert.equal(pickStage2(flow).applied, true);
});

test('境の値は、ステージごとの設定から受け取る: ずれ約1.2 mm の組は、ステージ1(20 mm)ではつながり、ステージ2(2 mm)でもつながるが、ステージ2が1 mm ならつながらない(FR9)', () => {
  const skewed2 = MOVING2.map(([x, y, z], i) => [i === 0 ? x + 0.003 : x, y, z]);
  for (const [thresholdMm, applied] of [
    [2, true],
    [1, false],
  ]) {
    const flow = twoStageFlow({ ...STAGE2, thresholdMm });
    assert.equal(pickThree(flow, skewed(0.003)).applied, true); // ステージ1は20 mm
    const result = pickStage2(flow, skewed2);
    assert.ok(result.errorMm > 1 && result.errorMm < 2, `ずれ ${result.errorMm} mm が約1.2 mm`); // この確かめの前提
    assert.equal(result.applied, applied, `境の値 ${thresholdMm} mm`);
  }
});

// ---- 最後の答え(FR3.1、FR4、FR5.2、FR5.3、FR7) ----

// ステージ2まで済ませて、答えの欄が出る状態にする。
function clearAll() {
  const flow = twoStageFlow();
  clearStage1(flow);
  pickStage2(flow);
  return flow;
}

test('答えの欄は、全部のステージが済むまで出ない。ステージ1が済んでも、ステージ2の途中でも出ない(FR4)', () => {
  const flow = twoStageFlow();
  assert.equal(flow.answerOpen(), false);
  clearStage1(flow);
  assert.equal(flow.answerOpen(), false); // ステージ2の最初
  flow.pick('Blue', BASE[0]);
  flow.pick('Red', MOVING2[0]);
  assert.equal(flow.answerOpen(), false); // ステージ2の選びかけ
});

test('つながらなかったステージ2では、答えの欄は出ない(FR4)', () => {
  const flow = twoStageFlow();
  clearStage1(flow);
  assert.equal(pickStage2(flow, [MOVING2[1], MOVING2[0], MOVING2[2]]).applied, false);
  assert.equal(flow.answerOpen(), false);
});

test('ステージ2が済むと答えの欄が出て、案内は設定の cleared のまま。まだ正解していない(FR4、FR3.1)', () => {
  const flow = clearAll();
  assert.equal(flow.answerOpen(), true);
  assert.equal(flow.answered, false);
  assert.equal(flow.guide(), STAGE2.cleared);
});

test('正解のあとは、答えの欄が隠れて正解した状態になり、案内は「ステージ2クリア。」のまま残る(FR5.2、FR3.1)', () => {
  const flow = clearAll();
  flow.answer('correct');
  assert.equal(flow.answered, true);
  assert.equal(flow.answerOpen(), false);
  assert.equal(flow.guide(), STAGE2.cleared);
  assert.equal(flow.nextPick(), null);
});

test('間違い、空、判定できないのあとは、答えの欄を出したまま、正解した状態にならない(FR5.3)', () => {
  const flow = clearAll();
  for (const verdict of ['wrong', 'empty', 'unavailable']) {
    flow.answer(verdict);
    assert.equal(flow.answered, false, verdict);
    assert.equal(flow.answerOpen(), true, verdict);
  }
});

test('ステージ2が済む前の正解は受け取らない(答えの欄が出ていないので、正解した状態にならない)(FR4)', () => {
  const flow = twoStageFlow();
  flow.answer('correct');
  assert.equal(flow.answered, false);
  clearStage1(flow);
  assert.equal(flow.answerOpen(), false);
});

test('全部戻すは、正解した状態を消してステージ2の最初に戻し、答えの欄は隠れる。もう一度済ませると、答えの欄がまた出る(FR7)', () => {
  const flow = clearAll();
  flow.answer('correct');
  flow.resetAll();
  assert.equal(flow.answered, false);
  assert.equal(flow.answerOpen(), false);
  assert.deepEqual(flow.nextPick(), { side: 'base', scans: ['Green', 'Blue'], pair: 1, total: 3 });
  assert.equal(pickStage2(flow).applied, true);
  assert.equal(flow.answerOpen(), true);
  assert.equal(flow.answered, false);
});

test('答える前の全部戻すでも、答えの欄は隠れ、済ませ直すとまた出る(FR7)', () => {
  const flow = clearAll();
  flow.resetAll();
  assert.equal(flow.answerOpen(), false);
  pickStage2(flow);
  assert.equal(flow.answerOpen(), true);
});
