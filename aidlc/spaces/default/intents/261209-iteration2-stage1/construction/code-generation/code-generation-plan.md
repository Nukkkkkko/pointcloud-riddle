# コード生成の計画:イテレーション2(段1が遊べる)

## Summary

- Builds: 設定に1つずつ書く色の丸の印(型抜きで塗る、中心の点、写り方の確かめ)、段の設定の書き出しと、段1の流れ(TとSだけ表示、境の値で判定、失敗で選び直し、つながるとA)と中心の点への吸い付け
- Touches: `datagen/src/pcgen/`(config、markers、export、cli)、`datagen/config.toml`、`datagen/trials/it2_discs.py`(新)、`site/js/`(loader、session、viewer、main、stages.js と pick.js は新)、`site/index.html`、`tests/viewer/`、`datagen/tests/`、`tests/fixtures/align-case.json`(新)
- Tests: pytest 約28(設定8、印6、書き出し4、既定の設定の通し9、計算の照合1)、node:test 約22(読み込み6、段の流れ7、選び方5、位置合わせ3、計算の照合1)。古い自動配置のテスト約5を消す
- Adds: 4 つ(段の説明文 `stage.hint`、印の最低点数 `marker_min_points`、中心の点を manifest に座標で持つ `scans[].centers`、印の名前 `marker.name`); see Assumptions

## 進め方

- この作業は Unit に分けていない。計画の手順は上から順に行う。
- テストの順番は、プロジェクトの決まり(Testing Posture、custom)に従う。自動テストできる部品は、テストを先に書いて失敗を確かめ(Red)、通る最小の実装を書き(Green)、テストが通ったまま整える(Refactor)。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。テストの量は Standard(部品ごとに5〜8)。
- 実装とレビューでは ponytail のスキルを使い、コードを減らす。使わなくなる処理(接合部の自動配置、行ごとの「戻す」、基準と動かすの選択欄、行き詰まりの判定)は消す。
- コミットは手順ごとに細かく積み、区切りでまとめてプッシュする。
- develop へのプルリクエストは、手順の区切りにとらわれず、出していない差分が400行前後に近づいたところで分けて出す。下の「データ生成」「ビューア」の見出しは、作る順番のまとまりで、プルリクエストの単位ではない。
- レビューは、code-review、ponytail、test-review を別々のサブエージェントで行う(プロジェクトの決まり)。

## 決めた形

### 設定(`datagen/config.toml`)

```toml
marker_min_points = 12          # 印が「写る」とみなす、塗った点の最低数(FR3.1、FR3.2)

[viewer]
center_point_scale = 2.0        # 中心の点の大きさ。ほかの点の何倍か(FR8、FR15.2)

[[stage]]                       # 段の設定。上から段1、段2、…(FR15)
base = "Blue"                   # 基準(T)
moving = "Green"                # 動かす(S)
reveal = ["Red"]                # つながると現れるスキャン(A)
threshold_mm = 20.0             # つながったと判定する、ずれの境の値(FR11)
hint = "…"                      # 欄の上に出す説明(FR7.1)

[[marker]]                      # 印を1つずつ書く(FR1)
name = "red"                    # 正解ファイルとエラーで印を指す名前
shape = "circle"                # いまは circle だけ(FR1.1)
center = [x, y, z]              # 共通の座標(m)
radius_m = 0.05
direction_deg = 180.0           # 型抜きの方角。スキャナの azimuth_deg と同じ測り方で、この方角から原点の縦軸へ向かう水平の向き
depth_m = 0.12                  # 型抜きの奥行き(中心から前後にこの範囲)
color = [230, 25, 75]
dummy = false                   # 本物かダミーか(省くと本物)
visible_in = ["Blue", "Green"]  # 写るはずのスキャン(期待値。塗る相手は絞らない。FR1.1、FR3.4)
```

