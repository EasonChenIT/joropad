"""Joro + Magic Trackpad deck: every parameter and the derived layout.

Units mm. Axes as in v8: x to the right, y toward the back (y=0 is the edge nearest the user),
z up (z=0 is the desk). Device dimensions come from measurements.json (IDs match docs/measure_sheet.md).
Everything below the "derived" line is computed; edit only the inputs above it.

PROFILE "service": ONE printed part for a print bureau (JLC3DP MJF PA12): an open dock, solid, flat bottom.
                   The Joro and the trackpad drop into two plain pockets (no springs: the openings are sized so
                   they still fit at the bureau's worst-case -0.4%). To take a device out, push it up through the
                   stadium hole in the floor under it. The Joro's top plate shows, 0.3 below the deck.
                   Like the Taobao "Magic Duo" stand: both devices lie flat in their pockets (the Joro on its own
                   feet) and the whole top is one slope that follows them.
                   Charging cables, hidden underneath: the trackpad's side-angle plug sits in a notch behind the
                   glass; its cable drops into a closed channel under the divider and runs in a groove in the
                   Joro's floor, under the Joro, to ONE window at the back right: the Joro's plug in its upper
                   half, the trackpad cable in its lower half.
                   Nothing else to buy for the dock itself: no screws, magnets, foam or glue.
PROFILE "lid"    : the previous service design - two parts, a lift-off lid (only the key caps show) on a
                   full-footprint tray, held by printed snap clips + back hooks.
PROFILE "fdm"    : v9 - eight tiles for a 256 mm home printer (PETG), tight fits, heat-set inserts.
"""
import json as _json, math, os as _os

PROFILE = _os.environ.get("DECK_PROFILE", "service")

# ======================================================================================
# Devices (from measurements.json)
# ======================================================================================
_MPATH = _os.environ.get("DECK_MEASUREMENTS", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "measurements.json"))
M = _json.load(open(_MPATH, encoding="utf-8"))
MEASURED = bool(M.get("confirmed"))
_R = lambda d: d / (math.sqrt(2) - 1)        # corner radius from the corner-to-arc distance along the diagonal

KB_W, KB_D = M["K1_joro_width"], M["K2_joro_depth_bottom"]
KB_BACK_H = M["K3_joro_back_height"]
KB_FRONT_H = M["K4_joro_front_height"]
KB_R = _R(M["K5_joro_corner_d"])
KF_INSET = (M["K6_keys_inset_esc_side"], M["K7_keys_inset_other_side"], M["K8_keys_inset_front"], M["K9_keys_inset_back"])
KEYCAP_H = M["K10_keycap_above_plate"] - M["K12_frame_above_plate"]   # key cap height above the frame top (= panel underside)
KEY_TRAVEL = M["K10_keycap_above_plate"] - M["K11_keycap_above_plate_pressed"]
KB_BACK_PROTRUSION = M["K13_joro_back_protrusion"]   # switch knobs etc. on the Joro's back face
TP_BACK_PROTRUSION = M["T6_tp_back_protrusion"]
FP = M["fdm_ports"]                                  # socket / plug data, only used by the fdm profile
KB_PORT_FACE = M["K15_joro_port_face"]
KB_PORT_X = M["K16_joro_port_from_esc_side"]          # port centre <- the Joro's Esc (left) side
KB_FEET = M.get("K14_joro_feet") or []               # rubber pads: x from the Esc side, y from the front, height h
_foot_back = max([f["h"] for f in KB_FEET if f["y0"] > M["K2_joro_depth_bottom"] / 2] or [0.0])
KB_PORT_Z = M["K17_joro_port_height"] - _foot_back    # port centre above the Joro's body bottom (K17: above the desk)
KB_SWITCH = (M["K18_joro_switch_from_esc_side"], M["K19_joro_switch_width"])   # mode switch next to the port
CAB = M["cables"]

TP_W, TP_D = M["T1_tp_width"], M["T2_tp_depth_bottom"]
TP_FRONT_H, TP_BACK_H = M["T3_tp_front_height"], M["T4_tp_back_height"]
TP_R = _R(M["T5_tp_corner_d"])
TP_PORT_X = M["T9_tp_port_from_left"]               # port centre <- left edge (seen from the front)
TP_PORT_Z = M["T10_tp_port_height"]                  # port centre above the desk, trackpad flat on the desk
TP_SWITCH = (M.get("T12_tp_switch_from_left"), M.get("T13_tp_switch_height"), M.get("T14_tp_switch_width"))
PLUG_HEAD = FP["P1_plug_head_length"]
PLUG_W = FP["P2_plug_head_width"]

SVC = PROFILE in ("service", "lid")       # made by a print bureau
ONE_PIECE = PROFILE == "service"          # open dock, one part
LID = PROFILE == "lid"                    # lift-off lid on a tray, two parts
SOLID_PALM = ONE_PIECE                    # one-piece: palm rests and divider solid down to the desk (flat bottom)
SPRINGS = not ONE_PIECE                   # printed spring fingers (lid); the one-piece has plain pockets
CABLES = False                            # True: charging cables hidden in the dock (slot, tunnel, tray, sockets in the
                                          #   back); off: the user runs both devices on Bluetooth and battery
TP_CABLE_SIDE = "right"                   # side the trackpad's side-angle plug sends its cable ("left" / "right")
KB_SWITCH_ACCESS = True                   # the Joro's WIRED / BT switch can be reached: the back window is widened
                                          #   to it (or, with TOP_NOTCHES, a finger notch from the top)
TP_SWITCH_ACCESS = True                   # with TOP_NOTCHES: finger notch in the divider at the trackpad's switch
TOP_NOTCHES = False                       # finger notches from the top at the switches; off: the top face shows
                                          #   nothing but the two openings (the user wants it whole)
FOOT_MARGIN = 3.0                         # (posts under the feet: only when DEVICES_FLAT is off)
DEVICES_FLAT = ONE_PIECE                  # like the Taobao stand: both devices lie flat in their pockets and the
                                          #   deck slope follows them (the Joro on its own feet on a flat floor)
GROOVE_BASE = 1.2                         # solid left under the cable groove (the bottom stays one flat face)
CABLE_BEND_R = 15.0                       # smallest bend radius the trackpad cable is given (durability)
GROOVE_TURN_R = 25.0                      # radius of the groove's two turns under the Joro
SLOT_COVER = False                        # straight route: a separate printed plate hides the trackpad plug slot
SLOT_ROOF = True                          # straight route: the deck itself roofs the slot (one part); the plug goes
                                          #   in from behind, through the tunnel, after the trackpad is in
SPLITTER = False                          # 1-to-2 cable hidden in a covered bay behind the Joro (superseded: the
                                          #   user plugs the 1-to-2 cable in outside)
TP_SOCKET = True                          # the trackpad's cable is a USB-C male-to-female extension; its socket sits
                                          #   next to the Joro's port, so the back shows two USB-C sockets
SOCK_LIP = 1.2                            # back wall left in front of the socket's face (keeps it from pulling out)
SOCK_FIT = 0.2                            # gap round the socket housing in its pocket
LID_T = 2.0                               # bay lid plate thickness
COVER_LEDGE = 1.2                         # ledge around the slot that the plate rests on
COVER_FIT = 0.15                          # gap between the plate and its recess, per side
CABLE_CLR = 1.0                           # gap around every plug housing
# ======================================================================================
# Shell and structure            (service value if different, else fdm value)
# ======================================================================================
DECK_FRONT_H = 12.0 if LID else (10.0 if ONE_PIECE else None)   # wedge: deck height at the front edge (wrist rest). The back height and the
                                       #   slope follow from the Joro (it must still fit at the back). None = flat deck
                                       #   (one-piece / DEVICES_FLAT: None = as low as the devices allow; a number
                                       #   raises the whole deck, front and back alike)
