## Developer Code Scan Results

対象: `pointcloud-riddle`(単一リポジトリ、プロジェクトルート)。HEAD は `037ea893bdb1f9fb39fce1819586fe56201a5b40`。実行日 2026-12-08。範囲は poc、深さ Minimal。

### Scan Coverage
- **Analyzed deeply**:
  - `datagen/src/pcgen/`(`cli.py`、`config.py`、`mesh.py`、`scanner.py`、`markers.py`、`export.py`、`__init__.py`)
  - `datagen/config.toml`、`datagen/pyproject.toml`
  - `datagen/tests/`(`helpers.py`、`test_markers_export.py`、`test_mesh_config.py`、`test_scanner.py`)
  - `datagen/trials/`(`twr_layout.py`、`twr_marksplan.py`、`twr_stats.py`)
  - `site/index.html`、`site/js/`(`loader.js`、`main.js`、`viewer.js`、`session.js`、`align.js`)
  - `tests/viewer/`(名前と構成を確認。`helpers.js` は全文、各テストは題名と固定データを確認)
  - `.github/workflows/pages.yml`、`package.json`、`README.md`、`CLAUDE.md`、`.gitignore`
  - `docs/concept.md` の「決定した案」、`docs/progress.md` の「イテレーション1」「3つのスキャンにする試し」「最小版で作るもの」「対象物を替える場合に直すこと」
  - `datagen/assets/holiday/SOURCE.md`、`datagen/assets/holiday/tree_with_reindeer.mtl`、`datagen/assets/spot/SOURCE.md`
- **Skimmed only**:
  - `datagen/assets/holiday/tree_with_reindeer.obj`(`o`/`usemtl`/`mtllib` 行と、`v`/`f`/`vt` 行の数だけ数えた。頂点921、三角形1,632、UV116)
  - `site/css/style.css`(行数のみ。見た目の定義)
  - `datagen/uv.lock`(主要ライブラリの版だけ確認)
  - `docs/concept.md` のうち「決定した案」以外、`docs/progress.md` のうち上記以外(試しの記録)
  - `docs/images/`(試しの画像5枚。名前だけ)
- **Left out**:
  - `datagen/.venv/`(依存フォルダ。`datagen/` 内の `pyproject.toml`/`uv.lock` が隣にある)
  - `datagen/.pytest_cache/`、`**/__pycache__/`(キャッシュ。`.gitignore` にも `__pycache__/` あり)
  - `datagen/out/`、`site/data/`(生成データ。`.gitignore` で除外。中身は開いていない)
  - `datagen/assets/spot/*.obj`、`datagen/assets/holiday/reindeer.obj`、`datagen/assets/*/*.png`(大きなモデル・画像は名前のみの棚卸し)
  - `.claude/`、`aidlc/`、`aidlc.settings.json`、`.gitignore` の AI-DLC 区画(AI-DLC 本体)

### Packages Found
- `pcgen`(`datagen/src/pcgen`)— CLI + ライブラリ — Python 3.12 — 対象物のメッシュを仮想スキャンし、点群バイナリ・manifest・正解ファイルを書く(`pcgen = pcgen.cli:main`)
- `datagen/tests`— テスト — Python/pytest — pcgen の単体・結合テスト(`helpers.py` は合成の立方体と平面)
- `datagen/trials`— 使い捨てスクリプト — Python — 企画用の試し(`pcgen` の一部ではない、テストなし)
- `site`— 静的ビューア — JavaScript(ES modules)+ Three.js 0.170.0(CDN の import map)— 点群表示と3組の対応点による位置合わせ。ビルドなし
- `tests/viewer`— テスト — JavaScript/`node --test` — ビューアの計算部分(`align.js`、`session.js`、`loader.js`)のテスト

### Build System
- **Type**: Python は uv + hatchling(`datagen/pyproject.toml`、`uv.lock`)。ビューアはビルドなし(`package.json` は `{"type":"module","private":true}` だけ)
- **Config Files**: `datagen/pyproject.toml`、`datagen/uv.lock`、`datagen/config.toml`(データ生成の設定)、`package.json`、`.github/workflows/pages.yml`
- **Build Dependencies**: `site/` は `datagen` の出力(`site/data/`)を実行時に fetch で読む。公開時は CI が `pcgen` を実行してから `site/` を Pages に出す

### APIs Discovered
- CLI `pcgen --config <toml> --out <dir> [--ground-truth <path>]` — `datagen/src/pcgen/cli.py` — 1コマンド、終了コード0/1
- ファイル形式(HTTP API ではない):`site/data/manifest.json` + `scan_<名前>.bin`、`ground_truth.json` — `datagen/src/pcgen/export.py` が書き、`site/js/loader.js` が読む(正解ファイルはビューアが読まない)
- Python 関数の公開面:`load_config`/`parse_config`、`load_target`/`fit_to_scale`、`build_scene`/`scan`/`yaw_matrix`、`place_markers`、`write_scans`/`write_ground_truth`(内部ライブラリ。外部へ公開しない)
- ブラウザ側:`loadScans`、`AlignSession`、`PointViewer`、`fitRigidTransform` など(ES モジュールの内部境界)

