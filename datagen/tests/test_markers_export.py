"""既定の設定での通しの確認(コマンド cli.py)、バイナリと一覧の書き出し(export.py)、印の配置(markers.py)のテスト。

既定の設定での通しの確認だけは、本物のツリーとトナカイのモデルで1回データを作る(モジュールで共有)。
印の塗り方や書き出しの細かい動きは、合成した箱で確かめる。
"""

import dataclasses
import json
import math
import re
import tomllib
from itertools import combinations
from pathlib import Path

import numpy as np
import open3d as o3d
import pytest
from helpers import box_target, finale_toml, grid_residuals, pose, solid_texture, two_boxes_target
from PIL import Image

from pcgen.cli import finale_scans, generate, main
from pcgen.config import FINALE_TEXTS, FinaleSpec, MarkerSpec, load_config, parse_config
from pcgen.export import ExportError, write_excluded, write_ground_truth, write_scans
from pcgen.finale import answer_hash
from pcgen.markers import (
    SHAPES,
    MarkerPlacementError,
    center_points,
    check_bright_intensity,
    check_visibility,
    paint_markers,
)
from pcgen.mesh import load_target, read_texture, texture_colors
from pcgen.pairing import PairingError, mean_error_mm, min_triangle_angle_deg, pairing_sides, worst_pairing
from pcgen.scanner import build_scene, scan, split_by_objects, yaw_matrix

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config.toml"
# NFR1:ツリーの点数の範囲(スキャンの名前 → (下限, 上限))。仮の位置・刻みでの試作から決めた値。
POINT_RANGES = {"Red": (10_016, 15_022), "Green": (13_335, 20_001), "Blue": (13_157, 19_735)}
# 段1の色の丸(本物は赤・黄・白、ダミーは桃と黒)。そのあとの印が、段2の印と、段3の星。
DISCS = ("red", "yellow", "white", "pink", "black")
# 段2の反射強度のダミー(光る3つ、弱い3つ)。datagen/trials/intensity_marks.py で置いた。
INTENSITY_DUMMIES = (
    "club_a_glow",
    "triangle_st_glow",
    "square_t_glow",
    "circle_a_dim",
    "diamond_st_dim",
    "spade_t_dim",
)
# FR5.4、FR6: 段2の印と星の、塗った点数(印の名前 → スキャンの名前 → 点数)。場所は datagen/trials/polish_marks.py で選んだ。
# 本物の3つは、Sで形をずらしたので(♠の場所はSで♥、♥の場所は♦、♦の場所は♠)、Sの値は、ずらしたあとの形で数えた値。
STAGE_2_COUNTS = {
    "spade": {"Red": 231, "Green": 187, "Blue": 0},
    "heart": {"Red": 278, "Green": 100, "Blue": 0},
    "diamond": {"Red": 144, "Green": 176, "Blue": 0},
    "club_a": {"Red": 172, "Green": 0, "Blue": 0},
    "heart_t": {"Red": 0, "Green": 0, "Blue": 290},
    "circle_t": {"Red": 0, "Green": 0, "Blue": 174},
    "square_a": {"Red": 193, "Green": 0, "Blue": 0},
    "triangle_t": {"Red": 0, "Green": 0, "Blue": 133},
    "club_a_glow": {"Red": 206, "Green": 0, "Blue": 0},
    "triangle_st_glow": {"Red": 0, "Green": 102, "Blue": 139},
    "square_t_glow": {"Red": 0, "Green": 0, "Blue": 155},
    "circle_a_dim": {"Red": 178, "Green": 0, "Blue": 0},
    "diamond_st_dim": {"Red": 0, "Green": 101, "Blue": 138},
    "spade_t_dim": {"Red": 0, "Green": 0, "Blue": 235},
    "star": {"Red": 0, "Green": 100, "Blue": 0},
}


def marker_points(marker, scan):
    """書き出したバイナリで、印が塗った点の真偽値。色の印は、そのスキャンの印の色の点。反射強度だけの印は、反射強度が印の値の点。"""
    if marker.intensity is not None:
        return scan["intensity"] == marker.intensity
    if scan["name"] not in marker.colors:
        return np.zeros(scan["count"], dtype=bool)
    return np.all(scan["colors"] == marker.colors[scan["name"]], axis=1)


def read_scans(directory: Path, manifest_name: str, section: str | None = None) -> dict[str, dict]:
    """一覧(manifest)に従ってバイナリを読み、スキャンの名前ごとに位置・色・反射強度を返す。section は、一覧の中の項目名(finale)。"""
    manifest = json.loads((directory / manifest_name).read_text(encoding="utf-8"))
    scans = {}
    for entry in (manifest if section is None else manifest[section])["scans"]:
        n = entry["count"]
        data = (directory / entry["file"]).read_bytes()
        assert len(data) == 16 * n, entry["file"]
        offsets = entry["offsets"]
        scans[entry["name"]] = {
            "name": entry["name"],
            "file": entry["file"],
            "count": n,
            "points": np.frombuffer(data, dtype="<f4", count=3 * n, offset=offsets["position"]).reshape(n, 3),
            "colors": np.frombuffer(data, dtype=np.uint8, count=3 * n, offset=offsets["color"]).reshape(n, 3),
            "intensity": np.frombuffer(data, dtype=np.uint8, count=n, offset=offsets["intensity"]),
        }
    return scans


def to_world(points, transform):
    rotation, translation = np.array(transform["rotation"]), np.array(transform["translation"])
    return points.astype(np.float64) @ rotation.T + translation


def distance_to(mesh_triangles_mask, target, points):
    """モデルの一部(三角形の真偽値で選ぶ)から、各点までの最短距離。"""
    triangles = np.asarray(target.mesh.triangles)[mesh_triangles_mask]
    part = o3d.geometry.TriangleMesh(target.mesh.vertices, o3d.utility.Vector3iVector(triangles))
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(part))
    return scene.compute_distance(o3d.core.Tensor(points.astype(np.float32))).numpy()


@pytest.fixture(scope="module")
def config():
    return load_config(DEFAULT_CONFIG)


@pytest.fixture(scope="module")
def roles(config):
    """段1の、基準(T)、動かす(S)、つながると現れる(A)のスキャンの名前。"""
    stage = config.stages[0]
    return stage.base, stage.moving, stage.reveal[0]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """既定の設定で1回作る。(ビューア向けの出力先、正解ファイルの出力先)を返す。"""
    root = tmp_path_factory.mktemp("default_run")
    site, out = root / "site_data", root / "out"
    code = main(["--config", str(DEFAULT_CONFIG), "--out", str(site), "--ground-truth", str(out / "ground_truth.json")])
    assert code == 0
    return site, out


@pytest.fixture(scope="module")
def scans(built):
    return read_scans(built[0], "manifest.json")


@pytest.fixture(scope="module")
def reindeer(built):
    return read_scans(built[1], "reindeer_manifest.json")


@pytest.fixture(scope="module")
def finale(built):
    return read_scans(built[0], "manifest.json", "finale")


@pytest.fixture(scope="module")
def truth(built):
    data = json.loads((built[1] / "ground_truth.json").read_text(encoding="utf-8"))
    return data, {t["name"]: t for t in data["scans"]}


@pytest.fixture(scope="module")
def target(config):
    return load_target(config.mesh_path, config.texture_path, config.length_m, config.anchor, config.exclude)


def test_default_config_makes_three_scans_named_red_green_blue(scans):
    # FR1.1、FR1.2
    assert list(scans) == ["Red", "Green", "Blue"]
    assert [scans[n]["file"] for n in scans] == ["scan_Red.bin", "scan_Green.bin", "scan_Blue.bin"]


def test_default_config_values_match_the_requirements(config):
    # FR1.1、FR1.3、FR1.4、FR1.5、FR1.6、FR2.1、FR2.2、FR8
    assert config.mesh_path == DEFAULT_CONFIG.parent / "assets" / "holiday" / "tree_with_reindeer.obj"
    assert config.texture_path is None
    assert config.length_m == 2.29 and config.angular_step_deg == 0.15
    assert config.jitter_deg == pytest.approx(0.075)
    assert config.anchor == "tree-decorated-snow" and config.exclude == ("reindeer",)
    # FR3: 本物3つ(赤、黄、白。TとSに写る)と、ダミー2つ(桃はTだけ、黒はSだけ)。色の丸だけ。
    assert [(m.name, m.shape, m.dummy, m.visible_in) for m in config.markers[:5]] == [
        ("red", "circle", False, ("Blue", "Green")),
        ("yellow", "circle", False, ("Blue", "Green")),
        ("white", "circle", False, ("Blue", "Green")),
        ("pink", "circle", True, ("Blue",)),
        ("black", "circle", True, ("Green",)),
    ]
    # 依頼者の希望(2026-12-13):印の大きさをそろえる。形の枠は22cmから18cmに小さくし、丸の直径はその0.8倍の14.4cm
    assert {m.name: m.size_m for m in config.markers} == {
        m.name: 0.144 if m.shape == "circle" else 0.18 for m in config.markers
    }
    assert (config.marker_min_points, config.center_point_scale) == (12, 2.0)
    assert config.scan_gap_m == 0.5
    assert (config.grid_size_m, config.grid_step_m, config.grid_color) == (6.0, 0.5, (48, 54, 61))
    # FR8、FR9、FR14.1、FR14.2: ステージ1(基準T、動かすS、Aが現れる)とステージ2(基準Sの組、動かすA)。境の値はどちらも2mm。
    assert [(s.base, s.moving, s.reveal, s.threshold_mm) for s in config.stages] == [
        ("Blue", "Green", ("Red",), 2.0),
        ("Green", "Red", (), 2.0),
    ]
    assert [s.cleared for s in config.stages] == [
        "ステージ1クリア！",  # 依頼者の希望(2026-12-12):クリアの文を画面に大きく出すので「！」
        "ステージ2クリア！",  # FR3.1: 「続きのステージは、まだありません。」は消す
    ]
    # 依頼者の希望(2026-12-12):始まりの見出しと、表示切替が出たことの知らせ
    assert [s.title for s in config.stages] == ["ステージ1", "ステージ2"]
    assert [s.notice for s in config.stages] == ["", "表示切替が使えるようになりました。"]
    # 依頼者の直し(2026-12-11):説明の文はどちらのステージも同じ形。反射強度の切り替えは、ステージ2から出す。
    assert [s.hint for s in config.stages] == ["つなげたいマークを{base}、{moving}の順に選んでください。"] * 2
    assert [s.intensity_switch for s in config.stages] == [False, True]
    assert not any(
        "段" in s.hint + s.cleared + s.title + s.notice for s in config.stages
    )  # 画面に出す言葉は「ステージ」
    assert config.bright_intensity_min == 204
    scanners = {s.name: s for s in config.scanners}
    assert list(scanners) == ["Red", "Green", "Blue"]
    assert [scanners[n].color for n in scanners] == [(235, 110, 110), (110, 215, 120), (90, 150, 235)]
    # 依頼者の了承(2026-12-13):Green を 157.5°に回す(ツリーの面が、ステージ1の2台にもステージ2の2台にも正面寄りになる)。
    # 向き(yaw)は、方位を回した分だけ戻して、スキャナ座標での見え方を前と同じにする。
    assert [scanners[n].yaw_deg for n in scanners] == [25, 117.5, 290]
    assert [scanners[n].azimuth_deg for n in scanners] == [90, 157.5, 225]
    assert all(s.distance_m == 3.5 and s.height_m == 1.0 for s in scanners.values())


