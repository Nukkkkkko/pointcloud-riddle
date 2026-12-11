# テストの結果:イテレーション3と4(ステージ2とステージ3)

走らせた日は 2026-12-11 です。手順は `build-instructions.md` と `integration-test-instructions.md` にあります。もとにしたのは、コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md` です。

走らせたブランチは次の2つです。

- **ビルド、テスト、結合の確かめ、ブラウザの通し**:`feature/it3-suit-shift`(PR #38 の先頭。コミット 3c4843c)
- **ステージ2の説明の文の直し**:`feature/it3-hint-sep`(PR #39)。直したあとに、テスト、検査、ブラウザの通しを、もう一度走らせた。

## ビルド

| コマンド | 結果 |
|---|---|
| `uv sync --project datagen --locked` | 成功。67 個の依存を解決し、66 個を確かめた |
| `uv run --no-project --with nodejs-wheel npm ci` | 成功。found 0 vulnerabilities |
| `rm -rf site/data` と `uv run --project datagen pcgen --config datagen/config.toml --out site/data` | 成功(終了コード0)。点数、塗った点、鼻の点、偽の組み方のずれの最小は、`build-instructions.md` の「ビルドが正しくできたことの確かめ方」の値と同じ |
| 別々のフォルダに2回作って比べる(`cmp`) | `manifest.json`、`scan_*.bin` 3つ、`ground_truth.json`、`reindeer_*.bin` 3つ、`reindeer_manifest.json` の9ファイルとも、バイト単位で一致した。`site/data` のファイルとも一致した |
| `manifest.json` の中の「dummy、real、本物、ダミー、shape、heart、spade、diamond、star、nose、鼻」(大文字小文字を問わない) | 0 件 |
| データ生成の時間(同じ環境で1回ずつ) | イテレーション2の先頭(0aa95f8)は 2.30 秒、今は 2.11 秒 |

## テストと検査

| コマンド | 結果 |
|---|---|
| `uv run --project datagen pytest datagen/tests` | 277 passed(失敗0、飛ばし0) |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | tests 91、pass 91、fail 0、skipped 0(Node で動く。ブラウザではない)。説明の文を直したあとも 91 件とも通った |
| `uv run --project datagen ruff check datagen` | All checks passed! |
| `uv run --project datagen ruff format --check datagen` | 24 files already formatted |
| `uv run --no-project --with nodejs-wheel npm run lint` | 指摘なし(終了コード0) |
| `uv run --no-project --with nodejs-wheel npm run format:check` | All matched files use Prettier code style! |

失敗したテストはありません。行カバレッジは測っていません(下限の決まりがないため。下の「カバレッジ」)。

テストの数は次のとおりです。

- ビューア:align 9、layout 7、loader 15、pick 19、session 20、stages 21
- データ生成:test_markers_export 68、test_mesh_config 153、test_nose 17、test_pairing 17、test_scanner 22(パラメータ違いを含む)

## 結合の確かめ

`integration-test-instructions.md` の「作ったデータをステージの流れに通す」を、既定の設定で作った `site/data` で走らせました(Node)。

```text
ステージ1:red、yellow、white を選んだ → つながりました(ずれ 0.0 mm)。ステージ1クリア。
ステージ2:基準の側 GreenとBlue(中心の点 14)→ 動かす Red(5)、組み方 131040 通り
{ 'つながった': 6, 'つながらなかった': 115554, '一直線で断られた': 2520, '途中で断られた': 12960 } つながらなかった組のずれの最小 11.9 mm
つながった組(選ぶ順を除いた組み合わせごとの回数):
  Green:diamond↔diamond Green:heart↔heart Green:spade↔spade  ×6
```

- つながるのは、本物の3つを同じ場所どうしで組んだ組み方(選ぶ順の違いで6通り)だけでした。
- つながらなかった組のずれの最小 11.9 mm は、データ生成の確かめ(FR10.3)と同じ値です。

## ブラウザで通した結果

ヘッドレスの Chromium(Playwright 1.65.3。描画は SwiftShader)で、正解の中心の点を画面の上で押し、ステージ1からステージ3まで通しました。画面の文と結果は `images/walk-log.md` にあり、ページのエラーとコンソールのエラーはありませんでした。

- RGB の表示では、♦ の場所(S では ♠ の形)は選べませんでした。
- RGB の表示で、♥ の場所(S では青い ♦ の形)は選べました。
- 反射強度の表示に替えると、3組目がつながりました。
- 3つともつながったあとは、A が S と T の組に重なりました。
- 「全部戻す」で、ステージ1のつながりを残したまま、ステージ2の始めに戻りました。
- 説明の文を直したあとにもう一度通し、「つなげたい印をGreen・BlueとRedの順に選んでください。」と出ることを確かめました。

撮った画像は次の4つです。

- `closeup-sheet.png`、`closeup-S-pair.png`:ステージ2の本物の3つを寄って撮ったもの。S の形をずらしたことを確かめる。
- `walk-3-stage2-intensity.png`:♦ と鼻が光る反射強度の表示。
- `stage3-sheet.png`:A の撮影位置から見た星。3つとも表示、A だけ、S だけの3通り。

## 依頼者の手での確かめ(実際のブラウザ)

依頼者が手元のブラウザで、次を確かめました(2026-12-11)。

1. S のずらした形が読める。♠ の場所の ♥(紫)と ♥ の場所の ♦(青)は RGB で選べる。♦ の場所の ♠ は、反射強度の表示のときだけ見えて選べる。
2. 反射強度の表示で、♦ と鼻がいちばん明るい色で光る。
3. 本物の3組でつながり、ダミーや T の印を混ぜた組はつながらない。
4. ステージ3で、星が影の中に見える。
5. 正解の変換で重ねた点群を、3D の窓(`datagen/trials/it1_view3d.py`)で回して見る。
6. A の置き場所のすき間、注意のあとに「ステージ1クリア。」が消えること、題の横の「PC推奨」。

答えは次の3つでした。

- 確かめた結果は「問題なし」。
- ステージ2の説明の文は「Green・BlueとRedの順」にする。基準の組のスキャン名を「・」でつなぐよう直した(コミット 5b5a2af。PR #39)。直したあと、Claude がブラウザで通し直した。
- 公開ページを置き換えたあとの、実機での確かめ(AC6)は「あとで確かめる」。`docs/progress.md` のイテレーション6のタスクに回した。

## カバレッジ

行カバレッジの下限はありません。Testing Contract の `scope_floor` は「狙った回帰のテストを足す」と「いまのテストを保つ」だけです。この作業は Unit に分けていないので、Unit ごとの目安もありません。

狙った回帰のテストは、次の2つです。

- 依頼者の直し(S で形をずらす)の分:データ生成のテスト 11 件
- 説明の文の分:`stages.test.js` の説明の文のテスト

## Target Verification Matrix

表は `build-and-test-summary.md` にあります。最終の判定は、次のとおりです。

- **Met**:AC6 と、計画に CI Pipeline がない分を除く全部
- **N/A**:計画に CI Pipeline がない分
- **Unverified**:AC6(依頼者が、イテレーション6で確かめると決めた分)
