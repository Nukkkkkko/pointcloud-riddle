"""イテレーション1の確かめ用:生成したデータと正解ファイルを読み、4つの視点で PNG を描く。

視点は、(1)最初のスキャナの位置から、(2)全部のスキャンを正解の変換で重ねたものを最初のスキャナの位置から、
(3)2番目のスキャナの位置から、(4)3番目のスキャナの位置から。点をそのまま描く(ビューアの実際の画面ではない)。
使い方(リポジトリのルートで。先に pcgen でデータを作る):
  uv run --project datagen python datagen/trials/it1_views.py
引数(省略可):--data 点群データのフォルダ、--ground-truth 正解ファイル、--out 画像の出力先フォルダ。
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SIZE = (540, 660)  # 画像の幅と高さ
FOV_DEG = 40.0
POINT_PX = 3  # 点を描く四角の一辺
LOOK_AT = np.array([0.0, 1.0, 0.0])  # 見る先:共通の座標の原点(ツリーの中心)の、スキャナと同じ高さ
UP = np.array([0.0, 1.0, 0.0])
BACKGROUND = 24


def read_scan(data_dir: Path, entry: dict) -> tuple[np.ndarray, np.ndarray]:
    """manifest の1項目から、スキャナ座標の位置 (N, 3) と色 (N, 3) を読む。"""
    n = entry["count"]
    data = (data_dir / entry["file"]).read_bytes()
    offsets = entry["offsets"]
    points = np.frombuffer(data, dtype="<f4", count=3 * n, offset=offsets["position"]).reshape(n, 3)
    colors = np.frombuffer(data, dtype=np.uint8, count=3 * n, offset=offsets["color"]).reshape(n, 3)
    return points.astype(np.float64), colors


def render(points: np.ndarray, colors: np.ndarray, eye: np.ndarray) -> np.ndarray:
    """eye から LOOK_AT を見たときの画像 (高さ, 幅, 3)。遠い点から順に描く。"""
    forward = LOOK_AT - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, UP)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    q = points - eye
    x, y, z = q @ right, q @ up, q @ forward
    ahead = z > 0.1
    x, y, z, colors = x[ahead], y[ahead], z[ahead], colors[ahead]
    scale = (SIZE[1] / 2) / np.tan(np.radians(FOV_DEG / 2))
    sx = (SIZE[0] / 2 + scale * x / z).astype(int)
    sy = (SIZE[1] / 2 - scale * y / z).astype(int)
    order = np.argsort(-z)
    sx, sy, colors = sx[order], sy[order], colors[order]
    image = np.full((SIZE[1], SIZE[0], 3), BACKGROUND, np.uint8)
    for dx in range(POINT_PX):
        for dy in range(POINT_PX):
            inside = (sx + dx >= 0) & (sx + dx < SIZE[0]) & (sy + dy >= 0) & (sy + dy < SIZE[1])
            image[sy[inside] + dy, sx[inside] + dx] = colors[inside]
    return image


def save(image: np.ndarray, title: str, path: Path) -> None:
    picture = Image.fromarray(image)
    ImageDraw.Draw(picture).text((6, 4), title, fill=(255, 220, 0))
    path.parent.mkdir(parents=True, exist_ok=True)
    picture.save(path)
    print(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="生成したデータを4つの視点で PNG に描く")
    parser.add_argument("--data", type=Path, default=Path("site/data"), help="manifest.json とバイナリのフォルダ")
    parser.add_argument("--ground-truth", type=Path, default=Path("datagen/out/ground_truth.json"))
    parser.add_argument("--out", type=Path, default=Path("datagen/out/views"), help="PNG の出力先フォルダ")
    args = parser.parse_args()

    manifest = json.loads((args.data / "manifest.json").read_text(encoding="utf-8"))
    truth = {t["name"]: t for t in json.loads(args.ground_truth.read_text(encoding="utf-8"))["scans"]}
    entries = manifest["scans"]
    if len(entries) < 3:
        raise SystemExit(f"エラー:スキャンが3つ要ります(今は{len(entries)}つ): {args.data / 'manifest.json'}")

    world, colors, eyes = {}, {}, {}
    for entry in entries:
        name = entry["name"]
        points, colors[name] = read_scan(args.data, entry)
        rotation, translation = np.array(truth[name]["rotation"]), np.array(truth[name]["translation"])
        world[name] = points @ rotation.T + translation
        eyes[name] = translation
    first, second, third = (e["name"] for e in entries[:3])
    names = [e["name"] for e in entries]

    save(
        render(world[first], colors[first], eyes[first]),
        f"{first}: seen from its scanner",
        args.out / f"view_{first}.png",
    )
    save(
        render(np.concatenate([world[n] for n in names]), np.concatenate([colors[n] for n in names]), eyes[first]),
        f"{' + '.join(names)}: overlaid with the ground truth, seen from {first}'s side",
        args.out / "view_overlay.png",
    )
    save(
        render(world[second], colors[second], eyes[second]),
        f"{second}: seen from its scanner",
        args.out / f"view_{second}.png",
    )
    save(
        render(world[third], colors[third], eyes[third]),
        f"{third}: seen from its scanner",
        args.out / f"view_{third}.png",
    )


if __name__ == "__main__":
    main()
