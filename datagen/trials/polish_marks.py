"""イテレーション6の前の見た目の調整:印を、ツリーの面の正面に置き直す。使い捨て。

依頼者の確かめ(2026-12-13)で、印が段差にまたがる、点が薄い、回り込むと横長に見える、上が欠ける、と出た。
ツリーは八角形で、面は 22.5°+45°×k の8方向しか向いていない。スキャナを Red 90°、Green 157.5°、Blue 225° に置くと、
  - ステージ1(Blue と Green に写り、Red に写らない)は、202.5°の面が両方から正面寄りに見える
  - ステージ2(Red と Green に写り、Blue に写らない)は、112.5°の面が両方から正面寄りに見える
(Red は角の影のために動かせない。concept.md)。印はその面の正面(面の向きの方角)から型抜きし、次の場所だけを使う。
  - 塗る点の8割以上が、その1枚の面に乗る(面の境の角にまたがらない)
  - 細かい升目(1.5cm)で形の中が埋まる(上の段のふちに隠れて欠けない、段差の影の帯がない)
  - 写らないはずのスキャンには、1点も塗られない
(黒は面の正面に置ける所がないので、15°刻みの向きで探し、面に乗る割合は見ない。)
置く順は、星(トナカイの目線の先)→ステージ2の本物→ステージ2のダミー→ステージ1(本物3つ、桃、黒)。
本物の組は、三角形の最小の角と、丸どうしの間の決まりを守る組のうち、いちばん読みやすい組を選ぶ。
偽の組み方のずれは、ステージ1の丸5つだけで測る(ステージ2は探さない)。本番の値は pcgen の出す記録で確かめる。
使い方(リポジトリのルートで。引数はトランプの形の枠の差し渡し(m)。丸の直径はその 0.8倍):
  uv run --project datagen python datagen/trials/polish_marks.py 0.18
"""

import dataclasses
import sys
from itertools import combinations, permutations, product
from pathlib import Path

import numpy as np
import open3d as o3d
from it2_discs import horiz_dir, mean_errors, min_angle

from pcgen.cli import generate
from pcgen.config import load_config
from pcgen.markers import SHAPES
from pcgen.mesh import NOSE_OBJECT, Target, load_target
from pcgen.scanner import build_scene

CONFIG = Path(__file__).resolve().parents[1] / "config.toml"
UP = np.array([0.0, 1.0, 0.0])
FACETS = 22.5 + 45 * np.arange(8)  # ツリーの面の向き(方角)
DEPTH = 0.06  # 型抜きの奥行き(面の正面から塗るので、段の奥まで届かない値)
FINE_CELL, FINE_MIN = 0.015, 0.9  # 細かい升目の大きさと、埋まる割合の下限(いまの設定は0.9で探した)
FACET_SHARE = 0.8  # 塗る点のうち、面の向き(±15°)の面に乗る割合の下限
STAGE1_SPACING, STAGE1_ANGLE = 0.34, 30.0  # 丸どうしの間、本物3つの三角形の最小の角(要件 FR3.5、NFR5)
STAGE2_SPACING, STAGE2_ANGLE = 0.22, 30.0
DUMMY_GAP, LATER_GAP, STAR_GAP = (
    0.26,
    0.24,
    0.35,
)  # ダミーからステージ2・3の印まで、丸からそれらまで、星からダミーと丸まで
# 段1の本物3つと桃(または黒)の、どの3つでも一直線にならない角と、偽の組み方のずれ(この探索の測り方。ステージ2の印を入れない)
MIN_PICK_ANGLE, MIN_FALSE_MM = 12.0, 10.0


def outward(c, direction):
    """円柱の型抜きは、方角 d と d+180° で同じ点を塗る(形は左右が反転)。c の面が向く側の方角にそろえる。"""
    return direction if (-horiz_dir(direction))[[0, 2]] @ np.asarray(c)[[0, 2]] > 0 else (direction + 180) % 360


