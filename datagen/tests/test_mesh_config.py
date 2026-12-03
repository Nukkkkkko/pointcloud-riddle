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
        {"azimuth_deg": 0, "distance_m": 2.5, "height_m": 1.0},
        {"azimuth_deg": 90, "distance_m": 2.5, "height_m": 1.0, "yaw_deg": 10},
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


def test_valid_config_is_parsed_with_scanner_names_in_order(tmp_path):
    config = parse_config(GOOD, tmp_path)
    assert [s.name for s in config.scanners] == ["A", "B"]
    assert config.scanners[0].yaw_deg is None
    assert config.scanners[1].yaw_deg == 10
    assert config.mesh_path == tmp_path / "m.obj"
    assert config.angular_step_deg == 0.5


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


def test_load_config_reports_missing_and_broken_files(tmp_path):
    with pytest.raises(ConfigError, match="読めません"):
        load_config(tmp_path / "none.toml")
    broken = tmp_path / "broken.toml"
    broken.write_text("seed = [")
    with pytest.raises(ConfigError, match="書式"):
        load_config(broken)
