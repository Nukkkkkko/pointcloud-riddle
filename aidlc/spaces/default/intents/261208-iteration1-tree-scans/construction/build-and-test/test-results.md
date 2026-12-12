# テストの結果:イテレーション1(ツリーが3つのスキャンで表示される)

走らせた日時:2026-12-08(UTC。最後に書き直したのは 2026-12-08T16:29:40Z)。場所は依頼者の手元の WSL2(Ubuntu)。コミット 077edaa と a271d87 のあと、作業ツリーに `datagen/trials/it1_view3d.py` を足した状態。

## ビルド

| 手順 | コマンド | 終了コード | 出力の要点 |
|---|---|---|---|
| Python の依存 | `uv sync --project datagen --locked` | 0 | `Resolved 67 packages`、`Checked 66 packages` |
| JavaScript の依存 | `uv run --no-project --with nodejs-wheel npm ci` | 0 | `found 0 vulnerabilities` |
| データを作る | `uv run --project datagen pcgen --config datagen/config.toml --out site/data` | 0 | Red 12,549 点(外した点 8,692)、Green 16,672 点(6,190)、Blue 16,476 点(2,082)、合計 45,697 点(16,964) |
| 確かめ用の画像 | `uv run --project datagen python datagen/trials/it1_views.py` | 0 | `datagen/out/views/` に4枚 |

前もって、Open3D が読み込む `libusb-1.0-0` と `libgomp1` を、依頼者が apt で入れた(入れる前は pytest がテストを集める前に `ImportError` で止まった)。Open3D は、データを作るときに「材質が複数あるが DefaultMaterial だけを変換した」と警告を出す。レイの当たり判定には関係しない。

## テストと検査

`unit-test-instructions.md` のコマンドを、それぞれ1回ずつ走らせた。

| コマンド | 終了コード | 合計 | 通過 | 失敗 | 飛ばし |
|---|---|---|---|---|---|
| `uv run --project datagen pytest datagen/tests` | 0 | 106 | 106 | 0 | 0 |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | 0 | 24 | 24 | 0 | 0 |
| `uv run --project datagen ruff check datagen` | 0 | — | `All checks passed!` | — | — |
| `uv run --project datagen ruff format --check datagen` | 0 | — | `17 files already formatted` | — | — |
| `uv run --no-project --with nodejs-wheel npm run lint` | 0 | — | 指摘なし | — | — |
| `uv run --no-project --with nodejs-wheel npm run format:check` | 0 | — | `All matched files use Prettier code style!` | — | — |

失敗したテストはない。ビューアのテスト(node --test)は Node で動くもので、ブラウザでの振る舞いの証拠にはならない。

カバレッジ:行カバレッジの決まりはない(Testing Contract に下限がない。要件 NFR4)。カバレッジは測っていない。

## 追加で確かめたこと

- 再現性(NFR2):同じ設定で、`--out datagen/out/repro/run2/site --ground-truth datagen/out/repro/run2/gt/ground_truth.json` にもう一度作り、`cmp` で比べた。`manifest.json`、`scan_*.bin` 3つ、`reindeer_*.bin` 3つ、`reindeer_manifest.json`、`ground_truth.json` がすべてバイト単位で一致した(比べたあと消した)。
- 公開するフォルダ(NFR3):データを作ったあと、`site/` の下に `reindeer_*` と `ground_truth*` はなかった。`site/data/` と `datagen/out/` は git で無視されている(`git status --ignored` で `!!`)。
- ビューア(FR12):`python3 -m http.server 8000 --directory site` で開き、依頼者が手元のブラウザで見た。3つのスキャンが一覧に出て、表示できた(依頼者の答え「表示できた」)。
- 画像と3D(FR13):4枚の画像に加え、依頼者が3Dで見たいと言ったので、`datagen/trials/it1_view3d.py`(Open3D の3Dの窓で、正解の変換で重ねて回して見る)を足して見てもらった。
- 依頼者の判定(原文):「赤単体で見たときに角の影ははっきり見える / 赤と緑が重なって角のような影は見える。 / しかし緑と青が完全につながっていないように見える」。そのあと「そのとおりだが位置を変えたい」「3台を120°おきに」。

### Green と Blue がつながっていない理由の切り分け

正解の変換で重ねた点を数えた(使い捨てのスクリプト、`datagen/out/` の下)。

- ずれではない:Green と Blue が両方とも写している所では、Green の点から Blue のいちばん近い点までの距離の中央値が 7.1 mm で、1つのスキャンの中の点の間隔(6.8〜7.0 mm)と同じ。
- 見えない側がある:ツリーの軸のまわりを30°ずつに分けて、高さ0.3〜1.5 m の点を数えた(Red のスキャナの方角を0°とする。Green は315°、Blue は225°)。90〜120°は Red 19、Green 0、Blue 7 点で、どのスキャナからもほぼ見えない。3台が片側に寄っているため。

