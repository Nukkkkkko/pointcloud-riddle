# コード生成計画:点群ビューアのPoC

## Summary

- Builds: Spotを仮想スキャンして点群データを作るPythonツールと、ブラウザで4つのスキャンを表示・位置合わせするThree.jsビューア、GitHub Pagesへの公開設定
- Touches: `datagen/`(データ生成)、`site/`(公開するビューアとデータ)、`tests/viewer/`(ビューアのテスト)、`package.json`、`.github/workflows/pages.yml`
- Tests: 自動テスト約20件(データ生成のpytest 約11件、ビューアの計算と操作ルールのnode:test 約9件)と、画面とスマホの手動確認
- Adds: 1件(スキャナの水平方向の向き `yaw_deg`。要件にはないが、ないと位置合わせが平行移動だけになる); see Assumptions

## 入力

- 要件:`aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md`(FR1〜FR4、NFR1〜NFR5)
- 範囲が `poc` のため、ユーザーストーリーと設計の段階はない。各ステップは要件IDに対応づける。
- 要件のレビューで受け入れた指摘(R-03〜R-11)は、このコード生成で初期値を決める。決めた内容は下の「決めた初期値」にまとめた。

## 構成

```
datagen/                      Python(uv管理、Python 3.12)
  pyproject.toml              依存: numpy, open3d, pillow / 開発用: pytest
  config.toml                 既定の設定(スキャン数4、位置、点の細かさ、印など)
  assets/spot/                Spotのモデル(spot_triangulated.obj, spot_texture.png)と出典メモ SOURCE.md
  src/pcgen/
    config.py                 設定の読み込みと検証
    mesh.py                   モデルの読み込みと実寸への拡大(FR1.1, FR1.7)
    scanner.py                仮想スキャン、色・反射強度・ノイズ、スキャナ座標への変換(FR1.4, FR1.5, FR1.8)
    markers.py                対応点の印の配置と色付け(FR1.6)
    export.py                 ビューア用のバイナリとmanifest.json、正解ファイルの書き出し(FR1.9)
    cli.py                    コマンド `pcgen`(NFR5)
  tests/                      pytest
  out/ground_truth.json       正解の位置と向き(公開フォルダには置かない)
site/                         GitHub Pagesで公開するフォルダ
  index.html
  css/style.css
  js/main.js                  画面(Three.js)
  js/viewer.js                点群の描画、色の切り替え、点サイズ、表示切り替え、点の選択
  js/align.js                 3組の対応点から回転・移動を求める計算と、ずれの計算(FR3.3, FR3.4)
  js/session.js               位置合わせの操作ルール(FR3.1〜FR3.7)。描画に依存しない
  js/loader.js                manifest.jsonとバイナリの読み込みと検証
  data/manifest.json, data/scan_A.bin …   生成したデータ
tests/viewer/                 node:test(公開フォルダの外)
package.json                  { "type": "module", "private": true } だけ。node:testでsite/jsのESモジュールを読むため
.github/workflows/pages.yml   site/をGitHub Pagesに公開する
```

既存のファイル(`.gitignore`、`CLAUDE.md`、`docs/concept.md`)は変更しない。例外として、依頼者の指示で `.gitignore` に `__pycache__/` を1行足した。

## 決めた初期値

