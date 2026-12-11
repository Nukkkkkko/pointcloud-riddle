## Review

**Verdict:** READY
**Reviewer:** aidlc-product-lead-agent
**Date:** 2026-12-11T03:08:04Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR3.1 と FR4 | 「ステージ2クリア。」がどこにも出なくなる。いまのビューアでは、最後のステージが済んだときの文(cleared)は「次に選ぶ点」の行(`site/index.html` 84行目の `next-pick`)にだけ出る(`site/js/stages.js` 70行目の `guide()`。82行目のとおり、最後のステージでは結果の文に cleared を足さない)。FR4 はステージ2が済んだらこの「次に選ぶ点」を隠すので、FR3.1 で決めた「ステージ2クリア。」は画面に出ない。また FR5.2 と FR5.3 は結果の文の行を上書きするので、結果の文の行に出しても答えると消える。 | 「ステージ2クリア。」を出す場所(例:結果の文の行に「つながりました(ずれ x mm)。」のあとに続ける、または入力欄の上の説明の文として出す)と、答えたあとも残すかを FR3.1 か FR4 に書く。AC3 か新しい AC に「ステージ2が済むと、「ステージ2クリア。」が見える」を足す。 | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR5 | 「入力欄で Enter を押すと、答えを判定する」は、日本語入力(IME)で「となかい」を「トナカイ」に変換して確定する Enter でも判定する、と読める。読者の多くは IME で答えを打つので、確定の Enter で未確定の文字(例:「とな」)が判定され「ちがうようです。」と出る、あるいは確定前の文字で判定されるおそれがある。AC1 は「トナカイ」を入れる場面だが、IME で打つ場合を確かめる条件がない。 | FR5 に「IME の変換を確定する Enter では判定しない(変換中の入力は判定しない)」を足し、AC1 か NFR5 のブラウザでの通しに「IME で「トナカイ」と打ち、確定の Enter では判定されず、次の Enter か「答える」で正解になる」を足す。 | Resolved (reviewer) |
| R-03 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR2.1、FR2.2、FR2.3、FR5.1 | Python とビューアで同じハッシュになるための決まりが足りない。(1) ハッシュにかける前の文字のバイト列(UTF-8 か)が書かれていない。(2)「前後の空白」の範囲が書かれていない。Python の `str.strip()` と JavaScript の `trim()` は、除く文字が一部違う(例:U+FEFF は JavaScript だけが除く、U+0085 や U+001C〜U+001F は Python だけが除く)。(3) 受け付ける表記を正規化すると同じになる場合(例:「トナカイ」と「ﾄﾅｶｲ」の両方を書いた)に、止めるのか、1つにまとめるのかが FR2.3 にない。 | FR2.2 に「正規化した文字列の UTF-8 のバイト列の SHA-256」と書く。FR2.1 の「空白」を、両方の言語で同じになる定義(例:NFKC のあとの U+0020、タブ、改行だけ)にするか、違いを許すと書く。FR2.3 に、正規化して重なる表記の扱いを書く。 | Resolved (reviewer) |
| R-04 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR6.2 と 機能でない要件 NFR2 | S と T の鼻の点の色が決まっていない。鼻は S と T ではスキャンに残っていて、スキャンのベース色(緑と青)のまま(`datagen/config.toml` 82〜96行目、concept.md 48行目)、トナカイの点のファイルには入らない(`datagen/src/pcgen/cli.py` 82〜83行目)。A の鼻はトナカイの点に入るので、RGB で正解のトナカイを見ると、モデルの色の体に、A の鼻(テクスチャの赤)と S・T の鼻(緑と青)が混ざる。これでよいかが書かれていない。 | FR6.2 に、正解したあとの S と T の鼻の点の色(ベース色のまま、またはモデルの色で描き直す)を書く。ベース色のままにするなら、[assumption] として理由を書く。 | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > 機能でない要件 NFR3 | NFR3 は「読み込みの検証」を、テストを先に書く部品に挙げているが、新しい manifest の項目(表記のハッシュの一覧、トナカイの点のファイルの項目、ステージ4の文)を読み込みで何を確かめるかが、どの FR にもない。いまの読み込みは、項目が欠けた manifest を「古い形式です」で止めている(`site/js/loader.js` 114〜126行目)が、新しい項目が欠けたとき、ハッシュが64桁の16進でないとき、トナカイの点の項目のスキャン名が scans にないときの扱いが決まっていないので、テストの期待値が決められない。 | 読み込みの検証を1つの FR(例:FR8)として足し、新しい項目が欠けた manifest は「古い形式です」で止める、ハッシュは64桁の16進の文字列の空でない一覧、トナカイの点の項目はスキャンごとに1つで点数と大きさが合う、などの条件を書く。 | Resolved (reviewer) |
| R-06 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > 機能でない要件 NFR6 と FR3 | Web Crypto が使えないときに「判定できないことを画面に出す」とあるが、その文が FR3 の設定の文に入っておらず、いつ(入力欄を出すときか、答えたときか)、どこに出すかも決まっていない。NFR6 を確かめる AC もない。 | NFR6 の文を FR3.2 の設定の文に足し、出す時と場所を書く。手で確かめる方法(例:http の LAN の IP で開く)を AC か NFR5 に足す。 | Resolved (reviewer) |
| R-07 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > 機能でない要件 NFR4 | 「大きく遅くならない」は合否の境がなく、確かめられない。 | いまの既定の設定でのデータ生成の時間を測り、境(例:いまの時間の1.2倍以内)を書く。測らないなら、NFR から外す。 | Resolved (reviewer) |
| R-08 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR5.2、FR5.4、FR6 | 細かな画面の扱いが書かれていない。(1) FR5.2 の「閉じる」が、隠すのか、押せなくするのか。(2) FR5.4 で、前に「ちがうようです。」が出ていたときに、それを消すのか残すのか。(3) 正解のあと、状態の行の点数(`site/js/stages.js` 15〜19行目の `statusText`)にトナカイの点を足すのか。(4) スマホでは、パネルが最初から畳まれていて(`site/js/main.js` 47〜48行目)、畳んだときの見出しの行は「次に選ぶ点」の文と結果の文から作る(25〜29行目)ので、FR4 で「次に選ぶ点」を隠したあとに、畳んだ見出しの行に何を出すか。 | それぞれ1行で決めて FR5.2、FR5.4、FR6 か FR4 に書く。どれも仮に決めてよいなら、[assumption] として書く。 | Resolved (reviewer) |
| R-09 | Major | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > NFR2、AC5、しないこと(2つ目) | 答えを伏せる範囲が「`manifest.json` とバイナリのファイル名」だけで、遊ぶ人のブラウザに届くビューアのコード(`site/js/`、`site/index.html`)が入っていない。`.github/workflows/pages.yml` 67行目は `site` を丸ごと公開するので、実装で `site/js/` に「トナカイ」のコメントや `reindeer` の名前、`data-testid` を書くと、Q2 で選んだ「開発者ツールで見ても答えは読めない」が、Sources のタブで崩れる。いまは `site/` に答えの言葉は1つもない(`grep -rni "トナカイ\|reindeer\|となかい" site` で0件)が、FR6 などの書き方のままだと、実装で入るおそれが高い。「しないこと」の「コードから答えを隠すこと」も、公開リポジトリの `datagen/` を指すのか、ブラウザに届く `site/js/` も含むのかが読み取れない。 | NFR2 の範囲を「公開するもの(`site/` の下のすべて。manifest、データのファイル名、JS、HTML、CSS。コメント、名前、`data-testid` も含む)」に広げ、AC5 のテストで `site/` 全体を調べるようにするか、ビューアのコードには書いてよいと依頼者が決めたうえで、「しないこと」にその旨をはっきり書く。どちらにするかは、Q2 の決めごとに関わるので、依頼者が選ぶ。 | New |
| R-10 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > AC7 | 日本語入力の確定の Enter を確かめるブラウザが決まっていない。Safari では、確定の Enter の `keydown` で `isComposing` が false になることがあり、Chrome だけで確かめると Safari で判定してしまう取りこぼしが残る。 | AC7 に、依頼者が確かめるブラウザ(少なくとも Chrome と、記事の読者が使いそうなら Safari)を書く。 | New |
| R-11 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR5.3、FR5.4、NFR6、AC9 | 細かな扱いが2つ残っている。(1) 間違えたあと、入力欄の文字を残すか消すかが書かれていない。同じ間違いを2回入れると、結果の文が変わらず、判定したことが見て分からない。(2) Web Crypto が使えず入力が空のときに、FR5.4(何もしない)と NFR6(判定できない文を出す)のどちらを先にするかと、AC9 を誰がどうやって確かめるか(LAN の IP の http で開くのか、`crypto.subtle` を消して試すのか、NFR5 のブラウザの通しに入れるのか)が書かれていない。 | FR5.3 に入力欄の文字の扱いを1文で足す。NFR6 か FR5.4 に、空の入力が先かどうかを書き、AC9 に確かめる人と方法を書く。 | New |
| R-12 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > NFR4、FR3.2、Assumptions & Open Questions | Q1〜Q3 にない値が、出典なしで入っている。NFR4 の「1.2倍以内」と、FR3.2 の判定できないときの文は、レビューの指摘を受けて足した案で、依頼者が選んだものではない。入力欄のラベルとボタンの文は Assumptions に書いてあるのに、この2つは書かれていないので、依頼者が承認のときに「自分で決めていない値」だと気づきにくい。 | この2つを Assumptions & Open Questions に足し、仮の値として依頼者が承認で確かめられるようにする。 | New |

