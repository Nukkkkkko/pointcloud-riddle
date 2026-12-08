"""ツリーとトナカイをまとめたOBJの、物ごとの大きさ・位置・向きを調べる。引数: OBJファイル、比べる元のトナカイのOBJ。"""

import sys
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image

obj, ref = Path(sys.argv[1]), Path(sys.argv[2])
verts, names, starts = [], [], []
for line in obj.read_text().splitlines():
    if line.startswith("o "):
        names.append(line[2:].strip())
        starts.append(len(verts))
    elif line.startswith("v "):
        verts.append([float(x) for x in line.split()[1:4]])
verts = np.array(verts)
starts.append(len(verts))
parts = {}
for i, n in enumerate(names):
    v = verts[starts[i] : starts[i + 1]]
    parts[n] = v
    print(
        f"{n}: 頂点 {len(v)}  最小 {np.round(v.min(0), 3)}  最大 {np.round(v.max(0), 3)}  大きさ {np.round(v.max(0) - v.min(0), 3)}"
    )
mesh = o3d.io.read_triangle_mesh(str(obj))
ids = np.asarray(mesh.triangle_material_ids)
print(
    "三角形の材質番号:",
    dict(zip(*np.unique(ids, return_counts=True))),
    " 三角形",
    len(mesh.triangles),
    " 頂点",
    len(mesh.vertices),
)
# 元のトナカイと頂点を対応させて、倍率・回転・移動を求める
rv = []
for line in ref.read_text().splitlines():
    if line.startswith("v "):
        rv.append([float(x) for x in line.split()[1:4]])
rv = np.array(rv)
dv = parts["reindeer"]
print("元のトナカイの頂点", len(rv), " まとめた側", len(dv))
if len(rv) == len(dv):
    a, b = rv - rv.mean(0), dv - dv.mean(0)
    scale = np.sqrt((b**2).sum() / (a**2).sum())
    U, _, Vt = np.linalg.svd(a.T @ b)
    Rm = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt).T
    res = np.abs(a * scale @ Rm.T - b).max()
    yaw = np.degrees(np.arctan2(Rm[0, 2], Rm[2, 2]))
    t = dv.mean(0) - rv.mean(0) * scale @ Rm.T
    print(f"倍率 {scale:.3f}  y軸まわりの回転 {yaw:.1f}°  移動 {np.round(t, 3)}  あてはめの残り {res:.4f} m")
    print("回転行列:\n", np.round(Rm, 3))
    head = np.array([0.0, 0.0, 1.0]) @ Rm.T
    print(
        "頭の向き(元は+z):",
        np.round(head, 3),
        f" 方位 {np.degrees(np.arctan2(head[2], head[0])):.1f}° (x軸から、z側へ)",
    )
tv = parts[names[0]]
axis = (tv.min(0) + tv.max(0)) / 2
dc = (dv.min(0) + dv.max(0)) / 2
off = dc - axis
print(
    f"ツリーの軸 (x,z)=({axis[0]:.3f},{axis[2]:.3f})  トナカイの中心 (x,z)=({dc[0]:.3f},{dc[2]:.3f})  軸からの距離 {np.hypot(off[0], off[2]):.3f} m  方位 {np.degrees(np.arctan2(off[2], off[0])):.1f}°"
)
