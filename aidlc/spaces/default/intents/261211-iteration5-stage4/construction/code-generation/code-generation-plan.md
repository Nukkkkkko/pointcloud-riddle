# コード生成の計画:イテレーション5(ステージ4)

## Summary

- Builds: 答えの表記の設定と正規化・ハッシュ、トナカイの点(モデルの色)の公開データへの書き出し、manifest の新しい項目の読み込みと確かめ、ステージ4の流れ(入力欄、判定、全部戻す)、トナカイの点の描画
- Touches: datagen/src/pcgen/(config.py、新しい finale.py、scanner.py、export.py、cli.py)、datagen/config.toml、datagen/trials/it5_reindeer.py、site/js/(新しい finale.js、loader.js、stages.js、viewer.js、main.js)、site/index.html、site/css、datagen/tests/、tests/viewer/、tests/fixtures/
- Tests: データ生成のテスト 約15件(設定の検証、正規化とハッシュ、色と書き出し、答えの言葉が出ないこと)と、ビューアのテスト 約20件(正規化とハッシュ、判定、読み込み、ステージ4の流れ)。どれも失敗するテストを先に書く
- Adds: manifest の項目名 `finale`(中に `scans`、`hashes`、`texts`)と、ファイル名 `finale_<スキャン名>.bin`。要件の FR1.3(答えの分からない名前)を満たす名前として、計画で決める

## 進め方

- 要件:[requirements.md](../../inception/requirements-analysis/requirements.md)。各手順の末尾に、実装する要件の番号を書く。
- テストの決まり(project.md の Testing Posture):自動テストできる部品は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。描画と画面は実装してから、ブラウザで通して確かめる。
- プルリクエストは、要件の分を先に出し、実装は中身のつながりで4つに分ける(どれも単独でテストが通る形。差分は400行前後を目安)。各プルリクエストの前に、3つのレビュー(code-review、ponytail、test-review)を別々のサブエージェントで行い、Major 以上は直してから出す。
- 実装は ponytail の考え方で、足す量を小さくする。仮の値(受け付ける表記、テクスチャのパス、画面の文)は `datagen/config.toml` に持つ。
- コミットは手順ごとに細かく積み、プルリクエストの区切りでテストとリンターを手元で通してからプッシュする。

## 要件のプルリクエスト

- [x] Step 1: `datagen/trials/it5_reindeer.py` の書式を直してコミットし、要件の記録と一緒にプッシュして、`feature/it3-hint-sep` へのプルリクエストを出す。実装はこの上に重ねたブランチで行う。

## プルリクエスト1:答えの設定と正規化(データ生成)

- [x] Step 2: テストの道具を確かめる(`uv run --project datagen pytest`、`node --test`)。Python と JavaScript で共通に使う、正規化とハッシュの例を `tests/fixtures/answer_vectors.json` に書く(「トナカイ」「ﾄﾅｶｲ」「 ReIndeer 」「ＲＥＩＮＤＥＥＲ」「となかい\n」、空白だけ、全角の空白、ひらがなとカタカナが別になる例と、それぞれの正規化のあとの文字と SHA-256)。(NFR3、AC6)
- [x] Step 3: 正規化とハッシュのテストを先に書く(`datagen/tests/test_finale.py`)。例のファイルのとおりになること。除く空白が、半角の空白、タブ、CR、LF だけであること。(FR2.1、FR2.2、AC6)
- [x] Step 4: 新しいファイル `datagen/src/pcgen/finale.py` に、`normalize_answer` と `answer_hash` を書いて Step 3 を通す。(FR2.1、FR2.2)
- [x] Step 5: 設定の検証のテストを先に書く(`datagen/tests/test_mesh_config.py`)。`[finale]` の `answers`(受け付ける表記)、`texture`(モデルの色のテクスチャ)、画面の文(`label`、`button`、`correct`、`wrong`、`unavailable`)を読めること。表記の一覧が空、文字列でない、正規化すると空、正規化すると重なる、のどれかで、項目名を含む `ConfigError` になること。文が空ならエラーになること。テクスチャのファイルがなければエラーになること。(FR2、FR2.3、FR3、FR3.2、NFR1)
- [x] Step 6: `config.py` に `FinaleSpec`(`answers`、`texture_path`、`texts`)を足して Step 5 を通す。`datagen/config.toml` に `[finale]` を書き、ステージ2の `cleared` を「ステージ2クリア。」にする。(FR2、FR3、FR3.1、FR3.2、NFR1)

