"""モデルの拡大(mesh.py)と設定の検証(config.py)のテスト。"""

import numpy as np
import open3d as o3d
import pytest

from helpers import solid_texture
from pcgen.config import ConfigError, load_config, parse_config
from pcgen.mesh import MeshError, fit_to_scale, load_target

GOOD = {
    "seed": 1,
    "object": {"mesh": "m.obj", "texture": "t.png", "length_m": 1.5},
    "scan": {"angular_step_deg": 0.5, "noise_sigma_m": 0.002},
    "marker": {"radius_m": 0.03},
    "scanner": [
        {"name": "Red", "azimuth_deg": 0, "distance_m": 2.5, "height_m": 1.0, "color": [235, 110, 110]},
        {"name": "Green", "azimuth_deg": 90, "distance_m": 2.5, "height_m": 1.0, "yaw_deg": 10},
    ],
}


def modified(**changes):
    """GOOD の一部の項目だけを変えた設定(入れ子は "scan.angular_step_deg" のように書く)。"""
    import copy

    data = copy.deepcopy(GOOD)
    for key, value in changes.items():
        target = data
        *parents, leaf = key.split(".")
        for p in parents:
            target = target[p]
        target[leaf] = value
    return data


def test_longest_edge_matches_configured_length_within_1mm(tmp_path):
    # FR1.7
    mesh = o3d.geometry.TriangleMesh.create_box(2.0, 1.0, 0.5)
    mesh.translate((5.0, -3.0, 7.0))
    fit_to_scale(mesh, 1.5)
    vertices = np.asarray(mesh.vertices)
    extent = vertices.max(axis=0) - vertices.min(axis=0)
    assert abs(extent.max() - 1.5) < 0.001
    assert vertices[:, 1].min() == pytest.approx(0.0, abs=1e-9)  # 底面は高さ0
    assert (vertices[:, 0].max() + vertices[:, 0].min()) == pytest.approx(0.0, abs=1e-9)  # 水平の中心が原点
    assert (vertices[:, 2].max() + vertices[:, 2].min()) == pytest.approx(0.0, abs=1e-9)


def test_load_target_reads_obj_and_texture_and_scales(tmp_path):
    from PIL import Image

    obj = tmp_path / "tri.obj"
    obj.write_text("v 0 0 0\nv 2 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nf 1/1 2/2 3/3\n")
    Image.fromarray(solid_texture((1, 2, 3))).save(tmp_path / "tex.png")
    target = load_target(obj, tmp_path / "tex.png", 1.5)
    extent = np.ptp(np.asarray(target.mesh.vertices), axis=0)
    assert extent.max() == pytest.approx(1.5, abs=1e-6)
    assert target.texture.shape == (4, 4, 3)


def test_load_target_reports_missing_and_unusable_files(tmp_path):
    with pytest.raises(MeshError, match="見つかりません"):
        load_target(tmp_path / "none.obj", tmp_path / "none.png", 1.5)
    obj = tmp_path / "no_uv.obj"
    obj.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    (tmp_path / "tex.png").write_bytes(b"not a png")
    with pytest.raises(MeshError, match="UV"):
        load_target(obj, tmp_path / "tex.png", 1.5)


def with_scanner(index, **fields):
    """GOOD のスキャナ index の項目を変えた設定。値が None の項目は取り除く。"""
    data = modified()
    for key, value in fields.items():
        if value is None:
            del data["scanner"][index][key]
        else:
            data["scanner"][index][key] = value
    return data


def test_valid_config_is_parsed_with_names_colors_and_defaults(tmp_path):
    # FR1.2、FR1.3(名前と色)、FR8(揺らし幅の既定は刻みの半分)
    config = parse_config(GOOD, tmp_path)
    assert [s.name for s in config.scanners] == ["Red", "Green"]
    assert config.scanners[0].color == (235, 110, 110)
    assert config.scanners[1].color is None
    assert config.scanners[0].yaw_deg is None
    assert config.scanners[1].yaw_deg == 10
    assert config.mesh_path == tmp_path / "m.obj"
    assert config.texture_path == tmp_path / "t.png"
    assert config.angular_step_deg == 0.5
    assert config.jitter_deg == 0.25  # 刻み0.5の半分
    assert config.anchor is None and config.exclude == ()


