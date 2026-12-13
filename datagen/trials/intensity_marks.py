"""ステージ2の反射強度の表示に足すダミーの置き場所を探す。使い捨て。

依頼者の希望(2026-12-14):反射強度に切り替えると、光るのが本物の♦(Red)と♠(Green)と鼻だけで、分かりやすすぎる。
光るダミーと、ほかの部分より少し弱いマークを足す。RGB ではベース色のまま。ステージ2の片方の側(Red だけ、または
Green と Blue)にだけ写る。Green だけに写る場所はトナカイの影の中にしかないので、Green 側は Green と Blue の両方に写る面に置く。
置き方は polish_marks.py と同じ(ツリーの1枚の面の正面から型抜きし、面に乗り、升目が埋まり、ほかのスキャンには写らない)。
いまの config.toml の印と鼻から離し、足すダミーどうしも離す。弱いマークの値は、塗る点のふつうの反射強度の中央値に
WEAK_RATIO を掛けた値にする。最後に pcgen を通して、偽の組み方のずれの最小と、塗った点数を出す。
使い方(リポジトリのルートで):
  uv run --project datagen python datagen/trials/intensity_marks.py
"""

import dataclasses

import numpy as np
from polish_marks import CONFIG, FACETS, Scans, candidates, far, gaze_point, spot, thin

from pcgen.cli import generate
from pcgen.config import MarkerSpec, load_config

SIZE, DISC = 0.18, 0.144  # ほかの印と同じ大きさ(形の枠の差し渡し、丸の直径)
GAP, NOSE_GAP = 0.24, 0.3  # ほかの印から、鼻から
WEAK_RATIO = 0.3  # 0.6 では、ふつうの点の明暗の幅に紛れて見えなかった
# (名前、写るスキャン、形、光るなら反射強度・弱いなら None)
NEW = [
    ("club_a_glow", ("Red",), "club", 240),
    ("diamond_st_glow", ("Green", "Blue"), "diamond", 235),
    ("spade_t_glow", ("Blue",), "spade", 230),
    ("circle_a_dim", ("Red",), "circle", None),
    ("triangle_st_dim", ("Green", "Blue"), "triangle", None),
    ("square_t_dim", ("Blue",), "square", None),
]


def natural_median(scans, name, c, direction, shape, size):
    idx = scans.painted(name, c, direction, shape, size)[0]
    return float(np.median(scans.intensity[name][idx]))


def main():
    config = load_config(CONFIG)
    scans = Scans(config)
    scans.intensity = {s.name: s.intensity for s in scans.kept}
    nose, _ = gaze_point(config, scans)
    points = round(150 * (SIZE / 0.22) ** 2)
    taken = [np.array(m.center) for m in config.markers]
    chosen = {}
    for name, want, shape, value in NEW:
        size = DISC if shape == "circle" else SIZE
        cands = candidates(scans, list(want), 0.03, nose, 0.3)
        cands = [c for c in cands if far(c, taken, GAP) and np.linalg.norm(c - nose) >= NOSE_GAP]
        shapes = dict.fromkeys(scans.world, shape)
        spots = [s for c in cands if (s := spot(scans, c, want, shapes, size, FACETS, points))]
        spots = thin(spots, 0.03)
        if not spots:
            raise SystemExit(f"{name}:置ける場所がありません")
        best = spots[0]
        taken.append(best[0])
        if value is None:
            value = round(min(natural_median(scans, n, best[0], best[2], shape, size) for n in want) * WEAK_RATIO)
        chosen[name] = (best, want, shape, size, value)
        print(f"{name}: 候補 {len(spots)}、{best[3]}、反射強度 {value}")

    markers = list(config.markers)
    for name, (s, want, shape, size, value) in chosen.items():
        markers.append(
            MarkerSpec(
                name=name,
                shape=shape,
                center=tuple(float(v) for v in s[0]),
                size_m=size,
                direction_deg=float(s[2]),
                depth_m=0.06,
                colors={},
                dummy=True,
                visible_in=want,
                intensity=value,
            )
        )
    _, _, counts, _, _, minimums = generate(dataclasses.replace(config, markers=tuple(markers)))
    print("偽の組み方のずれの最小(ステージごと、mm):", [round(m, 1) for m in minimums])
    for name, (s, want, shape, size, value) in chosen.items():
        key, size_value = ("radius_m", round(size / 2, 3)) if shape == "circle" else ("size_m", size)
        print(
            f"[{name}] shape = {shape}  center = [{', '.join(f'{v:.3f}' for v in s[0])}]  {key} = {size_value}  "
            f"direction_deg = {s[2]}  intensity = {value}  visible_in = {list(want)}  塗った点 {counts[name]}"
        )


if __name__ == "__main__":
    main()
