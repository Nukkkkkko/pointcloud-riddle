<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-09T05:56:14Z — 手で確かめられるずれの正解は、正三角形を1.5倍に広げた対応(50 mm)にした; 計画は「回転なしで1点だけずらす」だったが、最小二乗で回転も動くので、その形は手計算できない。拡大なら回転は単位行列で、どの点も中心から50 mm ずれるので平均が手で出る。ぴったり重なる回転つきの対応(0 mm)も1つ足した。
- 2026-12-09T05:56:14Z — 印の名前と中心の点の持ち方を、設定の順ではなく名前の辞書にした; `paint_markers` は印名→スキャン名→点数、`center_points` は印名→スキャン名→位置(スキャナ座標)を返す。manifest は書き出しのときに座標の順に並べ直す。
- 2026-12-09T08:00:00Z — レビューの指摘を直したときに決めたこと(重なり): 1つの点を2つの印が塗ろうとしたら `MarkerPlacementError` で止める(上書きしない)。印の色は、ほかの印の色とも、スキャナのベース色(あるときだけ)とも違うことを、設定の読み込みで `ConfigError` にする。`visible_in` の同じ名前の重複も `ConfigError`。印が離れていれば、どちらも起きない。
- 2026-12-09T08:00:00Z — `marker_min_points` は `[scan]` の後ろに書かれていて `scan.marker_min_points` として読まれ、効いていなかった(既定値の12と同じだったのでテストが通っていた)。見出しより前に移し、既定の config.toml を tomllib で読んでトップレベルにあることを確かめるテストを足した。値が12のままだと、値を読んだかのテストでは見分けられないため、置き場所を確かめる形にした。
- 2026-12-09T08:00:00Z — `Config` の `markers`、`marker_min_points`、`center_point_scale`、`anchor`、`exclude` の dataclass の既定値を消し、既定値は `parse_config` の1か所だけにした(`Config` は `parse_config` でしか作らないため)。

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-09T05:56:14Z — `write_scans` と `write_ground_truth` の引数を、設定(Config)と中心の点を渡す形にした; 計画は引数の形まで決めていなかった。段と大きさと印の色は設定にあるので、Config を渡すのがいちばん短い。古いテスト3か所の呼び出しを直した。
- 2026-12-09T05:56:14Z — 「段が1つ以上要る」の確かめを、スキャナの確かめのあとに置いた; 先頭に置くと、既存の「名前の重なり」のテストが段の欠けで先に止まるため。`seed` の4分割は、使わない2番目を残した(分け方を変えると、ほかの乱数の値が変わってデータが変わるため)。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-09T05:56:14Z — 中心の点の大きさの既定(2.0)と最低点数の既定(12)を、設定を読むコードに既定値として持った; 計画のテスト(既定値の確かめ)に従った。仮の値をコードに埋め込まない決まりとは少し緊張するが、`config.toml` にも同じ値を明示する(Step 10)ので、差し替えは設定だけでできる。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-09T05:56:14Z — 出していない差分が、Step 7 の時点で挿入566行・削除270行(合計836行)になった; 削除の大半は接合部の自動配置(markers.py の書き直し)。400行の目安を超えたので、Step 7 で止めた。プルリクエストを分けるかは、会話の担当の判断に任せる。
- 2026-12-09T05:56:14Z — Step 7 のコミット時点で、既定の設定のテスト(`config.toml` に `[[stage]]` がない)が失敗している(13件); Step 10 で `config.toml` を書くまで直らない。計画どおり、Step 9 のテストを先に書いて Red にする前の状態。
