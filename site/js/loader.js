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
    // データを作り直すとファイルが変わるので、取っておいた古いファイルを使わず、毎回サーバーに確かめる。
    response = await fetchFn(url, { cache: 'no-cache' });
  } catch (e) {
    throw new LoadError(file, `取得に失敗しました:${e.message}`);
  }
  if (!response.ok) throw new LoadError(file, `取得に失敗しました:HTTP ${response.status}`);
  return response;
}

// スキャン名は画面の部品名や data-testid に使うため、安全な文字だけに限る。
const SCAN_NAME_PATTERN = /^[A-Za-z0-9_-]{1,16}$/;

// スキャンの項目(scans[i]、finale.scans[i])の形を確かめる。centers があるのはスキャンだけ。
function checkEntry(entry, where) {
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
  entry.centers?.forEach((c, j) => {
    const at = `${where}.centers[${j}]`;
    if (!isTriple(c?.position, Number.isFinite)) {
      throw new LoadError('manifest.json', `${at}.position が有限の数3つではありません`);
    }
    if (!isTriple(c.color, isByte)) {
      throw new LoadError('manifest.json', `${at}.color が0〜255の整数3つではありません`);
    }
    if (!isByte(c.intensity)) {
      throw new LoadError('manifest.json', `${at}.intensity が0〜255の整数ではありません`);
    }
    if (!['color', 'intensity'].includes(c.match)) {
      throw new LoadError('manifest.json', `${at}.match が "color" か "intensity" ではありません`);
    }
  });
}

const isTriple = (a, isValid) => Array.isArray(a) && a.length === 3 && a.every((v) => isValid(v));
const isPositive = (v) => typeof v === 'number' && Number.isFinite(v) && v > 0;
const isByte = (v) => Number.isInteger(v) && v >= 0 && v <= 255;
// manifest の最上位にある、正の数の項目。
const SCALAR_KEYS = ['center_point_scale', 'scan_gap_m'];

// 段の名前が scans にあり、base・moving・reveal がすべて違うことなどを確かめる。
function checkStage(stage, index, names) {
  const where = `stages[${index}]`;
  const fail = (reason) => {
    throw new LoadError('manifest.json', `${where}.${reason}`);
  };
  if (!stage || typeof stage.base !== 'string' || typeof stage.moving !== 'string' || !Array.isArray(stage.reveal)) {
    fail('base、moving、reveal が必要です');
  }
  const used = [];
  for (const [key, name] of [
    ['base', stage.base],
    ['moving', stage.moving],
    ...stage.reveal.map((r) => ['reveal', r]),
  ]) {
    if (!names.includes(name)) fail(`${key} が scans にない名前です(${JSON.stringify(name)})`);
    if (used.includes(name))
      fail(`${key}: base、moving、reveal はすべて違うスキャンにしてください(${JSON.stringify(name)} が重なっています)`);
    used.push(name);
  }
  if (!isPositive(stage.threshold_mm)) fail('threshold_mm が正の数ではありません');
  if (typeof stage.hint !== 'string') fail('hint が文字列ではありません');
  if (typeof stage.cleared !== 'string') fail('cleared が文字列ではありません');
  if (typeof stage.intensity_switch !== 'boolean') fail('intensity_switch が true か false ではありません');
  for (const key of ['title', 'notice']) if (typeof stage[key] !== 'string') fail(`${key} が文字列ではありません`);
}

const FINALE_TEXT_KEYS = ['title', 'label', 'button', 'correct', 'wrong', 'unavailable', 'article', 'close', 'badge'];

// finale の scans の名前が scans にあり重ならないこと、hashes が64桁の小文字16進、texts が空でない文字列を確かめる。
function checkFinale(finale, names) {
  const fail = (reason) => {
    throw new LoadError('manifest.json', `finale${reason}`);
  };
  if (!Array.isArray(finale?.scans)) fail('.scans が配列ではありません');
  finale.scans.forEach((entry, i) => {
    checkEntry(entry, `finale.scans[${i}]`);
    if (!names.includes(entry.name)) fail(`.scans[${i}].name が scans にない名前です(${JSON.stringify(entry.name)})`);
    if (finale.scans.findIndex((e) => e.name === entry.name) !== i) {
      fail(`.scans[${i}].name が重なっています(${JSON.stringify(entry.name)})`);
    }
  });
  if (!Array.isArray(finale.hashes) || finale.hashes.length === 0) fail('.hashes が空でない配列ではありません');
  finale.hashes.forEach((h, i) => {
    if (typeof h !== 'string' || !/^[0-9a-f]{64}$/.test(h)) fail(`.hashes[${i}] が64桁の小文字16進ではありません`);
  });
  for (const key of FINALE_TEXT_KEYS) {
    const text = finale.texts?.[key];
    // 空白だけの文は、データ生成(Python)の設定の確かめで断っている。ここでは空の文字列だけを断る(JS と Python の空白の違いを持ち込まない)。
    if (typeof text !== 'string' || text === '') fail(`.texts.${key} が空でない文字列ではありません`);
  }
  if (typeof finale.article_url !== 'string' || !finale.article_url.startsWith('https://')) {
    fail('.article_url が https:// で始まる URL ではありません');
  }
}

