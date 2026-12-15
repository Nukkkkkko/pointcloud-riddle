## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-11
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | datagen/src/pcgen/config.py > load_config の印の色の重なりの確かめ(415〜421行) | FR2.2 で同じ色を許すのは「ステージ1の色の丸の本物の組(TとS)」だけですが、実装は「1つの印が複数のスキャンで同じ色」をどの印にも許しています(`m.colors` の中の重なりは調べない)。そのため、ステージ2の♠を `color = [r, g, b]` の1色で A と S に書いても止まらず、FR5.2(同じ本物の印でも A と S で色を変える)は既定の設定の値とテスト(test_markers_export.py 200〜210行)だけで守られています。code-summary.md の「計画からのずれ」にも書かれていません。 | 例外をステージ1の丸に限るか(たとえば shape が circle で、visible_in がステージ1の基準と動かすの組のときだけ許す)、いまの広げ方でよいことを依頼者に確かめて、code-summary.md の「計画からのずれ」に書く。 | Resolved (reviewer) |
| R-02 | Minor | site/js/stages.js > StageFlow.hint と baseNames(全部済んだあとも残す) | `{base}` が「GreenとBlue」になるので、ステージ2の説明は「つなげたい印をGreenとBlueとRedの順に選んでください。」と出ます。3つのスキャンを順に選ぶようにも読めます。ステージ3(何も選べない)でも、この「選んでください」の文が残ります(images/walk-4-cleared.png の説明の行)。要件 FR14.1、FR12.1 の文どおりの実装なので不具合ではありませんが、読者が迷いやすい所です。 | ビルドとテストの承認の場で、依頼者にこの文の読みやすさを確かめてもらう。直す場合は、設定の hint の文を変える(例:「{base}の組」)か、全部済んだあとは説明を消すかを決めて、要件と設定を合わせて直す。 | Unresolved |
| R-03 | Minor | aidlc/spaces/default/intents/261210-iteration3-stage2-3/construction/code-generation/images/walk-*.png | ブラウザで通したときの画面の画像は、日本語がすべて豆腐(□)になっています(ヘッドレスの Chromium に日本語のフォントがない)。「PC推奨」(FR15)、「ステージ1クリア。」(FR12.2)、済んだときの文(FR14.2)が画面に正しく出たことを、この画像からは確かめられません。traceability.json の NFR5 の対象はこの画像です。 | 日本語のフォントを入れたブラウザで撮り直すか、画面の文を DOM から読み取った結果を記録に足す。依頼者に画像を見てもらう前に直しておく。 | Resolved (reviewer) |
| R-04 | Minor | aidlc/spaces/default/intents/261210-iteration3-stage2-3/construction/code-generation/traceability.json > coverage | センサーは通りますが、いくつかの行の中身が実際の実装と合っていません。(1) FR13 の本文(♦ の中心の点を反射強度の値で見分ける、鼻の点では選ばない)を実装している `site/js/pick.js` は、どの行の対象にもなっていません(FR13.1、FR13.2 は viewer.js だけを指しています)。(2) FR4 の本文(中心の点のない星は選べない)の行がありません。(3) FR6.1 の対象は `datagen/config.toml` ですが、A に写ったら止める処理は `markers.py` の `check_visibility` です。 | FR13 の行を足して `site/js/pick.js`(と tests/viewer/pick.test.js)を指す。FR6.1 の対象を `datagen/src/pcgen/markers.py` に直す。FR4 の本文の扱いを FR4.1 の行か新しい行に書く。 | Resolved (reviewer) |
| R-05 | Minor | git の履歴 > プルリクエスト #34、#35 のコミット(dbd171b、86757a5、d4b6db4、da6b8d6、5e86b24) | 計画の手順7〜11は「テストを先に書く」ですが、この5つのコミットでは、テストと実装が同じコミットに入っています。プルリクエスト #33、#36、#37 のように `test:` のコミットが先にある形になっていないので、失敗するテストを先に書いたことを履歴から確かめられません。traceability.json の NFR3 の行(対象 test_pairing.py)も、pairing.py と同じコミット(da6b8d6)でできたファイルを指しています。 | 履歴は書き換えなくてよい。code-summary.md の「計画からのずれ」に、手順7〜11はテストと実装を同じコミットに入れたことを書き、テストを先に書いたかを依頼者が判断できるようにする。 | Resolved (reviewer) |
| R-06 | Minor | aidlc/spaces/default/intents/261210-iteration3-stage2-3/construction/code-generation/code-summary.md > プルリクエスト | 2つ目を分けた理由は「約1,200行」と書いてありますが、分けたあとも、#34 は約700行(649行足して53行消した)、#35 は約870行(684行足して184行消した)あり、「400行前後」の目安を大きく超えています(`git diff --shortstat` で測った値)。そのことがまとめに書かれていません。 | まとめに、分けたあとの各プルリクエストの行数と、目安を超えたまま出す理由(テストの行が多いなど)を書く。 | Resolved (reviewer) |
| R-07 | Minor | aidlc/spaces/default/intents/261210-iteration3-stage2-3/construction/code-generation/unit-test-instructions.md > データ生成(pytest)、code-generation-plan.md > Summary | テストの手順書のコマンドには `test_scanner.py` が入っていて、新しく作った `datagen/tests/test_nose.py` が入っていません(鼻のテストは test_nose.py に移した)。計画の Summary の Touches には `mesh.py`、`pairing.py`、`site/css/style.css` がなく、Tests の「約30件/約25件」は実際に増えた数(データ生成 82件、ビューア 30件)と合いません。 | 手順書のコマンドを、実際のテストのファイル(test_nose.py、test_pairing.py を含む)に直す。計画の Summary を、実際に触ったファイルとテストの数に合わせる。 | Resolved (reviewer) |
| R-08 | Minor | aidlc/spaces/default/intents/261210-iteration3-stage2-3/construction/code-generation/traceability.json > coverage の NFR5 の行 | NFR5(ブラウザでステージ1からステージ3まで通す)の対象は、まだ `images/walk-4-cleared.png` です。この画像は日本語が四角になっていて、画面の文を確かめられる記録は、新しく足した `images/walk-log.md` のほうです。対応表から辿ると、確かめられない画像に行き着きます。 | NFR5 の行の対象を `images/walk-log.md` に替える(段階の終わりに記録を実装に合わせるときでよい)。 | Resolved (reviewer) |
| R-09 | Minor | aidlc/spaces/default/intents/261210-iteration3-stage2-3/construction/code-generation/images/walk-log.md > 表の「RGB の表示で ♦ を押す」の行と冒頭の説明 | ブラウザでの通しは #38 の前のデータで撮ったものだが、そのことは code-summary.md の「テスト」にしか書かれておらず、walk-log.md 自体には書かれていない。#38 のあとは、S の ♥ の場所に RGB で見える青い ♦ の形があり、♦ の場所の S の印は ♠ の形になったので、「RGB の表示で ♦ を押すと当たらない」という行は、今のデータでは、どの ♦ を押したのかが読み分けられない。traceability.json の NFR5 は、この記録を対象に OK になっている | walk-log.md の冒頭に「#38 の前のデータ(2026-12-10)で通した。♦ は場所の名前(A での形)」と1行足す。ビルドとテストの段階で、依頼者に手での確かめを頼む前に、今のデータでステージ1〜3を通し直し、S の3つの印がずらした形(♥、♦、♠)で塗られていること、RGB で S の青い ♦ の形(♥ の場所)が選べること、♦ の場所は反射強度の表示でだけ選べることを、記録に残す | New |

