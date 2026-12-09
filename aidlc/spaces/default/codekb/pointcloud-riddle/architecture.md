# Architecture Analysis

## System Overview

2つの部分が、ファイルだけでつながっている。

1. **`datagen/`(Python、オフラインのバッチ)**:設定(TOML)と3Dモデル(OBJ)から、仮想スキャンで点群データを作る。出力は、公開用(`site/data/`:スキャンごとのバイナリと `manifest.json`)と、非公開(`datagen/out/`:正解ファイル、外したトナカイの点)の2つ。
2. **`site/`(JavaScript、静的なブラウザのアプリ)**:ビルドなしの ES モジュール。`fetch` で `site/data/` を読み、Three.js で描き、読者が選んだ点から位置合わせを計算する。サーバーはなく、HTTP API もない。

間の約束は「バイナリのレイアウトと `manifest.json`」だけで、書く側(`pcgen.export`)と読む側(`viewer.loader`)が別々に持つ([api-documentation.md](api-documentation.md))。

## Architectural Style

- **Monolithic の2つの部品**:Python のバッチ(単一パッケージ `pcgen`)と、静的ブラウザアプリ。サービス間通信なし。根拠:`datagen/pyproject.toml`(エントリ `pcgen.cli:main`)、`site/index.html`(`<script type="module" src="js/main.js">`)。
- **ビューア内は、描画に依存しない層(`session.js`、`align.js`、`loader.js`)と、依存する層(`viewer.js`、`main.js`)に分かれる**。前者は Node のテストで直接確かめられる。後者はテストがない。

## Component Relationships

```mermaid
flowchart LR
  subgraph datagen["datagen (Python)"]
    cfg["config.toml"] --> config["pcgen.config"]
    config --> cli["pcgen.cli"]
    cli --> mesh["pcgen.mesh"]
    cli --> scanner["pcgen.scanner"]
    cli --> markers["pcgen.markers"]
    cli --> export["pcgen.export"]
    mesh --> assets["assets (OBJ)"]
  end
  export -->|"manifest.json + scan bin"| sitedata[("site/data (not committed)")]
  export -->|"ground_truth.json + reindeer files"| out[("datagen/out (not committed)")]
  subgraph site["site (JavaScript)"]
    main["viewer.main"] --> loader["viewer.loader"]
    main --> session["viewer.session"]
    main --> viewer["viewer.viewer"]
    session --> align["viewer.align"]
  end
  sitedata -->|"fetch"| loader
  pages["pages-workflow"] -.->|"build and publish"| sitedata
```

テキストでの説明(図が描けない環境向け):`config.toml` を `pcgen.config` が読み、`pcgen.cli` が `pcgen.mesh`(モデルの読み込み)、`pcgen.scanner`(スキャン)、`pcgen.markers`(印)、`pcgen.export`(書き出し)を順に呼ぶ。`pcgen.export` は `site/data/` と `datagen/out/` に書く(どちらもコミットしない)。ビューアでは `viewer.main` が `viewer.loader`(`site/data/` を `fetch`)、`viewer.session`(位置合わせのルール、`viewer.align` を使う)、`viewer.viewer`(Three.js の描画)を結ぶ。`pages-workflow` がデータを作って公開する。

## Data Flow

1. `pcgen`:`load_config` → `load_target`(OBJ を実寸に拡大、ツリーの外形の中心を原点、底面を高さ0に) → `build_scene`(レイキャストの場面) → スキャナごとに `scan` → `split_by_objects`(トナカイの点を分ける) → `[marker]` があれば `place_markers`(スキャンの色を塗り替える) → `write_scans`、`write_excluded`、`write_ground_truth`。
2. 座標系は Y が上。各スキャンの点は**スキャナ座標**(スキャナ位置が原点、yaw だけ回った座標)で保存する。共通座標への変換は `共通 = 回転 @ スキャナ座標 + 移動`。その正解の変換が `ground_truth.json` に入る。ビューアは正解を持たない。
3. ビューア:`loadScans` が全スキャンを読む → `PointViewer.setScans` がスキャナ座標のまま描く(スキャンごとの `group.matrix` が変換) → 読者が点を選ぶ → `AlignSession.pickPoint`(画面に出ている座標、つまり変換後)→ 3組で `fitRigidTransform` → スキャンの変換を更新して `setTransform`。
4. 乱数:`SeedSequence(seed).spawn(4)` で、向き、ノイズ、印、揺らしの4本に分ける。同じ設定で同じバイト列になる(テストあり)。

## Key Design Decisions

