# 要件の対応の確かめ:イテレーション5(ステージ4)

`aidlc engine sensor-traceability --stage build-and-test` の出力(2026-12-12)から書きました。元にしたもの:コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md` と `traceability.json`。

**判定:合格**(対応のない要件は0。この作業は Unit に分けていないので、どれもコード生成の段階が持つ)

| ID | 対応 | 作った段階 | ファイル |
|---|---|---|---|
| FR1.1 | あり | code-generation | `datagen/src/pcgen/scanner.py` |
| FR1.2 | あり | code-generation | `datagen/tests/test_scanner.py` |
| FR1.3 | あり | code-generation | `datagen/src/pcgen/export.py` |
| FR1.4 | あり | code-generation | `datagen/tests/test_markers_export.py` |
| FR2.1 | あり | code-generation | `datagen/src/pcgen/finale.py` |
| FR2.2 | あり | code-generation | `datagen/src/pcgen/export.py` |
| FR2.3 | あり | code-generation | `datagen/src/pcgen/config.py` |
| FR3.1 | あり | code-generation | `datagen/config.toml` |
| FR3.2 | あり | code-generation | `datagen/config.toml` |
| FR4 | あり(依頼者の確かめのあと、欄をパネルの外に出し、クリアのカードと視点の1周を足した) | code-generation、build-and-test | `site/js/stages.js`、`site/js/main.js`、`site/js/viewer.js`、`site/css/style.css` |
| FR5.1 | あり | code-generation | `site/js/finale.js` |
| FR5.2 | あり | code-generation | `site/js/main.js` |
| FR5.3 | あり | code-generation | `tests/viewer/stages.test.js` |
| FR5.4 | あり | code-generation | `tests/viewer/finale.test.js` |
| FR5.5 | あり | code-generation | `site/js/main.js` |
| FR6.1 | あり | code-generation | `site/js/viewer.js` |
| FR6.2 | あり | code-generation | `site/js/viewer.js` |
| FR6.3 | あり | code-generation | `site/js/viewer.js` |
| FR7 | あり | code-generation | `tests/viewer/stages.test.js` |
| FR8 | あり | code-generation | `tests/viewer/loader.test.js` |
| NFR1 | あり | code-generation | `datagen/config.toml` |
| NFR2 | あり | code-generation | `datagen/tests/test_markers_export.py` |
| NFR3 | あり | code-generation | `tests/fixtures/answer_vectors.json` |
| NFR4 | あり | code-generation | `datagen/src/pcgen/cli.py` |
| NFR5 | N/A(コード生成の段階) | code-generation | コード生成では「ブラウザでの通しは Step 18 で行い、ビルドとテストの段階で記録する」とした。この段階で、ヘッドレスの Chromium で通して `images/walk-log.md` に残した |
| NFR6 | あり | code-generation | `site/js/finale.js` |

親の ID(FR1、FR2、FR3、FR5、FR6)は、子の ID で対応しています。受け入れの条件(AC1〜AC9)は自動の一覧に出ないので、`build-and-test-summary.md` の Target Verification Matrix で確かめています。

## 対応のない要件

なし。
