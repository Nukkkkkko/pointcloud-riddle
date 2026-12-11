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
