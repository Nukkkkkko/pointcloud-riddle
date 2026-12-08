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

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

<!-- Project-specific specialisation. -->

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