### Frameworks & Libraries
- open3d — 0.20.0(`uv.lock`)— メッシュ読み込み、`RaycastingScene` によるレイ当て
- numpy — 2.5.5 — 配列計算
- pillow — 13.0.0 — テクスチャ(PNG)読み込み
- pytest — 9.2.0(dev)— テスト
- Three.js — 0.170.0(`site/index.html` の import map、jsdelivr CDN)— 描画、OrbitControls
- Node.js 組み込みの `node:test` — ビューアのテスト(CI では `uv run --no-project --with nodejs-wheel node --test` で Node を用意)
- Python は `>=3.12,<3.13` に固定

### Test Coverage
- **Test Directories**: `datagen/tests/`(pytest)、`tests/viewer/`(node:test)
- **Test Frameworks**: pytest 9.2.0、`node:test`
- **Coverage Config**: absent(カバレッジ計測の設定なし)

### Code Quality Indicators
- **Linting**: なし(ruff、eslint、prettier、formatter の設定ファイルなし)
- **CI/CD**: `.github/workflows/pages.yml`(データ生成テスト、ビューアテスト、既定設定でのデータ生成、Pages 用の束づくり。デプロイは main のみ)
- **Documentation**: `README.md`(構成、動かし方、テスト)、`docs/concept.md`、`docs/progress.md`、各モジュール先頭に日本語の docstring/コメント。モデルごとの `SOURCE.md`

### Technical Debt Signals
- `TODO`/`FIXME`/`noqa`/`eslint-disable` は検索したが0件。
- `pcgen` が Spot とテクスチャ前提:`pyproject.toml` の description、`__init__.py` の docstring、`cli.py` の argparse の説明が「Spotを仮想スキャン」のまま。
- `datagen/trials/` の3本は使い捨て品質(テストなし、`sys.argv` 直読み、`twr_layout.py` と `twr_marksplan.py` で冒頭約80行が重複)。
- 点がどの物(ツリーかトナカイか)のものかを `ScanResult` が持たない(`scanner.py` の `ScanResult`、`scan()`)。`hit["primitive_ids"]` は色の計算にだけ使い、結果に残さない。
- `site/js/viewer.js` の `INTENSITY_FULL_SCALE = 204` は、`scanner.py` の `REFLECTANCE = 0.8`(0.8×255)と数値で結ばれた暗黙の結合。

## Handoff Summary
- **Intent-relevant finding**: データ生成の流れは `cli.generate()`(`datagen/src/pcgen/cli.py` 37-47行)に集約されている。
  1. `load_target` がメッシュとテクスチャを読み、`fit_to_scale` が最長辺を `length_m` に拡大し、**モデル全体(ツリー+トナカイ)の水平の外枠の中心を原点**、底面を y=0 にそろえる(`mesh.py` 28-42行)。ツリーの軸は原点から約 0.51m(z ≈ −0.513)ずれる(`docs/progress.md`。`SOURCE.md` ではツリー軸が元の (0,0)、トナカイが z=1.175)。
  2. `scanner_pose`(`cli.py` 18-24行)は、`position = [distance·cos(az), height, distance·sin(az)]`。az はx軸からz軸の向きに測る。基準はその原点(=モデル全体の外枠の中心)。
  3. `yaw_deg` を省くと `SeedSequence(seed).spawn(3)[0]` から `uniform(0,360)` で決める(`make_poses`。乱数の流れは [0]=yaw、[1]=ノイズ、[2]=印)。傾きなし(Y軸まわりの yaw だけ)。
  4. `scan()`(`scanner.py` 102-148行)は全方位に格子状にレイを撃つ(仰角は極を含まず、`step_deg` 刻みで段を作り、レイの角度の揺らしはない)。色は `_texture_colors` が当たった三角形の UV を重心座標で補間してテクスチャを引く。反射強度は `0.8·cosθ·(2.5/距離)²` を 0〜255 に丸める。全部の面が同じ反射率。ノイズは距離方向に σ=`noise_sigma_m` の正規乱数。点はスキャナ座標(`local_dirs·ノイズ入り距離`)で持つ。`exact_world` と `normals_world` はノイズなしの共通座標(印の配置用)。
  5. `place_markers(scene, scans, length_m, marker_radius_m, marker_rng)` は `cli.py` 46行で**無条件に**呼ばれ、隣り合うスキャンの組(接合部 A-B、B-C、…)ごとに3か所に丸い印を置き、`scan.colors` を直接塗り替える。色は12色のパレット(最大5台、接合部4つ)。印が置けないと `MarkerPlacementError`。
  6. `write_scans`(バイナリ+manifest)と `write_ground_truth`(各スキャンの回転・移動と各印の中心)を書く。正解ファイルの既定の出力先は `<config のフォルダ>/out/ground_truth.json` で、`.gitignore` 済み。ビューア(`loader.js`)は manifest とバイナリだけを読み、正解ファイルは読まない。
