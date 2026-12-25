# -*- coding: utf-8 -*-
"""ext_gear_lib.py - helpers & design data for the worm gear extension (Project 01 rev B)."""
import math

# ---------------- worm gear set (conceptual, fits housing a=32 mm) ----------------
M_X = 2.0          # axial module of worm = transverse module of wheel
Q = 12.0           # diametral quotient of worm
Z1 = 2             # number of worm starts
Z2 = 20            # wheel teeth
A = (Q + Z2) * M_X / 2.0     # 32.0 mm centre distance
RATIO = Z2 / Z1    # 10 : 1
GAMMA_DEG = math.degrees(math.atan(Z1 / Q))   # lead angle 9.4623 deg
PITCH_X = math.pi * M_X              # axial pitch 6.2832
LEAD = Z1 * PITCH_X                  # lead 12.5664
HELIX_K = math.tan(math.radians(GAMMA_DEG)) / (Z2 * M_X / 2.0)   # d(angle)/d(axial) wheel helix ~0.008333 rad/mm
K_WORM = 2 * math.pi / LEAD          # d(angle)/d(axial) worm groove

D1 = Q * M_X            # worm pitch dia 24
DA1 = D1 + 2 * M_X      # worm tip dia 28
DF1 = D1 - 2.4 * M_X    # worm root dia 19.2
D2 = Z2 * M_X           # wheel pitch dia 40
DA2 = D2 + 2 * M_X      # wheel tip dia 44
DF2 = D2 - 2.4 * M_X    # wheel root dia 35.2
B1 = 28.0               # worm threaded length
B2 = 18.0               # wheel face width (along its axis)
ALPHA_N = 20.0          # pressure angle (deg)

# backlash: widen worm groove / thin wheel teeth by BACKLASH_TOTAL (mm at pitch)
BACKLASH = 0.38
# wheel addendum trimmed slightly (1.6 m) for tip clearance in the simplified straight-flank mesh
RA2 = 21.2
RF2 = 17.65

# worm shaft profile (local z = global X), mm: (z0, z1, dia)
WORM_SHAFT_SEGS = [
    (-86, -68, 36), (-68, -50, 40), (-50, -44, 48), (-44, -24, 40), (-24, -14, 18),
    (-14, 14, 28), (14, 24, 18), (24, 44, 40), (44, 50, 48), (50, 68, 40), (68, 86, 36),
]
# output shaft profile (local z = global Y), mm: wheel seat dia 26 over -10..+10, shoulders dia 32 over +-10..14
OUTPUT_SHAFT_SEGS = [
    (-82, -58, 40), (-58, -39, 45), (-39, -33, 54), (-33, -14, 40), (-14, -10, 32),
    (-10, 10, 26), (10, 14, 32), (14, 33, 40), (33, 39, 54), (39, 58, 45), (58, 82, 40),
]
# wheel hub / body
WHEEL_BORE = 26.0
WHEEL_HUB_D = 34.0
WHEEL_HUB_W = 20.0      # along wheel axis
WHEEL_TWIST_TOTAL_DEG = math.degrees(HELIX_K * B2)   # twist across full face width (~8.6 deg)
# key (DIN 6885-A) for 26 mm shaft: 8 x 7, length 16
KEY_B = 8.0
KEY_H = 7.0
KEY_L = 16.0
KEY_SEAT_DEPTH = 4.0      # shaft keyseat depth (floor at y = -(13-4) = -9)
KEYWAY_DEPTH_HUB = 3.3    # hub keyway depth -> top at y = -(13+3.3) = -16.3

# assembly mesh phase (empirically optimised by interference scan over full tooth cycle):
#   worm occurrence rotated about its local Z (global X) by PHI_W; wheel tooth pattern is baked with PHASE_G
PHI_W_DEG = 131.0
PHASE_G_DEG = 8.1


def chain_poly(app, sk, pts, close=True):
    """Create a polyline whose consecutive segments share SketchPoint objects (proper closed loop)."""
    from inv_helpers import mm
    lines = []
    p0 = app.TransientGeometry.CreatePoint2d(mm(pts[0][0]), mm(pts[0][1]))
    start = sk.SketchLines.AddByTwoPoints(p0, app.TransientGeometry.CreatePoint2d(mm(pts[1][0]), mm(pts[1][1])))
    lines.append(start)
    prev = start.EndSketchPoint
    for (x, y) in pts[2:]:
        ln = sk.SketchLines.AddByTwoPoints(prev, app.TransientGeometry.CreatePoint2d(mm(x), mm(y)))
        lines.append(ln)
        prev = ln.EndSketchPoint
    if close:
        ln = sk.SketchLines.AddByTwoPoints(prev, start.StartSketchPoint)
        lines.append(ln)
    return lines


def rot(pts, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def wheel_outline(z_angle_rad, n_teeth=Z2, m=M_X, alpha_deg=ALPHA_N, backlash=BACKLASH,
                  r_tip=None, r_root=None):
    """Closed polygon outline (list of (x,y)) of the wheel cross-section, tooth space centre at angle
    -90 deg + z_angle_rad (local frame, before profile rotation), CCW order.
    Straight-flank tooth approximation of an involute gear (rack-style flanks, 20 deg)."""
    rp = m * n_teeth / 2.0
    ra = r_tip if r_tip is not None else rp + m
    rf = r_root if r_root is not None else rp - 1.2 * m
    tan_a = math.tan(math.radians(alpha_deg))
    s_p = math.pi * m / 2.0 - backlash / 2.0     # tooth thickness at pitch (thinned by half backlash per flank)
    pitch_ang = 2.0 * math.pi / n_teeth
    pts = []
    # tooth k centered at angle a_k = -90deg + (k+0.5)*pitch (so space centre at -90 + k*pitch)
    for k in range(n_teeth):
        a_c = -math.pi / 2.0 + (k + 0.5) * pitch_ang
        # half angular thickness: involute-like taper above base circle, radial flank below base circle
        rb = rp * math.cos(math.radians(alpha_deg))

        def half_ang(r):
            if r >= rb:
                return (s_p / 2.0 - (r - rp) * tan_a) / r
            return (s_p / 2.0 - (rb - rp) * tan_a) / rb
        # root land from previous space to current tooth root start
        a_space_prev = a_c - pitch_ang / 2.0
        a_root_start = a_c - half_ang(rf)
        a_root_end = a_c + half_ang(rf)
        a_tip_start = a_c - half_ang(ra)
        a_tip_end = a_c + half_ang(ra)
        # root arc (approx by 2 points + endpoints)
        def pol(r, a):
            return (r * math.cos(a + z_angle_rad), r * math.sin(a + z_angle_rad))
        # add root points (a couple of intermediate points for smooth arc)
        n_root = 3
        for i in range(n_root):
            a = a_space_prev + (a_root_start - a_space_prev) * i / float(n_root)
            pts.append(pol(rf, a))
        # flank root->tip
        pts.append(pol(rf, a_root_start))
        pts.append(pol(ra, a_tip_start))
        # tip land (2 intermediate pts)
        for i in range(1, 3):
            a = a_tip_start + (a_tip_end - a_tip_start) * i / 3.0
            pts.append(pol(ra, a))
        pts.append(pol(ra, a_tip_end))
        pts.append(pol(rf, a_root_end))
    return pts
