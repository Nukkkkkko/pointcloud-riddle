# Component Inventory

各コンポーネントの見出しは、`reverse-engineering-timestamp.md` の `analyzed.components` と一致させている。依存の向きは [dependencies.md](dependencies.md)、公開された面は [api-documentation.md](api-documentation.md)、問題点は [code-quality-assessment.md](code-quality-assessment.md)。

## データ生成(`datagen/src/pcgen/`)

### pcgen.cli

`cli.py`(118行)。コマンドの入口と、生成の流れの組み立て。
- `scanner_pose(spec, yaw_deg)`:設定のスキャナを共通座標の位置(`[距離·cos(方位), 高さ, 距離·sin(方位)]`)と向きにする。
- `make_poses(config)`:`yaw_deg` を省いたスキャナの向きを、`SeedSequence(seed).spawn(4)[0]` から決める。
- `generate(config)`:乱数を4つに分け(向き、ノイズ、印、揺らし)、`load_target` → `build_scene` → スキャナごとに `scan` と `split_by_objects` → **`marker_radius_m` があるときだけ `place_markers`**(`cli.py:71-72`)。`(残したスキャン, 外したスキャン, 印)` を返す。外す物を除いて点が0なら `RuntimeError`。
- `report`、`main`:点数・印の色の表示、エラーを `エラー: …` にして終了コード1、正解ファイルの出力先の検査(NFR3)。
- 依存:`config`、`export`、`markers`、`mesh`、`scanner`。

### pcgen.config

`config.py`(198行)。TOML の読み込みと検証。`ScannerSpec(name, azimuth_deg, distance_m, height_m, yaw_deg, color)`、`Config`(`marker_radius_m: float | None`、`anchor`、`exclude` を含む)、`ConfigError`、`parse_config`、`load_config`。`MIN_SCANNERS = 2`、名前は `[A-Za-z0-9_-]{1,16}`。印の設定は `[marker].radius_m` の1項目だけ。

### pcgen.mesh

`mesh.py`(157行)。`Target(mesh, texture, triangle_objects, object_names)`、`MeshError`、`read_object_layout`(OBJ の `o`/`f` 行から物の名前と三角形ごとの物の番号。三角形以外の面は止める)、`fit_to_scale`(最長辺を `length_m` に、底面を高さ0、`anchor` の物の水平の外形の中心を原点に)、`load_target`(ファイルの有無、三角形の数の一致、UV の有無、`anchor`/`exclude` の名前を検査)。

### pcgen.scanner

`scanner.py`(211行)。仮想スキャン。
- `ScannerPose(name, position, yaw_deg)`(`rotation` は Y軸まわり)、`ScanResult`(`points`:スキャナ座標のノイズあり、`colors`、`intensity`、`exact_world`:ノイズなしの共通座標、`normals_world`、`object_ids`。`to_world()`、`select(mask)`)、`split_by_objects`、`yaw_matrix`、`build_scene`、`scan`。
- レイは仰角の段ごとに格子+一様な揺らし(±`jitter_deg`)。1回に最大 `MAX_RAYS_PER_CHUNK = 400,000` 本。極は含めない。
- 色:`base_color` があれば全点をその色に、なければ UV 補間でテクスチャ。反射強度:`0.8·cosθ·(2.5/距離)²` を 0〜255 に丸める。

### pcgen.markers

`markers.py`(179行)。**接合部(隣り合うスキャンの組)ごとの印の自動配置**(`place_markers`、`markers.py:152`)。
- `PALETTE`(12色)、`MARKERS_PER_JUNCTION = 3`、条件の定数(入射角70°以内、3か所は体長の15%以上離す、三角形の最小の角20°以上、他の接合部の印から半径の3倍以上、重心のずれ4mm以内、印あたり最低10点、見える許容5mm)。
- 候補は、両方のスキャナから見え入射角の浅い表面の点を乱数で並べたもの(`_candidates`)。3点の組を探し(`_triples`)、`_marker_is_clean` で確かめ、`_paint` で両方のスキャンの色を**球状に直接塗り替える**。
- `Marker(junction, index, color, center)`。`MarkerPlacementError`:置けない場所と直し方を日本語で返す。接合部が4つを超える(スキャン6つ以上)と色不足で止まる。
- 物(ツリー/トナカイ)の区別や、形(丸以外)、反射強度だけで見せる指定は持たない。

### pcgen.export

`export.py`(106行)。`scan_to_bytes`、`manifest_entry`、`write_scans`(バイナリと `manifest.json`)、`write_excluded`(`reindeer_*.bin` と `reindeer_manifest.json`)、`write_ground_truth`(各スキャンの回転・移動、各印の `junction/index/color/center`)、`ExportError`。形式は [api-documentation.md](api-documentation.md)。

## 設定・資産

### config.toml

`datagen/config.toml`(61行)。既定の設定:ツリーとトナカイのモデル、`length_m = 2.29`、`anchor = "tree-decorated-snow"`、`exclude = ["reindeer"]`、`angular_step_deg = 0.15`、`jitter_deg = 0.075`、`noise_sigma_m = 0.002`、`seed = 42`、`[[scanner]]` 3台(Red 90°/yaw 25、Green 135°/yaw 140、Blue 225°/yaw 290、距離3.5m、高さ1.0m)。**`[marker]` はコメントアウトされている**。CI の `pages-workflow` と `datagen-tests` の `test_markers_export.py` が、この設定を直接使う。

