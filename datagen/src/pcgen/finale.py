"""ステージ4の答えの表記の正規化とハッシュ。

ビューア(site/js/finale.js)の正規化とハッシュと同じ結果になること。
共通の例は tests/fixtures/answer_vectors.json にあり、両方のテストが読む。
"""

from __future__ import annotations

import hashlib
import unicodedata

# 前後から除く空白は、これだけ(str.strip() の既定は、垂直タブや改ページなども除くので使わない)。
STRIPPED = " \t\r\n"


def normalize_answer(text: str) -> str:
    """NFKC にそろえ、半角の空白・タブ・CR・LF だけを前後から除き、小文字にする(Unicode の小文字。JS の toLowerCase と同じ)。"""
    return unicodedata.normalize("NFKC", text).strip(STRIPPED).lower()


def answer_hash(text: str) -> str:
    """正規化した表記の UTF-8 の SHA-256(小文字の16進)。"""
    return hashlib.sha256(normalize_answer(text).encode("utf-8")).hexdigest()
