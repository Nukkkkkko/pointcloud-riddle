# コード生成のまとめ:イテレーション2(段1が遊べる)

計画(`code-generation-plan.md`)の Step 1〜18 を、プロジェクトの決まり(Testing Posture、custom)の順で実行した。自動テストできる部品(設定、印、書き出し、読み込み、位置合わせ、段の流れ、選び方)は、テストを先に書いて失敗を確かめ、実装し、整えた。手で確かめる部分(`viewer.js` の描画、`main.js` と `index.html` の画面、`datagen/trials/it2_discs.py`、見た目)は、実装してから、依頼者が手で確かめる。依頼者が手元のブラウザで3回確かめ、そのたびに直した。最後の確かめ(2026-12-10)では「いい感じ」だった。

コードはワークスペースに置き、このフォルダには置いていない。変更は、`8729506`(計画を足したコミット)から `feature/it2s1-viewer-screen` までの43コミット。AI-DLC の記録と lock ファイルを除くと、23ファイルで挿入1,898行、削除632行。

各区切り(Step 2〜10、11〜16、17〜18)で、code-review、ponytail、test-review を別々のサブエージェントで行い、指摘を直した(直したときに決めたことは `memory.md`)。

## 何を作ったか

### データ生成(`datagen/`)

- **印の設定**:印を `[[marker]]` で1つずつ書く(名前、形、中心の座標、半径、型抜きの方角と奥行き、色、本物かダミーか、写るはずのスキャン)。段を `[[stage]]` で書く(基準、動かす、現れるスキャン、境の値、説明文)。`[viewer]` に中心の点の大きさ(あとから、配置と格子の値も足した)。トップレベルに `marker_min_points`。誤りは `marker[i].項目`、`stage[i].項目` を含む `ConfigError` で止まる。古い `[marker]`(接合部の自動配置の `radius_m`)は、`[[marker]]` への書き直しを案内して止まる。
- **型抜きで塗る**(`markers.py` を書き直した):接合部の自動配置(`place_markers`、`PALETTE`、候補探し)を消し、`paint_markers`(全スキャンで、円の内側・奥行きの内の点を塗って点数を数える)、`check_visibility`(写るはずのスキャンで最低点数以上、それ以外で0点でなければ、印の名前・スキャン名・点数を含む `MarkerPlacementError`)、`center_points`(塗られたスキャンごとに、中心をスキャナ座標に直した点)にした。`generate` は、塗る、確かめる、中心の点を求める、の順。
- **書き出し**:`manifest.json` に、`stages`、`center_point_scale`、スキャンごとの `centers`(座標の順。位置と色だけで、本物かダミーかは書かない)。正解ファイルに、印ごとの場所・形・色・本物かダミーか・スキャンごとの塗った点数・中心の点、段ごとの本物の印の名前(`real_markers`)。バイナリの形は変えていない。
- **既定の設定**:段1(Blue を基準、Green を動かす、Red が現れる、境の値20 mm)と、色の丸5つ(本物は赤・黄・白、ダミーは桃と黒)。
- **試しのスクリプト**(`datagen/trials/it2_discs.py`):段2・段3の場所を先に取り、そこから22 cm 以上離して、要件の条件を満たす色の丸の場所を選ぶ。結果を、`config.toml` に貼る TOML と、テストに貼る場所として出す。使い捨てで、自動テストはない。
- **テスト**:設定、印、書き出し、既定の設定の通し(写り方、印どうし34 cm 以上、段2・段3の場所から22 cm 以上、三角形の最小の角30°以上、偽の組み方すべてでずれ40 mm 以上、中心の点から塗った点まで5 cm 以内、manifest に本物かダミーかが出ない)。ずれの計算は、`tests/fixtures/align-case.json` の共通の正解(3つ)で、`helpers.py` の `mean_error_mm`(Kabsch)と `align.js` の両方を照合する。

### ビューア(`site/`)

- **読み込み**(`loader.js`):manifest の `stages`、`center_point_scale`、スキャンごとの `centers` を確かめて返す。戻り値は `{ scans, stages, centerPointScale }`(あとから `scanGapM`、`grid` も足した)。誤りは `stages[i].項目` や `scans[i].centers[j].項目` を含む `LoadError`。項目がない古い manifest は、データを作り直す案内つきで止める。
- **位置合わせ**(`session.js`):`AlignSession` が境の値(`thresholdMm`)を持ち、ずれが超えたらスキャンを動かさず、選んだ組を全部消し、`{ ok: true, applied: false, rejected: true, errorMm }` を返す(ちょうど境の値ならつながる)。行ごとの「戻す」(`reset(name)`)、`isComplete`、`stuckMessage`、`getConnection`、`selectBase`/`selectMoving`(`select` の1つにした)、2つの断る分かれ道は消した。
- **段の流れ**(`stages.js`、新):`StageFlow`(表示するスキャン、次に選ぶ点の案内、結果の文言、クリア後は点を選ばない、全部戻すで段1の最初に戻る)と、状態の行を作る `statusText`。Three.js と DOM に依存しない。
- **選び方**(`pick.js`、新):`choosePick(ray, pointHits, centers, { pxWorld, minWidthM })`。押した所でいちばん手前の点(幅は、その点の奥行きでの画面上の px。描かれている点の半径より狭くしない)の元の RGB が、そのスキャンの中心の点のどれかの色と同じなら、その中心の点。ベース色なら当たらない(null)。(最初は、奥行きの幅で隠れを決める形だったが、依頼者の手での確かめで作り直した。下の「依頼者の手での確かめを受けた直し」。)
- **描画**(`viewer.js`):スキャンごとに中心の点の `THREE.Points` を同じグループに足し、大きさは点サイズ × `centerPointScale`(スライダーに合わせる)。`pickPoint` は、スキャンの点にレイを当てて(元の RGB を添えて)`choosePick` で選ぶ。`makePoints` に、`Points` を作る処理をまとめた。
- **画面**(`main.js`、`index.html`、`style.css`):基準と動かすの選択欄、行ごとの「戻す」、行の状態の文言、結果の行、行き詰まりの帯を消した。欄の上の説明は段の `hint`。「表示」の欄は、全スキャンの行を作り、`flow.visibleScans()` にないものを隠す(Aの行は、つながると現れ、全部戻すと隠れる)。状態の行は `statusText`。クリア後のタップは何も出さない。CSS に `[hidden] { display: none !important }` を足した。

