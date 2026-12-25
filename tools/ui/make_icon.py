"""exe と窓のアイコンを assets/ui/icon/ に作る（REL-1b）。

題材は、割れ目の入った古い鐘 1 つ（HUD の小鐘と灯鐘の形に合わせる）。文字は入れない。
256 px の縮小を流用せず、16・24・32・48・64・128・256 px の大きさごとに線の数と太さを替えて描く。

出力:
  assets/ui/icon/icon.ico  … Windows exe 用（16・24・32・48・64・128・256 px を 1 つに格納）
  assets/ui/icon/icon.png  … project.godot の config/icon 用（256×256 px）

使い方:
  .venv/Scripts/python tools/ui/make_icon.py [確認用の一覧画像の保存先]
"""
import io
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets/ui/icon"
SIZES = (16, 24, 32, 48, 64, 128, 256)
SS = 4  # 各サイズごとのスーパーサンプリング倍率


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / np.maximum(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def seg_dist(px, py, ax, ay, bx, by):
    """点 (px, py) から線分 AB までの距離と位置 t (0..1)。"""
    vx, vy = bx - ax, by - ay
    denom = max(vx * vx + vy * vy, 1e-8)
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / denom, 0.0, 1.0)
    dx = px - (ax + t * vx)
    dy = py - (ay + t * vy)
    return np.hypot(dx, dy), t


def polyline_dist(px, py, pts):
    """折れ線までの最短距離と、全長に沿った進行度 (0..1)。"""
    lens = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total = max(sum(lens), 1e-6)
    best_d = np.full_like(px, 1e9)
    best_u = np.zeros_like(px)
    acc = 0.0
    for i, seg_len in enumerate(lens):
        d, t = seg_dist(px, py, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        u = (acc + t * seg_len) / total
        mask = d < best_d
        best_d = np.where(mask, d, best_d)
        best_u = np.where(mask, u, best_u)
        acc += seg_len
    return best_d, best_u


def rounded_box_sdf(px, py, half_w, half_h, radius):
    qx = np.abs(px) - (half_w - radius)
    qy = np.abs(py) - (half_h - radius)
    out = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0))
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    return out + inside - radius


def bell_radius(u, tier):
    """鐘の胴の半径（u=0 が頂、u=1 が裾の口）。肩が丸く、裾が開く形。"""
    u_c = np.clip(u, 0.0, 1.0)
    # 丸い肩（ドーム） + 緩やかな胴 + 裾の開き
    dome = 0.45 * np.power(1.0 - np.power(1.0 - np.clip(u_c / 0.24, 0.0, 1.0), 2.1), 0.58)
    waist = 0.095 * smoothstep(0.18, 0.72, u_c)
    flare = 0.255 * np.power(smoothstep(0.56, 1.0, u_c), 1.75)
    lip_rim = 0.022 * np.exp(-((u_c - 0.965) / 0.032) ** 2)
    r = 0.075 + dome + waist + flare + lip_rim

    # 大きい時だけ鋳造の横帯（袈裟襷の帯）を入れる。小さい時は線を減らす
    if tier == "L":
        r = r + 0.018 * np.exp(-((u_c - 0.30) / 0.024) ** 2)
        r = r + 0.022 * np.exp(-((u_c - 0.79) / 0.026) ** 2)
    elif tier == "M":
        r = r + 0.024 * np.exp(-((u_c - 0.78) / 0.034) ** 2)
    # tier S (24, 32) と XS (16) は横帯なし。輪郭を大きく保つ
    if tier in ("S", "XS"):
        r = r * (1.06 if tier == "S" else 1.11)
    return r


