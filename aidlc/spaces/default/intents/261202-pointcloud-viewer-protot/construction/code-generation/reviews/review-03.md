## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-02T09:03:23Z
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
| R-06 | Minor | site/index.html > 通常のスクリプト(`window.addEventListener('error', ...)`) | 帯を出すのは「script 要素の読み込みに失敗したとき」だけで、`target` が `SCRIPT` でない error は捨てている。モジュールを動かした時点で起きる例外(Three.js の中で投げられた例外や、import map に対応していないブラウザで `three` という名前を解決できないとき)は `window` に向けて報告されるので、この処理では拾えず、画面は「読み込み中…」のままになる。また帯の文言には `three` の URL ではなく `js/main.js` の URL が入り、`main.js` 自体が 404 のときも「jsDelivr に接続できない可能性」と出る。依頼者のスマホが新しければ問題にならないが、NFR1 の確認で何も出ずに止まったときの手がかりがない。 | 同じ処理で `event.target === window` の error も受け、`#status` がまだ「読み込み中…」なら帯に `event.message` を出す。文言は「画面の部品(Three.js など)を読み込めませんでした」のように、どの部品か決めつけない言い方にする。少なくとも、実機確認の手順に「止まったときは DevTools のコンソールを見る」を書いておく。 | Resolved (reviewer) |

> R-05 Reviewer note: `code-generation-plan.md` の Step 12 は `- [ ]` のまま。`code-summary.md` と `traceability.json` はできている。依頼者の判断でそのままにしているもので、実害はない。

> R-06 Reviewer note: `site/index.html` の通常のスクリプトが、`target` が `SCRIPT` の読み込み失敗に加えて `target === window` の例外も受けるようになった。`#status` がまだ「読み込み中…」のときだけ帯を出し、理由には例外のメッセージ(`event.message`)か、読み込めなかったスクリプトの URL を入れる。文言は「画面の部品(Three.js など)を読み込めませんでした。」になり、jsDelivr と決めつけなくなった。文は `textContent` で入れている。起動が終わると `main.js` の `start()` が `#status` を書き換えるので、そのあとの例外では帯は出ない。`code-summary.md` にもこの修正が書かれている。ブラウザでの確認はまだで、`code-summary.md` にもそう書いてある。

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | PASS: 24 件成功、0 件失敗 | 今回の修正でビューアのテストは壊れていない。`index.html` の帯を出すスクリプトはこのテストでは確かめられない(ブラウザでの確認が要る) |
| `uv run --project datagen pytest datagen/tests` | PASS: 37 件成功 | データ生成側は変わっておらず、テストも通る |

### Summary

R-06 は直っている。起動直後の例外も赤い帯で知らせるようになり、文言もどの部品が原因かを決めつけなくなった。残っているのは、依頼者がそのままにすると決めた R-05(計画の Step 12 のチェック漏れ。Minor)だけで、ほかに新しい指摘はない。帯が実際に出るかどうかは Build and Test で、オフラインにする、または import map の URL を壊してブラウザで確かめる必要がある。
