"""イテレーション3と4:段2のスートと段3の星の場所を決めるための、候補の絵と数値を出す。使い捨て。

既定の設定(段1の色の丸あり)で実際のデータ生成を通し、そのスキャンの点に、候補の場所の印を型抜きで塗って描く。
候補の場所は、イテレーション2で段2・段3のために空けた場所(test_markers_export.py の RESERVED_SPOTS)を使う。
  - suits.png:スートの候補ごとに、Aの撮影位置とSの撮影位置から寄って見た絵(♠と♣、25cmと30cm)
  - suits_overview.png:A だけ、S だけを、それぞれの撮影位置から見た全体の絵に、候補の番号を付けたもの
  - star.png:影の奥の星(S だけ、A だけ、3つを重ねて Aの撮影位置から)
  - 標準出力:候補ごとの塗れる点数(A、S、T)、3つの組の三角形の最小の角、片方にしか写らない場所、偽の組み方のずれ
使い方(リポジトリのルートで):
  uv run --project datagen python datagen/trials/it3_marks.py <出力先のフォルダ>
"""

import sys
from itertools import combinations, permutations
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pcgen.cli import generate
from pcgen.config import load_config

CONFIG = Path(__file__).resolve().parents[1] / "config.toml"
UP = np.array([0.0, 1.0, 0.0])
DEPTH = 0.12
SUIT_SPOTS = [
    (0.056, 0.878, 0.424),
    (-0.091, 1.684, 0.173),
    (-0.003, 1.262, 0.325),
    (-0.353, 0.924, 0.270),
    (-0.400, 0.471, 0.445),
    (0.004, 2.086, 0.065),
    (-0.264, 1.214, 0.056),
    (0.250, 0.497, 0.517),
    (-0.566, 0.487, 0.123),
]
STAR_SPOT = (-0.102, 0.461, 0.565)
INK = np.array([255, 70, 200], np.uint8)  # 試しの色(桃)
STAR_INK = np.array([255, 150, 30], np.uint8)  # 試しの色(橙)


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


def star(x, y, k=5, inner=0.45):
    ang = np.arctan2(x, y) % (2 * np.pi / k)
    ang = np.minimum(ang, 2 * np.pi / k - ang)
    half = np.pi / k
    x2, y2 = inner * np.cos(half), inner * np.sin(half)
    rr = y2 / (y2 * np.cos(ang) - (x2 - 1.0) * np.sin(ang))
    return np.hypot(x, y) < rr


def horiz_dir(azimuth_deg):
    """方角の位置から、原点の縦軸へ向かう水平の向き(markers.py の奥行きの向きと同じ)。"""
    a = np.radians(azimuth_deg)
    return np.array([-np.cos(a), 0.0, -np.sin(a)])


def inside(points, center, direction_deg, size, fn):
    """型抜きで塗る点(markers.py と同じ測り方。形は差し渡し size の枠の中で fn が真の所)。"""
    d = horiz_dir(direction_deg)
    side = np.cross(d, UP)
    q = points - np.asarray(center)
    return (np.abs(q @ d) <= DEPTH) & fn((q @ side) / (size / 2), q[:, 1] / (size / 2))


SIZE = 200
TILE = 150


def render(points, colors, eye, look, fov, size=(SIZE, SIZE), px=2):
    f = look - eye
    f = f / np.linalg.norm(f)
    rgt = np.cross(f, UP)
    rgt /= np.linalg.norm(rgt)
    uu = np.cross(rgt, f)
    q = points - eye
    x, y, z = q @ rgt, q @ uu, q @ f
    k = (size[1] / 2) / np.tan(np.radians(fov / 2))
    keep = z > 0.1
    sx = (size[0] / 2 + k * x[keep] / z[keep]).astype(int)
    sy = (size[1] / 2 - k * y[keep] / z[keep]).astype(int)
    order = np.argsort(-z[keep])
    img = np.full((size[1], size[0], 3), 13, np.uint8)
    c, sx, sy = colors[keep][order], sx[order], sy[order]
    for dx in range(px):
        for dy in range(px):
            m = (sx + dx >= 0) & (sx + dx < size[0]) & (sy + dy >= 0) & (sy + dy < size[1])
            img[sy[m] + dy, sx[m] + dx] = c[m]
    return img, (rgt, uu, f, k)


def project(p, eye, basis, size):
    rgt, uu, f, k = basis
    q = np.asarray(p) - eye
    return size[0] / 2 + k * (q @ rgt) / (q @ f), size[1] / 2 - k * (q @ uu) / (q @ f)


def min_angle(a, b, c):
    def angle(p, q, r):
        v, w = q - p, r - p
        return np.degrees(np.arccos(np.clip(v @ w / np.linalg.norm(v) / np.linalg.norm(w), -1, 1)))

    return min(angle(a, b, c), angle(b, a, c), angle(c, a, b))


def mean_error_mm(moving, base):
    p, q = moving - moving.mean(0), base - base.mean(0)
    u, _, vt = np.linalg.svd(p.T @ q)
    d = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))])
    rotation = vt.T @ d @ u.T
    return float(np.linalg.norm(p @ rotation.T - q, axis=1).mean() * 1000)