## 変えたファイル

「データ生成」と「ビューア」の2つの表に分ける。ファイルごとの行数は `git diff` で見られる。

| 場所 | 内容 |
|---|---|
| `datagen/config.toml` | `marker_min_points`、`[viewer]`、`[[stage]]`(段1)、`[[marker]]` 5つ |
| `datagen/src/pcgen/config.py` | `MarkerSpec`、`StageSpec`、`Config.stages`/`markers`/`marker_min_points`/`center_point_scale`。`marker_radius_m` を消した。検証と、古い `[marker]` の案内 |
| `datagen/src/pcgen/markers.py` | 書き直し(`paint_markers`、`check_visibility`、`center_points`)。接合部の自動配置を消した |
| `datagen/src/pcgen/export.py` | `write_scans` に設定と中心の点を渡し、`stages`、`center_point_scale`、`centers` を書く。`write_ground_truth` を印と段の形にした |
| `datagen/src/pcgen/cli.py` | `generate` の順(塗る、確かめる、中心の点)と戻り値、`report` に印ごとの点数 |
| `datagen/trials/it2_discs.py`(新) | 色の丸の場所を選ぶ試しのスクリプト |
| `datagen/tests/test_mesh_config.py` | 印・段・`[viewer]` の設定のテスト |
| `datagen/tests/test_markers_export.py` | 印、書き出し、既定の設定の通し、ずれの計算の照合。古い接合部のテストを消した |
| `datagen/tests/helpers.py` | `mean_error_mm`(Kabsch) |
| `tests/fixtures/align-case.json`(新) | ずれの共通の正解3つ |
| `site/js/loader.js` | 段、中心の点、大きさの読み込みと確かめ |
| `site/js/session.js` | 境の値の判定、使わなくなった処理を消した |
| `site/js/stages.js`(新) | `StageFlow`、`statusText` |
| `site/js/pick.js`(新) | `choosePick` |
| `site/js/viewer.js` | 中心の点の描画と選び方、`makePoints` |
| `site/js/main.js`、`site/index.html`、`site/css/style.css` | 画面を `StageFlow` につなぎ、選択欄などを消した |
| `tests/viewer/loader.test.js`、`session.test.js`、`align.test.js` | 読み込み、境の値、共通の正解 |
| `tests/viewer/stages.test.js`(新)、`pick.test.js`(新) | 段の流れ、選び方 |

## 要件ごとの実装とテストの場所

`traceability.json` と同じ内容。親の要件(FR1、FR2、FR3、FR4、FR5、FR15、FR6、FR7、FR9、FR12)は、子の行で追う(親と子は同じ実装とテストに対応させてある)。pytest は `datagen/tests/` の下、node は `tests/viewer/` の下。

