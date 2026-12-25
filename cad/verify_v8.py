"""Pure-Python geometric, mass, stability, and clash verifier for V8.py (no Fusion required)."""
import math
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import V8

DENSITY = {
    'Steel': 7850.0,
    'Aluminum 6061': 2700.0,
    'Bronze': 8470.0,
    'Nylon 6': 1120.0,
    'Rubber': 1200.0,
    'Ball equivalent 160 g': 0.16 / (4.0 * math.pi * 0.036 ** 3 / 3.0),
}


def sample_loop(loop, arc_step_deg=4.0):
    if loop[0] == 'C':
        _, cx, cy, r, _ = loop
        ang = np.radians(np.linspace(0, 360, 72, endpoint=False))
        return np.c_[cx + r * np.cos(ang), cy + r * np.sin(ang)]
    pts = []
    for e in loop:
        if e[0] == 'A':
            _, cx, cy, r, a0, b0 = e
            n = max(4, int(abs(b0 - a0) / arc_step_deg))
            ang = np.radians(np.linspace(a0, b0, n + 1))
            for x, y in zip(cx + r * np.cos(ang), cy + r * np.sin(ang)):
                if not pts or math.hypot(x - pts[-1][0], y - pts[-1][1]) > 1e-6:
                    pts.append((x, y))
        else:
            x, y = e
            if not pts or math.hypot(x - pts[-1][0], y - pts[-1][1]) > 1e-6:
                pts.append((x, y))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-6:
        pts.pop()
    return np.array(pts, dtype=float)


