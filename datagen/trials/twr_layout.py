"""正面A・隣S・その先Tの3台で撮る置き方を調べる。影、影の奥の星、AとSの間のスートを描く。
引数: OBJファイル、画像の出力先フォルダ、Aの方角、AからSまでの角度、SからTまでの角度、札。
OBJと同じフォルダに、元のトナカイ(reindeer.obj)が要る。"""

import sys
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image, ImageDraw

obj, out, az0, dS, dT, tag = (
    Path(sys.argv[1]),
    Path(sys.argv[2]),
    float(sys.argv[3]),
    float(sys.argv[4]),
    float(sys.argv[5]),
    sys.argv[6],
)
DIST, HEIGHT, STEP = 3.5, 1.0, 0.15
BASE = {
    "A": np.array([235, 110, 110], np.uint8),
    "S": np.array([110, 215, 120], np.uint8),
    "T": np.array([90, 150, 235], np.uint8),
}
INK = np.array([255, 70, 200], np.uint8)
RED = np.array([255, 255, 255], np.uint8)

mesh = o3d.io.read_triangle_mesh(str(obj))
mesh.compute_triangle_normals()
V, T_ = np.asarray(mesh.vertices), np.asarray(mesh.triangles)
owner = np.asarray(mesh.triangle_material_ids) - 1
scene = o3d.t.geometry.RaycastingScene()
scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
tree = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V), o3d.utility.Vector3iVector(T_[owner == 0]))
tree_scene = o3d.t.geometry.RaycastingScene()
tree_scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(tree))
tv = V[np.unique(T_[owner == 0])]
axis = (tv.min(0) + tv.max(0)) / 2
up = np.array([0.0, 1.0, 0.0])


def obj_vertices(path, name=None):
    o_, cur = [], None
    for line in Path(path).read_text().splitlines():
        if line.startswith("o "):
            cur = line[2:].strip()
        elif line.startswith("v ") and (name is None or cur == name):
            o_.append([float(x) for x in line.split()[1:4]])
    return np.array(o_)


_rv, _dv = obj_vertices(obj.parent / "reindeer.obj"), obj_vertices(obj, "reindeer")
_a, _b = _rv - _rv.mean(0), _dv - _dv.mean(0)
SC = float(np.sqrt((_b**2).sum() / (_a**2).sum()))
_U, _, _Vt = np.linalg.svd(_a.T @ _b)
ROT = (_U @ np.diag([1, 1, np.sign(np.linalg.det(_U @ _Vt))]) @ _Vt).T
SHIFT = _dv.mean(0) - _rv.mean(0) * SC @ ROT.T
nose_center = np.array([0.0, 0.695, 0.405]) * SC @ ROT.T + SHIFT


def at(az, h=HEIGHT, dist=DIST):
    return np.array([axis[0] + dist * np.cos(np.radians(az)), h, axis[2] + dist * np.sin(np.radians(az))])


AZ = {"A": az0, "S": az0 + dS, "T": az0 + dS + dT}
POS = {n: at(a) for n, a in AZ.items()}


def mini_scan(pos, seed, step=STEP, only_tree=False):
    rng = np.random.default_rng(seed)
    to_axis = np.degrees(np.arctan2(axis[2] - pos[2], axis[0] - pos[0]))
    A_, E_ = np.meshgrid(np.arange(to_axis - 30, to_axis + 30, step), np.arange(-25, 30, step))
    A_, E_ = A_.ravel(), E_.ravel()
    A_ = A_ + rng.uniform(-0.5, 0.5, A_.shape) * step
    E_ = E_ + rng.uniform(-0.5, 0.5, E_.shape) * step
    a, e = np.radians(A_), np.radians(E_)
    d = np.stack([np.cos(e) * np.cos(a), np.sin(e), np.cos(e) * np.sin(a)], axis=1)
    rays = o3d.core.Tensor(np.hstack([np.broadcast_to(pos, d.shape), d]).astype(np.float32))
    if only_tree:
        return int(np.isfinite(tree_scene.cast_rays(rays)["t_hit"].numpy()).sum())
    hit = scene.cast_rays(rays)
    t = hit["t_hit"].numpy().astype(float)
    ok = np.isfinite(t)
    is_tree = np.zeros(len(t), bool)
    is_tree[ok] = owner[hit["primitive_ids"].numpy()[ok]] == 0
    is_deer = ok & ~is_tree
    th = tree_scene.cast_rays(
        o3d.core.Tensor(np.hstack([np.broadcast_to(pos, d[is_deer].shape), d[is_deer]]).astype(np.float32))
    )["t_hit"].numpy()
    hole = pos + d[is_deer][np.isfinite(th)] * th[np.isfinite(th)][:, None]
    pts = pos + d * (np.where(ok, t, 0) + rng.normal(0, 0.002, len(t)))[:, None]
    return pts[is_tree], pts[is_deer], hole


