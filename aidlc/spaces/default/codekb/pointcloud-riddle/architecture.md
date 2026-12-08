# Architecture

## Architecture Analysis

### System Overview

2つの独立した部分が、ファイルを介してつながる。

1. **データ生成(`datagen/`、Python)**:設定ファイル(TOML)を読み、対象物のメッシュを仮想スキャンして、点群バイナリ・manifest・正解ファイルを書く。コマンド `pcgen` 1つ。
2. **ビューア(`site/`、JavaScript)**:ビルドなしの静的サイト。`site/data/` の manifest とバイナリを `fetch` で読み、Three.js で描画し、3組の対応点で位置合わせする。

両者の間にあるのは、バイナリ形式と manifest の約束だけ(下の「データの流れ」)。公開は GitHub Actions が `pcgen` を実行してから `site/` を GitHub Pages に出す。点群データと正解ファイルはコミットしない。

### Architectural Style

モノリシックな2部構成のオフライン生成 + 静的配信。サーバ、データベース、外部 API はない。`pcgen` はパイプライン(読み込み → スキャン → 印 → 書き出し)で、ビューアは「描画(`viewer.js`)」と「ルール(`session.js`、`align.js`)」を分けた小さなクライアント。

### Component Relationships

```mermaid
flowchart LR
    subgraph datagen["datagen (Python)"]
        CFG["config.toml"] --> CONF["pcgen.config"]
        CONF --> CLI["pcgen.cli"]
        CLI --> MESH["pcgen.mesh"]
        CLI --> SCAN["pcgen.scanner"]
        CLI --> MARK["pcgen.markers"]
        CLI --> EXP["pcgen.export"]
        MARK --> SCAN
        EXP --> SCAN
        EXP --> MARK
        SCAN --> MESH
    end
    ASSET["assets: OBJ and PNG"] --> MESH
    EXP -->|"scan_X.bin and manifest.json"| DATA["site/data/"]
    EXP -->|"ground_truth.json"| OUT["datagen/out/"]
    subgraph site["site (JavaScript)"]
        LOADER["loader.js"] --> MAIN["main.js"]
        MAIN --> VIEWER["viewer.js"]
        MAIN --> SESSION["session.js"]
        SESSION --> ALIGN["align.js"]
    end
    DATA -->|"fetch"| LOADER
```

テキストの代替(Mermaid が描けない場合):`config.toml` → `pcgen.config` → `pcgen.cli`。`pcgen.cli` が `mesh`、`scanner`、`markers`、`export` を順に呼ぶ。`export` は `site/data/`(バイナリと manifest)と `datagen/out/`(正解ファイル)に書く。`site/` では `loader.js` が `site/data/` を読み、`main.js` が `viewer.js` と `session.js`(→ `align.js`)を結ぶ。正解ファイルをビューアは読まない。

### Data Flow

`pcgen.cli.generate(config)`(`cli.py` 37-47行)の流れ:

1. `load_target`:OBJ とテクスチャ PNG を読む(UV と三角形が必須)。`fit_to_scale` が最長辺を `length_m` に拡大し、**モデル全体の水平の外枠の中心を原点、底面を y=0** にそろえる。
2. `build_scene`:`RaycastingScene` に三角形を入れる。
3. `make_poses`:スキャナごとの位置と向き。位置は `[distance·cos(az), height, distance·sin(az)]`(az は x 軸から z 軸の向きに測る。原点は上の外枠の中心)。向き `yaw_deg` を省くと `SeedSequence(seed).spawn(3)[0]` から一様乱数で決める。傾きはなく、Y 軸まわりの yaw だけ。
4. `scan`:全方位の格子状のレイを撃つ。色は当たった三角形の UV をテクスチャで引く。反射強度は `0.8·cosθ·(2.5 m/距離)²`(0〜255)。距離にノイズ(σ=`noise_sigma_m`)を足す。点はスキャナ座標(スキャナ位置が原点、yaw だけ回った座標)で持つ。ノイズなしの共通座標 `exact_world` と法線 `normals_world` も持つ(印用)。
5. `place_markers`(`cli.py` 46行で無条件に呼ぶ):隣り合う組(A-B、B-C、…)ごとに3か所を選び、両方のスキャンの `colors` を丸く塗り替える。置けなければ `MarkerPlacementError`。
6. `write_scans`:`scan_<名前>.bin` と `manifest.json`(出力先は `--out`)。`write_ground_truth`:各スキャンの回転・移動と各印の中心(出力先は `--ground-truth`、省くと `<設定のフォルダ>/out/ground_truth.json`)。

