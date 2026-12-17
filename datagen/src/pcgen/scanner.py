"""仮想スキャン。スキャナの位置から全方位にレイを飛ばし、当たった場所を点にする。

座標系は Y が上。スキャナは水平に据え付ける(傾きなし)ので、向きは水平方向の yaw_deg だけ。
各スキャンの点は「スキャナの位置が原点、yaw_deg だけ回った座標(スキャナ座標)」で持つ。
スキャナ座標から共通の座標への変換は  共通 = 回転 @ スキャナ座標 + 移動  (移動 = スキャナの位置)。
点の並びは、レイを飛ばした順(仰角の低い段から、段の中は方位角の順)のまま。
レイの方向は、格子の角度に、水平と垂直それぞれ ±jitter_deg の一様な乱数を足してずらす(0ならずらさない)。
点ごとに、当たった物の番号(object_ids)を持つ。外す物の点は split_by_objects で分けて返す。
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace

import numpy as np
import open3d as o3d

from .mesh import Target, texture_colors

# 反射強度 = REFLECTANCE * cosθ * (REFERENCE_DISTANCE_M / 距離)^2 を 0〜1 に切り詰める。
REFLECTANCE = 0.8
REFERENCE_DISTANCE_M = 2.5
# 1回にレイを飛ばす本数の上限(メモリを抑えるため)。変えても、生成されるデータは変わらない
# (揺らしの乱数は、束ではなく仰角の段ごとに引くため)。
MAX_RAYS_PER_CHUNK = 400_000


@dataclass(frozen=True)
class ScannerPose:
    name: str
    position: np.ndarray  # 共通座標でのスキャナの位置 (3,)
    yaw_deg: float

    @property
    def rotation(self) -> np.ndarray:
        """スキャナ座標 → 共通座標 の回転行列(Y軸まわり)。"""
        return yaw_matrix(self.yaw_deg)


@dataclass
class ScanResult:
    name: str
    pose: ScannerPose
    points: np.ndarray  # (N, 3) float64 スキャナ座標(ノイズあり)
    colors: np.ndarray  # (N, 3) uint8
    intensity: np.ndarray  # (N,) uint8
    exact_world: np.ndarray  # (N, 3) float64 ノイズなしの共通座標(印の配置に使う)
    normals_world: np.ndarray  # (N, 3) float64 当たった面の法線(共通座標)
    object_ids: np.ndarray  # (N,) 点が当たった物の番号(Target.object_names の番号)

    def to_world(self) -> np.ndarray:
        """正解の変換で共通座標に直した点 (N, 3)。"""
        return self.points @ self.pose.rotation.T + self.pose.position

    def select(self, mask: np.ndarray) -> ScanResult:
        """mask が真の点だけを集めた ScanResult(元の並びのまま)。"""
        return replace(self, **{f: getattr(self, f)[mask] for f in POINT_FIELDS})


# 点ごとの配列の項目(ScanResult に足したら、ここにも足す)
POINT_FIELDS = ("points", "colors", "intensity", "exact_world", "normals_world", "object_ids")


def concat(first: ScanResult, second: ScanResult) -> ScanResult:
    """first のあとに second の点を並べた ScanResult(名前と姿勢は first のもの)。"""
    return replace(first, **{f: np.concatenate([getattr(first, f), getattr(second, f)]) for f in POINT_FIELDS})


def split_by_objects(result: ScanResult, excluded_ids: Iterable[int]) -> tuple[ScanResult, ScanResult]:
    """スキャンの点を、外す物(excluded_ids)の点とそれ以外に分ける。(残す点, 外した点)の順で返す。

    外した点も捨てずに返す(0点のこともある)。
    """
    mask = np.isin(result.object_ids, list(excluded_ids))
    return result.select(~mask), result.select(mask)


def yaw_matrix(yaw_deg: float) -> np.ndarray:
    c, s = np.cos(np.radians(yaw_deg)), np.sin(np.radians(yaw_deg))
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def build_scene(target: Target) -> o3d.t.geometry.RaycastingScene:
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(target.mesh))
    return scene


def _angle_rows(step_deg: float, jitter_rad: float = 0.0, jitter_rng: np.random.Generator | None = None):
    """仰角の段ごとに、スキャナ座標のレイの方向 (M, 3) を順に返す。極は含めない。

    jitter_rad が0より大きいときは、段ごとに、方位角の分、仰角の分の順で ±jitter_rad の一様な乱数を
    jitter_rng から引いて足す(仰角は ±90° の外に出ないように切り詰める)。乱数は段の順に決まった量だけ
    引くので、まとめて飛ばすレイの束の大きさ(MAX_RAYS_PER_CHUNK)を変えても、揺らしは変わらない。
    """
    n_elevation = max(1, round(180.0 / step_deg))
    n_azimuth = max(1, round(360.0 / step_deg))
    azimuth = np.radians(np.arange(n_azimuth) * (360.0 / n_azimuth))
    for k in range(n_elevation):
        row_azimuth = azimuth
        elevation = np.full_like(azimuth, np.radians(-90.0 + (k + 0.5) * (180.0 / n_elevation)))
        if jitter_rad > 0:
            row_azimuth = azimuth + jitter_rng.uniform(-jitter_rad, jitter_rad, size=azimuth.shape)
            elevation = np.clip(
                elevation + jitter_rng.uniform(-jitter_rad, jitter_rad, size=elevation.shape), -np.pi / 2, np.pi / 2
            )
        yield _directions(row_azimuth, elevation)


def _angle_chunks(step_deg: float, jitter_rad: float = 0.0, jitter_rng: np.random.Generator | None = None):
    """MAX_RAYS_PER_CHUNK 本ごとに、レイの方向 (M, 3) を返す。段は分けずにまとめる。"""
    rows_per_chunk = max(1, MAX_RAYS_PER_CHUNK // max(1, round(360.0 / step_deg)))
    batch: list[np.ndarray] = []
    for row in _angle_rows(step_deg, jitter_rad, jitter_rng):
        batch.append(row)
        if len(batch) == rows_per_chunk:
            yield np.concatenate(batch)
            batch = []
    if batch:
        yield np.concatenate(batch)


def _directions(azimuth: np.ndarray, elevation: np.ndarray) -> np.ndarray:
    """方位角と仰角(ラジアン)から、スキャナ座標の方向ベクトル (M, 3) を作る。"""
    ce = np.cos(elevation)
    return np.stack([ce * np.cos(azimuth), np.sin(elevation), ce * np.sin(azimuth)], axis=1)


def _texture_colors(target: Target, primitive_ids: np.ndarray, barycentric: np.ndarray) -> np.ndarray:
    """当たった三角形のUVを補間して、テクスチャの色を取る(OBJのvは上向き)。"""
    triangle_uvs = np.asarray(target.mesh.triangle_uvs).reshape(-1, 3, 2)[primitive_ids]
    u, v = barycentric[:, 0:1], barycentric[:, 1:2]
    uv = (1.0 - u - v) * triangle_uvs[:, 0] + u * triangle_uvs[:, 1] + v * triangle_uvs[:, 2]
    return texture_colors(target.texture, uv)


def model_colored(result: ScanResult, scene: o3d.t.geometry.RaycastingScene, target: Target) -> ScanResult:
    """点の色を、モデルの元の色(ノイズなしの共通座標に最も近い面のテクスチャの色)にした ScanResult を返す。

    座標と反射強度はそのまま。target にはテクスチャが要る。点が0でもよい。
    """
    hit = scene.compute_closest_points(o3d.core.Tensor(result.exact_world.astype(np.float32)))
    colors = _texture_colors(target, hit["primitive_ids"].numpy(), hit["primitive_uvs"].numpy())
    return replace(result, colors=colors)


def _intensity(cos_incidence: np.ndarray, distance: np.ndarray) -> np.ndarray:
    value = REFLECTANCE * cos_incidence * (REFERENCE_DISTANCE_M / distance) ** 2
    return np.round(np.clip(value, 0.0, 1.0) * 255.0).astype(np.uint8)


def scan(
    scene: o3d.t.geometry.RaycastingScene,
    target: Target,
    pose: ScannerPose,
    step_deg: float,
    noise_sigma_m: float,
    rng: np.random.Generator,
    jitter_deg: float = 0.0,
    jitter_rng: np.random.Generator | None = None,
    base_color: tuple[int, int, int] | None = None,
) -> ScanResult:
    """1台のスキャナで全方位をスキャンする。

    jitter_deg が0より大きいときは、レイごとに水平・垂直の角度へ ±jitter_deg の一様な乱数
    (jitter_rng から)を足す。base_color があれば全部の点をその色にし、なければテクスチャの色にする。
    jitter_deg と base_color の値の範囲は、設定の読み込み(config.py)で確かめ済みとして扱う。
    """
    if step_deg <= 0:
        raise ValueError(f"step_deg は0より大きい必要があります(値: {step_deg})")
    if noise_sigma_m < 0:
        raise ValueError(f"noise_sigma_m は0以上である必要があります(値: {noise_sigma_m})")
    if jitter_deg > 0 and jitter_rng is None:
        raise ValueError("jitter_deg が0より大きいときは、jitter_rng が必要です")
    if base_color is None and target.texture is None:
        raise ValueError("base_color もテクスチャもないので、点の色を決められません")
    rotation = pose.rotation
    jitter_rad = np.radians(jitter_deg)
    parts: dict[str, list[np.ndarray]] = {
        k: [] for k in ("points", "colors", "intensity", "world", "normals", "objects")
    }
    for local_dirs in _angle_chunks(step_deg, jitter_rad, jitter_rng):
        world_dirs = local_dirs @ rotation.T
        origins = np.broadcast_to(pose.position, world_dirs.shape)
        rays = o3d.core.Tensor(np.hstack([origins, world_dirs]).astype(np.float32))
        hit = scene.cast_rays(rays)
        t_hit = hit["t_hit"].numpy().astype(np.float64)
        mask = np.isfinite(t_hit)
        if not mask.any():
            continue
        t = t_hit[mask]
        normals = hit["primitive_normals"].numpy()[mask].astype(np.float64)
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        cos_incidence = np.abs(np.einsum("ij,ij->i", normals, world_dirs[mask]))
        noisy_t = t + rng.normal(0.0, noise_sigma_m, size=t.shape) if noise_sigma_m > 0 else t
        parts["points"].append(local_dirs[mask] * noisy_t[:, None])
        primitive_ids = hit["primitive_ids"].numpy()[mask]
        if base_color is not None:
            parts["colors"].append(np.broadcast_to(np.array(base_color, dtype=np.uint8), (len(t), 3)).copy())
        else:
            parts["colors"].append(_texture_colors(target, primitive_ids, hit["primitive_uvs"].numpy()[mask]))
        parts["objects"].append(target.triangle_objects[primitive_ids])
        parts["intensity"].append(_intensity(cos_incidence, t))
        parts["world"].append(pose.position + world_dirs[mask] * t[:, None])
        parts["normals"].append(normals)
    if not parts["points"]:
        raise RuntimeError(f"スキャナ {pose.name} のレーザーが対象物に1つも当たりませんでした(位置を確認してください)")
    return ScanResult(
        name=pose.name,
        pose=pose,
        points=np.concatenate(parts["points"]),
        colors=np.concatenate(parts["colors"]),
        intensity=np.concatenate(parts["intensity"]),
        exact_world=np.concatenate(parts["world"]),
        normals_world=np.concatenate(parts["normals"]),
        object_ids=np.concatenate(parts["objects"]),
    )
