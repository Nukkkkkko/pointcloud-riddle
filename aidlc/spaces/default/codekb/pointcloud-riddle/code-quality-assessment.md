# Code Quality Assessment

## 概要の評価

| 観点 | 評価 | 根拠 |
|---|---|---|
| 命名の明確さ | good | 日本語の docstring とコメントで意図と要件番号を書く。名前は具体的 |
| 関数の大きさ | fair | 多くは30行以内。`scanner.scan`(約50行)、`markers._place_junction`、`main.js` の `start()`(約140行)は長い |
| エラー処理 | good | 用途別の例外、項目名と値を含む文、境界(ファイル、manifest、書き出し先)で検査。`cli.main` が受けて終了コード1 |
| テストの質 | good(`main.js`、`viewer.js` を除く) | 要件番号つき、境界・異常系あり、`assert True` のようなものなし |
| 重複 | fair | manifest の約束が `export.py` と `loader.js` で二重(意図的) |
| ドキュメント | good | README、`docs/concept.md`、`docs/progress.md`、ソースの docstring。変更後の同期は人が行う |

## テスト

- **Python**(pytest 9.2.0):`test_scanner.py` 20、`test_mesh_config.py` 23、`test_markers_export.py` 22。実行は `uv run --project datagen pytest datagen/tests`。`test_markers_export.py` の既定の設定の部分は、本物のモデル(約1,632三角形)で1回だけ生成して共有する。印の配置は合成した箱(`cube_scans`、`CUBE_CONFIG`)で確かめる。
- **JavaScript**(`node:test`):`align.test.js` 8、`session.test.js` 10、`loader.test.js` 6。生成データには頼らず、固定の正解変換(`tests/viewer/helpers.js`)から対応点を作る。
- **ない部分**:`main.js`(画面の組み立て、タップの処理)と `viewer.js`(描画、`pickPoint`、タッチ)の自動テストがない。WebGL と DOM が要るため。スマホのタッチ選択は、依頼者がブラウザの開発者ツールで手で確かめる。
- **カバレッジ**:計測の設定はない(`pytest-cov`、`c8` なし)。`org.md` の poc の既定(新規テストの下限なし、既存のテストは通す)に沿う。
- **再現性**:同じ設定と種で同じバイト列になることを、テストが確かめている(`test_same_config_gives_identical_bytes_and_logs_the_counts`、揺らしの再現性、束の大きさに依存しないこと)。

## 検査と整形

| 道具 | 設定 | CI |
|---|---|---|
| Ruff(検査と整形) | `datagen/pyproject.toml`(行の長さ120) | `ruff check datagen`、`ruff format --check datagen` |
| ESLint | `eslint.config.js`(`@eslint/js` の推奨) | `npm run lint` |
| Prettier | `.prettierrc.json`(単引用符、120桁)、`.prettierignore` | `npm run format:check` |

型検査(mypy など)はない。Python は型ヒントを書いている。

## CI/CD

`.github/workflows/pages.yml`:検査 → テスト → データ生成 → 束づくり → (main のみ)公開。権限は `contents: read`、公開ジョブだけ `pages: write` と `id-token: write`。秘密情報は使わない。

## 技術的負債と、イテレーション2に関わる指摘

イテレーション2(段1)が触る面を先に挙げる。根拠の場所は括弧内。

1. **印を設定で1つずつ指定できない**(`config.py` の `marker_radius_m`、`markers.py` の `place_markers`):接合部ごとに3か所を乱数で探す自動配置で、場所・形・大きさ・色・本物かダミーか、型抜きの方向、反射強度だけで見せるかを書けない。色の丸以外の形(スート、星)も `pcgen` にない(`painted` と型抜き関数は `datagen/trials/twr_marksplan.py` にだけある)。
2. **中心の点を、公開の形式で運べない**(`export.manifest_entry`、`loader.checkEntry`/`loadOne`):`manifest.json` にも、バイナリ(1点16バイトで固定、全体のバイト数も検査)にも、中心の点の項目がない。`checkEntry` は余分なキーを拒否しないので、`manifest.json` に足すことは読み込みを壊さない。バイナリのレイアウトを変えるなら、`offsets` の検査と `loader.test.js` と `test_markers_export.py` を同時に直す。
3. **正解ファイルに本物/ダミーの区別がない**(`export.write_ground_truth`):`markers` は `junction`、`index`、`color`、`center` だけ。公開する `manifest.json` に本物/ダミーを入れると答えが漏れるので、区別は正解ファイル側にだけ持つ必要がある。
4. **印の色塗りが色を上書きする**(`markers._paint`):印の色は `ScanResult.colors` を直接書き換える。印のあるスキャンでは「全点がベース色」にならないので、`test_every_point_has_the_scanner_base_color` が既定の設定に印を足すと合わなくなる。
5. **既定の設定が印を持たないことを、テストが固定している**(`test_default_config_values_match_the_requirements` の `marker_radius_m is None`、`test_no_markers_are_placed_by_the_default_config`)。点数の範囲 `POINT_RANGES`(NFR1)も、印を足した後の値で確かめ直す必要がある。
6. **位置合わせに判定がない**(`session.js` の `#apply`):6点そろうと、ずれの大きさに関係なく変換を確定し、`errorMm` を返すだけ。境の値との比較、失敗したときの選んだ組・スキャンの位置の扱いは未実装(要件の段階で決める)。
7. **段の流れを持たない**(`session.js`、`main.js`):基準と動かすスキャンを読者が選ぶ前提(`base-select`、`moving-select`)。最初はTとSだけ表示、つながったらAを出す、という流れはない。`main.js` は全スキャンを表示し、一覧の行も全員分作る(`main.js:74-101`)。TとSがつながるまでAの行を出さない、という要件は、一覧の組み立てを変える必要がある。
8. **点の選択が、中心の点を優先しない**(`viewer.js` の `pickPoint`):当たり判定の中で、一番手前から5cm以内の最も近い頂点を返す。`docs/progress.md` の「作り込みで直すこと」と同じ指摘(スマホで指の中心から離れた点が選ばれる可能性。コードからの推測で、未検証)。中心の点を選ぶ処理は、この関数か、その呼び出し側(`main.js` の `onTap`)に足す。反射強度でだけ見える印の中心は、RGB 表示では吸い付けない(段2以降)。
9. **`main.js` と `viewer.js` が自動テストの外にある**:段の流れや当たり判定をここに足すと、確かめる手段は手で見ることになる。描画に依存しない規則(判定、段の状態)を `session.js` 側か新しいモジュールに置けば、Node のテストで確かめられる。

その他の負債:
- **`datagen/trials/`**:テストなし、引数を直接読む使い捨て。`it1_views.read_scan` が、書き出しの形式の読み方を重複して持つ(形式を変えたら直す)。
- **仮の値が定数として残るもの**:`markers.py` の条件(入射角70°、間隔15%、最小の角20°、重心のずれ4mm など)、`viewer.js` の当たり判定(10/14/28px、5cm)、`INTENSITY_FULL_SCALE = 204`。設定ファイルの値にする決まり(「仮の値は設定ファイルに」)は、スキャナ・色・種・揺らし・ノイズでは守られているが、これらの定数は守られていない(`docs/progress.md` の「試作で仮に決めた値の調整」に既出)。
- **GitHub Actions の版**:`checkout@v4`、`upload-pages-artifact@v3` は Node.js 20 向けで警告が出る。
- **旧い試作の残り**:`datagen/assets/spot/` はいまの既定では使わない。
- **ライセンス未定**(`docs/progress.md`、保留中)。
- **Three.js の完全性ハッシュなし**(`site/index.html`)。