| 要件 | 実装 | テスト |
|---|---|---|
| FR1.1、FR1.2 | `config.py` | `test_mesh_config.py`:`test_markers_stages_and_viewer_values_are_parsed_with_defaults`、`test_invalid_marker_item_names_the_marker_and_the_field`、`test_missing_marker_item_is_rejected_with_its_name`、`test_marker_color_that_clashes_…` |
| FR1.3 | `config.py`(形と項目を名前つきで足せる作り) | 自動テストなし |
| FR1.4 | `config.py`、`markers.py`(自動配置を消した) | `test_duplicate_marker_names_and_old_marker_table_are_rejected` |
| FR2.1、FR2.2 | `markers.py` の `paint_markers` | `test_markers_export.py`:`test_paint_markers_paints_only_inside_the_circle_and_counts_every_scan`、`…_skips_points_outside_the_depth_range`、`…_paints_scans_outside_visible_in_too`、`…_stops_when_two_markers_paint_the_same_point` |
| FR3.1〜FR3.3 | `config.toml`の色の丸 | `test_real_discs_show_in_both_scans_and_dummies_in_one_and_none_in_the_third` |
| FR3.4 | `markers.py` の `check_visibility` | `test_check_visibility_accepts_the_expected_scans_and_names_the_mismatch`、`test_generate_and_cli_stop_when_a_marker_shows_differently_from_visible_in` |
| FR3.5 | `config.toml`、`it2_discs.py` | `test_discs_are_at_least_34_cm_apart_and_22_cm_from_the_spots_of_stage_2_and_3`、`test_the_three_real_discs_make_a_triangle_with_no_small_angle`、`test_no_three_center_points_of_a_scan_are_close_to_a_line`、`test_every_wrong_way_of_pairing_…`。場所選びのスクリプトは手で走らせた |
| FR4.1 | `markers.py` の `center_points` | `test_center_points_are_in_scanner_coordinates_and_only_for_scans_that_got_paint`、`test_center_points_are_the_marker_centers_in_scanner_coordinates_and_within_5_cm_of_the_painted_points` |
| FR4.2 | `export.py`、`loader.js` | `test_manifest_has_stages_point_scale_and_centers_in_coordinate_order_…`、`loader.test.js` の段・中心の点・古い manifest の例 |
| FR4.3、NFR2 | `export.py` | `test_manifest_gives_every_painted_disc_a_center_point_and_never_says_which_is_real` |
| FR5、FR5.1 | `export.py` の `write_ground_truth` | `test_ground_truth_has_markers_with_painted_counts_and_the_real_pairs_of_each_stage` |
| FR15、FR15.1、FR15.2 | `config.py`、`export.py` | `test_manifest_has_the_stage_and_point_scale_of_the_config`、`test_default_config_values_match_the_requirements`、`test_config_needs_at_least_one_stage_and_positive_viewer_values` |
| FR15.3 | `config.py`、`loader.js` | `test_invalid_stage_item_names_the_stage_and_the_field`、`loader.test.js` の段の誤りの例 |
| FR6、FR6.1 | `stages.js`(`visibleScans`、`statusText`)、`main.js` | `stages.test.js`:最初はTとSだけ、reveal が空の段、状態の行の数。画面は手で確かめる |
| FR7、FR7.1 | `stages.js`、`main.js`、`index.html` | `stages.test.js`:基準と動かすは段の設定に従う、案内は段の hint、hint の `{base}`・`{moving}` はスキャン名に入れ替わる。`test_mesh_config.py`:知らない置き換えの名前は `ConfigError`。画面は手で確かめる |
| FR7.2 | `main.js`(行ごとの「戻す」を消した) | **手での確かめが残っている**(ビルドとテストで依頼者が確かめる)。自動テストはなく、画面は動かしていない。`traceability.json` では `Deferred` |
| FR8 | `viewer.js` | **手での確かめが残っている**(ビルドとテストで依頼者が確かめる)。自動テストはなく、描画は動かしていない。`traceability.json` では `Deferred` |
| FR9、FR9.1、FR9.2 | `pick.js`、`viewer.js`(当たりは「押した所でいちばん手前の点が印の色なら、その印の中心の点」に変えた。下の「依頼者の手での確かめを受けた直し」) | `pick.test.js` 10件(印の色の点が手前・ベース色が手前で null・隠れた印で null・いちばん手前で決める・中心の点を直接押す・奥行きでの幅・色の一致・カメラの後ろ・斜めのレイ・幅の下限)。実際のクリックは手で確かめる。中心の点が塗った点から5 cm 以内にあることは、`test_center_points_are_the_marker_centers_…_within_5_cm_…` |
| FR10 | `stages.js`、`session.js`(色を見ずに、ずれだけで判定) | 自動テストなし(下の「計画から変えたこと」)。実際の `site/data` を `loadScans` と `StageFlow` に通して確かめた(下)。**画面での確かめが残っている**(ビルドとテストで依頼者が確かめる)。`traceability.json` では `Deferred` |
| FR11 | `session.js` | `session.test.js`:境の値ちょうどならつながる、超えたら動かさず組を消す。`stages.test.js`:境の値は段の設定から受け取る |
| FR12、FR12.1、FR12.2 | `stages.js`、`main.js` | `stages.test.js`:つながったときの文言と S の重なり、A が表示に入る、クリア後の案内と押しても選ばれない。Aの行は手で確かめる |
| FR13 | `session.js`、`stages.js` | `session.test.js`:超えたら動かさず組を消す。`stages.test.js`:失敗の文言と選び直し |
| FR14 | `stages.js`、`session.js`、`main.js` | `stages.test.js`:全部戻すと段1の最初に戻る。`session.test.js`:全部戻す。画面の行と状態の行は手で確かめる |
| NFR1 | `config.toml`、`config.py`、`loader.js` | `test_default_config_values_match_the_requirements`、`test_default_config_file_writes_marker_min_points_at_the_top_level`、`test_manifest_has_the_stage_and_point_scale_of_the_config` |
| NFR3 | `cli.py`、`export.py` | `test_same_config_gives_identical_bytes_and_logs_the_counts` |
| NFR4 | `config.toml` | `test_every_wrong_way_of_pairing_is_far_over_the_threshold_and_the_real_pairing_is_exact`(一直線で断られる組み方が0通りも確かめる)、`test_no_three_center_points_of_a_scan_are_close_to_a_line` |
| NFR5 | `config.toml` | `test_the_three_real_discs_make_a_triangle_with_no_small_angle` |
| NFR6 | `stages.js`、`pick.js`、`session.js` | `stages.test.js`、`pick.test.js`、`session.test.js` |
| NFR7 | 全部 | 下の「テストの件数」 |
| NFR8 | `viewer.js`、`main.js` | **手での確かめが残っている**(ビルドとテストで依頼者が確かめる)。自動テストはなく、タッチ操作は動かしていない。`traceability.json` では `Deferred` |
| NFR9 | まだない | ビルドとテストの段階で、画像と3Dの窓を作る(`traceability.json` では `Deferred`) |

## 計画から変えたこと

`memory.md` の Interpretations、Deviations、Tradeoffs に、そのときの理由を残してある。

