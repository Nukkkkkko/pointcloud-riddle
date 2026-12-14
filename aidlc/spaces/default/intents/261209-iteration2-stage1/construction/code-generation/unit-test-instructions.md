# テストの動かし方:イテレーション2(段1が遊べる)

この作業は Unit に分けていないので、テストのコマンドはこの作業のもの全部になる。どのコマンドも、リポジトリのルートからそのまま走らせる。

## テストの道具と設定

- データ生成:pytest(`datagen/pyproject.toml` の開発用の依存。設定は `[tool.pytest.ini_options]`、テストは `datagen/tests/`)。
- ビューア:Node の組み込みのテスト(`node --test`)。Node は uv の nodejs-wheel で用意する。
- 検査と整形:Ruff(Python)、ESLint と Prettier(JavaScript)。どれもイテレーション1で入れたものをそのまま使う。

## 走らせ方

データ生成のテスト(既定の設定で1回データを作るテストを含む):

```bash
uv run --project datagen pytest datagen/tests
```

ビューアのテスト:

```bash
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'
```

Python の検査と整形の確認:

```bash
uv run --project datagen ruff check datagen
```

```bash
uv run --project datagen ruff format --check datagen
```

JavaScript の依存を入れる(初回と、package-lock.json が変わったとき):

```bash
uv run --no-project --with nodejs-wheel npm ci
```

JavaScript の検査と整形の確認:

```bash
uv run --no-project --with nodejs-wheel npm run lint
```

```bash
uv run --no-project --with nodejs-wheel npm run format:check
```

## テストの順番

自動テストできる部品(設定、印、書き出し、既定の設定の通し、読み込み、位置合わせ、段の流れ、選び方)は、テストを先に書き、上のコマンドで失敗することを確かめてから実装する。手で確かめる部分(`viewer.js` の描画、`main.js` と `index.html` の画面、`it2_discs.py`、見た目)は実装してから、依頼者が手で確かめる。

## テストの量の目安

テストの量は Standard(部品ごとに5〜8)。加えて、足した処理には、正しく動く場合と、少なくとも2つの誤り・境目の場合を付ける。

実際の数は、この作業で足したテストの数(関数の数。パラメータ違いは別に書く)。

| テストのファイル | 確かめること | 数の目安 | 実際 |
|---|---|---|---|
| `datagen/tests/test_mesh_config.py` | `[[marker]]`、`[[stage]]`、`[viewer]`、`marker_min_points` の読み込みと誤り、古い `[marker]` の案内、説明文の置き換えの名前 | 8 | 8(パラメータ違いを別々に数えて37) |
| `datagen/tests/test_markers_export.py`(印) | 型抜きで塗る範囲、全スキャンで数える、写り方の食い違いで止まる、中心の点の座標 | 6 | 6(2面の例を別々に数えて7)。`generate` と CLI を通す例が別に2(3件) |
| `datagen/tests/test_markers_export.py`(書き出し) | manifest の段・大きさ・中心の点、正解ファイルの印と本物の組 | 4 | 2 |
| `datagen/tests/test_markers_export.py`(既定の設定の通し) | 写り方、間の距離、段2・段3の場所から離す、三角形の角、どの3つの中心の点も一直線に近くない、偽の組のずれと一直線で断られる組み方が0通り、中心の点の奥行き、manifest に本物かダミーが出ない | 9 | 10 |
| `datagen/tests/test_markers_export.py`(照合) | ずれの計算が `tests/fixtures/align-case.json` の正解と合う | 1 | 1 |
| `tests/viewer/loader.test.js` | manifest の新しい項目の読み込みと誤り、古い manifest | 6 | 6 |
| `tests/viewer/stages.test.js`(新) | 段の流れ(表示するスキャン、案内、説明文の置き換え、成功と失敗の文言、クリア後、全部戻す、状態の行) | 7 | 10 |
| `tests/viewer/pick.test.js`(新) | いちばん手前の点が印の色ならその中心、ベース色なら null、手前に別の点があれば隠れて null、中心の点そのものを押す、順に依らずいちばん手前で決める、幅は奥行きに比例、整数の RGB の一致、カメラの後ろ、斜めのレイ、最小の幅、覆っていない手前の点は隠さない、まばらな所はレイに近い点で面を決める、面からの奥行きの幅、印の色が2つなら近い方。依頼者の手での確かめで作り直した | 5 | 14 |
| `tests/viewer/layout.test.js`(新) | 最初の置き場所(TとSの横のあき、Aの重ね方)と、表示の変換(置き場所 × 位置合わせ)。依頼者の手での確かめで足した | 5 | 5 |
| `tests/viewer/session.test.js` | 境の値で判定し、超えたら動かさず組を消す | 3 | 2(超えたら組を消す、境の値ちょうど) |
| `tests/viewer/align.test.js` | ずれの計算が `tests/fixtures/align-case.json` の正解と合う | 1 | 1 |

通ったテストの全部の件数は、pytest 165、node 61(古いテストを含む)。

古い接合部の自動配置のテスト(約5)と、消すメソッド(`reset(name)`、`isComplete`、`stuckMessage`)のテストは消す。

## カバレッジの目安

行カバレッジの決まりはない(poc)。既存のテストと、この作業で足すテストが全部通ればよい。`viewer.js` と `main.js` は Three.js と DOM に依存するので自動テストはなく、規則は `stages.js` と `pick.js` に分けてテストする(NFR6)。画面は Build and Test で、手元のビューアと開発者ツールのスマホ表示で確かめる(NFR8)。

## 偽物や代わりの使い方

- 型抜きで塗る範囲と写り方の確かめは、`datagen/tests/helpers.py` の合成した箱の対象物で確かめる。本物のモデルを使わないので速い。
- 既定の設定での通しの確認は、本物のツリーとトナカイのモデルで1回データを作る(pytest のモジュール単位の fixture で共有する)。
- 書き出しは pytest の `tmp_path` に書く。`site/data/` と `datagen/out/` には書かない。
- ビューアのテストは、`fetch` を差し替える(いまの `loader.test.js` と同じ)。段の流れと選び方のテストは、Three.js を使わず、点の座標と当たりの一覧を直接渡す。

## テストのデータ

- モデル:`datagen/assets/holiday/tree_with_reindeer.obj`(CC0)。
- 段2・段3の場所(`RESERVED_SPOTS`):`datagen/trials/it2_discs.py` の出力をテストに書く。
- ずれの計算の照合:`tests/fixtures/align-case.json` に、3組の点(移す側と合わせる側)と、ずれ(mm)の正解を置く。正解は手で確かめられる3つの場合にする(正三角形を1.5倍に広げた 50 mm、ぴったり重なる回転つきの 0 mm、頂点1つだけを 90 mm ずらした平均 40 mm)。
- 誤りの manifest は、テストの中で辞書から作る。
