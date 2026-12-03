"""設定ファイル(TOML)の読み込みと検証。

不正な値は、どの項目が何を満たしていないかを示して ConfigError で止める。
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass
from pathlib import Path

MIN_SCANNERS = 2


class ConfigError(ValueError):
    """設定の値が不正なときのエラー。"""


@dataclass(frozen=True)
class ScannerSpec:
    """スキャナ1台の設定。名前は並んだ順に A、B、C、... が付く。"""

    name: str
    azimuth_deg: float
    distance_m: float
    height_m: float
    # 水平方向の向き。None のときは乱数の種から決める。
    yaw_deg: float | None


@dataclass(frozen=True)
class Config:
    seed: int
    mesh_path: Path
    texture_path: Path
    length_m: float
    angular_step_deg: float
    noise_sigma_m: float
    marker_radius_m: float
    scanners: tuple[ScannerSpec, ...]


def _scanner_name(index: int) -> str:
    if index >= 26:
        raise ConfigError("scanner: スキャナは26台までです")
    return chr(ord("A") + index)


def _number(table: dict, key: str, where: str, default=None) -> float:
    if key not in table:
        if default is None:
            raise ConfigError(f"{where}.{key}: 必須の項目がありません")
        return default
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{where}.{key}: 数値である必要があります(値: {value!r})")
    if not math.isfinite(value):
        raise ConfigError(f"{where}.{key}: 有限の数値である必要があります(値: {value!r})")
    return float(value)


def _positive(table: dict, key: str, where: str, default=None) -> float:
    value = _number(table, key, where, default)
    if value <= 0:
        raise ConfigError(f"{where}.{key}: 0より大きい必要があります(値: {value})")
    return value


def _parse_scanner(index: int, table: dict) -> ScannerSpec:
    where = f"scanner[{index}]"
    if not isinstance(table, dict):
        raise ConfigError(f"{where}: テーブルである必要があります")
    yaw = _number(table, "yaw_deg", where, default=math.nan)
    return ScannerSpec(
        name=_scanner_name(index),
        azimuth_deg=_number(table, "azimuth_deg", where),
        distance_m=_positive(table, "distance_m", where),
        height_m=_number(table, "height_m", where),
        yaw_deg=None if math.isnan(yaw) else yaw,
    )


def parse_config(data: dict, base_dir: Path) -> Config:
    """読み込み済みの設定(辞書)を検証して Config にする。"""
    obj = data.get("object", {})
    scan = data.get("scan", {})
    marker = data.get("marker", {})
    scanners = data.get("scanner", [])

    if not isinstance(scanners, list) or len(scanners) < MIN_SCANNERS:
        raise ConfigError(f"scanner: スキャナは{MIN_SCANNERS}台以上必要です(今は{len(scanners) if isinstance(scanners, list) else 0}台)")
    seed = data.get("seed", 0)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ConfigError(f"seed: 整数である必要があります(値: {seed!r})")
    for key in ("mesh", "texture"):
        if not isinstance(obj.get(key), str) or not obj[key]:
            raise ConfigError(f"object.{key}: ファイルのパス(文字列)が必要です")

    step = _positive(scan, "angular_step_deg", "scan")
    if step > 10:
        raise ConfigError(f"scan.angular_step_deg: 10以下である必要があります(値: {step})")
    noise = _number(scan, "noise_sigma_m", "scan", default=0.0)
    if noise < 0:
        raise ConfigError(f"scan.noise_sigma_m: 0以上である必要があります(値: {noise})")

    return Config(
        seed=seed,
        mesh_path=base_dir / obj["mesh"],
        texture_path=base_dir / obj["texture"],
        length_m=_positive(obj, "length_m", "object"),
        angular_step_deg=step,
        noise_sigma_m=noise,
        marker_radius_m=_positive(marker, "radius_m", "marker"),
        scanners=tuple(_parse_scanner(i, t) for i, t in enumerate(scanners)),
    )


def load_config(path: str | Path) -> Config:
    """TOMLファイルを読み、検証して返す。"""
    path = Path(path)
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except OSError as e:
        raise ConfigError(f"設定ファイルを読めません: {path}({e})") from e
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"設定ファイルの書式が不正です: {path}({e})") from e
    return parse_config(data, path.parent)
