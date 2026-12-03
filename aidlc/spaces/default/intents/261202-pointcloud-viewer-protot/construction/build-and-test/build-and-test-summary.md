# ビルドとテストのまとめ:点群ビューアのPoC

上流:[code-generation-plan.md](../code-generation/code-generation-plan.md)、[unit-test-instructions.md](../code-generation/unit-test-instructions.md)、[code-summary.md](../code-generation/code-summary.md)。結果の詳細は [test-results.md](test-results.md)、手順は [build-instructions.md](build-instructions.md)。

## ビルドの状態

- 成功。依存の用意(`uv sync`)、既定の設定でのデータ生成、ローカルでの配信がすべて通った。
- 何度作り直しても同じデータ(合計 211,299 点、印9色)になった。
- 依頼者の変更依頼で、点群データと正解ファイルはリポジトリに入れず、公開のときに GitHub Actions で作る形にした。ワークフローは公開の前にテストを回し、失敗したら公開しない。GitHub 上ではまだ動かしていない。

## 作ったテスト手順

- テストの方針は Minimal なので、追加の手順ファイル(結合・性能・セキュリティ)は作っていない。
- 単体テストは、コード生成で作った2つのコマンド(pytest、node:test)を使う。

## カバレッジの見込み

- `poc` には行カバレッジの下限はなく、計測もしていない。
- 自動テストで確かめる要件:FR1.1〜FR1.9、FR3.1〜FR3.7、データの読み込みとエラー(要件レビューの R-05、R-10、R-11、コードレビューの R-04)。
- 手動で確かめる要件:FR2.1〜FR2.5、NFR1〜NFR3(ブラウザとスマホ)、FR4(公開)。

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| TC-SUITE | code-generation-plan.md の Testing Contract(`poc` の範囲の下限) | 既存のテストがすべて通る | pytest 37/37、node:test 24/24 | test-results.md「単体テスト」 | build-and-test | Met |
| TC-REQ-AUTO | Testing Contract(Minimal:要件ごとに確かめられるテスト1件) | FR1.1〜FR1.9、FR3.1〜FR3.7 にテストがあり、通る | すべてにテストがあり、通った | `datagen/tests/`、`tests/viewer/` | build-and-test | Met |
| TC-REQ-NFR5 | Testing Contract(Minimal)、NFR5 | 設定を変えてコマンド1回でデータを作り直せる | `pcgen` 1回で作り直し、同じデータができた | test-results.md「ビルド」 | build-and-test | Met |
| TC-REQ-NFR4 | Testing Contract(Minimal)、NFR4 | 公開するものに秘密情報を含めない | `pages.yml` は秘密情報を使わない。公開する `site/` にも、リポジトリにも、正解ファイルや資格情報は入らない | test-results.md「ビルド」「変更依頼のあとの再確認」 | build-and-test | Met |
| TC-REQ-BROWSER | Testing Contract(Minimal)、FR2.1〜FR2.5、NFR1〜NFR3 | 表示と操作がPCとスマホのブラウザで動く | 未確認(この環境では実際のブラウザを動かせない) | なし | build-and-test(依頼者が手動で確認) | Unverified |
| TC-REQ-FR4 | Testing Contract(Minimal)、FR4 | `site/` が GitHub Pages で公開される | ワークフローの手順は手元で同じコマンドを実行して確認した。GitHub 上での実行と公開はまだ | test-results.md「変更依頼のあとの再確認」 | build-and-test(公開は依頼者の操作) | Unverified |
| CI | Testing Contract の CI の項目 | — | — | — | — | N/A(この計画は CI Pipeline を実行しない) |

## 準備状況

| 項目 | 状態 |
|---|---|
| ビルド | できている |
| テスト | 自動テストはすべて通過。ブラウザとスマホでの確認は依頼者が行う |
| 公開 | まだ。`main` への push と、Pages の設定(Source を GitHub Actions にする)が必要 |

## 残っていること

- ブラウザとスマホでの確認(手順は [code-summary.md](../code-generation/code-summary.md) の「手元での確認手順」と「スマホでの確認と公開」)。
- GitHub Pages への公開。最初の公開で、open3d が GitHub の Ubuntu 環境で動くか、ログの点数と印の色が手元(合計 211,299 点、9色)と同じかを確かめる。
- [code-summary.md](../code-generation/code-summary.md) には「生成したデータをリポジトリに入れる」と書かれているが、この変更依頼でリポジトリに入れない形に変わった(コード生成の記録は承認済みなので書き換えていない)。
- 企画メモ(docs/concept.md)には、この切り替えはまだ書いていない。
- 実機で見て調整する値:当たり判定の半径、点サイズの初期値、反射強度の色の上限。
- コードレビューの R-05(計画の Step 12 のチェック漏れ)は、依頼者の判断でそのままにしている。
- 判断材料にする「1つのスキャンで正体がばれるか」「位置合わせの操作感」は、依頼者が実物を見て決める。

## 承認後の追記(2026-12-03)

上の「準備状況」と「残っていること」は承認した時点のもの。その後の結果:

- **公開(TC-REQ-FR4)**:GitHub Actions で確かめる段と公開する段に分け、`develop` で確かめてから `main` で公開した。GitHub 上で必要だった修正は2つ(setup-uv の版を `v10.4.1` にした、open3d が使う `libegl1` などを入れた)。GitHub 上で作った点群は手元と同じだった(合計 211,299 点、9色)。公開URL:https://nukkkkkko.github.io/pointcloud-riddle/
- **ブラウザとスマホでの確認(TC-REQ-BROWSER)**:依頼者が PC とスマホで確認し、回転・拡大、表示の切り替え、タップでの点の選択、位置合わせが動いた。スマホで点を選ぶと少しずれて見える点は、作り込みで直す。
- 企画メモは docs/concept.md(企画)と docs/progress.md(進め方と経過)に分け、上の結果を反映した。
- 実機で見て調整する値と、「1つのスキャンで正体がばれるか」の判断は、docs/progress.md に引き継いだ。
