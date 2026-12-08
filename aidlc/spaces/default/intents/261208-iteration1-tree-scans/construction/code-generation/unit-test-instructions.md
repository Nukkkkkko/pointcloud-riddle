# テストの動かし方:イテレーション1

この作業は Unit に分けていないので、テストのコマンドはこの作業のもの全部になる。どのコマンドも、リポジトリのルートからそのまま走らせる。

## テストの道具と設定

- データ生成:pytest(`datagen/pyproject.toml` の開発用の依存。設定は `[tool.pytest.ini_options]`、テストは `datagen/tests/`)。
- ビューア:Node の組み込みのテスト(`node --test`)。Node は uv の nodejs-wheel で用意する。
- 検査と整形:Ruff(Python)、ESLint と Prettier(JavaScript)。この作業で入れる(計画の Step 12)。

## 走らせ方

データ生成のテスト(既定の設定で1回データを作るテストを含む):

```bash
uv run --project datagen pytest datagen/tests
```

ビューアのテスト:

```bash
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'
```

Python の検査と整形の確認:

```bash
uv run --project datagen ruff check datagen
```

```bash
uv run --project datagen ruff format --check datagen
```

JavaScript の依存を入れる(初回と、package-lock.json が変わったとき):

```bash
uv run --no-project --with nodejs-wheel npm ci
```

JavaScript の検査と整形の確認:

```bash
uv run --no-project --with nodejs-wheel npm run lint
```

```bash
uv run --no-project --with nodejs-wheel npm run format:check
```

## テストの量の目安

テストの決まりは Minimal(要件ごとに1つ以上、部品ごとに正しく動く場合の1つ以上)。加えて、プロジェクトの決まりで、足した処理には正しく動く場合と、少なくとも2つの誤り・境目の場合を付ける(要件 NFR4)。

| テストのファイル | 確かめること | 数の目安 |
|---|---|---|
| `datagen/tests/test_mesh_config.py` | 設定の新しい項目と誤り、物の名前の読み込み、原点 | 8〜10 |
| `datagen/tests/test_scanner.py` | 揺らし、物の番号、外した点と影、ベース色 | 4〜6 |
| `datagen/tests/test_markers_export.py` | 既定の設定での通しの確認、書き出し、トナカイのファイル、再現性、印(合成の箱) | 6〜8 |
| `tests/viewer/*.test.js` | 既存のまま(書き出しの形式を変えないことの確認) | 既存の数 |

## カバレッジの目安

行カバレッジの決まりはない(poc。実現性 Q5)。既存のテストと、この作業で足すテストが全部通ればよい。

## 偽物や代わりの使い方

- スキャンの細かい振る舞い(揺らし、影、色)は、`datagen/tests/helpers.py` の合成した箱の対象物で確かめる。本物のモデルを使わないので速い。
- 既定の設定での通しの確認だけは、本物のツリーとトナカイのモデルで1回データを作る(pytest のモジュール単位の fixture で共有する)。
- 書き出しは、pytest の `tmp_path` に書く。`site/data/` と `datagen/out/` には書かない。

## テストのデータ

- モデル:`datagen/assets/holiday/tree_with_reindeer.obj`(CC0)。
- 物の名前と三角形の数の正解:ツリー `tree-decorated-snow` 762、トナカイ `reindeer` 870(既存コードの読み取りの結果)。
- 点数の正解の範囲:A 10,016〜15,022、S 13,335〜20,001、T 13,157〜19,735(要件 NFR1)。
- 三角形の数が合わない OBJ など、誤りのモデルは、テストの中で一時フォルダに作る。
