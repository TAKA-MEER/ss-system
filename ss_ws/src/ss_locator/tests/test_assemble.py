import json
import math
from pathlib import Path

import numpy as np
import pytest

from ss_locator import assemble as A
from ss_locator import geometry as G
from ss_locator import panels as P

FIXTURE = Path(__file__).with_name("fixtures") / "proto_9265d2d.json"
FK_SHOTS = Path(__file__).with_name("fixtures") / "fk_sim_20261126_shots.jsonl"


def load_fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def cam_of(view):
    return np.array(view["K"], float), np.array(view["dist"], float), np.array(view["T"], float)


def test_assemble_matches_proto():
    fixture = load_fixture()
    top = fixture["top_height_m"]
    for scene in fixture["scenes"]:
        obs = []
        for view in scene["views"]:
            obs += A.lift(np.array(view["kp"], float), np.array(view["conf"], float),
                          cam_of(view), view["view"], top)
        fused = A.fuse(obs)
        want_count = sum(panel["n_lugs"] for panel in scene["panels"])
        assert len(fused) >= want_count, f"scene {scene['scene']}: fused lug count"

        # The proto fixture has fitted geometry for complete rectangles. Rebuild
        # their four expected lug locations and match those against fused points;
        # grouping itself intentionally no longer has to match the old proto.
        expected = []
        inset = A.LUG_INSET
        for panel in scene["panels"]:
            if panel["n_lugs"] != 4:
                continue
            front = math.radians(panel["front_yaw"])
            width_axis = np.array([-math.sin(front), math.cos(front)])
            depth_axis = np.array([math.cos(front), math.sin(front)])
            center = np.asarray(panel["center"], float)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    expected.append(center + sx * (panel["width"] / 2 - inset) * width_axis
                                    + sy * (panel["depth"] / 2 - inset) * depth_axis)
        remaining = [np.asarray(lug["p"], float) for lug in fused]
        for point in expected:
            distances = [np.linalg.norm(candidate - point) for candidate in remaining]
            nearest = int(np.argmin(distances))
            assert distances[nearest] < 0.07, f"scene {scene['scene']}: fused lug position"
            remaining.pop(nearest)


def _fk_cam(record):
    return G.camera_T(
        record["camera_height_m"], record["yaw_rad"], record["pitch_down_rad"],
        0.0, 0.0, 0.08, optical_offset_m=0.06,
        pitch_offset_rad=math.radians(record["camera_pitch_offset_deg"]),
        yaw_offset_rad=math.radians(record["camera_yaw_offset_deg"]),
        roll_rad=math.radians(record["camera_roll_deg"]),
    )


def _fk_replay(records, run_index):
    K = np.array([1482.80, 0.0, 638.13, 0.0, 1482.66, 367.04, 0.0, 0.0, 1.0]).reshape(3, 3)
    dist = np.array([0.02116, -0.27909, 0.0, 0.0, 0.0])
    obs = []
    for shot_index, record in enumerate(records):
        if not record["keypoints"]:
            continue
        camera = (K, dist, _fk_cam(record))
        obs.extend(A.lift(
            np.asarray(record["keypoints"], float), np.asarray(record["confidences"], float),
            camera, run_index * 15 + shot_index + 1, record["top_height_default_m"],
        ))
    raw, lugs = A.assemble(obs)
    tops = P.make_panel_tops(raw, lugs, 2.35, 0.5, 0.8, 0.86, 0.046,
                             0.70, 1.02, 0.05, 0.30, 0.10, 10.0, 0.5,
                                 A.LUG_INSET, A.LUG_INSET)
    return raw, lugs, tops


def test_fk_sim_shots_group_four():
    records = [json.loads(line) for line in FK_SHOTS.read_text(encoding="utf-8").splitlines()]
    assert len(records) == 19 * 15
    for run_index in range(19):
        raw, lugs, tops = _fk_replay(records[run_index * 15:(run_index + 1) * 15], run_index)
        assert len(raw) == 1, f"run {run_index}: raw panels"
        assert [len(panel["lugs"]) for panel in raw] == [4], f"run {run_index}: grouping"
        assert len(tops) == 1, f"run {run_index}: panel tops"
        top = tops[0]
        assert (top["x_m"], top["y_m"]) == pytest.approx((1.488, 0.0), abs=0.02)
        assert top["width_m"] == pytest.approx(1.0, abs=0.03)
        assert top["depth_m"] == pytest.approx(1.2, abs=0.03)


