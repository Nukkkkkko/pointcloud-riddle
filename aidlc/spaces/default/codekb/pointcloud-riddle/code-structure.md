# Code Structure

AI-DLC の本体(`.claude/`、`aidlc/`)は対象外。生成データ(`site/data/`、`datagen/out/`)と依存・キャッシュ(`datagen/.venv/`、`__pycache__/` など)は開いていない。

## ディレクトリ構成と分類

| 場所 | 分類 | 中身 |
|---|---|---|
| `datagen/src/pcgen/` | Service / Utility / Model / Configuration | データ生成の本体(6モジュール + `__init__.py`)。各モジュールの責務は [component-inventory.md](component-inventory.md) |
| `datagen/config.toml` | Configuration | 既定の設定。モデル(Spot)、拡大、刻み、ノイズ、印の半径、スキャナ4台、乱数の種 |
| `datagen/pyproject.toml`、`datagen/uv.lock` | Configuration | uv + hatchling。`pcgen` コマンドの登録(`pcgen.cli:main`)、pytest の `testpaths` |
| `datagen/assets/spot/` | Static/Asset | 試作の対象物(OBJ、テクスチャ PNG、`SOURCE.md`)。名前のみ棚卸し |
| `datagen/assets/holiday/` | Static/Asset | 本番の対象物(`tree_with_reindeer.obj/.mtl`、元の `reindeer.obj/.mtl`、`Textures/colormap.png`、`License.txt`、`SOURCE.md`) |
| `datagen/tests/` | Test | pytest。`helpers.py`(合成の立方体・平面)+ 3つのテストファイル |
| `datagen/trials/` | Utility(使い捨て) | 企画の試しのスクリプト3本。`pcgen` の一部ではない |
| `site/index.html`、`site/css/style.css` | Static/Asset | 画面の骨組みと見た目。Three.js は import map で CDN から読む |
| `site/js/` | Controller / Service / Utility | `main.js`(組み立て)、`viewer.js`(描画)、`session.js`(操作ルール)、`align.js`(数学)、`loader.js`(読み込みと検証) |
| `tests/viewer/` | Test | `node --test`。`align`、`session`、`loader` のテストと `helpers.js` |
| `.github/workflows/pages.yml` | Configuration | CI/CD(テスト、データ生成、Pages 公開) |
| `docs/` | Static/Asset | `concept.md`(企画)、`progress.md`(進め方と経過)、`images/`(試しの画像) |
| `README.md`、`CLAUDE.md`、`package.json`、`.gitignore` | Configuration | 構成の説明、プロジェクトの作業規則、`"type":"module"`、除外の指定 |

## コードのパターン

- Python:`from __future__ import annotations`、`@dataclass(frozen=True)`(`ScannerSpec`、`Config`、`ScannerPose`、`Marker`)。エラーはモジュールごとの例外(`ConfigError`、`MeshError`、`MarkerPlacementError`、`ExportError`)にして、`cli.main` がまとめて捕まえて終了コード1で止める。各モジュールの先頭に日本語の docstring。
- 乱数は `numpy.random.Generator` を引数で渡す。`SeedSequence(seed).spawn(3)` で yaw / ノイズ / 印の3本に分ける。
- 座標は Y が上。点はスキャナ座標、ノイズなしの共通座標は別の配列に持つ。
- ビューア:ES モジュール、クラス(`PointViewer`、`AlignSession`)、純関数(`align.js`)。非公開メンバは `#`。画面の部品は `data-testid` を付ける。ユーザーが書く可能性のある名前は `textContent` / `setAttribute` で入れる(`innerHTML` を使わない)。
- 数値定数はモジュールの先頭に名前を付けて置く(`REFLECTANCE`、`PALETTE`、`MAX_INCIDENCE_DEG`、`PICK_RADIUS_PX` など)。

## 循環参照

なし。`pcgen` の依存は一方向(`cli` → `config`/`mesh`/`scanner`/`markers`/`export`、`markers` と `export` → `scanner`、`scanner` → `mesh`)。`site/js` も一方向。詳しくは [dependencies.md](dependencies.md)。
