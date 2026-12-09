"""イテレーション2:段1の色の丸(本物3つ、ダミー2つ)の場所を選ぶ。使い捨て。

既定の設定(印なし)でスキャンし、`twr_marksplan.py` と同じ決まりで、段2・段3の場所(影の奥の星、スート、
ダミーのスート)を先に取る。そこから22cm以上離れた所に、要件の条件を満たす色の丸5つを選ぶ。
  本物3つ:TとSに12点以上、Aに0点。互いに34cm以上。三角形の最小の角30°以上。
  ダミー2つ:桃はTだけ、黒はSだけ(もう片方とAに0点)。
  偽の組み方(96通りのうち、正しい1通りを除く)は、どれもずれが40mm以上。
  TやSのどの3つの中心の点を選んでも、三角形の最小の角が15°以上(ビューアは10°未満を一直線として断る)。
  中心は面の上の点にし、各スキャンで中心から塗った点まで5cm以内にする。
  丸が丸に見えるように、塗る点は20点以上で、型抜きの向きに正対した面(法線との内積が0.6以上)の上にあり、
  高さは0.25〜2.0m(地面際とてっぺんの星の近くを避ける)。
結果は、config.toml に貼る [[marker]] と、テストに貼る段2・段3の場所(RESERVED_SPOTS)として出す。
最後に、pcgen の paint_markers と check_visibility で通して、各スキャンの塗った点数を出す
(間、距離、ずれ、角、近さは、既定の設定の通しのテスト test_markers_export.py が確かめる)。
使い方(リポジトリのルートで):
  uv run --project datagen python datagen/trials/it2_discs.py [--seed 0] [--tries 200000] [--candidates 10000]
    [--min-pick-angle 15] [--keep-real]
"""

import argparse
import dataclasses
from itertools import combinations, permutations
from pathlib import Path

import numpy as np
import open3d as o3d

from pcgen.cli import generate
from pcgen.config import MarkerSpec, load_config
from pcgen.markers import check_visibility, paint_markers
from pcgen.mesh import Target, load_target
from pcgen.scanner import build_scene

CONFIG = Path(__file__).resolve().parents[1] / "config.toml"
UP = np.array([0.0, 1.0, 0.0])
# 色の丸(試しの値。結果は config.toml に書く)。色は、スキャナのベース色と重ならない値にする。
RADIUS, DEPTH = 0.04, 0.12
SUIT, STAR, CELL = 0.25, 0.22, 0.025  # twr_marksplan.py と同じ(段2のスート、段3の星、升目)
SPACING, RESERVED_GAP, NEAREST, MIN_ANGLE, MIN_FALSE_MM = 0.34, 0.22, 0.05, 30.0, 40.0
# 場所の選び方で求める点数、面の正対の度合い、中心の高さの範囲(地面際とてっぺんを避ける)
SOLID, FACING, HEIGHTS = 20, 0.6, (0.25, 2.0)
REACH = float(np.hypot(RADIUS, DEPTH))
DUMMY_DIRECTIONS = np.arange(90.0, 271.0, 22.5)
COLORS = {
    "red": (230, 25, 75),
    "yellow": (255, 225, 25),
    "white": (255, 255, 255),
    "pink": (255, 150, 210),
    "black": (80, 80, 80),  # 濃い灰色。背景(13,17,23)との明暗の差が、(30,30,30)では約1.1:1しかなく、穴に見えた
}


def horiz_dir(azimuth_deg):
    """方角の位置から、原点の縦軸へ向かう水平の向き(markers.py の奥行きの向きと同じ)。"""
    a = np.radians(azimuth_deg)
    return np.array([-np.cos(a), 0.0, -np.sin(a)])


def mean_errors(moving, base):
    """(K, 3, 3) の動かす点と基準の点を、1つずつ最小二乗(Kabsch法)で重ねたあとの、平均の距離(mm)。tests/helpers.py の mean_error_mm と同じ。"""
    p, q = moving - moving.mean(1, keepdims=True), base - base.mean(1, keepdims=True)
    u, _, vt = np.linalg.svd(np.einsum("kni,knj->kij", p, q))
    ut, v = u.transpose(0, 2, 1), vt.transpose(0, 2, 1)
    d = np.ones((len(p), 3))
    d[:, 2] = np.sign(np.linalg.det(v @ ut))
    rotation = v @ (d[:, :, None] * ut)
    return np.linalg.norm(p @ rotation.transpose(0, 2, 1) - q, axis=2).mean(1) * 1000


