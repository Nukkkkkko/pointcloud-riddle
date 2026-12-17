"""トナカイの鼻(モデルの読み込み mesh.py、スキャンの分け方 cli.py、写り方の確かめ markers.py、書き出し)のテスト。

小さなモデルで確かめる。床(物 floor)の上に立方体(物 deer。外す物)が立ち、立方体の +x の面の2つの三角形のうち、
1つだけが赤、もう1つは白のテクスチャを指す。モデルは半分の大きさで書き、設定の length_m で2倍に拡大する
(箱は拡大後の座標で決めるので、拡大の前に鼻を探すと、どのテストも止まる)。
スキャナ A(方角0°)と B(45°)は、高さ5mから見下ろして +x の面を見る(ふつうの点の反射強度が小さくなる)。
C(90°)からは、+x の面は裏側で見えない。
"""

import json
import re
import tomllib
from types import SimpleNamespace

import numpy as np
import open3d as o3d
import pytest
from helpers import finale_toml, split_texture
from PIL import Image

from pcgen.cli import generate, main
from pcgen.config import parse_config
from pcgen.markers import MarkerPlacementError, check_nose, free_marker_intensities
from pcgen.mesh import MeshError, load_target

BASE_COLOR = [200, 200, 200]
NOSE_INTENSITY = 250
SCALE = 2.0  # length_m(3.0)を、モデルの一番長い辺(1.5)で割った倍率
NOSE_TOML = f"""
seed = 3
[object]
mesh = "nose.obj"
length_m = 3.0
exclude = ["deer"]
[scan]
angular_step_deg = 0.5
jitter_deg = 0.0
[[stage]]
base = "B"
moving = "C"
reveal = []
threshold_mm = 20.0
hint = ""
cleared = ""
[nose]
object = "deer"
texture = "nose.png"
box_min = [0.4, 0.0, -0.6]
box_max = [0.6, 1.2, 0.6]
color_min = [200, 0, 0]
color_max = [255, 60, 60]
scans = ["B"]
intensity = {NOSE_INTENSITY}
[[scanner]]
name = "A"
azimuth_deg = 0
distance_m = 3.0
height_m = 5.0
color = {BASE_COLOR}
[[scanner]]
name = "B"
azimuth_deg = 45
distance_m = 3.0
height_m = 5.0
color = {BASE_COLOR}
[[scanner]]
name = "C"
azimuth_deg = 90
distance_m = 3.0
height_m = 5.0
color = {BASE_COLOR}
"""


def write_model(tmp_path, floor_name="floor", uv=True, red_floor=False, texture=True):
    """半分の大きさのモデル(nose.obj)とテクスチャ(nose.png。上の画素が赤、下が白)を書く。

    拡大後の、赤の三角形の3頂点 (3, 3) を返す。red_floor なら、床の物に、箱に入る赤い小さな三角形(高さ0.15)を足す。
    """
    floor = o3d.geometry.TriangleMesh.create_box(1.5, 0.05, 1.5).translate((-0.75, 0.0, -0.75))
    deer = o3d.geometry.TriangleMesh.create_box(0.5, 0.5, 0.5).translate((-0.25, 0.05, -0.25))
    deer_vertices, deer_triangles = np.asarray(deer.vertices), np.asarray(deer.triangles)
    face = [i for i, t in enumerate(deer_triangles) if np.all(deer_vertices[t][:, 0] == 0.25)]
    lines = ["vt 0.5 0.75", "vt 0.5 0.25"] if uv else []  # 1 が赤、2 が白
    # 立方体(x が 0.25 まで)の外の、床の上の赤い三角形。中心 (0.55, 0.15, 0.23) は拡大後の箱に入る。
    mat = [(0.26, 0.075, 0.1), (0.29, 0.075, 0.1), (0.275, 0.075, 0.15)] if red_floor else []
    first = 1
    for name, mesh, red_index, extra in ((floor_name, floor, None, mat), ("deer", deer, face[0], [])):
        triangles = [(t, 2 if i != red_index else 1) for i, t in enumerate(np.asarray(mesh.triangles) + first)]
        vertices = [*map(tuple, np.asarray(mesh.vertices)), *extra]
        if extra:
            triangles.append((np.array([first + len(mesh.vertices) + k for k in range(3)]), 1))
        lines.append(f"o {name}")
        lines += [f"v {x} {y} {z}" for x, y, z in vertices]
        lines += [
            "f " + " ".join(f"{v}/{texture_index}" if uv else str(v) for v in t) for t, texture_index in triangles
        ]
        first += len(vertices)
    (tmp_path / "nose.obj").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if texture:
        Image.fromarray(split_texture(bottom=(255, 255, 255))).save(tmp_path / "nose.png")
    return SCALE * deer_vertices[deer_triangles[face[0]]]


