"""設定ファイル(TOML)の読み込みと検証。

不正な値は、どの項目が何を満たしていないかを示して ConfigError で止める。
"""

from __future__ import annotations

import math
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .finale import normalize_answer
from .markers import SHAPES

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
class MarkerSpec:
    """印1つの設定。決めた方向から、形に型抜きして塗る。"""

    name: str
    # 既定の形。スキャンごとの形の表(shapes)があるときは、visible_in の最初のスキャンの形。
    shape: str
    center: tuple[float, float, float]  # 共通座標
    size_m: float  # 形の枠の差し渡し(丸は直径)
    # 型抜きの方角。スキャナの azimuth_deg と同じ測り方で、この方角から原点の縦軸へ向かう水平の向きに型抜きする。
    direction_deg: float
    depth_m: float  # 中心から前後にこの範囲の点だけ塗る
    # スキャン名 → 塗る色。反射強度だけの印は空。
    colors: dict[str, tuple[int, int, int]]
    dummy: bool
    visible_in: tuple[str, ...]  # 写るはずのスキャン(期待値。塗る相手は絞らない)
    # 反射強度だけの印のときの、塗る点の反射強度(1〜255)。普通の印は None。
    intensity: int | None = None
    # 中心の点を出すか。
    center_point: bool = True
    # スキャン名 → 形。設定で shape を表で書いたときだけ持つ(1つの形のときは空で、どのスキャンでも shape)。
    shapes: dict[str, str] = field(default_factory=dict)

    def shape_in(self, scan: str) -> str:
        """そのスキャンで塗る形。表にないスキャンは、既定の形。"""
        return self.shapes.get(scan, self.shape)


@dataclass(frozen=True)
class NoseSpec:
    """トナカイの鼻。object の三角形のうち、箱に入り、テクスチャの色が範囲に入るものを鼻とする。"""

    object: str  # 鼻の三角形を探す物の名前
    # 鼻を見分けるためにだけ読むテクスチャ(点の色はベース色のまま)。
    texture_path: Path
    # 共通座標の箱と、赤とみなす色の範囲(RGBごとの下の端と上の端)。
    box_min: tuple[float, float, float]
    box_max: tuple[float, float, float]
    color_min: tuple[int, int, int]
    color_max: tuple[int, int, int]
    scans: tuple[str, ...]  # 鼻の点を残すスキャン。ほかのスキャンでは、外す物と一緒に外す
    intensity: int  # 残した鼻の点の反射強度(1〜255)


@dataclass(frozen=True)
class FinaleSpec:
    """ステージ4(答える)の設定。受け付ける表記、トナカイの色のテクスチャ、画面の文。"""

    answers: tuple[str, ...]  # 受け付ける表記(書いたまま。ハッシュにするときに正規化する)
    texture_path: Path  # トナカイの点の色を引くテクスチャ
    texts: dict[str, str]  # 画面の文(FINALE_TEXTS)
    article_url: str  # クリアのカードの「解説を見る」の行き先(https の URL)


