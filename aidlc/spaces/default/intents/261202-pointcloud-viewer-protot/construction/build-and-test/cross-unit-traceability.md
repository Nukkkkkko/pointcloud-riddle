# 要件ごとの実装の対応:点群ビューアのPoC

`aidlc engine sensor-traceability --stage build-and-test` の結果から作成。上流:[code-generation-plan.md](../code-generation/code-generation-plan.md)、[unit-test-instructions.md](../code-generation/unit-test-instructions.md)、[code-summary.md](../code-generation/code-summary.md)。

**判定:合格**(未対応の要件なし。ほかの単位に渡したまま作られていない要件もない)

この作業はユニットに分けていない(`poc`)。どの要件も Code Generation の1回の実装で作った。

| ID | 対応 | 作ったステージ | 実装ファイル | 確かめ方 |
|---|---|---|---|---|
| FR1.1 | あり | code-generation | `datagen/src/pcgen/mesh.py` | pytest |
| FR1.2 | あり | code-generation | `datagen/src/pcgen/config.py` | pytest |
| FR1.3 | あり | code-generation | `datagen/src/pcgen/scanner.py` | pytest |
| FR1.4 | あり | code-generation | `datagen/src/pcgen/scanner.py` | pytest |
| FR1.5 | あり | code-generation | `datagen/src/pcgen/scanner.py` | pytest |
| FR1.6 | あり | code-generation | `datagen/src/pcgen/markers.py` | pytest |
| FR1.7 | あり | code-generation | `datagen/src/pcgen/mesh.py` | pytest |
| FR1.8 | あり | code-generation | `datagen/src/pcgen/scanner.py` | pytest |
| FR1.9 | あり | code-generation | `datagen/src/pcgen/export.py` | pytest |
| FR2.1 | あり | code-generation | `site/js/viewer.js` | 手動(ブラウザ)。未確認 |
| FR2.2 | あり | code-generation | `site/js/main.js` | 手動(ブラウザ)。未確認 |
| FR2.3 | あり | code-generation | `site/js/viewer.js` | 手動(ブラウザ)。未確認 |
| FR2.4 | あり | code-generation | `site/js/viewer.js` | 手動(ブラウザ)。未確認 |
| FR2.5 | あり | code-generation | `site/js/viewer.js` | 手動(ブラウザ)。未確認 |
| FR3.1 | あり | code-generation | `site/js/session.js` | node:test(Node) |
| FR3.2 | あり | code-generation | `site/js/session.js` | node:test(Node) |
| FR3.3 | あり | code-generation | `site/js/align.js` | node:test(Node) |
| FR3.4 | あり | code-generation | `site/js/align.js` | node:test(Node) |
| FR3.5 | あり | code-generation | `site/js/session.js` | node:test(Node) |
| FR3.6 | あり | code-generation | `site/js/session.js` | node:test(Node) |
| FR3.7 | あり | code-generation | `site/js/session.js` | node:test(Node) |
| FR4 | あり | code-generation | `.github/workflows/pages.yml` | 設定ファイルの確認のみ。公開は未実施 |
| NFR1 | あり | code-generation | `site/css/style.css` | 手動(スマホ実機)。未確認 |
| NFR2 | あり | code-generation | `site/js/main.js` | 手動(PCブラウザ)。未確認 |
| NFR3 | あり | code-generation | `datagen/config.toml` | 手動(スマホ実機)。未確認 |
| NFR4 | あり | code-generation | `.github/workflows/pages.yml` | 設定と公開フォルダの中身を確認 |
| NFR5 | あり | code-generation | `datagen/src/pcgen/cli.py` | `pcgen` を実行して確認 |

FR3 の自動テストは Node で動かしたもので、操作のルールと計算だけを確かめている。画面でのクリックやタップの操作は、実際のブラウザでは確かめていない。

## 未対応の要件

なし。
