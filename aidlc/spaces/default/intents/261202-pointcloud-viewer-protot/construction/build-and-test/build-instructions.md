# ビルド手順:点群ビューアのPoC

上流:[code-generation-plan.md](../code-generation/code-generation-plan.md)、[unit-test-instructions.md](../code-generation/unit-test-instructions.md)、[code-summary.md](../code-generation/code-summary.md)

このPoCにはコンパイルやバンドルの工程はない。ビューア(`site/`)は静的ファイルのままブラウザで動き、Three.js はページを開いたときに jsDelivr から読み込む。「ビルド」は、データ生成の環境を用意し、点群データを作ることを指す。

点群データ(`site/data/`)と正解ファイル(`datagen/out/`)はリポジトリに入れない(`.gitignore` で除外)。手元では下の手順2で作り、公開するときは GitHub Actions が同じコマンドで作る。

## 前提

| 必要なもの | 確認したバージョン | 用途 |
|---|---|---|
| uv | `~/.local/bin/uv` | Python 3.12 の環境づくりと、Node の一時利用 |
| Python 3.12 | 3.12.16(uv が用意) | データ生成(numpy、open3d 0.20.0、pillow) |
| Node | v24(`nodejs-wheel` を uv 経由で一時利用) | ビューアのテストだけ。PCへのインストールは不要 |
| インターネット接続 | — | 初回の依存取得と、ブラウザでの Three.js の読み込み |

環境変数や秘密情報は使わない。

## 手順(リポジトリのルートで実行)

1. 依存を入れる

   ```bash
   uv sync --project datagen
   ```

2. 点群データを作る(`site/data/` と `datagen/out/ground_truth.json` を上書きする)

   ```bash
   uv run --project datagen pcgen --config datagen/config.toml --out site/data
   ```

   スキャンの数、スキャナの位置、点の細かさ、印の半径などは `datagen/config.toml` で変える。

3. 手元で配信してブラウザで開く

   ```bash
   python3 -m http.server 8000 --directory site
   ```

   PCのブラウザで `http://localhost:8000/` を開く。`file://` で開くとデータを読めない。

## ビルドの確かめ方

- 手順2で、スキャンごとの点数と合計(既定の設定なら 211,299 点)と、接合部ごとの印の色が表示される。
- 既定の設定なら、何度作り直しても同じ点数と同じ印の色になる(手元の WSL で確認済み)。
- 作ったデータは `.gitignore` で除外されているので、`git status` には出ない。
- 手順3で、`index.html`、`css/`、`js/` の各ファイル、`data/manifest.json`、`data/scan_*.bin` がすべて HTTP 200 で返る。

## GitHub Pages への公開

`.github/workflows/pages.yml` が、`main` への push と手動実行で次を順に行い、`site/` を公開する。

1. uv を入れる(`astral-sh/setup-uv@v10`。`datagen/uv.lock` をキーにキャッシュする)
2. `uv sync --project datagen --locked`
3. データ生成のテスト(pytest)とビューアのテスト(node:test)。どちらかが失敗したら公開しない
4. `pcgen` で `site/data/` を作る。点数と印の色がログに出る
5. `site/` を GitHub Pages に公開する

公開の手順:

1. 変更を `main` に入れて push する(作業ブランチは `feature/viedwer-poc`)。
2. GitHub のリポジトリの Settings > Pages で、Source を「GitHub Actions」にする。
3. Actions の「Deploy site to GitHub Pages」ワークフローが成功すると、公開URLが表示される。
4. ログの「点群データを作る」の点数と印の色が、手元で作ったもの(合計 211,299 点、9色)と同じか見比べる。違っていたら、手元と GitHub のサーバーで計算結果に差が出ている。

費用:公開リポジトリなら Actions の標準の実行環境は無料。1回の公開は、初回で数分、キャッシュが効けばもっと短い見込み(実際の時間は未計測)。

## よくある問題

| 症状 | 原因と対処 |
|---|---|
| 画面上部に「データを読み込めませんでした」の赤い帯 | `file://` で開いている、または `site/data/` がない。手順2と3をやり直す |
| 画面上部に「画面の部品(Three.js など)を読み込めませんでした」の赤い帯 | jsDelivr に届かない。通信を確かめて再読み込みする |
| 「読み込み中…」のまま止まる | ブラウザの開発者ツールのコンソールでエラーを確かめる |
| `curl` や Python から `localhost` に繋ぐと 503 になる | 環境にプロキシの設定がある。`curl --noproxy '*'` のようにプロキシを外す |
| データ生成が `MarkerPlacementError` で止まる | 隣り合うスキャナから共通に見える面が狭いか、スキャンが6つ以上ある。メッセージの接合部を見て、スキャナを近づける、印の半径を小さくする、スキャンを5つ以下にする |
| WSL で動かしたサーバーにスマホから繋がらない | WSL はポート転送が要る。公開後のURLで確かめるのが簡単 |
| Actions の「データ生成の依存を入れる」か「点群データを作る」で open3d が読み込めない | GitHub の Ubuntu 環境に OpenGL 関連のライブラリが足りない可能性がある(未確認)。ログのエラーで足りないライブラリを確かめ、その前に `sudo apt-get install -y libgl1` のような手順を足す |
| `uv sync --locked` が失敗する | `pyproject.toml` を変えたのに `uv.lock` を更新していない。手元で `uv lock --project datagen` を実行してコミットする |