> R-02 Reviewer note: `datagen/config.toml` のステージ2の hint は「つなげたい印を{base}と{moving}の順に選んでください。」のまま、`site/js/stages.js` の `hint()` は `baseNames` を「と」でつなぐので、画面は「GreenとBlueとRedの順に」と読める(walk-log.md の「ステージ2の始め」の行のとおり)。要件どおりなので不具合ではない。予定どおり、ビルドとテストの承認の場で依頼者に読みやすさを確かめてもらう

> R-08 Reviewer note: traceability.json の NFR5 の対象が `images/walk-log.md` に替わった(3c4843c の差分で確かめた)

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests -q` | PASS: 277 passed | code-summary.md の「277件」と合う。#38 で増えたのは11件(test_mesh_config.py に7件、test_markers_export.py に4件)で、これも記述と合う |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS: 91 passed、0 failed | code-summary.md の「91件」と合う。#38 はビューアを変えていない |
| `uv run --project datagen ruff check datagen` と `ruff format --check datagen` | PASS: All checks passed、24 files already formatted | 書式とリンターの指摘なし |
| `gh pr view 38`(CI の状態) | head 3c4843c の build が SUCCESS | 「#33〜#38 の build は通っている」の記述のうち、#38 の分を確かめた |
| 消えた `shape` に頼るコードの検索(`datagen/src`、`site/js`、`tests/viewer`、`datagen/trials`、README) | 正解ファイルの `shape` を読む所はない | 正解ファイルを読むのは `datagen/trials/it1_views.py` だけで、`scans` しか読まない。ビューアの manifest には形が入っていない(NFR2 も崩れていない)。テストの `m.shape` は `MarkerSpec` の既定の形(ステージ1の丸)を見ているだけ |

**確かめたことの補足**

- FR1.3 と実装:`_parse_shapes` が、1つの形なら空の表、表なら `_check_scan_table`(設定にないスキャン名、`visible_in` の抜け)と `_shape`(知らない形、文字列でない値)で確かめ、既定の形を `visible_in[0]` の形にしている。`shape_in` は表にないスキャンで既定の形を返し、`paint_markers` はどのスキャンも `shape_in(scan.name)` で塗るので、写り方の確かめ(T で0点)は、実際に塗る形と同じ形で数えている。計画の手順23〜25とも合う。
- 正解ファイル:`shapes` は `visible_in` のスキャンだけを書き、`shape` は書かない。テスト `test_ground_truth_markers_have_the_shape_of_each_scan_they_show_in` が `shape` のないことを確かめている。
- 既定の設定:`config.toml` の本物の3つの表は、要件 FR5 の表(♠→S で♥、♥→S で♦、♦→S で♠)と合う。S の点数 449、247、215 は、要件 FR5.4、テストの `STAGE_2_COUNTS`、code-summary.md の3か所で同じ値。中心の点は形によらず `spec.center` から作るので、#38 で中心の点の位置もつなぎ方も変わらないという code-summary.md の説明は正しい。
- code-summary.md と traceability.json:#33〜#38 の表、ファイルの一覧、正解ファイルの項目名(`colors`、`size_m`、`shapes`)、テストの件数が、今の実装と合う。FR1.3 の行の対象は `config.py` だけだが、塗り(`markers.py`)と書き出し(`export.py`)の部分は計画の手順25とテストで追えるので、1行1対象の形としては足りる。

### Summary

依頼者の直し(#38)は、要件 FR1.3、計画の手順23〜26、正解ファイルの `shapes` と食い違わず、消えた `shape` に頼るコードもない。テスト(277件と91件)、リンター、CI はどれも通る。残るのは Minor の2つ(R-02 の説明の文の読みやすさと、ブラウザでの通しの記録が #38 の前のデータであること)で、どちらもビルドとテストの段階で扱えるので READY とする。