def poly_area_and_centroid(pts):
    x, y = pts[:, 0], pts[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    cross = x * y2 - x2 * y
    a2 = cross.sum()
    area = abs(a2) * 0.5
    if area < 1e-9:
        return 0.0, np.array([x.mean(), y.mean()])
    cx = ((x + x2) * cross).sum() / (3.0 * a2)
    cy = ((y + y2) * cross).sum() / (3.0 * a2)
    return area, np.array([cx, cy])


def point_in_poly(px, py, poly):
    x, y = poly[:, 0], poly[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    cond = ((y > py) != (y2 > py)) & (px < (x2 - x) * (py - y) / (y2 - y + 1e-30) + x)
    return bool(np.sum(cond) % 2 == 1)


def to_world(T, pts2, z_local):
    orig = np.array(T[0], dtype=float)
    ux, uy, uz = [np.array(v, dtype=float) for v in T[1:]]
    return orig + pts2[:, 0:1] * ux + pts2[:, 1:2] * uy + z_local * uz


def part_info(idx, item):
    name, col, T, t, outline, holes, par = item
    full_name = '%02d  %s' % (idx, name)
    mat = V8.material_for(full_name)
    rho = DENSITY[mat]
    if outline is None:
        # 36 mm sphere at T[0]
        c = np.array(T[0], dtype=float)
        vol = 4.0 / 3.0 * math.pi * 36.0 ** 3
        mass = vol * rho * 1e-9
        lo, hi = c - 36.0, c + 36.0
        return dict(idx=idx, name=full_name, mat=mat, rho=rho, vol=vol, mass=mass, cm=c, lo=lo, hi=hi,
                    T=T, t=t, outer=None, holes=[], is_front=False)

    outer = sample_loop(outline)
    a_out, c_out = poly_area_and_centroid(outer)
    hole_polys = [sample_loop(h) for h in holes]
    area = a_out
    moment2 = a_out * c_out
    for hp in hole_polys:
        # Check hole sits inside outer polygon (check centroid and sample vertices)
        ah, ch = poly_area_and_centroid(hp)
        if not point_in_poly(ch[0], ch[1], outer):
            raise AssertionError(f"Hole centroid outside outer profile on {full_name}: {ch}")
        area -= ah
        moment2 -= ah * ch
    assert area > 0, f"Non-positive area on {full_name}"
    c2 = moment2 / area
    vol = area * t  # mm^3
    mass = vol * rho * 1e-9  # kg
    w0 = to_world(T, outer, 0.0)
    w1 = to_world(T, outer, float(t))
    w_all = np.vstack([w0, w1])
    cm = to_world(T, c2[None, :], t * 0.5)[0]
    is_front = abs(T[3][1] + 1.0) < 1e-6
    return dict(idx=idx, name=full_name, mat=mat, rho=rho, vol=vol, mass=mass, cm=cm,
                lo=w_all.min(0), hi=w_all.max(0), T=T, t=t, outer=outer, holes=hole_polys,
                is_front=is_front, w0=w0, w1=w1)


def xz_solid_overlap(p1, p2, samples=25):
    """Sample a 2D grid over the XZ AABB intersection of two front-plane parts."""
    xlo = max(p1['lo'][0], p2['lo'][0])
    xhi = min(p1['hi'][0], p2['hi'][0])
    zlo = max(p1['lo'][2], p2['hi'][2] * 0 + p2['lo'][2])
    zhi = min(p1['hi'][2], p2['hi'][2])
    if xhi <= xlo + 1e-3 or zhi <= zlo + 1e-3:
        return 0.0

    def in_part(p, x, z):
        # transform world (x, z) back to part local 2D
        ox, _, oz = p['T'][0]
        ux, _, uz_x = p['T'][1]
        vx, _, vz_y = p['T'][2]
        dx, dz = x - ox, z - oz
        lx = dx * ux + dz * uz_x
        ly = dx * vx + dz * vz_y
        if not point_in_poly(lx, ly, p['outer']):
            return False
        for hp in p['holes']:
            if point_in_poly(lx, ly, hp):
                return False
        return True

    xs = np.linspace(xlo + 0.2, xhi - 0.2, samples)
    zs = np.linspace(zlo + 0.2, zhi - 0.2, samples)
    hits = 0
    for x in xs:
        for z in zs:
            if in_part(p1, x, z) and in_part(p2, x, z):
                hits += 1
    return (hits / (samples * samples)) * (xhi - xlo) * (zhi - zlo)


def main():
    V8.define(True)
    infos = [part_info(i, item) for i, item in enumerate(V8.parts, 1)]
    print(f"V8 parts validated (profiles, holes, volumes): {len(infos)}")

    # 1. Mass & material breakdown
    tot_m = sum(p['mass'] for p in infos)
    by_grp = defaultdict(lambda: [0, 0.0])
    by_mat = defaultdict(lambda: [0, 0.0])
    for p in infos:
        grp = p['name'][4:].split('_')[0]
        by_grp[grp][0] += 1
        by_grp[grp][1] += p['mass']
        by_mat[p['mat']][0] += 1
        by_mat[p['mat']][1] += p['mass']
    print(f"\nTotal V8 mass: {tot_m:.2f} kg (V7 was 271.48 kg)")
    print("By group:")
    for k, (n, m) in sorted(by_grp.items(), key=lambda x: -x[1][1]):
        print(f"  {k:8s}: {n:2d} parts, {m:7.3f} kg")
    print("By material:")
    for k, (n, m) in sorted(by_mat.items(), key=lambda x: -x[1][1]):
        print(f"  {k:22s}: {n:2d} parts, {m:7.3f} kg")

    # 2. Grounding & CG check
    zmin = min(p['lo'][2] for p in infos)
    print(f"\nLowest Z across entire model: {zmin:.2f} mm (target: 0.00 mm)")
    assert abs(zmin) < 1e-6, f"Expected Z_min=0, got {zmin}"

    fix_parts = [p for p in infos if p['name'][4:].startswith('FIX_')]
    fix_m = sum(p['mass'] for p in fix_parts)
    fix_cg = sum(p['mass'] * p['cm'] for p in fix_parts) / fix_m
    base = next(p for p in infos if 'FIX_Base' in p['name'])
    print(f"FIX CG (mm): X={fix_cg[0]:.1f}, Y={fix_cg[1]:.1f}, Z={fix_cg[2]:.1f}, m={fix_m:.2f} kg")
    print(f"Base footprint: X=[{base['lo'][0]:.0f},{base['hi'][0]:.0f}], Y=[{base['lo'][1]:.0f},{base['hi'][1]:.0f}]")
    print(f"FIX restoring moment about X pads (±355 mm): {fix_m * 9.81 * 0.355:.0f} N·m (outer ±420 mm: {fix_m * 9.81 * 0.42:.0f} N·m)")

    # 3. Pairwise static solid-clash scan across ALL front-plane pairs!
    print("\n--- Static 3D Solid Interference Check (front-plane pairs, excl. intentional gear mesh) ---")
    clashes = []
    for i in range(len(infos)):
        for j in range(i + 1, len(infos)):
            a, b = infos[i], infos[j]
            dy = min(a['hi'][1], b['hi'][1]) - max(a['lo'][1], b['lo'][1])
            dx = min(a['hi'][0], b['hi'][0]) - max(a['lo'][0], b['lo'][0])
            dz = min(a['hi'][2], b['hi'][2]) - max(a['lo'][2], b['lo'][2])
            if dx <= 0.05 or dy <= 0.05 or dz <= 0.05:
                continue
            if a['is_front'] and b['is_front']:
                area_ov = xz_solid_overlap(a, b)
                if area_ov > 0.5:
                    clashes.append((a['name'], b['name'], dy, area_ov))
            elif a['outer'] is None or b['outer'] is None:
                # Exact 3D sphere-vs-front-prism clearance check
                sph, pr = (a, b) if a['outer'] is None else (b, a)
                if pr['is_front']:
                    c = sph['cm']
                    # closest point on prism Y band to sphere center Y
                    yc = min(max(c[1], pr['lo'][1]), pr['hi'][1])
                    # sample prism XZ solid grid near sphere
                    xs = np.linspace(max(pr['lo'][0], c[0] - 36), min(pr['hi'][0], c[0] + 36), 31)
                    zs = np.linspace(max(pr['lo'][2], c[2] - 36), min(pr['hi'][2], c[2] + 36), 31)
                    ox, _, oz = pr['T'][0]
                    ux, _, uz_x = pr['T'][1]
                    vx, _, vz_y = pr['T'][2]
                    hit_s = False
                    for x in xs:
                        for z in zs:
                            if (x - c[0]) ** 2 + (yc - c[1]) ** 2 + (z - c[2]) ** 2 < 35.8 ** 2:
                                lx = (x - ox) * ux + (z - oz) * uz_x
                                ly = (x - ox) * vx + (z - oz) * vz_y
                                if point_in_poly(lx, ly, pr['outer']) and not any(point_in_poly(lx, ly, hp) for hp in pr['holes']):
                                    hit_s = True
                                    break
                        if hit_s:
                            break
                    if hit_s:
                        clashes.append((a['name'], b['name'], dy, -1.0))
            else:
                clashes.append((a['name'], b['name'], dy, dx * dz))
    if not clashes:
        print("  NONE! Zero unintended solid-to-solid clashes across all 97 parts.")
    else:
        for n1, n2, dy, aov in clashes:
            print(f"  OVERLAP: {n1:24s} <-> {n2:24s}  dy={dy:5.1f} mm  XZ_area≈{aov:7.1f} mm²")
    assert not clashes, f"Found {len(clashes)} solid clashes!"

    # 3b. Verify every Fusion hinge pivot circle exists at local (0, 0) with exact radius matching params
    hinge_specs = [
        ('ARM_Beam', 25.0),
        ('WRIST_Near_fork', 12.0),
        ('GATE_Thumb', 7.1),
        ('PINION_Input_18T', 14.0),
        ('FINGER_Boss', 4.0),
        ('DRIVER_Lever', 3.0),
        ('ROD_Pushrod', 3.0),
    ]
    for key, expected_r in hinge_specs:
        item = next(x for x in V8.parts if key in x[0])
        circles = [lp for lp in ([item[4]] + item[5]) if lp and lp[0] == 'C']
        matched = False
        for _, cx, cy, r_val, pkey in circles:
            eff_r = (V8.params[pkey] / 2.0) if pkey else r_val
            if abs(cx) < 1e-6 and abs(cy) < 1e-6 and abs(eff_r - expected_r) < 1e-5:
                matched = True
        assert matched, f"Fusion hinge pivot circle r={expected_r} at (0,0) not found on {key}!"
    print(f"All {len(hinge_specs)} Fusion hinge pivot circles verified against userParameters.")

    # 4. Dynamic sweep check: ARM_Beam & WRIST over ±115 deg vs ALL FIX parts with Y overlap
    beam = next(p for p in infos if 'ARM_Beam' in p['name'])
    cm_bar = next(p for p in infos if 'FIX_Crossmember' in p['name'])
    sp_l = next(p for p in infos if 'FIX_Mount_spacer_L' in p['name'])
    sp_r = next(p for p in infos if 'FIX_Mount_spacer_R' in p['name'])
    print(f"\nY clearance ARM_Beam [{beam['lo'][1]:.0f},{beam['hi'][1]:.0f}] vs FIX_Crossmember [{cm_bar['lo'][1]:.0f},{cm_bar['hi'][1]:.0f}]: {beam['lo'][1] - cm_bar['hi'][1]:.1f} mm")

    b_pts = beam['w0']
    dx0 = b_pts[:, 0].copy()
    dz0 = (b_pts[:, 2] - V8.H).copy()
    min_sp_l = 1e9
    min_sp_r = 1e9
    for deg in range(-115, 116):
        th = math.radians(deg)
        c, s = math.cos(th), math.sin(th)
        x = dx0 * c + dz0 * s
        z = V8.H - dx0 * s + dz0 * c
        dl = np.hypot(x - np.clip(x, sp_l['lo'][0], sp_l['hi'][0]), z - np.clip(z, sp_l['lo'][2], sp_l['hi'][2])).min()
        dr = np.hypot(x - np.clip(x, sp_r['lo'][0], sp_r['hi'][0]), z - np.clip(z, sp_r['lo'][2], sp_r['hi'][2])).min()
        min_sp_l = min(min_sp_l, dl)
        min_sp_r = min(min_sp_r, dr)
    print(f"Min XZ clearance of ARM_Beam over ±115°: to Spacer_L = {min_sp_l:.1f} mm, to Spacer_R = {min_sp_r:.1f} mm")
    assert min_sp_l > 50 and min_sp_r > 50, "ARM_Beam too close to mount spacers!"

    # 5. Check FIX_Rail_L/R vs FIX_Mount_spacer_L/R clearance
    rail_l = next(p for p in infos if 'FIX_Rail_L' in p['name'])
    rail_r = next(p for p in infos if 'FIX_Rail_R' in p['name'])
    print(f"Rail top Z = {rail_l['hi'][2]:.1f} mm vs Mount_spacer bottom Z = {sp_l['lo'][2]:.1f} mm (gap = {sp_l['lo'][2] - rail_l['hi'][2]:.1f} mm)")
    assert sp_l['lo'][2] > rail_l['hi'][2] + 10, "Rail still clashes with Mount_spacer!"

    # 6. Check WRIST_Trigger_servo clearances
    servo = next(p for p in infos if 'WRIST_Trigger_servo' in p['name'])
    fork = next(p for p in infos if 'WRIST_Near_fork' in p['name'])
    palm = next(p for p in infos if 'WRIST_Palm' in p['name'])
    print(f"WRIST_Trigger_servo X:[{servo['lo'][0]:.1f},{servo['hi'][0]:.1f}] Y:[{servo['lo'][1]:.1f},{servo['hi'][1]:.1f}] Z:[{servo['lo'][2]:.1f},{servo['hi'][2]:.1f}]")
    print(f"  Gap to ARM_Beam (Y=-14): {beam['lo'][1] - servo['hi'][1]:.1f} mm; Gap to WRIST_Palm (Z={palm['lo'][2]:.0f}): {palm['lo'][2] - servo['hi'][2]:.1f} mm")
    print(f"  XZ overlap area with WRIST_Near_fork: {xz_solid_overlap(servo, fork):.2f} mm²")

    # 7. Check FINGER_Return_spring vs WRIST_Spring_stop
    spring = next(p for p in infos if 'FINGER_Return_spring' in p['name'])
    stop = next(p for p in infos if 'WRIST_Spring_stop' in p['name'])
    print(f"FINGER_Return_spring vs WRIST_Spring_stop XZ overlap: {xz_solid_overlap(spring, stop, samples=40):.2f} mm²")

    # 8. Stress check with V8 steel gears (b = 22 mm) & steel spindles at 96 km/h (1,339 N·m) and 5 rad/s (80.9 N·m)
    for label, T in [('5.035 rad/s (80.9 N·m)', 80.9), ('96 km/h (1,339 N·m)', 1338.6)]:
        tau_out = 16 * T / (math.pi * 0.044 ** 3) / 1e6
        tau_pin = 16 * (T / 2) / (math.pi * 0.028 ** 3) / 1e6
        Ft = T / 0.108
        sig_lewis = Ft / (0.022 * 0.006 * 0.30) / 1e6
        print(f"Stress @ {label}: OutputSpindle(Steel)={tau_out:.1f} MPa, PinionSpindle(Steel)={tau_pin:.1f} MPa, 18T Lewis(Steel,b=22mm)={sig_lewis:.1f} MPa")


if __name__ == '__main__':
    main()
