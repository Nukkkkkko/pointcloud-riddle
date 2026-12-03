# 点群 × 謎解き(Qiitaアドベントカレンダー記事)

## 最初に読むもの

- [docs/concept.md](docs/concept.md):企画。何を作るか、決めたことと理由、企画の未決事項、見送った案
- [docs/progress.md](docs/progress.md):進め方と経過。作る順番と状態、試作の結果、作り込みで直すこと
- [README.md](README.md):構成、手元での動かし方、テストのコマンド

## ドキュメントの分け方

- 企画の中身と、その理由は concept.md に書く。
- 作業の状態、試作で分かったこと、直すことは progress.md に書く。
- リポジトリは公開されている。README と docs/ に秘密や個人情報を書かない。

## 作業の進め方

- ブランチは `feature/*` → `develop` → `main` の順にプルリクエストでまとめる。
- プルリクエストの作成までは Claude が行ってよい。マージは依頼者が行う。
- コミットメッセージには `docs:`、`feat:`、`fix:`、`ci:` などの prefix を付ける。
- 点群データ(`site/data/`)と正解ファイル(`datagen/out/`)はコミットしない。公開時に GitHub Actions で作る。
