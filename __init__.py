# SPDX-License-Identifier: GPL-3.0-or-later

"""Disc+ Primitive (DiscPlus): disc, ring, track and rounded-rectangle mesh primitive."""

import math

import bmesh
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty
from bpy_extras.object_utils import AddObjectHelper, object_data_add
from mathutils import Matrix


TAU = math.tau
HALF_PI = math.pi / 2.0
SQRT2 = math.sqrt(2.0)
EPS = 1e-6

# Gap between the radial strip and the center island in UV space.
CENTER_ISLAND_GAP = 0.1

ORIENTATION_MATRICES = {
    'PX': Matrix.Rotation(math.radians(90.0), 4, 'Y'),
    'NX': Matrix.Rotation(math.radians(-90.0), 4, 'Y'),
    'PY': Matrix.Rotation(math.radians(-90.0), 4, 'X'),
    'NY': Matrix.Rotation(math.radians(90.0), 4, 'X'),
    'PZ': Matrix.Identity(4),
    'NZ': Matrix.Rotation(math.pi, 4, 'X'),
}


# ---------------------------------------------------------------------------
# Column layouts. Each column is (angle, offset_x, offset_y); a vertex on a
# ring of radius r sits at (r*cos(angle) + offset_x, r*sin(angle) + offset_y).
# ---------------------------------------------------------------------------

def disc_columns(rot_segs, use_slice, angle_from, angle_to):
    """Columns for a plain round disc. Returns (columns, closed)."""
    if use_slice:
        span = (angle_to - angle_from) % TAU
        if span > EPS:
            cols = [(angle_from + span * j / rot_segs, 0.0, 0.0) for j in range(rot_segs + 1)]
            return cols, False
    cols = [(TAU * j / rot_segs, 0.0, 0.0) for j in range(rot_segs)]
    return cols, True


def rounded_columns(corner_segs, half_x, half_y, mid_radius):
    """Columns for a round / stadium / rounded-rectangle loop, starting at angle 0
    and running counter-clockwise: corner, top, corner, left, corner, bottom,
    corner, right. Straight sections match the corner segment length measured at
    mid_radius. Returns (columns, closed, (count_x, count_y))."""
    seg_len = (TAU * mid_radius) / (4 * corner_segs)

    def straight_count(length):
        if length <= EPS:
            return 0
        return max(1, round(length / seg_len))

    count_x = straight_count(2.0 * half_x)
    count_y = straight_count(2.0 * half_y)

    corners = (
        (half_x, half_y),
        (-half_x, half_y),
        (-half_x, -half_y),
        (half_x, -half_y),
    )

    cols = []
    for q in range(4):
        ox, oy = corners[q]
        base = q * HALF_PI
        for k in range(corner_segs):
            cols.append((base + HALF_PI * k / corner_segs, ox, oy))

        nx, ny = corners[(q + 1) % 4]
        count = count_x if q % 2 == 0 else count_y
        end_angle = base + HALF_PI
        for t in range(count):
            f = t / count
            cols.append((end_angle, ox + (nx - ox) * f, oy + (ny - oy) * f))

    return cols, True, (count_x, count_y)


# ---------------------------------------------------------------------------
# Builders. Each returns a BuildResult describing the ring structure so UVs
# can be laid out afterwards.
# ---------------------------------------------------------------------------

class BuildResult:
    def __init__(self, rings, closed, strip_faces, center_faces):
        self.rings = rings                  # vertex lists, inner to outer
        self.closed = closed                # True when the loops wrap around
        self.strip_faces = strip_faces      # (face, ring_index, column_index)
        self.center_faces = center_faces    # faces not part of the ring strip


def connect_rings(bm, rings, closed):
    """Bridge consecutive rings with quads (triangles where inner verts coincide).
    Returns a list of (face, ring_index, column_index)."""
    n_cols = len(rings[0])
    face_count = n_cols if closed else n_cols - 1
    strip = []
    for i in range(len(rings) - 1):
        inner_ring = rings[i]
        outer_ring = rings[i + 1]
        for j in range(face_count):
            j2 = (j + 1) % n_cols
            a = inner_ring[j]
            b = outer_ring[j]
            c = outer_ring[j2]
            d = inner_ring[j2]
            if a is d:
                face = bm.faces.new((a, b, c))
            else:
                face = bm.faces.new((a, b, c, d))
            strip.append((face, i, j))
    return strip


