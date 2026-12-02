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

function entry(name, n) {
  return { name, file: `scan_${name}.bin`, count: n, offsets: { position: 0, color: 12 * n, intensity: 15 * n } };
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
    'data/manifest.json': { json: { scans: [entry('A', 2)] } },
    'data/scan_A.bin': { buffer: makeBinary(POSITIONS, COLORS, INTENSITY) },
    ...extra,
  };
}

test('manifestとバイナリを読み、位置・色・反射強度の型付き配列を返す', async () => {
  const [scan] = await loadScans('data/', fakeFetch(goodFiles()));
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
    const files = goodFiles({ 'data/manifest.json': { json: { scans: [entry(name, 2)] } } });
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
  const files = {
    'data/manifest.json': { json: { scans: [entry(name, 2)] } },
    [`data/scan_${name}.bin`]: { buffer: makeBinary(POSITIONS, COLORS, INTENSITY) },
  };
  const [scan] = await loadScans('data', fakeFetch(files));
  assert.equal(scan.name, name);
});

test('manifestの中身が不正なときはmanifest.jsonのエラーになる(R-05)', async () => {
  const cases = [
    { json: { scans: [] } },
    { json: { scans: [{ ...entry('A', 2), offsets: { position: 0, color: 5, intensity: 9 } }] } },
    { json: { scans: [{ name: 'A', count: 2 }] } },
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
