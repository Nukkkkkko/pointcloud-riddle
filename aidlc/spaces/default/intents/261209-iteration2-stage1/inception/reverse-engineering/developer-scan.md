## Developer Code Scan Results

### Scan Coverage
- **Analyzed deeply**:
  - `datagen/src/pcgen/` (`__init__.py`、`cli.py`、`config.py`、`export.py`、`markers.py`、`mesh.py`、`scanner.py`)
  - `datagen/config.toml`、`datagen/pyproject.toml`
  - `site/js/` (`main.js`、`session.js`、`viewer.js`、`loader.js`、`align.js`)、`site/index.html`
  - `datagen/tests/` (`helpers.py`、`test_markers_export.py`、`test_mesh_config.py`、`test_scanner.py`):テストの名前と構成を全件、印と書き出しの部分は本文まで
  - `tests/viewer/` (`helpers.js`、`align.test.js`、`loader.test.js`、`session.test.js`):テストの名前と構成を全件、読み込みと位置合わせの部分は本文まで
  - `.github/workflows/pages.yml`、`package.json`、`eslint.config.js`、`.prettierrc.json`、`.prettierignore`、`.gitattributes`、`.gitignore`(プロジェクト自身の部分)
  - `README.md`、`CLAUDE.md`、`docs/concept.md`(冒頭)、`docs/progress.md`(イテレーション1・2の節、作り込みで直すこと)
- **Skimmed only**:
  - `datagen/trials/`(`it1_view3d.py`、`it1_views.py`、`twr_layout.py`、`twr_marksplan.py`、`twr_stats.py`):冒頭の説明文と主な関数名だけ。`twr_marksplan.py` の型抜き関数(`spade`、`heart`、`diamond`、`club`、`star`)と `painted` を確認
  - `site/css/style.css`(先頭の変数定義のみ)
  - `datagen/assets/`(`SOURCE.md`、`License.txt` の読み取りと、ファイルの一覧)。`.obj`、`.mtl`、`.png` の中身は開いていない
  - `docs/images/`(ファイル名のみ)、`datagen/uv.lock`、`package-lock.json`(主要な版の確認だけ)
- **Left out**:
  - `site/data/`、`datagen/out/`(生成データ。`.gitignore` で除外)
  - `node_modules/`、`datagen/.venv/`、`__pycache__/`、`.pytest_cache/`、`.ruff_cache/`(依存・キャッシュ。未開封)
  - `.claude/`、`aidlc/`(AI-DLC 本体と記録)。`.gitignore` の AI-DLC の区画と `.claude/` の行は、プロジェクトの規則として扱わない(`aidlc.settings.json` も AI-DLC の設定なので対象外)

### Packages Found
- `pcgen` — Python パッケージ(`datagen/src/pcgen/`、hatchling でビルド、コマンド `pcgen`) — Python 3.12 — モデルを仮想スキャンして点群データ(バイナリ、manifest.json、正解ファイル)を作る
  - `cli.py` — Controller/エントリ — 設定の読み込み、スキャン、印の配置、書き出しの流れの組み立て。`generate`、`report`、`main`
  - `config.py` — Configuration/Model — TOML の読み込みと検証。`Config`、`ScannerSpec`、`ConfigError`
  - `mesh.py` — Service — OBJ とテクスチャの読み込み、実寸に拡大、物(`o` の行)ごとの三角形の振り分け。`Target`、`load_target`
  - `scanner.py` — Service — 全方位レイキャスト。`ScannerPose`、`ScanResult`、`scan`、`split_by_objects`
  - `markers.py` — Service — **隣り合うスキャンの組(接合部)ごとに、3か所を自動で選び、スキャンの色を球状に塗る**。`place_markers`、`Marker(junction, index, color, center)`、`PALETTE`(12色)
  - `export.py` — Repository 相当 — バイナリ、manifest.json、トナカイ用ファイル、正解ファイルの書き出し
