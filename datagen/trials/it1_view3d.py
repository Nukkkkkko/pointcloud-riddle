"""イテレーション1の確かめ用:生成したデータを正解の変換で重ね、Open3D の3Dの窓で回して見る。

マウスで回す・寄る・動かすができる。窓を閉じると終わる。点の大きさは + と - で変えられる。
使い方(リポジトリのルートで。先に pcgen でデータを作る):
  uv run --project datagen python datagen/trials/it1_view3d.py                  # 3つを重ねる
  uv run --project datagen python datagen/trials/it1_view3d.py --scans Red      # Red だけ
  uv run --project datagen python datagen/trials/it1_view3d.py --reindeer       # 外したトナカイの点も灰色で出す
引数(省略可):--data 点群データのフォルダ、--ground-truth 正解ファイル(トナカイの点も同じフォルダから読む)。
"""

import argparse
import json
from pathlib import Path

import numpy as np
import open3d as o3d

REINDEER_GRAY = np.array([0.75, 0.75, 0.75])


def read_points(data_dir: Path, entry: dict) -> tuple[np.ndarray, np.ndarray]:
    """manifest の1項目から、スキャナ座標の位置 (N, 3) と色 (N, 3、0〜1) を読む。"""
    n = entry["count"]
    path = data_dir / entry["file"]
    try:
        data = path.read_bytes()
    except OSError as error:
        raise SystemExit(f"エラー:点のファイルを読めません: {path}({error})") from error
    offsets = entry["offsets"]
    points = np.frombuffer(data, dtype="<f4", count=3 * n, offset=offsets["position"]).reshape(n, 3)
    colors = np.frombuffer(data, dtype=np.uint8, count=3 * n, offset=offsets["color"]).reshape(n, 3)
    return points.astype(np.float64), colors.astype(np.float64) / 255.0


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"エラー:読めません: {path}({error})。先に pcgen でデータを作ってください") from error


def to_cloud(points: np.ndarray, colors: np.ndarray, truth: dict) -> o3d.geometry.PointCloud:
    """スキャナ座標の点に正解の変換を掛け、共通の座標の点群にする。"""
    rotation, translation = np.array(truth["rotation"]), np.array(truth["translation"])
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points @ rotation.T + translation))
    cloud.colors = o3d.utility.Vector3dVector(colors)
    return cloud


def main() -> None:
    parser = argparse.ArgumentParser(description="生成したデータを正解の変換で重ね、3Dの窓で見る")
    parser.add_argument("--data", type=Path, default=Path("site/data"), help="manifest.json とバイナリのフォルダ")
    parser.add_argument("--ground-truth", type=Path, default=Path("datagen/out/ground_truth.json"))
    parser.add_argument("--scans", nargs="+", help="出すスキャンの名前(省くと全部)")
    parser.add_argument("--reindeer", action="store_true", help="外したトナカイの点も灰色で出す")
    args = parser.parse_args()

    manifest = read_json(args.data / "manifest.json")
    truth = {t["name"]: t for t in read_json(args.ground_truth)["scans"]}
    names = args.scans or [e["name"] for e in manifest["scans"]]
    unknown = sorted(set(names) - {e["name"] for e in manifest["scans"]} | set(names) - set(truth))
    if unknown:
        raise SystemExit(f"エラー:知らないスキャンの名前です: {', '.join(unknown)}")

    geometries = []
    for entry in manifest["scans"]:
        if entry["name"] in names:
            geometries.append(to_cloud(*read_points(args.data, entry), truth[entry["name"]]))
    if args.reindeer:
        reindeer_dir = args.ground_truth.parent
        for entry in read_json(reindeer_dir / "reindeer_manifest.json")["scans"]:
            if entry["name"] in names and entry["count"] > 0:
                points, _ = read_points(reindeer_dir, entry)
                gray = np.tile(REINDEER_GRAY, (len(points), 1))
                geometries.append(to_cloud(points, gray, truth[entry["name"]]))
    geometries.append(o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.3))

    print(f"表示:{', '.join(names)}{'(トナカイの点つき)' if args.reindeer else ''}。窓を閉じると終わります")
    o3d.visualization.draw_geometries(geometries, window_name="it1: " + " + ".join(names), width=1100, height=900)


if __name__ == "__main__":
    main()
