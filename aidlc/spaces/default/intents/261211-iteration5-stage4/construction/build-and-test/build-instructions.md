# ビルドの手順:イテレーション5(ステージ4)

元にしたもの:コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md`。

手順はイテレーション3と同じです(前もって要るもの、依存の入れ方、テストと検査のコマンド、ビューアの開き方は README と、イテレーション3の `build-instructions.md` にあります)。この作業で変わったのは、作るデータの中身だけです。

## データを作る(ビルド)

```bash
rm -rf site/data
uv run --project datagen pcgen --config datagen/config.toml --out site/data --ground-truth datagen/out/ground_truth.json
```

## ビルドが正しくできたことの確かめ方

- 終了コードが0で、ログの値がイテレーション3と同じ(鼻の点 Red 0・Green 55・Blue 36、偽の組み方のずれの最小 ステージ1 7.7 mm・ステージ2 11.9 mm)。
- `site/data/` に、`manifest.json`、`scan_*.bin` の3つに加えて、トナカイの点の `finale_Red.bin`(139,072 バイト = 8,692 点 × 16)、`finale_Green.bin`(98,160 = 6,135 × 16)、`finale_Blue.bin`(32,736 = 2,046 × 16)がある。
- `manifest.json` の `finale` に、`scans`(名前、ファイル、点数)、`hashes`(64桁の16進が3つ)、`texts`(画面の文5つ)がある。ステージ2の `cleared` は「ステージ2クリア。」。
- `site/` を grep して、答えの言葉が出てこない(`grep -rilaE 'reindeer|トナカイ|となかい|ﾄﾅｶｲ' site/` が何も出さずに終了コード1)。

## よくあるつまずき(この作業で増えたもの)

| 症状 | 原因と直し方 |
|---|---|
| `pcgen` が `finale` の項目名を含むエラーで止まる | `[finale]` の受け付ける表記が空・重なる、画面の文が空か答えの言葉を含む、テクスチャのファイルがない。エラーの項目を直す |
| ビューアが「古い形式です」と出す | 前のイテレーションのデータが残っている。上の手順で作り直す。設定から `[finale]` を消した場合も同じ文になる(下の「残っていること」の R-01) |
| 答えると「このページでは答えを判定できません」と出る | https でも localhost でもない所(LAN の IP の http など)で開いている。Web Crypto が使えない。localhost か https で開く |
