# テストの動かし方

コマンドは、どれもリポジトリのルートで、書いてあるとおりに動かす。全体のコマンドは README にある。

## データ生成(pytest)

この作業で足す・直すテストのファイル:

```bash
uv run --project datagen pytest datagen/tests/test_finale.py datagen/tests/test_mesh_config.py datagen/tests/test_scanner.py datagen/tests/test_markers_export.py
```

- 正規化とハッシュは、Python と JavaScript で共通の例(`tests/fixtures/answer_vectors.json`)で確かめる。
- モデルの色は、小さな手組みのモデルとテクスチャで確かめる(`datagen/tests/helpers.py`)。
- 既定の設定での生成は、実際にスキャンして確かめる(1分ほどかかる)。

## ビューア(node --test)

```bash
uv run --no-project --with nodejs-wheel node --test tests/viewer/finale.test.js tests/viewer/loader.test.js tests/viewer/stages.test.js
```

- 描画(Three.js)と画面(DOM)に依存しない部品だけを確かめる。Web Crypto は、Node の `crypto.subtle` と、ないときを引数で渡す。

## 書き方の確かめ

```bash
uv run --project datagen ruff check datagen && uv run --project datagen ruff format --check datagen
uv run --no-project --with nodejs-wheel npm run lint && uv run --no-project --with nodejs-wheel npm run format:check
```

## 目安

- 足す部品ごとに5〜8件(テストの量 standard)。いまのテストは、通ったままにする。
- 網羅率の下限は決めていない。描画と画面、日本語入力は、ブラウザで通して確かめる。
