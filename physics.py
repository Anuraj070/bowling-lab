"""V9 benchtop prototype planar rigid-ball study. Units mm, s, degrees at the input."""
import base64
import itertools
import json
from functools import lru_cache
from math import cos, radians, sin
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
PIVOT = np.array([0.0, 550.0])         # Shoulder shaft axis height (Z = 550 mm)
PIN = np.array([46.0, 52.0])           # Thumb gate pivot relative to wrist
FINGER_PIN = np.array([-44.0, 72.0])   # Hinged finger axle relative to wrist
L_BALL = 90.0                          # Wrist pivot to cricket ball center
G = np.array([0.0, -9810.0])
BALL = 36.0
FINGER_Y = 11.5                        # Inner Y face of FINGER_*_TPUPad (mm)

M = 0.16
K = 0.4        # I / (m R^2), equivalent uniform sphere
MU = 0.32      # TPU grip pad friction on leather cricket ball
TURF = 0.32    # Pitch turf friction
COR = 0.56     # Pitch normal coefficient of restitution
BELT_RATIO = 3.0   # 20T -> 60T HTD-5M shoulder belt reduction


def arc(r, a, b, cx=0.0, cz=0.0):
    n = max(6, int(abs(b - a) / (2.0 if r < 45 else 4.0)) + 1)
    t = np.radians(np.linspace(a, b, n))
    return np.c_[cx + r * np.cos(t), cz + r * np.sin(t)]


# Exact V9 TPU-lined ball pocket polygons matching cad/V9.py (wrist-local / gate-local mm)
palm = np.vstack((
    [[-44.0, 42.0], [28.0, 42.0], [30.0, 54.0]],
    arc(37.5, 300.0, 232.0, 0.0, L_BALL),
    [[-44.0, 56.0]],
))
finger = np.vstack((
    [[-52.0, 62.0], [-36.0, 62.0], [-36.0, 78.0]],
    arc(37.5, 186.0, 96.0, 0.0, L_BALL),
    [[-2.0, 138.0], [-18.0, 138.0], [-42.0, 124.0], [-52.0, 102.0]],
))
gate = np.vstack((
    arc(11.0, 180.0, 360.0),
    [[11.0, 28.0], [18.0, 48.0], [16.0, 64.0], [4.0, 74.0]],
    arc(37.5, 36.0, -18.0, -PIN[0], L_BALL - PIN[1]),
    [[-10.0, 16.0]],
))


def shapes(L):
    beam = np.vstack((
        arc(38.0, 145.0, 395.0, 0.0, -L),
        [[28.0, 65.0 - L], [19.0, -26.0]],
        arc(19.0, 0.0, 180.0, 0.0, 0.0),
        [[-19.0, -26.0], [-28.0, 65.0 - L]],
    ))
    return [palm, finger, gate, beam]


def J(x):
    return np.stack((x[..., 1], -x[..., 0]), axis=-1)


def moment(x, f):
    return x[..., 1] * f[..., 0] - x[..., 0] * f[..., 1]


def rotate(q, r):
    x, z = r
    c, s = np.cos(q), np.sin(q)
    return np.stack([c * x + s * z, c * z - s * x], 1)


