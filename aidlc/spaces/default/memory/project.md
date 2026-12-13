# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance.
> Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

<!-- Project-specific specialisation. Example: -->
<!-- This monorepo requires package-scoped branch names and a package owner -->
<!-- review in addition to the team's normal merge policy. -->
<!-- A project that merges into another branch than team.md names says so on its own line, read before team.md's: -->
<!-- - **Integration branch**: develop -->

- ALWAYS 段階が承認されたら、次の段階に進む前に、その段階の成果物をコミットする。コミットメッセージには docs: や feat: などの prefix を付ける (learned 2026-12-02) <!-- cid:261202-pointcloud-viewer-protot:requirements-analysis:a82a0544c141f0cde15f1f07b45175c4cd5d5b43dcdcd3e1b7129469ef393a7b -->

- ALWAYS develop へのプルリクエストは、基本的に段階ごとに作る。コードの差分は400行前後を目安にし、超えそうなら分ける。AI-DLC の記録と lock ファイルは .gitattributes で差分を折りたたむ。 (learned 2026-12-08) <!-- cid:261208-iteration1-tree-scans:build-and-test:3d291ed27fc404cb908f924015c440c89f6d1bdef351f3ec50972d0f2a67b006 -->

- ALWAYS コード生成では、計画の手順や要件ごとに、なるべく細かい単位でコミットし、コミットのたびにプッシュまでしておく。 (learned 2026-12-09) <!-- cid:261208-iteration1-tree-scans:build-and-test:04598e6fb782397af530604569cc8ab15eb8c301442d8ee92e1a9df48161d5fd -->

- ALWAYS 実装するときと、コードをレビューするときは、ponytail のスキルを使い、コードを減らすように努める。 (learned 2026-12-09) <!-- cid:261208-iteration1-tree-scans:build-and-test:197946994201793943a8b8479f41a2a7428e4a74e3a285fdc5361aec36e6248d -->

- ALWAYS コードのレビューは、実装とテストを別々のエージェントでレビューする。テストのレビューには test-review のスキルを使う。 (learned 2026-12-09) <!-- cid:261208-iteration1-tree-scans:build-and-test:b7324c508ca93ab4e3cfbaa975033041547869ec2c0487119967d3931f2c00f1 -->

- ALWAYS コードのレビューは、3つを別々のサブエージェントで行う。code-review(実装とテストの両方。要件を満たしているか)、ponytail(実装とテストの両方。冗長さ)、test-review(テスト)。ponytail だけでレビューを済ませない。この決まりは、前の「実装とテストを別々のエージェントでレビューする」の決まりを置き換える。 (learned 2026-12-09) <!-- cid:261208-iteration1-tree-scans:build-and-test:1e95ebbcb3323c1a0f9be9f5bb78e691680f59fada5b67dfe342845c90108c93 -->

- ALWAYS コミットは細かい単位で手元に積み、プッシュはある程度たまった区切りのタイミングで行う。プッシュの前に、それまでのコミットを見直し、同じ話題のコミット(例:決まりの追加が続いたもの)は、1つのコミットが大きくなりすぎない範囲でまとめてからプッシュする。この決まりは、前の「コミットのたびにプッシュまでしておく」を置き換える。 (learned 2026-12-09) <!-- cid:261208-iteration1-tree-scans:build-and-test:6f58dd531bd9400e12a506b37b6321a84951b710fd9b966ebbd803ba76a9545b -->

- ALWAYS イテレーションの作業は poc の計画で立て、この作業に限ってレビューを adversarial、テストの量を standard、コード計画の承認を on にする。目的の確認(intent-capture)は、docs/progress.md と docs/concept.md から読み取れることを1つの質問にまとめて確かめ、さらに詰める必要がある点だけをやり取りする短い形にし、最後に全体の内容を見せて承認を受ける。 (learned 2026-12-09) <!-- cid:261209-iteration2-stage1:intent-capture:55d21c0be409651acc050c3134dc3d03e814fd5b4ab9266efbbdd1d78c633cc7 -->

- ALWAYS develop へのプルリクエストは、少なくとも「要件(目的の確認から要件の分析まで)」と「実装(コード計画、実装、テスト、ビルド、デプロイ)」の区切りで分けて出す。要件の分は、要件の分析が承認されたら、実装に入る前に出す。実装の中は、コードの修正なども入るので、変更400行前後を目安にさらに分けて出す。この決まりは、前の「develop へのプルリクエストは、基本的に段階ごとに作る」の分け方を置き換える。 (learned 2026-12-09) <!-- cid:261209-iteration2-stage1:code-generation:398e2b34b416e2fca134eb7507e5e1b7e672af153d93f187b03cd53b3ab170fb -->

- ALWAYS develop へのプルリクエストを重ねて出すときも、どのプルリクエストも単独でテストが通る形に分ける。テストを先に書いたコミットの区切りで切って途中で落ちる形にはせず、中身のつながり(古いものを消す→設定→処理→書き出し など)で切り、要るなら最小のつなぎのコードを入れる。重ねたプルリクエストは CI が走らないので、各ブランチの先頭でテストを手元で走らせてからプッシュする。 (learned 2026-12-09) <!-- cid:261209-iteration2-stage1:code-generation:3fd9d8a94591bd2dcad4c5c03154b6b9262d0be1a00e6d90d043c17310a640d3 -->

