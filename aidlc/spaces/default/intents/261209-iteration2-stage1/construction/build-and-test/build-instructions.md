# ビルドの手順:イテレーション2(段1が遊べる)

コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md` を元にする。どのコマンドも、リポジトリのルートからそのまま走らせる。このプロジェクトには、コンパイルや束ねる手順はない。「ビルド」は、依存を入れて、既定の設定で点群データを作ることを指す。手順はイテレーション1と同じで、この段で変わったのは、作るデータの中身(印、中心の点、段の設定、ビューアの設定)と、確かめ用の画像の置き場所。

## 前もって要るもの

| もの | 理由 | 入れ方(Ubuntu、WSL) |
|---|---|---|
| uv | Python と Node.js(nodejs-wheel)を用意する | https://docs.astral.sh/uv/ の手順 |
| `libgl1`、`libegl1`、`libgomp1`、`libusb-1.0-0` | Open3D が読み込む | `sudo apt-get install -y libgl1 libegl1 libgomp1 libusb-1.0-0` |
| ブラウザ | ビューアを手で確かめる(この環境にはない) | 手元のブラウザ |

環境変数と、ローカルで動かすサービスはない。

## 依存を入れる

Python(版は `datagen/uv.lock` で固定):

```bash
uv sync --project datagen --locked
```

JavaScript の検査と整形の道具(版は `package-lock.json` で固定):

```bash
uv run --no-project --with nodejs-wheel npm ci
```

## データを作る(ビルド)

既定の設定で、ビューア向けの点群データを `site/data/` に作る。正解ファイルとトナカイの点は `datagen/out/` に書かれる。どちらもコミットしない(`.gitignore` 済み)。前のイテレーションのファイル(`scan_A.bin` など)が残っていると紛らわしいので、作る前に `site/data/` を消しておくとよい。

```bash
rm -rf site/data
uv run --project datagen pcgen --config datagen/config.toml --out site/data
```

確かめ用の画像(4視点)を `datagen/out/it2_views/` に描く(上のデータ生成のあとに走らせる):

```bash
uv run --project datagen python datagen/trials/it1_views.py --out datagen/out/it2_views
```

正解の変換で重ねた点群を、Open3D の3Dの窓で回して見る(窓を閉じると終わる。マウスで回す・寄る・動かす。点の大きさは + と -):

```bash
uv run --project datagen python datagen/trials/it1_view3d.py
uv run --project datagen python datagen/trials/it1_view3d.py --scans Blue Green
```

## ビルドが正しくできたことの確かめ方

- データ生成のログに、スキャンごとの点数と、印ごとの塗った点の数が出て、終了コードが0になる。既定の設定では次のとおり。
  - 点数:Red 12,549 点(外した点 8,692)、Green 16,672 点(6,190)、Blue 16,476 点(2,082)。
  - 塗った点:red Green 31・Blue 113、yellow Green 27・Blue 111、white Green 22・Blue 102、pink(ダミー)Blue 21、black(ダミー)Green 65。Red にはどの印も写らない。
- `site/data/` には `manifest.json` と `scan_Red.bin`、`scan_Green.bin`、`scan_Blue.bin` だけがある。`site/` の下に、`reindeer_*` と `ground_truth.json` がない。
- `manifest.json` に、`stages`、`center_point_scale`、`scan_gap_m`、`grid`、`pick`、スキャンごとの `centers` がある。どの印が本物かを表す言葉(dummy、real など)がない。
- `datagen/out/` に `ground_truth.json`、`reindeer_Red.bin`、`reindeer_Green.bin`、`reindeer_Blue.bin`、`reindeer_manifest.json` がある。

## テストと検査(コード生成の段階の手順と同じ)

```bash
uv run --project datagen pytest datagen/tests
```

```bash
uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'
```

```bash
uv run --project datagen ruff check datagen
```

```bash
uv run --project datagen ruff format --check datagen
```

```bash
uv run --no-project --with nodejs-wheel npm run lint
```

```bash
uv run --no-project --with nodejs-wheel npm run format:check
```

作ったデータをビューアの読み込みと段の流れに通す確かめは、`integration-test-instructions.md` にある。

## ビューアを開く

```bash
python3 -m http.server 8000 --directory site
```

ブラウザで http://localhost:8000/ を開く。HTML ファイルを直接開くと、データを読めない。データを作り直したら、ブラウザを再読み込みする。

## GitHub Actions

`pages.yml` は、develop・main 向けのプルリクエストと、手動の実行(workflow_dispatch)で走る。重ねたプルリクエスト(土台が feature ブランチ)では走らないので、手で走らせる。公開は main のときだけなので、feature ブランチで走らせても公開されない。

```bash
gh workflow run "Deploy site to GitHub Pages" --ref <ブランチ名>
gh run list --workflow "Deploy site to GitHub Pages" --branch <ブランチ名> --limit 1
```

## よくあるつまずき

| 症状 | 原因と直し方 |
|---|---|
| pytest が `ImportError: libusb-1.0.so.0` や `libgomp.so.1` で、テストを集める前に止まる | Open3D が読み込む Linux のライブラリがない。上の表のパッケージを apt で入れる |
| `pcgen` が、印の写り方が `visible_in` と食い違うと言って止まる | 印の場所や型抜きの向きを変えて、写るスキャンが変わった。`datagen/trials/it2_discs.py` で場所を選び直すか、`visible_in` を直す |
| `pcgen` が、段の説明文の置き換えの名前が知らないものだと言って止まる | `hint` に `{base}`・`{moving}` 以外の `{…}` がある |
| ビューアが「古い形式です」と出す | 前のイテレーションのデータが残っている。上の手順でデータを作り直す |
| ビューアに何も出ない | HTML ファイルを直接開いている。上の `http.server` から開く。先にデータを作っておく |
