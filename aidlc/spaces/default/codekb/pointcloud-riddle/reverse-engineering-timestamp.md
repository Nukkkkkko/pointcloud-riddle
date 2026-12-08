# Reverse Engineering Timestamp

## Run Record

- Date: 2026-12-08
- Commit: 037ea893bdb1f9fb39fce1819586fe56201a5b40

範囲は、リポジトリ全体(`./`)の full スキャン。AI-DLC 本体(`.claude/`、`aidlc/`)、生成データ(`site/data/`、`datagen/out/`)、依存・キャッシュ(`datagen/.venv/` など)は開いていない。大きなモデルと画像(`.obj`、`.png`)は名前のみ棚卸し。

## Scope of Analysis

```yaml
scope_version: 1
kind: full
intent: iteration1-tree-scans
fingerprint: 9bf6b6d1bc25131141eaeda913b5e9f49ac8c1eb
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
    - assets
    - datagen-tests
    - datagen-trials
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
    - docs/images/
    - site/css/
```
