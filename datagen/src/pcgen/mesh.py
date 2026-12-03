"""対象物のモデル(OBJ + テクスチャ)の読み込みと実寸への拡大。

座標は Three.js に合わせて Y が上。拡大後、水平方向の中心を原点、底面を高さ0にそろえる。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image


class MeshError(RuntimeError):
    """モデルやテクスチャを読めない・使えないときのエラー。"""


@dataclass
class Target:
    """スキャンの対象物。mesh は実寸(メートル)に拡大済み。"""

    mesh: o3d.geometry.TriangleMesh
    texture: np.ndarray  # (高さ, 幅, 3) uint8


def fit_to_scale(mesh: o3d.geometry.TriangleMesh, length_m: float) -> None:
    """いちばん長い辺を length_m に拡大し、底面を高さ0・水平の中心を原点にそろえる(mesh を直接書き換える)。"""
    vertices = np.asarray(mesh.vertices)
    if len(vertices) == 0:
        raise MeshError("モデルに頂点がありません")
    lower, upper = vertices.min(axis=0), vertices.max(axis=0)
    longest = float((upper - lower).max())
    if longest <= 0:
        raise MeshError("モデルの大きさが0です")
    scaled = (vertices - lower) * (length_m / longest)
    extent = scaled.max(axis=0)
    scaled[:, 0] -= extent[0] / 2
    scaled[:, 2] -= extent[2] / 2
    mesh.vertices = o3d.utility.Vector3dVector(scaled)
    mesh.compute_triangle_normals()


def load_target(mesh_path: Path, texture_path: Path, length_m: float) -> Target:
    """OBJとテクスチャを読み、実寸に拡大した Target を返す。"""
    for path in (mesh_path, texture_path):
        if not Path(path).is_file():
            raise MeshError(f"ファイルが見つかりません: {path}")
    mesh = o3d.io.read_triangle_mesh(str(mesh_path))
    if len(mesh.triangles) == 0:
        raise MeshError(f"三角形メッシュとして読めません: {mesh_path}")
    if not mesh.has_triangle_uvs():
        raise MeshError(f"モデルにUV(テクスチャ座標)がありません: {mesh_path}")
    try:
        with Image.open(texture_path) as image:
            texture = np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
    except OSError as e:
        raise MeshError(f"テクスチャを読めません: {texture_path}({e})") from e
    fit_to_scale(mesh, length_m)
    return Target(mesh=mesh, texture=texture)
