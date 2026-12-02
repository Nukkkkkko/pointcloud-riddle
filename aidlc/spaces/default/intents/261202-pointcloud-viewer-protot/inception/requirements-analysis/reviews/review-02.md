## Review

**Verdict:** READY
**Reviewer:** aidlc-product-lead-agent
**Date:** 2026-12-02T06:42:17Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR3(FR3.1、FR3.2、FR3.5、FR3.6) | 位置合わせの操作の決まりが抜けていて、開発者が推測で作ることになる。(1) どの2つのスキャンを合わせるかをどう決めるか(画面で2つを選ぶのか、タップした点が属するスキャンから決めるのか)。最初はすべてのスキャンが重なって表示される(FR2.1)ので、重なった点をタップしたときにどのスキャンの点になるかも決まっていない。(2) FR3.2の「片方」がどちらか(先に選んだ側か、後に選んだ側か、まとまりにつなぐ側か)。(3) FR3.6でまとまりにした後にFR3.5で戻すと、そのスキャンだけ戻るのか、後からつないだスキャンも一緒に戻るのか。(4) 同じスキャン内で2点を選んだ、3点がほぼ一直線に並んでいる、同じ点を2回選んだ、などの選び方をしたときの動き(企画メモにある、2組だと軸のまわりに回ってしまう状態と同じ問題が3点でも起こりうる)。 | FR3に次の4点を書き足す。合わせる2つのスキャンの決め方(例:画面で「動かすスキャン」と「基準のスキャン」を選んでから点を選ぶ)。動かす側の決め方。まとまりにした後に戻すときの範囲(例:そのスキャンと、後からそれにつないだスキャンを一緒に戻す)。うまく合わせられない選び方をしたときの扱い(例:くっつけずにメッセージを出し、選び直させる)。 | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR1.2、FR1.6、FR3.6 | FR1.2ではスキャンの数とスキャナの位置を設定で変えられるが、FR1.6とFR3.6は4つ(A-B、B-C、C-D)を前提に書かれていて、数を5つや6つに変えたときに、どの組に印を置き、どの順番でつなげば完成なのかが決まっていない。印の置き方も書かれていない。両方のスキャンに写る場所を自動で探すのか、設定で座標を指定するのか。印の大きさ(何点くらいの範囲を塗るか)や、組ごとの色をどう決めるかもない。数を変えて比べることがこのPoCの大事な目的(Intent analysis)なので、ここが決まっていないと作り直しのたびに手作業が出る。 | FR1.6を、スキャンの数に関係なく書き直す(例:設定で並べた順番で隣り合う組(1-2、2-3、…)ごとに印を置く)。あわせて、印の場所の決め方(自動で探すか、設定で指定するか)、印の大きさ、組ごとの色の決め方を書く。FR3.6の「4つすべてが組み上がる」は「すべてのスキャンが組み上がる」にする。 | Resolved (reviewer) |
| R-03 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR1.4 | 「位置も向きもばらばらになる」とあるが、各スキャナの向きをどう決めるかが書かれていない。スキャナの座標軸がそろっていれば、スキャン同士は平行移動しかずれず、向きはばらばらにならない。水平方向にだけ回すのか、傾きも入れるのかで、位置合わせの難しさも変わる。 | スキャナごとの向き(例:水平方向の向きを設定で指定する、または乱数で決める)を、FR1.2の設定項目に加える。 | Unresolved |
| R-04 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR1.5 | 点の色(RGB)をどこから取るかが書かれていない。spot.zipにはテクスチャが入っているが、テクスチャから色を取るのか、全体を1色にするのかで、RGB表示の見え方を確かめる意味(Problem Statementの「色と反射強度の見え方」)が変わる。反射強度の計算式(角度と距離をどう組み合わせるか)も決まっていない。 | 色はテクスチャから取るのか単色にするのかを書く。反射強度は、計算式の形(例:入射角の余弦を距離で減衰させる)と、0〜1などの値の範囲を書く。 | Unresolved |
| R-05 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR1、FR2 | データ生成(Python)とビューア(JavaScript)のあいだで受け渡すファイルの形式が決まっていない(PLY、バイナリ、JSONなど)。2つをつなぐ部分なので、ここを推測で作ると片方を作り直すことになる。GitHub Pagesに置くため、ファイルの大きさにも関わる。 | スキャンのデータと正解の位置・向き(FR1.9)のファイル形式と、ビューアがそれを読み込む方法(例:スキャンの一覧を書いたファイルを読む)を書く。データの読み込みに失敗したときに何を表示するかも書く。 | Unresolved |
| R-06 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > NFR3、FR1.3 | 点の数の最終値はPoCを見て決める(Q7)ので数値の目標がないのは妥当だが、最初に生成するときの値も書かれていない。開発者が最初の値を自分で決めることになる。 | 最初に生成するときの点の数を書く(例:企画メモの「数十万点」をもとに、4つの合計で約30万点)。依頼者が見て調整する、という今の書き方はそのまま残す。 | Unresolved |
| R-07 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR1.9 | 正解の位置と向きを保存するが、PoCの中でそれを使う要件がない。ずれ(FR3.3)は選んだ点同士の距離で、正解とは比べない。使い道が書かれていないので、何を保存すれば足りるのかを確かめられない。 | 用途を書く(例:データ生成のテストで、正解を使えばずれが0に近くなることを確かめる)。PoCで使わないなら、後の段階(仕掛けなど)のために保存するだけだと書く。 | Unresolved |
| R-08 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > Assumptions、Open questions | 前提では「依頼者のGitHubアカウントで公開する」としているが、未決事項には「個人のアカウントか組織か」が残っていて、どちらが正しいのか読み取れない。企画メモには、会社のアドベントカレンダーなら社内ルールの確認が要るとある。公開はPoCの完了条件(FR4)に入っているので、ここが決まらないとPoCを完了できない。 | 前提を「公開先のアカウントが決まるまでは依頼者の個人アカウントで公開する」など、未決事項と食い違わない書き方にする。公開先が決まるまでの完了の扱い(例:手元での確認までを先に完了とする)も書く。 | Unresolved |
| R-09 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR3.5、FR1.6 | 今回書き足された「ほぼ同じ場所」「ほぼ一直線」(FR3.5)と「互いに離れ」(FR1.6)に数値の目安がない。どこから選び直しにするか、どれだけ離すかで、操作感の確認結果が変わる。 | 目安の数値を書く(たとえば、同じ場所は数センチ以内、一直線は3点でできる三角形の面積や角度がある値未満、印どうしは対象物の大きさに対して何割以上離す)。または、設定で変えられるようにして初期値をCode Generationで決めると書く。 | New |
| R-10 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR3.1、FR3.7 | 動かせるのは未接続のスキャンだけなので、番号順以外でつなぐと(たとえばA-BとC-Dを先につなぐ)、BとCがどちらも接続済みになり、B-Cをつなげなくなる。このとき画面が何を示すか(選べない理由を出すか、戻すよう促すか)が書かれていない。3組クリックの操作感を確かめるPoCなので、利用者が行き詰まったときの見え方は確認対象に入る。 | 動かすスキャンに選べるものがないとき、または選べないスキャンを選ぼうとしたときに表示する内容を書く。もしくは、まとまり同士はつなげない、と制約として明記する。 | New |
| R-11 | Minor | aidlc/spaces/default/intents/261202-pointcloud-viewer-protot/inception/requirements-analysis/requirements.md > FR1.2、FR1.6 | データ生成が印を置けない場合の扱いが書かれていない。隣り合うスキャナから共通に見える面が狭く、条件を満たす3か所が取れない場合、スキャン数が多く色の一覧が足りない場合、真ん中のスキャン(Bなど)でA-BとB-Cの印の円が重なって片方を塗りつぶす場合。NFR5で設定を変えて作り直すので、これらは実際に起こりうる。 | それぞれの場合に、生成を止めて理由を表示するのか、条件をゆるめて続けるのかを書く。 | New |