### assets

`datagen/assets/holiday/`(`tree_with_reindeer.obj` ほか。出典 `SOURCE.md`、CC0)と `datagen/assets/spot/`(試作の Spot。いまの既定では使わない)。`tree_with_reindeer.obj` は `o tree-decorated-snow` と `o reindeer` の2つの物を持つ(三角形 1,632、ツリー762、トナカイ870。`SOURCE.md` の記載)。中身は開いていない。

## テスト・試し

### datagen-tests

`datagen/tests/`(pytest)。`helpers.py`(合成の `box_target`、`two_boxes_target`、`pose`、`grid_residuals` など)、`test_scanner.py`(20)、`test_mesh_config.py`(23)、`test_markers_export.py`(22)。`test_markers_export.py` の既定の設定の部分は、本物のモデルで1回生成して共有する(モジュールの fixture)。印は合成した箱で確かめる(`test_markers_are_placed_only_when_the_config_has_a_marker_section` ほか)。

### datagen-trials

`datagen/trials/`。使い捨てのスクリプト5本。`pcgen` の一部ではなく、テストもない。
- `it1_views.py`(108行):生成データと正解ファイルから4つの視点の PNG を描く。`read_scan`(`it1_view3d.py` も使う)。
- `it1_view3d.py`(71行):正解の変換で重ねて、Open3D の3Dの窓で見る(`--scans`、`--reindeer`)。
- `twr_layout.py`(303行)、`twr_marksplan.py`(336行)、`twr_stats.py`(66行):置き方と印の置ける場所の検討。`twr_marksplan.py` に型抜き関数(`star`、`heart`、`spade`、`diamond`、`club`)と、型抜きで塗る `painted` がある(`pcgen` には入っていない)。

## ビューア(`site/`)

### viewer.loader

`site/js/loader.js`(85行)。`loadScans`、`LoadError`。`manifest.json` とバイナリの検証つき読み込み(`checkEntry`、`loadOne`)。Three.js に依存しない。

### viewer.main

`site/js/main.js`(216行)。画面の組み立て。`main()` を読み込み時に実行。`PointViewer` を作り、`loadScans` の後に `start()` で、スキャンごとの行(表示チェック、状態、戻すボタン)、基準・動かすの `select`、取り消し・全部戻す、色の切り替え、点サイズ、タップ(`viewer.onTap`)を `PointViewer` と `AlignSession` に結ぶ。表示名は `スキャン ${name}`。manifest の並びを「つなぐ順番」にする。パネルの畳み込み(幅700px以下では最初から畳む)。

### viewer.viewer

`site/js/viewer.js`(262行)。`PointViewer`(Three.js)。スキャナ座標のまま描き、スキャンごとに `group.matrix` を持つ。RGB と反射強度(`intensityColor`、`INTENSITY_FULL_SCALE = 204`)の切り替え、点サイズ(初期0.02)、表示/非表示、`pickPoint`(当たり判定)、`setPickMarkers`(番号つきの球。基準 `0x00e5ff`、動かす `0xff4081`)、タップ判定(`#watchTaps`)、`#frameAll`(全体が収まる視点)。再描画は `needsRender` のときだけ。

### viewer.session

`site/js/session.js`(178行)。`AlignSession`。基準と動かすスキャンの選択、3組(`PAIRS_REQUIRED`)の対応点を「基準、動かす」の順に受け付けるルール、つなぎ済み(`connections`:`{ base, moving, errorMm }`)の管理、`undo`、`reset`、`resetAll`、`isComplete`、`stuckMessage`。1cm 以内の点と、最小の角が10°未満の3点は拒否する。**成功/失敗の判定はなく**、6点そろうと必ず確定してずれ(mm)を返す。

### viewer.align

`site/js/align.js`(185行)。3組の対応点から剛体変換を求める(Kabsch 法、3x3 の対称行列の Jacobi 法を使った自前の特異値分解)。`meanErrorMm`、`minTriangleAngleDeg`、変換の合成・逆変換・適用。3点が一直線に近いと `Error`。

### site-shell

`site/index.html`(122行)、`site/css/style.css`(262行)。パネル(表示:スキャン一覧、色モード、点サイズ。位置合わせ:基準・動かすの選択、次に選ぶ点、取り消し・全部戻す、ずれ、メッセージ)、赤い帯の読み込みエラー(`window` の `error` を拾う通常のスクリプト)、Three.js 0.170.0 の import map(jsDelivr)。`data-testid` を主な部品に付けている。

### viewer-tests

`tests/viewer/`(`node --test`)。`align.test.js`(8)、`session.test.js`(10)、`loader.test.js`(6)、`helpers.js`(A〜D の固定の正解変換 `GROUND_TRUTH`、`JUNCTION_POINTS`、`makeTransform`、`localPoint`、`assertClose`)。生成データには頼らない。`session.test.js` は A〜D の4つのスキャン名を使う。

## CI

### pages-workflow

`.github/workflows/pages.yml`(87行)。`astral-sh/setup-uv@v10.4.1`、`libegl1`/`libgl1`/`libgomp1` の追加、`uv sync --locked`、Ruff の検査と整形の確認、`npm ci`、ESLint、Prettier の確認、`pytest datagen/tests`、`node --test`、`pcgen` で `site/data` を作る、`upload-pages-artifact@v3`。`deploy` ジョブは main の push のみ(`needs: build`)。