def build_fan(bm, inner, outer, rot_segs, disc_segs, use_slice, angle_from, angle_to, half_x, half_y,
              use_ngon=False):
    """Radial build. With inner radius 0 the center collapses into triangle fans,
    or is closed with a single n-gon when use_ngon is set."""
    stretched = half_x > EPS or half_y > EPS

    straight_counts = None
    if stretched:
        corner_segs = max(1, round(rot_segs / 4))
        cols, closed, straight_counts = rounded_columns(corner_segs, half_x, half_y, (inner + outer) * 0.5)
    else:
        cols, closed = disc_columns(rot_segs, use_slice, angle_from, angle_to)

    def key_of(x, y):
        return (round(x, 5), round(y, 5))

    ngon_center = use_ngon and inner < EPS

    shared = {}
    rings = []
    for i in range(1 if ngon_center else 0, disc_segs + 1):
        r = inner + (outer - inner) * i / disc_segs
        ring = []
        if r < EPS:
            # Zero radius: collapse coincident points so corners/centre become triangle fans.
            for (a, ox, oy) in cols:
                key = key_of(ox, oy)
                vert = shared.get(key)
                if vert is None:
                    vert = bm.verts.new((ox, oy, 0.0))
                    shared[key] = vert
                ring.append(vert)
        else:
            for (a, ox, oy) in cols:
                ring.append(bm.verts.new((r * math.cos(a) + ox, r * math.sin(a) + oy, 0.0)))
        rings.append(ring)

    strip = connect_rings(bm, rings, closed)
    center_faces = []

    # N-gon center: close the innermost loop with one face (a wedge for slices).
    if ngon_center:
        if closed:
            center_faces.append(bm.faces.new(rings[0]))
        else:
            center = bm.verts.new((0.0, 0.0, 0.0))
            center_faces.append(bm.faces.new([center] + rings[0]))

    # Solid rounded rectangle: fill the central rectangle with a quad grid that
    # lines up with the straight-section edges.
    if shared and straight_counts and half_x > EPS and half_y > EPS:
        count_x, count_y = straight_counts
        grid = []
        for gi in range(count_x + 1):
            x = -half_x + 2.0 * half_x * gi / count_x
            column = []
            for gk in range(count_y + 1):
                y = -half_y + 2.0 * half_y * gk / count_y
                key = key_of(x, y)
                vert = shared.get(key)
                if vert is None:
                    vert = bm.verts.new((x, y, 0.0))
                    shared[key] = vert
                column.append(vert)
            grid.append(column)
        for gi in range(count_x):
            for gk in range(count_y):
                center_faces.append(bm.faces.new(
                    (grid[gi][gk], grid[gi + 1][gk], grid[gi + 1][gk + 1], grid[gi][gk + 1])))

    return BuildResult(rings, closed, strip, center_faces)


def axis_coords(half_len, core, half_corner, straight_count):
    """Grid coordinates along one axis: corner zone, straight zone, corner zone."""
    coords = [-(half_len + core) + core * i / half_corner for i in range(half_corner + 1)]
    coords += [-half_len + 2.0 * half_len * t / straight_count for t in range(1, straight_count + 1)]
    coords += [half_len + core * i / half_corner for i in range(1, half_corner + 1)]
    return coords


