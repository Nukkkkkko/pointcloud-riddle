"""イテレーション3と4:要件で決める印の配置の案を、絵と数値で確かめる。使い捨て。

it3_marks.py で探した場所から組んだ案(本物のスート3つ、偽の♣、単純な形のダミー、影の奥の星)を塗って、
  - layout.png:A と S を、型抜きの向き(AとSのまん中)から見た絵。RGB と、S の反射強度(♦ を最大にした仮の表示)
  - 標準出力:印ごとの塗れる点数(A、S、T)と、段2で偽の組み方をしたときのずれの最小
を出す。
使い方(リポジトリのルートで):
  uv run --project datagen python datagen/trials/it3_layout.py <出力先のフォルダ>
"""

import sys
from itertools import combinations, permutations
from pathlib import Path

import it3_marks as m
import numpy as np
from PIL import Image, ImageDraw

from pcgen.cli import generate
from pcgen.config import load_config

SUIT_DIR = 112.5
SIZE = 0.22
INK = np.array([150, 60, 230], np.uint8)  # スートとダミーの色の案(1色)
STAR_INK = np.array([255, 150, 30], np.uint8)


def circle(x, y):
    return np.hypot(x, y) < 0.8


def square(x, y):
    return (np.abs(x) < 0.7) & (np.abs(y) < 0.7)


def triangle(x, y):
    return (y > -0.7) & (y < 0.8 - 2.2 * np.abs(x) * 0.75)


# (名前, 形, 中心, 方角, 写るスキャン, 反射強度だけか)
MARKS = [
    ("spade", m.spade, (-0.157, 0.908, 0.394), SUIT_DIR, ("A", "S"), False),
    ("heart", m.heart, (-0.070, 1.283, 0.303), SUIT_DIR, ("A", "S"), False),
    ("diamond", m.diamond, (0.130, 0.834, 0.404), SUIT_DIR, ("A", "S"), True),
    ("club_a", m.club, (0.46, 0.55, 0.24), 45.0, ("A",), False),
    ("heart_t", m.heart, (-0.14, 0.79, -0.34), 225.0, ("T",), False),
    ("circle", circle, (0.17, 0.74, -0.34), 225.0, ("T",), False),
    ("square", square, (0.25, 1.22, 0.08), 45.0, ("A",), False),
    ("triangle", triangle, (0.0, 1.34, -0.36), 225.0, ("T",), False),
]


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    config = load_config(m.CONFIG)
    kept, _, _, _, _ = generate(config)
    stage = config.stages[0]
    names = {"T": stage.base, "S": stage.moving, "A": stage.reveal[0]}
    scans = {k: next(s for s in kept if s.name == n) for k, n in names.items()}
    world = {k: s.exact_world for k, s in scans.items()}
    m.DEPTH = 0.10

    masks = {}
    print("印        A点数  S点数  T点数  (写るはずのスキャン)")
    for name, fn, c, direction, vis, _ in MARKS:
        masks[name] = {k: m.inside(world[k], c, direction, SIZE, fn) for k in "AST"}
        cnt = {k: int(masks[name][k].sum()) for k in "AST"}
        ok = all((cnt[k] >= 12) == (k in vis) and (cnt[k] == 0) == (k not in vis) for k in "AST")
        print(f"{name:<9} {cnt['A']:>5} {cnt['S']:>5} {cnt['T']:>5}  {vis} {'OK' if ok else 'NG'}")
    star = {k: m.inside(world[k], m.STAR_SPOT, 90.0, 0.22, m.star) for k in "AST"}
    print(f"star      {int(star['A'].sum()):>5} {int(star['S'].sum()):>5} {int(star['T'].sum()):>5}  ('S',)")

    # 中心の点のある印(段1の丸と、ここの印)の、スキャンごとの一覧
    on = {k: [(n, np.asarray(c)) for n, _, c, _, vis, _ in MARKS if k in vis] for k in "AST"}
    for k in "AST":
        on[k] += [(mk.name, np.asarray(mk.center)) for mk in config.markers if names[k] in mk.visible_in]
    # 段2の基準は、つないだSとTの組(どちらの中心の点も選べる。同じ印はSの分だけ数える)
    group = on["S"] + [p for p in on["T"] if p[0] not in {n for n, _ in on["S"]}]
    for label, base, mov in (("段1(基準T、動かすS)", on["T"], on["S"]), ("段2(基準SとTの組、動かすA)", group, on["A"])):
        e, pairs = worst_fake(base, mov)
        print(f"\n{label}の偽の組み方のずれの最小: {e:.1f} mm  組: {pairs}")
    tri = [np.asarray(c) for n, _, c, *_ in MARKS[:3]]
    print(f"本物の3つの三角形の最小の角: {m.min_angle(*tri):.0f}°")

    # 絵:A と S を、型抜きの向きの側から(RGB)、S の反射強度(♦ を最大)
    rows = [
        draw_row(scans, world, masks, star, suit_dir, look)
        for suit_dir, look in ((SUIT_DIR, np.array([0.05, 0.95, 0.3])), (None, np.array([0.1, 0.9, 0.0])))
    ]
    Image.fromarray(np.vstack(rows)).save(out / "layout.png")
    print(f"絵: {out / 'layout.png'}")


