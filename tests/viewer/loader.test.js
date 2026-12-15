import test from 'node:test';
import assert from 'node:assert/strict';

import { LoadError, loadScans } from '../../site/js/loader.js';

// 位置 float32 x 3 x N、色 uint8 x 3 x N、反射強度 uint8 x N のバイナリを作る。
function makeBinary(positions, colors, intensity) {
  const n = intensity.length;
  const buffer = new ArrayBuffer(16 * n);
  new Float32Array(buffer, 0, 3 * n).set(positions);
  new Uint8Array(buffer, 12 * n, 3 * n).set(colors);
  new Uint8Array(buffer, 15 * n, n).set(intensity);
  return buffer;
}

function entry(name, n, centers = []) {
  return {
    name,
    file: `scan_${name}.bin`,
    count: n,
    offsets: { position: 0, color: 12 * n, intensity: 15 * n },
    centers,
  };
}

const STAGE = {
  base: 'A',
  moving: 'B',
  reveal: ['C'],
  threshold_mm: 20,
  hint: '説明文',
  cleared: 'クリア文',
  intensity_switch: true,
  title: '見出し',
  notice: '知らせ',
};
const GRID = { size_m: 6, step_m: 0.5, color: [48, 54, 61] };
const PICK = { band_m: 0.05, px: { mouse: 6, pen: 8, touch: 14 } };
const CENTER = { position: [1, 2, 3], color: [230, 25, 75], intensity: 110, match: 'color' };

// 答えのあとに出す点のスキャン(centers はない)。ファイル名は scan_ ではなく finale_。
function finaleEntry(name, n) {
  return { name, file: `finale_${name}.bin`, count: n, offsets: { position: 0, color: 12 * n, intensity: 15 * n } };
}

const HASH = '0123456789abcdef'.repeat(4);
const TEXT_KEYS = ['title', 'label', 'button', 'correct', 'wrong', 'unavailable', 'article', 'close', 'badge'];
const FINALE = {
  scans: [finaleEntry('A', 1), finaleEntry('B', 0)],
  hashes: [HASH, 'f'.repeat(64)],
  texts: Object.fromEntries(TEXT_KEYS.map((k) => [k, `${k}の文`])),
  article_url: 'https://example.com/article',
};

// 段1つと中心の点の大きさのある、いまの形の manifest。over で項目を差し替える。
function manifest(over = {}) {
  return {
    scans: [entry('A', 2, [CENTER]), entry('B', 2), entry('C', 2)],
    stages: [STAGE],
    center_point_scale: 2,
    scan_gap_m: 0.5,
    grid: GRID,
    pick: PICK,
    finale: FINALE,
    ...over,
  };
}

// fetch の代わり。files は URL から { json } か { buffer } か { status } への対応。
function fakeFetch(files) {
  return async (url) => {
    if (!(url in files)) throw new Error('接続できません');
    const f = files[url];
    return {
      ok: !f.status,
      status: f.status ?? 200,
      json: async () => {
        if (f.badJson) throw new SyntaxError('Unexpected token');
        return f.json;
      },
      arrayBuffer: async () => f.buffer,
    };
  };
}

const POSITIONS = [0, 0, 0, 1, 2, 3];
const COLORS = [10, 20, 30, 40, 50, 60];
const INTENSITY = [7, 200];

function goodFiles(extra = {}) {
  return {
    'data/manifest.json': { json: manifest() },
    'data/scan_A.bin': { buffer: makeBinary(POSITIONS, COLORS, INTENSITY) },
    'data/scan_B.bin': { buffer: makeBinary(POSITIONS, COLORS, INTENSITY) },
    'data/scan_C.bin': { buffer: makeBinary(POSITIONS, COLORS, INTENSITY) },
    'data/finale_A.bin': { buffer: makeBinary([4, 5, 6], [70, 80, 90], [33]) },
    'data/finale_B.bin': { buffer: makeBinary([], [], []) },
    ...extra,
  };
}

const BAD_JSON = Symbol('JSONとして読めない manifest');

// json の manifest(BAD_JSON なら壊れたJSON)で、manifest.json のエラーになり、メッセージが pattern に合うことを確かめる。
function rejectsManifest(json, pattern) {
  const file = json === BAD_JSON ? { badJson: true } : { json };
  return assert.rejects(loadScans('data', fakeFetch(goodFiles({ 'data/manifest.json': file }))), (e) => {
    assert.ok(e instanceof LoadError);
    assert.equal(e.file, 'manifest.json');
    assert.match(e.message, pattern);
    return true;
  });
}

