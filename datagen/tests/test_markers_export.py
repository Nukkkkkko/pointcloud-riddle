"""印の配置(markers.py)、正解ファイルとバイナリの書き出し(export.py)、コマンド(cli.py)のテスト。

印の配置と正解の確認だけは、本物のSpotを使う(既定の設定で生成する)。
"""

import dataclasses
import json
from pathlib import Path

import numpy as np
import pytest

from helpers import box_target, pose
from pcgen.cli import generate, main
from pcgen.config import load_config
from pcgen.export import write_ground_truth, write_scans
from pcgen.markers import PALETTE, MarkerPlacementError, place_markers
from pcgen.scanner import build_scene, scan

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config.toml"


@pytest.fixture(scope="module")
def config():
    return load_config(DEFAULT_CONFIG)


@pytest.fixture(scope="module")
def spot_run(config):
    scans, markers = generate(config)
    return scans, markers


def test_four_scans_get_three_junctions_of_three_distinct_markers(config, spot_run):
    # FR1.6, FR1.2
    scans, markers = spot_run
    assert [s.name for s in scans] == ["A", "B", "C", "D"]
    assert len(markers) == 9
    assert {m.junction for m in markers} == {"A-B", "B-C", "C-D"}
    assert len({m.color for m in markers}) == 9  # 色はすべて異なる

    by_name = {s.name: s for s in scans}
    for m in markers:
        first, second = m.junction.split("-")
        for name in (first, second):  # 各印の点が両方のスキャンにある
            painted = np.all(by_name[name].colors == m.color, axis=1)
            assert painted.sum() >= 10, (m.junction, m.index, name)


def test_three_markers_of_a_junction_are_apart_and_not_collinear(config, spot_run):
    # FR1.6: 互いに体長の15%以上離れ、三角形の最小の角が20°以上。
    _, markers = spot_run
    for junction in ("A-B", "B-C", "C-D"):
        a, b, c = (m.center for m in markers if m.junction == junction)
        sides = [np.linalg.norm(a - b), np.linalg.norm(b - c), np.linalg.norm(a - c)]
        assert min(sides) >= 0.15 * config.length_m
        cosines = [
            np.dot(q - p, r - p) / (np.linalg.norm(q - p) * np.linalg.norm(r - p))
            for p, q, r in ((a, b, c), (b, a, c), (c, a, b))
        ]
        assert np.degrees(np.arccos(cosines)).min() >= 20.0


def test_ground_truth_transform_overlaps_same_colored_markers_within_1cm(spot_run, tmp_path):
    # FR1.9: 正解ファイルの回転と移動を各スキャンに当てると、同じ色の印の中心どうしが1 cm以内で重なる。
    scans, markers = spot_run
    truth_path = tmp_path / "ground_truth.json"
    write_ground_truth(scans, markers, truth_path)
    truth = json.loads(truth_path.read_text(encoding="utf-8"))
    transforms = {t["name"]: (np.array(t["rotation"]), np.array(t["translation"])) for t in truth["scans"]}

    for m in markers:
        centers = []
        for name in m.junction.split("-"):
            scan_result = next(s for s in scans if s.name == name)
            rotation, translation = transforms[name]
            world = scan_result.points @ rotation.T + translation
            painted = np.all(scan_result.colors == m.color, axis=1)
            centers.append(world[painted].mean(axis=0))
        assert np.linalg.norm(centers[0] - centers[1]) < 0.01
        assert np.linalg.norm(centers[0] - m.center) < 0.01
    assert len(truth["markers"]) == 9


def test_scan_count_follows_the_scanner_list_and_positions_change_the_result(config, spot_run):
    # FR1.2
    scans, _ = spot_run
    three = dataclasses.replace(config, scanners=config.scanners[:3])
    three_scans, three_markers = generate(three)
    assert len(three_scans) == 3
    assert len(three_markers) == 6

    moved_spec = dataclasses.replace(config.scanners[0], azimuth_deg=20.0)
    moved = dataclasses.replace(config, scanners=(moved_spec, *config.scanners[1:]))
    moved_scans, _ = generate(moved)
    assert len(moved_scans[0].points) != len(scans[0].points)


