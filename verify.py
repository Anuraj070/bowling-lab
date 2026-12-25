"""Numerical consistency checks on all 240 V9 benchtop trials + independent link energy & gravity balance."""
import base64
import json
import numpy as np
from physics import HERE, M, COR, K, G, BELT_RATIO, kinematics, bodies, rotate

db = json.loads((HERE / 'runs.json').read_text())
sweep = {k: v for k, v in db.items() if ',' in k}
fast = {k: v for k, v in db.items() if ',' not in k}
assert len(sweep) == 240, f'Expected 240 sweep cases, got {len(sweep)}'

for key, (j, b, raw) in sweep.items():
    a = np.frombuffer(base64.b64decode(raw), '<f4').reshape(-1, 30).astype(float)
    assert np.isfinite(a).all() and np.all(np.diff(a[:, 0]) > 0)
    assert np.allclose(a[:, 7:9] * M, a[:, 21:23] + a[:, 23:25] + G * 0.001 * M, atol=2.0e-5)
    if key.endswith('999'):
        assert j == b == -1 and np.all(a[:, 6] == 0)
        continue
    assert 0 < j < b < len(a)
    assert abs(a[b, 4] + COR * a[b - 1, 4]) < 0.005
    assert abs(a[b, 10] - a[b - 1, 10] + (a[b, 3] - a[b - 1, 3]) / (K * 0.036)) < 0.001
    for seg in [a[j:b], a[b:]]:
        assert np.ptp(seg[:, 10]) < 0.001
        energy = 0.5 * M * (seg[:, 3] ** 2 + seg[:, 4] ** 2 + K * 0.036 ** 2 * seg[:, 10] ** 2) + M * 9.81 * seg[:, 2] / 1000.0
        assert np.ptp(energy) < 1.0e-4
    assert np.linalg.norm(a[b, 3:5]) ** 2 + K * (0.036 * a[b, 10]) ** 2 < np.linalg.norm(a[b - 1, 3:5]) ** 2 + K * (0.036 * a[b - 1, 10]) ** 2

print(f'All {len(sweep)} benchtop sweep cases passed force, retention/flight, spin, and impact checks (+ {len(fast)} fast presets).')

t = np.linspace(0.0, 1.35, 27001)
q, links, orig, tau, vel = kinematics(t, 410, 99, 9.0, 0)
bods, I_pin_ref = bodies(410)
E = 0.5 * I_pin_ref * q[0][:, 1] ** 2
gravity = 0.0
for (m, cr, I), state, origin in zip(bods, links, orig):
    cm = origin + rotate(state[:, 0], cr)
    gravity += m * 9.81 * cm[0, 0]
    E += m * 9.81 * cm[:, 1] + 0.5 * I * state[:, 1] ** 2 + 0.5 * m * np.sum(np.gradient(cm, t, axis=0) ** 2, axis=1)
assert abs(gravity + tau[0, 0]) < 1.0e-8, (gravity, tau[0, 0])
power = (tau * np.array([v[:, 1] for v in q]).T).sum(1)
work = np.cumsum((power[1:] + power[:-1]) * 0.5 * np.diff(t))
err = np.max(np.abs(work - E[1:] + E[0]))
print('Peak link work-energy residual (J):', err)
assert err < 0.01
