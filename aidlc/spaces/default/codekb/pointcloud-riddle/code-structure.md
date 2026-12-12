# Code Structure

行数は 2026-12-09 時点(コミット 11614a8)。部品ごとの責務は [component-inventory.md](component-inventory.md)。

## ディレクトリの構成(人が書いたものだけ)

```text
.
├── CLAUDE.md, README.md          # 運用の決まり、構成と動かし方
├── package.json, package-lock.json, eslint.config.js, .prettierrc.json, .prettierignore   # JS の検査と整形
├── .github/workflows/pages.yml   # CI と公開
├── docs/                         # concept.md(企画)、progress.md(経過)、images/
├── datagen/                      # Python(uv + hatchling)
│   ├── pyproject.toml, uv.lock, config.toml
│   ├── src/pcgen/                # cli, config, export, markers, mesh, scanner(約970行)
│   ├── tests/                    # helpers, test_markers_export, test_mesh_config, test_scanner(約1,080行)
│   ├── trials/                   # 使い捨てのスクリプト5本(約880行)
│   └── assets/                   # holiday/(ツリーとトナカイ)、spot/(試作の牛)
├── site/                         # ビルドなしのビューア
│   ├── index.html, css/style.css
│   └── js/                       # main, session, viewer, loader, align(約920行)
└── tests/viewer/                 # node:test(約490行)
```

生成物(コミットしない):`site/data/`、`datagen/out/`。

## ファイルの分類

| 分類 | ファイル |
|---|---|
| Controller/エントリ | `datagen/src/pcgen/cli.py`(118)、`site/js/main.js`(216) |
| Model/Configuration | `datagen/src/pcgen/config.py`(198)、`datagen/config.toml`(61) |
| Service | `mesh.py`(157)、`scanner.py`(211)、`markers.py`(179)、`site/js/session.js`(178) |
| Repository 相当(入出力) | `export.py`(106)、`site/js/loader.js`(85) |
| View | `site/js/viewer.js`(262)、`site/index.html`(122) |
| Utility | `site/js/align.js`(185)、`datagen/trials/*.py`(使い捨て) |
| Static/Asset | `site/css/style.css`(262)、`datagen/assets/`、`docs/images/` |
| Test | `datagen/tests/*`、`tests/viewer/*` |
| CI | `.github/workflows/pages.yml`(87) |

## 名前と規約

- Python:snake_case、`from __future__ import annotations`、型ヒント、`@dataclass(frozen=True)`、docstring は日本語で、要件番号(FRx、Rx、NFRx)を含む。行の長さ120(Ruff)。
- JavaScript:ES モジュール、`#private` メソッド、`const`/アロー関数、単引用符、120桁(Prettier)。ファイル冒頭に日本語の1〜3行の説明。
- エラー:Python は用途別の例外(`ConfigError`、`MeshError`、`MarkerPlacementError`、`ExportError`)を作り、`cli.main` が受けて `エラー: …` を標準エラーに出す。JavaScript は `LoadError`(ファイル名と理由)と、`{ ok: false, reason }` を返す `reject` を使う。
- テスト名:日本語の文(Python は英語の関数名 + 日本語のコメント/docstring、JavaScript は日本語のテスト名 + 要件番号)。

## コードの型(パターン)

| 型 | 場所 | 内容 |
|---|---|---|
| 設定の検証を1か所に集める | `config.py`(`_number`、`_positive`、`parse_config`) | 不正な値は、項目名と値を含めて `ConfigError` で止める |
| 乱数の分離 | `cli.generate`(`SeedSequence(seed).spawn(4)`) | 向き、ノイズ、印、揺らしを別の列にし、1つを足しても他は変わらない |
| 束で処理する | `scanner._angle_chunks`(最大 400,000 本) | 揺らしの乱数は束でなく段ごとに引くので、束の大きさを変えても結果が同じ |
| 副作用のある塗り | `markers._paint` | `ScanResult.colors` を直接書き換える |
| 描画と規則の分離 | `session.js`、`align.js` が Three.js に依存しない | `main.js` が両者を結ぶ |
| テストの合成データ | `datagen/tests/helpers.py`(`box_target`、`two_boxes_target`、`pose`)、`tests/viewer/helpers.js`(`GROUND_TRUTH`、`JUNCTION_POINTS`) | ファイルとして置かず、その場で作る |
| DOM は textContent | `main.js` | スキャン名は manifest 由来なので `innerHTML` を使わない |
| 二重の約束 | `export.py` と `loader.js` | バイナリのオフセットと名前の規則(`[A-Za-z0-9_-]{1,16}`)を、書く側と読む側で別々に持つ |

## 循環参照

なし(Python は `cli` → 他、`markers` → `scanner`、`export` → `markers`/`scanner`、`scanner` → `mesh`。JavaScript は `main` → 他、`session` → `align`)。詳細は [dependencies.md](dependencies.md)。

## テストの配置

- `datagen/tests/`:`test_scanner.py`(20)、`test_mesh_config.py`(23)、`test_markers_export.py`(22)。`pyproject.toml` の `testpaths = ["tests"]`(`datagen/` の中から実行)。
- `tests/viewer/`:`align.test.js`(8)、`loader.test.js`(6)、`session.test.js`(10)。`main.js` と `viewer.js` のテストはない。
