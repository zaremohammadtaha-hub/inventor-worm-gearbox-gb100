# -*- coding: utf-8 -*-
"""
gb_dims.py - Single source of truth for Project 01: Right-Angle Gearbox Housing.
All dimensions in mm. Origin = centre of base underside (Z=0), X along input shaft,
Y along output shaft, Z up. Material spec: AlSi7Mg0.3-T6.

Reference dims from Project_01_Gearbox_Housing.pdf (v21 A) are marked [REF].
Engineering adjustments are marked [EA-n] and recorded in ASSUMPTIONS.csv / report.
"""
import math

# ----------------------------------------------------------------------------
# Base [REF]
# ----------------------------------------------------------------------------
BASE_L = 200.0          # X
BASE_W = 180.0          # Y
BASE_T = 12.0           # Z 0..12
BASE_CORNER_R = 10.0
BASE_HOLE_D = 13.0      # 4x for M12
BASE_HOLE_PITCH_X = 170.0   # +-85
BASE_HOLE_PITCH_Y = 150.0   # +-75
BASE_HOLES = [(-85.0, -75.0), (85.0, -75.0), (85.0, 75.0), (-85.0, 75.0)]

# ----------------------------------------------------------------------------
# Body [REF: 140 x 120 x 140 without cover and base]
# ----------------------------------------------------------------------------
BODY_L = 140.0          # X +-70
BODY_W = 120.0          # Y +-60
BODY_Z0 = BASE_T        # 12
BODY_TOP = 152.0        # 12 + 140
BODY_CORNER_R = 6.0

WALL_T = 8.0            # [REF] >= 8
FLOOR_T = 12.0          # [REF] >= 10
INNER_X = BODY_L / 2 - WALL_T   # 62
INNER_Y = BODY_W / 2 - WALL_T   # 52
FLOOR_Z = BODY_Z0 + FLOOR_T     # 24
INNER_CORNER_R = 5.0

# Top flange [REF: 150 x 130], thickness chosen [EA-1]
FLANGE_L = 150.0
FLANGE_W = 130.0
FLANGE_T = 10.0         # [EA-1] Z 142..152 (bearing 6208 must pass under 5 mm overhang)
FLANGE_Z0 = BODY_TOP - FLANGE_T   # 142
FLANGE_CORNER_R = 8.0

# Top window in flange (opening to cavity)
WINDOW_X = 43.5         # half-length X
WINDOW_Y = 33.5         # half-width Y
WINDOW_R = 5.0

# Cover bolt pattern [REF: 120 x 100], 4x M8
COVER_BOLT_X = 60.0     # +-
COVER_BOLT_Y = 50.0     # +-
COVER_BOLTS = [(-60.0, -50.0), (60.0, -50.0), (60.0, 50.0), (-60.0, 50.0)]
COVER_TAP_D = 8.0       # nominal major (thread simplified)
COVER_TAP_DEPTH = 16.0  # drill depth from Z=152
COVER_THREAD_DEPTH = 14.0  # M8x1.25 effective [EA-1]
CORNER_PAD_D = 18.0     # [EA-1] pads under flange at bolt corners
CORNER_PAD_DEPTH = 10.0  # Z 132..142

# Top cover [REF: 150 x 130 x 10]
COVER_T = 10.0
COVER_CLEAR_D = 9.0     # 4x through
COVER_CORNER_R = 8.0
BREATHER_XY = (34.0, 0.0)   # [EA-6] inside gasket & window, service access
BREATHER_D = 10.0       # M10x1.5 nominal major through
BREATHER_THREAD_DEPTH = 10.0  # through cover
BREATHER_TAP_DRILL = 8.5

# Gasket groove [EA-2: revised from initial 2.5 x 0.8]
GROOVE_CX = 98.0        # centreline X span
GROOVE_CY = 78.0        # centreline Y span
GROOVE_R = 6.0          # centreline corner radius
GROOVE_W = 3.8
GROOVE_DEPTH = 1.1
GROOVE_Z_BOTTOM = BODY_TOP - GROOVE_DEPTH   # 150.9

# Gasket (NBR flat, free thickness 1.5 [REF])
GASKET_FREE_W = 2.4
GASKET_FREE_T = 1.5
GASKET_INST_W = 3.2     # simplified installed (compressed) width
GASKET_INST_T = 1.1     # = groove depth, squeeze 26.7 %

