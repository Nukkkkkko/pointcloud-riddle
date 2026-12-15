# 結合の確かめの手順:イテレーション3と4(ステージ2とステージ3)

元にしたもの:コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md`。

テストの量は Standard なので、部品の境目をまたぐ確かめを書きます。この作業は Unit に分けていないので、Unit をまたぐ確かめはありません。

境目は、次の2つです。

- データを作る側(Python の `pcgen`)とビューア(JavaScript)のあいだの約束(`manifest.json` とバイナリ)
- ビューアの中の部品のつながり(読み込み → ステージの流れ → 位置合わせ → 当たり → 描画と画面)

## 境目と、それを確かめるもの

| 境目 | 確かめるもの | どこで動くか |
|---|---|---|
| 設定 → 書き出し(`config.toml` → `manifest.json`、正解ファイル) | `datagen/tests/test_markers_export.py`、`test_pairing.py`、`test_nose.py` と、既定の設定の通しのテスト | Python |
| 書き出し → 読み込み(反射強度の印の値、中心の点、ステージの設定) | `tests/viewer/loader.test.js`(作り物の manifest)と、下の「作ったデータをステージの流れに通す」(実際のデータ) | Node |
| 間違えた組み方の確かめ(Python)と、ビューアの判定(JavaScript) | 下のスクリプト。つながらなかった組のずれの最小が、データ生成のログの「ステージ2:偽の組み方のずれの最小」と同じになること | Python と Node |
| 読み込み → ステージの流れ → 位置合わせ(`loader.js` → `stages.js` → `session.js`) | 下の「作ったデータをステージの流れに通す」 | Node |
| 当たり(`pick.js`)→ 描画と画面(`viewer.js`、`main.js`) | ヘッドレスの Chromium で通した記録(`images/walk-log.md`)と、依頼者の手での確かめ | 実際のブラウザ |

## 作ったデータをステージの流れに通す

既定の設定で作った `site/data` と `datagen/out/ground_truth.json` を使います。

1. ビューアの `loadScans` で読む。
2. ステージ1を、本物の3組(同じ色の丸)でつなぐ。
3. ステージ2の組み方を全部、`StageFlow` に選ばせる。基準の側は S と T の組(中心の点 14)、動かす側は A(中心の点 5)で、3つずつの並べ方を全部組む。
4. 組み方ごとに結果を数え、つながった組がどの印どうしかを、正解ファイルの中心の位置で見分ける。

使い捨ての確かめなので、スクリプトはリポジトリに入れません。下の内容を、git で無視される `datagen/out/integration-stage2.mjs` に保存して走らせます。

```js
// 作ったデータ(site/data)を、ビューアの読み込み(loader.js)と段の流れ(stages.js)に通す。
// ステージ1を本物の組でつないだあと、ステージ2の基準の側(S と T の組)と動かす側(A)の中心の点の、3つずつの並べ方を全部試す。
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
const root = process.cwd();
const { loadScans } = await import(pathToFileURL(`${root}/site/js/loader.js`));
const { StageFlow } = await import(pathToFileURL(`${root}/site/js/stages.js`));
const { applyTransform } = await import(pathToFileURL(`${root}/site/js/align.js`));
const fetchFile = async (url) => {
  const buf = await readFile(`${root}/${url}`);
  return { ok: true, status: 200, json: async () => JSON.parse(buf), arrayBuffer: async () => buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length) };
};
const data = await loadScans('site/data', fetchFile);
const gt = JSON.parse(await readFile(`${root}/datagen/out/ground_truth.json`));
const centersOf = (name) => data.scans.find((s) => s.name === name).centers;
// 中心の点に、正解ファイルの印の名前を付ける(位置がいちばん近い印)。
const nameOf = (scan, c) => {
  let best = null;
  for (const m of gt.markers) {
    const p = m.centers?.[scan];
    if (!p) continue;
    const d = Math.hypot(p[0] - c.position[0], p[1] - c.position[1], p[2] - c.position[2]);
    if (!best || d < best.d) best = { d, name: m.name, dummy: m.dummy };
  }
  return best.d < 1e-3 ? best : { name: '?', dummy: true };
};
const [s1, s2] = data.stages;
const flow = new StageFlow(data.scans.map((x) => x.name), data.stages);

// ステージ1:本物の3つ(dummy でなく、基準と動かすの両方にある印)を、同じ印どうしで選ぶ。
const real1 = gt.markers.filter((m) => !m.dummy && m.centers?.[s1.base] && m.centers?.[s1.moving]);
let r;
for (const m of real1) {
  r = flow.pick(s1.base, m.centers[s1.base]);
  r = flow.pick(s1.moving, m.centers[s1.moving]);
}
console.log(`ステージ1:${real1.map((m) => m.name).join('、')} を選んだ → ${r.message}`);

