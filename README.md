# Bowling Lab (V11)

Interactive 3D **bowling releasing arm** physics simulation built in WebGL 2 and Python (NumPy) for a 1st-year, 1st-semester engineering physics project.

**Live Demo:** https://bowling-lab-three.vercel.app

![Pitch & Delivery](https://img.shields.io/badge/pitch-20.12%20m%20cricket%20pitch-006e70)
![Simulation](https://img.shields.io/badge/precomputed%20cases-240%20sweep%20%2B%203%20fast-183441)
![CAD Parts](https://img.shields.io/badge/Fusion%20360%20CAD-96%20solids-e3541b)

---

## Overview

This project models a mechanical cricket bowling arm from backswing through release, flight, pitch bounce, and wicket impact:

1. **Mechanical model (CAD-backed):** A 96-part Fusion 360 assembly (`780 mm` nominal arm radius, with `750 mm` and `800 mm` arm variants) driven through a `2:1` gear stage (`18T` pinion → `36T` shoulder gear), wrist linkage, pushrod-actuated thumb gate, and spring-return finger.
2. **Forward rigid-ball contact solver (`physics.py` / `pitchphysics.py`):** Precomputes **240** planar cases at `0.25 ms` timesteps with polygon contact resolution, Coulomb friction, spin generation, and pitch bounce — plus **3** high-speed presets (`30`, `32`, `34 rad/s`) that add aerodynamic drag and Magnus lift.
3. **Interactive WebGL 2 browser lab (`lab.js` / `index.html`):** Renders the full CAD mesh on a `20.12 m` cricket pitch with camera presets, velocity/force vectors, live joint tables, graphs, run pinning/comparison, wicket-hit replay, CSV export, and a real-time **Manual · coupled arm** inverse-dynamics mode.

---

## Features & Modes

- **Delivery modes**
  - **Manual · coupled arm:** Adjust release speed (`65–145 km/h`), elevation (`-10°` to `+4°`), spin (`-1500` to `+1500 rpm`), pitch restitution (`0.20–0.85`), and pitch friction (`0–0.65`). Solves the coupled planar arm swing in real time and predicts flight with drag, Magnus lift, bounce, and stump impact.
  - **Fast presets:** `96 km/h` (`30 rad/s`), `102 km/h` (`32 rad/s`), and `108 km/h` (`34 rad/s`) precomputed deliveries.
  - **Original machine · adjustable:** Explore all **240** NumPy forward-contact runs across:
    - Arm radius: `750`, `780`, `800 mm`
    - Wrist motion: `-10°`, `0°`, `+10°` fixed, or flick `-10° → +10°`
    - Peak angular speed: `4`, `5.035`, `6`, `7 rad/s`
    - Thumb timing: `-60`, `0`, `+60`, `+120 ms`, or hold closed
- **Views & cameras:** `Full pitch`, `Follow delivery`, `Split view` (with wrist close-up, front fork plate hidden), `Orbit`, `Drive`, `Side`, `Grip`, and `Wicket replay` (drag to rotate, Shift-drag to pan, scroll to zoom).
- **Analysis tools:** Velocity (`v`) and net force (`F`) vector overlays, trajectory traces, step-by-step guided phases, pin-and-compare run overlay, selectable metric plots (torques, powers, ball energy, orbital angular momentum, spin, velocities, forces), live joint kinematics/torque table, and one-click CSV export.

---

## Physics Model

### Core Parameters

| Quantity | Value | Notes |
| --- | --- | --- |
| Ball mass ($m$) | `0.16 kg` | Uniform solid sphere (`160 g`) |
| Ball radius ($R$) | `0.036 m` | `36 mm` |
| Inertia factor ($I / mR^2$) | `0.4` | Equivalent uniform sphere |
| Shoulder pivot | `(0, 1.32) m` | Ground at `z = 0` |
| Wrist pivot offset | `r - 0.13 m` | `0.65 m` for `r = 0.78 m` |
| Gear ratio | `2:1` | `18T` pinion → `36T` shoulder gear |
| Pitch length | `20.12 m` | Near stumps at `-1.45 m`, far stumps at `18.67 m` |
| Grip friction ($\mu_{\text{grip}}$) | `0.28` | Coulomb impulse contact in `physics.py` |
| Pitch friction ($\mu_{\text{turf}}$) | `0.32` | Default in Manual mode; fixed in sweep |
| Pitch restitution ($e$) | `0.56` | Default in Manual mode; fixed in sweep |
| Air density ($\rho$) | `1.2 kg/m³` | Used in Manual mode and `pitchphysics.py` |
| Drag coefficient ($C_d$) | `0.45` | Quadratic drag |
| Magnus lift coefficient ($C_l$) | `0.6 × (Rω / v)` | Signed cross-product lift $\propto \boldsymbol{\omega} \times \mathbf{v}$ |
| Stump assembly | `1.05 kg`, `0.711 m` | Hinged base, $I = mL^2/3$, `e = 0.45`, `μ = 0.24` |

Link masses used in `lab.js` (integrated from CAD mesh volumes and `V7_mass.json`): arm beam `15.35 kg`, wrist assembly `1.81 kg`, thumb gate `0.204 kg`, finger `0.098 kg`, driver `0.019 kg`, rod `0.012 kg`, and pinion `0.589 kg`.

### Governing Equations

- **Ball contact & bounce:** Normal impulse updates vertical velocity $v_z' = -e v_z$; tangential Coulomb impulse is clamped to $\pm \mu \Delta v_n$, coupling horizontal slip and spin:
  $$\Delta v_x = \operatorname{clip}\!\left(-\frac{v_x - R\omega}{1 + 1/K},\; -\mu \Delta v_n,\; \mu \Delta v_n\right), \qquad \Delta\omega = -\frac{\Delta v_x}{K R}$$
- **Flight with air forces (`pitchphysics.py` and Manual mode):**
  $$\mathbf{a} = \mathbf{g} + \frac{\rho \pi R^2}{2 m}\left(-C_d \|\mathbf{v}\|\mathbf{v} + 0.6 R\omega \begin{bmatrix} v_z \\ -v_x \end{bmatrix}\right)$$
  (with positive $\omega$ corresponding to topspin about $+y$, and negative $\omega$ to backspin).
- **Joint torques & power:** Planar rigid-body inverse dynamics sums $I\alpha$ and $(\mathbf{r}_{\text{cm}} - \mathbf{r}_j) \times m(\mathbf{a}_{\text{cm}} - \mathbf{g})$ across downstream links plus ball reaction loads, reflecting pinion inertia through the `2:1` gear ratio.

### Sample Manual-Mode Outputs (`check11.cjs`)

| Speed | Elevation | Spin | Release Time | Peak \|Shoulder Torque\| | Outcome |
| --- | --- | --- | --- | --- | --- |
| `96 km/h` | `-2.4°` | `-590 rpm` | `0.492 s` | `1,339 N·m` | Wicket hit · Bounce at `15.93 m` · `48.8 cm` high |
| `96 km/h` | `-10°` | `-590 rpm` | `0.500 s` | `1,578 N·m` | Wicket hit · Bounce at `10.25 m` · `70.7 cm` high |
| `130 km/h` | `-2.4°` | `-590 rpm` | `0.473 s` | `2,438 N·m` | Wicket hit · Bounce at `19.90 m` · `5.5 cm` high |
| `130 km/h` | `-10°` | `-590 rpm` | `0.479 s` | `2,877 N·m` | Over the wicket · Bounce at `11.25 m` · `87.8 cm` high |

> **Engineering insight:** Accelerating a ~15.35 kg arm beam up to `96–130 km/h` over a short ~`0.07–0.08 s` drive ramp requires **~1.3–2.9 kN·m** of peak shoulder torque. A real prototype would need lower beam inertia, a longer acceleration arc, a flywheel/spring assist, or lower target speed.

---

## Verification

- **Manual coupled-arm check (`node check11.cjs`):** All **36** combinations of speed (`65, 96, 130, 145 km/h`), angle (`-10°, -2.4°, 4°`), and spin (`-1500, -590, 1500 rpm`) passed exact launch velocity/angle matching, finite monotonic timelines, and power-vs-energy derivative checks with a maximum relative residual of **`3.78 × 10⁻⁹`**.
- **240-case NumPy sweep (`runs.json`):** All **240** parameter-sweep entries (`r, w, o, d`) pass force balance, retention/flight, bounce restitution & spin transfer, ballistic energy conservation, and gravity balance checks, with a peak link work-energy residual of **`7.25 × 10⁻⁵ J`**.
  - *Note:* `runs.json` stores `243` keys (`240` comma-separated sweep cases plus the `'30'`, `'32'`, `'34'` fast presets generated with `pitchphysics.py`). Running `verify.py` unmodified will stop at `assert len(db)==240`; filter to keys containing `,` to verify the 240 sweep cases directly.

---

## CAD Models & Engineering Evolution (V7 → V8 → V9)

### V9 — Buildable Benchtop Physics-Lab Prototype (`cad/V9.f3d`, `cad/V9.step`)

Built directly inside Autodesk Fusion (`Hybrid Design`, **179 components**, **`23.66 kg`**, `528 × 370 × 1008 mm` lab-bench footprint) using realistic off-the-shelf hardware for a 1st-year engineering physics lab build:

- **4040 T-slot aluminum frame:** True 40×40 mm T-slot perimeter rails on 4 rubber leveling feet (`Z = 0.0 mm`), twin vertical mast towers braced by 6 machined gussets + M8 socket-head cap screws (with recessed Allen sockets and washers) and 2 rear tubular turnbuckle outrigger struts.
- **Straddle-mounted `3:1` HTD-5M belt drive:** Low-CG finned **NEMA 34** motor (`20T` pulley) driving a straddle-mounted **`60T` shoulder pulley** between dual **6204 deep-groove ball bearing** pillow blocks (zero cantilevered shaft load), plus a flanged orange idler tensioner and coaxial rear optical encoder.
- **CNC-pocketed tapered I-beam arm (`410 mm` ball radius) + real wrist-flick drive:** Dual-sided stepped weight-relief pockets with chamfered edges, plus a shoulder-root wrist servo driving a protected `16T → 32T` miniature timing belt up the arm to physically actuate the `-15° to +15°` wrist flick.
- **Contoured TPU-lined gripper & lab controls:** Chamfered billet wrist forks, sculpted fingers and thumb lined with charcoal TPU pads cradling a regulation `Ø72 mm` (`160 g`) stitched cricket ball, detailed MG996R-style trigger servo + billet parallel 4-bar pushrod, rear ribbed driver enclosure with status LED, engraved front nameplate, and front-right mushroom Emergency Stop pod.
- **Native Autodesk Fusion kernel verification (`Build_6`):**
  - **`0` B-Rep interferences** (`design.analyzeInterference`) across all **179** solids at rest (`0°`), extreme backswing (`-115°`), and release (`+45°` arm, `+10°` wrist flick, `+95°` open thumb).
  - **3 live `MotionLinks` verified:** `Belt stage 3:1` (`+60°` motor → `+20.0°` shoulder), `Trigger 4-bar coupler` (`+95°` trigger → `+95.0°` thumb), and `Pushrod parallel stay`.
  - **Materials (`23.663 kg`):** `77` Aluminum 6061, `69` Steel, `15` Nylon 6, `12` Silicone Rubber, `1` Bronze, `1` calibrated `160 g` cricket ball.

| Front Hero (3/4) | Rear Frame & Belt Drive | NEMA 34 & Pillow Blocks | I-Beam Arm & TPU Gripper | 4040 Base, Driver & E-Stop |
| :---: | :---: | :---: | :---: | :---: |
| ![V9 Hero](cad/renders/V9_Hero.png) | ![V9 Rear](cad/renders/V9_Rear.png) | ![V9 Drive](cad/renders/V9_Drive.png) | ![V9 Arm & Wrist](cad/renders/V9_ArmWrist.png) | ![V9 Base](cad/renders/V9_Base.png) |

---

### Full-Scale Simulation CAD Audit (V7 → V8)

The live WebGL simulator (`index.html`) and precomputed NumPy dataset (`runs.json`) are backed directly by the exported full-scale (`780 mm` radius) **V7** Fusion 360 assembly (`cad/V7.f3d`, `cad/V7.step`, 96 solids). An automated geometric, mass, and stress audit of V7 identified several mechanical design issues that were resolved in **[`cad/V8.py`](cad/V8.py)** (`cad/V8.f3d`, `cad/V8.step`, verified with [`cad/verify_v8.py`](cad/verify_v8.py)).

### Key Findings from the V7 CAD Audit

1. **Solid interferences found in V7:**
   - `FIX_Mount_spacer` overlapped `FIX_Rail_L` by `11.8 mm × 18 mm` (`Z = 1089–1143 mm`, `Y = 87–105 mm`).
   - `WRIST_Trigger_mount` overlapped `WRIST_Wrist_cover` (`2 mm × 7 mm`), `GATE_Torque_tube` overlapped `WRIST_Gate_cover` (`1 mm`), `DRIVER_Input_axle` (`Ø10 mm`) interfered with the `Ø6 mm` bore in `DRIVER_Lever`, and `FINGER_Return_spring` penetrated `WRIST_Spring_stop`.
   - `FIX_Crossmember` overlapped `ARM_Beam`'s Y-plane by `4 mm` (clear within `±115°` joint limits by `52.9 mm`, but would collide on a full rotation).
2. **Redundant shoulder drive:** V7 included both a rear coaxial `FIX_Rotary_drive` (`13.23 kg`) and a front `FIX_Motor_case` (`3.01 kg`) driving the `18T → 36T` (`2:1`) spur gears, plus an unactuated wrist trigger axle and an uncoupled gear/4-bar assembly in Fusion.
3. **Material & mass defaults:** 85 of 96 parts defaulted to `Aluminum 6061` — including steel hardware (bolts, keys, axles, spindles, pushrod, spring, and both gears) — while a `28 mm` solid steel base (`120.7 kg`) and `110 mm` aluminum trestle (`82.5 kg`) pushed total assembly mass to `271.5 kg`.
4. **Structural sizing (`5 rad/s` demonstrator vs. `96 km/h` fast delivery):**
   - At the original demonstrator speed (`5.035 rad/s`, `T_peak = 80.9 N·m`), V7 is well within limits (`18T` Lewis bending `23.1 MPa`, pinion spindle shear `9.4 MPa`, unbolted base restoring moment `882 N·m`).
   - At `96 km/h` (`T_peak = 1,339 N·m`), V7's `18 mm` Aluminum 6061 `18T` pinion (`383 MPa` Lewis bending) and `Ø28 mm` aluminum pinion spindle (`155.3 MPa` shear) exceed aluminum yield, and the unbolted frame lifts (`1,339 > 1,043 N·m`) unless anchored to the floor.

### What Changed in V8 (`cad/V8.py`)

| Area | V7 (`cad/V7.f3d`) | V8 (`cad/V8.py`) |
| --- | --- | --- |
| **Static solid clashes** | 5 overlaps (rail/spacer, trigger mount/cover, axle/lever, torque tube/cover, spring/stop) | **0 unintended clashes** across all 97 parts (`verify_v8.py`) |
| **Ground plane** | Pads extend below origin (`Z = -21 mm`) | Pad bottoms sit at **`Z = 0.00 mm`** (shoulder stays `H = 1320 mm`) |
| **Shoulder drive path** | Dual conflicting motors (rear coaxial + front pinion) | Single front **`18T → 36T` (`2:1`)** drive + compact rear bearing/encoder housing |
| **Motor bracket** | Single-sided cantilever (`1` spacer) | Rigid **dual-spacer bridge** (`L` & `R`) across both trestle legs (`83.5 mm` min arm clearance over `±115°`, `3.0 mm` Y clearance on crossmember) |
| **Wrist actuation & links** | Unactuated trigger axle; uncoupled Fusion joints | Added `WRIST_Trigger_servo` + Fusion `MotionLinks` (`2:1` gears & parallel 4-bar) |
| **Materials** | 85/96 parts defaulted to Al 6061 | **Steel** gears (`22 mm` face), shafts, spindles, bolts, pushrod, spring; **Bronze** bushings; **Rubber** pads; **Nylon 6** grip; **Al 6061** frame |
| **Total mass / Arm inertia** | `271.48 kg` / `0.4349 kg·m²` | **`186.09 kg`** (`-31.5%`, Fusion kernel) / **`0.4256 kg·m²`** (`FIX` CG centered at `Y = 120.3 mm`) |

### Native Autodesk Fusion Verification (`cad/V8.f3d` & `cad/V8.step`)

Built directly inside Autodesk Fusion (`Hybrid Design`, 97 solids, 0 timeline warnings/errors):
- **Native B-Rep interference audit (`design.analyzeInterference`):** **`0` interferences** across all 97 solids at rest (`0°`), backswing (`-65°`), extreme limit (`-115°`), and release (`+45°` arm, `+10°` wrist flick, `+95°` open thumb).
- **Live Fusion `MotionLinks` verified:**
  - `Gear stage 2:1`: driving `Motor input` `+40°` rotates `Shoulder drive` **`-20.0°`**.
  - `Trigger 4-bar coupler`: driving `Trigger input` `+95°` opens `Thumb release` **`+95.0°`**.
  - `Pushrod parallel stay`: keeps `ROD_Pushrod` parallel across the full `0–95°` sweep.
- **Material breakdown (`186.088 kg` total):** `47` Steel parts, `38` Aluminum 6061 parts, `3` Bronze bushings/sleeve, `4` Nylon 6 parts, `4` Silicone Rubber pads, `1` calibrated `160 g` cricket ball.

| Front Isometric | Rear Housing & Dual Bridge | 2:1 Steel Gear Stage | Wrist Grip & Trigger Servo |
| :---: | :---: | :---: | :---: |
| ![V8 Front](cad/renders/V8View.png) | ![V8 Rear](cad/renders/V8Rear.png) | ![V8 Gear Stage](cad/renders/V8Gear.png) | ![V8 Hand Close-up](cad/renders/V8Hand.png) |

> **Note:** Because `V8.py` preserves the exact shoulder pivot (`Z = 1320 mm`) and ball-pocket geometry while upgrading structural parts, the web simulator remains aligned with the V7 exported mesh (`fusion.json`) until you regenerate `V8` meshes from Fusion 360.

---

## Limitations & Simplifications

- **Planar (2D) dynamics:** Lateral ball movement (swing, seam deviation, yaw) and out-of-plane forces are omitted.
- **Prescribed motion & ideal spin in Manual mode:** Manual mode holds the ball ideally until release and applies an ideal spin couple rather than solving finger slip/contact. Use **Original machine · adjustable** for the contact-impulse release model.
- **Mechanical idealizations:** No motor torque saturation, drivetrain losses, spring deformation/stress analysis, or CAD clearance/interference validation. Gear tooth profiles are approximate; the spring graphic is illustrative.
- **Windowed impact readouts:** Force, acceleration, and torque readouts use short averaging windows, so displayed impact peaks depend on window length.
- **Wicket post-impact:** Models a single uniform hinged 3-stump block and omits air drag after stump contact and secondary wood-on-wood collisions.
- **No experimental calibration:** Results are analytical/numerical model predictions only.

---

## Repository Structure

| File / Folder | Purpose |
| --- | --- |
| `index.html` | Self-contained built simulator (same artifact deployed to Vercel) |
| `index.template` | HTML/CSS template with `__MESH__`, `__RUNS__`, and `__ENGINE__` placeholders |
| `lab.js` | WebGL 2 renderer, Manual inverse-dynamics solver, flight integrator, and wicket collision |
| `preview.py` | Local Python preview server serving `http://127.0.0.1:8767/` |
| `physics.py` | Forward planar rigid-ball contact solver generating the 240 sweep cases |
| `pitchphysics.py` | Extended solver adding quadratic air drag and Magnus lift beyond `0.85 m` |
| `verify.py` | Numerical consistency checks (force balance, energy, gravity, bounce) |
| `run11.py` | Rebuilds standalone `BowlingLab_V11.html` from template, JSON data, and `lab.js` |
| `check11.cjs` | Node.js verification script for Manual coupled-arm mode (36 cases) |
| `fusion.json` | Triangulated 96-part Fusion 360 mesh data |
| `runs.json` | Precomputed 240 sweep cases + 3 fast presets (base64 Float32 arrays) |
| `V7_mass.json`, `V4B_750_mass.json`, `V4B_800_mass.json` | CAD mass/volume records for the arm variants |
| `cad/V7.f3d`, `cad/V7.step` | Native Fusion 360 archive and STEP CAD exports (matches web simulator) |
| `cad/V9.f3d`, `cad/V9.step`, `cad/V9_mass.json` | Buildable V9 benchtop lab prototype (179 solids, 4040 frame, NEMA 34 + HTD-5M belt, TPU gripper) |
| `cad/V9.py`, `cad/V9.manifest` | Parametric Fusion 360 generator for the V9 benchtop prototype with live `MotionLinks` |
| `cad/V8.f3d`, `cad/V8.step`, `cad/V8_mass.json` | Verified full-scale V8 native Fusion archive, STEP export, and CAD mass table (97 solids) |
| `cad/V8.py`, `cad/V8.manifest` | Parametric Fusion 360 script bundle generating full-scale V8 with all fixes & motion links |
| `cad/renders/` | Direct Autodesk Fusion renders (`V9_*.png` and `V8*.png`) |
| `cad/verify_v8.py` | Pure-Python geometric, mass, CG, clearance, stress, and clash verifier for `V8.py` |

---

## Running Locally

### Option 1: Open directly
Open `index.html` in a WebGL 2-capable browser (Chrome, Edge, Safari, or Firefox).

### Option 2: Local preview server
```bash
python3 preview.py
```
Then visit `http://127.0.0.1:8767/`.

### Option 3: Recompute or rebuild (requires Python + NumPy, or Node.js)
```bash
# Re-run the 240-case NumPy sweep (overwrites runs.json)
python3 physics.py

# Rebuild standalone HTML (writes BowlingLab_V11.html)
python3 run11.py --build

# Verify Manual coupled-arm mode (36 cases)
node check11.cjs

# Verify V8 CAD geometry, clearances, and zero clashes (no Fusion required)
python3 cad/verify_v8.py
```

### Option 4: Generate the updated V8 model in Autodesk Fusion
1. In Fusion, open **Utilities → Add-Ins → Scripts and Add-Ins** (`Shift+S`).
2. Click **+** next to *My Scripts*, select the `cad/` folder containing `V8.py` and `V8.manifest` (or copy them into a dedicated `V8/` folder).
3. Run **V8** — it builds the 97-part Hybrid Design with materials, joint limits, motion links, renders (`V8View.png`, `V8Gear.png`, `V8Hand.png`), and exports `V8.f3d` and `V8.step`.
