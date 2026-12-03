# テストの実行方法:点群ビューアのPoC

範囲は `poc`、テストの方針は Minimal(要件ごとに1件、各部品に正常系を最低1件)。テストは各層を作ったあとに書いて実行する(テスト後書き)。

## テストの環境

| 対象 | 枠組み | 用意のしかた |
|---|---|---|
| データ生成(`datagen/`) | pytest | `uv sync --project datagen`。Python 3.12の環境を `datagen/.venv` に作り、numpy、open3d、pillow、pytest を入れる |
| ビューアの計算と操作ルール(`site/js/align.js`、`session.js`、`loader.js`) | node:test(Node標準) | このPCにNodeがないため、`uv run --no-project --with nodejs-wheel` でPythonのパッケージとして配布されているNodeを使う。ルートの `package.json`(`"type": "module"`)で `site/js` のESモジュールを読む |

## 実行コマンド

どちらもリポジトリのルートから、書かれたとおりに実行する。

```bash
uv run --project datagen pytest datagen/tests
```

```bash
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'
```

## 期待するカバレッジ

- このPoC(`poc`)には行カバレッジの下限はない。
- 要件のうち自動テストで確かめるのは FR1.1〜FR1.9、FR3.1〜FR3.7 と、ファイルの読み込み(要件レビューのR-05)。
- FR2.1〜FR2.5(画面の表示と操作)、FR4(公開)、NFR1〜NFR3(PCとスマホでの操作、動きの滑らかさ)は、ブラウザと実機での手動確認とし、手順を `code-summary.md` に書く。

## モックとスタブ

- データ生成のテストは、Spotの代わりに小さな形(立方体、平面)をその場で作ってスキャンする。Spotを使うテストは、印の配置と正解の確認(FR1.6、FR1.9)だけにする。
- 単色のテクスチャは、テストの中でPillowで作った小さな画像を使う。
- ビューアのテストは描画(Three.js)を使わない。点の座標は配列で直接渡す。`loader.js` のテストは `fetch` の代わりに、テストの中で作ったバイナリを返す関数を渡す。

## テストデータ

- テスト用の形と画像はテストの中で作り、ファイルとしては置かない。
- 乱数の種はテストごとに固定し、結果が毎回同じになるようにする。
- 生成した本番用のデータ(`site/data/`)はテストでは使わない。