def test_same_seed_gives_same_result(config, spot_run):
    scans, markers = spot_run
    again_scans, again_markers = generate(config)
    assert np.array_equal(scans[0].points, again_scans[0].points)
    assert [m.center.tolist() for m in markers] == [m.center.tolist() for m in again_markers]


def cube_scans(count, step=5.0):
    """立方体を円周上から見たスキャン(印の置けない配置を作るためのもの)。"""
    target = box_target()
    scene = build_scene(target)
    rng = np.random.default_rng(0)
    scans = []
    for i in range(count):
        angle = 2 * np.pi * i / count
        position = (3 * np.cos(angle), 0.5, 3 * np.sin(angle))
        scans.append(scan(scene, target, pose(position, name="ABCDEFGH"[i]), step, 0.0, rng))
    return scene, scans


def test_no_common_visible_surface_raises_with_the_junction_name():
    # R-11: 立方体の反対側にいる2台には、共通に見える面がない。
    scene, scans = cube_scans(2)
    with pytest.raises(MarkerPlacementError, match="A-B"):
        place_markers(scene, scans, 1.0, 0.03, np.random.default_rng(0))


def test_too_many_scans_for_the_palette_raises_with_the_junction_name():
    # R-11: 色は12色=接合部4つまで。スキャン6つでは E-F で足りなくなる。
    scene, scans = cube_scans(6)
    assert len(PALETTE) == 12
    with pytest.raises(MarkerPlacementError, match="E-F") as error:
        place_markers(scene, scans, 1.0, 0.03, np.random.default_rng(0))
    assert "色" in str(error.value)


def test_five_scans_use_all_twelve_colors_and_six_scans_are_refused(config):
    # R-11: 色は12色、接合部ごとに3色。スキャン5つ(接合部4つ)までは作れ、6つ以上は止まる。
    def with_scanners(count):
        specs = tuple(
            dataclasses.replace(config.scanners[0], name="ABCDEF"[i], azimuth_deg=360.0 * i / count)
            for i in range(count)
        )
        return dataclasses.replace(config, scanners=specs)

    scans, markers = generate(with_scanners(5))
    assert len(scans) == 5 and len(markers) == 12
    assert {m.color for m in markers} == set(PALETTE)
    with pytest.raises(MarkerPlacementError, match="E-F"):
        generate(with_scanners(6))


def test_binary_and_manifest_match_the_documented_layout(spot_run, tmp_path):
    # R-05: 位置 float32x3xN、色 uint8x3xN、反射強度 uint8xN の順。manifest にバイト位置を持つ。
    scans, _ = spot_run
    write_scans(scans, tmp_path)
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert [e["name"] for e in manifest["scans"]] == ["A", "B", "C", "D"]
    for entry, scan_result in zip(manifest["scans"], scans):
        n = len(scan_result.points)
        data = (tmp_path / entry["file"]).read_bytes()
        assert entry["count"] == n
        assert len(data) == 16 * n
        offsets = entry["offsets"]
        positions = np.frombuffer(data, dtype="<f4", count=3 * n, offset=offsets["position"]).reshape(n, 3)
        colors = np.frombuffer(data, dtype=np.uint8, count=3 * n, offset=offsets["color"]).reshape(n, 3)
        intensity = np.frombuffer(data, dtype=np.uint8, count=n, offset=offsets["intensity"])
        assert np.allclose(positions, scan_result.points, atol=1e-5)
        assert np.array_equal(colors, scan_result.colors)
        assert np.array_equal(intensity, scan_result.intensity)


def test_cli_writes_files_and_prints_counts(tmp_path, capsys):
    # NFR5: 設定を渡してコマンドを1回実行すれば、データ・正解が書き出される。
    out = tmp_path / "data"
    truth = tmp_path / "truth.json"
    code = main(["--config", str(DEFAULT_CONFIG), "--out", str(out), "--ground-truth", str(truth)])
    printed = capsys.readouterr().out
    assert code == 0
    assert (out / "manifest.json").is_file() and (out / "scan_D.bin").is_file() and truth.is_file()
    assert "合計" in printed and "スキャン A" in printed and "A-B" in printed


def test_cli_reports_errors_without_traceback(tmp_path, capsys):
    code = main(["--config", str(tmp_path / "none.toml"), "--out", str(tmp_path / "data")])
    assert code == 1
    assert "エラー" in capsys.readouterr().err
