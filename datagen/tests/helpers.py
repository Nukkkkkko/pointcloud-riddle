"""テスト用の小さな形(立方体、平面)と画像を、その場で作る。ファイルとしては置かない。"""

from __future__ import annotations

import numpy as np
import open3d as o3d

from pcgen.mesh import Target
from pcgen.scanner import ScannerPose


def solid_texture(color=(200, 40, 10), size=4) -> np.ndarray:
    """単色のテクスチャ(Pillowで作った画像を配列にしたもの)。"""
    from PIL import Image

    return np.asarray(Image.new("RGB", (size, size), color), dtype=np.uint8).copy()


def split_texture(top=(255, 0, 0), bottom=(0, 0, 255)) -> np.ndarray:
    """上半分と下半分で色が違う 2x1 のテクスチャ(画像の1行目が上)。"""
    from PIL import Image

    image = Image.new("RGB", (1, 2))
    image.putpixel((0, 0), top)
    image.putpixel((0, 1), bottom)
    return np.asarray(image, dtype=np.uint8).copy()


def box_target(size=(1.0, 1.0, 1.0), uv=(0.5, 0.5), texture=None) -> Target:
    """底面が高さ0、水平の中心が原点の直方体。すべての頂点のUVを uv にする。"""
    mesh = o3d.geometry.TriangleMesh.create_box(*size)
    mesh.translate((-size[0] / 2, 0.0, -size[2] / 2))
    mesh.compute_triangle_normals()
    n_triangles = len(mesh.triangles)
    mesh.triangle_uvs = o3d.utility.Vector2dVector(np.tile(uv, (n_triangles * 3, 1)))
    return Target(mesh=mesh, texture=solid_texture() if texture is None else texture)


def two_boxes_target() -> Target:
    """奥の大きな箱(物0 "back"、z が -2〜-1)と、手前の小さな箱(物1 "front"、z が 1.5〜2.5)。

    (0, 0.5, 5) から見ると、手前の箱は奥の箱の面(z = -1)に影を作る。
    影は x が約 -1.2〜1.2、y が 0〜1.7 の範囲。
    """
    back = o3d.geometry.TriangleMesh.create_box(6.0, 2.0, 1.0)
    back.translate((-3.0, 0.0, -2.0))
    front = o3d.geometry.TriangleMesh.create_box(1.0, 1.0, 1.0)
    front.translate((-0.5, 0.0, 1.5))
    n_back, n_front = len(back.triangles), len(front.triangles)
    mesh = back + front
    mesh.compute_triangle_normals()
    mesh.triangle_uvs = o3d.utility.Vector2dVector(np.tile((0.5, 0.5), ((n_back + n_front) * 3, 1)))
    return Target(
        mesh=mesh,
        texture=solid_texture(),
        triangle_objects=np.concatenate([np.zeros(n_back, dtype=np.int64), np.ones(n_front, dtype=np.int64)]),
        object_names=("back", "front"),
    )


def pose(position, yaw_deg=0.0, name="A") -> ScannerPose:
    return ScannerPose(name=name, position=np.array(position, dtype=float), yaw_deg=yaw_deg)


def mean_error_mm(moving, base):
    """動かす点を基準の点に最小二乗(Kabsch法)で重ねたあとの、対応点どうしの距離の平均(mm)。ビューアの meanErrorMm と同じ計算。"""
    moving, base = np.asarray(moving, dtype=float), np.asarray(base, dtype=float)
    p, q = moving - moving.mean(axis=0), base - base.mean(axis=0)
    u, _, vt = np.linalg.svd(p.T @ q)
    sign = np.sign(np.linalg.det(vt.T @ u.T))
    rotation = vt.T @ np.diag([1.0, 1.0, sign]) @ u.T
    return float(np.linalg.norm(p @ rotation.T - q, axis=1).mean() * 1000)


def min_triangle_angle_deg(points):
    """3点がつくる三角形の、最小の角(度)。ビューアの minTriangleAngleDeg と同じ。"""
    a, b, c = np.asarray(points, dtype=float)
    return min(
        np.degrees(np.arccos((q - p) @ (r - p) / np.linalg.norm(q - p) / np.linalg.norm(r - p)))
        for p, q, r in ((a, b, c), (b, a, c), (c, a, b))
    )


def angles_deg(points):
    """点の方向の(方位角, 仰角)を度で返す。方位角は -180〜180。"""
    direction = points / np.linalg.norm(points, axis=1, keepdims=True)
    return np.degrees(np.arctan2(direction[:, 2], direction[:, 0])), np.degrees(np.arcsin(direction[:, 1]))


def grid_residuals(points, step):
    """点の方向が、格子の角度(度)からどれだけずれているか。(方位角のずれ, 仰角のずれ)を度で返す。

    格子は、方位角が step の倍数、仰角が -90 + (k + 0.5) * step。ずれは ±step/2 に畳む。
    点はスキャナ座標で渡す(距離のノイズは方向を変えないので、ノイズありの点でもよい)。
    """
    azimuth, elevation = angles_deg(points)
    azimuth_residual = (azimuth + step / 2) % step - step / 2
    elevation_residual = (elevation + 90.0) % step - step / 2
    return azimuth_residual, elevation_residual
