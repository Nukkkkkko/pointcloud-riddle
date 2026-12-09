## Review

**Verdict:** READY
**Reviewer:** aidlc-product-lead-agent
**Date:** 2026-12-09T04:56:56Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR1.1、FR3.2、FR3.3、FR3.4 | 印の項目「写すスキャン」の働きが決まっていない。塗る相手をこの項目で絞るなら、FR3.2 の「もう片方では0点」と FR3.3 の「Aでは0点」は塗り方のせいでいつも満たされ、FR3.4 のエラーは出ない。その場合、本物の印の場所がAからも見えていても検出できず、Aを重ねたときに、TとSでは色の丸があるのに、Aではベース色のままという食い違いが出る。元にする試し(`datagen/trials/twr_marksplan.py` の `painted`)は、項目で絞らず、形の内側にある点を全スキャンで塗っている。 | 「写すスキャン」が、塗る相手の絞り込みなのか、写り方の期待値(FR3.4 で確かめる値)なのかを書く。FR3.2 と FR3.3 の点数は、絞り込みをかける前の、型抜きの枠に入る点の数で確かめることを明記する。 | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR7、FR12、FR14 | つないだあとの位置合わせの欄の状態が決まっていない。いまの `site/js/session.js` は、つないだあとに基準と動かすスキャンを空に戻す。FR7 で選ぶ欄を隠すと、`main.js` の案内は「基準と動かすスキャンを選んでください。」と出し、画面を押すと「先に基準のスキャンと動かすスキャンを選んでください。」と出る。読者には、もうできない操作を求めることになる。また、「表示」の欄の行ごとにある「戻す」ボタンを押したとき(SやTの行)に、Aを隠すかが書かれていない。FR14 が決めているのは「全部戻す」だけ。欄の上の説明(「基準と動かすスキャンを選び、…」)と、「スキャン Green を Blue にくっつけました」などのいまの文言を残すかも書かれていない。 | 段1でつないだあとに出す案内(例:段2はまだない、と分かる文)と、そのあと画面を押したときの動きを書く。行ごとの「戻す」は、残して FR14 と同じ動き(Aも隠す)にするか、段1では出さないかを決める。説明と、いまの成功の文言を、FR12 の文言にそろえるかも書く。 | Resolved (reviewer) |
| R-03 | Major | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > NFR1、FR6、FR8、FR11 | ビューアが使う値を、どの設定から、どの経路で受け取るかが決まっていない。境の値(20mm)と中心の点の大きさ(半径2cm)はビューアで使う値だが、ビューアには設定ファイルがない(いまは `session.js` と `viewer.js` の定数)。NFR4 の自動テスト(データ生成の側)も同じ境の値を使うので、値が2か所に書かれるおそれがある。さらに、ビューアがどのスキャンをT・S・Aとして扱うか(FR6、FR7、FR12.1)の決め方もない。`datagen/config.toml` のスキャンの名前は Red・Green・Blue で、自由に変えられる。FR4.2 では、書き出しの形式に足すのは中心の点だけになっている。 | 境の値、中心の点の大きさ、段の中でのスキャンの役割(T・S・A)を、どのファイルに1か所だけ書き、ビューアとテストへどう渡すか(例:`config.toml` に書き、`manifest.json` に出す)を要件に書く。`manifest.json` に足す場合は、FR4.2 の、形式を直す範囲に含める。 | Resolved (reviewer) |
| R-04 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR8 | 「ほかの点より大きく」は、点サイズのスライダー(`site/index.html` で 0.005〜0.08、初期値 0.02)を大きくすると成り立たなくなる。0.04 を超えると、ほかの点が中心の点より大きく描かれる。 | 中心の点の大きさを、スライダーと関係なく決まった大きさにするのか、スライダーに合わせて大きくするのかを書く。 | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR3 | 黒のダミー(30, 30, 30)は、ビューアの背景(`viewer.js` の `0x0d1117`)とほとんど同じ明るさ。Sの緑の面では、印ではなく「点の抜けた穴」に見えるおそれがある。この謎では、穴(Aの影)が別の段の手がかりなので、紛れやすい。黒い中心の点も背景に溶ける。仮に決めた値で、画像で見直す予定(Q1)ではある。 | 画面の画像を確かめるとき、黒のダミーが印として読めるかを見る項目にする。足りなければ、別の色に替えることを未決事項に書いておく。 | Resolved (reviewer) |
| R-06 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > NFR4、NFR5、未決事項(印の場所の座標) | 3組は回転を含めて合わせるので、本物3つの三角形が二等辺や正三角形に近いと、色を取り違えた組み方(2つの色の入れ替え、3つの順送り)でも、ずれが小さくなりつながってしまう。NFR5(最小の角30°以上)は、むしろ正三角形に近い形を選ばせる向きに働く。NFR4 のテストで見つかるが、場所選び(未決事項)の条件に入っていないので、コード生成で選び直しになりやすい。試しのスクリプトは、段2・段3の印(スートの8か所、星)から22cm以上離して色の丸の候補を出しているが、その条件も要件にはない。 | 未決事項の「印の場所の座標」の選び方に、NFR4 を満たすこと(三角形の辺の長さに差があること)と、イテレーション3・4の印の場所を空けておくことを、条件として書く。 | Unresolved |
| R-07 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR9 | 中心の点を、画面の上の近さだけで選ぶと書かれていて、奥行きを見ていない。いまの選び方(`viewer.js` の `pickPoint`)は、当たった点のうち手前から5cm以内のものだけを候補にしている。手前の面に隠れた中心の点や、奥の中心の点に吸い付くおそれがある。 | 中心の点を選ぶときも、いまと同じく手前の範囲に限るかを書く。 | Resolved (reviewer) |
| R-08 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR6 | いまの状態の行(`main.js`)は「3 つのスキャン、合計 N 点」と出す。Aを隠しても、3つ目のスキャンがあることと、その点数が最初から分かってしまう。 | 段1の最初は、TとSだけの数を出すか、状態の行の出し方を FR6 に書く。 | Resolved (reviewer) |
| R-09 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > NFR4、FR15 | NFR4 は、偽の組のずれをデータ生成のテスト(FR15 の書き方では pytest)で確かめる。ところが、ビューアが判定に使うずれは `site/js/align.js` の計算(Kabsch法で合わせたあとの平均の距離、mm)にある。Python 側で同じ計算をもう1つ作ると、2つの計算が食い違っても NFR4 のテストは通ってしまい、「ダミーを混ぜるとつながらない」の保証が空になる。 | NFR4 のずれは、ビューアと同じ定義(3組を最小二乗で合わせたあとの、対応点の平均の距離、mm)で求めると書く。Python で計算するなら、同じ入力でビューアの計算と同じ値になることを確かめる例を1つ持つ、などの合わせ方を書く。 | New |
| R-10 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR7.1、FR12、FR12.2 | いまのビューア(`site/js/main.js`)には、ほかにも基準と動かすスキャンを選ぶ前提の文言が残る。次に選ぶ点の案内「基準の点 1/3」、「表示」の欄の状態「基準としてつなぎ済み」「T につなぎ済み(ずれ X.XX mm)」、点を選べないときの「先に基準のスキャンと動かすスキャンを選んでください。」、結果の行「(スキャン S を T にくっつけました)」。FR12.2 は、クリアのあとに押すと案内は変わらないと書くが、注意の文が出るかどうかは書いていない。また、「段1クリア。続きの段は、まだありません。」の文言は Q3 で聞いておらず、依頼者が決めた文言ではない。 | 残す文言と替える文言を並べて書く(少なくとも、案内、状態の欄、結果の行、クリアのあとに押したときの文)。「段1クリア」の文言は、画面の画像を確かめてもらうときに仮の文言として伝える、と書く。 | New |
| R-11 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > FR4.2、FR15.3 | 読み込み(`viewer.loader`)は、いまは `manifest.json` の項目をすべて確かめ、合わなければ `LoadError` で止まる。足す項目(段の設定、中心の点)について、ビューア側で確かめることが書かれていない。たとえば、段の設定が manifest にないスキャンの名前を指す、T・S・A に同じ名前が入る、境の値が0以下、中心の点の番号がスキャンの点数を超える、古い形式の manifest で項目がない、のどれも扱いが決まっていない。FR15.3 はデータ生成の側だけを決めている。 | 読み込みで確かめる項目と、合わないときに `LoadError` で止まることを FR4.2 に書く。T・S・A がすべて違う名前であることも、データ生成と読み込みの両方の条件に入れる。 | New |
| R-12 | Minor | aidlc/spaces/default/intents/261209-iteration2-stage1/inception/requirements-analysis/requirements.md > 仮定(中心の点の位置)、FR9.1、FR3.5 | 中心の点が選べるには、中心の点が手前の面から奥行き5cm以内にある必要がある(FR9.1)。それを満たすことは、仮定で「塗る面の近くに置く」と書いただけで、確かめる手段がない。中心の点が面より5cm以上奥にあると、その印は画面では選べず、段1が解けなくなる。 | FR3.5 の場所選びの条件に、各スキャンで中心の点からいちばん近い塗った点までの距離が決めた値(例:5cm)以下であることを足し、既定の設定のテストで確かめると書く。 | New |

