"""設定に1つずつ書いた印を、型抜きするように塗る。

印の中心からのずれを「型抜きの方向に直交する横の軸」と「高さ」に分け、形の内側で、奥行きが
範囲内の点を、すべてのスキャンで印のスキャンごとの色に塗る(形もスキャンごとに変えられる)(反射強度だけの印は、色を変えず反射強度だけを変える)。
塗った点の数は、写り方の確かめと正解ファイルに使う。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from .scanner import ScanResult

if TYPE_CHECKING:
    from .config import MarkerSpec, NoseSpec

UP = np.array([0.0, 1.0, 0.0])
# 印の名前 → スキャンの名前 → 塗った点の数
Counts = dict[str, dict[str, int]]
# 印の名前 → スキャンの名前 → 中心の点(そのスキャンの座標)
Centers = dict[str, dict[str, np.ndarray]]


class MarkerPlacementError(RuntimeError):
    """印の写り方が設定の期待と違うときのエラー。どの印が、どのスキャンで何点だったかを含む。"""


# 形。差し渡し(枠の幅)を2とした座標(横 x と高さ y が -1〜1)の点が、形の内側かどうかを返す。
# ♠、♥、♦、♣、星の式は、datagen/trials/it3_marks.py で形を確かめたもの。
def _heart(x, y):
    y = y * 1.15 + 0.15
    x = x * 1.15
    return (x * x + y * y - 1) ** 3 - x * x * y**3 < 0


def _spade(x, y):
    body = _heart(x / 0.92, -(y - 0.28) / 0.72)
    foot = (np.abs(x) < 0.07 + 0.33 * np.clip((-0.45 - y) / 0.55, 0, 1)) & (y < -0.1) & (y > -1.0)
    return body | foot


def _club(x, y):
    r2 = 0.42**2
    stem = (np.abs(x) < 0.12 + 0.25 * np.clip(-y - 0.45, 0, 1)) & (y < 0.1) & (y > -1.0)
    return (x**2 + (y - 0.45) ** 2 < r2) | ((np.abs(x) - 0.48) ** 2 + (y + 0.15) ** 2 < r2) | stem


def _star(x, y):
    points, inner = 5, 0.45  # 角の数、くぼみの半径(角の先を1として)
    angle = np.arctan2(x, y) % (2 * np.pi / points)
    angle = np.minimum(angle, 2 * np.pi / points - angle)
    half = np.pi / points
    x2, y2 = inner * np.cos(half), inner * np.sin(half)
    return np.hypot(x, y) < y2 / (y2 * np.cos(angle) - (x2 - 1.0) * np.sin(angle))


SHAPES = {
    "circle": lambda x, y: x * x + y * y <= 1,
    "spade": _spade,
    "heart": _heart,
    "diamond": lambda x, y: np.abs(x) / 0.75 + np.abs(y) < 1.0,
    "club": _club,
    "square": lambda x, y: (np.abs(x) < 0.7) & (np.abs(y) < 0.7),
    "triangle": lambda x, y: (y > -0.7) & (y < 0.8 - 1.65 * np.abs(x)),
    "star": _star,
}


def paint_markers(specs: tuple[MarkerSpec, ...], scans: list[ScanResult], nose_id: int = -1) -> Counts:
    """全スキャンの色を塗り替え、印ごと・スキャンごとの塗った点数を返す。

    1つの点を2つの印が塗ろうとしたら、MarkerPlacementError で止める(あとの印が上書きすると、数と中心の点が食い違う)。
    物の番号が nose_id の点(残した鼻の点。-1 は鼻がない)を印が塗ろうとしても止める(鼻の点が印の点になる)。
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
            half = spec.size_m / 2
            inside = (np.abs(offset @ depth_axis) <= spec.depth_m) & SHAPES[spec.shape_in(scan.name)](
                (offset @ side_axis) / half, offset[:, 1] / half
            )
            if (inside & (scan.object_ids == nose_id)).any():
                raise MarkerPlacementError(
                    f"鼻の点と印 {spec.name}:スキャン {scan.name} で同じ点を塗ろうとしています"
                    "(直し方:印の場所を離すか、大きさを小さくする)"
                )
            owner = painted_by[scan.name]
            clash = inside & (owner >= 0)
            if clash.any():
                raise MarkerPlacementError(
                    f"印 {specs[owner[clash][0]].name} と印 {spec.name}:スキャン {scan.name} で同じ点を塗ろうとしています"
                    "(直し方:印の場所を離すか、大きさを小さくする)"
                )
            owner[inside] = index
            if scan.name in spec.colors:
                scan.colors[inside] = spec.colors[scan.name]
            if spec.intensity is not None:
                scan.intensity[inside] = spec.intensity
            counts[spec.name][scan.name] = int(inside.sum())
    return counts


