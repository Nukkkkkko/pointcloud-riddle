# テスト結果:点群ビューアのPoC

実行日時:2026-12-02T09:07Z(このPC、WSL2)。上流:[code-summary.md](../code-generation/code-summary.md)、[unit-test-instructions.md](../code-generation/unit-test-instructions.md)

## ビルド

| コマンド | 終了コード | 結果 |
|---|---|---|
| `uv sync --project datagen` | 0 | 65パッケージ確認済み(Python 3.12.16) |
| `uv run --project datagen pcgen --config datagen/config.toml --out site/data` | 0 | A 56,840 / B 46,779 / C 56,839 / D 50,841、合計 211,299 点。接合部 A-B、B-C、C-D の印9色を表示 |
| `git status --short site/data datagen/out`(作り直し後) | 0 | 出力なし。コミット済みのデータと同じものができた |
| `site/` をローカルで配信し、12ファイルを取得 | 0 | `index.html`、CSS、JS 5本、`manifest.json`、`scan_A.bin`〜`scan_D.bin` がすべて HTTP 200(プロキシを外して確認) |
| jsDelivr の `three.module.js` と `OrbitControls.js`(0.170.0)を取得 | 0 | どちらも HTTP 200 |
| `.github/workflows/pages.yml` を YAML として読み込む | 0 | 起動条件は `main` への push と手動実行。権限は `contents: read`、`pages: write`、`id-token: write`。公開するフォルダは `site`。手順は checkout v4、configure-pages v5、upload-pages-artifact v3、deploy-pages v4 |

### 変更依頼のあとの再確認(2026-12-03)

依頼者の変更依頼で、点群データと正解ファイルをリポジトリに入れず、公開のときに GitHub Actions で作る形に切り替えた。

| 変更 | 内容 |
|---|---|
| `.github/workflows/pages.yml` | uv を入れる(`astral-sh/setup-uv@v10`、キャッシュあり)、`uv sync --project datagen --locked`、pytest、node:test、`pcgen` の手順を、公開の前に追加 |
| `.gitignore` | `site/data/` と `datagen/out/` を追加(依頼者の指示) |
| Git の管理 | `git rm -r --cached` で `site/data/` の6ファイルと `datagen/out/ground_truth.json` を管理から外した。手元のファイルは残っている |

| コマンド | 終了コード | 結果 |
|---|---|---|
| `uv sync --project datagen --locked` | 0 | ロックファイルどおりに入った |
| `uv run --project datagen pcgen --config datagen/config.toml --out site/data` | 0 | 前回と同じ点数(合計 211,299 点)と同じ9色 |
| `pages.yml` を YAML として読み込む | 0 | 手順の並び:checkout、setup-uv、uv sync、pytest、node:test、pcgen、configure-pages、upload-pages-artifact(`site`)、deploy-pages |
| `git status --short` | 0 | 生成したデータは除外されて表示されない |

GitHub のサーバーで実際にワークフローを動かしてはいない。open3d が GitHub の Ubuntu 環境で追加のライブラリなしに動くか、手元と同じデータができるかは、最初の公開で確かめる。

## 単体テスト

テスト手順のコマンドは2つで、重複はない。どちらも1回ずつ実行した。

| コマンド | 終了コード | 合計 | 成功 | 失敗 | スキップ |
|---|---|---|---|---|---|
| `uv run --project datagen pytest datagen/tests` | 0 | 37 | 37 | 0 | 0 |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | 0 | 24 | 24 | 0 | 0 |

失敗したテストはない。カバレッジは測っていない(`poc` に行カバレッジの下限はなく、計測の設定もない)。

ビューアのテストは Node で実行した。描画(Three.js)は使わず、位置合わせの計算(`align.js`)、操作のルール(`session.js`)、データの読み込み(`loader.js`)だけを確かめている。ブラウザでの確認にはならない。

## 実行していない確認

| 対象 | 要件 | 理由 |
|---|---|---|
| ブラウザでの表示と操作(描画、表示切り替え、色と点サイズ、クリックでの点の選択、位置合わせ、戻す、赤い帯) | FR2.1〜FR2.5、FR3(画面の操作)、NFR2 | この環境では実際のブラウザエンジンを動かせない |
| スマホでのタッチ操作、畳んだパネル、回転の滑らかさ | NFR1、NFR3 | 実機が必要 |
| GitHub Pages への公開 | FR4 | `main` への push と、Settings > Pages の設定は依頼者が行う。この計画には公開を担うステージ(Deployment)がない |

## Target Verification Matrix(確定)

[build-and-test-summary.md](build-and-test-summary.md) の表と同じ。

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| TC-SUITE | code-generation-plan.md の Testing Contract(`poc` の範囲の下限) | 既存のテストがすべて通る | pytest 37/37、node:test 24/24 | 上の「単体テスト」 | build-and-test | Met |
| TC-REQ-AUTO | Testing Contract(Minimal:要件ごとに確かめられるテスト1件) | FR1.1〜FR1.9、FR3.1〜FR3.7 にテストがあり、通る | すべてにテストがあり、通った | `datagen/tests/`、`tests/viewer/` | build-and-test | Met |
| TC-REQ-NFR5 | Testing Contract(Minimal)、NFR5 | 設定を変えてコマンド1回でデータを作り直せる | `pcgen` 1回で4スキャンを作り直し、同じデータができた | 上の「ビルド」 | build-and-test | Met |
| TC-REQ-NFR4 | Testing Contract(Minimal)、NFR4 | 公開するものに秘密情報を含めない | `pages.yml` は秘密情報を使わない。公開する `site/` にも、リポジトリにも、正解ファイルや資格情報は入らない | 上の「ビルド」「変更依頼のあとの再確認」 | build-and-test | Met |
| TC-REQ-BROWSER | Testing Contract(Minimal)、FR2.1〜FR2.5、NFR1〜NFR3 | 表示と操作がPCとスマホのブラウザで動く | 未確認(この環境では実際のブラウザを動かせない) | なし | build-and-test(依頼者が手動で確認) | Unverified |
| TC-REQ-FR4 | Testing Contract(Minimal)、FR4 | `site/` が GitHub Pages で公開される | ワークフローの手順は手元で同じコマンドを実行して確認した。GitHub 上での実行と公開はまだ | 上の「変更依頼のあとの再確認」 | build-and-test(公開は依頼者の操作) | Unverified |
| CI | Testing Contract の CI の項目 | — | — | — | — | N/A(この計画は CI Pipeline を実行しない) |

## 失敗の扱い

TC-REQ-FR4 が Unverified のため、このステージは失敗の扱いになる。原因は生成したコードではない。公開には、`main` への push と、依頼者による GitHub の設定が必要なためで、コードの側で差し替えて直せるところはない。そのため、ステージに戻って作り直す(ループバックする)対象ではなく、依頼者に判断を仰ぐ(Retry with fix のない形)。

TC-REQ-BROWSER は、実際のブラウザで確かめていないことだけが残っている。承認の場でそう伝える。

依頼者の判断(2026-12-02):**Accept failure**。公開(FR4)は未確認のまま記録に残し、承認に進む。公開とブラウザ・スマホでの確認は、承認のあとに依頼者が build-instructions.md と code-summary.md の手順で行う。
