<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-09T05:56:14Z — 手で確かめられるずれの正解は、正三角形を1.5倍に広げた対応(50 mm)にした; 計画は「回転なしで1点だけずらす」だったが、最小二乗で回転も動くので、その形は手計算できない。拡大なら回転は単位行列で、どの点も中心から50 mm ずれるので平均が手で出る。ぴったり重なる回転つきの対応(0 mm)も1つ足した。
- 2026-12-09T05:56:14Z — 印の名前と中心の点の持ち方を、設定の順ではなく名前の辞書にした; `paint_markers` は印名→スキャン名→点数、`center_points` は印名→スキャン名→位置(スキャナ座標)を返す。manifest は書き出しのときに座標の順に並べ直す。
- 2026-12-09T08:00:00Z — レビューの指摘を直したときに決めたこと(重なり): 1つの点を2つの印が塗ろうとしたら `MarkerPlacementError` で止める(上書きしない)。印の色は、ほかの印の色とも、スキャナのベース色(あるときだけ)とも違うことを、設定の読み込みで `ConfigError` にする。`visible_in` の同じ名前の重複も `ConfigError`。印が離れていれば、どちらも起きない。
- 2026-12-09T08:00:00Z — `marker_min_points` は `[scan]` の後ろに書かれていて `scan.marker_min_points` として読まれ、効いていなかった(既定値の12と同じだったのでテストが通っていた)。見出しより前に移し、既定の config.toml を tomllib で読んでトップレベルにあることを確かめるテストを足した。値が12のままだと、値を読んだかのテストでは見分けられないため、置き場所を確かめる形にした。
- 2026-12-09T08:00:00Z — `Config` の `markers`、`marker_min_points`、`center_point_scale`、`anchor`、`exclude` の dataclass の既定値を消し、既定値は `parse_config` の1か所だけにした(`Config` は `parse_config` でしか作らないため)。
- 2026-12-09T09:30:00Z — 色の丸の場所(Step 8): 本物は T と S の中間の方角(180°)から型抜きし、中心は面の上の点(mm に丸めた)にした。ダミーは、片方のスキャンだけに写る向き(90〜270°を22.5°刻み)のうち塗った点がいちばん多い向き(桃157.5°、黒157.5°)にした。条件(要件 FR3.5、NFR4、NFR5)を満たす組のうち、偽の組のずれの最小がいちばん大きい組を、乱数の種0で選んだ。色は 赤(230,25,75)、黄(255,225,25)、白(255,255,255)、桃(255,150,210)、黒(30,30,30)で、スキャナのベース色と重ならない。
- 2026-12-09T09:30:00Z — 黒のダミーは、Sだけに写る場所が、Aの影(トナカイが隠す面)の中にしか取れなかった(ツリーは円錐で、Sだけが見る面がほかにない)。星の場所から22.4cm離れている。Sの画面では、黒(30,30,30)が背景(13,17,23)とほぼ同じ暗さなので、黒い丸というより「点の抜けた穴」に見える。中心の点も同じ色で、背景に紛れて見分けにくい見込み(依頼者が見て決める。色は設定で変えられる)。
- 2026-12-09T12:00:00Z — 色の丸の3つのレビューの指摘を直したときに決めたこと: 黒のダミーの色を依頼者の判断で (30,30,30) から (80,80,80) に変えた(背景との明暗の差が約1.1:1で穴に見えるため。名前は `black` のまま、濃い灰色の黒っぽい印)。変えたのは config.toml と it2_discs.py の色だけで、場所と点数は変わらなかった(点数は色に依存しない。場所選びのスクリプトを再び走らせて、`[[marker]]` の場所と各スキャンの塗った点数が変わらないことを確かめた)。
- 2026-12-09T12:00:00Z — FR4.1(中心の点の値)は、`center_points` が `(中心 - スキャナの位置) @ 回転` で、正解の変換 `R·p + t` の逆と同じ定義なので、通しのテストに「正解ファイルの印の中心を各スキャンの変換の逆で直したものと、`centers` が 1e-6 以内で合う」assert を足した(塗った点の平均などの別の定義ではない)。
- 2026-12-09T12:00:00Z — 試しのスクリプトの「本物3つの間の確かめ」の重なりは、本物3つだけを先に確かめる側(乱数を引く前に捨てる)を残し、あとの5つの確かめはダミーとの間だけにした。先の確かめを消すと乱数の引き方が変わり、選ばれる場所が変わるため。
- 2026-12-09T14:00:00Z — `loadScans` の戻り値を `{ scans, stages, centerPointScale }` にした(スキャンごとに `centers` を持つ)。段の `threshold_mm` は `thresholdMm` にして返す。古い manifest(`stages`、`center_point_scale`、`scans[].centers` のどれかがない、または `stages` が空)は、データを作り直す案内つきの「古い形式です」で `LoadError` にした。ほかの誤りは、`stages[i].項目` や `scans[i].centers[j].項目` を含む `LoadError`。`reveal` は空でもよい(base・moving・reveal の名前が scans にあり、すべて違えばよい)。
- 2026-12-09T14:00:00Z — loader の戻り値の形が変わったので、`main.js` は `.then(({ scans }) => start(viewer, scans))` の1行だけ直した(`stages` と `centers` は Step 17・18 で使う)。
- 2026-12-09T15:00:00Z — `AlignSession` は `(names, thresholdMm)` を取り、境の値が正の有限の数でなければ例外にする(既定値は持たない)。ずれが境の値ちょうどならつながり(`>` で超えたときだけ却下)、却下のときは選んだ組を消すだけで、基準と動かすの選びは残す(選び直しが1組目から始まる)。`reset(name)`、`isComplete`、`stuckMessage` と、`#release` は消した(`resetAll` に畳んだ)。
- 2026-12-09T15:00:00Z — `StageFlow(names, stages)` は、段1(`stages[0]`)だけを遊び、`AlignSession` を `session` として持つ。点の選びは `pick(scan, point)`、案内は `guide()`(次に選ぶ点、またはクリアの文言)、manifest の説明は `hint`、表示は `visibleScans()`。クリア後の `pick` は `{ ok: false }`(理由なし)を返し、画面が文言を出さないようにした。ずれの表示は `toFixed(1)`。`nextPick()` は `AlignSession.expectedPick()` の形(`side` を含む)のまま返す。
- 2026-12-09T15:00:00Z — 計画の「違う色の組も選べる」のテストは作らなかった: `StageFlow` と `AlignSession` は色を入力に持たず、位置だけで判定するので、色の違いを渡す口がなく、ほかのテストと同じ確かめになる。色の取り違えが「つながらない」ことは、データ生成側の NFR4 のテスト(偽の組のずれ40 mm 以上)で確かめている。
- 2026-12-09T15:00:00Z — `session.js` の消すメソッドを `main.js` が使っていたので、`main.js` を最小限に直した(行ごとの「戻す」ボタンと、行き詰まりの帯の更新を消し、`isComplete` は接続数で置き換え、`AlignSession` に境の値を渡す)。画面は Step 18 で作り直す。
- 2026-12-09T17:00:00Z — 3つのレビュー(Step 11〜16)の指摘を直したときに決めたこと: `StageFlow` は `cleared` を持たず、動かすスキャンがつながったか(`session.isConnected(stage.moving)`)から求める(段1だけの間の形。段が増えたら見直す)。結果の文言は `resultMessage` の1か所にし、途中の `main.js` も却下のときにこれを出す(Step 18 で `StageFlow` に替える)。`resetAll` の戻り値は使っていなかったので消し、`hint` の getter は `flow.stage.hint` にした。
- 2026-12-09T17:00:00Z — 文言は要件どおり半角の括弧「(」「)」で全文を比べる。失敗の50 mm は共通の正解(align-case.json の1つ目)の組を使う。ずれの共通の正解に、点ごとのずれが違う3つ目(底辺200 mm・高さ150 mm の三角形の頂点1つだけを90 mm ずらした組、30・30・60 mm で平均40 mm。平均・2乗平均(約42.4)・最大(60)が区別できる)を足した。左右対称なので回転は単位行列になり、手で計算できる。
- 2026-12-09T17:00:00Z — 段が2つある場合の reveal の規則と、FR6.1 の状態の行の数を純粋な関数にする件、FR10 の手での確かめは、今回の直しに入れていない(後ろの2つは Step 18 の手順に書き足した)。
- 2026-12-09T16:00:00Z — `choosePick(pointHits, centerHits, depthBand)` の「いちばん手前」は、点の当たりと中心の点の当たりの両方の中の最小の `distance` にした(中心の点だけが当たったときも選べる)。当たりは `{ distance, distanceToRay }` を持つ任意のオブジェクトで、選んだ当たりをそのまま返す(座標への直しは Step 17 の viewer.js がする)。「画面の上でいちばん近い」は、いまの選び方と同じ `distanceToRay` の最小にした。奥行きの幅は引数で受け、`viewer.js` の `PICK_DEPTH_BAND_M` を Step 17 で渡す。`viewer.js` はこのブランチでは変えていない(`pick.js` はまだ使われない)。
- 2026-12-09T18:00:00Z — 中心の点を描いて選ぶ(Step 17): `setScans(scans, centerPointScale)` で大きさを受け取り、スキャンごとの中心の点を同じグループの `THREE.Points` にした(つないだときに一緒に動く。色は印の色で、色の切り替えの対象外)。大きさは点サイズ × `centerPointScale` で、スライダーを動かすと一緒に変わる。奥行きの幅5cmは、manifest に渡す口がなく(足すとデータ生成と loader の変更になる)、`viewer.js` 先頭の名前つきの定数 `PICK_DEPTH_BAND_M` のまま、仮の値と注記した。中心の点が0個のスキャン(Red)は、空の `Points` を持つ(ブラウザで動かして確かめられていない)。表示の切り替えは、既存の `setVisible` を Step 18 が使う。中心の点の見え方(縁取りなど)は足していない(依頼者が見て決める)。
- 2026-12-09T19:00:00Z — 3つのレビュー(Step 17・18)の指摘を直したときに決めたこと(奥行きの幅): 上の `PICK_DEPTH_BAND_M` は、仮の値を埋め込まない決まりに反するので、設定の値にした。`config.toml` の `[viewer] pick_depth_band_m`(既定 0.05。`center_point_scale` と同じく `parse_config` に既定値を持ち、`config.toml` にも書く。正の数でなければ `ConfigError`)→ manifest の `pick_depth_band_m` → `loadScans` の `pickDepthBandM`(正の数でなければ `LoadError`。ない manifest は古い形式)→ `setScans(scans, centerPointScale, pickDepthBandM)`。viewer.js の `centerPointScale` の初期値(setScans で必ず上書き)は消し、スキャンの点と中心の点の `THREE.Points` を作る処理を `makePoints` にまとめた。`main.js` は、この引数を渡すために `.then((data) => start(viewer, data))` の形にした。
- 2026-12-09T19:00:00Z — 画面を `StageFlow` につないだ(Step 18)。FR6.1 の状態の行は `stages.js` の `statusText(scans, visibleNames)` にして、`flow.visibleScans()` の分だけ数える。「表示しているスキャン」は、段の流れで現れているスキャンのこと(表示の欄のチェックを外した分は数えない)とした: 要件の例(TとSの2つ分、Aが現れたら3つ分)がその意味で、チェックの操作で数が変わると状態の行が「段の進み具合」でなくなるため。文は `N つのスキャン、合計 M 点` のまま。
- 2026-12-09T19:00:00Z — 表示の欄は、全スキャンの行を作って、`flow.visibleScans()` にないものを `hidden` にする(Aの行は、つながると現れ、全部戻すと隠れる)。全部戻すでは、チェックを全部入れ直す(Aのチェックを外したまま戻すと、次にクリアしたときAが見えなくなるため)。クリア後のタップは、`flow.nextPick()` が null なので何も出さない。
- 2026-12-09T19:00:00Z — 画面から消したもの: 基準と動かすの選択欄、行の状態の文言(`scan-state`。「つなぎ済み」などの文言は要件になく、ずれは結果の文言に出る)、結果の行(`align-result`。ずれは `message` に入る)、行き詰まりの帯(`align-stuck`)、`main.js` の `nextPickText`、却下のつなぎの1行、`session.js` の `getConnection` と、`selectBase`/`selectMoving` の断る分かれ道(2つとも、名前を決めるだけにした。基準と動かすが別の名前であることは、loader が段の設定で確かめる)。`isConnected` は `StageFlow` が使うので残した。テストは、断る分かれ道の1つと、`getConnection` の1行を消した。
- 2026-12-09T19:00:00Z — `[hidden] { display: none !important }` を CSS に足した。`.scan-list li` に `display: flex` があるので、`hidden` の行が隠れなかった。同じ理由で、反射強度の凡例(`.legend`)も、いままで `hidden` が効かず出っぱなしだった見込みで、これで隠れる(ブラウザでは確かめていない)。
- 2026-12-09T19:00:00Z — FR10(色が違う組も、ずれだけで判定される)は、この環境にブラウザがなかったので、画面ではなく、実際の `site/data` を `loadScans` と `StageFlow` に通して確かめた(使い捨ての `node -e`)。正しい色の組はずれ0.0 mmでつながり、色を1つずつ取り違えた組は164.5 mm、ダミー(桃と黒)入りは326.7 mm でつながらなかった。画面での確かめは、依頼者が手で行う。