def test_top_height_param():
    fixture = load_fixture()
    view = fixture["scenes"][0]["views"][0]
    K, dist, T = cam_of(view)
    kp = np.array(view["kp"], float)
    conf = np.array(view["conf"], float)

    hi = A.lift(kp, conf, (K, dist, T), view["view"], 2.35)
    lo = A.lift(kp, conf, (K, dist, T), view["view"], 2.0)
    assert hi and lo
    assert len(hi) == len(lo)

    # 2.0 で戻した根元は、z = 2.0 の平面に乗る（元の画素へ戻る）
    for o in lo:
        uv, ok = G.project(np.array([[o["p"][0], o["p"][1], 2.0]]), K, dist, T)
        assert ok[0]
        assert np.min(np.linalg.norm(kp[:, 0, :2] - uv[0], axis=1)) < 0.5

    # 高さを変えると根元の位置が変わる
    assert max(np.linalg.norm(a["p"] - b["p"]) for a, b in zip(hi, lo)) > 0.01


def _position_lug(x, y, axis=0.0):
    return {"p": np.array([x, y], float), "axis": axis,
            "s_axis": 1.0, "s_pos": 0.01, "conf": 1.0}


def _rectangle_lugs(cx=0.0, cy=0.0, width=0.6, depth=0.6, axes=None):
    points = [(cx - width / 2, cy - depth / 2), (cx + width / 2, cy - depth / 2),
              (cx + width / 2, cy + depth / 2), (cx - width / 2, cy + depth / 2)]
    axes = axes or [0.0] * 4
    return [_position_lug(x, y, axis) for (x, y), axis in zip(points, axes)]


def test_group_ignores_ring_axis():
    lugs = _rectangle_lugs(axes=[7.0, 43.0, 91.0, 158.0])
    # A competing valid 3-lug rectangle shares one corner with the 4-lug one.
    # The 4-lug candidate must win even though the 3-lug candidate is exact too.
    lugs.extend([_position_lug(-0.6, 0.0, 119.0), _position_lug(0.0, -0.6, 11.0)])
    assert A.group(lugs) == [[0, 1, 2, 3]]


def test_group_three_lugs():
    right = [_position_lug(0.0, 0.0), _position_lug(0.6, 0.0), _position_lug(0.0, 0.6)]
    assert A.group(right) == [[0, 1, 2]]

    cosine = 0.2
    skewed = [_position_lug(0.0, 0.0), _position_lug(0.6, 0.0),
              _position_lug(0.6 * cosine, 0.6 * math.sqrt(1 - cosine ** 2))]
    assert A.group(skewed) == []


def test_group_side_range():
    too_close = [_position_lug(0.0, 0.0), _position_lug(0.6, 0.0),
                 _position_lug(0.0, 0.135), _position_lug(0.6, 0.135)]
    assert A.group(too_close) == []
    # §4.3 の大きな長方形（上限まで）なら組む。幅 2.5 の間隔は上限を超える
    too_wide = _rectangle_lugs(width=2.5, depth=0.6)
    assert A.group(too_wide) == []


def test_group_row_of_panels():
    lugs = []
    for panel in range(3):
        lugs.extend(_rectangle_lugs(cy=panel * 0.62))
    groups = A.group(lugs)
    assert len(groups) == 3
    assert all(len(group) == 4 for group in groups)
    assert {tuple(group) for group in groups} == {
        (0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11),
    }


def test_group_duplicate_lug():
    lugs = _rectangle_lugs()
    lugs.append(_position_lug(-0.46, -0.45))  # 4 cm from the first corner
    assert A.group(lugs) == [[0, 1, 2, 3]]


def test_group_rejects_interior_lug():
    lugs = _rectangle_lugs()
    lugs.append(_position_lug(0.0, 0.0))
    assert [0, 1, 2, 3] not in A.group(lugs)


def _panel_corner_lugs(cx, cy, width, depth, rot_deg=0.0):
    """盤（幅 width・奥行き depth）の四隅の金具。金具は角から `LUG_INSET` 内側。"""
    inset = A.LUG_INSET
    hw, hd = width / 2 - inset, depth / 2 - inset
    th = math.radians(rot_deg)
    rot = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    center = np.array([cx, cy], float)
    lugs = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = center + rot @ np.array([sx * hw, sy * hd])
        lugs.append(_position_lug(float(p[0]), float(p[1])))
    return lugs


