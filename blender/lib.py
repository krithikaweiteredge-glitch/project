# Shared helpers for building the component models in Blender.
# Everything is authored in the site's three.js frame (y up, x forward) and turned into Blender's z-up frame as it is
# made, so the exported glTF (y up) comes out in exactly the coordinates written here.
import bpy, bmesh, math
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix, Euler

T = Matrix.Rotation(pi / 2, 4, 'X')          # three.js (x, y, z) -> Blender (x, -z, y)
TAU = 2 * pi


def srgb(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


# name: (colour, metallic, roughness, extras)
# metalness stays below 1 on structural metals: the site's studio is mostly dark, so a pure mirror would read black
LIB = {
    'alu': ('#c3c9d0', .7, .36, {}), 'alu_dark': ('#8d949c', .65, .45, {}), 'polish': ('#e6e9ed', 1, .1, {}),
    'steel': ('#cdd2d8', .85, .26, {}), 'chrome': ('#f0f2f5', 1, .05, {}), 'cast': ('#9a9fa5', .45, .6, {}),
    'case_paint': ('#9ba1a7', .3, .5, {}), 'dark': ('#2c3138', .6, .45, {}), 'black': ('#18191c', .2, .55, {}),
    'anod_black': ('#1d2025', .7, .35, {}), 'anod_red': ('#b3262b', .8, .3, {}), 'anod_blue': ('#1f5cc8', .8, .3, {}),
    'copper': ('#c06a38', 1, .25, {'coat': .7}), 'copper_bare': ('#c87a45', 1, .3, {}), 'brass': ('#c8a04a', 1, .3, {}),
    'titan': ('#b3b9c0', .6, .34, {}), 'hot': ('#94745a', .55, .45, {}), 'inconel': ('#a08b77', .55, .42, {}),
    'tbc': ('#d8d0bf', .1, .6, {}), 'rubber': ('#141517', 0, .85, {}), 'pcb': ('#0d5a35', .05, .35, {'coat': .6}),
    'chip': ('#141619', .1, .45, {}), 'solder': ('#cfd3d6', 1, .3, {}), 'cell': ('#1f5aa3', 0, .3, {'coat': .8}),
    'nickel': ('#c9cdd1', .8, .3, {}), 'carbon': ('#1c1e21', .2, .28, {'coat': .8}), 'composite': ('#454b53', .1, .45, {}),
    'paint_white': ('#e8ebee', 0, .35, {}), 'paint_yellow': ('#e3b21c', 0, .4, {}), 'paint_grey': ('#a9b0b8', .1, .45, {}),
    'primer': ('#8a9a5b', .1, .6, {}), 'ceramic': ('#efede6', 0, .3, {}), 'plastic_yellow': ('#e8b40e', 0, .4, {}),
    'wire_red': ('#c0262d', 0, .45, {}), 'wire_black': ('#1a1a1a', 0, .5, {}), 'wire_blue': ('#2563eb', 0, .45, {}),
    'wire_yellow': ('#eab308', 0, .45, {}), 'wire_white': ('#e5e7eb', 0, .45, {}), 'wire_green': ('#16a34a', 0, .45, {}),
    'olive': ('#5f5e3a', .7, .45, {}), 'fishpaper': ('#c8b47e', 0, .7, {}), 'ferrite': ('#2a2a2c', .2, .7, {}),
    'magnet': ('#b8bec5', .8, .3, {}), 'lamination': ('#5b6168', .8, .45, {}), 'kapton': ('#c98a1d', 0, .3, {}),
    'ptfe': ('#ebe7d9', 0, .5, {}), 'brake': ('#3b3734', .3, .7, {}),
    'shell': ('#cfd6de', .6, .25, {'alpha': .16}), 'glass': ('#a9c8e6', 0, .05, {'alpha': .28}),
    'oil': ('#c98d1e', 0, .15, {'alpha': .55}), 'fuel': ('#d9a441', 0, .2, {'alpha': .6}),
    'flame': ('#ff7a2e', 0, 1, {'emit': '#ff7a2e', 'strength': 2.2}), 'spark': ('#9fdcff', 0, 1, {'emit': '#9fdcff', 'strength': 6}),
    'led_g': ('#34d399', 0, 1, {'emit': '#34d399', 'strength': 5}), 'led_a': ('#fbbf24', 0, 1, {'emit': '#fbbf24', 'strength': 5}),
}
MATS = {}


def mat(key):
    if key in MATS:
        return MATS[key]
    col, me, ro, ex = LIB[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*srgb(col), 1)
    b.inputs['Metallic'].default_value = me
    b.inputs['Roughness'].default_value = ro
    if 'coat' in ex:
        b.inputs['Coat Weight'].default_value = ex['coat']
    if 'alpha' in ex:
        b.inputs['Alpha'].default_value = ex['alpha']
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    if 'emit' in ex:
        b.inputs['Emission Color'].default_value = (*srgb(ex['emit']), 1)
        b.inputs['Emission Strength'].default_value = ex['strength']
        m['glow'] = 1
    MATS[key] = m
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


# ---------------------------------------------------------------- bmesh building blocks (three.js frame)
def to_axis(bm, axis):
    if axis == 'x':
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(pi / 2, 4, 'Y'), verts=bm.verts)
    elif axis == 'y':
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(-pi / 2, 4, 'X'), verts=bm.verts)
    return bm


