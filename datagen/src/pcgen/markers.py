"""設定に1つずつ書いた印を、型抜きするように塗る。

印の中心からのずれを「型抜きの方向に直交する横の軸」と「高さ」に分け、形(円)の内側で、奥行きが
範囲内の点を、すべてのスキャンで印の色に塗る。塗った点の数は、写り方の確かめと正解ファイルに使う。
"""

from __future__ import annotations

import numpy as np

from .config import MarkerSpec
from .scanner import ScanResult

UP = np.array([0.0, 1.0, 0.0])
# 印の名前 → スキャンの名前 → 塗った点の数
Counts = dict[str, dict[str, int]]
# 印の名前 → スキャンの名前 → 中心の点(そのスキャンの座標)
Centers = dict[str, dict[str, np.ndarray]]


class MarkerPlacementError(RuntimeError):
    """印の写り方が設定の期待と違うときのエラー。どの印が、どのスキャンで何点だったかを含む。"""


def paint_markers(specs: tuple[MarkerSpec, ...], scans: list[ScanResult]) -> Counts:
    """全スキャンの色を塗り替え、印ごと・スキャンごとの塗った点数を返す。

    1つの点を2つの印が塗ろうとしたら、MarkerPlacementError で止める(あとの印が上書きすると、数と中心の点が食い違う)。
    """
    counts: Counts = {}
    painted_by = {scan.name: np.full(len(scan.points), -1) for scan in scans}  # 点を塗った印の番号。-1 は塗っていない
    for index, spec in enumerate(specs):
        # 型抜きの向きは、方角 direction_deg の位置から、原点の縦軸へ向かう水平の向き。
        angle = np.radians(spec.direction_deg)
        depth_axis = np.array([-np.cos(angle), 0.0, -np.sin(angle)])
        side_axis = np.cross(depth_axis, UP)
        counts[spec.name] = {}
        for scan in scans:
            offset = scan.exact_world - np.array(spec.center)
            inside = (np.abs(offset @ depth_axis) <= spec.depth_m) & (
                (offset @ side_axis) ** 2 + offset[:, 1] ** 2 <= spec.radius_m**2
            )
            owner = painted_by[scan.name]
            clash = inside & (owner >= 0)
            if clash.any():
                raise MarkerPlacementError(
                    f"印 {specs[owner[clash][0]].name} と印 {spec.name}:スキャン {scan.name} で同じ点を塗ろうとしています"
                    "(直し方:印の場所を離すか、半径を小さくする)"
                )
            owner[inside] = index
            scan.colors[inside] = spec.color
            counts[spec.name][scan.name] = int(inside.sum())
    return counts


def check_visibility(specs: tuple[MarkerSpec, ...], counts: Counts, min_points: int) -> None:
    """写るはずのスキャンで min_points 以上、それ以外で0点でなければ止まる。"""
    for spec in specs:
        for scan_name, n in counts[spec.name].items():
            if scan_name in spec.visible_in and n < min_points:
                raise MarkerPlacementError(
                    f"印 {spec.name}:スキャン {scan_name} に {n} 点しか塗られていません"
                    f"(写るはずなので {min_points} 点以上が必要。直し方:印の場所や半径を直す)"
                )
            if scan_name not in spec.visible_in and n > 0:
                raise MarkerPlacementError(
                    f"印 {spec.name}:スキャン {scan_name} に {n} 点が塗られています"
                    "(写らないはずなので0点が必要。直し方:印の場所や向きを直す、または visible_in に足す)"
                )


def center_points(specs: tuple[MarkerSpec, ...], counts: Counts, scans: list[ScanResult]) -> Centers:
    """印ごと、1点以上塗られたスキャンごとに、中心をそのスキャンの座標に直した位置。"""
    return {
        spec.name: {
            scan.name: (np.array(spec.center) - scan.pose.position) @ scan.pose.rotation  # 回転の逆を掛ける
            for scan in scans
            if counts[spec.name][scan.name] > 0
        }
        for spec in specs
    }
