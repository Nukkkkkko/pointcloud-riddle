"""正面A・隣S・その先Tの3台で撮る置き方で、印を置ける場所を数えて1枚の絵にする。
星(影の奥)、スート(AとSの間)、ダミーのスート、色の丸(TとSの間)の順に場所を取る。
引数: OBJファイル、画像の出力先フォルダ、Aの方角、AからSまでの角度、SからTまでの角度、札(使わない)。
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


sc = {n: mini_scan(POS[n], 31 + i) for i, n in enumerate("AST")}
tree_pts = {n: sc[n][0] for n in "AST"}
holeA = sc["A"][2]
SUIT, DISC_R, STAR = 0.25, 0.04, 0.22
CELL = 0.025


def sees(pos, pts, tol=3e-3):
    dd = pts - pos
    dist = np.linalg.norm(dd, axis=1)
    t = scene.cast_rays(
        o3d.core.Tensor(np.hstack([np.broadcast_to(pos, dd.shape), dd / dist[:, None]]).astype(np.float32))
    )["t_hit"].numpy()
    return np.abs(t - dist) < tol


def horiz_dir(az):
    o = at(az, 0.0)
    d = np.array([axis[0] - o[0], 0.0, axis[2] - o[2]])
    return d / np.linalg.norm(d)


def coverage(pts, c, d, size):
    """型抜きの枠(差し渡し size の円)を CELL の升目に切り、点が入っている升目の割合。"""
    u = np.cross(d, up)
    u /= np.linalg.norm(u)
    q = pts - c
    near = (np.abs(q @ d) < 0.20) & (np.abs(q @ u) < size / 2) & (np.abs(q[:, 1]) < size / 2)
    q = q[near]
    n = int(round(size / CELL))
    ix = np.clip(((q @ u) / CELL + n / 2).astype(int), 0, n - 1)
    iy = np.clip((q[:, 1] / CELL + n / 2).astype(int), 0, n - 1)
    grid = np.zeros((n, n), bool)
    grid[iy, ix] = True
    yy, xx = np.mgrid[0:n, 0:n]
    disc = (xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2 <= (n / 2) ** 2
    return grid[disc].mean()


def greedy(cands, score, gap, taken=()):
    chosen = []
    for i in np.argsort(-score):
        c = cands[i]
        if all(np.linalg.norm(c - o) >= gap for o in list(chosen) + list(taken)):
            chosen.append(c)
    return chosen


rng = np.random.default_rng(0)
dAS = horiz_dir((AZ["A"] + AZ["S"]) / 2)
dTS = horiz_dir((AZ["T"] + AZ["S"]) / 2)
dA, dS, dT = horiz_dir(AZ["A"]), horiz_dir(AZ["S"]), horiz_dir(AZ["T"])
# 1) 影の奥の星を先に決める(頭と角の高さ。Sに写り、Aには写らない)
vis = sees(POS["S"], holeA, 0.01) & (holeA[:, 1] > 0.38) & (holeA[:, 1] < 0.80)
hv = holeA[vis][rng.choice(int(vis.sum()), min(800, int(vis.sum())), replace=False)]
cS = np.array([coverage(tree_pts["S"], c, dA, STAR) for c in hv])
cA = np.array([coverage(tree_pts["A"], c, dA, STAR) for c in hv])
okst = (cS >= 0.7) & (cA <= 0.02)
stars = greedy(hv[okst], cS[okst], 0.30)
print(
    f"星{STAR * 100:.0f}cmを置ける場所(影の奥の高さ0.38〜0.80m。Sに升目の70%以上が写り、Aには写らない): {len(stars)}か所"
)
star_c = stars[:1]
# 2) スート(AとSの両方に、升目の75%以上が写る場所。星から30cm以上)
cand = tree_pts["A"][rng.choice(len(tree_pts["A"]), 2500, replace=False)]
cand = cand[sees(POS["S"], cand, 0.01)]
covA = np.array([coverage(tree_pts["A"], c, dAS, SUIT) for c in cand])
covS = np.array([coverage(tree_pts["S"], c, dAS, SUIT) for c in cand])
ok = (covA >= 0.75) & (covS >= 0.75) & np.array([all(np.linalg.norm(c - o) >= 0.30 for o in star_c) for c in cand])
suits = greedy(cand[ok], np.minimum(covA, covS)[ok], 0.36)
side = np.cross(dA, up)
print(
    f"スート{SUIT * 100:.0f}cmを置ける場所(AとSの両方に升目の75%以上): 互いに36cm離して {len(suits)}か所 "
    + " ".join(f"(高さ{c[1]:.2f}, 左右{(c - axis) @ side:+.2f})" for c in suits)
)


def tri_angle(a, b, c):
    def ang(p, q, r):
        v1, v2 = q - p, r - p
        return np.degrees(np.arccos(np.clip(v1 @ v2 / np.linalg.norm(v1) / np.linalg.norm(v2), -1, 1)))

    return min(ang(a, b, c), ang(b, a, c), ang(c, a, b))


best = max(
    (
        (tri_angle(suits[i], suits[j], suits[k]), (i, j, k))
        for i in range(len(suits))
        for j in range(i + 1, len(suits))
        for k in range(j + 1, len(suits))
    ),
    default=(0, None),
)
print(f"  3つ選んだときの三角形の最小の角(大きいほどよい。20°以上が条件): {best[0]:.0f}°")
real = [suits[i] for i in best[1]] if best[1] else suits[:3]


# 3) ダミーのスート: Aに写らない面(SやTの側)と、Aにしか写らない面
def exclusive(name, others, d):
    c0 = tree_pts[name][rng.choice(len(tree_pts[name]), 2500, replace=False)]
    a = np.array([coverage(tree_pts[name], c, d, SUIT) for c in c0])
    b = np.max([[coverage(tree_pts[o], c, d, SUIT) for c in c0] for o in others], axis=0)
    m = (a >= 0.75) & (b <= 0.05)
    return greedy(c0[m], a[m], 0.36, list(suits) + list(star_c))


dumT = exclusive("T", ["A"], dT)
dumA = exclusive("A", ["S", "T"], dA)
print(f"ダミーのスート{SUIT * 100:.0f}cm: Tに写りAに写らない場所 {len(dumT)}か所、Aにしか写らない場所 {len(dumA)}か所")
# 4) 1段階目の色の丸(TとSの両方に写る、半径4cm)
cand2 = tree_pts["S"][rng.choice(len(tree_pts["S"]), 2500, replace=False)]
cand2 = cand2[sees(POS["T"], cand2, 0.01)]
cntS = np.array([(np.linalg.norm(tree_pts["S"] - c, axis=1) < DISC_R).sum() for c in cand2])
cntT = np.array([(np.linalg.norm(tree_pts["T"] - c, axis=1) < DISC_R).sum() for c in cand2])
taken = list(suits) + list(star_c) + list(dumT[:2])
far = np.array([all(np.linalg.norm(c - o) >= 0.22 for o in taken) for c in cand2])
okd = (cntS >= 12) & (cntT >= 12) & far
discs = greedy(cand2[okd], np.minimum(cntS, cntT)[okd].astype(float), 0.34)
print(
    f"色の丸(半径{DISC_R * 100:.0f}cm、TとSの両方に12点以上。スートの候補・星・ダミー2つを置いたあとで): 互いに34cm離して {len(discs)}か所"
)

marks = []
fns = [spade, heart, diamond, club]
PINK = np.array([255, 70, 200], np.uint8)
for i, c in enumerate(real):
    marks.append((c, dAS, SUIT, fns[i], PINK))
for i, c in enumerate(dumT[:2]):
    marks.append((c, dT, SUIT, fns[(i + 1) % 4], PINK))
for i, c in enumerate(dumA[:1]):
    marks.append((c, dA, SUIT, fns[3], PINK))
for c in star_c:
    marks.append((c, dA, STAR, star, np.array([255, 240, 60], np.uint8)))
DCOL = [[255, 255, 255], [40, 40, 40], [255, 140, 30], [150, 60, 255], [0, 230, 230], [130, 80, 30]]
disc_fn = lambda x, y: x * x + y * y < 1
for i, c in enumerate(discs[:6]):
    marks.append((c, dTS, DISC_R * 2, disc_fn, np.array(DCOL[i], np.uint8)))
BASEC = {
    "A": np.array([235, 110, 110], np.uint8),
    "S": np.array([110, 200, 120], np.uint8),
    "T": np.array([90, 150, 235], np.uint8),
}


def painted(n):
    p = tree_pts[n]
    col = np.broadcast_to(BASEC[n], (len(p), 3)).copy()
    for c, d, size, fn, ink in marks:
        u = np.cross(d, up)
        u /= np.linalg.norm(u)
        q = p - c
        m = (
            (np.abs(q @ d) < 0.12)
            & (np.linalg.norm(q, axis=1) < size * 0.8)
            & fn((q @ u) / (size / 2), q[:, 1] / (size / 2))
        )
        col[m] = ink
    return p, col


SIZE = (430, 520)


def render(points, colors, eye, look, fov=38.0, px=2):
    f = look - eye
    f = f / np.linalg.norm(f)
    rgt = np.cross(f, up)
    rgt /= np.linalg.norm(rgt)
    uu = np.cross(rgt, f)
    q = points - eye
    x, y, z = q @ rgt, q @ uu, q @ f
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


look = np.array([axis[0], 1.05, axis[2]])
P = {n: painted(n) for n in "AST"}
cat = lambda names: (np.concatenate([P[n][0] for n in names]), np.concatenate([P[n][1] for n in names]))
panels = [
    render(*P["A"], POS["A"].copy(), look.copy()),
    render(*P["S"], POS["S"].copy(), look.copy()),
    render(*P["T"], POS["T"].copy(), look.copy()),
    render(*cat("ST"), at((AZ["S"] + AZ["T"]) / 2), look.copy()),
    render(*cat("AST"), at((AZ["A"] + AZ["S"]) / 2), look.copy()),
]
img = Image.fromarray(np.hstack(panels))
draw = ImageDraw.Draw(img)
for i, h in enumerate(["A alone", "S alone", "T alone", "S+T from between them", "A+S+T from between A and S"]):
    draw.text((i * SIZE[0] + 6, 4), h, fill=(255, 220, 0))
img.save(out / "marks_plan.png")
print(out / "marks_plan.png")
