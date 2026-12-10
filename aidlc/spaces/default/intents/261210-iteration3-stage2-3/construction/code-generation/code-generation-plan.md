# コード生成の計画:イテレーション3と4(ステージ2とステージ3)

## Summary

- Builds: スートなどの形の印、スキャンごとの色、反射強度だけの印、鼻、偽の組み方の確かめ、ステージ2の流れと選び方(SとTの組から選ぶ、反射強度で♦を選ぶ)
- Touches: datagen/src/pcgen/(config.py、markers.py、scanner.py、cli.py、export.py)、datagen/config.toml、site/js/(pick.js、session.js、stages.js、layout.js、viewer.js、loader.js、main.js)、site/index.html、datagen/tests/、tests/viewer/
- Tests: データ生成のテスト 約30件(設定の検証、塗り方、鼻、確かめ、書き出し)と、ビューアのテスト 約25件(当たり、操作ルール、ステージの流れ、置き場所、読み込み)。どれも失敗するテストを先に書く

## 進め方

- 要件:[requirements.md](../../inception/requirements-analysis/requirements.md)。各手順の末尾に、実装する要件の番号を書く。
- テストの決まり(project.md の Testing Posture):自動テストできる部品は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。描画と画面は実装してから、ブラウザで通して確かめる。
- プルリクエストは、中身のつながりで4つに分け、どれも単独でテストが通る形にする(差分は400行前後を目安)。各プルリクエストの前に、3つのレビュー(code-review、ponytail、test-review)を別々のサブエージェントで行い、Major 以上は直してから出す。
- 実装は ponytail の考え方で、足す量を小さくする。仮の値(場所、色、大きさ、反射強度の値、文)は `datagen/config.toml` に持つ。
- コミットは手順ごとに細かく積み、プルリクエストの区切りでテストとリンターを手元で通してからプッシュする。

## プルリクエスト1:印の形と色(データ生成)

- [x] Step 1: 設定の検証のテストを先に書く(`datagen/tests/test_mesh_config.py`)。形(circle、spade、heart、diamond、club、square、triangle、star)、丸以外の大きさ `size_m`、スキャンごとの色(`color` に、スキャン名ごとの色の表を書ける)、反射強度だけの印(`intensity`。この印には `color` を書かない)、中心の点の有無(`center_point`、省くと true)、色の重なりの確かめ(どのスキャンのどの印とも、ベース色とも重ならない。ステージ1の丸の、TとSで同じ色はそのまま)、知らない形や正でない大きさのエラー。(FR1、FR1.1、FR1.2、FR2、FR2.1、FR2.2、FR3、FR4)
- [x] Step 2: `config.py` の `MarkerSpec` と `_parse_marker` を直して、Step 1 を通す。`MarkerSpec` に足す項目:`size_m`(丸は半径×2として持つ)、`colors`(スキャン名 → 色。1色のときは visible_in の全部に同じ色)、`intensity`(反射強度だけの印の値。普通の印は None)、`center_point`(bool)。(FR1〜FR4)
- [x] Step 3: 塗り方のテストを先に書く(`datagen/tests/test_markers_export.py`)。形ごとに、形の内側だけが塗られること(♠、♥、♦、♣、四角、三角、星の代表の点)、スキャンごとの色で塗ること、反射強度だけの印は色を変えず反射強度だけを変えること、中心の点のない印は中心の点を返さないこと。(FR1.1、FR2、FR3.1、FR4)
- [x] Step 4: `markers.py` を直して Step 3 を通す。形の式は `datagen/trials/it3_marks.py`、`it3_layout.py` のものを移す(形ごとに、差し渡しを1とした座標で内側かを返す関数の表)。(FR1.1、FR2、FR3.1、FR4)
- [x] Step 5: 書き出しのテストを先に書き、`export.py` を直す。manifest の中心の点に `intensity`(反射強度の表示で描く値)と `match`(`"color"` か `"intensity"`。当たりがどちらで見分けるか)を足し、色はスキャンごとの色にする。正解ファイルの印に、形、大きさ、スキャンごとの色、反射強度、中心の点の有無を書く。中心の点のない印(星)は、manifest に出さない。(FR3.2、FR4、FR11、NFR2)
- [x] Step 6: `datagen/trials/it3_marks.py`、`it3_layout.py` の、リンターと書式の指摘を直す(要件のプルリクエストに入れる)。

## プルリクエスト2:鼻、確かめ、既定の設定(データ生成)

