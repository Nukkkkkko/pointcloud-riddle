# テストの動かし方

コマンドは、どれもリポジトリのルートで、書いてあるとおりに動かす。全体のコマンドは README にある。

## データ生成(pytest)

この作業で足すテストのファイル:

```bash
uv run --project datagen pytest datagen/tests/test_mesh_config.py datagen/tests/test_markers_export.py datagen/tests/test_scanner.py datagen/tests/test_nose.py datagen/tests/test_pairing.py
```

- 設定の検証、塗り方、鼻、偽の組み方の確かめは、小さな手組みの点やモデルで確かめる(`datagen/tests/helpers.py`)。
- 既定の設定での生成は、実際にスキャンして確かめる(1分ほどかかる)。

## ビューア(node --test)

```bash
uv run --no-project --with nodejs-wheel node --test tests/viewer/loader.test.js tests/viewer/pick.test.js tests/viewer/session.test.js tests/viewer/stages.test.js tests/viewer/layout.test.js
```

- 描画(Three.js)と画面(DOM)に依存しない部品だけを確かめる。点や中心の点は、手で組んだ値を渡す(`tests/viewer/helpers.js`)。

## 書き方の確かめ

```bash
uv run --project datagen ruff check datagen && uv run --project datagen ruff format --check datagen
uv run --no-project --with nodejs-wheel npm run lint && uv run --no-project --with nodejs-wheel npm run format:check
```

## 目安

- 足す部品ごとに5〜8件(テストの量 standard)。いまのテストは、通ったままにする。
- 網羅率の下限は決めていない。描画と画面は、ブラウザで通して確かめる。
