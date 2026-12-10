## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-10T11:08:47Z
**Iteration:** 2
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
| R-08 | Minor | aidlc/spaces/default/intents/261210-iteration3-stage2-3/construction/code-generation/traceability.json > coverage の NFR5 の行 | NFR5(ブラウザでステージ1からステージ3まで通す)の対象は、まだ `images/walk-4-cleared.png` です。この画像は日本語が四角になっていて、画面の文を確かめられる記録は、新しく足した `images/walk-log.md` のほうです。対応表から辿ると、確かめられない画像に行き着きます。 | NFR5 の行の対象を `images/walk-log.md` に替える(段階の終わりに記録を実装に合わせるときでよい)。 | New |

> R-01 Reviewer note: コード(`config.py` 418〜421行)は前のままですが、code-summary.md の「計画からのずれ」に、色の重なりの例外をどの印にも当てはめたこと、FR5.2 は既定の設定とテストで守っていることが書かれました。FR2.2 の文との違いは、承認の場で依頼者が判断できる形になっています。

> R-02 Reviewer note: `datagen/config.toml` 77行の hint は「つなげたい印を{base}と{moving}の順に選んでください。」のままで、walk-log.md でも「GreenとBlueとRedの順に」と出ています。要件 FR14.1 の文どおりなので不具合ではなく、指摘どおりビルドとテストの承認の場で依頼者に確かめてもらう件として残します。

> R-03 Reviewer note: images/walk-log.md に、各場面の画面の文を DOM から読み取った結果が足されました(「ステージ1クリア。」、「ステージ2クリア。続きのステージは、まだありません。」、全部戻すの文など)。「PC推奨」は `site/index.html` に書いてあることで確かめる、と明記されています。

> R-04 Reviewer note: FR6.1 の対象は `datagen/src/pcgen/markers.py` に直りました。FR4、FR13 の本文は upstream_ids に番号がないため行は作れませんが、code-summary.md の「計画からのずれ」に、実装の場所(`export.py`、`markers.py`、`site/js/pick.js`、`tests/viewer/pick.test.js`)が書かれました。センサーも通ります。

> R-05 Reviewer note: code-summary.md の「計画からのずれ」に、#34 と #35(手順7〜11)はテストと実装が同じコミットに入っていて、履歴からはテストを先に書いたかを確かめられないことが書かれました。

> R-06 Reviewer note: code-summary.md に、#34(約700行)と #35(約870行)が400行の目安を超えていることと、その理由(テストと設定が多い)が書かれました。なお、`git diff --shortstat`(aidlc を除く)で測ると #33 は約530行、#37 は約500行ですが、「400行前後」の幅の内と見て、指摘にはしません。

> R-07 Reviewer note: unit-test-instructions.md のコマンドに `test_nose.py`、`test_pairing.py` が入りました。計画の Summary は承認された計画として残し、実際のファイルとテストの数(266件、91件)は code-summary.md に書かれています。手で数えた件数は、走らせた結果と合います。手順書の「この作業で足すテストのファイル」には、この作業で変えていない `test_scanner.py` も入っていますが、走らせて害はないので、指摘にはしません。

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests -q` | PASS: 266 passed in 6.83s | code-summary.md の「データ生成のテストは266件」と合います。 |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS: tests 91, pass 91, fail 0 | code-summary.md の「ビューアのテストは91件」と合います。 |
| `aidlc engine sensor-traceability --stage code-generation --output-path .../traceability.json` | PASS: gaps 0、orphans 0、invalid_targets 0 | 対応表の形は正しい。中身のずれは NFR5 の行の1件だけ(新しい指摘)。 |
| `gh pr list`(参考) | #33〜#37 の CI はすべて SUCCESS | code-summary.md は「#33〜#36 の build は通っています」と書いていますが、いまは #37 も通っています。 |

### Summary

前回の指摘7件のうち6件は記録の書き足しで解消し、残る R-02(ステージ2の説明の文の読みやすさ)は要件どおりの実装で、ビルドとテストの承認の場で確かめる件です。コードは前回から変わっておらず、両方のテストとセンサーが通るので、新しい指摘(NFR5 の対象の画像)は Minor の1件だけです。