- いまの `[marker] radius_m` は受け付けない。書いてあれば、`[[marker]]` に書き直すよう案内する `ConfigError` で止める(FR1.4)。

### 公開の形式(`site/data/manifest.json`)

- バイナリは変えない。中心の点は、manifest のスキャンごとの `centers` に、スキャナ座標の位置と色で持つ(Assumptions)。
- `centers` は座標の順に並べ、設定の順(本物が先、など)を残さない。本物かダミーかは書かない(NFR2)。

```json
{
  "scans": [{ "name": "Blue", "file": "…", "count": 0, "offsets": {}, "centers": [{ "position": [0, 0, 0], "color": [230, 25, 75] }] }],
  "stages": [{ "base": "Blue", "moving": "Green", "reveal": ["Red"], "threshold_mm": 20.0, "hint": "…" }],
  "center_point_scale": 2.0
}
```

### 正解ファイル(`datagen/out/ground_truth.json`)

- `markers`:印ごとに `name`、`shape`、`color`、`center`(共通の座標)、`radius_m`、`dummy`、`visible_in`、`painted`(スキャンごとの塗った点数)、`centers`(スキャンごとの中心の点。スキャナ座標)(FR5)。
- `stages`:段ごとに `base`、`moving`、`real_markers`(本物の印の名前の一覧。本物の組は、その印の、基準と動かすスキャンの中心の点どうし)(FR5.1)。

## 手順

### データ生成