def check_visibility(specs: tuple[MarkerSpec, ...], counts: Counts, min_points: int) -> None:
    """写るはずのスキャンで min_points 以上、それ以外で0点でなければ止まる。"""
    for spec in specs:
        for scan_name, n in counts[spec.name].items():
            if scan_name in spec.visible_in and n < min_points:
                raise MarkerPlacementError(
                    f"印 {spec.name}:スキャン {scan_name} に {n} 点しか塗られていません"
                    f"(写るはずなので {min_points} 点以上が必要。直し方:印の場所や大きさを直す)"
                )
            if scan_name not in spec.visible_in and n > 0:
                raise MarkerPlacementError(
                    f"印 {spec.name}:スキャン {scan_name} に {n} 点が塗られています"
                    "(写らないはずなので0点が必要。直し方:印の場所や向きを直す、または visible_in に足す)"
                )


def check_bright_intensity(scans: list[ScanResult], limit: int, nose_id: int) -> None:
    """反射強度が limit 以上の点があれば止まる。印と鼻に反射強度を付ける前に確かめる(ほかの点は、これ未満が前提)。

    物の番号が nose_id の点(鼻。-1 は鼻がない)は、あとで反射強度を決めた値にするので、数えない。
    """
    for scan in scans:
        natural = scan.intensity[scan.object_ids != nose_id]
        n = int((natural >= limit).sum())
        if n:
            raise MarkerPlacementError(
                f"スキャン {scan.name}:反射強度が {limit} 以上の点が {n} 点あります(最大 {int(natural.max())})。"
                "反射強度でだけ見える印と鼻のほかに、最も明るい色になる値の点があってはいけません"
                "(直し方:スキャナの位置や反射率を直す)"
            )


def free_marker_intensities(scans: list[ScanResult], values: set[int]) -> None:
    """ふつうの点のうち、反射強度が印の値(values)の点を、下の値(下も印の値なら、さらに下)にずらす。印を塗る前に呼ぶ。

    最も明るい色になる値より弱い印は、ふつうの点と同じ値になりうる。ビューアは押した点と同じ値の印を選ぶので、
    その値の点は、その印の点だけにする。1つ下の値にずらすだけなので、見た目は変わらない。
    """
    for value in sorted(values):
        below = value - 1
        while below in values:
            below -= 1
        for scan in scans:
            scan.intensity[scan.intensity == value] = below


def check_nose(nose: NoseSpec, counts: dict[str, int], min_points: int) -> None:
    """鼻を残すスキャンで、鼻の点が min_points 以上なければ止まる。counts はスキャンの名前 → 鼻の点の数。"""
    for name in nose.scans:
        if counts[name] < min_points:
            raise MarkerPlacementError(
                f"鼻:スキャン {name} に {counts[name]} 点しか残っていません"
                f"(残すスキャンなので {min_points} 点以上が必要。直し方:[nose] の箱や色の範囲を直す)"
            )


def center_points(specs: tuple[MarkerSpec, ...], counts: Counts, scans: list[ScanResult]) -> Centers:
    """印ごと、1点以上塗られたスキャンごとに、中心をそのスキャンの座標に直した位置。中心の点のない印は空。"""
    return {
        spec.name: {
            scan.name: (np.array(spec.center) - scan.pose.position) @ scan.pose.rotation  # 回転の逆を掛ける
            for scan in scans
            if spec.center_point and counts[spec.name][scan.name] > 0
        }
        for spec in specs
    }
