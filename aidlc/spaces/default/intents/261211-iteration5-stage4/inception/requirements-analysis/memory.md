<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-11T02:47:24Z — ステージ3には選ぶ操作がないので、ステージ2が済んだらステージ3とステージ4が同時に始まる形にした; progress.md の案「3つがつながったら出す」と同じ時点。依頼者が Q1 で案のとおりと答えた。
- 2026-12-11T02:47:24Z — 「位置合わせの欄の代わりに」を、「全部戻す」と結果の文の行を残す形で読んだ; Q1 の案に「全部戻す」で戻す動きがあるので、ボタンを消すと矛盾する。前提として要件に書いた。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-11T02:55:00Z — 助言のレビュー(1回)のあと、Major 2つと Minor の多くを、承認の前に要件へ直した; この作業の決まり(Major 以上は依頼者に聞く前に直す)に従った。「ステージ2クリア。」を出す行と、日本語入力の確定の Enter を足し、ハッシュのバイト列、除く空白、読み込みの検証(FR8)、判定できないときの文、速さの境(1.2倍)を書いた。鼻の色は、前提として書き、依頼者が画像で確かめる。
- 2026-12-11T03:20:00Z — 依頼者の Request Changes(答えの表記と置き方、Major を直す)のあと、もう一度レビューに出した; 前の8つは直っていた。新しい Major(答えを伏せる範囲が manifest とファイル名だけで、ビューアのコードが入っていない)は、Q2 の決めごと(開発者ツールで見ても答えは読めない)に合わせて、`site/` 全体に広げて直した。Minor も、入力欄の文字を残す、空の確かめを先にする、日本語入力の確かめ方、判定できないときの確かめ方、仮に決めた値を前提に書く、で直した。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-11T02:47:24Z — 質問は、答え方の問いと決めること3つを1回にまとめた; 進め方の決まり(決めることは候補の絵と一緒に1回で出す)に合わせ、受け付ける表記と答えの置き方を1つの質問にした。表記の案を変えたいときは、自分の言葉で答えられる。
- 2026-12-11T02:47:24Z — 答えのハッシュに塩を入れない; 表記は3つで、総当たりで当てるのは簡単。目的は開発者ツールで答えが目に入らないことで、docs/ にはすでに答えがある。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