- `site/js/` — ブラウザの ES モジュール(ビルドなし) — JavaScript — 公開するビューア
  - `main.js` — Controller — 画面の組み立てと、パネルの操作、`PointViewer` と `AlignSession` の結びつけ。`main()` は読み込み時に自動実行
  - `session.js` — Service(描画に依存しない) — `AlignSession`。位置合わせの操作ルール
  - `align.js` — Utility — 剛体変換(Kabsch法、自前の3x3特異値分解)、ずれ(mm)、最小の角
  - `viewer.js` — View — `PointViewer`(Three.js)。描画、点サイズ、色切り替え、点の選択、選んだ点の印
  - `loader.js` — Repository 相当 — `loadScans`、`LoadError`。manifest とバイナリの読み込みと検証
- `site/index.html`、`site/css/style.css` — Static/Asset — 画面の殻(パネル、赤い帯、import map)
- `datagen/trials/` — Utility(使い捨て) — 企画の検討と確かめ用のスクリプト5本。`pcgen` の一部ではなく、テストもない
- `datagen/assets/` — Static/Asset — モデルとテクスチャ(Spot と、ツリー+トナカイ)

### Build System
- **Type**: Python は uv + hatchling(`pyproject.toml`、`uv.lock`)。JavaScript はビルドなし(ES モジュールを直接配信)で、npm は検査と整形の道具だけ
- **Config Files**: `datagen/pyproject.toml`、`datagen/uv.lock`、`datagen/config.toml`、`package.json`、`package-lock.json`、`eslint.config.js`、`.prettierrc.json`、`.prettierignore`、`.github/workflows/pages.yml`
- **Build Dependencies**: `pcgen` が `site/data/`(バイナリと manifest.json)を作り、`site/` が実行時にそれを `fetch` する。`datagen/out/`(正解ファイル、トナカイの点)は `site/` に入れない。CI では `pcgen` の実行がデプロイ用の束づくりの前にある

### APIs Discovered
- コマンドライン(`pcgen`) — `datagen/src/pcgen/cli.py` — 引数3(`--config`、`--out`、`--ground-truth`)。終了コード 0/1
- 設定ファイル(TOML) — `datagen/config.toml`、検証は `config.py` — テーブル `object`、`scan`、`marker`(任意)、`[[scanner]]`(2台以上)。**`marker` は `radius_m` の1項目だけで、印を1つずつ書く項目はない**
- 書き出しの形式(バイナリ + `manifest.json`) — `export.py` と `loader.js` が同じ約束を二重に持つ — `manifest.json` は `{scans: [{name, file, count, offsets: {position, color, intensity}}]}`。バイナリは 位置 float32x3xN、色 uint8x3xN、反射強度 uint8xN(1点16バイト)。**印の中心の点を表す項目はない**
- 正解ファイル(`datagen/out/ground_truth.json`) — `export.write_ground_truth` — `scans[{name, rotation, translation}]`、`markers[{junction, index, color, center}]`。**どれが本物の組か(ダミーか)を示す項目はない**
- トナカイ用の書き出し(`datagen/out/reindeer_<名前>.bin`、`reindeer_manifest.json`) — 形はスキャンと同じ。`cli.main` が、正解ファイルのフォルダが `--out` の中にならないことを確かめて止める(NFR3)
- Python の内部 API — 主な公開関数:`load_config`、`parse_config`、`generate`、`place_markers`、`scan`、`split_by_objects`、`write_scans`、`write_excluded`、`write_ground_truth`
- JavaScript のモジュール API — `loadScans(baseUrl, fetchFn)`、`AlignSession`(`selectBase`、`selectMoving`、`expectedPick`、`pickPoint`、`undo`、`reset`、`resetAll`、`isComplete`、`stuckMessage`)、`PointViewer`(`setScans`、`setVisible`、`isVisible`、`setColorMode`、`setPointSize`、`setTransform`、`setPickMarkers`、`pickPoint`、`onTap`)、`align.js` の `fitRigidTransform`、`meanErrorMm` など
- HTTP のエンドポイント — なし(静的配信のみ)

