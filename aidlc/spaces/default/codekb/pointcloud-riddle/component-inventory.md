# Component Inventory

各コンポーネントの見出しは、`reverse-engineering-timestamp.md` の `analyzed.components` と一致させている。依存の向きは [dependencies.md](dependencies.md)。

## データ生成(`datagen/src/pcgen/`)

### pcgen.cli

`cli.py`(81行)。コマンドの入口と、生成の流れの組み立て。
- `scanner_pose(spec, yaw_deg)`:設定のスキャナを共通座標の位置と向きにする。位置は `[distance·cos(az), height, distance·sin(az)]`。
- `make_poses(config)`:`yaw_deg` を省いたスキャナの向きを `SeedSequence(seed).spawn(3)[0]` から `uniform(0,360)` で決める。
- `generate(config)`:`load_target` → `build_scene` → スキャナごとの `scan` → **`place_markers`(無条件、46行)**。`(scans, markers)` を返す。
- `report`、`main`:点数と印の色の表示、エラーを `エラー: …` にして終了コード1。
- 依存:`config`、`export`、`markers`、`mesh`、`scanner`。

### pcgen.config

`config.py`(129行)。TOML の読み込みと検証。`ScannerSpec(name, azimuth_deg, distance_m, height_m, yaw_deg|None)`、`Config`、`ConfigError`、`parse_config`、`load_config`。`MIN_SCANNERS = 2`。スキャナ名は並び順から自動(`_scanner_name`、26台まで)。`object.texture` と `marker.radius_m` は必須。パスは設定ファイルのフォルダからの相対。

### pcgen.mesh

`mesh.py`(61行)。`Target(mesh, texture)`、`MeshError`、`fit_to_scale`、`load_target`。`load_target` は、ファイルの有無、三角形の有無、UV の有無を検査し、テクスチャを RGB uint8 配列にして、`fit_to_scale` で実寸に拡大する。`fit_to_scale` は最長辺を `length_m` にし、底面を y=0、**モデル全体の外枠の水平の中心を原点**にそろえる(mesh を直接書き換える)。三角形の材質番号(`triangle_material_ids`)は、`Target` に引き継がれず、使われてもいない。

### pcgen.scanner

`scanner.py`(148行)。仮想スキャン。
- `ScannerPose(name, position, yaw_deg)`、`rotation`(Y軸まわり)、`yaw_matrix`。
- `ScanResult`:`points`(スキャナ座標、ノイズあり)、`colors`、`intensity`、`exact_world`、`normals_world`、`to_world()`。**三角形の番号や物の区別は持たない。**
- `build_scene`、`scan(scene, target, pose, step_deg, noise_sigma_m, rng)`:仰角・方位とも `step_deg` 刻みの格子状にレイを撃つ(極は含めない、角度の揺らしはない)。1回に最大 `MAX_RAYS_PER_CHUNK = 400,000` 本。
- 色:`_texture_colors` が当たった三角形の UV を重心座標で補間してテクスチャを引く(OBJ の v は上向き)。
- 反射強度:`REFLECTANCE=0.8`、`REFERENCE_DISTANCE_M=2.5` で `0.8·cosθ·(2.5/距離)²` を 0〜255 に丸める。面ごとの違いなし。
- 当たりが1つもなければ `RuntimeError`。

### pcgen.markers

`markers.py`(183行)。隣り合うスキャンの組ごとの印の自動配置。
- `PALETTE`(12色)、`MARKERS_PER_JUNCTION=3`、条件の定数(入射角70°以内、3か所は体長の15%以上離す、三角形の最小の角20°以上、重心のずれ4mm以内、印あたり最低10点など)。
- `place_markers(scene, scans, length_m, radius_m, rng)`:接合部ごとに候補(両方のスキャナから見え、入射角が浅い表面の点)を乱数で並べ、3点の組を探し、`scan.colors` を球状に**直接塗り替える**。`Marker(junction, index, color, center)` の一覧を返す。物(ツリー/トナカイ)の区別をしない。
- `MarkerPlacementError`:置けない場所と直し方を日本語で返す。接合部が4つを超える(スキャン6つ以上)と色不足で止まる。

### pcgen.export

`export.py`(86行)。`scan_to_bytes`(位置 float32、色 uint8、反射強度 uint8)、`manifest_entry`、`write_scans`(バイナリと `manifest.json`)、`write_ground_truth`(各スキャンの回転・移動、各印の中心)、`ExportError`。形式は [api-documentation.md](api-documentation.md)。

## 設定・資産

### config.toml

`datagen/config.toml`。現在は Spot(`assets/spot/spot_triangulated.obj`、`spot_texture.png`)、`length_m=1.5`、`angular_step_deg=0.1`、`noise_sigma_m=0.002`、`radius_m=0.03`、`seed=42`、スキャナ4台(方位0/90/180/270、距離2.5m、高さ1.0m、`yaw_deg` 省略)。CI の `pages.yml` と `datagen/tests/test_markers_export.py` が、この既定の設定を直接使う。