@dataclass(frozen=True)
class StageSpec:
    """段1つの設定。base に moving を合わせ、判定が通ると reveal が現れる。"""

    base: str
    moving: str
    reveal: tuple[str, ...]
    threshold_mm: float
    hint: str
    cleared: str  # 段が済んだときの文(画面に出す)
    intensity_switch: bool  # この段から、RGB と反射強度の切り替えを画面に出す(済んだあとも出したまま)
    title: str = ""  # 段の始まりに画面に出す見出し(空なら出さない)
    notice: str = ""  # 段の始まりに、説明と一緒に出す知らせの文(空なら出さない)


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
    scanners: tuple[ScannerSpec, ...]
    stages: tuple[StageSpec, ...]
    markers: tuple[MarkerSpec, ...]
    # 印が「写る」とみなす、塗った点の最低数。
    marker_min_points: int
    # 中心の点の大きさ(ほかの点の何倍か)。
    center_point_scale: float
    # ビューアの最初の置き場所で、TとSの外形の横があく幅(m)。
    scan_gap_m: float
    # ビューアの地面の格子:一辺の長さ(m)、刻み(m)、色。
    grid_size_m: float
    grid_step_m: float
    grid_color: tuple[int, int, int]
    # ビューアで印を押すときの当たり:手前の面とみなす奥行きの幅(m)、マウス・ペン・指の当たりの幅(画面上の px)。
    pick_band_m: float
    pick_px_mouse: float
    pick_px_pen: float
    pick_px_touch: float
    # 位置の基準にする物の名前(OBJ の o の名前)。None のときはモデル全体。
    anchor: str | None
    # スキャンの点から外す物の名前。
    exclude: tuple[str, ...]
    # トナカイの鼻。None のときは、鼻を残さない。
    nose: NoseSpec | None
    # ステージ4の答えと画面の文。None のときは、ステージ4を作らない。
    finale: FinaleSpec | None
    # 反射強度の表示で最も明るい色になる値(ビューアの INTENSITY_FULL_SCALE)。反射強度でだけ見える印と鼻のほかの点は、これ未満。
    bright_intensity_min: int


def _required(table: dict, key: str, where: str):
    if key not in table:
        raise ConfigError(f"{where}.{key}: 必須の項目がありません")
    return table[key]


def _number(table: dict, key: str, where: str, default=None) -> float:
    if key not in table and default is not None:
        return default
    value = _required(table, key, where)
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
    name = _required(table, "name", where)
    if not isinstance(name, str) or SCANNER_NAME_PATTERN.fullmatch(name) is None:
        raise ConfigError(f"{where}.name: 英数字と _、- の1〜16文字である必要があります(値: {name!r})")
    return name


def _parse_color(table: dict, where: str, key: str = "color") -> tuple[int, int, int] | None:
    if key not in table:
        return None
    value = table[key]
    if (
        not isinstance(value, list)
        or len(value) != 3
        or not all(isinstance(c, int) and not isinstance(c, bool) and 0 <= c <= 255 for c in value)
    ):
        raise ConfigError(f"{where}.{key}: 0〜255の整数3つ(R, G, B)の配列である必要があります(値: {value!r})")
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


def _scanner_names(table: dict, key: str, where: str, known: set[str], *, single: bool = False):
    """スキャンの名前(設定にあるもの)の配列。single のときは、名前1つ。"""
    value = _required(table, key, where)
    names = [value] if single else value
    if not isinstance(names, list) or not all(isinstance(v, str) for v in names):
        raise ConfigError(
            f"{where}.{key}: スキャンの名前(文字列){'' if single else 'の配列'}である必要があります(値: {value!r})"
        )
    for v in names:
        if v not in known:
            raise ConfigError(f"{where}.{key}: 設定にないスキャン名です(値: {v!r}。あるのは {sorted(known)})")
    return names[0] if single else tuple(names)


def _parse_marker(index: int, table: dict, known: set[str]) -> MarkerSpec:
    where = f"marker[{index}]"
    if not isinstance(table, dict):
        raise ConfigError(f"{where}: テーブルである必要があります")
    name = _required(table, "name", where)
    if not isinstance(name, str) or not name:
        raise ConfigError(f"{where}.name: 空でない文字列である必要があります(値: {name!r})")
    center = _parse_vector(table, "center", where)
    dummy = table.get("dummy", False)
    if not isinstance(dummy, bool):
        raise ConfigError(f"{where}.dummy: true か false である必要があります(値: {dummy!r})")
    center_point = table.get("center_point", True)
    if not isinstance(center_point, bool):
        raise ConfigError(f"{where}.center_point: true か false である必要があります(値: {center_point!r})")
    visible_in = _scanner_names(table, "visible_in", where, known)
    if not visible_in:
        raise ConfigError(f"{where}.visible_in: 写るスキャンが1つ以上要ります")
    if len(set(visible_in)) != len(visible_in):
        raise ConfigError(f"{where}.visible_in: 同じスキャンが2回あります(値: {list(visible_in)})")
    shape, shapes = _parse_shapes(table, where, known, visible_in)
    intensity = _parse_intensity(table, where)
    all_circles = {shape, *shapes.values()} == {"circle"}
    return MarkerSpec(
        name=name,
        shape=shape,
        shapes=shapes,
        center=center,
        size_m=2 * _positive(table, "radius_m", where) if all_circles else _positive(table, "size_m", where),
        direction_deg=_number(table, "direction_deg", where),
        depth_m=_positive(table, "depth_m", where),
        colors={} if intensity is not None else _parse_marker_colors(table, where, known, visible_in),
        dummy=dummy,
        visible_in=visible_in,
        intensity=intensity,
        center_point=center_point,
    )


