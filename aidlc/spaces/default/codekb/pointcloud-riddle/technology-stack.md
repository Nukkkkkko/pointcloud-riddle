# Technology Stack

| 領域 | 技術 | 版 | 出どころ |
|---|---|---|---|
| データ生成の言語 | Python | `>=3.12,<3.13` | `datagen/pyproject.toml` |
| パッケージ・ビルド | uv、hatchling | uv は CI で `astral-sh/setup-uv@v10.4.1`。hatchling は版指定なし | `pyproject.toml`、`pages.yml` |
| 点群計算 | numpy | 2.5.5 | `datagen/uv.lock` |
| メッシュ・レイ当て | open3d(`RaycastingScene`、`o3d.t.geometry`) | 0.20.0 | `datagen/uv.lock` |
| 画像 | pillow | 13.0.0 | `datagen/uv.lock` |
| データ生成のテスト | pytest | 9.2.0(dev) | `datagen/uv.lock` |
| 設定 | TOML(標準ライブラリ `tomllib`) | - | `datagen/config.toml` |
| ビューアの言語 | JavaScript(ES modules、ビルドなし) | - | `site/js/`、`package.json`(`"type":"module"`) |
| 3D 描画 | Three.js(`OrbitControls` を含む) | 0.170.0(jsdelivr の CDN、import map) | `site/index.html` |
| ビューアのテスト | `node:test`(Node.js は `nodejs-wheel` を uv が一時的に用意) | 版指定なし | `pages.yml`、`README.md` |
| CI/CD | GitHub Actions、GitHub Pages | `actions/checkout@v4`、`actions/upload-pages-artifact@v3`、`actions/configure-pages@v5`、`actions/deploy-pages@v4` | `.github/workflows/pages.yml` |
| 対象物のモデル | OBJ + MTL + PNG | Kenney Holiday Kit 2.0(CC0)、Spot(CC0) | `datagen/assets/*/SOURCE.md` |

## 補足

- Python の版は `>=3.12,<3.13` に固定。依存は `uv.lock` で固定し、CI は `uv sync --locked` で入れる。
- open3d は、CI の Ubuntu で `libegl1`、`libgl1`、`libgomp1` が要る(`pages.yml`)。
- ビューアは Three.js をリポジトリに含めず CDN から読む。オフラインでは動かない。
- 静的解析・整形のツール(ruff、eslint、prettier など)は入れていない([code-quality-assessment.md](code-quality-assessment.md))。
- 依存の使われ方は [dependencies.md](dependencies.md)。
