# Dependencies

外部ライブラリの一覧と版は [technology-stack.md](technology-stack.md) にある。ここでは、依存の向きと、部品どうしの約束を記す。

## 内部の依存(Python、`pcgen`)

```text
cli      -> config, export, markers, mesh, scanner
export   -> markers (Marker), scanner (ScanResult)
markers  -> scanner (ScanResult)
scanner  -> mesh (Target)
mesh     -> (外部のみ)
config   -> (標準ライブラリのみ)
```

- 循環はない。`cli` だけが全体を組み立てる。
- 外部:`numpy`(全部)、`open3d`(`mesh`、`scanner`、`markers`)、`pillow`(`mesh`)。`config.py` は標準ライブラリ(`tomllib`、`dataclasses`、`re`、`math`)だけ。

## 内部の依存(JavaScript、`site/js/`)

```text
main     -> loader, session, viewer
session  -> align
viewer   -> three, three/addons/controls/OrbitControls.js   (CDN)
loader   -> (なし)
align    -> (なし)
```

- 循環はない。`session` と `align` と `loader` は、描画にも DOM にも依存しない(Node で直接テストできる)。
- `viewer.js` だけが Three.js に依存する。`main.js` は DOM(`document.getElementById`)に依存し、読み込み時に `main()` を実行する。

## 部品どうしの約束(ファイル経由)

| 書く側 | 読む側 | 約束 | 二重に持つ場所 |
|---|---|---|---|
| `pcgen.export`(`site/data/`) | `viewer.loader` | バイナリのレイアウト(位置→色→反射強度、1点16バイト)、`manifest.json` の項目、スキャン名の規則 | `export.py` と `loader.js` が別々に実装し、`tests/viewer/loader.test.js` と `datagen/tests/test_markers_export.py` が別々に確かめる |
| `pcgen.export`(`datagen/out/`) | `datagen/trials/it1_views.py`、`it1_view3d.py`(確かめ用) | 同じバイナリのレイアウトと `ground_truth.json` | `it1_views.read_scan`(`it1_view3d.py` が再利用) |
| `config.toml` | `pcgen.config`、`datagen/tests/test_markers_export.py`、`pages-workflow` | 項目名と既定の値 | テストが既定の値を直接検査している(点数の範囲 `POINT_RANGES`、`marker_radius_m is None`、スキャナの値) |
| スキャン名の規則 `[A-Za-z0-9_-]{1,16}` | `config.py`、`loader.js` | 画面の部品名、`data-testid`、ファイル名に使うため | 2か所 |

## 実行時の外部依存

- ビューアの実行時:`cdn.jsdelivr.net`(Three.js 0.170.0)。通信ができないと、`site/index.html` の通常のスクリプトが赤い帯を出す。
- データ生成の実行時:システムのライブラリ(open3d 用。CI は `libegl1`、`libgl1`、`libgomp1` を apt で入れる)。

## 開発・CI の依存

- uv(Python と依存を用意)、`nodejs-wheel`(uv 経由の Node)、npm(`npm ci`)。
- GitHub Actions の各アクション([technology-stack.md](technology-stack.md))。`checkout@v4` と `upload-pages-artifact@v3` は Node.js 20 向けで警告が出る(`docs/progress.md` に既出)。

## 注意(セキュリティの観点)

- `uv.lock`(`--locked`)と `package-lock.json`(`npm ci`)で版を固定している。Three.js は CDN から版固定で読み込むが、完全性のハッシュ(`integrity`)は付けていない(`site/index.html` の import map)。
- 依存の脆弱性の自動検査(Dependabot など)の設定はない。