class Scans:
    """印を塗る前のスキャン(共通の座標)。"""

    def __init__(self, config):
        kept, excluded, *_ = generate(dataclasses.replace(config, markers=()))
        self.kept, self.excluded = kept, excluded
        self.world = {s.name: s.exact_world for s in kept}
        self.normals = {s.name: s.normals_world for s in kept}
        self.pos = {s.name: s.pose.position for s in kept}
        self.trees = {
            n: o3d.geometry.KDTreeFlann(o3d.geometry.PointCloud(o3d.utility.Vector3dVector(w)))
            for n, w in self.world.items()
        }

    def painted(self, name, c, direction, shape, size):
        """スキャン name の点のうち、型抜きで塗る点の番号と、形の中の座標(u, v。-1〜1)。pcgen.markers と同じ測り方。"""
        reach = float(np.hypot(size / 2 * 1.5, DEPTH))
        idx = np.asarray(self.trees[name].search_radius_vector_3d(np.asarray(c, float), reach)[1], dtype=int)
        d = horiz_dir(direction)
        off = self.world[name][idx] - np.asarray(c)
        u, v = (off @ np.cross(d, UP)) / (size / 2), off[:, 1] / (size / 2)
        mask = (np.abs(off @ d) <= DEPTH) & SHAPES[shape](u, v)
        return idx[mask], u[mask], v[mask]

    def look(self, name, c, direction, shape, size, facet):
        """(点数、細かい升目の埋まる割合、面に乗る割合、面がスキャナに向く度合い)。"""
        idx, u, v = self.painted(name, c, direction, shape, size)
        if len(idx) < 3:
            return len(idx), 0.0, 0.0, 0.0
        n = max(2, round(size / FINE_CELL))
        grid = np.zeros((n, n), bool)
        grid[np.clip(((v + 1) / 2 * n).astype(int), 0, n - 1), np.clip(((u + 1) / 2 * n).astype(int), 0, n - 1)] = True
        cells = (np.arange(n) + 0.5) / n * 2 - 1
        cu, cv = np.meshgrid(cells, cells)
        fine = float(grid[SHAPES[shape](cu, cv)].mean())
        normals = self.normals[name][idx]
        az = np.degrees(np.arctan2(normals[:, 2], normals[:, 0]))
        share = float((np.abs((az - facet + 180) % 360 - 180) < 15).mean()) if facet is not None else 1.0
        to_scanner = self.pos[name] - self.world[name][idx]
        to_scanner /= np.linalg.norm(to_scanner, axis=1, keepdims=True)
        facing = float(np.median(np.abs(np.sum(normals * to_scanner, axis=1))))
        return len(idx), fine, share, facing


def spot(scans, c, want, shapes, size, directions, min_points):
    """場所 c に印を置けるなら (場所、読みやすさ、方角、写るスキャンごとの値)、置けなければ None。

    directions は試す方角。ツリーの面の向き(FACETS)なら、塗る点がその面に乗ることも求める。
    読みやすさは、写るスキャンの面の向く度合いの最小。shapes は スキャン名 → 形(ないスキャンは want[0] の形)。
    """
    best = None
    for d0 in directions:
        d = outward(c, float(d0))
        facet = d if float(d0) % 45 == 22.5 else None
        values, ok = {}, True
        for name in scans.world:
            shape = shapes.get(name, shapes[want[0]])
            if name not in want:
                if len(scans.painted(name, c, d, shape, size)[0]):
                    ok = False
                    break
                continue
            count, fine, share, facing = scans.look(name, c, d, shape, size, facet)
            if count < min_points or fine < FINE_MIN or share < FACET_SHARE:
                ok = False
                break
            values[name] = (count, round(fine, 2), round(facing, 2))
        if ok:
            score = min(v[2] for v in values.values())
            if best is None or score > best[1]:
                best = (np.asarray(c), score, d, values)
    return best


def candidates(scans, names, step, nose, low=0.1, high=1.95):
    w = np.concatenate([scans.world[n] for n in names])
    _, first = np.unique(np.round(w / step).astype(int), axis=0, return_index=True)
    c = w[first]
    return c[(c[:, 1] > low) & (c[:, 1] < high) & (np.linalg.norm(c - nose, axis=1) > 0.25)]


def far(c, others, gap):
    return all(np.linalg.norm(c - o) >= gap for o in others)


