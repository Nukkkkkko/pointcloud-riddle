"""イテレーション5:要件で決めるトナカイの出し方の案を、絵と数値で確かめる。使い捨て。

既定の設定でスキャンし、外したトナカイの点を、3つをつないだ点群に重ねて描く。
  - reindeer.png:上の段は A の撮影位置から、下の段は斜め(A と S のまん中)から見た絵。
    左から、いま(トナカイなし)、A のトナカイだけ(モデルの色)、3つのスキャンのトナカイ(モデルの色)、
    A のトナカイだけ(金の1色)
  - 標準出力:スキャンごとのトナカイの点数
使い方(リポジトリのルートで):
  uv run --project datagen python datagen/trials/it5_reindeer.py <出力先のフォルダ>
"""

import sys
from pathlib import Path

import it3_marks as m
import numpy as np
import open3d as o3d
from PIL import Image, ImageDraw

from pcgen.cli import generate
from pcgen.config import load_config
from pcgen.mesh import load_target
from pcgen.scanner import _texture_colors, build_scene

GOLD = np.array([255, 205, 40], np.uint8)
SIZE = (420, 520)


def model_colors(config, points):
    """点に最も近い面のテクスチャの色(モデルの元の色)。"""
    target = load_target(config.mesh_path, config.nose.texture_path, config.length_m, config.anchor, [], config.nose)
    scene = build_scene(target)
    hit = scene.compute_closest_points(o3d.core.Tensor(points.astype(np.float32)))
    return _texture_colors(target, hit["primitive_ids"].numpy(), hit["primitive_uvs"].numpy())


def eye_at(azimuth_deg):
    a = np.radians(azimuth_deg)
    return np.array([3.5 * np.cos(a), 1.0, 3.5 * np.sin(a)])


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    config = load_config(m.CONFIG)
    kept, excluded, *_ = generate(config)
    for s in excluded:
        print(f"{s.name} のトナカイの点数: {len(s.points)}")
    scene_pts = np.vstack([s.exact_world for s in kept])
    scene_col = np.vstack([s.colors for s in kept])
    a = next(s for s in excluded if s.name == "Red")
    all_pts = np.vstack([s.exact_world for s in excluded])
    a_model = model_colors(config, a.exact_world)
    all_model = model_colors(config, all_pts)
    variants = [
        ("now (no reindeer)", None, None),
        ("A only, model color", a.exact_world, a_model),
        ("A+S+T, model color", all_pts, all_model),
        ("A only, gold", a.exact_world, np.broadcast_to(GOLD, (len(a.points), 3))),
    ]
    rows = []
    for azimuth in (90.0, 112.5):
        eye = eye_at(azimuth)
        panels = []
        for label, pts, col in variants:
            p = scene_pts if pts is None else np.vstack([scene_pts, pts])
            c = scene_col if col is None else np.vstack([scene_col, col])
            img, _ = m.render(p, c, eye, np.array([0.15, 0.8, 0.2]), 46.0, size=SIZE)
            pil = Image.fromarray(img)
            ImageDraw.Draw(pil).text((6, 4), f"{label} (from {azimuth:.1f}deg)", fill=(255, 220, 0))
            panels.append(np.asarray(pil))
        rows.append(np.hstack(panels))
    Image.fromarray(np.vstack(rows)).save(out / "reindeer.png")
    print(f"絵: {out / 'reindeer.png'}")


if __name__ == "__main__":
    main()