def build_grid(bm, outer, rot_segs, disc_segs, half_x, half_y, core_size):
    """All-quad solid build: a rectangular quad grid in the middle, surrounded by
    concentric loops that follow the outer shape."""
    corner_segs = max(2, 2 * round(rot_segs / 8))
    half_corner = corner_segs // 2

    cols, closed, (count_x, count_y) = rounded_columns(corner_segs, half_x, half_y, outer * 0.5)

    core = max(0.05, min(core_size, 0.95)) * outer / SQRT2

    xs = axis_coords(half_x, core, half_corner, count_x)
    ys = axis_coords(half_y, core, half_corner, count_y)
    nx = len(xs) - 1
    ny = len(ys) - 1

    grid = [[bm.verts.new((x, y, 0.0)) for y in ys] for x in xs]
    center_faces = []
    for i in range(nx):
        for j in range(ny):
            center_faces.append(bm.faces.new(
                (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])))

    # Walk the grid perimeter in the same order as the columns.
    up, down, left, right = (0, 1), (0, -1), (-1, 0), (1, 0)
    steps = (
        [up] * half_corner + [left] * half_corner      # corner 1
        + [left] * count_x                              # top
        + [left] * half_corner + [down] * half_corner   # corner 2
        + [down] * count_y                              # left
        + [down] * half_corner + [right] * half_corner  # corner 3
        + [right] * count_x                             # bottom
        + [right] * half_corner + [up] * half_corner    # corner 4
        + [up] * count_y                                # right
    )
    gi, gj = nx, half_corner + count_y
    path = []
    for (di, dj) in steps:
        path.append((gi, gj))
        gi += di
        gj += dj

    ring0 = [grid[i][j] for (i, j) in path]
    rings = [ring0]
    for s in range(1, disc_segs + 1):
        t = s / disc_segs
        ring = []
        for (a, ox, oy), (i, j) in zip(cols, path):
            px = outer * math.cos(a) + ox
            py = outer * math.sin(a) + oy
            gx = xs[i]
            gy = ys[j]
            ring.append(bm.verts.new((gx + (px - gx) * t, gy + (py - gy) * t, 0.0)))
        rings.append(ring)

    strip = connect_rings(bm, rings, closed)
    return BuildResult(rings, closed, strip, center_faces)


# ---------------------------------------------------------------------------
# UVs
# ---------------------------------------------------------------------------

def planar_uv_map(faces, outer, half_x, half_y):
    """Top-down projection fitted to 0-1. Returns {face: {vert: (u, v)}}."""
    scale = 0.5 / max(outer + half_x, outer + half_y)
    result = {}
    for face in faces:
        result[face] = {v: (0.5 + v.co[0] * scale, 0.5 + v.co[1] * scale) for v in face.verts}
    return result


def ring_is_degenerate(ring, closed):
    n = len(ring)
    count = n if closed else n - 1
    return any(ring[j] is ring[(j + 1) % n] for j in range(count))


class RadialLayout:
    """Which part of a BuildResult becomes the radial strip. A collapsed innermost
    ring (a Fan center) cannot be unrolled without gaps, so the faces touching it
    join the planar center island instead."""

    def __init__(self, result):
        rings = result.rings
        start = 1 if ring_is_degenerate(rings[0], result.closed) else 0
        self.closed = result.closed
        self.center_faces = list(result.center_faces)
        self.center_faces += [f for (f, i, j) in result.strip_faces if i < start]
        if len(rings) - start >= 2:
            self.rings = rings[start:]
            self.strip_faces = [(f, i - start, j) for (f, i, j) in result.strip_faces if i >= start]
        else:
            self.rings = []
            self.strip_faces = []


def strip_columns(layout):
    """U position (0-1, counter-clockwise) for each column, by arc length averaged
    across rings, plus the strip's length-to-width ratio."""
    rings = layout.rings
    n = len(rings[0])
    seg_count = n if layout.closed else n - 1

    acc = [0.0] * n
    perimeters = []
    for ring in rings:
        segs = [math.dist(ring[j].co, ring[(j + 1) % n].co) for j in range(seg_count)]
        total = sum(segs)
        if total <= EPS:
            continue
        perimeters.append(total)
        running = 0.0
        for j in range(n):
            acc[j] += running / total
            if j < seg_count:
                running += segs[j]

    if perimeters:
        us = [a / len(perimeters) for a in acc]
    else:
        us = [j / max(1, seg_count) for j in range(n)]

    radial = sum(math.dist(rings[-1][j].co, rings[0][j].co) for j in range(n)) / n
    ratio = (sum(perimeters) / len(perimeters)) / radial if perimeters and radial > EPS else 0.0
    return us, ratio


