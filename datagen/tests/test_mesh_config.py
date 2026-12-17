"""モデルの拡大(mesh.py)と設定の検証(config.py)のテスト。"""

from pathlib import Path

import numpy as np
import open3d as o3d
import pytest
from helpers import solid_texture

from pcgen.config import FINALE_TEXTS, ConfigError, load_config, parse_config
from pcgen.mesh import MeshError, fit_to_scale, load_target

GOOD = {
    "seed": 1,
    "object": {"mesh": "m.obj", "texture": "t.png", "length_m": 1.5},
    "scan": {"angular_step_deg": 0.5, "noise_sigma_m": 0.002},
    "marker": [
        {
            "name": "red",
            "shape": "circle",
            "center": [0.1, 1.2, -0.3],
            "radius_m": 0.04,
            "direction_deg": 180.0,
            "depth_m": 0.12,
            "color": [230, 25, 75],
            "visible_in": ["Red", "Green"],
        }
    ],
    "stage": [
        {
            "base": "Red",
            "moving": "Green",
            "reveal": [],
            "threshold_mm": 20.0,
            "hint": "同じ色の印を選ぶ",
            "cleared": "ステージ1クリア。",
        },
    ],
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
    # FR1.2(名前)、FR1.3(色)、FR1.5(揺らし幅の既定は刻みの半分)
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
    # FR8(印を省く)、FR1.5(揺らし幅)、FR2.1(基準の物)、FR2.2(外す物)、R-08(テクスチャを省く)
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
    assert config.markers == ()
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
        ({"object.length_m": "1.5"}, "object.length_m"),
        ({"seed": 1.5}, "seed"),
        ({"object.mesh": ""}, "object.mesh"),
        ({"scan.jitter_deg": -0.01}, "scan.jitter_deg"),  # 負
        ({"scan.jitter_deg": 0.51}, "scan.jitter_deg"),  # 刻み(0.5)より大きい
        ({"scan.jitter_deg": "0.1"}, "scan.jitter_deg"),
        ({"object.exclude": "deer"}, "object.exclude"),  # 配列でない
        ({"object.exclude": ["deer", 3]}, "object.exclude"),  # 文字列でない要素
        ({"object.exclude": [""]}, "object.exclude"),  # 空の名前
        ({"object.anchor": 3}, "object.anchor"),
        ({"object.anchor": "deer", "object.exclude": ["deer"]}, "object.exclude"),  # 基準を外す物に入れた
        ({"object.texture": ""}, "object.texture"),
        ({"marker": 3}, "marker"),
    ],
)
def test_invalid_config_names_the_offending_field(tmp_path, changes, field):
    with pytest.raises(ConfigError, match=field.replace(".", r"\.")):
        parse_config(modified(**changes), tmp_path)


@pytest.mark.parametrize("yaw", ["25", True, float("nan")])
def test_scanner_yaw_that_is_not_a_finite_number_is_rejected(tmp_path, yaw):
    # FR1.4、NFR8: 向きが数値でないときは、どのスキャナの yaw_deg かを示して止まる。
    with pytest.raises(ConfigError, match=r"scanner\[1\]\.yaw_deg"):
        parse_config(with_scanner(1, yaw_deg=yaw), tmp_path)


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
    for name in ("a" * 16, "x", "Blue_2-b"):
        data = with_scanner(0, name=name)
        data["marker"][0]["visible_in"] = [name]  # 印と段は、スキャンの名前で指す
        data["stage"][0]["base"] = name
        assert parse_config(data, tmp_path).scanners[0].name == name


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


# ---- 印と段の設定(FR1、FR15) ----


def with_item(table, index=0, **fields):
    """GOOD の [[marker]] / [[stage]] の index 番目の項目を変えた設定。値が None の項目は取り除く。"""
    data = modified()
    for key, value in fields.items():
        if value is None:
            del data[table][index][key]
        else:
            data[table][index][key] = value
    return data


