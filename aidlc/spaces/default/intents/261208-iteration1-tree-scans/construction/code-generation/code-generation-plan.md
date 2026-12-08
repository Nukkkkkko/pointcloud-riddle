# コード生成の計画:イテレーション1(ツリーが3つのスキャンで表示される)

## Summary

- Builds: データ生成をツリーとトナカイ・3スキャン(Red/Green/Blue)に替え、レイの揺らし、物ごとの振り分け、ベース色、トナカイの点の書き出しを足し、Ruff・ESLint・Prettier を入れる
- Touches: `datagen/src/pcgen/`(config、mesh、scanner、export、cli)、`datagen/config.toml`、`datagen/tests/`、`datagen/pyproject.toml`、`package.json`、`eslint.config.js`、`.prettierrc.json`、`.prettierignore`、`.gitignore`、`.github/workflows/pages.yml`、`README.md`、`datagen/trials/it1_views.py`
- Tests: pytest 約20件(設定、読み込み、スキャン、書き出し、既定の設定での通しの確認)と、既存のビューアのテスト(node --test)、4つの検査と整形の確認
- Adds: 1つ(トナカイの点の一覧 `reindeer_manifest.json`); see Assumptions

## 前提

- 要件:`inception/requirements-analysis/requirements.md`(FR1〜FR13、NFR1〜NFR9)。範囲は poc で、設計の段階はない。既存コードの読み取りは `aidlc/spaces/default/codekb/pointcloud-riddle/`。
- テストの決まり:test-after(層ごとに作ってから、その層のテストを書いて走らせる)。行カバレッジの決まりはない。
- 要件の承認のとき、レビューの指摘(R-01〜R-12)は承知のうえで残された。この計画では、そのうち作るのに要るものを、下の「仮に決めたこと」で決める。決めたことは、イテレーションの終わりに依頼者に伝える(progress.md の進め方の4)。
- 仮の値(色、向き、揺らし幅、乱数の種、スキャナの位置)は、コードに埋め込まず、設定ファイルの値として持つ(プロジェクトの決まり)。

## 仮に決めたこと

| 指摘 | 決めたこと |
|---|---|
| R-01 検査と整形の対象 | Ruff:`datagen/` の全体(`src`、`tests`、`trials`)。行の長さは120(いまのコードに合わせる)。ESLint:`site/js/`、`tests/viewer/`、`eslint.config.js`。規則は `@eslint/js` の推奨。globals は `site/js/` がブラウザ、`tests/viewer/` が Node。Prettier:`site/`(`site/data/` を除く。JS、HTML、CSS)、`tests/viewer/`、`eslint.config.js`。設定は一重引用符、行の長さ120。Markdown、YAML、`aidlc/`、`.claude/`、`datagen/out/` は対象外。手元と GitHub Actions で同じコマンド(`package.json` の scripts)を使う |
| R-02 物の指し方 | OBJ の物の名前(`o` の行)で指す。設定は `[object]` の `anchor = "tree-decorated-snow"`(位置の基準)と `exclude = ["reindeer"]`(外す物)。OBJ を読んで、物ごとの三角形の数を数え、Open3D が読んだ三角形の数と合わなければ止める。名前がモデルにない、基準を外す物に入れた、外したら物が残らない、のときは、どの項目が悪いかを示して止める。どちらも省けて、省くといまと同じ(モデル全体が基準、外す物なし) |
| R-03 共通の座標の原点 | 水平は基準の物(ツリー)の外形の中心、高さはモデル全体の底面を0。試しのスクリプトの座標と同じになる |
| R-04 ビューアでの粗さ | イテレーションの終わりに、依頼者が手元のビューアで回して見て了承する(ビルドとテストの段階で依頼する)。粗すぎたときは、まずビューアの点の大きさだけを変える。刻みを変えるときは、NFR1 の値も直すことを依頼者に相談する |
| R-05 画像の視点と作り方 | 視点は「A のスキャナの位置から」「3つを正解の変換で重ねたもの」「S のスキャナの位置から」「T のスキャナの位置から」の4つ。試しのスクリプトと同じ描き方で PNG を描く(実際のビューアの画面ではない) |
| R-06 トナカイのファイル | 正解ファイルと同じフォルダに `reindeer_<名前>.bin`。形はスキャンのバイナリと同じ。色はそのスキャンのベース色(ベース色がないスキャンではテクスチャの色)。点数は同じフォルダの `reindeer_manifest.json`(manifest.json と同じ形)に書く。0点のときも、空のファイルと点数0を書く |
| R-07 印 | 設定に `[marker]` がなければ印を置かない(`place_markers` を呼ばない)。あれば、いまの振る舞いのまま置く。置く側は、合成した箱の対象物で確かめる既存のテストを残す |
| R-08 テクスチャ | `object.texture` を省けるようにする。スキャナに色(`color`)があればベース色で塗り、なければテクスチャで塗る。色のないスキャナがあるのにテクスチャがないときは止める。既定の設定にはテクスチャを書かない |
| R-09 反射強度 | 決め方は変えない。距離3.5mで表示が暗くなることは、イテレーション3で見直す(code-summary.md に残す) |
| R-10 揺らす量の上限 | 0以上、刻み以下。外れたら、どの項目が悪いかを示して止める |
| R-11 合否の確かめ方 | テストと要件の対応は traceability.json に書く。検査が通らないときに止まることは、わざと指摘の出るファイルで、手元でコマンドが0以外で終わるのを一度確かめる |
| R-12 README と progress.md | README の既定の設定の説明と、4つの確認のコマンドを直す(この計画の Step 13)。progress.md は、依頼者が画面の画像を了承したあとに書き足す(ビルドとテストの段階のあと) |

