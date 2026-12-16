## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-11T04:06:08Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | datagen/src/pcgen/config.py > parse_config の `finale=... if "finale" in data else None`(と site/js/loader.js > loadScans の古い形式の確かめ) | データ生成では `[finale]` を書かなくてもよい(`test_finale_is_optional_and_its_items_are_parsed` がそれを確かめている)が、そのときの manifest には `finale` がなく、ビューアは「古い形式です…データを作り直してください」で断る。作り直しても同じ設定では直らないので、文が誤りになる。データ生成とビューアで、`finale` が要るかどうかの決まりが食い違っている。 | どちらかにそろえる。いちばん小さいのは、設定の `[finale]` を必須にして、ないときは項目名を含む `ConfigError` にする(テスト `test_finale_is_optional...` もそれに合わせる)。省けるままにするなら、ビューアは `finale` がないときに答えの欄を出さずに動くようにする。 | New |
| R-02 | Minor | datagen/src/pcgen/export.py > write_scans の `manifest["finale"]["hashes"]` | 答えのハッシュは、ソルトなしの SHA-256 で、短い既知の言葉(例:`reindeer` の `6e84cef3…153e`)なので、ハッシュの値を検索したり、辞書の言葉を試したりすれば、すぐ答えが分かる。要件の FR2.2(ハッシュだけを書く)どおりの実装で、Q2 で選んだ形だが、「開発者ツールで見ても答えは読めない」は、ハッシュをそのまま眺めた場合に限った話になる。 | 実装はこのままでよい。この限界(ハッシュは検索や総当たりで分かる)を、依頼者が承知していることを、ビルドとテストの段階で docs/concept.md の「答えの入力」に1行残す。強めたいときだけ、公開のソルトを足して検索で引けないようにする(総当たりは防げない)。 | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `uv run --project datagen pytest datagen/tests -q` | `328 passed in 8.78s` | コードのまとめの 328 件と一致。既定の設定の結合テストで、finale の点数(Red 8,692、Green 6,135、Blue 2,046)、座標と反射強度が外した点と同じこと、色がテクスチャの色であることを確かめている。 |
| `uv run --no-project --with nodejs-wheel node --test 'tests/viewer/*.test.js'` | `ℹ tests 105` / `ℹ pass 105` / `ℹ fail 0` | コードのまとめの 105 件と一致。共通の例(17件)の正規化とハッシュ、判定の4つの結果、空の確かめが Web Crypto より先、ステージの流れ(FR4、FR5.2、FR5.3、FR7)、読み込みの断り方(FR8、AC8)を確かめている。 |
| `uv run --project datagen ruff check datagen`(と `ruff format --check`) | `All checks passed!` / `27 files already formatted` | 問題なし。 |
| `uv run --no-project --with nodejs-wheel npm run lint`(と `npm run format:check`) | eslint のエラーなし / `All matched files use Prettier code style!` | 問題なし。 |
| `rm -rf site/data && uv run --project datagen pcgen --config datagen/config.toml --out site/data --ground-truth datagen/out/ground_truth.json` | 終了 0、`real 0m2.172s`。`finale_Red.bin` 139,072 バイト(=8,692×16)、`finale_Green.bin` 98,160(=6,135×16)、`finale_Blue.bin` 32,736(=2,046×16) | FR1、FR1.4 の点数と形式どおり。生成時間は約2.1秒の1.2倍(約2.5秒)に収まる(NFR4)。manifest の `finale` は `scans`、`hashes`(3つ。共通の例の値と一致)、`texts` だけ。ステージ2の `cleared` は「ステージ2クリア。」(FR3.1)。 |
| `grep -rilaE 'reindeer\|トナカイ\|となかい\|ﾄﾅｶｲ' site/` | 一致なし(終了 1) | 作ったデータ、HTML、CSS、JavaScript とそのコメントに、答えの言葉は入っていない(NFR2、AC5)。 |
| Python と JavaScript の小文字化の食い違いの試し(`ΑΣ`、`İ`、`ẞ`、`ﬃ`、`Ⅻ` を NFKC のあと小文字に) | 両方とも `ας`、`i̇`、`ß`、`ffi`、`xii` | 共通の例の外の文字でも、正規化は一致した(FR5.1)。 |

**確かめたこと(指摘にしなかったもの)**

- FR6.1:トナカイの点は各スキャンの `group` に足すので、表示の欄の `setVisible`(`group.visible`)に従う。FR6.2:`entry.layers` に入るので `setColorMode` と `setPointSize` に従う。FR6.3:当たりの判定は `entry.points` だけに `intersectObject` するので、トナカイの点は選ばれない。
- FR4:`.answer { display: flex }` があっても、style.css の `[hidden] { display: none !important; }` で隠れる。
- FR5.4、NFR6:`judgeAnswer` は空の確かめを Web Crypto の確かめより先に行い、`digest` の例外も `unavailable` にして黙らない。判定を待つ間に全部戻したときは `flow.resets` の比べで、欄が閉じたあとの結果は `flow.answer` の false で捨てる。
- FR5:変換中の Enter は、`isComposing`、compositionstart〜compositionend(フラグは次のタスクで下ろす)、`keyCode 229`、`repeat` で除く。画面の文は `textContent` で入れるので、manifest の文が HTML として解釈されることもない。
- AC7(実際の日本語入力)は、計画どおりビルドとテストの段階で依頼者が確かめる。ここでは動かしていない。

### Summary

要件の FR1〜FR8 と NFR1〜NFR6 は、コードとテストで追え、テスト(pytest 328件、node 105件)、リンター、生成時間、`site/` の grep がどれも通った。指摘は Minor の2つだけで、`[finale]` を省いたときのデータ生成とビューアの食い違いと、ソルトなしのハッシュの限界を記録しておくことである。