def nose_config(tmp_path, nose=None, **top):
    data = tomllib.loads(NOSE_TOML)
    data["nose"] |= nose or {}
    return parse_config(data | top, tmp_path)


def on_triangle(points, triangle):
    """+x の面の上の点が、三角形(同じ面の上の3頂点)の内側か。(y, z) の座標で重心座標を取る。"""
    a, b, c = triangle[:, 1:]
    weights = np.linalg.solve(np.column_stack([b - a, c - a]), (points[:, 1:] - a).T).T
    return (weights >= -1e-6).all(axis=1) & (weights.sum(axis=1) <= 1 + 1e-6)


def above_floor(scan_result):
    """床(高さ0.1)の上の点。この小さなモデルでは、立方体の点と、鼻の点。"""
    return scan_result.exact_world[:, 1] > 0.101


def test_only_red_triangles_in_the_box_are_kept_as_the_nose_in_the_listed_scans_only(tmp_path):
    # FR7、FR7.1、FR7.2、FR7.4: B には赤い三角形の点だけが、ベース色のまま、決めた反射強度で残る(白い三角形の点は外す)。
    # A にも赤い三角形は写るが、残すスキャンではないので、外した点に入る。残した B の鼻の点は、外した点に入らない。
    red = write_model(tmp_path)
    kept, excluded, _, _, nose_counts, _ = generate(nose_config(tmp_path))
    kept, excluded = ({s.name: s for s in scans} for scans in (kept, excluded))
    nose_b = above_floor(kept["B"])
    assert nose_b.sum() == nose_counts["B"] > 12
    assert on_triangle(kept["B"].exact_world[nose_b], red).all()
    assert (kept["B"].intensity[nose_b] == NOSE_INTENSITY).all()
    assert (kept["B"].colors[nose_b] == BASE_COLOR).all()
    assert not above_floor(kept["A"]).any() and not above_floor(kept["C"]).any()
    assert nose_counts == {"A": 0, "B": nose_counts["B"], "C": 0}
    face_a = excluded["A"].exact_world[np.abs(excluded["A"].exact_world[:, 0] - 0.5) < 1e-4]
    assert on_triangle(face_a, red).any()
    face_b = excluded["B"].exact_world[np.abs(excluded["B"].exact_world[:, 0] - 0.5) < 1e-4]
    assert len(face_b) > 0 and not on_triangle(face_b, red).any()


def test_the_nose_is_searched_after_scaling_in_the_common_coordinates(tmp_path):
    # 箱は拡大後の座標。モデルの座標のまま(x が 0.25)探すと、箱(x が 0.4 以上)に入らず、見つからない。
    red = write_model(tmp_path)
    config = nose_config(tmp_path)
    target = load_target(config.mesh_path, None, config.length_m, None, config.exclude, config.nose)
    nose = target.triangle_objects == target.object_names.index("nose")
    assert nose.sum() == 1
    vertices = np.asarray(target.mesh.vertices)[np.asarray(target.mesh.triangles)[nose][0]]
    assert np.allclose(np.sort(vertices, axis=0), np.sort(red, axis=0))


def test_a_red_triangle_of_another_object_in_the_box_is_not_the_nose(tmp_path):
    # FR7.1: 鼻は nose.object の三角形だけ。床の物の赤い三角形が箱に入っても、鼻にしない(反射強度は決めた値にならない)。
    write_model(tmp_path, red_floor=True)
    kept, *_ = generate(nose_config(tmp_path))
    scan_b = kept[1]
    on_mat = (np.abs(scan_b.exact_world[:, 1] - 0.15) < 1e-4) & (scan_b.exact_world[:, 0] > 0.51)
    assert on_mat.sum() > 0
    assert (scan_b.intensity[on_mat] != NOSE_INTENSITY).all()


