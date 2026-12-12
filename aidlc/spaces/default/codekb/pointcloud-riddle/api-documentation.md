# API Documentation

HTTP のエンドポイントはない。外から見える面は、(1) コマンド、(2) 設定ファイル、(3) 書き出すファイルの形式、の3つ。内部の面は Python と JavaScript のモジュール関数。

## 1. コマンド `pcgen`

`datagen/src/pcgen/cli.py`。リポジトリのルートで `uv run --project datagen pcgen --config datagen/config.toml --out site/data`。

| 引数 | 必須 | 意味 |
|---|---|---|
| `--config` | 必須 | 設定ファイル(TOML) |
| `--out` | 必須 | バイナリと `manifest.json` の出力先(公開する) |
| `--ground-truth` | 任意 | 正解ファイルの出力先。省略時は設定ファイルと同じフォルダの `out/ground_truth.json`。外したトナカイの点も同じフォルダに書く |

- 終了コード:成功 0、設定・モデル・印・書き出し・実行時のエラーは 1(`エラー: …` を標準エラーに)。
- **正解ファイルのフォルダが `--out` と同じか、その中のとき**は、何も書かずに終了コード 1(NFR3)。
- 成功時の標準出力:スキャンごとの点数(外した点数を含む)、合計、印があれば `接合部 <名前> 印<番号>: RGB(…)`。CI がこれをログに出す。

## 2. 設定ファイル(`datagen/config.toml`、検証は `config.py`)

パスは設定ファイルのフォルダからの相対。不正な値は項目名を含む `ConfigError`。

| テーブル/キー | 型・条件 | 既定の設定の値 |
|---|---|---|
| `seed` | 整数(省略時 0) | 42 |
| `object.mesh` | 文字列(必須、三角形の面だけの OBJ) | `assets/holiday/tree_with_reindeer.obj` |
| `object.texture` | 文字列(任意。省くとスキャナのベース色が必須) | 省略 |
| `object.length_m` | 0 より大きい(必須) | 2.29 |
| `object.anchor` | 物の名前(任意。原点の基準。`exclude` に入れられない) | `tree-decorated-snow` |
| `object.exclude` | 物の名前の配列(任意) | `["reindeer"]` |
| `scan.angular_step_deg` | 0 < 値 ≤ 10(必須) | 0.15 |
| `scan.jitter_deg` | 0 以上、刻み以下(省略時は刻みの半分) | 0.075 |
| `scan.noise_sigma_m` | 0 以上(省略時 0) | 0.002 |
| `marker.radius_m` | 0 より大きい。**`[marker]` テーブルがあるときだけ**印を置く | なし(置かない) |
| `[[scanner]]` | 2台以上 | 3台(Red、Green、Blue) |
| `scanner.name` | `[A-Za-z0-9_-]{1,16}`、大文字小文字を区別せず重複不可(必須) | |
| `scanner.azimuth_deg` / `distance_m` / `height_m` | 数値(`distance_m` は 0 より大きい)(必須) | 90/135/225、3.5、1.0 |
| `scanner.yaw_deg` | 数値(任意。省くと `seed` から決める) | 25/140/290 |
| `scanner.color` | 0〜255 の整数3つ(任意。`texture` がなければ必須) | 赤・緑・青系 |

**印の設定は `radius_m` の1項目だけ**。場所、形、大きさ、色、本物/ダミーを1つずつ書く項目はない([code-quality-assessment.md](code-quality-assessment.md))。

## 3. 書き出すファイルの形式(`export.py`、読む側は `site/js/loader.js`)

### 3.1 スキャンのバイナリ `scan_<名前>.bin`(`--out`、公開)

リトルエンディアン。点数 N、1点16バイト。

| 並び | 型 | バイト位置 |
|---|---|---|
| 位置(スキャナ座標、x,y,z の順に点ごと) | float32 x 3 x N | 0 |
| 色 | uint8 x 3 x N | 12N |
| 反射強度 | uint8 x N | 15N |

### 3.2 `manifest.json`(`--out`、公開)

```json
{ "scans": [ { "name": "Red", "file": "scan_Red.bin", "count": 16000,
               "offsets": { "position": 0, "color": 192000, "intensity": 240000 } } ] }
```

`loader.checkEntry` の検査:`name` と `file` が文字列、`name` が `^[A-Za-z0-9_-]{1,16}$`、`count` が0以上の整数、`offsets` が `{0, 12N, 15N}` と**完全一致**。`loadOne` はバイト数が `16N` と違えば `LoadError`。**余分なキーは拒否しない**(中心の点など新しい項目を足しても、読み込みは壊れない)。**印の中心の点を表す項目はない。**

