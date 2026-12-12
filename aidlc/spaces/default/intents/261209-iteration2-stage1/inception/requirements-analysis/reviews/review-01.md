## Review

**Verdict:** NOT-READY
**Reviewer:** aidlc-product-lead-agent
**Date:** 2026-12-09T04:37:51Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR1.1、FR3.2、FR3.3、FR3.4 | 印の項目「写すスキャン」の働きが決まっていない。塗る相手をこの項目で絞るなら、FR3.2 の「もう片方では0点」と FR3.3 の「Aでは0点」は塗り方のせいでいつも満たされ、FR3.4 のエラーは出ない。その場合、本物の印の場所がAからも見えていても検出できず、Aを重ねたときに、TとSでは色の丸があるのに、Aではベース色のままという食い違いが出る。元にする試し(`datagen/trials/twr_marksplan.py` の `painted`)は、項目で絞らず、形の内側にある点を全スキャンで塗っている。 | 「写すスキャン」が、塗る相手の絞り込みなのか、写り方の期待値(FR3.4 で確かめる値)なのかを書く。FR3.2 と FR3.3 の点数は、絞り込みをかける前の、型抜きの枠に入る点の数で確かめることを明記する。 | New |
| R-02 | Major | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR7、FR12、FR14 | つないだあとの位置合わせの欄の状態が決まっていない。いまの `site/js/session.js` は、つないだあとに基準と動かすスキャンを空に戻す。FR7 で選ぶ欄を隠すと、`main.js` の案内は「基準と動かすスキャンを選んでください。」と出し、画面を押すと「先に基準のスキャンと動かすスキャンを選んでください。」と出る。読者には、もうできない操作を求めることになる。また、「表示」の欄の行ごとにある「戻す」ボタンを押したとき(SやTの行)に、Aを隠すかが書かれていない。FR14 が決めているのは「全部戻す」だけ。欄の上の説明(「基準と動かすスキャンを選び、…」)と、「スキャン Green を Blue にくっつけました」などのいまの文言を残すかも書かれていない。 | 段1でつないだあとに出す案内(例:段2はまだない、と分かる文)と、そのあと画面を押したときの動きを書く。行ごとの「戻す」は、残して FR14 と同じ動き(Aも隠す)にするか、段1では出さないかを決める。説明と、いまの成功の文言を、FR12 の文言にそろえるかも書く。 | New |
| R-03 | Major | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > NFR1、FR6、FR8、FR11 | ビューアが使う値を、どの設定から、どの経路で受け取るかが決まっていない。境の値(20mm)と中心の点の大きさ(半径2cm)はビューアで使う値だが、ビューアには設定ファイルがない(いまは `session.js` と `viewer.js` の定数)。NFR4 の自動テスト(データ生成の側)も同じ境の値を使うので、値が2か所に書かれるおそれがある。さらに、ビューアがどのスキャンをT・S・Aとして扱うか(FR6、FR7、FR12.1)の決め方もない。`datagen/config.toml` のスキャンの名前は Red・Green・Blue で、自由に変えられる。FR4.2 では、書き出しの形式に足すのは中心の点だけになっている。 | 境の値、中心の点の大きさ、段の中でのスキャンの役割(T・S・A)を、どのファイルに1か所だけ書き、ビューアとテストへどう渡すか(例:`config.toml` に書き、`manifest.json` に出す)を要件に書く。`manifest.json` に足す場合は、FR4.2 の、形式を直す範囲に含める。 | New |
| R-04 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR8 | 「ほかの点より大きく」は、点サイズのスライダー(`site/index.html` で 0.005〜0.08、初期値 0.02)を大きくすると成り立たなくなる。0.04 を超えると、ほかの点が中心の点より大きく描かれる。 | 中心の点の大きさを、スライダーと関係なく決まった大きさにするのか、スライダーに合わせて大きくするのかを書く。 | New |
| R-05 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR3 | 黒のダミー(30, 30, 30)は、ビューアの背景(`viewer.js` の `0x0d1117`)とほとんど同じ明るさ。Sの緑の面では、印ではなく「点の抜けた穴」に見えるおそれがある。この謎では、穴(Aの影)が別の段の手がかりなので、紛れやすい。黒い中心の点も背景に溶ける。仮に決めた値で、画像で見直す予定(Q1)ではある。 | 画面の画像を確かめるとき、黒のダミーが印として読めるかを見る項目にする。足りなければ、別の色に替えることを未決事項に書いておく。 | New |
| R-06 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > NFR4、NFR5、未決事項(印の場所の座標) | 3組は回転を含めて合わせるので、本物3つの三角形が二等辺や正三角形に近いと、色を取り違えた組み方(2つの色の入れ替え、3つの順送り)でも、ずれが小さくなりつながってしまう。NFR5(最小の角30°以上)は、むしろ正三角形に近い形を選ばせる向きに働く。NFR4 のテストで見つかるが、場所選び(未決事項)の条件に入っていないので、コード生成で選び直しになりやすい。試しのスクリプトは、段2・段3の印(スートの8か所、星)から22cm以上離して色の丸の候補を出しているが、その条件も要件にはない。 | 未決事項の「印の場所の座標」の選び方に、NFR4 を満たすこと(三角形の辺の長さに差があること)と、イテレーション3・4の印の場所を空けておくことを、条件として書く。 | New |
| R-07 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR9 | 中心の点を、画面の上の近さだけで選ぶと書かれていて、奥行きを見ていない。いまの選び方(`viewer.js` の `pickPoint`)は、当たった点のうち手前から5cm以内のものだけを候補にしている。手前の面に隠れた中心の点や、奥の中心の点に吸い付くおそれがある。 | 中心の点を選ぶときも、いまと同じく手前の範囲に限るかを書く。 | New |
| R-08 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR6 | いまの状態の行(`main.js`)は「3 つのスキャン、合計 N 点」と出す。Aを隠しても、3つ目のスキャンがあることと、その点数が最初から分かってしまう。 | 段1の最初は、TとSだけの数を出すか、状態の行の出し方を FR6 に書く。 | New |

### Summary

段1の遊び方(判定、失敗のあとの選び直し、Aの出し方)と、データ側の確かめ(本物とダミーの写り方、ずれの差)は、質問の答えにきちんとたどれ、テストできる形で書かれている。ただし、「写すスキャン」の意味、つないだあとの画面の状態、ビューアが使う値(境の値、中心の点の大きさ、どれがT・S・Aか)の受け取り方の3点が決まっておらず、このままだとコード生成で推測して作ることになる。承認の前に、この3点を決めておくことを勧める。
