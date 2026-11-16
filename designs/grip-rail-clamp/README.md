# Grip Rail Clamp

Reinforced, 3-part replacement for a broken PLA rail-clamp handle.

## Purpose

A customer's FDM-printed (PLA) handle for a heavy machine — a rail clamp with two spring-loaded
jaw arms gripping a rail, plus a round grip body/neck below it — snapped at a thin connecting web
inside one jaw arm under normal clamping load. The break was a clean layer-delamination fracture,
not a material-strength problem: FDM parts are anisotropic, strong within a layer (XY) and weak
*between* layers (Z), and the web had been printed with its ~0–3mm thin dimension stacked across
roughly 8 weak layers instead of lying in-plane.

Splitting the part and bolting it back together does nothing for this on its own — a screw joint
only clamps two faces together, it doesn't change how either face was printed. The actual fix is
reorienting the broken sub-feature so its thin dimension builds in-plane instead of across the
layer stack. Because the clamp's two jaw arms are inherently separate (a flex slot divides them so
they can spring open), re-orienting them for print strength means printing all three sub-parts of
the original single STL separately: the rigid body/neck, and each jaw arm on its own, rejoined with
screws afterward.

See [`generate.py`](generate.py) for the full cut/drill/reorient pipeline, run against the
customer's original mesh at [`source/grip_source_original.stl`](source/grip_source_original.stl)
(extracted from their sliced 3MF — this folder has no from-scratch parametric model of the
original handle, only this repair of it).

## Spec

- Rigid body: unchanged from the original design — same shape, same print orientation (it was
  never the failure point), just cut free of the jaws and drilled for 4 inserts.
- Jaw arm A / jaw arm B: cut free of the body, each rotated 90° about its length axis so the web
  that cracked lies in-plane rather than stacked, then drilled for 4 through-holes each.
- Rejoined with M3 heat-set inserts (body) + M3 SHCS screws (through the jaws) at 4 points per
  jaw, clear of the body's existing flex slot and crack-stop hole.
- Load case: "heavy machine, high load", installed once and rarely removed (effectively a
  permanent clamp in normal use, not a frequently-cycled fastener).

## Parameters

All in `generate.py`, mesh-local coordinates (matching the source STL):

| Name | Meaning | Default | Units |
|---|---|---|---|
| `CUT_Z` | Z of the plane separating body from jaw assembly | 26.0 | mm |
| `HOLE_XY` | 4 screw positions shared by both pieces | `(±12, ±7.5)` | mm |
| `INSERT_HOLE_DIA` | Body-side blind pilot hole diameter, for M3 heat-set inserts | 3.6 | mm |
| `INSERT_HOLE_DEPTH` | Insert hole depth below the cut face | 5.0 | mm |
| `INSERT_HOLE_OVERLAP` | Boolean-cut overlap past the cut face | 0.05 | mm |
| `THROUGH_HOLE_DIA` | Jaw-side clearance hole diameter, for M3 SHCS shanks | 3.4 | mm |
| `THROUGH_HOLE_LENGTH` | Clearance hole length above the cut face | 3.0 | mm |
| `THROUGH_HOLE_OVERLAP` | Boolean-cut overlap past the cut face | 0.05 | mm |
| `JAW_ROTATION_DEG` | Jaw reorientation about the X axis | -90.0 | degrees |
| `SLIVER_MIN_VOLUME_MM3` | Drop connected components smaller than this during cleanup | 0.1 | mm³ |

## How to use

```bash
make grip-rail-clamp
```

Needs `manifold3d`, `networkx`, `shapely`, and `rtree` installed into whatever Python `freecadcmd`
embeds, in addition to the repo's usual `trimesh`/`numpy` — all are in the root
[`requirements.txt`](../../requirements.txt); `make install-freecad` installs them. `generate.py`
never touches the FreeCAD/Part API itself (there's no primitive history to rebuild — see
Purpose) — it only needs to run *inside* `freecadcmd`'s Python because that's what the Makefile's
build recipe invokes.

Outputs land in `outputs/`: `grip-rail-clamp-body.{stl,glb}`,
`grip-rail-clamp-jaw-a.{stl,glb}`, `grip-rail-clamp-jaw-b.{stl,glb}`, plus `preview.png` rendered
from the first STL (the body).

