"""Bowling Arm V8 — Fusion 360 Hybrid Design generator.

Upgrades from V7:
- Ground plane at Z = 0 on the bottom of the rubber leveling pads (shoulder remains H = 1320 mm).
- Resolves the 11.8 mm FIX_Mount_spacer vs FIX_Rail_L interference and replaces the
  single-sided motor cantilever with a dual-spacer crossmember spanning both trestle legs.
- Removes the redundant rear coaxial FIX_Rotary_drive motor; replaces it with a compact
  rear pillow-block bearing and encoder housing so the front 18T -> 36T (2:1) gear train
  is the unambiguous drive path.
- Assigns realistic engineering materials (alloy steel for gears, shafts, spindles, bolts,
  keys, pushrod, and return spring; bronze bushings; rubber pads; nylon grip; Al 6061 frame).
- Adds running clearances on journal/pin bores, widens gear face to 22 mm, adds a compact
  wrist trigger servo body behind WRIST_Trigger_mount, removes the GATE_Torque_tube vs
  WRIST_Gate_cover overlap, and tunes FINGER_Return_spring clearance to WRIST_Spring_stop.
- Adds Fusion MotionLinks for the 2:1 gear stage and parallel 4-bar thumb trigger linkage.
"""
from math import sin, cos, radians, sqrt, pi, atan2, degrees
from pathlib import Path
import traceback

ink = '232A32'
dark = '11161C'
titan = 'BAC4CB'
orange = 'F46A1B'
metal = 'D9E0E4'
ochre = 'E8AE4D'
red = 'B71F36'


# Each closed sketch consists of line endpoints and true circular arcs.
def ar(x, y, r, a, b):
    return ('A', x, y, r, a, b)


def cp(x, y, r, param=''):
    return ('C', x, y, r, param)


def at(x, y, r, a):
    return (x + r * cos(radians(a)), y + r * sin(radians(a)))


def rr(x, y, w, h, r):
    return [
        ar(x + i * (w * 0.5 - r), y + j * (h * 0.5 - r), r, k * 90, k * 90 + 90)
        for k, (i, j) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)])
    ]


def hexagon(x, y, r):
    return [at(x, y, r, k * 60 + 30) for k in range(6)]


def rot(loop, x, y, a):
    c, s = cos(radians(a)), sin(radians(a))

    def f(u, v):
        return x + u * c - v * s, y + u * s + v * c

    return [ar(*f(p[1], p[2]), p[3], p[4] + a, p[5] + a) if p[0] == 'A' else f(*p) for p in loop]


def pocket(p, d=2):
    out = []
    for i, (x, y) in enumerate(p):
        for j in [i - 1, (i + 1) % len(p)]:
            u, v = p[j]
            z = min(0.24, d / ((u - x) ** 2 + (v - y) ** 2) ** 0.5)
            out.append((x + (u - x) * z, y + (v - y) * z))
    return out


