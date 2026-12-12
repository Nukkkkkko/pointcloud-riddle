# 結合の確かめの手順:イテレーション5(ステージ4)

元にしたもの:コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md`。

テストの量は Standard なので、部品の境目をまたぐ確かめを書きます。この作業は Unit に分けていないので、Unit をまたぐ確かめはありません。

## 境目と、それを確かめるもの

| 境目 | 確かめるもの | どこで動くか |
|---|---|---|
| 正規化とハッシュ(Python の `finale.py` と JavaScript の `finale.js`) | 共通の例 `tests/fixtures/answer_vectors.json` を、pytest と node:test の両方で読む | Python と Node |
| 書き出し → 読み込み(`manifest.json` の `finale`、`finale_*.bin`) | `loader.test.js`(作り物の manifest)と、下の「作ったデータを通す」(実際のデータ) | Node |
| 公開するトナカイの点と、正解ファイルの場所のトナカイの点 | 下の「2つのトナカイの点を比べる」。座標と反射強度が同じで、色だけが違うこと | Python |
| 読み込み → ステージの流れ → 判定(`loader.js` → `stages.js` → `finale.js`) | 下の「作ったデータを通す」 | Node |
| 判定 → 画面と描画(`main.js`、`viewer.js`) | ヘッドレスの Chromium で通した記録(`images/walk-log.md`)と、依頼者の手での確かめ | 実際のブラウザ |

使い捨ての確かめなので、スクリプトはリポジトリに入れず、git で無視される `datagen/out/` に置きました。

## 作ったデータを通す(`datagen/out/integration-stage4.mjs`)

既定の設定で作った `site/data` と `datagen/out/ground_truth.json` を使い、次を順に確かめます。

1. ステージ2が済む前は、答えの欄が閉じている。
2. ステージ1とステージ2を、本物の印を同じ印どうしで選んでつなぐと、答えの欄が開き、次に選ぶ点の行が「ステージ2クリア。」になる。
3. 実際の manifest のハッシュで判定する。正解になる表記(「トナカイ」「となかい」「reindeer」「ﾄﾅｶｲ」「ＲＥＩＮＤＥＥＲ」「 ReIndeer 」「　トナカイ　」「となかい\n」「\tREINDEER\r\n」)、間違いになる表記(「シカ」「トナカイ。」「reindeers」「ト ナカイ」)、空になる表記(空、半角の空白、全角の空白)。Web Crypto がないと判定できない。空は Web Crypto がなくても空。
4. 間違いのあとは欄が開いたまま、正解のあとは欄が閉じ、「ステージ2クリア。」が残る。
5. つないだ変換で、A のトナカイの点から、S と T のトナカイの点のうち最も近い点までの距離を測る(A の点の10点に1点)。
6. 全部戻すで答えた状態が消え、つなぎ直すと欄がまた開く。

```bash
uv run --no-project --with nodejs-wheel node datagen/out/integration-stage4.mjs
```

期待する結果は、どの行も `OK` で、5の距離が中央値 10 mm 未満になることです。

## 2つのトナカイの点を比べる(`datagen/out/check_finale_bins.py`)

```bash
uv run --project datagen python datagen/out/check_finale_bins.py site/data datagen/out
```

スキャンごとに、点数が同じ、座標が同じ、反射強度が同じ、全部の点で色が違う(モデルの色とスキャンのベース色)ことを出します。

## ブラウザで通す(`datagen/out/walk_stage4.py`)

ヘッドレスの Chromium(Playwright 1.65.3)で、ステージ1からステージ4までを通します。手順と結果は `images/walk-log.md` にあります。日本語入力の実際の変換は、ヘッドレスでは試せないので、依頼者が手元の Chrome で確かめます(AC7)。