// A に中心の点 c を1つ持たせた scans(manifest の over に使う)。
const withCenter = (c) => ({ scans: [entry('A', 2, [c]), entry('B', 2), entry('C', 2)] });

test('manifestとバイナリを読み、位置・色・反射強度の型付き配列を返す', async () => {
  const { scans } = await loadScans('data/', fakeFetch(goodFiles()));
  const scan = scans[0];
  assert.equal(scan.name, 'A');
  assert.equal(scan.count, 2);
  assert.deepEqual([...scan.positions], POSITIONS);
  assert.deepEqual([...scan.colors], COLORS);
  assert.deepEqual([...scan.intensity], INTENSITY);
  assert.ok(scan.positions instanceof Float32Array && scan.colors instanceof Uint8Array);
});

test('データを作り直したあとも古いファイルを使わないよう、どのファイルもサーバーに確かめてから読む', async () => {
  const seen = [];
  const files = fakeFetch(goodFiles());
  await loadScans('data', (url, init) => {
    seen.push([url, init?.cache]);
    return files(url);
  });
  assert.ok(seen.length > 1);
  assert.deepEqual(
    seen.filter(([, cache]) => cache !== 'no-cache'),
    [],
  );
});

test('manifestと大きさが合わないバイナリはエラーになり、ファイル名が入る(R-05)', async () => {
  const files = goodFiles({ 'data/scan_A.bin': { buffer: new ArrayBuffer(31) } });
  await assert.rejects(loadScans('data', fakeFetch(files)), (e) => {
    assert.ok(e instanceof LoadError);
    assert.equal(e.file, 'scan_A.bin');
    assert.match(e.message, /データを読み込めませんでした:scan_A\.bin/);
    assert.match(e.message, /大きさが合いません/);
    return true;
  });
});

test('取得に失敗したファイル(HTTPエラー・接続失敗)はファイル名つきのエラーになる(R-05)', async () => {
  await assert.rejects(
    loadScans('data', fakeFetch(goodFiles({ 'data/scan_A.bin': { status: 404 } }))),
    /scan_A\.bin.*HTTP 404/,
  );
  const files = goodFiles();
  delete files['data/scan_A.bin'];
  await assert.rejects(loadScans('data', fakeFetch(files)), /scan_A\.bin.*接続できません/);
  await assert.rejects(loadScans('data', fakeFetch({})), /manifest\.json/);
});

test('スキャン名が英数字・_・-の1〜16文字でないmanifestは、manifest.jsonと理由つきのエラーになる(R-04)', async () => {
  const badNames = ['<img src=x onerror=alert(1)>', '', 'A B', 'あ', 'a'.repeat(17), 'A"B'];
  for (const name of badNames) {
    await rejectsManifest(
      manifest({ scans: [entry(name, 2)] }),
      /データを読み込めませんでした:manifest\.json.*name は英数字/,
    );
  }
});

test('英数字・_・-だけの16文字までのスキャン名は読み込める(R-04)', async () => {
  const name = 'Scan_1-a_2-b_3-cd'.slice(0, 16);
  const stages = [{ ...STAGE, base: name }];
  const files = goodFiles({
    'data/manifest.json': {
      json: manifest({
        scans: [entry(name, 2), entry('B', 2), entry('C', 2)],
        stages,
        finale: { ...FINALE, scans: [finaleEntry('B', 0)] },
      }),
    },
    [`data/scan_${name}.bin`]: { buffer: makeBinary(POSITIONS, COLORS, INTENSITY) },
  });
  const { scans } = await loadScans('data', fakeFetch(files));
  assert.equal(scans[0].name, name);
});

