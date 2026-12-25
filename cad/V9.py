"""Bowling Lab V9 — Buildable Benchtop Physics-Lab Prototype (Autodesk Fusion Hybrid Design).

Architecture (all dimensions mm; Z = 0 is the lab benchtop):
- 4040 T-slot aluminum extrusion chassis (520 x 400 mm footprint) on 4 vibration-damping feet,
  braced with machined 4040 gussets, dual rear tubular outrigger struts, and M8 SHCS hardware.
- Straddle-mounted dual UCP-style pillow blocks with 6204 deep-groove ball bearings supporting
  a Ø20 mm keyed steel main shaft (shoulder pivot at X = 0, Y = 0, Z = 550 mm).
- Low-CG NEMA 34 finned stepper/BLDC motor (X = -175, Z = 290) driving a straddle-mounted
  20T -> 60T (3:1) HTD-5M synchronous timing belt + flanged idler tensioner + rear optical encoder.
- CNC-machined tapered I-beam throwing arm (L = 320 mm, effective ball radius 410 mm) with dual-sided
  stepped weight-relief pockets, Warren truss ribs, pinch-clamp hub, and chamfered edges.
- Shoulder-root wrist-flick servo driving a protected 16T -> 32T miniature timing belt up the arm
  to the bearing-supported wrist clevis (physically actuating the -10 deg to +10 deg wrist flick).
- Contoured TPU-lined dual fingers and thumb release gate holding a Ø72 mm stitched cricket ball,
  actuated by a detailed MG996R-style servo + billet turnbuckle pushrod linkage + torsion spring.
- Rear anodized controller/driver enclosure with heatsink ribs and front-right E-stop console pod.
"""
from math import sin, cos, radians, sqrt, pi, atan2, degrees, acos
from pathlib import Path
import json
import traceback


# 2D sketch primitives (mm)
def ar(x, y, r, a, b):
    return ('A', x, y, r, a, b)


def cp(x, y, r, param=''):
    return ('C', x, y, r, param)


def at(x, y, r, a):
    return (x + r * cos(radians(a)), y + r * sin(radians(a)))


def rr(x, y, w, h, r):
    r = min(r, w * 0.49, h * 0.49)
    return [
        ar(x + i * (w * 0.5 - r), y + j * (h * 0.5 - r), r, k * 90, k * 90 + 90)
        for k, (i, j) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)])
    ]


def hexagon(x, y, r):
    return [at(x, y, r, k * 60 + 30) for k in range(6)]


def rot2(loop, x, y, a):
    c, s = cos(radians(a)), sin(radians(a))

    def f(u, v):
        return x + u * c - v * s, y + u * s + v * c

    return [ar(*f(p[1], p[2]), p[3], p[4] + a, p[5] + a) if p[0] == 'A' else f(*p) for p in loop]


def profile_4040():
    """Authentic 40x40 mm T-slot aluminum extrusion perimeter (8.2 mm slot, 2 mm corner chamfers)."""
    # One quadrant (+X side) going CCW from bottom-right corner chamfer, then rotated 4x
    side = [
        (18.0, -20.0), (20.0, -18.0),
        (20.0, -4.1), (15.5, -4.1), (15.5, -8.2), (10.5, -8.2),
        (10.5, 8.2), (15.5, 8.2), (15.5, 4.1), (20.0, 4.1),
        (20.0, 18.0),
    ]
    pts = []
    for k in range(4):
        c, s = [1, 0, -1, 0][k], [0, 1, 0, -1][k]
        for x, y in side:
            p = (x * c - y * s, x * s + y * c)
            if not pts or abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) > 1e-6:
                pts.append(p)
    return pts


def belt_loop(x1, y1, r1, x2, y2, r2):
    """Exact tangent-arc closed belt boundary around two circles (r2 >= r1 or vice versa)."""
    dx, dy = x2 - x1, y2 - y1
    d = sqrt(dx * dx + dy * dy)
    base = atan2(dy, dx)
    # Angle from center-line to outer tangent normal
    gamma = acos(max(-1.0, min(1.0, (r1 - r2) / d)))
    a1_start = degrees(base + gamma)
    a1_end = degrees(base + 2 * pi - gamma)
    a2_start = degrees(base - gamma)
    a2_end = degrees(base + gamma)
    return [ar(x1, y1, r1, a1_start, a1_end), ar(x2, y2, r2, a2_start, a2_end)]


def pulley_teeth(n, pitch=5.0, tooth_depth=1.8):
    """Clean HTD-style toothed pulley outer contour (smooth rounded valleys/tips)."""
    R_p = n * pitch / (2.0 * pi)
    R_out = R_p - 0.55
    R_root = R_out - tooth_depth
    pts = []
    step = 360.0 / n
    for i in range(n):
        mid = i * step
        for da, r in [(-0.34, R_root), (-0.22, R_out), (0.22, R_out), (0.34, R_root)]:
            pts.append(at(0.0, 0.0, r, mid + da * step))
    return pts, R_p, R_out


# Key chassis & mechanism constants (mm)
FOOT_H = 14.0
RAIL_Z0 = FOOT_H          # 14 mm
RAIL_Z1 = FOOT_H + 40.0   # 54 mm (top of 4040 base frame)
DECK_Z0 = 480.0
DECK_Z1 = 492.0           # Top of machined bearing deck
H = 550.0                 # Shoulder shaft axis height (Z = 550 mm)
L_ARM = 320.0             # Shoulder-to-wrist center distance
W = H + L_ARM             # Wrist pivot Z at 0 deg (870 mm)
L_BALL = 90.0             # Wrist-to-ball center distance (effective radius 410 mm)
BALL_Z = W + L_BALL       # 960 mm
MAST_Y0 = 54.0            # Front face of twin 4040 mast towers
MAST_Y1 = 94.0            # Rear face of twin 4040 mast towers
MAST_YC = 74.0            # Mast Y center
BELT_Y0 = 104.0           # Main HTD-5M belt plane (straddled between pillow blocks!)
BELT_Y1 = 124.0
BELT_YC = 114.0
MOT_X = -175.0            # NEMA 34 motor axis X (low CG, clear of left rear strut)
MOT_Z = 290.0             # NEMA 34 motor axis Z


# Palette (hex RGB)
C_ALU = 'D0D7DE'          # Clear anodized satin 6061 aluminum (extrusions, pillow blocks)
C_BILLET = 'B8C2CC'       # Machined bright aluminum (deck, pulleys, hubs)
C_BLK = '222830'          # Bead-blasted black anodized aluminum (forks, motor, brackets, controller)
C_CHAR = '171B20'         # Matte charcoal rubber / TPU / belts / feet
C_ORG = 'F05A1A'          # Signal orange anodized / printed hero parts (I-beam arm, fingers, thumb)
C_STL = 'E2E7EC'          # Polished stainless steel (shafts, fasteners, rods, bearing races)
C_BRZ = 'D4A045'          # Brass / bronze accents (bearing shields, inserts, bushings)
C_RED = 'B21D2E'          # Cricket ball crimson / E-stop red
C_CRM = 'F3E9D2'          # Cricket ball stitched seam cream
C_YEL = 'F2B705'          # E-stop safety yellow collar
C_LED = '2BD97C'          # Status LED green