def test_markers_stages_and_viewer_values_are_parsed_with_defaults(tmp_path):
    # FR1、FR1.1、FR15、FR15.1、FR15.2: 本物かダミーかの既定は本物。大きさの倍率と最低点数は既定がある。
    config = parse_config(GOOD, tmp_path)
    (marker,) = config.markers
    assert (marker.name, marker.shape, marker.center) == ("red", "circle", (0.1, 1.2, -0.3))
    assert (marker.size_m, marker.direction_deg, marker.depth_m) == (0.08, 180.0, 0.12)
    # 配列の色は、設定のすべてのスキャンで同じ色になる(1つの印が複数のスキャンで同じ色なのは、色の重なりにならない)。
    assert marker.colors == {"Red": (230, 25, 75), "Green": (230, 25, 75)}
    assert marker.intensity is None and marker.center_point is True
    assert marker.visible_in == ("Red", "Green") and marker.dummy is False
    (stage,) = config.stages
    assert (stage.base, stage.moving, stage.reveal, stage.threshold_mm) == ("Red", "Green", (), 20.0)
    assert (stage.hint, stage.cleared) == ("同じ色の印を選ぶ", "ステージ1クリア。")
    assert stage.intensity_switch is False  # 書かなければ、反射強度の切り替えは出さない
    assert (stage.title, stage.notice) == ("", "")  # 書かなければ、始まりに見出しも知らせの文も出さない
    assert config.center_point_scale == 2.0 and config.marker_min_points == 12
    assert config.scan_gap_m == 0.5
    assert (config.grid_size_m, config.grid_step_m, config.grid_color) == (6.0, 0.5, (48, 54, 61))
    assert (config.pick_band_m, config.pick_px_mouse, config.pick_px_pen, config.pick_px_touch) == (0.05, 6, 8, 14)
    viewer = {"center_point_scale": 3.0, "scan_gap_m": 1.5}
    viewer |= {"pick_band_m": 0.02, "pick_px_mouse": 3, "pick_px_pen": 5, "pick_px_touch": 20}
    viewer |= {"grid_size_m": 4, "grid_step_m": 0.25, "grid_color": [10, 20, 30]}
    data = modified(viewer=viewer, marker_min_points=5)
    data["marker"][0]["dummy"] = True
    config = parse_config(data, tmp_path)
    assert config.center_point_scale == 3.0 and config.marker_min_points == 5 and config.markers[0].dummy
    assert config.scan_gap_m == 1.5
    assert (config.grid_size_m, config.grid_step_m, config.grid_color) == (4.0, 0.25, (10, 20, 30))
    assert (config.pick_band_m, config.pick_px_mouse, config.pick_px_pen, config.pick_px_touch) == (0.02, 3, 5, 20)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("shape", "hexagon"),  # 知らない形
        ("shape", ["heart"]),  # 1つの形が文字列でない
        ("center", [1, 2]),
        ("center", [1, 2, "3"]),
        ("radius_m", 0),
        ("direction_deg", "180"),
        ("depth_m", -0.1),
        ("color", [256, 0, 0]),
        ("dummy", "yes"),
        ("visible_in", ["Red", "Nowhere"]),  # 知らないスキャン名
        ("visible_in", []),
        ("visible_in", ["Red", "Red"]),  # 同じスキャンが2回
    ],
)
def test_invalid_marker_item_names_the_marker_and_the_field(tmp_path, field, value):
    with pytest.raises(ConfigError, match=rf"marker\[0\]\.{field}"):
        parse_config(with_item("marker", **{field: value}), tmp_path)


@pytest.mark.parametrize(
    "field", ["name", "shape", "center", "radius_m", "direction_deg", "depth_m", "color", "visible_in"]
)
def test_missing_marker_item_is_rejected_with_its_name(tmp_path, field):
    with pytest.raises(ConfigError, match=rf"marker\[0\]\.{field}.*必須"):
        parse_config(with_item("marker", **{field: None}), tmp_path)


@pytest.mark.parametrize(
    ("color", "message"),
    [
        (
            {"Red": [230, 25, 75], "Green": [1, 2, 3]},
            r"marker\[1\]\.color\.Red: marker\[0\]\.color\.Red",
        ),  # 同じスキャンで同じ色
        (
            {"Red": [60, 180, 75], "Green": [1, 2, 3]},
            r"marker\[1\]\.color\.Red: marker\[0\]\.color\.Green",
        ),  # 別のスキャンの色と同じ
        ({"Red": [235, 110, 110], "Green": [1, 2, 3]}, r"marker\[1\]\.color\.Red: scanner\[0\]\.color\(Red\)"),
    ],
)
def test_marker_color_that_clashes_with_another_marker_or_a_scanner_color_is_rejected(tmp_path, color, message):
    # FR2.2: 印の色が重なると、色だけでは印を見分けられない。どのスキャンの色どうしが重なったかを示して止まる。
    data = with_item("marker", color={"Red": [230, 25, 75], "Green": [60, 180, 75]})
    data["marker"].append({**data["marker"][0], "name": "second", "color": color})
    with pytest.raises(ConfigError, match=message):
        parse_config(data, tmp_path)


def test_a_shape_other_than_the_circle_is_sized_by_size_m_and_the_circle_by_radius_m(tmp_path):
    # FR1、FR1.1: 丸は radius_m(大きさは直径で持つ)、ほかの形は差し渡し size_m。
    assert parse_config(GOOD, tmp_path).markers[0].size_m == 0.08  # radius_m = 0.04 の2倍
    marker = parse_config(with_item("marker", shape="heart", radius_m=None, size_m=0.2), tmp_path).markers[0]
    assert (marker.shape, marker.size_m) == ("heart", 0.2)


@pytest.mark.parametrize(("size", "message"), [(None, "必須"), (0, "0より大きい"), (-0.1, "0より大きい")])
def test_shape_other_than_the_circle_needs_a_positive_size_m(tmp_path, size, message):
    with pytest.raises(ConfigError, match=rf"marker\[0\]\.size_m.*{message}"):
        parse_config(
            with_item("marker", shape="heart", radius_m=None, **({} if size is None else {"size_m": size})), tmp_path
        )