- 2026-12-09T20:00:00Z — 3つのレビュー(Step 17・18)の指摘を直したときに決めたこと(session.js と stages.js): `selectBase`/`selectMoving` を `select(base, moving)` の1つにし、働いていなかった `this.picks = []` も消した。`pickPoint` の2つの拒否(「先に基準のスキャンと動かすスキャンを選んでください。」「いま選ぶのは基準スキャン…」)は、画面からは届かない(`main.js` は `flow.nextPick().scan` の点だけを `flow.pick` に渡し、クリア後は `StageFlow.pick` が先に返す)ので、分かれ道ごと消した。これで `AlignSession.pickPoint` は、違うスキャンの点を渡されても断らない(呼ぶ側が `expectedPick().scan` を渡す前提。コメントに書いた)。それに合わせて、テストの「違うスキャンの点は断る」の確かめ(`session.test.js` の3つ、`stages.test.js` の1つ)を消し、案内の順(`expectedPick` の交互)の確かめだけ残した。
- 2026-12-09T20:00:00Z — `statusText` のテストは、`StageFlow` を通さず名前の配列を直接渡す1つにした(SCANS にない名前は数えない確かめを含む)。表示するスキャンの決まり(最初はTとS、クリアでA、reveal が空なら全部、つながらなければAは出ない)は `visibleScans` の既存のテストが確かめている。
- 2026-12-09T20:00:00Z — 自動テストを広げる候補(今回はやらない。「余裕ができたら、手で確かめている部分の自動テストを広げる」の方針で後回し): `main.js` の画面の規則を、DOM と Three.js に依存しない純粋な関数に切り出してテストする。レビューが挙げた9つのうち、`isShown`(行を見せるか)、`canUndo`(取り消せるか)、`pickThreshold`(当たりの半径)などが候補。

