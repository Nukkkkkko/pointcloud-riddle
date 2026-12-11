# Code Generation Plan Approval

AI-DLC built this plan without asking because plan approval is off for this
piece of work. This file is the record and asks nothing; to look at a plan
before it is built, ask in chat.

## Plan Approval

Built without asking: plan approval is off for this piece of work (set by you).

- Builds: 答えの表記の設定と正規化・ハッシュ、トナカイの点(モデルの色)の公開データへの書き出し、manifest の新しい項目の読み込みと確かめ、ステージ4の流れ(入力欄、判定、全部戻す)、トナカイの点の描画
- Touches: datagen/src/pcgen/(config.py、新しい finale.py、scanner.py、export.py、cli.py)、datagen/config.toml、datagen/trials/it5_reindeer.py、site/js/(新しい finale.js、loader.js、stages.js、viewer.js、main.js)、sit...
- Tests: データ生成のテスト 約15件(設定の検証、正規化とハッシュ、色と書き出し、答えの言葉が出ないこと)と、ビューアのテスト 約20件(正規化とハッシュ、判定、読み込み、ステージ4の流れ)。どれも失敗するテストを先に書く
- Adds: manifest の項目名 `finale`(中に `scans`、`hashes`、`texts`)と、ファイル名 `finale_<スキャン名>.bin`。要件の FR1.3(答えの分からない名前)を満たす名前として、計画で決める

Full plan: aidlc/spaces/default/intents/261211-iteration5-stage4/construction/code-generation/code-generation-plan.md
Test instructions: aidlc/spaces/default/intents/261211-iteration5-stage4/construction/code-generation/unit-test-instructions.md

[Approval Fingerprint]: sha256:v3:150652146cf24c69b0d8d8a62fa172b242d94a99c819ee1be0e6b04473c8a3f9
[Planned Source]: 45327021e2d66e88430964cabbab594dd06d789697d40e7bc619a8dda9a00192


[Answer]: Plan approval off