def tf(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    M = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    if scale:
        M = M @ Matrix.Diagonal((*scale, 1))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return bm


def rot_about(bm, axis, a):
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(a, 4, axis.upper()), verts=bm.verts)
    return bm


def add(dst, src):
    me = bpy.data.meshes.new('_t')
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)
    return dst


def merge(items):
    bm = bmesh.new()
    for s in items:
        add(bm, s)
    return bm


def lathe(prof, axis='x', seg=48, a0=0.0, a1=TAU, close=False):
    """revolve a (along-axis, radius) profile around an axis; a0..a1 < 2pi gives a cut-away"""
    bm = bmesh.new()
    vs = [bm.verts.new((r * cos(a0), r * sin(a0), z)) for z, r in prof]
    geom = list(vs)
    for i in range(len(vs) - 1):
        geom.append(bm.edges.new((vs[i], vs[i + 1])))
    if close:
        geom.append(bm.edges.new((vs[-1], vs[0])))
    full = abs((a1 - a0) - TAU) < 1e-4
    if close and not full:     # a cut-away: spin the profile as a face, so both cut ends come out capped
        geom.append(bm.faces.new(vs))
    bmesh.ops.spin(bm, geom=geom, cent=(0, 0, 0), axis=(0, 0, 1), angle=a1 - a0, steps=seg, use_merge=full)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    to_axis(bm, axis)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cyl(r, h, axis='y', seg=32, r2=None, a0=0.0, a1=TAU):
    r2 = r if r2 is None else r2
    return lathe([(-h / 2, 0), (-h / 2, r), (h / 2, r2), (h / 2, 0)], axis, seg, a0, a1)


def tube(ro, ri, h, axis='y', seg=40, a0=0.0, a1=TAU):
    return lathe([(-h / 2, ri), (-h / 2, ro), (h / 2, ro), (h / 2, ri)], axis, seg, a0, a1, close=True)


def torus(R, r, axis='y', seg=48, rseg=12, a0=0.0, a1=TAU):
    prof = [(r * sin(t * TAU / rseg), R + r * cos(t * TAU / rseg)) for t in range(rseg)]
    return lathe(prof, axis, seg, a0, a1, close=True)