## プルリクエスト2:トナカイの点の書き出し(データ生成)

- [x] Step 7: モデルの色のテストを先に書く(`datagen/tests/test_scanner.py`)。小さな手組みのモデルとテクスチャで、外した点の色が、当たった面のテクスチャの色になること(ベース色ではないこと)。反射強度と座標は、スキャンの値のままであること。点が0のスキャンでも動くこと。(FR1、FR1.1、FR1.2)
- [x] Step 8: 外した点に、モデルの色を付ける手段を書いて Step 7 を通す。点の共通の座標(ノイズなし)に最も近い面のテクスチャの色を使う(`datagen/trials/it5_reindeer.py` の `model_colors` を移す)。(FR1.1)
- [x] Step 9: 書き出しのテストを先に書く(`datagen/tests/test_markers_export.py`)。出力先に、スキャンごとの `finale_<スキャン名>.bin` と、manifest の `finale`(`scans` に名前、ファイル、点数。`hashes` に表記の SHA-256。`texts` に画面の文)が書かれること。点が0のスキャンは、空のファイルと点数0になること。manifest の文字とファイル名に、「reindeer」と受け付ける表記のどれも入らないこと(大文字小文字を無視して確かめる)。正解ファイルの場所の、いまの `reindeer_<スキャン名>.bin` はそのまま書かれること。(FR1、FR1.3、FR1.4、FR2.2、FR3、NFR2、AC5)
- [x] Step 10: `export.py` と `cli.py` を直して Step 9 を通す。既定の設定で生成するテストに、`finale` の点数(A 8,692、S 6,135、T 2,046)と、ハッシュが3つあることを足す。生成の時間を、直す前と後で1回ずつ測る。(FR1、FR1.4、NFR4)

## プルリクエスト3:答えの判定と読み込み(ビューア)

- [x] Step 11: 正規化と判定のテストを先に書く(`tests/viewer/finale.test.js`)。例のファイル(`tests/fixtures/answer_vectors.json`)のとおりの正規化とハッシュになること。判定が、正解、間違い、空(正規化すると空)、判定できない(Web Crypto がない)を返すこと。空の確かめが、Web Crypto の確かめより先であること。(FR5.1、FR5.3、FR5.4、NFR6、AC2、AC6)
- [x] Step 12: 新しいファイル `site/js/finale.js` に、正規化、ハッシュ(Web Crypto の SHA-256)、判定を書いて Step 11 を通す。Web Crypto は引数で渡せるようにし、テストでは Node の `crypto.subtle` と、ないときを渡す。(FR5.1、NFR6)
- [x] Step 13: 読み込みのテストを先に書き(`tests/viewer/loader.test.js`)、`loader.js` を直す。`finale` がない manifest は古い形式のエラー。`hashes` が64桁の小文字16進でない、`texts` の文が空、`scans` の名前がスキャンにない、点数が0以上の整数でない、ファイルの長さが点数と合わない、のどれかで項目名を含むエラーになること。トナカイの点を、スキャンと同じ形で読むこと。(FR8、AC8)

## プルリクエスト4:ステージ4の流れと画面(ビューア)

