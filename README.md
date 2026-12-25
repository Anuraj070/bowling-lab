# Bowling Lab (V9)

Interactive 3D **bowling releasing arm** physics simulation and verified CAD engineering package built in WebGL 2, Python (NumPy), and Autodesk Fusion for a 1st-year, 1st-semester engineering physics project.

**Live Demo:** https://bowling-lab-three.vercel.app

![Pitch & Delivery](https://img.shields.io/badge/pitch-20.12%20m%20cricket%20pitch-006e70)
![Simulation](https://img.shields.io/badge/precomputed%20cases-240%20benchtop%20%2B%203%20fast-183441)
![Fusion CAD](https://img.shields.io/badge/Fusion%20360%20V9-179%20solids%20%C2%B7%200%20clashes-e3541b)

---

## Overview

This project models a buildable mechanical cricket bowling arm from backswing through release, flight, pitch bounce, and wicket impact:

1. **Mechanical model (V9 Fusion CAD-backed):** A **179-part** Autodesk Fusion benchtop prototype (`410 mm` nominal ball radius, with `380 mm` and `440 mm` CNC I-beam + wrist-belt variants), `4040` T-slot aluminum frame, finned **NEMA 34** motor driving a straddle-mounted `20T → 60T` (`3:1`) HTD-5M belt stage on dual 6204 pillow blocks, shoulder-mounted `16T → 32T` (`2:1`) wrist-flick belt drive, MG996R trigger servo + billet parallel 4-bar pushrod, and contoured TPU-lined gripper. All link masses, centers of mass, and planar inertias (`v9_inertias.json`) are exported directly from Autodesk Fusion B-Rep physical properties (`3.153 kg` moving assembly, `0.164 kg·m²` shoulder inertia, `23.663 kg` total rig mass, **`0` native B-Rep interferences**).
2. **Forward rigid-ball contact solver (`physics.py` / `pitchphysics.py`):** Precomputes **240** planar benchtop trials at `0.25 ms` timesteps against V9's exact TPU grip-pad polygons (`R = 37.5 mm`, shoulder `Z = 0.55 m`) with Coulomb friction, spin generation, and pitch bounce — plus **3** high-speed aerodynamic presets (`58`, `62`, `66 rad/s`) mounted on a `0.90 m` steel Pitch Stand (`Z_shoulder = 1.45 m`, `1.86 m` release height) with quadratic drag and Magnus lift for realistic `~50 cm` middle-stump strikes.
3. **Interactive WebGL 2 browser lab (`lab.js` / `index.html`):** Renders all **179** V9 CAD solids with material-aware dual-light PBR-inspired shading, sky-to-horizon gradients, pulley rotation markers, legal bowler's-crease alignment, a live **Pitch Stand (`1.45 m`) / Benchtop (`0.55 m`)** mount toggle, **Air compare** trajectories (Real vs. No-Magnus vs. Vacuum), a **NEMA 34 torque feasibility gauge**, wrist-cutaway split view, live joint tables, metric plots, run pinning, wicket-hit replay, and CSV export.

---

## Features & Modes

- **Delivery modes**
  - **Manual · coupled arm:** Toggle live between **Pitch stand · `1.45 m`** (realistic `1.86 m` release height on an engineered cross-braced steel stand) and **Benchtop · `0.55 m`** (resting directly on V9's 4 rubber leveling feet) to compare how release height governs bounce height. Adjust release speed (`65–145 km/h`), elevation (`-8°` to `+10°`), spin (`-1500` to `+1500 rpm`), pitch restitution (`0.20–0.85`), and pitch friction (`0–0.65`). Solves coupled planar inverse dynamics across all 8 V9 moving links in real time. Default launch (`100 km/h`, `-2.6°`, `-590 rpm` on Pitch Stand) bounces on a textbook good length (`14.65 m`, `5.47 m` short of far stumps) and strikes middle stump at **`48.8 cm`**.
  - **Fast presets (`1.45 m` Pitch Stand):** `100.8 km/h` (`58 rad/s`, `5.67 m` short, `49.6 cm` hit), `107.5 km/h` (`62 rad/s`, `5.84 m` short, `50.2 cm` hit), and `114.2 km/h` (`66 rad/s`, `5.94 m` short, `50.5 cm` hit).
  - **Benchtop prototype · adjustable (`0.55 m` Benchtop):** Explore all **240** NumPy forward-contact benchtop runs across:
    - Arm radius: `380`, `410`, `440 mm` (live-swaps matching CNC I-beam and GT3 wrist belt meshes)
    - Wrist motion: `-10°`, `0°`, `+10°` fixed, or flick `-10° → +10°`
    - Peak angular speed: `7`, `9`, `11`, `13 rad/s`
    - Thumb timing: `-60`, `0`, `+60`, `+120 ms`, or hold closed
- **Physics storytelling & engineering instrumentation:**
  - **Air compare overlay:** Plots the real trajectory alongside a purple dashed **No-Magnus (drag only)** curve and white dotted **Vacuum (no air)** parabola, plus live readouts of aerodynamic drag speed loss (`km/h`), Magnus carry shift (`m`), and vertical stump deflection (`cm`).
  - **NEMA 34 feasibility gauge:** Compares required peak ideal motor torque (`T_sh / 3`) against a real NEMA 34 continuous/peak envelope (`12 N·m` rated / `20 N·m` short pulse) — green (`7.5 / 12 N·m`) in benchtop lab tests vs. red overload (`183 vs. 12 N·m`) at match pace, highlighting where flywheel or spring assist is needed.
- **Views & cameras (17 presets + full 3D orbit):**
  - **Broadcast & pitch views:** `Full pitch`, `Follow`, `Bowler POV` (behind V9 down the pitch), `Batter POV` (behind far stumps facing incoming delivery), `Bounce` (low turf-level skid/bounce cam), `Wicket` (always-accessible stump impact cam), and `Pitch side` (flat orthographic Magnus comparison profile).
  - **CAD inspection views:** `Split view` (full rig + **independently draggable** wrist cutaway with front fork hidden), `Drive`, `Grip`, `Hero 3/4`, `Front`, `Rear`, `Side L`, `Side R`, `Top` (plan ortho checking crease legality), and `Low`.
  - **Interactive camera tools:** **Focus** target selector (`Machine`, `Drive`, `Wrist`, `Ball`, `Bounce`, `Wicket`, `Full pitch`), **3D Persp / Ortho** toggle (`P`), clickable live **3D axis gizmo**, Prev/Next angle stepper (`[` / `]`), right-drag or Shift-drag pan, pinch/scroll zoom, double-click re-center, and `WASD`/Arrow key orbit (`R` resets view).
- **Analysis tools:** Velocity (`v`) and net force (`F`) vector overlays, trajectory traces, step-by-step guided phases, pin-and-compare run overlay, selectable metric plots, live joint kinematics/torque table, and one-click CSV export.

---

## Physics Model

### Core Parameters (V9 Benchtop Prototype)

| Quantity | Value | Notes |
| --- | --- | --- |
| Ball mass ($m$) | `0.16 kg` | Regulation cricket ball (`160 g`) |
| Ball radius ($R$) | `0.036 m` | `36 mm` |
| Inertia factor ($I / mR^2$) | `0.4` | Equivalent uniform sphere |
| Legal crease geometry | `-0.92 m` / `+0.30 m` / `+19.20 m` | Near stumps / popping crease / far stumps (`20.12 m` pitch); entire V9 frame & stand sit behind `+0.30 m` |
| Shoulder pivot height | `0.55 m` (Benchtop) / `1.45 m` (Pitch Stand) | `0.90 m` steel stand toggleable live in Manual mode |
| Wrist pivot offset | `r - 0.09 m` | `0.32 m` for nominal `r = 0.41 m` |
| Wrist-to-ball center | `0.090 m` | Contoured TPU palm/finger/thumb pocket (`R = 37.5 mm`) |
| Shoulder drive ratio | `3:1` | `20T → 60T` HTD-5M timing belt (same-sense rotation) |
| Wrist drive ratio | `2:1` | `16T → 32T` GT3 timing belt (shoulder-mounted servo) |
| Grip friction ($\mu_{\text{grip}}$) | `0.32` | Charcoal TPU grip pads on stitched leather ball |
| Pitch friction ($\mu_{\text{turf}}$) | `0.32` | Default in Manual mode; fixed in sweep |
| Pitch restitution ($e$) | `0.56` | Default in Manual mode; fixed in sweep |
| Air density ($\rho$) | `1.2 kg/m³` | Used in Manual mode and `pitchphysics.py` |
| Drag coefficient ($C_d$) | `0.45` | Quadratic aerodynamic drag |
| Magnus lift coefficient ($C_l$) | `0.6 × (Rω / v)` | Signed cross-product lift $\propto \boldsymbol{\omega} \times \mathbf{v}$ |
| Stump assembly | `1.05 kg`, `0.711 m` | Hinged base, $I = mL^2/3$, `e = 0.45`, `μ = 0.24` |

Exact Fusion B-Rep link masses for the nominal `410 mm` build (`v9_inertias.json`, total moving mass `3.153 kg`, stationary frame `20.253 kg`, ball `0.160 kg`): `ARM` `2.188 kg` (`I_cm = 0.02258 kg·m²`), `WRIST` `0.718 kg`, `GATE` `0.125 kg`, `FINGER` `0.079 kg`, `PINION` `0.097 kg`, `ROD` `0.018 kg`, `DRIVER` `0.017 kg`, and `WSERVO` `0.007 kg`.

### Governing Equations

- **Ball contact & bounce:** Normal impulse updates vertical velocity $v_z' = -e v_z$; tangential Coulomb impulse is clamped to $\pm \mu \Delta v_n$, coupling horizontal slip and spin:
  $$\Delta v_x = \operatorname{clip}\!\left(-\frac{v_x - R\omega}{1 + 1/K},\; -\mu \Delta v_n,\; \mu \Delta v_n\right), \qquad \Delta\omega = -\frac{\Delta v_x}{K R}$$
- **Flight with air forces (`pitchphysics.py` and Manual mode):**
  $$\mathbf{a} = \mathbf{g} + \frac{\rho \pi R^2}{2 m}\left(-C_d \|\mathbf{v}\|\mathbf{v} + 0.6 R\omega \begin{bmatrix} v_z \\ -v_x \end{bmatrix}\right)$$
  (with positive $\omega$ corresponding to topspin about $+y$, and negative $\omega$ to backspin).
- **Joint torques & power:** Planar rigid-body inverse dynamics sums $I\alpha$ and $(\mathbf{r}_{\text{cm}} - \mathbf{r}_j) \times m(\mathbf{a}_{\text{cm}} - \mathbf{g})$ across all 8 moving links plus ball reaction loads, reflecting the `20T` motor pinion inertia through the `3:1` shoulder belt (`+3α_sh`) and the `16T` wrist servo rotor inertia through the `2:1` wrist belt (`α_sh + 2α_w`).

### Sample V9 Simulation Outputs

| Mode / Case | Mount Height | Release Speed | Launch / Spin | Peak \|Shoulder Torque\| | Ideal Motor Torque (3:1) | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| **Benchtop** (`410 mm`, `9 rad/s`, flick) | `0.55 m` | `15.7 km/h` (`4.36 m/s`) | `-19.1°` / `-73 rpm` | **`22.6 N·m`** | **`7.5 N·m`** *(feasible)* | Lab test · Bounce at `2.38 m` |
| **Benchtop** (`410 mm`, `13 rad/s`, flick) | `0.55 m` | `22.3 km/h` (`6.19 m/s`) | `-16.8°` / `-133 rpm` | **`40.6 N·m`** | **`13.5 N·m`** *(pulse)* | Lab test · Bounce at `2.79 m` |
| **Fast preset** (`58 rad/s`, `d=-15 ms`) | `1.45 m` stand | `100.8 km/h` (`28.0 m/s`) | `-2.7°` / `-729 rpm` | `551.6 N·m` | `183.9 N·m` | Wicket hit · `5.67 m` short · **`49.6 cm`** high |
| **Manual default** (`100 km/h`, `-2.6°`) | `1.45 m` stand | `100.0 km/h` (`27.8 m/s`) | `-2.6°` / `-590 rpm` | `549.9 N·m` | `183.3 N·m` | Wicket hit · Bounce `14.65 m` · **`48.8 cm`** high |
| **Manual** (`100 km/h`, `+1.5°`) | `0.55 m` bench | `100.0 km/h` (`27.8 m/s`) | `+1.5°` / `-590 rpm` | `583.1 N·m` | `194.4 N·m` | Wicket hit · Bounce `15.13 m` · **`28.3 cm`** high |
| **Manual** (`130 km/h`, `-6.0°`) | `1.45 m` stand | `130.0 km/h` (`36.1 m/s`) | `-6.0°` / `-590 rpm` | `934.7 N·m` | `311.6 N·m` | Wicket hit · Bounce `13.09 m` · **`57.1 cm`** high |

> **Engineering insight (V7 vs. V9):** Replacing the legacy `15.35 kg` solid V7 arm with V9's CNC-pocketed `2.19 kg` `410 mm` I-beam cuts peak shoulder torque by **~56–66%** at match pace (`550 N·m` at `100 km/h` vs. `1,339 N·m` at `96 km/h` in V7), and puts the benchtop physics-lab regime (`7–13 rad/s`) at just **`7.5–13.5 N·m`** at the NEMA 34 shaft — squarely within real benchtop actuator capability. Reaching full `100–130 km/h` pace over a short ~`0.035 s` ramp still demands ~`183–312 N·m` at the motor, which the simulator flags directly via its NEMA 34 feasibility gauge.

---

## Verification

- **Manual coupled-arm check (`node check11.cjs`):** All **96** combinations of mount height (`0.55 m` benchtop, `1.45 m` pitch stand), speed (`65, 100, 130, 145 km/h`), elevation (`-6°, -2.6°, 1.5°, 8°`), and spin (`-1500, -590, 1500 rpm`) passed exact launch velocity/angle matching, finite monotonic timelines, aerodynamic reference traces, and 8-link power-vs-energy derivative checks with a maximum relative residual of **`1.53 × 10⁻⁸`**.
- **240-case benchtop sweep + 3 stand presets (`python3 verify.py`):** All **240** V9 forward-contact parameter-sweep entries (`r ∈ [380, 410, 440]`, `w ∈ [-10, 0, 10, 99]`, `o ∈ [7, 9, 11, 13]`, `d ∈ [-60, 0, 60, 120, 999]`) pass force balance, retention/flight, bounce restitution & spin transfer, ballistic energy conservation, and gravity balance checks, with a peak link work-energy residual of **`8.41 × 10⁻⁵ J`**, and all **3** aerodynamic fast presets (`'58'`, `'62'`, `'66'`) verify cleanly in `runs.json` (`243` entries total).

---

## CAD Models & Engineering Evolution (V7 → V8 → V9)

### V9 — Buildable Benchtop Physics-Lab Prototype (`cad/V9.f3d`, `cad/V9.step`)

Built directly inside Autodesk Fusion (`Hybrid Design`, **179 components**, **`23.663 kg`**, `528 × 370 × 1008 mm` lab-bench footprint) using realistic off-the-shelf hardware — and directly powering the live WebGL 2 simulator (`index.html`, `fusion.json`, `v9_inertias.json`, `runs.json`):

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

### Earlier Full-Scale CAD History (V7 → V8 Archive)

The repository also retains the original full-scale (`780 mm` radius, `Z_shoulder = 1320 mm`) **V7** assembly (`cad/V7.f3d`, `cad/V7.step`, 96 solids) and its remediated **V8** revision (`cad/V8.py`, `cad/V8.f3d`, `cad/V8.step`, 97 solids, verified with [`cad/verify_v8.py`](cad/verify_v8.py)) for design-evolution documentation:

- **V7 audit findings:** 5 static solid interferences (rail/spacer, trigger mount/cover, axle/lever, torque tube/cover, spring/stop), redundant dual shoulder motors, 85/96 parts defaulted to Aluminum 6061, and `271.5 kg` unbuildable mass.
- **V8 fixes (`cad/V8.py`):** Eliminated all 5 clashes (**`0` native Fusion interferences** across all 97 solids at rest and posed), grounded pads at `Z = 0.00 mm`, unified onto a single front `18T → 36T` (`2:1`) steel gear stage with dual-spacer bridge, added `WRIST_Trigger_servo` + live Fusion `MotionLinks`, corrected materials (Steel/Al 6061/Bronze/Nylon/Rubber), and reduced mass by `31.5%` to `186.09 kg` before evolving into the buildable `23.66 kg` **V9** benchtop prototype.

| V8 Front Isometric | V8 Rear Housing & Dual Bridge | V8 2:1 Steel Gear Stage | V8 Wrist Grip & Trigger Servo |
| :---: | :---: | :---: | :---: |
| ![V8 Front](cad/renders/V8View.png) | ![V8 Rear](cad/renders/V8Rear.png) | ![V8 Gear Stage](cad/renders/V8Gear.png) | ![V8 Hand Close-up](cad/renders/V8Hand.png) |

---

## Limitations & Simplifications

- **Planar (2D) dynamics:** Lateral ball movement (swing, seam deviation, yaw) and out-of-plane forces are omitted.
- **Prescribed motion & ideal spin in Manual mode:** Manual mode holds the ball ideally until release and applies an ideal spin couple rather than solving finger slip/contact. Use **Benchtop prototype · adjustable** for the 240-run contact-impulse release model.
- **Mechanical idealizations:** No motor torque saturation, belt elasticity/slip, drivetrain friction, or structural fatigue modeling in the browser simulation (the NEMA 34 meter reports required vs. rated torque directly).
- **Windowed impact readouts:** Force, acceleration, and torque readouts use short averaging windows, so displayed impact peaks depend on window length.
- **Wicket post-impact:** Models a single uniform hinged 3-stump block and omits air drag after stump contact and secondary wood-on-wood collisions.
- **No experimental calibration:** Results are analytical/numerical model predictions only.

---

## Repository Structure

| File / Folder | Purpose |
| --- | --- |
| `index.html` | Self-contained built V9 simulator (`8.66 MB`, deployed directly to Vercel) |
| `index.template` | HTML/CSS template with `__MESH__`, `__RUNS__`, and `__ENGINE__` placeholders |
| `lab.js` | WebGL 2 PBR-shaded renderer, Pitch Stand mesh, 8-link V9 inverse dynamics, Air compare, and wicket collision |
| `preview.py` | Local Python preview server serving `http://127.0.0.1:8767/` |
| `physics.py` | Forward planar rigid-ball contact solver generating the 240 V9 benchtop sweep cases |
| `pitchphysics.py` | Extended solver adding quadratic air drag and Magnus lift for the 3 `1.45 m` stand fast presets (`58`/`62`/`66 rad/s`) |
| `verify.py` | Numerical consistency checks across all 240 sweep cases + 3 fast presets (`8.41 × 10⁻⁵ J` peak residual) |
| `run11.py` | Rebuilds standalone `index.html` from `index.template`, `fusion.json`, `runs.json`, and `lab.js` |
| `check11.cjs` | Node.js verification script for 8-link V9 Manual coupled-arm mode across both mount heights (96 cases, `1.53 × 10⁻⁸` residual) |
| `fusion.json` | Triangulated 179-part V9 Fusion 360 mesh data + `380`/`440 mm` arm/belt variants (`183` meshes) |
| `v9_inertias.json` | Exact Fusion B-Rep planar rigid-body inertias (`m, r_cm, I_cm`) for `380`, `410`, and `440 mm` builds |
| `runs.json` | Precomputed 240 V9 benchtop sweep cases + 3 `1.45 m` Pitch Stand fast presets (base64 Float32 arrays) |
| `cad/V9.f3d`, `cad/V9.step`, `cad/V9_mass.json` | Active V9 benchtop lab prototype (179 solids, 4040 frame, NEMA 34 + HTD-5M belt, TPU gripper) |
| `cad/V9.py`, `cad/V9.manifest` | Parametric Fusion 360 generator for the V9 benchtop prototype with live `MotionLinks` |
| `cad/V8.f3d`, `cad/V8.step`, `cad/V8_mass.json` | Archived full-scale V8 native Fusion archive, STEP export, and CAD mass table (97 solids) |
| `cad/V8.py`, `cad/V8.manifest`, `cad/verify_v8.py` | Parametric Fusion 360 script & pure-Python verifier for the archived V8 build |
| `cad/V7.f3d`, `cad/V7.step` | Original V7 Fusion 360 archive and STEP CAD exports (historical baseline) |
| `cad/renders/` | Direct Autodesk Fusion renders (`V9_*.png` and `V8*.png`) |

---

## Running Locally

### Option 1: Open directly
Open `index.html` in a WebGL 2-capable browser (Chrome, Edge, Safari, or Firefox).

### Option 2: Local preview server
```bash
python3 preview.py
```
Then visit `http://127.0.0.1:8767/`.

### Option 3: Recompute, verify, or rebuild (requires Python + NumPy, or Node.js)
```bash
# Re-run all 240 V9 benchtop cases + 3 aerodynamic 1.45 m stand presets (overwrites runs.json)
python3 pitchphysics.py

# Verify all 243 precomputed NumPy runs
python3 verify.py

# Verify 8-link V9 Manual coupled-arm inverse dynamics across both mount heights (96 cases)
node check11.cjs

# Rebuild standalone index.html
python3 run11.py --build
```

### Option 4: Generate the V9 model in Autodesk Fusion
1. In Fusion, open **Utilities → Add-Ins → Scripts and Add-Ins** (`Shift+S`).
2. Click **+** next to *My Scripts*, select the folder containing `cad/V9.py` and `cad/V9.manifest`.
3. Run **V9** — it builds the 179-part Hybrid Design with materials, joint limits, live `MotionLinks`, renders (`V9_*.png`), and exports `V9.f3d` and `V9.step`.