def min_angle(a, b, c):
    def angle(p, q, r):
        v, w = q - p, r - p
        return np.degrees(np.arccos(np.clip(v @ w / np.linalg.norm(v) / np.linalg.norm(w), -1, 1)))

    return min(angle(a, b, c), angle(b, a, c), angle(c, a, b))


def greedy(cands, score, gap, taken=()):
    chosen = []
    for i in np.argsort(-score):
        if all(np.linalg.norm(cands[i] - o) >= gap for o in [*chosen, *taken]):
            chosen.append(cands[i])
    return chosen


def main() -> None:
    parser = argparse.ArgumentParser(description="段1の色の丸の場所を選ぶ")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--tries", type=int, default=200_000, help="場所の組を試す回数")
    parser.add_argument("--candidates", type=int, default=10_000, help="SとTそれぞれの、場所の候補にする点の数")
    parser.add_argument(
        "--min-pick-angle",
        type=float,
        default=15.0,
        help="TやSのどの3つの中心の点を選んでも、三角形の最小の角がこれ以上(度。仮の値。ビューアの一直線の境10°に余裕を足す)",
    )
    parser.add_argument("--keep-real", action="store_true", help="本物3つは config.toml のままにし、ダミーだけ選ぶ")
    args = parser.parse_args()

    config_with_markers = load_config(CONFIG)
    config = dataclasses.replace(config_with_markers, markers=())
    kept, excluded, _, _ = generate(config)
    stage = config.stages[0]
    T, S, A = stage.base, stage.moving, stage.reveal[0]
    world = {s.name: s.exact_world for s in kept}
    normals = {s.name: s.normals_world for s in kept}
    pos = {s.name: s.pose.position for s in kept}
    azimuth = {s.name: s.azimuth_deg for s in config.scanners}
    target = load_target(config.mesh_path, config.texture_path, config.length_m, config.anchor, config.exclude)
    scene = build_scene(target)
    tree_triangles = np.asarray(target.mesh.triangles)[target.triangle_objects == target.object_ids([config.anchor])[0]]
    tree = o3d.geometry.TriangleMesh(target.mesh.vertices, o3d.utility.Vector3iVector(tree_triangles))
    tree_scene = build_scene(Target(mesh=tree, texture=None))
    trees = {
        n: o3d.geometry.KDTreeFlann(o3d.geometry.PointCloud(o3d.utility.Vector3dVector(w))) for n, w in world.items()
    }
    rng = np.random.default_rng(args.seed)

    def cast(sc, origin, dirs):
        rays = np.hstack([np.broadcast_to(origin, dirs.shape), dirs]).astype(np.float32)
        return sc.cast_rays(o3d.core.Tensor(rays))["t_hit"].numpy()

    def sees(name, pts, tol=0.01):
        d = pts - pos[name]
        dist = np.linalg.norm(d, axis=1)
        return np.abs(cast(scene, pos[name], d / dist[:, None]) - dist) < tol

    def coverage(pts, c, d, size):
        """型抜きの枠(差し渡し size の円)を CELL の升目に切り、点が入っている升目の割合。"""
        u = np.cross(d, UP)
        q = pts - c
        near = (np.abs(q @ d) < 0.20) & (np.abs(q @ u) < size / 2) & (np.abs(q[:, 1]) < size / 2)
        q = q[near]
        n = round(size / CELL)
        ix = np.clip(((q @ u) / CELL + n / 2).astype(int), 0, n - 1)
        iy = np.clip((q[:, 1] / CELL + n / 2).astype(int), 0, n - 1)
        grid = np.zeros((n, n), bool)
        grid[iy, ix] = True
        yy, xx = np.mgrid[0:n, 0:n]
        return grid[(xx - n / 2 + 0.5) ** 2 + (yy - n / 2 + 0.5) ** 2 <= (n / 2) ** 2].mean()

    # --- 段2・段3の場所を先に取る(twr_marksplan.py と同じ決まり) ---
    dA, dAS = horiz_dir(azimuth[A]), horiz_dir((azimuth[A] + azimuth[S]) / 2)
    dT = horiz_dir(azimuth[T])
    # 影の奥(Aのレイがトナカイに当たり、その奥でツリーに当たる所)の星。Sに写り、Aには写らない
    deer = next(e for e in excluded if e.name == A).exact_world - pos[A]
    deer /= np.linalg.norm(deer, axis=1, keepdims=True)
    t = cast(tree_scene, pos[A], deer)
    hole = pos[A] + deer[np.isfinite(t)] * t[np.isfinite(t), None]
    hole = hole[sees(S, hole) & (hole[:, 1] > 0.38) & (hole[:, 1] < 0.80)]
    hole = hole[rng.choice(len(hole), min(800, len(hole)), replace=False)]
    cov_s = np.array([coverage(world[S], c, dA, STAR) for c in hole])
    cov_a = np.array([coverage(world[A], c, dA, STAR) for c in hole])
    ok = (cov_s >= 0.7) & (cov_a <= 0.02)
    stars = greedy(hole[ok], cov_s[ok], 0.30)
    # スート(AとSの両方に升目の75%以上が写る。星から30cm以上、互いに36cm以上)
    cand = world[A][rng.choice(len(world[A]), 2500, replace=False)]
    cand = cand[sees(S, cand)]
    cov_a = np.array([coverage(world[A], c, dAS, SUIT) for c in cand])
    cov_s = np.array([coverage(world[S], c, dAS, SUIT) for c in cand])
    ok = (cov_a >= 0.75) & (cov_s >= 0.75) & np.array([all(np.linalg.norm(c - o) >= 0.30 for o in stars) for c in cand])
    suits = greedy(cand[ok], np.minimum(cov_a, cov_s)[ok], 0.36)

    def exclusive(name, others, d):
        """name に升目の75%以上が写り、others には5%以下しか写らない場所(ダミーのスート)。"""
        c0 = world[name][rng.choice(len(world[name]), 2500, replace=False)]
        own = np.array([coverage(world[name], c, d, SUIT) for c in c0])
        other = np.max([[coverage(world[o], c, d, SUIT) for c in c0] for o in others], axis=0)
        ok = (own >= 0.75) & (other <= 0.05)
        return greedy(c0[ok], own[ok], 0.36, [*suits, *stars])

    dummy_suits = exclusive(T, [A], dT) + exclusive(A, [S, T], dA)
    reserved = (
        [("星", c) for c in stars] + [("スート", c) for c in suits] + [("ダミーのスート", c) for c in dummy_suits]
    )
    reserved_points = np.array([c for _, c in reserved])
    print(f"段2・段3の場所:星 {len(stars)}、スート {len(suits)}、ダミーのスート {len(dummy_suits)}")

    # --- 色の丸の候補(スキャンの点の上。mm に丸める)と、写り方 ---
    def painted(n, c, direction):
        """スキャン n の、型抜きの枠の中の点の数、中心からいちばん近い点までの距離(0点なら無限大)、
        面の向きと型抜きの向きの合い具合(法線と向きの内積の絶対値の中央値。1に近いほど、面が向きに正対している)。"""
        idx = np.asarray(trees[n].search_radius_vector_3d(c, REACH)[1], dtype=int)
        d = horiz_dir(direction)
        off = world[n][idx] - c
        inside = (np.abs(off @ d) <= DEPTH) & ((off @ np.cross(d, UP)) ** 2 + off[:, 1] ** 2 <= RADIUS**2)
        if not inside.any():
            return 0, np.inf, 1.0
        facing = float(np.median(np.abs(normals[n][idx][inside] @ d)))
        return int(inside.sum()), float(np.linalg.norm(off[inside], axis=1).min()), facing

    def readable(x):
        """塗った点が、中心の近くにあり、型抜きの向きに正対した面の上にある(丸が丸に見える)。"""
        return x[1] <= NEAREST and x[2] >= FACING

    minimum = config.marker_min_points
    solid = max(minimum, SOLID)  # 場所の選び方は、最低数より余裕のある点数(丸が丸に見えるように)を求める
    real_direction = (azimuth[S] + azimuth[T]) / 2
    reals, pinks, blacks = [], [], []
    for source in (S, T):
        for c in np.round(world[source][rng.choice(len(world[source]), args.candidates, replace=False)], 3):
            if np.linalg.norm(reserved_points - c, axis=1).min() < RESERVED_GAP or not HEIGHTS[0] <= c[1] <= HEIGHTS[1]:
                continue
            r = {n: painted(n, c, real_direction) for n in world}
            if r[A][0] == 0 and r[S][0] >= solid and r[T][0] >= solid and readable(r[S]) and readable(r[T]):
                reals.append(c)
            # ダミーは、片方のスキャン(only)だけに写る向きのうち、点がいちばん多い向きを使う
            only, other, pool = (T, S, pinks) if source == T else (S, T, blacks)
            options = []
            for d in DUMMY_DIRECTIONS:
                r = {n: painted(n, c, d) for n in world}
                if r[A][0] == 0 and r[other][0] == 0 and r[only][0] >= solid and readable(r[only]):
                    options.append((r[only][0], d))
            if options:
                pool.append((c, max(options)[1]))
    print(f"候補:本物 {len(reals)}、桃(Tだけ) {len(pinks)}、黒(Sだけ) {len(blacks)}")
    reals = np.array(reals)

    # --- 偽の組み方(T側の3つ × S側の3つ × 対応のつけ方。正しい1通りを除く)のずれが、すべて40mm以上の組を探す ---
    pairings = [(t, s) for t in combinations(range(4), 3) for ss in combinations(range(4), 3) for s in permutations(ss)]
    pairings.remove(((0, 1, 2), (0, 1, 2)))
    t_index, s_index = np.array([p[0] for p in pairings]), np.array([p[1] for p in pairings])
    chosen, best_error = None, 0.0
    kept_real = np.array([m.center for m in config_with_markers.markers if not m.dummy])
    for _ in range(args.tries):
        r = kept_real if args.keep_real else reals[rng.choice(len(reals), 3, replace=False)]
        if min(np.linalg.norm(r[i] - r[j]) for i, j in ((0, 1), (0, 2), (1, 2))) < SPACING:
            continue
        if min_angle(*r) < MIN_ANGLE:
            continue
        pink, black = pinks[rng.integers(len(pinks))], blacks[rng.integers(len(blacks))]
        others = np.array([*r, pink[0], black[0]])
        # ダミーと、ほかの4つの間(本物3つの間は上で確かめた)
        if min(np.linalg.norm(others[i] - others[j]) for i, j in combinations(range(5), 2) if j >= 3) < SPACING:
            continue
        t_points, s_points = np.array([*r, pink[0]]), np.array([*r, black[0]])
        # TやSのどの3つの中心の点を選んでも、三角形の最小の角が --min-pick-angle 以上(ビューアの一直線の境は10°)
        if min(min_angle(*c) for p in (t_points, s_points) for c in combinations(p, 3)) < args.min_pick_angle:
            continue
        error = mean_errors(s_points[s_index], t_points[t_index]).min()
        if error > best_error:
            chosen, best_error = (r, pink, black), error
    if chosen is None or best_error < MIN_FALSE_MM:
        raise SystemExit(f"条件を満たす組が見つかりません(偽の組のずれの最大: {best_error:.1f} mm)")
    r, pink, black = chosen

    # --- pcgen の処理を通して、写り方を確かめる ---
    specs = tuple(
        MarkerSpec(name, "circle", tuple(map(float, c)), RADIUS, float(d), DEPTH, COLORS[name], dummy, visible_in)
        for name, c, d, dummy, visible_in in (
            ("red", r[0], real_direction, False, (T, S)),
            ("yellow", r[1], real_direction, False, (T, S)),
            ("white", r[2], real_direction, False, (T, S)),
            ("pink", pink[0], pink[1], True, (T,)),
            ("black", black[0], black[1], True, (S,)),
        )
    )
    fresh = [dataclasses.replace(s, colors=s.colors.copy()) for s in kept]
    counts = paint_markers(specs, fresh)
    check_visibility(specs, counts, minimum)

    print("\n[各スキャンの塗った点数]")
    for m in specs:
        print(f"  {m.name:7s}" + " ".join(f"{n}={counts[m.name][n]:3d}" for n in world))

    print("\n[config.toml に貼る]")
    for m in specs:
        print(f'[[marker]]\nname = "{m.name}"\nshape = "circle"\ncenter = [{", ".join(f"{x:.3f}" for x in m.center)}]')
        print(f"radius_m = {m.radius_m}\ndirection_deg = {m.direction_deg}\ndepth_m = {m.depth_m}")
        print(
            f"color = {list(m.color)}\ndummy = {str(m.dummy).lower()}\nvisible_in = {list(m.visible_in)}\n".replace(
                "'", '"'
            )
        )
    print("[テストに貼る RESERVED_SPOTS]\nRESERVED_SPOTS = [")
    for kind, c in reserved:
        print(f"    ({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f}),  # {kind}")
    print("]")


if __name__ == "__main__":
    main()
