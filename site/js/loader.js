// manifest.json と各スキャンのバイナリを読み込んで検証する。Three.js に依存しない。
// バイナリ(リトルエンディアン)は 位置 float32 x 3 x N、色 uint8 x 3 x N、反射強度 uint8 x N の順。

export class LoadError extends Error {
  constructor(file, reason) {
    super(`データを読み込めませんでした:${file}(${reason})`);
    this.name = 'LoadError';
    this.file = file;
    this.reason = reason;
  }
}

async function fetchChecked(fetchFn, url, file) {
  let response;
  try {
    response = await fetchFn(url);
  } catch (e) {
    throw new LoadError(file, `取得に失敗しました:${e.message}`);
  }
  if (!response.ok) throw new LoadError(file, `取得に失敗しました:HTTP ${response.status}`);
  return response;
}

// スキャン名は画面の部品名や data-testid に使うため、安全な文字だけに限る。
const SCAN_NAME_PATTERN = /^[A-Za-z0-9_-]{1,16}$/;

function checkEntry(entry, index) {
  const where = `scans[${index}]`;
  if (!entry || typeof entry.name !== 'string' || typeof entry.file !== 'string') {
    throw new LoadError('manifest.json', `${where} に name と file が必要です`);
  }
  if (!SCAN_NAME_PATTERN.test(entry.name)) {
    throw new LoadError(
      'manifest.json',
      `${where}.name は英数字・_・- の1〜16文字にしてください(${JSON.stringify(entry.name)})`,
    );
  }
  if (!Number.isInteger(entry.count) || entry.count < 0) {
    throw new LoadError('manifest.json', `${where}.count が0以上の整数ではありません`);
  }
  const o = entry.offsets;
  const n = entry.count;
  if (!o || o.position !== 0 || o.color !== 12 * n || o.intensity !== 15 * n) {
    throw new LoadError('manifest.json', `${where}.offsets が点数 ${n} と合いません`);
  }
}

// manifest.json を読み、各バイナリを型付き配列にして返す。
// 戻り値: [{ name, count, positions: Float32Array, colors: Uint8Array, intensity: Uint8Array }]
// baseUrl は manifest.json のあるフォルダ(末尾の / は付けても付けなくてもよい)。
export async function loadScans(baseUrl, fetchFn = fetch) {
  const base = baseUrl.replace(/\/$/, '');
  const manifestResponse = await fetchChecked(fetchFn, `${base}/manifest.json`, 'manifest.json');
  let manifest;
  try {
    manifest = await manifestResponse.json();
  } catch (e) {
    throw new LoadError('manifest.json', `JSONとして読めません:${e.message}`);
  }
  if (!manifest || !Array.isArray(manifest.scans) || manifest.scans.length === 0) {
    throw new LoadError('manifest.json', 'scans が空か、ありません');
  }
  manifest.scans.forEach(checkEntry);
  return Promise.all(manifest.scans.map((entry) => loadOne(base, entry, fetchFn)));
}

async function loadOne(base, entry, fetchFn) {
  const response = await fetchChecked(fetchFn, `${base}/${entry.file}`, entry.file);
  const buffer = await response.arrayBuffer();
  const n = entry.count;
  const expected = entry.offsets.intensity + n;
  if (buffer.byteLength !== expected) {
    throw new LoadError(
      entry.file,
      `大きさが合いません(点数 ${n} なら ${expected} バイトのはずが ${buffer.byteLength} バイト)`,
    );
  }
  return {
    name: entry.name,
    count: n,
    positions: new Float32Array(buffer.slice(entry.offsets.position, entry.offsets.color)),
    colors: new Uint8Array(buffer.slice(entry.offsets.color, entry.offsets.intensity)),
    intensity: new Uint8Array(buffer.slice(entry.offsets.intensity, expected)),
  };
}