- **ずれの共通の正解**:計画は「回転なしで1点だけずらす」だったが、最小二乗で回転も動くので手計算できない。正三角形を1.5倍に広げた対応(50 mm)、ぴったり重なる回転つきの対応(0 mm)、頂点1つだけを90 mm ずらした対応(30・30・60 mm で平均40 mm。平均、2乗平均、最大が区別できる)の3つにした。
- **設定の項目を1つ足した(あとで消した)**:計画の Assumptions は4つ(`stage.hint`、`marker_min_points`、`scans[].centers`、`marker.name`)。このほかに、点を選ぶときの奥行きの幅を、`[viewer] pick_depth_band_m`(既定 0.05)に足した。依頼者の手での確かめで当たりの決め方を作り直し、奥行きの幅を使わなくなったので、設定、manifest、loader から消した。
- **印の重なりの確かめを足した**:1つの点を2つの印が塗ろうとしたら `MarkerPlacementError` で止める。印の色が、ほかの印やスキャナのベース色と同じなら `ConfigError`。`visible_in` の名前の重複も `ConfigError`。
- **`marker_min_points` の置き場所**:最初は `[scan]` の後ろに書かれていて、`scan.marker_min_points` として読まれ、効いていなかった(既定値の12と同じで、テストが通っていた)。見出しより前に移し、置き場所を確かめるテストを足した。
- **持ち方と引数の形**:`paint_markers` は印の名前→スキャン名→点数、`center_points` は印の名前→スキャン名→位置(スキャナ座標)を返す(設定の順ではなく名前の辞書)。manifest は書き出しのときに座標の順に並べ直す。`write_scans`、`write_ground_truth` は、設定と中心の点を渡す形にした。
- **場所選びの絞り込み**:計画にない絞り込みを足した(塗る点は20点以上、塗った点が型抜きの向きに正対した面の上、中心の高さは0.25〜2.0 m)。足す前は、黒が地面際に出たり、黄が段の上の面にあって横に伸びた帯になったりした。値はスクリプトの定数で、`config.toml` には書かない。
- **段2・段3の場所**:今のスキャンで数え直すと、星1、スート9、ダミーのスート10になり、試作の数(8と7)と違った。数え直した20か所の全部から22 cm 以上離す形で、`RESERVED_SPOTS` に書いた。
- **既定の設定のテストを、計画にない所も直した**:再現性のテスト(印の行が最後に出る)と、揺らしのテスト(刻みを粗くすると印の点が足りず止まるので、印を置かない設定で呼ぶ)。
- **黒のダミーの色**:(30,30,30) では背景(13,17,23)とほぼ同じ暗さで、点の抜けた穴に見えるため、依頼者の判断で (80,80,80) の濃い灰色にした。名前は `black` のまま。場所と点数は変わらなかった。
- **「違う色の組も選べる」のテスト(FR10)は作らなかった**:`StageFlow` と `AlignSession` は色を入力に持たず、位置だけで判定するので、色の違いを渡す口がなく、ほかのテストと同じ確かめになる。色の取り違えが「つながらない」ことは、データ生成の NFR4 のテストで確かめている。代わりに、実際の `site/data` を `loadScans` と `StageFlow` に通して確かめた(使い捨ての `node -e`):正しい色の組はずれ0.0 mm でつながり、色を1つずつ取り違えた組は164.5 mm、ダミー(桃と黒)入りは326.7 mm でつながらなかった。(この数は、桃の場所を選び直す前のもの。選び直したあとは、下の「段階レビューの指摘の直し」。)
- **状態の行を純粋な関数にした**:FR6.1 の状態の行(表示しているスキャンの数と点数)は、計画では Step 18 の画面の中だったが、`statusText` に切り出して確かめた。「表示しているスキャン」は、段の流れで現れているスキャンのこと(表示の欄のチェックを外した分は数えない)とした。
- **`StageFlow` の形**:段1(`stages[0]`)だけを遊ぶ。`cleared` を持たず、動かすスキャンがつながったか(`session.isConnected`)から求める。クリア後の `pick` は `{ ok: false }` を返し、画面は何も出さない。
- **`choosePick`**:「いちばん手前」は、点の当たりと中心の点の当たりの両方の中の最小の奥行き(中心の点だけが当たったときも選べる)。
- **使わなくなった処理を消した**:`session.js` の2つの拒否の分かれ道(画面から届かない)、`main.js` の `nextPickText` など。`selectBase`/`selectMoving` は `select(base, moving)` の1つにした。
- **CSS**:`.scan-list li` に `display: flex` があって `hidden` の行が隠れなかったので、`[hidden]` の規則を足した。反射強度の凡例(`.legend`)も同じ理由で隠れていなかった見込みで、これで隠れる(ブラウザでは確かめていない)。
- **中心の点が0個のスキャン**(Red)は、空の `Points` を持つ(ブラウザで動かして確かめていない)。

## 仮の値の一覧と、その置き場所

どれも、コードに埋め込まず、設定ファイルの値にした(プロジェクトの決まり、NFR1)。

| 値 | 置き場所 |
|---|---|
| 印5つの中心(共通の座標)、半径0.05 m、型抜きの方角(本物は180°、桃と黒は157.5°)、奥行き0.12 m | `datagen/config.toml` の `[[marker]]` |
| 印の色(赤 230,25,75、黄 255,225,25、白 255,255,255、桃 255,150,210、黒 80,80,80) | `datagen/config.toml` の `[[marker]]` の `color` |
| 本物かダミーか、写るはずのスキャン | `datagen/config.toml` の `[[marker]]` の `dummy`、`visible_in` |
| 印が「写る」とみなす最低点数 12 | `datagen/config.toml` のトップレベルの `marker_min_points` |
| 段1の基準 Blue、動かす Green、現れる Red、境の値20 mm | `datagen/config.toml` の `[[stage]]` |
| 段1の説明文 | `datagen/config.toml` の `[[stage]]` の `hint`(仮の文)。スキャン名は `{base}`・`{moving}` で、`StageFlow.hint()` が段の設定の名前に入れ替える |
| 中心の点の大きさ(点の2倍) | `datagen/config.toml` の `[viewer]`。manifest を通してビューアに渡す |
| 場所選びの定数(印どうしの間34 cm、段2・段3の場所からの距離22 cm、中心から塗った点まで5 cm、三角形の最小の角30°、偽の組のずれ40 mm、塗る点20点、正対0.6、高さ0.25〜2.0 m) | `datagen/trials/it2_discs.py` の定数(使い捨ての試しの選び方。要件の値は既定の設定のテストが確かめる) |
| どの3つの中心の点を選んでも、三角形の最小の角が15°以上(ビューアの一直線の境10°に余裕を足した値) | `it2_discs.py` の引数 `--min-pick-angle` と、テストの定数 `MIN_PICK_ANGLE_DEG`(場所を選ぶときの条件で、設定の値にはしていない) |
| 段2・段3の場所(20か所) | `datagen/tests/test_markers_export.py` の `RESERVED_SPOTS`(`it2_discs.py` の出力) |

点を選ぶ当たり判定の画面上の幅(マウス6 px、ペン8 px、指14 px)と、面からの奥行きの幅(5 cm)は、設定 `[viewer]` の `pick_*` にある(下の「依頼者の手での確かめを受けた直し」。ペンと指は実機で確かめていない仮の値)。

## 依頼者の手での確かめを受けた直し

依頼者が手元のブラウザで動かし、遊べなくなる問題を3つ見つけた(つなぐ前のTとSが遠く離れて出る。背景が真っ黒で自分がどこを見ているか分からず、動かすうちに近づけなくなる。クリックが近くのベース色の点に吸われる)。直し方は依頼者が決め、3本のブランチ(`feature/it2s1-viewer-ux-hit`、`-layout`、`feature/it2s1-viewer-ux`)に重ねてコミットした。どの先頭でも、検査と整形、pytest、node のテストがすべて通る。

