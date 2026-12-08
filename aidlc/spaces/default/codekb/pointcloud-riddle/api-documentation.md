# API Documentation

HTTP や RPC の API はない。外に見える面は、コマンド、設定ファイル、ファイル形式の3つ。ライブラリ内部の関数は [component-inventory.md](component-inventory.md)。

## CLI `pcgen`

`datagen/src/pcgen/cli.py` の `main(argv)`。リポジトリのルートで `uv run --project datagen pcgen --config datagen/config.toml --out site/data`。

| 引数 | 必須 | 意味 |
|---|---|---|
| `--config <path>` | はい | 設定ファイル(TOML)。中のパスは、このファイルのあるフォルダからの相対 |
| `--out <dir>` | はい | バイナリと `manifest.json` の出力先 |
| `--ground-truth <path>` | いいえ | 正解ファイルの出力先。省くと `<設定のフォルダ>/out/ground_truth.json` |

標準出力:スキャンごとの点数、合計、印ごとの `接合部 A-B 印1: RGB(...)`。`ConfigError`、`MeshError`、`MarkerPlacementError`、`ExportError`、`RuntimeError` は `エラー: <理由>` を標準エラーに出して終了コード1。成功は0。

## 設定ファイル `datagen/config.toml`

`config.py` の `parse_config` が検証する。不正は項目名つきの `ConfigError`。

| キー | 型・条件 | 現在の値 | 備考 |
|---|---|---|---|
| `seed` | 整数(省略時0) | 42 | yaw を省いたスキャナの向き、ノイズ、印の乱数の種 |
| `[object] mesh` | 文字列(必須) | `assets/spot/spot_triangulated.obj` | UV つき三角形メッシュ |
| `[object] texture` | 文字列(必須) | `assets/spot/spot_texture.png` | PNG。**省略不可** |
| `[object] length_m` | 0より大きい(必須) | 1.5 | 最長辺の実寸 |
| `[scan] angular_step_deg` | 0より大きく10以下(必須) | 0.1 | 角度の刻み |
| `[scan] noise_sigma_m` | 0以上(省略時0) | 0.002 | 距離のノイズの標準偏差 |
| `[marker] radius_m` | 0より大きい(必須) | 0.03 | **省略不可**(印を置かない設定でも検査される) |
| `[[scanner]]` | 2台以上、26台まで(必須) | 4台(方位0/90/180/270、距離2.5、高さ1.0) | 書いた順に A、B、C…の名前が付く。名前は設定から指定できない |
| `[[scanner]] azimuth_deg` | 数値(必須) | | x 軸から z 軸の向き |
| `[[scanner]] distance_m` | 0より大きい(必須) | | 水平距離。基準はモデル全体の外枠の中心 |
| `[[scanner]] height_m` | 数値(必須) | | 高さ(y) |
| `[[scanner]] yaw_deg` | 数値(省略可) | 省略 | 省くと seed から決める |

## 出力ファイルの形式

### `scan_<名前>.bin`(スキャンごと)

リトルエンディアン、点数を N として次の順(合計 16N バイト):

| 並び | 型 | バイト位置 |
|---|---|---|
| 位置(x, y, z の順に点ごと) | float32 × 3N | 0 |
| 色 RGB | uint8 × 3N | 12N |
| 反射強度 | uint8 × N | 15N |

位置は**スキャナ座標**(スキャナの位置が原点、yaw だけ回った座標)。共通座標への変換は 共通 = 回転 @ スキャナ座標 + 移動(移動 = スキャナの位置)。

### `manifest.json`

```json
{"scans": [{"name": "A", "file": "scan_A.bin", "count": 12345,
            "offsets": {"position": 0, "color": 148140, "intensity": 185175}}]}
```

`scans` の並びが、スキャナの並び(A、B、C…)。`export.manifest_entry` が書く。

### `ground_truth.json`(ビューアは読まない)

```json
{"scans": [{"name": "A", "rotation": [[3x3]], "translation": [x, y, z]}],
 "markers": [{"junction": "A-B", "index": 0, "color": [r, g, b], "center": [x, y, z]}]}
```

`markers` は `place_markers` の結果。印を置かなければ空の配列になる。

## ビューアが読む側の契約(`site/js/loader.js`)

`loadScans(baseUrl, fetchFn)` は `<baseUrl>/manifest.json` を読み、次を検査して `LoadError`(ファイル名と理由つき)にする:

- `scans` が空でない配列。
- 各 `name` が `^[A-Za-z0-9_-]{1,16}$`(画面の部品名と `data-testid` に使うため)、`file` が文字列。
- `count` が0以上の整数、`offsets` が `{position: 0, color: 12*count, intensity: 15*count}` と一致。
- バイナリの長さが `15*count + count` に一致。

戻り値:`[{name, count, positions: Float32Array, colors: Uint8Array, intensity: Uint8Array}]`。`main.js` はこの並びを `AlignSession` の名前の並び(つなぐ順番)として使う。データの置き場は固定で、`DATA_URL = 'data'`(`site/data/`)。

## ブラウザ内の主な内部 API

| モジュール | 公開物 |
|---|---|
| `align.js` | `fitRigidTransform`(Kabsch 法)、`meanErrorMm`、`minTriangleAngleDeg`、`composeTransforms`、`invertTransform`、`applyTransform`、`identityTransform` |
| `session.js` | `AlignSession`(`selectBase`、`selectMoving`、`pickPoint`、`undo`、`reset`、`resetAll`、`isComplete`、`stuckMessage`、`getTransform`)、`PAIRS_REQUIRED = 3`、`MIN_POINT_SEPARATION_M = 0.01`、`MIN_TRIANGLE_ANGLE_DEG = 10` |
| `viewer.js` | `PointViewer`(`setScans`、`setVisible`、`setColorMode`、`setPointSize`、`setTransform`、`setPickMarkers`、`pickPoint`、`onTap`)、`intensityColor` |
| `loader.js` | `loadScans`、`LoadError` |
