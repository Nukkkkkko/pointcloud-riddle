# 点群 × 謎解き

ブラウザ上の点群ビューアを操作しながら謎を解く、Qiitaアドベントカレンダー記事のための点群ビューアとデータ生成スクリプト。

いまは試作の段階で、ツリーの3つの仮想スキャン(Red、Green、Blue)を表示し、対応点を3組選んで位置合わせできるところまで動く。謎の中身はまだ入っていない。謎の内容は決まっていて([docs/concept.md](docs/concept.md) の「決定した案」)、これから作る。

公開ページ:https://nukkkkkko.github.io/pointcloud-riddle/

## 構成

| 場所 | 中身 |
|---|---|
| `datagen/` | 点群データを作るPythonのツール(`pcgen`)。Open3Dで対象物を仮想スキャンし、点ごとにXYZ、色、反射強度を書き出す。設定は `datagen/config.toml`。既定の設定は、ツリーとトナカイのモデルを3つのスキャナ(Red、Green、Blue)でスキャンし、スキャンごとにベース色で塗る。トナカイの点は表示用のスキャンから外し、`datagen/out/` に別のファイル(`reindeer_<名前>.bin` と `reindeer_manifest.json`)として書く |
| `datagen/assets/spot/` | 試作の対象物のモデル(Spot)。出典は `SOURCE.md`。いまの既定の設定では使わない |
| `datagen/assets/holiday/` | 対象物のモデル(ツリーとトナカイ)。出典は `SOURCE.md`。データ生成の既定の設定が使う |
| `datagen/trials/` | 企画を決めるときに使った、試しのスクリプト。使い方は [docs/progress.md](docs/progress.md) の「別の環境で続けるときのメモ」 |
| `site/` | 公開するビューア(Three.js)。ビルドは不要 |
| `tests/viewer/` | ビューアの計算部分(位置合わせ、読み込み)のテスト |
| `eslint.config.js`、`.prettierrc.json`、`package.json` | JavaScript の検査(ESLint)と整形(Prettier)の設定と、そのコマンド |
| `docs/` | 企画メモ([concept.md](docs/concept.md))と、進め方と経過([progress.md](docs/progress.md))。`images/` は試しの画像 |
| `aidlc/` | AI-DLCで開発したときの記録(要件、計画、レビュー) |
| `.github/workflows/pages.yml` | テスト、データ生成、GitHub Pagesへの公開 |

点群データ(`site/data/`)と答え合わせ用の正解ファイル(`datagen/out/`)はリポジトリに入れていない。公開時にGitHub Actionsで作り、手元では次の手順で作る。

## 手元で動かす

[uv](https://docs.astral.sh/uv/) が必要。Python 3.12 と依存ライブラリは uv が用意する。コマンドはリポジトリのルートで実行する。

1. 依存を入れる

   ```sh
   uv sync --project datagen
   ```

2. 点群データを作る(`site/data/` に書き出す)

   ```sh
   uv run --project datagen pcgen --config datagen/config.toml --out site/data
   ```

3. ビューアを開く

   ```sh
   python3 -m http.server 8000 --directory site
   ```

   ブラウザで http://localhost:8000/ を開く。HTMLファイルを直接開くとデータを読めない。

   手順2の後、正解ファイル(`datagen/out/ground_truth.json`)と、外したトナカイの点(`datagen/out/reindeer_*.bin`、`datagen/out/reindeer_manifest.json`)が `datagen/out/` にできる。トナカイのファイルは `site/data/` には書かない(公開しない)。

4. 確かめるための画像を描く(任意。`datagen/out/views/` に PNG を書く)

   ```sh
   uv run --project datagen python datagen/trials/it1_views.py
   ```

## テストと検査

コマンドはリポジトリのルートで実行する。手元と GitHub Actions で同じコマンドを使う(Actions では、テストの前に検査と整形の確認を走らせる)。

```sh
# データ生成のテスト
uv run --project datagen pytest datagen/tests

# ビューアのテスト(Node.js は uv が一時的に用意する)
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'

# Python の検査と整形の確認(Ruff)
uv run --project datagen ruff check datagen
uv run --project datagen ruff format --check datagen

# JavaScript の依存を入れる(初回と、package-lock.json が変わったとき)
uv run --no-project --with nodejs-wheel npm ci

# JavaScript の検査と整形の確認(ESLint、Prettier)
uv run --no-project --with nodejs-wheel npm run lint
uv run --no-project --with nodejs-wheel npm run format:check
```

整形は、Python は `uv run --project datagen ruff format datagen`、JavaScript は `uv run --no-project --with nodejs-wheel npm run format` で直せる。

## 公開の流れ

- ブランチは `feature/*` → `develop` → `main` の順にプルリクエストでまとめる。
- `develop` への push と、`main`・`develop` 向けのプルリクエストでは、テストとデータ生成までを確かめる。
- `main` に入ると、確かめたうえで GitHub Pages に公開する。

## 対象物のモデル

- Spot(牛)のモデルは Keenan Crane's 3D Model Repository(カーネギーメロン大学)のもので、CC0 1.0(パブリックドメイン)で公開されている。入手元と取得日は [datagen/assets/spot/SOURCE.md](datagen/assets/spot/SOURCE.md) にある。
- ツリーとトナカイのモデルは Kenney(https://kenney.nl/)の Holiday Kit 2.0 のもので、CC0 1.0 で公開されている。2つを1つにまとめて使う。入手元と、まとめ方は [datagen/assets/holiday/SOURCE.md](datagen/assets/holiday/SOURCE.md) にある。
