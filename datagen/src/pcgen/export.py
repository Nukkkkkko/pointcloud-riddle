"""ビューア用のバイナリとmanifest.json、答え合わせ用の正解ファイルの書き出し。

バイナリ(スキャンごとに1つ、リトルエンディアン)は、点数をNとして次の順に並べる。
  位置 float32 x 3 x N (x, y, z の順に点ごと) / 色 uint8 x 3 x N / 反射強度 uint8 x N
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np

from .config import Config, MarkerSpec
from .finale import answer_hash
from .markers import Centers, Counts
from .scanner import ScanResult


class ExportError(RuntimeError):
    """ファイルを書けないときのエラー。"""


def scan_file_name(scan: ScanResult) -> str:
    return f"scan_{scan.name}.bin"


def excluded_file_name(scan: ScanResult) -> str:
    """スキャンから外した物(トナカイ)の点のファイル名。"""
    return f"reindeer_{scan.name}.bin"


EXCLUDED_MANIFEST_NAME = "reindeer_manifest.json"


def scan_to_bytes(scan: ScanResult) -> bytes:
    return b"".join(
        [
            scan.points.astype("<f4").tobytes(),
            np.ascontiguousarray(scan.colors, dtype=np.uint8).tobytes(),
            np.ascontiguousarray(scan.intensity, dtype=np.uint8).tobytes(),
        ]
    )


def manifest_entry(scan: ScanResult, file_name: str | None = None) -> dict:
    n = len(scan.points)
    return {
        "name": scan.name,
        "file": file_name or scan_file_name(scan),
        "count": n,
        "offsets": {"position": 0, "color": 12 * n, "intensity": 15 * n},
    }


def _write(path: Path, data: bytes | str) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            path.write_text(data, encoding="utf-8")
        else:
            path.write_bytes(data)
    except OSError as e:
        raise ExportError(f"書き出せません: {path}({e})") from e


def _center(config: Config, m: MarkerSpec, centers: Centers, scan: ScanResult) -> dict:
    """中心の点。色は、そのスキャンの印の色(反射強度だけの印は、スキャナのベース色)。

    intensity は、反射強度の表示で描く値(色の印は、そのスキャンで塗った点の反射強度の中央値)。
    match は、当たりが色と反射強度のどちらで見分けるか。

    中央値は、そのスキャンで印の色になっている点すべてから取る。ほかの点がその色を持たないことが前提
    (印の色はスキャナのベース色とも違うと設定で確かめる。印を置くステージでは、テクスチャの色は使わない)。
    """
    if m.intensity is not None:
        base = next(s.color for s in config.scanners if s.name == scan.name)
        color, intensity, match = base, m.intensity, "intensity"
    else:
        color, match = m.colors[scan.name], "color"
        intensity = round(float(np.median(scan.intensity[np.all(scan.colors == color, axis=1)])))
    return {
        "position": centers[m.name][scan.name].tolist(),
        "color": list(color),
        "intensity": intensity,
        "match": match,
    }


def _scan_centers(config: Config, centers: Centers, scan: ScanResult) -> list[dict]:
    """スキャンの中心の点。本物かダミーかは書かず、座標の順に並べる(NFR2)。"""
    found = [_center(config, m, centers, scan) for m in config.markers if scan.name in centers[m.name]]
    return sorted(found, key=lambda c: c["position"])


def finale_file_name(scan: ScanResult) -> str:
    """答えたあとに出すトナカイの点のファイル名。答えの分かる言葉を入れない(FR1.3)。"""
    return f"finale_{scan.name}.bin"


def write_scans(
    scans: list[ScanResult],
    out_dir: Path,
    config: Config,
    centers: Centers,
    finale: list[ScanResult] | None = None,
) -> None:
    """スキャンごとのバイナリと manifest.json(段、中心の点の大きさ、スキャンごとの中心の点を含む)を out_dir に書く。

    finale(モデルの色を付けた、外したトナカイの点と、スキャンに残した鼻の点)があれば、スキャンごとに finale_<名前>.bin と、
    manifest の finale(scans、受け付ける表記のハッシュ、画面の文)も書く。表記そのものは書かない。
    """
    for scan in scans:
        _write(out_dir / scan_file_name(scan), scan_to_bytes(scan))
    manifest = {
        "scans": [{**manifest_entry(scan), "centers": _scan_centers(config, centers, scan)} for scan in scans],
        "stages": [dataclasses.asdict(stage) for stage in config.stages],
        "center_point_scale": config.center_point_scale,
        "scan_gap_m": config.scan_gap_m,
        "grid": {"size_m": config.grid_size_m, "step_m": config.grid_step_m, "color": list(config.grid_color)},
        "pick": {
            "band_m": config.pick_band_m,
            "px": {"mouse": config.pick_px_mouse, "pen": config.pick_px_pen, "touch": config.pick_px_touch},
        },
    }
    if finale is not None:
        for scan in finale:
            _write(out_dir / finale_file_name(scan), scan_to_bytes(scan))
        manifest["finale"] = {
            "scans": [manifest_entry(scan, finale_file_name(scan)) for scan in finale],
            "hashes": [answer_hash(answer) for answer in config.finale.answers],
            "texts": config.finale.texts,
            "article_url": config.finale.article_url,
        }
    _write(out_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


def write_excluded(excluded: list[ScanResult], out_dir: Path) -> None:
    """スキャンから外した物(トナカイ)の点を、スキャンごとに reindeer_<名前>.bin と reindeer_manifest.json に書く。

    形はスキャンのバイナリと manifest.json と同じ。点が0のスキャンも、空のファイルと点数0を書く。
    正解ファイルと同じ場所に置くためのもので、ビューアの出力先には書かない。
    """
    for scan in excluded:
        _write(out_dir / excluded_file_name(scan), scan_to_bytes(scan))
    manifest = {"scans": [manifest_entry(scan, excluded_file_name(scan)) for scan in excluded]}
    _write(out_dir / EXCLUDED_MANIFEST_NAME, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


def write_ground_truth(
    scans: list[ScanResult],
    config: Config,
    counts: Counts,
    centers: Centers,
    path: Path,
    nose_counts: dict[str, int],
) -> None:
    """各スキャンの「スキャナ座標→共通座標」(回転と移動)と、印ごとの情報、段ごとの本物の印、鼻の点の数を書く。"""
    truth = {
        "nose": nose_counts,
        "scans": [
            {
                "name": scan.name,
                "rotation": scan.pose.rotation.tolist(),
                "translation": scan.pose.position.tolist(),
            }
            for scan in scans
        ],
        "markers": [
            {
                "name": m.name,
                "shapes": {name: m.shape_in(name) for name in m.visible_in},
                "colors": {name: list(color) for name, color in m.colors.items()},
                "intensity": m.intensity,
                "center_point": m.center_point,
                "center": list(m.center),
                "size_m": m.size_m,
                "dummy": m.dummy,
                "visible_in": list(m.visible_in),
                "painted": counts[m.name],
                "centers": {name: p.tolist() for name, p in centers[m.name].items()},
            }
            for m in config.markers
        ],
        # 本物の組は、その印の、基準と動かすスキャンの中心の点どうし。
        "stages": [
            {
                "base": stage.base,
                "moving": stage.moving,
                "real_markers": [
                    m.name
                    for m in config.markers
                    if not m.dummy and {stage.base, stage.moving} <= centers[m.name].keys()
                ],
            }
            for stage in config.stages
        ],
    }
    _write(path, json.dumps(truth, ensure_ascii=False, indent=2) + "\n")
