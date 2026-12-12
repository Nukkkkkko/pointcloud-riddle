## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-10
**Iteration:** 2
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | datagen/config.toml > `[[marker]]` の red・white・pink の `center`(と datagen/tests/test_markers_export.py > `test_every_wrong_way_of_pairing_is_far_over_the_threshold_and_the_real_pairing_is_exact`) | 既定の設定では、T(Blue)の中心の点 red・white・pink がつくる三角形の最小の角が 9.7° で、ビューアの「ほぼ一直線」の決まり(`session.js` の `MIN_TRIANGLE_ANGLE_DEG = 10`)より小さい。`site/data` を `loadScans` と `StageFlow` に通して、T の3つ × S の3つ × 対応のつけ方の全96通りを試すと、つながる1通り、「つながりませんでした」71通りに対し、T で red・white・pink を選ぶ24通り(ダミーの桃を含む組み方)は、3つ目の T の点で「3点がほぼ一直線に並んでいて…」と断られ、判定(FR13)まで行かない。NFR4 のテストは「本物以外の95通りはすべて境の値の2倍以上」を `mean_error_mm` だけで確かめており、ビューアの一直線の決まりを通さないので、この食い違いを捕まえない。code-summary の FR10 の確かめ(ダミー入り 326.7 mm)も、この組み方を含んでいない。ダミーを組にしたときに「つながらない」を体験させるという段1のねらいが、4分の1の組み方で別の文言にすり替わる。red/pink/yellow も 13.6° で、中心の少し外を選ぶと 10° を割りうる。 | `datagen/trials/it2_discs.py` の場所選びと既定の設定のテストに、「T の中心の点からどの3つを選んでも、S の中心の点からどの3つを選んでも、三角形の最小の角がビューアの一直線の境(10°)より十分大きい(例:15°以上)」を足し、満たすように桃(必要なら黒)の場所を選び直す。あわせて、NFR4 のテストで、一直線で断られる組み方が0通りであることも確かめる。 | Resolved (reviewer) |
| R-02 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/construction/code-generation/code-generation-plan.md > Step 18、および traceability.json > FR7.2・FR8・FR10・NFR8 の行 | Step 18 は済み([x])だが、手順に書いた「手元のサーバーで動かして画面が出ることを確かめ」と「FR10 を手で確かめる件をこのステップで一緒に行う」は、code-summary の「この環境にはブラウザがなく、画面は動かして確かめていない」のとおり行われていない。`main.js`(+89 −184)と `viewer.js` は自動テストがなく、一度も動かされていない。traceability では FR7.2・FR8・FR10・NFR8 が `OK` だが、確かめはまだない。なお、こちらで静的に確かめた範囲(`main.js` が使う DOM の id 15個がすべて `index.html` にある、`PointViewer` のメソッド名と `setScans` の引数が呼ぶ側と合う、ESLint が通る)では食い違いはなかった。 | Step 18 の確かめのうち済んでいないもの(画面が出ること、FR10)を、計画か code-summary に「ビルドとテストで依頼者が確かめる」と明記し直すか、ビルドとテストの最初に行う。traceability の手で確かめる行は、確かめが済むまで状態がそれと分かる書き方にする。 | Resolved (reviewer) |
| R-03 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/construction/code-generation/unit-test-instructions.md > 「テストの量の目安」の `stages.test.js` の行、「テストのデータ」の照合の行 | 実装と合っていない記述が残っている。`stages.test.js` の行に「違う色の組」があるが、このテストは作らなかった(code-summary の「計画から変えたこと」)。`align-case.json` の正解を「回転なしで1点だけずらした場合」としているが、実際は3つの場合(1.5倍に広げた 50 mm、回転つきの 0 mm、頂点1つを 90 mm ずらした平均 40 mm)。 | 2か所を、いまのテストの中身に合わせて書き直す。 | Resolved (reviewer) |
| R-04 | Minor | datagen/config.toml > `[[stage]]` の `hint` | 説明文にスキャンの名前("Blue"、"Green")を文字のまま書いている。FR7.1 は「スキャンの名前は manifest の名前で出す」としているが、`[[scanner]]` の名前を変えても `hint` は変わらず、設定の検証(`config.py` の `_parse_stage`)もこの食い違いを捕まえない。 | 説明文の中のスキャン名を、`{base}`・`{moving}` のような置き換えで段の設定から入れるか、名前を変えたら `hint` も直すことを設定のコメントに書く。 | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/construction/code-generation/traceability.json > `coverage` の FR9・FR9.1・FR9.2・FR12.1 の行 | 対応表が、当たりを甘くする前(2回目)の作りのまま残っている。FR9 は「幅はマウス2、ペン4、指8 px」「いちばん手前の点の元の RGB が…」、FR9.1 は「奥行き5 cm の帯は使わなくなり」、FR9.2 は「レイからの近さにも頼らない」と書いているが、いまの `pick.js` は、面から `pick_band_m`(5 cm)までの印の色の点のうち「レイにいちばん近いもの」を選び、幅は 6・8・14 px。FR12.1 は `OK` で「Aは元の位置で表示に入る」と書いているが、計画の「要件から変わった点」のとおり、A はいまTの置き場所に重ねて出る。ゲートで読む人が、要件どおりと読み違える。 | FR9・FR9.1・FR9.2 の行を、いまの当たりの決め方(面、`pick_band_m`、6・8・14 px、レイにいちばん近い印の色)と、それを確かめる `pick.test.js` のテストに書き直す。FR12.1 の行に、A の出る場所を要件から変えたこと(計画の「要件から変わった点」)を書く。 | New |
| R-06 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/construction/code-generation/code-summary.md > 冒頭の段落、「手で確かめる項目」の3つ目の項目。code-generation-plan.md > 「要件(`requirements.md`)から変わった点」の FR9.2 の項目 | 古くなった文が残っている。code-summary の冒頭は「依頼者はまだ確かめていない」と書くが、同じ文書の「依頼者の手での確かめを受けた直し」では依頼者が3回確かめている。「手で確かめる項目」は「スマホ表示のタッチは、幅を8 pxにしたので」と書くが、いまの指の幅は 14 px(`pick_px_touch`)。また、同じ見出しの下の項目のうち、どれが依頼者の3回の確かめで済んでいて、どれが残っているかが分からない(「ブラウザがない」の断りも2回ある)。計画の FR9.2 の項目は「「いちばん手前の点で決める」に替わった」と書くが、3回目の直しのあとは「面から `pick_band_m` までの印の色の点のうち、レイにいちばん近いもの」になっている。 | code-summary の冒頭と、指の幅の文を、いまの状態に直す。「手で確かめる項目」を、依頼者の確かめで済んだものと、残っているもの(少なくとも、3回目の直しのあとの当たり、FR10、NFR8、NFR9)に分ける。計画の FR9.2 の項目を、いまの決め方に合わせる。 | New |
| R-07 | Minor | site/js/viewer.js > `pickPoint`(`this.raycaster.intersectObject(entry.points, false)`) | 当たりは、次に選ぶスキャンの点だけにレイを当てて決めるので、別のスキャンの点は印を隠さない。TとSは横に並べて置くので、視点を回してSがTの印の手前に来ると、Sの点の上を押してもTの奥の印が選ばれる(逆も同じ)。計画とコメントの「手前の枝や葉に隠れた印は選べない」は同じスキャンの中だけの話で、この振る舞いはどこにも書かれていない。段1では見えている所を押すことがほとんどなので害は小さいが、段2以降でスキャンが重なると目立つ。 | ほかの表示中のスキャンの点も、面を決める点として `choosePick` に渡す(印の色は選ぶスキャンの中心の点だけで判定する)か、「別のスキャンの点は印を隠さない」ことを計画の当たりの決め方に書き、段2の課題として残す。 | New |
| R-08 | Minor | datagen/src/pcgen/config.py > `parse_config` の `_positive(viewer, "pick_band_m" …, default=0.05)`、`pick_px_mouse`(6)、`pick_px_pen`(8)、`pick_px_touch`(14)、`scan_gap_m`(0.5)、`grid_size_m`(6.0)、`grid_step_m`(0.5)、`grid_color`(48, 54, 61) | 手で確かめて決める仮の値が、`config.toml` と、`config.py` の省いたときの既定値の2か所にある。`config.toml` だけで差し替えられるので決まり(仮の値は設定ファイルに持つ)は守れているが、設定から項目を消すと、何も言わずにコードの値が使われ、どちらが正しいか分からなくなる。 | 新しく足した `[viewer]` の仮の値は省けない項目にして、既定値は `config.toml` だけに持つ。省ける形を残すなら、既定値がコードにあることを `config.toml` のコメントに書く。 | New |
| R-09 | Minor | datagen/tests/test_markers_export.py > `MIN_PICK_ANGLE_DEG = 15.0` とそのコメント、site/js/session.js > `MIN_TRIANGLE_ANGLE_DEG = 10` | R-01 の直しで、データ生成のテストは「ビューアの一直線の境10°」より余裕のある15°を確かめるが、10° とのつながりはコメントだけ。`session.js` の境の値を15°より大きくしても、どのテストも落ちず、R-01 と同じ食い違いが黙って戻る。 | ビューアの一直線の境を、データとビューアで共有する場所(例:`tests/fixtures/` の JSON や manifest の段の設定)に置いて両方のテストから読むか、node 側に「`MIN_TRIANGLE_ANGLE_DEG` が15°未満である」ことを確かめるテストを1つ足す。 | New |

