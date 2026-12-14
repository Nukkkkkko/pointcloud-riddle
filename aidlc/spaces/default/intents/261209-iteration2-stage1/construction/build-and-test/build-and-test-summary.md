# ビルドとテストのまとめ:イテレーション2(段1が遊べる)

元にしたもの:コード生成の段階の `code-generation-plan.md`(Step 1〜19、「依頼者の手での確かめを受けて変えたこと」「要件から変わった点」、Testing Contract)、`unit-test-instructions.md`、`code-summary.md`、`traceability.json`、要件 `inception/requirements-analysis/requirements.md`。この計画には NFR 要件と NFR 設計の段階がないので、測れる目標は、要件の NFR1〜NFR9、手で確かめる要件(FR7.2、FR8、FR10)と、Testing Contract の決まりから集めた。

## ビルドの状態と前もって要るもの

- ビルド:成功。依存を入れ(`uv sync --locked`、`npm ci`)、既定の設定でデータを作った(`pcgen`)。手順は `build-instructions.md`、結果は `test-results.md`。
- 前もって要るもの:uv、Open3D が読み込む Linux のライブラリ(`libgl1`、`libegl1`、`libgomp1`、`libusb-1.0-0`)、手で確かめるためのブラウザ。

## テストの種類

テストの決まりは Standard(部品ごとに5〜8のテスト、単体のテストと境目の結合の確かめ)。そのため、この段階では結合の確かめの手順書(`integration-test-instructions.md`)を作った。性能とセキュリティの要件はないので、その手順書は作らない。

