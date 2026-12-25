# -*- coding: utf-8 -*-
"""
gb_preflight.py - pure-Python design feasibility checks for Project 01 Gearbox Housing.
Run:  python output/gearbox/scripts/gb_preflight.py
No Inventor / COM required.
"""
import os, sys, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import gb_dims as D
from inv_preflight import check, run_checks, vol_cylinder, vol_tube, vol_washer


def overlap_len(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def cyl_pair_penetration(r1, zc1, r2, zc2, offset):
    """Penetration volume of two perpendicular infinite-axis cylinders:
    axis1 along X at (y=0, z=zc1), radius r1, x-range (x0,x1);
    axis2 along Y at (x=0, z=zc2), radius r2, y-range (y0,y1).
    offset unused (implicit from zc1-zc2). Returns mm^3 (numeric integration)."""
    pass


def shaft_pair_clash(segs_in, segs_out):
    """segs_in: list of (x0,x1,dia) cylinders along X at Y=0,Z=100.
    segs_out: list of (y0,y1,dia) cylinders along Y at X=0,Z=68.
    Returns (total_pen_volume_mm3, min_gap_mm, details)."""
    zin, zout = D.IN_AXIS[2], D.OUT_AXIS[2]
    dz = 0.05
    zmin, zmax = 30.0, 150.0
    total = 0.0
    details = []
    for (x0, x1, din) in segs_in:
        r1 = din / 2.0
        for (y0, y1, dout) in segs_out:
            r2 = dout / 2.0
            vol = 0.0
            for i in range(int((zmax - zmin) / dz)):
                z = zmin + (i + 0.5) * dz
                if abs(z - zin) >= r1 or abs(z - zout) >= r2:
                    continue
                a = math.sqrt(max(0.0, r1 * r1 - (z - zin) ** 2))   # |y| limit of input cyl
                b = math.sqrt(max(0.0, r2 * r2 - (z - zout) ** 2))   # |x| limit of output cyl
                ox = overlap_len(x0, x1, -b, b)
                oy = overlap_len(y0, y1, -a, a)
                if ox > 0 and oy > 0:
                    vol += ox * oy * dz
            if vol > 1e-6:
                details.append(((x0, x1, din), (y0, y1, dout), round(vol, 2)))
                total += vol
    # minimum vertical gap between remaining radii in overlap-free config:
    # for each pair that shares neither x/y limitation, gap = 32 - r1 - r2
    min_gap = 1e9
    for (x0, x1, din) in segs_in:
        for (y0, y1, dout) in segs_out:
            # pair can only interact near origin: input x-range containing 0? output radius b<=r2
            if x0 > 0 or x1 < 0:
                # input segment starts beyond output cylinder max reach r2 -> no interaction
                if min(abs(x0), abs(x1)) >= dout / 2.0:
                    continue
            if y0 > 0 or y1 < 0:
                if min(abs(y0), abs(y1)) >= din / 2.0:
                    continue
            min_gap = min(min_gap, (zin - zout) - din / 2.0 - dout / 2.0)
    return total, (min_gap if min_gap < 1e8 else None), details


def main():
    checks = []
    add = checks.append

    # ---- 1 base holes vs base / body footprint --------------------------------
    edge_margin = D.BASE_L / 2 - (D.BASE_HOLE_PITCH_X / 2 + D.BASE_HOLE_D / 2)
    body_clear = (D.BASE_HOLE_PITCH_X / 2 - D.BASE_HOLE_D / 2) - D.BODY_L / 2
    add(check("base holes inside base", edge_margin >= 5.0, "edge margin %.1f mm" % edge_margin, edge_margin, ">=5"))
    add(check("base holes outside body footprint", body_clear >= 5.0, "clearance to body wall %.1f mm" % body_clear, body_clear, ">=5"))

    # ---- 2 cover bolts ---------------------------------------------------------
    c_edge = D.FLANGE_L / 2 - (D.COVER_BOLT_X + D.COVER_TAP_D / 2)
    c_edge_y = D.FLANGE_W / 2 - (D.COVER_BOLT_Y + D.COVER_TAP_D / 2)
    add(check("cover bolt edge distance", min(c_edge, c_edge_y) >= 8.0, "min %.1f mm" % min(c_edge, c_edge_y)))
    pad_margin = (D.CORNER_PAD_D - D.COVER_TAP_D) / 2.0
    add(check("corner pad around M8 hole", pad_margin >= 4.0, "radial pad material %.1f mm" % pad_margin))
    drill_bottom = D.BODY_TOP - D.COVER_TAP_DEPTH
    pad_bottom = D.FLANGE_Z0 - D.CORNER_PAD_DEPTH
    add(check("M8 drill stays inside pad/flange", drill_bottom >= pad_bottom + 3.0,
              "drill bottom Z=%.1f, pad bottom Z=%.1f -> margin %.1f" % (drill_bottom, pad_bottom, drill_bottom - pad_bottom)))
    eng_m8 = D.M8_L - D.COVER_T - D.W8_T
    add(check("M8x25 engagement (thread 14)", 1.2 * 8 <= eng_m8 <= D.COVER_THREAD_DEPTH + 0.8,
              "engaged %.1f mm (%.2fd), thread depth %.1f" % (eng_m8, eng_m8 / 8, D.COVER_THREAD_DEPTH), eng_m8))

    # ---- 3 seat bores vs perpendicular walls / bosses ---------------------------
    seat_gap_x = D.INNER_X - D.IN_SEAT_DEPTH + 0  # inner face of input boss X=50
    out_seat_r = D.OUT_SEAT_D / 2.0
    out_pad_r = D.OUT_BOSS_D / 2.0
    in_seat_r = D.IN_SEAT_D / 2.0
    in_pad_r = D.IN_BOSS_D / 2.0
    add(check("input seat bore vs output seat bore", (D.BODY_L / 2 - D.IN_SEAT_DEPTH) > out_seat_r,
              "X gap %.1f mm" % ((D.BODY_L / 2 - D.IN_SEAT_DEPTH) - out_seat_r)))
    # input bore vs output boss pad
    z_pad_max = D.OUT_AXIS[2] + math.sqrt(max(0.0, out_pad_r ** 2 - (D.BODY_L / 2 - D.IN_SEAT_DEPTH) ** 2))
    in_bore_lim_y = D.BODY_W / 2.0 - D.OUT_SEAT_DEPTH   # inner face of output boss pad Y=39
    z_bore_min = D.IN_AXIS[2] - math.sqrt(max(0.0, in_seat_r ** 2 - in_bore_lim_y ** 2))
    add(check("input bore vs output boss pad", z_bore_min - z_pad_max >= 3.0,
              "Z gap %.2f mm (pad top %.2f, bore low %.2f)" % (z_bore_min - z_pad_max, z_pad_max, z_bore_min)))
    # output bore vs input boss pad
    x_gap2 = (D.BODY_L / 2 - D.IN_SEAT_DEPTH) - out_seat_r
    add(check("output bore vs input boss pad", x_gap2 >= 5.0, "X gap %.1f mm" % x_gap2))
    # output seat bore bottom vs body bottom / floor
    z_out_bot = D.OUT_AXIS[2] - out_seat_r
    add(check("output bore above body bottom", z_out_bot - D.BODY_Z0 >= 10.0, "material below bore %.1f mm" % (z_out_bot - D.BODY_Z0)))
    add(check("input boss OD top <= body top", D.IN_AXIS[2] + in_pad_r <= D.BODY_TOP, "boss top Z=%.1f" % (D.IN_AXIS[2] + in_pad_r)))

    # ---- 4 bearing insertion path under flange overhang -------------------------
    in_brg_top = D.IN_AXIS[2] + D.IN_SEAT_D / 2
    add(check("6208 passes under flange (5 mm overhang)", D.FLANGE_Z0 - in_brg_top >= 2.0,
              "flange underside Z=%.1f, bearing top Z=%.1f -> %.1f mm" % (D.FLANGE_Z0, in_brg_top, D.FLANGE_Z0 - in_brg_top)))
    out_brg_top = D.OUT_AXIS[2] + D.OUT_SEAT_D / 2
    add(check("6209 passes under flange", D.FLANGE_Z0 - out_brg_top >= 2.0, "clearance %.1f mm" % (D.FLANGE_Z0 - out_brg_top)))

    # ---- 5 retainer plates vs flange / base fillet / ribs -----------------------
    in_plate_top = D.IN_AXIS[2] + D.IN_RET_PLATE_CY * -1 + D.IN_RET_PLATE_H / 2   # Z 140
    in_plate_top = D.IN_AXIS[2] - D.IN_RET_PLATE_CY + D.IN_RET_PLATE_H / 2  # 100+2+42 = 144? see below
    in_plate_cz = D.IN_AXIS[2] - D.IN_RET_PLATE_CY   # plate centre Z = 102? -> span 60..144 WRONG if sign
    # local y = global Z - axisZ  => global Z = axisZ + local y; rect centre local y = -2 -> Z=98; span 56..140
    in_plate_top = D.IN_AXIS[2] + D.IN_RET_PLATE_CY + D.IN_RET_PLATE_H / 2.0
    in_plate_bot = D.IN_AXIS[2] + D.IN_RET_PLATE_CY - D.IN_RET_PLATE_H / 2.0
    add(check("input retainer plate clears flange", D.FLANGE_Z0 - in_plate_top >= 2.0,
              "plate top Z=%.1f, flange underside %.1f -> %.1f mm" % (in_plate_top, D.FLANGE_Z0, D.FLANGE_Z0 - in_plate_top)))
    add(check("input retainer plate clears ribs", in_plate_bot - D.RIB_X_TOP >= 2.0, "gap %.1f mm" % (in_plate_bot - D.RIB_X_TOP)))
    out_plate_bot = D.OUT_AXIS[2] - D.OUT_RET_PLATE_D / 2.0
    fillet_top = D.BODY_Z0 + D.FILLET_BASE_BODY
    add(check("output retainer clears base fillet", out_plate_bot - fillet_top >= 1.0,
              "plate bottom Z=%.1f, fillet top Z=%.1f -> %.1f mm" % (out_plate_bot, fillet_top, out_plate_bot - fillet_top)))
    rib_x_inner = D.RIB_Y_X - D.RIB_T / 2.0
    add(check("output retainer clears Y-ribs", rib_x_inner - D.OUT_RET_PLATE_D / 2.0 >= 3.0,
              "rib inner X=%.1f, plate radius %.1f -> %.1f mm" % (rib_x_inner, D.OUT_RET_PLATE_D / 2.0, rib_x_inner - D.OUT_RET_PLATE_D / 2.0)))
    add(check("output plate spans wall face", out_plate_bot - D.BODY_Z0 >= 2.0, "plate bottom above base top %.1f mm" % (out_plate_bot - D.BODY_Z0)))

    # ---- 6 retainer screws / heads ---------------------------------------------
    in_hole_inner = D.IN_RET_SCREW_R - D.IN_RET_SCREW_TAP_D / 2.0
    in_hole_outer = D.IN_RET_SCREW_R + D.IN_RET_SCREW_TAP_D / 2.0
    add(check("input M5 land: bore side", in_hole_inner - in_seat_r >= 2.0, "%.1f mm" % (in_hole_inner - in_seat_r)))
    add(check("input M5 land: boss edge", in_pad_r - in_hole_outer >= 2.0, "%.1f mm" % (in_pad_r - in_hole_outer)))
    out_hole_inner = D.OUT_RET_SCREW_R - D.OUT_RET_SCREW_TAP_D / 2.0
    out_hole_outer = D.OUT_RET_SCREW_R + D.OUT_RET_SCREW_TAP_D / 2.0
    add(check("output M5 land: bore side", out_hole_inner - out_seat_r >= 2.0, "%.1f mm" % (out_hole_inner - out_seat_r)))
    add(check("output M5 land: boss edge", out_pad_r - out_hole_outer >= 2.0, "%.1f mm" % (out_pad_r - out_hole_outer)))
    head_in = D.IN_RET_SCREW_R + D.M5_HEAD_D / 2.0
    head_out = D.OUT_RET_SCREW_R + D.M5_HEAD_D / 2.0
    add(check("input M5 head inside plate", head_in <= D.IN_RET_PLATE_W / 2.0, "head edge R=%.2f vs plate half width %.1f" % (head_in, D.IN_RET_PLATE_W / 2.0)))
    add(check("output M5 head inside plate", head_out <= D.OUT_RET_PLATE_D / 2.0, "head edge R=%.2f vs plate radius %.1f" % (head_out, D.OUT_RET_PLATE_D / 2.0)))
    eng_m5_in = D.IN_RET_SCREW_L - D.IN_RET_PLATE_T
    eng_m5_out = D.OUT_RET_SCREW_L - D.OUT_RET_PLATE_T
    add(check("M5x12 input engagement", eng_m5_in >= 5.0 and eng_m5_in <= D.IN_RET_SCREW_THREAD_DEPTH - 1.0,
              "engaged %.1f mm (thread depth %.1f)" % (eng_m5_in, D.IN_RET_SCREW_THREAD_DEPTH)))
    add(check("M5x16 output engagement", eng_m5_out >= 8.0 and eng_m5_out <= D.OUT_RET_SCREW_THREAD_DEPTH - 0.9,
              "engaged %.1f mm (thread depth %.1f)" % (eng_m5_out, D.OUT_RET_SCREW_THREAD_DEPTH)))
    add(check("input screw drill left material", D.IN_SEAT_DEPTH - D.IN_RET_SCREW_TAP_DEPTH >= 8.0, "%.1f mm" % (D.IN_SEAT_DEPTH - D.IN_RET_SCREW_TAP_DEPTH)))
    add(check("output screw drill left material", D.OUT_SEAT_DEPTH - D.OUT_RET_SCREW_TAP_DEPTH >= 7.0, "%.1f mm" % (D.OUT_SEAT_DEPTH - D.OUT_RET_SCREW_TAP_DEPTH)))

    # ---- 7 gasket groove / gasket ----------------------------------------------
    groove_area = D.GROOVE_W * D.GROOVE_DEPTH
    gasket_area = D.GASKET_FREE_W * D.GASKET_FREE_T
    fill = gasket_area / groove_area
    squeeze = (D.GASKET_FREE_T - D.GASKET_DEPTH if False else (D.GASKET_FREE_T - D.GROOVE_DEPTH) / D.GASKET_FREE_T)
    comp_w = gasket_area / D.GROOVE_DEPTH
    add(check("gasket squeeze 15..30%", 0.15 <= squeeze <= 0.30, "%.1f%%" % (squeeze * 100)))
    add(check("gasket groove fill <= 90%", fill <= 0.90, "%.1f%%" % (fill * 100)))
    add(check("compressed gasket fits groove width", comp_w <= D.GROOVE_W - 0.3, "compressed width %.2f vs groove %.2f" % (comp_w, D.GROOVE_W)))
    add(check("installed model volume <= free", D.GASKET_INST_W * D.GASKET_INST_T <= gasket_area + 1e-6,
              "inst %.2f vs free %.2f" % (D.GASKET_INST_W * D.GASKET_INST_T, gasket_area)))
    land_x = (D.GROOVE_CX / 2 - D.GROOVE_W / 2) - D.WINDOW_X
    land_y = (D.GROOVE_CY / 2 - D.GROOVE_W / 2) - D.WINDOW_Y
    add(check("groove inside window land", min(land_x, land_y) >= 3.0, "land X %.2f / Y %.2f mm" % (land_x, land_y)))
    # clearance groove to M8 hole (corner arc)
    gx, gy = D.GROOVE_CX / 2 + D.GROOVE_W / 2, D.GROOVE_CY / 2 + D.GROOVE_W / 2
    r_out = D.GROOVE_R + D.GROOVE_W / 2
    acx, acy = gx - r_out, gy - r_out
    dist_bolt = math.hypot(D.COVER_BOLT_X - acx, D.COVER_BOLT_Y - acy) - r_out - D.COVER_TAP_D / 2
    add(check("groove clear of M8 tapped hole", dist_bolt >= 5.0, "min clearance %.1f mm" % dist_bolt))
    add(check("groove inside bolt pattern", (gx) < D.COVER_BOLT_X - D.COVER_TAP_D / 2, "%.1f < %.1f" % (gx, D.COVER_BOLT_X - D.COVER_TAP_D / 2)))

    # ---- 8 breather -------------------------------------------------------------
    bx, by = D.BREATHER_XY
    add(check("breather inside gasket path", abs(bx) + D.BREATHER_D / 2 < D.GROOVE_CX / 2 - D.GROOVE_W / 2
              and abs(by) + D.BREATHER_D / 2 < D.GROOVE_CY / 2 - D.GROOVE_W / 2,
              "hole edge X=%.1f vs groove inner %.1f" % (abs(bx) + D.BREATHER_D / 2, D.GROOVE_CX / 2 - D.GROOVE_W / 2)))
    add(check("breather inside window opening", abs(bx) + D.BREATHER_D / 2 < D.WINDOW_X and abs(by) + D.BREATHER_D / 2 < D.WINDOW_Y,
              "hole edge X=%.1f vs window %.1f" % (abs(bx) + D.BREATHER_D / 2, D.WINDOW_X)))
    add(check("breather clear of cover bolts", min(math.hypot(bx - x, by - y) for x, y in D.COVER_BOLTS) > 25.0,
              "min %.1f mm" % min(math.hypot(bx - x, by - y) for x, y in D.COVER_BOLTS)))

    # ---- 9 drain ------------------------------------------------------------------
    drill_bot_z = D.DRAIN_AXIS_Z - D.DRAIN_TAP_DRILL / 2.0
    add(check("drain near floor (<= 1 mm)", 0 <= drill_bot_z - D.FLOOR_Z <= 1.0, "tap drill bottom Z=%.2f, floor Z=%.1f" % (drill_bot_z, D.FLOOR_Z)))
    plug_bot_z = D.DRAIN_AXIS_Z - (D.DRAIN_SEAL_OD / 2.0)
    add(check("drain plug clears base top", plug_bot_z - D.BODY_Z0 >= 5.0, "seal bottom Z=%.1f -> %.1f mm" % (plug_bot_z, plug_bot_z - D.BODY_Z0)))
    add(check("drain tap hole inside pad", D.DRAIN_DRILL_DEPTH <= D.DRAIN_PAD_DEPTH + (D.BODY_L / 2 - D.INNER_X) - 3.0,
              "pad+wall=%d, drill=%d" % (D.DRAIN_PAD_DEPTH + (D.BODY_L / 2 - D.INNER_X), D.DRAIN_DRILL_DEPTH)))
    add(check("drain plug engagement", D.DRAIN_PLUG_THREAD_L <= D.DRAIN_THREAD_DEPTH and D.DRAIN_PLUG_THREAD_L >= 10.0,
              "%d mm engaged (thread %d)" % (D.DRAIN_PLUG_THREAD_L, D.DRAIN_THREAD_DEPTH)))
    # drain boss vs input boss / cavity
    add(check("drain pad below input boss", D.DRAIN_AXIS_Z + D.DRAIN_PAD_D / 2.0 <= D.IN_AXIS[2] - in_pad_r,
              "pad top Z=%.1f, input boss bottom %.1f" % (D.DRAIN_AXIS_Z + D.DRAIN_PAD_D / 2.0, D.IN_AXIS[2] - in_pad_r)))

    # ---- 10 shafts (relieved simplified shafts) ------------------------------------
    vol_pen, min_gap, details = shaft_pair_clash(D.IN_SHAFT_SEGS, D.OUT_SHAFT_SEGS)
    add(check("simplified shafts do not intersect", vol_pen < 1e-6, "penetration %.3f mm3, min gap %s mm" % (vol_pen, min_gap)))
    # reference full-diameter through shafts (documented clash EP-01)
    ref_pen, _, _ = shaft_pair_clash([(-70, 70, 40)], [(-60, 60, 45)])
    add(check("EP-01 documented: full-dia shafts clash", ref_pen > 100.0, "reference clash volume %.0f mm3 (20+22.5 > 32)" % ref_pen))
    in_neck_r = [s for s in D.IN_SHAFT_SEGS if s[0] == -22][0][2] / 2.0
    out_neck_r = [s for s in D.OUT_SHAFT_SEGS if s[0] == -22][0][2] / 2.0
    add(check("shaft neck vertical clearance >= 3", D.AXIS_OFFSET - in_neck_r - out_neck_r >= 3.0,
              "gap %.1f mm" % (D.AXIS_OFFSET - in_neck_r - out_neck_r)))

    # ---- 11 shafts vs housing: journals / collars / stubs ---------------------------
    # collar (dia 48) must stay inside cavity (radius 24 around input axis): compare with boss faces at X=+-50
    add(check("input collar inside cavity", 48 / 2 < D.IN_BOSS_D / 2 and 48 / 2 < D.OUT_BOSS_D / 2, "collar OD 48"))
    # stub passes through retainer hole
    add(check("input stub clears retainer hole", 36.0 < D.IN_RET_SPIGOT_ID - 2, "stub 36 vs hole 64"))
    add(check("output stub clears retainer hole", 40.0 < D.OUT_RET_SPIGOT_ID - 2, "stub 40 vs hole 70"))
    # stub lengths beyond retainer plate
    in_stub_out = max(abs(s[1]) for s in D.IN_SHAFT_SEGS) - (D.BODY_L / 2 + D.IN_RET_PLATE_T)
    out_stub_out = max(abs(s[1]) for s in D.OUT_SHAFT_SEGS) - (D.BODY_W / 2 + D.OUT_RET_PLATE_T)
    add(check("input stub protrudes beyond retainer", in_stub_out >= 8.0, "%.1f mm" % in_stub_out))
    add(check("output stub protrudes beyond retainer", out_stub_out >= 10.0, "%.1f mm" % out_stub_out))

    # ---- 12 bearing rings vs spigot (retainer must touch outer ring only) -----------
    add(check("input spigot ID clears inner ring", D.IN_RET_SPIGOT_ID / 2 > D.B_IN["inner_od"] / 2 + 2.0,
              "spigot r %.1f vs inner ring r %.1f" % (D.IN_RET_SPIGOT_ID / 2, D.B_IN["inner_od"] / 2)))
    add(check("input spigot grips outer ring", D.IN_RET_SPIGOT_ID / 2 < D.B_IN["od"] / 2 - 3.0,
              "overlap %.1f mm" % (D.B_IN["od"] / 2 - D.IN_RET_SPIGOT_ID / 2)))
    add(check("output spigot ID clears inner ring", D.OUT_RET_SPIGOT_ID / 2 > D.B_OUT["inner_od"] / 2 + 2.0,
              "spigot r %.1f vs inner ring r %.1f" % (D.OUT_RET_SPIGOT_ID / 2, D.B_OUT["inner_od"] / 2)))
    add(check("output spigot grips outer ring", D.OUT_RET_SPIGOT_ID / 2 < D.B_OUT["od"] / 2 - 3.0,
              "overlap %.1f mm" % (D.B_OUT["od"] / 2 - D.OUT_RET_SPIGOT_ID / 2)))
    add(check("input spigot clearance in seat", 0.0 < D.IN_SEAT_D - D.IN_RET_SPIGOT_OD <= 1.0, "diametral clearance %.1f" % (D.IN_SEAT_D - D.IN_RET_SPIGOT_OD)))
    add(check("output spigot clearance in seat", 0.0 < D.OUT_SEAT_D - D.OUT_RET_SPIGOT_OD <= 1.0, "diametral clearance %.1f" % (D.OUT_SEAT_D - D.OUT_RET_SPIGOT_OD)))
    add(check("input spigot length == recess", abs(D.IN_RET_SPIGOT_L - D.IN_BEARING_RECESS) < 1e-6, "%s" % D.IN_RET_SPIGOT_L))
    add(check("output spigot length == recess", abs(D.OUT_RET_SPIGOT_L - D.OUT_BEARING_RECESS) < 1e-6, "%s" % D.OUT_RET_SPIGOT_L))
    add(check("boss thickness input 18..24", 18.0 <= D.IN_SEAT_DEPTH <= 24.0, "%s mm" % D.IN_SEAT_DEPTH))
    add(check("boss thickness output 18..24", 18.0 <= D.OUT_SEAT_DEPTH <= 24.0, "%s mm" % D.OUT_SEAT_DEPTH))

    # ---- 13 wall/floor minimums, flange & envelope ------------------------------------
    add(check("wall thickness >= 8", D.WALL_T >= 8.0, "%s" % D.WALL_T))
    add(check("floor thickness >= 10", D.FLOOR_T >= 10.0, "%s" % D.FLOOR_T))
    add(check("overall height 162", abs(D.BODY_TOP + D.COVER_T - 162.0) < 1e-6, "%s" % (D.BODY_TOP + D.COVER_T)))
    add(check("body height 140", abs(D.BODY_TOP - D.BODY_Z0 - 140.0) < 1e-6, "%s" % (D.BODY_TOP - D.BODY_Z0)))
    add(check("flange overhangs body 5 mm", abs((D.FLANGE_L - D.BODY_L) / 2 - 5.0) < 1e-6, "X %.1f Y %.1f" % ((D.FLANGE_L - D.BODY_L) / 2, (D.FLANGE_W - D.BODY_W) / 2)))

    # ---- 14 analytic volume estimates (for QA cross-check, ignoring radii/fillets) -----
    vol_base = D.BASE_L * D.BASE_W * D.BASE_T
    vol_body = D.BODY_L * D.BODY_W * (D.FLANGE_Z0 - D.BODY_Z0)
    vol_flange = D.FLANGE_L * D.FLANGE_W * D.FLANGE_T
    vol_cav = (2 * D.INNER_X) * (2 * D.INNER_Y) * (D.FLANGE_Z0 - D.FLOOR_Z)
    vol_window = (2 * D.WINDOW_X) * (2 * D.WINDOW_Y) * D.FLANGE_T
    vol_groove = 2 * ((D.GROOVE_CX - 2 * D.GROOVE_R) + (D.GROOVE_CY - 2 * D.GROOVE_R)) * D.GROOVE_W * D.GROOVE_DEPTH \
        + math.pi * (D.GROOVE_W / 2.0) ** 2 * 0 + 4 * (math.pi * ((D.GROOVE_R + D.GROOVE_W / 2) ** 2 - (D.GROOVE_R - D.GROOVE_W / 2) ** 2) / 4.0) * D.GROOVE_DEPTH
    vol_seats_in = 2 * vol_cylinder(D.IN_SEAT_D, D.IN_SEAT_DEPTH)
    vol_seats_out = 2 * vol_cylinder(D.OUT_SEAT_D, D.OUT_SEAT_DEPTH)
    vol_holes = 4 * vol_cylinder(D.BASE_HOLE_D, D.BASE_T) + 4 * vol_cylinder(5.0, D.IN_RET_SCREW_TAP_DEPTH) \
        + 4 * vol_cylinder(5.0, D.OUT_RET_SCREW_TAP_DEPTH) + 4 * vol_cylinder(D.COVER_TAP_D, D.COVER_TAP_DEPTH) \
        + vol_cylinder(D.DRAIN_HOLE_D, D.DRAIN_DRILL_DEPTH)
    # bosses (approx: pad volume beyond the nominal wall plane, ignoring union overlaps)
    vol_boss_in = 2 * vol_cylinder(D.IN_BOSS_D, D.IN_SEAT_DEPTH - D.WALL_T)       # pad 12 thick
    vol_boss_out = 2 * vol_cylinder(D.OUT_BOSS_D, D.OUT_SEAT_DEPTH - D.WALL_T)    # pad 13 thick
    vol_pads = 4 * vol_cylinder(D.CORNER_PAD_D, D.CORNER_PAD_DEPTH)
    vol_drainpad = vol_cylinder(D.DRAIN_PAD_D, D.DRAIN_PAD_DEPTH)
    vol_ribs = 4 * (0.5 * (D.RIB_X_OUT - D.BODY_L / 2) * (D.RIB_X_TOP - D.BODY_Z0)) * D.RIB_T \
        + 4 * (0.5 * (D.RIB_Y_OUT - D.BODY_W / 2) * (D.RIB_Y_TOP - D.BODY_Z0)) * D.RIB_T
    housing_est = (vol_base + vol_body + vol_flange - vol_cav - vol_window - vol_groove
                   - vol_seats_in - vol_seats_out - vol_holes + vol_boss_in + vol_boss_out + vol_pads + vol_drainpad + vol_ribs)
    print("\nAnalytic volume estimates (mm3):")
    print("  base %.0f  body %.0f  flange %.0f  cavity %.0f  window %.0f  groove %.0f" % (vol_base, vol_body, vol_flange, vol_cav, vol_window, vol_groove))
    print("  seats_in %.0f seats_out %.0f holes %.0f bosses_in %.0f bosses_out %.0f pads %.0f drainpad %.0f ribs %.0f" % (
        vol_seats_in, vol_seats_out, vol_holes, vol_boss_in, vol_boss_out, vol_pads, vol_drainpad, vol_ribs))
    print("  HOUSING approx = %.0f mm3 = %.1f cm3  (fillet/corner-radius adjustments ~ -1..-2%%)" % (housing_est, housing_est / 1000.0))
    cov_est = D.FLANGE_L * D.FLANGE_W * D.COVER_T - 4 * vol_cylinder(D.COVER_CLEAR_D, D.COVER_T) - vol_cylinder(D.BREATHER_D, D.COVER_T)
    print("  COVER approx   = %.0f mm3 = %.1f cm3" % (cov_est, cov_est / 1000.0))
    print("  GROSS cavity free volume = %.0f mm3 = %.2f L" % (vol_cav + vol_window, (vol_cav + vol_window) / 1e6))

    ok = run_checks(checks, "GEARBOX HOUSING PREFLIGHT (Project 01)")
    out = {"ok": ok, "checks": checks,
           "estimates": {"housing_mm3": round(housing_est), "cover_mm3": round(cov_est),
                         "gross_cavity_mm3": round(vol_cav + vol_window)}}
    work = os.path.join(os.path.dirname(HERE), "work")
    os.makedirs(work, exist_ok=True)
    with open(os.path.join(work, "preflight.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    with open(os.path.join(work, "preflight_report.txt"), "w", encoding="utf-8") as f:
        for c in checks:
            f.write("[%s] %s | %s\n" % ("OK" if c["ok"] else "FAIL", c["name"], c.get("detail", "")))
        f.write("RESULT: %s (%d checks)\n" % ("ALL OK" if ok else "ISSUES", len(checks)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
