# 要件の対応の最終確認:イテレーション3と4(ステージ2とステージ3)

`aidlc engine sensor-traceability --stage build-and-test` の出力から作りました(2026-12-11)。もとにしたのは、コード生成の段階の `code-generation-plan.md`、`unit-test-instructions.md`、`code-summary.md` と、対応表 `traceability.json` です。

この作業は Unit に分けていません。そのため、どの要件も、作ったのは「コード生成の段階」1つです。

## 判定

**合格(pass)**です。

- 要件の段階の ID の一覧にある 37 件は、どれもコード生成の段階で作られています。
- 作られていない ID(uncovered)はありません。
- 別の Unit に渡したまま作られていない ID(handed_off)もありません。

## ID ごとの対応

| ID | 作った段階 | 対象のファイル | 判定 |
|---|---|---|---|
| FR1.1 | code-generation | `datagen/src/pcgen/markers.py` | 作られている |
| FR1.2 | code-generation | `datagen/src/pcgen/config.py` | 作られている |
| FR1.3 | code-generation | `datagen/src/pcgen/config.py` | 作られている(下の注を参照) |
| FR2.1 | code-generation | `datagen/src/pcgen/config.py` | 作られている |
| FR2.2 | code-generation | `datagen/src/pcgen/config.py` | 作られている |
| FR3.1 | code-generation | `datagen/src/pcgen/markers.py` | 作られている |
| FR3.2 | code-generation | `datagen/src/pcgen/export.py` | 作られている |
| FR3.3 | code-generation | `datagen/src/pcgen/cli.py` | 作られている |
| FR4.1 | code-generation | `datagen/src/pcgen/export.py` | 作られている |
| FR5.1 | code-generation | `datagen/config.toml` | 作られている |
| FR5.2 | code-generation | `datagen/config.toml` | 作られている |
| FR5.3 | code-generation | `datagen/config.toml` | 作られている |
| FR5.4 | code-generation | `datagen/tests/test_markers_export.py` | 作られている |
| FR6.1 | code-generation | `datagen/src/pcgen/markers.py` | 作られている |
| FR7.1 | code-generation | `datagen/src/pcgen/mesh.py` | 作られている |
| FR7.2 | code-generation | `datagen/src/pcgen/cli.py` | 作られている |
| FR7.3 | code-generation | `datagen/src/pcgen/cli.py` | 作られている |
| FR7.4 | code-generation | `datagen/src/pcgen/cli.py` | 作られている |
| FR8 | code-generation | `datagen/config.toml` | 作られている |
| FR9 | code-generation | `datagen/config.toml` | 作られている |
| FR10.1 | code-generation | `datagen/src/pcgen/pairing.py` | 作られている |
| FR10.2 | code-generation | `datagen/src/pcgen/pairing.py` | 作られている |
| FR10.3 | code-generation | `datagen/tests/test_markers_export.py` | 作られている |
| FR11 | code-generation | `datagen/src/pcgen/export.py` | 作られている |
| FR12.1 | code-generation | `site/js/session.js` | 作られている(説明の文の区切りの直しは `site/js/stages.js`) |
| FR12.2 | code-generation | `site/js/stages.js` | 作られている |
| FR12.3 | code-generation | `site/js/stages.js` | 作られている |
| FR12.4 | code-generation | `site/js/layout.js` | 作られている |
| FR13.1 | code-generation | `site/js/viewer.js` | 作られている |
| FR13.2 | code-generation | `site/js/viewer.js` | 作られている |
| FR14.1 | code-generation | `site/js/stages.js` | 作られている(2つのステージの説明の文を、ビルドとテストの段階で `datagen/config.toml` のひな形にそろえた) |
| FR14.3 | build-and-test | `site/js/stages.js`、`site/js/main.js`、`site/index.html` | 作られている(下の注を参照) |
| FR14.2 | code-generation | `datagen/config.toml` | 作られている |
| FR15 | code-generation | `site/index.html` | 作られている |
| NFR1 | code-generation | `datagen/config.toml` | 作られている |
| NFR2 | code-generation | `datagen/tests/test_markers_export.py` | 作られている |
| NFR3 | code-generation | `datagen/tests/test_pairing.py` | 作られている |
| NFR4 | code-generation | `datagen/src/pcgen/pairing.py` | 作られている |
| NFR5 | code-generation | `construction/code-generation/images/walk-log.md` | 作られている。ビルドとテストの段階で、#38 のあとのデータで通し直した(`construction/build-and-test/images/walk-log.md`) |

## 注

- **FR1.3 が自動の一覧に出ない理由**:FR1.3(S で形をずらす)は、依頼者の直し(2026-12-11)で、要件の段階が終わったあとに足した要件です。そのため、自動の一覧のもとになる、要件の段階の ID の一覧には入っていません。コード生成の対応表(`traceability.json`)には行があり、`datagen/src/pcgen/config.py` で作られています。テストは、データ生成のテスト 11 件です。
- **FR14.3 が自動の一覧に出ない理由**:FR14.3(「表示切替」のスイッチをステージ2から出す)は、ビルドとテストの承認のときの依頼者の直し(2026-12-11)で足した要件です。設定の `intensity_switch`(`datagen/src/pcgen/config.py`、`site/js/loader.js`)と、ステージの流れの `intensitySwitch()`(`site/js/stages.js`)で作り、`stages.test.js`、`loader.test.js`、`test_mesh_config.py` でテストしています。画面はブラウザの通しで確かめました(`images/panel-sheet.png`)。
- **受け入れの条件(AC1〜AC9)**:どう確かめたかは、`build-and-test-summary.md` の Target Verification Matrix にあります。AC6(公開後の実機での確かめ)だけが Unverified で、依頼者の判断でイテレーション6に回しました。
