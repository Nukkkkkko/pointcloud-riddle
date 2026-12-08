"""対象物のモデル(OBJ + テクスチャ)の読み込みと実寸への拡大。

座標は Three.js に合わせて Y が上。拡大後、水平方向の中心を原点、底面を高さ0にそろえる。
OBJ に複数の物(o の行)があるときは、三角形ごとにどの物かを持つ。位置の基準の物(anchor)を決めると、
水平方向の原点はその物の外形の中心になる。底面の高さ0は、モデル全体の底面にそろえる。
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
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
    # (高さ, 幅, 3) uint8。None のときは、スキャナのベース色で塗る。
    texture: np.ndarray | None
    # 三角形ごとの物の番号 (三角形の数,)。省くと、全体が名前のない1つの物になる。
    triangle_objects: np.ndarray | None = None
    # 物の名前(番号の順)。OBJ の o の名前。
    object_names: tuple[str, ...] = field(default=("",))

    def __post_init__(self) -> None:
        count = len(self.mesh.triangles)
        if self.triangle_objects is None:
            self.triangle_objects = np.zeros(count, dtype=np.int64)
        elif len(self.triangle_objects) != count:
            raise MeshError(f"物の番号の数({len(self.triangle_objects)})が三角形の数({count})と合いません")

    def object_ids(self, names: Iterable[str], where: str = "object") -> list[int]:
        """物の名前を番号にする。モデルにない名前は MeshError。"""
        ids = []
        for name in names:
            if name not in self.object_names:
                known = ", ".join(repr(n) for n in self.object_names)
                raise MeshError(f"{where}: 物の名前 {name!r} がモデルにありません(モデルの物: {known})")
            ids.append(self.object_names.index(name))
        return ids


def read_object_layout(obj_path: Path) -> tuple[tuple[str, ...], np.ndarray]:
    """OBJ の o と f の行を読み、物の名前の一覧と、三角形ごとの物の番号を返す。

    三角形の面だけのモデルを使える。四角形以上の面があると、Open3D が読んだ三角形の数と合わず止まる
    (load_target)。そのときは、モデルを三角形に分けて書き出し直す。
    o の行がないモデルは、名前のない1つの物として扱う。
    """
    names: list[str] = []
    triangle_objects: list[int] = []
    current: int | None = None
    try:
        lines = Path(obj_path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as e:
        raise MeshError(f"モデルを読めません: {obj_path}({e})") from e
    for line in lines:
        if line.startswith("o "):
            name = line[2:].strip()
            if name not in names:
                names.append(name)
            current = names.index(name)
        elif line.startswith("f "):
            vertex_count = len(line.split()) - 1
            if vertex_count < 3:
                raise MeshError(f"面の頂点が3つ未満です: {line!r}({obj_path})")
            if current is None:
                names.append("")
                current = len(names) - 1
            triangle_objects.extend([current] * (vertex_count - 2))
    return tuple(names) or ("",), np.asarray(triangle_objects, dtype=np.int64)


def fit_to_scale(
    mesh: o3d.geometry.TriangleMesh,
    length_m: float,
    anchor_triangles: np.ndarray | None = None,
) -> None:
    """いちばん長い辺を length_m に拡大し、底面を高さ0・水平の中心を原点にそろえる(mesh を直接書き換える)。

    anchor_triangles(三角形ごとの真偽値)を渡すと、水平の中心はその三角形の外形の中心にする。
    底面は、渡したかどうかによらず、モデル全体の底面を高さ0にする。
    """
    vertices = np.asarray(mesh.vertices)
    if len(vertices) == 0:
        raise MeshError("モデルに頂点がありません")
    lower, upper = vertices.min(axis=0), vertices.max(axis=0)
    longest = float((upper - lower).max())
    if longest <= 0:
        raise MeshError("モデルの大きさが0です")
    scaled = (vertices - lower) * (length_m / longest)
    if anchor_triangles is None:
        reference = scaled
    else:
        reference = scaled[np.unique(np.asarray(mesh.triangles)[anchor_triangles])]
    center = (reference.min(axis=0) + reference.max(axis=0)) / 2
    scaled[:, 0] -= center[0]
    scaled[:, 2] -= center[2]
    mesh.vertices = o3d.utility.Vector3dVector(scaled)
    mesh.compute_triangle_normals()


def load_target(
    mesh_path: Path,
    texture_path: Path | None,
    length_m: float,
    anchor: str | None = None,
    exclude: Iterable[str] = (),
) -> Target:
    """OBJとテクスチャを読み、実寸に拡大した Target を返す。

    texture_path が None のときは、テクスチャもUVも要らない(色はスキャナのベース色)。
    anchor は位置の基準にする物の名前、exclude は後でスキャンの点から外す物の名前。
    """
    paths = [mesh_path] if texture_path is None else [mesh_path, texture_path]
    for path in paths:
        if not Path(path).is_file():
            raise MeshError(f"ファイルが見つかりません: {path}")
    mesh = o3d.io.read_triangle_mesh(str(mesh_path))
    if len(mesh.triangles) == 0:
        raise MeshError(f"三角形メッシュとして読めません: {mesh_path}")
    names, triangle_objects = read_object_layout(mesh_path)
    if len(triangle_objects) != len(mesh.triangles):
        raise MeshError(
            f"OBJ の面から数えた三角形の数({len(triangle_objects)})が、"
            f"読み込んだ三角形の数({len(mesh.triangles)})と合いません: {mesh_path}"
            "(三角形の面だけのモデルを使えます。四角形以上の面があるときは、三角形に分けて書き出し直してください)"
        )
    texture = None
    if texture_path is not None:
        if not mesh.has_triangle_uvs():
            raise MeshError(f"モデルにUV(テクスチャ座標)がありません: {mesh_path}")
        try:
            with Image.open(texture_path) as image:
                texture = np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
        except OSError as e:
            raise MeshError(f"テクスチャを読めません: {texture_path}({e})") from e

    target = Target(mesh=mesh, texture=texture, triangle_objects=triangle_objects, object_names=names)
    anchor_triangles = None
    if anchor is not None:
        (anchor_id,) = target.object_ids([anchor], "object.anchor")
        anchor_triangles = triangle_objects == anchor_id
        if not anchor_triangles.any():
            raise MeshError(f"object.anchor: 物 {anchor!r} に三角形がありません")
    excluded_ids = target.object_ids(exclude, "object.exclude")
    if excluded_ids and np.isin(triangle_objects, excluded_ids).all():
        raise MeshError("object.exclude: すべての物を外すと、スキャンの点が残りません")
    fit_to_scale(mesh, length_m, anchor_triangles)
    return target