そのあと、依頼者がもう一度手で確かめ、「色のついている印を押しているつもりなのに全く反応しない」「ダブルクリックで寄らない。マウスの位置に向かって寄る方が直感的」と分かった。それ以外は「おおむねいい感じ」だった。当たりの決め方を作り直し、ダブルクリックの動きをやめて、3つのレビュー(code-review、ponytail、test-review)の指摘もあわせて直した。計画の「要件(`requirements.md`)から変わった点」に、要件から変わった4つを残した。

- **当たり(不具合の原因と直し方)**:原因は2つあった。(1) 中心の点は、塗った点の平均なので、塗る深さ(0.12 m)の分だけ、見えている面より数 cm 奥に入る。いちばん手前の点から `pick_depth_band_m`(5 cm)より奥の中心の点は「隠れた」とみなして外す作りだったので、印の点を押しても中心の点が外れて null になった。(2) 普通の点の当たりの幅を「px × カメラから回転の中心までの距離」で決めていて、回転の中心が面より奥にあると幅が広すぎ、手前の枝や葉の点まで「いちばん手前の面」に数えていた。実際の `site/data` で再現した(印の点を狙うレイのうち、Blue は1割、Green は4〜6割で null)。直す前の作りは、外れたときに近くの普通の点を選んだので、「ベース色の点に吸われる」も同じ原因だった。
  直し方は、`choosePick(ray, pointHits, centers, { pxWorld, minWidthM })` を、押した所でいちばん手前の点(幅は、その点の奥行きでの画面上の px。回転の中心には頼らない)の元の RGB が、そのスキャンの中心の点のどれかの色と同じなら、その中心の点を選ぶ、に作り直した(純粋な関数。テストを先に書いた)。ベース色がいちばん手前なら null、手前に別の点があって奥に印があるなら null(隠れ)、中心の点そのものを押しても当たる(手前に別の色の点が先に当たればそちらを優先)。`centers[].radius_m` と `pick_depth_band_m` は、使わなくなったので、manifest、loader、設定、テストから消した。
  幅は、`PICK_RADIUS_PX`(マウス2、ペン4、指8)と、描かれている点の半径(点サイズの半分 × tan(視野角/2))の広い方にした。依頼どおりの10 pxでは、離れるほど幅が世界で広がり、印の縁にあるベース色の点が手前に混ざって、見えている印を外した(下の割合)。
- **直したあとの、印ごとの選べる割合**:実際の `site/data` を `loadScans` から読み、各印の塗られた点(その印の色の点)を狙うレイを作り、`viewer.js` と同じ考え方で点の当たりを作って `choosePick` に渡した(使い捨ての `node -e`)。カメラは、狙う点から、スキャナの向きへ 0.7 m、1.5 m、3 m 離した(マウス2 px、点の半径 4.7 mm)。
  - 塗られた点を1つずつ狙って、その印の中心が選ばれた割合:0.7 m で 484/492(98%)、1.5 m で 484/492(98%)、3 m で 473/492(96%)。別の印を選んだことは0回。
  - 印ごと(0.7 m と 1.5 m は同じ。3 m は括弧):Green の黒 63/65、黄 26/27(3 m は 23/27)、赤 31/31(28/31)、白 21/22。Blue の桃 21/21(20/21)、白 100/102(98/102)、赤 113/113(112/113)、黄 109/111(108/111)。
  - 外れた点(0.7 m で 8 点)は、印の縁で、すぐ手前の別の色の点が先に当たったもの。遠く(3 m)ほど、印が小さく見えて、縁の点が増える。
  - ベース色の点(印の中心から 8 cm 以上離れた 6377 点)を狙うと、3つの距離とも 6377/6377 が null で、印を選んでしまったことは0回。
  - 依頼どおりの 10 px の幅では、同じ確かめで 147/150、112/151、69/152(0.7 m、1.5 m、3 m)にとどまった(離れるほど幅が世界で広がり、縁のベース色の点が手前に混ざる)。2 px にした理由。
- **当たりを甘くした(3回目の手での確かめ)**:依頼者が「段差にかぶっている所や、点群がまばらな所がまだ少し押しづらい」と言ったので、`choosePick(ray, pointHits, centers, { pxWorld, minWidthM, frontBandM })` を2つの幅で決める形にした。面は、押した所を覆う点(レイから描かれた点の半径まで)のうちいちばん手前、覆う点がなければレイにいちばん近い点の奥行き。当たりの幅(px)の中で、面から `frontBandM` までに印の色の点があれば、レイにいちばん近いものの色の中心の点。値は設定 `[viewer]` の `pick_band_m`(0.05)、`pick_px_mouse`(6)、`pick_px_pen`(8)、`pick_px_touch`(14)で、manifest の `pick` を通す。
  - 実際の `site/data` で、上と同じ形の使い捨てのスクリプトで比べた(視野角50°、画面の高さ 800 px、点サイズ 0.02。カメラは狙う点からスキャナの向きへ離した)。印の点を真上から狙うと、直す前(2 px、面は手前の点だけ)の 97〜99% から、マウスで 99〜100%。狙いを 1 cm ずらしたとき(まばらな所や縁を押したときの代わり)は、1.5 m で Blue 69%→99%、Green 60%→90%、3 m で Blue 90%→99%、Green 78%→95%。0.7 m では 1 cm のずれは 6 px の外なので、マウスではほぼ変わらず(指では 94〜99%)。別の印を選んだことは0回。
  - 試しに「当たりの幅を広げ、面はいちばん手前の点」の形にすると、Green の 3 m で 46〜76% に下がった(幅の中に入った手前の葉が面になり、印を隠す)。覆う点で面を決める形にした理由。
  - 甘くした分、印のすぐ外(当たりの幅の中に印の点がある所)のベース色の点を押しても、印が選ばれる(マウスで、ベース色の点の0〜2%。どれも印の縁のそば)。
  - 3つのレビュー(code-review、ponytail、test-review)を受けて直した。code-review:点は四角で描かれるのに、押した所を覆うかを半辺の円で判定していたので、四角の角で覆う手前の点を見落とし、隠れた印を選べた。`viewer.js` が渡す `minWidthM` を、四角の外接円の半径(半辺 × √2)にした。実データでは、印の点を狙って選べる割合が Green で 99%→97%(手前の点が角で覆う所)、0.7 m で 1 cm ずらしたときは 57〜75%→77〜90%。別の印を選んだことは0回。`config.toml` の `pick_band_m` の説明を実装に合わせた。test-review:近い点で面を決めること、幅の外の点は面を決めないこと、覆う境目、`pick.px.pen` の誤りを確かめるテストを足した。`pick: null` の manifest が TypeError になっていたのを、ほかの誤りと同じエラーにした。ponytail:重なったテストの行を消し、loader の戻り値を短くした。