<img src="outputs/preview.png" alt="grip-rail-clamp body preview" width="400" />

<a href="outputs/grip-rail-clamp-body.stl">Download body STL</a> |
<a href="outputs/grip-rail-clamp-body.glb">GLB</a>

<a href="outputs/grip-rail-clamp-jaw-a.stl">Download jaw A STL</a> |
<a href="outputs/grip-rail-clamp-jaw-a.glb">GLB</a>

<a href="outputs/grip-rail-clamp-jaw-b.stl">Download jaw B STL</a> |
<a href="outputs/grip-rail-clamp-jaw-b.glb">GLB</a>

### Printing orientation (no manual rotation needed — each STL already sits flat on Z=0)

- **Body**: prints exactly as exported, cut/screw face up. Measured overhang: ~724 mm² along the
  neck taper (same taper the original one-piece print had — not the failure point, was never
  re-oriented) — normal auto-support territory for a slicer, not a floating-island problem.
- **Jaw A / Jaw B**: each prints exactly as exported, flat tooth-block face down, screw holes
  facing up. Measured overhang: ~369 mm² (A) / ~374 mm² (B), in small bands around the tooth-root
  fillets and hole bosses — again ordinary auto-support territory, not a structural concern. This
  is the orientation that fixes the original failure: the web that cracked now builds in-plane
  instead of stacked across the layer direction.
- All three pieces are single, watertight solids already resting on Z=0 — confirmed by re-running
  the overhang/connectivity scan against the actual generated STLs, not just by eye.

## Integration / use

### Bill of materials

| Qty | Item | Notes |
|---|---|---|
| 1 | `grip-rail-clamp-body` (printed) | PLA, 2+ perimeters, ≥30% infill — infill doesn't matter for the original failure mode, but still worth a solid wall count for a load-bearing handle |
| 1 | `grip-rail-clamp-jaw-a` (printed) | same settings |
| 1 | `grip-rail-clamp-jaw-b` (printed) | same settings |
| 4 | M3 heat-set threaded inserts (short/economy length, ~4mm) | pressed into the body's 4 insert holes |
| 4 | M3 socket-head cap screws, length ≈ jaw thickness + insert engagement (~10–12mm is a safe starting point — measure your printed parts and trim to the shortest length that still fully engages the insert) | through the jaw's clearance holes into the body's inserts |
| 1 | Soldering iron or heat-set insert tool | for installing the inserts |

### Assembly instructions

1. **Print all three pieces** in the orientation they're exported in (see "Printing orientation"
   above) — do not rotate them further in the slicer, that's the whole point of this redesign.
2. **Install the 4 heat-set inserts into the body.** With the body sitting cut-face-up (as
   printed), heat each insert with a soldering iron set to ~200–220°C and press it straight down,
   squarely, into each of the 4 holes on the cut face until its top flange sits flush with the
   face. Let each cool fully before moving to the next — a crooked insert here will misalign the
   screw later.
3. **Dry-fit jaw A and jaw B onto the body** (no screws yet). Both jaws' cut faces mate against the
   body's cut face; their 4 clearance holes should line up with the body's 4 inserts. Confirm the
   jaws sit flush and the flex slot between them still has clearance to move — if either jaw is
   even slightly off, check for leftover support material or insert flash on the cut faces before
   forcing anything.
4. **Fasten each jaw with 2 M3 SHCS**, through its clearance holes into the body's inserts.
   Tighten evenly (alternate between the two screws on each jaw a turn or two at a time, like a
   wheel lug pattern) rather than fully tightening one before starting the other, so the jaw seats
   flat rather than cocking against one screw.
5. **Check clamp action** before putting it into service: jaws should still flex open/closed
   against the rail smoothly, and neither screw should bottom out before the jaw face is fully
   seated against the body (if one does, the screw is too long for that insert depth — swap it for
   a shorter one rather than leaving it proud).
6. **Mount and load it as normal.** This clamp is specced for a one-time or rare install, not a
   frequently-removed fastener — if your use case changes to frequent removal, re-check screw
   torque periodically rather than assuming the first installation holds indefinitely.