def test_default_config_finale_has_the_three_answers_the_texture_and_the_screen_texts(config):
    # FR2、FR3.2、NFR1: 既定の設定の受け付ける表記と画面の文(仮の値。設定で差し替えられる)。
    finale = config.finale
    assert finale.answers == ("トナカイ", "となかい", "reindeer")
    assert finale.texture_path == DEFAULT_CONFIG.parent / "assets" / "holiday" / "Textures" / "colormap.png"
    assert finale.texture_path.is_file()
    assert finale.texts == {
        "title": "ステージ3",
        "label": "隠れているものの正体を当てよう。",
        "button": "答える",
        "correct": "正解！",
        "wrong": "ちがうようです。",
        "unavailable": "このページでは答えを判定できません(https で開いてください)。",
        "article": "解説を見る",
        "close": "閉じる",
        "badge": "クリアカード",
    }
    assert finale.article_url == "https://qiita.com/"  # 記事を書くまでは仮の URL。差し替えたら、ここも直す
    assert not any("段" in text for text in finale.texts.values())  # 画面に出す言葉は「ステージ」


def test_default_config_stage_2_marks_the_star_and_the_nose_follow_the_requirements(config):
    # FR5、FR5.2、FR6、FR7、FR3.3: 段2の印8つと反射強度のダミー6つ、スキャンごとの色、星、鼻。
    marks = {m.name: m for m in config.markers[5:]}
    assert list(marks) == [
        "spade",
        "heart",
        "diamond",
        "club_a",
        "heart_t",
        "circle_t",
        "square_a",
        "triangle_t",
        *INTENSITY_DUMMIES,
        "star",
    ]
    # スキャンごとの色(♦は反射強度だけの印なので、色がない)。形や場所は、点数と一直線の確かめが縛っている。
    assert {name: m.colors for name, m in marks.items()} == {
        "spade": {"Red": (0, 200, 255), "Green": (150, 30, 200)},
        "heart": {"Red": (0, 160, 150), "Green": (20, 90, 255)},
        "diamond": {},
        "club_a": {"Red": (110, 60, 20)},
        "heart_t": {"Blue": (220, 0, 110)},
        "circle_t": {"Blue": (170, 110, 40)},
        "square_a": {"Red": (200, 240, 60)},
        "triangle_t": {"Blue": (120, 10, 20)},
        **{name: {} for name in INTENSITY_DUMMIES},
        "star": {"Green": (255, 150, 30)},
    }
    assert [m.name for m in config.markers if m.intensity is not None] == ["diamond", *INTENSITY_DUMMIES]
    assert marks["diamond"].intensity == 250 and marks["star"].center_point is False
    # 依頼者の希望(2026-12-14):反射強度に切り替えたとき、光るのが本物の♦と鼻だけだと分かりやすすぎるので、ダミーを足す。
    # 光るダミーは、最も明るい色になる値以上(♦と同じ明るさに見える)。弱いマークは、ふつうの点(最大139)より下の値。
    # どれも、ステージ2の片方の側(Red だけ、または Green と Blue)にだけ写るので、本物の組にならない。
    dummies = [marks[n] for n in INTENSITY_DUMMIES]
    assert all(m.dummy for m in dummies)
    assert [m.intensity >= config.bright_intensity_min for m in dummies] == [True] * 3 + [False] * 3
    assert all(set(m.visible_in) in ({"Red"}, {"Green", "Blue"}, {"Blue"}) for m in dummies)
    assert all(m.center_point for m in config.markers if m.name != "star")
    # 依頼者の確かめ(2026-12-13)のあと:どの印も、ツリーの1枚の面の正面から型抜きする。奥行きは、段の奥まで届かない6cm。
    assert {m.depth_m for m in config.markers} == {0.06}
    # 向きは、中心が乗る面の向き(22.5°+45°×k。中心の方角との差が22.5°以内)。黒だけは、Sだけに写る所が幹の前にしかない。
    for m in config.markers:
        if m.name == "black":
            assert m.direction_deg == 105.0
            continue
        azimuth = np.degrees(np.arctan2(m.center[2], m.center[0]))
        assert m.direction_deg % 45 == 22.5 and abs((m.direction_deg - azimuth + 180) % 360 - 180) < 22.5, m.name
    nose = config.nose
    assert (nose.object, nose.scans, nose.intensity) == ("reindeer", ("Green", "Blue"), 255)
    assert nose.texture_path == DEFAULT_CONFIG.parent / "assets" / "holiday" / "Textures" / "colormap.png"


# FR1.3、FR5: 段2の本物の3つは、場所は同じで、AとSで形を1つずつずらす(組は1枚謎のトランプの数字で決まり、色も形も手がかりにしない)。
# 印の名前は場所の名前で、Aでの形。
REAL_SHAPES = {
    "spade": {"Red": "spade", "Green": "heart"},
    "heart": {"Red": "heart", "Green": "diamond"},
    "diamond": {"Red": "diamond", "Green": "spade"},
}


def test_default_config_real_marks_of_stage_2_change_shape_between_a_and_s(truth):
    # 正解ファイルには、写るスキャンごとの形を書く(♠の場所は、Aで♠、Sで♥)。ダミーは1つの形(色の丸は丸)。
    written = {m["name"]: m for m in truth[0]["markers"]}
    assert {name: written[name]["shapes"] for name in REAL_SHAPES} == REAL_SHAPES
    assert written["heart_t"]["shapes"] == {"Blue": "heart"} and written["star"]["shapes"] == {"Green": "star"}
    assert written["red"]["shapes"] == {"Blue": "circle", "Green": "circle"}


def test_default_config_file_writes_marker_min_points_at_the_top_level():
    # 見出し [scan] の後ろに書くと scan.marker_min_points になり、読まれずに既定値が使われる。
    data = tomllib.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    assert "marker_min_points" in data
    assert "marker_min_points" not in data["scan"]


def test_ground_truth_rotations_are_the_configured_yaw_around_the_vertical_axis(config, truth):
    # FR1.4、FR6: 正解の回転は、設定の yaw_deg だけ上下(Y)の軸まわりに回したもの。スキャナは傾けない。
    for spec in config.scanners:
        rotation = np.array(truth[1][spec.name]["rotation"])
        assert np.allclose(rotation, yaw_matrix(spec.yaw_deg)), spec.name
        assert np.allclose(rotation[1], [0.0, 1.0, 0.0]) and np.allclose(rotation[:, 1], [0.0, 1.0, 0.0])


def test_generate_jitters_rays_by_the_configured_amount(config):
    # FR3: generate は設定の揺らし幅でレイを揺らす。ずれは ±刻み/2 に畳んで測るので、刻みを 2° に粗くし、
    # 揺らし幅 0.6° がそのまま測れるようにする(揺らさないと 0 近く、刻みいっぱいだと 1° 近くになる)。
    # 刻みが粗いと印と鼻の点が足りなくなるので、印も鼻も置かない。
    kept, *_ = generate(dataclasses.replace(config, angular_step_deg=2.0, jitter_deg=0.6, markers=(), nose=None))
    for residual in grid_residuals(kept[0].points, 2.0):
        assert 0.4 < np.abs(residual).max() <= 0.6 + 1e-4


def test_tree_point_counts_are_within_the_agreed_ranges(scans):
    # NFR1
    for name, (low, high) in POINT_RANGES.items():
        assert low <= scans[name]["count"] <= high, (name, scans[name]["count"])


def test_scans_have_only_tree_points_and_the_nose_and_red_dropped_some_reindeer(config, scans, reindeer, truth, target):
    # FR2.1、FR4、FR7、FR7.2、FR7.4: スキャンの点は、ツリーの表面の上(1 cm以内)か、鼻の点。鼻の点は、残すスキャン(S、T)に
    # だけあり、トナカイの表面の上にある。A はトナカイに当たった点を、鼻も含めて全部外している(外した点に入る)。
    # ツリーの表面の上にない点は、反射強度が鼻の値(255)の点と、1点ずつ同じ。
    tree = target.triangle_objects == target.object_ids(["tree-decorated-snow"])[0]
    deer = target.triangle_objects != target.object_ids(["tree-decorated-snow"])[0]
    nose_counts = truth[0]["nose"]
    assert nose_counts["Red"] == 0 and nose_counts["Green"] >= 12 and nose_counts["Blue"] >= 12
    for name in scans:
        points = to_world(scans[name]["points"], truth[1][name])
        off_tree = distance_to(tree, target, points) >= 0.01
        assert np.array_equal(off_tree, scans[name]["intensity"] == config.nose.intensity), name
        if off_tree.any():
            assert distance_to(deer, target, points[off_tree]).max() < 0.01, name
    assert reindeer["Red"]["count"] >= 1


def test_every_point_has_the_scanner_base_color_except_the_painted_markers(config, scans, reindeer):
    # FR5、FR7: 印を塗った点のほかは、スキャンの色はすべてスキャナのベース色(鼻の点もベース色)。外した点は印を塗らないので、全部ベース色。
    marker_colors = [c for m in config.markers for c in m.colors.values()]
    for spec in config.scanners:
        colors = scans[spec.name]["colors"]
        painted = np.any([np.all(colors == c, axis=1) for c in marker_colors], axis=0)
        assert np.all(colors[~painted] == spec.color), spec.name
        assert np.all(reindeer[spec.name]["colors"] == spec.color), spec.name


def test_only_the_intensity_marker_and_the_nose_reach_the_brightest_intensity(config, scans, truth):
    # FR3.3、AC2: 反射強度が最も明るい色になる値(204)以上の点は、♦と光るダミーの点と、鼻の点(S、T)だけ。ほかの点は204未満。
    glowing = [m for m in truth[0]["markers"] if (m["intensity"] or 0) >= config.bright_intensity_min]
    assert [m["name"] for m in glowing] == ["diamond", "club_a_glow", "triangle_st_glow", "square_t_glow"]
    for name, scan_ in scans.items():
        bright = int((scan_["intensity"] >= config.bright_intensity_min).sum())
        assert bright == sum(m["painted"][name] for m in glowing) + truth[0]["nose"][name], name
    assert (scans["Green"]["intensity"] == 255).sum() == truth[0]["nose"]["Green"]  # 鼻は255、♦は250
    # ビューアは押した点と同じ値の印を選ぶので、反射強度だけの印の値の点は、どのスキャンでも、その印が塗った点だけ。
    for m in truth[0]["markers"]:
        if m["intensity"] is not None:
            for name, scan_ in scans.items():
                assert (scan_["intensity"] == m["intensity"]).sum() == m["painted"][name], (m["name"], name)