test('manifestの中身が不正なときはmanifest.jsonのエラーになる(R-05)', async () => {
  // 段が参照する B・C のスキャンは残し、狙った1つだけを壊す(centers は付けて、古い形式の判定を通す)。
  const rest = [entry('B', 2), entry('C', 2)];
  const cases = [
    [manifest({ scans: [] }), /scans が空/],
    [manifest({ scans: [{ ...entry('A', 2), offsets: { position: 0, color: 5, intensity: 9 } }, ...rest] }), /offsets/],
    [manifest({ scans: [{ name: 'A', count: 2, centers: [] }, ...rest] }), /name と file が必要/],
    [manifest({ scans: [{ ...entry('A', 2), count: -1 }, ...rest] }), /count が0以上の整数/],
    [BAD_JSON, /JSONとして読めません/],
  ];
  for (const [json, pattern] of cases) await rejectsManifest(json, pattern);
});

test('段・中心の点の大きさ・スキャンごとの中心の点を読み、段は threshold_mm を thresholdMm、intensity_switch を intensitySwitch にして返す(FR4.2、FR15)', async () => {
  const { scans, stages, centerPointScale, scanGapM, grid, pick } = await loadScans('data', fakeFetch(goodFiles()));
  assert.deepEqual(stages, [
    {
      base: 'A',
      moving: 'B',
      reveal: ['C'],
      thresholdMm: 20,
      hint: '説明文',
      cleared: 'クリア文',
      intensitySwitch: true,
      title: '見出し',
      notice: '知らせ',
    },
  ]);
  // false もそのまま渡す(段ごとに値を読んでいる)
  const offManifest = { json: manifest({ stages: [{ ...STAGE, intensity_switch: false }] }) };
  const off = await loadScans('data', fakeFetch(goodFiles({ 'data/manifest.json': offManifest })));
  assert.equal(off.stages[0].intensitySwitch, false);
  // 見出しと知らせの文は空でもよい(既定の設定のステージ1は知らせの文がない)
  const emptyManifest = { json: manifest({ stages: [{ ...STAGE, title: '', notice: '' }] }) };
  const empty = await loadScans('data', fakeFetch(goodFiles({ 'data/manifest.json': emptyManifest })));
  assert.deepEqual([empty.stages[0].title, empty.stages[0].notice], ['', '']);
  assert.equal(centerPointScale, 2);
  assert.equal(scanGapM, 0.5);
  assert.deepEqual(grid, { sizeM: 6, stepM: 0.5, color: [48, 54, 61] });
  assert.deepEqual(pick, { bandM: 0.05, px: { mouse: 6, pen: 8, touch: 14 } });
  assert.deepEqual(scans[0].centers, [CENTER]);
  assert.deepEqual(scans[1].centers, []);
});

test('manifestの段が、知らないスキャン名・名前の重なり・形の誤り・境の値が正の数でない・説明が文字列でない、のときはエラーになる(FR15.3)', async () => {
  const bad = [
    [{ ...STAGE, base: 'Z' }, /stages\[0\]\.base/],
    [{ ...STAGE, moving: 'Z' }, /stages\[0\]\.moving/],
    [{ ...STAGE, reveal: ['Z'] }, /stages\[0\]\.reveal/],
    [{ ...STAGE, reveal: ['A'] }, /すべて違う/],
    [{ ...STAGE, moving: 'A' }, /すべて違う/],
    [{ ...STAGE, reveal: 'C' }, /必要です/],
    [{ ...STAGE, threshold_mm: 0 }, /threshold_mm/],
    [{ ...STAGE, threshold_mm: -5 }, /threshold_mm/],
    [{ ...STAGE, threshold_mm: '20' }, /threshold_mm/],
    [{ ...STAGE, hint: 3 }, /hint/],
    [{ ...STAGE, cleared: 3 }, /cleared/],
    [{ ...STAGE, intensity_switch: 'yes' }, /intensity_switch/],
    [{ ...STAGE, intensity_switch: 1 }, /intensity_switch/],
    [{ ...STAGE, intensity_switch: null }, /intensity_switch/], // undefined ではないので古い形式でなく、形の誤りで止まる
    [{ ...STAGE, title: 3 }, /stages\[0\]\.title/],
    [{ ...STAGE, notice: 3 }, /stages\[0\]\.notice/],
  ];
  for (const [stage, pattern] of bad) await rejectsManifest(manifest({ stages: [stage] }), pattern);
});

test('2つ目の段の誤りは、エラー文の stages の番号で分かる(FR15.3)', async () => {
  await rejectsManifest(manifest({ stages: [STAGE, { ...STAGE, moving: 'Z' }] }), /stages\[1\]\.moving/);
});

