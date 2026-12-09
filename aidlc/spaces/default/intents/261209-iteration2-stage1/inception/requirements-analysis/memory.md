<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-09T04:41:32Z — 色の丸がAに写ると段2を色の丸で解けてしまうので、「Aでは0点」(FR3.3)を足した; 目的の確認にはない条件で、出所(段2の作り)を要件に書いた。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-09T04:41:32Z — 接合部に自動で置く方式は残さず、1つずつ書く方式に置き換えた(FR1.4); 使い道のない処理を2つ持たないため。反射強度だけの項目も、使うイテレーション3まで作らない。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-09T04:41:32Z — 確認役から Major 3件(「写すスキャン」の働き、つないだあとの欄の状態、ビューアの値の受け取り方)。承認の場で依頼者に見てもらう。