- [x] **Step 1:テストの走らせ方を確かめる。** `uv run --project datagen pytest datagen/tests` と、`uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` が、いまのコードで通ることを確かめる。(NFR7)
- [x] **Step 2:設定のテストを先に書く(`test_mesh_config.py`、Red)。** 正しい設定の読み込みと既定値(dummy、scale、min_points)、項目の誤り(必須の欠け、形、半径0、色、知らないスキャン名、段の名前の重なり、境の値0)、古い `[marker]` の案内、を8つほど書き、いまのコードで失敗することを確かめる。`modified()` を使う。
- [x] **Step 3:設定を読む(`config.py`、Green → Refactor)。** Step 2 のテストが通る最小の実装を書き、通ったまま整える。中身:`MarkerSpec`(name、shape、center、radius_m、direction_deg、depth_m、color、dummy、visible_in)、`StageSpec`(base、moving、reveal、threshold_mm、hint)、`Config.markers`、`Config.stages`、`Config.center_point_scale`、`Config.marker_min_points` を足し、`Config.marker_radius_m` を消す。検証:必須の項目、形は circle だけ、正の数、色、`visible_in` と段の名前がスキャナにあること、段の base・moving・reveal がすべて違う名前、`threshold_mm` > 0、印の名前の重なり、古い `[marker]` テーブル。エラーは `marker[i].項目` や `stage[i].項目` を含む。(FR1、FR1.1、FR1.2、FR1.4、FR15、FR15.1〜FR15.3、NFR1)
- [x] **Step 4:印のテストを先に書く(`test_markers_export.py` の印の部分、Red)。** 合成の箱(`helpers.py`)で、円の内側だけ塗る、奥行きの外と円の外は塗らない、全スキャンで数える、期待と違うと止まる(多い場合と少ない場合)、中心の点がスキャナ座標で正解の変換に合う、を6つほど書き、失敗を確かめる。古い接合部のテスト(色が足りない、共通の面がない、`[marker]` があるときだけ置く)は消す。
- [x] **Step 5:型抜きで塗る(`markers.py` を書き直す、Green → Refactor)。** 接合部の自動配置(`place_markers`、`PALETTE`、候補探しの関数と定数)を消し、次の3つにする。`paint_markers(specs, scans)`:型抜きの方向に直交する横の軸と高さで円の内側、奥行き `depth_m` 以内の点を、すべてのスキャンで塗り、印ごと・スキャンごとの点数を返す(FR2、FR2.1、FR2.2)。`check_visibility(specs, counts, min_points)`:`visible_in` のスキャンで最低数以上、それ以外で0点でなければ、印の名前・スキャン名・点数を含む `MarkerPlacementError`(FR3.4)。`center_points(specs, counts, scans)`:1点以上塗られたスキャンごとに、中心をスキャナ座標に直した点と色(FR4、FR4.1)。
- [x] **Step 6:書き出しのテストを先に書く(`test_markers_export.py` の書き出しの部分、Red)。** 合成の箱で、manifest に段・大きさ・スキャンごとの中心の点(座標の順)が入る、manifest に本物かダミーかが出ない、正解ファイルに印(本物かダミーか、塗った点数、中心の点)と段の本物の組が入る、を4つほど書き、失敗を確かめる。あわせて、`tests/fixtures/align-case.json`(3組の点と、ずれの正解)と、`helpers.py` の `mean_error_mm`(Kabsch)がその正解と合うテストを書く(R-09)。
- [x] **Step 7:書き出しと正解ファイル(`export.py`、`cli.py`、Green → Refactor)。** `write_scans` に `stages`、`center_point_scale`、スキャンごとの `centers`(座標の順)を足す。`write_ground_truth` を上の形にする。`cli.generate` は、塗る→確かめる→中心の点の順に呼び、`report` は印ごとの点数を出す。(FR4.2、FR4.3、FR5、FR5.1、FR15、NFR2、NFR3)
- [x] **Step 8:印の場所を選ぶ(`datagen/trials/it2_discs.py`、使い捨て。作ってから確かめる)。** pcgen の既定の設定(印なし)でスキャンし、`twr_marksplan.py` と同じ決まりで、段2・段3の場所(影の奥の星、スートの8か所、ダミーのスートの7か所)を先に取り、そこから22cm以上離れた色の丸の場所を選ぶ。本物3つ:TとSに12点以上、Aに0点、互いに34cm以上、三角形の最小の角30°以上、偽の組み方のずれが40mm以上。TやSのどの3つの中心の点を選んでも、三角形の最小の角が15°以上(ビューアの一直線の境10°に余裕を足した仮の値。段階レビューの R-01)。ダミー:桃はTだけ、黒はSだけ(もう片方とAに0点)。各スキャンで中心から塗った点まで5cm以内。結果を `config.toml` に貼る TOML と、テストに貼る段2・段3の場所として出す。(FR3、FR3.1〜FR3.3、FR3.5、NFR4、NFR5)
- [x] **Step 9:既定の設定の通しのテストを先に書く(Red)。** `test_markers_export.py` の既定の設定のテストを直し(色の確かめは、塗った点を除いてベース色、`test_default_config_values_match_the_requirements` に段と印、`test_no_markers…` を消す)、次を足して、印のない今の設定で失敗することを確かめる:本物とダミーの写り方(FR3.1〜FR3.3)、印どうし34cm以上、段2・段3の場所から22cm以上(場所は Step 8 の出力を `RESERVED_SPOTS` としてテストに書く)、三角形の最小の角30°以上(NFR5)、偽の組み方すべてで40mm以上・本物で1mm以下(NFR4。正解ファイルの中心の点と、設定の境の値と、`mean_error_mm` を使う)、中心の点から塗った点まで5cm以内(FR9.1、R-12)、manifest に本物かダミーかが出ない(NFR2)、manifest の段と大きさが設定と同じ(FR15)。
- [x] **Step 10:既定の設定を書く(`config.toml`、Green)。** `[viewer]`、`[[stage]]`(段1)、`[[marker]]` 5つ(Step 8 の出力)を書き、Step 9 のテストを通す。

### ビューア