SKIN = 1.5 if SVC else 1.2           # top panel thickness (palm rests and frame)
KB_SKIN = 0.3 if ONE_PIECE else 1.2  # lid / fdm: panel over the Joro's frame (thin to 0.8 if the key caps stand too low)
                                     # one-piece: how far the Joro's top plate sits below the deck top (open pocket)
KB_GAP = 0.8                         # one-piece: visible gap Joro top outline <-> pocket opening (sides and back)
DIVIDER = 10.0                       # one-piece: deck strip between the trackpad opening and the Joro opening
PUSH_HOLE = (20.0, 50.0)             # one-piece: stadium hole in the floor under each device (width, length)
WALL = 2.4                           # outer side wall
COVER_T = 1.6                        # bottom cover plate
COVER_GAP = 0.5 if SVC else 0.2      # cover <-> wall gap, per side
KB_PAD = 0.0 if ONE_PIECE else (0.4 if SVC else 0.5)   # rail -> Joro gap (one-piece: the Joro sits on the rails;
                                     #   lid: bare backstop, the spring fingers hold the Joro up)
TP_PAD = 0.0 if SVC else 0.5         # rail -> trackpad gap (service: trackpad sits directly on the lid's rails)
TP_DROP = 0.3                        # trackpad glass below the deck top
TP_CLR = 0.5 if SVC else 0.3         # visible gap glass <-> top opening
TP_RING_CLR = 0.5                    # fdm: pocket wall <-> glass outline on all sides
# service: pocket wall offsets (left, right, front, back); opposing spring fingers on all four sides centre it
TP_RING = (2.0, 2.0, 2.3, 2.0)                # front +0.3: the tilted front face leans out ~0.25
RING_T = 1.2                         # trackpad pocket wall
CRUSH = 0.0 if SVC else 0.15         # crush-rib interference; 0 disables the ribs
KB_CLR = 2.0 if SVC else 0.4         # keyboard bay side clearance (service: opposing springs left and right)
KB_CLR_F = 0.1 if SVC else 0.4       # bay front: the seam rib is the datum (service; one-piece: the divider wall)
KB_CLR_B = 3.0 if SVC else 0.4       # bay back: room for the spring fingers (service)
SPRING_T, SPRING_L, SPRING_PRELOAD = 1.0, 12.0, 1.0   # printed leaf springs: thickness, length, nominal squeeze
KF_R = M["K12b_keycap_corner_r"] + (0.8 if SVC else 0.5)
KEY_CLR = 0.8 if SVC else 0.5        # gap between key caps and the opening edge
CORNER_R = 10.0                      # plan corner radius of the deck
E_TOP, E_BOT = 1.0, 0.8              # 45-degree chamfers on the outer top / bottom edges
PC = 0.4                             # chamfer on the top edges of both openings
FRONT_MARGIN = 4.0                   # deck front edge -> trackpad opening
SEAM_RIB = 4.0 if not SVC else 3.0   # full-width rib between trackpad channel and keyboard bay
BACK_WALL = 1.2 if not SVC else 0.0 # keyboard back wall (only needed when a cable runs behind the Joro)
RIB = 1.6                            # palm-rest isogrid rib thickness
P_TOP = 24.0                         # palm-rest isogrid period
COVER_HOLES = False                  # False: solid bottom cover (fully closed). True: isogrid-perforated (v9, lighter)
WEB = 2.4                            # cover isogrid web
P_COV = 18.0                         # cover isogrid period
HOLE_FILLET = 1.5                    # corner radius of the cover isogrid holes
BOSS_R = 3.75                        # screw boss
INSERT_R = 1.25 if SVC else 2.1      # service: pilot for ST3.0 self-tapping screws; fdm: M3 heat-set insert (d4.2)
INSERT_D = 10.0 if SVC else 6.0      # service: pilot depth, takes M3x8 / ST2.9 / No.4 x 3/8in screws
CSK_D = 6.4 if SVC else 6.0          # countersink diameter in the cover
SCREW_R = 1.8 if SVC else 1.7        # screw clearance in the cover
FOOT_R, FOOT_DEPTH = 5.25, 0.6

# ======================================================================================
# USB-C panel sockets (both on the left face) - module dimensions from measurements.json
# ======================================================================================
SOCK_SLOT = (FP["U5_socket_shell_width"] + 0.66, FP["U6_socket_shell_height"] + 0.64)   # stadium hole in the wall
SOCK_BODY = (FP["U1_socket_body_width"], FP["U2_socket_body_height"], FP["U3_socket_body_depth"])
SOCK_WALL = max(0.8, min(FP["U4_socket_shell_protrusion"], WALL))   # wall left in front of the body
SOCK_CLR = 0.5 if SVC else 0.3
SOCK_PAD = 1.0                       # foam between the cover keeper and the socket body
SOCK_ORIENT = "h"                    # "h": slot horizontal (like a laptop). "v": slot vertical, saves ~5 mm of depth

# ======================================================================================
# Printing
# ======================================================================================
SPLIT = not SVC                      # service: one-piece top case and cover; fdm: tiles
PORTS = not SVC                      # USB-C charging sockets in the left face (fdm/v9 only)
# --- lid closure (service) ---
MAG_D, MAG_H = 6.0, 3.0              # (magnets are no longer used; kept so old configs still load)
MAG_POCKET_CLR = 0.5
MAG_PAD_H = 3.0
MAG_BOSS_R = 5.5
SNAP_W, SNAP_T, SNAP_L, SNAP_TOOTH = 12.0, 1.1, 12.0, 1.0   # front snap clips on the tray (PA12 cantilevers);
                                     #   SNAP_L is the longest allowed: a low front shortens it (snap_l below)
SNAP_GAP = 0.3                       # arm <-> lid wall
PIN_R0, PIN_R1, PIN_H, PIN_CLR = 2.0, 1.4, 4.0, 0.5   # 4 conical pins: stop the tray sliding (loose on purpose)
HOOK_W, HOOK_T, HOOK_H, HOOK_TOOTH = 24.0, 1.4, 4.5, 0.9   # back-edge hooks (the lid's hinge)
PRY_W, PRY_H = 30.0, 2.5             # finger notch at the front parting line
PART_CH = 0.4                        # small chamfers on both sides of the parting line
BUILD_VOLUME = (370.0, 276.0, 360.0) # JLC3DP MJF PA12 / PA12-HP
SEAM_STYLE = "straight"              # fdm only. "straight": centre line + seam rib, hidden by the two openings,
                                     #   reinforced by bulkheads. "dovetail": interlocking, outline shows on top.
BED = 256.0
BED_MARGIN = 3.0                     # every fdm tile must fit in BED - 2*BED_MARGIN
GAP = 0.25                           # total gap in every puzzle joint (0.125 per side)
TAB = dict(depth=6.0, neck=7.0, head=11.0)     # dovetail
LUG = dict(depth=8.0, width=12.0)              # rectangular lug that carries a screw boss
DENSITY = 1.01 if SVC else 1.27      # MJF PA12 / PETG, g/cm3 (solid)