### Frameworks & Libraries
- numpy — 2.5.5(uv.lock) — 配列計算
- open3d — 0.20.0 — メッシュの読み込み、`RaycastingScene` によるレイキャスト
- pillow — 13.0.0 — テクスチャ画像の読み込み
- pytest — 9.2.0(dev) — データ生成のテスト
- ruff — 0.17.6(dev) — Python の検査と整形(行の長さ120)
- hatchling — ビルド(`pyproject.toml` の `build-system`)
- three — 0.170.0(`site/index.html` の import map、jsDelivr CDN から。バージョン固定)— 描画、`OrbitControls`
- eslint 10.16.0、@eslint/js 10.0.1、globals 17.15.0、prettier 3.10.2 — `package.json`(固定)。実行時の依存ではない
- Node 組み込みの `node:test` — ビューアのテスト(Node は CI で `nodejs-wheel` が用意)

### Test Coverage
- **Test Directories**: `datagen/tests/`(pytest、`testpaths = ["tests"]`)、`tests/viewer/`(`node --test`)
- **Test Frameworks**: pytest 9.2.0、`node:test` + `node:assert/strict`
- **Test counts**: Python は `test_scanner.py` 20、`test_mesh_config.py` 23、`test_markers_export.py` 22(パラメータ化あり)。JavaScript は `align.test.js` 8、`session.test.js` 10、`loader.test.js` 6。`main.js`、`viewer.js` のテストはない(DOM と WebGL が要るため)
- **Coverage Config**: absent(カバレッジの計測設定はない。`org.md` の既定どおり poc は新規テストの下限なし)
- 構成の要点:`test_markers_export.py` は、既定の設定で本物のモデルを1回生成してモジュールで共有する(`built` fixture)。印の配置は合成した箱で確かめる。`tests/viewer/helpers.js` は A〜D の固定の正解変換を持ち、生成データには頼らない

### Code Quality Indicators
- **Linting**: Python は Ruff(`pyproject.toml`、行の長さ120)。JavaScript は ESLint(`eslint.config.js`、`@eslint/js` の推奨、`site/js` はブラウザ、`tests/viewer` は Node の globals)
- **Formatting**: Python は `ruff format`、JavaScript は Prettier(`.prettierrc.json`:単引用符、120桁。`.prettierignore` は `site/data/`)
- **CI/CD**: `.github/workflows/pages.yml`。順に Ruff 検査、Ruff 整形確認、`npm ci`、ESLint、Prettier の確認、pytest、`node --test`、`pcgen` でデータ生成、`upload-pages-artifact`。push(main、develop)とプルリクエスト、手動で動き、公開は main の push のみ
- **Documentation**: README(構成、手元での動かし方、テスト、公開の流れ)、docs/concept.md と docs/progress.md(日本語)。ソースの docstring とコメントが日本語で詳しい(設計理由と要件番号 FRx、Rx、NFRx を含む)