| 項目 | 初期値 | 由来 |
|---|---|---|
| 対象物の大きさ | 体長(いちばん長い辺)1.5 m | FR1.7 |
| スキャナの配置 | 対象物の周りに4台、方位0°・90°・180°・270°、水平距離2.5 m、高さ1.0 m。番号順にA、B、C、D | FR1.2 |
| スキャナの向き | 水平に据え付け(傾きなし)。水平方向の向き `yaw_deg` は設定で指定でき、未指定なら乱数の種から決める | R-03 |
| 点の細かさ | 角度0.1°刻み。4つの合計で約20〜40万点になる見込み。生成時に点数を表示する | FR1.3、R-06 |
| 色 | テクスチャのUVから取る | FR1.5、R-04 |
| 反射強度 | `0.8 × cosθ × (2.5 m / 距離)²` を0〜1に切り詰め、0〜255に量子化(θはレーザーと面の法線のなす角) | FR1.5、R-04 |
| ノイズ | 距離に標準偏差2 mmの正規分布 | FR1.8 |
| 印の場所 | 2台の両方から見え、どちらから見ても入射角70°以内の表面から、乱数の種で決まる順に選ぶ。3か所は互いに体長の15%以上離し、三角形の最小の角を20°以上にする。真ん中のスキャン(B、Cなど)では、もう一方の接合部の印から半径の3倍以上離す | FR1.6、R-09、R-11 |
| 印の大きさ | 半径3 cm | FR1.6 |
| 印の色 | 12色の一覧から順に割り当てる。接合部ごとに3色使うので、スキャン5つ(接合部4つ)まで。6つ以上は生成を止めて理由を表示する | FR1.6 |
| 印を置けないとき | 条件を満たす3か所がない、色が足りない、の場合は生成を止め、どの接合部で何が足りないかと、直し方(スキャナを近づける、半径を小さくする等)を表示する | R-11 |
| 正解の位置と向き | `datagen/out/ground_truth.json` に保存し、公開フォルダには置かない。データ生成のテストで使う | FR1.9、R-07 |
| ファイル形式 | スキャンごとに1つのバイナリ(リトルエンディアン。位置 float32×3×N、色 uint8×3×N、反射強度 uint8×N の順)と、一覧の `manifest.json`(各スキャンの名前、ファイル、点数、バイト位置) | R-05 |
| 読み込み失敗 | 画面上部に赤い帯で「データを読み込めませんでした:<ファイル名>と理由」を表示する | R-05 |
| ほぼ同じ場所 | 同じスキャンで既に選んだ点から1 cm以内 | FR3.5、R-09 |
| ほぼ一直線 | 3点でできる三角形の最小の角が10°未満 | FR3.5、R-09 |
| 行き詰まったとき | 動かせるスキャンが残っていないときや、つないであるスキャンを動かそうとしたときは、理由と「元に戻して別の順番でつないでください」を表示する | R-10 |
| 公開 | GitHub Actionsで `site/` をGitHub Pagesに公開する。リポジトリの公開設定と、PagesのソースをGitHub Actionsにする操作は依頼者が行う | FR4、R-08 |

## Steps

要件IDとの対応は各ステップの末尾に書く。テストの進め方はテスト後書き(各層を作ってから、その層のテストを書いて実行する)。

- [ ] **Step 1:プロジェクト構成** — 上の構成のフォルダ、`datagen/pyproject.toml`、ルートの `package.json`、`datagen/config.toml`(初期値は上の表)を作る。(FR1.2, FR1.3, NFR5)
- [ ] **Step 2:テストの実行環境を用意する** — `uv sync --project datagen` でPython 3.12の環境と依存(numpy、open3d、pillow、pytest)を入れる。Node.jsはこのPCにないため、`uv run --no-project --with nodejs-wheel node --version` で、Pythonのパッケージとして配布されているNodeが動くことを確かめる。動かない場合は作業を止めて、Nodeの入れ方を依頼者に確認する。`unit-test-instructions.md` のコマンドが実行できることを確かめる。
- [ ] **Step 3:Spotのモデルを用意する** — `https://www.cs.cmu.edu/~kmcrane/Projects/ModelRepository/spot.zip` を新しい空のフォルダ `datagen/assets/download/` に取得して展開し、`spot_triangulated.obj` と `spot_texture.png`(展開されたファイル名が違えば合わせる)を `datagen/assets/spot/` に置く。`SOURCE.md` に入手元と利用条件(CC0 1.0)を書く。zipと展開した残りは `datagen/assets/download/` ごと削除する。(FR1.1)
- [ ] **Step 4:データ生成を実装する** — `config.py`、`mesh.py`、`scanner.py`、`markers.py`、`export.py`、`cli.py` を作る。(FR1.1〜FR1.9, NFR5)
  - `config.py`:設定ファイルを読み、スキャン数(2以上)、位置、`yaw_deg`、角度刻み、ノイズ、印の半径、乱数の種を検証する。不正な値はどの項目が何を満たさないかを示して止める。
  - `mesh.py`:OBJとテクスチャを読み、いちばん長い辺が設定の長さになるよう拡大し、底面を高さ0にそろえる。
  - `scanner.py`:Open3Dの `RaycastingScene` で、スキャナの位置から角度刻みで全方位にレイを飛ばす。当たった点にノイズを加え、色(UVからテクスチャ)と反射強度を付け、スキャナ位置を原点・`yaw_deg` で回した座標に変換する。点の並びはレイを飛ばした順のまま。
  - `markers.py`:隣り合う番号の組ごとに、上の表の条件で3か所を選び、両方のスキャンで中心から半径内の点を同じ色に塗る。条件を満たせないときは例外 `MarkerPlacementError` を出す。
  - `export.py`:スキャンごとのバイナリと `manifest.json` を `--out` のフォルダに、正解を `datagen/out/ground_truth.json` に書く。正解には各スキャンの「スキャナ座標→共通の座標」の回転行列と移動、各印の中心の共通座標を入れる。
  - `cli.py`:`pcgen --config <設定> --out <出力先>` で全体を実行し、スキャンごとの点数と合計、各接合部の印の色を表示する。