ビューア側:`loadScans` が manifest とバイナリを検証して読み、`PointViewer.setScans` が**スキャナ座標のまま**(変換は単位行列)1つの空間に置く。つまり最初は、全スキャンのスキャナ位置が同じ原点に重なって見える。位置合わせの結果は、スキャンごとの変換としてだけ持つ。

### Key Design Decisions

- **各スキャンはスキャナ座標で書き出す**:ビューアは共通座標を知らない。利用者の位置合わせで共通座標に近づける。正解の変換は `ground_truth.json` に別に出し、テストと答え合わせにだけ使う。
- **正解ファイルは公開しない**:`datagen/out/` は `site/` の外で、`.gitignore` にもある。
- **乱数の流れを分ける**:`SeedSequence(seed).spawn(3)` で yaw、ノイズ、印の乱数を分け、台数や設定の一部を変えても他の乱数が動かないようにしている。
- **印の色はパレット12色、接合部ごとに3色**:最大5台(接合部4つ)。
- **ビューアは描画とルールを分ける**:`align.js` と `session.js` は Three.js に依存せず、`tests/viewer/` で単体テストできる。
- **データは公開時に作る**:リポジトリにバイナリを入れず、CI が既定の設定から作る。

### Improvement Opportunities

- 点がどの物(ツリー/トナカイ)のものかを `ScanResult` に残していない(`scan()` は `primitive_ids` を色の計算にしか使わない)。
- スキャナの位置の基準がモデル全体の外枠の中心で、ツリーの軸から測れない(軸は約0.51mずれる)。
- スキャナ名が設定から取れず、並び順で A、B、C…に固定(`config._scanner_name`)。
- `place_markers` を呼ばない設定にできない(`generate()` が無条件に呼ぶ)。
- 色がテクスチャ由来のみで、スキャンごとのベース色を指定する仕組みがない。
- 反射率が全面で一定。ビューアの `INTENSITY_FULL_SCALE = 204` は `REFLECTANCE = 0.8` との暗黙の結合。

## Interaction Diagrams

### データ生成(`pcgen` の1回の実行)

```mermaid
sequenceDiagram
    participant U as User or CI
    participant C as pcgen.cli
    participant K as pcgen.config
    participant M as pcgen.mesh
    participant S as pcgen.scanner
    participant P as pcgen.markers
    participant E as pcgen.export
    U->>C: pcgen --config --out [--ground-truth]
    C->>K: load_config(path)
    K-->>C: Config
    C->>M: load_target(mesh, texture, length_m)
    M-->>C: Target (scaled mesh, texture)
    C->>S: build_scene(target)
    loop each scanner
        C->>S: scan(scene, target, pose, step, noise, rng)
        S-->>C: ScanResult
    end
    C->>P: place_markers(scene, scans, length_m, radius, rng)
    P-->>C: markers (scan colors painted in place)
    C->>E: write_scans(scans, out)
    C->>E: write_ground_truth(scans, markers, path)
    C-->>U: counts report, exit code 0
```

テキストの代替:ユーザーまたは CI が `pcgen` を実行 → 設定を読む → メッシュを読んで拡大 → レイの当て先の場面を作る → スキャナごとに `scan` → `place_markers` が色を塗り替える → バイナリと manifest、正解ファイルを書く → 点数と印の色を表示して終了コード0。エラー(`ConfigError`、`MeshError`、`MarkerPlacementError`、`ExportError`、`RuntimeError`)は `エラー: …` を標準エラーに出して終了コード1。

### ビューアでの位置合わせ

```mermaid
sequenceDiagram
    participant B as Browser
    participant L as loader.js
    participant M as main.js
    participant V as viewer.js
    participant S as session.js
    participant A as align.js
    B->>M: open index.html
    M->>L: loadScans("data")
    L-->>M: scans (positions, colors, intensity)
    M->>V: setScans(scans)
    M->>S: new AlignSession(names)
    loop 3 pairs
        B->>V: tap on a point
        V->>M: onTap
        M->>V: pickPoint(scan, x, y)
        M->>S: pickPoint(scan, point)
    end
    S->>A: fitRigidTransform(moving, base)
    A-->>S: rotation and translation
    S-->>M: applied, errorMm
    M->>V: setTransform(name, transform)
```

テキストの代替:ブラウザが開く → `loadScans` が manifest とバイナリを読む → `PointViewer` が表示 → `AlignSession` が基準と動かすスキャンの対応点を「基準、動かす」の順に3組受け取る → 3組目で `fitRigidTransform`(Kabsch 法)が回転と移動を求め、ずれ(mm)と変換を返す → `PointViewer.setTransform` で動かす。スキャン名は manifest の並びがそのまま `AlignSession` の名前の並びになる。