def worst_fake(base_side, moving_side):
    """正しい組(同じ印どうし)以外で、基準の3つと動かす3つを組んだときのずれの最小(ビューアが断る一直線は除く)。"""
    worst = (1e9, None)
    for bi in combinations(range(len(base_side)), 3):
        for mj in permutations(range(len(moving_side)), 3):
            if all(base_side[i][0] == moving_side[j][0] for i, j in zip(bi, mj, strict=True)):
                continue
            base = np.array([base_side[i][1] for i in bi])
            mov = np.array([moving_side[j][1] for j in mj])
            if m.min_angle(*mov) < 10 or m.min_angle(*base) < 10:
                continue
            e = m.mean_error_mm(mov, base)
            if e < worst[0]:
                worst = (e, [(base_side[i][0], moving_side[j][0]) for i, j in zip(bi, mj, strict=True)])
    return worst


def eye_at(azimuth_deg):
    a = np.radians(azimuth_deg)
    return np.array([3.5 * np.cos(a), 1.0, 3.5 * np.sin(a)])


def draw_row(scans, world, masks, star, suit_dir, look):
    """上の段:AとSを型抜きの向きから(RGB、Sの反射強度)。下の段:AとTを、それぞれの撮影位置の方角から(RGB)。"""
    if suit_dir is None:
        views = (("A", "rgb", 45.0), ("T", "rgb", 225.0), ("A", "intensity", 90.0))
    else:
        views = (("A", "rgb", suit_dir), ("S", "rgb", suit_dir), ("S", "intensity", suit_dir))
    panels = []
    for k, mode, direction in views:
        eye = eye_at(direction)
        if mode == "rgb":
            col = scans[k].colors.copy()
            for name, *_rest, only_int in MARKS:
                if not only_int:
                    col[masks[name][k]] = INK
            col[star[k]] = STAR_INK
        else:
            inten = scans[k].intensity.astype(float)
            inten[masks["diamond"][k]] = 255
            g = np.clip(inten, 0, 255).astype(np.uint8)
            col = np.stack([g, g, g], 1)
        img, basis = m.render(world[k], col, eye, look, 22.0, size=(420, 520))
        pil = Image.fromarray(img)
        d = ImageDraw.Draw(pil)
        for name, _, c, *_ in MARKS:
            if masks[name][k].any():
                x, y = m.project(c, eye, basis, (420, 520))
                d.text((x + 30, y - 6), name, fill=(255, 255, 0))
        d.text((6, 4), f"{k} {mode} (from {direction:.1f}deg)", fill=(255, 220, 0))
        panels.append(np.asarray(pil))
    return np.hstack(panels)


if __name__ == "__main__":
    main()