# ======================================================================================
# Overrides for experiments: DECK_PARAMS='{"KB_SKIN": 0.8, "SEAM_STYLE": "dovetail"}' python build.py
# ======================================================================================
import json as _json, os as _os
for _k, _v in _json.loads(_os.environ.get("DECK_PARAMS", "{}")).items():
    if _k not in globals() or not _k.isupper():
        raise KeyError(f"DECK_PARAMS: unknown parameter {_k}")
    globals()[_k] = tuple(_v) if isinstance(_v, list) else _v

# ======================================================================================
# Derived layout (do not edit below)
# ======================================================================================
ka = math.atan((KB_BACK_H - KB_FRONT_H) / KB_D)          # keyboard's own wedge angle (rad)
ta = math.atan((TP_BACK_H - TP_FRONT_H) / TP_D)          # trackpad's own wedge angle (rad)
kb_top_len = KB_D / math.cos(ka)                         # length of the Joro's top plate (along the plate)
tp_top_len = TP_D / math.cos(ta)                         # length of the trackpad glass (along the glass)
cab_d = CAB["C8_tp_cable_d"]
if ONE_PIECE and not SPRINGS:
    # plain pockets: the opening gap is the fit
    KB_CLR = KB_GAP
    KB_CLR_B = KB_GAP
    KB_CLR_F = 0.3                   # front: no spring pushes the Joro against the divider, so leave a real gap
    if KB_FEET:   # the Joro stands on its feet; with the cables underneath, posts lift it so a cable fits below
        KB_PAD = max(_foot_back, (cab_d + 0.5) if CABLES else 0.0)
W = KB_W + 2 * KB_CLR + 2 * WALL
tp_gx0 = (W - TP_W) / 2              # glass outline
tp_gx1 = tp_gx0 + TP_W
tp_gy0 = FRONT_MARGIN + TP_CLR
if ONE_PIECE and not SPRINGS:        # trackpad pocket = its opening (glass outline + TP_CLR), straight down
    TP_RING = (TP_CLR, TP_CLR, TP_CLR, max(TP_CLR, TP_BACK_PROTRUSION + 0.5))
elif SVC:
    _rb = max(TP_RING[3], TP_BACK_PROTRUSION + 1.5)
    TP_RING = (TP_RING[0], TP_RING[1], TP_RING[2], _rb)
else:
    _r = max(TP_RING_CLR, TP_BACK_PROTRUSION + 0.5) if TP_BACK_PROTRUSION > 0 else TP_RING_CLR
    TP_RING = (_r, _r, _r, _r)
tp_ring_in = min(TP_RING)            # smallest pocket wall offset
tp_ring_out = tp_ring_in + RING_T
sock_w, sock_h = (SOCK_BODY[0], SOCK_BODY[1]) if SOCK_ORIENT == "h" else (SOCK_BODY[1], SOCK_BODY[0])
slot_w, slot_h = SOCK_SLOT if SOCK_ORIENT == "h" else SOCK_SLOT[::-1]
# trackpad charging plug footprint (from the glass back edge / port centre): depth along y, reach along x
_ct = CAB["C3_tp_plug_type"]
if _ct == "elbow":                   # side-angle plug: the cable leaves sideways at port height
    tp_plug_depth = CAB["C4_tp_plug_depth"]
    tp_plug_reach = (CAB["C6_tp_plug_reach_cable_side"], CAB["C7_tp_plug_reach_other_side"])
elif _ct == "straight":              # straight plug: housing, then the cable bends sideways (radius ~2 x its diameter)
    tp_plug_depth = CAB["C4_tp_plug_depth"] + 2.0 * cab_d
    tp_plug_reach = (CAB["C6_tp_plug_reach_cable_side"] + 2.0 * cab_d, CAB["C7_tp_plug_reach_other_side"])
else:
    raise ValueError(f"cables.C3_tp_plug_type: {_ct!r} (elbow / straight)")
cab_groove_w = cab_d + 1.5           # closed channel under the divider
# where the cable leaves the plug, measured back from the glass back edge: mid-housing (elbow) or behind the
# housing after its bend (straight). The groove is centred there, but never in front of the pocket wall.
_g_rel = CAB["C4_tp_plug_depth"] / 2 if _ct == "elbow" else CAB["C4_tp_plug_depth"] + cab_d
_g0_rel = max(TP_RING[3] + RING_T, _g_rel - cab_groove_w / 2)
# DEVICES_FLAT: the Joro rests on its feet on a flat floor, so its body bottom rises toward the front by the feet's angle
_fr = [f for f in KB_FEET if f["y0"] < KB_D / 2]
_bk = [f for f in KB_FEET if f["y0"] >= KB_D / 2]
_mean = lambda v: sum(v) / len(v)
if _fr and _bk:
    _yf, _hf = _mean([(f["y0"] + f["y1"]) / 2 for f in _fr]), _mean([f["h"] for f in _fr])
    _yb, _hb = _mean([(f["y0"] + f["y1"]) / 2 for f in _bk]), _mean([f["h"] for f in _bk])
    _phi = math.atan((_hf - _hb) / (_yb - _yf))
else:
    _yf, _hf, _yb, _hb, _phi = 0.0, 0.0, KB_D, 0.0, 0.0
KB_TOTAL_H = M.get("K21_joro_total_height")   # desk -> top of the highest key cap, the Joro on its own feet
if KB_TOTAL_H:
    # K21 is the reliable number (one reading over everything); the key cap height above the plate follows from it.
    # The highest cap is the back row, K9 in front of the back edge, where the top plate stands this high:
    _u = KB_D - KF_INSET[3]
    _plate_z = (_hf - (_u - _yf) * math.tan(_phi)) + (KB_FRONT_H + _u * math.tan(ka)) * math.cos(_phi)
    _k10 = KB_TOTAL_H - _plate_z
    KEYCAP_H = _k10 - M["K12_frame_above_plate"]
    KEY_TRAVEL = _k10 - M["K11_keycap_above_plate_pressed"]
TP_STRAIGHT = ONE_PIECE and CABLES and DEVICES_FLAT and _ct == "straight"
HAS_SLOT_COVER = TP_STRAIGHT and SLOT_COVER
HAS_SLOT_ROOF = TP_STRAIGHT and SLOT_ROOF and not HAS_SLOT_COVER
HAS_SPLITTER = TP_STRAIGHT and SPLITTER
HAS_TP_SOCKET = TP_STRAIGHT and TP_SOCKET and not HAS_SPLITTER
SPL = M.get("splitter", {})
if TP_STRAIGHT:
    # straight route: the plug points straight back from the trackpad (open-top slot), then the cable eases down in
    # an S-bend (radius CABLE_BEND_R) inside a short tunnel under the divider to the groove in the Joro's floor.
    # Find the trackpad -> Joro gap that fits plug + S-bend (the port height depends on the gap through the slope).
    _th = ka - _phi
    _zg = GROOVE_BASE + cab_d / 2 + 0.1                              # cable centre in the groove
    _deck_kf = GROOVE_BASE + cab_d + 0.6 + _hf + KB_FRONT_H + KB_SKIN  # deck top over the Joro's front edge
    tp_mid_gap = 30.0
    for _ in range(30):
        _pz = _deck_kf - tp_mid_gap * math.tan(_th) - TP_DROP - TP_BACK_H + TP_PORT_Z
        _drop = max(0.0, _pz - _zg)
        tp_s_len = 2 * math.sqrt(CABLE_BEND_R ** 2 - (CABLE_BEND_R - min(_drop, 2 * CABLE_BEND_R) / 2) ** 2)
        tp_mid_gap = CAB["C4_tp_plug_depth"] + CABLE_CLR + tp_s_len + 0.5
