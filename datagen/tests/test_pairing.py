"""偽の組み方の確かめ(pairing.py)のテスト。小さな手組みの点と、設定の代わりの小さな入れ物で確かめる。"""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pcgen.pairing import (
    MIN_TRIANGLE_ANGLE_DEG,
    PairingError,
    check_pairings,
    mean_error_mm,
    min_triangle_angle_deg,
    pairing_sides,
    worst_pairing,
)

# 正方形の4つの角。3つの角の組は、どれも直角二等辺三角形(最小の角は45°)。
SQUARE = {"p": (1.0, 1.0, 0.0), "q": (-1.0, 1.0, 0.0), "r": (-1.0, -1.0, 0.0), "s": (1.0, -1.0, 0.0)}
# どの3点の三角形も、辺の長さがすべて違う(取り違えた組み方は、どれも重ならない)。
GENERIC = {"p": (0.0, 0.0, 0.0), "q": (1.0, 0.0, 0.0), "r": (0.3, 0.9, 0.0), "s": (0.5, 0.4, 0.7)}
SESSION_JS = Path(__file__).resolve().parents[2] / "site" / "js" / "session.js"


def points(table, names=None):
    return {name: np.array(table[name]) for name in names or table}


def test_min_triangle_angle_gives_the_known_angles():
    # 直角二等辺三角形は45°、正三角形は60°、ほぼ一直線は1°未満。
    assert min_triangle_angle_deg([(0, 0, 0), (1, 0, 0), (0, 1, 0)]) == pytest.approx(45.0)
    assert min_triangle_angle_deg([(0, 0, 0), (1, 0, 0), (0.5, 3**0.5 / 2, 0)]) == pytest.approx(60.0)
    assert min_triangle_angle_deg([(0, 0, 0), (1, 0.005, 0), (2, 0, 0)]) < 1.0


def test_mean_error_matches_the_viewer_align_case():
    # R-09: ずれの計算(Kabsch)は、ビューアのテストと同じ正解(tests/fixtures/align-case.json)に合う。
    path = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "align-case.json"
    for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
        assert mean_error_mm(case["moving"], case["base"]) == pytest.approx(case["error_mm"], abs=1e-6), case["name"]


def test_the_angle_limit_is_the_one_the_viewer_uses():
    # FR10.1: ビューアが一直線として断る角(session.js の MIN_TRIANGLE_ANGLE_DEG)と同じ。変えたら、両方を揃える。
    viewer = re.search(r"MIN_TRIANGLE_ANGLE_DEG = (\d+(?:\.\d+)?)", SESSION_JS.read_text(encoding="utf-8"))
    assert viewer is not None and float(viewer.group(1)) == MIN_TRIANGLE_ANGLE_DEG


def test_worst_pairing_finds_a_wrong_pairing_that_fits_exactly_and_names_it():
    # FR10、FR10.1: 正方形の角は、90°回しても重なる。正しい組み方(同じ印どうし)でないのに、ぴったり合う組み方がある。
    error, base_names, moving_names = worst_pairing(points(SQUARE), points(SQUARE, "pqr"))
    assert error == pytest.approx(0.0, abs=1e-6)
    assert base_names != moving_names


def test_worst_pairing_returns_the_error_of_the_pairing_it_names_and_never_the_right_one():
    # FR10.1、FR10.2: 返すずれは、返す組み方を、ビューアと同じ求め方で重ねた値。同じ印どうし(正しい組み方)は数えない
    # (数えるとずれは0になる)。基準と動かすが同じ3つの印だけでも、同じ印どうしの組み方は除く。
    for base, moving in ((points(GENERIC), points(GENERIC, "pqr")), (points(GENERIC, "pqr"), points(GENERIC, "pqr"))):
        error, base_names, moving_names = worst_pairing(base, moving)
        assert error > 10 and base_names != moving_names
        assert error == pytest.approx(mean_error_mm([moving[n] for n in moving_names], [base[n] for n in base_names]))


