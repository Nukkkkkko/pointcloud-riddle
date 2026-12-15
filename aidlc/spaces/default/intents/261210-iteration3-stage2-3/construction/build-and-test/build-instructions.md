# ビルドの手順:イテレーション3と4(ステージ2とステージ3)

元にしたもの:コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md`。

どのコマンドも、リポジトリのルートからそのまま走らせます。このプロジェクトには、コンパイルや束ねる手順はありません。「ビルド」は、依存を入れて、既定の設定で点群データを作ることを指します。

手順はイテレーション2と同じです。この作業で変わったのは次の2つです。

- 作るデータの中身:ステージ2の印、反射強度だけの印、星、鼻の点、ステージ2の設定
- データ生成のログに出るもの:鼻の点の数と、ステージごとの偽の組み方のずれの最小

## 前もって要るもの

| もの | 理由 | 入れ方(Ubuntu、WSL) |
|---|---|---|
| uv | Python と Node.js(nodejs-wheel)を用意する | https://docs.astral.sh/uv/ の手順 |
| `libgl1`、`libegl1`、`libgomp1`、`libusb-1.0-0` | Open3D が読み込む | `sudo apt-get install -y libgl1 libegl1 libgomp1 libusb-1.0-0` |
| ブラウザ | ビューアを手で確かめる | 手元のブラウザ |

環境変数と、ローカルで動かすサービスはありません。

## 依存を入れる

```bash
uv sync --project datagen --locked
uv run --no-project --with nodejs-wheel npm ci
```

## データを作る(ビルド)

既定の設定で、ビューア向けの点群データを `site/data/` に作ります。正解ファイルとトナカイの点は `datagen/out/` に書かれます。どちらもコミットしません(`.gitignore` 済み)。

```bash
rm -rf site/data
uv run --project datagen pcgen --config datagen/config.toml --out site/data
```

正解ファイルの出力先(`--ground-truth`)は、`--out` と同じフォルダや、その中にはできません。データ生成が止まります。

## ビルドが正しくできたことの確かめ方

データ生成のログに次が出て、終了コードが0になります。既定の設定での値です。

- 点数:Red 12,549 点(外した点 8,692)、Green 16,727 点(6,135)、Blue 16,512 点(2,046)。イテレーション2より、Green と Blue が鼻の点の分だけ増えています(Green +55、Blue +36)。
- 塗った点(ステージ1。イテレーション2と同じ):red Green 31・Blue 113、yellow Green 27・Blue 111、white Green 22・Blue 102、pink(ダミー)Blue 21、black(ダミー)Green 65。
- 塗った点(ステージ2):
  - 本物の3つ:spade Red 345・Green 449、heart Red 442・Green 247、diamond Red 255・Green 215
  - ダミー:club_a Red 108、heart_t Blue 476、circle_t Blue 135、square_a Red 102、triangle_t Blue 147
- 塗った点(ステージ3):star Green 215。Red と Blue は 0。
- 鼻の点:Red 0、Green 55、Blue 36。
- 偽の組み方のずれの最小:ステージ1 7.7 mm、ステージ2 11.9 mm。

できたファイルは次のとおりです。

- `site/data/` には、`manifest.json` と `scan_Red.bin`、`scan_Green.bin`、`scan_Blue.bin` だけがある。
- `manifest.json` に、どの印が本物か、形、星と鼻の場所を表す言葉(dummy、real、本物、ダミー、shape、spade、heart、diamond、star、nose、鼻)がない。
- `datagen/out/` に `ground_truth.json`、`reindeer_Red.bin`、`reindeer_Green.bin`、`reindeer_Blue.bin`、`reindeer_manifest.json` がある。

## テストと検査(コード生成の段階の手順と同じ)

```bash
uv run --project datagen pytest datagen/tests
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'
uv run --project datagen ruff check datagen
uv run --project datagen ruff format --check datagen
uv run --no-project --with nodejs-wheel npm run lint
uv run --no-project --with nodejs-wheel npm run format:check
```

作ったデータを、ビューアの読み込みとステージの流れに通す確かめは、`integration-test-instructions.md` にあります。

## ビューアを開く

```bash
python3 -m http.server 8000 --directory site
```

ブラウザで http://localhost:8000/ を開きます。HTML ファイルを直接開くと、データを読めません。データを作り直したら、ブラウザを再読み込みします。

## GitHub Actions

`pages.yml` は、develop・main 向けのプルリクエストと、重ねたプルリクエスト(2026-12-10 から)で走ります。公開は main のときだけです。

## よくあるつまずき

| 症状 | 原因と直し方 |
|---|---|
| pytest が `ImportError: libusb-1.0.so.0` や `libgomp.so.1` で、テストを集める前に止まる | Open3D が読み込む Linux のライブラリがない。上の表のパッケージを apt で入れる |
| `pcgen` が、印の写り方が `visible_in` と食い違うと言って止まる | 印の場所、型抜きの向き、形(スキャンごとの形を含む)を変えて、写るスキャンや点数が変わった。`visible_in` か印の書き方を直す |
| `pcgen` が、偽の組み方のずれが境の値の2倍より小さいと言って止まる | 印の場所を動かして、偽の組がつながりやすくなった。エラーに出た組み方を見て、印の場所を選び直す |
| `pcgen` が、反射強度が 204 以上の点があると言って止まる | 反射強度だけの印と鼻のほかに、明るすぎる点がある。印の反射強度の値か、鼻の見分け方の設定を見直す |
| `pcgen` が、鼻の点が足りないと言って止まる | 鼻の箱か赤の決め方の設定が、モデルと合っていない |
| ビューアが「古い形式です」と出す | 前のイテレーションのデータが残っている。上の手順でデータを作り直す |
| ビューアに何も出ない | HTML ファイルを直接開いている。上の `http.server` から開く。先にデータを作っておく |