> R-01 Reviewer note: FR1.1 で「写るはずのスキャン」は絞り込みではなく期待値と書かれた。FR2.2 で全スキャンを絞らずに塗って数え、FR3.4 で点数をその数で確かめ、食い違いはエラーで止まると書かれた。

> R-02 Reviewer note: FR7(選ぶ欄を出さない)、FR7.1(説明を段1の遊び方に替える)、FR7.2(行ごとの「戻す」は出さない)、FR12(「くっつけました」は使わない)、FR12.2(クリア後の案内と、押しても選ばれないこと)、FR14(「全部戻す」で段1の最初に戻る)で、聞いた点はそろった。残りの細かい文言は新しい指摘に分けた。

> R-03 Reviewer note: FR15 で段の設定を `datagen/config.toml` の1か所に書き、`manifest.json` でビューアに渡し、テストも同じ値を使うと書かれた。FR4.2 の書き出しの範囲にも入った。NFR1 も対応している。

> R-04 Reviewer note: FR8 で、スライダーに合わせてほかの点の2倍にすると書かれた。いまの既定の点サイズ 0.02(`site/js/viewer.js` の `DEFAULT_POINT_SIZE`)の2倍で半径2cmになり、数字も合う。

> R-05 Reviewer note: NFR9 の見る項目に黒のダミーが紛れないかが入り、未決事項に色の差し替えが書かれた。