def thin(spots, gap):
    """読みやすい順に、gap 以上離れた場所だけを残す。"""
    out = []
    for s in sorted(spots, key=lambda s: -s[1]):
        if far(s[0], [o[0] for o in out], gap):
            out.append(s)
    return out


def spacing(points):
    return min(np.linalg.norm(a - b) for a, b in combinations(points, 2))


def gaze_point(config, scans):
    """(鼻の中心、トナカイの目線の先)。目線の先は、鼻の中心から、頭のまわりの中心→鼻の向きに進んで、ツリーに当たる点。"""
    target = load_target(config.mesh_path, None, config.length_m, config.anchor, config.exclude, config.nose)
    nose_id = target.object_ids([NOSE_OBJECT])[0]
    green = next(s for s in scans.kept if s.name in config.nose.scans)
    nose = green.exact_world[green.object_ids == nose_id].mean(0)
    deer = np.concatenate([e.exact_world for e in scans.excluded])
    gaze = nose - deer[np.linalg.norm(deer - nose, axis=1) < 0.18].mean(0)
    gaze /= np.linalg.norm(gaze)
    tri = np.asarray(target.mesh.triangles)[target.triangle_objects == target.object_ids([config.anchor])[0]]
    mesh = o3d.geometry.TriangleMesh(target.mesh.vertices, o3d.utility.Vector3iVector(tri))
    tree = build_scene(Target(mesh=mesh, texture=None))
    ray = o3d.core.Tensor(np.hstack([nose, gaze])[None].astype(np.float32))
    return nose, nose + gaze * float(tree.cast_rays(ray)["t_hit"].numpy()[0])