- [x] Step 7: 鼻のテストを先に書く(`datagen/tests/test_scanner.py`、`test_markers_export.py`)。設定の `[nose]`(物の名前、共通の座標の箱、赤とみなす色の範囲、残すスキャン、反射強度の値)の検証。小さなモデルで、箱の中の赤い面の点だけが、残すスキャンに、ベース色と決めた反射強度で残り、ほかのスキャンでは外す点に入ること。外したトナカイの点の書き出しに鼻の点が入らないこと。残すスキャンの鼻の点が `marker_min_points` 未満なら止まること。(FR7、FR7.1〜FR7.4)
- [x] Step 8: 鼻を実装する。モデルを読むときに、外す物の三角形のうち、箱に入り、テクスチャの色が赤い三角形を「鼻」として見分ける(テクスチャは、ベース色で塗る設定でも、鼻の見分けにだけ読む)。スキャンを分けるときに、鼻の点を残すスキャンでは残す点に入れ、反射強度を決めた値にする。箱は、キットの座標の箱を `SOURCE.md` の倍率・回転・移動で共通の座標に移した値を、設定ファイルに書く。(FR7.1〜FR7.4)
- [x] Step 9: 反射強度の確かめのテストを先に書き、実装する。反射強度でだけ見える印と鼻のほかに、204以上の点があれば止まる。反射強度だけの印の値と鼻の値が同じなら、設定の検証で止まる。(FR3.3、AC2)
- [x] Step 10: 偽の組み方の確かめのテストを先に書き、実装する(新しいファイル `datagen/src/pcgen/pairing.py`)。段ごとに、基準の側(ステージ1はT、2つ目からは、それまでの段でつないだスキャンの組)と動かすスキャンの、中心の点のある印から、正しい組み方を除く全部の組み方のずれ(ビューアと同じ、3組を合わせたあとの平均の距離)を求め、最小が境の値の2倍より小さければ、段と組み方を含むエラーで止まる。一直線(最小の角が10°未満)の3点は除く。テストは、小さな手組みの点で、止まる例と通る例、一直線を除く例、同じ印をSとTで1つと数える例を書く。(FR10、FR10.1、FR10.2)
- [x] Step 11: 既定の設定(`datagen/config.toml`)に、ステージ2の印8つ、星、鼻、ステージ2の段(基準 Green、動かす Red、現れるスキャンなし)、境の値2mm(ステージ1も)、各段の済んだときの文を書く。`StageSpec` に `cleared`(済んだときの文)を足し、ヒントの文を要件どおりにする。既定の設定で生成するテストに、印の点数の確かめ、偽の組み方の最小(ステージ1 約7.7mm、ステージ2 約11.9mm)、正解ファイルのステージ2の本物の組(♠、♥、♦)と鼻の点の数を足す。(FR5、FR5.1〜FR5.4、FR6、FR6.1、FR8、FR9、FR10.3、FR11、FR14.1、FR14.2)

## プルリクエスト3:点の選び方(ビューア)

- [x] Step 12: 読み込みのテストを先に書き、`loader.js` を直す。中心の点の `intensity`、`match`、段の `cleared` を読み、値を確かめる。(FR3.2、FR14)
- [x] Step 13: 当たりのテストを先に書く(`tests/viewer/pick.test.js`)。反射強度の表示のときだけ、`match: "intensity"` の中心の点を、反射強度の値が同じ点から選べること。RGBの表示では選べないこと。鼻の値の点を押しても、♦の中心の点は選ばれないこと。普通の印は、どちらの表示でも元の色で選べること(いまのまま)。(FR13、AC2)
- [x] Step 14: `pick.js` を直して Step 13 を通す。(FR13)
- [x] Step 15: 位置合わせの操作ルールのテストを先に書く(`tests/viewer/session.test.js`)。基準の側に複数のスキャン(つないだ組)を指定できること。重複(1cm以内)と一直線の確かめを、スキャン名ではなく「基準の側」「動かす側」の点の全体で行うこと(Sの赤の丸のあとにTの赤の丸を選ぶと断られる)。全部戻すを、ある段のつながりだけ戻せるようにすること。(FR12.1、FR12.3、AC9)
- [x] Step 16: `session.js` を直して Step 15 を通す。(FR12.1、FR12.3)

## プルリクエスト4:ステージの流れと画面(ビューア)