def test_a_table_gives_each_scan_its_shape_and_a_scan_outside_it_gets_that_of_the_first_in_visible_in(tmp_path):
    # FR1.3: 表は、スキャン名ごとの形。表にないスキャン(写り方の確かめで、印を塗って数える)は、visible_in の最初のスキャンの形。
    # 表を書く順、名前順を、visible_in の順と逆にしてある(「表の最初」や「名前順の最初」を既定の形にする取り違えを見分ける)。
    shapes = {"Green": "heart", "Red": "spade"}
    data = with_item("marker", shape=shapes, radius_m=None, size_m=0.2, visible_in=["Red", "Green"])
    marker = parse_config(data, tmp_path).markers[0]
    assert (marker.shape_in("Red"), marker.shape_in("Green")) == ("spade", "heart")
    assert marker.shape == "spade"
    data = with_item("marker", shape=shapes, radius_m=None, size_m=0.2, visible_in=["Red"])
    assert parse_config(data, tmp_path).markers[0].shape_in("Blue") == "spade"
    data = with_item("marker", shape=shapes, radius_m=None, size_m=0.2, visible_in=["Green"])
    assert parse_config(data, tmp_path).markers[0].shape_in("Blue") == "heart"


@pytest.mark.parametrize(
    ("shape", "message"),
    [
        ({"Red": "spade", "Green": "hexagon"}, r"hexagon"),  # 知らない形
        ({"Red": "spade", "Green": "heart", "Blue": "club"}, r"Blue"),  # 設定にないスキャン名
        ({"Red": "spade"}, r"Green"),  # visible_in のスキャンの形がない
        ({"Red": "spade", "Green": ["heart"]}, r"Green"),  # 形が文字列でない
    ],
)
def test_invalid_shape_table_names_the_marker_and_the_field(tmp_path, shape, message):
    # FR1.3: どの印のどの項目かを示して止まる。
    with pytest.raises(ConfigError, match=rf"marker\[0\]\.shape.*{message}"):
        parse_config(with_item("marker", shape=shape, radius_m=None, size_m=0.2), tmp_path)


def test_a_shape_table_is_sized_by_radius_m_only_when_every_shape_is_the_circle(tmp_path):
    # FR1.2、FR1.3: どの形も丸なら radius_m、1つでも丸以外があれば size_m で大きさを書く。
    discs = with_item("marker", shape={"Red": "circle", "Green": "circle"})
    assert parse_config(discs, tmp_path).markers[0].size_m == 0.08
    with pytest.raises(ConfigError, match=r"marker\[0\]\.size_m.*必須"):
        parse_config(with_item("marker", shape={"Red": "circle", "Green": "heart"}), tmp_path)
    with pytest.raises(ConfigError, match=r"marker\[0\]\.radius_m.*必須"):
        parse_config(with_item("marker", shape={"Red": "circle", "Green": "circle"}, radius_m=None), tmp_path)
    mixed = with_item("marker", shape={"Red": "circle", "Green": "heart"}, radius_m=None, size_m=0.2)
    assert parse_config(mixed, tmp_path).markers[0].size_m == 0.2


def test_a_color_table_gives_each_scan_its_own_color(tmp_path):
    # FR2、FR2.1: 表の色は、スキャン名ごと。(配列の色は、すべてのスキャンで同じ色になる。上の既定の値のテスト)
    table = {"Red": [230, 25, 75], "Green": [60, 180, 75]}
    assert parse_config(with_item("marker", color=table), tmp_path).markers[0].colors == {
        "Red": (230, 25, 75),
        "Green": (60, 180, 75),
    }


@pytest.mark.parametrize(
    ("color", "message"),
    [
        ({"Red": [230, 25, 75]}, r"color.*Green"),  # visible_in のスキャンの色がない
        ({"Red": [230, 25, 75], "Green": [1, 2, 3], "Blue": [4, 5, 6]}, r"color.*Blue"),  # 知らないスキャン
        ({"Red": [230, 25, 75], "Green": [1, 2, 256]}, r"color\.Green"),  # 色の値が不正
    ],
)
def test_color_table_must_cover_visible_in_and_name_known_scans(tmp_path, color, message):
    with pytest.raises(ConfigError, match=rf"marker\[0\]\.{message}"):
        parse_config(with_item("marker", color=color), tmp_path)


def test_color_table_may_leave_out_a_scan_that_the_marker_does_not_show_in(tmp_path):
    marker = parse_config(with_item("marker", color={"Red": [230, 25, 75]}, visible_in=["Red"]), tmp_path).markers[0]
    assert marker.colors == {"Red": (230, 25, 75)}


def with_base_colors(data):
    """全スキャナにベース色がある設定(反射強度だけの印は、ベース色のままの点に反射強度だけを付ける)。"""
    data["scanner"][1]["color"] = [110, 215, 120]
    return data


@pytest.mark.parametrize("value", [1, 100, 203, 204, 250, 255])
def test_intensity_only_marker_has_an_intensity_and_no_color(tmp_path, value):
    # FR3、FR3.3: 反射強度だけの印は intensity(1〜255)を持ち、色は持たない。最も明るい色になる値(204)以上は光る印、
    # それ未満は、ほかの部分より弱い印(依頼者の希望、2026-12-14)。
    marker = parse_config(with_base_colors(with_item("marker", color=None, intensity=value)), tmp_path).markers[0]
    assert marker.intensity == value and marker.colors == {}