@lru_cache(maxsize=4)
def bodies(r):
    """Exact Fusion B-Rep planar rigid-body properties (m, r_cm, I_cm) for ARM, WRIST+aux, GATE + pinion."""
    raw = json.loads((HERE / 'v9_inertias.json').read_text())[str(r)]

    def combine(entries):
        m = sum(e[0] for e in entries)
        cx = sum(e[0] * e[1] for e in entries) / m
        cz = sum(e[0] * e[2] for e in entries) / m
        I = sum(e[3] + e[0] * ((e[1] - cx) ** 2 + (e[2] - cz) ** 2) for e in entries)
        return (m, np.array([cx, cz]), I)

    # Link 0: ARM + WSERVO (mounted at (0.046, 0.058) relative to shoulder)
    arm_e = raw['ARM']
    ws_e = raw['WSERVO']
    link0 = combine([
        arm_e,
        [ws_e[0], 0.046 + ws_e[1], 0.058 + ws_e[2], ws_e[3]],
    ])
    # Link 1: WRIST + FINGER + DRIVER + ROD lumped on wrist frame
    wr_e = raw['WRIST']
    fg_e = raw['FINGER']
    dr_e = raw['DRIVER']
    rd_e = raw['ROD']
    link1 = combine([
        wr_e,
        [fg_e[0], FINGER_PIN[0] * 0.001 + fg_e[1], FINGER_PIN[1] * 0.001 + fg_e[2], fg_e[3]],
        [dr_e[0], 0.046 + dr_e[1], 0.002 + dr_e[2], dr_e[3]],
        [rd_e[0], 0.060 + rd_e[1], 0.016 + rd_e[2], rd_e[3]],
    ])
    # Link 2: GATE
    gt_e = raw['GATE']
    link2 = (gt_e[0], np.array([gt_e[1], gt_e[2]]), gt_e[3])
    # Reflected 20T motor pinion inertia through 3:1 belt drive (I_ref = 3^2 * I_pinion)
    I_pin_ref = (BELT_RATIO ** 2) * raw['PINION'][3]
    return [link0, link1, link2], I_pin_ref


def motions(t, o, w, d):
    def profile(start, dur, sweep):
        u = np.clip((t - start) / dur, 0.0, 1.0)
        return radians(sweep) * np.stack(
            [u * u * (3 - 2 * u), 6 * u * (1 - u) / dur, np.where((u > 0) & (u < 1), 6 * (1 - 2 * u) / dur ** 2, 0.0)],
            1,
        )

    duration = 1.5 * radians(125.0) / o
    centre = 0.42 + duration * 0.30 / 0.65
    arm = profile(0.06, 0.32, -35.0) + profile(0.42, duration, 125.0)
    arm[:, 0] += radians(-30.0)
    hand = profile(centre - 0.09, 0.24, 20.0 if w == 99 else 0.0)
    hand[:, 0] += radians(-10.0 if w == 99 else w)
    thumb = profile(centre - 0.06 + d * 0.001, 0.12, 0.0 if d == 999 else 95.0)
    return [arm, hand, thumb]


def kinematics(t, r, w, o, d, dz=0.0):
    joints = motions(t, o, w, d)
    links = np.cumsum(joints, axis=0)
    pt = np.zeros((len(t), 2)) + (PIVOT + np.array([0.0, dz])) / 1000.0
    v = np.zeros_like(pt)
    a = np.zeros_like(pt)
    origins, terms, vel = [], [], []
    bods, I_pin_ref = bodies(r)
    for (mass, cr, I), q, length in zip(bods, links, [[0.0, (r - L_BALL) / 1000.0], PIN / 1000.0, [-0.012, 0.048]]):
        origins.append(pt)
        angle, rate, alpha = q.T

        def state(vec):
            e = rotate(angle, vec)
            return pt + e, v + J(e) * rate[:, None], a + J(e) * alpha[:, None] - e * rate[:, None] ** 2

        cm, vc, ac = state(cr)
        terms.append((cm, mass * (ac - G / 1000.0), I * alpha))
        pt, v, a = state(length)
        vel.append(np.linalg.norm(v, axis=1))
    tor = np.zeros((len(t), 3))
    for i, origin in enumerate(origins):
        for cm, F, T in terms[i:]:
            tor[:, i] += T + moment(cm - origin, F)
    # Add reflected motor pinion rotational inertia to shoulder drive torque
    tor[:, 0] += I_pin_ref * joints[0][:, 2]
    return joints, links, origins, tor, vel


