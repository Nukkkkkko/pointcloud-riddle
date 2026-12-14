<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-10T08:22:31Z — Q2の「クラブ1ハート1」を、ダミーのスートとして♣をAだけ、♥をTだけに置くことと読んだ; Q3で受け取り方を見せ、依頼者が「ババ抜きがテーマ。ダミーは♣、♥、その他の図形。正解も色をそろえなくてよい」と答えたので、Q4を「どこまで色をばらけさせるか」に変えて聞き直した。
- 2026-12-10T08:22:31Z — 「段→ステージ」は、Q7の文(済んだときの文)の指摘だが、画面に出る文すべてに当てた(FR14.2); 画面の言葉がまちまちにならないようにするため。コードの名前やコメントの「段」は変えない。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-10T08:22:31Z — progress.md の「置ける8か所から選ぶ」を使わず、場所を探し直した; 9か所のうちAとSの両方に写りTに写らないのは3か所だけで、ほぼ一直線に並ぶため。25cmでは3つ目がTにかかるので、22cmにした。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-10T08:22:31Z — 境の値を20mmから2mmに下げた(FR9); 段2の印がSに写るので、20mmのままだと段1を間違えた組み方でも解ける(最小7.7mm)。中心の点にしか吸い付かないので、正しい組はほぼ0mm。印の場所を選び直す案は、置ける場所が少なく時間がかかる。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-10T09:19:44Z — 再確認は READY、Major 1件(SとTの組から基準の点を選ぶときの、重複と一直線の確かめ)と Minor 6件。決めごとを変えずに直せるので直した(FR12.1、FR12.2、FR12.3、AC2、AC9、色)。反射強度の明るさの全体の見直しをしないことは、承認の場で依頼者に確かめる。
- 2026-12-10T08:30:01Z — 確認役から Major 5件(Tの♥ダミーをステージ2で選べない、鼻の見分け方、鼻と♦の反射強度が同じ、中心の点が表示の切り替えに従わない、ステージ2の色が未定)。どれも依頼者の決めごとを変えずに直せるので、直してから見せる; Tの♥はQ3で受け取り方を示して異論がなかったので残し、基準をSとTの組にして選べるようにした(FR12.1)。承認の場で、この2点を見てほしい所に挙げる。
- 2026-12-10T08:22:31Z — 鼻の点の見分け方(物の名前か材質か)は、モデルを調べてコード生成で決める; テクスチャを使わない作りなので、色では見分けられない。
- 2026-12-10T08:22:31Z — 反射強度の表示の明るさは、ブラウザで通して確かめてから直すか決める; ♦と鼻が周りよりはっきり明るく見えるかで決める。
