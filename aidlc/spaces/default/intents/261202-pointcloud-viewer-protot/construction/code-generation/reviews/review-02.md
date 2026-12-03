## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-02T08:47:15Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | site/index.html > import map(three@0.170.0 を jsDelivr から読む)と site/js/main.js > `main()` | 画面の起動で失敗したときに、何も表示されない。jsDelivr から Three.js を取れないと `main.js` 自体が動かず、WebGL が使えない端末では `new PointViewer(...)` が `loadScans` の `.catch` の外で例外を出す。どちらの場合も赤い帯は出ず、「読み込み中…」のまま止まる。開発者ツールのないスマホ(機種は未定。要件の未決事項)で NFR1 を確かめるとき、データが悪いのか、ライブラリが取れないのか、WebGL がないのかを見分けられない。外部サービスとの境目でエラーを画面に出すという方針にも合わない。 | `index.html` に、モジュールを読み込めなかったときに赤い帯を出す小さな通常のスクリプトを置く(例:`window` の `error` イベントを使うか、数秒たっても `main.js` が動いた印がなければ帯を出す)。あわせて、`main()` の `new PointViewer(...)` を try/catch で囲み、`showLoadError` と同じ帯に「3D表示を始められませんでした(WebGL)」と理由を出す。 | Resolved (reviewer) |
| R-02 | Minor | site/js/main.js > スキャンごとの「戻す」ボタンの処理と `refresh()` | 「戻す」を押すと `align-result` をいったん空にするが、そのすぐ後の `refresh()` が `lastResult` を書き戻す。そのため、スキャンを戻した後も「ずれ ○○ mm(スキャン B を A にくっつけました)」が残り、戻したはずのつなぎがまだあるように見える。「全部戻す」では `lastResult` を空にしているので、こちらは正しく消える。 | 「戻す」の処理でも `lastResult = ''` にする。または、戻したスキャンの中に最後につないだスキャンが入っているときだけ消す。 | Resolved (reviewer) |
| R-03 | Minor | site/css/style.css > `@media (max-width: 700px)` の `#panel.collapsed #panel-body`、site/js/main.js > `setupPanelToggle` | スマホではパネルが最初から畳まれていて、「次に選ぶ点(基準の点 2/3)」、拒否の理由(1 cm以内、一直線)、ずれの値がすべて畳んだ中に入る。畳んだまま点をタップすると、選べたのか、なぜ拒否されたのかがわからない。NFR1(スマホでの位置合わせ)を実機で確かめるときの使い勝手に関わる。 | 畳んでいるときも、パネルの見出しの行に次に選ぶ点と最後のメッセージを1行で出す。または、位置合わせを始めたときにパネルを自動で開く。実機での確認の前に、どちらにするかを依頼者と決める。 | Resolved (reviewer) |
| R-04 | Minor | site/js/main.js > `start()` のスキャン一覧(`li.innerHTML`)、site/js/loader.js > `checkEntry` | `manifest.json` のスキャン名を、文字の種類を確かめずに `innerHTML` に埋め込んでいる。今の名前は `pcgen` が作る A〜Z だけなので実害はないが、manifest を手で直したり別の生成元を使ったりすると、HTML として解釈される。 | `checkEntry` で名前を英数字だけ(例:`/^[A-Za-z0-9_-]{1,16}$/`)に限るか、一覧の行を `textContent` と `dataset` で組み立てる。 | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/construction/code-generation/code-generation-plan.md > Steps の Step 12 | Step 12(記録)のチェックが外れたままだが、`code-summary.md` と `traceability.json` はもうできている。計画を見た人が、作業が残っていると思う。 | Step 12 にチェックを付ける。 | Unresolved |
| R-06 | Minor | site/index.html > 通常のスクリプト(`window.addEventListener('error', ...)`) | 帯を出すのは「script 要素の読み込みに失敗したとき」だけで、`target` が `SCRIPT` でない error は捨てている。モジュールを動かした時点で起きる例外(Three.js の中で投げられた例外や、import map に対応していないブラウザで `three` という名前を解決できないとき)は `window` に向けて報告されるので、この処理では拾えず、画面は「読み込み中…」のままになる。また帯の文言には `three` の URL ではなく `js/main.js` の URL が入り、`main.js` 自体が 404 のときも「jsDelivr に接続できない可能性」と出る。依頼者のスマホが新しければ問題にならないが、NFR1 の確認で何も出ずに止まったときの手がかりがない。 | 同じ処理で `event.target === window` の error も受け、`#status` がまだ「読み込み中…」なら帯に `event.message` を出す。文言は「画面の部品(Three.js など)を読み込めませんでした」のように、どの部品か決めつけない言い方にする。少なくとも、実機確認の手順に「止まったときは DevTools のコンソールを見る」を書いておく。 | New |

