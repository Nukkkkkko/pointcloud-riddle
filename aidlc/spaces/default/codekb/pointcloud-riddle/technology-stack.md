# Technology Stack

版は、Python は `datagen/uv.lock`、JavaScript は `package.json`(固定)、Three.js は `site/index.html` の import map による。依存の向きと用途は [dependencies.md](dependencies.md)。

## 言語と実行環境

| 領域 | 言語・環境 | 根拠 |
|---|---|---|
| データ生成 | Python 3.12(`requires-python = ">=3.12,<3.13"`) | `datagen/pyproject.toml` |
| ビューア | JavaScript(ES モジュール、ビルドなし、ブラウザ)。WebGL が必要 | `site/js/*.js`、`site/index.html` |
| ビューアのテスト・検査 | Node.js(手元と CI では uv 経由の `nodejs-wheel` が用意) | `.github/workflows/pages.yml`、`README.md` |
| 設定 | TOML(`tomllib`、標準ライブラリ) | `datagen/config.toml`、`config.py` |
| データ | 独自のバイナリ + JSON(`manifest.json`、`ground_truth.json`) | [api-documentation.md](api-documentation.md) |

## Python のライブラリ

| 名前 | 版(uv.lock) | 用途 |
|---|---|---|
| numpy | 2.5.5 | 配列計算(スキャン、印の配置) |
| open3d | 0.20.0 | OBJ の読み込み、`RaycastingScene` によるレイキャスト。手元の Linux では `libusb-1.0-0` と `libgomp1`、CI では `libegl1`/`libgl1`/`libgomp1` が要る |
| pillow | 13.0.0 | テクスチャ画像の読み込み(既定の設定では使わない) |
| pytest | 9.2.0(dev) | テスト |
| ruff | 0.17.6(dev。`pyproject.toml` は `>=0.17.6`) | 検査と整形(行の長さ120) |
| hatchling | 版は固定せず | ビルド(`[build-system]`) |

パッケージ管理は **uv**(`uv sync --project datagen --locked`)。

## JavaScript のライブラリ

| 名前 | 版 | 用途 |
|---|---|---|
| three | 0.170.0(CDN、jsDelivr。`three/addons/` は `OrbitControls`) | 描画 |
| eslint | 10.16.0(dev) | 検査(`@eslint/js` の推奨) |
| @eslint/js | 10.0.1(dev) | 〃 |
| globals | 17.15.0(dev) | `browser` と `node` の globals |
| prettier | 3.10.2(dev) | 整形(単引用符、120桁) |
| node:test | Node 組み込み | ビューアのテスト |

`package.json` は `"type": "module"`、`private: true`。`package-lock.json` はコミット済み(`.gitattributes` で差分を折りたたむ)。`three` は npm の依存ではなく、`node_modules` にもない(CDN のみ)ので、テストは Three.js に触れない。

## ビルドと実行の道具

| 目的 | コマンド(リポジトリのルートで) |
|---|---|
| データを作る | `uv run --project datagen pcgen --config datagen/config.toml --out site/data` |
| ビューアを開く | `python3 -m http.server 8000 --directory site` |
| Python のテスト | `uv run --project datagen pytest datagen/tests` |
| ビューアのテスト | `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` |
| 検査と整形の確認 | `ruff check`/`ruff format --check`(`datagen`)、`npm run lint`、`npm run format:check` |

## CI/CD と公開

GitHub Actions(`.github/workflows/pages.yml`):`ubuntu-latest`、`actions/checkout@v4`、`astral-sh/setup-uv@v10.4.1`、`actions/upload-pages-artifact@v3`、`actions/configure-pages@v5`、`actions/deploy-pages@v4`。公開先は GitHub Pages(静的)。サーバー、データベース、クラウドの資源はない。

## 対象物と資産

- モデル:Kenney の Holiday Kit 2.0(ツリー+トナカイ、CC0)、Keenan Crane の Spot(CC0)。出典は各 `datagen/assets/*/SOURCE.md`。
- テクスチャ:`datagen/assets/holiday/Textures/colormap.png`(既定の設定では使わない。色はスキャナのベース色)。