// ステージ2:基準の側は、ステージ1でつないだ組のスキャン(いまの変換をかけた座標)。
const baseScans = flow.session.baseScans;
const base = baseScans.flatMap((scan) =>
  centersOf(scan).map((c) => ({ scan, point: applyTransform(flow.session.getTransform(scan), c.position), ...nameOf(scan, c) })),
);
const moving = centersOf(s2.moving).map((c) => ({ scan: s2.moving, point: c.position, ...nameOf(s2.moving, c) }));
const triples = (a) => a.flatMap((x, i) => a.flatMap((y, j) => a.flatMap((z, k) => (i !== j && j !== k && i !== k ? [[x, y, z]] : []))));
const tally = { つながった: 0, つながらなかった: 0, 一直線で断られた: 0, 途中で断られた: 0 };
const appliedNames = new Map();
let minRejectedMm = Infinity;
const bt = triples(base);
const mt = triples(moving);
for (const b of bt) for (const m of mt) {
  let res;
  let refused = false;
  let line = false;
  for (let i = 0; i < 3 && !refused; i++) for (const p of [b[i], m[i]]) {
    res = flow.pick(p.scan, p.point);
    if (/一直線/.test(res.reason ?? '')) line = true;
    if (!res.ok && !res.applied && !res.rejected) { refused = true; break; }
  }
  if (line) tally.一直線で断られた++;
  else if (refused) tally.途中で断られた++;
  else if (res.applied) {
    tally.つながった++;
    const key = b.map((x, i) => `${x.scan}:${x.name}↔${m[i].name}`).sort().join(' ');
    appliedNames.set(key, (appliedNames.get(key) ?? 0) + 1);
  } else { tally.つながらなかった++; minRejectedMm = Math.min(minRejectedMm, res.errorMm); }
  flow.resetAll();
}
console.log(`ステージ2:基準の側 ${baseScans.join('と')}(中心の点 ${base.length})→ 動かす ${s2.moving}(${moving.length})、組み方 ${bt.length * mt.length} 通り`);
console.log(tally, `つながらなかった組のずれの最小 ${minRejectedMm.toFixed(1)} mm`);
console.log('つながった組(選ぶ順を除いた組み合わせごとの回数):');
for (const [k, n] of appliedNames) console.log(`  ${k}  ×${n}`);
```

```bash
rm -rf site/data
uv run --project datagen pcgen --config datagen/config.toml --out site/data
uv run --no-project --with nodejs-wheel node datagen/out/integration-stage2.mjs
```

既定の設定での、期待する出力です。

```text
ステージ1:red、yellow、white を選んだ → つながりました(ずれ 0.0 mm)。ステージ1クリア。
ステージ2:基準の側 GreenとBlue(中心の点 14)→ 動かす Red(5)、組み方 131040 通り
{ 'つながった': 6, 'つながらなかった': 115554, '一直線で断られた': 2520, '途中で断られた': 12960 } つながらなかった組のずれの最小 11.9 mm
つながった組(選ぶ順を除いた組み合わせごとの回数):
  Green:diamond↔diamond Green:heart↔heart Green:spade↔spade  ×6
```

出力の読み方は次のとおりです。

- つながった6通りは、本物の3つ(♠、♥、♦ の場所)を同じ場所どうしで組み、選ぶ順だけが違うものです。
- T(Blue)の点を混ぜた組み方と、ダミーを混ぜた組み方は、どれもつながりません。
- 「途中で断られた」は、同じ場所(1 cm 以内)の点を2回選んだ組み方です。たとえば、ステージ1でつないだ S と T の同じ色の丸を続けて選んだ場合です(AC9)。
- つながらなかった組のずれの最小 11.9 mm は、データ生成の確かめ(FR10.3)と同じ値で、境の値 2 mm の5倍以上あります。

これは Node で動かした確かめです。ブラウザでの振る舞い(点を押して選べること、画面の文、反射強度の表示)の証拠にはなりません。それは次の節で確かめます。

## ブラウザで通す

`build-instructions.md` の「ビューアを開く」でビューアを開き、ステージ1からステージ3まで通します。Claude はヘッドレスの Chromium(Playwright)で通し、結果を `images/walk-log.md` に残しました。依頼者は、手元のブラウザで同じことを確かめます。確かめることは `build-and-test-summary.md` の「依頼者の手での確かめ」にあります。