def sees(pos, pts):
    dd = pts - pos
    dist = np.linalg.norm(dd, axis=1)
    t = scene.cast_rays(
        o3d.core.Tensor(np.hstack([np.broadcast_to(pos, dd.shape), dd / dist[:, None]]).astype(np.float32))
    )["t_hit"].numpy()
    return t > dist - 2e-3


sc = {n: mini_scan(POS[n], 31 + i) for i, n in enumerate("AST")}
tree_pts = {n: sc[n][0] for n in "AST"}
print(f"[{tag}] A 0°、S {dS:.0f}°、T {dS + dT:.0f}°(Aからの角度)。刻み{STEP}°(揺らす)")
for n in "AST":
    alone = mini_scan(POS[n], 31, only_tree=True)
    deer = sc[n][1]
    nose = int((np.linalg.norm(deer - nose_center, axis=1) < 0.06 * SC + 0.01).sum())
    print(
        f"  {n}: ツリー {len(tree_pts[n]):,}点(単体の{len(tree_pts[n]) / alone:.0%})、トナカイ {len(deer):,}点、うち鼻のあたり {nose}点、影の奥の点 {len(sc[n][2]):,}"
    )
holeA = sc["A"][2]
for n in "ST":
    print(f"  Aの影の奥を{n}が撮っている割合: {sees(POS[n], holeA).mean():.0%}")
print(f"  Aの影の奥を、SかTが撮っている割合: {(sees(POS['S'], holeA) | sees(POS['T'], holeA)).mean():.0%}")

SIZE = (360, 440)


def render(points, colors, eye, look, fov=40.0, px=2):
    f = look - eye
    f = f / np.linalg.norm(f)
    rgt = np.cross(f, up)
    rgt /= np.linalg.norm(rgt)
    u = np.cross(rgt, f)
    q = points - eye
    x, y, z = q @ rgt, q @ u, q @ f
    k = (SIZE[1] / 2) / np.tan(np.radians(fov / 2))
    sx = (SIZE[0] / 2 + k * x / z).astype(int)
    sy = (SIZE[1] / 2 - k * y / z).astype(int)
    order = np.argsort(-z)
    img = np.full((SIZE[1], SIZE[0], 3), 24, np.uint8)
    c, sx, sy = colors[order], sx[order], sy[order]
    for dx in range(px):
        for dy in range(px):
            m = (sx + dx >= 0) & (sx + dx < SIZE[0]) & (sy + dy >= 0) & (sy + dy < SIZE[1])
            img[sy[m] + dy, sx[m] + dx] = c[m]
    return img


look = np.array([axis[0], 1.0, axis[2]])


def cloud(names):
    return np.concatenate([tree_pts[n] for n in names]), np.concatenate(
        [np.broadcast_to(BASE[n], (len(tree_pts[n]), 3)) for n in names]
    )


panels = [render(*cloud(n), POS[n].copy(), look.copy()) for n in "AST"]
panels += [
    render(*cloud("ST"), POS["A"].copy(), look.copy()),
    render(*cloud("AST"), POS["A"].copy(), look.copy()),
    render(*cloud("AST"), at(az0 + 180, 1.2), look.copy()),
]
img = Image.fromarray(np.hstack(panels))
draw = ImageDraw.Draw(img)
for i, h in enumerate(
    [
        "A from its scanner",
        "S from its scanner",
        "T from its scanner",
        "S+T seen from A's side",
        "A+S+T seen from A's side",
        "A+S+T seen from behind",
    ]
):
    draw.text((i * SIZE[0] + 6, 4), h, fill=(255, 220, 0))
img.save(out / f"layout_{tag}_overview.png")
print(out / f"layout_{tag}_overview.png")

# 影の奥の星(Aの方向から型抜き)と、AとSの間のスート
dA = np.array([axis[0], 0, axis[2]]) - POS["A"] * [1, 0, 1]
dA /= np.linalg.norm(dA)
TILE, FIELD = 200, 0.50


def star(x, y, k=5, inner=0.45):
    ang = np.arctan2(x, y) % (2 * np.pi / k)
    ang = np.minimum(ang, 2 * np.pi / k - ang)
    half = np.pi / k
    x2, y2 = inner * np.cos(half), inner * np.sin(half)
    rr = y2 / (y2 * np.cos(ang) - (x2 - 1.0) * np.sin(ang))
    return np.hypot(x, y) < rr


def heart(x, y):
    y = y * 1.15 + 0.15
    x = x * 1.15
    return (x * x + y * y - 1) ** 3 - x * x * y**3 < 0


def stem(x, y, top):
    return (np.abs(x) < 0.12 + 0.25 * np.clip(-y - 0.45, 0, 1)) & (y < top) & (y > -1.0)