def test_group_large_panel():
    # 幅 1.4・奥行き 2.4 の盤の四隅 → 4 個の組 1 つ
    assert A.group(_panel_corner_lugs(0.0, 0.0, 1.4, 2.4)) == [[0, 1, 2, 3]]
    # 幅 1.5・奥行き 1.0 も 1 つ
    assert A.group(_panel_corner_lugs(0.0, 0.0, 1.5, 1.0)) == [[0, 1, 2, 3]]
    # 上限を超えるものは組まない（幅 1.7 は短い方の向きの上限も超える）
    assert A.group(_panel_corner_lugs(0.0, 0.0, 1.7, 1.7)) == []
    assert A.group(_panel_corner_lugs(0.0, 0.0, 1.0, 2.8)) == []


def _synthetic_large_panel_obs(center, width, depth, top=2.35, drop_index=None):
    """機体の前方に大きな盤を置き、`locator.yaml` と同じ内部パラメータで射影した観測。"""
    K = np.array([1482.80, 0.0, 638.13, 0.0, 1482.66, 367.04, 0.0, 0.0, 1.0]).reshape(3, 3)
    dist = np.array([0.02116, -0.27909, 0.0, 0.0, 0.0])
    cx, cy = center
    inset = A.LUG_INSET
    corners = [
        (cx - depth / 2 + inset, cy - width / 2 + inset),
        (cx - depth / 2 + inset, cy + width / 2 - inset),
        (cx + depth / 2 - inset, cy + width / 2 - inset),
        (cx + depth / 2 - inset, cy - width / 2 + inset),
    ]
    rng = np.random.default_rng(20261202)
    obs = []
    for view, yaw in enumerate((-0.18, 0.0, 0.18)):
        cam = (K, dist, G.camera_T(3.10, yaw, math.radians(20.0), 0.0, 0.0, 0.0))
        kp, conf = [], []
        for corner_index, (x, y) in enumerate(corners):
            if corner_index == drop_index:
                continue  # 写らない隅（奥の金具が隠れる場面）
            # リング面の向きは盤の中心を通る向き（取付規則）
            direction = np.array([cx - x, cy - y], float)
            direction /= np.linalg.norm(direction)
            ring = np.array([x, y, top + A.RING_DZ])
            points3 = np.array([
                [x, y, top],
                ring,
                ring + 0.05 * np.array([direction[0], direction[1], 0.0]),
                ring - 0.05 * np.array([direction[0], direction[1], 0.0]),
            ])
            uv, ok = G.project(points3, K, dist, cam[2], w=1280, h=720)
            if not np.all(ok):
                continue
            kp.append(uv + rng.uniform(-0.5, 0.5, uv.shape))
            conf.append(0.9)
        if kp:
            obs.extend(A.lift(np.array(kp, float), np.array(conf, float), cam, view + 1, top))
    return obs


def test_large_panel_end_to_end():
    # 奥行き 2.4・幅 1.0 と、幅 1.4・奥行き 0.9 の 2 通り
    for center, width, depth in (((2.6, 0.0), 1.0, 2.4), ((2.4, 0.0), 1.4, 0.9)):
        obs = _synthetic_large_panel_obs(center, width, depth)
        raw, lugs = A.assemble(obs)
        tops = P.make_panel_tops(raw, lugs, 2.35, 0.5, 0.8, 0.86, 0.046,
                                 0.70, 1.02, 0.05, 0.30, 0.10, 10.0, 0.5,
                                 A.LUG_INSET, A.LUG_INSET)
        assert len(tops) == 1
        top = tops[0]
        assert top["lugs"] == 4
        assert top["depth_measured"] is True
        assert (top["x_m"], top["y_m"]) == pytest.approx(center, abs=0.05)
        assert top["width_m"] == pytest.approx(width, abs=0.05)
        assert top["depth_m"] == pytest.approx(depth, abs=0.05)


