## Review

**Verdict:** READY
**Reviewer:** aidlc-product-lead-agent
**Date:** 2026-12-11T02:47:34Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR3.1 と FR4 | 「ステージ2クリア。」がどこにも出なくなる。いまのビューアでは、最後のステージが済んだときの文(cleared)は「次に選ぶ点」の行(`site/index.html` 84行目の `next-pick`)にだけ出る(`site/js/stages.js` 70行目の `guide()`。82行目のとおり、最後のステージでは結果の文に cleared を足さない)。FR4 はステージ2が済んだらこの「次に選ぶ点」を隠すので、FR3.1 で決めた「ステージ2クリア。」は画面に出ない。また FR5.2 と FR5.3 は結果の文の行を上書きするので、結果の文の行に出しても答えると消える。 | 「ステージ2クリア。」を出す場所(例:結果の文の行に「つながりました(ずれ x mm)。」のあとに続ける、または入力欄の上の説明の文として出す)と、答えたあとも残すかを FR3.1 か FR4 に書く。AC3 か新しい AC に「ステージ2が済むと、「ステージ2クリア。」が見える」を足す。 | New |
| R-02 | Major | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR5 | 「入力欄で Enter を押すと、答えを判定する」は、日本語入力(IME)で「となかい」を「トナカイ」に変換して確定する Enter でも判定する、と読める。読者の多くは IME で答えを打つので、確定の Enter で未確定の文字(例:「とな」)が判定され「ちがうようです。」と出る、あるいは確定前の文字で判定されるおそれがある。AC1 は「トナカイ」を入れる場面だが、IME で打つ場合を確かめる条件がない。 | FR5 に「IME の変換を確定する Enter では判定しない(変換中の入力は判定しない)」を足し、AC1 か NFR5 のブラウザでの通しに「IME で「トナカイ」と打ち、確定の Enter では判定されず、次の Enter か「答える」で正解になる」を足す。 | New |
| R-03 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR2.1、FR2.2、FR2.3、FR5.1 | Python とビューアで同じハッシュになるための決まりが足りない。(1) ハッシュにかける前の文字のバイト列(UTF-8 か)が書かれていない。(2)「前後の空白」の範囲が書かれていない。Python の `str.strip()` と JavaScript の `trim()` は、除く文字が一部違う(例:U+FEFF は JavaScript だけが除く、U+0085 や U+001C〜U+001F は Python だけが除く)。(3) 受け付ける表記を正規化すると同じになる場合(例:「トナカイ」と「ﾄﾅｶｲ」の両方を書いた)に、止めるのか、1つにまとめるのかが FR2.3 にない。 | FR2.2 に「正規化した文字列の UTF-8 のバイト列の SHA-256」と書く。FR2.1 の「空白」を、両方の言語で同じになる定義(例:NFKC のあとの U+0020、タブ、改行だけ)にするか、違いを許すと書く。FR2.3 に、正規化して重なる表記の扱いを書く。 | New |
| R-04 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR6.2 と 機能でない要件 NFR2 | S と T の鼻の点の色が決まっていない。鼻は S と T ではスキャンに残っていて、スキャンのベース色(緑と青)のまま(`datagen/config.toml` 82〜96行目、concept.md 48行目)、トナカイの点のファイルには入らない(`datagen/src/pcgen/cli.py` 82〜83行目)。A の鼻はトナカイの点に入るので、RGB で正解のトナカイを見ると、モデルの色の体に、A の鼻(テクスチャの赤)と S・T の鼻(緑と青)が混ざる。これでよいかが書かれていない。 | FR6.2 に、正解したあとの S と T の鼻の点の色(ベース色のまま、またはモデルの色で描き直す)を書く。ベース色のままにするなら、[assumption] として理由を書く。 | New |
| R-05 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > 機能でない要件 NFR3 | NFR3 は「読み込みの検証」を、テストを先に書く部品に挙げているが、新しい manifest の項目(表記のハッシュの一覧、トナカイの点のファイルの項目、ステージ4の文)を読み込みで何を確かめるかが、どの FR にもない。いまの読み込みは、項目が欠けた manifest を「古い形式です」で止めている(`site/js/loader.js` 114〜126行目)が、新しい項目が欠けたとき、ハッシュが64桁の16進でないとき、トナカイの点の項目のスキャン名が scans にないときの扱いが決まっていないので、テストの期待値が決められない。 | 読み込みの検証を1つの FR(例:FR8)として足し、新しい項目が欠けた manifest は「古い形式です」で止める、ハッシュは64桁の16進の文字列の空でない一覧、トナカイの点の項目はスキャンごとに1つで点数と大きさが合う、などの条件を書く。 | New |
| R-06 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > 機能でない要件 NFR6 と FR3 | Web Crypto が使えないときに「判定できないことを画面に出す」とあるが、その文が FR3 の設定の文に入っておらず、いつ(入力欄を出すときか、答えたときか)、どこに出すかも決まっていない。NFR6 を確かめる AC もない。 | NFR6 の文を FR3.2 の設定の文に足し、出す時と場所を書く。手で確かめる方法(例:http の LAN の IP で開く)を AC か NFR5 に足す。 | New |
| R-07 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > 機能でない要件 NFR4 | 「大きく遅くならない」は合否の境がなく、確かめられない。 | いまの既定の設定でのデータ生成の時間を測り、境(例:いまの時間の1.2倍以内)を書く。測らないなら、NFR から外す。 | New |
| R-08 | Minor | aidlc/spaces/default/intents/261211-iteration5-stage4/inception/requirements-analysis/requirements.md > FR5.2、FR5.4、FR6 | 細かな画面の扱いが書かれていない。(1) FR5.2 の「閉じる」が、隠すのか、押せなくするのか。(2) FR5.4 で、前に「ちがうようです。」が出ていたときに、それを消すのか残すのか。(3) 正解のあと、状態の行の点数(`site/js/stages.js` 15〜19行目の `statusText`)にトナカイの点を足すのか。(4) スマホでは、パネルが最初から畳まれていて(`site/js/main.js` 47〜48行目)、畳んだときの見出しの行は「次に選ぶ点」の文と結果の文から作る(25〜29行目)ので、FR4 で「次に選ぶ点」を隠したあとに、畳んだ見出しの行に何を出すか。 | それぞれ1行で決めて FR5.2、FR5.4、FR6 か FR4 に書く。どれも仮に決めてよいなら、[assumption] として書く。 | New |

### Summary

依頼者の答え(Q1〜Q3)はすべて要件に入っており、点数(A 8,692、S 6,135、T 2,046。`datagen/out/reindeer_manifest.json` で確かめた)、「続きのステージは、まだありません。」の場所(`datagen/config.toml` 79行目)、「全部戻す」でステージ2の始めに戻る動き(`site/js/stages.js` 93〜98行目)など、いまのコードについての記述も合っている。承認の前に重く見るべきなのは、FR4 で「次に選ぶ点」を隠すと FR3.1 の「ステージ2クリア。」が出なくなる食い違いと、IME の確定の Enter で判定してしまうおそれの2つ。どちらも直し方ははっきりしているので、作り始めることはできる。
