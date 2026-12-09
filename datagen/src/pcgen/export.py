"""ビューア用のバイナリとmanifest.json、答え合わせ用の正解ファイルの書き出し。

バイナリ(スキャンごとに1つ、リトルエンディアン)は、点数をNとして次の順に並べる。
  位置 float32 x 3 x N (x, y, z の順に点ごと) / 色 uint8 x 3 x N / 反射強度 uint8 x N
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .markers import Marker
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


def write_scans(scans: list[ScanResult], out_dir: Path) -> None:
    """スキャンごとのバイナリと manifest.json を out_dir に書く。"""
    for scan in scans:
        _write(out_dir / scan_file_name(scan), scan_to_bytes(scan))
    manifest = {"scans": [manifest_entry(scan) for scan in scans]}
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


def write_ground_truth(scans: list[ScanResult], markers: list[Marker], path: Path) -> None:
    """各スキャンの「スキャナ座標→共通座標」(回転と移動)と、各印の中心の共通座標を書く。"""
    truth = {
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
                "junction": m.junction,
                "index": m.index,
                "color": list(m.color),
                "center": m.center.tolist(),
            }
            for m in markers
        ],
    }
    _write(path, json.dumps(truth, ensure_ascii=False, indent=2) + "\n")