if PORTS:                            # cable channel width
    CW = max(PLUG_HEAD + 0.5 - tp_ring_out, sock_w + 2 * SOCK_CLR)
elif ONE_PIECE:                      # hollow under the divider so the strip between the openings is DIVIDER wide
    CW = max(0.0, DIVIDER + TP_CLR - (TP_RING[3] + RING_T + SEAM_RIB))
    if CABLES:                       # ... and the trackpad's cable groove + plug notch (>= 1 mm wall to the Joro)
        CW = max(CW, cab_groove_w, _g0_rel + cab_groove_w + 1.0 - (TP_RING[3] + RING_T + SEAM_RIB),
                 tp_plug_depth + CABLE_CLR + 1.0 - (TP_RING[3] + RING_T + SEAM_RIB))
        if TP_STRAIGHT:              # room for the straight plug and the S-bend between trackpad and Joro
            CW = max(CW, tp_mid_gap - (TP_RING[3] + RING_T + SEAM_RIB))
else:
    CW = 0.0


def _stack(th, h_f):
    """Plan layout and the Joro's lowest point for deck slope th (rad) and front height h_f.
    The deck top is the plane z = h_f + y tan(th); both devices are tilted so their tops lie parallel to it."""
    t = math.tan(th)
    pk, pt = ka - th, ta - th                            # remaining tilt of each device off the desk
    tp_gy1 = tp_gy0 + tp_top_len * math.cos(th)
    cf = tp_gy1 + TP_RING[3] + RING_T
    kb_fy = cf + CW + SEAM_RIB + KB_CLR_F                # Joro front-bottom edge rests on the seam rib
    y_tf = kb_fy + KB_FRONT_H * math.sin(pk)             # Joro top front edge (plan)
    z_fb = h_f + y_tf * t - KB_SKIN - KB_FRONT_H * math.cos(pk)
    z_bb = z_fb - KB_D * math.sin(pk)                    # back-bottom edge: the Joro's lowest point
    return dict(t=t, pk=pk, pt=pt, tp_gy1=tp_gy1, cf=cf, kb_fy=kb_fy, z_fb=z_fb, z_bb=z_bb)


_z_floor = COVER_T + KB_PAD                              # the Joro's back-bottom edge may come down to here
if DEVICES_FLAT:
    theta = ka - _phi                                    # deck slope = the Joro's top slope as it sits on a desk
    # floor under the Joro: high enough for the cable groove below it
    _kb_floor = (GROOVE_BASE + cab_d + 0.6) if CABLES else COVER_T
    if HAS_TP_SOCKET:   # the extension's socket lies on GROOVE_BASE under the Joro's back edge (beside a foot)
        _gap_b = _hb - (KB_D - _yb) * math.tan(_phi)        # Joro body bottom above its floor at its back edge
        _kb_floor = max(_kb_floor, GROOVE_BASE + CAB["C14_tp_socket_thickness"] + 0.3 - _gap_b)
    _need_fb = lambda pk_: _kb_floor + _yb * math.sin(pk_) + _hb * math.cos(pk_)   # Joro front-bottom z
    _s0 = _stack(theta, 0.0)
    H_FRONT = _need_fb(_s0["pk"]) - _s0["z_fb"]
    # the trackpad lies on its own floor, which needs COVER_T under it; DECK_FRONT_H can only raise the deck
    _pt0 = ta - theta
    _tp_lo = (H_FRONT + (FRONT_MARGIN + TP_CLR) * math.tan(theta) - TP_DROP
              - TP_FRONT_H * math.cos(_pt0) - tp_top_len * math.cos(theta) * math.tan(_pt0))
    H_FRONT += max(0.0, COVER_T - _tp_lo)
    if DECK_FRONT_H is not None:
        H_FRONT = max(H_FRONT, float(DECK_FRONT_H))
elif DECK_FRONT_H is None:
    theta = 0.0
    _s0 = _stack(0.0, 0.0)
    H_FRONT = _z_floor - _s0["z_bb"]                     # flat: lift the deck until the Joro fits
else:
    H_FRONT = float(DECK_FRONT_H)
    if _stack(0.0, H_FRONT)["z_bb"] >= _z_floor:
        raise ValueError(f"DECK_FRONT_H {H_FRONT} is not lower than the flat deck: use None")
    if _stack(ka, H_FRONT)["z_bb"] < _z_floor:
        raise ValueError(f"DECK_FRONT_H {H_FRONT} is too low for the Joro")
    _lo, _hi = 0.0, ka
    for _ in range(60):                                  # smallest slope at which the Joro still fits
        _m = (_lo + _hi) / 2
        if _stack(_m, H_FRONT)["z_bb"] < _z_floor:
            _lo = _m
        else:
            _hi = _m
    theta = _hi
_S = _stack(theta, H_FRONT)
tan_th = _S["t"]
pk, pt = _S["pk"], _S["pt"]                              # tilt of the Joro / trackpad relative to the desk
if DEVICES_FLAT:   # the floor the Joro's feet stand on, and the gap under its body at the back
    KB_FLOOR = _S["z_fb"] - _yb * math.sin(pk) - _hb * math.cos(pk)
    KB_PAD = _S["z_bb"] - COVER_T
else:
    KB_FLOOR = None
WEDGE = theta > 1e-9


def top_z(y):
    """z of the deck top surface at plan position y (before the edge chamfers)."""
    return H_FRONT + y * tan_th


def z_in_top(y):
    return top_z(y) - SKIN           # underside of the panel (palm area)


def z_kb_top(y):
    return top_z(y) - KB_SKIN        # aluminium top plate of the Joro = underside of the panel above it


def z_tp_top(y):
    return top_z(y) - TP_DROP        # trackpad glass


# plan extents of the tilted devices, measured from their front-bottom edge
kb_top_y0 = KB_FRONT_H * math.sin(pk)                    # front top edge sits behind the front bottom edge
kb_plan_d = KB_D * math.cos(pk) + KB_BACK_H * math.sin(pk)   # front-bottom edge -> back-top edge
tp_lean_f = TP_FRONT_H * math.sin(pt)                    # front-bottom edge sticks out ahead of the glass edge

# --- trackpad, channel, seam rib --------------------------------------------------------
tp_gy1 = _S["tp_gy1"]
cf = _S["cf"]                        # front face of the trackpad cable channel
ys = cf + CW + SEAM_RIB / 2          # y of the seam rib centre line
kb_y0 = cf + CW + SEAM_RIB           # keyboard bay front
kb_x0 = WALL                         # keyboard bay left
kb_fy = _S["kb_fy"]                  # Joro front-bottom edge
kb_ty0 = kb_fy + kb_top_y0           # Joro top plate front edge (plan)
kb_ty1 = kb_ty0 + kb_top_len * math.cos(theta)
kb_jx0 = kb_x0 + KB_CLR              # Joro left / right (plan)
kb_jx1 = kb_jx0 + KB_W
kb_tb = kb_fy + kb_plan_d            # Joro top-back edge (plan): its rearmost point
kb_end = kb_fy + kb_plan_d + (max(KB_CLR_B, KB_BACK_PROTRUSION + 0.5 + (1.0 if SVC else 0.0))
                              if KB_BACK_PROTRUSION > 0 else KB_CLR_B)   # bay back, clears knobs on the back
