# Spot(牛)のモデルの出典

- 入手元:Keenan Crane's 3D Model Repository(カーネギーメロン大学)
  https://www.cs.cmu.edu/~kmcrane/Projects/ModelRepository/spot.zip
- 取得日:2026-12-02
- 利用条件:CC0 1.0(パブリックドメイン)。zip内の README.txt に、作者(Keenan Crane)が「パブリックドメインに公開する」と書かれている。許可もクレジットも不要。論文で使う場合は出典の引用を検討してほしい、との記載がある。
- このフォルダに置いたもの(zipから取り出しただけで、中身は変更していない):
  - `spot_triangulated.obj`(三角形メッシュ。sha256 `0738b5e8608fed74e5e8c7aa8dd0af97b4b74f9f6cbf7aac84cd7e40b2e44a75`)
  - `spot_texture.png`(テクスチャ 1024x1024。sha256 `cddabbae52a666173e7953e238b88340d285044dc20b36f8ed3f1a41db534fa5`)
- 取得したzipのsha256:`1d4082da4e940f6a4cfdf648fd77e1647ac613c618dbff933f1ba23fad254608`
- モデルを差し替えるときは、`datagen/config.toml` の `[object]` の `mesh` と `texture` を書き換える。