def test_optional_items_are_read_and_can_be_left_out(tmp_path):
    # FR1.6(印を省く)、FR2.1、FR2.2、R-08(テクスチャを省く)
    data = modified(
        **{
            "object.anchor": "tree",
            "object.exclude": ["deer"],
            "scan.jitter_deg": 0.1,
        }
    )
    del data["marker"]
    del data["object"]["texture"]
    data["scanner"][1]["color"] = [1, 2, 3]
    config = parse_config(data, tmp_path)
    assert config.marker_radius_m is None
    assert config.texture_path is None
    assert config.anchor == "tree" and config.exclude == ("deer",)
    assert config.jitter_deg == 0.1
    assert parse_config(modified(**{"scan.jitter_deg": 0}), tmp_path).jitter_deg == 0  # 境目:0は許す
    assert parse_config(modified(**{"scan.jitter_deg": 0.5}), tmp_path).jitter_deg == 0.5  # 境目:刻みちょうどは許す


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"scanner": [GOOD["scanner"][0]]}, "scanner"),  # スキャン数1
        ({"scan.angular_step_deg": -0.1}, "scan.angular_step_deg"),
        ({"scan.angular_step_deg": 0}, "scan.angular_step_deg"),
        ({"scan.noise_sigma_m": -1}, "scan.noise_sigma_m"),
        ({"marker.radius_m": 0}, "marker.radius_m"),
        ({"object.length_m": "1.5"}, "object.length_m"),
        ({"seed": 1.5}, "seed"),
        ({"object.mesh": ""}, "object.mesh"),
        ({"scan.jitter_deg": -0.01}, "scan.jitter_deg"),  # 負
        ({"scan.jitter_deg": 0.51}, "scan.jitter_deg"),  # 刻み(0.5)より大きい
        ({"scan.jitter_deg": "0.1"}, "scan.jitter_deg"),
        ({"object.exclude": "deer"}, "object.exclude"),  # 配列でない
        ({"object.anchor": 3}, "object.anchor"),
        ({"object.anchor": "deer", "object.exclude": ["deer"]}, "object.exclude"),  # 基準を外す物に入れた
        ({"object.texture": ""}, "object.texture"),
        ({"marker": 3}, "marker"),
    ],
)
def test_invalid_config_names_the_offending_field(tmp_path, changes, field):
    with pytest.raises(ConfigError, match=field.replace(".", r"\.")):
        parse_config(modified(**changes), tmp_path)


def test_scanner_with_nonpositive_distance_is_rejected(tmp_path):
    bad = modified()
    bad["scanner"][1]["distance_m"] = -2.5
    with pytest.raises(ConfigError, match=r"scanner\[1\]\.distance_m"):
        parse_config(bad, tmp_path)


@pytest.mark.parametrize(
    "name",
    ["", "has space", "日本語", "a" * 17, "Red!", 5],
)
def test_scanner_name_outside_the_rule_is_rejected(tmp_path, name):
    # FR1.2: 英数字と _、- の1〜16文字
    with pytest.raises(ConfigError, match=r"scanner\[0\]\.name"):
        parse_config(with_scanner(0, name=name), tmp_path)


def test_scanner_name_at_the_limits_is_accepted(tmp_path):
    config = parse_config(with_scanner(0, name="a" * 16), tmp_path)
    assert config.scanners[0].name == "a" * 16
    assert parse_config(with_scanner(0, name="x"), tmp_path).scanners[0].name == "x"
    assert parse_config(with_scanner(0, name="Blue_2-b"), tmp_path).scanners[0].name == "Blue_2-b"


def test_missing_and_duplicate_scanner_names_are_rejected(tmp_path):
    with pytest.raises(ConfigError, match=r"scanner\[0\]\.name.*必須"):
        parse_config(with_scanner(0, name=None), tmp_path)
    with pytest.raises(ConfigError, match=r"scanner\[1\]\.name.*重なって"):
        parse_config(with_scanner(1, name="Red"), tmp_path)
    with pytest.raises(ConfigError, match=r"scanner\[1\]\.name.*重なって"):
        parse_config(with_scanner(1, name="red"), tmp_path)  # 大文字小文字だけの違いも重なり


@pytest.mark.parametrize(
    "color",
    [[256, 0, 0], [-1, 0, 0], [1.5, 0, 0], [1, 2], [1, 2, 3, 4], "red", [True, 0, 0], 5],
)
def test_invalid_scanner_color_is_rejected(tmp_path, color):
    # FR1.3: 0〜255の整数3つ
    with pytest.raises(ConfigError, match=r"scanner\[0\]\.color"):
        parse_config(with_scanner(0, color=color), tmp_path)


def test_color_boundaries_are_accepted(tmp_path):
    config = parse_config(with_scanner(0, color=[0, 128, 255]), tmp_path)
    assert config.scanners[0].color == (0, 128, 255)


def test_scanner_without_color_needs_a_texture(tmp_path):
    # R-08: テクスチャがないのに、色のないスキャナがあれば止まる(どのスキャナかを示す)
    data = modified()
    del data["object"]["texture"]
    with pytest.raises(ConfigError, match=r"scanner\[1\]\.color"):
        parse_config(data, tmp_path)


def test_load_config_reports_missing_and_broken_files(tmp_path):
    with pytest.raises(ConfigError, match="読めません"):
        load_config(tmp_path / "none.toml")
    broken = tmp_path / "broken.toml"
    broken.write_text("seed = [")
    with pytest.raises(ConfigError, match="書式"):
        load_config(broken)