bw1 = kb_end + BACK_WALL             # back face of the keyboard back wall
# rear zone: 90-degree plug head, and the second socket on the flat part of the left face
if PORTS:
    rz_plug = KB_CLR + PLUG_HEAD + 1.0 - BACK_WALL
    rz_sock = (sock_w + 2 * SOCK_CLR) + CORNER_R - WALL
    D = bw1 + max(rz_plug, rz_sock) + WALL
else:
    # only the deck's rounded corner has to clear the bay's rounded corner, plus room for the back hooks
    # the deck's rounded inner corner must enclose the Joro's rounded corner (+0.5), and the back wall must sit
    # behind the bay
    _kb_tb = kb_fy + kb_plan_d                                     # Joro top-back edge
    _ckx, _cky = WALL + KB_CLR + KB_R, _kb_tb - KB_R               # centre of the Joro's back-left corner arc
    _rneed = (CORNER_R - WALL) - (KB_R + 0.5)
    _dx = CORNER_R - _ckx
    _dy = math.sqrt(max(_rneed ** 2 - _dx ** 2, 0.0)) if _dx < _rneed else 0.0
    D = max(kb_end + WALL, _cky - _dy + CORNER_R) + 0.3
    if HAS_SPLITTER:   # bay behind the Joro: its plug, a wide turn, the branch running sideways (see below)
        D = max(D, _kb_tb + CAB["C11_kb_plug_length"] + CABLE_BEND_R + CAB["C12_kb_cable_d"] / 2 + 1.0 + WALL)
H_BACK = top_z(D)                    # deck height at the back edge
H = H_BACK                           # tallest point (bounding boxes, cut tools)
z_sock = (COVER_T + z_in_top(0.0)) / 2   # fdm only (flat deck)
sockets = [
    dict(name="trackpad", y=cf + CW / 2, z=z_sock),
    dict(name="keyboard", y=bw1 + SOCK_CLR + sock_w / 2, z=z_sock),
] if PORTS else []
kb_port = kb_x0 + KB_CLR + KB_PORT_X
tp_port = tp_gx0 + TP_PORT_X

# key field (plan), on the Joro top plate
kf_x0 = kb_x0 + KB_CLR + KF_INSET[0] - KEY_CLR
kf_x1 = kb_x0 + KB_CLR + KB_W - KF_INSET[1] + KEY_CLR
kf_y0 = kb_ty0 + KF_INSET[2] - KEY_CLR
kf_y1 = kb_ty1 - KF_INSET[3] + KEY_CLR

# palm-rest isogrid zones (inside the outer wall, outside the trackpad pocket, in front of the channel)
palm_zones = [(WALL, tp_gx0 - TP_RING[0] - RING_T), (tp_gx1 + TP_RING[1] + RING_T, W - WALL)]

# --- seams of the top case (each tile <= BED - 2*BED_MARGIN) -----------------------------
if SEAM_STYLE == "straight":
    X_FRONT = X_REAR = W / 2         # through the trackpad opening and the key field: only short stubs show
else:
    X_FRONT = 56.0                   # in the left palm rest, clear of the trackpad opening
    X_REAR = W / 2                   # through the keyboard frame (staggered against X_FRONT)
# --- seams of the cover (staggered against the top seams, T-junctions only) ---------------
X_COVER = W / 2 + 45.0
Y_COVER_L = 36.0                     # between the boss rows y=12 and y=60
Y_COVER_R = 84.0                     # between the boss rows y=60 and y=108

# --- screw bosses (M3 inserts; the cover screws into all of them) -------------------------
y_rz_boss = bw1 + BOSS_R - 0.2       # rear-zone bosses hug the keyboard back wall
bosses = []
MAG_POS, PIN_POS, HOOK_X, SNAP_X = [], [], [], []
if ONE_PIECE:                        # one part: nothing to join
    seam_boss_y = None
    SEAM_LUG_X = []
    bulkheads = []
elif LID:
    # no screws, no magnets: 2 snap clips at the front, 4 hooks along the back edge, 4 alignment pins
    seam_boss_y = None
    PIN_POS = [(x, y) for x in (62.0, W - 62.0) for y in (30.0, cf - 12.0)]
    HOOK_X = [45.0, 115.0, W - 115.0, W - 45.0]
    SNAP_X = [40.0, W - 40.0]
    bosses = PIN_POS
    SEAM_LUG_X = []
    bulkheads = []
elif SEAM_STYLE == "straight":
    seam_boss_y = ys - 0.3 - BOSS_R  # on the front face of the seam rib, wholly in the front tiles
    for x in (12.0, 62.0, W - 62.0, W - 12.0):
        for y in (12.0, 60.0, 108.0):
            bosses.append((x, y))
    bosses += [(37.0, 12.0), (W - 37.0, 12.0)]
    SEAM_LUG_X = []
    bosses += [(x, seam_boss_y) for x in (30.0, W / 2 - 14.0, W / 2 + 14.0, W - 30.0)]
    bosses += [(x, y_rz_boss) for x in (60.0, 105.0, W / 2 - 14.0, W / 2 + 14.0, W - 60.0, W - 14.0)]
    # full-height bulkheads on the centre seam (glue faces), with a cable notch at the bottom
    bulkheads = [] if not SPLIT else [dict(y0=cf - 0.2, y1=ys, notch=(cf + 0.8, cf + 8.0)),
                 dict(y0=bw1 - 0.2, y1=D - WALL + 0.2, notch=(y_rz_boss + BOSS_R + 0.5, D - WALL - 1.0))]
else:
    seam_boss_y = kb_y0 - BOSS_R - 0.4   # inside the lugs of the rear tiles, entirely in front of the bay
    for x in (12.0, X_FRONT - 10.0, X_FRONT + 9.0, W - 64.0, W - 12.0):
        for y in (12.0, 60.0, 108.0):
            bosses.append((x, y))
    SEAM_LUG_X = [40.0, 118.0, W / 2 + 15.0, W - 40.0]      # lugs of the rear tiles reaching into the channel
    bosses += [(x, seam_boss_y) for x in SEAM_LUG_X]
    bosses += [(x, y_rz_boss) for x in (60.0, X_REAR - 14.0, X_REAR + 14.0, W - 60.0, W - 14.0)]
    bulkheads = []
BULKHEAD_T = 4.0
NOTCH_H = 6.0

# --- cover support rails ------------------------------------------------------------------
kb_rails = [kb_x0 + KB_CLR + v for v in (12.0, 80.0, 149.0, 218.0, 286.0)]
tp_rails = [tp_gx0 + v for v in (14.0, 80.0, 146.0)]
feet = [] if SVC else [(20.0, 20.0), (W - 20.0, 20.0), (20.0, D - 20.0), (W - 20.0, D - 20.0)]


kb_z_fb = _S["z_fb"]                 # Joro front-bottom edge z
kb_z_bb = _S["z_bb"]                 # Joro back-bottom edge z (its lowest point, = COVER_T + KB_PAD)
tp_fy = tp_gy0 - tp_lean_f           # trackpad front-bottom edge (plan)
tp_z_fb = z_tp_top(tp_gy0) - TP_FRONT_H * math.cos(pt)


def kb_bottom(y):
    """z of the Joro's (tilted) bottom face at plan position y."""
    return kb_z_fb - (y - kb_fy) * math.tan(pk)