- **設計のレビュー(2回目、READY)で残した小さな点**:
  - 当たりは、次に選ぶスキャンの点にだけレイを当てる(`viewer.pickPoint(name, …)`)。別のスキャンの点は印を隠さない。横に並べたSがTの印の手前に来ても、Tの印が選べる。段1では、次に選ぶスキャンが決まっているので、この形にしている。
  - 当たり・格子・横のあきの仮の値は、`config.toml` と `config.py` の既定値の両方にある。設定から項目を消すと、何も言わずに既定値が使われる。
  - データを作る側の一直線の物差し(`MIN_PICK_ANGLE_DEG = 15`、テスト)と、ビューアの `MIN_TRIANGLE_ANGLE_DEG = 10`(`session.js`)は、コメントでしかつながっていない。ビューアの値を15°より大きくしても、テストは落ちない。
  - この3つは、`docs/progress.md` の「作り込みで直すこと」に書いた。反射強度でだけ見える印(段2)は、いまの当たりでは選べないことも、イテレーション3のタスクに書いた。
- **最初の配置**:`layout.js`(新)の `scanBounds`、`placeScans`、`placementOf`、`displayTransform`(どれも純粋な関数。テストを先に書いた)。TとSは外形(箱)の横の端と端が `scan_gap_m` あいて並び、底が床にそろう。Aは、Tの外形の中心に重ねる。`placementOf` は、つなぎ先を1段しかたどらない(段1の形。つなぎ先がさらにつながる段ができたら、根までたどる)。表示の変換は「置き場所 × 位置合わせの変換」で、つないだSはTの置き場所に置かれる。位置合わせの計算と、選んだ点の座標はスキャナ座標のまま(`viewer.js` が、当たった点から置き場所を引いて返す)。実際の `site/data` で、つないだあとのSの印の位置がTの印と一致することを `node -e` で確かめた。
- **迷子の対策**:「見る」(行ごと)と「全体を見る」で、`viewer.focus(names)` が視点を戻す(全体は、表示の欄のチェックが付いているスキャンだけ。全部外れていれば何もしない)。寄りは `OrbitControls` の `zoomToCursor`(ホイールがマウスの位置に向かう)。足元(y = 0)に `GridHelper`。背景の色は変えていない。
- **ダブルクリックをやめた(依頼者の決定)**:いったん、ダブルクリック・ダブルタップした所を回転の中心にし、`taps.js` の `TapFilter` でシングルタップと分けていたが、やめた。消したもの:`taps.js`、`taps.test.js`(5件)、`viewer.js` の `TapFilter` の使い方と `#setPivot` と `#aim` の分け方、待ち時間の定数(`DOUBLE_TAP_MS`、`DOUBLE_TAP_MAX_MOVE_PX`)、`index.html` の「ダブルクリックした所が…」の説明(ホイールの説明に替えた)。シングルタップはすぐに `onTap` を呼ぶ(前の形)。これで、レビューの「待つ間に視点が動くと選ぶ場所がずれる」「待ち時間がコードにある」もなくなった。`zoomToCursor` は残した。
- **設定の値**(`datagen/config.toml` の `[viewer]`。manifest を通して渡す。どれも仮の値で、設定ファイルだけで差し替えられる):

| 値 | 既定 | manifest | loader の戻り値 |
|---|---|---|---|
| `scan_gap_m`:TとSの外形の横のあき(m) | 0.5 | `scan_gap_m` | `scanGapM` |
| `grid_size_m`:格子の一辺(m) | 6.0 | `grid.size_m` | `grid.sizeM` |
| `grid_step_m`:格子の刻み(m。一辺以下) | 0.5 | `grid.step_m` | `grid.stepM` |
| `grid_color`:格子の色(RGB) | [48, 54, 61](背景より少し明るい暗い色) | `grid.color` | `grid.color` |

  当たり判定の画面上の幅は、はじめ `viewer.js` の先頭の定数にしたが、当たりを甘くしたときに、手で確かめて決める仮の値なので、面からの奥行きの幅とあわせて設定の値(`pick_*`)にした。タップとみなす移動量(8 px)は `viewer.js` の定数のまま。格子の色・大きさ・刻みは、色や大きさの仮の値なので、決まりどおり設定の値にした。
- **レビューの指摘の直し**:
  - code-review:「全体を見る」は、表示の欄のチェックを外したスキャンを含めない。`placementOf` は1段しかたどらないことをコメントに書いた(段1だけで足りる)。古いコメント(`viewer.js` の `setScans` と `entries`、`stages.js` の `pick`、`session.js`)を、置き場所を入れたあとの座標の説明に直した。計画の「外形の中心が `scan_gap_m` あいて並ぶ」を、実装(外形の端と端のあき)と `config.toml` のコメントに合わせた。計画に、要件から変わった4つを書いた。
  - ponytail:一直線のテストの二重(`narrow` と `VIEWER_LINE_ANGLE_DEG`)を消した(「どの3つの中心の点も一直線に近くない」のテストが確かめている)。`layout.test.js` のあきの2つのテストを1つにまとめ、重なっていた変換の確かめを消した。通しのテストの manifest の確かめから、`scan_gap_m` と格子の重なり(設定と書き出しの例が確かめている)を消した。`it2_discs.py` の `--keep-real` を消した。`pick.test.js` の使っていない `distanceToRay` は、作り直しでなくなった。`test_mesh_config.py` で、格子のテストに入り込んでいた「viewer がテーブルでない」「marker_min_points」の確かめを、元のテスト(`test_config_needs_at_least_one_stage_and_positive_viewer_values`)に戻した。
  - test-review:`helpers.py` の `min_triangle_angle_deg` を、知っている値(直角二等辺三角形で45°、正三角形で60°、ほぼ一直線で1°未満)で確かめるテストを足した。loader の格子の刻みが一辺ちょうど(`step_m == size_m`)を受け入れることを確かめるテストを足した(ビューアは、もともと一辺より大きいときだけ断っていて、Python 側の「等しいのはよい」と同じ)。段の説明文の `{}` と `{ base }` は、設定で断ると決め、1行ずつのテストにした(ビューアが入れ替えるのは `{base}`、`{moving}` だけ)。