> R-01 Reviewer note: `site/index.html` の import map の後、`js/main.js` より前に通常のスクリプトを置き、`window` の capture で `SCRIPT` 要素の `error` を受けて赤い帯(`#load-error`)と「読み込めませんでした。」を出している。モジュールの依存(`three`)の取得に失敗したときは仕様上 `main.js` の script 要素に error が来るので、これで受けられる。`main()` は `new PointViewer(...)` を try/catch で囲み、「3D表示を始められませんでした(WebGL):理由」を同じ帯に出している(`viewer.js` の 68 行目で `THREE.WebGLRenderer` を作るので、WebGL がないときの例外もここで受けられる)。ただしブラウザでは確かめていない(code-summary.md にも未確認と書かれている)。帯の文言にはモジュールの URL ではなく `main.js` の URL が入る点は、次の新しい指摘と合わせて見てほしい。

> R-02 Reviewer note: `site/js/main.js` のスキャンごとの「戻す」のクリック処理で、`refresh()` の前に `lastResult = ''` にしている。`let lastResult` の宣言(101 行目)はクリック処理より後ろにあるが、クリックは `start()` が最後まで動いた後にしか起きないので、宣言前に使うエラーにはならない。

> R-03 Reviewer note: 見出しに `#panel-summary`(`role="status"`)を足し、`renderSummary()` で「次に選ぶ点 / 最後のメッセージ / ずれ」を1行にまとめ、`#panel.collapsed .panel-summary:not(:empty)` のときだけ出している。`setMessage()` と `refresh()` の両方から呼んでおり、メッセージの種類で色も変わる。行き詰まりの文(`#align-stuck`)は入れないと code-summary.md に決めたこととして書かれている。実機での見え方は未確認。

> R-04 Reviewer note: `site/js/loader.js` の `checkEntry` で `SCAN_NAME_PATTERN = /^[A-Za-z0-9_-]{1,16}$/` に合わない名前を、`manifest.json` と理由付きの `LoadError` にしている。`main.js` の一覧の行は `createElement` / `textContent` / `setAttribute` で組み立て、`innerHTML` は使っていない。`tests/viewer/loader.test.js` に、拒否する名前6種(スクリプトを含むもの、空、空白、日本語、17文字、`"`)と受け付ける16文字の名前のテストが足され、通っている。データ生成側の名前は `config.py` の `_scanner_name` で A〜Z に限られるので、生成したデータが拒否されることはない。

> R-05 Reviewer note: `code-generation-plan.md` の 124 行目は今も `- [ ] **Step 12:記録**` のまま(Step 13 には `[x]` が付いている)。一方で `code-summary.md` には「Step 1〜13 完了」「R-05 はチェックを付けて対応した」と書かれており、計画と記録が食い違っている。Step 12 の `[ ]` を `[x]` にする。

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS: 24 件すべて通過(R-04 の2件を含む) | code-summary.md の「24件すべて通過」と一致する。R-04 の名前の検証は自動テストで確かめられている |
| `uv run --project datagen pytest datagen/tests` | PASS: 37 件すべて通過 | 今回の修正はデータ生成側に触れておらず、既存のテストも通ったまま |
| ブラウザ・実機での確認 | 実行できなかった(この環境にはブラウザも実機もない) | R-01 の帯、R-02 の表示、R-03 の畳んだときの1行は、コードを読んで正しいと判断したが、画面では確かめていない。Build and Test で code-summary.md の手動確認の手順どおりに確かめる必要がある |

### Summary

R-01〜R-04 はコード上で直っており、2つのテストコマンドもすべて通った。残っているのは計画の Step 12 のチェックが外れたまま(R-05)という記録の食い違いと、モジュールを動かした時点の例外では帯が出ないという小さな抜けだけで、どちらも Build and Test に進むことを妨げない。