> R-01 Reviewer note: FR4 が次に選ぶ点の行を残すと書き、FR3.1 がその行に「ステージ2クリア。」を出して答えたあとも残すと書いた。いまのコードでも、全部済んだあとは `site/js/stages.js` 70行目の `guide()` が `stage.cleared` を返し、`site/js/main.js` 113行目でその行に出るので、食い違いはない。AC3 で確かめられる。

> R-02 Reviewer note: FR5 に、変換を確定する Enter では判定しないと書き、AC7 で依頼者が手元のブラウザで確かめると決めた。どのブラウザで確かめるかは、新しい指摘(Minor)に書いた。

> R-03 Reviewer note: FR2.1 で順番(NFKC、前後の空白を除く、小文字)と除く文字(半角の空白、タブ、CR、LF)を決め、FR2.2 で UTF-8 と小文字の16進を決め、FR2.3 で正規化して重なる表記をエラーにした。全角の空白(U+3000)と NBSP が NFKC で半角の空白になるという記述も正しい。JavaScript の `trim()` はこれより広い範囲を除くので、FR2.1 の範囲の決めがあることで、実装の取り違えを防げる。

> R-04 Reviewer note: Assumptions に、S と T の鼻はスキャンに残し、ベース色のままにすると、理由と一緒に書いた。`datagen/config.toml` 95行目(`scans = ["Green", "Blue"]`)と `datagen/src/pcgen/cli.py` 82〜83行目の動き(A の鼻だけが外す点に入る)と合っている。