test('中心の点の色・位置・中心の点の大きさが正しくないときはエラーになる(R-11)', async () => {
  const bad = [
    [withCenter({ ...CENTER, color: [256, 0, 0] }), /scans\[0\]\.centers\[0\]\.color/],
    [withCenter({ ...CENTER, color: [-1, 0, 0] }), /color/],
    [withCenter({ ...CENTER, color: [1.5, 0, 0] }), /color/],
    [withCenter({ ...CENTER, color: [1, 2] }), /color/],
    [withCenter({ ...CENTER, position: [1, 2] }), /position/],
    [withCenter({ ...CENTER, position: [1, 2, null] }), /position/],
    [withCenter({ ...CENTER, intensity: 256 }), /scans\[0\]\.centers\[0\]\.intensity/],
    [withCenter({ ...CENTER, intensity: '110' }), /intensity/],
    [withCenter({ ...CENTER, match: 'shape' }), /scans\[0\]\.centers\[0\]\.match/],
    [{ center_point_scale: 0 }, /center_point_scale/],
    [{ center_point_scale: -1 }, /center_point_scale/],
    [{ scan_gap_m: 0 }, /scan_gap_m/],
    [{ scan_gap_m: -0.5 }, /scan_gap_m/],
    [{ scan_gap_m: '0.5' }, /scan_gap_m/],
    [{ grid: { ...GRID, size_m: 0 } }, /grid\.size_m/],
    [{ grid: { ...GRID, step_m: -0.5 } }, /grid\.step_m/],
    [{ grid: { ...GRID, step_m: 7 } }, /grid\.step_m/],
    [{ grid: { ...GRID, color: [0, 256, 0] } }, /grid\.color/],
    [{ grid: { ...GRID, color: [0, 1] } }, /grid\.color/],
    [{ pick: { ...PICK, band_m: 0 } }, /pick\.band_m/],
    [{ pick: { ...PICK, band_m: '0.05' } }, /pick\.band_m/],
    [{ pick: { ...PICK, px: { ...PICK.px, touch: -1 } } }, /pick\.px\.touch/],
    [{ pick: { ...PICK, px: { ...PICK.px, pen: 0 } } }, /pick\.px\.pen/],
    [{ pick: null }, /pick\.band_m/],
    [{ pick: { band_m: 0.05 } }, /pick\.px\.mouse/],
  ];
  for (const [over, pattern] of bad) await rejectsManifest(manifest(over), pattern);
});

test('反射強度でだけ見える印(match が intensity)の中心の点は、反射強度と match がそのまま読める(FR3.2)', async () => {
  const diamond = { position: [0, 0, 1], color: [90, 150, 235], intensity: 250, match: 'intensity' };
  const files = goodFiles({ 'data/manifest.json': { json: manifest(withCenter(diamond)) } });
  const { scans } = await loadScans('data', fakeFetch(files));
  assert.deepEqual(scans[0].centers, [diamond]);
});

test('中心の点の反射強度は、0 と 255 も読める(境目)', async () => {
  for (const intensity of [0, 255]) {
    const files = goodFiles({ 'data/manifest.json': { json: manifest(withCenter({ ...CENTER, intensity })) } });
    const { scans } = await loadScans('data', fakeFetch(files));
    assert.equal(scans[0].centers[0].intensity, intensity);
  }
});

test('格子の刻みが一辺ちょうど(step_m == size_m)でも読める。データを作る側(Python)の確かめと同じ境目', async () => {
  const json = manifest({ grid: { ...GRID, step_m: GRID.size_m } });
  const { grid } = await loadScans('data', fakeFetch(goodFiles({ 'data/manifest.json': { json } })));
  assert.deepEqual(grid, { sizeM: 6, stepM: 6, color: [48, 54, 61] });
});

test('2つ目のスキャンの中心の点の誤りは、エラー文の scans と centers の番号で分かる(R-11)', async () => {
  const scans = [entry('A', 2, [CENTER]), entry('B', 2, [CENTER, { ...CENTER, color: [0, 0, -1] }]), entry('C', 2)];
  await rejectsManifest(manifest({ scans }), /scans\[1\]\.centers\[1\]\.color/);
});

