<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-02T06:06:48Z — 前ステージのレビュー指摘(R-01〜R-04)を、承認時にリスクとして受け入れられたものとして扱い、要件分析の質問Q1〜Q5で決めにいった; 依頼者は判定を自分で行う(Q3)と選んだので、偏りの可能性は前提として残した。
- 2026-12-02T06:06:48Z — 「ずれ」の定義を、選んだ3組の対応点同士の距離の平均(mm)とした; 企画メモの「重なり部分のずれ」は ICP 寄りの指標で、ICP は PoC の範囲外のため。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-02T06:06:48Z — 1つのスキャンだけを表示する機能(FR2.2)を足した; ばれやすさの確認に必要で、作る量は小さい。
- 2026-12-02T06:25:00Z — 依頼者がレビュー指摘のうちR-01とR-02だけ直すよう依頼; 位置合わせは「基準」と「動かす」を先に選び交互にタップする方式、印は隣り合う番号の組ごとに自動配置・対応点ごとに別色、とした。Minorの指摘(向き、色の取り方、ファイル形式、初期点数、正解データの用途、公開先)はコード生成で妥当な初期値を選ぶ。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