def radial_uv_map(layout, keep_proportions, whole_repeats):
    """Unroll the strip: U runs clockwise around the shape (cut at the start
    column), V runs from the inner ring (0) to the outer ring (1). Center faces get
    their own planar island above the strip.
    Returns ({face: {vert: (u, v)}}, strip_ratio)."""
    uv = {}
    ratio = 0.0

    if layout.strip_faces:
        rings = layout.rings
        n = len(rings[0])
        ring_count = len(rings)
        us, ratio = strip_columns(layout)

        u_end = 1.0
        if keep_proportions and ratio > EPS:
            u_end = max(1, round(ratio)) if whole_repeats else ratio
            us = [u * u_end for u in us]

        # U runs clockwise (like lettering around a coin) so that, with V pointing
        # outward, the strip is not mirrored.
        us = [u_end - u for u in us]
        vs = [i / (ring_count - 1) for i in range(ring_count)]

        for face, i, j in layout.strip_faces:
            j2 = j + 1
            u1 = us[j]
            u2 = us[j2] if j2 < n else 0.0
            a = rings[i][j]
            b = rings[i + 1][j]
            c = rings[i + 1][j2 % n]
            d = rings[i][j2 % n]
            uv[face] = {a: (u1, vs[i]), b: (u1, vs[i + 1]), c: (u2, vs[i + 1]), d: (u2, vs[i])}

    # Center island: planar, fitted into a unit square above the strip (or in
    # the 0-1 square when there is no strip, e.g. a solid single-segment disc).
    if layout.center_faces:
        verts = {v for f in layout.center_faces for v in f.verts}
        min_x = min(v.co[0] for v in verts)
        max_x = max(v.co[0] for v in verts)
        min_y = min(v.co[1] for v in verts)
        max_y = max(v.co[1] for v in verts)
        size = max(max_x - min_x, max_y - min_y, EPS)
        v_offset = 1.0 + CENTER_ISLAND_GAP if layout.strip_faces else 0.0
        for face in layout.center_faces:
            uv[face] = {
                v: ((v.co[0] - min_x) / size, v_offset + (v.co[1] - min_y) / size)
                for v in face.verts
            }

    return uv, ratio


def mark_radial_seams(bm, layout):
    """Mark the cut where the strip wraps, and the border of the center island."""
    if not layout.strip_faces:
        return
    rings = layout.rings
    n = len(rings[0])

    def seam(v1, v2):
        if v1 is v2:
            return
        edge = bm.edges.get((v1, v2))
        if edge is not None:
            edge.seam = True

    if layout.closed:
        for i in range(len(rings) - 1):
            seam(rings[i][0], rings[i + 1][0])

    if layout.center_faces:
        ring0 = rings[0]
        count = n if layout.closed else n - 1
        for j in range(count):
            seam(ring0[j], ring0[(j + 1) % n])


def write_uvs(bm, uv_map):
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for face, by_vert in uv_map.items():
        for loop in face.loops:
            loop[uv_layer].uv = by_vert[loop.vert]


# ---------------------------------------------------------------------------
# Main entry
# ---------------------------------------------------------------------------

def build_disc(bm, inner, outer, rot_segs, disc_segs, use_slice, angle_from, angle_to,
               extend_x, extend_y, center_fill, core_size, uv_mode, keep_proportions, whole_repeats):
    """Build the disc in local XY (normal +Z) into the given bmesh.
    center_fill is 'FAN', 'NGON' or 'GRID' (only used when inner radius is 0;
    'GRID' falls back to 'FAN' when slicing). uv_mode is 'NONE', 'PLANAR' or 'RADIAL'.
    Returns (uv_map or None, strip_ratio); strip_ratio is 0 unless radial UVs
    produced a strip."""
    inner = max(0.0, min(inner, outer - EPS))
    half_x = max(0.0, extend_x) * 0.5
    half_y = max(0.0, extend_y) * 0.5
    stretched = half_x > EPS or half_y > EPS
    use_slice = use_slice and not stretched
    use_grid = center_fill == 'GRID' and inner < EPS and not use_slice

    if use_grid:
        result = build_grid(bm, outer, rot_segs, disc_segs, half_x, half_y, core_size)
    else:
        result = build_fan(bm, inner, outer, rot_segs, disc_segs, use_slice, angle_from, angle_to,
                           half_x, half_y, use_ngon=center_fill == 'NGON')

    ratio = 0.0
    if uv_mode == 'PLANAR':
        faces = [f for (f, i, j) in result.strip_faces] + result.center_faces
        uv_map = planar_uv_map(faces, outer, half_x, half_y)
    elif uv_mode == 'RADIAL':
        layout = RadialLayout(result)
        uv_map, ratio = radial_uv_map(layout, keep_proportions, whole_repeats)
        mark_radial_seams(bm, layout)
    else:
        return None, ratio

    write_uvs(bm, uv_map)
    return uv_map, ratio