### assets

`datagen/assets/spot/`(試作の Spot)と `datagen/assets/holiday/`(本番のツリーとトナカイ)。`holiday/tree_with_reindeer.obj` は2つの物(`o tree-decorated-snow` と `o reindeer`)を持ち、頂点921、三角形1,632(ツリー762、トナカイ870)、UV116、材質は `colormap`(ツリー)と `colormap.001`(トナカイ)で、どちらも `Textures/colormap.png`(512×512、全モデル共有)を指す。トナカイは元の0.8倍で y 軸まわり−163.3°、(0.002, 0, 1.175) へ置かれ、ツリーの軸から+z方向へ1.24m。全体は 1.25×2.29×2.28m。出典は各 `SOURCE.md`(どちらも CC0)。

## テスト・試し

### datagen-tests

`datagen/tests/`(pytest)。`helpers.py`(合成の立方体 `box_target`、`pose`、`solid_texture`)、`test_scanner.py`(10テスト)、`test_mesh_config.py`(拡大、読み込み、設定検証。パラメータ化を含む)、`test_markers_export.py`(11テスト。本物の既定設定で生成する)。どのテストが Spot/4台に依存するかは [code-quality-assessment.md](code-quality-assessment.md)。

### datagen-trials

`datagen/trials/`。使い捨ての3本で、`pcgen` の一部ではなくテストもない。引数はコマンドラインから直接読む。
- `twr_stats.py`(51行):まとめた OBJ の物ごとの頂点の範囲・大きさ、三角形の材質番号の数、元の `reindeer.obj` との頂点対応から倍率・回転・移動(SVD)、ツリーの軸とトナカイの中心の位置関係を出す。
- `twr_layout.py`(263行):A・S・T の3台(距離3.5m、高さ1.0m、刻み0.15°にレイを揺らす簡易スキャン `mini_scan`、視野は軸方向±30°・仰角−25〜30°)で、ツリーの点とトナカイの点を分け、トナカイの影の奥の点を数える。影、星、スートを描く。
- `twr_marksplan.py`(283行):印(星、スート、ダミー、色の丸)を置ける場所を数えて1枚の絵にする。型抜き関数(`spade`、`heart`、`diamond`、`club`、`star`)、`painted`、`sees`、`coverage`、`greedy`。
- 共通:ツリーの点とトナカイの点は、`triangle_material_ids − 1`(ツリー0、トナカイ1)で分ける。スキャナの位置は**ツリーの軸**(ツリー頂点の外枠の中心)から測る。ベース色は A (235,110,110)、S (110,215,120)、T (90,150,235)。

## ビューア(`site/`)

### viewer.loader

`site/js/loader.js`(79行)。`loadScans`、`LoadError`。manifest とバイナリの検証つき読み込み。Three.js に依存しない。

### viewer.main

`site/js/main.js`(209行)。画面の組み立て。読み込み、スキャン一覧の行、基準・動かすの選択、取り消し・戻す、色の切り替え、点サイズ、タップの処理を `PointViewer` と `AlignSession` に結ぶ。表示名は `スキャン ${name}`。manifest の並びを「つなぐ順番」にする。

### viewer.viewer

`site/js/viewer.js`(258行)。`PointViewer`。Three.js の描画。スキャナ座標のまま描き、スキャンごとに変換行列を持つ。RGB と反射強度(`intensityColor`、最大値 `INTENSITY_FULL_SCALE=204`)の切り替え、点サイズ(初期0.02)、表示/非表示、タップで点を選ぶ(当たり判定の半径 mouse 10px、pen 14px、touch 28px)、選んだ点の番号つきの球。

### viewer.session

`site/js/session.js`(178行)。`AlignSession`。3組の対応点を「基準、動かす」の順に受け付けるルールと、つなぎ済みの管理。1cm 以内の点、一直線(最小の角10°未満)の3点は拒否。成功/失敗の判定はなく、ずれ(mm)を返すだけ。

### viewer.align

`site/js/align.js`(184行)。3組の対応点から剛体変換を求める(Kabsch 法、3×3 の特異値分解を自前で実装)。ずれの平均(mm)、三角形の最小の角、変換の合成・逆変換。

### site-shell

`site/index.html`(101行)、`site/css/style.css`(249行)。パネル(表示、位置合わせ)、赤い帯のエラー表示、Three.js 0.170.0 の import map(CDN)。

### viewer-tests

`tests/viewer/`(`node --test`)。`align.test.js`(8)、`session.test.js`(10)、`loader.test.js`(6)、`helpers.js`(A〜D の固定の正解変換 `GROUND_TRUTH`)。生成データには頼らない。

## CI

### pages-workflow

`.github/workflows/pages.yml`。uv を入れ、`libegl1`/`libgl1`/`libgomp1` を入れ、`uv sync --locked`、データ生成のテスト、ビューアのテスト、既定の設定でデータ生成(`site/data/`)、`site/` の束を作る。公開は main の push のみ(`needs: build`)。
