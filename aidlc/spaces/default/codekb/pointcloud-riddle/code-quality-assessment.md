# Code Quality Assessment

## 概観

| 観点 | 評価 | 根拠 |
|---|---|---|
| 命名の分かりやすさ | good | 日本語の docstring と、意味のある名前、定数に名前 |
| 関数の大きさ | good | `scanner.scan`(約45行)が最長級。ほかは小さい。trials のスクリプトだけ長い(260行台の逐次スクリプト) |
| エラー処理 | good | モジュールごとの例外、入出力の境界で検査、`cli.main` で1か所で捕まえる。ビューアは `LoadError` と赤い帯 |
| テストの有無 | good(データ生成、ビューアの計算) / fair(画面) | 下の「テスト」。`main.js`、`viewer.js` の描画部分にテストなし |
| 重複 | fair | `trials/twr_layout.py` と `twr_marksplan.py` の冒頭約80行がほぼ同じ。星・スートの式も両方にある(使い捨てのため許容) |
| 不要なコード | good | `TODO`/`FIXME`/`noqa`/`eslint-disable` は0件 |

## テスト

- **データ生成**(`datagen/tests/`、pytest 9.2.0、28のテスト関数):`test_scanner.py`(10)は合成の立方体・平面でスキャンの座標系、点数、反射強度、色、ノイズを検証。`test_mesh_config.py`(拡大、読み込み、設定検証)。`test_markers_export.py`(11)は印、正解、書き出し、コマンド。
- **ビューア**(`tests/viewer/`、`node:test`):`align`(8)、`session`(10)、`loader`(6)。`main.js`、`viewer.js`(Three.js の描画、当たり判定)のテストはなく、実際のブラウザでの確認は手作業。
- **カバレッジ計測の設定はない**。
- **ビューアとデータ生成をつなぐテストはない**(バイナリ形式は、書く側と読む側で別々に検証)。

### 既定の設定(Spot・4台)に頼るテスト

`datagen/tests/test_markers_export.py`(`DEFAULT_CONFIG = datagen/config.toml`、`config` と `spot_run` はモジュールスコープのフィクスチャで、`generate(config)` を実際に走らせる):

| テスト | 頼っているもの |
|---|---|
| `test_four_scans_get_three_junctions_of_three_distinct_markers` | 名前が A〜D の4台、印9個、接合部 A-B/B-C/C-D |
| `test_three_markers_of_a_junction_are_apart_and_not_collinear` | 接合部 A-B/B-C/C-D の印、`config.length_m`(15% の間隔) |
| `test_ground_truth_transform_overlaps_same_colored_markers_within_1cm` | 印9個、印の中心が1cm以内に重なる(`place_markers` が呼ばれること) |
| `test_scan_count_follows_the_scanner_list_and_positions_change_the_result` | 先頭3台で印6個(`place_markers` が呼ばれること)、先頭のスキャナの方位を動かすと点数が変わる |
| `test_same_seed_gives_same_result` | 同じ設定を2回生成して一致(印の一覧を使うが、空でも通る) |
| `test_five_scans_use_all_twelve_colors_and_six_scans_are_refused` | `config.scanners[0]` を複製して5台・6台、印12個、`PALETTE` の12色、6台目で `E-F` のエラー |
| `test_binary_and_manifest_match_the_documented_layout` | manifest の名前が `["A","B","C","D"]`(バイナリの並びの検証は一般的) |
| `test_cli_writes_files_and_prints_counts` | `scan_D.bin` が出ること、標準出力に `スキャン A`、`A-B` |

既定の設定に頼らない:`test_scanner.py` 全部、`test_mesh_config.py` 全部(`GOOD` の辞書、`tmp_path`)、`helpers.py`、`test_markers_export.py` の `test_no_common_visible_surface_*`、`test_too_many_scans_for_the_palette_*`(立方体)、`test_cli_reports_errors_without_traceback`。

`pages.yml` も既定の設定で `pcgen` を実行する。既定の設定を替えると、上の8テストと CI の生成が同時に影響を受ける。

ビューアのテスト(`tests/viewer/`)は、固定の名前 A〜D と固定の正解変換を使い、生成データにも `datagen/config.toml` にも頼らない。

## 静的解析・整形

ruff、black、eslint、prettier などの設定はない。CI にも組み込まれていない。

## CI/CD

`.github/workflows/pages.yml`:データ生成のテスト、ビューアのテスト、既定の設定でのデータ生成、公開用の束づくり。デプロイは main への push のみ。`develop` と PR は確かめるだけ。`actions/checkout@v4` などは Node.js 20 向けで、非推奨の警告が出ている(`docs/progress.md` の「作り込みで直すこと」)。

## ドキュメント

`README.md`(構成、動かし方、テスト、公開の流れ、モデルの出典)、`docs/concept.md`(企画、決めた理由)、`docs/progress.md`(進め方、試しの結果、作り込みで直すこと)、`SOURCE.md`(モデルごと)。コードの先頭に目的と座標系の説明がある。`README.md` は「データ生成の既定の設定は、まだSpotのまま」と書く。

## 技術的負債のしるし

| しるし | 場所 |
|---|---|
| Spot 前提の文言が残る | `datagen/pyproject.toml`(description)、`datagen/src/pcgen/__init__.py`(docstring)、`cli.py`(argparse の説明)、`test_markers_export.py` の冒頭の docstring |
| 物の区別を持たない | `ScanResult`、`mesh.Target`、`markers.place_markers` |
| スキャナ名が設定から取れない | `config._scanner_name` |
| 印を置かない設定にできない | `cli.generate`(`place_markers` が無条件) |
| 基準の座標がモデル全体の外枠の中心 | `mesh.fit_to_scale`、`cli.scanner_pose` |
| 暗黙の数値の結合 | `scanner.REFLECTANCE`(0.8)と `viewer.INTENSITY_FULL_SCALE`(204) |
| 使い捨てのスクリプト(テストなし、引数を直読み、重複) | `datagen/trials/` |
| 整形・静的解析なし | リポジトリ全体 |
| 点を選ぶ当たり判定の値が仮(`PICK_RADIUS_PX`、`PICK_DEPTH_BAND_M`) | `site/js/viewer.js` |
| Three.js を CDN から読む(オフライン不可) | `site/index.html` |
