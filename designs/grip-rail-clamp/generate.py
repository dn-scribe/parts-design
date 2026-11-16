#!/usr/bin/env python3
"""Reinforced 3-part replacement for a broken PLA rail-clamp handle.

Not modeled from primitives - the source geometry is the customer's own
original design (source/grip_source_original.stl, extracted from their
sliced 3mf), which cracked in the field at a thin web inside its clamp
jaws. This script repairs that failure mode: it cuts the original single
STL into a rigid body + two jaw arms, drills M3 screw/insert holes to
rejoin them, and re-orients each jaw so the web that cracked builds
in-plane instead of stacked across weak FDM layers. See README.md for
the full failure analysis and assembly instructions.

Uses trimesh (boolean cut/drill via the manifold3d backend) directly on
the imported mesh rather than FreeCAD's Part API, since there is no
parametric primitive history to rebuild from - only the original mesh.
Still runs headlessly under freecadcmd per the repo contract; it just
never touches the FreeCAD/Part modules.
"""

import os
import sys

import numpy as np
import trimesh

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from freecad_common import parse_outdir, export_glb

SOURCE_STL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "grip_source_original.stl")

# ---- parameters (mesh-local coordinates, matching the original STL) ----

# Z of the plane that separates the rigid handle body from the clamp-jaw
# assembly above it. Chosen below the jaws' tooth-blocks but above every
# body feature, verified against the source mesh's own bounding box.
CUT_Z = 26.0

# 4 screw positions, shared by both the body's insert holes and the jaws'
# clearance holes (X, Y in mesh-local mm). Verified clear of the flex slot
# and crack-stop hole already in the source mesh.
HOLE_XY = [(-12.0, 7.5), (12.0, 7.5), (-12.0, -7.5), (12.0, -7.5)]

# Body side: blind pilot holes for M3 heat-set inserts, drilled down from
# the cut face. 3.6mm fits a standard short M3 insert; 0.05mm overlap past
# CUT_Z on the top end keeps the boolean cut's cap face from leaving a
# zero-thickness sliver.
INSERT_HOLE_DIA = 3.6
INSERT_HOLE_DEPTH = 5.0
INSERT_HOLE_OVERLAP = 0.05

# Jaw side: through clearance holes for M3 SHCS shanks, drilled up from
# the cut face through the screw boss.
THROUGH_HOLE_DIA = 3.4
THROUGH_HOLE_LENGTH = 3.0
THROUGH_HOLE_OVERLAP = 0.05

# Each jaw arm gets rotated -90 deg about X after being cut free: this is
# the actual fix for the failure (see README) - it moves the arm's thin
# connecting web from the stacked/weak print axis into an in-plane one.
JAW_ROTATION_DEG = -90.0

# Boolean cuts on an imported mesh can leave near-zero-volume sliver
# shards at pre-existing mesh defects; drop any connected component
# smaller than this when cleaning up a piece.
SLIVER_MIN_VOLUME_MM3 = 0.1


def _cylinder(x, y, z0, z1, dia):
    height = z1 - z0
    cyl = trimesh.creation.cylinder(radius=dia / 2.0, height=height, sections=32)
    cyl.apply_translation([x, y, (z0 + z1) / 2.0])
    return cyl


def _clean(piece):
    """Repair a freshly-cut piece and drop any disconnected sliver shards."""
    piece.update_faces(piece.nondegenerate_faces())
    piece.merge_vertices()
    trimesh.repair.fill_holes(piece)
    trimesh.repair.fix_winding(piece)
    trimesh.repair.fix_normals(piece)
    bodies = piece.split(only_watertight=False)
    kept = [b for b in bodies if b.volume > SLIVER_MIN_VOLUME_MM3]
    if not kept:
        raise RuntimeError("cleanup dropped every connected component - cut plane or source mesh is wrong")
    return trimesh.util.concatenate(kept)


def _drill(piece, holes):
    out = piece
    for hole in holes:
        out = trimesh.boolean.difference([out, hole], engine="manifold")
    return out


def _drop_to_bed(piece):
    piece.apply_translation([0, 0, -piece.bounds[0][2]])
    return piece


def build():
    source = trimesh.load(SOURCE_STL)
    trimesh.repair.fix_winding(source)
    trimesh.repair.fix_normals(source)

    bottom = source.slice_plane(plane_origin=[0, 0, CUT_Z], plane_normal=[0, 0, -1], cap=True)
    top = source.slice_plane(plane_origin=[0, 0, CUT_Z], plane_normal=[0, 0, 1], cap=True)
    bottom = _clean(bottom)
    top = _clean(top)

    insert_holes = [
        _cylinder(x, y, CUT_Z - INSERT_HOLE_DEPTH, CUT_Z + INSERT_HOLE_OVERLAP, INSERT_HOLE_DIA)
        for x, y in HOLE_XY
    ]
    through_holes = [
        _cylinder(x, y, CUT_Z - THROUGH_HOLE_OVERLAP, CUT_Z + THROUGH_HOLE_LENGTH, THROUGH_HOLE_DIA)
        for x, y in HOLE_XY
    ]

    body = _drill(bottom, insert_holes)
    if not body.is_watertight:
        raise RuntimeError("body not watertight after drilling insert holes")
    body = _drop_to_bed(body)

    jaws = _drill(top, through_holes)
    if not jaws.is_watertight:
        raise RuntimeError("jaw assembly not watertight after drilling through holes")

    jaw_bodies = jaws.split(only_watertight=False)
    jaw_bodies = [b for b in jaw_bodies if b.volume > SLIVER_MIN_VOLUME_MM3]
    if len(jaw_bodies) != 2:
        raise RuntimeError(f"expected 2 disconnected jaw arms after drilling, found {len(jaw_bodies)}")
    # Deterministic left/right order regardless of trimesh's split() order.
    jaw_bodies.sort(key=lambda b: b.vertices[:, 0].mean())

    oriented_jaws = []
    rot = trimesh.transformations.rotation_matrix(np.radians(JAW_ROTATION_DEG), [1, 0, 0])
    for jaw in jaw_bodies:
        jaw = jaw.copy()
        jaw.apply_transform(rot)
        jaw = _drop_to_bed(jaw)
        if not jaw.is_watertight:
            raise RuntimeError("jaw arm not watertight after reorientation")
        oriented_jaws.append(jaw)

    return body, oriented_jaws[0], oriented_jaws[1]


def main():
    outdir = parse_outdir(__file__)
    os.makedirs(outdir, exist_ok=True)

    body, jaw_a, jaw_b = build()

    parts = [
        ("grip-rail-clamp-body", body),
        ("grip-rail-clamp-jaw-a", jaw_a),
        ("grip-rail-clamp-jaw-b", jaw_b),
    ]
    for name, mesh in parts:
        stl_path = os.path.join(outdir, f"{name}.stl")
        glb_path = os.path.join(outdir, f"{name}.glb")
        mesh.export(stl_path)
        export_glb(stl_path, glb_path)
        print(f"{name}: watertight={mesh.is_watertight} volume={mesh.volume:.1f}mm^3 -> {stl_path}")


if __name__ == "__main__":
    main()