| 種類 | 中身 | 走らせ方 | どこで動くか |
|---|---|---|---|
| データ生成のテスト | pytest。設定、印を塗る、写り方、中心の点、書き出し、正解ファイル、既定の設定での通しの確認(偽の組のずれ、三角形の角、一直線) | `uv run --project datagen pytest datagen/tests` | Python |
| ビューアのテスト | node:test。読み込み、段の流れ、位置合わせ、選び方、置き場所 | `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | Node(ブラウザではない) |
| 検査と整形 | Ruff の検査・整形の確認、ESLint、Prettier の確認 | `build-instructions.md` の4つのコマンド | Python と Node |
| 結合の確かめ | 作ったデータを、ビューアの読み込みと段の流れに通し、576通りの組み方を試す | `integration-test-instructions.md` | Node |
| 画面の確かめ | 依頼者が、手元のブラウザでビューアを開いて見る | `build-instructions.md` の「ビューアを開く」 | 実際のブラウザ(依頼者の手元) |
| 見た目の確かめ | 依頼者が、4視点の画像と、正解の変換で重ねた点群の3Dの窓を見る | `datagen/trials/it1_views.py`、`it1_view3d.py` | 画像と Open3D の窓 |
| 継続的な確認 | GitHub Actions(`pages.yml`)。重ねたプルリクエストでは走らないので、手動の実行で走らせた | `build-instructions.md` の「GitHub Actions」 | GitHub の Ubuntu |

## カバレッジの目安

行カバレッジの決まりはない(poc。Testing Contract の `scope_floor` は「いまのテストを保つ」で、下限がない)。この作業は Unit に分けていないので、Unit ごとの目安もない。

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| TC-strategy | `code-generation-plan.md` > Testing Contract > `obligations.strategy_volume` | 部品ごとに5〜8のテスト。単体のテストと、境目の結合の確かめ | ビューアの部品ごとに、pick 14、loader 13、stages 10、session 10、align 9、layout 5。データ生成は pytest 165(パラメータ違いを含む)。境目の結合の確かめ(作ったデータ → 読み込み → 段の流れ)を走らせた | `test-results.md` の「テストと検査」「結合の確かめ」、`unit-test-instructions.md` | build-and-test | Met |
| TC-scope-floor | `code-generation-plan.md` > Testing Contract > `obligations.scope_floor` | いまのテストが通ったまま | pytest 165/165、node 61/61 | `test-results.md` の「テストと検査」 | build-and-test | Met |
| TC-ci | `code-generation-plan.md` > Testing Contract | CI で走らせる決まり | the plan runs no CI Pipeline(`aidlc-state.md` で ci-pipeline は SKIP)。なお、GitHub Actions は手動の実行で通した | `aidlc-state.md` | build-and-test | N/A |
| FR7.2 | `requirements.md` > FR7.2 | 行ごとの「戻す」がない | 依頼者が実際のブラウザで確かめ、問題なし | 依頼者の答え「特に問題ありませんでした」(2026-12-10)、`test-results.md` の「依頼者の手での確かめ」 | build-and-test | Met |
| FR8 | `requirements.md` > FR8 | 中心の点が、ほかの点より大きく描かれ、点サイズのスライダーに合わせて変わる | 依頼者が実際のブラウザで確かめ、問題なし | 同上 | build-and-test | Met |
| FR10 | `requirements.md` > FR10 | 色の違う印どうしを組にして選べ、ずれだけで判定される | 依頼者が実際のブラウザで、色の違う組を選び、「つながりませんでした」と出てSが動かないことを確かめた。Node の結合の確かめでも、色を取り違えた組み方はどれもつながらなかった(570通り) | 依頼者の答え、`test-results.md` の「結合の確かめ」 | build-and-test | Met |
| NFR1 | `requirements.md` > NFR1 | 仮の値は設定ファイルに持ち、ビューアは manifest から受け取る | 印、中心の点の大きさ、段、横のあき、格子、当たりの値は、どれも `config.toml` にあり、manifest を通る。ビューアのコードに残る値は、タップとみなす移動量(8 px)などの操作の定数 | `test_mesh_config.py`、`test_markers_export.py`、`loader.test.js`、コード生成の設計のレビュー(2回目、READY) | build-and-test | Met |
| NFR2 | `requirements.md` > NFR2 | 公開するデータから、どの印が本物か分からない | manifest に「dummy、real、本物、ダミー」が0件。中心の点は本物にもダミーにも同じ形で付く | `test-results.md` の「ビルド」、`test_manifest_has_stages_point_scale_and_centers_in_coordinate_order_without_saying_which_is_real` | build-and-test | Met |
| NFR3 | `requirements.md` > NFR3 | 同じ設定から同じバイト列 | 2回作った9ファイルがバイト単位で一致 | `test-results.md` の「ビルド」、`test_same_config_gives_identical_bytes_and_logs_the_counts` | build-and-test | Met |
| NFR4 | `requirements.md` > NFR4 | 偽の組と取り違えた組のずれが 40 mm 以上、本物は 1 mm 以下 | 偽の組の最小のずれ 73.1 mm、本物 0 mm。結合の確かめで、つながるのは同じ色の本物の組だけ(576通り中6通り)、一直線で断られる組み方0 | `test_every_wrong_way_of_pairing_is_far_over_the_threshold_and_the_real_pairing_is_exact`、`test-results.md` の「結合の確かめ」 | build-and-test | Met |
| NFR5 | `requirements.md` > NFR5 | 本物3つの三角形の最小の角が30°以上 | 33.7° | `test_the_three_real_discs_make_a_triangle_with_no_small_angle` | build-and-test | Met |
| NFR6 | `requirements.md` > NFR6 | 判定、巻き戻し、クリア後の状態、選ぶ規則を、描画に依存しない形で Node のテストで確かめる | `session.js`、`stages.js`、`pick.js`、`layout.js` は Three.js を読み込まず、node:test で確かめている | `tests/viewer/*.test.js`(61件) | build-and-test | Met |
| NFR7 | `requirements.md` > NFR7 | pytest と node:test が通り、既定の設定でデータを作れる(GitHub Actions の確認が通る) | 手元:pytest 165、node 61。GitHub Actions:実行 48450098882 が success(テスト、データ生成、公開用の束づくり) | `test-results.md` の「テストと検査」「GitHub Actions」 | build-and-test | Met |
| NFR8 | `requirements.md` > NFR8 | 開発者ツールのスマホの画面とタッチ操作で、中心の点が選べる | 依頼者が手元のブラウザの開発者ツールで確かめ、問題なし | 依頼者の答え「特に問題ありませんでした」 | build-and-test | Met |
| NFR9 | `requirements.md` > NFR9 | 画像と3Dの窓で見られ、仮に決めたことを一緒に伝える。黒のダミーが印として読める | 4視点の画像を描き、3Dの窓の開き方を伝え、仮の値を一覧で伝えた。依頼者が見て、問題なし | `datagen/out/it2_views/`(公開しない)、依頼者の答え | build-and-test | Met |

## 準備ができているか

- ビルド:整っている。
- テスト:整っている。Target Verification Matrix の15項目のうち14項目が Met、1項目が N/A(計画に CI Pipeline がない分)。
- 出す準備:整っている。重ねたプルリクエスト #15〜#30 を、依頼者が develop へ順にまとめる。

## 残っていること、限られること

- 画面での振る舞い(FR7.2、FR8、FR10、NFR8)と見た目(NFR9)の証拠は、依頼者が手元のブラウザで確かめた答えだけ。この環境で実際のブラウザを動かしたテストはない(node:test は Node で動く)。
- スマホの実機では確かめていない。ペンと指の当たりの幅(8 px、14 px)は、実機で確かめていない仮の値(`docs/progress.md` の「作り込みで直すこと」)。
- Green のスキャナからは、本物の3つが斜めになって細長く見える。依頼者は遊んで、押せることを確かめた。
- 設計のレビュー(2回目)で残した3つ(別のスキャンの点は印を隠さない、仮の値が設定とコードの既定値の両方にある、一直線の物差しのつながり)と、反射強度でだけ見える印がいまの当たりでは選べないことは、`docs/progress.md` に書いた。
- 重ねたプルリクエスト(#16〜#30)では、Actions が走らない。手動の実行で先頭のブランチを通した。develop にまとめるときに、もう一度走る。
- develop から main へのプルリクエストは、イテレーション3が終わるまでまとめない(まとめると公開ページがツリーに替わる)。
