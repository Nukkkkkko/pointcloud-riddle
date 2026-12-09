# ビルドとテストのまとめ:イテレーション1(ツリーが3つのスキャンで表示される)

元にしたもの:コード生成の段階の `code-generation-plan.md`(Step 1〜15 と Testing Contract)、`unit-test-instructions.md`、`code-summary.md`、要件 `inception/requirements-analysis/requirements.md`。

## ビルドの状態と前もって要るもの

- ビルド:依存を入れ(`uv sync --locked`、`npm ci`)、既定の設定でデータを作る(`pcgen`)。手順は `build-instructions.md`。
- 前もって要るもの:uv、Open3D が読み込む Linux のライブラリ(`libgl1`、`libegl1`、`libgomp1`、`libusb-1.0-0`)。

## テストの種類

テストの決まりは Minimal(要件ごとに1つ以上、部品ごとに正しく動く場合の1つ以上)。そのため、この段階では追加のテストの手順書(結合、性能、セキュリティ)を作らない。単体のテストは、コード生成の段階で作ったものを走らせる。

| 種類 | 中身 | 走らせ方 |
|---|---|---|
| データ生成のテスト | pytest。設定、モデルの読み込み、スキャン、書き出し、既定の設定での通しの確認 | `uv run --project datagen pytest datagen/tests` |
| ビューアのテスト | Node の組み込みのテスト(Node で動く。ブラウザではない) | `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` |
| 検査と整形 | Ruff の検査・整形の確認、ESLint、Prettier の確認 | `unit-test-instructions.md` の4つのコマンド |
| 画面の確認 | 依頼者が、手元のブラウザでビューアを開いて見る(FR12) | `build-instructions.md` の「ビューアを開く」 |
| 画像の確認 | 依頼者が、4視点の画像を見て了承する(FR13) | `datagen/trials/it1_views.py` で描く |
| 継続的な確認 | GitHub Actions(`pages.yml`)。develop 向けのプルリクエストで走る | プルリクエストを作る |

## カバレッジの目安

行カバレッジの決まりはない(poc。Testing Contract に下限がない。要件 NFR4 も「行カバレッジの決まりはない」)。この作業は Unit に分けていないので、Unit ごとの目安もない。

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| TC-strategy | `code-generation-plan.md` > Testing Contract > `obligations.strategy_volume` | 要件ごとに1つ以上のテスト、部品ごとに正しく動く場合のテストが1つ以上 | FR1〜FR11、NFR1〜NFR3、NFR8 にテストがある(FR12・FR13 は人の確認) | `code-summary.md` の「要件とテストの対応」、`traceability.json`、pytest 106 件 | build-and-test | Met |
| TC-suite-green | `code-generation-plan.md` > Testing Contract > `obligations.scope_floor` | 既存のテストが全部通る | pytest 106/106、node --test 24/24 | 上の「テストと検査」 | build-and-test | Met |
| NFR1 | `requirements.md` > NFR1 | A 10,016〜15,022、S 13,335〜20,001、T 13,157〜19,735 | Red 12,549、Green 16,672、Blue 16,476 | `pcgen` のログ、`test_tree_point_counts_are_within_the_agreed_ranges` | build-and-test | Met |
| NFR2 | `requirements.md` > NFR2 | 同じ設定で2回作ると中身が一致する | 9ファイルともバイト単位で一致 | 上の「追加で確かめたこと」、`test_same_config_gives_identical_bytes` | build-and-test | Met |
| NFR3 | `requirements.md` > NFR3 | `site/` の下にトナカイのファイルと正解ファイルがない。データと正解はコミットしない | `site/` の下になし。両方とも git で無視 | `find site`、`git status --ignored`、`test_cli_refuses_a_ground_truth_folder_that_is_the_viewer_output_and_writes_nothing` | build-and-test | Met |
| NFR4 | `requirements.md` > NFR4 | 手元と GitHub Actions の両方で、テストが全部通る | 手元:pytest 106/106、node --test 24/24。GitHub Actions:pytest 106 passed、node --test 24 件 | 上の「テストと検査」「GitHub Actions」 | build-and-test | Met |
| NFR5 | `requirements.md` > NFR5 | 手元で4つの確認がどれも指摘なし | 4つとも指摘なし | 上の「テストと検査」 | build-and-test | Met |
| NFR6 | `requirements.md` > NFR6 | develop 向けのプルリクエストで GitHub Actions が通る | プルリクエスト #8 で build が pass(1分0秒)。deploy はプルリクエストでは飛ばす決まりどおり skipping | 上の「GitHub Actions」 | build-and-test | Met |
| NFR7 | `requirements.md` > NFR7 | 新しく取り直した環境で、同じ版の道具が入る | 新しい環境(この WSL)で `uv sync --locked` と `npm ci` が通り、固定した版が入った | 上の「ビルド」 | build-and-test | Met |
| NFR8 | `requirements.md` > NFR8 | FR1.2〜FR1.5 の誤りの場合のテストが通る | 通過 | `test_invalid_config_names_the_offending_field`、`test_scanner_name_*` ほか(pytest 106 件に含む) | build-and-test | Met |
| NFR9 | `requirements.md` > NFR9 | GitHub Actions のデータ生成の手順が通る | GitHub Actions で `pcgen` が通り、点数が手元と同じ(Red 12,549、Green 16,672、Blue 16,476) | 上の「GitHub Actions」 | build-and-test | Met |
| FR12 | `requirements.md` > FR12 | 手元のビューアで、3つのスキャンが読者に見せる名前で一覧に出て、表示できる | 依頼者が手元のブラウザ(実際のブラウザ)で開き、表示できた | 依頼者の答え「表示できた」 | build-and-test | Met |
| FR13 | `requirements.md` > FR13 | 4種類の画像を見て、依頼者が3つの点を了承する | 依頼者が4枚の画像と3Dの窓で見た。Red の角の影と、重ねたときの影を確かめた。Green と Blue のあいだの見えない側を見て120°おきを検討したが、影の奥の星(「3つがつながる」段)のために、いまの配置のままでよいと決めた | 依頼者の答え「赤単体で見たときに角の影ははっきり見える / 赤と緑が重なって角のような影は見える。」「やっぱりさっきのままでいいです」、Loop-Back Log | build-and-test | Met |

## 準備ができているか

整っている。Target Verification Matrix の13項目がすべて Met。テストと検査は手元と GitHub Actions の両方で通った(pytest 106、node --test 24、4つの検査は指摘なし)。develop 向けのプルリクエスト #8 の build が pass。

## 残っていること、限られること

- スキャナの配置:Green と Blue のあいだに、どのスキャンにも写らない側が残る(ツリーの軸のまわりの90〜150°。Red の方角を0°とする)。120°おきも試したが、Red のトナカイの影の奥が写らなくなり、影の奥の星が置けなくなるため、依頼者がいまの配置のままにすると決めた(`test-results.md` の Loop-Back Log)。
- ビューアのテスト(node --test)は Node で動くもので、ブラウザでの振る舞いは FR12 の依頼者の確認だけが証拠。
- 行カバレッジは測っていない(決まりがない)。
- develop から main へのプルリクエストは、イテレーション3が終わるまでまとめない(まとめると公開ページがツリーに替わる)。
