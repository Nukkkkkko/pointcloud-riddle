"""対応点の印の配置と色付け。

隣り合う番号のスキャンの組(接合部)ごとに、対象物の表面から3か所を選び、両方のスキャンで
その中心から半径内の点を同じ色に塗る。色は対応点ごとに変え、どの接合部のどの印とも重ならない。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import open3d as o3d

from .scanner import ScanResult

# 印の色の一覧(RGB)。この順に割り当てる。
PALETTE: tuple[tuple[int, int, int], ...] = (
    (230, 25, 75),  # 赤
    (60, 180, 75),  # 緑
    (0, 130, 200),  # 青
    (255, 225, 25),  # 黄
    (245, 130, 48),  # 橙
    (145, 30, 180),  # 紫
    (70, 240, 240),  # 水色
    (240, 50, 230),  # 桃
    (170, 255, 195),  # 薄緑
    (190, 120, 40),  # 茶
    (130, 130, 255),  # 薄紫
    (0, 200, 160),  # 青緑
)
MARKERS_PER_JUNCTION = 3
# どちらのスキャナから見ても、レーザーと面の法線のなす角がこれ以内の場所だけを使う。
MAX_INCIDENCE_DEG = 70.0
# 3か所は互いに体長のこの割合以上離す。
MIN_SPACING_RATIO = 0.15
# 3か所でできる三角形の最小の角の下限。
MIN_TRIANGLE_ANGLE_DEG = 20.0
# 真ん中のスキャンでは、もう一方の接合部の印から半径のこの倍数以上離す。
OTHER_JUNCTION_CLEARANCE = 3.0
# 印の中心の点が両方のスキャンで見えているとみなす距離の許容(メートル)。
VISIBILITY_TOLERANCE_M = 0.005
# 印として塗った点が、各スキャンに最低これだけ必要。
MIN_POINTS_PER_MARKER = 10
# 印の点の重心が、印の中心からこれ以上ずれる場所は使わない(同じ色の印どうしを1 cm以内で重ねるため)。
MAX_CENTROID_OFFSET_M = 0.004
MAX_CANDIDATES = 4000
MAX_FIRST_CHOICES = 200
MAX_SECOND_CHOICES = 20


class MarkerPlacementError(RuntimeError):
    """印を置けないときのエラー。どの接合部で何が足りないかを含む。"""


@dataclass(frozen=True)
class Marker:
    junction: str  # 例 "A-B"
    index: int  # 接合部の中で 0〜2
    color: tuple[int, int, int]
    center: np.ndarray  # 共通座標 (3,)


def _min_angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """三角形(a, b, c の各行)の最小の角(度)。a, b は (3,)、c は (M, 3)。"""
    ab = np.linalg.norm(a - b)
    ac = np.linalg.norm(c - a, axis=1)
    bc = np.linalg.norm(c - b, axis=1)

    def angle(opposite, side1, side2):
        cos = (side1**2 + side2**2 - opposite**2) / (2.0 * side1 * side2)
        return np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))

    return np.minimum.reduce([angle(bc, ab, ac), angle(ac, ab, bc), angle(ab, ac, bc)])


def _triples(points: np.ndarray, min_dist: float):
    """離れていて一直線でない3点の組(points の添字)を、points の並びの順に探して返す。"""
    for ia in range(min(len(points), MAX_FIRST_CHOICES)):
        far_a = np.flatnonzero(np.linalg.norm(points - points[ia], axis=1) >= min_dist)
        for ib in far_a[:MAX_SECOND_CHOICES]:
            far_ab = far_a[np.linalg.norm(points[far_a] - points[ib], axis=1) >= min_dist]
            if len(far_ab) == 0:
                continue
            good = _min_angle_deg(points[ia], points[ib], points[far_ab]) >= MIN_TRIANGLE_ANGLE_DEG
            if good.any():
                yield ia, int(ib), int(far_ab[np.flatnonzero(good)[0]])


def _incidence_ok(origin: np.ndarray, points: np.ndarray, normals: np.ndarray) -> np.ndarray:
    directions = points - origin
    cos = np.abs(np.einsum("ij,ij->i", normals, directions)) / np.linalg.norm(directions, axis=1)
    return cos >= math.cos(math.radians(MAX_INCIDENCE_DEG))


def _visible_from(
    scene: o3d.t.geometry.RaycastingScene, origin: np.ndarray, points: np.ndarray
) -> np.ndarray:
    """origin から points が遮られずに見えるか。"""
    directions = points - origin
    distance = np.linalg.norm(directions, axis=1)
    rays = np.hstack([np.broadcast_to(origin, points.shape), directions / distance[:, None]])
    t_hit = scene.cast_rays(o3d.core.Tensor(rays.astype(np.float32)))["t_hit"].numpy()
    return np.abs(t_hit - distance) <= VISIBILITY_TOLERANCE_M


def _candidates(
    scene, first: ScanResult, second: ScanResult, avoid: list[np.ndarray], radius_m: float, rng
) -> np.ndarray:
    """2台の両方から見え、入射角が浅く、他の接合部の印から離れている表面の点(並びは乱数で決まる)。"""
    order = rng.permutation(len(first.exact_world))
    points = first.exact_world[order]
    normals = first.normals_world[order]
    keep = _incidence_ok(first.pose.position, points, normals)
    points, normals = points[keep][:MAX_CANDIDATES], normals[keep][:MAX_CANDIDATES]
    if len(points) == 0:
        return points
    keep = _visible_from(scene, second.pose.position, points) & _incidence_ok(
        second.pose.position, points, normals
    )
    points = points[keep]
    for center in avoid:
        points = points[np.linalg.norm(points - center, axis=1) >= OTHER_JUNCTION_CLEARANCE * radius_m]
    return points


def _marker_is_clean(scan: ScanResult, center: np.ndarray, radius_m: float) -> bool:
    """印の範囲にこのスキャンの点が十分あり、その重心が中心から大きくずれていない(曲面の端や、
    別の面が半径内に入って片方のスキャンにしか見えない場所を避ける)。"""
    inside = scan.exact_world[np.linalg.norm(scan.exact_world - center, axis=1) <= radius_m]
    if len(inside) < MIN_POINTS_PER_MARKER:
        return False
    return float(np.linalg.norm(inside.mean(axis=0) - center)) <= MAX_CENTROID_OFFSET_M


def _paint(scan: ScanResult, center: np.ndarray, radius_m: float, color) -> None:
    inside = np.linalg.norm(scan.exact_world - center, axis=1) <= radius_m
    scan.colors[inside] = color


def _place_junction(scene, first, second, avoid, length_m, radius_m, rng) -> list[np.ndarray]:
    name = f"{first.name}-{second.name}"
    points = _candidates(scene, first, second, avoid, radius_m, rng)
    for ia, ib, ic in _triples(points, MIN_SPACING_RATIO * length_m):
        centers = [points[ia], points[ib], points[ic]]
        if all(_marker_is_clean(scan, c, radius_m) for c in centers for scan in (first, second)):
            return centers
    raise MarkerPlacementError(
        f"接合部 {name}:印を置ける3か所が見つかりません"
        f"(両方のスキャナから見え、入射角{MAX_INCIDENCE_DEG:.0f}°以内で、互いに体長の"
        f"{MIN_SPACING_RATIO:.0%}以上離れ、一直線に並ばない場所。候補は{len(points)}点)。"
        "直し方:2台のスキャナを近づける、印の半径を小さくする、など。"
    )


def place_markers(
    scene: o3d.t.geometry.RaycastingScene,
    scans: list[ScanResult],
    length_m: float,
    radius_m: float,
    rng: np.random.Generator,
) -> list[Marker]:
    """全接合部に印を置き、scans の色を塗り替えて、置いた印の一覧を返す。"""
    colors_per_junction = len(PALETTE) // MARKERS_PER_JUNCTION
    if len(scans) - 1 > colors_per_junction:
        short = colors_per_junction
        name = f"{scans[short].name}-{scans[short + 1].name}"
        raise MarkerPlacementError(
            f"接合部 {name}:印の色が足りません(色は{len(PALETTE)}色で、接合部は"
            f"{colors_per_junction}つまで)。直し方:スキャンの数を{colors_per_junction + 1}以下にする。"
        )
    markers: list[Marker] = []
    previous: list[np.ndarray] = []
    for k in range(len(scans) - 1):
        first, second = scans[k], scans[k + 1]
        centers = _place_junction(scene, first, second, previous, length_m, radius_m, rng)
        for m, center in enumerate(centers):
            color = PALETTE[k * MARKERS_PER_JUNCTION + m]
            _paint(first, center, radius_m, color)
            _paint(second, center, radius_m, color)
            markers.append(Marker(f"{first.name}-{second.name}", m, color, center))
        previous = centers
    return markers
