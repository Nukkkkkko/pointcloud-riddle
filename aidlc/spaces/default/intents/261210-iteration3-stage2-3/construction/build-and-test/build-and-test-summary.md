# ビルドとテストのまとめ:イテレーション3と4(ステージ2とステージ3)

## もとにしたもの

- コード生成の段階:`code-generation-plan.md`(Step 1〜26 と Testing Contract)、`unit-test-instructions.md`、`code-summary.md`、`traceability.json`
- 要件:`inception/requirements-analysis/requirements.md`

この計画には、NFR 要件と NFR 設計の段階がありません。そのため、測れる目標は次の3つから集めました。

- 要件の NFR1〜NFR5
- 確かめること(受け入れの条件)の AC1〜AC9
- Testing Contract の決まり

## ビルドの状態と、前もって要るもの

- **ビルド**:成功しました。依存を入れ(`uv sync --locked`、`npm ci`)、既定の設定でデータを作りました(`pcgen`)。2回作ったデータは、バイト単位で同じでした。手順は `build-instructions.md`、結果は `test-results.md` にあります。
- **前もって要るもの**:uv、Open3D が読み込む Linux のライブラリ、手で確かめるためのブラウザ。

## テストの種類

テストの量は Standard です(部品ごとに5〜8のテスト、単体のテストと境目の結合の確かめ)。そのため、結合の確かめの手順書(`integration-test-instructions.md`)を作りました。性能とセキュリティの要件はないので、その手順書は作っていません。