# ---------------------------------------------------------------------------
# Operator
# ---------------------------------------------------------------------------

class MESH_OT_primitive_discplus_add(bpy.types.Operator, AddObjectHelper):
    """Add a disc, ring, track or rounded-rectangle mesh with optional quad-grid center fill"""
    bl_idname = "mesh.primitive_discplus_add"
    bl_label = "Add Disc+"
    bl_options = {'REGISTER', 'UNDO'}

    inner_radius: FloatProperty(
        name="Inner Radius",
        description="Radius of the hole in the center (0 for a solid disc)",
        default=0.0,
        min=0.0,
        soft_max=100.0,
        subtype='DISTANCE',
        unit='LENGTH',
    )
    outer_radius: FloatProperty(
        name="Outer Radius",
        description="Outer radius of the disc",
        default=1.0,
        min=0.0001,
        soft_max=100.0,
        subtype='DISTANCE',
        unit='LENGTH',
    )
    disc_segments: IntProperty(
        name="Disc Segments",
        description="Number of rings from inner to outer radius (with Quad Grid: loops around the grid)",
        default=1,
        min=1,
        soft_max=64,
    )
    rotation_segments: IntProperty(
        name="Rotation Segments",
        description="Number of segments around the disc. Rounded to a multiple of 4 when an Extend "
                    "value is set, and to a multiple of 8 with Quad Grid center fill",
        default=32,
        min=3,
        soft_max=256,
    )
    extend_x: FloatProperty(
        name="Extend X",
        description="Adds a straight section along X; 0 keeps a round disc",
        default=0.0,
        min=0.0,
        soft_max=100.0,
        subtype='DISTANCE',
        unit='LENGTH',
    )
    extend_y: FloatProperty(
        name="Extend Y",
        description="Adds a straight section along Y; 0 keeps a round disc",
        default=0.0,
        min=0.0,
        soft_max=100.0,
        subtype='DISTANCE',
        unit='LENGTH',
    )
    center_fill: EnumProperty(
        name="Center Fill",
        description="How the center is built when Inner Radius is 0",
        items=(
            ('FAN', "Fan", "Triangle fans at the center"),
            ('NGON', "N-gon", "A single face closes the center"),
            ('GRID', "Quad Grid", "All quads: a grid in the middle with loops following the outer shape "
                                  "(uses Fan when Slice is on)"),
        ),
        default='FAN',
    )
    core_size: FloatProperty(
        name="Core Size",
        description="Size of the center grid relative to the outer radius",
        default=0.55,
        min=0.05,
        max=0.95,
        subtype='FACTOR',
    )
    orientation: EnumProperty(
        name="Orientation",
        description="Direction the disc faces",
        items=(
            ('PX', "+X", ""),
            ('NX', "-X", ""),
            ('PY', "+Y", ""),
            ('NY', "-Y", ""),
            ('PZ', "+Z", ""),
            ('NZ', "-Z", ""),
        ),
        default='PZ',
    )
    use_slice: BoolProperty(
        name="Slice",
        description="Create only part of the disc (unavailable when an Extend value is set)",
        default=False,
    )
    slice_from: FloatProperty(
        name="From",
        description="Start angle of the slice",
        default=0.0,
        subtype='ANGLE',
    )
    slice_to: FloatProperty(
        name="To",
        description="End angle of the slice",
        default=math.pi,
        subtype='ANGLE',
    )
    uv_mode: EnumProperty(
        name="UVs",
        description="UV map to generate",
        items=(
            ('NONE', "None", "No UV map"),
            ('PLANAR', "Planar", "Top-down projection fitted to the 0-1 UV square"),
            ('RADIAL', "Radial", "Unrolls the rings into a strip: U runs clockwise around the shape, "
                                 "V from inner to outer edge. Solid centers get their own island"),
        ),
        default='PLANAR',
    )
    keep_proportions: BoolProperty(
        name="Keep Proportions",
        description="Scale U to the real length around the shape so square textures stay square "
                    "and tile, instead of fitting once around in 0-1",
        default=False,
    )
    whole_repeats: BoolProperty(
        name="Whole Repeats",
        description="Round to a whole number of repeats so a tiling texture meets cleanly at the seam",
        default=True,
    )
    strip_ratio: FloatProperty(
        name="Strip Ratio",
        description="Length-to-width ratio of the radial UV strip (read-only, set when the disc is built)",
        default=0.0,
        options={'HIDDEN', 'SKIP_SAVE'},
    )

    def _stretched(self):
        return self.extend_x > EPS or self.extend_y > EPS

    def _slicing(self):
        return self.use_slice and not self._stretched()

    def _fill_available(self):
        return self.inner_radius < EPS

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        col = layout.column(align=True)
        col.prop(self, "inner_radius")
        col.prop(self, "outer_radius")

        col = layout.column(align=True)
        col.prop(self, "disc_segments")
        col.prop(self, "rotation_segments")

        col = layout.column(align=True)
        col.prop(self, "extend_x")
        col.prop(self, "extend_y")

        col = layout.column(align=True)
        col.enabled = self._fill_available()
        col.prop(self, "center_fill")
        sub = col.column(align=True)
        sub.active = self.center_fill == 'GRID' and not self._slicing()
        sub.prop(self, "core_size")

        layout.prop(self, "orientation")

        col = layout.column(align=True)
        col.enabled = not self._stretched()
        col.prop(self, "use_slice")
        sub = col.column(align=True)
        sub.active = self.use_slice
        sub.prop(self, "slice_from")
        sub.prop(self, "slice_to")

        col = layout.column(align=True)
        col.prop(self, "uv_mode")
        if self.uv_mode == 'RADIAL':
            col.prop(self, "keep_proportions")
            sub = col.column(align=True)
            sub.active = self.keep_proportions
            sub.prop(self, "whole_repeats")
            row = col.row()
            row.alignment = 'RIGHT'
            if self.strip_ratio > EPS:
                text = "Strip ratio  %.1f : 1" % self.strip_ratio
                if self.keep_proportions:
                    repeats = max(1, round(self.strip_ratio)) if self.whole_repeats else self.strip_ratio
                    text += "  (%s repeats)" % (repeats if self.whole_repeats else "%.2f" % repeats)
                row.label(text=text)
            else:
                row.label(text="No ring strip: planar island only")

        layout.separator()
        layout.prop(self, "align")
        layout.prop(self, "location")
        layout.prop(self, "rotation")

    def execute(self, context):
        mesh = bpy.data.meshes.new("Disc")
        bm = bmesh.new()
        try:
            uv_map, self.strip_ratio = build_disc(
                bm,
                self.inner_radius,
                self.outer_radius,
                self.rotation_segments,
                self.disc_segments,
                self.use_slice,
                self.slice_from,
                self.slice_to,
                self.extend_x,
                self.extend_y,
                self.center_fill,
                self.core_size,
                self.uv_mode,
                self.keep_proportions,
                self.whole_repeats,
            )
            bmesh.ops.transform(bm, matrix=ORIENTATION_MATRICES[self.orientation], verts=bm.verts)
            bm.to_mesh(mesh)
        finally:
            bm.free()
        mesh.update()

        object_data_add(context, mesh, operator=self)
        return {'FINISHED'}


def menu_func(self, context):
    self.layout.operator(MESH_OT_primitive_discplus_add.bl_idname, text="Disc+", icon='MESH_CIRCLE')


def register():
    bpy.utils.register_class(MESH_OT_primitive_discplus_add)
    bpy.types.VIEW3D_MT_mesh_add.append(menu_func)


def unregister():
    bpy.types.VIEW3D_MT_mesh_add.remove(menu_func)
    bpy.utils.unregister_class(MESH_OT_primitive_discplus_add)


if __name__ == "__main__":
    register()
