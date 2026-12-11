"""仮想スキャン(scanner.py)のテスト。小さな立方体と平面をその場で作ってスキャンする。"""

from dataclasses import replace

import numpy as np
import open3d as o3d
import pytest
from helpers import angles_deg, box_target, grid_residuals, pose, solid_texture, split_texture, two_boxes_target

from pcgen.mesh import Target
from pcgen.scanner import build_scene, model_colored, scan, split_by_objects, yaw_matrix


def run_scan(target, scanner_pose, step=1.0, noise=0.0, seed=1, **options):
    return scan(build_scene(target), target, scanner_pose, step, noise, np.random.default_rng(seed), **options)


def test_cube_scanned_from_one_place_has_points_only_on_visible_face():
    # (0, 0.5, 3) から見える立方体の面は +z 面だけ。
    result = run_scan(box_target(), pose((0.0, 0.5, 3.0)))
    assert len(result.points) > 100
    assert np.allclose(result.exact_world[:, 2], 0.5, atol=1e-4)
    assert np.all(np.abs(result.exact_world[:, 0]) <= 0.5 + 1e-4)


@pytest.mark.parametrize("yaw_deg", [0.0, 35.0, 90.0])
def test_points_are_in_scanner_coordinates_rotated_by_yaw(yaw_deg):
    # スキャナ座標 = スキャナ位置を原点に、yaw_deg だけ回った座標。
    position = np.array([0.0, 0.5, 3.0])
    result = run_scan(box_target(), pose(position, yaw_deg))
    rotation = yaw_matrix(yaw_deg)
    expected_local = (result.exact_world - position) @ rotation  # R^T (world - p)
    assert np.allclose(result.points, expected_local, atol=1e-6)
    # 正解の変換(回転と移動)を当てると共通座標に戻る。
    assert np.allclose(result.to_world(), result.exact_world, atol=1e-6)
    if yaw_deg != 0.0:
        assert not np.allclose(result.points, result.exact_world - position, atol=1e-3)


def test_moving_the_scanner_changes_the_result():
    # 位置を変えると結果が変わる(正面から見るか、角から見るか)。
    front = run_scan(box_target(), pose((0.0, 0.5, 3.0)))
    corner = run_scan(box_target(), pose((2.0, 0.5, 2.0)))
    assert not np.allclose(front.exact_world.mean(axis=0), corner.exact_world.mean(axis=0), atol=0.05)
    assert len(front.points) != len(corner.points)


def test_halving_the_angular_resolution_quarters_the_point_count():
    fine = run_scan(box_target(), pose((0.0, 0.5, 3.0)), step=1.0)
    coarse = run_scan(box_target(), pose((0.0, 0.5, 3.0)), step=2.0)
    assert 3.5 < len(fine.points) / len(coarse.points) < 4.5


def test_head_on_points_are_brighter_than_oblique_points():
    # FR7(決め方は変えない): 反射強度は 0.8 * cosθ * (2.5/距離)^2 。正面の点は 204(=0.8*255)に近く、斜めの点は弱い。
    result = run_scan(box_target(), pose((1.2, 0.5, 3.0)), step=0.5)
    assert result.intensity.dtype == np.uint8
    direction = result.exact_world - np.array([1.2, 0.5, 3.0])
    cos = np.abs(np.einsum("ij,ij->i", result.normals_world, direction)) / np.linalg.norm(direction, axis=1)
    assert result.intensity[cos > 0.7].mean() > 2 * result.intensity[cos < 0.5].mean()

    head_on = run_scan(box_target(), pose((0.0, 0.5, 3.0)), step=0.2)
    assert 203 <= head_on.intensity.max() <= 204  # 距離2.5 m・正面


def test_color_comes_from_the_texture():
    # 単色のテクスチャを貼った立方体では、その色になる。
    result = run_scan(box_target(texture=solid_texture((200, 40, 10))), pose((0.0, 0.5, 3.0)))
    assert np.all(result.colors == [200, 40, 10])


def test_texture_v_axis_points_up_like_obj():
    # OBJのvは上向き。v=0.9 は画像の上の行、v=0.1 は下の行の色になる。
    texture = split_texture(top=(255, 0, 0), bottom=(0, 0, 255))
    high = run_scan(box_target(uv=(0.5, 0.9), texture=texture), pose((0.0, 0.5, 3.0)))
    low = run_scan(box_target(uv=(0.5, 0.1), texture=texture), pose((0.0, 0.5, 3.0)))
    assert np.all(high.colors == [255, 0, 0])
    assert np.all(low.colors == [0, 0, 255])


