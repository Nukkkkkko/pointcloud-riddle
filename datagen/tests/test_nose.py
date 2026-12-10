"""トナカイの鼻(モデルの読み込み mesh.py、スキャンの分け方 cli.py、写り方の確かめ markers.py、書き出し)のテスト。

小さなモデルで確かめる。床(物 floor)の上に立方体(物 deer。外す物)が立ち、立方体の +x の面の2つの三角形のうち、
1つだけが赤、もう1つは青のテクスチャを指す。スキャナ A(方角0°)と B(45°)は、高さ5mから見下ろして +x の面を見る(ふつうの点の反射強度が小さくなる)。
C(90°)からは、+x の面は裏側で見えない。
"""

import dataclasses
import json
import re
import tomllib

import numpy as np
import open3d as o3d
import pytest
from PIL import Image

from pcgen.cli import generate, main
from pcgen.config import parse_config
from pcgen.export import write_ground_truth
from pcgen.markers import MarkerPlacementError
from pcgen.mesh import MeshError

BASE_COLOR = [200, 200, 200]
NOSE_INTENSITY = 250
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


def write_model(tmp_path):
    """モデル(nose.obj)とテクスチャ(nose.png。左の画素が赤、右が青)を書く。赤の三角形の3頂点 (3, 3) を返す。"""
    floor = o3d.geometry.TriangleMesh.create_box(3.0, 0.1, 3.0).translate((-1.5, 0.0, -1.5))
    deer = o3d.geometry.TriangleMesh.create_box(1.0, 1.0, 1.0).translate((-0.5, 0.1, -0.5))
    deer_vertices, deer_triangles = np.asarray(deer.vertices), np.asarray(deer.triangles)
    face = [i for i, t in enumerate(deer_triangles) if np.all(deer_vertices[t][:, 0] == 0.5)]
    lines = ["vt 0.25 0.5", "vt 0.75 0.5"]  # 1 が赤、2 が青
    first = 1
    for name, mesh, red_index in (("floor", floor, None), ("deer", deer, face[0])):
        lines.append(f"o {name}")
        lines += [f"v {x} {y} {z}" for x, y, z in np.asarray(mesh.vertices)]
        for i, triangle in enumerate(np.asarray(mesh.triangles)):
            uv = 1 if i == red_index else 2
            lines.append("f " + " ".join(f"{v + first}/{uv}" for v in triangle))
        first += len(mesh.vertices)
    (tmp_path / "nose.obj").write_text("\n".join(lines) + "\n", encoding="utf-8")
    image = Image.new("RGB", (2, 1))
    image.putpixel((0, 0), (255, 0, 0))
    image.putpixel((1, 0), (0, 0, 255))
    image.save(tmp_path / "nose.png")
    return deer_vertices[deer_triangles[face[0]]]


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
    # FR7、FR7.1、FR7.2、FR7.4: B には赤い三角形の点だけが、ベース色のまま、決めた反射強度で残る(青い三角形の点は外す)。
    # A にも赤い三角形は写るが、残すスキャンではないので、外した点に入る。残した B の鼻の点は、外した点に入らない。
    red = write_model(tmp_path)
    kept, excluded, _, _, nose_counts = generate(nose_config(tmp_path))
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


@pytest.mark.parametrize(
    "nose",
    [
        {"box_min": [0.6, 0.0, -0.6], "box_max": [0.7, 1.2, 0.6]},  # +x の面が箱に入らない
        {"color_min": [0, 200, 0], "color_max": [60, 255, 60]},  # 緑の範囲(赤い三角形も青い三角形も入らない)
    ],
    ids=["box", "color"],
)
def test_model_stops_when_no_triangle_is_in_the_box_with_a_color_in_the_range(tmp_path, nose):
    # FR7.1: 見つからなければ、データ生成が止まる(箱か色の範囲が違っている)。
    write_model(tmp_path)
    with pytest.raises(MeshError, match=r"nose.*三角形がありません"):
        generate(nose_config(tmp_path, nose))