# ----------------------------------------------------------------------------
# Shaft axes [REF]
# ----------------------------------------------------------------------------
IN_AXIS = ("X", 0.0, 100.0)     # parallel X, Y=0, Z=100
OUT_AXIS = ("Y", 0.0, 68.0)     # parallel Y, X=0, Z=68
AXIS_OFFSET = 32.0

# Bearing seats [REF: 2x80H7 depth>=18 ; 2x85H7 depth>=19]
IN_SEAT_D = 80.0
IN_SEAT_DEPTH = 20.0    # [EA-4] 18..24 boss
IN_BOSS_D = 100.0       # [EA-4]
OUT_SEAT_D = 85.0
OUT_SEAT_DEPTH = 21.0   # [EA-4]
OUT_BOSS_D = 106.0      # [EA-4]

# Bearings [REF 6208 / 6209]
B_IN = dict(name="6208", od=80.0, id=40.0, w=18.0, ring_id=62.0, inner_od=54.0, web_w=10.0)
B_OUT = dict(name="6209", od=85.0, id=45.0, w=19.0, ring_id=67.0, inner_od=59.0, web_w=11.0)
IN_BEARING_RECESS = IN_SEAT_DEPTH - B_IN["w"]    # 2 mm from outer face X=70
OUT_BEARING_RECESS = OUT_SEAT_DEPTH - B_OUT["w"]  # 2 mm from outer face Y=60

# Retainers [EA-5]
# Input: plate 100 x 84 x 6 R14, local rect centre offset y=-2 from axis
IN_RET_PLATE_W = 100.0
IN_RET_PLATE_H = 84.0
IN_RET_PLATE_R = 14.0
IN_RET_PLATE_T = 6.0
IN_RET_PLATE_CY = -2.0          # local y offset (plate covers Z 56..140)
IN_RET_SPIGOT_OD = 79.6
IN_RET_SPIGOT_ID = 64.0
IN_RET_SPIGOT_L = 2.0
IN_RET_SCREW_R = 45.0
IN_RET_SCREW_ANGLES = (45.0, 135.0, 225.0, 315.0)
IN_RET_SCREW_CLEAR_D = 5.5
IN_RET_SCREW_TAP_D = 5.0        # nominal major (simplified)
IN_RET_SCREW_TAP_DEPTH = 10.0   # drill depth from X=70
IN_RET_SCREW_THREAD_DEPTH = 8.0
IN_RET_SCREW_L = 12.0           # ISO 4762 M5x12

# Output: plate dia 106 x 6, spigot 84.6/70 x 2
OUT_RET_PLATE_D = 106.0
OUT_RET_PLATE_T = 6.0
OUT_RET_SPIGOT_OD = 84.6
OUT_RET_SPIGOT_ID = 70.0
OUT_RET_SPIGOT_L = 2.0
OUT_RET_SCREW_R = 47.5
OUT_RET_SCREW_ANGLES = (45.0, 135.0, 225.0, 315.0)
OUT_RET_SCREW_CLEAR_D = 5.5
OUT_RET_SCREW_TAP_D = 5.0
OUT_RET_SCREW_TAP_DEPTH = 12.0
OUT_RET_SCREW_THREAD_DEPTH = 11.0
OUT_RET_SCREW_L = 16.0          # ISO 4762 M5x16

# ----------------------------------------------------------------------------
# Shafts simplified [EA-3 / EP-01]
# segments: (z0, z1, dia) along local axle (Z) = global X (input) / Y (output)
# ----------------------------------------------------------------------------
IN_SHAFT_SEGS = [(-86, -68, 36), (-68, -50, 40), (-50, -44, 48), (-44, -22, 40),
                 (-22, 22, 28), (22, 44, 40), (44, 50, 48), (50, 68, 40), (68, 86, 36)]
OUT_SHAFT_SEGS = [(-82, -58, 40), (-58, -39, 45), (-39, -33, 54), (-33, -22, 45),
                  (-22, 22, 26), (22, 33, 45), (33, 39, 54), (39, 58, 45), (58, 82, 40)]

