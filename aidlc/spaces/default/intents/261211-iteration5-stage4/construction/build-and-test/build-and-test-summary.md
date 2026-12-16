# ビルドとテストのまとめ:イテレーション5(ステージ4)

## もとにしたもの

- コード生成の段階:`code-generation-plan.md`(Step 1〜18 と Testing Contract)、`unit-test-instructions.md`、`code-summary.md`、`traceability.json`、`reviews/review-01.md`
- 要件:`inception/requirements-analysis/requirements.md`

この計画には NFR 要件と NFR 設計の段階がないので、測れる目標は、要件の NFR1〜NFR6、受け入れの条件の AC1〜AC9、Testing Contract の決まりから集めました。

## ビルドの状態と、前もって要るもの

- **ビルド**:成功。依存を入れ、既定の設定でデータを2回作り、バイト単位で同じでした(`build-instructions.md`、`test-results.md`)。
- **前もって要るもの**:イテレーション3と同じ(uv、Open3D の Linux のライブラリ、ブラウザ)。答えの判定は https か localhost で開いたときだけ動きます。

## テストの種類

テストの量は Standard なので、結合の確かめの手順書(`integration-test-instructions.md`)を作りました。性能とセキュリティの要件はないので、その手順書は作っていません。

| 種類 | 中身 | どこで動くか |
|---|---|---|
| データ生成のテスト | pytest 335 件。正規化とハッシュ、`[finale]` の設定、モデルの色、書き出し、既定の設定の通し | Python |
| ビューアのテスト | node:test 105 件。正規化と判定、読み込み、ステージ4の流れ | Node(ブラウザではない) |
| 検査と整形 | Ruff、ESLint、Prettier | Python と Node |
| 結合の確かめ | 作ったデータを読み込み、ステージの流れ、判定に通す。公開するトナカイの点と正解ファイルの点を比べる | Node と Python |
| ブラウザで通す | Claude が、ヘッドレスの Chromium でステージ1〜4を押して通す(`images/walk-log.md`) | 実際のブラウザのエンジン(Chromium) |
| 手での確かめ | 依頼者が、手元の Chrome で日本語入力を確かめ、画像でトナカイの見え方を確かめる | 実際のブラウザ(依頼者の手元) |
| 継続的な確認 | GitHub Actions(`pages.yml`)。重ねたプルリクエストでも走る | GitHub の Ubuntu |

## カバレッジの目安