def box(sx, sy, sz, loc=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    return tf(bm, loc, rot)


def sphere(r, seg=16, loc=(0, 0, 0), scale=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(4, seg // 2), radius=r)
    return tf(bm, loc, (0, 0, 0), scale)


def prism(pts, h, plane='xy'):
    """a flat polygon (2D points) extruded by h, centred; plane names the polygon's plane"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -h / 2)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, h), verts=nv)
    if plane == 'xz':      # polygon in x-z, extruded along y
        bmesh.ops.transform(bm, matrix=Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), verts=bm.verts)
    elif plane == 'yz':    # polygon in y-z, extruded along x
        bmesh.ops.transform(bm, matrix=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def annulus_prism(outer, inner, h, axis='z'):
    """a ring-shaped plate: outer and inner outlines with the same number of points, extruded by h along axis"""
    bm = bmesh.new()
    n = len(outer)
    lay = []
    for z in (-h / 2, h / 2):
        lay.append(([bm.verts.new((x, y, z)) for x, y in outer], [bm.verts.new((x, y, z)) for x, y in inner]))
    (o0, i0), (o1, i1) = lay
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((o0[k], o0[j], i0[j], i0[k]))
        bm.faces.new((o1[k], i1[k], i1[j], o1[j]))
        bm.faces.new((o0[k], o1[k], o1[j], o0[j]))
        bm.faces.new((i0[k], i0[j], i1[j], i1[k]))
    if axis == 'x':
        to_axis(bm, 'x')
    elif axis == 'y':
        to_axis(bm, 'y')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def gear(teeth, module, width, bore, axis='z', phase=0.0):
    """a spur gear with trapezoidal, rounded teeth; returns (bmesh, pitch radius)"""
    rp = module * teeth / 2
    ra, rr = rp + module, rp - 1.25 * module
    per = 10
    outer, inner = [], []
    for t in range(teeth):
        for k in range(per):
            f = k / per
            # tooth centred on f = 0.5: root 0-.18, flank .18-.38, tip .38-.62, flank .62-.82, root .82-1
            if f < .18 or f >= .82:
                r = rr
            elif f < .38:
                s = (f - .18) / .2; r = rr + (ra - rr) * (s ** .8)
            elif f < .62:
                r = ra
            else:
                s = (.82 - f) / .2; r = rr + (ra - rr) * (s ** .8)
            a = (t + f - .5) * TAU / teeth + phase
            outer.append((r * cos(a), r * sin(a)))
            inner.append((bore * cos(a), bore * sin(a)))
    return annulus_prism(outer, inner, width, axis), rp


def airfoil(n=10, t=0.12, camber=0.04):
    xs = [(1 - cos(pi * i / n)) / 2 for i in range(n + 1)]
    yt = lambda x: 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    p = 0.4
    yc = lambda x: camber / p ** 2 * (2 * p * x - x * x) if x < p else camber / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x * x)
    up = [(x, yc(x) + yt(x)) for x in reversed(xs)]
    lo = [(x, yc(x) - yt(x)) for x in xs[1:-1]]
    return up + lo


def blade(r0, r1, c0, c1, tw0, tw1, t0=0.1, t1=None, camber=0.04, ns=6, n=8, sweep=0.0, lean=0.0):
    """an aerofoil blade lofted from root (r0) to tip (r1) along +y; chord along x, thickness along z;
    twist turns the chord about the span (degrees)"""
    t1 = t0 if t1 is None else t1
    bm = bmesh.new()
    rings = []
    for j in range(ns + 1):
        s = j / ns
        r, c, tw, th = r0 + (r1 - r0) * s, c0 + (c1 - c0) * s, radians(tw0 + (tw1 - tw0) * s), t0 + (t1 - t0) * s
        sec = airfoil(n, th, camber)
        ring = []
        for x, y in sec:
            px, pz = (x - 0.4) * c, y * c
            ring.append(bm.verts.new((px * cos(tw) - pz * sin(tw) + sweep * s * s, r, px * sin(tw) + pz * cos(tw) + lean * s * s)))
        rings.append(ring)
    m = len(rings[0])
    for j in range(ns):
        for i in range(m):
            k = (i + 1) % m
            bm.faces.new((rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def blade_row(count, axis, at, r0, r1, c0, c1, tw0, tw1, **kw):
    """n blades around an axis ('x' or 'y'), at position `at` along it"""
    out = bmesh.new()
    for i in range(count):
        b = blade(r0, r1, c0, c1, tw0, tw1, **kw)
        a = i * TAU / count
        if axis == 'x':                   # chord along x already; span from y around x
            rot_about(b, 'x', a)
            tf(b, (at, 0, 0))
        else:                             # axis y: span along x, chord along z, thickness along y
            bmesh.ops.transform(b, matrix=Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))), verts=b.verts)
            rot_about(b, 'y', a)
            tf(b, (0, at, 0))
        add(out, b)
    return out


def ring_of(n, fn, a0=0.0, a1=TAU, full=True):
    out = bmesh.new()
    for i in range(n):
        a = a0 + (a1 - a0) * (i / n if full else i / max(1, n - 1))
        add(out, fn(a, i))
    return out


def bolts(n, R, axis, at, r=0.018, h=0.016, a0=0.0, a1=TAU, full=True, face=1):
    """hex bolt heads in a circle around an axis, facing along +axis (or -axis with face=-1)"""
    def one(a, i):
        b = cyl(r, h, axis, 6)
        if axis == 'x':
            tf(b, (at + face * h / 2, R * sin(a), -R * cos(a)))
        elif axis == 'y':
            tf(b, (R * cos(a), at + face * h / 2, -R * sin(a)))
        else:
            tf(b, (R * cos(a), R * sin(a), at + face * h / 2))
        return b
    return ring_of(n, one, a0, a1, full)


def rod(p, q, r, seg=16, r2=None):
    """a cylinder from point p to point q"""
    p, q = Vector(p), Vector(q)
    d = q - p
    b = cyl(r, d.length, 'y', seg, r2)
    M = Matrix.Translation((p + q) / 2) @ d.to_track_quat('Y', 'Z').to_matrix().to_4x4()
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    return b


def place(bm, axis, at, R, a):
    """put a piece made at the origin onto a circle of radius R around an axis (same angle convention as lathe)"""
    if axis == 'x':
        return tf(bm, (at, R * sin(a), -R * cos(a)))
    if axis == 'y':
        return tf(bm, (R * cos(a), at, -R * sin(a)))
    return tf(bm, (R * cos(a), R * sin(a), at))


# ---------------------------------------------------------------- objects
def _finish_mesh(me, m, parent, sub, smooth, props, name):
    for p in me.polygons:
        p.use_smooth = True
    if smooth is not None:
        try:
            me.set_sharp_from_angle(angle=radians(smooth))
        except Exception:
            pass
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.clear()
    me.materials.append(mat(m))
    if parent:
        o.parent = parent
    if sub:
        o['sub'] = sub
    for k, v in props.items():
        o[k] = v
    return o


def obj(bm, m, parent=None, sub=None, smooth=40, bevel=0.0, bseg=2, name='part', **props):
    bmesh.ops.transform(bm, matrix=T, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = _finish_mesh(me, m, parent, sub, smooth, props, name)
    if not bevel and smooth is not None and len(me.vertices) < 2500 and m not in ('shell', 'glass', 'fuel', 'oil'):
        bevel, bseg = 0.0025, 1          # machined parts are never razor-edged: a fine chamfer catches the light
    if bevel:
        md = o.modifiers.new('bevel', 'BEVEL')
        md.width = bevel
        md.segments = bseg
        md.limit_method = 'ANGLE'
        md.angle_limit = radians(50)
        md.harden_normals = True         # flat faces stay flat next to the chamfer: crisp, even shading
    return o


def grp(loc=(0, 0, 0), parent=None, name='group', **props):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = T @ Vector(loc)
    if parent:
        e.parent = parent
    for k, v in props.items():
        e[k] = v
    return e


def pipe(pts, r, m, parent=None, sub=None, closed=False, res=8, bres=3, kind='BEZIER', name='pipe', **props):
    """a tube swept along a smooth path; pts may also be a list of paths (one object, many tubes)"""
    paths = pts if isinstance(pts[0][0], (list, tuple)) else [pts]
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = bres
    cu.use_fill_caps = not closed
    cu.resolution_u = res
    for pts in paths:
        if kind == 'BEZIER':
            sp = cu.splines.new('BEZIER')
            sp.bezier_points.add(len(pts) - 1)
            for bp, p in zip(sp.bezier_points, pts):
                bp.co = T @ Vector(p)
                bp.handle_left_type = bp.handle_right_type = 'AUTO'
        else:
            sp = cu.splines.new('POLY')
            sp.points.add(len(pts) - 1)
            for bp, p in zip(sp.points, pts):
                bp.co = (*(T @ Vector(p)), 1)
        sp.use_cyclic_u = closed
    co = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(co)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(co.evaluated_get(dg))
    bpy.data.objects.remove(co)
    bpy.data.curves.remove(cu)
    return _finish_mesh(me, m, parent, sub, None, props, name)


def cut(o, cutter):
    """boolean difference with a cutter bmesh (same frame as o's geometry), applied at once"""
    bmesh.ops.transform(cutter, matrix=T, verts=cutter.verts)
    cme = bpy.data.meshes.new('cut')
    cutter.to_mesh(cme)
    cutter.free()
    co = bpy.data.objects.new('cut', cme)
    bpy.context.scene.collection.objects.link(co)
    co.parent = o.parent
    md = o.modifiers.new('bool', 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = co
    md.solver = 'EXACT'
    bpy.context.view_layer.update()
    md2 = o.modifiers[0]
    if md2 != md:            # keep the boolean first so a bevel still rounds the outside
        with bpy.context.temp_override(object=o):
            bpy.ops.object.modifier_move_to_index(modifier=md.name, index=0)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    old = o.data
    o.data = me
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(co)
    bpy.data.meshes.remove(cme)
    return o


def finalize():
    """apply modifiers, then merge pieces that share a parent, a material and a sub-part (fewer draw calls)"""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.modifiers]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        o.data = me
    groups = {}
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        if o.get('solo'):
            continue
        key = (o.parent.name if o.parent else '', o.active_material.name, o.get('sub', ''))
        groups.setdefault(key, []).append(o)
    for objs in groups.values():
        if len(objs) < 2:
            continue
        with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.name = (o.get('sub') or o.active_material.name).replace(' ', '_')


def export(path):
    finalize()
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_extras=True, export_apply=True, export_yup=True,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                              export_draco_position_quantization=14, export_draco_normal_quantization=10,
                              export_cameras=False, export_lights=False)