def tp_bottom(y):
    return tp_z_fb - (y - tp_fy) * math.tan(pt)


# snap clips: the arm (and the free space above it) must stay under the panel at the front edge
snap_l = min(SNAP_L, z_in_top(WALL) - 1.4 - COVER_T) if LID else SNAP_L

# one-piece: Joro opening (front edge = the divider wall, the Joro's datum) and push-out holes in the floor,
# between the support rails: (x centre, y centre) of each stadium, long axis along y
kb_open_box = (kb_jx0 - KB_GAP, kb_y0, kb_jx1 + KB_GAP, kb_tb + KB_GAP)
push_holes = [(kb_jx0 + (0.27 * KB_W if CABLES else 252.0), kb_fy + KB_D * math.cos(pk) / 2),
              (tp_gx0 + 113.0, (tp_gy0 + tp_gy1) / 2)] if ONE_PIECE else []   # Joro hole: clear of the cable lane


# --- the Joro's feet and the posts under them (one-piece) ----------------------------------------
# a foot at distance v from the front along the Joro's (tilted) bottom sits at plan y = kb_fy + v cos(pk)
kb_feet = [(kb_jx0 + f["x0"], kb_jx0 + f["x1"], kb_fy + f["y0"] * math.cos(pk), kb_fy + f["y1"] * math.cos(pk), f["h"])
           for f in KB_FEET]
kb_posts = [(x0 - FOOT_MARGIN, x1 + FOOT_MARGIN, y0 - FOOT_MARGIN, y1 + FOOT_MARGIN, h)
            for x0, x1, y0, y1, h in kb_feet] if ONE_PIECE and not SPRINGS and not DEVICES_FLAT else []


def kb_foot_bottom(y, h):
    """z of the underside of a foot of height h at plan y."""
    return kb_bottom(y) - h / math.cos(pk)