def _parse_shapes(table: dict, where: str, known: set[str], visible_in: tuple[str, ...]):
    """shape(1つの形なら、どのスキャンでもその形。表なら、スキャン名ごとの形)を、(既定の形, 表)にする。1つの形のときの表は空。"""
    value = _required(table, "shape", where)
    if not isinstance(value, dict):
        return _shape(value, f"{where}.shape"), {}
    _check_scan_table(value, f"{where}.shape", "形", known, visible_in)
    shapes = {name: _shape(shape, f"{where}.shape.{name}") for name, shape in value.items()}
    return shapes[visible_in[0]], shapes


def _shape(value, where: str) -> str:
    if not isinstance(value, str) or value not in SHAPES:
        raise ConfigError(f"{where}: {sorted(SHAPES)} のどれかである必要があります(値: {value!r})")
    return value


def _check_scan_table(value: dict, field: str, what: str, known: set[str], visible_in: tuple[str, ...]) -> None:
    """スキャン名ごとの表(形、色)の確かめ。設定にあるスキャン名だけで、visible_in のスキャンのぶんがそろっている。"""
    unknown = sorted(set(value) - known)
    if unknown:
        raise ConfigError(f"{field}: 設定にないスキャン名です(値: {unknown}。あるのは {sorted(known)})")
    missing = [name for name in visible_in if name not in value]
    if missing:
        raise ConfigError(f"{field}: visible_in のスキャン {missing} の{what}がありません")


def _parse_intensity(table: dict, where: str) -> int | None:
    """反射強度だけの印の反射強度。普通の印(intensity がない)は None。"""
    if "intensity" not in table:
        return None
    value = table["intensity"]
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 255:
        raise ConfigError(f"{where}.intensity: 1〜255の整数である必要があります(値: {value!r})")
    if "color" in table:
        raise ConfigError(f"{where}.intensity: 反射強度だけの印には color を書けません")
    return value


def _parse_marker_colors(table: dict, where: str, known: set[str], visible_in: tuple[str, ...]):
    """color(配列なら、設定のすべてのスキャンで同じ色。表なら、スキャン名ごとの色)を、スキャン名 → 色にする。"""
    value = _required(table, "color", where)
    if not isinstance(value, dict):
        return dict.fromkeys(sorted(known), _parse_color(table, where))
    _check_scan_table(value, f"{where}.color", "色", known, visible_in)
    return {name: _parse_color(value, f"{where}.color", name) for name in value}


def _parse_vector(table: dict, key: str, where: str) -> tuple[float, float, float]:
    value = _required(table, key, where)
    if (
        not isinstance(value, list)
        or len(value) != 3
        or not all(isinstance(c, (int, float)) and not isinstance(c, bool) and math.isfinite(c) for c in value)
    ):
        raise ConfigError(f"{where}.{key}: 有限の数3つ(x, y, z)の配列である必要があります(値: {value!r})")
    return (float(value[0]), float(value[1]), float(value[2]))