def run(context):
    import adsk.core as C
    import adsk.fusion as F

    folder = Path(__file__).resolve().parent
    log = (folder / 'status.txt').open('w')

    def note(*v):
        print(*v, file=log, flush=True)

    out = next(folder / ('Build_' + str(i)) for i in range(1, 999) if not (folder / ('Build_' + str(i))).exists())
    out.mkdir()

    try:
        app = C.Application.get()
        app.documents.add(C.DocumentTypes.FusionDesignDocumentType)
        des = F.Design.cast(app.activeProduct)
        if des.designIntent != F.DesignIntentTypes.HybridDesignIntentType:
            des.designIntent = F.DesignIntentTypes.HybridDesignIntentType
        root = des.rootComponent
        mats = app.materialLibraries.itemByName('Fusion Material Library').materials

        val = C.ValueInput.createByString

        def P(x, y):
            return C.Point3D.create(x / 10.0, y / 10.0, 0.0)

        # Register primary user parameters
        for pname, pval in [
            ('ShoulderHeight', H),
            ('ArmLength', L_ARM),
            ('WristToBall', L_BALL),
            ('MainShaftDia', 20.0),
            ('WristShaftDia', 12.0),
            ('ThumbPinDia', 8.0),
            ('ArmThickness', 26.0),
            ('DeckThickness', DECK_Z1 - DECK_Z0),
        ]:
            des.userParameters.add(pname, val(f'{pval} mm'), 'mm', 'Bowling Lab V9 prototype')

        # Material cache
        custom_mats = {}

        def get_mat(kind):
            if kind in custom_mats:
                return custom_mats[kind]
            if kind == 'Ball':
                base = mats.itemByName('Nylon 6')
                m = des.materials.addByCopy(base, 'Cricket Ball 160 g')
                m.materialProperties.itemById('structural_Density').value = 0.16 / (4.0 * pi * 0.036 ** 3 / 3.0)
                custom_mats[kind] = m
                return m
            if kind == 'Rubber':
                for cand in ('Rubber, Silicone', 'Rubber', 'ABS Plastic'):
                    m = mats.itemByName(cand)
                    if m:
                        custom_mats[kind] = m
                        return m
            m = mats.itemByName(kind)
            return m or mats.itemByName('Aluminum 6061')

        # Appearance cache
        def find_app(*names):
            for nm in names:
                for lib in app.materialLibraries:
                    try:
                        a = lib.appearances.itemByName(nm)
                        if a:
                            return a
                    except Exception:
                        pass
            return None

        app_metal = find_app('Aluminum - Satin', 'Aluminum - Polished', 'Steel - Satin')
        app_steel = find_app('Steel - Polished', 'Steel - Satin', 'Aluminum - Polished') or app_metal
        app_paint = find_app('Paint - Enamel Glossy (White)', 'Plastic - Glossy (White)')
        app_matte = find_app('Plastic - Matte (Black)', 'Rubber - Soft', 'Paint - Enamel Flat (Black)') or app_paint
        app_cache = {}

        def paint(target, col):
            if col not in app_cache:
                is_mat = col in (C_BLK, C_CHAR)
                is_mtl = col in (C_ALU, C_BILLET, C_STL)
                src = app_matte if is_mat else (app_steel if col == C_STL else app_metal if is_mtl else app_paint)
                label = f'V9_{col}'
                a = des.appearances.addByCopy(src or target.appearance, label)
                props = a.appearanceProperties
                prop = next((p for p in props if p.id in ('opaque_albedo', 'generic_diffuse', 'metal_f0', 'metal_color')), None)
                if not prop:
                    prop = next((p for p in props if C.ColorProperty.cast(p)), None)
                if prop:
                    try:
                        prop.value = C.Color.create(*bytes.fromhex(col), 255)
                    except Exception:
                        pass
                for p in props:
                    if 'roughness' in p.id and C.FloatProperty.cast(p):
                        try:
                            p.value = 0.72 if col == C_CHAR else 0.52 if col == C_BLK else 0.22 if col == C_STL else 0.34 if is_mtl else 0.28
                        except Exception:
                            pass
                app_cache[col] = a
            target.appearance = app_cache[col]

        # Frame transform constructors (origin in mm, orthogonal basis)
        def frame_xy(x, y, z):
            # Sketch XY -> World XY, Extrude +t -> World +Z
            return ((x, y, z), (1, 0, 0), (0, 1, 0), (0, 0, 1))

        def frame_xz(x, y, z, a_deg=0.0):
            # Sketch X -> +X (rot about Y), Sketch Y -> +Z, Extrude +t -> World -Y (toward viewer)
            c, s = cos(radians(a_deg)), sin(radians(a_deg))
            return ((x, y, z), (c, 0, s), (-s, 0, c), (0, -1, 0))

        def frame_xz_back(x, y, z):
            # Sketch X -> +X, Sketch Y -> -Z? Better: Sketch X -> -X, Sketch Y -> +Z, Extrude +t -> World +Y
            return ((x, y, z), (-1, 0, 0), (0, 0, 1), (0, 1, 0))

        def frame_yz(x, y, z):
            # Sketch X -> +Y, Sketch Y -> +Z, Extrude +t -> World +X
            return ((x, y, z), (0, 1, 0), (0, 0, 1), (1, 0, 0))

        def draw_loop(sk, loop):
            lines = sk.sketchCurves.sketchLines
            arcs = sk.sketchCurves.sketchArcs
            if loop[0] == 'C':
                _, x, y, r, _ = loop
                sk.sketchCurves.sketchCircles.addByCenterRadius(P(x, y), r / 10.0)
                return
            first = prev = None
            for e in loop:
                if e[0] == 'A':
                    _, x, y, r, a0, b0 = e
                    p, m, q = [P(*at(x, y, r, u)) for u in (a0, (a0 + b0) / 2.0, b0)]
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

        # Component registry (for RigidGroups, joints, mass logging)
        comps = {}      # name -> occ
        group_map = {}  # tag -> [occ]
        masses = []
        seq = [0]

        def new_comp(group_tag, base_name, T):
            seq[0] += 1
            cname = f'{seq[0]:02d}  {group_tag}_{base_name}'
            ux, uy, uz = T[1], T[2], T[3]
            cx = ux[1] * uy[2] - ux[2] * uy[1]
            cy = ux[2] * uy[0] - ux[0] * uy[2]
            cz = ux[0] * uy[1] - ux[1] * uy[0]
            det = cx * uz[0] + cy * uz[1] + cz * uz[2]
            assert det > 0.99, f'Left-handed transform on {cname}: det={det}'
            M = C.Matrix3D.create()
            M.setWithCoordinateSystem(
                C.Point3D.create(*(v / 10.0 for v in T[0])),
                *(C.Vector3D.create(*a) for a in T[1:]),
            )
            occ = root.occurrences.addNewComponent(M)
            occ.component.name = cname
            try:
                occ.isGroundToParent = False
            except Exception:
                pass
            comps[f'{group_tag}_{base_name}'] = occ
            group_map.setdefault(group_tag, []).append(occ)
            return occ

        def finish_body(comp, mat_kind, col, chamfer_mm=0.0, fillet_mm=0.0):
            body = comp.bRepBodies.item(0)
            body.name = comp.name
            if chamfer_mm > 0.0:
                try:
                    ec = C.ObjectCollection.create()
                    for e in body.edges:
                        cg = C.Circle3D.cast(e.geometry)
                        if cg and cg.radius * 10.0 < 14.0:
                            continue  # keep precision pin/bearing/joint bores unchamfered
                        if e.length > chamfer_mm * 0.25:
                            ec.add(e)
                    if ec.count > 0:
                        ci = comp.features.chamferFeatures.createInput2()
                        ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(ec, val(f'{chamfer_mm} mm'), False)
                        comp.features.chamferFeatures.add(ci)
                except Exception:
                    pass
            if fillet_mm > 0.0:
                try:
                    ec = C.ObjectCollection.create()
                    for e in body.edges:
                        if e.length > fillet_mm * 0.25:
                            ec.add(e)
                    if ec.count > 0:
                        fi = comp.features.filletFeatures.createInput()
                        fi.addConstantRadiusEdgeSet(ec, val(f'{fillet_mm} mm'), False)
                        comp.features.filletFeatures.add(fi)
                except Exception:
                    pass
            body = comp.bRepBodies.item(0)
            body.material = get_mat(mat_kind)
            paint(body, col)
            rho = body.material.materialProperties.itemById('structural_Density').value
            masses.append([comp.name, body.material.name, rho, body.volume * 1000.0, body.physicalProperties.mass])
            return body

        def extrude_part(group_tag, base_name, T, t, outline, holes=(), mat='Aluminum 6061', col=C_ALU, chamfer=0.0, fillet=0.0, cuts=()):
            """Create a component by extruding outline-holes by +t along local Z, with optional offset pocket cuts."""
            occ = new_comp(group_tag, base_name, T)
            comp = occ.component
            sk = comp.sketches.add(comp.xYConstructionPlane)
            sk.isComputeDeferred = True
            for lp in [outline] + list(holes):
                draw_loop(sk, lp)
            sk.isComputeDeferred = False
            prof = max(sk.profiles, key=lambda p: p.profileLoops.count)
            if prof.profileLoops.count != 1 + len(holes):
                raise ValueError(f'Bad profile on {group_tag}_{base_name}: got {prof.profileLoops.count}, expected {1 + len(holes)}')
            comp.features.extrudeFeatures.addSimple(prof, val(f'{t} mm'), F.FeatureOperations.NewBodyFeatureOperation)
            sk.isVisible = False

            # Optional secondary 3D cuts: list of (z_plane_mm, depth_mm_signed, [loops])
            for z_pl, depth, c_loops in cuts:
                if abs(z_pl) < 1e-6:
                    pl = comp.xYConstructionPlane
                else:
                    pi_in = comp.constructionPlanes.createInput()
                    pi_in.setByOffset(comp.xYConstructionPlane, val(f'{z_pl} mm'))
                    pl = comp.constructionPlanes.add(pi_in)
                    pl.isLightBulbOn = False
                csk = comp.sketches.add(pl)
                csk.isComputeDeferred = True
                for clp in c_loops:
                    draw_loop(csk, clp)
                csk.isComputeDeferred = False
                profs = C.ObjectCollection.create()
                for pr in csk.profiles:
                    profs.add(pr)
                if profs.count > 0:
                    comp.features.extrudeFeatures.addSimple(profs, val(f'{depth} mm'), F.FeatureOperations.CutFeatureOperation)
                csk.isVisible = False

            finish_body(comp, mat, col, chamfer_mm=chamfer, fillet_mm=fillet)
            return occ

        def add_shcs(group_tag, base_name, T, size='M8', shank_len=0.0, washer=True):
            """Authentic Socket-Head Cap Screw (cylindrical head + recessed hex Allen socket + washer)."""
            dims = {
                'M8': (6.5, 8.0, 3.4, 4.2, 8.0, 1.6),
                'M6': (5.0, 6.0, 2.8, 3.2, 6.2, 1.4),
                'M4': (3.5, 4.0, 1.8, 2.2, 4.5, 0.9),
                'M3': (2.75, 3.0, 1.45, 1.7, 3.5, 0.7),
            }
            r_hd, h_hd, r_hex, d_hex, r_w, t_w = dims[size]
            occ = new_comp(group_tag, base_name, T)
            comp = occ.component
            z_cur = 0.0
            if washer:
                skw = comp.sketches.add(comp.xYConstructionPlane)
                draw_loop(skw, cp(0, 0, r_w))
                comp.features.extrudeFeatures.addSimple(skw.profiles.item(0), val(f'{t_w} mm'), F.FeatureOperations.NewBodyFeatureOperation)
                skw.isVisible = False
                z_cur = t_w
            # Head cylinder joined cleanly onto washer
            if z_cur > 0:
                pi_in = comp.constructionPlanes.createInput()
                pi_in.setByOffset(comp.xYConstructionPlane, val(f'{z_cur} mm'))
                pl_hd = comp.constructionPlanes.add(pi_in)
                pl_hd.isLightBulbOn = False
            else:
                pl_hd = comp.xYConstructionPlane
            skh = comp.sketches.add(pl_hd)
            draw_loop(skh, cp(0, 0, r_hd))
            op = F.FeatureOperations.JoinFeatureOperation if z_cur > 0 else F.FeatureOperations.NewBodyFeatureOperation
            comp.features.extrudeFeatures.addSimple(skh.profiles.item(0), val(f'{h_hd} mm'), op)
            skh.isVisible = False
            # Recessed hex Allen socket cut from top of head
            pi_top = comp.constructionPlanes.createInput()
            pi_top.setByOffset(comp.xYConstructionPlane, val(f'{z_cur + h_hd} mm'))
            pl_top = comp.constructionPlanes.add(pi_top)
            pl_top.isLightBulbOn = False
            skx = comp.sketches.add(pl_top)
            draw_loop(skx, hexagon(0, 0, r_hex))
            comp.features.extrudeFeatures.addSimple(skx.profiles.item(0), val(f'{-d_hex} mm'), F.FeatureOperations.CutFeatureOperation)
            skx.isVisible = False
            finish_body(comp, 'Steel', C_STL, chamfer_mm=0.35 if size in ('M8', 'M6') else 0.0)
            return occ

        def add_ball_bearing(group_tag, base_name, T, r_in, r_out, width):
            """Detailed deep-groove ball bearing (outer race + inner race + visible bronze shield recess)."""
            r_mid_in = r_in + (r_out - r_in) * 0.28
            r_mid_out = r_out - (r_out - r_in) * 0.28
            # Outer + inner races as steel, with recessed shield step
            extrude_part(
                group_tag, base_name + '_Outer', T, width,
                cp(0, 0, r_out), [cp(0, 0, r_mid_out)],
                mat='Steel', col=C_STL, chamfer=0.5,
            )
            extrude_part(
                group_tag, base_name + '_Inner', T, width,
                cp(0, 0, r_mid_in), [cp(0, 0, r_in)],
                mat='Steel', col=C_STL, chamfer=0.4,
            )
            # Recessed dark/bronze seal ring between races (inset 1.2 mm from each face!)
            orig = T[0]
            uz = T[3]
            T_seal = ((orig[0] + uz[0] * 1.2, orig[1] + uz[1] * 1.2, orig[2] + uz[2] * 1.2), T[1], T[2], T[3])
            extrude_part(
                group_tag, base_name + '_Seal', T_seal, width - 2.4,
                cp(0, 0, r_mid_out), [cp(0, 0, r_mid_in)],
                mat='Rubber', col=C_BLK,
            )

        # =====================================================================
        # 1. 4040 T-SLOT ALUMINUM BENCHTOP CHASSIS & FRAME (FIX)
        # =====================================================================
        p40 = profile_4040()
        hole40 = [cp(0, 0, 5.0)]

        # 4 vibration-damping stepped rubber feet (Z: 0..14)
        for sx, sy, tag in [(-220, -80, 'FL'), (220, -80, 'FR'), (-220, 240, 'RL'), (220, 240, 'RR')]:
            extrude_part('FIX', f'Foot_{tag}', frame_xy(sx, sy, 0.0), FOOT_H, cp(0, 0, 21.0), (), mat='Rubber', col=C_CHAR, chamfer=1.5)

        # 2 Longitudinal 4040 base rails (X: -260..+260, Z: 14..54)
        extrude_part('FIX', 'BaseRail_Front', frame_yz(-260.0, -80.0, 34.0), 520.0, p40, hole40, mat='Aluminum 6061', col=C_ALU)
        extrude_part('FIX', 'BaseRail_Rear', frame_yz(-260.0, 240.0, 34.0), 520.0, p40, hole40, mat='Aluminum 6061', col=C_ALU)

        # 4 Transverse 4040 base cross-rails (Y: -60..+220, Z: 14..54) + 2 Lateral Mast Tie Stubs at Y = MAST_YC
        for cx, tag in [(-220.0, 'OuterL'), (-110.0, 'MastL'), (110.0, 'MastR'), (220.0, 'OuterR')]:
            extrude_part('FIX', f'BaseCross_{tag}', frame_xz_back(cx, -60.0, 34.0), 280.0, p40, hole40, mat='Aluminum 6061', col=C_ALU)
        extrude_part('FIX', 'BaseTie_L', frame_yz(-200.0, MAST_YC, 34.0), 70.0, p40, hole40, mat='Aluminum 6061', col=C_ALU)
        extrude_part('FIX', 'BaseTie_R', frame_yz(130.0, MAST_YC, 34.0), 70.0, p40, hole40, mat='Aluminum 6061', col=C_ALU)

        # End caps on the 4 open ends of longitudinal base rails (clean finished look!)
        for sx, tagx in [(-260.0, 'L'), (260.0, 'R')]:
            for sy, tagy in [(-80.0, 'F'), (240.0, 'R')]:
                x0 = sx - 4.0 if sx < 0 else sx
                extrude_part('FIX', f'EndCap_{tagx}{tagy}', frame_yz(x0, sy, 34.0), 4.0, rr(0, 0, 40, 40, 3), (), mat='Nylon 6', col=C_BLK, chamfer=0.8)

        # Twin Vertical 4040 Mast Towers (X = ±110, Y: 54..94, Z: 54..480)
        for sx, tag in [(-110.0, 'L'), (110.0, 'R')]:
            extrude_part('FIX', f'Mast_{tag}', frame_xy(sx, MAST_YC, RAIL_Z1), DECK_Z0 - RAIL_Z1, p40, hole40, mat='Aluminum 6061', col=C_ALU)

        # Mid & Upper 4040 Mast Crossbars (X: -90..+90, Y: 54..94)
        extrude_part('FIX', 'MastCross_Mid', frame_yz(-90.0, MAST_YC, 250.0), 180.0, p40, hole40, mat='Aluminum 6061', col=C_ALU)
        extrude_part('FIX', 'MastCross_Top', frame_yz(-90.0, MAST_YC, 460.0), 180.0, p40, hole40, mat='Aluminum 6061', col=C_ALU)

        # 4 Heavy-duty machined 4040 triangular base gusset brackets (rib ends at 32 mm so M8 bolt sits cleanly on flat 34..54 shelf!)
        gusset_front = [(0, 0), (54, 0), (54, 10), (34, 10), (10, 34), (10, 54), (0, 54)]
        gusset_rear = [(0, 0), (54, 0), (54, 10), (34, 10), (10, 34), (10, 54), (0, 54)]
        for sx, tag in [(-110.0, 'L'), (110.0, 'R')]:
            # Front gusset sitting on Mast base rail (Y: 0..54, Z: 54..108, X: sx-18..sx+18, right-handed!)
            extrude_part(
                'FIX', f'GussetFront_{tag}',
                ((sx + 18.0, MAST_Y0, RAIL_Z1), (0, -1, 0), (0, 0, 1), (-1, 0, 0)),
                36.0, gusset_front, (), mat='Aluminum 6061', col=C_BLK, chamfer=0.8,
            )
            add_shcs('FIX', f'Bolt_GFB_{tag}', frame_xy(sx, MAST_Y0 - 44.0, RAIL_Z1 + 10.0), 'M8')
            add_shcs('FIX', f'Bolt_GFV_{tag}', frame_xz(sx, MAST_Y0 - 10.0, RAIL_Z1 + 44.0), 'M8')

            # Rear gusset sitting on Mast base rail (Y: 94..148, Z: 54..108)
            extrude_part(
                'FIX', f'GussetRear_{tag}',
                frame_yz(sx - 18.0, MAST_Y1, RAIL_Z1),
                36.0, gusset_rear, (), mat='Aluminum 6061', col=C_BLK, chamfer=0.8,
            )
            add_shcs('FIX', f'Bolt_GRB_{tag}', frame_xy(sx, MAST_Y1 + 44.0, RAIL_Z1 + 10.0), 'M8')

            # Sideways X-gusset bracing mast towers outward onto BaseTie (Z: 54..108, right-handed!)
            out_dir = -1.0 if sx < 0 else 1.0
            y_g0 = MAST_YC - 16.0 if out_dir < 0 else MAST_YC + 16.0
            uz_g = (0, 1, 0) if out_dir < 0 else (0, -1, 0)
            extrude_part(
                'FIX', f'GussetSide_{tag}',
                ((sx + out_dir * 20.0, y_g0, RAIL_Z1), (out_dir, 0, 0), (0, 0, 1), uz_g),
                32.0, gusset_front, (), mat='Aluminum 6061', col=C_BLK, chamfer=0.8,
            )

        # Machined Aluminum Bearing Deck Plate atop the twin towers (X: -135..+135, Y: 54..168, Z: 480..492)
        # Wide asymmetric belt slot (X: -112..+56, Y: 97..131) gives full clearance for the angled 20T->60T belt!
        deck_outline = rr(0.0, 111.0, 270.0, 114.0, 8.0)
        deck_holes = [rr(-28.0, 114.0, 168.0, 34.0, 8.0)]
        extrude_part('FIX', 'BearingDeck', frame_xy(0.0, 0.0, DECK_Z0), DECK_Z1 - DECK_Z0, deck_outline, deck_holes, mat='Aluminum 6061', col=C_BILLET, chamfer=1.2)
        for sx in (-110.0, 110.0):
            for sy in (64.0, 84.0):
                add_shcs('FIX', f'Bolt_Deck_{int(sx)}_{int(sy)}', frame_xy(sx, sy, DECK_Z1), 'M8')

        # Twin Rear Diagonal Tubular Outrigger Struts (X = ±110, Y >= 146 — completely clear of belt plane Y <= 124!)
        y_lo, z_lo = 230.0, 74.0
        y_hi, z_hi = 158.0, 464.0
        dy_st, dz_st = y_hi - y_lo, z_hi - z_lo
        len_st = sqrt(dy_st ** 2 + dz_st ** 2)
        u_st = (0.0, dy_st / len_st, dz_st / len_st)
        v_st = (0.0, dz_st / len_st, -dy_st / len_st)
        for sx, tag in [(-110.0, 'L'), (110.0, 'R')]:
            # Lower anchor block on rear rail (Z: 54..82)
            extrude_part('FIX', f'StrutFoot_{tag}', frame_yz(sx - 16.0, 212.0, RAIL_Z1), 32.0, rr(18, 14, 36, 28, 4), [cp(18, 20, 4.1)], mat='Aluminum 6061', col=C_BLK, chamfer=1.0)
            # Upper gusseted anchor clevis directly under rear bearing deck (Y: 144..168, Z: 450..480)
            extrude_part('FIX', f'StrutTop_{tag}', frame_yz(sx - 16.0, 144.0, DECK_Z0 - 30.0), 32.0, rr(14, 15, 26, 30, 4), [cp(14, 14, 4.1)], mat='Aluminum 6061', col=C_BLK, chamfer=1.0)
            # Tubular anodized strut (OD 22 mm, ID 14 mm; stops cleanly 20 mm below upper pin -> clears StrutTop Z>=450!)
            p_start = (sx, y_lo + u_st[1] * 14.0, z_lo + u_st[2] * 14.0)
            tube_len = len_st - 34.0
            T_st = (p_start, (1.0, 0.0, 0.0), v_st, u_st)
            extrude_part('FIX', f'Outrigger_{tag}', T_st, tube_len, cp(0, 0, 11.0), [cp(0, 0, 7.0)], mat='Aluminum 6061', col=C_ALU, chamfer=0.8)
            # End hex locknuts/collars, steel threaded turnbuckle studs bridging flush to clevis blocks, & clevis pins
            for end_off, etag in [(0.0, 'Lo'), (tube_len, 'Hi')]:
                p_c = (p_start[0], p_start[1] + u_st[1] * end_off, p_start[2] + u_st[2] * end_off)
                T_c = (p_c, (1.0, 0.0, 0.0), v_st, u_st)
                extrude_part('FIX', f'StrutCollar_{tag}_{etag}', T_c, 12.0 if etag == 'Lo' else -12.0, hexagon(0, 0, 13.0), [cp(0, 0, 11.05)], mat='Steel', col=C_STL)
            # Bottom threaded stud: flush from StrutFoot top into tube start, boolean-trimmed for exact mitered flush seat!
            s_bot = (RAIL_Z1 + 28.0 - z_lo) / u_st[2] - 1.5
            p_sb = (sx, y_lo + u_st[1] * s_bot, z_lo + u_st[2] * s_bot)
            stud_lo = extrude_part('FIX', f'StrutStudLo_{tag}', (p_sb, (1.0, 0.0, 0.0), v_st, u_st), 14.0 - s_bot, cp(0, 0, 5.5), (), mat='Steel', col=C_STL)
            # Top threaded stud: flush from tube top into StrutTop bottom, boolean-trimmed for exact mitered flush seat!
            s_t0 = 14.0 + tube_len
            s_top = (DECK_Z0 - 30.0 - z_lo) / u_st[2] + 1.5
            p_st = (sx, y_lo + u_st[1] * s_t0, z_lo + u_st[2] * s_t0)
            stud_hi = extrude_part('FIX', f'StrutStudHi_{tag}', (p_st, (1.0, 0.0, 0.0), v_st, u_st), s_top - s_t0, cp(0, 0, 5.5), (), mat='Steel', col=C_STL)
            for s_occ, b_key in [(stud_lo, f'FIX_StrutFoot_{tag}'), (stud_hi, f'FIX_StrutTop_{tag}')]:
                tools = C.ObjectCollection.create()
                tools.add(comps[b_key].bRepBodies.item(0))
                ci = root.features.combineFeatures.createInput(s_occ.bRepBodies.item(0), tools)
                ci.operation = F.FeatureOperations.CutFeatureOperation
                ci.isKeepToolBodies = True
                root.features.combineFeatures.add(ci)
            extrude_part('FIX', f'StrutPinLo_{tag}', frame_yz(sx - 20.0, y_lo, z_lo), 40.0, cp(0, 0, 4.0), (), mat='Steel', col=C_STL)
            extrude_part('FIX', f'StrutPinHi_{tag}', frame_yz(sx - 20.0, y_hi, z_hi), 40.0, cp(0, 0, 4.0), (), mat='Steel', col=C_STL)

        # =====================================================================
        # 2. ELECTRONICS DECK, DRIVER ENCLOSURE, E-STOP POD & NAMEPLATE (FIX)
        # =====================================================================
        # Rear anodized electronics deck (X: -88..+88, Y: 140..210, Z: 54..60 — cleanly inside GussetRear & StrutFoot!)
        extrude_part('FIX', 'ElecDeck', frame_xy(0.0, 175.0, RAIL_Z1), 6.0, rr(0, 0, 176, 70, 5), (), mat='Aluminum 6061', col=C_BLK, chamfer=0.8)
        # Stepper/BLDC Driver Enclosure with ribbed top heatsink + mounting ears (X: -66..+66, Y: 144..206, Z: 60..114)
        extrude_part('FIX', 'DriverBox', frame_xy(0.0, 175.0, 60.0), 54.0, rr(0, 0, 132, 62, 6), (), mat='Aluminum 6061', col=C_BLK, chamfer=1.2)
        for k in range(7):
            extrude_part('FIX', f'DriverFin_{k}', frame_xy(-48.0 + k * 16.0, 175.0, 114.0), 8.0, rr(0, 0, 5.5, 56, 1.5), (), mat='Aluminum 6061', col=C_BILLET)
        for sx in (-75.0, 75.0):
            extrude_part('FIX', f'DriverTab_{int(sx)}', frame_xy(sx, 175.0, 60.0), 6.0, rr(0, 0, 18, 50, 3), (), mat='Aluminum 6061', col=C_BLK)
            for sy in (160.0, 190.0):
                add_shcs('FIX', f'Bolt_Drv_{int(sx)}_{int(sy)}', frame_xy(sx, sy, 66.0), 'M4')
        # Status LED indicator bezel on front face of DriverBox
        extrude_part('FIX', 'StatusLED', frame_xz(-44.0, 144.0, 96.0), 3.0, cp(0, 0, 4.5), (), mat='Nylon 6', col=C_LED)

        # Front-Right Emergency Stop Console Pod (X: 155..225, Y: -96..-34, Z: 54..102 — 250+ mm below arm swing!)
        extrude_part('FIX', 'EStopBox', frame_xy(190.0, -65.0, RAIL_Z1), 44.0, rr(0, 0, 68, 62, 6), (), mat='Aluminum 6061', col=C_BLK, chamfer=2.0)
        extrude_part('FIX', 'EStopCollar', frame_xy(190.0, -65.0, RAIL_Z1 + 44.0), 5.0, cp(0, 0, 22.0), (), mat='Nylon 6', col=C_YEL, chamfer=1.0)
        extrude_part('FIX', 'EStopStem', frame_xy(190.0, -65.0, RAIL_Z1 + 49.0), 10.0, cp(0, 0, 8.0), (), mat='Steel', col=C_STL)
        extrude_part('FIX', 'EStopButton', frame_xy(190.0, -65.0, RAIL_Z1 + 59.0), 14.0, cp(0, 0, 19.0), (), mat='Nylon 6', col=C_RED, fillet=4.0)
        for dx_e in (-24.0, 24.0):
            for dy_e in (-21.0, 21.0):
                add_shcs('FIX', f'Bolt_ES_{int(dx_e)}_{int(dy_e)}', frame_xy(190.0 + dx_e, -65.0 + dy_e, RAIL_Z1 + 44.0), 'M3', washer=False)

        # Brushed/Dark Anodized Front Nameplate mounted cleanly on Front Base Rail (X: -120..+120, Y: -105..-100, Z: 16..52)
        np_occ = extrude_part('FIX', 'Nameplate', frame_xz(0.0, -100.0, 34.0), 5.0, rr(0, 0, 240, 34, 4), (), mat='Aluminum 6061', col=C_BLK, chamfer=0.8)
        for sx in (-108.0, 108.0):
            add_shcs('FIX', f'Bolt_NP_{int(sx)}', frame_xz(sx, -105.0, 34.0), 'M4', washer=False)
        try:
            comp_np = np_occ.component
            pi_np = comp_np.constructionPlanes.createInput()
            pi_np.setByOffset(comp_np.xYConstructionPlane, val('5 mm'))
            wp_np = comp_np.constructionPlanes.add(pi_np)
            wp_np.isLightBulbOn = False
            tx = comp_np.sketches.add(wp_np)
            tx.isComputeDeferred = True
            objs = C.ObjectCollection.create()
            for label, y0, h0 in [('BOWLING LAB  V9', 5.0, 9.5), ('410 MM BENCHTOP PROTOTYPE', -7.5, 5.2)]:
                ti = tx.sketchTexts.createInput3("'" + label + "'", val(f'{h0} mm'))
                ti.fontName = 'Arial'
                ti.textStyle = F.TextStyles.TextStyleBold
                ti.setAsMultiLine(
                    P(-100.0, y0 - 1.5 * h0), P(100.0, y0 + 1.5 * h0),
                    C.HorizontalAlignments.CenterHorizontalAlignment,
                    C.VerticalAlignments.MiddleVerticalAlignment, 0,
                )
                objs.add(tx.sketchTexts.add(ti))
            tx.isComputeDeferred = False
            cut = comp_np.features.extrudeFeatures.addSimple(objs, val('-0.6 mm'), F.FeatureOperations.CutFeatureOperation)
            tx.isVisible = False
            for f in cut.endFaces:
                paint(f, C_STL)
            note('engraved_nameplate', cut.endFaces.count)
        except Exception:
            note('nameplate_engrave_err', traceback.format_exc())

        # =====================================================================
        # 3. STRADDLE-MOUNTED PILLOW BLOCKS, 6204 BEARINGS & OPTICAL ENCODER (FIX)
        # =====================================================================
        # UCP-style pillow block with flat M8 bolt pad from X = ±42 to ±68 (zero overlap with M8 washer at ±55!)
        pb_bot = DECK_Z1 - H  # -58 mm
        pb_outline = [
            (-68.0, pb_bot), (68.0, pb_bot), (68.0, pb_bot + 16.0), (40.0, pb_bot + 16.0),
            (36.0, -6.0), ar(0.0, 0.0, 36.0, -9.6, 189.6), (-36.0, -6.0),
            (-40.0, pb_bot + 16.0), (-68.0, pb_bot + 16.0),
        ]
        # Front pillow block: Y: 62..86 (t = 24 mm, front face at 62, rear face at 86)
        # Rear pillow block:  Y: 134..158 (t = 24 mm, front face at 134, rear face at 158)
        for y_back, tag in [(86.0, 'Front'), (158.0, 'Rear')]:
            extrude_part('FIX', f'PillowBlock_{tag}', frame_xz(0.0, y_back, H), 24.0, pb_outline, [cp(0, 0, 23.5)], mat='Aluminum 6061', col=C_ALU, chamfer=1.0)
            # 6204 ball bearing (OD 47 mm -> r=23.5, ID 20 mm -> r=10.0, width 14 mm centered inside 24 mm block)
            add_ball_bearing('FIX', f'Bearing6204_{tag}', frame_xz(0.0, y_back - 5.0, H), 10.05, 23.45, 14.0)
            # 2 x M8 SHCS bolting pillow block feet squarely onto flat pad at X = ±55
            for bx in (-55.0, 55.0):
                add_shcs('FIX', f'Bolt_PB_{tag}_{int(bx)}', frame_xy(bx, y_back - 12.0, DECK_Z1 + 16.0), 'M8')

        # Rear Optical Rotary Encoder mounted coaxial behind Rear Pillow Block (Y: 166..196)
        extrude_part('FIX', 'EncoderMount', frame_xz(0.0, 166.0, H), 8.0, rr(0, -18, 56, 76, 8), [cp(0, 0, 12.0)], mat='Aluminum 6061', col=C_BLK, chamfer=1.0)
        extrude_part('FIX', 'EncoderBody', frame_xz(0.0, 196.0, H), 30.0, cp(0, 0, 19.0), (), mat='Aluminum 6061', col=C_BLK, chamfer=1.5)
        extrude_part('FIX', 'EncoderCap', frame_xz(0.0, 200.0, H), 4.0, cp(0, 0, 17.5), (), mat='Aluminum 6061', col=C_ORG, chamfer=0.8)
        extrude_part('FIX', 'EncoderGland', frame_xz(0.0, 212.0, H), 12.0, cp(0, 0, 5.5), (), mat='Nylon 6', col=C_CHAR)

        # =====================================================================
        # 4. NEMA 34 FINNED MOTOR, SLOTTED MOUNT PLATE, 20T/60T PULLEYS & HTD-5M BELT
        # =====================================================================
        # CNC Slotted Motor Bracket bolted to rear of Left Mast (Y: 94..104? No, keep clear of belt Y: 104..124!)
        # Place motor plate at Y: 128..140 (4 mm behind belt!) supported by a stiff side bridge back to Mast_L (Y: 94)
        # Wait: bridge must NOT cross belt (X in [-190, +50] at Y=104..124)!
        # Look at where the belt passes: from (-175, 290) to (0, 550). Below Z = 230 mm, there is NO belt at all!
        # Even better: bolt a rigid L-bracket on the LEFT face of Mast_L (X = -130) at Y: 54..140, Z: 220..260 (BELOW the 20T pulley at Z = 290, R = 16 -> bottom at Z = 274!)
        # Wait: check belt bottom edge! 20T pulley center (-175, 290), R_out = 18.5 -> lowest belt point is Z = 271.5 mm!
        # So at Z = 230..270 mm (below the belt!), a heavy machined aluminum Motor Shelf spans X: -225..-130, Y: 54..232 cleanly!
        # Let's check clearance to Left Rear Strut (X: -122..-98): Motor Shelf ends at X = -130 (8 mm clear of Left Rear Strut!)
        # Compact cantilevered CNC Motor Shelf (Y: 82..232) braced underneath by a machined triangular gusset into Mast_L!
        extrude_part('FIX', 'MotorBaseBridge', frame_xy(-176.0, 157.0, 224.0), 12.0, rr(0, 0, 92, 150, 6), (), mat='Aluminum 6061', col=C_BILLET, chamfer=1.2)
        extrude_part('FIX', 'MotorShelfGusset', ((-130.0, 94.0, 224.0), (-1, 0, 0), (0, 0, -1), (0, -1, 0)), 14.0, [(0, 0), (78, 0), (78, 12), (12, 62), (0, 62)], (), mat='Aluminum 6061', col=C_BLK, chamfer=1.0)
        extrude_part('FIX', 'MotorMastBracket', frame_yz(-140.0, MAST_YC, 236.0), 10.0, rr(14, 34, 24, 68, 4), (), mat='Aluminum 6061', col=C_BLK, chamfer=1.0)
        for bz in (254.0, 282.0):
            add_shcs('FIX', f'Bolt_MMB_{int(bz)}', ((-140.0, MAST_YC + 14.0, bz), (0, -1, 0), (0, 0, 1), (-1, 0, 0)), 'M6')

        # Vertical CNC Motor Mounting Plate at Y: 128..140
        extrude_part(
            'FIX', 'MotorMountPlate',
            frame_xz(MOT_X, 140.0, MOT_Z), 12.0,
            rr(0.0, 0.0, 88.0, 108.0, 6.0), [cp(0, 0, 36.5)],
            mat='Aluminum 6061', col=C_BILLET, chamfer=1.2,
        )

        # Real NEMA 34 High-Torque Motor (86 x 86 x 92 mm, Y: 140..232, centered at X=-175, Z=290)
        extrude_part('FIX', 'NEMA34_FrontBell', frame_xz(MOT_X, 158.0, MOT_Z), 18.0, rr(0, 0, 86, 86, 6), [cp(0, 0, 7.2)], mat='Aluminum 6061', col=C_ALU, chamfer=1.5)
        # Central black extruded 4-sided longitudinal-fin stator body (CW rotation matches CW side points!)
        finned_body = []
        pts_side = [
            (-38, 43), (-33, 43), (-33, 39), (-26, 39), (-26, 43), (-19, 43), (-19, 39), (-12, 39),
            (-12, 43), (-5, 43), (-5, 39), (5, 39), (5, 43), (12, 43), (12, 39), (19, 39),
            (19, 43), (26, 43), (26, 39), (33, 39), (33, 43), (38, 43), (43, 38),
        ]
        for c0, s0 in [(1, 0), (0, 1), (-1, 0), (0, -1)]:  # clockwise 90 deg steps: (u*c + v*s, -u*s + v*c)
            for u, v in pts_side:
                p = (u * c0 + v * s0, -u * s0 + v * c0)
                if not finned_body or abs(p[0] - finned_body[-1][0]) + abs(p[1] - finned_body[-1][1]) > 1e-6:
                    finned_body.append(p)
        extrude_part('FIX', 'NEMA34_Stator', frame_xz(MOT_X, 214.0, MOT_Z), 56.0, finned_body, (), mat='Steel', col=C_BLK)
        # Rear silver endbell + black rear encoder/connector cap (Y: 214..242)
        extrude_part('FIX', 'NEMA34_RearBell', frame_xz(MOT_X, 230.0, MOT_Z), 16.0, rr(0, 0, 86, 86, 6), (), mat='Aluminum 6061', col=C_ALU, chamfer=1.5)
        extrude_part('FIX', 'NEMA34_Connector', frame_xz(MOT_X, 242.0, MOT_Z), 12.0, cp(0, 0, 24.0), (), mat='Nylon 6', col=C_CHAR, chamfer=1.0)
        # 4 x M6 SHCS mounting NEMA 34 flange onto MotorMountPlate (facing forward at Y = 128)
        for dx_m in (-34.8, 34.8):
            for dz_m in (-34.8, 34.8):
                add_shcs('FIX', f'Bolt_N34_{int(dx_m)}_{int(dz_m)}', frame_xz(MOT_X + dx_m, 128.0, MOT_Z + dz_m), 'M6')

        # Motor Pinion Assembly (PINION group — rotates via Motor input joint!)
        # Ø14 mm keyed steel motor shaft (Y: 98..146)
        extrude_part('PINION', 'MotorShaft', frame_xz(MOT_X, 146.0, MOT_Z), 48.0, cp(0, 0, 7.0), (), mat='Steel', col=C_STL, chamfer=0.6)
        # 20T HTD-5M Drive Pulley (Y: 105..123, pitch R = 15.92 mm, with twin machined retaining flanges!)
        p20_pts, r20_p, r20_out = pulley_teeth(20, pitch=5.0, tooth_depth=1.7)
        extrude_part('PINION', 'Pulley_20T', frame_xz(MOT_X, 123.0, MOT_Z), 18.0, p20_pts, [cp(0, 0, 7.0)], mat='Aluminum 6061', col=C_BLK)
        extrude_part('PINION', 'Flange20_F', frame_xz(MOT_X, 105.0, MOT_Z), 2.5, cp(0, 0, r20_out + 4.0), [cp(0, 0, 7.0)], mat='Aluminum 6061', col=C_BILLET, chamfer=0.5)
        extrude_part('PINION', 'Flange20_R', frame_xz(MOT_X, 125.5, MOT_Z), 2.5, cp(0, 0, r20_out + 4.0), [cp(0, 0, 7.0)], mat='Aluminum 6061', col=C_BILLET, chamfer=0.5)

        # Main Shoulder 60T HTD-5M Driven Pulley (ARM group — straddle-mounted between pillow blocks!)
        # Pitch R = 47.75 mm, spoke-lightened billet pulley at Y: 105..123 + twin aluminum flanges
        p60_pts, r60_p, r60_out = pulley_teeth(60, pitch=5.0, tooth_depth=1.7)
        p60_holes = [cp(0, 0, 10.0)] + [cp(*at(0, 0, 29.0, k * 60), 8.5) for k in range(6)]
        extrude_part('ARM', 'Pulley_60T', frame_xz(0.0, 123.0, H), 18.0, p60_pts, p60_holes, mat='Aluminum 6061', col=C_BLK)
        extrude_part('ARM', 'Flange60_F', frame_xz(0.0, 105.0, H), 2.5, cp(0, 0, r60_out + 4.2), [cp(0, 0, 10.0)], mat='Aluminum 6061', col=C_BILLET, chamfer=0.5)
        extrude_part('ARM', 'Flange60_R', frame_xz(0.0, 125.5, H), 2.5, cp(0, 0, r60_out + 4.2), [cp(0, 0, 10.0)], mat='Aluminum 6061', col=C_BILLET, chamfer=0.5)

        # Continuous HTD-5M Main Timing Belt (Y: 106.5..121.5, 15 mm wide belt!)
        # Uses exact outer/inner tangent arcs wrapping 20T (-175, 290) and 60T (0, 550) with 0.3 mm radial clearance
        b_out = belt_loop(MOT_X, MOT_Z, r20_out + 3.4, 0.0, H, r60_out + 3.4)
        b_in = belt_loop(MOT_X, MOT_Z, r20_out + 0.3, 0.0, H, r60_out + 0.3)
        extrude_part('FIX', 'MainBelt_HTD5M', frame_xz(0.0, 121.5, 0.0), 15.0, b_out, [b_in], mat='Rubber', col=C_CHAR)

        # Spring-tensioned / Bolt-on Aluminum Idler Pulley pressing cleanly on the outside of the slack span!
        # Midpoint of right-hand outer tangent between (-175, 290, r+3.4) and (0, 550, r+3.4)
        dx_b, dz_b = 0.0 - MOT_X, H - MOT_Z
        d_b = sqrt(dx_b ** 2 + dz_b ** 2)
        # Rightward normal (unit vector pointing +X, -Z)
        nx_b, nz_b = dz_b / d_b, -dx_b / d_b
        r_idler = 13.0
        r_mid_b = 0.5 * ((r20_out + 3.4) + (r60_out + 3.4))
        ix = 0.5 * (MOT_X + 0.0) + nx_b * (r_mid_b + r_idler + 1.0)
        iz = 0.5 * (MOT_Z + H) + nz_b * (r_mid_b + r_idler + 1.0)
        extrude_part('FIX', 'IdlerPulley', frame_xz(ix, 122.0, iz), 16.0, cp(0, 0, r_idler), [cp(0, 0, 4.05)], mat='Aluminum 6061', col=C_ORG, chamfer=0.8)
        extrude_part('FIX', 'IdlerPin', frame_xz(ix, 125.0, iz), 31.0, cp(0, 0, 4.0), (), mat='Steel', col=C_STL)
        extrude_part(
            'FIX', 'IdlerBracket', frame_xz(0.0, 102.0, 0.0), 8.0,
            rr((ix - 110.0) * 0.5, iz, abs(ix - (-110.0)) + 26.0, 24.0, 8.0),
            [cp(ix, iz, 4.05)], mat='Aluminum 6061', col=C_BLK, chamfer=0.8,
        )
        add_shcs('FIX', 'Bolt_IdlerMount', frame_xz_back(-110.0, 102.0, iz), 'M6', washer=False)
        add_shcs('FIX', 'Bolt_Idler', frame_xz_back(ix, 125.0, iz), 'M6', washer=False)

        # =====================================================================
        # 5. PRECISION KEYED MAIN SHAFT & CNC-POCKETED I-BEAM THROWING ARM (ARM)
        # =====================================================================
        # Ø20 mm Precision Steel Main Shaft (Y: -22..+166, running from arm clamp cap through both 6204 bearings to encoder)
        extrude_part('ARM', 'MainShaft', frame_xz(0.0, 166.0, H), 188.0, cp(0, 0, 10.0), (), mat='Steel', col=C_STL, chamfer=0.8)

        # Sculpted Anodized Split Clamp Hub Collars (flush on front & rear faces of ARM_Beam!) + Orange Cap + 4 M4 SHCS
        extrude_part('ARM', 'ClampHub_Rear', frame_xz(0.0, 24.0, H), 11.0, cp(0, 0, 33.0), [cp(0, 0, 10.0)], mat='Aluminum 6061', col=C_BLK, chamfer=1.6)
        extrude_part('ARM', 'ClampHub_Front', frame_xz(0.0, -13.0, H), 9.0, cp(0, 0, 33.0), [cp(0, 0, 10.0)], mat='Aluminum 6061', col=C_BLK, chamfer=1.6)
        extrude_part('ARM', 'HubCap', frame_xz(0.0, -22.0, H), 6.0, cp(0, 0, 24.0), (), mat='Aluminum 6061', col=C_ORG, chamfer=1.2)
        for k in range(4):
            xb, zb = at(0.0, H, 16.0, k * 90 + 45)
            add_shcs('ARM', f'Bolt_HubCap_{k}', frame_xz(xb, -28.0, zb), 'M4', washer=False)

        # CNC-Machined Tapered I-Beam Throwing Arm (L_ARM = 320 mm, thickness 26 mm, Y: -13..+13)
        # Outer tapered billet profile + DUAL-SIDED 8 mm deep stepped weight-relief web pockets (true 3D I-beam!)
        arm_outer = [
            ar(0.0, 0.0, 38.0, 145.0, 395.0),
            (28.0, 65.0), (19.0, L_ARM - 26.0),
            ar(0.0, L_ARM, 19.0, 0.0, 180.0),
            (-19.0, L_ARM - 26.0), (-28.0, 65.0),
        ]
        # Through-bores: shoulder Ø20 mm, wrist Ø24 mm (for 608/6802 bearing seat? Let's use Ø12.1 bore + twin wrist bearings in fork!)
        arm_holes = [cp(0.0, 0.0, 10.0), cp(0.0, L_ARM, 6.0)]
        # Dual-sided CNC stepped web pockets (cut 8 mm deep from BOTH front and rear faces -> leaves rigid 10 mm central web!)
        web_pockets = []
        for k in range(4):
            z0 = 56.0 + k * 58.0
            z1 = z0 + 44.0
            w0 = 17.5 - k * 2.1
            w1 = 15.8 - k * 2.1
            # Rounded trapezoid pocket using chamfered vertices
            web_pockets.append([
                (-w0 + 3, z0), (w0 - 3, z0), (w0, z0 + 3),
                (w1, z1 - 3), (w1 - 3, z1), (-w1 + 3, z1),
                (-w1, z1 - 3), (-w0, z0 + 3),
            ])
        # Small through-lightening ovals inside the central web for aerospace look!
        for k in range(4):
            zm = 78.0 + k * 58.0
            arm_holes.append(rr(0.0, zm, 12.0 - k * 1.4, 20.0, 4.5))

        extrude_part(
            'ARM', 'Beam_IBeam',
            frame_xz(0.0, 13.0, H), 26.0,
            arm_outer, arm_holes,
            mat='Aluminum 6061', col=C_ORG, chamfer=1.6,
            cuts=[(0.0, 8.0, web_pockets), (26.0, -8.0, web_pockets)],
        )

        # =====================================================================
        # 6. SHOULDER-ROOT WRIST-FLICK SERVO & PROTECTED 16T->32T TIMING BELT (ARM)
        # =====================================================================
        # Mounted low on the arm near shoulder hub (Z = H + 78 = 628, X = +32 -> keeps inertia minimal!)
        # Wait: let's mount it centered at (X = 0, Z = H + 70) on the REAR face? No, at X = 0, Z = 620 it sits right behind ARM_Beam!
        # Let's place ARM_Wrist_Servo cleanly on a machined side-cradle behind the hub at (X = 0, Z = H + 76, Y = +13..+35? Wait: belt is at Y = +26..+34!)
        # Even cleaner: mount ARM_Wrist_Servo on the FRONT side of the lower arm (X = 0, Z = H + 74, Y = -34..-13),
        # with its output shaft passing through a bore in the arm web to the REAR 16T pulley at Y = +25..+33!
        # Wait: let's check Y clearance! Front side has ZERO stationary structure in front of the arm!
        # So putting the sleek black/orange metal-gear Wrist Servo at X = 0, Z = H + 76, Y = -35..-13 (22 mm thick)
        # with its anodized flange tabs bolted onto the arm beam + Ø6 mm shaft exiting at Y = +13..+34 -> 16T pulley at Y = +25..+33
        # -> miniature timing belt running cleanly up the REAR of the arm to the 32T wrist pulley at (0, W = 870, Y = +25..+33)!
        # WAIT: check ARM_Beam lightening hole at zm = 78! Move servo slightly to Z = H + 48 (just above clamp hub r = 33, at Z = 598)
        # OR put servo to the side of the lower arm at (X = +36, Z = H + 52 = 602, Y = -10..+20) bolted to a clean chamfered servo bracket on the arm hub!
        # YES!! Putting ARM_Wrist_Servo on a sleek side bracket at (X = +42, Z = H + 46, Y = -12..+22):
        #   - Zero conflict with ARM_Beam web pockets!
        #   - Output shaft at (X = +42, Z = H + 58, Y = +22..+35) drives the 16T pulley at Y = +25..+33!
        #   - Belt runs cleanly along the rear/right flank of the arm up to the 32T wrist pulley at (0, W, Y = +25..+33)!
        #   - Stays strictly Y <= +35 (19 mm clear of stationary mast at Y = +54)!
        ws_x, ws_z = 46.0, H + 58.0
        extrude_part('ARM', 'WristServoBracket', frame_xz(0.0, 21.0, H), 8.0, rr(38.0, 58.0, 52.0, 52.0, 6.0), [cp(ws_x, 58.0, 6.0)], mat='Aluminum 6061', col=C_BLK, chamfer=1.0)
        extrude_part('ARM', 'WristServoBody', frame_xz(ws_x, 13.0, ws_z - 6.0), 34.0, rr(0, 0, 24, 42, 3), (), mat='Nylon 6', col=C_BLK, chamfer=1.0)
        extrude_part('ARM', 'WristServoHeatsink', frame_xz(ws_x, 5.0, ws_z - 6.0), 18.0, rr(0, 0, 27.0, 45.0, 3.5), [rr(0, 0, 24.2, 42.2, 3.0)], mat='Aluminum 6061', col=C_ORG, chamfer=0.5)
        extrude_part('ARM', 'WristServoShaft', frame_xz(ws_x, 35.0, ws_z), 22.0, cp(0, 0, 3.0), (), mat='Steel', col=C_STL)
        # 16T GT3/HTD-3M Drive Pulley on wrist servo (Y: 25..33, pitch R = 7.64 mm)
        wp16_pts, _, wp16_out = pulley_teeth(16, pitch=3.0, tooth_depth=1.0)
        extrude_part('ARM', 'WristPulley_16T', frame_xz(ws_x, 33.0, ws_z), 8.0, wp16_pts, [cp(0, 0, 3.0)], mat='Aluminum 6061', col=C_BILLET)
        # 32T Driven Pulley on wrist hub (WRIST group! Y: 25..33, pitch R = 15.28 mm, mounted on wrist sleeve)
        wp32_pts, _, wp32_out = pulley_teeth(32, pitch=3.0, tooth_depth=1.0)
        extrude_part('WRIST', 'WristPulley_32T', frame_xz(0.0, 33.0, W), 8.0, wp32_pts, [cp(0, 0, 6.0)], mat='Aluminum 6061', col=C_BLK)
        extrude_part('WRIST', 'WristPulleyFlange', frame_xz(0.0, 37.0, W), 4.0, cp(0, 0, wp32_out + 2.5), [cp(0, 0, 6.0)], mat='Aluminum 6061', col=C_BILLET, chamfer=0.5)
        # Continuous miniature Wrist-Flick Timing Belt (Y: 26..32, 6 mm wide!)
        wb_out = belt_loop(ws_x, ws_z, wp16_out + 2.0, 0.0, W, wp32_out + 2.0)
        wb_in = belt_loop(ws_x, ws_z, wp16_out + 0.3, 0.0, W, wp32_out + 0.3)
        extrude_part('ARM', 'WristBelt_GT3', frame_xz(0.0, 32.0, 0.0), 6.0, wb_out, [wb_in], mat='Rubber', col=C_CHAR)

        # =====================================================================
        # 7. CONTOURED TPU-LINED PRECISION GRIPPER, MG996R SERVO & BALL (WRIST / FINGER / GATE / DRIVER / ROD)
        # =====================================================================
        # Ø12 mm Steel Wrist Shaft (Y: -50..+50) + spacer between ARM_Beam (+13) and WristPulley (+25)
        extrude_part('WRIST', 'Shaft', frame_xz(0.0, 50.0, W), 100.0, cp(0, 0, 6.0), (), mat='Steel', col=C_STL, chamfer=0.5)
        extrude_part('WRIST', 'PulleySpacer', frame_xz(0.0, 25.0, W), 12.0, cp(0, 0, 10.0), [cp(0, 0, 6.0)], mat='Aluminum 6061', col=C_BILLET)

        # Sleek Chamfered Billet Dual-Cheek Wrist Forks (Y: -45..-37 and +37..+45, t = 8 mm)
        # Ball center at (0, L_BALL=90) in wrist-local XZ! Thumb pivot at (+46, +52), Finger pivot at (-44, +72)
        f_pin_x, f_pin_z = -44.0, 72.0
        t_pin_x, t_pin_z = 46.0, 52.0
        fork_cheek = [
            ar(0.0, 0.0, 22.0, 180.0, 360.0), (22.0, 14.0), (58.0, 44.0), (58.0, 62.0),
            (40.0, 78.0), (34.0, 104.0), ar(0.0, L_BALL, 37.0, 22.0, 158.0),
            (-54.0, 86.0), (-54.0, 54.0), (-22.0, 14.0),
        ]
        fork_holes = [
            cp(0.0, 0.0, 6.0),                # Wrist pivot bore (r = 6 mm -> Wrist adjustment joint!)
            cp(t_pin_x, t_pin_z, 4.0),        # Thumb gate pin bore
            cp(f_pin_x, f_pin_z, 3.05),       # Finger axle bore
            cp(0.0, L_BALL, 26.0),            # Ball inspection window
            rr(-2.0, 34.0, 22.0, 20.0, 6.0),  # Weight-relief pocket
        ]
        extrude_part('WRIST', 'NearFork', frame_xz(0.0, -37.0, W), 8.0, fork_cheek, fork_holes, mat='Aluminum 6061', col=C_BLK, chamfer=0.9)
        extrude_part('WRIST', 'FarFork', frame_xz(0.0, 45.0, W), 8.0, fork_cheek, fork_holes, mat='Aluminum 6061', col=C_BLK, chamfer=0.9)
        # Wrist axle anodized lock collars + M4 SHCS
        extrude_part('WRIST', 'AxleCollar_F', frame_xz(0.0, -45.0, W), 5.0, cp(0, 0, 13.0), [cp(0, 0, 6.0)], mat='Aluminum 6061', col=C_ORG, chamfer=0.8)
        extrude_part('WRIST', 'AxleCollar_R', frame_xz(0.0, 50.0, W), 5.0, cp(0, 0, 13.0), [cp(0, 0, 6.0)], mat='Aluminum 6061', col=C_ORG, chamfer=0.8)

        # Contoured Palm Saddle + Charcoal TPU Grip Pad cradling bottom of Ø72 mm ball (Y: -37..+37)
        palm_struct = [(-44.0, 42.0), (26.0, 42.0), (30.0, 52.0), ar(0.0, L_BALL, 41.5, 310.0, 230.0), (-44.0, 54.0)]
        # Careful: arc from 310 down to 230 goes CW! Use 230 -> 310 CCW by reversing loop order!
        palm_struct = [(-44.0, 42.0), (28.0, 42.0), (32.0, 54.0), (26.7, 58.2), ar(0.0, L_BALL, 41.5, 310.0, 230.0), (-44.0, 54.0)]
        # Actually draw CCW explicitly: bottom edge left->right, right side up, arc RIGHT->LEFT (310->230 is decreasing; sample points cleanly!)
        def arc_pts(cx, cy, r, a0, a1, n=16):
            return [at(cx, cy, r, a0 + (a1 - a0) * i / n) for i in range(n + 1)]

        palm_poly = [(-44.0, 42.0), (28.0, 42.0), (30.0, 54.0)] + arc_pts(0.0, L_BALL, 41.5, 305.0, 225.0, 14) + [(-44.0, 56.0)]
        extrude_part('WRIST', 'Palm', frame_xz(0.0, 37.0, W), 74.0, palm_poly, [rr(-10.0, 45.2, 26.0, 4.0, 1.8)], mat='Aluminum 6061', col=C_BILLET, chamfer=0.8)
        # TPU Palm Grip Insert (0.2 mm adhesive seam clearance from structural palm at R=41.5 -> zero B-Rep interference!)
        palm_tpu = arc_pts(0.0, L_BALL, 41.3, 232.0, 300.0, 14) + arc_pts(0.0, L_BALL, 37.5, 300.0, 232.0, 14)
        extrude_part('WRIST', 'PalmPad_TPU', frame_xz(0.0, 30.0, W), 60.0, palm_tpu, (), mat='Rubber', col=C_CHAR, chamfer=0.4)

        # Dual Hinged Sculpted Fingers (FINGER_Index & FINGER_Middle) + Charcoal TPU Grip Liners!
        finger_poly = (
            [(-52.0, 62.0), (-36.0, 62.0), (-36.0, 78.0)]
            + arc_pts(0.0, L_BALL, 41.5, 195.0, 92.0, 16)
            + [(-2.0, 138.0), (-18.0, 138.0), (-42.0, 124.0), (-52.0, 102.0)]
        )
        finger_tpu = arc_pts(0.0, L_BALL, 41.3, 96.0, 186.0, 14) + arc_pts(0.0, L_BALL, 37.5, 186.0, 96.0, 14)
        for y_f, ftag in [(-10.0, 'Index'), (28.0, 'Middle')]:
            extrude_part('FINGER', ftag, frame_xz(0.0, y_f, W), 18.0, finger_poly, [cp(f_pin_x, f_pin_z, 3.05)], mat='Nylon 6', col=C_ORG, chamfer=1.0)
            extrude_part('FINGER', f'{ftag}_TPUPad', frame_xz(0.0, y_f - 1.5, W), 15.0, finger_tpu, (), mat='Rubber', col=C_CHAR, chamfer=0.4)

        # Finger Axle, Boss, Coiled Torsion Return Spring (cleanly hooked tangs!) & Stop Pin
        extrude_part('FINGER', 'Axle', frame_xz(f_pin_x, 46.0, W + f_pin_z), 102.0, cp(0, 0, 3.0), (), mat='Steel', col=C_STL)
        extrude_part('FINGER', 'Boss', frame_xz(f_pin_x, -45.0, W + f_pin_z), 6.0, cp(0, 0, 6.0), [cp(0, 0, 3.0)], mat='Aluminum 6061', col=C_ORG)
        # Clean spiral return spring (outer tang ends cleanly next to stop pin with 0.3 mm gap!)
        sp_in, sp_out = [], []
        for k in range(65):
            rs = 6.3 + 7.2 * k / 64.0
            sp_in.append(at(0.0, 0.0, rs - 0.5, k * 10.0))
            sp_out.append(at(0.0, 0.0, rs + 0.5, k * 10.0))
        extrude_part('FINGER', 'ReturnSpring', frame_xz(f_pin_x, -51.0, W + f_pin_z), 4.0, sp_in + sp_out[::-1], (), mat='Steel', col=C_BRZ)
        extrude_part('WRIST', 'SpringStop', frame_xz(f_pin_x + 17.0, -45.0, W + f_pin_z + 2.0), 10.0, cp(0, 0, 2.0), (), mat='Steel', col=C_STL)

        # Thumb Release Gate (GATE_Thumb) + Charcoal TPU Grip Pad + Ø8 mm Steel Gate Pin
        extrude_part('WRIST', 'GatePin', frame_xz(t_pin_x, 46.0, W + t_pin_z), 92.0, cp(0, 0, 4.0), (), mat='Steel', col=C_STL)
        # Gate contour in local coords centered at thumb pin (t_pin_x=46, t_pin_z=52); ball center is at (-46, +38) in gate-local coords!
        bx_g, bz_g = -t_pin_x, L_BALL - t_pin_z  # (-46, 38)
        # Inner contact arc around ball (R = 41.5 around (-46, 38)): angles roughly -20 to +42 deg!
        gate_poly = (
            [ar(0.0, 0.0, 11.0, 180.0, 360.0), (11.0, 28.0), (18.0, 48.0), (16.0, 64.0), (4.0, 74.0)]
            + arc_pts(bx_g, bz_g, 41.5, 42.0, -24.0, 12)
            + [(-10.0, 16.0)]
        )
        extrude_part('GATE', 'Thumb', frame_xz(t_pin_x, 30.0, W + t_pin_z), 60.0, gate_poly, [cp(0, 0, 4.05), rr(4.0, 38.0, 8.0, 28.0, 3.5)], mat='Nylon 6', col=C_ORG, chamfer=1.0)
        gate_tpu = arc_pts(bx_g, bz_g, 41.3, -18.0, 36.0, 12) + arc_pts(bx_g, bz_g, 37.5, 36.0, -18.0, 12)
        extrude_part('GATE', 'ThumbPad_TPU', frame_xz(t_pin_x, 26.0, W + t_pin_z), 52.0, gate_tpu, (), mat='Rubber', col=C_CHAR, chamfer=0.4)

        # Detailed MG996R-Style Trigger Servo + Billet 4-Bar Turnbuckle Linkage (front side of NearFork, Y <= -45)
        # Servo shaft axis at (X = t_pin_x = 46, Z = W + 2) — exact 50.0 mm below GatePin (46, W + 52)!
        srv_x, srv_z = t_pin_x, 2.0
        extrude_part('WRIST', 'TriggerMount', frame_xz(0.0, -45.0, W), 6.0, rr(36.0, 18.0, 36.0, 48.0, 5.0), [cp(srv_x, srv_z, 4.1)], mat='Aluminum 6061', col=C_BLK, chamfer=0.8)
        # Servo body tucked cleanly behind TriggerMount (Y: -45..-21) + hollow anodized heatsink band around body
        extrude_part('WRIST', 'TriggerServo_Body', frame_xz(srv_x, -21.0, W + srv_z), 24.0, rr(0, 0, 28, 36, 3), [cp(0, 0, 4.1)], mat='Nylon 6', col=C_BLK, chamfer=0.8)
        extrude_part('WRIST', 'TriggerServo_Band', frame_xz(srv_x, -27.0, W + srv_z), 12.0, rr(0, 0, 30.8, 38.8, 3.5), [rr(0, 0, 28.2, 36.2, 3.0)], mat='Aluminum 6061', col=C_ORG)
        for sz_b in (-14.0, 14.0):
            add_shcs('WRIST', f'Bolt_Trig_{int(sz_b)}', frame_xz(srv_x - 16.0, -51.0, W + srv_z + sz_b), 'M3', washer=False)

        # Driver axle, Gate torque tube, Billet Cranks & Turnbuckle Pushrod (exact 50.0 mm parallel 4-bar!)
        extrude_part('DRIVER', 'ServoShaft', frame_xz(srv_x, -45.0, W + srv_z), 20.0, cp(0, 0, 4.0), (), mat='Steel', col=C_STL)
        extrude_part('GATE', 'TorqueTube', frame_xz(t_pin_x, -46.0, W + t_pin_z), 19.0, cp(0, 0, 4.0), (), mat='Bronze', col=C_BRZ)
        for ltag, lz in [('GATE', t_pin_z), ('DRIVER', srv_z)]:
            extrude_part(ltag, 'CrankHorn', frame_xz(t_pin_x, -65.0, W + lz), 6.0, rot2(rr(0, 0, 32, 11, 5), 7, 7, 45), [cp(0, 0, 2.5), cp(14, 14, 2.5)], mat='Aluminum 6061', col=C_ORG, chamfer=0.6)
            extrude_part(ltag, 'PivotPin', frame_xz(t_pin_x, -71.0, W + lz), 3.0, cp(0, 0, 4.0), (), mat='Steel', col=C_STL)
            extrude_part(ltag, 'ClevisPin', frame_xz(t_pin_x + 14.0, -65.0, W + lz + 14.0), 16.0, cp(0, 0, 2.5), (), mat='Steel', col=C_STL)
            extrude_part(ltag, 'LockNut', frame_xz(t_pin_x + 14.0, -81.0, W + lz + 14.0), 3.0, hexagon(0, 0, 4.2), (), mat='Steel', col=C_BRZ)
        # Billet turnbuckle pushrod (hole spacing exact 50.0 mm!)
        extrude_part('ROD', 'Pushrod', frame_xz(t_pin_x + 14.0, -73.0, W + srv_z + 14.0), 6.0, rr(0, 25.0, 9.0, 60.0, 4.4), [cp(0, 0, 2.5), cp(0, 50.0, 2.5), rr(0, 25.0, 3.6, 30.0, 1.6)], mat='Steel', col=C_STL, chamfer=0.5)

        # Regulation Ø72 mm Stitched Cricket Ball (BALL group — revolved sphere + cream seam equatorial ring!)
        ball_occ = new_comp('BALL', 'Cricket', frame_xz(0.0, 0.0, BALL_Z))
        bcomp = ball_occ.component
        bsk = bcomp.sketches.add(bcomp.xYConstructionPlane)
        a0, c0 = P(0.0, -36.0), P(0.0, 36.0)
        bsk.sketchCurves.sketchArcs.addByThreePoints(a0, P(36.0, 0.0), c0)
        bax = bsk.sketchCurves.sketchLines.addByTwoPoints(c0, a0)
        rev = bcomp.features.revolveFeatures
        ri = rev.createInput(bsk.profiles.item(0), bax, F.FeatureOperations.NewBodyFeatureOperation)
        ri.setAngleExtent(False, val('360 deg'))
        rev.add(ri)
        bsk.isVisible = False
        finish_body(bcomp, 'Ball', C_RED)
        # Cream raised leather seam band around ball equator (0.04 mm clearance from sphere -> zero B-Rep overlap)
        extrude_part('BALL', 'Seam', frame_xz(0.0, 2.0, BALL_Z), 4.0, cp(0, 0, 36.45), [cp(0, 0, 36.04)], mat='Nylon 6', col=C_CRM)

        # =====================================================================
        # 8. RIGID GROUPS, REVOLUTE JOINTS, LIMITS & LIVE MOTION LINKS
        # =====================================================================
        for tag, occs in group_map.items():
            if len(occs) >= 2:
                coll = C.ObjectCollection.create()
                for o in occs:
                    coll.add(o)
                rg = root.rigidGroups.add(coll, False)
                rg.name = tag
        comps['FIX_BaseRail_Front'].isGroundToParent = True

        def make_hinge(moving_key, fixed_key, rad_mm, jname):
            moving = comps[moving_key]
            fixed = comps[fixed_key]
            body = moving.component.bRepBodies.item(0)
            for e in body.edges:
                geom = C.Circle3D.cast(e.geometry)
                if geom and abs(geom.radius * 10.0 - rad_mm) < 1e-3 and abs(geom.center.x) + abs(geom.center.y) < 1e-3:
                    break
            else:
                raise ValueError(f'No pivot edge r={rad_mm} on {moving_key} for {jname}')
            ref = F.JointGeometry.createByCurve(e.createForAssemblyContext(moving), F.JointKeyPointTypes.CenterKeyPoint)
            ji = root.asBuiltJoints.createInput(moving, fixed, ref)
            ji.setAsRevoluteJointMotion(F.JointDirections.ZAxisJointDirection)
            j = root.asBuiltJoints.add(ji)
            j.name = jname
            j.isLightBulbOn = False
            note('joint', jname, j.jointMotion.rotationAxisVector.asArray())
            return j

        j_shoulder = make_hinge('ARM_Beam_IBeam', 'FIX_BearingDeck', 10.0, 'Shoulder drive')
        j_motor = make_hinge('PINION_Pulley_20T', 'FIX_MotorMountPlate', 7.0, 'Motor input')
        j_wrist = make_hinge('WRIST_NearFork', 'ARM_Beam_IBeam', 6.0, 'Wrist flick')
        j_gate = make_hinge('GATE_Thumb', 'WRIST_NearFork', 4.05, 'Thumb release')
        j_finger = make_hinge('FINGER_Boss', 'WRIST_NearFork', 3.0, 'Finger return')
        j_trigger = make_hinge('DRIVER_CrankHorn', 'WRIST_NearFork', 2.5, 'Trigger input')
        j_clevis = make_hinge('ROD_Pushrod', 'DRIVER_CrankHorn', 2.5, 'Clevis')

        def link_motion(j1, a1, j2, a2, reverse, lname):
            ml_in = root.motionLinks.createInput(j1, j2)
            ml_in.valueOne = val(a1)
            ml_in.valueTwo = val(a2)
            ml_in.isReversed = reverse
            ml = root.motionLinks.add(ml_in)
            ml.name = lname
            note('motion_link', lname, a1, a2, reverse)

        # Belt drive rotates SAME direction (3:1 reduction: 360 deg motor -> 120 deg shoulder!)
        link_motion(j_motor, '360 deg', j_shoulder, '120 deg', False, 'Belt stage 3:1')
        link_motion(j_trigger, '95 deg', j_gate, '95 deg', False, 'Trigger 4-bar coupler')
        link_motion(j_trigger, '95 deg', j_clevis, '95 deg', True, 'Pushrod parallel stay')

        # Set clean mechanical joint limits
        for j, lo_d, hi_d in [(j_shoulder, -115, 115), (j_wrist, -15, 15), (j_gate, 0, 95)]:
            lim = j.jointMotion.rotationLimits
            lim.minimumValue = radians(lo_d)
            lim.maximumValue = radians(hi_d)
            lim.isMinimumValueEnabled = True
            lim.isMaximumValueEnabled = True

        # =====================================================================
        # 9. STUDIO VISUAL STYLE, HIGH-RES 5-ANGLE RENDERS & EXPORTS
        # =====================================================================
        (out / 'V9_mass.json').write_text(json.dumps(masses, indent=2))
        vp = app.activeViewport
        # Use clean Shaded visual style (no harsh wireframe outlines) for studio-grade presentation!
        try:
            vp.visualStyle = C.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
        except Exception:
            pass

        # Switch viewport to Perspective BEFORE framing shots so the very first Hero render has exact extents!
        vp.fit()
        cam0 = vp.camera
        cam0.isSmoothTransition = False
        cam0.cameraType = C.CameraTypes.PerspectiveCameraType
        vp.camera = cam0
        vp.refresh()

        def snap(name_key, tx, ty, tz, ex, ey, ez, px_w, px_h, fov_deg=32.0):
            for _ in range(2):
                cam = vp.camera
                cam.isSmoothTransition = False
                cam.cameraType = C.CameraTypes.PerspectiveCameraType
                cam.perspectiveAngle = radians(fov_deg)
                cam.target = C.Point3D.create(tx / 10.0, ty / 10.0, tz / 10.0)
                cam.eye = C.Point3D.create(ex / 10.0, ey / 10.0, ez / 10.0)
                cam.upVector = C.Vector3D.create(0.0, 0.0, 1.0)
                cam.isFitView = False
                vp.camera = cam
                vp.refresh()
            ok = vp.saveAsImageFile(str(out / f'V9_{name_key}.png'), px_w, px_h)
            note('render', name_key, ok)

        # 5 studio perspective shots (mm coords — full framing with zero clipping!):
        snap('Hero', 0, 40, 495, 1150, -1750, 800, 1600, 1950, 34.0)
        snap('Rear', -20, 90, 495, -1250, 1820, 840, 1600, 1950, 34.0)
        snap('Drive', -55, 125, 400, -720, 740, 560, 1600, 1300, 32.0)
        snap('ArmWrist', 10, -10, 835, 420, -560, 955, 1600, 1450, 32.0)
        snap('Base', 20, 55, 145, 700, -860, 480, 1600, 1200, 32.0)

        ex = des.exportManager
        note('f3d', ex.execute(ex.createFusionArchiveExportOptions(str(out / 'V9.f3d'))))
        note('step', ex.execute(ex.createSTEPExportOptions(str(out / 'V9.step'))))
        vp.fit()
        vp.refresh()
        note('DONE', len(masses))
    except Exception:
        note('ERROR', traceback.format_exc())
        raise
    finally:
        log.close()
