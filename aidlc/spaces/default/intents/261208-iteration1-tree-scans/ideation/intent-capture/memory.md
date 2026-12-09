<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-08T02:30:00Z — 依頼は「イテレーション1を進めたいです。」だけだったので、選択肢の中身を docs/progress.md の「イテレーション1」と docs/concept.md の「決定した案」から取った。成果物には、答えで選ばれたものだけを入れた。
- 2026-12-08T02:30:00Z — Q8 で C(外したトナカイの点を表示しない)は選ばれなかった。選ばれなかった選択肢は除外とも要件ともしない、として文書には書かなかった。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-08T02:30:00Z — 会話の最初の部分を英語で書いてしまい、依頼者から「日本語で出して」と言われた。以後は日本語で書く。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-08T02:30:00Z — ツリーの点数の「大きく違わない」の許す幅と、Inceptionで決める4点(ベース色、スキャンの名前、傾き、向き)は、要件の段階で質問する。