- [x] Step 14: ステージ4の流れのテストを先に書く(`tests/viewer/stages.test.js`)。ステージ2が済むまでは答えの欄を出さないこと。済むと答えの欄を出し、次に選ぶ点の行に「ステージ2クリア。」が出ること。正解のあとは答えの欄を隠し、トナカイを出し、「ステージ2クリア。」が残ること。間違いのあとは答えの欄を出したまま、トナカイを出さないこと。全部戻すで、答えた状態を消し、ステージ2の始めに戻ること。もう一度済ませると、答えの欄がまた出ること。(FR3.1、FR4、FR5.2、FR5.3、FR7、AC3、AC4)
- [x] Step 15: `stages.js` の `StageFlow` に、答えの欄を出すか、答えたか、答えの結果を受け取る手段を足して Step 14 を通す。(FR4、FR5.2、FR7)
- [x] Step 16: `site/index.html` と CSS に、答えの欄(ラベル、入力欄、「答える」)を足し、`main.js` でつなぐ。ステージ2が済んだら、説明の文と「1つ取り消す」を隠し、答えの欄を出す。「答える」か Enter で判定し、変換中の Enter(`isComposing`、compositionstart と compositionend の間)では判定しない。結果の文を、結果の文の行と、畳んだときの見出しの行に出す。間違いのときは入力欄の文字を残す。全部戻すで、入力欄の文字も消す。画面の文は manifest の `texts` から出し、HTML と JavaScript に答えの言葉を書かない。(FR3.2、FR4、FR5、FR5.2〜FR5.5、FR7、NFR2、AC7)
- [x] Step 17: `viewer.js` に、トナカイの点を、スキャンごとに、そのスキャンのいまの表示の変換で描く手段を足す。表示の欄の隠すと、表示切替(RGB と反射強度)に従い、印として選べないようにする。状態の行の点の数には足さない。(FR5.5、FR6、FR6.1〜FR6.3)
- [x] Step 18: ブラウザで、ステージ1からステージ4までを通して確かめる(正解、間違い、空、全部戻すのあと、LAN の IP アドレスの http で開いたときの判定できない文)。`site/` を grep して、答えの言葉が入っていないことを確かめる。依頼者に頼む日本語入力の確かめは、ビルドとテストの段階で行う。(NFR2、NFR5、NFR6、AC1、AC5、AC9)

## 要件との対応

| 要件 | 手順 |
|---|---|
| FR1、FR1.1、FR1.2 | 7、8、9、10 |
| FR1.3、FR1.4 | 9、10 |
| FR2、FR2.1、FR2.2、FR2.3 | 2〜6、9 |
| FR3、FR3.1、FR3.2 | 5、6、9、14、16 |
| FR4 | 14、15、16 |
| FR5、FR5.1〜FR5.5 | 11、12、14〜17 |
| FR6、FR6.1〜FR6.3 | 17 |
| FR7 | 14、15、16 |
| FR8 | 13 |
| NFR1 | 5、6 |
| NFR2 | 9、16、18 |
| NFR3 | 全部(テストを先に書く)、2 |
| NFR4 | 10 |
| NFR5 | 18 |
| NFR6 | 11、12、18 |

## Assumptions

- Summary の Adds:manifest の項目名 `finale` とファイル名 `finale_<スキャン名>.bin` は、要件が「答えの分からない名前」とだけ決めているので、計画で決めた名前。
- Step 8:トナカイの点の色は、スキャンの途中で求めず、外した点のノイズのない共通の座標から、最も近い面を引いて求める(試しのスクリプトと同じ)。いまのスキャンの処理を変えずに済むため。
- Step 2:正規化とハッシュの例は、Python と JavaScript のテストが同じファイルを読む。片方だけ直して食い違うことを防ぐため。

## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "project",
  "ordering": "自動テストできる部品(設定の検証、点群の加工と確かめ、書き出しと読み込みの検証、段の流れ、点の選び方、判定の規則など)は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。余裕ができたら、手で確かめている部分の自動テストを広げる。",
  "scope": "bugfix",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "project",
      "text": "- ALWAYS 点群の見た目を依頼者に確かめてもらうときは、決まった視点の画像だけでなく、正解の変換で重ねた点群を3Dの窓で回して見られるようにする。 (learned 2026-12-08)\n\n- Methodology: custom\n\n- Ordering: 自動テストできる部品(設定の検証、点群の加工と確かめ、書き出しと読み込みの検証、段の流れ、点の選び方、判定の規則など)は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。余裕ができたら、手で確かめている部分の自動テストを広げる。\n\n- ALWAYS 依頼者に手での確かめを頼む前に、Claude が実際のブラウザでビューアを開き、その段を最初から最後まで通して確かめる。自動で通せない操作は、画面の画像を撮って確かめる。 (learned 2026-12-10)"
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Include a targeted regression for the bug or vulnerability.",
      "Keep the existing test suite green."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - 自動テストできる部品(設定の検証、点群の加工と確かめ、書き出しと読み込みの検証、段の流れ、点の選び方、判定の規則など)は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。余裕ができたら、手で確かめている部分の自動テストを広げる。",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:5c4d10126c731c5c2b4c2c27e32139123eca3ec34cdbf108f28316519c69aac1",
  "contract_sha256": "sha256:50cce0b4b572509ff3db8e0c076c6921170ea1e53bd65308fbf850e2fc037fd0"
}
```
