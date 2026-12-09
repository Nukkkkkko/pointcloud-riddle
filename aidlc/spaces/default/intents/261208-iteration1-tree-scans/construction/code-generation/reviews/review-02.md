## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-08T15:59:01Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | datagen/src/pcgen/scanner.py > `scan()` の揺らしの乱数(167〜172行)と `_angle_chunks` | 揺らしの乱数は、まとめて飛ばすレイの束ごとに「方位角の分、仰角の分」と交互に引いている。束の大きさは、メモリを抑えるためのコードの定数 `MAX_RAYS_PER_CHUNK`(400,000)で決まる(刻み0.15°では1束166段、全部で8束)。この定数を変えると、設定を何も変えていないのに、揺らしの向きが変わり、生成されるデータと点数が変わる。スキャナの並びを入れ替えたり足したりしても、後ろのスキャナの揺らしが変わる。NFR2(同じ設定なら同じデータ)は今のコードでは満たすが、メモリのための調整で謎のデータが知らないうちに変わる罠になる | 揺らしの乱数を束の大きさに左右されない引き方にする(例:スキャンごとにレイの総数分を先に引く、またはスキャナごとに乱数を分ける)。直さないなら、`MAX_RAYS_PER_CHUNK` のそばに「変えると生成データが変わる」と書く | Resolved (reviewer) |
| R-02 | Minor | datagen/src/pcgen/mesh.py > `read_object_layout` の説明文 | 説明文は「多角形の面は頂点数-2個の三角形になる(Open3D の読み込みと同じ数え方)」と書くが、テスト `test_obj_whose_face_count_differs_from_open3d_is_refused` の説明は「四角形の面は Open3D が読まない」で、実際にそのテストは数が合わずに止まることで通っている。つまり四角形以上の面を含むモデルは必ず止まり、「頂点数-2」の数え方は使われない。説明文が事実と逆で、止まったときの文言(三角形の数が合わない)からは、モデルを三角形に分けて書き出し直せばよいことが分からない | 説明文を「三角形の面だけのモデルを使える。四角形以上の面があると止まる」に直し、エラーの文言にも、三角形に分けて書き出し直すよう書く。`datagen/config.toml` のモデルのコメント(差し替え可能)にも、三角形だけのモデルが要ることを足す | Resolved (reviewer) |
| R-03 | Minor | aidlc/spaces/default/intents/261208-iteration1-tree-scans/construction/code-generation/traceability.json > FR13 の行 | FR13 の合否は「4種類の画像を依頼者に渡し、依頼者が了承する」だが、行は `OK`(対象 `datagen/trials/it1_views.py`)になっている。同じく依頼者の確認待ちの FR12 は `Deferred` にしてあり、扱いがそろっていない。code-summary.md の「走らせていないもの」でも、画像の了承はビルドとテストの段階で行うと書いている | FR13 を FR12 と同じく `Deferred` にし、対象に「画像を描くスクリプトは作った。依頼者の了承はビルドとテストの段階で行う」と書く。`OK` のままにするなら、了承がまだであることを対象の文に書く | Resolved (reviewer) |
| R-04 | Minor | datagen/tests/test_markers_export.py > FR10(`write_excluded`)のテスト | 要件 NFR4 は、足した処理ごとに正しく動く場合と、少なくとも2つの誤り・境目の場合のテストを求める。FR10 の書き出し(`write_excluded`)の誤り・境目のテストは、点が0のときの1つだけ。書き出せない場所のテスト(`test_write_reports_an_unwritable_destination`)は `write_scans` と `write_ground_truth` だけを確かめ、`write_excluded` を確かめていない | `test_write_reports_an_unwritable_destination` に `write_excluded` の場合を足す(書き出せない場所で `ExportError` になる) | Resolved (reviewer) |
| R-05 | Minor | datagen/src/pcgen/cli.py > `main()` の `--ground-truth` と `--out` | トナカイの点のファイルは正解ファイルと同じフォルダに書く。`--ground-truth` に `--out` と同じフォルダ(例 `site/data/ground_truth.json`)を渡すと、トナカイの点と正解ファイルが公開する `site/data/` に入り、NFR3 を破る。既定の値と `pages.yml` のコマンドでは起きないが、止める仕組みはない | 正解ファイルのフォルダが `--out` と同じときは、エラーで止める(終了コード1)。あわせて、その場合のテストを足す | Resolved (reviewer) |
| R-06 | Minor | .github/workflows/pages.yml > `deploy` の条件(73行)と code-summary.md | 要件の範囲外に「公開ページ(main)を、牛からツリーに置き換えない。置き換えはイテレーション3のあと」とある。公開は main への push で、既定の設定(今はツリー)から作るので、この作業を含む develop を main にまとめた時点で公開ページがツリーに替わる。コードはこれで正しいが、そのことがどこにも書かれていない | code-summary.md の「残したこと」に、develop から main へのプルリクエストはイテレーション3が終わるまでまとめないこと(まとめると公開ページがツリーに替わること)を書く | Resolved (reviewer) |
| R-07 | Minor | aidlc/spaces/default/intents/261208-iteration1-tree-scans/construction/code-generation/code-generation-plan.md > Steps | 作業中の計画では Step 1〜14 のチェックがすべて `[ ]`。コミット 2248f9d の時点ではすべて `[x]` で、code-summary.md も Step 1〜14 を実行したと書いている。計画を見た人には、どこまで済んだかが分からない | 終わった Step のチェックを `[x]` に戻し、code-summary.md の記述とそろえる | Resolved (reviewer) |
| R-08 | Minor | datagen/src/pcgen/cli.py > `main()` の正解ファイルのフォルダと `--out` を比べる行(96行) | 比べているのは「同じフォルダか」だけ。公開するのは `site/` 全体(`pages.yml` の `upload-pages-artifact` の `path: site`)で、要件 NFR3 の合否も「`site/` の下にトナカイのファイルと正解ファイルがない」。`--out site/data --ground-truth site/ground_truth.json`(`--out` の親)や `--ground-truth site/data/hidden/t.json`(`--out` の下)は止まらずに、トナカイの点と正解ファイルが公開する束に入る。既定の値と `pages.yml` のコマンドでは起きない。traceability.json は NFR3 の対象をこの `cli.py` にして `OK` としているが、守っているのは一部だけ | 正解ファイルのフォルダが `--out` と同じ場合に加えて、`--out` の下にある場合と、`--out` を中に含む場合も止める(どちらも resolve したパスで比べる)。それぞれの場合のテストを足す。広げないなら、code-summary.md の R-05 の判断に「止めるのは同じフォルダのときだけ」と書く | New |