# Normal is +Z for flat parts and -Y (towards viewer) for vertical front profiles.
def matrix(x, y, z, angle=None):
    if angle is None:
        return ((x, y, z), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    c = cos(radians(angle))
    s = sin(radians(angle))
    return ((x, y, z), (c, 0, s), (-s, 0, c), (0, -1, 0))


parts = []
params = {}


def add(name, color, placement, t, outline, holes=(), par=''):
    if par:
        params[par] = t
    parts.append((name, color, placement, t, outline, list(holes), par))


def flat(name, color, z, t, outline, holes=(), par=''):
    add(name, color, matrix(0, 0, z), t, outline, holes, par)


def front(name, color, x, y, z, t, outline, holes=(), par='', a=0):
    add(name, color, matrix(x, y, z, a), t, outline, holes, par)


# Key dimensions (mm) — Z = 0 is the floor plane at bottom of leveling pads.
H = 1320            # Shoulder height above floor (matches physics.py PIVOT)
PAD_H = 21          # Rubber leveling pad height (Z: 0..21)
BASE_T = 18         # Steel baseplate thickness (Z: 21..39)
BASE_TOP = PAD_H + BASE_T  # 39 mm
BASE_YC = 120       # Base Y center (Y: -180..420, span 600 mm)
TRESTLE_FRONT = 98  # Front face of trestle (+Y)
TRESTLE_T = 80      # Trestle depth (Y: 98..178)
TRESTLE_BACK = TRESTLE_FRONT + TRESTLE_T  # 178 mm
RADIUS = 780        # Nominal arm radius (rebuild with 750 or 800)
L = RADIUS - 130    # Shoulder-to-wrist link length (650 mm)
W = H + L           # Wrist pivot height at 0 deg (1970 mm)


def material_for(name):
    """Map component name to realistic engineering material."""
    tag = name[4:] if len(name) > 4 and name[:2].isdigit() else name
    if tag == 'BALL_Cricket':
        return 'Ball equivalent 160 g'
    if tag.startswith('FIX_Pad_'):
        return 'Rubber'
    if tag in ('FINGER_Index', 'FINGER_Middle', 'GATE_Thumb', 'WRIST_Trigger_servo'):
        return 'Nylon 6'
    if tag in ('FIX_Journal', 'FIX_Rear_journal', 'GATE_Torque_tube'):
        return 'Bronze'
    steel_exact = {
        'FIX_Base', 'FIX_Bearing_seat', 'FIX_Drive_flange',
        'ARM_Shaft', 'ARM_Gear_36T', 'ARM_Output_spindle', 'ARM_Retainer',
        'PINION_Input_18T', 'PINION_Spindle', 'PINION_Key',
        'WRIST_Trunnion', 'WRIST_Gate_pin', 'WRIST_Spring_stop',
        'FINGER_Axle', 'FINGER_Return_spring',
        'DRIVER_Input_axle', 'ROD_Pushrod',
    }
    steel_tokens = ('bolt', 'fastener', 'pivot', 'clevis', 'nut')
    if tag in steel_exact or any(tok in tag.lower() for tok in steel_tokens):
        return 'Steel'
    return 'Aluminum 6061'


def define(A=True):
    parts.clear()
    params.clear()
    params.update(DriveBore=50, WristBore=24, ThumbBore=14, ThumbClearBore=14.2)

    # 01: Grounded steel baseplate sitting on leveling pads (Z: 21..39)
    flat(
        'FIX_Base', ink, PAD_H, BASE_T,
        rr(0, BASE_YC, 840, 600, 48),
        [cp(i * 355, BASE_YC + j * 230, 16) for i in [-1, 1] for j in [-1, 1]],
        'BaseThickness',
    )

    # 02: Tapered Aluminum 6061 A-frame trestle (Y: 98..178, Z: 39..1430)
    tr_h = H - BASE_TOP  # 1281 mm from base top to shoulder axis
    taper_top = tr_h - 142  # 1139 mm
    tr = [
        (-310, 0), (310, 0), (310, 62), (110, taper_top),
        ar(0, tr_h, 110, 0, 180), (-110, taper_top), (-310, 62),
    ]
    cuts = [cp(0, tr_h, 72.0)]
    for h, a, b in [(72, 233, 171), (434, 166, 102), (796, 99, 49)]:
        cuts.append(pocket([(-a, h), (a, h), (b, h + 306), (-b, h + 306)], 22))
    front('FIX_Trestle', titan, 0, TRESTLE_BACK, BASE_TOP, TRESTLE_T, tr, cuts, 'FrameDepth')

    def disk(name, col, y, t, r, inside=0, x=0, z=H):
        front(name, col, x, y, z, t, cp(0, 0, r), [cp(0, 0, inside)] if inside else [])

    # 03-06: Shoulder bearing stack + compact rear bearing & encoder housing (no duplicate motor)
    disk('FIX_Bearing_seat', ink, TRESTLE_BACK, TRESTLE_T, 72, 48)
    disk('FIX_Journal', ochre, TRESTLE_BACK, TRESTLE_T, 48, 25.1)
    disk('FIX_Drive_flange', ink, TRESTLE_FRONT, 34, 103, 25.5)
    disk('FIX_Rear_housing', dark, TRESTLE_BACK + 70, 70, 76, 42)
    disk('FIX_Rear_journal', ochre, TRESTLE_BACK + 70, 70, 42, 25.1)

    # 08-10: Shoulder shaft, hub, and lightened 28 mm arm beam
    disk('ARM_Shaft', metal, TRESTLE_BACK + 70, TRESTLE_BACK + 100, 25)  # Y: -30..248
    disk('ARM_Hub', orange, 62, 48, 56, 25)                             # Y: 14..62
    arm = [ar(0, 0, 76, 150, 390), (41, 134), (29, L - 65), ar(0, L, 29, 0, 180), (-29, L - 65), (-41, 134)]
    slots = [cp(0, 0, 25, 'DriveBore'), cp(0, L, 12.2)]
    for k in range(4):
        a_w = 19 - k * 2
        z_s = 102 + k * (L - 166) / 4
        h_s = (L - 166) / 4 - 26
        slots.append(pocket([(-a_w, z_s), (a_w, z_s + 12), (a_w - 1, z_s + h_s), (-a_w + 1, z_s + h_s - 12)], 9))
    front('ARM_Beam', orange, 0, 14, H, 28, arm, slots, 'BeamDepth')    # Y: -14..14

    # 11-19: Wrist fork, palm, hinged fingers, thumb gate, and cricket ball (preserves exact V7 ball pocket)
    disk('WRIST_Trunnion', metal, 53, 106, 12, 0, 0, W)
    for i, y in enumerate([-40, 52]):
        cheek = [
            ar(0, 0, 32, 180, 360), (32, 25), (70, 62), (70, 81), (47, 94),
            (36, 140), ar(0, 130, 37, 16, 164), (-57, 125), (-57, 66), (-32, 25),
        ]
        front(
            'WRIST_' + ('Near', 'Far')[i] + '_fork', ink, 0, y, W, 12, cheek,
            [cp(0, 0, 12, 'WristBore'), cp(56, 71, 7, 'ThumbBore'), cp(0, 130, 29), rr(-2, 46, 26, 32, 8), cp(-46, 104, 4.1)],
            'ForkDepth',
        )
    front('WRIST_Palm', titan, 0, 40, W, 80, [(-53, 66), (26, 66), (34, 76), (34, 94), (-53, 94)], [rr(-10, 80, 47, 12, 5)])
    for i, y in enumerate([-10, 32]):
        front(
            'FINGER_' + ('Index', 'Middle')[i], orange, 0, y, W, 22,
            [(-53, 97), (-37, 97), (-37, 119), ar(0, 130, 39, 180, 90), (0, 182), (-15, 182), (-41, 169), (-53, 149)],
            [cp(-46, 104, 4.1)],
        )
    disk('WRIST_Gate_pin', metal, 53, 106, 7, 0, 56, W + 71)
    front(
        'GATE_Thumb', orange, 56, 34, W + 71, 68,
        [ar(0, 0, 14, 180, 360), (14, 39), (24, 63), (24, 77), (14, 87), (-5, 87), (-18, 72), (-18, 45), (-14, 27)],
        [cp(0, 0, 7.1, 'ThumbClearBore'), rr(0, 44, 13, 46, 6)],
        'ThumbDepth',
    )
    front('BALL_Cricket', red, 0, 0, W + 130, 0, None)

    if A:
        # Side trim rails trimmed to stop cleanly below the mount spacers (Z ~ 1045 vs spacers at 1089)
        slope_deg = degrees(atan2(200.0, taper_top - 62.0))
        rail_len = 940.0
        # Center of sloped trestle leg from h=62 (x=310) to h=taper_top (x=110)
        h_mid = 62.0 + rail_len * 0.5 * cos(radians(slope_deg)) + 16.0
        x_edge = 310.0 - 200.0 * (h_mid - 62.0) / (taper_top - 62.0)
        x_rail = x_edge - 16.0
        for i in [-1, 1]:
            suff = 'L' if i < 0 else 'R'
            front('FIX_Rail_' + suff, ink, 0, TRESTLE_FRONT, BASE_TOP, 14, rot(rr(0, 0, 21, rail_len, 9), i * x_rail, h_mid, i * slope_deg))
            front('FIX_Sill_' + suff, orange, 0, TRESTLE_FRONT, BASE_TOP, 24, rr(i * 234, 29, 146, 58, 10))
            for j in [-1, 1]:
                x_p = i * 355
                y_p = BASE_YC + j * 230
                flat('FIX_Pad_' + suff + str(j), dark, 0, PAD_H, cp(x_p, y_p, 43))
                flat('FIX_Fastener_' + suff + str(j), metal, BASE_TOP, 15, hexagon(x_p, y_p, 25))
        # Compact rear encoder housing accent rings and cap
        for k, y_ring in enumerate([TRESTLE_BACK + 24, TRESTLE_BACK + 56]):
            disk('FIX_Housing_ring_' + str(k), titan if k == 0 else orange, y_ring, 8, 82, 76)
        front('FIX_Nameplate', ink, 0, TRESTLE_FRONT, BASE_TOP + 408, 6, rr(0, 0, 337, 70, 10))
        disk('FIX_Encoder_cap', titan, TRESTLE_BACK + 86, 16, 72)

        # Shoulder dial, cap, center boss, and flange/hub bolts
        disk('ARM_Dial', ink, -14, 16, 67, 25)
        disk('ARM_Cap', metal, -30, 12, 41)
        disk('ARM_Centre', dark, -42, 6, 28)
        for k in range(8):
            xb, zb = at(0, H, 53, k * 45)
            front('ARM_Bolt_' + str(k), metal, xb, -30, zb, 8, hexagon(0, 0, 7))
        for k in range(12):
            xb, zb = at(0, H, 89, k * 30)
            disk('FIX_Flange_bolt_' + str(k), metal, TRESTLE_FRONT - 34, 8, 6, 0, xb, zb)

        # Wrist trunnion cap + gate cover with central pass-through bore for GATE_Torque_tube
        disk('WRIST_Wrist_cover', ochre, -53, 7, 22, 0, 0, W)
        front('WRIST_Wrist_hex', dark, 0, -60, W, 6, hexagon(0, 0, 22 * 0.53))
        disk('WRIST_Gate_cover', ochre, -53, 7, 12, 6.2, 56, W + 71)

        for k in range(3):
            front('ARM_Stripe_' + str(k), ink, 0, -14, H + 77 + k * 7, 2, rot(rr(0, 0, 46, 3, 1), 0, 0, 12))

    # Front 2:1 spur gear stage (m = 6 mm, 18T pinion -> 36T arm gear, 22 mm steel face width)
    def teeth(n, phase):
        out = []
        R = n * 3.0
        rb = R * cos(radians(20))

        def inv(r):
            t = sqrt(max(0.0, (r / rb) ** 2 - 1.0))
            return degrees(t - atan2(t, 1.0))

        for i in range(n):
            mid = phase + i * 360.0 / n
            radii = [R - 7.5, max(rb, R - 7.4), R, R + 3.0, R + 6.0]
            for sign in [-1, 1]:
                for r in (radii if sign < 0 else radii[::-1]):
                    ang = mid + sign * (90.0 / n + inv(R) - inv(r) - 0.13)
                    out.append(at(0, 0, r, ang))
        return out

    front('ARM_Gear_36T', ochre, 0, -156, H, 22, teeth(36, 0), [cp(0, 0, 22)] + [cp(*at(0, 0, 72, k * 60), 18) for k in range(6)])
    front('PINION_Input_18T', orange, -162, -156, H, 22, teeth(18, 10), [cp(0, 0, 14)] + [cp(*at(0, 0, 32, k * 120), 7) for k in range(3)])
    disk('ARM_Output_spindle', metal, -48, 130, 22)                      # Y: -178..-48
    disk('ARM_Retainer', ink, -178, 8, 34)                              # Y: -186..-178 (flush on gear)
    disk('PINION_Spindle', metal, -55, 123, 14, 0, -162)                # Y: -178..-55
    front('PINION_Key', ink, -162, -178, H, 8, hexagon(0, 0, 18))       # Y: -186..-178 (flush on pinion)

    # Front drive motor + rigid dual-spacer bridge across BOTH trestle legs
    disk('FIX_Motor_case', ink, -55, 92, 63, 14.1, -162)                # Y: -147..-55
    for k in range(5):
        disk('FIX_Cooling_' + str(k), titan, -64 - 15 * k, 5, 68, 63, -162)
    front('FIX_Motor_mount', titan, 0, -37, H, 18, rr(-158, -80, 150, 314, 20), [cp(-162, 0, 14.1)])  # Y: -55..-37
    front('FIX_Crossmember', dark, 0, -17, H, 20, rr(-59.5, -204, 327, 57, 10))                        # Y: -37..-17 (3 mm clear of ARM_Beam!)
    front('FIX_Mount_spacer_L', titan, 0, TRESTLE_FRONT, H, TRESTLE_FRONT + 17, rr(-78, -204, 38, 54, 5))  # X: -97..-59, Y: -17..98
    front('FIX_Mount_spacer_R', titan, 0, TRESTLE_FRONT, H, TRESTLE_FRONT + 17, rr(78, -204, 38, 54, 5))   # X: +59..+97, Y: -17..98

    # Hinged paired fingers + spring-steel return spiral tuned cleanly to stop pin
    disk('FINGER_Axle', metal, 53, 119, 4, 0, -46, W + 104)
    disk('FINGER_Boss', orange, -53, 7, 7, 4, -46, W + 104)
    inner, outer = [], []
    for k in range(75):
        r_s = 6.7 + 9.1 * k / 74.0  # outer edge 16.35 mm vs stop pin inner edge 16.54 mm (0.19 mm clearance)
        inner.append(at(0, 0, r_s - 0.55, k * 9.0))
        outer.append(at(0, 0, r_s + 0.55, k * 9.0))
    front('FINGER_Return_spring', ochre, -46, -60, W + 104, 4, inner + outer[::-1])
    disk('WRIST_Spring_stop', metal, -52, 12, 2.2, 0, -27.5, W + 107)

    # Trigger micro-servo + parallel 4-bar coupler driving thumb gate
    front('WRIST_Trigger_mount', ink, 0, -52, W, 9, rr(46, 22, 40, 61, 7), [cp(56, 6, 5.1)])  # X: 26..66 (4 mm clear of Wrist_cover!)
    front('WRIST_Trigger_servo', dark, 0, -24, W, 28, rr(56, 6, 34, 40, 4), [cp(56, 6, 5.1)])  # Y: -52..-24, clears beam & palm
    disk('DRIVER_Input_axle', metal, -46, 38, 5, 0, 56, W + 6)          # Y: -84..-46 (engages servo, flush to DRIVER_Lever)
    disk('GATE_Torque_tube', ochre, -53, 31, 6, 0, 56, W + 71)          # Y: -84..-53 (passes cleanly through WRIST_Gate_cover bore)
    for tag, z_off in [('GATE', 71), ('DRIVER', 6)]:
        front(tag + '_Lever', orange, 56, -84, W + z_off, 7, rot(rr(0, 0, 38, 13, 6), 8, 8, 45), [cp(0, 0, 3), cp(16, 16, 3)])
        disk(tag + '_Pivot', metal, -91, 4, 5, 0, 56, W + z_off)
        disk(tag + '_Clevis', metal, -84, 20, 3, 0, 72, W + z_off + 16)
        disk(tag + '_Nut', ochre, -104, 3, 5, 0, 72, W + z_off + 16)
    front('ROD_Pushrod', titan, 72, -96, W + 22, 7, rr(0, 32.5, 12, 77, 5.9), [cp(0, 0, 3), cp(0, 65, 3), rr(0, 32.5, 5, 42, 2)])


def run(context):
    import adsk.core as C
    import adsk.fusion as F
    import json

    folder = Path(__file__).resolve().parent
    log = (folder / 'status.txt').open('w')

    def note(*v):
        print(*v, file=log, flush=True)

    out = next(folder / ('Build_' + str(i)) for i in range(1, 999) if not (folder / ('Build_' + str(i))).exists())
    out.mkdir()

    def build(explode, r):
        global RADIUS, L, W
        RADIUS = r
        L = r - 130
        W = H + L
        title = 'V8' if explode else 'V8B' + ('_' + str(r) if r != 780 else '')
        define(explode)

        app = C.Application.get()
        app.documents.add(C.DocumentTypes.FusionDesignDocumentType)
        des = F.Design.cast(app.activeProduct)
        if des.designIntent != F.DesignIntentTypes.HybridDesignIntentType:
            des.designIntent = F.DesignIntentTypes.HybridDesignIntentType
        root = des.rootComponent
        mats = app.materialLibraries.itemByName('Fusion Material Library').materials
        masses = []
        custom_mats = {}

        def find_material(name):
            if name in custom_mats:
                return custom_mats[name]
            if name == 'Ball equivalent 160 g':
                base = mats.itemByName('Nylon 6')
                mat = des.materials.addByCopy(base, name)
                mat.materialProperties.itemById('structural_Density').value = 0.16 / (4 * pi * 0.036 ** 3 / 3)
                custom_mats[name] = mat
                return mat
            if name == 'Rubber':
                for cand in ('Rubber, Silicone', 'Rubber', 'Rubber, Nitrile'):
                    m = mats.itemByName(cand)
                    if m:
                        custom_mats[name] = m
                        return m
                base = mats.itemByName('ABS Plastic') or mats.itemByName('Nylon 6')
                mat = des.materials.addByCopy(base, 'Elastomer pad')
                mat.materialProperties.itemById('structural_Density').value = 1200.0
                custom_mats[name] = mat
                return mat
            m = mats.itemByName(name)
            if m:
                return m
            return mats.itemByName('Aluminum 6061')

        def assign(body, comp_name):
            typ = material_for(comp_name)
            mat = find_material(typ)
            body.material = mat
            rho = body.material.materialProperties.itemById('structural_Density').value
            note('material', comp_name, body.material.name, rho)
            masses.append([body.name, body.material.name, rho, body.volume * 1000, body.volume * rho * 1.0e-6])

        val = C.ValueInput.createByString
        for k, v in params.items():
            des.userParameters.add(k, val(str(v) + ' mm'), 'mm', 'V8 bowling arm')

        def P(x, y):
            return C.Point3D.create(x / 10.0, y / 10.0, 0)

        colors = {}

        def appearance(*names):
            for typ in names:
                for lib in app.materialLibraries:
                    try:
                        src = lib.appearances.itemByName(typ)
                    except Exception:
                        continue
                    if src:
                        return src
            return None

        seed = appearance('Paint - Enamel Glossy (White)')
        black = appearance('Plastic - Matte (Black)', 'Paint - Enamel Flat (Black)', 'Plastic - Matte (Gray)') or seed
        bright = appearance('Aluminum - Satin', 'Aluminum - Satin Finish', 'Steel - Satin', 'Aluminum - Polished') or seed

        def paint(b, col):
            if col not in colors:
                src = black if col in (dark, ink) else bright if col in (metal, titan) else seed
                label = {
                    ink: 'Graphite matte', dark: 'Carbon matte', metal: 'Bright silver',
                    titan: 'Satin silver', orange: 'Signal orange', red: 'Cricket red', ochre: 'Brass accent',
                }[col]
                a = des.appearances.addByCopy(src or b.appearance, label)
                props = a.appearanceProperties
                prop = next((p for p in props if p.id in ('opaque_albedo', 'generic_diffuse', 'metal_f0', 'metal_color')), None) or next((p for p in props if C.ColorProperty.cast(p)), None)
                if prop and (src != bright or bright == seed or col not in (metal, titan)):
                    try:
                        prop.value = C.Color.create(*bytes.fromhex(col), 255)
                    except Exception:
                        pass
                for p in props:
                    if 'roughness' in p.id and C.FloatProperty.cast(p):
                        try:
                            p.value = 0.78 if col in (dark, ink) else 0.28 if col == metal else 0.44 if col == titan else 0.35
                        except Exception:
                            pass
                colors[col] = a
            b.appearance = colors[col]

        objsByN = {}
        op = F.FeatureOperations.NewBodyFeatureOperation
        for n, (name, col, T, t, outline, holes, par) in enumerate(parts, 1):
            if name[:2].isdigit():
                name = name[4:]
            name = '%02d  ' % n + name
            note(name)
            start = des.timeline.count
            M = C.Matrix3D.create()
            M.setWithCoordinateSystem(
                C.Point3D.create(*(v / 10.0 for v in T[0])),
                *(C.Vector3D.create(*a) for a in T[1:]),
            )
            occ = root.occurrences.addNewComponent(M)
            comp = occ.component
            comp.name = name
            sk = comp.sketches.add(comp.xYConstructionPlane)
            sk.name = name + ' profile'
            lines = sk.sketchCurves.sketchLines
            arcs = sk.sketchCurves.sketchArcs
            dims = []

            def draw(loop):
                if loop[0] == 'C':
                    _, x, y, rad, key = loop
                    c = sk.sketchCurves.sketchCircles.addByCenterRadius(P(x, y), rad / 10.0)
                    if key:
                        dims.append((c, P(x + rad * 1.3, y + rad * 1.3), key))
                    return
                first = prev = None
                for e in loop:
                    if e[0] == 'A':
                        _, x, y, rad, a0, b0 = e
                        p, m, q = [P(*at(x, y, rad, u)) for u in (a0, (a0 + b0) / 2.0, b0)]
                    else:
                        p = q = P(*e)
                    if first is None:
                        first = p
                    if prev and prev.distanceTo(p) > 1e-6:
                        lines.addByTwoPoints(prev, p)
                    if e[0] == 'A':
                        arcs.addByThreePoints(p, m, q)
                    prev = q
                if prev.distanceTo(first) > 1e-6:
                    lines.addByTwoPoints(prev, first)

            if outline:
                sk.isComputeDeferred = True
                for loop in [outline] + holes:
                    draw(loop)
                sk.isComputeDeferred = False
                for c, pos, key in dims:
                    d = sk.sketchDimensions.addDiameterDimension(c, pos)
                    d.parameter.expression = key
                prof = max(sk.profiles, key=lambda p: p.profileLoops.count)
                if prof.profileLoops.count != 1 + len(holes):
                    raise ValueError('Bad profile on ' + name)
                ft = comp.features.extrudeFeatures.addSimple(prof, val(par or str(t) + ' mm'), op)
            else:
                a0, c0 = P(0, -36), P(0, 36)
                arcs.addByThreePoints(a0, P(36, 0), c0)
                axis = lines.addByTwoPoints(c0, a0)
                rev = comp.features.revolveFeatures
                ri = rev.createInput(sk.profiles.item(0), axis, op)
                ri.setAngleExtent(False, val('360 deg'))
                ft = rev.add(ri)

            ft.name = name + (' extrusion' if t else ' revolution')
            sk.isVisible = False
            body = ft.bodies.item(0)
            body.name = name
            assert body.isSolid and body.volume > 0
            assign(body, name)
            paint(body, col)

            if name.endswith('FIX_Nameplate'):
                try:
                    planes = comp.constructionPlanes
                    ip = planes.createInput()
                    ip.setByOffset(comp.xYConstructionPlane, val(str(t) + ' mm'))
                    wp = planes.add(ip)
                    wp.isLightBulbOn = False
                    tx = comp.sketches.add(wp)
                    tx.name = 'Markings'
                    tx.isComputeDeferred = True
                    objs = C.ObjectCollection.create()
                    for label, x0, y0, h0, w0 in [('BOWLING ARM', 0, 10, 22, 310), ('V8   /   780 MM', 0, -16, 11, 303)]:
                        ti = tx.sketchTexts.createInput3("'" + label + "'", val(str(h0) + ' mm'))
                        ti.fontName = 'Arial'
                        ti.textStyle = F.TextStyles.TextStyleBold
                        ti.setAsMultiLine(
                            P(x0 - w0 / 2, y0 - 1.5 * h0), P(x0 + w0 / 2, y0 + 1.5 * h0),
                            C.HorizontalAlignments.CenterHorizontalAlignment,
                            C.VerticalAlignments.MiddleVerticalAlignment, 0,
                        )
                        objs.add(tx.sketchTexts.add(ti))
                    tx.isComputeDeferred = False
                    for pr in tx.profiles:
                        objs.add(pr)
                    cut = comp.features.extrudeFeatures.addSimple(objs, val('-0.8 mm'), F.FeatureOperations.CutFeatureOperation)
                    cut.name = 'Recessed lettering'
                    tx.isVisible = False
                    for f in cut.endFaces:
                        paint(f, metal)
                    note('engraved', cut.endFaces.count)
                except Exception:
                    note(traceback.format_exc())

            body = comp.bRepBodies.item(0)
            assert body.isSolid and comp.bRepBodies.count == 1
            calc = body.meshManager.createMeshCalculator()
            calc.surfaceTolerance = 0.004
            m = calc.calculate()
            (out / (title + '_%02d.json' % n)).write_text(
                json.dumps([name, col, T, body.volume * 1000, m.nodeCoordinatesAsDouble, m.nodeIndices])
            )
            objsByN[n] = occ
            try:
                occ.isGroundToParent = False
            except Exception:
                pass
            try:
                des.timeline.timelineGroups.add(start, des.timeline.count - 1).name = name
            except Exception:
                pass

        def part(key):
            return next(i for i, o in objsByN.items() if key in o.component.name)

        def group(ids, tag):
            coll = C.ObjectCollection.create()
            for i in ids:
                coll.add(objsByN[i])
            g = root.rigidGroups.add(coll, False)
            g.name = tag

        for tag in ['FIX', 'ARM', 'WRIST', 'GATE', 'PINION', 'DRIVER', 'FINGER']:
            group([i for i, o in objsByN.items() if o.component.name[4:].startswith(tag)], tag)
        objsByN[part('FIX_Base')].isGroundToParent = True

        def hinge(i, j, rad, jname):
            moving = objsByN[i]
            body = moving.component.bRepBodies.item(0)
            for e in body.edges:
                geom = C.Circle3D.cast(e.geometry)
                if geom and abs(geom.radius * 10 - rad) < 1e-4 and abs(geom.center.x) + abs(geom.center.y) < 1e-4:
                    break
            else:
                raise ValueError('No pivot edge for ' + jname)
            ref = F.JointGeometry.createByCurve(e.createForAssemblyContext(moving), F.JointKeyPointTypes.CenterKeyPoint)
            joints = root.asBuiltJoints
            ji = joints.createInput(moving, objsByN[j], ref)
            ji.setAsRevoluteJointMotion(F.JointDirections.ZAxisJointDirection)
            joint = joints.add(ji)
            joint.name = jname
            joint.isLightBulbOn = False
            note('joint', jname, joint.jointMotion.rotationAxisVector.asArray())
            return joint

        trestle_id = part('FIX_Trestle')
        beam_id = part('ARM_Beam')
        fork_id = part('WRIST_Near_fork')
        thumb_id = part('GATE_Thumb')
        pinion_id = part('PINION_Input_18T')
        fboss_id = part('FINGER_Boss')
        dlever_id = part('DRIVER_Lever')
        rod_id = part('ROD_Pushrod')

        shoulder = hinge(beam_id, trestle_id, 25, 'Shoulder drive')
        wrist = hinge(fork_id, beam_id, 12, 'Wrist adjustment')
        gate = hinge(thumb_id, fork_id, 7.1, 'Thumb release')
        motor = hinge(pinion_id, trestle_id, 14, 'Motor input')
        hinge(fboss_id, fork_id, 4, 'Finger return')
        trigger = hinge(dlever_id, fork_id, 3, 'Trigger input')
        clevis = hinge(rod_id, dlever_id, 3, 'Clevis')

        # Couple 18T pinion -> 36T arm gear (-2:1) and parallel 4-bar trigger -> gate (1:1)
        def link_motion(j1, a1, j2, a2, reverse, lname):
            try:
                ml_in = root.motionLinks.createInput(j1, j2)
                ml_in.valueOne = val(a1)
                ml_in.valueTwo = val(a2)
                ml_in.isReversed = reverse
                ml = root.motionLinks.add(ml_in)
                ml.name = lname
                note('motion_link', lname, a1, a2, reverse)
            except Exception:
                note('motion_link_skipped', lname, traceback.format_exc())

        link_motion(motor, '360 deg', shoulder, '180 deg', True, 'Gear stage 2:1')
        link_motion(trigger, '95 deg', gate, '95 deg', False, 'Trigger 4-bar coupler')
        link_motion(trigger, '95 deg', clevis, '95 deg', True, 'Pushrod parallel stay')

        def drive(joint, a):
            joint.jointMotion.rotationValue = radians(a)
            app.activeViewport.refresh()

        def angle(i):
            tr_m = objsByN[i].transform2
            return degrees(atan2(tr_m.getCell(0, 1), tr_m.getCell(2, 1)))

        def setup(joint, i, limit):
            drive(joint, 4)
            ang = angle(i)
            drive(joint, 0)
            assert abs(abs(ang) - 4) < 0.05
            end = limit if ang > 0 else -limit
            limits = joint.jointMotion.rotationLimits
            limits.minimumValue = radians(-115 if i == beam_id else -10 if i == fork_id else min(0, end))
            limits.maximumValue = radians(115 if i == beam_id else 10 if i == fork_id else max(0, end))
            limits.isMinimumValueEnabled = True
            limits.isMaximumValueEnabled = True
            note('joint limits', i, end)
            return end

        (out / (title + '_mass.json')).write_text(json.dumps(masses))
        setup(shoulder, beam_id, 115)
        setup(wrist, fork_id, 10)
        setup(gate, thumb_id, 95)

        vp = app.activeViewport

        def snap(key, tx, ty, tz, w0, h0, ang=0.43):
            cam = vp.camera
            cam.isSmoothTransition = False
            cam.cameraType = C.CameraTypes.OrthographicCameraType
            cam.target = C.Point3D.create(tx, ty, tz)
            cam.eye = C.Point3D.create(tx + 100 * ang, ty - 100, tz + 22)
            cam.upVector = C.Vector3D.create(0, 0, 1)
            cam.isFitView = False
            cam.setExtents(w0, h0)
            vp.camera = cam
            vp.refresh()
            note(key, vp.saveAsImageFile(str(out / (title + key + '.png')), int(w0 * (35 if w0 < 100 else 10)), int(h0 * (35 if w0 < 100 else 10))))

        snap('Hand', 0, 0, W / 10.0 + 8, 38, 32, 0.65)
        snap('Gear', -7, -15, 132, 52, 40, 0.48)
        snap('View', 0, 11, 105, 160, 260)
        # Rear 3/4 view showing compact bearing/encoder housing & dual trestle spacers
        cam = vp.camera
        cam.isSmoothTransition = False
        cam.cameraType = C.CameraTypes.OrthographicCameraType
        cam.target = C.Point3D.create(0, 11, 105)
        cam.eye = C.Point3D.create(-75, 115, 130)
        cam.upVector = C.Vector3D.create(0, 0, 1)
        cam.isFitView = False
        cam.setExtents(160, 260)
        vp.camera = cam
        vp.refresh()
        note('Rear', vp.saveAsImageFile(str(out / (title + 'Rear.png')), 1600, 2600))

        ex = des.exportManager
        for ext, method in [('f3d', ex.createFusionArchiveExportOptions), ('step', ex.createSTEPExportOptions)]:
            note(title, ext, ex.execute(method(str(out / (title + '.' + ext)))))
        vp.fit()
        vp.refresh()

    try:
        build(True, 780)
        note('DONE')
    except Exception:
        note(traceback.format_exc())
    finally:
        log.close()