def search(config, scans, size):
    disc = size * 0.8
    points = round(150 * (size / 0.22) ** 2)  # 写るスキャンで塗る点の下限(22cm の形で150点。面積に比べる)
    nose, goal = gaze_point(config, scans)
    stage1, _ = config.stages
    T, S, A = stage1.base, stage1.moving, stage1.reveal[0]
    circles = {n: "circle" for n in scans.world}
    loc_shapes = {m.name: m.shapes for m in config.markers if m.name in ("spade", "heart", "diamond")}

    def found(names, step, want, shapes, size, directions, min_points, low=0.1):
        cands = candidates(scans, names, step, nose, low)
        return [s for c in cands if (s := spot(scans, c, want, shapes, size, directions, min_points))]

    # --- 星:目線の先にいちばん近い、Green だけに写る場所 ---
    near = candidates(scans, [S], 0.01, nose)
    near = near[np.linalg.norm(near - goal, axis=1) < 0.15]
    stars = [s for c in near if (s := spot(scans, c, (S,), {S: "star"}, size, (*FACETS, 90.0), points // 2))]
    star = min(stars, key=lambda s: np.linalg.norm(s[0] - goal))
    print(f"目線の先 {np.round(goal, 3)}、星は目線の先から {np.linalg.norm(star[0] - goal) * 100:.0f}cm")

    # --- ステージ2の本物:112.5°の面。三角形の最小の角を守る組のうち、面の向く度合い、点数の順に良い組 ---
    pools = {
        loc: thin(
            [
                s
                for s in found([A], 0.015, (A, S), shapes, size, (112.5,), points, 0.3)
                if far(s[0], [star[0]], STAGE2_SPACING)
            ],
            0.03,
        )[:80]
        for loc, shapes in loc_shapes.items()
    }
    best = None
    for trio in product(pools["spade"], pools["heart"], pools["diamond"]):
        p = [s[0] for s in trio]
        if spacing(p) < STAGE2_SPACING or min_angle(*p) < STAGE2_ANGLE:
            continue
        key = (min(s[1] for s in trio), min(min(v[0] for v in s[3].values()) for s in trio))
        if best is None or key > best[0]:
            best = (key, trio)
    reals2 = dict(zip(loc_shapes, best[1], strict=True))
    print(f"ステージ2の本物の最小の角 {min_angle(*[s[0] for s in best[1]]):.1f}°")

    # --- ステージ2のダミー:写るスキャン1つで、いちばん面の向く度合いの良い場所 ---
    later = [star[0], *[s[0] for s in reals2.values()]]
    dummies = {}
    for m in config.markers:
        if m.dummy and m.name not in ("pink", "black"):
            shapes = {n: m.shape_in(m.visible_in[0]) for n in scans.world}
            dummy_size = disc if m.shape == "circle" else size  # 丸は、ほかの形の枠の 0.8倍の直径
            spots = found(m.visible_in, 0.03, m.visible_in, shapes, dummy_size, FACETS, points, 0.3)
            spots = [s for s in spots if far(s[0], later, DUMMY_GAP) and far(s[0], [star[0]], STAR_GAP)]
            dummies[m.name] = max(spots, key=lambda s: s[1])
            later.append(dummies[m.name][0])

    # --- ステージ1:本物3つ(T と S)、桃(T だけ)、黒(S だけ。面の正面でなくてよい) ---
    def apart(s):
        return far(s[0], later, LATER_GAP) and far(s[0], [star[0]], STAR_GAP)

    disc_points = round(points * 0.8**2)
    reals = thin([s for s in found([T, S], 0.015, (T, S), circles, disc, FACETS, disc_points, 0.25) if apart(s)], 0.03)
    pinks = thin([s for s in found([T], 0.02, (T,), circles, disc, FACETS, disc_points, 0.25) if apart(s)], 0.04)
    blacks = found([S], 0.02, (S,), circles, disc, np.arange(0, 360, 15.0), disc_points, 0.03)
    blacks = thin([s for s in blacks if apart(s)], 0.04)[:6]
    print(f"ステージ1の候補:本物 {len(reals)}、桃 {len(pinks)}、黒 {len(blacks)}")
    pairings = [(t, s) for t in combinations(range(4), 3) for ss in combinations(range(4), 3) for s in permutations(ss)]
    pairings.remove(((0, 1, 2), (0, 1, 2)))
    t_index, s_index = np.array([p[0] for p in pairings]), np.array([p[1] for p in pairings])
    best, best_key = None, None
    for trio in combinations(reals, 3):
        r = np.array([s[0] for s in trio])
        if spacing(r) < STAGE1_SPACING or min_angle(*r) < STAGE1_ANGLE:
            continue
        look = min(s[1] for s in trio)
        if best_key is not None and look < best_key[0]:
            continue
        for pink, black in product(pinks, blacks):
            five = np.array([*r, pink[0], black[0]])
            if min(np.linalg.norm(five[i] - five[j]) for i, j in combinations(range(5), 2) if j >= 3) < STAGE1_SPACING:
                continue
            t_points, s_points = np.array([*r, pink[0]]), np.array([*r, black[0]])
            if min(min_angle(*c) for p in (t_points, s_points) for c in combinations(p, 3)) < MIN_PICK_ANGLE:
                continue
            error = mean_errors(s_points[s_index], t_points[t_index]).min()
            key = (look, min(pink[1], black[1]), error)
            if error >= MIN_FALSE_MM and (best_key is None or key > best_key):
                best, best_key = (trio, pink, black), key
    trio, pink, black = best
    discs = [s[0] for s in (*trio, pink, black)]
    print(f"ステージ1の本物の最小の角 {min_angle(*discs[:3]):.1f}°、丸どうしの間の最小 {spacing(discs) * 100:.0f}cm")

    # --- config.toml に貼る形で出す(色と名前は、いまの設定のまま) ---
    chosen = {
        "red": trio[0],
        "yellow": trio[1],
        "white": trio[2],
        "pink": pink,
        "black": black,
        **reals2,
        **dummies,
        "star": star,
    }
    circle_names = {m.name for m in config.markers if m.shape == "circle"}
    for name, s in chosen.items():
        key, value = ("radius_m", round(disc / 2, 3)) if name in circle_names else ("size_m", size)
        print(
            f"[{name}] center = [{', '.join(f'{v:.3f}' for v in s[0])}]  {key} = {value}  direction_deg = {s[2]}  {s[3]}"
        )
    return chosen


if __name__ == "__main__":
    cfg = load_config(CONFIG)
    search(cfg, Scans(cfg), float(sys.argv[1]))