### 3台を120°おきにした試し(作業ツリーの設定は変えていない)

`datagen/out/try120/` に、Green を方角210°、Blue を330°にした設定を作って試した(要件の書き方。Red は90°のまま)。

| スキャン | ツリーの点数 | NFR1 の範囲 | 外したトナカイの点数 |
|---|---|---|---|
| Red | 12,549(変わらない) | 10,016〜15,022 | 8,692 |
| Green | 16,086 | 13,335〜20,001 | 2,631 |
| Blue | 16,286 | 13,157〜19,735 | 2,939 |

- どの30°の区切りにも、点の多いスキャンが1つ以上ある(見えない側はなくなる)。
- 2つのスキャンが重なる所は減る。相手の点が2 cm 以内にある点の割合は、Green と Blue が 47% から 18%、Red と Green が 84% から 17% に減る。
- Red のトナカイの影の奥は、Green も Blue も写さなくなる。重ねた画像では、ツリーの下の前の部分が、どのスキャンにも写らない穴として残る(いまの配置では、Green がその奥を埋めていた)。

## GitHub Actions

develop 向けのプルリクエスト #8(https://github.com/Nukkkkkko/pointcloud-riddle/pull/8)で、`pages.yml` が走った(実行 48108645439、コミット 91cf0f6)。

| ジョブ | 結果 | 出力の要点 |
|---|---|---|
| build | pass(1分0秒) | Ruff `All checks passed!`、`18 files already formatted`、Prettier `All matched files use Prettier code style!`、pytest `106 passed`、node --test `tests 24`、`pcgen` Red 12,549・Green 16,672・Blue 16,476・合計 45,697 点 |
| deploy | skipping | プルリクエストでは公開しない決まりどおり |

GitHub の実行環境では、`pages.yml` が入れない `libusb-1.0-0` がなくても Open3D が読み込めた。

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| TC-strategy | `code-generation-plan.md` > Testing Contract > `obligations.strategy_volume` | 要件ごとに1つ以上のテスト、部品ごとに正しく動く場合のテストが1つ以上 | FR1〜FR11、NFR1〜NFR3、NFR8 にテストがある(FR12・FR13 は人の確認) | `code-summary.md` の「要件とテストの対応」、`traceability.json`、pytest 106 件 | build-and-test | Met |
| TC-suite-green | `code-generation-plan.md` > Testing Contract > `obligations.scope_floor` | 既存のテストが全部通る | pytest 106/106、node --test 24/24 | 上の「テストと検査」 | build-and-test | Met |
| NFR1 | `requirements.md` > NFR1 | A 10,016〜15,022、S 13,335〜20,001、T 13,157〜19,735 | Red 12,549、Green 16,672、Blue 16,476 | `pcgen` のログ、`test_tree_point_counts_are_within_the_agreed_ranges` | build-and-test | Met |
| NFR2 | `requirements.md` > NFR2 | 同じ設定で2回作ると中身が一致する | 9ファイルともバイト単位で一致 | 上の「追加で確かめたこと」、`test_same_config_gives_identical_bytes` | build-and-test | Met |
| NFR3 | `requirements.md` > NFR3 | `site/` の下にトナカイのファイルと正解ファイルがない。データと正解はコミットしない | `site/` の下になし。両方とも git で無視 | `find site`、`git status --ignored`、`test_cli_refuses_a_ground_truth_folder_that_is_the_viewer_output_and_writes_nothing` | build-and-test | Met |
| NFR4 | `requirements.md` > NFR4 | 手元と GitHub Actions の両方で、テストが全部通る | 手元:pytest 106/106、node --test 24/24。GitHub Actions:pytest 106 passed、node --test 24 件 | 上の「テストと検査」「GitHub Actions」 | build-and-test | Met |
| NFR5 | `requirements.md` > NFR5 | 手元で4つの確認がどれも指摘なし | 4つとも指摘なし | 上の「テストと検査」 | build-and-test | Met |
| NFR6 | `requirements.md` > NFR6 | develop 向けのプルリクエストで GitHub Actions が通る | プルリクエスト #8 で build が pass(1分0秒)。deploy はプルリクエストでは飛ばす決まりどおり skipping | 上の「GitHub Actions」 | build-and-test | Met |
| NFR7 | `requirements.md` > NFR7 | 新しく取り直した環境で、同じ版の道具が入る | 新しい環境(この WSL)で `uv sync --locked` と `npm ci` が通り、固定した版が入った | 上の「ビルド」 | build-and-test | Met |
| NFR8 | `requirements.md` > NFR8 | FR1.2〜FR1.5 の誤りの場合のテストが通る | 通過 | `test_invalid_config_names_the_offending_field`、`test_scanner_name_*` ほか(pytest 106 件に含む) | build-and-test | Met |
| NFR9 | `requirements.md` > NFR9 | GitHub Actions のデータ生成の手順が通る | GitHub Actions で `pcgen` が通り、点数が手元と同じ(Red 12,549、Green 16,672、Blue 16,476) | 上の「GitHub Actions」 | build-and-test | Met |
| FR12 | `requirements.md` > FR12 | 手元のビューアで、3つのスキャンが読者に見せる名前で一覧に出て、表示できる | 依頼者が手元のブラウザ(実際のブラウザ)で開き、表示できた | 依頼者の答え「表示できた」 | build-and-test | Met |
| FR13 | `requirements.md` > FR13 | 4種類の画像を見て、依頼者が3つの点を了承する | 依頼者が4枚の画像と3Dの窓で見た。Red の角の影と、重ねたときの影を確かめた。Green と Blue のあいだの見えない側を見て120°おきを検討したが、影の奥の星(「3つがつながる」段)のために、いまの配置のままでよいと決めた | 依頼者の答え「赤単体で見たときに角の影ははっきり見える / 赤と緑が重なって角のような影は見える。」「やっぱりさっきのままでいいです」、Loop-Back Log | build-and-test | Met |