def test_nose_intensity_below_bright_intensity_min_is_rejected(tmp_path):
    # FR3.3: 鼻の値は、境の値(省くと204)以上。境目:203は止まり、204は通る。境の値を変えると、それに従う。
    with pytest.raises(ConfigError, match=r"nose\.intensity.*204"):
        parse_config(with_nose(intensity=203), tmp_path)
    assert parse_config(with_nose(intensity=204), tmp_path).nose.intensity == 204
    assert parse_config(with_nose(intensity=203) | {"bright_intensity_min": 180}, tmp_path).nose.intensity == 203


def test_two_intensity_only_markers_with_the_same_value_are_rejected(tmp_path):
    # ビューアは、押した点と同じ値の印を選ぶ。反射強度だけの印どうしが同じ値だと、どちらを選んだか決まらない。
    # 隣り合っていない印どうしでも止める(あいだに色の印がある)。
    data = with_base_colors(with_item("marker", color=None, intensity=120))
    first = data["marker"][0]
    colored = {k: v for k, v in first.items() if k != "intensity"} | {"name": "colored", "color": [10, 20, 30]}
    data["marker"] += [colored, first | {"name": "third"}]
    with pytest.raises(ConfigError, match=r"marker\[2\]\.intensity.*marker\[0\].*120"):
        parse_config(data, tmp_path)
    data["marker"][2]["intensity"] = 121
    assert [m.intensity for m in parse_config(data, tmp_path).markers] == [120, None, 121]


@pytest.mark.parametrize("value", [0, 256, 1.5, "200", True])
def test_intensity_outside_1_to_255_or_not_an_integer_is_rejected(tmp_path, value):
    with pytest.raises(ConfigError, match=r"marker\[0\]\.intensity"):
        parse_config(with_base_colors(with_item("marker", color=None, intensity=value)), tmp_path)


def test_intensity_and_color_together_are_rejected(tmp_path):
    with pytest.raises(ConfigError, match=r"marker\[0\]\.intensity.*color"):
        parse_config(with_item("marker", intensity=250), tmp_path)


def test_intensity_only_marker_needs_every_scanner_to_have_a_base_color(tmp_path):
    # 中心の点は、そのスキャンのベース色のまま描くので、ベース色のないスキャナがあると決められない。
    with pytest.raises(ConfigError, match=r"marker\[0\]\.intensity.*Green"):
        parse_config(with_item("marker", color=None, intensity=250), tmp_path)


def test_center_point_may_be_turned_off_and_must_be_a_boolean(tmp_path):
    # FR4: 中心の点を出さない印(星)は center_point = false(省くと true。既定の値のテスト)。
    assert parse_config(with_item("marker", center_point=False), tmp_path).markers[0].center_point is False
    with pytest.raises(ConfigError, match=r"marker\[0\]\.center_point"):
        parse_config(with_item("marker", center_point="no"), tmp_path)


def test_intensity_only_marker_is_not_subject_to_the_color_rule(tmp_path):
    # 色を持たないので、色の重なりの対象外。普通の印と並べられる。
    data = with_base_colors(modified())
    first = data["marker"][0]
    data["marker"].append({k: v for k, v in first.items() if k != "color"} | {"name": "second", "intensity": 250})
    assert [m.name for m in parse_config(data, tmp_path).markers] == ["red", "second"]


def test_duplicate_marker_names_and_old_marker_table_are_rejected(tmp_path):
    # FR1.2: 名前の重なりは番号つきで。FR1.4: 古い [marker] は、[[marker]] への書き直しを案内する。
    data = modified()
    data["marker"].append(dict(data["marker"][0]))
    with pytest.raises(ConfigError, match=r"marker\[1\]\.name.*重なって"):
        parse_config(data, tmp_path)
    with pytest.raises(ConfigError, match=r"\[\[marker\]\]"):
        parse_config(modified(marker={"radius_m": 0.03}), tmp_path)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("base", "Nowhere"),  # 知らないスキャン名(FR15.3)
        ("moving", "Red"),  # base と同じ
        ("reveal", ["Red"]),  # base と同じ
        ("reveal", ["Green"]),  # moving と同じ
        ("reveal", ["Nowhere"]),
        ("threshold_mm", 0),
        ("cleared", 3),  # 済んだときの文(FR14.2)も文字列
        ("cleared", None),
        ("intensity_switch", "yes"),  # 反射強度の切り替えを出すかは、真偽値
        ("intensity_switch", 1),
        ("title", 3),  # 始まりに画面に出す見出しと知らせの文も、文字列
        ("notice", ["知らせ"]),
        ("hint", 3),
        ("hint", None),
        ("hint", "{Blue}と{moving}を選ぶ"),  # 置き換えの名前は base と moving だけ。スキャン名を直接書くとここで止まる
        ("hint", "{reveal}が現れる"),
        (
            "hint",
            "{}を選ぶ",
        ),  # 空の {} や、{ base } のように空白の入った名前も断る(ビューアが入れ替えるのは {base}、{moving} だけ)
        ("hint", "{ base }を選ぶ"),
        ("base", None),
    ],
)
def test_invalid_stage_item_names_the_stage_and_the_field(tmp_path, field, value):
    with pytest.raises(ConfigError, match=rf"stage\[0\]\.{field}"):
        parse_config(with_item("stage", **{field: value}), tmp_path)


