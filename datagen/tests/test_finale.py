"""答えの表記の正規化とハッシュ(finale.py)のテスト。Python と JavaScript で同じ例(tests/fixtures/answer_vectors.json)を使う。"""

import json
from pathlib import Path

import pytest

from pcgen.finale import answer_hash, normalize_answer

VECTORS = json.loads(
    (Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "answer_vectors.json").read_text("utf-8")
)["cases"]


@pytest.mark.parametrize("case", VECTORS, ids=[c["name"] for c in VECTORS])
def test_normalize_and_hash_match_the_shared_vectors(case):
    # FR2.1、FR2.2、AC6: NFKC → 前後の空白を除く → 小文字、の結果と、その UTF-8 の SHA-256 が、共通の例のとおり。
    assert normalize_answer(case["input"]) == case["normalized"]
    assert answer_hash(case["input"]) == case["sha256"]


@pytest.mark.parametrize("space", [" ", "\t", "\r", "\n"])
def test_only_ascii_space_tab_cr_and_lf_are_stripped_from_the_ends(space):
    # FR2.1: 除くのは半角の空白、タブ、CR、LF だけ。前後のどちらからも除く。
    assert normalize_answer(f"{space}x{space}") == "x"


# 垂直タブ、改ページ、ゼロ幅の空白(U+200B)、BOM(U+FEFF)
@pytest.mark.parametrize("other", [chr(0x0B), chr(0x0C), chr(0x200B), chr(0xFEFF)])
def test_other_whitespace_like_characters_are_kept(other):
    # FR2.1: 垂直タブ、改ページ、ゼロ幅の空白、BOM は、除く空白に入らない(str.strip() の既定の空白とは違う)。
    assert normalize_answer(f"{other}x") == f"{other}x"


def test_hash_is_the_sha256_of_the_normalized_text_in_lowercase_hex():
    # FR2.2: 正規化した表記の UTF-8 の SHA-256 を、小文字の16進64桁で持つ。違う表記でも、正規化して同じならハッシュも同じ。
    digest = answer_hash("トナカイ")
    assert len(digest) == 64 and digest == digest.lower()
    assert answer_hash("ﾄﾅｶｲ") == digest
    assert answer_hash("となかい") != digest  # ひらがなとカタカナは別