def test_noise_standard_deviation_matches_the_setting():
    # 平面をスキャンし、ノイズあり・なしの距離の差の標準偏差が設定値の±20%以内。
    plane = box_target(size=(6.0, 0.01, 6.0))
    sigma = 0.002
    noisy = run_scan(plane, pose((0.0, 1.0, 0.0)), step=1.0, noise=sigma, seed=7)
    exact_range = np.linalg.norm(noisy.exact_world - np.array([0.0, 1.0, 0.0]), axis=1)
    error = np.linalg.norm(noisy.points, axis=1) - exact_range
    assert len(error) > 1000
    assert abs(error.mean()) < 0.0005
    assert 0.8 * sigma < error.std() < 1.2 * sigma


def test_scan_rejects_invalid_arguments():
    target = box_target()
    with pytest.raises(ValueError, match="step_deg"):
        run_scan(target, pose((0.0, 0.5, 3.0)), step=0.0)
    with pytest.raises(ValueError, match="noise_sigma_m"):
        run_scan(target, pose((0.0, 0.5, 3.0)), noise=-0.1)
    with pytest.raises(ValueError, match="jitter_rng"):
        run_scan(target, pose((0.0, 0.5, 3.0)), jitter_deg=0.5)  # 揺らすのに乱数がない


def test_scanner_that_hits_nothing_raises():
    with pytest.raises(RuntimeError, match="1つも当たりませんでした"):
        run_scan(box_target(), pose((0.0, 5.0, 0.0)), step=90.0)


# ---- レイの揺らし(FR3)、物ごとの振り分け(FR4)、ベース色(FR5) ----


def downward_scan(step=1.0, **options):
    """床(薄い平面)を真上から見下ろして、ノイズなしでスキャンする。仰角と方位角が広く当たる。"""
    return run_scan(box_target(size=(60.0, 0.01, 60.0)), pose((0.0, 1.0, 0.0)), step=step, **options)


def test_zero_jitter_keeps_the_rays_on_the_grid():
    # FR3: 揺らす量0は、揺らさない方向(格子)と一致し、乱数を渡しても結果は変わらず、乱数も進まない。
    plain = downward_scan()
    rng = np.random.default_rng(5)
    zero = downward_scan(jitter_deg=0.0, jitter_rng=rng)
    assert np.array_equal(plain.points, zero.points)
    assert rng.random() == np.random.default_rng(5).random()
    azimuth_residual, elevation_residual = grid_residuals(plain.points, 1.0)
    assert np.abs(azimuth_residual).max() < 1e-6
    assert np.abs(elevation_residual).max() < 1e-6


def test_jittered_rays_stay_within_the_range_and_actually_move():
    # FR3: どのレイのずれも ±揺らす量の内。0でないずれがあり、プラスにもマイナスにも出る。
    jitter = 0.3
    result = downward_scan(jitter_deg=jitter, jitter_rng=np.random.default_rng(5))
    azimuth_residual, elevation_residual = grid_residuals(result.points, 1.0)
    for residual in (azimuth_residual, elevation_residual):
        assert np.abs(residual).max() <= jitter + 1e-6
        assert np.abs(residual).max() > 0.9 * jitter  # 範囲の端近くまで使う
        assert (residual > 0.05).any() and (residual < -0.05).any()
        assert abs(residual.mean()) < 0.01  # 偏りがない(一様な乱数)


def test_jitter_is_reproducible_with_the_same_seed_and_differs_with_another():
    same_a = downward_scan(jitter_deg=0.3, jitter_rng=np.random.default_rng(5))
    same_b = downward_scan(jitter_deg=0.3, jitter_rng=np.random.default_rng(5))
    other = downward_scan(jitter_deg=0.3, jitter_rng=np.random.default_rng(6))
    assert np.array_equal(same_a.points, same_b.points)
    assert not np.array_equal(same_a.points, other.points)