def test_stage_intensity_switch_true_is_kept(tmp_path):
    # 依頼者の直し(2026-12-11):反射強度の切り替えは、設定で true にしたステージから出す。
    (stage,) = parse_config(with_item("stage", intensity_switch=True), tmp_path).stages
    assert stage.intensity_switch is True


def test_stage_title_and_notice_are_kept(tmp_path):
    # 依頼者の希望(2026-12-12):ステージの始まりに、見出しと説明(と知らせの文)を画面に出す。
    (stage,) = parse_config(with_item("stage", title="ステージ1", notice="知らせ"), tmp_path).stages
    assert (stage.title, stage.notice) == ("ステージ1", "知らせ")


def test_stage_hint_may_use_base_and_moving_and_is_kept_as_written(tmp_path):
    # FR7.1: スキャン名は、ビューアが段の設定から入れる({base}、{moving})。設定の文は、置き換える前のまま持つ。
    config = parse_config(with_item("stage", hint="{base}と{moving}の{base}"), tmp_path)
    assert config.stages[0].hint == "{base}と{moving}の{base}"


def test_config_needs_at_least_one_stage_and_positive_viewer_values(tmp_path):
    data = modified()
    del data["stage"]
    with pytest.raises(ConfigError, match=r"stage"):
        parse_config(data, tmp_path)
    with pytest.raises(ConfigError, match=r"viewer\.center_point_scale"):
        parse_config(modified(viewer={"center_point_scale": 0}), tmp_path)
    keys = ("scan_gap_m", "grid_size_m", "grid_step_m", "pick_band_m")
    keys += ("pick_px_mouse", "pick_px_pen", "pick_px_touch")
    for key in keys:
        for value in (0, -0.05):
            with pytest.raises(ConfigError, match=rf"viewer\.{key}"):
                parse_config(modified(viewer={key: value}), tmp_path)
    with pytest.raises(ConfigError, match=r"viewer: テーブル"):  # テーブルでない
        parse_config(modified(viewer=3), tmp_path)
    with pytest.raises(ConfigError, match=r"marker_min_points"):
        parse_config(modified(marker_min_points=0), tmp_path)


def test_grid_step_may_not_exceed_the_grid_size_and_the_grid_color_is_three_bytes(tmp_path):
    with pytest.raises(ConfigError, match=r"viewer\.grid_step_m"):
        parse_config(modified(viewer={"grid_size_m": 1.0, "grid_step_m": 1.5}), tmp_path)
    parse_config(modified(viewer={"grid_size_m": 1.0, "grid_step_m": 1.0}), tmp_path)  # 等しいのはよい
    for color in ([256, 0, 0], [-1, 0, 0], [1, 2], "gray", [0.5, 0, 0]):
        with pytest.raises(ConfigError, match=r"viewer\.grid_color"):
            parse_config(modified(viewer={"grid_color": color}), tmp_path)


# ---- 物の名前の読み込みと、基準の物の中心(FR2.1、FR2.2) ----

HOLIDAY_OBJ = Path(__file__).resolve().parents[1] / "assets" / "holiday" / "tree_with_reindeer.obj"
# ツリーは高さ1、トナカイは高さ0(基準の物の底面と、モデル全体の底面が違う)。
TWO_OBJECTS = "o tree\nv 0 1 0\nv 2 1 0\nv 0 1 2\nf 1 2 3\no deer\nv 4 0 0\nv 6 0 0\nv 4 0 2\nf 4 5 6\n"


