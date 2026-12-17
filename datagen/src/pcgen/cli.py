"""コマンド `pcgen`:設定ファイルから点群データを作る。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from .config import Config, ConfigError, ScannerSpec, load_config
from .export import ExportError, write_excluded, write_ground_truth, write_scans
from .markers import (
    Centers,
    Counts,
    MarkerPlacementError,
    center_points,
    check_bright_intensity,
    check_nose,
    check_visibility,
    free_marker_intensities,
    paint_markers,
)
from .mesh import NOSE_OBJECT, MeshError, load_target
from .pairing import check_pairings
from .scanner import ScannerPose, ScanResult, build_scene, concat, model_colored, scan, split_by_objects


def scanner_pose(spec: ScannerSpec, yaw_deg: float) -> ScannerPose:
    """設定のスキャナを共通座標(Yが上)の位置と向きにする。

    共通座標の原点は、位置の基準の物(設定の anchor。なければモデル全体)の水平の中心。
    スキャナはその原点から、方角と水平距離で測った位置に置く。
    """
    azimuth = np.radians(spec.azimuth_deg)
    position = np.array([spec.distance_m * np.cos(azimuth), spec.height_m, spec.distance_m * np.sin(azimuth)])
    return ScannerPose(name=spec.name, position=position, yaw_deg=yaw_deg)


def make_poses(config: Config) -> list[ScannerPose]:
    """yaw_deg を省いたスキャナの向きは、乱数の種から決める(指定の有無で他のスキャナの向きは変わらない)。"""
    yaw_rng = np.random.default_rng(np.random.SeedSequence(config.seed).spawn(4)[0])
    random_yaws = yaw_rng.uniform(0.0, 360.0, size=len(config.scanners))
    return [
        scanner_pose(spec, spec.yaw_deg if spec.yaw_deg is not None else float(random_yaws[i]))
        for i, spec in enumerate(config.scanners)
    ]


def generate(
    config: Config,
) -> tuple[list[ScanResult], list[ScanResult], Counts, Centers, dict[str, int], list[float | None]]:
    """設定どおりにスキャンして、(残した点のスキャン、外した物の点のスキャン、印ごとの塗った点数、中心の点、鼻の点数、
    ステージごとの偽の組み方のずれの最小)を返す。

    外した物の点は捨てずに、スキャンごとに返す。印は、塗る→写り方を確かめる→中心の点を求める→偽の組み方を確かめる、の順。
    鼻(設定の nose)の点は、残すスキャンでは残して反射強度を決めた値にし、ほかのスキャンでは外す物の点に入れる。
    鼻の点数は、スキャンの名前 → 残した鼻の点の数(鼻の設定がなければ空)。
    偽の組み方のずれの最小は、ステージごとの mm(組み方がなければ None)。
    乱数は、種から4つに分ける(0: 向き、1: ノイズ、2: 使わない、3: 揺らし)。分け方を変えると、できるデータが変わる。
    """
    _, noise_rng, _, jitter_rng = (np.random.default_rng(s) for s in np.random.SeedSequence(config.seed).spawn(4))
    target = load_target(
        config.mesh_path, config.texture_path, config.length_m, config.anchor, config.exclude, config.nose
    )
    excluded_ids = target.object_ids(config.exclude, "object.exclude")
    nose_id = target.object_ids([NOSE_OBJECT])[0] if config.nose else -1  # -1 は、鼻がない
    scene = build_scene(target)
    kept: list[ScanResult] = []
    excluded: list[ScanResult] = []
    for spec, pose in zip(config.scanners, make_poses(config), strict=True):
        result = scan(
            scene,
            target,
            pose,
            config.angular_step_deg,
            config.noise_sigma_m,
            noise_rng,
            jitter_deg=config.jitter_deg,
            jitter_rng=jitter_rng,
            base_color=spec.color,
        )
        drop_nose = config.nose is not None and spec.name not in config.nose.scans
        kept_points, excluded_points = split_by_objects(result, [*excluded_ids, *([nose_id] if drop_nose else [])])
        if len(kept_points.points) == 0:
            raise RuntimeError(f"スキャン {spec.name}: 外す物を除くと、点が1つも残りません(位置を確認してください)")
        kept.append(kept_points)
        excluded.append(excluded_points)
    check_bright_intensity(kept, config.bright_intensity_min, nose_id)
    free_marker_intensities(kept, {m.intensity for m in config.markers if m.intensity is not None})
    counts = paint_markers(config.markers, kept, nose_id)
    check_visibility(config.markers, counts, config.marker_min_points)
    nose_counts = {}
    if config.nose:
        for s in kept:
            is_nose = s.object_ids == nose_id
            s.intensity[is_nose] = config.nose.intensity
            nose_counts[s.name] = int(is_nose.sum())
        check_nose(config.nose, nose_counts, config.marker_min_points)
    centers = center_points(config.markers, counts, kept)
    return kept, excluded, counts, centers, nose_counts, check_pairings(config, centers)


def finale_scans(config: Config, scans: list[ScanResult], excluded: list[ScanResult]) -> list[ScanResult]:
    """外した点を、モデルの元の色(config.finale のテクスチャ)にしたスキャンを返す。座標と反射強度はそのまま。

    鼻を残したスキャンでは、残した鼻の点も足す(答えのあとは、鼻もモデルの色で、スキャンの鼻の点に重ねて出す)。
    """
    target = load_target(config.mesh_path, config.finale.texture_path, config.length_m, config.anchor, nose=config.nose)
    nose_id = target.object_ids([NOSE_OBJECT])[0] if config.nose else -1
    scene = build_scene(target)
    return [
        model_colored(concat(e, s.select(s.object_ids == nose_id)), scene, target)
        for s, e in zip(scans, excluded, strict=True)
    ]


def report(
    scans: list[ScanResult],
    excluded: list[ScanResult],
    config: Config,
    counts: Counts,
    nose_counts: dict[str, int],
    minimums: list[float | None],
) -> None:
    for s, e in zip(scans, excluded, strict=True):
        print(f"スキャン {s.name}: {len(s.points):,} 点(外した点: {len(e.points):,} 点)")
    print(f"合計: {sum(len(s.points) for s in scans):,} 点(外した点: {sum(len(e.points) for e in excluded):,} 点)")
    for m in config.markers:
        painted = " ".join(f"{name}={n}" for name, n in counts[m.name].items())
        print(f"印 {m.name}{'(ダミー)' if m.dummy else ''}: 塗った点 {painted}")
    if nose_counts:
        print("鼻の点: " + " ".join(f"{name}={n}" for name, n in nose_counts.items()))
    for number, minimum in enumerate(minimums, 1):
        print(f"ステージ{number}:偽の組み方のずれの最小 {'なし' if minimum is None else f'{minimum:.1f} mm'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pcgen", description="モデルを仮想スキャンして点群データを作る")
    parser.add_argument("--config", required=True, type=Path, help="設定ファイル(TOML)")
    parser.add_argument("--out", required=True, type=Path, help="バイナリとmanifest.jsonの出力先フォルダ")
    parser.add_argument(
        "--ground-truth",
        type=Path,
        help="正解ファイルの出力先(省略時は設定ファイルと同じフォルダの out/ground_truth.json)。"
        "外した物(トナカイ)の点のファイルも、同じフォルダに書く",
    )
    args = parser.parse_args(argv)
    truth_path = args.ground_truth or args.config.parent / "out" / "ground_truth.json"
    if truth_path.parent.resolve().is_relative_to(args.out.resolve()):
        # 正解ファイルと、ベース色の reindeer_* は、公開するビューアの出力先(その下も)には書かない(NFR3)。
        # (モデルの色のトナカイの点は finale_* として書く。)何も書かずに止める。
        print(
            f"エラー: 正解ファイルのフォルダ({truth_path.parent})が --out と同じか、その中です。"
            "正解ファイルと外した物の点は、ビューアの出力先とは別のフォルダに書いてください",
            file=sys.stderr,
        )
        return 1
    try:
        config = load_config(args.config)
        if config.finale is None:
            # ビューアは finale のない manifest を読めない(答えの欄の項目がない)ので、作る前に止める。
            raise ConfigError("[finale] がありません。答えの表記、テクスチャ、画面の文を設定に書いてください")
        scans, excluded, counts, centers, nose_counts, minimums = generate(config)
        write_scans(scans, args.out, config, centers, finale_scans(config, scans, excluded))
        write_excluded(excluded, truth_path.parent)
        write_ground_truth(scans, config, counts, centers, truth_path, nose_counts)
    except (ConfigError, MeshError, MarkerPlacementError, ExportError, RuntimeError) as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 1
    report(scans, excluded, config, counts, nose_counts, minimums)
    return 0


if __name__ == "__main__":
    sys.exit(main())
