## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-02T07:18:22Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | site/index.html > import map(three@0.170.0 を jsDelivr から読む)と site/js/main.js > `main()` | 画面の起動で失敗したときに、何も表示されない。jsDelivr から Three.js を取れないと `main.js` 自体が動かず、WebGL が使えない端末では `new PointViewer(...)` が `loadScans` の `.catch` の外で例外を出す。どちらの場合も赤い帯は出ず、「読み込み中…」のまま止まる。開発者ツールのないスマホ(機種は未定。要件の未決事項)で NFR1 を確かめるとき、データが悪いのか、ライブラリが取れないのか、WebGL がないのかを見分けられない。外部サービスとの境目でエラーを画面に出すという方針にも合わない。 | `index.html` に、モジュールを読み込めなかったときに赤い帯を出す小さな通常のスクリプトを置く(例:`window` の `error` イベントを使うか、数秒たっても `main.js` が動いた印がなければ帯を出す)。あわせて、`main()` の `new PointViewer(...)` を try/catch で囲み、`showLoadError` と同じ帯に「3D表示を始められませんでした(WebGL)」と理由を出す。 | New |
| R-02 | Minor | site/js/main.js > スキャンごとの「戻す」ボタンの処理と `refresh()` | 「戻す」を押すと `align-result` をいったん空にするが、そのすぐ後の `refresh()` が `lastResult` を書き戻す。そのため、スキャンを戻した後も「ずれ ○○ mm(スキャン B を A にくっつけました)」が残り、戻したはずのつなぎがまだあるように見える。「全部戻す」では `lastResult` を空にしているので、こちらは正しく消える。 | 「戻す」の処理でも `lastResult = ''` にする。または、戻したスキャンの中に最後につないだスキャンが入っているときだけ消す。 | New |
| R-03 | Minor | site/css/style.css > `@media (max-width: 700px)` の `#panel.collapsed #panel-body`、site/js/main.js > `setupPanelToggle` | スマホではパネルが最初から畳まれていて、「次に選ぶ点(基準の点 2/3)」、拒否の理由(1 cm以内、一直線)、ずれの値がすべて畳んだ中に入る。畳んだまま点をタップすると、選べたのか、なぜ拒否されたのかがわからない。NFR1(スマホでの位置合わせ)を実機で確かめるときの使い勝手に関わる。 | 畳んでいるときも、パネルの見出しの行に次に選ぶ点と最後のメッセージを1行で出す。または、位置合わせを始めたときにパネルを自動で開く。実機での確認の前に、どちらにするかを依頼者と決める。 | New |
| R-04 | Minor | site/js/main.js > `start()` のスキャン一覧(`li.innerHTML`)、site/js/loader.js > `checkEntry` | `manifest.json` のスキャン名を、文字の種類を確かめずに `innerHTML` に埋め込んでいる。今の名前は `pcgen` が作る A〜Z だけなので実害はないが、manifest を手で直したり別の生成元を使ったりすると、HTML として解釈される。 | `checkEntry` で名前を英数字だけ(例:`/^[A-Za-z0-9_-]{1,16}$/`)に限るか、一覧の行を `textContent` と `dataset` で組み立てる。 | New |
| R-05 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/construction/code-generation/code-generation-plan.md > Steps の Step 12 | Step 12(記録)のチェックが外れたままだが、`code-summary.md` と `traceability.json` はもうできている。計画を見た人が、作業が残っていると思う。 | Step 12 にチェックを付ける。 | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests` | PASS: 37 passed in 10.43s | `code-summary.md` の記載(37件すべて通過)と同じ結果になった。本物の Spot で既定の設定を作るテスト(印9か所、正解で重ねると1 cm以内、スキャン5つは作れて6つは止まる)も通っている。 |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS: tests 22, pass 22, fail 0 | `code-summary.md` の記載(22件すべて通過)と同じ結果になった。FR3.1〜FR3.7、R-05、R-10 のテストがそろっていて、どのテストファイルにも、正常な場合と2つ以上の異常・端の場合がある。 |
| ステージで決められた検証ツール | なし | ステージの定義に検証ツールは書かれていない。カバレッジの下限は poc にはないので、測っていない。 |

**確かめたこと(問題なし)**

- `align.js` の Kabsch 法:H = Σ p qᵀ、R = V·diag(1,1,d)·Uᵀ で、det(U)=+1 にしてから d を決めているので、鏡映にならない。3点では階数が2になるが、U の3列目を外積で補っているので正しく動く。
- `session.js` のつなぎ方:動かすスキャンは、まだどこにもつないでいないスキャンに限っているので、変換はいつも単位行列に重ねるだけになる。つなぎ方は木の形になり、`reset` で後からつないだスキャンを再帰的に戻し、`isComplete` は根が1つかどうかで判断している。R-10 で行き詰まったときの文も出る。
- データ生成とビューアの約束(バイナリの並び、`offsets`、リトルエンディアン、16 バイト × 点数)は `export.py`、`loader.js`、両方のテストで同じになっている。生成済みの `manifest.json` の offsets も 12N と 15N で、つじつまが合う。
- 正解ファイルは `datagen/out/` にあり、`site/` には入っていない。`pages.yml` は秘密情報を使っていない(NFR4)。
- 計算に依存する部分はすべて `site/js` の Three.js に依存しないモジュールにあり、Three.js を読み込まずに node:test で確かめられる。

**ここで判断していないこと**

- FR2.1〜FR2.5、ブラウザでの FR3 の操作、NFR1〜NFR3、FR4 は、`code-summary.md` に書かれているとおり、この環境では動かしていない。この確認でもブラウザでは確かめていない。Spot のモデルの上下の向き(Y が上か)も、ブラウザで表示して初めてわかる。

### Summary

データ生成とビューアの計算・操作のルールは、境目がはっきり分かれていて、両方のテスト(37件と22件)が実際に通る。読み込むデータの約束も両側で一致しているので、Build and Test に進めてよい。承認の前に考えてほしいのは、ライブラリを CDN から取れないときや WebGL が使えない端末で、画面が「読み込み中…」のまま何も出ない点(Major)。スマホでの確認の前に直しておくと、うまく動かないときの原因を見分けやすくなる。