## Steps

- [x] Step 1: テストの準備を確かめる。いまのテストを変える前に走らせ、結果を残す(`uv run --project datagen pytest datagen/tests`、`uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'`)。— NFR4
- [x] Step 2: 設定の読み込みを直す(`datagen/src/pcgen/config.py`)。— FR1、FR1.2〜FR1.6、FR2.1、FR2.2、FR8、NFR8
  - `ScannerSpec` に `name`(必須。英数字と `_`、`-` の1〜16文字。重なり禁止)と `color`(省略可。0〜255の整数3つ)を足す。A、B、C… の自動の名前はやめる。
  - `[scan]` に `jitter_deg`(省略時は刻みの半分。0以上、刻み以下)を足す。
  - `[object]` の `texture` を省けるようにし、`anchor`(省略可、文字列)と `exclude`(省略可、文字列の配列)を足す。基準を外す物に入れたら止める。
  - `[marker]` を省けるようにする(省くと `Config.marker_radius_m` は None)。
  - 色のないスキャナがあるのに `texture` がないときは止める。
- [x] Step 3: 設定のテストを書いて走らせる(`datagen/tests/test_mesh_config.py`)。— FR1.2〜FR1.6、FR8、NFR8
  - 正しい設定を読める。名前の誤り(決まりに合わない、重なる、ない)、色の誤り(範囲外、整数でない、3つでない)、揺らす量の誤り(負、刻みより大きい)、基準を外す物に入れた、色もテクスチャもない、で止まる。
- [x] Step 4: モデルの読み込みを直す(`datagen/src/pcgen/mesh.py`)。— FR2、FR2.1、FR2.2、FR1.1
  - OBJ の `o` と `f` の行を読み、三角形ごとの物の番号(`Target.triangle_objects`)と物の名前の一覧(`Target.object_names`)を作る。多角形の面は「頂点数−2」個の三角形として数える。合計が Open3D の三角形の数と合わなければ `MeshError`。`o` の行がないモデルは、全体を名前のない1つの物とする。
  - テクスチャを省けるようにする(`Target.texture` は None 可。そのときは UV も要らない)。
  - 実寸に拡大したあと、`anchor` があればその物の水平の外形の中心を原点に、底面はモデル全体の底面を0にそろえる。`anchor` と `exclude` の名前がモデルにないとき、外したら物が残らないときは `MeshError`。
- [x] Step 5: 読み込みのテストを書いて走らせる(`datagen/tests/test_mesh_config.py`)。— FR2.1、FR2.2
  - 本物のツリーのモデルで、物の名前が `tree-decorated-snow` と `reindeer` の2つ、三角形がツリー762・トナカイ870に分かれ、ツリーの水平の中心が原点(1mm以内)、底面が0。
  - ない名前、全部を外す指定、三角形の数が合わない OBJ(一時フォルダに作る)で止まる。
- [x] Step 6: スキャンを直す(`datagen/src/pcgen/scanner.py`)。— FR3、FR4、FR5、FR6、FR7
  - `scan()` に揺らす量と乱数を渡せるようにし、レイごとに水平と垂直の角度へ ±揺らす量の一様な乱数を足す(0なら、いまと同じ方向)。
  - `ScanResult` に、点ごとの物の番号(`object_ids`)を足す(当たった三角形の番号から引く)。
  - 色は、スキャナに色があればその色、なければテクスチャの色。
  - スキャンの結果を、外す物の点とそれ以外に分ける関数(`split_by_objects`)を足す。外す物の点は捨てずに返す。
  - 反射強度の決め方と、傾けないことは変えない。