- [x] **Step 11:読み込みのテストを先に書く(`loader.test.js`、Red)。** 新しい項目の読み込み、段の名前が知らない、名前の重なり、境の値0、中心の点の色が範囲の外、古い manifest、を6つほど書き、失敗を確かめる。`tests/viewer/helpers.js` の manifest の作り方を新しい形にする。
- [x] **Step 12:読み込み(`loader.js`、Green → Refactor)。** manifest の `stages`(1つ以上、名前が scans にある、base・moving・reveal がすべて違う、`threshold_mm` > 0、hint は文字列)、`center_point_scale` > 0、スキャンごとの `centers`(位置は有限の数3つ、色は0〜255の整数3つ)を確かめ、合わなければ `LoadError`。項目がない古い manifest も `LoadError`。戻り値に `stages`、`centerPointScale`、スキャンごとの `centers` を足す。戻り値の形が変わるので `main.js` も合わせる。(FR4.2、R-11)
- [x] **Step 13:位置合わせと段の流れのテストを先に書く(`session.test.js`、`stages.test.js` は新、Red)。** 境の値の内ならつながる・超えたら動かさず組を消す・境の値ちょうど、を3つ。段の流れ:最初はTとSだけ表示、案内、失敗の文言と選び直し、成功でAが表示に入る・クリアの案内、クリア後に押しても選ばれない、全部戻すで最初に戻る、違う色の組も選べる(ずれだけで判定)、を7つほど。`align.test.js` に `align-case.json` の照合を1つ足す(R-09)。書いて、失敗を確かめる。消すメソッドのテストは消す。
- [x] **Step 14:位置合わせと段の流れ(`session.js`、`stages.js` は新、Green → Refactor)。** `AlignSession` に境の値(`thresholdMm`)を持たせ、ずれが超えたらスキャンを動かさず、選んだ組を全部消し、`{ ok: true, applied: false, rejected: true, errorMm }` を返す(FR11、FR13)。使わなくなる `reset(name)`、`isComplete`、`stuckMessage` は消す。`stages.js` の `StageFlow`:段の設定から基準と動かすを決め、表示するスキャン(どの段の reveal にも入っていないもの+クリアした段の reveal)、次に選ぶ点の案内、結果の文言(「つながりました(ずれ X.X mm)。」「つながりませんでした(ずれ XX.X mm)。点を選び直してください。」「段1クリア。続きの段は、まだありません。」)、クリア後は点を選ばない、全部戻すで段1の最初に戻る、を持つ。Three.js に依存しない。(FR6、FR7、FR10〜FR14、NFR6)
- [x] **Step 15:選び方のテストを先に書く(`pick.test.js` は新、Red)。** 範囲の中の中心の点を選ぶ、奥行きの外の中心の点は選ばない、中心の点が2つならレイに近い方、中心の点がなければいちばん近い点、何も当たらなければ null、を5つ書き、失敗を確かめる。
- [x] **Step 16:選び方(`pick.js` は新、Green → Refactor)。** `choosePick(pointHits, centerHits, depthBand)`:いちばん手前の当たりから奥行き5cm以内の中心の点があれば、レイにいちばん近いもの、なければいまと同じ選び方(FR9、FR9.1、FR9.2)。
- [x] **Step 17:中心の点を描いて選ぶ(`viewer.js`、作ってから手で確かめる)。** スキャンごとに中心の点の `THREE.Points` を同じグループに足し、大きさは点サイズの `centerPointScale` 倍にする(スライダーに合わせる。FR8)。`pickPoint` は、スキャンの点と中心の点の両方にレイを当て、`choosePick` で選ぶ。
- [x] **Step 18:画面をつなぐ(`main.js`、`index.html`、`style.css`、作ってから手で確かめる)。** 基準と動かすの選択欄、行ごとの「戻す」、行き詰まりの帯、「基準の点」「くっつけました」「基準としてつなぎ済み」の文言を消す(FR7、FR7.2、FR12)。欄の上の説明は段の `hint`(FR7.1)。表示の行と状態の行は、表示しているスキャンだけ(FR6、FR6.1)。タップは `StageFlow` に渡す。Aが現れたら行を足し、全部戻すで消す(FR12.1、FR14)。残りの差分のプルリクエストを作る。画面が出ること、開発者ツールのスマホ表示とタッチで中心の点が選べるか(NFR8)、FR10(色が違う組も、ずれだけで判定される)を画面で手で確かめること、見た目は、この環境にブラウザがなく、まだ行っていない。ビルドとテストで依頼者が確かめる。レビューの指摘のうち、FR6.1 の状態の行の数(表示しているスキャンの数と点数)を純粋な関数にして確かめる件は、画面を `StageFlow` につなぐこのステップで行った。

