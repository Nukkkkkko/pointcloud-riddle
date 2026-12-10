# 結合の確かめの手順:イテレーション2(段1が遊べる)

テストの決まりは Standard なので、部品の境目をまたぐ確かめを書く。この作業は Unit に分けていないので、Unit をまたぐ確かめはない。境目は、データを作る側(Python の `pcgen`)とビューア(JavaScript)のあいだの約束(`manifest.json` とバイナリ)と、ビューアの中の部品(読み込み → 段の流れ → 位置合わせ → 選び方 → 描画と画面)のつながり。

## 境目と、それを確かめるもの

| 境目 | 確かめるもの | どこで動くか |
|---|---|---|
| 設定 → 書き出し(`config.toml` → `manifest.json`、正解ファイル) | `datagen/tests/test_markers_export.py` の manifest と正解ファイルのテスト、既定の設定の通しのテスト | Python |
| 書き出し → 読み込み(`manifest.json` → `loader.js`) | `tests/viewer/loader.test.js`(manifest の形と誤り。作り物の manifest)と、下の「作ったデータを段の流れに通す」(実際のデータ) | Node |
| 位置合わせの計算(Python と JavaScript の同じ計算) | `tests/fixtures/align-case.json` を、`test_markers_export.py` の照合と `tests/viewer/align.test.js` の両方で読む | Python と Node |
| 読み込み → 段の流れ → 位置合わせ(`loader.js` → `stages.js` → `session.js`) | 下の「作ったデータを段の流れに通す」 | Node |
| 選び方(`pick.js`)→ 描画と画面(`viewer.js`、`main.js`) | 自動の確かめはない。依頼者が実際のブラウザで確かめる(下の「手で確かめること」) | 実際のブラウザ |

## 作ったデータを段の流れに通す

既定の設定で作った `site/data` を、ビューアの `loadScans` で読み、段1の基準(T)と動かす(S)の中心の点の、3つずつの並べ方を全部(24 × 24 = 576 通り)、`StageFlow` に選ばせる。本物の3つを同じ色どうしで組んだときだけつながり、ほかはつながらず、一直線で断られる組み方がないことを確かめる。使い捨ての確かめなので、スクリプトはリポジトリに入れない。下の内容を、リポジトリの外(たとえば `/tmp/integration.mjs`)に保存して走らせる。

```js
// 作ったデータ(site/data)を、ビューアの読み込み(loader.js)と段の流れ(stages.js)に通し、印の選び方を全部試す。
// 使い方:リポジトリのルートで node <このファイル>(先に pcgen で site/data を作る)。
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
const root = process.cwd();
const { loadScans } = await import(pathToFileURL(`${root}/site/js/loader.js`));
const { StageFlow } = await import(pathToFileURL(`${root}/site/js/stages.js`));
const fetchFile = async (url) => {
  const buf = await readFile(`${root}/${url}`);
  return { ok: true, status: 200, json: async () => JSON.parse(buf), arrayBuffer: async () => buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length) };
};
const data = await loadScans('site/data', fetchFile);
const [stage] = data.stages;
const centersOf = (name) => data.scans.find((s) => s.name === name).centers;
const T = centersOf(stage.base), S = centersOf(stage.moving);
const triples = (a) => a.flatMap((x, i) => a.flatMap((y, j) => a.flatMap((z, k) => (i !== j && j !== k && i !== k ? [[x, y, z]] : []))));
const tally = { つながった: 0, つながらなかった: 0, 一直線で断られた: 0 };
const key = (c) => c.color.join(',');
let realOk = 0;
for (const t of triples(T)) for (const s of triples(S)) {
  const flow = new StageFlow(data.scans.map((x) => x.name), data.stages);
  let r;
  let line = false;
  for (let i = 0; i < 3; i++) for (const [scan, c] of [[stage.base, t[i]], [stage.moving, s[i]]]) {
    r = flow.pick(scan, c.position);
    if (/一直線/.test(r.reason ?? '')) line = true;
  }
  if (line) tally.一直線で断られた++;
  else if (r.applied) { tally.つながった++; if (t.every((c, i) => key(c) === key(s[i]))) realOk++; }
  else tally.つながらなかった++;
}
console.log(`段1:${stage.base}→${stage.moving}、中心の点 T ${T.length}・S ${S.length}、組み方 ${triples(T).length * triples(S).length} 通り`);
console.log(tally, `つながったうち、同じ色どうしの組:${realOk}`);
console.log('表示するスキャン(最初):', new StageFlow(data.scans.map((x) => x.name), data.stages).visibleScans());
```

```bash
uv run --project datagen pcgen --config datagen/config.toml --out site/data
uv run --no-project --with nodejs-wheel node /tmp/integration.mjs
```

期待する出力(既定の設定):

```text
段1:Blue→Green、中心の点 T 4・S 4、組み方 576 通り
{ 'つながった': 6, 'つながらなかった': 570, '一直線で断られた': 0 } つながったうち、同じ色どうしの組:6
表示するスキャン(最初): [ 'Green', 'Blue' ]
```

つながった6通りは、本物の3つ(red、yellow、white)を同じ色どうしで組み、選ぶ順だけが違うもの。これは Node で動かした確かめで、ブラウザでの振る舞い(点を押して選べること、画面の文言)の証拠にはならない。

## 手で確かめること(実際のブラウザ)

`build-instructions.md` の「ビューアを開く」で開き、次を見る。この環境にはブラウザがないので、依頼者が手元のブラウザで行う。

1. 最初に、TとSが少し間をあけて横に並び、足元に薄い格子が見える。「表示」の欄はTとSの行だけ。行ごとの「戻す」と、基準・動かすの選択欄がない(FR6、FR7、FR7.2)。
2. 中心の点が、ほかの点より大きく描かれ、点サイズのスライダーに合わせて変わる(FR8)。
3. 色のついた印を押すと、その印の中心の点が選ばれる。ベース色の点では選ばれない(FR9)。
4. 色の違う印どうしを組にして3組選ぶと、「つながりませんでした(ずれ XX.X mm)。点を選び直してください。」と出て、Sは動かない(FR10、FR13)。
5. 同じ色の本物3組を選ぶと、「つながりました(ずれ X.X mm)。」と出て、SがTに重なり、Aが現れる。「全部戻す」で最初に戻る(FR12、FR14)。
6. 開発者ツールのスマホの画面とタッチ操作をまねて、中心の点が選べる(NFR8)。
