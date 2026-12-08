# 点群 × 謎解き

ブラウザ上の点群ビューアを操作しながら謎を解く、Qiitaアドベントカレンダー記事のための点群ビューアとデータ生成スクリプト。

いまは試作の段階で、4つの仮想スキャンを表示し、対応点を3組選んで位置合わせできるところまで動く。謎の中身はまだ入っていない。謎の内容は決まっていて([docs/concept.md](docs/concept.md) の「決定した案」)、これから作る。

公開ページ:https://nukkkkkko.github.io/pointcloud-riddle/

## 構成

| 場所 | 中身 |
|---|---|
| `datagen/` | 点群データを作るPythonのツール(`pcgen`)。Open3Dで対象物を仮想スキャンし、点ごとにXYZ、色、反射強度を書き出す。設定は `datagen/config.toml` |
| `datagen/assets/spot/` | 試作の対象物のモデル(Spot)。出典は `SOURCE.md` |
| `datagen/assets/holiday/` | 本番で使う対象物のモデル(ツリーとトナカイ)。出典は `SOURCE.md`。データ生成の既定の設定は、まだSpotのまま |
| `datagen/trials/` | 企画を決めるときに使った、試しのスクリプト。使い方は [docs/progress.md](docs/progress.md) の「別の環境で続けるときのメモ」 |
| `site/` | 公開するビューア(Three.js)。ビルドは不要 |
| `tests/viewer/` | ビューアの計算部分(位置合わせ、読み込み)のテスト |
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

## テスト

```sh
# データ生成
uv run --project datagen pytest datagen/tests

# ビューア(Node.js は uv が一時的に用意する)
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'
```

## 公開の流れ

- ブランチは `feature/*` → `develop` → `main` の順にプルリクエストでまとめる。
- `develop` への push と、`main`・`develop` 向けのプルリクエストでは、テストとデータ生成までを確かめる。
- `main` に入ると、確かめたうえで GitHub Pages に公開する。

## 対象物のモデル

- Spot(牛)のモデルは Keenan Crane's 3D Model Repository(カーネギーメロン大学)のもので、CC0 1.0(パブリックドメイン)で公開されている。入手元と取得日は [datagen/assets/spot/SOURCE.md](datagen/assets/spot/SOURCE.md) にある。
- ツリーとトナカイのモデルは Kenney(https://kenney.nl/)の Holiday Kit 2.0 のもので、CC0 1.0 で公開されている。2つを1つにまとめて使う。入手元と、まとめ方は [datagen/assets/holiday/SOURCE.md](datagen/assets/holiday/SOURCE.md) にある。