def coverage(pts, c, d, size, cell=0.025):
    """型抜きの枠(差し渡し size の円)を cell の升目に切り、点が入っている升目の割合(twr_marksplan.py と同じ)。"""
    u = np.cross(d, UP)
    q = pts - c
    near = (np.abs(q @ d) < 0.20) & (np.abs(q @ u) < size / 2) & (np.abs(q[:, 1]) < size / 2)
    q = q[near]
    n = round(size / cell)
    ix = np.clip(((q @ u) / cell + n / 2).astype(int), 0, n - 1)
    iy = np.clip((q[:, 1] / cell + n / 2).astype(int), 0, n - 1)
    grid = np.zeros((n, n), bool)
    grid[iy, ix] = True
    yy, xx = np.mgrid[0:n, 0:n]
    return grid[(xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2 <= (n / 2) ** 2].mean()


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    config = load_config(CONFIG)
    kept, _, _, _, _ = generate(config)
    stage = config.stages[0]
    T, S, A = stage.base, stage.moving, stage.reveal[0]
    scans = {s.name: s for s in kept}
    world = {n: s.exact_world for n, s in scans.items()}
    pos = {n: s.pose.position for n, s in scans.items()}
    az = {s.name: s.azimuth_deg for s in config.scanners}
    suit_dir = (az[A] + az[S]) / 2

    # --- 1. スートの候補ごとの点数と、寄った絵 ---
    print(f"スートの型抜きの方角: {suit_dir}°(AとSのまん中)")
    print("候補  高さ    A点数(♠25/♣25/♠30)   S点数(♠25/♣25/♠30)   T点数(4種の最大 25cm / 30cm)")
    rows = []
    # 型抜きの向きの側(AとSのまん中の方角、距離3.5m、高さ1m)から見る。読者がその向きへ回したときの見え方
    a = np.radians(suit_dir)
    eye_mid = np.array([3.5 * np.cos(a), 1.0, 3.5 * np.sin(a)])
    for i, c in enumerate(SUIT_SPOTS, 1):
        counts = {
            n: [
                int(inside(world[n], c, suit_dir, sz, fn).sum())
                for fn, sz in ((spade, 0.25), (club, 0.25), (spade, 0.30))
            ]
            for n in (A, S)
        }
        t_max = [
            max(int(inside(world[T], c, suit_dir, sz, fn).sum()) for fn in (spade, heart, diamond, club))
            for sz in (0.25, 0.30)
        ]
        print(f"{i:>3}  {c[1]:.2f}m   {counts[A]}   {counts[S]}   {t_max}")
        tiles = []
        for name, eye in ((A, pos[A]), (A, eye_mid), (S, eye_mid)):
            for size in (0.25, 0.30):
                for fn in (spade, club):
                    col = scans[name].colors.copy()
                    col[inside(world[name], c, suit_dir, size, fn)] = INK
                    img, _ = render(world[name], col, eye, np.asarray(c), 14.0, size=(TILE, TILE))
                    tiles.append(img)
        rows.append(np.hstack(tiles))
    sheet = Image.fromarray(np.vstack(rows))
    draw = ImageDraw.Draw(sheet)
    heads = [
        f"{n} {v} {s}cm {f}"
        for n, v in (("A", "fromA"), ("A", "fromMid"), ("S", "fromMid"))
        for s in (25, 30)
        for f in ("spade", "club")
    ]
    for j, h in enumerate(heads):
        draw.text((j * TILE + 4, 2), h, fill=(255, 220, 0))
    for i in range(len(SUIT_SPOTS)):
        draw.text((4, i * TILE + 14), f"#{i + 1}", fill=(255, 255, 255))
    sheet.save(out / "suits.png")

    # --- 2. 全体の絵(候補の番号つき) ---
    look = np.array([0.0, 1.05, 0.0])
    panels = []
    for name in (A, S):
        col = scans[name].colors.copy()
        for c in SUIT_SPOTS:
            col[inside(world[name], c, suit_dir, 0.25, spade)] = INK
        img, basis = render(world[name], col, pos[name], look, 40.0, size=(520, 620))
        pil = Image.fromarray(img)
        d = ImageDraw.Draw(pil)
        for i, c in enumerate(SUIT_SPOTS, 1):
            x, y = project(c, pos[name], basis, (520, 620))
            d.text((x + 16, y - 6), f"#{i}", fill=(255, 255, 0))
        d.text((6, 4), f"{name} ({'A' if name == A else 'S'}) alone, from its scanner", fill=(255, 220, 0))
        panels.append(np.asarray(pil))
    Image.fromarray(np.hstack(panels)).save(out / "suits_overview.png")

    # --- 3. 3つの組の三角形の最小の角 ---
    print("\n本物のスート3つの組(三角形の最小の角が30°以上のもの。大きい順に上から10)")
    combos = sorted(
        ((min_angle(*np.array([SUIT_SPOTS[i] for i in t])), t) for t in combinations(range(len(SUIT_SPOTS)), 3)),
        reverse=True,
    )
    for angle, t in combos[:10]:
        print(f"  #{t[0] + 1} #{t[1] + 1} #{t[2] + 1}: {angle:.0f}°")

    # --- 4. 片方のスキャンにしか写らない場所(偽の組とダミーの置き場) ---
    rng = np.random.default_rng(0)
    taken = [np.asarray(c) for c in [*SUIT_SPOTS, STAR_SPOT]]

    def only_in(name, others, direction):
        cand = world[name][rng.choice(len(world[name]), 3000, replace=False)]
        cand = cand[(cand[:, 1] > 0.25) & (cand[:, 1] < 2.0)]
        d = horiz_dir(direction)
        own = np.array([coverage(world[name], c, d, 0.25) for c in cand])
        other = np.max([[coverage(world[o], c, d, 0.25) for c in cand] for o in others], axis=0)
        ok = (own >= 0.75) & (other <= 0.0)
        chosen = []
        for k in np.argsort(-own[ok]):
            c = cand[ok][k]
            if all(np.linalg.norm(c - o) >= 0.36 for o in [*chosen, *taken]):
                chosen.append(c)
        return chosen

    a_only = only_in(A, [S, T], az[A])
    s_only = only_in(S, [A, T], az[S])
    t_only = only_in(T, [A, S], az[T])
    for label, spots, direction in (("Aだけ", a_only, az[A]), ("Sだけ", s_only, az[S]), ("Tだけ", t_only, az[T])):
        print(f"\n{label}に写る場所(25cm、升目の75%以上、ほかは0、方角{direction}°): {len(spots)}か所")
        for c in spots[:6]:
            print(f"  ({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f})")

    # --- 5. 偽の組み方のずれ(上位の組ごとに、偽の♣を Aだけ1つ + Sだけ1つ に置いた場合) ---
    stage1_on_s = [np.asarray(p) for p in (m.center for m in config.markers if S in m.visible_in)]
    if a_only and s_only:
        print("\n偽の組み方のずれの最小(本物3つ+偽の♣。Sの側には段1の色の丸も含める。正しい1通りを除く)")
        for angle, t in combos[:5]:
            real = [np.asarray(SUIT_SPOTS[i]) for i in t]
            a_side = [*real, a_only[0]]
            s_side = [*real, s_only[0], *stage1_on_s]
            worst = min(
                mean_error_mm(np.array([s_side[j] for j in sj]), np.array([a_side[i] for i in ai]))
                for ai in combinations(range(len(a_side)), 3)
                for ss in combinations(range(len(s_side)), 3)
                for sj in permutations(ss)
                if not (ai == (0, 1, 2) and sj == (0, 1, 2))
            )
            print(f"  #{t[0] + 1} #{t[1] + 1} #{t[2] + 1}: {worst:.1f} mm")

    # --- 6. 影の奥の星 ---
    print("\n影の奥の星(方角はAの方角。Aの撮影位置から見て星の形になるように塗る)")
    tiles = []
    for size in (0.22, 0.26):
        cnt = {n: int(inside(world[n], STAR_SPOT, az[A], size, star).sum()) for n in (A, S, T)}
        print(f"  {size * 100:.0f}cm: 塗れる点 A={cnt[A]} S={cnt[S]} T={cnt[T]}")
        for name in (S, A):
            col = scans[name].colors.copy()
            col[inside(world[name], STAR_SPOT, az[A], size, star)] = STAR_INK
            img, _ = render(world[name], col, pos[name], np.asarray(STAR_SPOT), 16.0)
            tiles.append(img)
    # 3つを正解の位置に重ねて、Aの撮影位置から(星は22cm)
    allp = np.concatenate([world[n] for n in (A, S, T)])
    allc = np.concatenate(
        [
            np.where(inside(world[n], STAR_SPOT, az[A], 0.22, star)[:, None], STAR_INK, scans[n].colors)
            for n in (A, S, T)
        ]
    )
    wide, _ = render(allp, allc, pos[A], np.array([0.0, 0.8, 0.0]), 30.0, size=(400, 400))
    left = np.vstack([np.hstack(tiles[0:2]), np.hstack(tiles[2:4])])
    canvas = np.full((400, 400 + 400, 3), 13, np.uint8)
    canvas[:, :400] = left
    canvas[:, 400:] = wide
    pil = Image.fromarray(canvas)
    d = ImageDraw.Draw(pil)
    for (x, y), h in zip(
        ((4, 2), (204, 2), (4, 202), (204, 202), (404, 2)),
        ("S 22cm", "A 22cm", "S 26cm", "A 26cm", "A+S+T from A's scanner (22cm)"),
        strict=True,
    ):
        d.text((x, y), h, fill=(255, 220, 0))
    pil.save(out / "star.png")
    print(f"\n絵: {out / 'suits.png'}, {out / 'suits_overview.png'}, {out / 'star.png'}")


if __name__ == "__main__":
    main()