def _parse_nose(table: dict, base_dir: Path, known: set[str]) -> NoseSpec:
    where = "nose"
    if not isinstance(table, dict):
        raise ConfigError(f"{where}: テーブルである必要があります(値: {table!r})")
    for key in ("object", "texture"):
        value = _required(table, key, where)
        if not isinstance(value, str) or not value:
            raise ConfigError(f"{where}.{key}: 空でない文字列である必要があります(値: {value!r})")
    box_min, box_max = (_parse_vector(table, key, where) for key in ("box_min", "box_max"))
    if any(high <= low for low, high in zip(box_min, box_max, strict=True)):
        raise ConfigError(
            f"{where}.box_max: どの軸も box_min({list(box_min)})より大きい必要があります(値: {list(box_max)})"
        )
    for key in ("color_min", "color_max"):
        _required(table, key, where)
    color_min, color_max = _parse_color(table, where, "color_min"), _parse_color(table, where, "color_max")
    if any(high < low for low, high in zip(color_min, color_max, strict=True)):
        raise ConfigError(
            f"{where}.color_max: どのチャンネルも color_min({list(color_min)})以上である必要があります(値: {list(color_max)})"
        )
    scans = _scanner_names(table, "scans", where, known)
    if not scans:
        raise ConfigError(f"{where}.scans: 鼻を残すスキャンが1つ以上要ります")
    intensity = _parse_intensity(table, where)
    if intensity is None:
        raise ConfigError(f"{where}.intensity: 必須の項目がありません")
    return NoseSpec(
        object=table["object"],
        texture_path=base_dir / table["texture"],
        box_min=box_min,
        box_max=box_max,
        color_min=color_min,
        color_max=color_max,
        scans=scans,
        intensity=intensity,
    )


FINALE_TEXTS = ("title", "label", "button", "correct", "wrong", "unavailable", "article", "close", "badge")


def _parse_finale(table: dict, base_dir: Path) -> FinaleSpec:
    where = "finale"
    if not isinstance(table, dict):
        raise ConfigError(f"{where}: テーブルである必要があります(値: {table!r})")
    answers = _required(table, "answers", where)
    if not isinstance(answers, list) or not answers or not all(isinstance(a, str) for a in answers):
        raise ConfigError(f"{where}.answers: 文字列が1つ以上ある配列である必要があります(値: {answers!r})")
    seen: dict[str, int] = {}
    for i, answer in enumerate(answers):
        normalized = normalize_answer(answer)
        if not normalized:
            raise ConfigError(f"{where}.answers[{i}]: 正規化すると空になります(値: {answer!r})")
        if normalized in seen:
            raise ConfigError(
                f"{where}.answers[{i}]: answers[{seen[normalized]}] と、正規化すると同じ表記です(値: {answer!r})"
            )
        seen[normalized] = i
    for key in ("texture", "article_url", *FINALE_TEXTS):
        value = _required(table, key, where)
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{where}.{key}: 空でない文字列である必要があります(値: {value!r})")
    # 画面の文と解説の URL は、公開する manifest にそのまま入る。答えの分かる言葉があったら止める(NFR2)。
    secrets = {normalize_answer(a) for a in answers} | {"reindeer"}
    for key in (*FINALE_TEXTS, "article_url"):
        if any(secret in normalize_answer(table[key]) for secret in secrets):
            raise ConfigError(
                f"{where}.{key}: 受け付ける表記か reindeer を含む文は、公開する manifest に入るため使えません"
            )
    texture_path = base_dir / table["texture"]
    if not texture_path.is_file():
        raise ConfigError(f"{where}.texture: ファイルが見つかりません({texture_path})")
    if not table["article_url"].startswith("https://"):
        raise ConfigError(
            f"{where}.article_url: https:// で始まる URL である必要があります(値: {table['article_url']!r})"
        )
    return FinaleSpec(
        answers=tuple(answers),
        texture_path=texture_path,
        texts={k: table[k] for k in FINALE_TEXTS},
        article_url=table["article_url"],
    )


