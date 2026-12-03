<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-02T07:18:09Z — 計画のビューアのテストコマンド(フォルダ指定)がNode v24で動かず、Step 7で一度止めた; 依頼者の判断でグロブ指定に直した。計画を書く前にNodeの版を確かめていれば防げた。
- 2026-12-02T07:18:09Z — 計画の「12色でスキャン13個まで」は計算違い(接合部ごとに3色使う); 依頼者の判断で12色のまま、スキャン5つまでと計画を直した。
- 2026-12-02T07:18:09Z — 依頼者の指示で、依頼者のファイル .gitignore に __pycache__/ を1行足した。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-02T07:18:09Z — ブラウザでの表示・操作とスマホ実機の確認は、この環境ではできず未確認; 当たり判定の半径、点サイズ、反射強度の色の満点は暫定値で、依頼者が実機で見て調整する可能性がある。