## 失敗の扱い

- FR13:最初の判定では Not Met(Green と Blue のあいだに見えない側がある)。120°おきに直すため、コード生成に戻した(Loop-back 1)。直し始めたあと、120°おきでは影の奥の星が置けなくなることが分かり、依頼者が取り下げた。いまの配置のままで依頼者が了承し、Met にした。コードは変えていない。
- 見えない側は残る(ツリーの軸のまわりの90〜150°。Red の方角を0°とする)。影の奥を Green が写すことを優先した結果で、企画の決めごと(concept.md「Sを45°に置くと、Aの影を崩さずに、影の奥の93%が写る」)のとおり。
- NFR4、NFR6、NFR9:develop 向けのプルリクエスト #8 の GitHub Actions で確かめ、Met にした(上の「GitHub Actions」)。

## Loop-Back Log

### Loop-back 1 — 2026-12-08T16:35:42Z

- Diagnosis:FR13 が Not Met。3台のスキャナの方角(Red 90°、Green 135°、Blue 225°)が片側に寄っていて、ツリーの軸のまわりの90〜150°(Red の方角を0°とする)がどのスキャンにもほぼ写らない。Green と Blue の位置のずれではない(重なる所の近い点の距離の中央値 7.1 mm は点の間隔と同じ)。依頼者は120°おきの試しを3Dで回して見て、Red のトナカイの影の奥に穴が開くことを確かめたうえで、120°おきに直すと決めた(「回転させてみるとしっかり穴が開いていることがわかる。120度おきに修正してください」)。
- Root-cause stage:code-generation(既定の設定の値 `datagen/config.toml`。元は要件 FR1.6 の既定値と concept.md の決めごと)。コードの誤りではない。
- Planned fix:Green の方角を210°、Blue を330°にする(Red は90°のまま。向き yaw、距離、高さ、色は変えない)。合わせて、既定の値を確かめるテスト、要件 FR1.6 の既定値、concept.md と progress.md の配置の記述を直す。NFR1 の範囲は変えない(試しの点数 Red 12,549、Green 16,086、Blue 16,286 が範囲に入る)。
- Estimated impact:手間は小さい(1時間ほど)。お金はかからない。リスク:2つのスキャンの重なりが 17〜18% に減り、読者が手で合わせにくくなるおそれ。Red のトナカイの影の奥が、どのスキャンにも写らない穴になる(依頼者が了承した)。
- 取り下げ(2026-12-08T16:38:25Z):直し始めたあと、120°おきでは Red のトナカイの影の奥がどのスキャンにも写らず、「3つがつながる」段の星(影の奥の、Sにだけ写る面に置く)が置けなくなることを伝えた。依頼者は「そのことを忘れてた / やっぱりさっきのままでいいです」と答え、いまの配置(Red 90°、Green 135°、Blue 225°)のままにすると決めた。途中まで直した設定、テスト、要件、concept.md は元に戻し、計画の Step 16 は消した。120°の配置で作られかけたデータは、元の設定で作り直した(点数は上の「ビルド」と同じ)。コードの変更はない。
