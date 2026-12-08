"""設定ファイル(TOML)の読み込みと検証。

不正な値は、どの項目が何を満たしていないかを示して ConfigError で止める。
"""

from __future__ import annotations

import math
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

MIN_SCANNERS = 2
# スキャンの名前は、ファイル名(scan_<名前>.bin)とビューアの表示に使う。
SCANNER_NAME_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,16}")


class ConfigError(ValueError):
    """設定の値が不正なときのエラー。"""


@dataclass(frozen=True)
class ScannerSpec:
    """スキャナ1台の設定。名前は設定で決める(英数字と _、- の1〜16文字)。"""

    name: str
    azimuth_deg: float
    distance_m: float
    height_m: float
    # 水平方向の向き。None のときは乱数の種から決める。
    yaw_deg: float | None
    # ベース色(RGB)。None のときはテクスチャの色で塗る。
    color: tuple[int, int, int] | None = None


@dataclass(frozen=True)
class Config:
    seed: int
    mesh_path: Path
    # None のときは、すべてのスキャナにベース色が要る。
    texture_path: Path | None
    length_m: float
    angular_step_deg: float
    noise_sigma_m: float
    # レイの角度に足す乱数の幅(度)。水平・垂直それぞれ ±この値。
    jitter_deg: float
    # None のときは、印を置かない。
    marker_radius_m: float | None
    scanners: tuple[ScannerSpec, ...]
    # 位置の基準にする物の名前(OBJ の o の名前)。None のときはモデル全体。
    anchor: str | None = None
    # スキャンの点から外す物の名前。
    exclude: tuple[str, ...] = ()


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


def _parse_name(table: dict, where: str) -> str:
    name = table.get("name")
    if name is None:
        raise ConfigError(f"{where}.name: 必須の項目がありません")
    if not isinstance(name, str) or SCANNER_NAME_PATTERN.fullmatch(name) is None:
        raise ConfigError(f"{where}.name: 英数字と _、- の1〜16文字である必要があります(値: {name!r})")
    return name


def _parse_color(table: dict, where: str) -> tuple[int, int, int] | None:
    if "color" not in table:
        return None
    value = table["color"]
    if not isinstance(value, list) or len(value) != 3:
        raise ConfigError(f"{where}.color: 0〜255の整数3つ(R, G, B)の配列である必要があります(値: {value!r})")
    for channel in value:
        if isinstance(channel, bool) or not isinstance(channel, int) or not 0 <= channel <= 255:
            raise ConfigError(f"{where}.color: 0〜255の整数3つ(R, G, B)の配列である必要があります(値: {value!r})")
    return (value[0], value[1], value[2])


def _parse_scanner(index: int, table: dict) -> ScannerSpec:
    where = f"scanner[{index}]"
    if not isinstance(table, dict):
        raise ConfigError(f"{where}: テーブルである必要があります")
    yaw = _number(table, "yaw_deg", where, default=math.nan)
    return ScannerSpec(
        name=_parse_name(table, where),
        azimuth_deg=_number(table, "azimuth_deg", where),
        distance_m=_positive(table, "distance_m", where),
        height_m=_number(table, "height_m", where),
        yaw_deg=None if math.isnan(yaw) else yaw,
        color=_parse_color(table, where),
    )


def _parse_object_names(obj: dict, key: str) -> tuple[str, ...]:
    value = obj.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise ConfigError(f"object.{key}: 物の名前(文字列)の配列である必要があります(値: {value!r})")
    return tuple(value)


def parse_config(data: dict, base_dir: Path) -> Config:
    """読み込み済みの設定(辞書)を検証して Config にする。"""
    obj = data.get("object", {})
    scan = data.get("scan", {})
    marker = data.get("marker")
    scanners = data.get("scanner", [])

    if marker is not None and not isinstance(marker, dict):
        raise ConfigError("marker: テーブルである必要があります")
    if not isinstance(scanners, list) or len(scanners) < MIN_SCANNERS:
        count = len(scanners) if isinstance(scanners, list) else 0
        raise ConfigError(f"scanner: スキャナは{MIN_SCANNERS}台以上必要です(今は{count}台)")
    seed = data.get("seed", 0)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ConfigError(f"seed: 整数である必要があります(値: {seed!r})")
    if not isinstance(obj.get("mesh"), str) or not obj["mesh"]:
        raise ConfigError("object.mesh: ファイルのパス(文字列)が必要です")
    texture = obj.get("texture")
    if texture is not None and (not isinstance(texture, str) or not texture):
        raise ConfigError(f"object.texture: ファイルのパス(文字列)が必要です(値: {texture!r})")
    anchor = obj.get("anchor")
    if anchor is not None and (not isinstance(anchor, str) or not anchor):
        raise ConfigError(f"object.anchor: 物の名前(文字列)が必要です(値: {anchor!r})")
    exclude = _parse_object_names(obj, "exclude")
    if anchor is not None and anchor in exclude:
        raise ConfigError(f"object.exclude: 位置の基準の物 {anchor!r}(object.anchor)は外せません")

    step = _positive(scan, "angular_step_deg", "scan")
    if step > 10:
        raise ConfigError(f"scan.angular_step_deg: 10以下である必要があります(値: {step})")
    noise = _number(scan, "noise_sigma_m", "scan", default=0.0)
    if noise < 0:
        raise ConfigError(f"scan.noise_sigma_m: 0以上である必要があります(値: {noise})")
    jitter = _number(scan, "jitter_deg", "scan", default=step / 2)
    if not 0 <= jitter <= step:
        raise ConfigError(
            f"scan.jitter_deg: 0以上、刻み(scan.angular_step_deg = {step})以下である必要があります(値: {jitter})"
        )

    parsed_scanners = tuple(_parse_scanner(i, t) for i, t in enumerate(scanners))
    seen: dict[str, int] = {}
    for i, spec in enumerate(parsed_scanners):
        # 大文字と小文字だけが違う名前は、ファイル名が重なる環境があるので同じとみなす。
        key = spec.name.lower()
        if key in seen:
            raise ConfigError(f"scanner[{i}].name: scanner[{seen[key]}] と重なっています(値: {spec.name!r})")
        seen[key] = i
    if texture is None:
        for i, spec in enumerate(parsed_scanners):
            if spec.color is None:
                raise ConfigError(f"scanner[{i}].color: object.texture がないので、ベース色が必要です")

    return Config(
        seed=seed,
        mesh_path=base_dir / obj["mesh"],
        texture_path=None if texture is None else base_dir / texture,
        length_m=_positive(obj, "length_m", "object"),
        angular_step_deg=step,
        noise_sigma_m=noise,
        jitter_deg=jitter,
        marker_radius_m=None if marker is None else _positive(marker, "radius_m", "marker"),
        scanners=parsed_scanners,
        anchor=anchor,
        exclude=exclude,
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