## Deviations
- 2026-12-09T09:30:00Z — 場所選びの試しに、計画にない絞り込みを足した: 塗る点は20点以上(最低数12より余裕を持つ)、塗った点が型抜きの向きに正対した面の上(法線と向きの内積の中央値が0.6以上)、中心の高さは0.25〜2.0m。足す前は、黒が地面際(高さ0.005m)に出たり、黄が段の上の面にあって横に伸びた帯になったりした。足した値はスクリプトの定数で、config.toml には書かない(使い捨ての試しの選び方で、データ生成の仕様ではない)。
- 2026-12-09T09:30:00Z — 段2・段3の場所は、今のスキャンで数え直すと、星1、スート9、ダミーのスート10(Tに写りAに写らない9、Aにしか写らない1)になった。計画の8と7(試作のスキャンでの数)とは違う。数え直した全部(20か所)から22cm以上離す形で `RESERVED_SPOTS` に書いた(段2・段3の場所は、足りない側に倒して広く空けた)。
- 2026-12-09T09:30:00Z — 既定の設定のテストを直したとき、計画に書いていない2つのテストも直した: 再現性のテスト(印の行が最後に出るようになった。印の行の期待も足した)と、揺らしのテスト(刻みを2°に粗くすると印の点が足りず止まるので、印を置かない設定で呼ぶ)。
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-09T05:56:14Z — `write_scans` と `write_ground_truth` の引数を、設定(Config)と中心の点を渡す形にした; 計画は引数の形まで決めていなかった。段と大きさと印の色は設定にあるので、Config を渡すのがいちばん短い。古いテスト3か所の呼び出しを直した。
- 2026-12-09T05:56:14Z — 「段が1つ以上要る」の確かめを、スキャナの確かめのあとに置いた; 先頭に置くと、既存の「名前の重なり」のテストが段の欠けで先に止まるため。`seed` の4分割は、使わない2番目を残した(分け方を変えると、ほかの乱数の値が変わってデータが変わるため)。

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-09T05:56:14Z — 中心の点の大きさの既定(2.0)と最低点数の既定(12)を、設定を読むコードに既定値として持った; 計画のテスト(既定値の確かめ)に従った。仮の値をコードに埋め込まない決まりとは少し緊張するが、`config.toml` にも同じ値を明示する(Step 10)ので、差し替えは設定だけでできる。

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-09T05:56:14Z — 出していない差分が、Step 7 の時点で挿入566行・削除270行(合計836行)になった; 削除の大半は接合部の自動配置(markers.py の書き直し)。400行の目安を超えたので、Step 7 で止めた。プルリクエストを分けるかは、会話の担当の判断に任せる。
- 2026-12-09T05:56:14Z — Step 7 のコミット時点で、既定の設定のテスト(`config.toml` に `[[stage]]` がない)が失敗している(13件); Step 10 で `config.toml` を書くまで直らない。計画どおり、Step 9 のテストを先に書いて Red にする前の状態。