def spade(x, y):
    body = heart(x / 0.92, -(y - 0.28) / 0.72)
    foot = (np.abs(x) < 0.07 + 0.33 * np.clip((-0.45 - y) / 0.55, 0, 1)) & (y < -0.1) & (y > -1.0)
    return body | foot


def diamond(x, y):
    return np.abs(x) / 0.75 + np.abs(y) < 1.0


def club(x, y):
    r = 0.42
    return (
        (x**2 + (y - 0.45) ** 2 < r * r)
        | ((x - 0.48) ** 2 + (y + 0.15) ** 2 < r * r)
        | ((x + 0.48) ** 2 + (y + 0.15) ** 2 < r * r)
        | stem(x, y, 0.1)
    )


def tile(names, c, d, size, fn, view_dir):
    u = np.cross(d, up)
    u /= np.linalg.norm(u)
    v = np.cross(u, d)
    vu = np.cross(view_dir, up)
    vu /= np.linalg.norm(vu)
    vv = np.cross(vu, view_dir)
    qs, cols, n_ink = [], [], {}
    for n in names:
        q = tree_pts[n] - c
        near = (np.linalg.norm(q, axis=1) < FIELD) & (np.abs(q @ d) < 0.40)
        q = q[near]
        ink = fn((q @ u) / (size / 2), (q @ v) / (size / 2))
        n_ink[n] = int(ink.sum())
        qs.append(q)
        cols.append(np.where(ink[:, None], INK, BASE[n]))
    q, col = np.concatenate(qs), np.concatenate(cols)
    order = np.argsort(-(q @ view_dir))
    q, col = q[order], col[order]
    img = np.full((TILE, TILE, 3), 24, np.uint8)
    sx = (TILE / 2 + (q @ vu) / FIELD * TILE).astype(int)
    sy = (TILE / 2 - (q @ vv) / FIELD * TILE).astype(int)
    for dx in range(2):
        for dy in range(2):
            m = (sx + dx >= 0) & (sx + dx < TILE) & (sy + dy >= 0) & (sy + dy < TILE)
            img[sy[m] + dy, sx[m] + dx] = col[m]
    return img, n_ink


# 星の中心: Aの影の奥で、Sから見える点の多い所
vis = sees(POS["S"], holeA)
hv = holeA[vis]
uA = np.cross(dA, up)
uA /= np.linalg.norm(uA)
hx = (hv - np.array([axis[0], 0, axis[2]])) @ uA
band = (hv[:, 1] > 0.35) & (hv[:, 1] < 0.80)
centers = []
for qx in (0.3, 0.5, 0.7):
    x0 = np.quantile(hx[band], qx)
    m = band & (np.abs(hx - x0) < 0.03)
    centers.append(hv[m][np.argsort(hv[m][:, 1])[len(hv[m]) // 2]])
rows = []
for names in ("S", "A"):
    row = []
    for size in (0.20, 0.25):
        for c in centers:
            img, n = tile(names, c, dA, size, star, dA)
            row.append(img)
            print(f"    星 {size * 100:.0f}cm / {names}だけ: 星に乗る点 {n[names]}")
    rows.append(np.hstack(row))
img = Image.fromarray(np.vstack(rows))
draw = ImageDraw.Draw(img)
draw.text(
    (4, 2), "S only: star behind A's shadow, 20 cm x3 places, 25 cm x3 places (seen from A)", fill=(255, 255, 255)
)
draw.text((4, TILE + 2), "A only: the star must not show", fill=(255, 255, 255))
img.save(out / f"layout_{tag}_star.png")
print(out / f"layout_{tag}_star.png")

# AとSの間のスート(2台の真ん中の方角から型抜き)。Aの影にかからない高さに置く
mid = (AZ["A"] + AZ["S"]) / 2
rows = []
shapes = [spade, heart, diamond, club]
cs = []
for h in (1.0, 1.25, 1.5, 1.75):
    o = at(mid, h)
    d = np.array([axis[0] - o[0], 0.0, axis[2] - o[2]])
    d /= np.linalg.norm(d)
    t = tree_scene.cast_rays(o3d.core.Tensor(np.hstack([o, d]).astype(np.float32)[None]))["t_hit"].numpy()[0]
    cs.append((o + d * t, d))
for names in ("A", "S"):
    row = []
    for size in (0.20, 0.25):
        for k, fn in enumerate(shapes):
            c, d = cs[k]
            img, n = tile(names, c, d, size, fn, d)
            row.append(img)
    rows.append(np.hstack(row))
img = Image.fromarray(np.vstack(rows))
draw = ImageDraw.Draw(img)
draw.text((4, 2), "A only: suits stencilled between A and S, 20 cm x4, 25 cm x4", fill=(255, 255, 255))
draw.text((4, TILE + 2), "S only", fill=(255, 255, 255))
img.save(out / f"layout_{tag}_suits.png")
print(out / f"layout_{tag}_suits.png")