### 文書

- [x] **Step 19:`code-summary.md` と `traceability.json` を書く。** 変えたファイル、新しい設定の項目、manifest の形、テストの数をまとめる。

## 要件との対応

| 要件 | 手順 |
|---|---|
| FR1、FR1.1、FR1.2、FR1.4 | Step 2、3 |
| FR1.3 | Step 3(形と項目は名前つきで足せる形) |
| FR2、FR2.1、FR2.2 | Step 4、5 |
| FR3、FR3.1〜FR3.5 | Step 4、5、8、9、10 |
| FR4、FR4.1、FR4.2、FR4.3 | Step 4〜7、9、11、12 |
| FR5、FR5.1 | Step 6、7、9 |
| FR15、FR15.1〜FR15.3 | Step 2、3、6、7、9〜12 |
| FR6、FR6.1、FR7、FR7.1、FR7.2 | Step 13、14、18 |
| FR8 | Step 17 |
| FR9、FR9.1、FR9.2 | Step 9(中心の点の奥行き)、15〜17 |
| FR10〜FR14、FR12.1、FR12.2 | Step 13、14、18 |
| NFR1 | Step 2、3、10 |
| NFR2 | Step 6、7、9 |
| NFR3 | Step 7、9(いまの再現性のテストを保つ) |
| NFR4、NFR5 | Step 8、9、10、13 |
| NFR6 | Step 13〜16 |
| NFR7 | Step 1、各テストの手順 |
| NFR8 | Build and Test で依頼者が手で確かめる |
| NFR9 | Build and Test で画像と3Dの窓を作る |

前の確かめで残した指摘(R-06、R-09〜R-12)は、Step 6、8、9(R-06、R-09、R-12)、Step 11、12(R-11)、Step 14、18(R-10)で扱う。

## Assumptions

- `stage.hint`(Step 3、10、18):欄の上の説明文。要件の FR7.1 は説明を替えることを求めているが、置き場所は決めていない。段ごとに違う文になるので、段の設定に仮の文として持つ。
- `marker_min_points`(Step 3、5):FR3.1 の「12点以上」。仮の値なので設定に持つ(プロジェクトの決まり)。
- `scans[].centers`(Step 7、12):中心の点は、バイナリに旗を足すのではなく、manifest にスキャナ座標と色で持つ。バイナリの形とオフセットが変わらないので、`export.py` と `loader.js` の読み書き、確かめ用のスクリプトの読み込みを直さずに済む。中心の点は印の数(各スキャン5つまで)なので、manifest は大きくならない。
- `marker.name`(Step 3、7):正解ファイルの本物の組と、エラーの文で印を指すための名前。

## 依頼者の手での確かめを受けて変えたこと

依頼者が手元のブラウザで動かし、近づかないと押せないのに、近づくともう一方のスキャンまで長く動くことになり、遊べなくなる問題を3つ見つけた。直し方は依頼者が決めた(コミットは `feature/it2s1-viewer-ux-hit`、`-layout`、`feature/it2s1-viewer-ux` の3本)。そのあと、依頼者がもう一度手で確かめ、「色のついた印を押しても全く反応しない」「ダブルクリックで寄らない。マウスの位置に向かって寄る方が直感的」と分かったので、当たりの決め方を作り直し、ダブルクリックの動きをやめた。

