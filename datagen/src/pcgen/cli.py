"""コマンド `pcgen`:設定ファイルから点群データを作る。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from .config import Config, ConfigError, ScannerSpec, load_config
from .export import ExportError, write_ground_truth, write_scans
from .markers import Marker, MarkerPlacementError, place_markers
from .mesh import MeshError, load_target
from .scanner import ScannerPose, ScanResult, build_scene, scan


def scanner_pose(spec: ScannerSpec, yaw_deg: float) -> ScannerPose:
    """設定のスキャナを共通座標(Yが上)の位置と向きにする。"""
    azimuth = np.radians(spec.azimuth_deg)
    position = np.array(
        [spec.distance_m * np.cos(azimuth), spec.height_m, spec.distance_m * np.sin(azimuth)]
    )
    return ScannerPose(name=spec.name, position=position, yaw_deg=yaw_deg)


def make_poses(config: Config) -> list[ScannerPose]:
    """yaw_deg を省いたスキャナの向きは、乱数の種から決める(指定の有無で他のスキャナの向きは変わらない)。"""
    yaw_rng = np.random.default_rng(np.random.SeedSequence(config.seed).spawn(3)[0])
    random_yaws = yaw_rng.uniform(0.0, 360.0, size=len(config.scanners))
    return [
        scanner_pose(spec, spec.yaw_deg if spec.yaw_deg is not None else float(random_yaws[i]))
        for i, spec in enumerate(config.scanners)
    ]


def generate(config: Config) -> tuple[list[ScanResult], list[Marker]]:
    """設定どおりにスキャンして、印を塗ったスキャンと印の一覧を返す。"""
    noise_rng, marker_rng = (np.random.default_rng(s) for s in np.random.SeedSequence(config.seed).spawn(3)[1:])
    target = load_target(config.mesh_path, config.texture_path, config.length_m)
    scene = build_scene(target)
    scans = [
        scan(scene, target, pose, config.angular_step_deg, config.noise_sigma_m, noise_rng)
        for pose in make_poses(config)
    ]
    markers = place_markers(scene, scans, config.length_m, config.marker_radius_m, marker_rng)
    return scans, markers


def report(scans: list[ScanResult], markers: list[Marker]) -> None:
    for s in scans:
        print(f"スキャン {s.name}: {len(s.points):,} 点")
    print(f"合計: {sum(len(s.points) for s in scans):,} 点")
    for m in markers:
        print(f"接合部 {m.junction} 印{m.index + 1}: RGB{m.color}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pcgen", description="Spotを仮想スキャンして点群データを作る")
    parser.add_argument("--config", required=True, type=Path, help="設定ファイル(TOML)")
    parser.add_argument("--out", required=True, type=Path, help="バイナリとmanifest.jsonの出力先フォルダ")
    parser.add_argument(
        "--ground-truth",
        type=Path,
        help="正解ファイルの出力先(省略時は設定ファイルと同じフォルダの out/ground_truth.json)",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        scans, markers = generate(config)
        write_scans(scans, args.out)
        write_ground_truth(scans, markers, args.ground_truth or args.config.parent / "out" / "ground_truth.json")
    except (ConfigError, MeshError, MarkerPlacementError, ExportError, RuntimeError) as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 1
    report(scans, markers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