- [x] Step 17: ステージの流れのテストを先に書く(`tests/viewer/stages.test.js`)。ステージ1が済むと、結果の文に「ステージ1クリア。」が付き、Aが現れ、ステージ2(基準はSとTの組、動かすのはA)に進むこと。ステージ2の説明の文の `{base}` が「GreenとBlue」のように組の名前になること。ステージ2の全部戻すが、Aだけ戻してステージ1のつながりを残すこと。ステージ2が済むと、済んだときの文を出し、何も選べなくなること(ステージ3)。ステージ3の全部戻すが、ステージ2の最初に戻ること。ダミーを混ぜた組がつながらないこと。(FR12、FR12.2、FR12.3、FR14、AC1、AC8)
- [x] Step 18: `stages.js` を直して Step 17 を通す。段ごとに進め、済んだときの文は段の設定から出す。(FR12、FR14)
- [x] Step 19: 置き場所のテストを先に書き、`layout.js` を直す。つなぎ先を根までたどること(ステージ2が済むと、AはTの置き場所に重なる)。現れるスキャンは、基準の組の右に、すきまをあけて置くこと。(FR12.1、FR12.4、AC7)
- [x] Step 20: `viewer.js` と `main.js` を直す。基準の側の複数のスキャンから、まとめて1つの中心の点を選ぶ(押した所に両方の点があれば、当たりの決まりを両方の点に当てはめる)。中心の点の色を表示の切り替えに従わせ、反射強度だけの印の中心の点は、反射強度の表示のときだけ描く。案内の文と非表示の警告を、組の名前で出す。(FR12.1、FR13.1、FR13.2)
- [x] Step 21: `site/index.html` の題の横に「PC推奨」と書く。(FR15)
- [x] Step 22: ブラウザで、ステージ1からステージ3までを通して確かめる(手での確かめは、ビルドとテストの段階で依頼者に頼む)。(NFR5)

## プルリクエスト5:スキャンごとの形(データ生成)

依頼者の直し(2026-12-11):ステージ2の本物の組は、同じ場所の印でも、AとSで形を変える(ババ抜きの考えで、組は1枚謎のトランプの数字で決まり、点群の色と形は手がかりにしない)。ビューアは形を見ていない(判定はずれの大きさだけ)ので、直すのはデータ生成だけ。

- [x] Step 23: 設定の検証のテストを先に書く(`datagen/tests/test_mesh_config.py`)。`shape` に、スキャン名ごとの形の表(`{ Red = "spade", Green = "heart" }`)を書けること。1つの形を書けば、いまと同じく、どのスキャンでもその形。表に、知らない形、設定にないスキャン名、`visible_in` のスキャンの形の抜けがあれば、印の番号と項目名を含むエラーで止まること。どの形も丸なら `radius_m`、それ以外は `size_m` で大きさを書くこと。(FR1.2、FR1.3)
- [x] Step 24: `config.py` を直して Step 23 を通す。`MarkerSpec` に、スキャン名 → 形の表を持たせ、スキャンの形を返す手段を1つ置く(表にないスキャンは `visible_in` の最初のスキャンの形)。(FR1.3)
- [ ] Step 25: 塗り方と書き出しのテストを先に書き、`markers.py` と `export.py` を直す。スキャンごとに、そのスキャンの形の内側だけが塗られること。正解ファイルの印に、写るスキャンごとの形(`shapes`)を書くこと。(FR1.3、FR11)
- [ ] Step 26: 既定の設定(`datagen/config.toml`)の本物の3つを、Sで形をずらす(♠の場所はSで♥、♥の場所はSで♦、♦の場所はSで♠)。既定の設定で生成するテストに、正解ファイルのステージ2の本物の組の、AとSの形を足す。写り方の確かめ(どれも12点以上)と、偽の組み方の確かめが通ることを確かめる。(FR5、FR5.1、FR5.4)

## 要件との対応

| 要件 | 手順 |
|---|---|
| FR1、FR1.1、FR1.2 | 1、2、3、4、23 |
| FR1.3 | 23、24、25 |
| FR2、FR2.1、FR2.2 | 1、2、3、4 |
| FR3、FR3.1、FR3.2、FR3.3 | 1〜5、9、12、13、14 |
| FR4、FR4.1 | 1〜5、17 |
| FR5、FR5.1〜FR5.4 | 11、26 |
| FR6、FR6.1 | 11 |
| FR7、FR7.1〜FR7.4 | 7、8 |
| FR8、FR9 | 11 |
| FR10、FR10.1〜FR10.3 | 10、11 |
| FR11 | 5、11 |
| FR12、FR12.1〜FR12.4 | 15〜20 |
| FR13、FR13.1、FR13.2 | 13、14、20 |
| FR14、FR14.1、FR14.2 | 11、12、17、18 |
| FR15 | 21 |
| NFR1 | 全部(仮の値は設定ファイル) |
| NFR2 | 5 |
| NFR3 | 全部(テストを先に書く) |
| NFR4 | 10、11 |
| NFR5 | 22 |

## Assumptions

- Step 8:鼻の箱は、キットの座標の箱を変換した値を、設定ファイルに共通の座標で書く(変換の式は持たない)。箱の中に赤い面が見つからなければ、データ生成が止まる。
- Step 5:manifest の中心の点に足す `match` は、当たりがどちらで見分けるかだけを表し、本物かダミーかは表さない(NFR2)。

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
