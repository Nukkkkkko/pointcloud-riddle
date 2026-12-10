"""偽の組み方の確かめ(pairing.py)のテスト。小さな手組みの点と設定で確かめる。"""

from itertools import combinations, permutations

import numpy as np
import pytest
from helpers import mean_error_mm, min_triangle_angle_deg

from pcgen.config import parse_config
from pcgen.pairing import PairingError, check_pairings, pairing_sides, worst_pairing

# 正方形の4つの角。3つの角の組は、どれも直角二等辺三角形(最小の角は45°)。
SQUARE = {"p": (1.0, 1.0, 0.0), "q": (-1.0, 1.0, 0.0), "r": (-1.0, -1.0, 0.0), "s": (1.0, -1.0, 0.0)}
# どの3点の三角形も、辺の長さがすべて違う(取り違えた組み方は、どれも重ならない)。
GENERIC = {"p": (0.0, 0.0, 0.0), "q": (1.0, 0.0, 0.0), "r": (0.3, 0.9, 0.0), "s": (0.5, 0.4, 0.7)}


def points(table, names=None):
    return {name: np.array(table[name]) for name in names or table}


def brute_force_minimum(base, moving):
    """worst_pairing の実装に頼らず、定義どおりに全部の組み方を調べた、ずれの最小(mm)。"""
    errors = []
    for base_names in combinations(base, 3):
        for moving_names in permutations(moving, 3):
            if moving_names == base_names:
                continue
            b, m = [[table[n] for n in names] for table, names in ((base, base_names), (moving, moving_names))]
            if min(min_triangle_angle_deg(b), min_triangle_angle_deg(m)) < 10:
                continue
            errors.append(mean_error_mm(m, b))
    return min(errors, default=None)


def test_worst_pairing_finds_a_wrong_pairing_that_fits_exactly_and_names_it():
    # FR10、FR10.1: 正方形の角は、90°回しても重なる。正しい組み方(同じ印どうし)でないのに、ぴったり合う組み方がある。
    error, base_names, moving_names = worst_pairing(points(SQUARE), points(SQUARE, "pqr"))
    assert error == pytest.approx(0.0, abs=1e-6)
    assert base_names != moving_names


def test_worst_pairing_gives_the_smallest_error_of_all_the_wrong_pairings():
    # FR10.1、FR10.2: 最小は、全部の組み方を調べた値(ビューアと同じ求め方)に合い、返す組み方のずれもその値になる。
    base, moving = points(GENERIC), points(GENERIC, "pqr")
    error, base_names, moving_names = worst_pairing(base, moving)
    assert error > 10
    assert error == pytest.approx(brute_force_minimum(base, moving))
    assert error == pytest.approx(mean_error_mm([moving[n] for n in moving_names], [base[n] for n in base_names]))


def test_the_right_pairing_is_not_counted():
    # FR10.1: 基準と動かすが同じ3つの印だけでも、同じ印どうしの組み方は数えない(数えるとずれは0になる)。
    error, base_names, moving_names = worst_pairing(points(GENERIC, "pqr"), points(GENERIC, "pqr"))
    assert error > 10 and base_names != moving_names


def test_three_points_on_a_line_are_left_out_on_either_side():
    # FR10.1: ビューアが一直線として断る3点(最小の角が10°未満)は、組み方に入れない(どちらの側でも)。
    line = {"p": (0.0, 0.0, 0.0), "q": (1.0, 0.0, 0.0), "r": (2.0, 0.0, 0.0), "s": (0.0, 1.0, 0.0)}
    assert worst_pairing(points(line), points(line, "pqr")) is None  # 動かす側の3点が一直線
    assert worst_pairing(points(line, "pqr"), points(line)) is None  # 基準の側の3点が一直線
    # ほぼ一直線:r の高さが 0.17(最小の角は約5°)なら除かれ、0.5(約13°)なら組み方に入る。
    for height, left_out in ((0.17, True), (0.5, False)):
        triangle = {"p": (0.0, 0.0, 0.0), "q": (1.0, 0.0, 0.0), "r": (2.0, height, 0.0)}
        assert (worst_pairing(points(triangle), points(triangle | {"s": (0.0, 1.0, 0.0)})) is None) is left_out