- **最初の配置**:スキャンはスキャナ座標のまま置かれ、TとSが遠く離れて出ていた。点はスキャナ座標のまま持ち、位置合わせの計算(`AlignSession`)もそのままにして、画面に出すときだけ置き場所(平行移動)を足す。TとSは、点群の外形(箱)の横(x)の端と端が、設定 `[viewer] scan_gap_m`(既定 0.5 m)だけあいて並ぶ(外形の中心どうしの距離ではない)。底は床(y = 0)にそろえ、Aは、つないだあとに、Tの置き場所に外形の中心を合わせて出す。つなぐとSの表示は「Tの置き場所 × 位置合わせの変換」で、Tに重なる。選んだ点の座標は、置き場所を引いたスキャナ座標で扱う。この組み立ては純粋な関数(`layout.js`)にして、テストを先に書いた。
- **迷子の対策**:表示の欄の各スキャンの行に「見る」、欄に「全体を見る」を置き、押すと、そのスキャン(全体は、表示の欄のチェックが付いているもの。全部外れていれば何もしない)が画面に収まる位置へ視点を戻す。寄りは `zoomToCursor` でマウスの位置に向かう(ホイール)。足元に薄い格子を引く(設定 `[viewer] grid_size_m`・`grid_step_m`・`grid_color`)。背景の色は変えない。ダブルクリックで回転の中心を決める動きは、いったん入れたが、依頼者の決定でやめた(下)。
- **当たりを「押した所でいちばん手前の点が印の色なら、その印の中心の点」にした(FR9を変えた)**:押した所のレイで、いちばん手前の点(当たりの幅は、その点の奥行きでの画面上の px)を求める。その点の元の RGB(反射強度の表示でも元の色)が、そのスキャンの中心の点のどれかの色と同じ(整数の RGB の一致)なら、その中心の点を選ぶ。1つのスキャンで同じ色の印は1つだけ。ベース色の点がいちばん手前なら当たらない(null)。手前に別の点があり、奥に印があるときも当たらない(隠れ)。中心の点そのものを幅の中で押したときも当たるが、手前に別の色の点が先に当たるなら、そちらを優先する。当たりの順やレイからの近さには頼らない。普通の点を選ぶ道はない。規則は純粋な関数(`pick.js` の `choosePick`)にして、テストを先に書いた。manifest の `centers[].radius_m` と設定の `pick_depth_band_m` は、使わなくなったので消した。
- **当たりの幅の値**:幅は、画面上の px(`PICK_RADIUS_PX`。マウス2、ペン4、指8)と、描かれている点の半径(点サイズの半分 × tan(視野角/2))の広い方にした。いままでの10 px(ペン14、指28)では、離れるほど幅が世界で広がり、印の縁にあるベース色の点が手前に混ざって、見えている印を押しても当たらなかった(実データで、マウス10 pxは1.5 m 離れると4回に1回、3 m では半分以上を外した)。ペンと指の値は、実機で確かめていない仮の値。
- **当たりを甘くした(3回目の手での確かめ)**:依頼者が「点が段差にかぶっている所や、点群がまばらな所は、まだ少し押しづらい。もう少し判定が甘くていい」と言ったので、`choosePick` を2つの幅で決める形にした。押した所を覆っている点(レイから、描かれた点の半径まで)のうち、いちばん手前の点の奥行きを「面」とする。覆う点がなければ(まばらな所)、レイにいちばん近い点の奥行きを面とする。当たりの幅(px)の中で、面から設定 `pick_band_m`(5 cm)の奥行きまでに印の色の点(中心の点そのものを含む)があれば、レイにいちばん近いものの色の中心の点を選ぶ。覆っていない手前の点(遠くから見た枝や葉の縁)は、面を決めないので、奥の印を隠さない。幅の px は、マウス6、ペン8、指14 にした。この幅と px は、仮の値なので、設定 `[viewer]` の `pick_band_m`・`pick_px_mouse`・`pick_px_pen`・`pick_px_touch` に持ち、manifest の `pick` を通して渡す(`viewer.js` の `PICK_RADIUS_PX` は消した)。テストを先に書いた。

