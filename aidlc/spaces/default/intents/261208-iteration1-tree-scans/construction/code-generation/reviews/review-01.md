## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-08T15:07:05Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | datagen/src/pcgen/scanner.py > `scan()` の揺らしの乱数(167〜172行)と `_angle_chunks` | 揺らしの乱数は、まとめて飛ばすレイの束ごとに「方位角の分、仰角の分」と交互に引いている。束の大きさは、メモリを抑えるためのコードの定数 `MAX_RAYS_PER_CHUNK`(400,000)で決まる(刻み0.15°では1束166段、全部で8束)。この定数を変えると、設定を何も変えていないのに、揺らしの向きが変わり、生成されるデータと点数が変わる。スキャナの並びを入れ替えたり足したりしても、後ろのスキャナの揺らしが変わる。NFR2(同じ設定なら同じデータ)は今のコードでは満たすが、メモリのための調整で謎のデータが知らないうちに変わる罠になる | 揺らしの乱数を束の大きさに左右されない引き方にする(例:スキャンごとにレイの総数分を先に引く、またはスキャナごとに乱数を分ける)。直さないなら、`MAX_RAYS_PER_CHUNK` のそばに「変えると生成データが変わる」と書く | New |
| R-02 | Minor | datagen/src/pcgen/mesh.py > `read_object_layout` の説明文 | 説明文は「多角形の面は頂点数-2個の三角形になる(Open3D の読み込みと同じ数え方)」と書くが、テスト `test_obj_whose_face_count_differs_from_open3d_is_refused` の説明は「四角形の面は Open3D が読まない」で、実際にそのテストは数が合わずに止まることで通っている。つまり四角形以上の面を含むモデルは必ず止まり、「頂点数-2」の数え方は使われない。説明文が事実と逆で、止まったときの文言(三角形の数が合わない)からは、モデルを三角形に分けて書き出し直せばよいことが分からない | 説明文を「三角形の面だけのモデルを使える。四角形以上の面があると止まる」に直し、エラーの文言にも、三角形に分けて書き出し直すよう書く。`datagen/config.toml` のモデルのコメント(差し替え可能)にも、三角形だけのモデルが要ることを足す | New |
| R-03 | Minor | aidlc/spaces/default/intents/261208-iteration1-tree-scans/construction/code-generation/traceability.json > FR13 の行 | FR13 の合否は「4種類の画像を依頼者に渡し、依頼者が了承する」だが、行は `OK`(対象 `datagen/trials/it1_views.py`)になっている。同じく依頼者の確認待ちの FR12 は `Deferred` にしてあり、扱いがそろっていない。code-summary.md の「走らせていないもの」でも、画像の了承はビルドとテストの段階で行うと書いている | FR13 を FR12 と同じく `Deferred` にし、対象に「画像を描くスクリプトは作った。依頼者の了承はビルドとテストの段階で行う」と書く。`OK` のままにするなら、了承がまだであることを対象の文に書く | New |
| R-04 | Minor | datagen/tests/test_markers_export.py > FR10(`write_excluded`)のテスト | 要件 NFR4 は、足した処理ごとに正しく動く場合と、少なくとも2つの誤り・境目の場合のテストを求める。FR10 の書き出し(`write_excluded`)の誤り・境目のテストは、点が0のときの1つだけ。書き出せない場所のテスト(`test_write_reports_an_unwritable_destination`)は `write_scans` と `write_ground_truth` だけを確かめ、`write_excluded` を確かめていない | `test_write_reports_an_unwritable_destination` に `write_excluded` の場合を足す(書き出せない場所で `ExportError` になる) | New |
| R-05 | Minor | datagen/src/pcgen/cli.py > `main()` の `--ground-truth` と `--out` | トナカイの点のファイルは正解ファイルと同じフォルダに書く。`--ground-truth` に `--out` と同じフォルダ(例 `site/data/ground_truth.json`)を渡すと、トナカイの点と正解ファイルが公開する `site/data/` に入り、NFR3 を破る。既定の値と `pages.yml` のコマンドでは起きないが、止める仕組みはない | 正解ファイルのフォルダが `--out` と同じときは、エラーで止める(終了コード1)。あわせて、その場合のテストを足す | New |
| R-06 | Minor | .github/workflows/pages.yml > `deploy` の条件(73行)と code-summary.md | 要件の範囲外に「公開ページ(main)を、牛からツリーに置き換えない。置き換えはイテレーション3のあと」とある。公開は main への push で、既定の設定(今はツリー)から作るので、この作業を含む develop を main にまとめた時点で公開ページがツリーに替わる。コードはこれで正しいが、そのことがどこにも書かれていない | code-summary.md の「残したこと」に、develop から main へのプルリクエストはイテレーション3が終わるまでまとめないこと(まとめると公開ページがツリーに替わること)を書く | New |
| R-07 | Minor | aidlc/spaces/default/intents/261208-iteration1-tree-scans/construction/code-generation/code-generation-plan.md > Steps | 作業中の計画では Step 1〜14 のチェックがすべて `[ ]`。コミット 2248f9d の時点ではすべて `[x]` で、code-summary.md も Step 1〜14 を実行したと書いている。計画を見た人には、どこまで済んだかが分からない | 終わった Step のチェックを `[x]` に戻し、code-summary.md の記述とそろえる | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests` | PASS: 100 passed in 2.89s(test_markers_export 22、test_mesh_config 52、test_scanner 26) | code-summary.md の件数と一致する。既定の設定で本物のモデルから1回作る通しのテストを含む |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS: tests 24、pass 24、fail 0 | ビューアの読み込みは変わらず通る(FR9) |
| `uv run --project datagen ruff check datagen` | PASS: All checks passed! | NFR5 の1つ目 |
| `uv run --project datagen ruff format --check datagen` | PASS: 17 files already formatted | NFR5 の2つ目 |
| `uv run --no-project --with nodejs-wheel npm run lint` | PASS: `eslint site/js tests/viewer eslint.config.js` が指摘なしで終わる | NFR5 の3つ目 |
| `uv run --no-project --with nodejs-wheel npm run format:check` | PASS: All matched files use Prettier code style! | NFR5 の4つ目 |
| 既定の設定で `generate()` を呼び、点数を数える(追加の確かめ) | Red 12,519、Green 16,668、Blue 16,466。外した点 8,707、6,194、2,084。印0。Open3D が「複数の材質のうち DefaultMaterial だけを変換した」と警告を出す | code-summary.md の表と一致し、NFR1 の範囲の内。警告はレイの当たり判定には関係しない |

### Summary

主な要件は、コードと動くテストで裏付けられている。物ごとの振り分け、ツリーを基準にした原点、トナカイの外しと別ファイルへの書き出し、ベース色、揺らし、Red/Green/Blue の名前、CI の4つの確認が該当する。6つのコマンドもすべて通った。指摘はどれも Minor。揺らしの乱数がコードの定数に左右される点、説明文の誤り、traceability の FR13 の扱い、`write_excluded` の誤りのテスト不足、公開フォルダへの書き出しを止める仕組みがない点、main へまとめる時期の注意書き、計画のチェックの状態の7つで、作り直しを要するものはない。