# ----------------------------------------------------------------------------
# Drain plug [EA-6] on -X wall, M12x1.5
# ----------------------------------------------------------------------------
DRAIN_AXIS_Z = 29.5     # bottom of drill 24.25 (floor 24.0)
DRAIN_Y = 0.0
DRAIN_PAD_D = 26.0
DRAIN_PAD_DEPTH = 14.0  # X -62..-48
DRAIN_HOLE_D = 12.0     # nominal major (tap drill 10.5)
DRAIN_DRILL_DEPTH = 17.0  # from X=-70 to X=-53
DRAIN_THREAD_DEPTH = 14.0  # X -70..-56
DRAIN_TAP_DRILL = 10.5
DRAIN_PLUG_THREAD_L = 12.0
DRAIN_PLUG_HEAD_AF = 18.0
DRAIN_PLUG_HEAD_H = 8.0
DRAIN_SEAL_OD = 20.0
DRAIN_SEAL_T = 1.5

# Cover screws / washers [REF 4x M8]
M8_L = 25.0
M8_HEAD_D = 13.0
M8_HEAD_H = 8.0
M8_SOCKET_AF = 6.0
W8_OD = 16.0
W8_ID = 8.4
W8_T = 1.6
M5_HEAD_D = 8.5
M5_HEAD_H = 5.0
M5_SOCKET_AF = 4.0
SHCS_TIP_CHAMFER = 1.0

# Breather plug
BREATHER_PLUG_AF = 17.0
BREATHER_PLUG_HEAD_H = 7.0
BREATHER_PLUG_SHANK_L = 10.0
BREATHER_PLUG_SEAL_OD = 16.0
BREATHER_PLUG_SEAL_T = 1.0
BREATHER_PLUG_CAP_D = 8.0
BREATHER_PLUG_CAP_H = 4.0

# Ribs (gussets on base ledge, thickness 8)
RIB_T = 8.0
RIB_X_Y = 25.0          # +-X wall ribs at Y=+-25
RIB_X_OUT = 94.0        # X 70..94
RIB_X_TOP = 54.0        # Z 12..54 (2 mm below input retainer plate bottom 56)
RIB_Y_X = 62.0          # +-Y wall ribs at X=+-62 (X 58..66)
RIB_Y_OUT = 84.0        # Y 60..84
RIB_Y_TOP = 100.0       # Z 12..100

# Fillets / chamfers
FILLET_BASE_BODY = 2.0
FILLET_BOSS_ROOT = 3.0  # best effort
CHAMFER_SEAT = 1.0
CHAMFER_EDGE = 1.0

# Part numbers
PN = dict(
    HOUSING="GB-101", COVER="GB-102", RET_IN="GB-103A", RET_OUT="GB-103B",
    GASKET="GB-104", SHAFT_IN="GB-105A", SHAFT_OUT="GB-105B",
    BRG_IN="GB-106A", BRG_OUT="GB-106B",
    SHCS_M8="GB-107", WASHER_8="GB-108", SHCS_M5x12="GB-109", SHCS_M5x16="GB-110",
    DRAIN_PLUG="GB-111", BREATHER="GB-112", ASSY="GB-100",
    WHEEL="GB-113", KEY="GB-114",
    OILSEAL_IN="GB-115", OILSEAL_OUT="GB-116", LEVEL_PLUG="GB-117",
)

# Material names (library names resolved at build time)
MAT_CAST_AL = "AlSi7Mg0.3-T6"   # target; fallback library "Aluminum, Cast" (documented)
MAT_GASKET = "NBR 70 Shore A"
MAT_RETAINER = "Steel, Mild (S235JR, zinc plated)"
MAT_BEARING = "Bearing steel 100Cr6 (simplified)"
MAT_SHAFT = "Steel C45 (simplified)"
MAT_FASTENER = "Steel 8.8, zinc plated"


def ret_positions(radius, angles, axis="X", c1=0.0, c2=100.0):
    """Positions of retainer holes around a bearing axis.
    axis='X' -> returns (y, z) in plane YZ around (Y=0, Z=100) [c1=0,c2=100]
    axis='Y' -> returns (x, z) in plane XZ around (X=0, Z=68)
    """
    out = []
    for a in angles:
        u = radius * math.cos(math.radians(a))
        v = radius * math.sin(math.radians(a))
        out.append((c1 + u, c2 + v))
    return out