def solve(r=410, w=99, o=9.0, d=0, dt=0.00025, aero=False, dz=0.0, wicket_x=19146.0):
    t = np.arange(0.0, 2.8, dt)
    piv = PIVOT + np.array([0.0, dz])
    joints, links, origins, tor, vel = kinematics(t, r, w, o, d, dz=dz)
    W, H = origins[1] * 1000.0, origins[2] * 1000.0
    mats = []
    for q in links:
        c, s = np.cos(q[:, 0]), np.sin(q[:, 0])
        mats.append(np.stack([c, s, -s, c], 1).reshape(-1, 2, 2))
    A, B, C = mats

    # Commanded finger withdrawal coupled to gate opening + damped return
    angle = -links[2][:, 0] + links[1][:, 0]
    phase = np.maximum(t - (0.42 + 1.5 * radians(125.0) / o * 0.30 / 0.65 + d * 0.001 + 0.22), 0.0)
    thetaF = angle * (11.0 / 95.0) * (1.0 + 28.0 * phase) * np.exp(-28.0 * phase)
    speedF = np.gradient(thetaF, dt)
    F = W + rotate(links[1][:, 0], FINGER_PIN)
    xq = links[1][:, 0] + thetaF
    D = np.stack([np.cos(xq), np.sin(xq), -np.sin(xq), np.cos(xq)], 1).reshape(-1, 2, 2)

    polys = shapes(r - L_BALL)
    groups = np.repeat(np.arange(4), [len(p) for p in polys])
    rr = np.array([BALL, np.sqrt(BALL ** 2 - FINGER_Y ** 2), BALL, BALL])[groups]
    start = np.vstack(polys)
    seg = np.vstack([np.roll(p, -1, axis=0) - p for p in polys])
    inv = 1.0 / (seg * seg).sum(1)

    x = W[0] + L_BALL * B[0, :, 1]
    v = np.zeros(2)
    spin = theta = 0.0
    ball = np.zeros((len(t), 6))
    last = -1
    impacts = []
    contact = np.zeros((len(t), 2))
    floor = np.zeros_like(contact)

    for i, now in enumerate(t):
        if i:
            acc = G
            if aero and x[0] > 500.0:
                u = v * 0.001
                acc = G + 1000.0 * 0.5 * 1.2 * np.pi * 0.036 ** 2 / M * (
                    -0.45 * np.linalg.norm(u) * u + 0.6 * 0.036 * spin * J(u)
                )
            x = x + dt * (v + 0.5 * dt * acc)
            v = v + dt * acc
            theta += spin * dt
        if x[1] < BALL:
            h = (np.sqrt(max(0.0, v[1] ** 2 + 19620.0 * (x[1] - BALL))) + v[1]) / -9810.0
            x = x - h * v + 0.5 * h * h * G
            v = v - h * G
            theta -= spin * h
            if impacts:
                ball[i] = [*x, *v, spin, theta]
                t[i] -= h
                break
            pre = v.copy()
            dz = -(1.0 + COR) * v[1]
            dx = np.clip(-(v[0] - BALL * spin) / (1.0 + 1.0 / K), -TURF * dz, TURF * dz)
            spin -= dx / (K * BALL)
            v = v + [dx, dz]
            floor[i] = M * (v - pre) * 0.001 / dt
            impacts.append((i, now - h, x[0], *pre, *v))
            x = x + h * v + 0.5 * h * h * G
            v = v + h * G
            theta += spin * h
        if not impacts and (np.linalg.norm(x - W[i]) < 240.0 or np.linalg.norm(x - piv) < r + 40.0):
            for _ in range(60):
                local = np.array([
                    (x - W[i]) @ B[i],
                    (x - H[i]) @ C[i],
                    (x - F[i]) @ D[i] + FINGER_PIN,
                    (x - W[i]) @ A[i],
                ])
                u = local[[0, 2, 1, 3]][groups] - start
                y = u - np.clip((u * seg).sum(1) * inv, 0.0, 1.0)[:, None] * seg
                dist = np.sqrt((y * y).sum(1))
                pen = rr - dist
                k = pen.argmax()
                if pen[k] <= 1e-7:
                    break
                g = groups[k]
                link = (1, 1, 2, 0)[g]
                n = (D[i] if g == 1 else mats[link][i]) @ (y[k] / dist[k])
                tang = np.array([n[1], -n[0]])
                x += pen[k] * n
                cp = x - rr[k] * n
                surface = sum(joints[j][i, 1] * (cp - origins[j][i] * 1000.0) for j in range(link + 1))
                if g == 1:
                    surface += speedF[i] * (cp - F[i])
                rel = v - np.array([surface[1], -surface[0]]) - spin * rr[k] * tang
                dvn = max(0.0, -np.dot(rel, n))
                dvt = np.clip(-np.dot(rel, tang) / (1.0 + rr[k] ** 2 / (K * BALL ** 2)), -MU * dvn, MU * dvn)
                dv = dvn * n + dvt * tang
                v += dv
                spin -= rr[k] * dvt / (K * BALL ** 2)
                force = M * dv * 0.001 / dt
                for j in range(link + 1):
                    tor[i, j] += moment(cp * 0.001 - origins[j][i], force)
                contact[i] += force
                last = i
            else:
                raise ValueError(('contact', r, w, o, d, now))
        ball[i] = [*x, *v, spin, theta]
        if aero and impacts and x[0] >= wicket_x:
            # Interpolate exact arrival at front of wicket (X = wicket_x mm)
            prev = ball[i - 1]
            frac = (wicket_x - prev[0]) / max(1e-9, x[0] - prev[0])
            ball[i] = prev + frac * (ball[i] - prev)
            t[i] = t[i - 1] + frac * (t[i] - t[i - 1])
            break
        if d == 999 and now >= 1.65:
            break

    assert (d == 999) == (not impacts), (r, w, o, d)
    if not impacts:
        assert np.linalg.norm(x - W[i]) < 150.0, (r, w, o, d, np.linalg.norm(x - W[i]))

    j = last if impacts else -1
    b = impacts[0][0] if impacts else -1
    ix = np.unique([*range(0, i, round(0.008 / dt)), i] + ([j, b - 1, b] if impacts else []))

    def avg(y):
        h_w = round(0.006 / dt)
        a0 = np.maximum(1, ix - h_w + 1)
        z0 = np.minimum(i + 1, ix + h_w + 1)
        cum = np.vstack([np.zeros(y.shape[1]), np.cumsum(y[:i + 1], 0)])
        return (cum[z0] - cum[a0]) / (z0 - a0)[:, None]

    grip = avg(contact)
    ground = avg(floor)
    net = grip + ground + M * G / 1000.0
    if aero:
        mask = ball[ix, 0] > 500.0
        u = ball[ix[mask], 2:4] * 0.001
        net[mask] += 0.5 * 1.2 * np.pi * 0.036 ** 2 * (
            -0.45 * np.linalg.norm(u, axis=1)[:, None] * u + 0.6 * 0.036 * ball[ix[mask], 4, None] * J(u)
        )
    T = avg(tor)
    arm, hand, gate_j = [q[ix] for q in joints]
    p = ball[ix]
    data = np.c_[
        t[ix], p[:, :2], p[:, 2:4] / 1000.0, np.degrees(arm[:, 0]), np.degrees(gate_j[:, 0]), net / M,
        np.degrees(hand[:, 0]), p[:, 4:], arm[:, 1:], hand[:, 1:], gate_j[:, 1:], T, grip, ground,
        np.sum(T * np.c_[arm[:, 1], hand[:, 1], gate_j[:, 1]], axis=1), np.stack(vel, 1)[ix], np.degrees(thetaF[ix]),
    ]
    assert np.isfinite(data).all() and np.all(np.diff(data[:, 0]) > 0)
    if impacts and not aero:
        _, bt, bx, ux, uz, vx, vz = impacts[0]
        assert abs(vz + COR * uz) < 0.001 and np.isclose(x[1], BALL)
        assert abs((ball[j, 0] + ball[j, 2] * (bt - t[j])) - bx) < 0.05
        assert abs(ball[j, 1] + ball[j, 3] * (bt - t[j]) - 4905.0 * (bt - t[j]) ** 2 - BALL) < 0.05
    return [int(np.searchsorted(ix, j)) if impacts else -1, int(np.searchsorted(ix, b)) if impacts else -1, data]


def job(case):
    j, b, a = solve(*case)
    return ','.join(map(str, case)), [j, b, base64.b64encode(a.astype('<f4').tobytes()).decode()]


if __name__ == '__main__':
    from multiprocessing import Pool

    combos = list(itertools.product([380, 410, 440], [-10, 0, 10, 99], [7, 9, 11, 13], [-60, 0, 60, 120, 999]))
    with Pool(4) as pool:
        out = dict(pool.imap_unordered(job, combos))
    (HERE / 'runs.json').write_text(json.dumps(out, sort_keys=True))
    print(len(out), 'cases')