@pytest.mark.parametrize("theta_deg", [35.0, 120.0, 170.0, 10.0])
@pytest.mark.parametrize("yaw", [0.0, 0.3, -0.3])
def test_lift_ring_yaw(theta_deg, yaw):
    """置いたリングの両端（手で決めた向き）を画素に投影して `lift` に通すと、
    `axis` が置いた向き（180° 周期）と 1° 以内になる。`lift`／`_axis_deg` で
    期待値は作らない。"""
    K = np.array([1482.80, 0.0, 638.13, 0.0, 1482.66, 367.04, 0.0, 0.0, 1.0]).reshape(3, 3)
    dist = np.array([0.02116, -0.27909, 0.0, 0.0, 0.0])
    top = 2.35
    x, y = 2.3, 0.1
    direction = np.array([math.cos(math.radians(theta_deg)),
                          math.sin(math.radians(theta_deg)), 0.0])
    ring = np.array([x, y, top + A.RING_DZ])
    points3 = np.array([
        [x, y, top],
        ring,
        ring + 0.05 * direction,
        ring - 0.05 * direction,
    ])
    cam = (K, dist, G.camera_T(3.10, yaw, math.radians(20.0), 0.0, 0.0, 0.0))
    uv, ok = G.project(points3, K, dist, cam[2], w=1280, h=720)
    assert np.all(ok)
    obs = A.lift(uv[None, :, :], np.array([0.9]), cam, 1, top)
    assert len(obs) == 1
    # 根元は置いた位置に戻る
    assert np.linalg.norm(np.asarray(obs[0]["p"]) - np.array([x, y])) < 0.01
    diff = abs(A.adiff(obs[0]["axis"], theta_deg))
    assert diff < 1.0, f"theta={theta_deg} yaw={yaw}: axis={obs[0]['axis']}"


def test_group_tight_row_with_large():
    # 隙間なく並んだ幅 0.7 の盤 3 面（奥行き 0.86）と、隣に幅 1.4・奥行き 2.4 の盤 1 面
    for rot in (0.0, 30.0):
        lugs = []
        for panel in range(3):
            lugs.extend(_panel_corner_lugs(panel * 0.7, 0.0, 0.7, 0.86))
        lugs.extend(_panel_corner_lugs(3 * 0.7 + 0.35, 0.0, 1.4, 2.4))
        # 並びの向きを機体に対して回す（全体を原点で回す）
        th = math.radians(rot)
        rotm = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
        for lug in lugs:
            lug["p"] = rotm @ lug["p"]
        groups = A.group(lugs)
        assert {tuple(group) for group in groups} == {
            (0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11), (12, 13, 14, 15),
        }


def test_group_tight_row_no_merge():
    lugs = []
    for panel in range(4):
        lugs.extend(_panel_corner_lugs(panel * 0.7, 0.0, 0.7, 0.86))
    # 隙間なく並んだ幅 0.7 の盤 4 面 → 4 組（大きな長方形を作らない）
    assert {tuple(group) for group in A.group(lugs)} == {
        (0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11), (12, 13, 14, 15),
    }
    # 真ん中の盤の金具 4 個だけを見落としても、両隣の盤は正しい 2 組のまま
    # （残った 3 面について、間の列が内側にあるまたいだ長方形は作らない）
    del lugs[4:8]
    assert {tuple(group) for group in A.group(lugs)} == {
        (0, 1, 2, 3), (4, 5, 6, 7), (8, 9, 10, 11),
    }


def test_group_back_to_back_not_large():
    # 背中合わせの 2 面（各奥行き 0.86）。継ぎ目の列は 0.135 離れる
    lugs = _panel_corner_lugs(0.0, 0.0, 0.7, 0.86)
    lugs += _panel_corner_lugs(0.0, 0.86, 0.7, 0.86)
    assert {tuple(group) for group in A.group(lugs)} == {(0, 1, 2, 3), (4, 5, 6, 7)}


def test_group_large_order():
    # 小さな盤（0.6）と大きな長方形が 1 個の金具を共有する。大きな方に先に取らせない
    lugs = _rectangle_lugs(cx=-0.3, cy=-0.3, width=0.6, depth=0.6)  # 角の 1 つは原点
    lugs += [_position_lug(1.4, 0.0), _position_lug(1.4, 1.0), _position_lug(0.0, 1.0)]
    assert A.group(lugs) == [[0, 1, 2, 3]]


def test_group_large_rejects_interior_lug():
    # 大きな長方形の内側に別の金具があるものは組まない（小さな組もできない配置）
    lugs = _panel_corner_lugs(0.0, 0.0, 1.4, 2.4)
    lugs.append(_position_lug(0.0, 0.0))
    assert A.group(lugs) == []


