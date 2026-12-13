<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

2026-12-10T09:35:00Z — PR1: 形の外側を調べるテストは、スキャンの点のうち調べる場所にいちばん近い点が塗られているかで見る(形の式を測り直さないため)。調べる場所は、形の式の境から離れた点を手で選んだ。
2026-12-10T09:35:00Z — PR1: 配列の `color = [r,g,b]` は、設定の全スキャナ(visible_in だけでなく)の色に展開する。塗る相手を絞らない既存の決まり(visible_in は期待だけ)を保つため。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
2026-12-10T09:35:00Z — PR1: 正解ファイルの印は、`color` と `radius_m` をやめ、`colors`(スキャン名 → 色)と `size_m` にした(後方互換の2項目は持たない)。FR11 で要る項目と二重になるため。既存のテストはこの変更に合わせた。
2026-12-10T09:35:00Z — PR1: 手順の順を、Step 3(塗りのテスト)→ Step 4(markers.py)→ Step 2(config.py)の順でコミットした。config.py が markers.py の形の表(SHAPES)を読むため。markers.py は循環を避けるため MarkerSpec を TYPE_CHECKING でだけ読む。
2026-12-10T09:35:00Z — PR1: 過去の試し datagen/trials/it2_discs.py は、MarkerSpec の持ち方が変わって動かなくなるので、最小限直した(it3_marks.py、it3_layout.py は MarkerSpec を使わないので、そのまま)。

2026-12-10T09:47:17Z — PR1 レビュー対応: 形の点は、各形に中・外の点を複数置き、どの形も、ほかのどの形とも、どれかの点で見分けられるようにした(取り違えのテストで確かめ、8×7通りの取り違えを試して全部落ちるのも確かめた)。点は、形の式の境から0.08以上離して選んだ。
2026-12-10T09:47:17Z — PR1 レビュー対応: 色の重なりのエラーは `marker[1].color.Red: marker[0].color.Green と同じ色です` の形にし、スキャナは `scanner[0].color(Red)` と示す。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
2026-12-10T09:35:00Z — PR1: 反射強度だけの印は、全スキャナにベース色があることを設定の検証で求めた(中心の点をベース色のまま描くため)。テクスチャで塗る設定では使えなくなるが、既定の設定ではベース色がある。
2026-12-10T09:35:00Z — PR1: 色の印の intensity(反射強度の表示で描く値)は、書き出しのときに、そのスキャンで印の色になっている点の反射強度の中央値を取る(印の色はほかの印・ベース色と重ならないと設定で確かめてあるため)。.5 になるときは Python の round(偶数丸め)。
## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
2026-12-10T09:35:00Z — PR1: ビューアの loader.js は、manifest の中心の点が増えた項目(intensity、match)を、Step 12 まで読まない(今のまま動く。余分な項目は無視される)。