| 決定 | 内容と含意 | 根拠 |
|---|---|---|
| 設定駆動 | スキャナ、色、種、揺らし、ノイズ、モデルはすべて `config.toml`。コードに埋め込まない | プロジェクトの決まり、`config.py` の検証 |
| 公開と非公開の分離 | 正解とトナカイは `--out` の外へ。`cli.main` が書く前に確かめる | `cli.py`(NFR3) |
| スキャナ座標で保存 | 読者が位置合わせをする意味が出る。正解の変換は別ファイル | `scanner.py` 冒頭、`export.write_ground_truth` |
| 物ごとの三角形の記録 | OBJ の `o` 行から三角形ごとの物の番号を持ち、点が当たった物を残す。外す物の点は捨てずに返す | `mesh.read_object_layout`、`scanner.split_by_objects` |
| ビルドなしのビューア | Three.js は CDN の import map(0.170.0)。npm は検査と整形だけ | `site/index.html`、`package.json` |
| 描画と規則の分離 | `session.js` と `align.js` は Three.js に依存しない | `session.js`、`align.js` 冒頭 |

## Improvement Opportunities(このイテレーションに関わるもの)

- **印の配置が自動の接合部方式で、設定で1つずつ指定できない**。段1〜4の印(色の丸、スート、反射強度だけで見せる印、星、鼻)を同じ書き方で足すには、場所・形・大きさ・色・本物かどうかを持つ設定の単位が要る。([code-quality-assessment.md](code-quality-assessment.md))
- **中心の点を、公開の形式で運ぶ手段がない**。`manifest.json` かバイナリのどちらに足すかで、`pcgen.export` と `viewer.loader` の両方が変わる。本物/ダミーの区別は、公開側に出してはいけない(答えが漏れる)。
- **位置合わせの規則が段の流れを知らない**。`AlignSession` は基準・動かすの選択と、3組での確定までを持ち、「ずれの境の値」「つながらなかったときの巻き戻し」「TとSだけ最初に出す」を持たない。段の流れは `session.js` の外(または上)に足す設計になる。
- **選ぶ点の当たり判定**:いまは最も近い頂点を返す。中心の点があればそれを選ぶ処理が要る。

## Interaction Diagrams

### 1. データの生成(`pcgen` の実行)

```mermaid
sequenceDiagram
  participant U as User or CI
  participant C as pcgen.cli
  participant K as pcgen.config
  participant M as pcgen.mesh
  participant S as pcgen.scanner
  participant P as pcgen.markers
  participant E as pcgen.export
  U->>C: pcgen --config --out
  C->>K: load_config
  K-->>C: Config
  C->>M: load_target
  M-->>C: Target
  loop each scanner
    C->>S: scan
    S-->>C: ScanResult
    C->>S: split_by_objects
  end
  opt config has marker section
    C->>P: place_markers
    P-->>C: Marker list
  end
  C->>E: write_scans to out
  C->>E: write_excluded to ground truth folder
  C->>E: write_ground_truth
  C-->>U: counts on stdout
```

テキストでの説明:利用者または CI が `pcgen` を実行すると、`cli` が設定を読み、モデルを読み、スキャナごとに `scan` と `split_by_objects` を行う。設定に `[marker]` があるときだけ `place_markers` を呼ぶ。最後に3種類の書き出しをして、点数を標準出力に出す。エラーは `エラー: …` として標準エラーに出し、終了コード1。

### 2. 位置合わせの操作(現在の流れ)

```mermaid
sequenceDiagram
  participant R as Reader
  participant M as viewer.main
  participant V as viewer.viewer
  participant A as viewer.session
  participant G as viewer.align
  R->>M: select base and moving scan
  M->>A: selectBase, selectMoving
  loop 3 pairs
    R->>V: tap
    V->>M: onTap
    M->>V: pickPoint (nearest vertex)
    V-->>M: point on screen
    M->>A: pickPoint
  end
  A->>G: fitRigidTransform, meanErrorMm
  G-->>A: transform and error mm
  A-->>M: applied
  M->>V: setTransform and setPickMarkers
```

テキストでの説明:読者が基準と動かすスキャンを選び、点を「基準、動かす」の順に3組タップする。`viewer.main` が `viewer.viewer.pickPoint` で最も近い頂点を取り、`AlignSession.pickPoint` に渡す。6点そろうと `fitRigidTransform` で変換を求め、ずれを返し、**ずれの大きさに関係なく確定して**スキャンを動かす。

### 3. ビューアの起動

```mermaid
sequenceDiagram
  participant B as Browser
  participant M as viewer.main
  participant L as viewer.loader
  participant V as viewer.viewer
  B->>M: load js/main.js (module)
  M->>V: new PointViewer
  M->>L: loadScans data
  L->>L: fetch manifest.json and check
  L->>L: fetch each bin and check size
  L-->>M: scans
  M->>V: setScans
  M->>M: build scan rows and AlignSession
```

テキストでの説明:`main.js` が `PointViewer` を作り(WebGL が使えなければ赤い帯を出して止まる)、`loadScans` で `manifest.json` と各バイナリを読んで検証し、`setScans` で全スキャンを描き、スキャンごとの行と `AlignSession` を作る。読み込みに失敗すると `LoadError` の文を赤い帯に出す。