- **Risks / follow-up**: イテレーション1で触る箇所と、いまのコードがそれに合わない点。
  - **スキャナ名**:`config.py` の `_scanner_name` は並び順で A、B、C…を機械的に付ける(26台まで)。A、S、T のような名前は、いまの設定では書けない(`ScannerSpec.name` は設定から取らない)。`loader.js` の名前の規則は `^[A-Za-z0-9_-]{1,16}$`。`main.js` は manifest の並びをそのまま「つなぐ順番」として `AlignSession` に渡す。
  - **スキャナ位置の基準**:いまはモデル全体の外枠の中心。ツリーの軸から測るには、`fit_to_scale` か `scanner_pose` を変える必要がある(`progress.md` のタスク2)。
  - **テクスチャ必須**:`config.parse_config` は `object.texture` を必須とし、`load_target` はテクスチャ画像が読めないとエラーにする。ベース色を塗る場合でも、`holiday` のモデルは `colormap.png` を持つので、そのまま通る。UV 必須の検査も `load_target` にある(`tree_with_reindeer.obj` はUV116あり)。
  - **印の設定が必須**:`marker.radius_m` は `parse_config` が必須として検査する(`_positive(marker, "radius_m", "marker")`)。印を置かない設定でも、この項目を省くと `ConfigError` になる。
  - **`generate()` の戻り値が `(scans, markers)`**:`cli.report()` と `write_ground_truth` が markers を前提にしている。markers が空でも動くが、`MIN_SCANNERS = 2` の検査は3台で通る。
  - **三角形の物の区別**:`tree_with_reindeer.obj` は `o tree-decorated-snow`(材質 `colormap`)と `o reindeer`(材質 `colormap.001`)の2つの物で、Open3D の `triangle_material_ids` はツリー1、トナカイ2(`SOURCE.md`、`twr_stats.py`)。`RaycastingScene` の `primitive_ids` は三角形の並びと同じ(`progress.md` が確認済み)。`scan()` はこの番号を結果に残していない。
  - **`length_m`**:2.29にすると拡大は実質なし(`fit_to_scale` は最長辺で割る)。
  - **既定設定に頼るテスト**(下の表):`datagen/tests/test_markers_export.py` の `config`/`spot_run` フィクスチャと、`test_cli_writes_files_and_prints_counts`、`test_binary_and_manifest_match_the_documented_layout`、`test_scan_count_follows_the_scanner_list_and_positions_change_the_result`、`test_five_scans_use_all_twelve_colors_and_six_scans_are_refused` が、`datagen/config.toml`(Spot、4台、A〜D、印9個)を直接使う。`test_scanner.py`、`test_mesh_config.py`、`helpers.py`、および立方体を使う `test_no_common_visible_surface_*`、`test_too_many_scans_*`、`test_cli_reports_errors_*` は、既定の設定にも Spot にも頼らない。
  - **ビューアのテスト**(`tests/viewer/`)は、A〜D と固定の `GROUND_TRUTH`(`helpers.js`)を使い、生成データには頼らない。名前を A、S、T に替えても、データ生成側が変わるだけではビューアのテストは壊れない。
  - **CI**(`pages.yml`)は `datagen/config.toml` を既定のまま `pcgen` に渡す。設定を替えるとテストと公開用データが同時に替わる。
  - **`datagen/trials/`**:`twr_stats.py` はまとめたOBJの物ごとの頂点の範囲と、元のトナカイとの倍率・回転・移動を出す。`twr_layout.py` は A・S・T の3台を置き(距離3.5m、高さ1.0m、刻み0.15°を揺らす簡易スキャン、視野は軸方向±30°・仰角−25〜30°)、影・星・スートを描く。`twr_marksplan.py` は印を置ける場所を数えて1枚の絵にする。使い回せる部分は `mini_scan`、`sees`、`coverage`、`painted`、`spade`/`heart`/`diamond`/`club`/`star`。
  - **点数の基準**:`progress.md` の A 12,519、S 16,668、T 16,446 は `mini_scan`(視野を絞った簡易スキャン)での値。`pcgen` の全方位スキャンは視野の外にレイを撃つが、ツリーとトナカイは視野内に収まるので、ツリーの点数は同程度になる見込み(未確認)。