> R-05 Reviewer note: FR8 と AC8 で、新しい項目がないときと形が違うときのエラーを決めた。`site/js/loader.js` 114〜126行目の古い形式の検出と同じ形にできる。

> R-06 Reviewer note: NFR6 で出す時と場所(「答える」を押したとき、結果の文の行)、FR3.2 で文、AC9 で確かめ方を決めた。誰がどう確かめるかは、新しい指摘(Minor)に書いた。

> R-07 Reviewer note: NFR4 で、直す前の1.2倍以内という境と、測り方を決めた。

> R-08 Reviewer note: 閉じる=隠す(FR5.2)、空の入力で結果の文を変えない(FR5.4)、状態の行に足さない、畳んだ見出しの行に出す(FR5.5)を、それぞれ決めた。

### Summary

前回の指摘は8つとも直っており、とくに「ステージ2クリア。」の出る場所と、表記の正規化とハッシュの決まり(FR2.1、FR2.2、FR5.1)は、いまのコードと照らしても食い違いがなく、Python と JavaScript で同じ値になるように書けている。承認の前に重く見てほしいのは、答えを伏せる範囲(NFR2)が manifest とファイル名だけで、同じく公開されるビューアの JS に答えの言葉が入るのを止めていない点で、Q2 の決めごとを生かすなら、範囲を `site/` 全体に広げるかどうかを依頼者が決める必要がある。
