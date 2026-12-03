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


def pose(position, yaw_deg=0.0, name="A") -> ScannerPose:
    return ScannerPose(name=name, position=np.array(position, dtype=float), yaw_deg=yaw_deg)
