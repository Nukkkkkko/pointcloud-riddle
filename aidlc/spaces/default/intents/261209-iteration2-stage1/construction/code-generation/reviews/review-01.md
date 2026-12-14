## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-09
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | datagen/config.toml > `[[marker]]` の red・white・pink の `center`(と datagen/tests/test_markers_export.py > `test_every_wrong_way_of_pairing_is_far_over_the_threshold_and_the_real_pairing_is_exact`) | 既定の設定では、T(Blue)の中心の点 red・white・pink がつくる三角形の最小の角が 9.7° で、ビューアの「ほぼ一直線」の決まり(`session.js` の `MIN_TRIANGLE_ANGLE_DEG = 10`)より小さい。`site/data` を `loadScans` と `StageFlow` に通して、T の3つ × S の3つ × 対応のつけ方の全96通りを試すと、つながる1通り、「つながりませんでした」71通りに対し、T で red・white・pink を選ぶ24通り(ダミーの桃を含む組み方)は、3つ目の T の点で「3点がほぼ一直線に並んでいて…」と断られ、判定(FR13)まで行かない。NFR4 のテストは「本物以外の95通りはすべて境の値の2倍以上」を `mean_error_mm` だけで確かめており、ビューアの一直線の決まりを通さないので、この食い違いを捕まえない。code-summary の FR10 の確かめ(ダミー入り 326.7 mm)も、この組み方を含んでいない。ダミーを組にしたときに「つながらない」を体験させるという段1のねらいが、4分の1の組み方で別の文言にすり替わる。red/pink/yellow も 13.6° で、中心の少し外を選ぶと 10° を割りうる。 | `datagen/trials/it2_discs.py` の場所選びと既定の設定のテストに、「T の中心の点からどの3つを選んでも、S の中心の点からどの3つを選んでも、三角形の最小の角がビューアの一直線の境(10°)より十分大きい(例:15°以上)」を足し、満たすように桃(必要なら黒)の場所を選び直す。あわせて、NFR4 のテストで、一直線で断られる組み方が0通りであることも確かめる。 | New |
| R-02 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/construction/code-generation/code-generation-plan.md > Step 18、および traceability.json > FR7.2・FR8・FR10・NFR8 の行 | Step 18 は済み([x])だが、手順に書いた「手元のサーバーで動かして画面が出ることを確かめ」と「FR10 を手で確かめる件をこのステップで一緒に行う」は、code-summary の「この環境にはブラウザがなく、画面は動かして確かめていない」のとおり行われていない。`main.js`(+89 −184)と `viewer.js` は自動テストがなく、一度も動かされていない。traceability では FR7.2・FR8・FR10・NFR8 が `OK` だが、確かめはまだない。なお、こちらで静的に確かめた範囲(`main.js` が使う DOM の id 15個がすべて `index.html` にある、`PointViewer` のメソッド名と `setScans` の引数が呼ぶ側と合う、ESLint が通る)では食い違いはなかった。 | Step 18 の確かめのうち済んでいないもの(画面が出ること、FR10)を、計画か code-summary に「ビルドとテストで依頼者が確かめる」と明記し直すか、ビルドとテストの最初に行う。traceability の手で確かめる行は、確かめが済むまで状態がそれと分かる書き方にする。 | New |
| R-03 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/construction/code-generation/unit-test-instructions.md > 「テストの量の目安」の `stages.test.js` の行、「テストのデータ」の照合の行 | 実装と合っていない記述が残っている。`stages.test.js` の行に「違う色の組」があるが、このテストは作らなかった(code-summary の「計画から変えたこと」)。`align-case.json` の正解を「回転なしで1点だけずらした場合」としているが、実際は3つの場合(1.5倍に広げた 50 mm、回転つきの 0 mm、頂点1つを 90 mm ずらした平均 40 mm)。 | 2か所を、いまのテストの中身に合わせて書き直す。 | New |
| R-04 | Minor | datagen/config.toml > `[[stage]]` の `hint` | 説明文にスキャンの名前("Blue"、"Green")を文字のまま書いている。FR7.1 は「スキャンの名前は manifest の名前で出す」としているが、`[[scanner]]` の名前を変えても `hint` は変わらず、設定の検証(`config.py` の `_parse_stage`)もこの食い違いを捕まえない。 | 説明文の中のスキャン名を、`{base}`・`{moving}` のような置き換えで段の設定から入れるか、名前を変えたら `hint` も直すことを設定のコメントに書く。 | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests` | PASS:157 passed(2.63s) | code-summary の件数(157)と合う |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS:tests 46、fail 0 | code-summary の件数(46)と合う |
| `uv run --project datagen ruff check datagen` | PASS:All checks passed! | 指摘なし |
| `uv run --no-project --with nodejs-wheel npm run lint` | PASS(ESLint の出力に指摘なし) | 指摘なし |
| traceability.json のテストの参照の解決(各 `ファイル::名前` がそのファイルにあるか、grep で照合) | PASS:参照はすべて解決。要件の ID は requirements.md の49個と一致。状態は OK 48、Deferred 1(NFR9) | 対応表に抜けや壊れた参照はない |
| `site/data` を `loadScans` と `StageFlow` に通し、中心の点の全96通りの組み方を試す(使い捨ての `node -e`、ファイルは書かない) | つながる 1、つながらない 71、一直線で断られる 24(すべて T で red・white・pink を選ぶ組) | Major の指摘の根拠。T の三角形の最小の角:red/white/pink 9.7°、red/pink/yellow 13.6°、white/pink/yellow 20.7°、red/white/yellow 33.7° |
| `main.js` の `$('…')` の id と `index.html` の照合 | PASS:15個すべてある | 画面のつなぎの静的な確かめ(動かしてはいない) |

### Summary

自動テスト・検査はすべて通り、要件との対応表も壊れておらず、計画の各手順(設定、型抜き、書き出し、読み込み、段の流れ、選び方)は実装と合っていて、崩せなかった。いちばん大きい問題は、既定の色の丸の配置で、ダミーの桃を含む T の3点(red・white・pink)がビューアの「一直線」の境を割っていて、24通りの組み方が FR13 の判定に届かないことで、場所選びの条件とテストに「どの3点の組も一直線にならない」を足して直すのがよい。