- **変えたファイル**:`datagen/config.toml`、`datagen/src/pcgen/config.py`(`scan_gap_m`、`grid_*`、`_parse_color` に項目名を渡せるようにした。`pick_depth_band_m` を消した)、`export.py`(`scan_gap_m`、`grid`。`pick_depth_band_m` を消した)、`site/js/pick.js`(作り直し)、`layout.js`(新)、`loader.js`、`viewer.js`、`main.js`、`site/index.html`、`tests/viewer/pick.test.js`(作り直し)、`layout.test.js`(新)、`loader.test.js`、`datagen/tests/test_mesh_config.py`、`test_markers_export.py`、`datagen/trials/it2_discs.py`。`style.css` は変えていない。`#24` で足した `pick_depth_band_m` は、ここで消した。
- **テスト**:node は 47 件から 57 件、当たりを甘くして 61 件(`pick` 6→10→14、`layout` 5 を新しく、`loader` は 12→13)。pytest は 161 件から 165 件(格子の確かめ1、一直線の物差し1、説明文の断り2を足し、重なった確かめを整理した)。
- **決めたこと**:`memory.md` の Interpretations に残した。

## 手で確かめる項目

この環境にはブラウザがなく、画面は依頼者が手元のブラウザで確かめた(データは `uv run --project datagen pcgen --config datagen/config.toml --out site/data` で作り直す)。すぐ下の3つは、依頼者が確かめ、最後に「いい感じ」とした(2026-12-10)。その下の一覧は、依頼者が遊んで見たが、項目ごとに確かめた記録はないので、ビルドとテストの段階で見る一覧として残す。スマホの実機(NFR8)と、3Dの窓(NFR9)は、まだ。

- 最初に、TとSが少し間をあけて横に並んで見え、足元に薄い格子が見える。つなぐ前のTの印を押すのに、遠くまで動かなくてよい。3組を選んでつなぐと、SがTに重なり、Aが出る。「全部戻す」でSが元の横の位置に戻る。
- 「見る」(各行)と「全体を見る」が、どこからでも視点を戻す。表示のチェックを外したスキャンは「全体を見る」に含まれず、全部外すと何も起きない。マウスのホイールが、マウスの位置に向かって寄る(近づけなくならない)。ダブルクリックでは何も起きない。
- 色のついた印を押すと、その印の中心の点が選ばれる(遠くからでも、近くからでも、斜めからでも。見えている色のついた点の上を押したとき)。ベース色の点(印の外)を押しても選ばれず、「色のついた印に当たりませんでした」と出る。手前の枝や葉に隠れた印は選べない。反射強度の表示にしていても、同じ印が選べる。印の縁を押したときに外れることがないか。シングルタップがすぐに通る。スマホ表示(開発者ツール)のタッチは、幅を14 pxにしたので、押しやすいか確かめる(ペンと指の幅は仮の値)。

- 手元のビューアで画面が出る。最初はTとSだけが表示され、「表示」の欄もTとSの行だけで、状態の行が「2 つのスキャン、合計 N 点」になる(FR6、FR6.1)。
- 位置合わせの欄の上に、段の説明が出る。基準と動かすの選択欄と、行ごとの「戻す」がない(FR7、FR7.1、FR7.2)。
- 中心の点が、ほかの点より大きく描かれ、点サイズのスライダーに合わせて変わる(FR8)。中心の点の見え方(縁取りなど)を依頼者が見て決める(要件の未決事項)。
- 中心の点が選べる。手前の面に隠れた中心の点には当たらない。中心の点が0個のスキャン(Red)で描画がエラーにならない(FR9)。
- 色が違う印どうしを組にして選べ、ずれだけで判定される(FR10)。
- 3組を選ぶと、つながって「つながりました(ずれ X.X mm)。」と出て、Aが、Tの置き場所に重なって現れ、「表示」の欄にAの行が出て、状態の行が3つ分になる。そのあと押しても点は選ばれない(FR12、FR12.1、FR12.2)。
- ダミー入りの組では「つながりませんでした(ずれ XX.X mm)。点を選び直してください。」と出て、Sは動かず、1組目から選び直せる(FR13)。
- 「全部戻す」で、Sが戻り、Aと行が隠れ、状態の行が2つ分に戻る。Aのチェックを外したまま戻しても、次にクリアしたとき、Aが見える(FR14)。
- 反射強度の凡例が、`hidden` で隠れる(CSS の直しによる見込み)。
- 開発者ツールのスマホ表示とタッチ操作で、中心の点が選べる(NFR8)。
- 画像と、正解の変換で重ねた点群を回して見られる3Dの窓(NFR9)。仮に決めたこと(色、大きさ、中心の点の見え方、境の値20 mm、説明文)を一緒に伝える。黒のダミー (80,80,80) が、背景や点の抜けた穴に紛れず、印として読めるかを見る。これはビルドとテストの段階で作る。
- GitHub Actions:#15 は build が通った。#16〜#25 は、土台が feature ブランチなので Actions が走っていない。develop に向けて出した時点で確かめる。

## プルリクエスト

#15〜#25 は、前のブランチを土台に重ねて出してある(#15 だけ土台が `develop`)。行数は GitHub の表示で、AI-DLC の記録を含む。旧版の #11〜#14 は閉じている。