def test_model_stops_when_the_nose_object_is_not_in_the_model(tmp_path):
    write_model(tmp_path)
    with pytest.raises(MeshError, match=r"nose\.object.*forest"):
        generate(nose_config(tmp_path, {"object": "forest"}))


def test_generate_stops_when_a_listed_scan_has_too_few_nose_points(tmp_path):
    # FR7.2: 残すスキャンの鼻の点が marker_min_points 未満なら、スキャン名と点数を示して止まる。
    write_model(tmp_path)
    with pytest.raises(MarkerPlacementError, match=r"鼻.*スキャン B に \d+ 点しか"):
        generate(nose_config(tmp_path, marker_min_points=100_000))


def test_generate_stops_when_an_ordinary_point_is_as_bright_as_the_limit(tmp_path):
    # FR3.3: 鼻と反射強度でだけ見える印のほかに、最も明るい色になる値以上の点があれば止まる(印を塗る前の、自然な値で確かめる)。
    # スキャナは高さ5mから見下ろすので、ふつうの点の反射強度は小さい(最大でも46)。40 を境にすると止まる。
    write_model(tmp_path)
    with pytest.raises(MarkerPlacementError, match=r"スキャン .*反射強度が 40 以上"):
        generate(nose_config(tmp_path, bright_intensity_min=40))


def test_without_a_nose_setting_every_point_of_the_excluded_object_is_dropped(tmp_path):
    write_model(tmp_path)
    kept, _, _, _, nose_counts = generate(dataclasses.replace(nose_config(tmp_path), nose=None))
    assert nose_counts == {} and not any(above_floor(s).any() for s in kept)


def test_ground_truth_has_the_nose_point_counts(tmp_path):
    # FR11: 正解ファイルに、スキャンごとの鼻の点の数を書く。
    write_model(tmp_path)
    config = nose_config(tmp_path)
    kept, _, counts, centers, _ = generate(config)
    path = tmp_path / "t.json"
    write_ground_truth(kept, config, counts, centers, path, {"A": 0, "B": 7, "C": 0})
    assert json.loads(path.read_text(encoding="utf-8"))["nose"] == {"A": 0, "B": 7, "C": 0}


def test_cli_writes_the_nose_in_the_viewer_file_only_and_logs_its_count(tmp_path, capsys):
    # FR7.3、FR7.4、FR11、NFR2: ビューアのファイル(B)には鼻の点が入り、外した点のファイルには入らない。
    # manifest に鼻の手がかりは出ず、中心の点も付かない。正解ファイルとログに、鼻の点の数が出る。
    write_model(tmp_path)
    (tmp_path / "nose.toml").write_text(NOSE_TOML, encoding="utf-8")
    kept, excluded, *_ = generate(nose_config(tmp_path))
    argv = ["--config", str(tmp_path / "nose.toml"), "--out", str(tmp_path / "site")]
    assert main([*argv, "--ground-truth", str(tmp_path / "out" / "t.json")]) == 0
    manifest = (tmp_path / "site" / "manifest.json").read_text(encoding="utf-8")
    assert not re.search(r"nose|鼻", manifest)
    assert all(s["centers"] == [] for s in json.loads(manifest)["scans"])
    nose = json.loads((tmp_path / "out" / "t.json").read_text(encoding="utf-8"))["nose"]
    assert nose == {"A": 0, "B": int(above_floor(kept[1]).sum()), "C": 0} and nose["B"] > 12
    assert f"鼻の点: A=0 B={nose['B']} C=0" in capsys.readouterr().out
    # 点のバイナリは1点16バイト。残した点と外した点の数は、generate の結果と同じ(鼻の点は、残した側に数えられる)。
    assert (tmp_path / "site" / "scan_B.bin").stat().st_size == 16 * len(kept[1].points)
    assert (tmp_path / "out" / "reindeer_B.bin").stat().st_size == 16 * len(excluded[1].points)