def render_icon(size: int) -> Image.Image:
    """指定の px サイズ専用の詳細度でアイコンを 1 枚描く（256 px の縮小は使わない）。"""
    if size >= 128:
        tier = "L"
    elif size >= 48:
        tier = "M"
    elif size >= 24:
        tier = "S"
    else:
        tier = "XS"

    n = size * SS
    aa = 2.0 / n  # 正規化座標 (-1..1) での 1 サブピクセル幅
    px_norm = 2.0 / size  # 出力 1 px 分の正規化幅

    grid = (np.arange(n, dtype=np.float32) + 0.5) / n * 2.0 - 1.0
    px, py = np.meshgrid(grid, grid)

    # --- 1. 暗い青灰の地（角丸の石板） ---
    margin = {
        "L": 0.035,
        "M": 0.025,
        "S": 0.015,
        "XS": 0.0,
    }[tier]
    corner_r = {
        "L": 0.34,
        "M": 0.32,
        "S": 0.28,
        "XS": 0.24,
    }[tier]
    plate_half = 1.0 - margin
    d_plate = rounded_box_sdf(px, py, plate_half, plate_half, corner_r)
    plate_alpha = 1.0 - smoothstep(-aa, aa, d_plate)

    # 左上からの冷たい月光を感じる暗い青灰のグラデーション
    bg_lift = np.clip(1.0 - 0.55 * np.hypot(px + 0.28, py + 0.30), 0.0, 1.0)
    bg_r = 12.0 + 14.0 * bg_lift
    bg_g = 23.0 + 24.0 * bg_lift
    bg_b = 31.0 + 30.0 * bg_lift

    # 板の冷鉄の縁（16 px では細く控えめにし、鐘を邪魔しない）
    border_w = (1.15 if tier == "XS" else 1.45 if tier == "S" else 1.8) * px_norm
    on_border = smoothstep(-border_w - aa, -border_w + aa, d_plate) * plate_alpha
    bevel_dir = np.clip((-px * 0.7 - py * 0.7) * 0.5 + 0.5, 0.0, 1.0)
    rim_col_r = 36.0 + 44.0 * bevel_dir
    rim_col_g = 52.0 + 54.0 * bevel_dir
    rim_col_b = 60.0 + 56.0 * bevel_dir
    rim_mix = on_border * (0.55 if tier == "XS" else 0.80)
    bg_r = bg_r * (1.0 - rim_mix) + rim_col_r * rim_mix
    bg_g = bg_g * (1.0 - rim_mix) + rim_col_g * rim_mix
    bg_b = bg_b * (1.0 - rim_mix) + rim_col_b * rim_mix

    # L サイズでは内側に細い沈み線（綱の枠ではなく石板の段）を 1 本だけ入れる
    if tier == "L":
        inner_d = np.abs(d_plate + 3.2 * px_norm)
        inner_line = (1.0 - smoothstep(0.0, 1.1 * px_norm, inner_d)) * 0.35
        bg_r *= 1.0 - inner_line
        bg_g *= 1.0 - inner_line
        bg_b *= 1.0 - inner_line

    out_r = bg_r.copy()
    out_g = bg_g.copy()
    out_b = bg_b.copy()

    # --- 2. 鐘の寸法（小さいサイズほど余白を詰め、輪郭を大きく太くする） ---
    if tier == "XS":
        y_top, y_lip = -0.58, 0.50
        ring_cy, ring_r, ring_tube = -0.70, 0.145, 0.072
        clap_cy, clap_r = 0.65, 0.165
    elif tier == "S":
        y_top, y_lip = -0.55, 0.49
        ring_cy, ring_r, ring_tube = -0.69, 0.135, 0.058
        clap_cy, clap_r = 0.64, 0.145
    elif tier == "M":
        y_top, y_lip = -0.52, 0.48
        ring_cy, ring_r, ring_tube = -0.67, 0.125, 0.048
        clap_cy, clap_r = 0.62, 0.132
    else:
        y_top, y_lip = -0.50, 0.47
        ring_cy, ring_r, ring_tube = -0.66, 0.118, 0.042
        clap_cy, clap_r = 0.61, 0.122

    h_body = y_lip - y_top
    u = (py - y_top) / h_body
    r_prof = bell_radius(u, tier) * h_body * 0.88

    # 回転体の法線計算用に dr/dy を数値微分で求める
    du = 0.004
    dr_dy = (bell_radius(u + du, tier) - bell_radius(u - du, tier)) * (0.88 / (2.0 * du))

    # 裾の口の下側の緩やかな弧（手前の縁がわずかに下がり、奥の空洞が見える）
    lip_arch = 0.055 * h_body * (1.0 - np.clip((px / np.maximum(r_prof, 1e-4)) ** 2, 0.0, 1.0))
    y_bottom_front = y_lip + lip_arch * 0.35
    y_cavity_center = y_lip + 0.02 * h_body

    # 割れ目の下端がそのまま裾の三角の欠け（TollBell の CHIP）の頂点につながる形にする
    chip_apex_x = 0.285 if tier == "L" else 0.255 if tier == "M" else 0.250 if tier == "S" else 0.225
    chip_h = (0.082 if tier == "L" else 0.086 if tier == "M" else 0.072) * h_body
    chip_slope = 0.78
    d_chip = np.maximum((y_lip - chip_h) - py, np.abs(px - chip_apex_x) * 1.15 - np.maximum(0.0, py - (y_lip - chip_h)) * chip_slope)

    # 鐘本体のマスク
    in_y = (py >= y_top - aa) & (py <= y_bottom_front + aa)
    d_side = np.abs(px) - r_prof
    d_top_cap = y_top - py
    d_bot_cap = py - y_bottom_front
    d_body = np.maximum(d_side, np.maximum(d_top_cap, d_bot_cap))
    # 欠けを削る
    d_body = np.maximum(d_body, -d_chip)

    # --- 3. 頂の吊り輪（竜頭） ---
    d_ring_circle = np.hypot(px, (py - ring_cy) * 1.05) - ring_r
    d_ring = np.abs(d_ring_circle) - ring_tube
    # 竜頭の根元の小さな台座（M/L のみはっきり、S/XS は吊り輪と一体）
    d_boss = rounded_box_sdf(px, py - (y_top - 0.02), 0.13 * h_body, 0.055 * h_body, 0.02 * h_body)
    d_crown = np.minimum(d_ring, d_boss)

    # --- 4. 口の奥の闇と、鐘の舌（玉） ---
    mouth_rx = bell_radius(1.0, tier) * h_body * 0.80
    mouth_ry = (0.095 if tier in ("L", "M") else 0.115) * h_body
    d_mouth = (np.hypot(px / mouth_rx, (py - (y_lip + 0.03 * h_body)) / mouth_ry) - 1.0) * mouth_ry

    d_clapper = np.hypot(px, py - clap_cy) - clap_r
    # 舌の吊り棒（口の奥から舌へ）
    d_rod = np.maximum(np.abs(px) - 0.032 * h_body, np.maximum((y_lip - 0.05) - py, py - clap_cy))

    # --- 5. 背後の落ち影（暗い地の上でも鐘を浮き立たせる） ---
    d_union_shadow = np.minimum(np.minimum(d_body, d_crown), d_clapper)
    shadow = (1.0 - smoothstep(-0.02, 0.14, d_union_shadow - 0.015)) * 0.55
    out_r *= 1.0 - shadow
    out_g *= 1.0 - shadow
    out_b *= 1.0 - shadow

    # --- 6. 口の奥の空洞と、舌（玉）を描く ---
    mouth_mask = (1.0 - smoothstep(-aa, aa, d_mouth)) * (py > y_lip - mouth_ry * 1.1)
    # 空洞の奥は暗い青黒、右奥だけ割れ目の灯がごく弱く反射する
    cav_warm = np.clip((px / mouth_rx) * 0.5 + 0.3, 0.0, 1.0) * 0.22
    cav_r = 8.0 + 34.0 * cav_warm
    cav_g = 14.0 + 20.0 * cav_warm
    cav_b = 19.0 + 8.0 * cav_warm
    out_r = out_r * (1.0 - mouth_mask) + cav_r * mouth_mask
    out_g = out_g * (1.0 - mouth_mask) + cav_g * mouth_mask
    out_b = out_b * (1.0 - mouth_mask) + cav_b * mouth_mask

    # 舌の棒と玉（冷えた鉄 + 左上の月光 + 右上のわずかな灯の照り返し）
    clap_union = np.minimum(d_clapper, d_rod)
    clap_mask = 1.0 - smoothstep(-aa, aa, clap_union)
    cnx = np.clip(px / max(clap_r, 1e-4), -1.0, 1.0)
    cny = np.clip((py - clap_cy) / max(clap_r, 1e-4), -1.0, 1.0)
    cnz = np.sqrt(np.maximum(0.0, 1.0 - cnx * cnx - cny * cny))
    c_moon = np.maximum(0.0, cnx * (-0.58) + cny * (-0.55) + cnz * 0.60)
    c_rim = np.power(1.0 - cnz, 2.0) * np.clip(-cnx * 0.6 - cny * 0.4 + 0.4, 0.0, 1.0)
    c_warm = np.maximum(0.0, cnx * 0.65 + cny * (-0.55) + cnz * 0.52)
    # 口の縁のすぐ下は遮蔽で暗くし、16 px でも胴と舌が離れて見えるようにする
    c_occ = smoothstep(y_lip + 0.01, y_lip + 0.11, py)
    cl_r = (48.0 + 82.0 * c_moon + 58.0 * c_rim + 46.0 * (c_warm ** 2)) * (0.38 + 0.62 * c_occ)
    cl_g = (56.0 + 88.0 * c_moon + 64.0 * c_rim + 26.0 * (c_warm ** 2)) * (0.38 + 0.62 * c_occ)
    cl_b = (60.0 + 88.0 * c_moon + 64.0 * c_rim + 8.0 * (c_warm ** 2)) * (0.38 + 0.62 * c_occ)
    out_r = out_r * (1.0 - clap_mask) + cl_r * clap_mask
    out_g = out_g * (1.0 - clap_mask) + cl_g * clap_mask
    out_b = out_b * (1.0 - clap_mask) + cl_b * clap_mask

    # --- 7. 吊り輪と鐘の胴（冷えた鉄・古びた青銅） ---
    crown_mask = 1.0 - smoothstep(-aa, aa, d_crown)
    # トーラス風の簡易法線
    rad_ring = np.maximum(np.hypot(px, py - ring_cy), 1e-4)
    rnx = (px / rad_ring) * (d_ring_circle / max(ring_tube, 1e-4))
    rny = ((py - ring_cy) / rad_ring) * (d_ring_circle / max(ring_tube, 1e-4))
    rnz = np.sqrt(np.maximum(0.0, 1.0 - np.clip(rnx * rnx + rny * rny, 0.0, 1.0)))
    r_light = np.maximum(0.0, rnx * (-0.55) + rny * (-0.60) + rnz * 0.58)
    cr_r = 56.0 + 105.0 * r_light
    cr_g = 62.0 + 104.0 * r_light
    cr_b = 58.0 + 92.0 * r_light
    out_r = out_r * (1.0 - crown_mask) + cr_r * crown_mask
    out_g = out_g * (1.0 - crown_mask) + cr_g * crown_mask
    out_b = out_b * (1.0 - crown_mask) + cr_b * crown_mask

    body_mask = (1.0 - smoothstep(-aa, aa, d_body)) & in_y if isinstance(in_y, bool) else (1.0 - smoothstep(-aa, aa, d_body))
    nx = np.clip(px / np.maximum(r_prof, 1e-4), -1.0, 1.0)
    ny_raw = -dr_dy * 0.55
    norm_len = np.sqrt(nx * nx + ny_raw * ny_raw + np.maximum(0.02, 1.0 - nx * nx))
    bnx = nx / norm_len
    bny = ny_raw / norm_len
    bnz = np.sqrt(np.maximum(0.0, 1.0 - np.clip(bnx * bnx + bny * bny, 0.0, 0.98)))

    # 月光（左上） + 青緑の照り返し + 左縁の強いリムライト
    moon = np.maximum(0.0, bnx * (-0.60) + bny * (-0.48) + bnz * 0.64)
    spec = np.power(np.maximum(0.0, bnx * (-0.42) + bny * (-0.36) + bnz * 0.83), 9.0)
    rim_left = np.power(1.0 - bnz, 1.65) * np.clip(-bnx * 0.85 + 0.25, 0.0, 1.0)
    rim_right = np.power(1.0 - bnz, 2.2) * np.clip(bnx, 0.0, 1.0)

    # 大きいサイズだけ、潮と緑青・鋳肌のわずかな表情を足す
    patina = 0.0
    if tier == "L":
        patina = (
            0.5 * np.sin(px * 19.0 + py * 11.0) * np.cos(py * 23.0 - px * 7.0)
            + 0.5 * np.sin(px * 43.0 - py * 37.0) * 0.35
        ) * 7.0

    # 冷えた青銅・鉄の色（下ほど潮で冷たく暗く、肩ほどくすんだ真鍮・青銅が残る）
    bronze_mix = smoothstep(0.95, 0.15, u)
    base_r = 50.0 + 36.0 * bronze_mix + patina * 0.7
    base_g = 60.0 + 30.0 * bronze_mix + patina * 0.8
    base_b = 63.0 + 14.0 * bronze_mix + patina * 0.6

    # 小さいサイズほど明暗差を強め、16・24・32 px で一目で鐘の立体に見えるようにする
    contrast_boost = 1.24 if tier == "XS" else 1.15 if tier == "S" else 1.05 if tier == "M" else 1.0
    lit_r = (base_r * (0.44 + 0.92 * moon) + 64.0 * spec + 78.0 * rim_left + 18.0 * rim_right) * contrast_boost
    lit_g = (base_g * (0.46 + 0.90 * moon) + 68.0 * spec + 84.0 * rim_left + 24.0 * rim_right) * contrast_boost
    lit_b = (base_b * (0.50 + 0.86 * moon) + 66.0 * spec + 82.0 * rim_left + 28.0 * rim_right) * contrast_boost

    # 裾の縁の白い塩の気配（art.md 1 章: 潮の跡と塩の線）と輪郭の引き締め
    edge_dark = smoothstep(-1.3 * px_norm, 0.0, d_body) * 0.42
    lit_r *= 1.0 - edge_dark * (0.45 + 0.55 * np.clip(bnx, 0.0, 1.0))
    lit_g *= 1.0 - edge_dark * (0.45 + 0.55 * np.clip(bnx, 0.0, 1.0))
    lit_b *= 1.0 - edge_dark * (0.45 + 0.55 * np.clip(bnx, 0.0, 1.0))

    out_r = out_r * (1.0 - body_mask) + lit_r * body_mask
    out_g = out_g * (1.0 - body_mask) + lit_g * body_mask
    out_b = out_b * (1.0 - body_mask) + lit_b * body_mask

    # --- 8. 割れ目と、その奥にだけ宿る弱い灯の色（#FFB765 系、控えめ） ---
    # HudBell.CRACK と TollBell の割れ目に合わせ、右側面を稲妻状に走る
    if tier == "L":
        crack_pts = [
            (0.11, y_top + 0.14 * h_body),
            (0.05, y_top + 0.33 * h_body),
            (0.16, y_top + 0.47 * h_body),
            (0.08, y_top + 0.68 * h_body),
            (0.21, y_top + 0.83 * h_body),
            (0.32, y_lip - 0.01 * h_body),
        ]
        branches = [
            [(0.05, y_top + 0.33 * h_body), (-0.05, y_top + 0.41 * h_body)],
            [(0.16, y_top + 0.47 * h_body), (0.25, y_top + 0.56 * h_body)],
        ]
        cleft_w = 0.030 * h_body
        core_w = 0.013 * h_body
    elif tier == "M":
        crack_pts = [
            (0.10, y_top + 0.16 * h_body),
            (0.04, y_top + 0.38 * h_body),
            (0.17, y_top + 0.56 * h_body),
            (0.10, y_top + 0.75 * h_body),
            (0.29, y_lip - 0.01 * h_body),
        ]
        branches = []
        cleft_w = max(0.038 * h_body, 0.95 * px_norm)
        core_w = max(0.017 * h_body, 0.52 * px_norm)
    elif tier == "S":
        crack_pts = [
            (0.09, y_top + 0.18 * h_body),
            (0.03, y_top + 0.45 * h_body),
            (0.18, y_top + 0.67 * h_body),
            (0.28, y_lip - 0.01 * h_body),
        ]
        branches = []
        cleft_w = max(0.050 * h_body, 1.10 * px_norm)
        core_w = max(0.024 * h_body, 0.62 * px_norm)
    else:  # XS (16 px): 線を減らし、2 折れの明快な割れ目にする
        crack_pts = [
            (0.08, y_top + 0.20 * h_body),
            (0.04, y_top + 0.52 * h_body),
            (0.26, y_lip - 0.01 * h_body),
        ]
        branches = []
        cleft_w = 1.15 * px_norm
        core_w = 0.66 * px_norm

    d_crack, u_crack = polyline_dist(px, py, crack_pts)
    # 端ほど細くなる（上端は尖って消える）
    taper = smoothstep(0.0, 0.14, u_crack) * (0.65 + 0.35 * u_crack)
    eff_cleft = cleft_w * np.maximum(taper, 0.28)
    eff_core = core_w * np.maximum(taper, 0.20)

    # 割れ目の暗い断面（鐘本体の中だけ）
    cleft_mask = (1.0 - smoothstep(eff_cleft * 0.65, eff_cleft + aa, d_crack)) * body_mask
    # 割れ目のすぐ左際だけに鋭い金属断面の縁光を置く（L/M のみ）
    if tier in ("L", "M"):
        lip_hi = (
            (1.0 - smoothstep(0.0, eff_cleft * 0.45, np.abs(d_crack - eff_cleft * 0.95)))
            * body_mask
            * 0.42
        )
        out_r += 52.0 * lip_hi
        out_g += 56.0 * lip_hi
        out_b += 54.0 * lip_hi

    out_r = out_r * (1.0 - cleft_mask) + 12.0 * cleft_mask
    out_g = out_g * (1.0 - cleft_mask) + 16.0 * cleft_mask
    out_b = out_b * (1.0 - cleft_mask) + 20.0 * cleft_mask

    # 枝ひび（128・256 px だけ。暗いひびのみで灯は出さない）
    for br in branches:
        d_br, u_br = polyline_dist(px, py, br)
        br_w = 0.012 * h_body * (1.0 - 0.65 * u_br)
        br_mask = (1.0 - smoothstep(br_w * 0.4, br_w + aa, d_br)) * body_mask * 0.85
        out_r = out_r * (1.0 - br_mask) + 14.0 * br_mask
        out_g = out_g * (1.0 - br_mask) + 19.0 * br_mask
        out_b = out_b * (1.0 - br_mask) + 23.0 * br_mask

    # 割れ目の奥にだけ見える弱い灯の色（外へ広げず、裂け目の内部と断面際にとどめる）
    warm_halo = np.exp(-((d_crack / np.maximum(eff_cleft * 1.25, 1e-4)) ** 2)) * body_mask * smoothstep(0.04, 0.25, u_crack)
    warm_core = (1.0 - smoothstep(eff_core * 0.35, eff_core + aa * 0.8, d_crack)) * body_mask * smoothstep(0.06, 0.28, u_crack)

    # 灯鐘の色 (#FFB765) を控えめに奥から滲ませる
    halo_strength = 0.38 if tier == "L" else 0.44 if tier == "M" else 0.50
    out_r = out_r + warm_halo * 135.0 * halo_strength
    out_g = out_g + warm_halo * 74.0 * halo_strength
    out_b = out_b + warm_halo * 22.0 * halo_strength

    core_strength = 0.78 if tier in ("L", "M") else 0.86
    out_r = out_r * (1.0 - warm_core * core_strength) + 250.0 * (warm_core * core_strength)
    out_g = out_g * (1.0 - warm_core * core_strength) + 178.0 * (warm_core * core_strength)
    out_b = out_b * (1.0 - warm_core * core_strength) + 98.0 * (warm_core * core_strength)

    # RGBA 合成と 1/SS 縮小（アルファ加重で縁のにじみを防ぐ）
    rgba = np.zeros((n, n, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(out_r, 0.0, 255.0)
    rgba[:, :, 1] = np.clip(out_g, 0.0, 255.0)
    rgba[:, :, 2] = np.clip(out_b, 0.0, 255.0)
    rgba[:, :, 3] = np.clip(plate_alpha * 255.0, 0.0, 255.0)

    # ボックスフィルタで正確に SS×SS 平均（透明画素の色が混ざらないよう事前乗算で平均）
    a_norm = rgba[:, :, 3:4] / 255.0
    premul = rgba[:, :, :3] * a_norm
    premul_small = premul.reshape(size, SS, size, SS, 3).mean(axis=(1, 3))
    a_small = a_norm.reshape(size, SS, size, SS, 1).mean(axis=(1, 3))
    rgb_small = np.where(a_small > 1e-5, premul_small / np.maximum(a_small, 1e-5), 0.0)

    final = np.zeros((size, size, 4), dtype=np.uint8)
    final[:, :, :3] = np.clip(np.rint(rgb_small), 0, 255).astype(np.uint8)
    final[:, :, 3] = np.clip(np.rint(a_small[:, :, 0] * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(final, mode="RGBA")


def pack_dib(img: Image.Image) -> bytes:
    """Windows .ico 標準の 32-bit BGRA DIB（BITMAPINFOHEADER + 下から上の XOR + 4 バイト境界 AND マスク）。"""
    w, h = img.size
    arr = np.asarray(img, dtype=np.uint8)
    # 下の行から上の行へ並び替え、RGBA -> BGRA
    flipped = arr[::-1, :, :]
    bgra = flipped[:, :, [2, 1, 0, 3]].tobytes()

    # AND マスク: 完全透明 (A == 0) の画素を 1、それ以外を 0（各行 32-bit 境界パディング）
    row_bytes = ((w + 31) // 32) * 4
    and_mask = bytearray(row_bytes * h)
    alpha = flipped[:, :, 3]
    for y in range(h):
        for x in range(w):
            if alpha[y, x] == 0:
                and_mask[y * row_bytes + (x >> 3)] |= 0x80 >> (x & 7)

    header = struct.pack(
        "<IIIHHIIIIII",
        40,  # biSize
        w,  # biWidth
        h * 2,  # biHeight (XOR + AND)
        1,  # biPlanes
        32,  # biBitCount
        0,  # biCompression (BI_RGB)
        len(bgra) + len(and_mask),
        0,
        0,
        0,
        0,
    )
    return header + bgra + bytes(and_mask)


def save_ico(images: dict[int, Image.Image], path: Path) -> None:
    """全サイズの独立した画像を 1 つの .ico に格納する（<256 は 32-bit DIB、256 は PNG）。"""
    ordered = [size for size in SIZES if size in images]
    payloads = []
    for size in ordered:
        img = images[size]
        if size >= 256:
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            payloads.append((size, buf.getvalue()))
        else:
            payloads.append((size, pack_dib(img)))

    header = struct.pack("<HHH", 0, 1, len(payloads))
    offset = 6 + 16 * len(payloads)
    entries = []
    for size, data in payloads:
        w_byte = 0 if size >= 256 else size
        h_byte = 0 if size >= 256 else size
        entries.append(struct.pack("<BBBBHHII", w_byte, h_byte, 0, 0, 1, 32, len(data), offset))
        offset += len(data)

    path.write_bytes(header + b"".join(entries) + b"".join(data for _, data in payloads))


# 書体を使わずにサイズ数字を描く 7 セグメント風の線分定義
DIGITS = {
    "0": [((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))],
    "1": [((0.5, 0), (0.5, 1)), ((0.2, 0.2), (0.5, 0))],
    "2": [((0, 0), (1, 0)), ((1, 0), (1, 0.5)), ((1, 0.5), (0, 0.5)), ((0, 0.5), (0, 1)), ((0, 1), (1, 1))],
    "3": [((0, 0), (1, 0)), ((1, 0), (1, 1)), ((0, 0.5), (1, 0.5)), ((0, 1), (1, 1))],
    "4": [((0, 0), (0, 0.5)), ((0, 0.5), (1, 0.5)), ((0.85, 0), (0.85, 1))],
    "5": [((1, 0), (0, 0)), ((0, 0), (0, 0.5)), ((0, 0.5), (1, 0.5)), ((1, 0.5), (1, 1)), ((1, 1), (0, 1))],
    "6": [((1, 0), (0, 0)), ((0, 0), (0, 1)), ((0, 0.5), (1, 0.5)), ((1, 0.5), (1, 1)), ((1, 1), (0, 1))],
    "8": [((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0)), ((0, 0.5), (1, 0.5))],
}


def draw_number(draw: ImageDraw.ImageDraw, text: str, cx: int, y: int, color: tuple[int, int, int]) -> None:
    dw, dh, gap = 8, 13, 4
    total_w = len(text) * dw + (len(text) - 1) * gap
    x0 = cx - total_w // 2
    for ch in text:
        for (ax, ay), (bx, by) in DIGITS[ch]:
            draw.line((x0 + ax * dw, y + ay * dh, x0 + bx * dw, y + by * dh), fill=color, width=2)
        x0 += dw + gap


def save_preview_sheet(images: dict[int, Image.Image], path: Path) -> None:
    """全 7 サイズを、暗い地（上段）と明るい地（下段）に原寸＋小サイズ拡大つきで並べた確認画像。"""
    cols = []
    x = 28
    for size in SIZES:
        col_w = max(size + 28, 76)
        cols.append((size, x, col_w))
        x += col_w
    width = x + 16
    row_h = 340
    sheet = Image.new("RGB", (width, row_h * 2), (20, 24, 28))
    draw = ImageDraw.Draw(sheet)

    # 上段: 暗い地（Windows ダークモード想定 #181C20）、下段: 明るい地（ライトモード想定 #EEF1F0）
    bands = [
        (0, (24, 28, 32), (190, 202, 204)),
        (row_h, (238, 241, 240), (42, 54, 60)),
    ]
    for y0, bg, fg in bands:
        draw.rectangle((0, y0, width, y0 + row_h - 1), fill=bg)
        for size, col_x, col_w in cols:
            cx = col_x + col_w // 2
            draw_number(draw, str(size), cx, y0 + 14, fg)
            img = images[size]
            # 原寸 (1:1) を中央揃えで貼る
            iy = y0 + 42 + (256 - size) // 2
            if size <= 64:
                # 原寸と、ドット構成が見える最近傍拡大 (64 px) を上下に並べる
                iy_real = y0 + 62 - size // 2
                sheet.paste(img, (cx - size // 2, iy_real), img)
                zoom = img.resize((64, 64), Image.NEAREST)
                zy = y0 + 170
                sheet.paste(zoom, (cx - 32, zy), zoom)
                draw.rectangle((cx - 33, zy - 1, cx + 32, zy + 64), outline=fg, width=1)
            else:
                sheet.paste(img, (cx - size // 2, iy), img)

    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, optimize=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    images = {size: render_icon(size) for size in SIZES}
    ico_path = OUT_DIR / "icon.ico"
    png_path = OUT_DIR / "icon.png"
    save_ico(images, ico_path)
    images[256].save(png_path, format="PNG", optimize=True)
    print(f"wrote {ico_path.relative_to(ROOT)} ({ico_path.stat().st_size} bytes, sizes={list(SIZES)})")
    print(f"wrote {png_path.relative_to(ROOT)} ({png_path.stat().st_size} bytes)")
    if len(sys.argv) > 1:
        preview = Path(sys.argv[1])
        save_preview_sheet(images, preview)
        print(f"wrote preview {preview} ({preview.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
