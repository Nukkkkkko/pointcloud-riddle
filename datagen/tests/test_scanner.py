"""仮想スキャン(scanner.py)のテスト。小さな立方体と平面をその場で作ってスキャンする。"""

import numpy as np
import pytest

from helpers import box_target, pose, solid_texture, split_texture
from pcgen.scanner import build_scene, scan, yaw_matrix


def run_scan(target, scanner_pose, step=1.0, noise=0.0, seed=1):
    return scan(build_scene(target), target, scanner_pose, step, noise, np.random.default_rng(seed))


def test_cube_scanned_from_one_place_has_points_only_on_visible_face():
    # FR1.4: (0, 0.5, 3) から見える立方体の面は +z 面だけ。
    result = run_scan(box_target(), pose((0.0, 0.5, 3.0)))
    assert len(result.points) > 100
    assert np.allclose(result.exact_world[:, 2], 0.5, atol=1e-4)
    assert np.all(np.abs(result.exact_world[:, 0]) <= 0.5 + 1e-4)


@pytest.mark.parametrize("yaw_deg", [0.0, 35.0, 90.0])
def test_points_are_in_scanner_coordinates_rotated_by_yaw(yaw_deg):
    # FR1.4, R-03: スキャナ座標 = スキャナ位置を原点に、yaw_deg だけ回った座標。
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
    # FR1.2: 位置を変えると結果が変わる(正面から見るか、角から見るか)。
    front = run_scan(box_target(), pose((0.0, 0.5, 3.0)))
    corner = run_scan(box_target(), pose((2.0, 0.5, 2.0)))
    assert not np.allclose(front.exact_world.mean(axis=0), corner.exact_world.mean(axis=0), atol=0.05)
    assert len(front.points) != len(corner.points)


def test_halving_the_angular_resolution_quarters_the_point_count():
    # FR1.3
    fine = run_scan(box_target(), pose((0.0, 0.5, 3.0)), step=1.0)
    coarse = run_scan(box_target(), pose((0.0, 0.5, 3.0)), step=2.0)
    assert 3.5 < len(fine.points) / len(coarse.points) < 4.5


def test_head_on_points_are_brighter_than_oblique_points():
    # FR1.5: 反射強度は 0.8 * cosθ * (2.5/距離)^2 。正面の点は 204(=0.8*255)に近く、斜めの点は弱い。
    result = run_scan(box_target(), pose((1.2, 0.5, 3.0)), step=0.5)
    assert result.intensity.dtype == np.uint8
    direction = result.exact_world - np.array([1.2, 0.5, 3.0])
    cos = np.abs(np.einsum("ij,ij->i", result.normals_world, direction)) / np.linalg.norm(direction, axis=1)
    assert result.intensity[cos > 0.7].mean() > 2 * result.intensity[cos < 0.5].mean()

    head_on = run_scan(box_target(), pose((0.0, 0.5, 3.0)), step=0.2)
    assert 203 <= head_on.intensity.max() <= 204  # 距離2.5 m・正面


def test_color_comes_from_the_texture():
    # FR1.5: 単色のテクスチャを貼った立方体では、その色になる。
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
    # FR1.8: 平面をスキャンし、ノイズあり・なしの距離の差の標準偏差が設定値の±20%以内。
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


def test_scanner_that_hits_nothing_raises():
    with pytest.raises(RuntimeError, match="1つも当たりませんでした"):
        run_scan(box_target(), pose((0.0, 5.0, 0.0)), step=90.0)