// manifest.json を読み、各バイナリを型付き配列にして返す。
// 戻り値: { scans: [{ name, count, positions: Float32Array, colors: Uint8Array, intensity: Uint8Array, centers }],
//           stages: [{ base, moving, reveal, thresholdMm, hint, cleared, intensitySwitch, title, notice }], centerPointScale, scanGapM,
//           grid: { sizeM, stepM, color: [r, g, b] }, pick: { bandM, px: { mouse, pen, touch } },
//           finale: { scans: [{ name, count, positions, colors, intensity }], hashes: [64桁の小文字16進], texts: { title, label, button, correct, wrong, unavailable, article, close, badge }, articleUrl } }
// centers はスキャナ座標の中心の点 [{ position: [x, y, z], color: [r, g, b], intensity, match }]。
// finale は答えたあとに出す点(スキャンごと。centers はない)、答えの表記のハッシュ、答えの欄の画面の文。
// intensity は反射強度の表示で描く値、match は当たりが色で見分けるか('color')、反射強度で見分けるか('intensity')。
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
  const isOld =
    !Array.isArray(manifest.stages) ||
    manifest.stages.length === 0 ||
    SCALAR_KEYS.concat('grid', 'pick').some((key) => manifest[key] === undefined) ||
    manifest.scans.some((s) => !Array.isArray(s?.centers)) ||
    manifest.scans.some((s) => s.centers.some((c) => c?.intensity === undefined || c.match === undefined)) ||
    manifest.stages.some((s) =>
      ['cleared', 'intensity_switch', 'title', 'notice'].some((key) => s?.[key] === undefined),
    ) ||
    manifest.finale === undefined;
  if (isOld) {
    throw new LoadError(
      'manifest.json',
      `古い形式です(stages[].cleared、intensity_switch、title、notice、${SCALAR_KEYS.join('、')}、grid、pick、finale、scans[].centers[].intensity、match が必要です)。データを作り直してください`,
    );
  }
  manifest.scans.forEach((entry, i) => checkEntry(entry, `scans[${i}]`));
  const names = manifest.scans.map((s) => s.name);
  manifest.stages.forEach((stage, i) => checkStage(stage, i, names));
  checkFinale(manifest.finale, names);
  for (const key of SCALAR_KEYS) {
    if (!isPositive(manifest[key])) throw new LoadError('manifest.json', `${key} が正の数ではありません`);
  }
  const { size_m, step_m, color } = manifest.grid ?? {};
  const gridBad = (field, reason) => new LoadError('manifest.json', `grid.${field} が${reason}`);
  if (!isPositive(size_m)) throw gridBad('size_m', '正の数ではありません');
  if (!isPositive(step_m) || step_m > size_m) throw gridBad('step_m', '正の数で size_m 以下の数ではありません');
  if (!isTriple(color, isByte)) throw gridBad('color', '0〜255の整数3つではありません');
  const { band_m, px } = manifest.pick ?? {};
  for (const [field, value] of [['band_m', band_m], ...['mouse', 'pen', 'touch'].map((k) => [`px.${k}`, px?.[k]])]) {
    if (!isPositive(value)) throw new LoadError('manifest.json', `pick.${field} が正の数ではありません`);
  }
  const loadAll = (entries) => Promise.all(entries.map((entry) => loadOne(base, entry, fetchFn)));
  const [scans, finaleScans] = await Promise.all([loadAll(manifest.scans), loadAll(manifest.finale.scans)]);
  const stages = manifest.stages.map(({ threshold_mm, intensity_switch, ...s }) => ({
    ...s,
    thresholdMm: threshold_mm,
    intensitySwitch: intensity_switch,
  }));
  return {
    scans,
    stages,
    centerPointScale: manifest.center_point_scale,
    scanGapM: manifest.scan_gap_m,
    grid: { sizeM: size_m, stepM: step_m, color },
    pick: { bandM: band_m, px },
    finale: {
      scans: finaleScans,
      hashes: manifest.finale.hashes,
      texts: manifest.finale.texts,
      articleUrl: manifest.finale.article_url,
    },
  };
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
    centers: entry.centers,
  };
}