def write_obj(tmp_path, text, name="m.obj"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def object_vertices(target, name):
    """物 name の三角形が使う頂点(実寸に拡大したあと)。"""
    (object_id,) = target.object_ids([name])
    triangles = np.asarray(target.mesh.triangles)[target.triangle_objects == object_id]
    return np.asarray(target.mesh.vertices)[np.unique(triangles)]


def test_real_model_splits_into_tree_and_reindeer_triangles():
    # FR2.2: 物の名前は2つ。三角形はツリー762、トナカイ870。
    target = load_target(HOLIDAY_OBJ, None, 2.29, anchor="tree-decorated-snow", exclude=["reindeer"])
    assert target.object_names == ("tree-decorated-snow", "reindeer")
    assert np.bincount(target.triangle_objects).tolist() == [762, 870]
    assert len(target.triangle_objects) == len(target.mesh.triangles)
    assert target.texture is None  # テクスチャを省いても読める


def test_real_model_tree_is_centered_on_the_origin_and_floor_is_zero():
    # R-03: 水平はツリーの外形の中心(1 mm以内)、高さはモデル全体の底面が0。
    target = load_target(HOLIDAY_OBJ, None, 2.29, anchor="tree-decorated-snow")
    tree = object_vertices(target, "tree-decorated-snow")
    center = (tree.min(axis=0) + tree.max(axis=0)) / 2
    assert abs(center[0]) < 0.001 and abs(center[2]) < 0.001
    all_vertices = np.asarray(target.mesh.vertices)
    assert all_vertices[:, 1].min() == pytest.approx(0.0, abs=1e-9)
    assert np.ptp(all_vertices, axis=0).max() == pytest.approx(2.29, abs=0.001)
    # トナカイはツリーの横(ツリーの軸から1 m以上離れた所)にあり、モデル全体の中心ではなくツリーが原点
    deer = object_vertices(target, "reindeer")
    assert deer[:, 2].mean() > 1.0


def test_open3d_keeps_the_triangle_order_of_the_obj_faces():
    # 物の番号は OBJ の面の並びで付けるので、Open3D が三角形を同じ順に読むことを本物のモデルで確かめる。
    mesh = o3d.io.read_triangle_mesh(str(HOLIDAY_OBJ))
    read = np.asarray(mesh.vertices)[np.asarray(mesh.triangles)]
    positions, faces = [], []
    for line in HOLIDAY_OBJ.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            positions.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("f "):
            ids = [int(token.split("/")[0]) - 1 for token in line.split()[1:]]
            faces.extend([ids[0], ids[k], ids[k + 1]] for k in range(1, len(ids) - 1))
    expected = np.asarray(positions)[np.asarray(faces)]
    assert np.abs(read - expected).max() < 1e-5


def test_anchor_sets_the_horizontal_origin_but_floor_uses_the_whole_model(tmp_path):
    # R-03: いちばん長い辺は6なので、3.0 にすると倍率0.5。
    obj = write_obj(tmp_path, TWO_OBJECTS)
    anchored = load_target(obj, None, 3.0, anchor="tree")
    tree = object_vertices(anchored, "tree")
    assert tree[:, 0].min() == pytest.approx(-0.5) and tree[:, 0].max() == pytest.approx(0.5)
    assert tree[:, 2].min() == pytest.approx(-0.5) and tree[:, 2].max() == pytest.approx(0.5)
    assert np.asarray(anchored.mesh.vertices)[:, 1].min() == pytest.approx(0.0)  # 底面はモデル全体
    assert tree[:, 1].min() == pytest.approx(1.0 * 0.5)  # ツリーの底面は、ツリーではなく全体に合わせた高さ
    # 基準を決めないと、これまでどおりモデル全体の中心が原点
    whole = load_target(obj, None, 3.0)
    vertices = np.asarray(whole.mesh.vertices)
    assert vertices[:, 0].min() == pytest.approx(-1.5) and vertices[:, 0].max() == pytest.approx(1.5)


def test_model_without_object_lines_is_one_unnamed_object(tmp_path):
    obj = write_obj(tmp_path, "v 0 0 0\nv 2 0 0\nv 0 1 0\nv 1 1 1\nf 1 2 3\nf 2 3 4\n")
    target = load_target(obj, None, 2.0)
    assert target.object_names == ("",)
    assert target.triangle_objects.tolist() == [0, 0]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"anchor": "forest"}, r"object\.anchor.*'forest'"),  # モデルにない名前
        ({"exclude": ["forest"]}, r"object\.exclude.*'forest'"),
        ({"exclude": ["tree", "deer"]}, r"object\.exclude.*すべて"),  # 全部を外す
        ({"anchor": "empty"}, r"object\.anchor: 物 'empty' に三角形がありません"),
    ],
)
def test_names_that_do_not_work_for_the_model_stop_with_the_offending_item(tmp_path, kwargs, message):
    obj = write_obj(tmp_path, TWO_OBJECTS + "o empty\n")
    with pytest.raises(MeshError, match=message):
        load_target(obj, None, 6.0, **kwargs)


@pytest.mark.parametrize(("face", "count"), [("f 1 2 3 4", 4), ("f 1 2", 2)])
def test_face_that_is_not_a_triangle_is_refused(tmp_path, face, count):
    # R-02: 三角形でない面(四角形、頂点2つ)があると、直し方を示して止まる。
    obj = write_obj(tmp_path, f"o a\nv 0 0 0\nv 1 0 0\nv 0 1 0\nv 1 1 0\nf 1 2 3\n{face}\n")
    with pytest.raises(MeshError, match=rf"三角形でない面があります\(頂点{count}つ\).*三角形に分けて書き出し直して"):
        load_target(obj, None, 1.0)


def test_obj_whose_face_count_differs_from_open3d_is_refused(tmp_path):
    # R-02: f の行から数えた三角形と Open3D が読んだ三角形の数が違うと止まる(f の後ろがタブの行は数えない)。
    obj = write_obj(tmp_path, "v 0 0 0\nv 1 0 0\nv 0 1 0\nf\t1 2 3\n")
    with pytest.raises(MeshError, match=r"三角形の数\(0\)が、読み込んだ三角形の数\(1\)と合いません"):
        load_target(obj, None, 1.0)


# ---- 鼻の設定([nose]) ----

