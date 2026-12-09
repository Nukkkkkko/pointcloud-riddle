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

const STAGE = { base: 'A', moving: 'B', reveal: ['C'], threshold_mm: 20, hint: '説明文' };
const CENTER = { position: [1, 2, 3], color: [230, 25, 75] };

// 段1つと中心の点の大きさのある、いまの形の manifest。over で項目を差し替える。
function manifest(over = {}) {
  return {
    scans: [entry('A', 2, [CENTER]), entry('B', 2), entry('C', 2)],
    stages: [STAGE],
    center_point_scale: 2,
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
    ...extra,
  };
}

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
    const files = goodFiles({ 'data/manifest.json': { json: manifest({ scans: [entry(name, 2)] }) } });
    await assert.rejects(loadScans('data', fakeFetch(files)), (e) => {
      assert.ok(e instanceof LoadError);
      assert.equal(e.file, 'manifest.json');
      assert.match(e.message, /データを読み込めませんでした:manifest\.json/);
      assert.match(e.message, /name は英数字/);
      return true;
    });
  }
});

test('英数字・_・-だけの16文字までのスキャン名は読み込める(R-04)', async () => {
  const name = 'Scan_1-a_2-b_3-cd'.slice(0, 16);
  const stages = [{ ...STAGE, base: name }];
  const files = goodFiles({
    'data/manifest.json': { json: manifest({ scans: [entry(name, 2), entry('B', 2), entry('C', 2)], stages }) },
    [`data/scan_${name}.bin`]: { buffer: makeBinary(POSITIONS, COLORS, INTENSITY) },
  });
  const { scans } = await loadScans('data', fakeFetch(files));
  assert.equal(scans[0].name, name);
});

test('manifestの中身が不正なときはmanifest.jsonのエラーになる(R-05)', async () => {
  const cases = [
    { json: manifest({ scans: [] }) },
    { json: manifest({ scans: [{ ...entry('A', 2), offsets: { position: 0, color: 5, intensity: 9 } }] }) },
    { json: manifest({ scans: [{ name: 'A', count: 2 }] }) },
    { badJson: true },
  ];
  for (const manifest of cases) {
    await assert.rejects(loadScans('data', fakeFetch(goodFiles({ 'data/manifest.json': manifest }))), (e) => {
      assert.ok(e instanceof LoadError);
      assert.equal(e.file, 'manifest.json');
      return true;
    });
  }
});

test('段・中心の点の大きさ・スキャンごとの中心の点を読み、段は threshold_mm を thresholdMm にして返す(FR4.2、FR15)', async () => {
  const { scans, stages, centerPointScale } = await loadScans('data', fakeFetch(goodFiles()));
  assert.deepEqual(stages, [{ base: 'A', moving: 'B', reveal: ['C'], thresholdMm: 20, hint: '説明文' }]);
  assert.equal(centerPointScale, 2);
  assert.deepEqual(scans[0].centers, [CENTER]);
  assert.deepEqual(scans[1].centers, []);
});

test('manifestの段が、知らないスキャン名・名前の重なり・境の値0以下・説明が文字列でない、のときはエラーになる(FR15.3)', async () => {
  const bad = [
    [{ ...STAGE, moving: 'Z' }, /stages\[0\]\.moving/],
    [{ ...STAGE, reveal: ['Z'] }, /stages\[0\]\.reveal/],
    [{ ...STAGE, reveal: ['A'] }, /すべて違う/],
    [{ ...STAGE, moving: 'A' }, /すべて違う/],
    [{ ...STAGE, threshold_mm: 0 }, /threshold_mm/],
    [{ ...STAGE, threshold_mm: '20' }, /threshold_mm/],
    [{ ...STAGE, hint: 3 }, /hint/],
  ];
  for (const [stage, pattern] of bad) {
    const files = goodFiles({ 'data/manifest.json': { json: manifest({ stages: [stage] }) } });
    await assert.rejects(loadScans('data', fakeFetch(files)), (e) => {
      assert.ok(e instanceof LoadError);
      assert.equal(e.file, 'manifest.json');
      assert.match(e.message, pattern);
      return true;
    });
  }
});

test('中心の点の色が0〜255の整数でない・位置が3つの数でない、または中心の点の大きさが正の数でないときはエラーになる(R-11)', async () => {
  const bad = [
    [
      { scans: [entry('A', 2, [{ ...CENTER, color: [256, 0, 0] }]), entry('B', 2), entry('C', 2)] },
      /scans\[0\]\.centers\[0\]\.color/,
    ],
    [{ scans: [entry('A', 2, [{ ...CENTER, color: [1.5, 0, 0] }]), entry('B', 2), entry('C', 2)] }, /color/],
    [{ scans: [entry('A', 2, [{ ...CENTER, position: [1, 2] }]), entry('B', 2), entry('C', 2)] }, /position/],
    [{ scans: [entry('A', 2, [{ ...CENTER, position: [1, 2, null] }]), entry('B', 2), entry('C', 2)] }, /position/],
    [{ center_point_scale: 0 }, /center_point_scale/],
  ];
  for (const [over, pattern] of bad) {
    const files = goodFiles({ 'data/manifest.json': { json: manifest(over) } });
    await assert.rejects(loadScans('data', fakeFetch(files)), (e) => {
      assert.ok(e instanceof LoadError);
      assert.equal(e.file, 'manifest.json');
      assert.match(e.message, pattern);
      return true;
    });
  }
});

test('stages・center_point_scale・centers のない古い manifest は、データを作り直す案内つきのエラーになる(FR4.2)', async () => {
  const old = { scans: [{ ...entry('A', 2), centers: undefined }, entry('B', 2), entry('C', 2)] };
  const cases = [
    old,
    manifest({ stages: undefined }),
    manifest({ center_point_scale: undefined }),
    manifest({ stages: [] }),
  ];
  for (const json of cases) {
    await assert.rejects(loadScans('data', fakeFetch(goodFiles({ 'data/manifest.json': { json } }))), (e) => {
      assert.ok(e instanceof LoadError);
      assert.equal(e.file, 'manifest.json');
      assert.match(e.message, /古い形式/);
      return true;
    });
  }
});