def test_three_points_on_a_line_are_left_out_on_either_side():
    # FR10.1: ビューアが一直線として断る3点(最小の角が10°未満)は、組み方に入れない(どちらの側でも)。
    line = {"p": (0.0, 0.0, 0.0), "q": (1.0, 0.0, 0.0), "r": (2.0, 0.0, 0.0), "s": (0.0, 1.0, 0.0)}
    assert worst_pairing(points(line), points(line, "pqr")) is None  # 動かす側の3点が一直線
    assert worst_pairing(points(line, "pqr"), points(line)) is None  # 基準の側の3点が一直線


@pytest.mark.parametrize(("angle", "left_out"), [(9.9, True), (10.1, False)])
@pytest.mark.parametrize("side", ["base", "moving"])
def test_a_triangle_is_left_out_just_under_10_degrees_and_kept_just_over(side, angle, left_out):
    # FR10.1: 境目。最小の角が 10° 未満の三角形は除き、10° を超えれば組み方に入れる(基準の側でも、動かす側でも)。
    # 直角三角形(最小の角が angle)と、どれも30°以上の三角形(GENERIC)を、反対の側に置く。
    triangle = {"a": (0.0, 0.0, 0.0), "b": (1.0, 0.0, 0.0), "c": (1.0, np.tan(np.radians(angle)), 0.0)}
    assert min_triangle_angle_deg(list(triangle.values())) == pytest.approx(angle)
    other = {name: GENERIC[name] for name in "pqr"}
    base, moving = (triangle, other) if side == "base" else (other, triangle)
    assert (worst_pairing(points(base), points(moving)) is None) is left_out


def stub_config(stages, markers, switch_from=None, intensity_only=()):
    """設定の代わり。stages は (基準, 動かす, 境の値)、markers は印の名前 → (中心, 中心の点があるスキャン)。

    switch_from は、表示切替を出す最初のステージの番号(0から。None は出さない)。intensity_only は、反射強度だけの印の名前。
    """
    return SimpleNamespace(
        stages=[
            SimpleNamespace(base=b, moving=m, threshold_mm=t, intensity_switch=i == switch_from)
            for i, (b, m, t) in enumerate(stages)
        ],
        markers=[
            SimpleNamespace(name=name, center=center, intensity=250 if name in intensity_only else None)
            for name, (center, _) in markers.items()
        ],
    ), {name: {scan: np.zeros(3) for scan in scans} for name, (_, scans) in markers.items()}


def generic_markers(scans="ABC"):
    return {name: (GENERIC[name], scans) for name in GENERIC}


def test_check_pairings_stops_with_the_threshold_of_the_stage_that_is_too_close():
    # FR10: 境の値はステージごと。ステージ1は小さい境の値で通り、ステージ2は大きい境の値(最小の2倍より大きい)で止まる。
    # ステージ2の組み方を、ステージ2の名前で示す(ステージ1の境の値で調べると通ってしまう)。
    minimum, _, _ = worst_pairing(points(GENERIC), points(GENERIC))
    small, large = minimum / 4, minimum
    config, centers = stub_config([("B", "C", small), ("C", "A", large)], generic_markers())
    with pytest.raises(PairingError) as error:
        check_pairings(config, centers)
    assert re.search(
        rf"ステージ2.*境の値 {large:g} mm の2倍.*基準 (\w, ){{2}}\w に、動かす (\w, ){{2}}\w を順に", str(error.value)
    )


def test_check_pairings_accepts_exactly_twice_the_threshold_and_stops_just_under():
    # FR10: 境目。最小が境の値の2倍ちょうどなら通り(最小を返す)、それより少しでも小さければ止まる。
    minimum, _, _ = worst_pairing(points(GENERIC), points(GENERIC))
    config, centers = stub_config([("B", "C", minimum / 2)], generic_markers())
    assert check_pairings(config, centers) == [pytest.approx(minimum)]
    config, centers = stub_config([("B", "C", minimum / 2 + 0.001)], generic_markers())
    with pytest.raises(PairingError, match=r"ステージ1.*基準 (\w, ){2}\w に、動かす (\w, ){2}\w を順に"):
        check_pairings(config, centers)


