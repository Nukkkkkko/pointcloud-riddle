<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-11T00:46:40Z — 結合の確かめを、ステージ2の組み方全部(131,040 通り)に広げた; イテレーション2の手順書の576通りの確かめは、ステージ1しか通らない。ステージ2は基準の側が S と T の組になるので、ステージ1を本物でつないだあと、組の中心の点 14 と A の 5 を全部組んだ。つながるのは本物の6通りだけ、つながらない組のずれの最小はデータ生成の確かめと同じ 11.9 mm。
- 2026-12-11T00:46:40Z — 速さの要件(NFR4)は、イテレーション2の先頭(0aa95f8)と今を、同じ環境で1回ずつ測って比べた; 別の作業の木(git worktree)で走らせ、2.30 秒と 2.11 秒。遅くなっていない。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-11T00:46:40Z — 使い捨てのスクリプト(結合の確かめ、ブラウザの通し)は、リポジトリの外ではなく `datagen/out/`(git で無視)に置いた; イテレーション2の手順書は `/tmp` に置く書き方だったが、作業のファイルはプロジェクトの中に置く決まりに合わせた。
- 2026-12-11T00:46:40Z — Playwright は 1.65.3 に固定して走らせた; 最新の 1.66.0 は、この環境に入っているブラウザ(chromium_headless_shell-1255)と版が合わず起動しない。新しいブラウザを入れずに、入っている版に合わせた。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-11T01:20:00Z — AC6(公開後の実機の確かめ)は Unverified のまま、承認の場に出す; 失敗のはしご(halt-and-ask)で聞くことは、手での確かめの質問ですでに依頼者が答えた(「あとで確かめる」)。同じことを聞き直さず、答えを記録して、承認の場で Unverified を伝える。公開(develop→main)は依頼者が行う作業で、この計画の外。
- 2026-12-11T01:20:00Z — 説明の文の区切りは、依頼者の答え「Green・BlueとRedの順」のとおり説明の文だけ「・」にし、案内の文と警告は「と」のままにした; 案内と警告は「スキャン ○○ の点」の形で、組を名詞として指すので、順に選ぶ意味に読めない。3つのレビューも、このままでよいとした。

- 2026-12-11T03:30:00Z — 表示切替のスイッチは、設定を持つステージ「から先」はずっと出す形にした; 今のステージの値だけで出し分けると、反射強度のままスイッチの無いステージに進んだとき、戻せなくなる(レビューの Major)。次のステージは今は無いが、ステージ3を足すときに困らないようにした。
- 2026-12-11T03:30:00Z — スイッチはチェックボックスに role="switch" を付けて作り、CSS は `[type='checkbox'][role='switch']` で書いた; 既にあるチェックボックスの決まりが同じ強さで後ろにあり、上書きされていた。ブラウザの通しの画像で見つけた。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-11T01:20:00Z — 依頼者から2回「日本語で書け」と言われた(要約のあとに英語で報告と質問を書いた); 会話の言葉の決まりは project.md にすでにあるので、決まりは足さない。要約のあとの最初の返答で言葉を確かめるよう、Claude の手元のメモに書いた。