- [x] Step 7: スキャンのテストを書いて走らせる(`datagen/tests/test_scanner.py`、`datagen/tests/helpers.py`)。— FR3、FR4、FR5、FR6
  - 揺らす量0で、揺らさない方向と一致する。揺らす量があるとき、どのレイのずれも範囲の内に収まり、0でないずれがある。同じ乱数の種なら同じ結果。
  - 合成した2つの箱(手前と奥)で、手前の箱を外すと、奥の箱に影ができ、外した点は別に返る。
  - ベース色を指定すると、全部の点がその色になる。
- [x] Step 8: コマンドと書き出しを直す(`datagen/src/pcgen/cli.py`、`datagen/src/pcgen/export.py`)。— FR2.1、FR8、FR9、FR10、FR11
  - スキャナの位置は、基準の物の中心(共通の座標の原点)から測る。向きは設定の `yaw_deg`(省くと、いまと同じく乱数の種から)。
  - 乱数は `SeedSequence(seed).spawn(4)` の4つ目を揺らしに使う(いまの3つの使い方は変えない)。
  - 外す物の点をスキャンから外す。印は `[marker]` があるときだけ置く。
  - `site/data/` 向けの書き出し(`scan_<名前>.bin`、`manifest.json`)の形は変えない。
  - 正解ファイルと同じフォルダに、トナカイの点(`reindeer_<名前>.bin`)と `reindeer_manifest.json` を書く。
  - 出力のログに、スキャンごとの点数と、外した点数を出す。説明の文言の「Spot」を直す。
- [x] Step 9: 既定の設定を替える(`datagen/config.toml`)。— FR1.1〜FR1.6、FR2.1、FR2.2、FR8
  - モデル `assets/holiday/tree_with_reindeer.obj`、`length_m = 2.29`、刻み0.15°、テクスチャなし、`anchor = "tree-decorated-snow"`、`exclude = ["reindeer"]`、`[marker]` なし。
  - スキャナ:Red(A)方角90°・色(235, 110, 110)・yaw 25°、Green(S)135°・(110, 215, 120)・140°、Blue(T)225°・(90, 150, 235)・290°。どれも距離3.5m、高さ1.0m。作業用の名前 A、S、T はコメントにだけ書く。仮の値であることもコメントに書く。
  - `datagen/pyproject.toml` の説明文の「Spot」を直す。
- [x] Step 10: 書き出しと通しのテストを書いて走らせる(`datagen/tests/test_markers_export.py` を書き直す)。— FR1.1、FR2.1、FR4、FR5、FR8、FR9、FR10、FR11、NFR1、NFR2、NFR3
  - Spot と4台に頼ったテストはやめる。合成した箱で印を置く既存のテストは残す。
  - 既定の設定で1回作り(モジュールで共有)、次を確かめる。
    - スキャンの名前が Red、Green、Blue
    - ツリーの点数が NFR1 の範囲(A 10,016〜15,022、S 13,335〜20,001、T 13,157〜19,735)
    - スキャンにトナカイの点がない。Red で外した点が1点以上ある
    - 各スキャンの色がすべてベース色
    - 正解ファイルのスキャナの位置が、原点から方角どおり水平3.5m(1mm以内)・高さ1.0m
    - 印がない
    - `datagen/out` 相当の一時フォルダにトナカイのファイル3つと点数の一覧ができ、出力先(`site/data` 相当)にはトナカイのファイルがない
    - Red のトナカイの点に Red の変換を掛けると、トナカイの三角形の近く(1cm以内)に来る
  - 同じ設定で2回作ると、書き出したバイトが一致する(NFR2)。
  - `main()` が、設定の誤りで1を返す。
- [x] Step 11: ビューアを確かめる。— FR9、FR12
  - コードは変えない見込み(名前は manifest.json から出る)。既定のデータを作り、ビューアのテスト(`node --test`)が通ることを確かめる。変える所が見つかったら、変える前にこの計画に書き足す。
- [x] Step 12: 検査と整形の道具を入れる。— NFR5、NFR6、NFR7
  - Ruff を `datagen/pyproject.toml` の開発用の依存に足し、`uv.lock` を更新する。`[tool.ruff]` に行の長さ120。
  - `package.json` に、開発用の依存として eslint、@eslint/js、globals、prettier を版を固定して足し、`package-lock.json` を作る。scripts は `lint`、`format`、`format:check`。
  - `eslint.config.js`、`.prettierrc.json`、`.prettierignore` を作る。`.gitignore` に `node_modules/` を足す(依存を入れるのに要るので、依頼者のファイルだが直す)。
  - 一度、全部を整形し(Ruff と Prettier)、検査の指摘を直す。4つの確認がどれも通ることを確かめる。
  - わざと指摘の出るファイルを一時的に置いて、検査が0以外で終わることを一度確かめ、消す。
  - `.github/workflows/pages.yml` に、Python の検査と整形の確認、JavaScript の依存を入れる手順(`npm ci`)、JavaScript の検査と整形の確認を足す。テストの前に置く。