- [ ] **Step 5:データ生成のテストを書いて実行する** — `datagen/tests/` に次を書き、`uv run --project datagen pytest datagen/tests` を実行する。
  - 立方体を1か所からスキャンすると、スキャナから見える面にだけ点ができる(FR1.4)
  - 点の座標はスキャナ位置が原点で、`yaw_deg` だけ回っている(FR1.4、R-03)
  - 設定のスキャン数と同じ数のスキャンができ、位置を変えると結果が変わる(FR1.2)
  - 角度刻みを2倍にすると点数がおよそ1/4になる(FR1.3)
  - 反射強度は0〜255で、面に正面から当たった点のほうが斜めの点より強い(FR1.5)
  - 色がテクスチャから取られている(単色のテクスチャを貼った立方体で、その色になる)(FR1.5)
  - 拡大後のいちばん長い辺が設定の長さと1 mm以内で一致する(FR1.7)
  - ノイズの標準偏差が設定値の±20%以内に収まる(平面のスキャンで確かめる)(FR1.8)
  - スキャン4つで印が3組×3接合部でき、各印の点が両方のスキャンにあり、色がすべて異なり、3か所が離れて一直線でない(FR1.6、FR1.2)
  - 正解の変換を各スキャンに当てると、同じ色の印の中心どうしが1 cm以内で重なる(FR1.9)
  - 共通に見える面がない配置や、色が足りないスキャン数では `MarkerPlacementError` が出て、メッセージに接合部の名前が入る(R-11)
  - 設定の不正な値(スキャン数1、負の角度刻み)はエラーになる
- [ ] **Step 6:ビューアの計算と操作ルールを実装する** — `site/js/align.js`、`site/js/session.js`、`site/js/loader.js` を、Three.jsに依存しないESモジュールとして作る。(FR3.1〜FR3.7, FR2.1, R-05, R-09, R-10)
  - `align.js`:3組の点から回転と移動を最小二乗で求める(3×3のSVDは小さな実装を自前で持つ)。変換後の対応点どうしの距離の平均をmmで返す。
  - `session.js`:スキャンごとの「元の位置からの変換」と「何につないだか」を持つ。基準と動かすスキャンの選択(動かせるのは未接続のスキャンだけ)、交互の点選択、1つずつの取り消し、近すぎる点と一直線の拒否、3組そろったときの適用、後からつないだスキャンもまとめて戻すリセット、全部のリセット、行き詰まりの判定と表示文を扱う。
  - `loader.js`:`manifest.json` を読み、各バイナリの大きさが点数と合うかを確かめて型付き配列を返す。合わないときと取得に失敗したときは、ファイル名と理由を持つエラーを出す。
- [ ] **Step 7:ビューアの計算と操作ルールのテストを書いて実行する** — `tests/viewer/` に次を書き、`uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` を実行する(Node v24 はフォルダの指定を受け付けないため、ファイル名のパターンで指定する)。
  - 既知の回転と移動をかけた3点から、元の回転と移動が求まる(FR3.3)
  - ずれが、変換後の対応点どうしの距離の平均(mm)になる(FR3.4)
  - 点は基準、動かす、の順に交互にしか受け付けない(FR3.2)
  - 最後に選んだ点から1つずつ取り消せる(FR3.5)
  - 1 cm以内の点と、一直線に近い3点は拒否され、理由が返る(FR3.5)
  - つないであるスキャンは動かすスキャンに選べない(FR3.1)
  - スキャンを戻すと、後からそれにつないだスキャンも戻る。全部を一度に戻せる(FR3.6)
  - 正解の対応点でA-B、B-C、C-Dとつなぐと、全スキャンが共通の座標にそろう(FR3.7)
  - A-BとC-Dを先につなぐと、B-Cがつなげないことと理由の文が返る(R-10)
  - manifestと大きさが合わないバイナリはエラーになり、ファイル名が入る(R-05)
- [ ] **Step 8:ビューアの画面を実装する** — `site/index.html`、`site/css/style.css`、`site/js/viewer.js`、`site/js/main.js` を作る。Three.js(0.170.0)はjsDelivrからimport mapで読み込み、OrbitControlsでマウスとタッチの回転・拡大・移動をする。(FR2.1〜FR2.5, FR3.1〜FR3.7, NFR1, NFR2)
  - 起動時にすべてのスキャンを保存された座標のまま表示する(FR2.1)
  - スキャンごとの表示チェックボックス(FR2.2)、RGBと反射強度の切り替え(FR2.4)、点サイズのスライダー(FR2.5)
  - 位置合わせパネル:基準と動かすスキャンの選択、「次に選ぶ点」の案内(例:基準の点 2/3)、取り消し、ずれの表示、スキャンごとの戻すボタンと全部戻すボタン
  - 点の選択はクリックとタップの両方。選ぶ側のスキャンだけを当たり判定の対象にし、タッチのときは当たり判定を広げる。選んだ点に番号付きの小さな球を出す
  - 画面幅が狭いとき(スマホ)は、パネルを下に畳めるようにして3D表示を広く取る
  - 操作できる要素に `data-testid` を付ける
  - 読み込み失敗やルール違反のメッセージを画面に出す
