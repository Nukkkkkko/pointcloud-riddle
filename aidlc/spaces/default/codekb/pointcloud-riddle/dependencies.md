# Dependencies

## 外部の依存

| 依存 | 使う場所 | 用途 |
|---|---|---|
| numpy | `scanner`、`markers`、`mesh`、`export`、`cli`、テスト、trials | 配列計算、乱数(`default_rng`、`SeedSequence`) |
| open3d | `mesh`、`scanner`、`markers`、テスト、trials | OBJ の読み込み、`RaycastingScene` のレイ当て、`TriangleMesh` |
| pillow | `mesh`、テスト、trials | テクスチャ PNG の読み込み |
| pytest(dev) | `datagen/tests/` | テスト |
| Three.js 0.170.0(CDN) | `viewer.js` | 描画、`OrbitControls`、`Raycaster` |
| Node.js(`nodejs-wheel`、テスト時のみ) | `tests/viewer/` | `node --test` の実行 |

版は [technology-stack.md](technology-stack.md)。標準ライブラリ:`tomllib`、`argparse`、`dataclasses`、`json`、`pathlib`、`math`。

## 内部の依存(`pcgen` のモジュール)

```
cli     -> config, export, markers, mesh, scanner
export  -> markers (Marker 型), scanner (ScanResult 型)
markers -> scanner (ScanResult 型)
scanner -> mesh (Target 型)
mesh    -> (外部のみ)
config  -> (外部のみ)
```

循環はない。`export` は `markers.Marker` を型としてだけ使うため、印を置かなくても動く(markers が空の一覧)。

## 内部の依存(ビューア)

```
main    -> loader, session, viewer
session -> align
viewer  -> three (外部)
align   -> (なし)
loader  -> (なし)
```

循環はない。`align.js`、`session.js`、`loader.js` は Three.js に依存しない。

## 層をまたぐ依存(約束)

- **バイナリ形式と manifest**:`export.py`(書く)と `loader.js`(読む)が、名前・個数・バイト位置を共有する。どちらかを変えると、もう一方も変える。テストは別々(`test_binary_and_manifest_*` と `loader.test.js`)で、両者をつなぐテストはない。
- **反射強度の最大値**:`scanner.py` の `REFLECTANCE = 0.8`(最大 0.8×255 = 204)と、`viewer.js` の `INTENSITY_FULL_SCALE = 204`。
- **データの置き場**:`site/js/main.js` の `DATA_URL = 'data'` と、CI の `--out site/data`、`pages.yml` の公開対象 `site`。
- **設定とテスト・CI**:`datagen/config.toml` が、`test_markers_export.py` と `pages.yml` の両方から既定として読まれる。
- **スキャン名**:`config._scanner_name`(A、B、C…)→ manifest の `name` → `loader.js` の名前の規則 → `main.js` の画面の部品名・`data-testid`。
- **ドキュメント**:`datagen/assets/holiday/SOURCE.md` の倍率・回転・移動と、`trials/twr_stats.py`(値の出どころ)。

## 実行時の外部通信

ビューアは jsdelivr(Three.js)と、自分のサイトの `data/` だけに通信する。データ生成は通信しない。
