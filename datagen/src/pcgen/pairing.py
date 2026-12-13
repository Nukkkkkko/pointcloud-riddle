"""偽の組み方の確かめ。ビューアで、間違えた組み方がつながってしまわないことを、データ生成のときに確かめる。

ステージごとに、基準の側の中心の点のある印から3つ、動かすスキャンの中心の点のある印から3つを順番つきで組み、
正しい組み方(同じ印どうし)を除く全部の組み方のずれを求める。ずれは、ビューアと同じく、動かす3点を基準の3点に
重ねたあとの、対応点どうしの距離の平均(mm)。最小が境の値の2倍より小さければ止める。
基準の側は、ステージ1ではそのステージの基準のスキャン、2つ目からは、それまでのステージでつないだスキャンの組。
点の位置は、印の中心(共通の座標)。同じ印が組の複数のスキャンに写っても、1つと数える。
"""

from __future__ import annotations

from itertools import combinations, permutations
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from .config import Config
    from .markers import Centers

# ビューア(site/js/session.js の MIN_TRIANGLE_ANGLE_DEG)が、ほぼ一直線として断る三角形の最小の角(度)。
MIN_TRIANGLE_ANGLE_DEG = 10.0


class PairingError(RuntimeError):
    """間違えた組み方のずれが小さすぎる(つながってしまう)ときのエラー。ステージと組み方を含む。"""


def min_triangle_angle_deg(points) -> float:
    """3点がつくる三角形の、最小の角(度)。ビューアの minTriangleAngleDeg と同じ計算。"""
    points = np.asarray(points, dtype=float)
    angles = []
    for i in range(3):
        v, w = np.delete(points, i, axis=0) - points[i]
        angles.append(np.degrees(np.arccos(np.clip(v @ w / np.linalg.norm(v) / np.linalg.norm(w), -1, 1))))
    return min(angles)


def mean_error_mm(moving, base) -> float:
    """動かす3点を基準の3点に最小二乗(Kabsch法)で重ねたあとの、対応点どうしの距離の平均(mm)。ビューアの meanErrorMm と同じ計算。"""
    moving, base = np.asarray(moving, dtype=float), np.asarray(base, dtype=float)
    p, q = moving - moving.mean(axis=0), base - base.mean(axis=0)
    u, _, vt = np.linalg.svd(p.T @ q)
    sign = np.sign(np.linalg.det(vt.T @ u.T))
    rotation = vt.T @ np.diag([1.0, 1.0, sign]) @ u.T
    return float(np.linalg.norm(p @ rotation.T - q, axis=1).mean() * 1000)


def worst_pairing(base: dict[str, np.ndarray], moving: dict[str, np.ndarray]):
    """正しい組み方を除く、全部の組み方のうち、ずれが最小のもの (ずれ(mm), 基準の印の名前3つ, 動かす印の名前3つ)。

    三角形の最小の角が10°未満の3点(どちらかの側)は除く。組み方が1つもなければ None。
    """
    worst = None
    for base_names in combinations(base, 3):
        base_points = np.array([base[n] for n in base_names])
        if min_triangle_angle_deg(base_points) < MIN_TRIANGLE_ANGLE_DEG:
            continue
        for moving_names in permutations(moving, 3):
            if moving_names == base_names:
                continue
            moving_points = np.array([moving[n] for n in moving_names])
            if min_triangle_angle_deg(moving_points) < MIN_TRIANGLE_ANGLE_DEG:
                continue
            error = mean_error_mm(moving_points, base_points)
            if worst is None or error < worst[0]:
                worst = (error, base_names, moving_names)
    return worst


def pairing_sides(config: Config, centers: Centers) -> list[tuple[dict, dict]]:
    """ステージごとの、(基準の側、動かす側)の、中心の点のある印の名前 → 位置(印の中心)。

    反射強度だけの印は、表示切替が出るステージ(と、そのあと)からしか選べないので、それより前のステージには入れない。
    """
    sides = []
    switch = False
    for i, stage in enumerate(config.stages):
        switch = switch or stage.intensity_switch
        markers = [m for m in config.markers if switch or m.intensity is None]
        group = {stage.base}
        grown = True
        while grown:  # それまでのステージでつないだスキャンを、つながりが尽きるまで足す(つないだ順によらない)
            before = len(group)
            for earlier in config.stages[:i]:
                if earlier.base in group or earlier.moving in group:
                    group |= {earlier.base, earlier.moving}
            grown = len(group) > before
        sides.append(
            tuple(
                {m.name: np.array(m.center) for m in markers if centers[m.name].keys() & scans}
                for scans in (group, {stage.moving})
            )
        )
    return sides


def check_pairings(config: Config, centers: Centers) -> list[float | None]:
    """ステージごとに、間違えた組み方のずれの最小(mm。組み方がなければ None)を返す。境の値の2倍より小さければ止める。"""
    minimums = []
    for number, (stage, (base, moving)) in enumerate(
        zip(config.stages, pairing_sides(config, centers), strict=True), 1
    ):
        worst = worst_pairing(base, moving)
        minimums.append(None if worst is None else worst[0])
        if worst is not None and worst[0] < 2 * stage.threshold_mm:
            raise PairingError(
                f"ステージ{number}(基準 {stage.base}、動かす {stage.moving}):間違えた組み方のずれが {worst[0]:.1f} mm しかなく、"
                f"境の値 {stage.threshold_mm:g} mm の2倍({2 * stage.threshold_mm:g} mm)以上が必要です"
                f"(組み方:基準 {', '.join(worst[1])} に、動かす {', '.join(worst[2])} を順に合わせたもの。"
                "直し方:印の場所を変えるか、境の値を下げる)"
            )
    return minimums
