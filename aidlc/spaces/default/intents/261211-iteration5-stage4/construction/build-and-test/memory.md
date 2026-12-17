<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

- 2026-12-12T01:36:36Z — ブラウザの通しで中心の点を押す位置は、そのスキャンの撮影位置(スキャナ座標の原点)から中心の点を見た向きで決めた; 撮影位置から見えていた点なので、手前の点に隠れない。ビューアの視点を外から動かすため、配るときだけ main.js に window.__walk の1行を足した(site/ は変えない)。
- 2026-12-12T01:36:36Z — AC1 の「影とぴったり重なる」は、A だけを表示して A の撮影位置から見た、答える前と正解のあとの画像で確かめた; 3つとも表示すると、S と T の点が影を埋めて、重なりが見えないため。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-12T01:36:36Z — Chromium に要るライブラリ(libnss3 など)と日本語のフォントを、システムに入れずに datagen/out/browser-libs/ に展開して使った; 依頼者が外から見ていて sudo を走らせられないため。依頼者が「sudo なしで Claude が用意する」を選んだ。

- 2026-12-12T01:51:52Z — 依頼者の確かめを受けて、答えの欄をパネルの外に出し(PC は画面の下の真ん中、狭い画面は上)、正解の文を画面に大きく出す形に直した; 要件の FR4(位置合わせの欄の中に出す)からの変更。依頼者の希望(ラス問なので演出を派手に)。コミットの前にスクショで見せる。

- 2026-12-12T02:11:48Z — 依頼者の希望で、正解の文を「正解！」にし、約2秒で消えてクリアのカード(「解説を見る」「閉じる」)に替わる形にした。閉じると隅に「クリア」のボタンが残り、押すとカードが開く。正解のときに視点がトナカイのまわりを1周する(7秒、ドラッグで止まる)。解説の URL は仮(https://qiita.com/)。ポストのボタンは、まず解説を優先するとして入れていない。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-12T01:36:36Z — コード生成のレビューの R-01(Minor)は、この段階では直さず、残っていることとして承認の場に出す; [finale] を必須にすると、それを書いていないテストの設定を広く直すことになる。既定の設定では起きない。


## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-12T01:36:36Z — AC7(実際の日本語入力)は、依頼者が PC の前に戻るまで確かめられない; 依頼者は外から(リモートで)見ている。