> R-01 Reviewer note: 印5つを半径5 cm で選び直し、`test_no_three_center_points_of_a_scan_are_close_to_a_line`(どの3つの中心の点も最小の角 `MIN_PICK_ANGLE_DEG` = 15° 以上)を足した。こちらで `site/data` を `loadScans` と `StageFlow` に通し、T の中心の点の並べ方24通り × S の24通り = 576通りを試すと、つながる6通り(赤・黄・白を同じ順で対応させたもの)、「つながりませんでした」570通り、一直線で断られる0通り。

> R-02 Reviewer note: 計画の Step 18、code-summary の「手で確かめる項目」、traceability の FR7.2・FR8・FR10・NFR8(`Deferred`)で、画面での確かめが残っていることが分かる書き方になった。ただし code-summary に古い文が残っている(新しい指摘の2つ目)。

> R-03 Reviewer note: unit-test-instructions.md から「違う色の組」がなくなり、`align-case.json` の説明が3つの場合(50 mm、0 mm、40 mm)になった。

> R-04 Reviewer note: `hint` が `{base}`・`{moving}` になり、`StageFlow.hint()` が段の設定のスキャン名に入れ替える。知らない置き換えの名前は `config.py` の `_parse_stage` で止まる。

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests -q` | PASS:165 passed(2.55s) | code-summary の件数(165)と合う |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS:tests 61、pass 61、fail 0 | code-summary の件数(61)と合う |
| `uv run --project datagen ruff check datagen` | PASS:All checks passed! | 指摘なし |
| `uv run --no-project --with nodejs-wheel npm run lint` | PASS(ESLint の指摘なし) | 指摘なし |
| `site/data` を `loadScans` と `StageFlow` に通し、T と S の中心の点の並べ方を全部(24 × 24 = 576通り)試す(使い捨ての `node -e`、ファイルは書かない) | つながる6、つながらない570、一直線で断られる0 | R-01 が直ったことの裏付け。つながるのは本物3つを同じ順に対応させた 3! = 6通りだけ |
| traceability.json の状態の集計 | OK 44、Deferred 5(FR7.2、FR8、FR10、NFR8、NFR9)、要件の ID 49個 | R-02 の直しを確かめた。中身が古い行は新しい指摘の1つ目 |
| `site/data/manifest.json` の中身と `config.toml` の照合 | 段、`center_point_scale`、`scan_gap_m`、`grid`、`pick`(0.05、6・8・14)、Blue と Green の中心の点(4つずつ、Red は0)が設定と合う | 仮の値は設定 → manifest → loader の道で渡っている |

### Summary

R-01〜R-04 はすべて直っていて、R-01 は実データの全576通りで一直線で断られる組み方が0通りであることを確かめた。手での確かめを受けた変更(置き場所を表示の変換だけに足し、位置合わせはスキャナ座標のまま扱う `layout.js`、色で決める当たりと、覆う点で面を決めて甘くする `choosePick`、ダブルクリックの取りやめ、格子と「見る」ボタン)は、座標の受け渡しが筋が通っていて、仮の値は設定から manifest を通して渡り、要件から変わった点も計画に残っている。残るのは、対応表とまとめの古い記述、スキャンをまたいだ隠れ、既定値の二重持ちなどの Minor だけ。
