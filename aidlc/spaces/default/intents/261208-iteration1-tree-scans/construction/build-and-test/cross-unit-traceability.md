# 要件ごとの最後の確認(cross-unit traceability)

`aidlc engine sensor-traceability --stage build-and-test` の出力から作った。この作業は Unit に分けていないので、作った段階はどれもコード生成。

## 判定

自動の確認は fail(作ったファイルが記録されていない要件が2つ:FR12、FR13)。ただし、2つとも、作るものではなく人が確かめる要件で、この段階で依頼者が確かめて Met にした(`test-results.md` の Target Verification Matrix)。ほかの要件は、すべて作ったファイルがある。

## 要件ごとの対応

| ID | 作ったか | 作った段階 | ファイル |
|---|---|---|---|
| FR1.1 | 作った | code-generation | `datagen/config.toml` |
| FR1.2 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR1.3 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR1.4 | 作った | code-generation | `datagen/config.toml` |
| FR1.5 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR1.6 | 作った | code-generation | `datagen/config.toml` |
| FR2.1 | 作った | code-generation | `datagen/src/pcgen/mesh.py` |
| FR2.2 | 作った | code-generation | `datagen/src/pcgen/mesh.py` |
| FR3 | 作った | code-generation | `datagen/src/pcgen/scanner.py` |
| FR4 | 作った | code-generation | `datagen/src/pcgen/scanner.py` |
| FR5 | 作った | code-generation | `datagen/src/pcgen/scanner.py` |
| FR6 | 作った | code-generation | `datagen/src/pcgen/scanner.py` |
| FR7 | 作った | code-generation | `datagen/src/pcgen/scanner.py` |
| FR8 | 作った | code-generation | `datagen/src/pcgen/cli.py` |
| FR9 | 作った | code-generation | `datagen/src/pcgen/export.py` |
| FR10 | 作った | code-generation | `datagen/src/pcgen/export.py` |
| FR11 | 作った | code-generation | `datagen/src/pcgen/export.py` |
| FR12 | 記録なし | (build-and-test で人が確認) | ビューアは変えていない。依頼者が手元のブラウザで確かめた |
| FR13 | 記録なし | (build-and-test で人が確認) | 画像のスクリプト `datagen/trials/it1_views.py`、3Dの `datagen/trials/it1_view3d.py`。依頼者が了承した |
| NFR1 | 作った | code-generation | `datagen/tests/test_markers_export.py` |
| NFR2 | 作った | code-generation | `datagen/tests/test_markers_export.py` |
| NFR3 | 作った | code-generation | `datagen/src/pcgen/cli.py` |
| NFR4 | 作った | code-generation | `datagen/tests/test_scanner.py` |
| NFR5 | 作った | code-generation | `datagen/pyproject.toml` |
| NFR6 | 作った | code-generation | `.github/workflows/pages.yml` |
| NFR7 | 作った | code-generation | `package-lock.json` |
| NFR8 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| NFR9 | 作った | code-generation | `datagen/config.toml` |

## 作ったファイルの記録がないもの

- FR12、FR13:コード生成の `traceability.json` で `Deferred`(人の確認をこの段階に回した)。別の Unit に渡したものではない。