# --- charging cables (one-piece) ---------------------------------------------------------------
# port centres in the dock: each device's back face is square to its own (tilted) bottom
kb_by = kb_fy + KB_D * math.cos(pk)                      # Joro back-bottom edge (plan)
kb_port_z = kb_z_bb + KB_PORT_Z * math.cos(pk)
kb_port_y = kb_by + KB_PORT_Z * math.sin(pk)
tp_by = tp_fy + TP_D * math.cos(pt)                      # trackpad back-bottom edge (plan)
tp_port_z = tp_bottom(tp_by) + TP_PORT_Z * math.cos(pt)
tp_port_y = tp_by + TP_PORT_Z * math.sin(pt)
if CABLES:
    sg_cab = -1 if TP_CABLE_SIDE == "left" else 1
    # trackpad: open-top notch behind the glass that takes the plug (the cable leaves it sideways)
    _rc, _ro = tp_plug_reach
    _nx = sorted((tp_port + sg_cab * (_rc + CABLE_CLR), tp_port - sg_cab * (_ro + CABLE_CLR)))
    _t2 = CAB["C5_tp_plug_thickness"] / 2
    tp_notch = (_nx[0], _nx[1], tp_gy1 - 0.5, tp_port_y + tp_plug_depth + _t2 * math.sin(pt) + CABLE_CLR,
                tp_port_z - _t2 - tp_plug_depth * math.sin(pt) - CABLE_CLR)            # x0, x1, y0, y1, z bottom
    # closed channel under the divider next to the notch: the cable drops to the floor in it, then passes under
    # the Joro's raised front edge into the front strip of the Joro pocket (the rails start behind that strip)
    groove = (tp_gy1 + _g0_rel, tp_gy1 + _g0_rel + cab_groove_w)                       # y range
    groove_hi = tp_port_z + cab_d / 2 + CABLE_CLR                                      # channel top
    _xe = _nx[0] if sg_cab < 0 else _nx[1]                                             # cable end of the notch
    tp_drop = tuple(sorted((_xe + sg_cab * 25.0, _xe)))                                # x range, ends at the notch
    pass_z = kb_bottom(kb_fy + 1.0) - 0.6                                              # passage under the Joro
    _r = cab_d / 2
    _plug_lo = kb_port_z - CAB["C2_kb_plug_thickness"] / 2 - (D - kb_port_y) * math.sin(pk)
    _plug_hi = kb_port_z + CAB["C2_kb_plug_thickness"] / 2
    lane_x = sum(tp_drop) / 2                                                          # under the Joro's front
    if TP_STRAIGHT:
        # plug slot (open top) right behind the glass, then a plug-sized tunnel under the divider (the S-bend is in
        # it, and the plug end of the cable can be pushed through it), then the groove in the Joro's floor:
        # straight back, a wide turn toward the right under the Joro's front, a wide turn back, straight out under
        # the Joro's own plug through the back window
        _pw = CAB["C6_tp_plug_reach_cable_side"] + CAB["C7_tp_plug_reach_other_side"]
        _x0, _x1 = tp_port - _pw / 2 - CABLE_CLR, tp_port + _pw / 2 + CABLE_CLR
        _pe = tp_port_y + CAB["C4_tp_plug_depth"] + _t2 * math.sin(pt)                  # plug end (soft tail)
        tp_notch = (_x0, _x1, tp_gy1 - 0.5, _pe + CABLE_CLR, tp_port_z - _t2 - CAB["C4_tp_plug_depth"] * math.sin(pt)
                    - CABLE_CLR)                                                         # open-top slot
        groove = (_pe - 1.0, kb_y0 + 0.5)                                                # tunnel y range
        groove_hi = tp_port_z + _t2 + CABLE_CLR                                          # tunnel top
        tp_drop = (_x0, _x1)                                                             # tunnel x range
        tp_plug_end_y = _pe
        groove_w = cab_d + 1.0
        lane_x = tp_port
        tp_exit_x = kb_port
        if HAS_TP_SOCKET:   # the extension's socket: left of the Joro's plug, clear of the Joro's back feet
            sock_hw = CAB["C13_tp_socket_width"] / 2 + SOCK_FIT
            tp_exit_x = kb_port - (CAB["C1_kb_plug_width"] + 4.0)                        # two plugs side by side
            for _f in sorted([f for f in kb_feet if f[2] > kb_fy + KB_D / 2], key=lambda f: -f[0]):
                if _f[0] - 3.0 < tp_exit_x + sock_hw and tp_exit_x - sock_hw < _f[1] + 3.0:
                    tp_exit_x = _f[0] - 3.0 - sock_hw
        lane_turn_y = kb_y0 + GROOVE_TURN_R + 6.0                                        # the run across
        tp_exit_z = GROOVE_BASE + _r + 0.1
        _z0 = GROOVE_BASE
        if abs(tp_exit_x - lane_x) < 2 * GROOVE_TURN_R:
            raise ValueError("trackpad port and Joro port too close in x for two wide turns")
        # cover plate over the slot: flush with the deck, as thick as the room above the plug allows (<= 1.8)
        _room = top_z(tp_gy1 + TP_CLR) - (tp_port_z + _t2)
        cover_t = min(1.8, _room - 0.6)
        cover_box = (_x0 - COVER_LEDGE, _x1 + COVER_LEDGE, tp_gy1 + TP_CLR, _pe + CABLE_CLR + COVER_LEDGE)   # recess
    elif DEVICES_FLAT:
        # groove in the Joro's floor: straight back from the channel under the divider, across, and out under
        # the Joro's own plug (the Taobao stand's "upper half: keyboard port / lower half: cable" window)
        groove_w = cab_d + 1.0
        lane_turn_y = kb_by - 25.0
        tp_exit_x = kb_port
        tp_exit_z = GROOVE_BASE + _r + 0.1
        _z0 = GROOVE_BASE
    else:
        _back_posts = [q for q in kb_posts if q[2] > (kb_fy + kb_by) / 2]
        _fits_under = COVER_T + cab_d + 0.6 <= _plug_lo                                # cable under the Joro plug
        _side = -1 if lane_x < kb_port else 1
        tp_exit_x = kb_port if _fits_under else kb_port + _side * (CAB["C1_kb_plug_width"] / 2 + CABLE_CLR + _r + 0.5)
        for _q in sorted(_back_posts, key=lambda q: abs((q[0] + q[1]) / 2 - kb_port)):  # step round a post
            if _q[0] - _r - 0.8 < tp_exit_x < _q[1] + _r + 0.8:
                tp_exit_x = _q[0] - _r - 0.8 if lane_x < (_q[0] + _q[1]) / 2 else _q[1] + _r + 0.8
        lane_turn_y = min([q[2] for q in _back_posts] or [kb_by]) - _r - 1.0          # turns toward the exit here
        tp_exit_z = COVER_T + _r + 0.1
        _z0 = COVER_T
    _xs = [kb_port - CAB["C1_kb_plug_width"] / 2 - CABLE_CLR, kb_port + CAB["C1_kb_plug_width"] / 2 + CABLE_CLR,
           tp_exit_x - _r - CABLE_CLR, tp_exit_x + _r + CABLE_CLR,
           kb_port - CAB["C9_tp_far_plug_width"] / 2 - CABLE_CLR, kb_port + CAB["C9_tp_far_plug_width"] / 2 + CABLE_CLR]
    if KB_SWITCH_ACCESS and KB_SWITCH[0] is not None:
        _sx = kb_x0 + KB_CLR + KB_SWITCH[0]
        _xs += [_sx - (KB_SWITCH[1] or 6.0) / 2 - 2.0, _sx + (KB_SWITCH[1] or 6.0) / 2 + 2.0]   # room for a finger nail
    kb_window = (min(_xs), max(_xs), _z0,
                 max(_plug_hi + CABLE_CLR, _z0 + CAB["C10_tp_far_plug_thickness"] + 2 * CABLE_CLR))
    if HAS_TP_SOCKET:
        # the Joro's window: its own plug (the 1-to-2 cable's) and, beside it, the WIRED / BT switch
        _xs = [kb_port - CAB["C1_kb_plug_width"] / 2 - CABLE_CLR, kb_port + CAB["C1_kb_plug_width"] / 2 + CABLE_CLR]
        if KB_SWITCH_ACCESS and not TOP_NOTCHES and KB_SWITCH[0] is not None:   # the switch shows in the window
            _sx = kb_x0 + KB_CLR + KB_SWITCH[0]
            _xs += [_sx - (KB_SWITCH[1] or 6.0) / 2 - 2.5, _sx + (KB_SWITCH[1] or 6.0) / 2 + 2.5]
        kb_window = (min(_xs), max(_xs), _plug_lo - CABLE_CLR, _plug_hi + CABLE_CLR)
        # the extension's socket: in a pocket on GROOVE_BASE under the Joro's back edge, face SOCK_LIP inside the
        # back face; the 1-to-2 cable's plug reaches it through a window in that lip, which is narrower than the
        # housing (keeps it from pulling out); a stop in front of it (with a slot for the cable) takes the push
        sock_x = tp_exit_x
        sock_face_y = D - SOCK_LIP
        sock_y0 = sock_face_y - CAB["C15_tp_socket_length"] - SOCK_FIT
        sock_box = (sock_x - sock_hw, sock_x + sock_hw, sock_y0, sock_face_y,
                    GROOVE_BASE, GROOVE_BASE + CAB["C14_tp_socket_thickness"] + SOCK_FIT)
        sock_zc = GROOVE_BASE + CAB["C14_tp_socket_thickness"] / 2                      # receptacle centre
        _ww, _wh = CAB["C1_kb_plug_width"] + 1.0, CAB["C2_kb_plug_thickness"] + 1.0
        sock_window = (sock_x - _ww / 2, sock_x + _ww / 2, sock_zc - _wh / 2, sock_zc + _wh / 2)
        sock_lips = ((CAB["C13_tp_socket_width"] - _ww) / 2, (CAB["C14_tp_socket_thickness"] - _wh) / 2)
        # tray for the spare cable: between the tunnel and the socket, in front of the socket's stop. The cable runs
        # straight across (two R25 turns) or, when longer, back along the left, across the back, forward in the
        # middle, across the front and into the socket (turns of radius tray_r): the middle run takes up the length
        tray = (lane_x - groove_w / 2, sock_x + groove_w / 2, kb_y0 + 0.2, sock_y0 - 3.0)
        tray_r = CABLE_BEND_R
        _ys, _ye = groove[1] - 2.0, sock_y0
        tray_len_min = (_ye - _ys) + (sock_x - lane_x) - 4 * GROOVE_TURN_R + math.pi * GROOVE_TURN_R
        tray_ya, tray_yb = tray[2] + groove_w / 2 + 0.5, tray[3] - groove_w / 2 - 0.5     # runs stay inside these
        _hat = lambda d: (_ye - _ys) + 2 * d + (sock_x - lane_x) - 4 * (2 - math.pi / 2) * tray_r
        tray_len_max = _hat(tray_yb - tray_ya)
        tray_len_hat = _hat(2 * tray_r)                    # shortest "hat"; between this and tray_len_min: waves
    if HAS_SPLITTER:
        # bay behind the Joro (under a lid): the Joro's plug points into it; its branch turns left (radius
        # CABLE_BEND_R) and runs sideways to the junction; the trackpad branch comes out of the groove, turns left
        # too and runs to the junction's other input; the trunk leaves the junction, turns toward the back and goes
        # out through ONE small window. Spare branch length coils up in the bay.
        _R = CABLE_BEND_R
        _rk, _rs = CAB["C12_kb_cable_d"] / 2, SPL["S4_trunk_d"] / 2
        _jl, _jw, _jt = SPL["S1_junction_length"], SPL["S2_junction_width"], SPL["S3_junction_thickness"]
        bay_back = D - WALL
        spl_kb_tail = kb_port_y + CAB["C11_kb_plug_length"]                       # Joro plug's soft tail ends here
        spl_kb_run_y = spl_kb_tail + _R                                          # Joro branch runs sideways here
        spl_jc = (kb_port - _R - 25.0 - _jl / 2, bay_back - _R - _rs - 1.0, GROOVE_BASE + _jt / 2)   # junction centre
        spl_j = (_jl, _jw, _jt)
        spl_trunk_x = spl_jc[0] - _jl / 2 - 2.0 - _R                             # trunk goes out here
        _w = max(CAB["C9_tp_far_plug_width"], 2 * _rs) + 2 * CABLE_CLR
        kb_window = (spl_trunk_x - _w / 2, spl_trunk_x + _w / 2, GROOVE_BASE,
                     GROOVE_BASE + max(CAB["C10_tp_far_plug_thickness"], 2 * _rs) + 2 * CABLE_CLR)
        bay_box = (kb_window[0] - 4.0, min(kb_jx1 - 2.0, W - WALL - 1.0), kb_tb + 0.3, bay_back)
        lid_box = (bay_box[0] - COVER_LEDGE, bay_box[1] + COVER_LEDGE, kb_tb + KB_GAP, bay_back + COVER_LEDGE)