- ALWAYS イテレーションの作業は「要件の分析(requirements-analysis)→ コード生成(code-generation)→ ビルドとテスト(build-and-test)」の3段階で立て、レビューを adversarial、テストの量を standard、コード計画の承認を off にする。目的の確認(intent-capture)の段階は立てず、docs/progress.md のそのイテレーションの節(伝える文、決めること、タスク、確かめること)を目的として使う。エンジンが外せない段階は、progress.md の内容を写すだけの最小の形で通す。決めることは、候補の絵や数値と一緒に、1回の質問にまとめて出す。この決まりは、前の「イテレーションの作業は poc の計画で立て…」の決まりを置き換える。 (learned 2026-12-10)

- ALWAYS レビューで Major 以上の指摘が出たら、依頼者に聞く前に直し、直した状態で見せる。先に聞くのは、直すと要件や企画の決めごとが変わる場合だけ。 (learned 2026-12-10)

- ALWAYS AI-DLC の記録(計画、要件の対応表、テスト結果など)は、直すたびに書き直さず、段階の終わりに1回、実装に合わせる。ビルドの手順書、テストの手順書、コードのまとめは、エンジンが求めない限り書かない(コマンドは README にある)。コード生成からあとは、記録を対応するコードのプルリクエストに入れ、文書だけのプルリクエストを作らない。 (learned 2026-12-10)

- ALWAYS プルリクエストは、できた区切りごとに順に出し、最後にまとめて出さない。説明には「レビューで確かめたこと」と「依頼者に見てほしい所」を分けて書く。重ねたプルリクエストでも CI が走るようにした(2026-12-10)が、プッシュの前に手元でテストを走らせるのは続ける。 (learned 2026-12-10)

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

<!-- Project-specific specialisation. -->

- ALWAYS 点群の見た目を依頼者に確かめてもらうときは、決まった視点の画像だけでなく、正解の変換で重ねた点群を3Dの窓で回して見られるようにする。 (learned 2026-12-08) <!-- cid:261208-iteration1-tree-scans:build-and-test:991404ec440200953df2ca4430db5fb0ade5abdb02ff6114cae094914cc83200 -->

- Methodology: custom <!-- learned 2026-12-09 --> <!-- cid:261209-iteration2-stage1:code-generation:2e8fe93dbe86c0f76923a362bfc8979844333a1044fb1e8dcfe9735fe6e517cc -->

- Ordering: 自動テストできる部品(設定の検証、点群の加工と確かめ、書き出しと読み込みの検証、段の流れ、点の選び方、判定の規則など)は、失敗するテストを先に書き、通る最小の実装を書き、テストが通ったまま整える。手で確かめる部分(描画と画面、使い捨ての試しのスクリプト、見た目)は実装してから、依頼者が手で確かめる。余裕ができたら、手で確かめている部分の自動テストを広げる。 <!-- learned 2026-12-09 --> <!-- cid:261209-iteration2-stage1:code-generation:07e28ca765dc92258538bca63ce798e2d5fdf6318715ea8fa154edf93dd68b45 -->

- ALWAYS 依頼者に手での確かめを頼む前に、Claude が実際のブラウザでビューアを開き、その段を最初から最後まで通して確かめる。自動で通せない操作は、画面の画像を撮って確かめる。 (learned 2026-12-10)

## Guard Policy

<!-- Project-specific. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

<!-- Project-specific specialisation. -->

## Code Style

<!-- Project-specific specialisation. -->

## Tech Stack

<!-- Technology choices locked for this project. -->

## Decided

<!-- Decisions made in earlier stages that should not be re-asked. -->
<!-- Format: DECIDED: [decision] (Stage [slug], [date]) -->

## Scope Overrides

<!-- Custom scope rules for this project. -->

## Forbidden

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - NEVER [behavior] (affirmed [date]) -->
<!-- Example: - NEVER throw exceptions across service layer boundaries (affirmed 2026-05-17) -->

## Mandated

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - ALWAYS [behavior] (affirmed [date]) -->
<!-- Example: - ALWAYS use Result<T,E> for fallible operations in service layer (affirmed 2026-05-17) -->

## Corrections

<!-- Project-specific corrections from human feedback. -->
<!-- Format: NEVER/ALWAYS [behavior] (learned [date]) -->
- ALWAYS 会話(チャットのメッセージ、質問、進み具合の報告)も、成果物も、日本語で書く。Conversation language: Japanese (learned 2026-12-08) <!-- cid:261208-iteration1-tree-scans:intent-capture:737425114b75c46349cb1eefb97c342bf6e59525c5be637659420bf4493cb86b -->
- ALWAYS 仮の値(角度、乱数の種、色、揺らし幅など)は、コードに埋め込まず設定ファイルの値として持ち、あとからコードを直さずに差し替えられるようにする。 (learned 2026-12-08) <!-- cid:261208-iteration1-tree-scans:requirements-analysis:b87449233ddf1ffbf0d641ae24cd20390d79f8ebc1d4274322c0dfad09d2ec03 -->
- ALWAYS 画面に出す言葉(説明の文、クリアの文など)では、「段」ではなく「ステージ」を使う。「段」は直訳すぎるため。コードの名前やコメント、作業の記録の「段」は変えなくてよい。 (learned 2026-12-10) <!-- cid:261210-iteration3-stage2-3:requirements-analysis:2349a1a8a65fbda92e6edc45fdf11663a4956d24464cc76d84064106d61302da -->