NOSE = {
    "object": "reindeer",
    "texture": "colormap.png",
    "box_min": [-0.15, 0.5, 0.8],
    "box_max": [-0.03, 0.6, 0.92],
    "color_min": [170, 0, 0],
    "color_max": [255, 100, 100],
    "scans": ["Red", "Green"],
    "intensity": 255,
}


def with_nose(**fields):
    """鼻のある設定。鼻の物(reindeer)は、外す物(object.exclude)でもある。"""
    return modified(**{"object.exclude": ["reindeer"]}) | {"nose": NOSE | fields}


def test_nose_is_optional_and_its_items_are_parsed(tmp_path):
    # FR7、FR7.1: 鼻がなければ None。あれば、物の名前、箱、赤の範囲、残すスキャン、反射強度を持つ。
    assert parse_config(GOOD, tmp_path).nose is None
    nose = parse_config(with_nose(), tmp_path).nose
    assert (nose.object, nose.texture_path) == ("reindeer", tmp_path / "colormap.png")
    assert (nose.box_min, nose.box_max) == ((-0.15, 0.5, 0.8), (-0.03, 0.6, 0.92))
    assert (nose.color_min, nose.color_max) == ((170, 0, 0), (255, 100, 100))
    assert (nose.scans, nose.intensity) == (("Red", "Green"), 255)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("object", ""),
        ("object", "tree"),  # 外す物(object.exclude)にない物。鼻は、外す物の点から残す
        ("texture", 3),
        ("box_min", [0, 0]),
        ("box_max", [-0.03, 0.4, 0.92]),  # 箱の下の端より小さい
        ("color_min", [170, 0, 256]),
        ("color_max", [169, 100, 100]),  # 赤の下の端より小さい
        ("scans", []),
        ("intensity", 256),
    ],
)
def test_invalid_nose_item_names_the_field(tmp_path, field, value):
    with pytest.raises(ConfigError, match=rf"nose\.{field}"):
        parse_config(with_nose(**{field: value}), tmp_path)


def test_nose_must_be_a_table(tmp_path):
    with pytest.raises(ConfigError, match=r"nose.*テーブル"):
        parse_config(modified() | {"nose": 3}, tmp_path)


@pytest.mark.parametrize("field", list(NOSE))
def test_missing_nose_item_is_rejected_with_its_name(tmp_path, field):
    data = with_nose()
    del data["nose"][field]
    with pytest.raises(ConfigError, match=rf"nose\.{field}"):
        parse_config(data, tmp_path)


def test_nose_intensity_must_differ_from_the_intensity_of_an_intensity_only_marker(tmp_path):
    # FR3.3: 鼻と、反射強度でだけ見える印が同じ値だと、ビューアで見分けられない(鼻の値の点を♦と取り違える)。
    # 2つ目の印の値と同じでも止まる(1つ目だけを調べていない)。
    data = with_base_colors(with_nose(intensity=250))
    first = data["marker"][0]
    data["marker"].append(
        {k: v for k, v in first.items() if k != "color"} | {"name": "second", "intensity": 250, "visible_in": ["Red"]}
    )
    with pytest.raises(ConfigError, match=r"nose\.intensity.*marker\[1\]"):
        parse_config(data, tmp_path)
    data["nose"]["intensity"] = 255  # 違う値なら通る
    assert parse_config(data, tmp_path).nose.intensity == 255


@pytest.mark.parametrize("value", [0, 256, 1.5, True])
def test_bright_intensity_min_must_be_an_integer_from_1_to_255(tmp_path, value):
    # FR3.3: 反射強度の表示で最も明るくなる値(ビューアの INTENSITY_FULL_SCALE)。省くと204。
    with pytest.raises(ConfigError, match="bright_intensity_min"):
        parse_config(modified() | {"bright_intensity_min": value}, tmp_path)
    assert parse_config(GOOD, tmp_path).bright_intensity_min == 204
    assert parse_config(modified() | {"bright_intensity_min": 180}, tmp_path).bright_intensity_min == 180


# ---- ステージ4の答えと画面の文の設定([finale]) ----

FINALE = {
    "answers": ["トナカイ", "となかい", "reindeer"],
    "texture": "colormap.png",
    "title": "最後のステージ",
    "label": "答え",
    "button": "答える",
    "correct": "正解です。",
    "wrong": "ちがうようです。",
    "unavailable": "このページでは答えを判定できません(https で開いてください)。",
    "article": "解説を見る",
    "close": "閉じる",
    "badge": "クリア",
    "article_url": "https://example.com/article",
}


def with_finale(tmp_path, **fields):
    """[finale] のある設定(テクスチャのファイルも用意する)。値が None の項目は取り除く。"""
    (tmp_path / "colormap.png").write_bytes(b"png")
    finale = {k: v for k, v in (FINALE | fields).items() if v is not None}
    return modified() | {"finale": finale}