def _parse_stage(index: int, table: dict, known: set[str]) -> StageSpec:
    where = f"stage[{index}]"
    if not isinstance(table, dict):
        raise ConfigError(f"{where}: テーブルである必要があります")
    base = _scanner_names(table, "base", where, known, single=True)
    moving = _scanner_names(table, "moving", where, known, single=True)
    reveal = _scanner_names(table, "reveal", where, known)
    seen = {base}
    for key, name in [("moving", moving), *(("reveal", r) for r in reveal)]:
        if name in seen:
            raise ConfigError(
                f"{where}.{key}: base、moving、reveal は、すべて違うスキャンである必要があります({name!r} が重なっています)"
            )
        seen.add(name)
    hint = _required(table, "hint", where)
    if not isinstance(hint, str):
        raise ConfigError(f"{where}.hint: 文字列である必要があります(値: {hint!r})")
    # {base}、{moving} は、ビューアが段の設定のスキャン名に入れ替える。ほかの名前は、書き間違いとして止める。
    unknown = sorted(set(re.findall(r"\{([^{}]*)\}", hint)) - {"base", "moving"})
    if unknown:
        raise ConfigError(f"{where}.hint: 使える置き換えは {{base}} と {{moving}} だけです(知らない名前: {unknown})")
    cleared = _required(table, "cleared", where)
    if not isinstance(cleared, str):
        raise ConfigError(f"{where}.cleared: 文字列である必要があります(値: {cleared!r})")
    intensity_switch = table.get("intensity_switch", False)
    if not isinstance(intensity_switch, bool):
        raise ConfigError(f"{where}.intensity_switch: true か false である必要があります(値: {intensity_switch!r})")
    title, notice = table.get("title", ""), table.get("notice", "")
    for key, value in [("title", title), ("notice", notice)]:
        if not isinstance(value, str):
            raise ConfigError(f"{where}.{key}: 文字列である必要があります(値: {value!r})")
    threshold = _positive(table, "threshold_mm", where)
    return StageSpec(base, moving, reveal, threshold, hint, cleared, intensity_switch, title, notice)


def _parse_object_names(obj: dict, key: str) -> tuple[str, ...]:
    value = obj.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise ConfigError(f"object.{key}: 物の名前(文字列)の配列である必要があります(値: {value!r})")
    return tuple(value)