> R-01 Reviewer note: 4点とも書き足されている。合わせる2つの決め方と動かす側はFR3.1(基準と動かすスキャンを選び、動かせるのは未接続のスキャンだけ)とFR3.3、重なった点はFR3.2(選ぶ側のスキャンの点だけが選ばれる)、戻す範囲はFR3.6(後からつないだスキャンも一緒に戻る、全部を一度に戻すこともできる)、うまく合わせられない選び方はFR3.5(同じ場所の再選択、3点がほぼ一直線)で決まった。「同じスキャン内で2点」は、FR3.2の交互選択で起こらなくなっている。「ほぼ」のしきい値がないことは新しい指摘(Minor)として下に挙げる。

> R-02 Reviewer note: FR1.6は「スキャン数より1つ少ない組」と書き直され、スキャン数に関係なく決まる。印の場所(両方のスキャナから見える面から、互いに離れて一直線に並ばない3か所を自動で選び、シードで固定)、大きさ(円の半径を設定で変える)、色(決まった色の一覧から順に、全接合部で重ならない)が書かれた。「すべてのスキャンが組み上がる」はFR3.7に移っており、意図どおり。

> R-03 Reviewer note: FR1.2、FR1.4ともにスキャナの位置だけで、向きの決め方がない。依頼者の判断どおりCode Generationで決める。

> R-04 Reviewer note: FR1.5は変わっていない。色の取り方(テクスチャか単色か)と反射強度の計算式の形はCode Generationで決める。

> R-05 Reviewer note: FR1、FR2ともに、PythonとJavaScriptのあいだのファイル形式と、読み込み失敗時の表示はまだない。

> R-06 Reviewer note: NFR3、FR1.3ともに、最初に生成するときの点数はまだない。

> R-07 Reviewer note: FR1.9は「答え合わせ用」とあるだけで、ビューアが読むのか、開発者が確認に使うだけなのかが決まっていない。

> R-08 Reviewer note: Assumptionsの「依頼者のGitHubアカウントで行う」と、Open questionsの「個人か組織か」はまだ食い違っている。

### Summary

人が直すよう求めたR-01とR-02は、どちらも直っている。位置合わせの操作の決まりと、スキャン数に関係しない印の置き方が決まり、開発者が迷わずに作れる状態になった。残っているR-03〜R-08と新しい3件はすべてMinorで、Code Generationで妥当な初期値を決めれば済むため、READYとする。