### 3.3 `ground_truth.json`(`datagen/out/` 、非公開)

```json
{ "scans": [ { "name": "Red", "rotation": [[…3x3…]], "translation": [x, y, z] } ],
  "markers": [ { "junction": "Red-Green", "index": 0, "color": [r, g, b], "center": [x, y, z] } ] }
```

`rotation` と `translation` は「スキャナ座標 → 共通座標」(`共通 = rotation @ 点 + translation`)。`markers` は `[marker]` があるときだけ中身が入る(なければ空の配列)。**本物かダミーかの項目はない**。

### 3.4 トナカイ用(`datagen/out/`、非公開)

`reindeer_<名前>.bin` と `reindeer_manifest.json`。形は 3.1、3.2 と同じ(`file` は `reindeer_<名前>.bin`)。点が0のスキャンも、空ファイルと `count: 0` を書く。

## 4. Python の内部 API(`pcgen`)

| 関数/型 | 場所 | 契約 |
|---|---|---|
| `load_config(path) -> Config`、`parse_config(data, base_dir)` | `config.py` | 検証して `Config`(凍結 dataclass)を返す。`ConfigError` |
| `load_target(mesh_path, texture_path, length_m, anchor, exclude) -> Target` | `mesh.py` | OBJ を読み、実寸に拡大、原点と底面をそろえる。`MeshError` |
| `scan(scene, target, pose, step_deg, noise_sigma_m, rng, jitter_deg, jitter_rng, base_color) -> ScanResult` | `scanner.py` | 全方位をスキャン。点はスキャナ座標。`ScanResult` は `points`、`colors`、`intensity`、`exact_world`、`normals_world`、`object_ids` |
| `split_by_objects(result, excluded_ids) -> (残す, 外した)` | `scanner.py` | 外した点も返す |
| `place_markers(scene, scans, length_m, radius_m, rng) -> list[Marker]` | `markers.py` | 全接合部に3つずつ置き、**`scans` の色を塗り替える**。`MarkerPlacementError` |
| `Marker(junction, index, color, center)` | `markers.py` | 凍結 dataclass |
| `generate(config) -> (kept, excluded, markers)` | `cli.py` | 乱数を4つに分ける |
| `write_scans`、`write_excluded`、`write_ground_truth` | `export.py` | `ExportError` |

## 5. JavaScript の内部 API(`site/js/`)

| 関数/型 | 場所 | 契約 |
|---|---|---|
| `loadScans(baseUrl, fetchFn = fetch)` | `loader.js` | `[{ name, count, positions: Float32Array, colors: Uint8Array, intensity: Uint8Array }]`。`LoadError(file, reason)` |
| `new AlignSession(names)` | `session.js` | 2つ以上の名前。`PAIRS_REQUIRED = 3`、`MIN_POINT_SEPARATION_M = 0.01`、`MIN_TRIANGLE_ANGLE_DEG = 10` |
| `selectBase(name)`、`selectMoving(name)` | `session.js` | `{ ok: true }` か `{ ok: false, reason }`。つなぎ済みを動かすスキャンには選べない |
| `expectedPick()` | `session.js` | `{ side, scan, pair, total }` か null |
| `pickPoint(scan, point)` | `session.js` | 点は画面の座標。1cm 以内の重複と一直線は拒否。6点目で `#apply`(確定)。戻りは `{ ok, applied, base, moving, errorMm }` |
| `undo()`、`reset(name)`、`resetAll()`、`isComplete()`、`stuckMessage()`、`getTransform(name)`、`getConnection(name)`、`isConnected(name)` | `session.js` | 上記のとおり |
| `fitRigidTransform(moving, base)`、`meanErrorMm`、`minTriangleAngleDeg`、`composeTransforms`、`invertTransform`、`applyTransform`、`identityTransform` | `align.js` | 変換は `{ rotation: 3x3, translation: [3] }`。一直線で `Error` |
| `new PointViewer(container)` | `viewer.js` | `setScans`、`setVisible/isVisible`、`setColorMode('rgb'|'intensity')`、`setPointSize`、`setTransform(name, t)`、`setPickMarkers([{point, number, side}])`、`pickPoint(name, clientX, clientY, pointerType)`、`onTap` |
| `intensityColor(value)` | `viewer.js` | 反射強度を5色の段階の色にする(最大 204) |

当たり判定(`viewer.js`):`PICK_RADIUS_PX = { mouse: 10, pen: 14, touch: 28 }`、`PICK_DEPTH_BAND_M = 0.05`(一番手前から5cm以内の点のうち、ポインタにいちばん近い頂点を返す)。タップは移動8px以下・500ms 以下(`TAP_MAX_MOVE_PX`、`TAP_MAX_MS`)。