def test_dim_marks_are_well_below_the_ordinary_points_around_them(config, scans, truth):
    # 依頼者の希望(2026-12-14):ほかの部分より弱いマーク。写るスキャンごとに、中心から30cm以内の塗っていない点の
    # 反射強度の中央値と比べて、半分以下(いまは0.3倍前後。0.6倍では明暗の幅に紛れて見えなかった)。
    dim = [
        m for m in truth[0]["markers"] if m["intensity"] is not None and m["intensity"] < config.bright_intensity_min
    ]
    assert [m["name"] for m in dim] == ["circle_a_dim", "diamond_st_dim", "spade_t_dim"]
    for m in dim:
        for name, center in m["centers"].items():
            scan_ = scans[name]
            near = np.linalg.norm(scan_["points"] - center, axis=1) < 0.3
            around = scan_["intensity"][near & (scan_["intensity"] != m["intensity"])]
            assert m["intensity"] <= 0.5 * np.median(around), (m["name"], name)


def test_ground_truth_scanner_positions_follow_azimuth_distance_and_height(config, truth):
    # FR2.1: 原点(ツリーの中心)から方角どおり水平3.5 m、高さ1.0 m(1 mm以内)。FR11: 変換は Red、Green、Blue の3つ。
    _, transforms = truth
    assert list(transforms) == ["Red", "Green", "Blue"]
    for spec in config.scanners:
        x, y, z = transforms[spec.name]["translation"]
        assert x == pytest.approx(spec.distance_m * math.cos(math.radians(spec.azimuth_deg)), abs=0.001)
        assert z == pytest.approx(spec.distance_m * math.sin(math.radians(spec.azimuth_deg)), abs=0.001)
        assert y == pytest.approx(spec.height_m, abs=0.001)
        assert math.hypot(x, z) == pytest.approx(3.5, abs=0.001)


def painted_counts(config, scans):
    """書き出したバイナリから数えた、印ごと・スキャンごとの、塗った点の数(印の色の点。反射強度だけの印は、印の反射強度の点)。"""
    return {m.name: {n: int(marker_points(m, s).sum()) for n, s in scans.items()} for m in config.markers}


def test_every_marker_shows_in_its_scans_only_and_the_stage_2_counts_are_the_agreed_ones(config, scans, truth):
    # FR3.1〜FR3.3、FR5.1、FR5.4、FR6、FR6.1: 写るはずのスキャンで12点以上、ほかのスキャンで0点(星はAで0点)。
    # 段2の印と星の点数は、場所を選んだときの値のとおり。点数は、書き出したバイナリから数える(生成の中の数え方に頼らない)。
    counts = painted_counts(config, scans)
    for m in config.markers:
        for scan_name, n in counts[m.name].items():
            assert (n >= config.marker_min_points) == (scan_name in m.visible_in), (m.name, scan_name, n)
            assert (n == 0) == (scan_name not in m.visible_in), (m.name, scan_name, n)
    assert {name: counts[name] for name in STAGE_2_COUNTS} == STAGE_2_COUNTS
    assert {m["name"]: m["painted"] for m in truth[0]["markers"]} == counts  # 正解ファイルの点数も同じ


def test_discs_are_at_least_34_cm_apart_and_22_cm_from_the_stage_2_and_3_marks(config):
    # FR3.5: 色の丸どうしの間は34cm以上(ダミーも含めた5つ)。段2・段3の印(差し渡し18cm)からは、丸も、印どうしも22cm以上
    # (印の型抜きが重なると、塗る点が重なって止まる)。
    centers = {m.name: np.array(m.center) for m in config.markers}
    discs = [centers[n] for n in DISCS]
    later = [c for n, c in centers.items() if n not in DISCS]
    assert min(np.linalg.norm(a - b) for a, b in combinations(discs, 2)) >= 0.34
    assert min(np.linalg.norm(a - b) for a in discs for b in later) >= 0.22
    assert min(np.linalg.norm(a - b) for a, b in combinations(later, 2)) >= 0.22


def test_the_real_triples_make_a_triangle_with_no_small_angle(config):
    # FR10.1: 本物の3つ(色の丸の赤・黄・白と、スートの♠・♥・♦)の中心がつくる三角形の最小の角が30°以上
    # (ビューアが一直線として断る10°より十分大きい。本物の組が断られると、つなげない)。
    real = {m.name: m.center for m in config.markers if not m.dummy}
    for names in (("red", "yellow", "white"), ("spade", "heart", "diamond")):
        assert min_triangle_angle_deg([real[n] for n in names]) >= 30.0, names


def test_every_wrong_way_of_pairing_is_over_twice_the_threshold_and_the_real_pairing_is_exact(config, truth):
    # FR10、FR10.3: 偽の組み方のずれの最小は、どのステージも境の値(2mm)の2倍以上(いまの配置で約13.3mmと約4.8mm。
    # その値は、画面に出す記録のテストで確かめる)。本物の3組(正解ファイルのステージの real_markers)は1mm以下。
    # 本物の3組は、正解ファイルの中心の点を、基準・動かすそれぞれのスキャナ座標のまま、3点ずつ重ねて測る
    # (ステージ2の基準は S)。偽の組み方の側(pairing_sides)の位置は、印の中心(共通の座標)。
    data, _ = truth
    centers = {m["name"]: m["centers"] for m in data["markers"]}
    sides = pairing_sides(config, centers)
    for stage, real, (base_side, moving_side) in zip(config.stages, data["stages"], sides, strict=True):
        assert worst_pairing(base_side, moving_side)[0] >= 2 * stage.threshold_mm
        assert len(real["real_markers"]) == 3
        base = [centers[n][stage.base] for n in real["real_markers"]]
        moving = [centers[n][stage.moving] for n in real["real_markers"]]
        assert mean_error_mm(moving, base) <= 1.0, stage.base


def test_ground_truth_has_the_real_pairs_of_both_stages(truth):
    # FR11: ステージごとの本物の組(ステージ2は♠、♥、♦)。
    data, _ = truth
    assert [(s["base"], s["moving"], s["real_markers"]) for s in data["stages"]] == [
        ("Blue", "Green", ["red", "yellow", "white"]),
        ("Green", "Red", ["spade", "heart", "diamond"]),
    ]


def test_generate_stops_when_a_wrong_pairing_is_too_close(config):
    # FR10: 境の値の2倍が最小のずれ(ステージ1は約13.3mm、ステージ2は約4.8mm)より大きいと、ステージと組み方を含むエラーで止まる。
    # 10mm(2倍は20mm)では先に調べるステージ1で、4mm(2倍は8mm)ではステージ1を通ってステージ2で止まる。
    for threshold, stage in ((10.0, "ステージ1"), (4.0, "ステージ2")):
        stages = tuple(dataclasses.replace(s, threshold_mm=threshold) for s in config.stages)
        with pytest.raises(PairingError, match=rf"{stage}.*境の値 {threshold:g} mm"):
            generate(dataclasses.replace(config, stages=stages))


def test_cli_prints_the_error_and_exits_1_when_a_wrong_pairing_is_too_close(tmp_path, capsys, monkeypatch):
    # FR10: ステージと組み方を含むエラーは、「エラー:」で標準エラーに出し、終了コード1。何も書き出さない。
    def too_close(config):
        raise PairingError("ステージ1(基準 B、動かす C):間違えた組み方のずれが 1.0 mm しかなく")

    monkeypatch.setattr("pcgen.cli.generate", too_close)
    argv = [
        "--config",
        str(DEFAULT_CONFIG),
        "--out",
        str(tmp_path / "site"),
        "--ground-truth",
        str(tmp_path / "t.json"),
    ]
    assert main(argv) == 1
    assert capsys.readouterr().err.startswith("エラー: ステージ1(基準 B、動かす C)")
    assert not (tmp_path / "site").exists() and not (tmp_path / "t.json").exists()


def test_center_points_are_the_marker_centers_in_scanner_coordinates_and_within_5_cm_of_the_painted_points(
    config, scans, truth
):
    # FR4.1: 中心の点は、印の中心(共通の座標)を、正解の変換の逆でそのスキャンの座標に直したもの(1e-6 以内)。
    # FR9.1、R-12: 中心の点が選べるように、各スキャンで、中心の点からいちばん近い塗った点までが5cm以内。
    # スキャンの点はスキャナ座標(書き出したバイナリ)で、中心の点も正解ファイルのスキャナ座標。
    data, transforms = truth
    specs = {m.name: m for m in config.markers}
    checked = 0
    for marker in data["markers"]:
        for name, center in marker["centers"].items():
            rotation, translation = np.array(transforms[name]["rotation"]), np.array(transforms[name]["translation"])
            assert np.allclose(center, rotation.T @ (np.array(marker["center"]) - translation), atol=1e-6)
            points = scans[name]["points"][marker_points(specs[marker["name"]], scans[name])]
            assert np.linalg.norm(points - center, axis=1).min() <= 0.05, (marker["name"], name)
            checked += 1
    # 色の丸:本物3つ × 2つのスキャン、ダミー2つ × 1つ。段2の印:♠♥♦ × 2つ、ダミー5つ × 1つ。
    # 反射強度のダミー:Green と Blue の2つ × 2つ、ほかの4つ × 1つ。星は中心の点がない。
    assert checked == 8 + 6 + 5 + 8


def test_manifest_gives_every_painted_mark_a_center_point_and_never_says_which_is_real(built, config, truth):
    # NFR2、FR3.2、FR4: 中心の点は、ダミーにも本物と同じ形で付く(スキャンごとに、写った印すべて。星は付かない)。
    # 本物かダミーかは、星と鼻がどこにあるかも、manifest に出ない。反射強度だけの印の中心の点は、match が "intensity"
    # (色はスキャナのベース色、反射強度はその印の値)。
    manifest_path = built[0] / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    centers = {s["name"]: s["centers"] for s in manifest["scans"]}
    assert {name: len(c) for name, c in centers.items()} == {"Red": 7, "Green": 9, "Blue": 11}
    assert all(set(c) == {"position", "color", "intensity", "match"} for s in centers.values() for c in s)
    assert not re.search(r"dummy|real|本物|ダミー|star|星|nose|鼻", manifest_path.read_text(encoding="utf-8"))
    base_colors = {s.name: list(s.color) for s in config.scanners}
    for name, found in centers.items():  # 位置と色は、正解ファイルの中心の点と同じ(座標の順に並ぶだけ)
        expected = sorted(
            (
                m["centers"][name],
                base_colors[name] if m["intensity"] is not None else list(m["colors"][name]),
                "intensity" if m["intensity"] is not None else "color",
                m["intensity"],
            )
            for m in truth[0]["markers"]
            if name in m["centers"]
        )
        assert [
            (c["position"], c["color"], c["match"], c["intensity"] if c["match"] == "intensity" else None)
            for c in found
        ] == expected