> R-01 Reviewer note: `_angle_rows` が仰角の段ごとに「方位角の分、仰角の分」の順で乱数を引き、`_angle_chunks` は段を分けずに束ねるだけになった。束の大きさを 180・540・250(1段より小さい)・全部で比べるテスト(ノイズあり)と、引く乱数の量が束によらないテスト、揺らし幅0で乱数を使わないテストが通る。`MAX_RAYS_PER_CHUNK` のそばのコメントも直っている。既定の設定の点数を手元で計算し直すと Red 12,549/8,692、Green 16,672/6,190、Blue 16,476/2,082 で、code-summary.md の表と一致し、NFR1 の範囲の内

> R-02 Reviewer note: `read_object_layout` の説明文、`load_target` のエラーの文言(三角形に分けて書き出し直す案内)、`datagen/config.toml` のモデルのコメントがそろって直り、テストで文言を確かめている

> R-03 Reviewer note: traceability.json の FR13 が `Deferred` になり、対象に「スクリプトは作った。依頼者の了承はビルドとテストの段階」と書かれた。FR12 と扱いがそろった

> R-04 Reviewer note: `test_write_reports_an_unwritable_destination` に `write_excluded` の場合が足された(書き出せない場所で `ExportError`)

> R-05 Reviewer note: 正解ファイルのフォルダが `--out` と同じときに、設定を読む前に終了コード1で止め、何も書かない。同じ書き方・`..` を挟んだ書き方・省略時の既定の3通りのテストが通る。ただし止めるのは「同じフォルダ」だけで、`site/` の下の別の場所は止めない(新しい指摘に書いた)

> R-06 Reviewer note: code-summary.md の「残したこと」に、develop から main へのプルリクエストはイテレーション3が終わるまでまとめないこと、まとめると公開ページがツリーに替わることが書かれた

> R-07 Reviewer note: 計画の Step 1〜14 が `[x]` に戻り、Step 15 も `[x]`。code-summary.md の「Step 1〜15 を実行した」とそろっている

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests` | PASS: 106 passed in 2.96s | code-summary.md の 106 件(mesh/config 52、scanner 29、markers/export 25)と一致 |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS: tests 24、pass 24、fail 0 | ビューアは変えておらず、既存のまま通る |
| `uv run --project datagen ruff check datagen` | PASS: All checks passed! | 指摘なし |
| `uv run --project datagen ruff format --check datagen` | PASS: 17 files already formatted | 整形済み |
| `uv run --no-project --with nodejs-wheel npm run lint` | PASS: eslint が出力なしで終わった | 指摘なし |
| `uv run --no-project --with nodejs-wheel npm run format:check` | PASS: All matched files use Prettier code style! | 整形済み |
| 既定の設定での `generate()`(ファイルは書かずに点数だけ出した) | Red 12,549(外した点 8,692)、Green 16,672(6,190)、Blue 16,476(2,082)、印 0 | code-summary.md の NFR1 の表と一致し、範囲の内 |

### Summary

前回の7つの指摘はどれも直っていて、6つの確認はすべて通り、既定の点数も文書と一致する。残るのは Minor が1つだけ。正解ファイルの置き場を止める仕組みが「`--out` と同じフォルダ」しか見ておらず、`site/` の下の別の場所に書くと NFR3 を破れてしまう。
