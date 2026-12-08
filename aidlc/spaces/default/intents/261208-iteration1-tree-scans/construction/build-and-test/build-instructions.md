# ビルドの手順:イテレーション1(ツリーが3つのスキャンで表示される)

コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md` を元にする。どのコマンドも、リポジトリのルートからそのまま走らせる。このプロジェクトには、コンパイルや束ねる手順はない。「ビルド」は、依存を入れて、既定の設定で点群データを作ることを指す。

## 前もって要るもの

| もの | 理由 | 入れ方(Ubuntu、WSL) |
|---|---|---|
| uv | Python と Node.js(nodejs-wheel)を用意する | https://docs.astral.sh/uv/ の手順 |
| `libgl1`、`libegl1` | Open3D が読み込む | `sudo apt-get install -y libgl1 libegl1` |
| `libgomp1` | Open3D が読み込む(この環境では入っていなかった) | `sudo apt-get install -y libgomp1` |
| `libusb-1.0-0` | Open3D が読み込む(この環境では入っていなかった。GitHub Actions の `pages.yml` は入れていない) | `sudo apt-get install -y libusb-1.0-0` |
| git | 作者の名前とメールアドレスの設定が要る(コミットするとき) | `git config user.name` と `git config user.email` |

環境変数と、ローカルで動かすサービスはない。

## 依存を入れる

Python(版は `datagen/uv.lock` で固定):

```bash
uv sync --project datagen --locked
```

JavaScript の検査と整形の道具(版は `package-lock.json` で固定):

```bash
uv run --no-project --with nodejs-wheel npm ci
```

## データを作る(ビルド)

既定の設定で、ビューア向けの点群データを `site/data/` に作る。正解ファイルとトナカイの点は `datagen/out/` に書かれる。どちらもコミットしない(`.gitignore` 済み)。

```bash
uv run --project datagen pcgen --config datagen/config.toml --out site/data
```

確かめ用の画像(4視点)を `datagen/out/views/` に描く(上のデータ生成のあとに走らせる):

```bash
uv run --project datagen python datagen/trials/it1_views.py
```

## ビルドが正しくできたことの確かめ方

- データ生成のログに、スキャンごとの点数と外した点数が出て、終了コードが0になる。既定の設定では、Red 12,549 点(外した点 8,692)、Green 16,672 点(6,190)、Blue 16,476 点(2,082)。
- `site/data/` には `manifest.json` と `scan_Red.bin`、`scan_Green.bin`、`scan_Blue.bin` だけがある。`site/` の下に、`reindeer_*` と `ground_truth.json` がない。
- `datagen/out/` に `ground_truth.json`、`reindeer_Red.bin`、`reindeer_Green.bin`、`reindeer_Blue.bin`、`reindeer_manifest.json` がある。

## テストと検査(コード生成の段階の手順と同じ)

```bash
uv run --project datagen pytest datagen/tests
```

```bash
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'
```

```bash
uv run --project datagen ruff check datagen
```

```bash
uv run --project datagen ruff format --check datagen
```

```bash
uv run --no-project --with nodejs-wheel npm run lint
```

```bash
uv run --no-project --with nodejs-wheel npm run format:check
```

## ビューアを開く

```bash
python3 -m http.server 8000 --directory site
```

ブラウザで http://localhost:8000/ を開く。HTML ファイルを直接開くと、データを読めない。

## よくあるつまずき

| 症状 | 原因と直し方 |
|---|---|
| pytest が `ImportError: libusb-1.0.so.0` や `libgomp.so.1` で、テストを集める前に止まる | Open3D が読み込む Linux のライブラリがない。上の表のパッケージを apt で入れる |
| `pcgen` が「三角形の数が合わない」で止まる | モデルに四角形以上の面がある。三角形に分けて書き出し直す |
| `pcgen` が、正解ファイルのフォルダが `--out` と同じだと言って止まる | 正解ファイルとトナカイの点が公開するフォルダに入るのを防ぐため。`--ground-truth` を `site/` の外にする(省けば `datagen/out/`) |
| ビューアに何も出ない | HTML ファイルを直接開いている。上の `http.server` から開く。先にデータを作っておく |
| `git commit` が「Author identity unknown」で止まる | git の作者の名前とメールアドレスを設定する |