- [x] Step 13: 文書を直す。— NFR5、NFR9、FR13
  - `README.md`:既定の設定がツリーとトナカイ・3スキャンになったこと、4つの確認のコマンド、トナカイのファイルの置き場所。
  - 確かめるための画像を描くスクリプト `datagen/trials/it1_views.py` を作る。生成したデータと正解ファイルを読み、仮に決めたことの R-05 の4つの視点で PNG を `datagen/out/views/` に描く。
- [x] Step 14: 全部のテストと4つの確認を走らせ、結果を code-summary.md に書く。traceability.json を作る。— NFR4、NFR5
- [x] Step 15: コード生成のレビューの指摘を直す(依頼者の指示:R-01・02・04・05・06 はレビューの案どおりに直す。R-03 は Deferred にする)。— FR3、FR2.2、FR10、FR13、NFR2、NFR3、NFR4
  - R-01(`datagen/src/pcgen/scanner.py`):揺らしの乱数を、まとめて飛ばすレイの束の大きさ(`MAX_RAYS_PER_CHUNK`)に左右されない引き方にする(例:スキャンのレイ全部の分を決まった順で先に引き、束ごとに切り出す)。揺らし幅0の道と、仰角の切り詰めは変えない。束の大きさを変えても結果が同じであることのテストを足す(合成の対象物)。既定のデータの点数は変わる見込みなので、NFR1 の範囲の内に収まることを測り直す(範囲は緩めない)。
  - R-02(`datagen/src/pcgen/mesh.py`):`read_object_layout` の説明文を「三角形の面だけのモデルを使える。四角形以上の面があると止まる」に直し、止まったときの文言に、三角形に分けて書き出し直すよう書く。`datagen/config.toml` のモデルのコメントに、三角形だけのモデルが要ることを足す。
  - R-04(`datagen/tests/test_markers_export.py`):`test_write_reports_an_unwritable_destination` に `write_excluded` の場合を足す(書き出せない場所で `ExportError`)。
  - R-05(`datagen/src/pcgen/cli.py`):正解ファイルのフォルダが `--out` と同じときは、何も書かずにエラーで止める(終了コード1)。その場合のテストを足す。
  - R-06(`code-summary.md`):「残したこと」に、develop から main へのプルリクエストはイテレーション3が終わるまでまとめないこと(まとめると公開ページがツリーに替わること)を書く。
  - R-03(`traceability.json`):FR13 の行を FR12 と同じく `Deferred` にし、対象に「画像を描くスクリプトは作った。依頼者の了承はビルドとテストの段階で行う」と書く。
  - 6つの確認を走らせ、code-summary.md(変えたファイル、判断、テストの数、結果、点数の表)と traceability.json を直後の状態にそろえる。

## Assumptions

- Step 8 が足す `reindeer_manifest.json`(スキャンごとのトナカイの点数を書く一覧。形は manifest.json と同じ):要件 FR10 は「スキャンの書き出しと同じ形」と書くが、点数の持ち方を決めていなかった(指摘 R-06)。バイナリだけでは点数が分からないので、manifest.json と同じ形の一覧を足す。

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "org",
  "ordering": "implement each applicable testable layer, then write and run that layer's tests.",
  "scope": "poc",
  "test_strategy": "minimal",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    }
  ],
  "obligations": {
    "strategy": "minimal",
    "strategy_volume": [
      "One verifiable test per requirement at the narrowest effective level.",
      "At least one happy-path unit test per component.",
      "Unit tests are the default; a bugfix/security scope floor may require an integration or E2E regression when that is the narrowest level that reproduces the defect."
    ],
    "scope_floor": [
      "Keep the existing test suite green.",
      "This scope adds no extra new-test floor beyond the selected test strategy."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "test-after",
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
      "Data model / database behavior - implement.",
      "Data model / database behavior - write and run its tests after implementation.",
      "Repository / data access - implement.",
      "Repository / data access - write and run its tests after implementation.",
      "Business logic - implement.",
      "Business logic - write and run its tests after implementation.",
      "API / endpoint - implement.",
      "API / endpoint - write and run its tests after implementation.",
      "Frontend behavior - implement.",
      "Frontend behavior - write and run its tests after implementation.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:b5e4d65f5800aa1399d2f9bd6bc2f805885840bf8f9faf9397d3fe5807088af1",
  "contract_sha256": "sha256:db464c3ba9d9d91b12bad902bab117a688bd6f9f9ca4d69ca7e8e7dba450b71d"
}
```
