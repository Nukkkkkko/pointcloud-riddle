# 要件ごとの最後の確認(cross-unit traceability)

`aidlc engine sensor-traceability --stage build-and-test` の出力から作った。この作業は Unit に分けていないので、作った段階はどれもコード生成。

## 判定

自動の確認は fail(作ったファイルが記録されていない要件が5つ:FR7.2、FR8、FR10、NFR8、NFR9)。5つとも、コード生成の対応表(`code-generation/traceability.json`)で、画面や見た目を人が確かめる要件として `Deferred` にしたもの。この段階で、依頼者が実際のブラウザと画像・3Dの窓で確かめ、Met にした(`build-and-test-summary.md` の Target Verification Matrix)。

- FR7.2(行ごとの「戻す」を消した):`site/js/main.js`、`site/index.html` で作った。依頼者が画面で確かめた。
- FR8(中心の点の大きさ):`site/js/viewer.js` で作った。依頼者が画面で確かめた。
- FR10(色の違う組もずれだけで判定):`site/js/stages.js`、`site/js/session.js`(色を入力に持たない)。依頼者が画面で確かめ、Node の結合の確かめでも、色を取り違えた組み方はどれもつながらなかった。
- NFR8(スマホのまね):`site/js/viewer.js`、`site/js/main.js`。依頼者が開発者ツールで確かめた。
- NFR9(画像と3Dの窓):`datagen/trials/it1_views.py`、`it1_view3d.py`(イテレーション1のものを使った)。依頼者が見て確かめた。

ほかの要件は、すべて作ったファイルがある。どの Unit からほかの Unit へ渡したものもない(`handed_off` はない)。

## 要件ごとの対応

| ID | 作ったか | 作った段階 | ファイル |
|---|---|---|---|
| FR1.1 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR1.2 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR1.3 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR1.4 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR2.1 | 作った | code-generation | `datagen/src/pcgen/markers.py` |
| FR2.2 | 作った | code-generation | `datagen/src/pcgen/markers.py` |
| FR3.1 | 作った | code-generation | `datagen/config.toml` |
| FR3.2 | 作った | code-generation | `datagen/config.toml` |
| FR3.3 | 作った | code-generation | `datagen/config.toml` |
| FR3.4 | 作った | code-generation | `datagen/src/pcgen/markers.py` |
| FR3.5 | 作った | code-generation | `datagen/config.toml` |
| FR4.1 | 作った | code-generation | `datagen/src/pcgen/markers.py` |
| FR4.2 | 作った | code-generation | `datagen/src/pcgen/export.py` |
| FR4.3 | 作った | code-generation | `datagen/src/pcgen/export.py` |
| FR5.1 | 作った | code-generation | `datagen/src/pcgen/export.py` |
| FR15.1 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR15.2 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR15.3 | 作った | code-generation | `datagen/src/pcgen/config.py` |
| FR6.1 | 作った | code-generation | `site/js/stages.js` |
| FR7.1 | 作った | code-generation | `site/js/stages.js` |
| FR7.2 | 記録なし(人が確かめる要件。この段階で Met) | code-generation | `site/js/main.js`、`site/index.html` |
| FR8 | 記録なし(人が確かめる要件。この段階で Met) | code-generation | `site/js/viewer.js` |
| FR9.1 | 作った | code-generation | `site/js/pick.js` |
| FR9.2 | 作った | code-generation | `site/js/pick.js` |
| FR10 | 記録なし(人が確かめる要件。この段階で Met) | code-generation | `site/js/stages.js`、`site/js/session.js` |
| FR11 | 作った | code-generation | `site/js/session.js` |
| FR12.1 | 作った | code-generation | `site/js/main.js` |
| FR12.2 | 作った | code-generation | `site/js/stages.js` |
| FR13 | 作った | code-generation | `site/js/session.js` |
| FR14 | 作った | code-generation | `site/js/stages.js` |
| NFR1 | 作った | code-generation | `datagen/config.toml` |
| NFR2 | 作った | code-generation | `datagen/src/pcgen/export.py` |
| NFR3 | 作った | code-generation | `datagen/src/pcgen/cli.py` |
| NFR4 | 作った | code-generation | `datagen/config.toml` |
| NFR5 | 作った | code-generation | `datagen/config.toml` |
| NFR6 | 作った | code-generation | `site/js/stages.js` |
| NFR7 | 作った | code-generation | `.github/workflows/pages.yml` |
| NFR8 | 記録なし(人が確かめる要件。この段階で Met) | code-generation | `site/js/viewer.js`、`site/js/main.js` |
| NFR9 | 記録なし(人が確かめる要件。この段階で Met) | code-generation | `datagen/trials/it1_views.py`、`datagen/trials/it1_view3d.py` |

## 見つかったこと(承認のときに伝える)

- 上の5つは、作ったファイルが対応表に記録されていないので、自動の確認は fail のまま。中身は、依頼者の確かめで Met。