def test_rect_size_params():
    lugs = _panel_corner_lugs(0.0, 0.0, 1.4, 2.4)
    assert A.group(lugs) == [[0, 1, 2, 3]]
    # 奥行きの上限を 1.2 にすると奥行き 2.4 の盤は組まない（設定が効く）
    assert A.group(lugs, rect_depth_max_m=1.2) == []
    assert A.group(lugs, rect_width_max_m=1.0) == []


def test_group_speed():
    import time

    records = [json.loads(line) for line in FK_SHOTS.read_text(encoding="utf-8").splitlines()]
    _raw, lugs, _tops = _fk_replay(records[7 * 15:8 * 15], 7)
    started = time.perf_counter()
    A.group(lugs)
    assert time.perf_counter() - started < 1.0


def test_group_large_three():
    # 幅 1.0・奥行き 2.4 と、幅 1.4・奥行き 0.9 の盤で、どの 1 個を抜いても 3 個の組 1 つ
    for width, depth in ((1.0, 2.4), (1.4, 0.9)):
        full = _panel_corner_lugs(0.0, 0.0, width, depth)
        for drop in range(4):
            lugs = [lug for index, lug in enumerate(full) if index != drop]
            assert A.group(lugs) == [[0, 1, 2]], f"{width}x{depth} drop {drop}"
    # 上限を超える 3 個は組まない
    for width, depth in ((1.7, 1.7), (1.0, 2.8)):
        full = _panel_corner_lugs(0.0, 0.0, width, depth)
        lugs = [lug for index, lug in enumerate(full) if index != 0]
        assert A.group(lugs) == []
    # 直角でない 3 個（cos 0.2）は組まない
    cosine = 0.2
    skewed = [_position_lug(0.0, 0.0), _position_lug(1.265, 0.0),
              _position_lug(2.265 * cosine, 2.265 * math.sqrt(1 - cosine ** 2))]
    assert A.group(skewed) == []


def test_large_three_end_to_end():
    # 奥行き 2.4・幅 1.0 の盤で、奥の隅の 1 個を写さない（その金具を置かない）
    center, width, depth = (2.6, 0.0), 1.0, 2.4
    obs = _synthetic_large_panel_obs(center, width, depth, drop_index=2)
    raw, lugs = A.assemble(obs)
    assert len(lugs) == 3
    tops = P.make_panel_tops(raw, lugs, 2.35, 0.5, 0.8, 0.86, 0.046,
                             0.70, 1.02, 0.05, 0.30, 0.10, 10.0, 0.5,
                                 A.LUG_INSET, A.LUG_INSET)
    assert len(tops) == 1
    top = tops[0]
    assert top["lugs"] == 3
    assert top["depth_measured"] is True
    assert (top["x_m"], top["y_m"]) == pytest.approx(center, abs=0.05)
    assert top["width_m"] == pytest.approx(width, abs=0.05)
    assert top["depth_m"] == pytest.approx(depth, abs=0.05)


def test_large_three_hidden_by_obstacle():
    # 奥の金具 1 個が写らない大きな盤（奥行き 2.0・幅 1.0）の隣に、
    # 隙間なく幅 0.7・奥行き 0.86 の盤 2 面（金具はすべて写る）
    for rot in (0.0, 30.0):
        lugs = _panel_corner_lugs(0.5, 0.0, 1.0, 2.0)       # 大きな盤（x 0〜1.0）
        lugs += _panel_corner_lugs(1.35, 0.0, 0.7, 0.86)    # 隣の盤（x 1.0〜1.7）
        lugs += _panel_corner_lugs(2.05, 0.0, 0.7, 0.86)    # 隣の盤（x 1.7〜2.4）
        del lugs[2]  # 大きな盤の奥の隅 1 個だけ写らない
        th = math.radians(rot)
        rotm = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
        for lug in lugs:
            lug["p"] = rotm @ lug["p"]
        assert {tuple(group) for group in A.group(lugs)} == {
            (0, 1, 2), (3, 4, 5, 6), (7, 8, 9, 10),
        }, f"rot {rot}"


def test_group_tight_row_large_three():
    # 隙間なく並んだ幅 0.7 の盤 4 面で、どの盤の金具 1 個を抜いても、
    # 大きな 3 個の長方形を作らない（抜いた盤は §4.2 の 3 個の組になる）
    full = []
    for panel in range(4):
        full.extend(_panel_corner_lugs(panel * 0.7, 0.0, 0.7, 0.86))
    for drop in range(16):
        lugs = [lug for index, lug in enumerate(full) if index != drop]
        expected = {
            tuple(sorted(index if index < drop else index - 1
                         for index in range(panel * 4, panel * 4 + 4) if index != drop))
            for panel in range(4)
        }
        assert {tuple(group) for group in A.group(lugs)} == expected, f"drop {drop}"