def test_finale_is_optional_and_its_items_are_parsed(tmp_path):
    # FR2、FR3、FR3.2: [finale] がなければ None(省けるのは設定を読む段階だけで、pcgen のコマンドは止める。R-01)。あれば、受け付ける表記(書いたまま)、テクスチャ(設定からの相対パス)、画面の文を持つ。
    assert parse_config(GOOD, tmp_path).finale is None
    finale = parse_config(with_finale(tmp_path), tmp_path).finale
    assert finale.answers == ("トナカイ", "となかい", "reindeer")
    assert finale.texture_path == tmp_path / "colormap.png"
    assert finale.texts == {k: FINALE[k] for k in FINALE_TEXTS}
    assert finale.article_url == "https://example.com/article"


@pytest.mark.parametrize("url", ["http://example.com/", "javascript:alert(1)", 3])
def test_article_url_must_be_an_https_url(tmp_path, url):
    # クリアのカードの「解説を見る」の行き先。公開するページから開くので、https の URL だけを受け付ける。
    with pytest.raises(ConfigError, match=r"finale\.article_url"):
        parse_config(with_finale(tmp_path, article_url=url), tmp_path)


def test_a_single_answer_is_accepted(tmp_path):
    # FR2.3の境目:表記が1つだけでもよい。
    assert parse_config(with_finale(tmp_path, answers=["ヒミツ"]), tmp_path).finale.answers == ("ヒミツ",)


@pytest.mark.parametrize(
    "answers",
    [
        [],  # 空の一覧
        "トナカイ",  # 一覧でない
        ["トナカイ", 3],  # 文字列でない要素
        ["トナカイ", chr(0x3000)],  # 正規化すると空(全角の空白は NFKC で半角の空白になり、除かれる)
        ["トナカイ", "ﾄﾅｶｲ"],  # 正規化すると同じ表記
    ],
)
def test_invalid_answers_name_the_field(tmp_path, answers):
    # FR2.3: 一覧が空、文字列でない、正規化すると空、正規化すると重なる、のどれかで、項目名を含む ConfigError になる。
    # 正規化そのものの細かな例は test_finale.py(共通の例)で確かめる。
    with pytest.raises(ConfigError, match=r"finale\.answers"):
        parse_config(with_finale(tmp_path, answers=answers), tmp_path)


def test_duplicate_answer_names_both_positions(tmp_path):
    with pytest.raises(ConfigError, match=r"answers\[1\].*answers\[0\]"):
        parse_config(with_finale(tmp_path, answers=["トナカイ", "ﾄﾅｶｲ"]), tmp_path)


@pytest.mark.parametrize("value", ["", "  ", 3])
def test_finale_text_that_is_empty_or_not_a_string_is_rejected(tmp_path, value):
    # FR3、FR3.2: 画面の文が空(空白だけも含む)や文字列でないとエラー。どの文も同じループで確かめるので、1つで代表する。
    with pytest.raises(ConfigError, match=r"finale\.label"):
        parse_config(with_finale(tmp_path, label=value), tmp_path)


@pytest.mark.parametrize(
    ("field", "text"),
    [
        ("wrong", "これは Reindeer ではない"),  # 「reindeer」(大文字小文字は区別しない)
        ("correct", "答えは ﾄﾅｶｲ です"),  # 受け付ける表記(正規化すると「トナカイ」)
        ("badge", "となかいカード"),  # 足した文も同じ
        ("title", "となかいのステージ"),
        ("article_url", "https://example.com/reindeer-points"),  # 解説の URL も manifest に入る
    ],
)
def test_finale_text_that_contains_an_answer_is_rejected_because_it_goes_into_the_public_manifest(
    tmp_path, field, text
):
    # NFR2: 画面の文は、公開する manifest にそのまま入る。答えの分かる言葉が入っていたら、項目名を示して止める。
    with pytest.raises(ConfigError, match=rf"finale\.{field}"):
        parse_config(with_finale(tmp_path, **{field: text}), tmp_path)


@pytest.mark.parametrize("field", ["answers", "texture", "title", "label", "badge", "article_url"])
def test_missing_finale_item_is_rejected_with_its_name(tmp_path, field):
    with pytest.raises(ConfigError, match=rf"finale\.{field}.*必須"):
        parse_config(with_finale(tmp_path, **{field: None}), tmp_path)


def test_finale_texture_must_be_a_nonempty_string_and_an_existing_file(tmp_path):
    # NFR1: テクスチャのパスは設定の値。ファイルがなければ、項目名とパスを示して止まる。
    with pytest.raises(ConfigError, match=r"finale\.texture"):
        parse_config(with_finale(tmp_path, texture=""), tmp_path)
    with pytest.raises(ConfigError, match=r"finale\.texture"):
        parse_config(with_finale(tmp_path, texture=3), tmp_path)
    with pytest.raises(ConfigError, match=r"finale\.texture.*none\.png"):
        parse_config(with_finale(tmp_path, texture="none.png"), tmp_path)
    with pytest.raises(ConfigError, match=r"finale\.texture"):  # フォルダはファイルではない
        parse_config(with_finale(tmp_path, texture="."), tmp_path)


def test_finale_must_be_a_table(tmp_path):
    with pytest.raises(ConfigError, match=r"finale.*テーブル"):
        parse_config(modified() | {"finale": 3}, tmp_path)
