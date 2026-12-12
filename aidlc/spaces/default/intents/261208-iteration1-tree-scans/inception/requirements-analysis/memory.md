<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-08T05:00:00Z — 「全ファイルを一度整形する」(Q10)を、datagen/ の全体(試しのスクリプトを含む)と site/js/、tests/viewer/ と読んだ。仮定として requirements.md に書き、承認で確かめる。
- 2026-12-08T05:00:00Z — 確かめるための画像は、新しい道具を足さずに、試しのスクリプトと同じ描き方で作ると読んだ。ブラウザの自動操作は新しいライブラリにあたり、事前の相談が要るため。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-08T05:00:00Z — Minimal の目安(2〜4問)より多い12問を聞いた。progress.md の「Inceptionで決めること」4つと、依頼者が求めたリンタの相談、ESLint と整形の組み合わせから出た追加の質問があったため。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-08T05:00:00Z — ESLint は整形を受け持たないので、Prettier を足した(Q11)。道具は1つ増えるが、ESLint の見た目の規則を1つずつ選ぶより設定が少ない。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-08T05:00:00Z — ベース色と向きは仮の値。画面の画像を見て依頼者が直す。設定の値を替えるだけで済むように作る(依頼者の追加の指示)。
