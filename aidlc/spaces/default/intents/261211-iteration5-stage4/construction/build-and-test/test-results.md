# テストの結果:イテレーション5(ステージ4)

2026-12-12 に、ブランチ `feature/it5-viewer-stage4`(PR #44、コミット `0c3c028`)で走らせました。元にしたもの:コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md`。

## ビルド

| コマンド | 結果 |
|---|---|
| `uv sync --project datagen --locked` | 成功(66 パッケージ、変更なし) |
| `uv run --no-project --with nodejs-wheel npm ci` | 成功(脆弱性 0) |
| `rm -rf site/data && uv run --project datagen pcgen --config datagen/config.toml --out site/data --ground-truth datagen/out/ground_truth.json`(2回) | 2回とも終了コード 0。2回の出力(`site/data`)はバイト単位で同じ。ログの値はイテレーション3と同じ(鼻の点 Red 0・Green 55・Blue 36、偽の組み方のずれの最小 7.7 mm と 11.9 mm) |

できたファイル:`manifest.json`、`scan_Red.bin`、`scan_Green.bin`、`scan_Blue.bin`、`finale_Red.bin`(139,072 バイト)、`finale_Green.bin`(98,160)、`finale_Blue.bin`(32,736)。manifest の `finale` は `scans`(Red 8,692、Green 6,135、Blue 2,046 点)、`hashes`(3つ)、`texts`(「答え」「答える」「正解です。」「ちがうようです。」「このページでは答えを判定できません(https で開いてください)。」)。ステージ2の `cleared` は「ステージ2クリア。」。

### 生成の時間(NFR4)

同じ環境で、直す前(`origin/feature/iteration5-stage4` の `2741715` を別の作業の木に出したもの)と今を、2回ずつ測りました。

| | 1回目 | 2回目 |
|---|---|---|
| 直す前 | 3.17 秒(最初の1回で、読み込みの待ちを含む) | 2.12 秒 |
| 今 | 2.06 秒 | 2.12 秒 |

境の値(約2.1秒の1.2倍 = 約2.5秒)に収まります。

## テストと検査

| コマンド | 結果 |
|---|---|
| `uv run --project datagen pytest datagen/tests -q` | 335 passed |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | tests 105、pass 105、fail 0 |
| `uv run --project datagen ruff check datagen` | All checks passed! |
| `uv run --no-project --with nodejs-wheel npm run lint` | エラーなし |
| `uv run --no-project --with nodejs-wheel npm run format:check` | All matched files use Prettier code style! |

単体のテストは、コード生成の段階の `unit-test-instructions.md` のコマンドを含む、全体のコマンドで1回ずつ走らせました。失敗、飛ばしたテストはありません。

## カバレッジ

行カバレッジの決まりはないので、測っていません。この作業は Unit に分けていないので、Unit ごとの目安もありません。

## 結合の確かめ(`integration-test-instructions.md`)

`uv run --no-project --with nodejs-wheel node datagen/out/integration-stage4.mjs`(Node):全部の行が OK。

- ステージ2が済む前は欄が閉じ、済むと開き、次に選ぶ点の行が「ステージ2クリア。」になる。
- 実際の manifest のハッシュで、正解になる表記9つ、間違いになる表記4つ、空になる表記3つが、どれも期待どおりに判定された。Web Crypto がないと `unavailable`、空は Web Crypto がなくても `empty`。
- 間違いのあとは欄が開いたまま、正解のあとは閉じる。全部戻すで消え、つなぎ直すとまた開く。
- つないだ変換で、A のトナカイの点から S と T のトナカイの点までの距離は、中央値 7.0 mm、95% 78.2 mm(変換なしでは中央値 67 mm)。S と T はトナカイの別の面を写しているので、95% の値は、A にしか写らない面の点の分です。

`uv run --project datagen python datagen/out/check_finale_bins.py site/data datagen/out`(Python):

| スキャン | 点数 | 座標が同じ | 反射強度が同じ | 色が違う点 | モデルの色の種類 |
|---|---|---|---|---|---|
| Red | 8,692 | はい | はい | 8,692(全部) | 29 |
| Green | 6,135 | はい | はい | 6,135(全部) | 40 |
| Blue | 2,046 | はい | はい | 2,046(全部) | 43 |

## 答えの言葉が `site/` にないこと(NFR2、AC5)

- `grep -rilaE 'reindeer|トナカイ|となかい|ﾄﾅｶｲ' site/`(作ったデータを含む):一致なし(終了コード 1)。
- `site/` の全ファイルを NFKC で正規化して小文字にしてから、「reindeer」「トナカイ」「となかい」を探した:一致なし。

## ブラウザで通す(NFR5、実際のブラウザのエンジン)

ヘッドレスの Chromium(Playwright 1.65.3、chrome-headless-shell 159.0.8154.6、描画は SwiftShader)で、localhost と LAN の IP アドレス(http)の両方で開き、ステージ1からステージ4まで通しました。結果と画像は `images/walk-log.md` にあります。正解(「となかい」を Enter で、「 ＲＥＩＮＤＥＥＲ 」を「答える」で)、間違い、空、全部戻すのあとの答え直し、LAN の IP での判定できない文が、どれも要件どおりでした。ページとコンソールのエラーはありません。

## 依頼者の確かめのあとに直したこと(答えの欄、クリアのカード、視点の1周)

依頼者がブラウザの通しの画像を見て、演出を派手にしたいと希望したので、次のように直しました。要件の FR4(答えの欄を位置合わせの欄の中に出す)からの変更です。見た目は、コミットの前に画像で依頼者に見てもらい、了承を受けました(閉じたあとのボタンの文は「クリア」から「クリアカード」に変えた)。

- 答えの欄をパネルの外に出し、画面の下の真ん中に置いた。狭い画面(700px 以下)では上、701〜1240px ではパネルに重ならないように左に寄せる。
- 正解すると「正解！」を大きく出し、約2秒でクリアのカード(「解説を見る」「閉じる」)に替える。閉じると隅に「クリアカード」のボタンが残り、押すとまたカードが開く。「全部戻す」で全部消える。
- 正解すると、視点が答えのあとに出す点のまわりを1周する(7秒)。ドラッグ、「見る」「全体を見る」、「全部戻す」で止まる。
- 文(article、close、badge)と解説の URL(`article_url`。記事を書くまでは仮の `https://qiita.com/`)を `[finale]` に足した。URL は https:// で始まるものだけを受け付け、答えの言葉を含むと止める。テストを先に書いた(pytest 328→335)。

ヘッドレスの Chromium で、PC(1600×900)、スマホ(390×844)、中くらいの幅(900×700、1000×650、1280×720)で通しました。画像は `images/clear-1-pc.png`、`images/clear-2-phone.png`、`images/clear-3-mid-width.png`。

| 確かめたこと | 結果 |
|---|---|
| 正解の直後 | 「正解！」が出て、視点が回り始める(0.5秒、1.5秒の画像) |
| 約2秒のあと | 文が消え、カードが出る。視点は回り続け、7秒で止まる(止まったあと `orbit` は null) |
| 「閉じる」→ 隅のボタン | カードが消え、ボタンだけが残る。押すとカードが開く。リンクは `https://qiita.com/` |
| 1周の途中でドラッグ / 「全体を見る」 / 「全部戻す」 | どれも1周が止まる |
| 「全部戻す」のあと | カードも隅のボタンも出ていない |
| 中くらいの幅の欄とカードの位置 | パネル(右上)と重ならない。900×700 で、欄は x 16〜528、パネルは x 544〜884 |
| ページとコンソールのエラー | なし |
| `site/` の答えの言葉(作ったデータを含む) | 一致なし |

## 依頼者の手での確かめ

| 確かめること | 状態 |
|---|---|
| 日本語入力で「となかい」と打ち、変換を確定する Enter では判定されず、確定したあとの Enter か「答える」で判定される(AC7。PC の Chrome) | まだ。依頼者は外から(リモートで)見ているので、PC の前に戻ったときに頼む |
| 画面の画像で、トナカイの見え方(鼻の重なりを含む)を確かめる | 画像を渡した。回答待ち |