行カバレッジの決まりはありません。Unit に分けていないので、Unit ごとの目安もありません。

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| TC-strategy | `code-generation-plan.md` > Testing Contract > `obligations.strategy_volume` | 部品ごとに5〜8のテスト。単体のテストと、境目の結合の確かめ | 足した部品ごとに、test_finale・finale.test.js(共通の例17件と判定)、test_mesh_config の finale の分、loader・stages の finale の分。境目の結合の確かめ(作ったデータ → 読み込み → 流れ → 判定)を走らせた | `test-results.md` の「テストと検査」「結合の確かめ」 | build-and-test | Met |
| TC-scope-floor | `code-generation-plan.md` > Testing Contract > `obligations.scope_floor` | 狙った回帰のテストがあり、いまのテストが通ったまま | pytest 335/335、node 105/105 | `test-results.md` の「テストと検査」 | build-and-test | Met |
| TC-ci | `code-generation-plan.md` > Testing Contract | CI で走らせる決まり | the plan runs no CI Pipeline(`aidlc-state.md` で ci-pipeline は SKIP) | `aidlc-state.md` | build-and-test | N/A |
| NFR1 | `requirements.md` > NFR1 | 受け付ける表記、テクスチャ、画面の文を設定ファイルに持つ | `datagen/config.toml` の `[finale]` にある | `test_mesh_config.py`、`datagen/config.toml` | build-and-test | Met |
| NFR2 | `requirements.md` > NFR2 | `site/` に答えの言葉を入れない | grep と NFKC で正規化した検索の両方で一致なし | `test-results.md` の「答えの言葉が site/ にないこと」 | build-and-test | Met |
| NFR3 | `requirements.md` > NFR3 | 失敗するテストを先に書く。Python と JavaScript で同じ例を使う。いまのテストは通ったまま | コード生成の計画どおり。共通の例を両方のテストが読む | `code-generation/code-summary.md`、`tests/fixtures/answer_vectors.json` | build-and-test | Met |
| NFR4 | `requirements.md` > NFR4 | 生成の時間が、いまの1.2倍以内 | 直す前 2.12 秒、今 2.06〜2.12 秒 | `test-results.md` の「生成の時間」 | build-and-test | Met |
| NFR5 | `requirements.md` > NFR5 | 手での確かめを頼む前に、Claude が実際のブラウザでステージ1〜4を通す | ヘッドレスの Chromium で通した。正解、間違い、空、全部戻すのあと。エラーなし | `images/walk-log.md` | build-and-test | Met |
| NFR6 | `requirements.md` > NFR6 | Web Crypto が使えないとき、判定できない文を出す | LAN の IP(http)で開くと `crypto.subtle` が undefined になり、その文が出た | `images/walk-log.md`、`walk-10-lan-unavailable.png` | build-and-test | Met |
| AC1 | `requirements.md` > AC1 | 表記のゆれを含めて正解になり、トナカイが影とぴったり重なる。横と裏にも点がある | Node で9つの表記が正解。Chromium で「となかい」「 ＲＥＩＮＤＥＥＲ 」が正解になり、A の撮影位置から見て影に重なった。横と裏の画像に点がある | `test-results.md`、`images/A-only-sheet.png`、`walk-5`、`walk-6` | build-and-test | Met |
| AC2 | `requirements.md` > AC2 | 間違いでは「ちがうようです。」で何も出ない。空では何も起きない | Chromium で「シカ」→「ちがうようです。」、トナカイは出ない。空と空白だけでは結果の文が変わらない | `images/walk-log.md`、`walk-3-wrong.png` | build-and-test | Met |
| AC3 | `requirements.md` > AC3 | ステージ2の前は欄が出ない。済むと「ステージ2クリア。」が出て、答えたあとも残る | Chromium と Node の両方で確かめた | `images/walk-log.md`、`test-results.md` | build-and-test | Met |
| AC4 | `requirements.md` > AC4 | 正解のあとに全部戻すと、欄とトナカイが消え、つなぎ直すと欄がまた出る | Chromium で確かめた。つなぎ直したあと、もう一度正解になった | `images/walk-log.md`、`walk-9-reset.png` | build-and-test | Met |
| AC5 | `requirements.md` > AC5 | `site/`(作ったデータを含む)に答えの言葉がない | 一致なし | `test-results.md` | build-and-test | Met |
| AC6 | `requirements.md` > AC6 | Python と JavaScript で同じハッシュになる | 共通の例17件を両方のテストで確かめた。実際の manifest のハッシュで、JavaScript が正解を判定した | pytest、node:test、`integration-stage4.mjs` | build-and-test | Met |
| AC7 | `requirements.md` > AC7 | 依頼者が手元の Chrome で、変換を確定する Enter では判定されないことを確かめる | まだ。Claude はイベントを送って確かめた(isComposing、compositionstart〜compositionend の間と直後)が、実際の変換ではない。依頼者は外から見ているので、PC の前に戻ったときに確かめる | `images/walk-log.md` | build-and-test(依頼者) | Unverified |
| AC8 | `requirements.md` > AC8 | 新しい項目のない manifest と、形の違う値を断る | `loader.test.js` が通る | `tests/viewer/loader.test.js` | build-and-test | Met |
| AC9 | `requirements.md` > AC9 | LAN の IP(http)で開いて答えると、判定できない文が出る | Chromium で確かめた | `walk-10-lan-unavailable.png` | build-and-test | Met |

## 準備ができているか

- **ビルド**:整っている。
- **テスト**:18項目のうち、Met が16、N/A が1(計画に CI Pipeline がない分)、Unverified が1(AC7。依頼者の日本語入力の確かめ待ち)。
- **出す準備**:重ねたプルリクエスト #40〜#44 を、依頼者が develop へ順にまとめる。この段階の記録は #44 に足す。

## 残っていること、限られること

- **日本語入力(AC7)**:依頼者が PC の前に戻ったときに、手元の Chrome で確かめる。
- **R-01(コード生成のレビュー、Minor)**:設定から `[finale]` を消してデータを作ると、ビューアは「古い形式です…作り直してください」と出す。作り直しても直らないので、文が実際と合わない。既定の設定には `[finale]` があるので、遊ぶ人には起きない。直すには、`[finale]` を必須にして、それを書いていないテストの設定も直す必要がある。直していない。
- **R-02(コード生成のレビュー、Minor)**:答えのハッシュは、検索や総当たりで答えが分かる。`docs/concept.md` の「決めたことと理由」に書いた。
- **鼻の重なり**:トナカイを出すと、A の分の鼻(モデルの色)に、S と T の鼻(緑と青)が重なって見える(要件の仮の決め)。画像(`walk-5-correct-side.png`)で依頼者に見てもらう。
- **Claude のブラウザの通し**:この WSL には Chromium に要るライブラリと日本語のフォントがなかったので、`apt-get download` で取り、`datagen/out/browser-libs/`(git で無視)に展開して使った。描画は SwiftShader。
- **答えの欄とクリアのカード**:依頼者の確かめを受けて、答えの欄をパネルの外に出し、正解のあとに「正解！」、クリアのカード(「解説を見る」「閉じる」)、隅の「クリアカード」のボタン、視点の1周を足した(要件 FR4 からの変更。`test-results.md` の「依頼者の確かめのあとに直したこと」)。解説の URL は仮(`https://qiita.com/`)で、記事を書いたら `datagen/config.toml` を差し替える。ポストのボタンは入れていない。
- **docs の更新**:`docs/progress.md` のイテレーションの一覧とイテレーション5の結果、`docs/concept.md` の「決めたことと理由」(答えの欄、ハッシュとその限界、トナカイの色)を、できた物に合わせて直した。未決事項から「表記のゆれ」を消した。