else:
    kb_window = tp_notch = groove = None
# finger notch behind the Joro's WIRED / BT switch (on its back face, next to the port): open on top, the back
# face stays whole
kb_sw_notch = None
kb_sw_window = None
if KB_SWITCH[0] is not None:
    kb_sw_x = kb_x0 + KB_CLR + KB_SWITCH[0]
    kb_sw_z = kb_port_z                                      # same height as the port (back-face photo)
    if ONE_PIECE and KB_SWITCH_ACCESS and not TOP_NOTCHES and not CABLES:
        # a small window in the back face, hidden from the top: the knob sits in it (it sticks out of the Joro's
        # back further than the pocket's gap) and a finger nail or a pen tip reaches it from behind
        _sw = (KB_SWITCH[1] or 6.0) / 2 + 5.0
        kb_sw_window = (kb_sw_x - _sw, kb_sw_x + _sw, kb_sw_z - 5.0, kb_sw_z + 5.0)
if ONE_PIECE and CABLES and HAS_TP_SOCKET and KB_SWITCH_ACCESS and TOP_NOTCHES and KB_SWITCH[0] is not None:
    _sww = (KB_SWITCH[1] or 6.0) + 8.0
    kb_sw_notch = (kb_sw_x - _sww / 2, kb_sw_x + _sww / 2, kb_tb - 0.5, D - 1.6, kb_sw_z - 3.0)
# finger notch in the divider at the trackpad's power switch (on its back edge)
tp_sw_notch = None
if TP_SWITCH[0] is not None:
    tp_sw_x = tp_gx0 + TP_SWITCH[0]
    tp_sw_z = tp_bottom(tp_by) + (TP_SWITCH[1] or TP_PORT_Z) * math.cos(pt)
if ONE_PIECE and TP_SWITCH_ACCESS and TOP_NOTCHES and TP_SWITCH[0] is not None:
    _swx = tp_sw_x
    _sww = (TP_SWITCH[2] or 6.0) + 8.0                       # the knob's travel + a fingertip
    tp_sw_notch = (_swx - _sww / 2, _swx + _sww / 2, tp_gy1 - 0.5, tp_gy1 + TP_RING[3] + 7.0, tp_sw_z - 3.0)

def summary():
    rows = [
        ("deck W x D", f"{W:.1f} x {D:.1f}"),
        ("deck height front / back", f"{H_FRONT:.2f} / {H_BACK:.2f}  (slope {math.degrees(theta):.2f} deg)"
                                     if WEDGE else f"{H:.2f} (flat)"),
        ("Joro own wedge / tilt on desk", f"{math.degrees(ka):.2f} / {math.degrees(pk):.2f} deg"),
        ("Joro plan depth (tilted)", f"{kb_plan_d:.2f}  (footprint {KB_D})"),
        ("Joro bottom front / back z", f"{kb_z_fb:.2f} / {kb_z_bb:.2f}"),
        ("trackpad own wedge / tilt", f"{math.degrees(ta):.2f} / {math.degrees(pt):.2f} deg, glass plan depth "
                                      f"{tp_gy1 - tp_gy0:.2f}"),
        ("trackpad bottom front / back z", f"{tp_bottom(tp_fy):.2f} / {tp_bottom(tp_fy + TP_D * math.cos(pt)):.2f}"),
        ("channel width", f"{CW:.2f}"),
        ("seam rib centre ys / bay", f"{ys:.2f} / {kb_y0:.2f}..{kb_end:.2f}"),
        ("rear zone (bay -> outside)", f"{D - kb_end:.2f}"),
        ("key cap proud of the deck", f"{KEYCAP_H - KB_SKIN:.2f} (pressed: {KEYCAP_H - KB_SKIN - KEY_TRAVEL:.2f})"),
        ("profile", PROFILE + ("" if MEASURED else "  (measurements NOT confirmed: estimates)")),
        ("seam style", SEAM_STYLE if SPLIT else "one piece"),
        ("bosses / M3 screws", f"{len(bosses)}" if not SVC else "none"),
    ]
    if LID:
        rows.insert(-3, ("snap arm T x W x L", f"{SNAP_T} x {SNAP_W} x {snap_l:.2f}"))
    if ONE_PIECE:
        rows.insert(-3, ("Joro top below the deck", f"{KB_SKIN:.2f}; opening gap {KB_GAP} (front {KB_CLR_F} + lean)"
                                                    + ("; no springs" if not SPRINGS else "")))
        rows.insert(-3, ("divider between the openings", f"{kb_y0 - (tp_gy1 + TP_CLR):.2f}"))
    if CABLES:
        rows.insert(-3, ("back window x / z", f"{kb_window[0]:.1f}..{kb_window[1]:.1f} / {kb_window[2]:.1f}..{kb_window[3]:.1f}"
                                              + ("  (Joro port)" if HAS_TP_SOCKET else "  (both cables)")))
        if HAS_TP_SOCKET:
            rows.insert(-3, ("trackpad socket", f"x {sock_x:.1f} (Joro port {kb_port:.1f}), z {sock_box[4]:.1f}.."
                                               f"{sock_box[5]:.1f}, face {SOCK_LIP} inside the back; tray "
                                               f"{tray[1] - tray[0]:.0f} x {tray[3] - tray[2]:.0f} for "
                                               f"{tray_len_min:.0f}..{tray_len_max:.0f} mm of cable"))
        rows.insert(-3, ("trackpad plug notch x / y", f"{tp_notch[0]:.1f}..{tp_notch[1]:.1f} / "
                                                     f"{tp_notch[2]:.1f}..{tp_notch[3]:.1f} ({_ct})"))
        if HAS_SPLITTER:
            rows.insert(-3, ("1-to-2 cable", f"junction at x {spl_jc[0]:.0f} in a {bay_box[1] - bay_box[0]:.0f} x "
                                            f"{bay_box[3] - bay_box[2]:.0f} bay under a lid; trunk out at x {spl_trunk_x:.0f}"))
        if TP_STRAIGHT:
            rows.insert(-3, ("trackpad cable", f"straight plug, S-bend R{CABLE_BEND_R:.0f} over {tp_s_len:.1f}, "
                                              f"trackpad -> Joro {tp_mid_gap:.1f}; groove turns R{GROOVE_TURN_R:.0f}"))
        elif DEVICES_FLAT:
            rows.insert(-3, ("trackpad cable", f"groove {groove_w:.1f} wide, {KB_FLOOR - GROOVE_BASE:.1f} deep in the "
                                              f"Joro's floor; lane x {lane_x:.1f}, out at x {tp_exit_x:.1f}"))
        else:
            rows.insert(-3, ("trackpad cable", f"under the Joro: {KB_PAD:.1f} clear under its body at the back, lane x "
                                              f"{lane_x:.1f}, out at x {tp_exit_x:.1f}"))
    if DEVICES_FLAT:
        rows.insert(-3, ("devices lie flat", f"Joro on its feet on a flat floor at z {KB_FLOOR:.2f}; trackpad tilt "
                                            f"{math.degrees(pt):.2f} deg on its own floor"))
    if kb_posts:
        rows.insert(-3, ("Joro feet / posts", f"{len(kb_feet)} feet on {len(kb_posts)} posts"))
    return "\n".join(f"  {k:32s} {v}" for k, v in rows)


if __name__ == "__main__":
    print(summary())