@pytest.mark.parametrize(
    "nose",
    [
        {"box_max": [0.49, 1.2, 0.6]},  # 箱の上の端が、+x の面(x が 0.5)の手前
        {"box_min": [0.51, 0.0, -0.6], "box_max": [0.7, 1.2, 0.6]},  # 箱の下の端が、+x の面の奥
        {"color_max": [254, 60, 60]},  # 赤(255)が範囲の上の端を超える
        {"color_min": [200, 1, 0]},  # 赤(緑が0)が範囲の下の端に届かない
        {"color_min": [0, 200, 0], "color_max": [60, 255, 60]},  # 緑の範囲(どの三角形も入らない)
    ],
    ids=["box_max", "box_min", "color_max", "color_min", "green"],
)
def test_model_stops_when_no_triangle_is_in_the_box_with_a_color_in_the_range(tmp_path, nose):
    # FR7.1: 見つからなければ、データ生成が止まる(箱か色の範囲が違っている)。端の外の三角形(白い三角形も)は入らない。
    write_model(tmp_path)
    with pytest.raises(MeshError, match=r"nose.*三角形がありません"):
        generate(nose_config(tmp_path, nose))


@pytest.mark.parametrize(
    ("model", "message"),
    [({"uv": False}, r"nose.*UV"), ({"texture": False}, r"テクスチャを読めません.*nose\.png")],
    ids=["no_uv", "no_texture_file"],
)
def test_model_stops_when_the_nose_cannot_be_looked_for_by_color(tmp_path, model, message):
    write_model(tmp_path, **model)
    with pytest.raises(MeshError, match=message):
        generate(nose_config(tmp_path))


def test_model_stops_when_it_already_has_an_object_named_nose(tmp_path):
    # 鼻の物の名前(nose)がモデルの物と重なると、鼻と取り違えるので止める。
    write_model(tmp_path, floor_name="nose")
    with pytest.raises(MeshError, match=r"nose.*すでに"):
        generate(nose_config(tmp_path))


def test_generate_stops_when_a_listed_scan_has_too_few_nose_points(tmp_path):
    # FR7.2: 残すスキャンの鼻の点が marker_min_points 未満なら、スキャン名と点数を示して止まる。
    write_model(tmp_path)
    with pytest.raises(MarkerPlacementError, match=r"鼻.*スキャン B に \d+ 点しか"):
        generate(nose_config(tmp_path, marker_min_points=100_000))


def test_check_nose_stops_below_the_minimum_only_and_checks_every_listed_scan():
    # 境目:ちょうど min_points は通り、1点少ないと止まる。残すスキャンが2つあれば、少ない方だけが短くても止まる。
    nose = SimpleNamespace(scans=("A", "B"))
    check_nose(nose, {"A": 12, "B": 12, "C": 0}, 12)  # 残さない C の0点は、数えない
    with pytest.raises(MarkerPlacementError, match=r"鼻:スキャン B に 11 点しか"):
        check_nose(nose, {"A": 50, "B": 11}, 12)


def test_generate_stops_when_a_mark_would_paint_the_nose_points_of_a_listed_scan(tmp_path):
    # FR7: 印の型抜きが、残した鼻の点にかかると、鼻の点が印の色や反射強度になる。取り違えるので止める。
    write_model(tmp_path)
    mark = {
        "name": "over",
        "shape": "square",
        "center": [0.5, 0.6, 0.0],
        "size_m": 1.0,
        "direction_deg": 0,
        "depth_m": 0.1,
        "color": [10, 20, 30],
        "visible_in": ["B"],
    }
    with pytest.raises(MarkerPlacementError, match=r"鼻.*印 over.*スキャン B"):
        generate(nose_config(tmp_path, marker=[mark]))


def test_generate_stops_when_an_ordinary_point_is_as_bright_as_the_limit(tmp_path):
    # FR3.3: 鼻と反射強度でだけ見える印のほかに、最も明るい色になる値以上の点があれば止まる(印を塗る前の、自然な値で確かめる)。
    # スキャナは高さ5mから見下ろすので、ふつうの点の反射強度は小さい(最大でも46)。40 を境にすると止まる。
    # 鼻の点も自然な反射強度は同じくらいだが、あとで決めた値にするので、数えない(鼻だけが40以上でも止まらない、は markers のテスト)。
    write_model(tmp_path)
    with pytest.raises(MarkerPlacementError, match=r"スキャン .*反射強度が 40 以上"):
        generate(nose_config(tmp_path, bright_intensity_min=40))


