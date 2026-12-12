# Reverse Engineering Timestamp

## Run Record

- Date: 2026-12-09
- Commit: 11614a82186c69355697c50d79479a726ad719ac

範囲は、リポジトリ全体(`./`)の full スキャン(イテレーション2の準備として、前の保管庫を全面的に置き換えた)。AI-DLC 本体(`.claude/`、`aidlc/`)、生成データ(`site/data/`、`datagen/out/`)、依存・キャッシュ(`node_modules/`、`datagen/.venv/`、`__pycache__/` など)は開いていない。大きなモデルと画像(`.obj`、`.mtl`、`.png`)の中身、`datagen/trials/` の本文、`site/css/style.css` の本文は読んでおらず、名前と冒頭の説明だけ。

## Scope of Analysis

```yaml
scope_version: 1
kind: full
intent: iteration2-stage1
fingerprint: 0c0605dc65925f60fde6df770ab968948b46f3d4
analyzed:
  paths:
    - ./
  components:
    - pcgen.cli
    - pcgen.config
    - pcgen.mesh
    - pcgen.scanner
    - pcgen.markers
    - pcgen.export
    - config.toml
    - datagen-tests
    - viewer.loader
    - viewer.main
    - viewer.viewer
    - viewer.session
    - viewer.align
    - site-shell
    - viewer-tests
    - pages-workflow
shallow:
  paths:
    - datagen/assets/
    - datagen/trials/
    - docs/images/
    - site/css/
```