def test_jitter_does_not_depend_on_the_ray_chunk_size(monkeypatch):
    # NFR2: まとめて飛ばすレイの束の大きさ(メモリのための定数)を変えても、生成されるデータは変わらない。
    # 刻み 2° は1段が180本(90段)。束を 1 段、3 段、全部にして比べる(ノイズもあり)。
    # 引く乱数の量も束によらないので、同じ乱数を続けて使う次のスキャンも変わらない。
    def result_with_chunk(rays_per_chunk):
        monkeypatch.setattr("pcgen.scanner.MAX_RAYS_PER_CHUNK", rays_per_chunk)
        jitter_rng = np.random.default_rng(11)
        result = run_scan(
            two_boxes_target(),
            pose((0.0, 0.5, 5.0)),
            step=2.0,
            noise=0.002,
            seed=3,
            jitter_deg=0.8,
            jitter_rng=jitter_rng,
        )
        return result, jitter_rng.random()

    whole, whole_next = result_with_chunk(180 * 1000)
    assert len(whole.points) > 200  # 中身のある結果で比べる
    for rays_per_chunk in (180, 180 * 3):
        other, other_next = result_with_chunk(rays_per_chunk)
        assert np.array_equal(whole.points, other.points), rays_per_chunk
        assert np.array_equal(whole.object_ids, other.object_ids), rays_per_chunk
        assert whole_next == other_next, rays_per_chunk


def test_jitter_equal_to_the_step_moves_rays_up_to_one_step():
    # FR3、R-10: 揺らし幅は刻みちょうどまで許す。grid_residuals は ±刻み/2 に畳むので、ここでは
    # 箱の中から全方位を撃ち(どのレイも当たるので、点の並び = レイの並び)、揺らさない同じレイと比べる。
    room, inside = box_target(size=(4.0, 4.0, 4.0)), pose((0.0, 2.0, 0.0))
    plain = run_scan(room, inside, step=2.0)
    jittered = run_scan(room, inside, step=2.0, jitter_deg=2.0, jitter_rng=np.random.default_rng(0))
    assert len(jittered.points) == len(plain.points) == 180 * 90
    (azimuth, elevation), (plain_azimuth, plain_elevation) = angles_deg(jittered.points), angles_deg(plain.points)
    for residual in ((azimuth - plain_azimuth + 180) % 360 - 180, elevation - plain_elevation):
        assert np.abs(residual).max() <= 2.0 + 1e-6
        assert np.abs(residual).max() > 0.5 * 2.0


def test_each_point_knows_which_object_it_hit_and_excluded_points_are_returned_separately():
    # FR4: 手前の箱(物1)を外すと、その点は別に返る。外した点は手前の箱の面(z = 2.5)の上にある。
    target = two_boxes_target()
    result = run_scan(target, pose((0.0, 0.5, 5.0)), step=0.5)
    kept, excluded = split_by_objects(result, target.object_ids(["front"]))
    assert len(kept.points) + len(excluded.points) == len(result.points)
    assert len(excluded.points) > 100
    assert set(np.unique(kept.object_ids)) == {0}
    assert set(np.unique(excluded.object_ids)) == {1}
    assert np.allclose(excluded.exact_world[:, 2], 2.5, atol=1e-4)
    assert np.allclose(kept.exact_world[:, 2], -1.0, atol=1e-4)  # 奥の箱の見える面だけ


def test_excluded_front_box_leaves_a_shadow_on_the_back_box():
    # FR4: 手前の箱を点から外しても、奥の箱には影が残る(外した物は透けない)。
    target = two_boxes_target()
    scanner = pose((0.0, 0.5, 5.0))
    with_front = run_scan(target, scanner, step=0.5)
    kept, _ = split_by_objects(with_front, target.object_ids(["front"]))
    back_only_target = box_target(size=(6.0, 2.0, 1.0))  # 奥の箱だけのモデル(手前の箱がない)
    back_only_target.mesh.translate((-3.0, 0.0, -2.0))
    back_only = run_scan(back_only_target, scanner, step=0.5)

    def in_shadow(world):
        return (np.abs(world[:, 0]) < 1.1) & (world[:, 1] < 1.6)

    assert in_shadow(back_only.exact_world).sum() > 100  # 手前の箱がなければ、そこに点がある
    assert in_shadow(kept.exact_world).sum() == 0  # 手前の箱を外しても、影の中に点はない
    assert len(kept.points) < len(back_only.points)


def test_split_by_objects_edge_cases():
    target = two_boxes_target()
    result = run_scan(target, pose((0.0, 0.5, 5.0)), step=1.0)
    kept, excluded = split_by_objects(result, [])  # 何も外さない
    assert len(kept.points) == len(result.points) and len(excluded.points) == 0
    assert excluded.points.shape == (0, 3) and excluded.colors.shape == (0, 3)
    kept, excluded = split_by_objects(result, [0, 1])  # 全部を外す
    assert len(kept.points) == 0 and len(excluded.points) == len(result.points)
    assert np.array_equal(excluded.points, result.points)  # 並びと値はそのまま