def pairing_config(tmp_path, stages, markers, threshold_mm=1.0):
    """スキャナ A、B、C。印は (名前, 中心, 見えるスキャン)。色の重ならない丸。"""
    data = {
        "seed": 1,
        "object": {"mesh": "m.obj", "length_m": 1.0},
        "scan": {"angular_step_deg": 1.0},
        "stage": [
            {"base": b, "moving": m, "reveal": [], "threshold_mm": threshold_mm, "hint": "", "cleared": ""}
            for b, m in stages
        ],
        "scanner": [
            {"name": n, "azimuth_deg": a, "distance_m": 3.0, "height_m": 1.0, "color": [10 * (a + 1), 0, 0]}
            for n, a in (("A", 0), ("B", 1), ("C", 2))
        ],
        "marker": [
            {
                "name": name,
                "shape": "circle",
                "center": list(center),
                "radius_m": 0.05,
                "direction_deg": 0,
                "depth_m": 0.1,
                "color": [0, 10 * (i + 1), 0],
                "visible_in": list(visible_in),
            }
            for i, (name, center, visible_in) in enumerate(markers)
        ],
    }
    return parse_config(data, tmp_path)


def square_config(tmp_path, table=SQUARE, threshold_mm=1.0):
    markers = [(name, table[name], "BC" if name != "s" else "B") for name in table]
    centers = {name: {scan: np.zeros(3) for scan in visible} for name, _, visible in markers}
    return pairing_config(tmp_path, [("B", "C")], markers, threshold_mm), centers


def test_check_pairings_stops_with_the_stage_and_the_pairing(tmp_path):
    # FR10: ずれの最小が境の値の2倍より小さければ、ステージと組み方を含むエラーで止まる。
    config, centers = square_config(tmp_path)
    with pytest.raises(PairingError, match=r"ステージ1.*基準 (\w, ){2}\w に、動かす (\w, ){2}\w を順に"):
        check_pairings(config, centers)


def test_check_pairings_accepts_exactly_twice_the_threshold_and_stops_just_under(tmp_path):
    # FR10: 境目。最小が境の値の2倍ちょうどなら通り、それより少しでも小さければ止まる。
    base, moving = points(GENERIC), points(GENERIC, "pqr")
    minimum, _, _ = worst_pairing(base, moving)
    config, centers = square_config(tmp_path, GENERIC, threshold_mm=minimum / 2)
    assert check_pairings(config, centers) == [pytest.approx(minimum)]
    config, centers = square_config(tmp_path, GENERIC, threshold_mm=minimum / 2 + 0.001)
    with pytest.raises(PairingError, match="ステージ1"):
        check_pairings(config, centers)


def test_stage_2_takes_the_linked_scans_as_the_base_and_counts_a_marker_once(tmp_path):
    # FR10.1: ステージ2の基準の側は、ステージ1でつないだBとCの組。同じ印がBとCの両方に写っても、1つと数える。
    # 中心の点のない印(m5)と、中心の点が出なかった印は入らない。位置は印の中心(共通の座標)。
    markers = [
        ("m1", (0.0, 0.0, 0.0), "BC"),
        ("m2", (1.0, 0.0, 0.0), "C"),
        ("m3", (2.0, 0.0, 0.0), "B"),
        ("m4", (3.0, 0.0, 0.0), "AC"),
        ("m5", (4.0, 0.0, 0.0), "A"),
    ]
    centers = {
        "m1": {"B": np.zeros(3), "C": np.zeros(3)},
        "m2": {"C": np.zeros(3)},
        "m3": {"B": np.zeros(3)},
        "m4": {"A": np.zeros(3), "C": np.zeros(3)},
        "m5": {},  # center_point = false の印
    }
    config = pairing_config(tmp_path, [("B", "C"), ("C", "A")], markers)
    (b1, m1), (b2, m2) = pairing_sides(config, centers)
    assert (sorted(b1), sorted(m1)) == (["m1", "m3"], ["m1", "m2", "m4"])
    assert (sorted(b2), sorted(m2)) == (["m1", "m2", "m3", "m4"], ["m4"])
    assert np.allclose(b2["m3"], (2.0, 0.0, 0.0))