def parse_config(data: dict, base_dir: Path) -> Config:
    """読み込み済みの設定(辞書)を検証して Config にする。"""
    obj = data.get("object", {})
    scan = data.get("scan", {})
    markers = data.get("marker", [])
    stages = data.get("stage", [])
    scanners = data.get("scanner", [])
    viewer = data.get("viewer", {})

    if not isinstance(viewer, dict):
        raise ConfigError(f"viewer: テーブルである必要があります(値: {viewer!r})")
    if isinstance(markers, dict):
        raise ConfigError(
            "marker: 印は [[marker]] で1つずつ書きます([marker] と radius_m は使えません)。書き直してください"
        )
    if not isinstance(markers, list):
        raise ConfigError(f"marker: [[marker]] の配列である必要があります(値: {markers!r})")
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
    scanner_names = {spec.name for spec in parsed_scanners}
    if not isinstance(stages, list) or not stages:
        raise ConfigError("stage: 段が1つ以上要ります([[stage]] で書きます)")
    parsed_markers = tuple(_parse_marker(i, t, scanner_names) for i, t in enumerate(markers))
    marker_names = [m.name for m in parsed_markers]
    for i, name in enumerate(marker_names):
        if name in marker_names[:i]:
            raise ConfigError(f"marker[{i}].name: marker[{marker_names.index(name)}] と重なっています(値: {name!r})")
    # 印の色は、色だけで印を見分けるので、ほかの印とも、スキャナのベース色とも違う色にする。
    # 1つの印が複数のスキャンで同じ色なのはよい(ステージ1の丸)。反射強度だけの印は色がないので、対象外。
    used = {s.color: f"scanner[{i}].color({s.name})" for i, s in enumerate(parsed_scanners) if s.color is not None}
    for i, m in enumerate(parsed_markers):
        if clash := next(((name, c) for name, c in m.colors.items() if c in used), None):
            raise ConfigError(f"marker[{i}].color.{clash[0]}: {used[clash[1]]} と同じ色です(値: {list(clash[1])})")
        for name, color in m.colors.items():
            used.setdefault(color, f"marker[{i}].color.{name}")
        if m.intensity is not None:
            # 中心の点は、そのスキャンのベース色のまま描くので、ベース色のないスキャナがあると決められない。
            for spec in parsed_scanners:
                if spec.color is None:
                    raise ConfigError(f"marker[{i}].intensity: スキャナ {spec.name} にベース色がありません")
    grid_size = _positive(viewer, "grid_size_m", "viewer", default=6.0)
    grid_step = _positive(viewer, "grid_step_m", "viewer", default=0.5)
    if grid_step > grid_size:
        raise ConfigError(
            f"viewer.grid_step_m: viewer.grid_size_m({grid_size})以下である必要があります(値: {grid_step})"
        )
    min_points = data.get("marker_min_points", 12)
    if isinstance(min_points, bool) or not isinstance(min_points, int) or min_points < 1:
        raise ConfigError(f"marker_min_points: 1以上の整数である必要があります(値: {min_points!r})")
    bright = data.get("bright_intensity_min", 204)
    if isinstance(bright, bool) or not isinstance(bright, int) or not 1 <= bright <= 255:
        raise ConfigError(f"bright_intensity_min: 1〜255の整数である必要があります(値: {bright!r})")
    nose = _parse_nose(data["nose"], base_dir, scanner_names) if "nose" in data else None
    # 反射強度でだけ見える印の値は、印ごとに違う値にする(ビューアは、押した点と同じ値の印を選ぶ)。
    # 最も明るい色になる値以上なら光る印、それ未満なら、ふつうの点と同じくらいの弱い印(ふつうの点は、その値からずらす)。
    first_with = {}
    for i, m in enumerate(parsed_markers):
        if m.intensity is None:
            continue
        if m.intensity in first_with:
            j = first_with[m.intensity]
            raise ConfigError(
                f"marker[{i}].intensity: marker[{j}]({parsed_markers[j].name})と同じ値です(値: {m.intensity})"
            )
        first_with[m.intensity] = i
    if nose is not None:
        if nose.intensity < bright:
            raise ConfigError(
                f"nose.intensity: bright_intensity_min({bright})以上である必要があります(値: {nose.intensity})"
            )
        if nose.object not in exclude:
            raise ConfigError(
                f"nose.object: 外す物(object.exclude)にある物である必要があります(値: {nose.object!r}。外す物: {list(exclude)})"
            )
        # 鼻の値の点は、印として見分けない。反射強度でだけ見える印と同じ値だと、見分けられなくなる。
        if nose.intensity in first_with:
            i = first_with[nose.intensity]
            raise ConfigError(
                f"nose.intensity: marker[{i}]({parsed_markers[i].name})の反射強度と同じ値です(値: {nose.intensity})"
            )

    return Config(
        seed=seed,
        mesh_path=base_dir / obj["mesh"],
        texture_path=None if texture is None else base_dir / texture,
        length_m=_positive(obj, "length_m", "object"),
        angular_step_deg=step,
        noise_sigma_m=noise,
        jitter_deg=jitter,
        scanners=parsed_scanners,
        stages=tuple(_parse_stage(i, t, scanner_names) for i, t in enumerate(stages)),
        markers=parsed_markers,
        marker_min_points=min_points,
        center_point_scale=_positive(viewer, "center_point_scale", "viewer", default=2.0),
        scan_gap_m=_positive(viewer, "scan_gap_m", "viewer", default=0.5),
        grid_size_m=grid_size,
        grid_step_m=grid_step,
        grid_color=_parse_color(viewer, "viewer", "grid_color") or (48, 54, 61),
        pick_band_m=_positive(viewer, "pick_band_m", "viewer", default=0.05),
        pick_px_mouse=_positive(viewer, "pick_px_mouse", "viewer", default=6),
        pick_px_pen=_positive(viewer, "pick_px_pen", "viewer", default=8),
        pick_px_touch=_positive(viewer, "pick_px_touch", "viewer", default=14),
        anchor=anchor,
        exclude=exclude,
        nose=nose,
        finale=_parse_finale(data["finale"], base_dir) if "finale" in data else None,
        bright_intensity_min=bright,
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
