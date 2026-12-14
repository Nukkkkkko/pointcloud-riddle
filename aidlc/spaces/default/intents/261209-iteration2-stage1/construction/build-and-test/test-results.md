# テストの結果:イテレーション2(段1が遊べる)

走らせた日:2026-12-10。ブランチ `feature/it2s1-viewer-ux`(コミット 0aa95f8。重ねたプルリクエスト #30 の先頭)。手順は `build-instructions.md` と `integration-test-instructions.md`。

## ビルド

| コマンド | 結果 |
|---|---|
| `uv sync --project datagen --locked` | 成功(終了コード0。67 個の依存を解決、66 個を確かめた) |
| `uv run --no-project --with nodejs-wheel npm ci` | 成功(終了コード0。found 0 vulnerabilities) |
| `uv run --project datagen pcgen --config datagen/config.toml --out <フォルダ> --ground-truth <フォルダ>/ground_truth.json` を2回 | 2回とも成功(終了コード0)。Red 12,549 点(外した点 8,692)、Green 16,672 点(6,190)、Blue 16,476 点(2,082)。塗った点:red Green 31・Blue 113、yellow Green 27・Blue 111、white Green 22・Blue 102、pink(ダミー)Blue 21、black(ダミー)Green 65。Red にはどの印も写らない |
| 2回作ったファイルの比べ(`cmp`) | `manifest.json`、`scan_*.bin` 3つ、`ground_truth.json`、`reindeer_*.bin` 3つ、`reindeer_manifest.json` の9ファイルとも、バイト単位で一致 |
| `manifest.json` の中の「dummy、real、本物、ダミー」(大文字小文字を問わない) | 0 件 |
| `site/data` の作り直し | 前のイテレーションの `scan_A.bin`〜`scan_D.bin` が残っていたので、消してから作り直した。いまは `manifest.json` と `scan_Red.bin`、`scan_Green.bin`、`scan_Blue.bin` だけ。`site/` の下に正解ファイルとトナカイの点はない。`site/data/` と `datagen/out/` は git で無視されている |
| `uv run --project datagen python datagen/trials/it1_views.py --out datagen/out/it2_views` | 成功。4枚の画像(`view_Red.png`、`view_Green.png`、`view_Blue.png`、`view_overlay.png`) |

## テストと検査

| コマンド | 結果 |
|---|---|
| `uv run --project datagen pytest datagen/tests` | 165 passed(失敗0、飛ばし0) |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | tests 61、pass 61、fail 0、skipped 0(Node で動く。ブラウザではない) |
| `uv run --project datagen ruff check datagen` | All checks passed! |
| `uv run --project datagen ruff format --check datagen` | 19 files already formatted |
| `uv run --no-project --with nodejs-wheel npm run lint` | 指摘なし(終了コード0) |
| `uv run --no-project --with nodejs-wheel npm run format:check` | All matched files use Prettier code style! |

失敗したテストはない。行カバレッジは測っていない(決まりがない。下の「カバレッジ」)。

## 結合の確かめ

`integration-test-instructions.md` の「作ったデータを段の流れに通す」を、既定の設定で作った `site/data` で走らせた(Node)。

```text
段1:Blue→Green、中心の点 T 4・S 4、組み方 576 通り
{ 'つながった': 6, 'つながらなかった': 570, '一直線で断られた': 0 } つながったうち、同じ色どうしの組:6
表示するスキャン(最初): [ 'Green', 'Blue' ]
```

コード生成の段階の設計のレビュー(2回目)で、レビューの担当が別に数えた結果(つながる6、つながらない570、一直線0)と一致する。

## GitHub Actions

重ねたプルリクエスト #26〜#30 は土台が feature ブランチなので、Actions が走らない。`pages.yml` の手動の実行(workflow_dispatch)で、先頭のブランチ `feature/it2s1-viewer-ux`(0aa95f8)を走らせた。

- 実行 48450098882:completed / success。依存を入れる、Ruff、ESLint、Prettier、データ生成のテスト、ビューアのテスト、データ生成、公開用の束づくりが通った。公開は main のときだけなので、走っていない。
- #15(土台が develop)は、プルリクエストの build が通っている。

## 依頼者の手での確かめ(実際のブラウザ)

この環境にはブラウザがないので、依頼者が手元のブラウザでビューアを開いて確かめた。コード生成の段階の中で3回確かめ、見つかった問題(遠すぎる最初の置き場所、迷子、印を押しても反応しない、押しづらい所)はそのたびに直した(`code-generation/code-summary.md` の「依頼者の手での確かめを受けた直し」)。この段階では、残っていた次の項目を確かめてもらい、「特に問題ありませんでした」との答えだった(2026-12-10)。

- 4視点の画像と、Open3D の3Dの窓(`datagen/trials/it1_view3d.py`)で、正解の変換で重ねた点群を見た。黒のダミー (80,80,80) が、背景や点の抜けた穴に紛れず、印として読めるか。仮に決めた値(印の色、半径 5 cm、中心の点の大きさ 2 倍、境の値 20 mm、説明文、当たりの 6・8・14 px と 5 cm、横のあき 0.5 m、格子)を一緒に伝えた(NFR9)。
- 色の違う印どうしを組にして3組選ぶと、「つながりませんでした」と出て、Sが動かない(FR10)。
- 開発者ツールのスマホの画面とタッチ操作で、印が選べる(NFR8)。
- 中心の点の大きさがスライダーに合わせて変わる(FR8)、行ごとの「戻す」がない(FR7.2)、「全部戻す」で最初に戻る(FR14)。

画像を見て気づいたこと(依頼者に伝えた):Green のスキャナからは、本物の3つ(赤・黄・白)が斜めになり、細長く見える。Blue からは正面に近い丸。黒のダミーは、Green の幹の上の暗い灰色の塊として見える。

## カバレッジ

行カバレッジの下限はない(poc。Testing Contract の `scope_floor` は「いまのテストを保つ」だけ)。この作業は Unit に分けていないので、Unit ごとの目安もない。テストの量の決まり(Standard。部品ごとに5〜8、境目の結合の確かめ)は、`build-and-test-summary.md` の Target Verification Matrix の TC-strategy で見る。

## Target Verification Matrix

`build-and-test-summary.md` の表と同じ。最終の判定は、すべて Met か N/A(N/A は、計画に CI Pipeline がない分の1つだけ)。