| # | 題(段1の番号) | 中身 | 行数 |
|---|---|---|---|
| #15 | (1/4) | コード計画と、古い接合部の自動配置(`markers.py`)と `marker_radius_m` を消す。古い `[marker]` は案内つきで止める | +819 −292 |
| #16 | (2/4) | `[[marker]]`、`[[stage]]`、`[viewer]`、`marker_min_points` の設定と検証。既定の設定に段1 | +330 −19 |
| #17 | (3/4) | 型抜きで塗る、写り方を確かめる、中心の点を求める。`generate` の順 | +258 −12 |
| #18 | (4/4) | manifest に段・中心の点、正解ファイルに印と本物の組。ずれの共通の正解(`align-case.json`)と `mean_error_mm` | +224 −14 |
| #19 | (5) | 色の丸の場所を選ぶ試しのスクリプト(`it2_discs.py`) | +269 −1 |
| #20 | (6) | 既定の設定に色の丸5つ。既定の設定の通しのテスト | +239 −21 |
| #21 | (7) | ビューアで manifest の段と中心の点を読む(`loader.js`) | +183 −33 |
| #22 | (8) | 境の値の判定(`session.js`)と段の流れ(`stages.js`)。使わなくなったメソッドを消す | +273 −118 |
| #23 | (9) | 中心の点を優先して選ぶ規則(`pick.js`) | +69 −3 |
| #24 | (10) | 中心の点を描いて選ぶ(`viewer.js`)。点を選ぶ奥行きの幅を設定の値にする(`pick_depth_band_m`) | +81 −41 |
| #25 | (11) | 画面を `StageFlow` につなぐ(`main.js`、`index.html`、`style.css`)。使わなくなった選択欄と分かれ道を消す。状態の行の関数(`statusText`) | +89 −184 |

## テストの件数

イテレーション1の終わりは、pytest 106 件、node 24 件。いまは、次のとおり(どちらも通った)。

| 確認 | 結果 |
|---|---|
| `uv run --project datagen pytest datagen/tests` | 165 件通過(`test_mesh_config.py` 97、`test_markers_export.py` 46、`test_scanner.py` 22。パラメータ違いを別々に数えた件数。依頼者の手での確かめを受けた直しの前は 161 件) |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | 61 件通過(`loader` 13、`session` 10、`align` 9、`stages` 10、`pick` 14、`layout` 5)。直しの前は 47 件、当たりを甘くする前は 57 件 |
| `uv run --project datagen ruff check datagen` | 指摘なし |
| `uv run --project datagen ruff format --check datagen` | 19 ファイルとも整形済み |
| `uv run --no-project --with nodejs-wheel npm run lint`(ESLint) | 指摘なし |
| `uv run --no-project --with nodejs-wheel npm run format:check`(Prettier) | 指摘なし |

計画の見込みは、pytest 約28、node 約22。古い接合部の自動配置のテストと、消したメソッドのテストは消した。

## 段階レビューの指摘の直し

段階のレビュー(`reviews/review-01.md`)の R-01〜R-04 を、依頼者の判断で全部直した。

- **R-01(一直線で断られる配置)**:TやSのどの3つの中心の点を選んでも三角形の最小の角が15°以上、NFR4 の96通りで一直線で断られる組み方が0通り、をテストに足し、場所を選び直した。あわせて、依頼者が手で確かめて、印の半径を4 cm から5 cm にした。5つとも半径5 cm で選び直した(本物3つを動かさない選び方では、偽の組のずれが最大18.0 mm で足りなかった。条件は変えていない)。場所は、赤 (-0.292, 1.122, -0.205)、黄 (-0.401, 0.719, 0.143)、白 (-0.551, 0.446, -0.122)、桃 (0.166, 0.439, -0.530)、黒 (-0.048, 0.255, 0.113)。印どうしの間は最小 40.9 cm、段2・段3の場所から最小 24.6 cm、偽の組のずれは最小 73.1 mm、本物のずれは 0 mm、本物の三角形の最小の角は 33.7°、TとSのどの3つでも最小の角は 26.3° 以上。塗った点数は、赤 Green 31・Blue 113、黄 27・111、白 22・102、桃 Blue 21、黒 Green 65(Red はどれも0)。実際の `site/data` を `loadScans` と `StageFlow` に通すと、つながる1通り、「つながりませんでした」95通り、「一直線」で断られる0通り。
- **R-02(手での確かめ)**:計画の Step 18 と、この文書と `traceability.json`(FR7.2、FR8、FR10、NFR8)で、画面での確かめが残っていることが分かる書き方にした。
- **R-03**:`unit-test-instructions.md` を、実装に合わせた。
- **R-04(説明文のスキャン名)**:`hint` の `{base}`・`{moving}` を、`StageFlow.hint()` が段の設定のスキャン名に入れ替える。知らない置き換えの名前は、設定の確かめで止める(ビューアでは触らない)。

## 後回しにしたこと

- **画面の規則を、純粋な関数に切り出してテストを広げる**:`main.js` の規則のうち、行を見せるか(`isShown`)、取り消せるか(`canUndo`)、当たりの半径(`pickThreshold`)などが候補。「余裕ができたら、手で確かめている部分の自動テストを広げる」の方針で、今回はやっていない。
- **段が2つある場合の reveal の規則**:`StageFlow` は段1(`stages[0]`)だけを遊ぶ。表示するスキャンは「どの段の reveal にも入っていないもの+クリアした段の reveal」で、クリアしたかは動かすスキャンがつながったかから求めている(段1だけの間の形)。段が増えたら見直す。段2以降の流れと印は、イテレーション3と4。
- **FR1.3(形と項目を足せる書き方)**:形(スート、星)と、反射強度でだけ見える印の項目は、使うイテレーション3と4で足す。いまは、足せる作りにしただけで、確かめるテストはない。
- **中心の点の見え方**(縁取りなど):足していない。依頼者が見て決める。
- **ビューアの描画と画面の自動テスト**:`viewer.js` と `main.js` は、Three.js と DOM に依存するので、自動テストはない(上の「手で確かめる項目」)。
- **画像と3Dの窓**(NFR9):ビルドとテストの段階で作る。
- **develop から main への反映**:要件の範囲外(公開ページは替えない)。
