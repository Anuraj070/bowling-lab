"""V9 full-pitch fast delivery solver (drag + Magnus lift) + 240-case benchtop merger."""
import base64
import json
from pathlib import Path
import numpy as np
from physics import HERE, solve, job


def build_all():
    from multiprocessing import Pool
    import itertools

    # 1. Compute all 240 benchtop forward-contact sweep cases (gravity only, verifiable to 1e-4 J)
    combos = list(itertools.product([380, 410, 440], [-10, 0, 10, 99], [7, 9, 11, 13], [-60, 0, 60, 120, 999]))
    with Pool(4) as pool:
        out = dict(pool.imap_unordered(job, combos))
    print(f'Computed {len(out)} benchtop sweep cases')

    # 2. Compute 3 high-speed full-pitch wicket-hitting presets on the 0.90 m Pitch Stand (Z_shoulder = 1.45 m, legal crease: far stumps at X = 19.20 m)
    presets = []
    for o_fast in (58, 62, 66):
        best = None
        for d_try in np.linspace(-30.0, -5.0, 51):
            try:
                j, b, a = solve(r=410, w=99, o=float(o_fast), d=float(d_try), dt=0.0002, aero=True, dz=900.0, wicket_x=19146.0)
            except Exception:
                continue
            if b <= 0:
                continue
            x_end, z_end = a[-1, 1], a[-1, 2]
            bx = a[b, 1] / 1000.0
            if x_end >= 19140.0 and 240.0 <= z_end <= 640.0 and 12.0 <= bx <= 17.5:
                score = abs(z_end - 500.0)
                if best is None or score < best[0]:
                    best = (score, d_try, j, b, a)
        assert best is not None, f'No wicket hit found for o={o_fast}'
        _, d_opt, j, b, a = best
        v_kmh = float(np.hypot(a[j, 3], a[j, 4]) * 3.6)
        short_m = 19.20 - float(a[b, 1]) / 1000.0
        stump_cm = float(a[-1, 2]) / 10.0
        out[str(o_fast)] = [j, b, base64.b64encode(a.astype('<f4').tobytes()).decode()]
        presets.append((o_fast, round(d_opt, 2), round(v_kmh, 1), round(short_m, 2), round(stump_cm, 1)))
        print(f'Preset o={o_fast} rad/s (d={d_opt:.2f} ms, stand 1.45 m): {v_kmh:.1f} km/h, {short_m:.2f} m short of wicket, stump hit at {stump_cm:.1f} cm')

    (HERE / 'runs.json').write_text(json.dumps(out, sort_keys=True))
    print(f'Saved {len(out)} total entries to runs.json; presets={presets}')


if __name__ == '__main__':
    build_all()