### 要件(`requirements.md`)から変わった点

`requirements.md` は書き換えず、ここに残す。

- **FR9.2 の「候補がなければ近い点を選ぶ」をやめた**:普通の点を選ぶ道を消した。印の色の点でなければ選べず、当たらなければ「色のついた印に当たりませんでした」と出す。FR9.2 の「候補が2つ以上ならレイにいちばん近いもの」は、「いちばん手前の点で決める」に替わり、3回目の手での確かめのあと、「面の中に印の色が2つあれば、レイにいちばん近い点の色」になった(上の「当たりを甘くした」)。
- **当たりを「押した所でいちばん手前の点が印の色なら、その印の中心の点」にした**:FR9 の「当たり判定(マウス10 px、ペン14 px、指28 px)の中に中心の点があれば選ぶ」と、FR9.1 の「いちばん手前の点から奥行き5 cm 以内」を、この決め方に替えた。当たりの幅は 2、4、8 px と点の半径の広い方。奥行きの5 cm(`pick_depth_band_m`)は使わなくなり、消した。そのあと、3回目の手での確かめで、「押した所を覆う点で面を決め、面から5 cm(`pick_band_m`)までの印の色を選ぶ」と、6、8、14 px に変えた(上)。
- **FR12.1 の A の出る場所を変えた**:要件は「Aは、まだつないでいないので、元の位置(スキャンの座標のまま)に出る」。いまは、つないだあとに、Tの置き場所(外形の中心)に重ねて出す。スキャナ座標は合わせていないので、重なって見えるだけで、位置は合っていない(段2で合わせる)。
- **ダブルクリックで回転の中心を決める動きをやめた**:いったん、ダブルクリック(スマホはダブルタップ)した所を回転と寄りの中心にし、シングルタップとの取り違えを `TapFilter`(`taps.js`)で防ぐ形にしたが、依頼者が「寄りはマウスの位置に向かう方が直感的」と決めたので、やめた。`TapFilter`、`#setPivot`、待ち時間の定数を消し、シングルタップはすぐに `onTap` を呼ぶ。マウスの位置への寄り(`zoomToCursor`)は残した。

## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "project",
  "ordering": "自動テストできる部品(設定の検証、点群の加工と確かめ、書き出しと読み込みの検証、段の流れ、点の選び方、判定の規則など)は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。余裕ができたら、手で確かめている部分の自動テストを広げる。",
  "scope": "poc",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "project",
      "text": "- ALWAYS 点群の見た目を依頼者に確かめてもらうときは、決まった視点の画像だけでなく、正解の変換で重ねた点群を3Dの窓で回して見られるようにする。 (learned 2026-12-08)\n\n- Methodology: custom\n\n- Ordering: 自動テストできる部品(設定の検証、点群の加工と確かめ、書き出しと読み込みの検証、段の流れ、点の選び方、判定の規則など)は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。余裕ができたら、手で確かめている部分の自動テストを広げる。"
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Keep the existing test suite green.",
      "This scope adds no extra new-test floor beyond the selected test strategy."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - 自動テストできる部品(設定の検証、点群の加工と確かめ、書き出しと読み込みの検証、段の流れ、点の選び方、判定の規則など)は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。余裕ができたら、手で確かめている部分の自動テストを広げる。",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:5f06da135b4a0908aeb074a48f6a2c886446e1046bcb2508b6147c8c7a45b349",
  "contract_sha256": "sha256:564bfd57e67f27e4ed94f449c741be638e6b74c7ad801d98f66e7b1ea2c89acf"
}
```