def test_base_color_paints_every_point_and_overrides_the_texture():
    # FR5: ベース色を指定すると、全部の点がその色。指定しなければテクスチャの色。
    painted = run_scan(box_target(texture=solid_texture((200, 40, 10))), pose((0.0, 0.5, 3.0)), base_color=(10, 20, 30))
    assert np.all(painted.colors == [10, 20, 30])
    assert painted.colors.dtype == np.uint8
    textured = run_scan(box_target(texture=solid_texture((200, 40, 10))), pose((0.0, 0.5, 3.0)))
    assert np.all(textured.colors == [200, 40, 10])


def test_base_color_works_without_a_texture_and_missing_both_is_refused():
    target = box_target()
    target.texture = None
    result = run_scan(target, pose((0.0, 0.5, 3.0)), base_color=(1, 2, 3))
    assert np.all(result.colors == [1, 2, 3])
    with pytest.raises(ValueError, match="base_color"):
        run_scan(target, pose((0.0, 0.5, 3.0)))


# ---- モデルの色(FR1.1、FR1.2) ----


def pattern_target() -> Target:
    """UV が三角形の中で変わる立方体。UV は頂点の座標の1次式(u と v で係数が違う)、テクスチャは種を決めた乱数の模様。"""
    texture = np.random.default_rng(7).integers(0, 256, size=(16, 16, 3), dtype=np.uint8)
    target = box_target(texture=texture)
    x, y, z = np.asarray(target.mesh.vertices)[np.asarray(target.mesh.triangles)].reshape(-1, 3).T
    uv = np.stack([0.05 + 0.5 * (x + 0.5) + 0.3 * y, 0.05 + 0.3 * (z + 0.5) + 0.5 * y], axis=1)
    target.mesh.triangle_uvs = o3d.utility.Vector2dVector(uv)
    return target


# +x、+y、+z の3つの面が写る位置(角を外す)。
VIEW = pose((2.0, 2.0, 1.7))


def test_model_colored_gives_each_point_the_texture_color_the_scan_would_have_and_keeps_the_rest():
    # FR1.1、FR1.2: ベース色で撮ったスキャンを塗ると、テクスチャの色で撮ったスキャン(別の経路)と、全点で同じ色になる。
    # UV の補間(三角形の中で変わる)が壊れると合わない。色のほかは、スキャンの値のまま。
    target = pattern_target()
    truth = run_scan(target, VIEW)
    based = run_scan(target, VIEW, base_color=(10, 20, 30))
    painted = model_colored(based, build_scene(target), target)
    assert len({tuple(c) for c in truth.colors}) > 50  # 模様の色が、いろいろ出ている
    assert painted.colors.dtype == np.uint8
    assert np.array_equal(painted.colors, truth.colors)
    assert np.all(based.colors == [10, 20, 30])  # 元のスキャンは変えない
    for field in ("points", "intensity", "exact_world", "normals_world", "object_ids"):
        assert np.array_equal(getattr(painted, field), getattr(based, field)), field
    assert (painted.name, painted.pose) == (based.name, based.pose)


def test_model_colored_looks_up_the_face_by_the_exact_coordinates_not_the_noisy_points():
    # FR1.1: 面は、ノイズなしの座標(exact_world)で引く。ノイズのある座標(points)を壊しても、色は変わらない。
    target = pattern_target()
    truth = run_scan(target, VIEW)
    noisy = run_scan(target, VIEW, noise=0.002, base_color=(10, 20, 30))
    broken = replace(noisy, points=np.zeros_like(noisy.points))
    assert np.array_equal(model_colored(broken, build_scene(target), target).colors, truth.colors)


def test_model_colored_works_for_a_scan_with_no_points():
    # FR1.4: 点が0のスキャン。
    target = two_boxes_target()
    result = run_scan(target, pose((0.0, 0.5, 5.0)), step=1.0)
    _, nothing = split_by_objects(result, [])
    painted = model_colored(nothing, build_scene(target), target)
    assert painted.colors.shape == (0, 3) and painted.colors.dtype == np.uint8
    assert len(painted.points) == 0