def test_manifest_has_the_stage_and_point_scale_of_the_config(config, built):
    # FR15: 段と中心の点の大きさは、設定のとおりにビューアへ渡す。
    manifest = json.loads((built[0] / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["stages"] == [
        {
            "base": s.base,
            "moving": s.moving,
            "reveal": list(s.reveal),
            "threshold_mm": s.threshold_mm,
            "hint": s.hint,
            "cleared": s.cleared,
            "intensity_switch": s.intensity_switch,
            "title": s.title,
            "notice": s.notice,
        }
        for s in config.stages
    ]
    assert manifest["center_point_scale"] == config.center_point_scale == 2.0


def test_reindeer_files_are_beside_the_ground_truth_and_not_in_the_viewer_output(built, reindeer):
    # FR10、R-06: 正解ファイルの場所には、いままでどおりベース色の reindeer_*。ビューアの出力先には、モデルの色の finale_*(FR1)。
    site, out = built
    assert sorted(p.name for p in out.iterdir()) == [
        "ground_truth.json",
        "reindeer_Blue.bin",
        "reindeer_Green.bin",
        "reindeer_Red.bin",
        "reindeer_manifest.json",
    ]
    assert sorted(p.name for p in site.iterdir()) == [
        "finale_Blue.bin",
        "finale_Green.bin",
        "finale_Red.bin",
        "manifest.json",
        "scan_Blue.bin",
        "scan_Green.bin",
        "scan_Red.bin",
    ]
    assert list(reindeer) == ["Red", "Green", "Blue"]


def test_reindeer_points_land_on_the_reindeer_under_the_ground_truth_transform(reindeer, truth, target):
    # FR10、FR11: スキャナ座標のトナカイの点に正解の変換を掛けると、トナカイの三角形の1 cm以内に来る。
    deer = target.triangle_objects == target.object_ids(["reindeer"])[0]
    for name in ("Red", "Green", "Blue"):
        points = to_world(reindeer[name]["points"], truth[1][name])
        assert distance_to(deer, target, points).max() < 0.01, name


FINALE_COUNTS = {"Red": 8_692, "Green": 4_713 + 48, "Blue": 2_046 + 36}  # 外した点 + 残した鼻の点


def test_viewer_output_has_the_model_colored_reindeer_points_and_the_hashes_of_the_answers(config, built, finale):
    # FR1、FR1.4、FR2.2、FR3: スキャンごとに finale_<名前>.bin。点数は既定の設定で、外した点と残した鼻の点を足した数。
    # manifest の finale は、scans、hashes(受け付ける表記ごとに1つ)、texts だけ。表記そのものは入らない。
    manifest = json.loads((built[0] / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["finale"]) == {"scans", "hashes", "texts", "article_url"}
    assert {name: entry["count"] for name, entry in finale.items()} == FINALE_COUNTS
    assert [entry["file"] for entry in finale.values()] == ["finale_Red.bin", "finale_Green.bin", "finale_Blue.bin"]
    assert all(set(e) == {"name", "file", "count", "offsets"} for e in manifest["finale"]["scans"])
    assert manifest["finale"]["hashes"] == [answer_hash(a) for a in config.finale.answers]
    assert manifest["finale"]["texts"] == config.finale.texts
    assert manifest["finale"]["article_url"] == config.finale.article_url


def test_finale_points_keep_the_reindeer_coordinates_and_intensity_but_have_the_model_colors(
    config, finale, reindeer, scans, truth
):
    # FR1.1、FR1.2: 座標と反射強度は、正解ファイルの場所のトナカイの点(外した点)と同じ。そのあとに、スキャンに残した鼻の点
    # (反射強度が鼻の値の点)を、同じ座標と反射強度で足す(答えのあとは、鼻もモデルの色で重ねて出す)。
    # 色はスキャナのベース色ではなく、テクスチャにある色(トナカイの毛や角など、1色ではない)。
    palette = {tuple(c) for c in read_texture(config.finale.texture_path).reshape(-1, 3)}
    for spec in config.scanners:
        written, dropped, kept = finale[spec.name], reindeer[spec.name], scans[spec.name]
        nose = kept["intensity"] == config.nose.intensity
        for key in ("points", "intensity"):
            assert np.array_equal(written[key], np.concatenate([dropped[key], kept[key][nose]])), spec.name
        colors = {tuple(c) for c in written["colors"]}
        assert colors <= palette and spec.color not in colors and len(colors) > 1, spec.name
        # 足した鼻の点は、正解ファイルの鼻の点数だけあり(Red は0)、どれも鼻の赤(設定の nose の色の範囲。鼻の三角形はこの範囲で決める)
        added = written["colors"][len(dropped["points"]) :]
        assert len(added) == truth[0]["nose"][spec.name], spec.name
        assert np.all((added >= config.nose.color_min) & (added <= config.nose.color_max)), spec.name

    # FR1.1: どの点にどの色が付くか。正解の変換で共通の座標に直した点の、最も近い面のテクスチャの色と、完全に一致する点が
    # 6割以上(点にはノイズがあり、面の境目では隣の面の色になるので、全部は一致しない。いまの実装で約0.8)。
    # モデルは、設定の値から読み直す(cli が読むモデルの倍率などが狂うと、色の付く場所がずれて割合が落ちる)。
    model = load_target(config.mesh_path, config.finale.texture_path, config.length_m, config.anchor)
    scene = build_scene(model)
    uvs = np.asarray(model.mesh.triangle_uvs).reshape(-1, 3, 2)
    for name, points in ((n, to_world(w["points"], truth[1][n])) for n, w in finale.items()):
        hit = scene.compute_closest_points(o3d.core.Tensor(points.astype(np.float32)))
        corner = uvs[hit["primitive_ids"].numpy()]
        u, v = (hit["primitive_uvs"].numpy()[:, i : i + 1] for i in (0, 1))
        expected = texture_colors(model.texture, (1 - u - v) * corner[:, 0] + u * corner[:, 1] + v * corner[:, 2])
        assert np.all(expected == finale[name]["colors"], axis=1).mean() >= 0.6, name


def test_finale_scans_add_no_points_without_a_nose(config, cube_scans):
    # [nose] のない設定では、finale は外した点だけ(スキャンの点から何も足さない)。
    result = finale_scans(dataclasses.replace(config, nose=None), cube_scans, cube_scans)
    assert [len(r.points) for r in result] == [len(s.points) for s in cube_scans]


def test_viewer_output_never_has_the_answer_words_in_the_manifest_or_the_file_names(config, built):
    # FR1.3、NFR2: manifest の値の中の文字列(全部)とファイル名に、「reindeer」と、受け付ける表記のどれも入らない(大文字小文字は区別しない)。
    # manifest は json.loads で読んで調べる(ensure_ascii の書き方で、日本語がエスケープの並びになっても見逃さない)。
    site = built[0]

    def strings(node):
        if isinstance(node, str):
            yield node
        elif isinstance(node, list):
            for item in node:
                yield from strings(item)
        elif isinstance(node, dict):
            for item in node.values():
                yield from strings(item)

    manifest = json.loads((site / "manifest.json").read_text(encoding="utf-8"))
    haystacks = [s.lower() for s in strings(manifest)] + [p.name.lower() for p in site.iterdir()]
    for word in ("reindeer", *config.finale.answers):
        assert not any(word.lower() in h for h in haystacks), word


def test_an_empty_finale_scan_gets_an_empty_file_and_no_finale_is_written_without_one(tmp_path, cube_scans):
    # FR1.4: 点が0のスキャンも、空のファイルと点数0。finale を渡さない(設定に finale がない)ときは、項目もファイルも書かない。
    texts = dict.fromkeys(FINALE_TEXTS, "文")
    spec = FinaleSpec(
        answers=("ヒミツ",), texture_path=tmp_path / "t.png", texts=texts, article_url="https://example.com/"
    )
    plain = parse_config(CUBE_CONFIG, tmp_path)  # 印なし
    nothing = cube_scans[2].select(np.zeros(len(cube_scans[2].points), dtype=bool))
    write_scans(cube_scans, tmp_path / "with", dataclasses.replace(plain, finale=spec), {}, finale=[nothing])
    written = read_scans(tmp_path / "with", "manifest.json", "finale")
    assert written["C"]["count"] == 0 and (tmp_path / "with" / "finale_C.bin").read_bytes() == b""

    write_scans(cube_scans, tmp_path / "without", plain, {})
    assert "finale" not in json.loads((tmp_path / "without" / "manifest.json").read_text(encoding="utf-8"))
    assert not list((tmp_path / "without").glob("finale_*"))


def test_cli_stops_and_writes_nothing_when_the_finale_texture_cannot_be_read(tmp_path, capsys):
    # FR1: finale のテクスチャが壊れた画像だと、エラーを出して 1 で終わり、ビューアの出力先にも正解ファイルの場所にも何も書かない。
    # 設定をほかの場所に写すので、モデルとテクスチャのパスは絶対パスにする。
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not a png")
    assets = f'"{DEFAULT_CONFIG.parent.as_posix()}/assets/'
    text = DEFAULT_CONFIG.read_text(encoding="utf-8")
    finale_texture = '"reindeer"]\ntexture = "assets/holiday/Textures/colormap.png"'  # [finale] の answers の行の次
    assert finale_texture in text
    text = text.replace(finale_texture, f'"reindeer"]\ntexture = "{broken.as_posix()}"')
    text = text.replace('mesh = "assets/', f"mesh = {assets}").replace('texture = "assets/', f"texture = {assets}")
    config_path = tmp_path / "broken_texture.toml"
    config_path.write_text(text, encoding="utf-8")
    site, out = tmp_path / "site", tmp_path / "out"
    code = main(["--config", str(config_path), "--out", str(site), "--ground-truth", str(out / "ground_truth.json")])
    assert code == 1
    error = capsys.readouterr().err
    assert "エラー" in error and "broken.png" in error
    assert not site.exists() and not out.exists()  # 何も書かない


def test_same_config_gives_identical_bytes_and_logs_the_counts(config, built, scans, reindeer, truth, tmp_path, capsys):
    # NFR3: 同じ設定で2回作ると、書き出したバイトが一致する。ログには、スキャンごとの点数と外した点数、印ごとの塗った点数が出る。
    site, out = built
    code = main(
        [
            "--config",
            str(DEFAULT_CONFIG),
            "--out",
            str(tmp_path / "site"),
            "--ground-truth",
            str(tmp_path / "out" / "ground_truth.json"),
        ]
    )
    assert code == 0
    for first, second in ((site, tmp_path / "site"), (out, tmp_path / "out")):
        names = sorted(p.name for p in first.iterdir())
        assert names == sorted(p.name for p in second.iterdir())
        for name in names:
            assert (first / name).read_bytes() == (second / name).read_bytes(), name
    kept = {n: scans[n]["count"] for n in scans}
    dropped = {n: reindeer[n]["count"] for n in reindeer}
    expected = [f"スキャン {n}: {kept[n]:,} 点(外した点: {dropped[n]:,} 点)" for n in kept]
    expected.append(f"合計: {sum(kept.values()):,} 点(外した点: {sum(dropped.values()):,} 点)")
    # 印ごとに、塗った点の数(スキャンの順)も出る
    for m in truth[0]["markers"]:
        painted = " ".join(f"{n}={c}" for n, c in m["painted"].items())
        expected.append(f"印 {m['name']}{'(ダミー)' if m['dummy'] else ''}: 塗った点 {painted}")
    # そのあとに、スキャンごとの鼻の点の数が出る。
    expected.append("鼻の点: " + " ".join(f"{n}={c}" for n, c in truth[0]["nose"].items()))
    # 最後に、ステージごとに、偽の組み方のずれの最小(mm。FR10.3 の約13.3mmと約4.8mm)が出る。前に Open3D の警告が出ることがある。
    lines = capsys.readouterr().out.splitlines()
    stage_lines = lines[len(lines) - len(config.stages) :]
    assert stage_lines == ["ステージ1:偽の組み方のずれの最小 13.3 mm", "ステージ2:偽の組み方のずれの最小 4.8 mm"]
    assert lines[len(lines) - len(config.stages) - len(expected) : len(lines) - len(config.stages)] == expected


@pytest.mark.parametrize(
    "truth_spelling",
    ["same", "dotdot", "default", "subdir"],
)
def test_cli_refuses_a_ground_truth_folder_that_is_the_viewer_output_and_writes_nothing(
    tmp_path, capsys, truth_spelling
):
    # NFR3: 正解ファイルのフォルダが --out と同じかその中だと、トナカイの点が公開する場所に入る。何も書かずに止める。
    out = tmp_path / "site"
    if truth_spelling == "default":
        # --ground-truth を省くと、設定ファイルと同じフォルダの out/。--out をそこにすると同じになる。
        out = tmp_path / "datagen" / "out"
        config_path = tmp_path / "datagen" / "config.toml"
        config_path.parent.mkdir()
        config_path.write_text(DEFAULT_CONFIG.read_text(encoding="utf-8"), encoding="utf-8")
        argv = ["--config", str(config_path), "--out", str(out)]
    else:
        truth = {
            "same": out / "ground_truth.json",
            "dotdot": tmp_path / "x" / ".." / "site" / "t.json",
            "subdir": out / "secret" / "ground_truth.json",
        }[truth_spelling]
        argv = ["--config", str(DEFAULT_CONFIG), "--out", str(out), "--ground-truth", str(truth)]
    assert main(argv) == 1
    assert "--out と同じか、その中" in capsys.readouterr().err
    assert not out.exists()  # 何も書かない(フォルダも作らない)
    assert not (tmp_path / "x").exists()


@pytest.mark.parametrize(
    ("toml_text", "message"),
    [
        (None, "読めません"),  # 設定ファイルがない
        ("seed = [", "書式"),  # TOML として読めない
        (
            (
                'seed = 1\n[object]\nmesh="m.obj"\nlength_m=1\n[scan]\nangular_step_deg=1\n'
                '[[stage]]\nbase="A"\nmoving="B"\nreveal=[]\nthreshold_mm=1\nhint=""\ncleared=""\n'  # 段は正しい(確かめの順に頼らない)
                '[[scanner]]\nname="A"\nazimuth_deg=0\ndistance_m=3\nheight_m=1\ncolor=[1,2,3]\n'
                '[[scanner]]\nname="B"\nazimuth_deg=45\ndistance_m=3\nheight_m=1\ncolor=[1,2,3]\n'
                '[[scanner]]\nname="A"\nazimuth_deg=90\ndistance_m=3\nheight_m=1\ncolor=[1,2,3]\n'
            ),
            r"scanner\[2\]\.name.*重なって",  # 名前が重なる
        ),
    ],
)
def test_cli_reports_config_errors_without_traceback(tmp_path, capsys, toml_text, message):
    config_path = tmp_path / "bad.toml"
    if toml_text is not None:
        config_path.write_text(toml_text, encoding="utf-8")
    code = main(["--config", str(config_path), "--out", str(tmp_path / "data")])
    assert code == 1
    error = capsys.readouterr().err
    assert "エラー" in error
    assert re.search(message, error)
    assert not (tmp_path / "data").exists()  # 何も書かない


def test_cli_reports_a_model_error_with_the_offending_item(tmp_path, capsys):
    # 基準の名前がモデルにないときは、どの項目かを示して止まる。
    # 設定をほかの場所に写すので、モデルとテクスチャ(finale.texture は読み込みで存在を確かめる)のパスを絶対パスにする。
    assets = f'"{DEFAULT_CONFIG.parent.as_posix()}/assets/'
    text = DEFAULT_CONFIG.read_text(encoding="utf-8").replace('mesh = "assets/', f"mesh = {assets}")
    text = text.replace('texture = "assets/', f"texture = {assets}")
    config_path = tmp_path / "bad_anchor.toml"
    config_path.write_text(text.replace('anchor = "tree-decorated-snow"', 'anchor = "forest"'), encoding="utf-8")
    code = main(["--config", str(config_path), "--out", str(tmp_path / "data")])
    assert code == 1
    assert "object.anchor" in capsys.readouterr().err


def test_cli_stops_and_writes_nothing_without_finale(tmp_path, capsys):
    # R-01: [finale] がないと、ビューアが読めない manifest(答えの欄の項目がない)になるので、項目名を示して止める。
    assets = f'"{DEFAULT_CONFIG.parent.as_posix()}/assets/'
    text = DEFAULT_CONFIG.read_text(encoding="utf-8").replace('mesh = "assets/', f"mesh = {assets}")
    text = text.replace('texture = "assets/', f"texture = {assets}")
    text, removed = re.subn(r"^\[finale\]\n.*?(?=^\[)", "", text, flags=re.DOTALL | re.MULTILINE)
    assert removed == 1
    config_path = tmp_path / "no_finale.toml"
    config_path.write_text(text, encoding="utf-8")
    site, out = tmp_path / "site", tmp_path / "out"
    code = main(["--config", str(config_path), "--out", str(site), "--ground-truth", str(out / "ground_truth.json")])
    assert code == 1
    assert re.search(r"エラー.*\[finale\]", capsys.readouterr().err)
    assert not site.exists() and not out.exists()  # 何も書かない


# ---- 書き出し(合成した箱) ----


def export_marker(name, color, visible_in, *, dummy=False):
    return {
        "name": name,
        "shape": "circle",
        "center": [0, 0, 0],
        "radius_m": 0.1,
        "direction_deg": 0,
        "depth_m": 0.1,
    } | {
        "color": color,
        "visible_in": visible_in,
        "dummy": dummy,
    }


# スキャナ B、C が基準と動かす。a は本物で B と C に写る。b はダミーで B だけ。
# c は本物だが B だけに写る(組にならない)。d はダミーだが B と C の両方に写る(本物ではないので組にならない)。
EXPORT_MARKERS = [
    export_marker("a", [1, 2, 3], ["B", "C"]),
    export_marker("b", [9, 9, 9], ["B"], dummy=True),
    export_marker("c", [4, 5, 6], ["B"]),
    export_marker("d", [7, 8, 9], ["B", "C"], dummy=True),
]
# 中心の点(スキャナ座標)。B の座標の順は b、a、d、c、C の順は a、d(設定の順と違う)。
EXPORT_CENTERS = {
    "a": {"B": np.array([0.3, 0.0, 0.0]), "C": np.array([0.1, 0.0, 0.0])},
    "b": {"B": np.array([0.2, 0.5, 0.0])},
    "c": {"B": np.array([0.5, 0.0, 0.0])},
    "d": {"B": np.array([0.4, 1.0, 0.0]), "C": np.array([0.6, 1.0, 0.0])},
}
EXPORT_COUNTS = {
    "a": {"A": 0, "B": 30, "C": 25},
    "b": {"A": 0, "B": 14, "C": 0},
    "c": {"A": 0, "B": 20, "C": 0},
    "d": {"A": 0, "B": 15, "C": 15},
}


def export_config(tmp_path):
    """スキャナ A、B、C、段 B→C(A が現れる)、印 a、b、c、d の設定。"""
    viewer = {"center_point_scale": 2.5, "scan_gap_m": 0.8}
    viewer |= {"grid_size_m": 4.0, "grid_step_m": 0.25, "grid_color": [10, 20, 30]}
    viewer |= {"pick_band_m": 0.03, "pick_px_mouse": 4, "pick_px_pen": 6, "pick_px_touch": 12}
    data = {**CUBE_CONFIG, "marker": EXPORT_MARKERS, "viewer": viewer}
    data["stage"] = [
        {"base": "B", "moving": "C", "reveal": ["A"], "threshold_mm": 20.0, "hint": "選ぶ", "cleared": "済み"}
    ]
    return parse_config(data, tmp_path)


# 色のハートの印 t、反射強度だけの丸の印 i、中心の点のない星の印 s(B の色だけ持つ)。
_AT = {"center": [0, 0, 0], "direction_deg": 0, "depth_m": 0.1, "visible_in": ["B"]}
SHAPE_MARKERS = [
    {**_AT, "name": "t", "shape": "heart", "size_m": 0.3, "color": [1, 2, 3]},
    {**_AT, "name": "i", "shape": "circle", "radius_m": 0.1, "intensity": 250},
    {**_AT, "name": "s", "shape": "star", "size_m": 0.2, "color": {"B": [4, 5, 6]}, "center_point": False},
]
# 印ごと・スキャンごとの、塗った点の反射強度の中央値(painted_scans が、この中央値になるように塗る)。
EXPORT_MEDIANS = {("a", "B"): 100, ("a", "C"): 110, ("b", "B"): 120, ("c", "B"): 130, ("d", "B"): 140, ("d", "C"): 150}


def painted_scans(fresh_scans, markers):
    """中心の点のある (印, スキャン) ごとに、別々の9点を、印の色と、中央値が EXPORT_MEDIANS の反射強度で塗ったスキャン。

    反射強度は 中央値-4 〜 中央値+4 の9通りで、いちばん上の点だけ 255 にする(平均では中央値にならない)。
    """
    by_name = {s.name: s for s in fresh_scans}
    colors = {m["name"]: m["color"] for m in markers}
    for row, ((name, scan_name), median) in enumerate(EXPORT_MEDIANS.items()):
        rows = slice(9 * row, 9 * row + 9)
        by_name[scan_name].colors[rows] = colors[name]
        by_name[scan_name].intensity[rows] = [*range(median - 4, median + 4), 255]
    return fresh_scans


def test_manifest_has_stages_point_scale_and_centers_in_coordinate_order_without_saying_which_is_real(
    tmp_path, fresh_scans
):
    # FR3.2、FR4.2、FR4.3、FR15、NFR2: 段と大きさは設定のまま。中心の点はスキャンごとに、座標の順(設定の順ではない)で持つ。
    # 本物にもダミーにも同じ形の中心の点が付き、本物かダミーか、印の名前は、キーにも値にも出ない。
    # 反射強度の表示で描く値(intensity)は、色の印では、そのスキャンで塗った点の反射強度の中央値。
    write_scans(painted_scans(fresh_scans, EXPORT_MARKERS), tmp_path, export_config(tmp_path), EXPORT_CENTERS)
    text = (tmp_path / "manifest.json").read_text(encoding="utf-8")
    manifest = json.loads(text)
    assert set(manifest) == {"scans", "stages", "center_point_scale", "scan_gap_m", "grid", "pick"}
    assert manifest["pick"] == {"band_m": 0.03, "px": {"mouse": 4, "pen": 6, "touch": 12}}
    assert manifest["grid"] == {"size_m": 4.0, "step_m": 0.25, "color": [10, 20, 30]}
    assert manifest["stages"] == [
        {
            "base": "B",
            "moving": "C",
            "reveal": ["A"],
            "threshold_mm": 20.0,
            "hint": "選ぶ",
            "cleared": "済み",
            "intensity_switch": False,
            "title": "",
            "notice": "",
        }
    ]
    assert (manifest["center_point_scale"], manifest["scan_gap_m"]) == (2.5, 0.8)
    assert all(set(s) == {"name", "file", "count", "offsets", "centers"} for s in manifest["scans"])
    assert all(set(c) == {"position", "color", "intensity", "match"} for s in manifest["scans"] for c in s["centers"])
    assert not re.search(r"dummy|real|本物|ダミー", text)
    centers = {s["name"]: s["centers"] for s in manifest["scans"]}
    assert centers["A"] == []
    assert centers["B"] == [
        {"position": [0.2, 0.5, 0.0], "color": [9, 9, 9], "intensity": 120, "match": "color"},
        {"position": [0.3, 0.0, 0.0], "color": [1, 2, 3], "intensity": 100, "match": "color"},
        {"position": [0.4, 1.0, 0.0], "color": [7, 8, 9], "intensity": 140, "match": "color"},
        {"position": [0.5, 0.0, 0.0], "color": [4, 5, 6], "intensity": 130, "match": "color"},
    ]
    assert centers["C"] == [
        {"position": [0.1, 0.0, 0.0], "color": [1, 2, 3], "intensity": 110, "match": "color"},
        {"position": [0.6, 1.0, 0.0], "color": [7, 8, 9], "intensity": 150, "match": "color"},
    ]


def test_manifest_gives_an_intensity_only_marker_each_scanners_own_base_color_and_the_set_intensity(
    tmp_path, cube_scans
):
    # FR3.2: 反射強度だけの印の中心の点は、そのスキャンのスキャナのベース色と、決めた反射強度で、match は "intensity"。
    scanners = [{**s, "color": c} for s, c in zip(CUBE_CONFIG["scanner"], ([1, 1, 1], [10, 20, 30], [40, 50, 60]))]
    marker = {**SHAPE_MARKERS[1], "visible_in": ["B", "C"]}
    config = parse_config({**CUBE_CONFIG, "scanner": scanners, "marker": [marker]}, tmp_path)
    centers = {"i": {"B": np.array([0.2, 0.0, 0.0]), "C": np.array([0.3, 0.0, 0.0])}}
    write_scans(cube_scans, tmp_path, config, centers)
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert {s["name"]: s["centers"] for s in manifest["scans"]} == {
        "A": [],
        "B": [{"position": [0.2, 0.0, 0.0], "color": [10, 20, 30], "intensity": 250, "match": "intensity"}],
        "C": [{"position": [0.3, 0.0, 0.0], "color": [40, 50, 60], "intensity": 250, "match": "intensity"}],
    }


def test_ground_truth_has_markers_with_painted_counts_and_the_real_pairs_of_each_stage(tmp_path, cube_scans):
    # FR5、FR5.1: 印ごとに本物かダミーか・塗った点数・中心の点。段ごとに、基準と動かすの両方に写る本物の印の名前だけ
    # (片方にだけ写る本物 c と、両方に写るダミー d は、組にならない)。
    path = tmp_path / "out" / "ground_truth.json"
    write_ground_truth(cube_scans, export_config(tmp_path), EXPORT_COUNTS, EXPORT_CENTERS, path, {})
    truth = json.loads(path.read_text(encoding="utf-8"))
    markers = {m["name"]: m for m in truth["markers"]}
    assert list(markers) == ["a", "b", "c", "d"]
    assert [m["dummy"] for m in markers.values()] == [False, True, False, True]
    assert markers["a"]["painted"] == {"A": 0, "B": 30, "C": 25} and markers["a"]["visible_in"] == ["B", "C"]
    assert markers["a"]["centers"] == {"B": [0.3, 0.0, 0.0], "C": [0.1, 0.0, 0.0]}
    assert markers["b"]["centers"] == {"B": [0.2, 0.5, 0.0]}
    assert markers["b"]["colors"] == {"A": [9, 9, 9], "B": [9, 9, 9], "C": [9, 9, 9]}  # 配列の色は、全スキャンで同じ
    assert markers["a"]["center"] == [0.0, 0.0, 0.0] and markers["a"]["size_m"] == 0.2
    assert truth["stages"] == [{"base": "B", "moving": "C", "real_markers": ["a"]}]


def test_ground_truth_markers_have_shape_size_per_scan_colors_intensity_and_center_point(tmp_path, cube_scans):
    # FR11: 印ごとに、形、大きさ、スキャンごとの色、反射強度(反射強度だけの印だけ)、中心の点の有無。
    path = tmp_path / "t.json"
    config = parse_config({**CUBE_CONFIG, "marker": SHAPE_MARKERS}, tmp_path)
    nothing = {m["name"]: {} for m in SHAPE_MARKERS}
    write_ground_truth(cube_scans, config, nothing, nothing, path, {})
    truth = {m["name"]: m for m in json.loads(path.read_text(encoding="utf-8"))["markers"]}
    assert (truth["t"]["shapes"], truth["t"]["size_m"], truth["t"]["colors"]) == (
        {"B": "heart"},
        0.3,
        {name: [1, 2, 3] for name in "ABC"},
    )
    assert truth["t"]["intensity"] is None and truth["t"]["center_point"] is True
    assert (truth["i"]["size_m"], truth["i"]["colors"], truth["i"]["intensity"]) == (0.2, {}, 250)
    assert truth["s"]["colors"] == {"B": [4, 5, 6]} and truth["s"]["center_point"] is False


def test_ground_truth_markers_have_the_shape_of_each_scan_they_show_in(tmp_path, cube_scans):
    # FR1.3、FR11: 正解ファイルの印に、写るスキャンごとの形(shapes)。1つの形は、写るスキャンのすべてでその形。
    # 1つの形(shape)は書かない(♠の場所の正解に shape: spade とあると、Sでは♥なのに♠と読めてしまう)。
    both = {"visible_in": ["B", "C"]}
    table = {**_AT, **both, "name": "u", "shape": {"B": "spade", "C": "heart"}, "size_m": 0.3, "color": [7, 7, 7]}
    markers = [*SHAPE_MARKERS, table, {**SHAPE_MARKERS[0], **both, "name": "w", "color": [8, 8, 8]}]
    config = parse_config({**CUBE_CONFIG, "marker": markers}, tmp_path)
    path = tmp_path / "t.json"
    nothing = {m["name"]: {} for m in markers}
    write_ground_truth(cube_scans, config, nothing, nothing, path, {})
    truth = {m["name"]: m for m in json.loads(path.read_text(encoding="utf-8"))["markers"]}
    assert truth["u"]["shapes"] == {"B": "spade", "C": "heart"}
    assert all("shape" not in marker for marker in truth.values())
    assert truth["w"]["shapes"] == {"B": "heart", "C": "heart"}
    assert truth["t"]["shapes"] == {"B": "heart"} and truth["s"]["shapes"] == {"B": "star"}


def test_binary_and_manifest_match_the_documented_layout_and_excluded_files_use_the_same_form(tmp_path):
    # 位置 float32x3xN、色 uint8x3xN、反射強度 uint8xN の順。manifest にバイト位置を持つ。
    target = two_boxes_target()
    result = scan(build_scene(target), target, pose((0.0, 0.5, 5.0), name="Red"), 1.0, 0.0, np.random.default_rng(0))
    kept, excluded = split_by_objects(result, target.object_ids(["front"]))
    write_scans([kept], tmp_path / "site", export_config(tmp_path), EXPORT_CENTERS)
    write_excluded([excluded], tmp_path / "out")
    for directory, manifest_name, expected, file_name in (
        (tmp_path / "site", "manifest.json", kept, "scan_Red.bin"),
        (tmp_path / "out", "reindeer_manifest.json", excluded, "reindeer_Red.bin"),
    ):
        written = read_scans(directory, manifest_name)["Red"]
        assert written["file"] == file_name
        assert written["count"] == len(expected.points) > 0
        assert np.allclose(written["points"], expected.points, atol=1e-5)
        assert np.array_equal(written["colors"], expected.colors)
        assert np.array_equal(written["intensity"], expected.intensity)


def test_excluded_files_are_written_with_zero_points_when_nothing_was_dropped(tmp_path):
    # R-06: 0点のときも、空のファイルと点数0を書く。
    target = two_boxes_target()
    result = scan(build_scene(target), target, pose((0.0, 0.5, 5.0), name="Red"), 1.0, 0.0, np.random.default_rng(0))
    _, nothing = split_by_objects(result, [])
    write_excluded([nothing], tmp_path)
    assert (tmp_path / "reindeer_Red.bin").read_bytes() == b""
    manifest = json.loads((tmp_path / "reindeer_manifest.json").read_text(encoding="utf-8"))
    assert manifest["scans"][0]["count"] == 0 and manifest["scans"][0]["file"] == "reindeer_Red.bin"


def test_write_reports_an_unwritable_destination(tmp_path):
    target = box_target()
    result = scan(build_scene(target), target, pose((0.0, 0.5, 3.0), name="Red"), 5.0, 0.0, np.random.default_rng(0))
    blocker = tmp_path / "file"
    blocker.write_text("x")
    config = export_config(tmp_path)
    with pytest.raises(ExportError, match="書き出せません"):
        write_scans([result], blocker / "sub", config, EXPORT_CENTERS)
    with pytest.raises(ExportError, match="書き出せません"):
        write_ground_truth([result], config, EXPORT_COUNTS, EXPORT_CENTERS, blocker / "t.json", {})
    with pytest.raises(ExportError, match="書き出せません"):
        write_excluded([result], blocker / "sub")


# ---- 印(合成した箱) ----

CUBE_CONFIG = {
    "seed": 3,
    "object": {"mesh": "cube.obj", "length_m": 1.0},
    "scan": {"angular_step_deg": 0.25, "jitter_deg": 0.0},
    "stage": [{"base": "B", "moving": "C", "reveal": [], "threshold_mm": 20.0, "hint": "", "cleared": ""}],
    "scanner": [
        {"name": "A", "azimuth_deg": 0, "distance_m": 3.0, "height_m": 0.5, "color": [200, 200, 200]},
        {"name": "B", "azimuth_deg": 45, "distance_m": 3.0, "height_m": 0.5, "color": [200, 200, 200]},
        {"name": "C", "azimuth_deg": 90, "distance_m": 3.0, "height_m": 0.5, "color": [200, 200, 200]},
    ],
}


def box_obj(name, size, offset, first_vertex):
    """直方体を o の行つきの OBJ の文字列にする(頂点の番号は first_vertex から)。"""
    box = o3d.geometry.TriangleMesh.create_box(*size).translate(offset)
    lines = [f"o {name}"] + [f"v {x} {y} {z}" for x, y, z in np.asarray(box.vertices)]
    lines += [f"f {a + first_vertex} {b + first_vertex} {c + first_vertex}" for a, b, c in np.asarray(box.triangles)]
    return "\n".join(lines) + "\n"


def test_generate_stops_when_excluding_leaves_no_points(tmp_path):
    # FR4: スキャナから見えるのが手前の壁(外す物)だけなら、残る点がないので止まる。
    # 奥の小さな箱は、高い壁の真後ろに隠れている。いちばん長い辺は4なので、倍率は1。
    obj = box_obj("back", (0.5, 0.5, 0.5), (-0.25, 0.0, -1.0), 1) + box_obj(
        "wall", (4.0, 2.0, 0.1), (-2.0, 0.0, 0.0), 9
    )
    (tmp_path / "walled.obj").write_text(obj, encoding="utf-8")
    data = {**CUBE_CONFIG, "object": {"mesh": "walled.obj", "length_m": 4.0, "exclude": ["wall"]}}
    data["scanner"] = CUBE_CONFIG["scanner"][1:]  # 方角45°と90°(壁の前)
    with pytest.raises(RuntimeError, match="スキャン B: 外す物を除くと、点が1つも残りません"):
        generate(parse_config(data, tmp_path))


def write_cube_config(tmp_path, visible_in):
    """立方体の +x の面に印1つを置く設定ファイル。印はスキャナ A(0°)と B(45°)に写り、C(90°。面の裏側)には写らない。"""
    # [finale] のテクスチャを引けるように、どの頂点にも同じUVを付ける(答えのあとに出す点は、外す物がないので0点)。
    obj = re.sub(
        r"^f (\d+) (\d+) (\d+)$",
        r"f \1/1 \2/1 \3/1",
        box_obj("cube", (1.0, 1.0, 1.0), (-0.5, 0.0, -0.5), 1),
        flags=re.MULTILINE,
    )
    (tmp_path / "cube.obj").write_text("vt 0.5 0.5\n" + obj, encoding="utf-8")
    Image.fromarray(solid_texture()).save(tmp_path / "cube.png")
    scanners = "".join(
        f'[[scanner]]\nname="{name}"\nazimuth_deg={azimuth}\ndistance_m=3\nheight_m=0.5\ncolor=[200,200,200]\n'
        for name, azimuth in (("A", 0), ("B", 45), ("C", 90))
    )
    path = tmp_path / "config.toml"
    path.write_text(
        # 立方体の面を正面から見ると、自然な反射強度が 204(0.8 × 255)になるので、境の値は 255 にする。
        'seed = 3\nbright_intensity_min = 255\n[object]\nmesh = "cube.obj"\nlength_m = 1.0\n'
        "[scan]\nangular_step_deg = 0.5\njitter_deg = 0.0\n"
        '[[stage]]\nbase = "B"\nmoving = "C"\nreveal = []\nthreshold_mm = 20.0\nhint = ""\ncleared = ""\n'
        '[[marker]]\nname = "red"\nshape = "circle"\ncenter = [0.5, 0.5, 0.0]\nradius_m = 0.1\n'
        f"direction_deg = 0.0\ndepth_m = 0.05\ncolor = [230, 25, 75]\nvisible_in = {json.dumps(visible_in)}\n{scanners}"
        + finale_toml("cube.png"),
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize(
    ("visible_in", "scan_name"),
    [
        (["A", "B", "C"], "C"),
        (["A"], "B"),
    ],  # 写らないスキャン C が写るはずになっている / 写る B が写らないはずになっている
)
def test_generate_and_cli_stop_when_a_marker_shows_differently_from_visible_in(tmp_path, capsys, visible_in, scan_name):
    # FR3.4: 期待が合わない印があると、generate は止まり、コマンドは1を返して何も書かない。
    path = write_cube_config(tmp_path, visible_in)
    with pytest.raises(MarkerPlacementError, match=rf"red.*{scan_name}"):
        generate(load_config(path))
    argv = ["--config", str(path), "--out", str(tmp_path / "site"), "--ground-truth", str(tmp_path / "out" / "t.json")]
    assert main(argv) == 1
    assert re.search(rf"エラー.*red.*{scan_name}", capsys.readouterr().err)
    assert not (tmp_path / "site").exists() and not (tmp_path / "out").exists()


def test_cli_writes_center_points_and_marker_color_when_visibility_matches(tmp_path):
    # FR3.4、FR4.2: 期待が合う印は、manifest にスキャンごとの中心の点が入り、バイナリに印の色が入る。
    path = write_cube_config(tmp_path, ["A", "B"])
    code = main(
        ["--config", str(path), "--out", str(tmp_path / "site"), "--ground-truth", str(tmp_path / "out" / "t.json")]
    )
    assert code == 0
    manifest = json.loads((tmp_path / "site" / "manifest.json").read_text(encoding="utf-8"))
    centers = {s["name"]: s["centers"] for s in manifest["scans"]}
    assert [len(centers[n]) for n in "ABC"] == [1, 1, 0]
    assert centers["A"][0]["color"] == [230, 25, 75]
    scans = read_scans(tmp_path / "site", "manifest.json")
    painted = {n: int(np.all(scans[n]["colors"] == (230, 25, 75), axis=1).sum()) for n in "ABC"}
    assert painted["A"] >= 12 and painted["B"] >= 12 and painted["C"] == 0


RED = (230, 25, 75)
FACE_MARKER = MarkerSpec(  # 立方体の +x の面(x = 0.5)に、方角0°(+x の側)から見て円を型抜きする
    name="red",
    shape="circle",
    center=(0.5, 0.5, 0.0),
    size_m=0.2,
    direction_deg=0.0,
    depth_m=0.05,
    colors=dict.fromkeys("ABC", RED),
    dummy=False,
    visible_in=("A", "B"),
)


def scan_cube(views):
    """立方体を、(名前, 方角)ごとに見たスキャン。ヨーは30°ずつ回してある。"""
    target = box_target()
    scene = build_scene(target)
    rng = np.random.default_rng(0)
    return [
        scan(
            scene,
            target,
            pose((3 * np.cos(np.radians(azimuth)), 0.5, 3 * np.sin(np.radians(azimuth))), yaw_deg=30.0, name=name),
            0.5,
            0.0,
            rng,
        )
        for name, azimuth in views
    ]


@pytest.fixture(scope="module")
def cube_scans():
    """立方体を、方角0°(A)、20°(B)、180°(C。裏側)から見たスキャン。"""
    return scan_cube((("A", 0.0), ("B", 20.0), ("C", 180.0)))


def copy_scans(scans):
    return [dataclasses.replace(s, colors=s.colors.copy(), intensity=s.intensity.copy()) for s in scans]


@pytest.fixture
def fresh_scans(cube_scans):
    """色と反射強度を塗り替えても元に戻る、スキャンの写し。"""
    return copy_scans(cube_scans)


def painted_mask(scan_result, color):
    return np.all(scan_result.colors == color, axis=1)


# 立方体の +z の面(z = 0.5)に、方角90°(+z の側)から見て円を型抜きする。見えるのは D(90°)で、A は面の裏側。
Z_FACE_MARKER = dataclasses.replace(
    FACE_MARKER, center=(0.0, 0.5, 0.5), direction_deg=90.0, colors=dict.fromkeys("AD", RED), visible_in=("D",)
)


@pytest.mark.parametrize(
    ("marker", "views", "seen_by", "hidden_from"),
    [
        (FACE_MARKER, (("A", 0.0), ("B", 20.0), ("C", 180.0)), ("A", "B"), "C"),
        (Z_FACE_MARKER, (("A", 0.0), ("D", 90.0)), ("D",), "A"),
    ],
    ids=["+x face", "+z face"],
)
def test_paint_markers_paints_only_inside_the_circle_and_counts_every_scan(marker, views, seen_by, hidden_from):
    # FR2.1、FR2.2: 方角ごとに、面の上の円の内側だけ塗る。見えるスキャンで数え、裏側のスキャン(型抜きの枠に点がない)は0。
    scans = scan_cube(views)
    counts = paint_markers([marker], scans)[marker.name]
    assert counts[hidden_from] == 0 and all(counts[name] > 20 for name in seen_by)
    for s in scans:
        painted = painted_mask(s, RED)
        assert painted.sum() == counts[s.name]
        distance = np.linalg.norm(s.exact_world - marker.center, axis=1)
        assert (distance[painted] <= marker.size_m / 2).all()  # 円の外は塗らない
        assert painted[distance <= 0.95 * marker.size_m / 2].all()  # 円の内側は塗る(面の上なので3Dの距離でよい)


def test_paint_markers_paints_scans_outside_visible_in_too(fresh_scans):
    # FR2.2: visible_in は期待だけで、塗る相手は絞らない。期待から外れた B にも塗る。
    counts = paint_markers([dataclasses.replace(FACE_MARKER, visible_in=("A",))], fresh_scans)
    by_name = {s.name: s for s in fresh_scans}
    assert counts["red"]["B"] > 20
    assert painted_mask(by_name["B"], RED).sum() == counts["red"]["B"]


def test_paint_markers_stops_when_two_markers_paint_the_same_point(fresh_scans):
    # 重なると、あとの印が点を上書きして、数と中心の点が食い違う。どの印とどの印かを名前で示して止まる。
    other = dataclasses.replace(FACE_MARKER, name="blue", colors=dict.fromkeys("ABC", (1, 2, 3)))
    with pytest.raises(MarkerPlacementError, match=r"red.*blue"):
        paint_markers([FACE_MARKER, other], fresh_scans)


def test_paint_markers_skips_points_outside_the_depth_range(fresh_scans):
    # FR2.1: 中心が面から0.3 m奥にあり、奥行き0.05 m では、面の点は範囲の外。
    deep = dataclasses.replace(FACE_MARKER, center=(0.2, 0.5, 0.0))
    counts = paint_markers([deep], fresh_scans)
    assert counts["red"] == {"A": 0, "B": 0, "C": 0}
    assert not any(painted_mask(s, RED).any() for s in fresh_scans)


# 形ごとの、型抜きの枠(差し渡しを2とした座標。横と高さが -1〜1)の中(True)と外(False)の点。
# 形の式の境から離れた所を選んだ。どの形も、ほかのどの形とも、どれかの点で見分けられる(下のテストで確かめる)。
SHAPE_PROBES = {
    "circle": [((0.6, 0.6), True), ((0.8, 0.8), False), ((-0.9, -0.1), True), ((-0.75, -0.45), True)],
    "square": [((0.6, 0.6), True), ((0.8, 0.0), False)],
    "triangle": [((0.0, 0.5), True), ((0.7, 0.5), False), ((-0.55, 0.15), False), ((-0.7, -0.6), True)],
    "diamond": [((0.4, 0.2), True), ((0.6, 0.5), False), ((-0.8, -0.15), False), ((-0.1, -0.65), True)],
    "heart": [((0.0, -0.8), True), ((0.0, 0.95), False), ((-0.9, 0.3), True)],  # 下の先、上のくぼみ、左の山
    "spade": [((0.0, 0.8), True), ((0.6, -0.6), False), ((-0.65, 0.35), True), ((-0.8, 0.0), True)],  # 上の先、足の横
    "club": [((0.48, -0.15), True), ((0.8, 0.5), False), ((-0.8, -0.15), True), ((-0.65, 0.35), False)],
    "star": [((0.0, 0.6), True), ((0.7, 0.7), False), ((0.0, -0.6), False)],  # 上の角、角と角のあいだ、下の角のあいだ
}


def test_shape_probes_tell_every_shape_from_every_other_shape():
    # 形の表を別の形に取り違えても、下の塗り方のテストが落ちるように、点の選び方を確かめる。
    assert set(SHAPE_PROBES) == set(SHAPES)
    for shape, probes in SHAPE_PROBES.items():
        for other in set(SHAPES) - {shape}:
            assert any(bool(SHAPES[other](x, y)) != inside for (x, y), inside in probes), (shape, other)


@pytest.mark.parametrize("shape", SHAPE_PROBES)
def test_paint_markers_paints_inside_each_shape_and_not_outside(fresh_scans, shape):
    # FR1.1: 形ごとに、型抜きの枠の中の点は塗り、外の点は塗らない。+x の面の中心(0.5, 0.5, 0)から、横は -z の向き。
    marker = dataclasses.replace(FACE_MARKER, shape=shape, size_m=0.8)
    counts = paint_markers([marker], fresh_scans)
    scan_a = fresh_scans[0]
    painted = painted_mask(scan_a, RED)
    assert painted.sum() == counts["red"]["A"] > 12
    for (x, y), inside in SHAPE_PROBES[shape]:
        distance = np.linalg.norm(scan_a.exact_world - [0.5, 0.5 + y * 0.4, -x * 0.4], axis=1)
        assert distance.min() < 0.03  # 調べる場所に、スキャンの点がある
        assert painted[distance.argmin()] == inside, (x, y)


def test_paint_markers_paints_each_scan_in_the_shape_of_that_scan(fresh_scans):
    # FR1.3: スキャンごとの形の表のとおり、そのスキャンの形の内側だけを塗る(同じ場所の印が、A は四角、B はひし形になる)。
    # 1つの形で塗った結果と、スキャンごとに同じ点になる。
    shapes = {"A": "square", "B": "diamond"}
    reference = {}
    for scan_name, shape in shapes.items():
        copies = copy_scans(fresh_scans)
        paint_markers([dataclasses.replace(FACE_MARKER, shape=shape, size_m=0.8)], copies)
        reference[scan_name] = painted_mask(next(s for s in copies if s.name == scan_name), RED)
    marker = dataclasses.replace(FACE_MARKER, shape="square", shapes=shapes, size_m=0.8)
    counts = paint_markers([marker], fresh_scans)["red"]
    by_name = {s.name: s for s in fresh_scans}
    for scan_name in shapes:
        painted = painted_mask(by_name[scan_name], RED)
        assert np.array_equal(painted, reference[scan_name]), scan_name
        assert painted.sum() == counts[scan_name] > 12
    assert counts["A"] != counts["B"]  # 形が違うので、塗った点の数も違う


def test_paint_markers_paints_a_scan_outside_the_shape_table_in_the_default_shape(fresh_scans):
    # FR1.3: 表にないスキャン(B)にも点があれば、既定の形(visible_in の最初のスキャン A の形)で塗る。
    # 既定の形は丸でない(ひし形)ので、丸で塗る取り違えと見分けられる。
    by_shape = {}
    for shape in ("diamond", "circle"):
        copies = copy_scans(fresh_scans)
        paint_markers([dataclasses.replace(FACE_MARKER, shape=shape, size_m=0.8)], copies)
        by_shape[shape] = painted_mask(next(s for s in copies if s.name == "B"), RED)
    assert by_shape["diamond"].sum() > 12 and not np.array_equal(by_shape["diamond"], by_shape["circle"])
    marker = dataclasses.replace(FACE_MARKER, shape="diamond", shapes={"A": "diamond"}, visible_in=("A",), size_m=0.8)
    counts = paint_markers([marker], fresh_scans)["red"]
    painted = painted_mask(next(s for s in fresh_scans if s.name == "B"), RED)
    assert np.array_equal(painted, by_shape["diamond"]) and painted.sum() == counts["B"]


def test_paint_markers_paints_each_scan_in_its_own_color(fresh_scans):
    # FR2、FR2.1: スキャンごとの色で塗る。A は赤、B は緑。
    green = (60, 180, 75)
    counts = paint_markers([dataclasses.replace(FACE_MARKER, colors={"A": RED, "B": green})], fresh_scans)
    scan_a, scan_b = fresh_scans[:2]
    assert painted_mask(scan_a, RED).sum() == counts["red"]["A"] > 0
    assert painted_mask(scan_b, green).sum() == counts["red"]["B"] > 0
    assert not painted_mask(scan_a, green).any() and not painted_mask(scan_b, RED).any()


def test_paint_markers_with_an_intensity_only_marker_paints_the_same_points_but_only_their_intensity(fresh_scans):
    # FR3.1: 反射強度だけの印は、色の印と同じ点に、色を変えず、反射強度だけを決めた値にする。ほかの点は変えない。
    original = copy_scans(fresh_scans)
    by_color = copy_scans(fresh_scans)
    counts = paint_markers([FACE_MARKER], by_color)
    paint_markers([dataclasses.replace(FACE_MARKER, colors={}, intensity=200)], fresh_scans)
    for s, before, colored in zip(fresh_scans, original, by_color, strict=True):
        painted = painted_mask(colored, RED)
        assert painted.sum() == counts["red"][s.name]
        assert np.array_equal(s.colors, before.colors)
        assert (s.intensity[painted] == 200).all()
        assert np.array_equal(s.intensity[~painted], before.intensity[~painted])
    assert counts["red"]["A"] > 20 and counts["red"]["B"] > 20


def test_check_visibility_accepts_the_expected_scans_and_names_the_mismatch():
    # FR3.4: 写るはずのスキャンで最低数以上、それ以外で0点。違えば、印と、スキャンと、点数を示して止まる。
    counts = {"red": {"A": 30, "B": 12, "C": 0}}
    check_visibility([FACE_MARKER], counts, 12)  # 境目:ちょうど12点は写っている
    with pytest.raises(MarkerPlacementError, match=r"red.*B.*11"):  # 少ない
        check_visibility([FACE_MARKER], {"red": {"A": 30, "B": 11, "C": 0}}, 12)
    with pytest.raises(MarkerPlacementError, match=r"red.*C に 1 点"):  # 境目:写らないはずのスキャンに1点だけでも止まる
        check_visibility([FACE_MARKER], {"red": {"A": 30, "B": 12, "C": 1}}, 12)
    second = dataclasses.replace(FACE_MARKER, name="blue")  # 1つ目が合っていて、2つ目だけ食い違う
    counts = {"red": {"A": 30, "B": 12, "C": 0}, "blue": {"A": 30, "B": 11, "C": 0}}
    with pytest.raises(MarkerPlacementError, match=r"blue.*B.*11"):
        check_visibility([FACE_MARKER, second], counts, 12)


def test_check_bright_intensity_stops_at_a_point_at_or_over_the_limit_and_names_the_scan(fresh_scans):
    # FR3.3、AC2: 反射強度でだけ見える印と鼻を塗る前に、ほかの点が最も明るい色になる値(境の値)に届いていないことを確かめる。
    # 境目:境の値の1つ下は通り、境の値ちょうどで止まる。
    scan_b = fresh_scans[1]
    for s in fresh_scans:
        s.intensity[:] = 100
    scan_b.intensity[7] = 203
    check_bright_intensity(fresh_scans, 204, -1)
    scan_b.intensity[7] = 204
    with pytest.raises(MarkerPlacementError, match=r"スキャン B.*204.*1 点"):
        check_bright_intensity(fresh_scans, 204, -1)
    # 鼻の点(物の番号が鼻の番号)は、自然な反射強度が明るくても数えない。
    scan_b.object_ids[7] = 5
    check_bright_intensity(fresh_scans, 204, 5)


def test_paint_markers_stops_when_a_mark_would_paint_a_nose_point(fresh_scans):
    # FR7: 印の型抜きが、残した鼻の点にかかると、印の色や反射強度が鼻の点を上書きするので止まる。
    scan_a = fresh_scans[0]
    scan_a.object_ids[:] = 5  # A の点を全部、鼻の点とみなす(印はA に写る)
    with pytest.raises(MarkerPlacementError, match=r"鼻.*印 red.*スキャン A"):
        paint_markers([FACE_MARKER], fresh_scans, 5)
    paint_markers([FACE_MARKER], fresh_scans, 6)  # 鼻の番号が違えば、塗れる


def test_center_points_are_in_scanner_coordinates_and_only_for_scans_that_got_paint(cube_scans):
    # FR4.1: 塗られたスキャンだけに、中心を、そのスキャンの座標に直した点を付ける(正解の変換で戻すと中心になる)。
    # 境目:1点だけ塗られたスキャン(A)も含み、0点のスキャン(C)は含まない。
    counts = {"red": {"A": 1, "B": 30, "C": 0}}
    centers = center_points([FACE_MARKER], counts, cube_scans)
    assert set(centers["red"]) == {"A", "B"}
    by_name = {s.name: s for s in cube_scans}
    for name, position in centers["red"].items():
        world = by_name[name].pose.rotation @ position + by_name[name].pose.position
        assert np.allclose(world, FACE_MARKER.center, atol=1e-9)


def test_center_points_leave_out_a_marker_without_a_center_point(cube_scans):
    # FR4: center_point = false の印(星)は、塗られていても中心の点を返さない。ほかの印には影響しない。
    star = dataclasses.replace(FACE_MARKER, name="star", shape="star", center_point=False)
    counts = {"red": {"A": 10, "B": 30, "C": 0}, "star": {"A": 10, "B": 30, "C": 0}}
    centers = center_points([FACE_MARKER, star], counts, cube_scans)
    assert centers["star"] == {} and set(centers["red"]) == {"A", "B"}