def test_check_pairings_gives_none_for_a_stage_with_no_pairing():
    # 印が2つしかなければ、3つの組み方はない。止めずに、最小は None。
    config, centers = stub_config([("B", "C", 1.0)], {name: (GENERIC[name], "BC") for name in "pq"})
    assert check_pairings(config, centers) == [None]


def test_stage_2_takes_the_linked_scans_as_the_base_and_counts_a_marker_once():
    # FR10.1: ステージ2の基準の側は、ステージ1でつないだBとCの組。同じ印がBとCの両方に写っても、1つと数える。
    # 中心の点のない印(m5)は入らない。位置は印の中心(共通の座標)。
    markers = {
        "m1": ((0.0, 0.0, 0.0), "BC"),
        "m2": ((1.0, 0.0, 0.0), "C"),
        "m3": ((2.0, 0.0, 0.0), "B"),
        "m4": ((3.0, 0.0, 0.0), "AC"),
        "m5": ((4.0, 0.0, 0.0), ""),  # center_point = false の印
    }
    config, centers = stub_config([("B", "C", 1.0), ("C", "A", 1.0)], markers)
    (b1, m1), (b2, m2) = pairing_sides(config, centers)
    assert (sorted(b1), sorted(m1)) == (["m1", "m3"], ["m1", "m2", "m4"])
    assert (sorted(b2), sorted(m2)) == (["m1", "m2", "m3", "m4"], ["m4"])
    assert np.allclose(b2["m3"], (2.0, 0.0, 0.0))


def test_an_intensity_only_marker_counts_from_the_stage_that_shows_the_intensity_switch():
    # 依頼者の希望(2026-12-14)で、反射強度だけのダミーを、ステージ1でつなぐ2つのスキャン(B と C)の両方に写る所にも置く。
    # 反射強度だけの印は、表示切替が出るステージ(ここではステージ2)からしか選べないので、それより前のステージの組み方には入れない
    # (入れると、同じ印どうしの、ずれのない組み方ができて止まる)。表示切替は、済んだあとも出したままなので、ステージ3にも入る。
    markers = {"m1": ((0.0, 0.0, 0.0), "BC"), "m2": ((1.0, 0.0, 0.0), "BC"), "m3": ((2.0, 0.0, 0.0), "A")}
    stages = [("B", "C", 1.0), ("C", "A", 1.0), ("B", "D", 1.0)]
    config, centers = stub_config(stages, markers, switch_from=1, intensity_only={"m1", "m3"})
    sides = pairing_sides(config, centers)
    assert [(sorted(base), sorted(moving)) for base, moving in sides] == [
        (["m2"], ["m2"]),
        (["m1", "m2"], ["m3"]),
        (["m1", "m2", "m3"], []),
    ]


@pytest.mark.parametrize(
    ("stages", "bases"),
    [
        # ステージ3の基準 B は、ステージ1でCを、ステージ2でCにつないだAを、つないでいる(B、C、A)。
        ([("B", "C"), ("C", "A"), ("B", "D")], ["B", "BC", "BCA"]),
        # ステージ2(D、E)は、Bの組につながっていない。ステージ3の基準の側には入らない。
        ([("B", "C"), ("D", "E"), ("B", "A")], ["B", "D", "BC"]),
        # ステージ1でつないだ(C、A)は、ステージ2でBがCにつながって、はじめてBの組になる(つないだ順にさかのぼる)。
        ([("C", "A"), ("B", "C"), ("B", "D")], ["C", "B", "BCA"]),
    ],
    ids=["chain", "unconnected_stage", "linked_later"],
)
def test_the_base_side_is_the_set_of_scans_linked_to_the_base_by_the_earlier_stages(stages, bases):
    # FR10.1: 基準の側は、基準のスキャンから、それまでのステージでつないだスキャンをたどってできる組(つなぎ方の順によらない)。
    markers = {f"m{scan}": ((float(i), 0.0, 0.0), scan) for i, scan in enumerate("ABCDE")}
    config, centers = stub_config([(b, m, 1.0) for b, m in stages], markers)
    sides = pairing_sides(config, centers)
    assert [set(base) for base, _ in sides] == [{f"m{s}" for s in scans} for scans in bases]
    assert [set(moving) for _, moving in sides] == [{f"m{m}"} for _, m in stages]