> R-06 Reviewer note: 三角形の形(辺の長さに差をつける)と、スートの8か所・星から22cm以上離す条件は FR3.5 に入った。ただし、試作の「印を置く場所の数」(docs/progress.md)で色の丸の7か所を数えたときは、ダミーのスートの場所(Tに写りAに写らない6か所、Aにしか写らない1か所)も先に取ってから数えている。イテレーション3のタスク2は、この場所に偽のスートを置く。FR3.5 にはこの2種類が入っていないので、Tだけに写る桃のダミーが、ダミーのスートの候補と取り合いになるおそれがある。FR3.5 の「段2と段3の印の場所」に、ダミーのスートの場所(6か所と1か所)を足す。

> R-07 Reviewer note: FR9.1 で、いちばん手前の点から奥行き5cm以内の中心の点に限ると書かれた。いまの `PICK_DEPTH_BAND_M = 0.05` と合っている。

> R-08 Reviewer note: FR6.1 で、表示しているスキャンの数と点数だけを出すと書かれた。段1の最初は2つ分、Aが出たら3つ分になる。FR14 で戻したときの扱いも書かれた。

### Summary

前回の指摘のうち7件は直っている。印の期待値の扱い、段の設定を1か所に書いてビューアとテストへ渡すこと、つないだあとと戻したときの画面の動きが決まり、開発者が迷わず作れる状態になった。残っているのは Minor だけで、ダミーのスートの場所を空けること、偽の組のずれをビューアと同じ計算で確かめること、残る文言と読み込みの確かめ、中心の点が選べる位置にあることの確かめがある。どれも承認の前に依頼者が見ておくとよいが、進めるのを止めるものではない。