| 種類 | 中身 | 走らせ方 | どこで動くか |
|---|---|---|---|
| データ生成のテスト | pytest。設定、形と色、反射強度の印、鼻、間違えた組み方、書き出し、既定の設定の通し | `uv run --project datagen pytest datagen/tests` | Python |
| ビューアのテスト | node:test。読み込み、ステージの流れ、位置合わせ、当たり、置き場所 | `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | Node(ブラウザではない) |
| 検査と整形 | Ruff、ESLint、Prettier | `build-instructions.md` の4つのコマンド | Python と Node |
| 結合の確かめ | 作ったデータを、ビューアの読み込みとステージの流れに通し、ステージ2の組み方 131,040 通りを試す | `integration-test-instructions.md` | Node |
| ブラウザで通す | Claude が、ヘッドレスの Chromium でステージ1〜3を押して通す | `images/walk-log.md` | 実際のブラウザのエンジン(Chromium) |
| 手での確かめ | 依頼者が、手元のブラウザと 3D の窓で見る | `test-results.md` の「依頼者の手での確かめ」 | 実際のブラウザ(依頼者の手元)と Open3D の窓 |
| 継続的な確認 | GitHub Actions(`pages.yml`)。重ねたプルリクエストでも走る | プルリクエストを出すと走る | GitHub の Ubuntu |

## カバレッジの目安

行カバレッジの決まりはありません。この作業は Unit に分けていないので、Unit ごとの目安もありません。

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| TC-strategy | `code-generation-plan.md` > Testing Contract > `obligations.strategy_volume` | 部品ごとに5〜8のテスト。単体のテストと、境目の結合の確かめ | ビューアは、部品ごとに 7〜23 件(align 9、layout 7、loader 15、pick 19、session 20、stages 23)。データ生成は pytest 280 件。境目の結合の確かめ(作ったデータ → 読み込み → ステージの流れ)を走らせた | `test-results.md` の「テストと検査」「結合の確かめ」 | build-and-test | Met |
| TC-scope-floor | `code-generation-plan.md` > Testing Contract > `obligations.scope_floor` | 狙った回帰のテストがあり、いまのテストが通ったまま | 依頼者の直しの分のテスト 11 件と、説明の文と表示切替のテスト。pytest 280/280、node 93/93 | `test-results.md` の「テストと検査」「カバレッジ」 | build-and-test | Met |
| TC-ci | `code-generation-plan.md` > Testing Contract | CI で走らせる決まり | the plan runs no CI Pipeline(`aidlc-state.md` で ci-pipeline は SKIP)。なお、PR #33〜#38 の GitHub Actions は通っている | `aidlc-state.md` | build-and-test | N/A |
| NFR1 | `requirements.md` > NFR1 | 仮の値を、設定ファイルに持つ | 印の形、色、大きさ、場所、方角、反射強度、鼻の箱と赤、境の値、文は、どれも `datagen/config.toml` にある | `code-generation/traceability.json`、`test_mesh_config.py` | build-and-test | Met |
| NFR2 | `requirements.md` > NFR2 | manifest に、本物、形、星、鼻の場所を入れない | manifest に、該当する言葉が0件。中心の点は、本物にもダミーにも同じ形で付く | `test-results.md` の「ビルド」 | build-and-test | Met |
| NFR3 | `requirements.md` > NFR3 | 自動でテストできる部品は、失敗するテストを先に書く。いまのテストは通ったまま | コード生成の段階の計画どおり。説明の文の直しも、テストを先に直して失敗を見てから直した | `code-generation/code-summary.md`、`test-results.md` | build-and-test | Met |
| NFR4 | `requirements.md` > NFR4 | データ生成が、イテレーション2と比べて大きく遅くならない | イテレーション2 2.30 秒、今 2.11 秒 | `test-results.md` の「ビルド」 | build-and-test | Met |
| NFR5 | `requirements.md` > NFR5 | 手での確かめを頼む前に、Claude が実際のブラウザでステージ1〜3を通す | ヘッドレスの Chromium で、ステージ1からステージ3まで押して通した。依頼者の直し(説明の文、表示切替)を入れたあとにも通した。エラーなし | `images/walk-log.md` | build-and-test | Met |
| AC1 | `requirements.md` > AC1 | RGB で見える本物とダミーを組むと、つながらない | Node で全組み方を試し、つながるのは本物の組だけ。依頼者が手元のブラウザで確かめた | `test-results.md` の「結合の確かめ」「依頼者の手での確かめ」 | build-and-test | Met |
| AC2 | `requirements.md` > AC2 | 反射強度で ♦ と鼻が最も明るい色で見え、RGB では見えない。204 以上の点は ♦ と鼻だけ | Chromium の画像で、反射強度のときだけ黄色に光る。データ生成の確かめが通る。依頼者が確かめた | `images/closeup-sheet.png`、`walk-3-stage2-intensity.png`、pytest | build-and-test | Met |
| AC3 | `requirements.md` > AC3 | 3組を選ぶと A がつながり、影がベース色の違いで残る | Chromium で3組を選んでつながった(ずれ 0.0 mm)。依頼者が確かめた | `images/walk-log.md`、`walk-4-cleared.png` | build-and-test | Met |
| AC4 | `requirements.md` > AC4 | A だけでは星が見えず、S では見える。A の撮影位置から、星が影の中に見える | Chromium で、A の撮影位置から3通りの表示で撮り、そのとおりに見えた。依頼者が確かめた | `images/stage3-sheet.png` | build-and-test | Met |
| AC5 | `requirements.md` > AC5 | 各ステージの画像と、鍵の一覧を依頼者に渡す | 画像を `images/` に置き、鍵の一覧と一緒に依頼者に渡した | この文書の「鍵の一覧」、`images/` | build-and-test | Met |
| AC6 | `requirements.md` > AC6 | 公開ページを置き換えたあと、実機(PC とスマホ)でステージ1とステージ2が通る | 確かめていない。公開(develop から main へのマージ)は依頼者が行い、実機での確かめはイテレーション6に回すと、依頼者が決めた(2026-12-11) | `docs/progress.md` のイテレーション6のタスク2 | イテレーション6(この計画の外) | Unverified |
| AC7 | `requirements.md` > AC7 | ステージ2が済むと、A が S と T の組に重なる(自動テスト) | `layout.test.js` が通る | `tests/viewer/layout.test.js` | build-and-test | Met |
| AC8 | `requirements.md` > AC8 | ダミーを選べ、混ぜてもつながらない | Node の全組み方で、ダミーを混ぜた組はつながらない。`pick.test.js`、`stages.test.js` が通る | `test-results.md` の「結合の確かめ」 | build-and-test | Met |
| AC9 | `requirements.md` > AC9 | ステージ2で S と T を混ぜて選んでも、1 cm 以内の重なりと一直線の確かめが働く | `session.test.js` が通る。全組み方の確かめで、一直線で断られたのが 2,520 通り、途中で断られたのが 12,960 通り | `tests/viewer/session.test.js`、`test-results.md` の「結合の確かめ」 | build-and-test | Met |

## 鍵の一覧

| ステージ | スキャン | 本物 | ダミー |
|---|---|---|---|
| 1 | Blue(T)と Green(S) | 赤、黄、白の丸。T と S で同じ色 | 桃(Blue だけ)、黒(Green だけ) |
| 2 | Red(A)と Green(S) | A の ♠ 水色 ↔ S の ♥ 紫<br>A の ♥ 青緑 ↔ S の ♦ 青<br>A の ♦ ↔ S の ♠(反射強度でだけ見える。値 250) | A:♣ 茶、四角 黄緑<br>T:♥ 濃い桃、丸 黄土、三角 えんじ |
| 3 | Green(S)だけ | 橙の星。A のトナカイの形の影の中にある | — |
| — | Green と Blue | トナカイの鼻。反射強度で光る(値 255。S に 55点、T に 36点) | — |

A の影は、角が2本とも読めるトナカイの形です(`images/stage3-sheet.png` の真ん中)。

## 準備ができているか

- **ビルド**:整っている。
- **テスト**:Target Verification Matrix の17項目のうち、Met が15、N/A が1(計画に CI Pipeline がない分)、Unverified が1(AC6)。
- **出す準備**:重ねたプルリクエスト #32〜#39 を、依頼者が develop へ順にまとめる。AC6 は、公開ページの置き換えのあとに、イテレーション6で確かめる。

## 残っていること、限られること

- **実機の確かめ(AC6)**:公開ページの置き換えのあとに、PC とスマホの実機で確かめる。依頼者の判断で、イテレーション6に回した。
- **Claude のブラウザの通し**:ヘッドレスの Chromium と SwiftShader で行った。日本語のフォントがないので、画像の中の文字は四角になる。画面の文は、ページ(DOM)から読み取った。
- **説明の文と表示切替の直し**:依頼者の直しで、2つのステージの説明の文を「つなげたい印を{base}、{moving}の順に選んでください。」にそろえ、基準の組の名前は「・」でつないだ(「Green・Blue」)。次に選ぶ点の案内と警告は「GreenとBlue」のまま。RGB と反射強度の切り替えは、「表示切替」のスイッチにし、ステージ2から出す(要件の FR14.3)。
- **依頼者の手での確かめ(直しのあと)**:新しい説明の文とスイッチは、Claude がブラウザで通して確かめた(`images/panel-sheet.png`)。依頼者の手元のブラウザでは、まだ見ていない。
- **反射強度の表示の明るさ**:全体の見直しはしていない(要件の「しないこと」)。♦ と鼻が最も明るい色で見えることは確かめた。
- **traceability**:要件の FR1.3(S で形をずらす)は、コード生成の対応表にはある。FR14.3(表示切替のスイッチ)は、ビルドとテストの段階の直しで足した。どちらも、要件の段階の ID の一覧より後に足したため、`cross-unit-traceability.md` の自動の一覧には出ない。