def test_a_marker_weaker_than_the_bright_limit_owns_its_value_and_ordinary_points_move_below_it(tmp_path):
    # 依頼者の希望(2026-12-14):ステージ2の反射強度の表示に、ほかの部分より少し弱いマークを置く。値がふつうの点と重なりうるが、
    # ビューアは押した点と同じ値の印を選ぶので、その値の点は、その印の点だけにする。印を塗る前に、ふつうの点のうち印の値の点を
    # 下の値(下も印の値なら、さらに下)にずらす。43 と 44 は、この小さなモデルのふつうの点に多い値。
    write_model(tmp_path)
    before, *_ = generate(nose_config(tmp_path))
    assert all(np.isin(s.intensity, [43, 44]).sum() > 100 for s in before)
    weak = {
        "name": "weak",
        "shape": "square",
        "center": [-1.0, 0.1, 1.0],
        "size_m": 0.6,
        "direction_deg": 0,
        "depth_m": 0.2,
        "intensity": 43,
        "visible_in": ["A", "B", "C"],
    }
    weaker = weak | {"name": "weaker", "center": [1.0, 0.1, 1.0], "intensity": 44}
    kept, _, counts, *_ = generate(nose_config(tmp_path, marker=[weak, weaker]))
    for old, new in zip(before, kept, strict=True):
        assert [(new.intensity == v).sum() for v in (43, 44)] == [counts[n][new.name] for n in ("weak", "weaker")]
        expected = np.where(np.isin(old.intensity, [43, 44]), 42, old.intensity)
        ordinary = ~np.isin(new.intensity, [43, 44]) & ~above_floor(new)  # 鼻の点(床の上)は、あとで値を決める
        assert np.array_equal(new.intensity[ordinary], expected[ordinary])


def test_free_marker_intensities_moves_each_value_to_the_nearest_lower_value_that_no_marker_uses():
    # 43 は 42 へ。44 は、43 も印の値なので 42 へ。46 は 45 へ(いちばん下の印の値の下まで下げない)。ほかの値はそのまま。
    scan = SimpleNamespace(intensity=np.array([40, 43, 44, 46, 47], dtype=np.uint8))
    free_marker_intensities([scan], {43, 44, 46})
    assert scan.intensity.tolist() == [40, 42, 42, 45, 47]


def test_without_a_nose_setting_every_point_of_the_excluded_object_is_dropped(tmp_path):
    write_model(tmp_path)
    data = tomllib.loads(NOSE_TOML)
    del data["nose"]
    kept, _, _, _, nose_counts, _ = generate(parse_config(data, tmp_path))
    assert nose_counts == {} and not any(above_floor(s).any() for s in kept)


def test_cli_writes_the_nose_in_the_viewer_file_only_and_logs_its_count(tmp_path, capsys):
    # FR7.3、FR7.4、FR11、NFR2: ビューアのファイル(B)には鼻の点が入り、外した点のファイルには入らない。
    # manifest に鼻の手がかりは出ない。正解ファイルとログに、鼻の点の数が出る。
    write_model(tmp_path)
    (tmp_path / "nose.toml").write_text(
        NOSE_TOML + finale_toml("nose.png"), encoding="utf-8"
    )  # コマンドは [finale] が要る
    kept, excluded, *_ = generate(nose_config(tmp_path))
    argv = ["--config", str(tmp_path / "nose.toml"), "--out", str(tmp_path / "site")]
    assert main([*argv, "--ground-truth", str(tmp_path / "out" / "t.json")]) == 0
    assert not re.search(r"nose|鼻", (tmp_path / "site" / "manifest.json").read_text(encoding="utf-8"))
    nose = json.loads((tmp_path / "out" / "t.json").read_text(encoding="utf-8"))["nose"]
    assert nose == {"A": 0, "B": int(above_floor(kept[1]).sum()), "C": 0} and nose["B"] > 12
    out = capsys.readouterr().out
    assert f"鼻の点: A=0 B={nose['B']} C=0" in out
    assert "ステージ1:偽の組み方のずれの最小 なし" in out  # 印がないので、組み方がない(止めない)
    # 点のバイナリは1点16バイト。残した点と外した点の数は、generate の結果と同じ(鼻の点は、残した側に数えられる)。
    assert (tmp_path / "site" / "scan_B.bin").stat().st_size == 16 * len(kept[1].points)
    assert (tmp_path / "out" / "reindeer_B.bin").stat().st_size == 16 * len(excluded[1].points)