- [ ] **Step 9:既定の設定でデータを作る** — `uv run --project datagen pcgen --config datagen/config.toml --out site/data` を実行し、表示された点数を `code-summary.md` に記録する。印を置けなかった場合は、スキャナの位置を調整して作り直し、調整内容を記録する。(FR1, NFR3, NFR5)
- [ ] **Step 10:GitHub Pagesの公開設定** — `.github/workflows/pages.yml` を作る。`main` へのpushと手動実行で、`site/` をそのままGitHub Pagesに公開する(ビルドなし)。秘密情報は使わない。(FR4, NFR4)
- [ ] **Step 11:手元での動作確認** — `python3 -m http.server 8000 --directory site` でビューアを開き、PCのブラウザで表示・切り替え・位置合わせが動くことを確かめる手順を `code-summary.md` に書く。この環境からブラウザ操作はできないため、実際の確認は依頼者が行う。(NFR2)
- [ ] **Step 12:記録** — `code-summary.md` に作ったファイル、決めたこと、テストの結果、手動確認の手順(PCとスマホ)、公開の手順を書き、`traceability.json` を作る。
- [ ] **Step 13:レビュー指摘の修正(依頼者の依頼で R-01〜R-04)** — 修正後、ビューアのテストを実行し、`code-summary.md` を更新する。
  - R-01:起動に失敗したときに赤い帯で知らせる。`index.html` に通常のスクリプトを置き、モジュールの読み込み失敗(Three.jsを取れない等)を受け取って帯を出す。`main()` の `new PointViewer(...)` を try/catch で囲み、「3D表示を始められませんでした(WebGL)」と理由を同じ帯に出す。(FR2.1, NFR1)
  - R-02:スキャンごとの「戻す」を押したら、ずれの表示(`lastResult`)も消す。(FR3.4, FR3.6)
  - R-03:スマホでパネルを畳んでいるときも、見出しの行に「次に選ぶ点」と最後のメッセージ(拒否の理由やずれ)を1行で出す。(FR3.2, FR3.5, NFR1)
  - R-04:`loader.js` の `checkEntry` でスキャン名を英数字・`_`・`-` の1〜16文字に限り、合わないときはファイル名と理由付きのエラーにする。一覧の行は `textContent` で組み立てる。これを確かめるテストを `tests/viewer/loader.test.js` に足す。(FR2.2, R-05 の読み込みエラー)
- [x] **Step 14:再レビューの指摘 R-06 の修正(依頼者の依頼)** — `site/index.html` の通常のスクリプトで、`script` 要素の読み込み失敗に加えて、`window` に届く起動直後の例外(Three.js の中の例外、import map 非対応で `three` を解決できない等)も受け取り、画面がまだ「読み込み中…」のときだけ赤い帯に理由(`event.message`)を出す。帯の文言は「画面の部品(Three.js など)を読み込めませんでした」のように、どの部品か決めつけない言い方にする。修正後、ビューアのテストを実行し、`code-summary.md` を更新する。(FR2.1, NFR1)

## Assumptions

- `yaw_deg`(Step 4、`config.py` と `scanner.py`):スキャナの水平方向の向き。要件にはないが、各スキャンの座標軸がそろったままだと、位置合わせが平行移動だけになり、向きを合わせる体験を確かめられないため加える(要件レビューのR-03)。
- Nodeは、このPCに入っていないため、uvでPythonのパッケージ `nodejs-wheel` として一時的に使う。PCへのNodeのインストールはしない。
- 公開はGitHub Actionsで行う。既存のリモート(origin)のリポジトリをそのまま使い、リポジトリを公開にする操作と、Pagesの設定(ソースをGitHub Actionsにする)は依頼者が行う。公開先アカウントの最終決定は未決事項のまま。
- 生成したデータ(`site/data/`)と正解(`datagen/out/ground_truth.json`)はリポジトリに入れる。ページでデータを読むためと、作り直さずに同じデータを確かめられるようにするため。正解は公開ページからは参照しない。

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "org",
  "ordering": "implement each applicable testable layer, then write and run that layer's tests.",
  "scope": "poc",
  "test_strategy": "minimal",
  "project_type": "greenfield",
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
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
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
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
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
  "input_sha256": "sha256:97bdefa0b0dfb6681c9f98e73e805644f4626c8f85c567117b7e777775aad8b5",
  "contract_sha256": "sha256:5b658c44eb383d5747fa81753fb83939c48af9b94d9994160fbfa50ef3dd5240"
}
```