test('stages・center_point_scale・centers のどれかがない古い manifest は、データを作り直す案内つきのエラーになる(FR4.2)', async () => {
  const noCenters = [{ ...entry('A', 2), centers: undefined }, entry('B', 2), entry('C', 2)];
  const cases = [
    { scans: noCenters },
    manifest({ scans: noCenters }),
    manifest({ stages: undefined }),
    manifest({ center_point_scale: undefined }),
    manifest({ scan_gap_m: undefined }),
    manifest({ grid: undefined }),
    manifest({ pick: undefined }),
    manifest({ stages: [] }),
    // イテレーション2のデータ:中心の点に intensity、match がなく、段に cleared がない
    manifest(withCenter({ ...CENTER, intensity: undefined })),
    manifest(withCenter({ ...CENTER, match: undefined })),
    manifest({ stages: [{ ...STAGE, cleared: undefined }] }),
    // イテレーション3の途中のデータ:段に intensity_switch がない
    manifest({ stages: [{ ...STAGE, intensity_switch: undefined }] }),
    // イテレーション5の途中までのデータ:finale がない、段に title と notice がない
    manifest({ stages: [{ ...STAGE, title: undefined }] }),
    manifest({ stages: [{ ...STAGE, notice: undefined }] }),
    manifest({ finale: undefined }),
  ];
  for (const json of cases) await rejectsManifest(json, /古い形式.*finale/);
});

test('finale を読み、トナカイの点を、スキャンと同じ形(名前、点数、位置、色、反射強度)で返す。点が0のスキャンも読める(FR8)', async () => {
  const { finale } = await loadScans('data', fakeFetch(goodFiles()));
  assert.deepEqual(finale.hashes, FINALE.hashes);
  assert.deepEqual(finale.texts, FINALE.texts);
  assert.equal(finale.articleUrl, FINALE.article_url);
  assert.deepEqual(
    finale.scans.map(({ name, count }) => [name, count]),
    [
      ['A', 1],
      ['B', 0],
    ],
  );
  const [a, b] = finale.scans;
  assert.deepEqual([...a.positions], [4, 5, 6]);
  assert.deepEqual([...a.colors], [70, 80, 90]);
  assert.deepEqual([...a.intensity], [33]);
  assert.ok(a.positions instanceof Float32Array && a.colors instanceof Uint8Array);
  assert.equal(b.positions.length, 0);
  assert.equal(a.centers, undefined); // 印の中心はスキャンだけが持つ
});

test('finale の項目の形が正しくないときは、項目名を含むエラーになる(FR8、AC8)', async () => {
  const f = (over) => manifest({ finale: { ...FINALE, ...over } });
  // 点数や offsets の確かめはスキャンと共通(checkEntry)なので、finale の場所がエラーに入ることを1件で確かめる。
  // 画面の文は、どのキーが抜けても断る。
  const bad = [
    [manifest({ finale: null }), /finale\.scans/],
    [f({ hashes: [] }), /finale\.hashes/],
    [f({ hashes: HASH }), /finale\.hashes/],
    [f({ hashes: [HASH, 'F'.repeat(64)] }), /finale\.hashes\[1\]/],
    [f({ hashes: [HASH.slice(1)] }), /finale\.hashes\[0\]/],
    [f({ hashes: [7] }), /finale\.hashes\[0\]/],
    ...Object.keys(FINALE.texts).map((key) => [
      f({ texts: { ...FINALE.texts, [key]: undefined } }),
      new RegExp(`finale\\.texts\\.${key}`),
    ]),
    [f({ texts: { ...FINALE.texts, wrong: '' } }), /finale\.texts\.wrong/],
    [f({ texts: null }), /finale\.texts/],
    [f({ article_url: undefined }), /finale\.article_url/],
    [f({ article_url: 'http://example.com/' }), /finale\.article_url/],
    [f({ article_url: 'javascript:alert(1)' }), /finale\.article_url/],
    [f({ scans: 'A' }), /finale\.scans/],
    [f({ scans: [finaleEntry('Z', 1)] }), /finale\.scans\[0\]\.name.*scans にない/],
    [f({ scans: [finaleEntry('A', 1), finaleEntry('A', 1)] }), /finale\.scans\[1\]\.name.*重なって/],
    [f({ scans: [{ ...finaleEntry('A', 2), count: 1 }] }), /finale\.scans\[0\]\.offsets/],
  ];
  for (const [json, pattern] of bad) await rejectsManifest(json, pattern);
});