### Technical Debt Signals
- `markers.py` の印は、**接合部(隣り合うスキャンの組)ごとの自動配置**で、設定に印を1つずつ書く仕組みがない。形(丸以外)、大きさ、中心の点、本物/ダミーの区別、反射強度だけで見せる指定がない(`markers.py:137-179`、`config.py` の `marker_radius_m`)。`MarkerPlacementError` の色不足の条件(接合部が4つまで)も自動配置の前提
- `markers._paint` が `ScanResult.colors` を球状に直接書き換える。印の色と、スキャナのベース色の区別が、書き出し後には残らない(`datagen/tests/test_markers_export.py` の `test_every_point_has_the_scanner_base_color` は、印なしの既定の設定が前提)
- 印の中心の点は、manifest にもバイナリにもない。ビューアが中心を知る手段がない(`export.py` の `manifest_entry`、`loader.js` の `checkEntry` がオフセットを厳密に検査する。余分なキーは拒否しない)
- 正解ファイルの `markers` に、本物の組かダミーかの項目がない
- `AlignSession.#apply` は、ずれの大きさに関係なく変換を適用して確定する(`session.js:143-164`)。判定(境の値)も、失敗時の巻き戻しもない
- `AlignSession` は基準と動かすスキャンを人が選ぶ前提(`selectBase`、`selectMoving`、`main.js` の `base-select`、`moving-select`)。「最初はTとSだけ」「つながったらAを出す」という段の流れは持たない
- `viewer.pickPoint` は、当たり判定の中で、一番手前から奥行き5cm以内の、ポインタにいちばん近い点を返すだけ。中心の点を優先する処理がない(`viewer.js:182-205`)。`docs/progress.md` の「作り込みで直すこと」と同じ指摘(スマホのずれは未検証の推測)
- `main.js` が全スキャンを表示し、スキャン一覧の行を全員分作る。段階的な表示の切り替えがない(`main.js:74-101`、`viewer.setScans`)
- `manifest.json` の約束(バイト位置、点の並び)を `export.py` と `loader.js` が別々に持ち、二重に検査している。変えるときは両方と、`tests/viewer/loader.test.js`、`datagen/tests/test_markers_export.py` を同時に直す
- 既定の設定(`config.toml`)は `[marker]` を持たず、テストが「印は置かない」ことを確かめている(`test_default_config_values_match_the_requirements` の `marker_radius_m is None`、`test_no_markers_are_placed_by_the_default_config`)。イテレーション2で既定の設定に印を足すと直す必要がある
- `datagen/trials/` はテストなし、コマンドラインの引数を直接読む使い捨て。`painted`(型抜きの塗り)は `twr_marksplan.py` にだけあり、`pcgen` には入っていない
- `site/index.html` の `viewport` meta と、スマホ用の `matchMedia('(max-width: 700px)')` でのパネルの畳み込みはあるが、タッチ操作の自動テストはない
- GitHub Actions の `checkout@v4`、`upload-pages-artifact@v3` は Node.js 20 向けで警告が出る(`docs/progress.md` に既出)
- `uv.lock` は `--locked` で使うが、`package-lock.json` は `npm ci` で使う。どちらもコミット済み。`.gitattributes` で `package-lock.json` と `aidlc/**` は差分を折りたたむ

## Handoff Summary
- **Intent-relevant finding**: イテレーション2が触る面は次のとおり。
  - データ生成側:`pcgen.markers.place_markers`(`markers.py:152`)は接合部ごとの自動配置で、`Config.marker_radius_m`(`config.py`)だけが印の設定。`cli.generate`(`cli.py:71-72`)が `[marker]` のあるときだけ呼ぶ。印の色は `ScanResult.colors` を直接塗り替える。`Marker` は `junction, index, color, center`。書き出しは `export.manifest_entry`(中心の点の項目なし)と `write_ground_truth`(`markers` に `junction/index/color/center`、本物/ダミーなし)
  - ビューア側:`loader.checkEntry` が `offsets` を厳密に検査し、`loadOne` がバイト数を厳密に比べる。`AlignSession` は基準・動かすを人が選び、3組で必ず適用する(判定なし)。`viewer.pickPoint` は中心の点を持たない。`main.js` は全スキャンを最初から表示する
- **Risks / follow-up**:
  - manifest の形を変えるなら、`export.py`、`loader.js`、`loader.test.js`、`test_markers_export.py` の `read_scans` / レイアウトのテスト、`datagen/trials/it1_views.py` の `read_scan`(`it1_view3d.py` も使う)を同時に直す必要がある
  - 既定の設定に印を足すと、`test_default_config_values_match_the_requirements`、`test_no_markers_are_placed_by_the_default_config`、`test_every_point_has_the_scanner_base_color`、`POINT_RANGES` の点数の範囲が影響を受ける
  - 乱数の分け方(`SeedSequence(seed).spawn(4)`:向き、ノイズ、印、揺らし)は、同じ設定で同じバイト列を返す約束(テストあり)。印の配置を足しても、他の乱数の流れを変えない
  - 正解ファイルとトナカイの点は、`--out`(公開する出力先)に書かない約束(NFR3)。印の本物/ダミーの区別は、公開する manifest に入れると答えが漏れるので、正解ファイル側にだけ書く必要がある
  - 反射強度でだけ見える印の中心は、RGB 表示のとき吸い付けない、という注意が `docs/progress.md` にある(段2以降。このイテレーションでは扱わない)
  - 色の見え方の違いへの対応は、このイテレーションの範囲外