def test_group_large_three_fourth_corner():
    # 大きな 3 個の補った 4 つ目の隅の近く（0.09 m、盤の内側）に別の金具があるとき組まない
    full = _panel_corner_lugs(0.0, 0.0, 1.0, 2.4)
    lugs = [lug for index, lug in enumerate(full) if index != 3]
    corner = full[3]["p"]
    lugs.append(_position_lug(float(corner[0]), float(corner[1] - 0.09)))
    assert A.group(lugs) == []


def test_group_large_order_three():
    # 大きな 4 個で組める金具を、大きな 3 個に先に取らせない
    assert A.group(_panel_corner_lugs(0.0, 0.0, 1.4, 2.4)) == [[0, 1, 2, 3]]
    # §4.2 の 4 個で組める金具を、大きな 3 個に先に取らせない
    # （大きな盤の辺 AB と、小さな盤の辺 AB を共有する配置。C は大きな盤だけの隅）
    lugs = [_position_lug(0.0, 0.0), _position_lug(0.865, 0.0), _position_lug(0.0, 2.265),
            _position_lug(0.865, -0.565), _position_lug(0.0, -0.565)]
    assert A.group(lugs) == [[0, 1, 3, 4]]
    # 大きな 4 個と大きな 3 個が辺 AB を共有する（4 個は南、3 個は北）。
    # 補った長方形の内側に相手の金具は入らないので、選ぶ順だけが結果を決める
    lugs = [_position_lug(0.0, 0.0), _position_lug(0.865, 0.0), _position_lug(0.0, -2.265),
            _position_lug(0.865, -2.265), _position_lug(0.0, 2.265)]
    assert A.group(lugs) == [[0, 1, 2, 3]]
    # §4.2 の 3 個と大きな 3 個が辺 AB を共有する（3 個は北、大きな 3 個は南）
    lugs = [_position_lug(0.0, 0.0), _position_lug(0.865, 0.0), _position_lug(0.0, 0.6),
            _position_lug(0.0, -2.265)]
    assert A.group(lugs) == [[0, 1, 2]]


def test_group_large_three_rejects_assigned_interior():
    # 大きな 3 個の補った長方形の内側にある金具は、前の段で組に入っていても数える
    # （内側の判定を組に入っていない金具だけで当てると大きな 3 個を作ってしまう）
    lugs = [_position_lug(0.0, 0.0), _position_lug(0.865, 0.0), _position_lug(0.0, 2.265),
            _position_lug(0.43, 1.13), _position_lug(1.03, 1.13), _position_lug(0.43, 1.73)]
    assert A.group(lugs) == [[3, 4, 5]]


def test_group_speed_many():
    import time

    # 隙間なく並んだ幅 0.7 の盤の列を 2 列（金具 120 個）で 1 秒未満。
    # 組の並びは、盤を順に並べた真値の並び（前の段で組に入った金具を
    # 除かずに作った結果と同じ）と一致する。
    for rot in (0.0, 30.0):
        lugs = []
        for row in range(2):
            for panel in range(15):
                lugs.extend(_panel_corner_lugs(panel * 0.7, row * 0.86, 0.7, 0.86))
        th = math.radians(rot)
        rotm = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
        for lug in lugs:
            lug["p"] = rotm @ lug["p"]
        started = time.perf_counter()
        groups = A.group(lugs)
        assert time.perf_counter() - started < 1.0, f"rot {rot}"
        assert {tuple(group) for group in groups} == {
            tuple(range(panel * 4, panel * 4 + 4)) for panel in range(30)
        }, f"rot {rot}"
        assert len(groups) == 30, f"rot {rot}"
        if rot == 0.0:
            # 変更前の並びと同じ（2 面だけ浮動小数点の差で最後に来るのも含め）
            panels = [tuple(range(panel * 4, panel * 4 + 4)) for panel in range(30)]
            deferred = [panels[3], panels[18]]
            expected_order = [p for p in panels if p not in deferred] + deferred
            assert [tuple(group) for group in groups] == expected_order
