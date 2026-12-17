# The component models. Each builder makes one model in the current (empty) Blender scene, in the site's frame
# (y up, about 2.2 units across, centred), and returns its labels: [sub-part key, label text, [x, y, z]].
#
# Tags the site reads (glTF extras):
#   sub      a monitored sub-part, tinted by its health ("a|b" = the first of these the part reports)
#   spin     "axis:rad/s"                 a rotating group
#   osc      "axis:amp:rad/s:phase"       a group sliding back and forth about where it is
#   wobble   "amp:rad/s"                  a swashplate tilting round
#   flicker  phase                        a flame
#   spark    phase                        a spark plug firing with the crank
from lib import *

LO, HI = pi, TAU          # cut-aways keep the lower half (the top is opened up to show the inside)


def bearing(axis, at, ri, ro, w, sub, parent=None, n=14):
    """a ball bearing: inner and outer race and the balls between them"""
    rm, rb = (ri + ro) / 2, (ro - ri) * 0.32
    obj(merge([tube(ri + (ro - ri) * 0.3, ri, w, axis), tube(ro, ro - (ro - ri) * 0.3, w, axis)]), 'steel', parent, sub)
    if axis == 'x':
        ball = lambda a, i: sphere(rb, 10, (at, rm * sin(a), -rm * cos(a)))
        obj(merge([tf(tube(ri + (ro - ri) * 0.3, ri, w, axis), (at, 0, 0)), tf(tube(ro, ro - (ro - ri) * 0.3, w, axis), (at, 0, 0))]), 'steel', parent, sub)
    elif axis == 'y':
        ball = lambda a, i: sphere(rb, 10, (rm * cos(a), at, -rm * sin(a)))
        obj(merge([tf(tube(ri + (ro - ri) * 0.3, ri, w, axis), (0, at, 0)), tf(tube(ro, ro - (ro - ri) * 0.3, w, axis), (0, at, 0))]), 'steel', parent, sub)
    else:
        ball = lambda a, i: sphere(rb, 10, (rm * cos(a), rm * sin(a), at))
        obj(merge([tf(tube(ri + (ro - ri) * 0.3, ri, w, axis), (0, 0, at)), tf(tube(ro, ro - (ro - ri) * 0.3, w, axis), (0, 0, at))]), 'steel', parent, sub)
    obj(ring_of(n, ball), 'chrome', parent, sub, smooth=None)


def _bearing(axis, at, ri, ro, w, sub, parent=None, n=14):
    rm, rb = (ri + ro) / 2, (ro - ri) * 0.32
    off = {'x': (at, 0, 0), 'y': (0, at, 0), 'z': (0, 0, at)}[axis]
    races = merge([tf(tube(ri + (ro - ri) * 0.3, ri, w, axis), off), tf(tube(ro, ro - (ro - ri) * 0.3, w, axis), off)])
    obj(races, 'steel', parent, sub)
    obj(ring_of(n, lambda a, i: place(sphere(rb, 10), axis, at, rm, a)), 'chrome', parent, sub, smooth=None)


bearing = _bearing


def flange(axis, at, r, w=0.02, h=0.025, nb=0, m='cast', parent=None, a0=LO, a1=HI, sub=None, full=False):
    """a bolted flange ring round a casing"""
    obj(tf(lathe([(-w / 2, r), (-w / 2, r + h), (w / 2, r + h), (w / 2, r)], axis, 64, a0, a1, close=True), (at, 0, 0) if axis == 'x' else (0, at, 0)), m, parent, sub)
    if nb:
        obj(bolts(nb, r + h * 0.55, axis, at + w / 2, 0.011, 0.01, a0, a1, full=full), 'steel', parent, sub)


# ======================================================================================== turbofan / APU
def turbofan(shaft=False):
    R = 0.32 if shaft else 0.45
    lp = grp(name='lp_spool', spin='x:6')
    hp = grp(name='hp_spool', spin='x:11')

    if not shaft:
        # fan case and intake lip, lower half; abradable liner over the blade tips
        obj(lathe([(1.12, R + 0.035), (1.09, R + 0.085), (1.0, R + 0.11), (0.8, R + 0.115), (0.62, R + 0.1), (0.52, R + 0.085),
                   (0.52, R + 0.045), (0.62, R + 0.03), (0.78, R + 0.012), (1.02, R + 0.012), (1.1, R + 0.025)], 'x', 72, LO, HI, close=True), 'case_paint', bevel=0.004)
        obj(lathe([(0.99, R + 0.006), (0.85, R + 0.006), (0.85, R + 0.013), (0.99, R + 0.013)], 'x', 72, LO, HI, close=True), 'paint_grey')
        for x in (0.98, 0.7):
            flange('x', x, R + 0.11, nb=24)
        # spinner
        obj(lathe([(1.25 - 0.3 * (k / 10), 0.145 * sin(k / 10 * pi / 2) ** 0.75) for k in range(11)] + [(0.86, 0.145), (0.86, 0)], 'x', 48), 'polish', lp, smooth=None)
        obj(bolts(12, 0.11, 'x', 0.955, 0.009, 0.006), 'steel', lp)
        # fan: wide-chord, twisted titanium blades on a dovetailed disc
        obj(blade_row(24, 'x', 0.91, 0.135, R - 0.004, 0.16, 0.25, 22, 62, t0=0.09, t1=0.035, camber=0.05, ns=8, n=10), 'titan', lp, 'fan')
        obj(lathe([(0.99, 0.06), (0.99, 0.14), (0.84, 0.14), (0.84, 0.06)], 'x', 48, close=True), 'titan', lp)
        # booster (low-pressure compressor) on the fan shaft
        obj(cyl(0.16, 0.24, 'x', 48, 0.18), 'titan', lp)
        for k, x in enumerate((0.79, 0.73, 0.67)):
            obj(blade_row(36, 'x', x, 0.16 + k * 0.006, 0.27 - k * 0.01, 0.04, 0.034, 32, 48, t0=0.08, camber=0.05, ns=3, n=6), 'titan', lp, 'compressor')
            obj(blade_row(44, 'x', x - 0.03, 0.17 + k * 0.006, 0.28 - k * 0.01, 0.03, 0.03, -30, -30, t0=0.07, ns=2, n=6), 'steel', None, 'compressor')
        # splitter and outlet guide vanes across the bypass duct
        obj(lathe([(0.84, 0.29), (0.8, 0.305), (0.5, R * 0.82 + 0.03), (0.5, R * 0.82 + 0.008), (0.8, 0.285)], 'x', 64, LO, HI, close=True), 'alu', bevel=0.003)
        obj(blade_row(36, 'x', 0.6, 0.3, R + 0.02, 0.09, 0.09, 10, 10, t0=0.06, camber=0.08, ns=3, n=6), 'alu')
    else:
        # an APU: output shaft and flange to the load gearbox at the front, a bell-mouth intake
        obj(lathe([(1.02, R + 0.12), (0.98, R + 0.14), (0.9, R + 0.13), (0.7, R + 0.04), (0.55, R * 0.85), (0.55, R * 0.82), (0.7, R + 0.01), (0.9, R + 0.1), (0.98, R + 0.11)], 'x', 64, LO, HI, close=True), 'case_paint', bevel=0.004)
        obj(cyl(0.05, 0.4, 'x', 32), 'steel', lp, 'fan')
        obj(tf(lathe([(-0.02, 0.05), (-0.02, 0.16), (0.02, 0.16), (0.02, 0.05)], 'x', 48, close=True), (1.12, 0, 0)), 'steel', lp, 'fan')
        obj(bolts(8, 0.12, 'x', 1.14, 0.012, 0.01), 'steel', lp)
        obj(tf(lathe([(0.18, 0.0), (0.18, 0.06), (0.0, 0.2), (-0.03, 0.2), (-0.03, 0)], 'x', 48), (0.62, 0, 0)), 'titan', lp, 'compressor')
        obj(ring_of(15, lambda a, i: place(rot_about(box(0.16, 0.08, 0.008), 'x', a), 'x', 0.66, 0.12, a)), 'titan', lp, 'compressor')

    # ---- core casing (lower half) with its flanges
    prof = [(0.55, R * 0.82), (0.02, R * 0.64), (-0.1, R * 0.9), (-0.34, R * 0.9), (-0.45, R * 0.76), (-0.95, R * 0.8)]
    core = lambda x: next(r0 + (r1 - r0) * (x - x0) / (x1 - x0) for (x0, r0), (x1, r1) in zip(prof, prof[1:]) if x1 <= x <= x0)
    obj(lathe([(x, r + 0.03) for x, r in prof] + [(x, r + 0.008) for x, r in reversed(prof)], 'x', 72, LO, HI, close=True), 'cast', bevel=0.003)
    for x in (0.53, 0.02, -0.1, -0.34, -0.45, -0.93):
        flange('x', x, core(x) + 0.03, nb=20)

    # ---- high-pressure compressor: six stages of rotors (on the HP spool) and stators (on the case)
    for s in range(6):
        x = 0.48 - s * 0.085
        rh, rt = R * (0.36 + 0.03 * s), core(x) - 0.004
        obj(blade_row(26 + 4 * s, 'x', x, rh, rt, 0.058 - 0.004 * s, 0.048 - 0.004 * s, 35, 52, t0=0.07, camber=0.05, ns=3, n=6), 'titan', hp, 'compressor')
        obj(lathe([(x - 0.018, 0.07), (x + 0.018, 0.07), (x + 0.01, rh * 0.62), (x + 0.024, rh), (x - 0.024, rh), (x - 0.01, rh * 0.62)], 'x', 48, close=True), 'titan', hp)
        obj(blade_row(40 + 2 * s, 'x', x - 0.043, rh + 0.004, rt + 0.006, 0.034, 0.03, -28, -28, t0=0.06, ns=2, n=6), 'steel', None, 'compressor')
    obj(tube(R * 0.38, R * 0.36, 0.5, 'x', 48), 'titan', hp) if False else None
    obj(tf(tube(0.065, 0.05, 0.98, 'x', 32), (0.03, 0, 0)), 'steel', hp)

    # ---- annular combustor: a hollow liner (cut open on top), fuel manifold and nozzles, the flame
    rc = R * 0.62
    liner = [(-0.22 + 0.15 * cos(t), rc + 0.075 * sin(t)) for t in [radians(25 + k * 15.5) for k in range(21)]]
    liner += [(-0.22 + 0.125 * cos(t), rc + 0.055 * sin(t)) for t in [radians(335 - k * 15.5) for k in range(21)]]
    obj(lathe(liner, 'x', 64, LO, HI, close=True), 'tbc', None, 'combustor')
    for x in (-0.3, -0.24, -0.18):
        obj(lathe([(x - 0.004, rc + 0.078), (x + 0.004, rc + 0.078), (x + 0.004, rc + 0.083), (x - 0.004, rc + 0.083)], 'x', 64, LO, HI, close=True), 'inconel', None, 'combustor')
    obj(tf(torus(R * 0.93, 0.012, 'x', 64, 8, LO, HI), (-0.05, 0, 0)), 'brass', None, 'combustor')
    obj(ring_of(10, lambda a, i: place(merge([rod((0, 0, 0), (-0.02, -(R * 0.93 - rc - 0.02), 0), 0.01, 8),
                                             tf(cyl(0.016, 0.03, 'x', 12), (-0.03, -(R * 0.93 - rc - 0.02), 0))]), 'x', -0.05, 0, 0) and
                    tf(rot_about(merge([rod((0, R * 0.93, 0), (-0.06, rc + 0.01, 0), 0.01, 8), tf(cyl(0.018, 0.03, 'x', 12), (-0.07, rc, 0))]), 'x', a - pi), (-0.05, 0, 0)),
                    LO + pi / 20, HI + pi / 20), 'steel', None, 'combustor')
    for i in range(20):
        a = i * TAU / 20
        obj(place(sphere(0.02, 12, scale=(3.2, 1, 1)), 'x', -0.25, rc, a), 'flame', name='flame', flicker=round(i * 1.7, 2), solo=1)

    # ---- turbines: HP (one stage, on the HP spool) and LP (four stages, on the fan shaft), with their vanes
    obj(blade_row(36, 'x', -0.36, R * 0.5, core(-0.36) - 0.01, 0.05, 0.05, -48, -48, t0=0.13, camber=0.09, ns=2, n=6), 'inconel', None, 'turbine')
    obj(blade_row(56, 'x', -0.415, R * 0.52, core(-0.415) - 0.012, 0.042, 0.038, 40, 52, t0=0.15, camber=0.1, ns=3, n=6), 'hot', hp, 'turbine')
    obj(lathe([(-0.435, 0.07), (-0.395, 0.07), (-0.405, R * 0.35), (-0.395, R * 0.52), (-0.435, R * 0.52), (-0.425, R * 0.35)], 'x', 48, close=True), 'hot', hp)
    for s in range(4):
        x = -0.53 - s * 0.1
        rt = core(x) - 0.008
        obj(blade_row(70, 'x', x, R * 0.5, rt, 0.04, 0.036, 38, 55, t0=0.12, camber=0.09, ns=3, n=6), 'inconel', lp, 'turbine')
        obj(blade_row(60, 'x', x + 0.047, R * 0.52, rt + 0.006, 0.034, 0.034, -40, -40, t0=0.1, camber=0.08, ns=2, n=6), 'inconel', None, 'turbine')
        obj(lathe([(x - 0.02, 0.05), (x + 0.02, 0.05), (x + 0.01, R * 0.36), (x + 0.02, R * 0.5), (x - 0.02, R * 0.5), (x - 0.01, R * 0.36)], 'x', 48, close=True), 'inconel', lp)
    obj(tf(cyl(0.034, 2.1, 'x', 24), (0, 0, 0)), 'steel', lp)

    # ---- bearings in their sumps, on struts to the case
    for x, ri, ro in ((0.82, 0.034, 0.075), (-0.88, 0.034, 0.075)):
        bearing('x', x, ri, ro, 0.035, 'bearings')
        obj(tf(tube(ro + 0.03, ro, 0.07, 'x', 40), (x, 0, 0)), 'cast')
    obj(ring_of(3, lambda a, i: place(rod((0, 0, 0), (0, -0.25, 0), 0.014, 10), 'x', 0.82, 0.0, 0) and rot_about(tf(rod((0, 0.1, 0), (0, 0.28, 0), 0.014, 10), (0.82, 0, 0)), 'x', a), pi + pi / 6, TAU + pi / 6), 'cast')

    # ---- exhaust: centre plug and the core nozzle
    obj(lathe([(-0.95, R * 0.52), (-1.08, R * 0.45), (-1.2, R * 0.25), (-1.28, 0)], 'x', 48), 'inconel', smooth=None)
    obj(lathe([(-0.95, R * 0.83), (-1.24, R * 0.72), (-1.24, R * 0.7), (-0.95, R * 0.81)], 'x', 64, LO, HI, close=True), 'inconel')

    # ---- oil system and the accessory gearbox under the case
    y0 = -(R + (0.12 if not shaft else 0.04))
    obj(box(0.3, 0.15, 0.2, (0.72, y0 - 0.1, 0.02)), 'case_paint', None, 'oil system', bevel=0.03, bseg=3)
    obj(tf(cyl(0.032, 0.01, 'z', 24), (0.66, y0 - 0.09, 0.125)), 'glass', None, 'oil system')
    obj(tf(cyl(0.035, 0.03, 'y', 16), (0.78, y0 - 0.01, 0.02)), 'anod_black', None, 'oil system')
    obj(tf(cyl(0.045, 0.14, 'y', 24), (0.52, y0 - 0.13, 0.12)), 'anod_red', None, 'oil system', bevel=0.006)
    pipe([[(0.7, y0 - 0.03, -0.05), (0.76, y0 + 0.08, -0.06), (0.82, -0.2, -0.04), (0.82, -0.08, -0.02)],
          [(0.6, y0 - 0.12, -0.06), (0.2, y0 - 0.06, -0.14), (-0.4, y0 * 0.95, -0.12), (-0.88, -0.22, -0.06), (-0.88, -0.08, -0.02)]],
         0.011, 'steel', None, 'oil system')
    obj(box(0.55, 0.12, 0.22, (0.2, y0 - 0.2, -0.02)), 'cast', bevel=0.02)
    obj(merge([tf(cyl(0.07, 0.2, 'x', 32), (0.02, y0 - 0.33, 0.06)), tf(cyl(0.055, 0.16, 'x', 32), (0.36, y0 - 0.32, -0.08))]), 'case_paint', bevel=0.01)
    obj(rod((0.45, -0.06, 0), (0.45, y0 - 0.15, 0), 0.016, 12), 'steel')
    # dressings: harness and pipes along the case
    pipe([[(0.5, -0.1, R * 0.85 + 0.05), (0.0, -0.1, R * 0.7 + 0.05), (-0.25, -0.08, R * 0.92 + 0.05), (-0.9, -0.1, R * 0.83 + 0.05)],
          [(0.5, -0.18, R * 0.8 + 0.05), (0.0, -0.17, R * 0.62 + 0.05), (-0.25, -0.18, R * 0.86 + 0.05), (-0.9, -0.17, R * 0.8 + 0.05)]], 0.012, 'brass')
    pipe([(0.5, -0.24, -(R * 0.78 + 0.05)), (0.0, -0.22, -(R * 0.6 + 0.05)), (-0.25, -0.24, -(R * 0.84 + 0.05)), (-0.9, -0.22, -(R * 0.78 + 0.05))], 0.016, 'olive')

    return [['fan', 'Output shaft' if shaft else 'Fan', [1.15, 0.22, 0] if shaft else [0.95, R + 0.08, 0]],
            ['compressor', 'Compressor', [0.3, R * 0.72 + 0.06, 0]], ['combustor', 'Combustor', [-0.22, R * 0.75, 0.05]],
            ['turbine', 'Turbine', [-0.65, R * 0.85 + 0.04, 0]], ['bearings', 'Bearings', [0.82, -0.06, 0.12]],
            ['oil system', 'Oil system', [0.72, y0 - 0.28, 0.1]]]


# ======================================================================================== flat-four piston engine
def piston_engine():
    crank = grp(name='crankshaft', spin='x:6')
    # crankcase: the lower half cast, the upper half see-through so the crank shows
    obj(box(1.0, 0.22, 0.42, (0, -0.11, 0)), 'cast', bevel=0.03, bseg=3)
    obj(box(1.0, 0.22, 0.42, (0, 0.11, 0)), 'shell')
    obj(merge([box(0.02, 0.18, 0.44, (x, -0.11, 0)) for x in (-0.42, -0.14, 0.14, 0.42)] + [box(1.02, 0.02, 0.45, (0, 0, 0))]), 'cast', bevel=0.005)
    # crankshaft with a throw per cylinder, phased to the pistons
    CYL = [(-0.3, 1), (-0.3, -1), (0.3, 1), (0.3, -1)]
    obj(cyl(0.045, 1.5, 'x', 24), 'steel', crank, 'crankshaft')
    for i, (x, side) in enumerate(CYL):
        ph = i * pi / 2
        d = Vector((0, -side * sin(ph), side * cos(ph)))
        web = lambda dx: rot_about(tf(box(0.03, 0.2, 0.13, (dx, 0.03, 0)), (0, 0, 0)), 'x', math.atan2(d.z, d.y) - pi / 2 + pi / 2)
        b = merge([box(0.03, 0.13, 0.2, (x + dx, 0, 0)) for dx in (-0.06, 0.06)])
        bmesh.ops.transform(b, matrix=Matrix.Translation((0, d.y * 0.04, d.z * 0.04)) @ Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.atan2(d.y, d.z) * -1, 4, 'X') @ Matrix.Translation((-x, 0, 0)), verts=b.verts)
        obj(b, 'steel', crank, 'crankshaft', bevel=0.01)
        obj(tf(cyl(0.032, 0.12, 'x', 20), (x, d.y * 0.08, d.z * 0.08)), 'polish', crank, 'crankshaft')
    # cylinders: finned barrels (cut open), heads, pistons sliding in them
    for i, (x, side) in enumerate(CYL):
        z0, z1 = 0.22, 0.62
        prof = []
        for k in range(10):
            zz = z0 + k * 0.04
            prof += [(side * zz, 0.19), (side * (zz + 0.008), 0.235), (side * (zz + 0.016), 0.235), (side * (zz + 0.024), 0.19)]
        prof += [(side * z1, 0.19), (side * z1, 0.168), (side * z0, 0.168)]
        obj(tf(lathe(prof, 'z', 48, LO, HI, close=True), (x, 0, 0)), 'cast', None, 'cylinders')
        obj(box(0.38, 0.36, 0.15, (x, 0, side * 0.695)), 'cast', None, 'cylinders', bevel=0.025, bseg=3)
        obj(box(0.3, 0.07, 0.12, (x, 0.2, side * 0.69)), 'alu', bevel=0.02, bseg=3)
        obj(merge([tf(cyl(0.02, 0.05, 'y', 12), (x + dx, 0.18, side * 0.77)) for dx in (-0.1, 0.1)]), 'rubber')
        obj(merge([rod((x + dx, 0.13, side * 0.2), (x + dx, 0.16, side * 0.6), 0.016, 10) for dx in (-0.08, 0.08)]), 'alu')
        g = grp((x, 0, side * 0.42), name=f'piston{i}', osc=f'z:{side * 0.08}:6:{round(i * pi / 2, 4)}')
        pis = lathe([(-0.06, 0), (-0.06, 0.15), (0.03, 0.155), (0.03, 0.15), (0.036, 0.15), (0.036, 0.155), (0.045, 0.155), (0.045, 0.15), (0.05, 0.15), (0.05, 0.155), (0.065, 0.155), (0.07, 0.12), (0.07, 0)], 'z', 40)
        if side < 0:
            rot_about(pis, 'y', pi)
        obj(pis, 'polish', g, smooth=None)
        obj(merge([tf(torus(0.152, 0.004, 'z', 40, 6), (0, 0, side * zz)) for zz in (0.033, 0.047)]), 'dark', g)
        obj(merge([box(0.035, 0.05, 0.26, (0, 0, -side * 0.15)), tf(tube(0.05, 0.03, 0.035, 'x', 20), (0, 0, -side * 0.29))]), 'steel', g, bevel=0.008)
        obj(cyl(0.025, 0.24, 'x', 16), 'steel', g)
        # dual ignition: two plugs per cylinder, their leads to the ignition modules
        for dx in (-0.08, 0.08):
            obj(merge([tf(cyl(0.026, 0.03, 'z', 6), (x + dx, 0.08, side * 0.785)), tf(cyl(0.018, 0.07, 'z', 16), (x + dx, 0.08, side * 0.83))]), 'steel', None, 'ignition')
            obj(tf(cyl(0.022, 0.06, 'z', 16), (x + dx, 0.08, side * 0.885)), 'ceramic', None, 'ignition')
            pipe([(x + dx, 0.08, side * 0.92), (x + dx, 0.2, side * 0.95), (x + dx * 0.5, 0.36, side * 0.6), (0.55, 0.32, side * 0.16)], 0.011, 'wire_red', None, 'ignition')
        obj(place(sphere(0.04, 12), 'z', side * 0.6, 0, 0) and tf(sphere(0.04, 12), (x, 0, side * 0.6)), 'spark', name='spark', spark=round(i * pi / 2, 4), solo=1)
    obj(merge([box(0.12, 0.08, 0.1, (0.6, 0.3, s * 0.13)) for s in (-1, 1)]), 'anod_black', None, 'ignition', bevel=0.012)
    # intake plenum and runners on top, exhaust to the turbo at the back, coolant hoses
    obj(box(0.5, 0.1, 0.24, (0, 0.4, 0)), 'alu', bevel=0.03, bseg=3)
    pipe([[(x * 0.6, 0.37, s * 0.1), (x, 0.33, s * 0.38), (x, 0.2, s * 0.62)] for x, s in CYL], 0.028, 'alu')
    pipe([[(x, -0.15, s * 0.68), (x, -0.3, s * 0.5), (-0.45, -0.32, s * 0.2), (-0.68, -0.12, 0)] for x, s in CYL], 0.024, 'hot')
    obj(merge([tf(torus(0.09, 0.05, 'x', 32, 10), (-0.72, -0.1, 0)), tf(cyl(0.05, 0.1, 'x', 24), (-0.8, -0.1, 0))]), 'hot', bevel=0)
    obj(merge([tf(torus(0.085, 0.045, 'x', 32, 10), (-0.88, -0.1, 0)), tf(cyl(0.06, 0.08, 'x', 24), (-0.96, -0.1, 0))]), 'alu')
    pipe([[(-0.3, 0.12, s * 0.62), (0, 0.16, s * 0.6), (0.3, 0.12, s * 0.62)] for s in (-1, 1)], 0.018, 'black')
    # reduction gearbox and propeller flange at the front
    obj(lathe([(0.5, 0.2), (0.62, 0.19), (0.74, 0.14), (0.8, 0.13), (0.8, 0.0)], 'x', 48), 'cast', smooth=50)
    prop = grp(name='prop_flange', spin='x:2.5')
    obj(merge([tf(tube(0.14, 0.04, 0.03, 'x', 48), (0.83, 0, 0)), tf(cyl(0.05, 0.08, 'x', 24), (0.88, 0, 0))]), 'steel', prop)
    obj(bolts(6, 0.1, 'x', 0.845, 0.012, 0.012), 'steel', prop)
    return [['cylinders', 'Cylinders', [0.3, 0.34, 0.62]], ['crankshaft', 'Crankshaft', [0.75, 0.05, 0.08]], ['ignition', 'Spark plugs', [-0.3, 0.32, -0.85]]]


# ======================================================================================== brushless outrunner motor
def motor():
    # mount with lightening holes
    m = obj(tf(tube(0.6, 0.05, 0.06, 'y', 64), (0, -0.58, 0)), 'anod_black', bevel=0.01)
    cut(m, merge([tf(cyl(0.1, 0.2, 'y', 24), (0.35 * cos(a), -0.58, 0.35 * sin(a))) for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]))
    obj(lathe([(-0.55, 0.2), (-0.5, 0.2), (-0.45, 0.16), (-0.27, 0.16), (-0.27, 0.06), (-0.55, 0.06)], 'y', 48, close=True), 'anod_black')
    # stator: lamination stack, twelve teeth, copper coils wound on each
    prof = []
    for k in range(25):
        y = -0.25 + k * 0.02
        prof += [(y, 0.305), (y + 0.017, 0.305), (y + 0.017, 0.3), (y + 0.02, 0.3)]
    prof += [(0.25, 0.3), (0.25, 0.2), (-0.25, 0.2)]
    obj(lathe(prof, 'y', 64, close=True), 'lamination')
    tooth = [(0.29, -0.04), (0.5, -0.04), (0.5, -0.1), (0.55, -0.095), (0.555, 0), (0.55, 0.095), (0.5, 0.1), (0.5, 0.04), (0.29, 0.04)]
    obj(ring_of(12, lambda a, i: rot_about(prism(tooth, 0.5, 'xz'), 'y', a)), 'lamination', bevel=0.004)
    loops = []
    for i in range(12):
        a = i * TAU / 12
        for layer, w in enumerate((0.052, 0.068)):
            for k in range(6):
                rr = 0.325 + k * 0.03 + layer * 0.012
                h = 0.27 + layer * 0.015
                pts = [(rr, h, -w), (rr, h, 0), (rr, h, w), (rr, 0, w + 0.004), (rr, -h, w), (rr, -h, 0), (rr, -h, -w), (rr, 0, -w - 0.004)]
                loops.append([(p[0] * cos(a) + p[2] * sin(a), p[1], -p[0] * sin(a) + p[2] * cos(a)) for p in pts])
    pipe(loops, 0.012, 'copper', None, 'winding', closed=True, res=4, bres=1)
    # rotating bell: can with a window cut away, vented top, magnets inside, shaft
    bell = grp(name='bell', spin='y:3')
    a0, a1 = 0.0, 1.55 * pi
    obj(lathe([(-0.31, 0.635), (-0.31, 0.665), (0.3, 0.665), (0.32, 0.65), (0.32, 0.635)], 'y', 72, a0, a1, close=True), 'anod_red', bell, bevel=0.004)
    top = obj(lathe([(0.3, 0.635), (0.3, 0.06), (0.35, 0.06), (0.35, 0.3), (0.33, 0.6), (0.32, 0.65)], 'y', 72, close=True), 'polish', bell)
    cut(top, merge([tf(prism([(0.16, -0.05), (0.5, -0.12), (0.55, 0), (0.5, 0.12), (0.16, 0.05)], 0.2, 'xz'), (0, 0.32, 0)) and rot_about(tf(prism([(0.16, -0.05), (0.5, -0.12), (0.55, 0), (0.5, 0.12), (0.16, 0.05)], 0.2, 'xz'), (0, 0.32, 0)), 'y', a) for a in [k * TAU / 6 for k in range(6)]]))
    mags = bmesh.new()
    for k in range(14):
        c = (k + 0.5) * TAU / 14
        if a0 + 0.1 < c < a1 - 0.1:
            add(mags, lathe([(-0.27, 0.59), (0.27, 0.59), (0.27, 0.632), (-0.27, 0.632)], 'y', 6, c - 0.19, c + 0.19, close=True))
    obj(mags, 'magnet', bell, 'magnets', bevel=0.004)
    obj(merge([tf(cyl(0.04, 1.0, 'y', 24), (0, -0.05, 0)), tf(cyl(0.03, 0.18, 'y', 24), (0, 0.48, 0))]), 'steel', bell)
    obj(tf(cyl(0.05, 0.05, 'y', 6), (0, 0.5, 0)), 'polish', bell, bevel=0.005)
    bearing('y', 0.27, 0.04, 0.09, 0.05, 'bearing')
    bearing('y', -0.27, 0.04, 0.09, 0.05, 'bearing')
    pipe([[(0.24, -0.45, dz), (0.4, -0.5, dz * 1.4), (0.7, -0.52, dz * 1.6), (1.0, -0.5, dz * 1.6)] for dz in (-0.06, 0, 0.06)], 0.018, 'wire_black')
    return [['winding', 'Stator windings', [0.45, 0.32, 0.3]], ['magnets', 'Rotor magnets', [-0.68, 0.15, 0]], ['bearing', 'Bearings', [0, -0.3, 0.12]]]


# ======================================================================================== rotor heads and propellers
def blade_y(r0, r1, c0, c1, tw0, tw1, **kw):
    """a blade spanning +x (radial), chord along z, thickness along y: for rotors turning about y"""
    b = blade(r0, r1, c0, c1, tw0, tw1, **kw)
    bmesh.ops.transform(b, matrix=Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))), verts=b.verts)
    return b


def rotor(blades=4, prop=False):
    spin = grp(name='rotor', spin='y:2.2')
    if prop:
        obj(lathe([(0.24 - 0.3 * (k / 10), 0.17 * sin(k / 10 * pi / 2) ** 0.7) for k in range(11)] + [(-0.08, 0.17), (-0.08, 0)], 'y', 48), 'paint_white', spin, smooth=None)
        obj(merge([cyl(0.19, 0.1, 'y', 48), tf(cyl(0.12, 0.3, 'y', 32), (0, -0.2, 0))]), 'alu', spin, 'hub', bevel=0.01)
        obj(bolts(6, 0.14, 'y', -0.05, 0.014, 0.012, face=-1), 'steel', spin)
        for i in range(blades):
            a = i * TAU / blades
            b = blade_y(0.12, 1.3, 0.2, 0.07, 52, 12, t0=0.13, t1=0.06, camber=0.05, ns=10, n=10, sweep=0.0, lean=0.04)
            obj(rot_about(b, 'y', a), 'carbon', spin, 'blades|balance')
            obj(rot_about(blade_y(1.22, 1.3, 0.085, 0.07, 14, 12, t0=0.065, ns=1, n=10), 'y', a), 'paint_yellow', spin, 'blades|balance')
        obj(tf(cyl(0.11, 0.5, 'y', 32, 0.14), (0, -0.55, 0)), 'cast')
        return [['blades', 'Blades', [1.0, 0.12, 0]], ['hub', 'Hub', [0, 0.3, 0.25]]]

    # transmission top, mast, servo actuators to the swashplate
    obj(lathe([(-1.0, 0.36), (-0.92, 0.34), (-0.84, 0.2), (-0.76, 0.15), (-0.76, 0)], 'y', 48), 'cast', smooth=50)
    obj(bolts(16, 0.3, 'y', -0.92, 0.014, 0.012), 'steel')
    obj(merge([tf(cyl(0.075, 1.0, 'y', 32), (0, -0.4, 0)), tf(cyl(0.085, 0.06, 'y', 32), (0, -0.72, 0))]), 'steel', spin)
    for a in (0.3, 0.3 + TAU / 3, 0.3 + 2 * TAU / 3):
        p = Vector((0.3 * cos(a), 0, -0.3 * sin(a)))
        obj(merge([rod(p + Vector((0, -0.86, 0)), p + Vector((0, -0.6, 0)), 0.045, 20)]), 'case_paint', bevel=0.005)
        obj(rod(p + Vector((0, -0.62, 0)), p + Vector((0, -0.29, 0)), 0.016, 12), 'chrome')
    # swashplate: stationary ring below, rotating ring above, on a spherical bearing
    sw = grp((0, -0.26, 0), name='swashplate', wobble='0.08:0.8')
    obj(merge([tube(0.34, 0.12, 0.05, 'y', 64), tf(tube(0.3, 0.12, 0.04, 'y', 64), (0, 0.05, 0))]), 'alu', sw, 'hub', bevel=0.005)
    obj(tf(tube(0.125, 0.1, 0.08, 'y', 40), (0, 0.02, 0)), 'steel', sw)
    obj(ring_of(blades, lambda a, i: place(box(0.06, 0.04, 0.04), 'y', 0.07, 0.27, a + pi / blades)), 'alu', sw)
    # hub: composite star, sleeves, elastomeric bearings, pitch horns and links, blades
    obj(merge([tube(0.2, 0.08, 0.07, 'y', 48)] + [rot_about(box(0.34, 0.05, 0.12, (0.25, 0, 0)), 'y', i * TAU / blades) for i in range(blades)]), 'carbon', spin, 'hub', bevel=0.01)
    obj(tf(sphere(0.1, 24), (0, 0.08, 0), scale=(1, 0.7, 1)), 'steel', spin, smooth=None)
    for i in range(blades):
        a = i * TAU / blades
        r = lambda b: rot_about(b, 'y', a)
        obj(r(box(0.34, 0.1, 0.13, (0.42, 0, 0))), 'alu', spin, 'hub', bevel=0.02, bseg=3)
        obj(r(merge([sphere(0.06, 16, (0.24, 0, 0)), tf(cyl(0.035, 0.18, 'y', 16), (0.34, -0.12, 0.09))])), 'rubber', spin)
        obj(r(merge([tf(cyl(0.016, 0.16, 'y', 12), (x, 0, 0)) for x in (0.52, 0.58)])), 'steel', spin)
        obj(r(box(0.06, 0.03, 0.12, (0.32, -0.03, 0.1))), 'alu', spin, bevel=0.008)
        obj(r(merge([rod((0.27, -0.04, 0.13), (0.27, -0.19, 0.13), 0.013, 10), tf(torus(0.02, 0.008, 'z', 16, 6), (0.27, -0.04, 0.13)), tf(torus(0.02, 0.008, 'z', 16, 6), (0.27, -0.19, 0.13))])), 'steel', spin, 'pitch links')
        obj(r(merge([blade_y(0.58, 1.28, 0.15, 0.15, 6, -4, t0=0.12, camber=0.01, ns=8, n=10), box(0.14, 0.05, 0.13, (0.6, 0, 0))])), 'composite', spin, 'blades|balance', bevel=0.0)
        obj(r(blade_y(1.28, 1.36, 0.15, 0.09, -4, -5, t0=0.11, camber=0.01, ns=2, n=10, sweep=0.0)), 'paint_yellow', spin, 'blades|balance')
    return [['blades', 'Rotor blades', [1.0, 0.12, 0]], ['hub', 'Hub & swashplate', [0, 0.25, 0.3]], ['pitch links', 'Pitch links', [0.27, -0.25, 0.14]]]


# ======================================================================================== gearbox
def gearbox():
    mod = 0.0333
    obj(box(2.1, 1.5, 0.06, (0, 0, -0.28)), 'cast', bevel=0.02)
    obj(merge([box(0.03, 1.4, 0.06, (x, 0, -0.23)) for x in (-0.9, 0.95)] + [box(2.0, 0.03, 0.06, (0, y, -0.23)) for y in (-0.7, 0.72)]), 'cast', bevel=0.006)
    obj(box(2.1, 1.5, 0.56, (0, 0, 0)), 'shell', bevel=0.08, bseg=4)
    obj(merge([box(0.3, 0.06, 0.62, (x, -0.78, 0)) for x in (-0.85, 0.85)]), 'cast', bevel=0.015)
    big = grp((-0.25, 0, 0), name='gear_big', spin='z:0.6')
    rim, rp1 = gear(36, mod, 0.16, 0.6 - 1.25 * mod - 0.05)
    obj(rim, 'steel', big, 'gears', bevel=0.003)
    web = obj(tube(0.56, 0.1, 0.05, 'z', 72), 'steel', big, 'gears')
    cut(web, merge([tf(cyl(0.085, 0.2, 'z', 24), (0.33 * cos(k * TAU / 6), 0.33 * sin(k * TAU / 6), 0)) for k in range(6)]))
    obj(merge([tube(0.13, 0.07, 0.2, 'z', 40), cyl(0.07, 0.9, 'z', 32)]), 'steel', big, bevel=0.004)
    pin = grp((-0.25 + rp1 + mod * 7, 0, 0), name='gear_pinion', spin=f'z:{-0.6 * 36 / 14:.5f}')
    p, _ = gear(14, mod, 0.18, 0.07, phase=pi / 14)
    obj(p, 'steel', pin, 'gears', bevel=0.003)
    obj(cyl(0.07, 0.9, 'z', 32), 'steel', pin)
    obj(merge([tf(tube(0.16, 0.08, 0.04, 'z', 40), (0, 0, 0.47)), tf(tube(0.12, 0.05, 0.08, 'z', 32), (0, 0, 0.42))]), 'steel', pin, bevel=0.004)
    obj(bolts(6, 0.12, 'z', 0.49, 0.012, 0.01), 'steel', pin)
    for x in (-0.25, -0.25 + rp1 + mod * 7):
        for z in (0.26, -0.26):
            bearing('z', z, 0.07, 0.13, 0.05, 'bearings') if False else None
            bearing('z', z, 0.072, 0.13, 0.05, 'bearings', grp((x, 0, 0), name='brg'))
        obj(tf(tube(0.16, 0.13, 0.06, 'z', 40), (x, 0, -0.24)), 'cast')
    obj(box(1.94, 0.14, 0.44, (0, -0.65, 0)), 'oil', None, 'oil')
    obj(merge([tf(cyl(0.04, 0.035, 'y', 6), (0.4, -0.77, 0.1)), tf(cyl(0.028, 0.08, 'y', 16), (0.4, -0.72, 0.1))]), 'steel', None, 'oil')
    obj(tf(cyl(0.03, 0.05, 'y', 16), (0.4, -0.82, 0.1)), 'olive', None, 'oil')
    pipe([(-0.95, -0.6, 0.2), (-0.9, 0.2, 0.2), (-0.2, 0.62, 0.21), (0.33, 0.36, 0.22), (0.33, 0.16, 0.22)], 0.014, 'steel', None, 'oil')
    obj(tf(cyl(0.05, 0.02, 'z', 32), (-0.75, -0.5, 0.285)), 'glass')
    return [['gears', 'Gear mesh', [0.25, 0.5, 0.2]], ['bearings', 'Bearings', [-0.25 + rp1 + mod * 7, -0.18, 0.32]], ['oil', 'Oil & chip detector', [0.1, -0.78, 0.2]]]


# ======================================================================================== battery pack
def battery():
    obj(box(2.0, 0.12, 1.3, (0, -0.38, 0)), 'carbon', bevel=0.02)
    obj(box(2.0, 0.8, 1.3), 'shell', bevel=0.06, bseg=4)
    cells = [(-0.75 + i * 0.3, -0.45 + j * 0.3) for i in range(6) for j in range(4)]
    prof = [(-0.3, 0), (-0.3, 0.11), (-0.29, 0.12), (0.26, 0.12), (0.272, 0.113), (0.28, 0.12), (0.29, 0.118), (0.3, 0.11), (0.3, 0)]
    obj(merge([tf(lathe(prof, 'y', 32), (x, -0.05, z)) for x, z in cells]), 'cell', None, 'capacity', smooth=50)
    obj(merge([tf(tube(0.1, 0.055, 0.006, 'y', 24), (x, 0.253, z)) for x, z in cells]), 'fishpaper')
    obj(merge([tf(cyl(0.05, 0.012, 'y', 20), (x, 0.258, z)) for x, z in cells]), 'nickel')
    obj(merge([box(0.11, 0.008, 1.02, (x, 0.268, 0)) for x in [c for c in sorted(set(c for c, _ in cells))]]), 'nickel', None, 'resistance')
    obj(merge([sphere(0.009, 6, (x + dx, 0.273, z)) for x, z in cells for dx in (-0.025, 0.025)]), 'dark', smooth=None)
    obj(merge([box(1.8, 0.03, 0.07, (0, 0.2, s * 0.62)) for s in (-1, 1)] + [box(0.07, 0.03, 1.24, (x, 0.2, 0)) for x in (-0.92, 0.92)]), 'copper_bare', None, 'resistance', bevel=0.006)
    # battery management board
    obj(box(1.0, 0.025, 0.5, (0, 0.34, 0)), 'pcb', None, 'bms', bevel=0.004)
    obj(merge([tf(cyl(0.015, 0.07, 'y', 12), (x, 0.3, z)) for x in (-0.46, 0.46) for z in (-0.22, 0.22)]), 'nickel')
    obj(merge([box(0.14, 0.02, 0.14, (x, 0.362, 0.05)) for x in (-0.3, 0, 0.3)] + [box(0.06, 0.015, 0.05, (-0.35 + k * 0.1, 0.36, -0.16)) for k in range(8)]), 'chip', None, 'bms', bevel=0.003)
    obj(merge([box(0.04, 0.008, 0.02, (-0.45 + (k % 18) * 0.05, 0.356, 0.18 + (k // 18) * 0.03)) for k in range(36)]), 'solder')
    obj(merge([box(0.03, 0.006, 0.02, (-0.42 + (k % 14) * 0.065, 0.356, -0.06 - (k // 14) * 0.03)) for k in range(28)]), 'ceramic')
    obj(box(0.24, 0.06, 0.07, (-0.32, 0.385, -0.215)), 'paint_white', bevel=0.006)
    obj(box(0.03, 0.02, 0.03, (0.45, 0.365, 0.18)), 'led_g')
    cols = ['wire_red', 'wire_black', 'wire_yellow', 'wire_blue', 'wire_green', 'wire_white']
    for k, x in enumerate(sorted(set(c for c, _ in cells))):
        pipe([(x, 0.28, -0.5), (x, 0.32, -0.56), (-0.1, 0.42, -0.4), (-0.42 + k * 0.035, 0.4, -0.22)], 0.008, cols[k])
    pipe([(0.92, 0.22, 0.58), (1.05, 0.2, 0.5), (1.2, 0.05, 0.1), (1.3, 0.0, 0.04)], 0.03, 'wire_red')
    pipe([(0.92, 0.22, -0.58), (1.05, 0.2, -0.5), (1.2, 0.05, -0.1), (1.3, 0.0, -0.04)], 0.03, 'wire_black')
    obj(box(0.16, 0.1, 0.18, (1.38, 0, 0)), 'plastic_yellow', bevel=0.02)
    return [['capacity', 'Cells (capacity)', [-0.75, 0.25, 0.45]], ['resistance', 'Bus bars (resistance)', [0.6, 0.3, -0.62]], ['bms', 'Battery management board', [0, 0.45, 0]]]


# ======================================================================================== landing gear (wheels)
def landing_gear(twin=False):
    obj(lathe([(0.2, 0.0), (0.2, 0.118), (0.26, 0.118), (0.27, 0.1), (1.08, 0.1), (1.1, 0.0)], 'y', 40, close=False), 'paint_grey', smooth=45)
    obj(merge([tf(cyl(0.07, 0.56, 'z', 32), (0, 1.08, 0)), tf(box(0.14, 0.14, 0.2), (0, 1.02, 0))]), 'steel', bevel=0.01)
    obj(merge([box(0.05, 0.12, 0.05, (0.12, 0.36, 0), (0, 0, 0.35)), tf(cyl(0.015, 0.08, 'z', 12), (0.1, 0.26, 0))]), 'paint_grey', bevel=0.006)
    oleo = grp((0, 0.14, 0), name='oleo', osc='y:0.09:1.6:0')
    obj(tf(cyl(0.065, 0.8, 'y', 32), (0, -0.05, 0)), 'chrome', oleo, 'shock strut')
    obj(merge([box(0.16, 0.14, 0.2 if not twin else 0.16, (0, -0.48, 0)), tf(cyl(0.05, 0.62 if twin else 0.2, 'z', 24), (0, -0.5, 0))]), 'paint_grey', oleo, bevel=0.015)
    obj(merge([box(0.05, 0.14, 0.05, (0.12, -0.26, 0), (0, 0, -0.45)), tf(cyl(0.015, 0.08, 'z', 12), (0.13, -0.18, 0))]), 'paint_grey', oleo, bevel=0.006)
    wheel = grp((0, -0.5, 0), oleo, name='wheel', spin='z:-2')
    tire = [(-0.1, 0.22), (-0.122, 0.27), (-0.118, 0.37), (-0.095, 0.425), (-0.065, 0.443), (-0.05, 0.443), (-0.046, 0.435), (-0.034, 0.435), (-0.03, 0.445),
            (-0.012, 0.445), (-0.008, 0.437), (0.008, 0.437), (0.012, 0.445), (0.03, 0.445), (0.034, 0.435), (0.046, 0.435), (0.05, 0.443), (0.065, 0.443),
            (0.095, 0.425), (0.118, 0.37), (0.122, 0.27), (0.1, 0.22)]
    zs = (0.24, -0.24) if twin else (0,)
    for z in zs:
        obj(tf(lathe(tire, 'z', 64, close=True), (0, 0, z)), 'rubber', wheel)
        obj(tf(lathe([(-0.11, 0.06), (-0.11, 0.21), (-0.1, 0.235), (-0.085, 0.235), (-0.08, 0.215), (0.08, 0.215), (0.085, 0.235), (0.1, 0.235),
                      (0.11, 0.21), (0.11, 0.06)], 'z', 64), (0, 0, z)), 'alu', wheel, smooth=50)
        out = 1 if z >= 0 else -1
        obj(tf(lathe([(0.0, 0.215), (0.04, 0.12), (0.05, 0.06), (0.06, 0.06), (0.06, 0.0)], 'z', 48), (0, 0, z + out * 0.04) if out > 0 else (0, 0, z)), 'alu', wheel)
        obj(bolts(10, 0.09, 'z', z + out * 0.1, 0.012, 0.014, face=out), 'steel', wheel)
        # brake stack in the hub (stators: it stays still while the wheel turns round it)
        inb = -out if twin else -1
        for k in range(6):
            obj(tf(tube(0.2, 0.09, 0.012, 'z', 48), (0, -0.5, z + inb * (0.02 + k * 0.014))), 'brake' if k % 2 else 'steel', oleo, 'brakes')
        obj(tf(tube(0.19, 0.08, 0.04, 'z', 48), (0, -0.5, z + inb * 0.12)), 'alu', oleo, 'brakes', bevel=0.004)
        obj(ring_of(6, lambda a, i: place(cyl(0.022, 0.05, 'z', 16), 'z', z + inb * 0.145, 0.15, a)), 'alu', oleo, 'brakes')
    pipe([(0, 1.0, 0.11), (0.1, 0.7, 0.12), (0.1, 0.3, 0.13), (0.08, 0.1, 0.14)], 0.012, 'rubber')
    p0, p1 = Vector((0.58, 1.28, 0)), Vector((0.11, 0.55, 0))
    mid = p0 + (p1 - p0) * 0.55
    obj(merge([rod(p0, mid, 0.048, 24), tf(torus(0.04, 0.014, 'z', 16, 6), tuple(p0))]), 'case_paint', None, 'retraction', bevel=0.005)
    obj(merge([rod(mid - (p1 - p0) * 0.05, p1, 0.026, 16), tf(torus(0.03, 0.012, 'z', 16, 6), tuple(p1))]), 'chrome', None, 'retraction')
    obj(merge([rod((-0.42, 1.2, 0), (-0.22, 0.9, 0), 0.032, 16), rod((-0.22, 0.9, 0), (-0.08, 0.62, 0), 0.032, 16), tf(cyl(0.03, 0.08, 'z', 16), (-0.22, 0.9, 0))]), 'paint_grey')
    return [['shock strut', 'Shock strut (oleo)', [0.14, 0.2, 0]], ['brakes', 'Brake heat sink', [0, -0.5, 0.3 if not twin else 0.52]], ['retraction', 'Retraction actuator', [0.52, 1.12, 0]]]


# ======================================================================================== helicopter skid gear
def skid_gear():
    V = Vector
    for z in (-0.5, 0.5):
        pipe([(-1.05, -0.55, z), (0.7, -0.55, z), (0.98, -0.5, z), (1.12, -0.3, z)], 0.045, 'paint_grey', res=16)
        obj(tf(sphere(0.045, 16), (-1.05, -0.55, z), scale=(0.6, 1, 1)), 'paint_grey', smooth=None)
    for x in (0.45, -0.55):
        pipe([(x, -0.55, -0.5), (x, -0.1, -0.46), (x, 0.22, -0.3), (x, 0.3, 0), (x, 0.22, 0.3), (x, -0.1, 0.46), (x, -0.55, 0.5)], 0.05, 'alu', None, 'cross tubes', res=16)
        for z in (-0.5, 0.5):
            obj(tf(cyl(0.065, 0.16, 'x', 24), (x, -0.55, z)), 'alu', bevel=0.01)
            obj(merge([tf(cyl(0.01, 0.16, 'z', 8), (x + dx, -0.55, z)) for dx in (-0.05, 0.05)]), 'steel')
        for z in (-0.17, 0.17):
            obj(box(0.16, 0.08, 0.12, (x, 0.32, z)), 'cast', None, 'fittings', bevel=0.02, bseg=3)
            obj(tf(torus(0.062, 0.012, 'z', 24, 6, 0, pi), (x, 0.3, z)) and tf(lathe([(-0.06, 0.055), (0.06, 0.055), (0.06, 0.07), (-0.06, 0.07)], 'z', 24, 0, pi, close=True), (x, 0.3, z)), 'steel', None, 'fittings')
            obj(merge([tf(cyl(0.012, 0.03, 'y', 6), (x + dx, 0.37, z)) for dx in (-0.05, 0.05)]), 'steel', None, 'fittings')
    for z in (-0.5, 0.5):
        for x in (-0.75, -0.1, 0.55):
            obj(box(0.3, 0.02, 0.07, (x, -0.605, z)), 'steel', None, 'skid shoes', bevel=0.006)
            obj(merge([tf(cyl(0.01, 0.006, 'y', 8), (x + dx, -0.618, z)) for dx in (-0.1, 0, 0.1)]), 'dark', None, 'skid shoes')
        obj(merge([box(0.08, 0.12, 0.04, (0.05, -0.47, z * 1.1))]), 'cast', bevel=0.01)
    obj(merge([box(0.3, 0.015, 0.12, (0.0, -0.36, s * 0.62)) for s in (-1, 1)]), 'paint_grey', bevel=0.004)
    return [['cross tubes', 'Cross tubes', [0.45, 0.42, 0.3]], ['skid shoes', 'Skid shoes', [-0.1, -0.7, 0.5]], ['fittings', 'Attachment fittings', [-0.55, 0.45, -0.17]]]


# ======================================================================================== hydraulic actuator
def actuator():
    a0, a1 = 0.9 * pi, 2.1 * pi
    obj(lathe([(-0.72, 0.205), (-0.72, 0.225), (0.72, 0.225), (0.72, 0.205)], 'x', 64, a0, a1, close=True), 'alu', bevel=0.003)
    obj(merge([tf(lathe([(-0.06, 0.0), (-0.06, 0.24), (0.06, 0.24), (0.06, 0.0)], 'x', 48), (-0.76, 0, 0)), tf(box(0.16, 0.1, 0.22), (-0.88, 0, 0))]), 'alu', bevel=0.012)
    obj(tf(lathe([(-0.06, 0.065), (-0.06, 0.24), (0.04, 0.24), (0.07, 0.16), (0.1, 0.1), (0.1, 0.065)], 'x', 48, close=True), (0.76, 0, 0)), 'alu', bevel=0.006)
    obj(tf(torus(0.09, 0.04, 'z', 32, 12), (-0.98, 0, 0)), 'steel')
    obj(merge([tf(cyl(0.035, 0.08, 'y', 20), (x, 0.24, 0)) for x in (-0.6, 0.6)]), 'steel')
    pipe([[(-0.6, 0.27, 0), (-0.6, 0.33, 0), (-0.42, 0.36, 0)], [(0.6, 0.27, 0), (0.6, 0.33, 0), (0.22, 0.36, 0)]], 0.022, 'steel')
    rodg = grp(name='piston_rod', osc='x:0.25:1.4:0')
    obj(lathe([(-0.08, 0.06), (-0.08, 0.2), (-0.055, 0.2), (-0.055, 0.19), (-0.035, 0.19), (-0.035, 0.2), (0.035, 0.2), (0.035, 0.19), (0.055, 0.19), (0.055, 0.2), (0.08, 0.2), (0.08, 0.06)], 'x', 48, close=True), 'steel', rodg, 'piston|tracking')
    obj(merge([tf(torus(0.19, 0.011, 'x', 48, 8), (x, 0, 0)) for x in (-0.045, 0.045)]), 'rubber', rodg, 'seals')
    obj(merge([tf(tube(0.2, 0.185, 0.008, 'x', 48), (x, 0, 0)) for x in (-0.06, 0.06)]), 'ptfe', rodg, 'seals')
    obj(tf(cyl(0.06, 1.55, 'x', 32), (0.8, 0, 0)), 'chrome', rodg, 'piston|tracking')
    obj(merge([tf(torus(0.085, 0.035, 'z', 32, 12), (1.66, 0, 0)), tf(sphere(0.05, 16), (1.66, 0, 0)), tf(cyl(0.045, 0.1, 'x', 24), (1.56, 0, 0))]), 'steel', rodg)
    obj(merge([tf(torus(0.07, 0.01, 'x', 32, 6), (0.83, 0, 0))]), 'rubber', None, 'seals')
    # servo valve on its manifold, with the torque motor, connector and LVDT
    obj(box(0.66, 0.12, 0.34, (-0.1, 0.3, 0)), 'alu', None, 'servo valve|effort', bevel=0.012)
    obj(box(0.36, 0.14, 0.26, (-0.1, 0.43, 0)), 'cast', None, 'servo valve|effort', bevel=0.015)
    obj(tf(cyl(0.09, 0.12, 'y', 32), (-0.1, 0.56, 0)), 'anod_black', None, 'servo valve|effort', bevel=0.008)
    obj(merge([tf(cyl(0.05, 0.08, 'x', 24), (0.12, 0.44, 0.0)), tf(lathe([(0.0, 0.045), (0.03, 0.05), (0.03, 0.042), (0.06, 0.042)], 'x', 24), (0.16, 0.44, 0))]), 'olive', None, 'servo valve|effort')
    obj(merge([tf(hex_ := cyl(0.025, 0.02, 'y', 6), (x, 0.37, z)) for x in (-0.38, 0.18) for z in (-0.13, 0.13)]), 'steel')
    obj(merge([tf(cyl(0.04, 0.9, 'x', 24), (-0.1, -0.27, 0)), box(0.06, 0.08, 0.06, (-0.5, -0.24, 0)), box(0.06, 0.08, 0.06, (0.3, -0.24, 0))]), 'steel', bevel=0.004)
    return [['piston', 'Piston & rod', [0.4, 0.16, 0.22]], ['seals', 'Seals', [0, -0.26, 0.22]], ['servo valve', 'Servo valve', [-0.1, 0.68, 0]]]


# ======================================================================================== avionics LRU
def avionics():
    obj(box(1.6, 0.04, 1.0, (0, -0.38, 0)), 'anod_black', bevel=0.01)
    obj(box(0.05, 0.8, 1.0, (0.78, 0, 0)), 'anod_black', bevel=0.012)
    obj(box(0.05, 0.8, 1.0, (-0.78, 0, 0)), 'anod_black', bevel=0.012)
    obj(box(1.6, 0.8, 1.0), 'shell', bevel=0.03)
    obj(merge([box(0.025, 0.12, 0.95, (-0.72 + i * 0.16, 0.46, 0)) for i in range(10)] + [box(1.6, 0.02, 1.0, (0, 0.4, 0))]), 'anod_black', bevel=0.004)
    obj(merge([box(0.02, 0.04, 0.9, (x, y, 0)) for x in (-0.45, -0.15, 0.15, 0.45) for y in (-0.34, 0.34)]), 'brass')
    obj(box(0.04, 0.74, 0.9, (-0.7, 0, 0)), 'pcb', bevel=0.004)
    for i, x in enumerate((-0.45, -0.15, 0.15, 0.45)):
        sub = 'power supply' if i == 3 else 'processor'
        obj(box(0.025, 0.62, 0.86, (x, 0, 0)), 'pcb', None, sub, bevel=0.003)
        obj(box(0.06, 0.08, 0.86, (x - 0.2, -0.3, 0)) if False else box(0.08, 0.06, 0.7, (x - 0.035 - 0.12 + 0.12, -0.33, 0)), 'olive')
        if i < 3:
            obj(merge([box(0.025, 0.18, 0.18, (x + 0.025, 0.08, -0.2)), box(0.025, 0.12, 0.12, (x + 0.025, 0.08, 0.15))]), 'chip', None, sub, bevel=0.004)
            obj(merge([box(0.03, 0.15, 0.15, (x + 0.05, 0.08, -0.2))] + [box(0.03, 0.15, 0.008, (x + 0.05, 0.08, -0.2 + (k - 6) * 0.012)) for k in range(13)]), 'alu')
            obj(merge([box(0.012, 0.04, 0.03, (x + 0.018, -0.2 + (k % 6) * 0.05, -0.36 + (k // 6) * 0.06)) for k in range(36)]), 'chip')
            obj(merge([box(0.01, 0.02, 0.012, (x + 0.016, 0.25 + (k % 4) * 0.03, -0.38 + (k // 4) * 0.05)) for k in range(64)]), 'solder')
        else:
            obj(merge([box(0.1, 0.18, 0.16, (x + 0.06, 0.12, -0.2)), tf(torus(0.06, 0.025, 'x', 24, 8), (x + 0.04, -0.12, -0.25))]), 'ferrite')
            obj(merge([box(0.12, 0.12, 0.17, (x + 0.06, 0.12, -0.2)), tf(torus(0.06, 0.02, 'x', 24, 8), (x + 0.045, -0.12, -0.25))]), 'copper')
            obj(merge([tf(cyl(0.05, 0.14, 'x', 24), (x + 0.08, -0.1 + k * 0.12, 0.2)) for k in range(3)]), 'anod_blue', None, sub, bevel=0.005)
            obj(merge([tf(cyl(0.048, 0.01, 'x', 24), (x + 0.155, -0.1 + k * 0.12, 0.2)) for k in range(3)]), 'alu')
    # front panel: MIL circular connectors, handles, status lamps
    for z in (-0.25, 0.25):
        obj(merge([tf(cyl(0.085, 0.06, 'x', 32), (0.83, -0.1, z)), tf(lathe([(0, 0.09)] + [(0.01 * k, 0.093 if k % 2 else 0.088) for k in range(1, 7)] + [(0.065, 0.088), (0.065, 0.06)], 'x', 40), (0.86, -0.1, z))]), 'olive', None, 'connectors')
        obj(box(0.02, 0.2, 0.2, (0.81, -0.1, z)), 'olive', None, 'connectors', bevel=0.01)
        pipe([(0.8, 0.3, z - 0.08), (0.92, 0.3, z - 0.06), (0.92, 0.3, z + 0.06), (0.8, 0.3, z + 0.08)], 0.016, 'anod_black')
    for i, m in enumerate(('led_g', 'led_g', 'led_a')):
        obj(box(0.02, 0.04, 0.04, (0.81, 0.15, -0.12 + i * 0.12)), m, name='led', solo=1, **({'blink': 4} if i == 2 else {}))
    obj(box(0.01, 0.1, 0.3, (0.81, 0.02, 0)), 'paint_white')
    return [['processor', 'Processor cards', [-0.3, 0.38, 0.32]], ['power supply', 'Power supply card', [0.45, 0.38, -0.32]], ['connectors', 'Connectors', [0.9, -0.1, 0.34]]]


# ======================================================================================== hydraulic / fuel pump & system
def pump(hydraulic=True):
    root = grp((-0.2, -0.2, 0), name='pump_system')
    obj(lathe([(-0.35, 0.3), (-0.35, 0.33), (0.3, 0.33), (0.3, 0.3)], 'x', 64, LO, HI, close=True), 'cast', root, bevel=0.004)
    obj(merge([tf(lathe([(-0.04, 0.0), (-0.04, 0.33), (0.04, 0.33), (0.04, 0.0)], 'x', 48), (-0.38, 0, 0)), tf(box(0.1, 0.2, 0.2), (-0.42, 0.25, 0))]), 'cast', root, 'pump', bevel=0.01)
    obj(tf(lathe([(-0.03, 0.06), (-0.03, 0.42), (0.03, 0.42), (0.03, 0.06)], 'x', 48, close=True), (0.33, 0, 0)), 'cast', root, bevel=0.008)
    obj(bolts(8, 0.37, 'x', 0.36, 0.016, 0.014), 'steel', root)
    obj(tf(lathe([(-0.1, 0.2), (0.08, 0.2), (0.08, 0.0), (-0.1, 0.0)], 'x', 48), (-0.25, 0, 0), (0, 0, 0.2)), 'steel', root, 'pump')
    rot = grp(parent=root, name='cylinder_block', spin='x:8')
    blk = obj(tf(cyl(0.22, 0.3, 'x', 48), (0.0, 0, 0)), 'brass', rot, 'pump', bevel=0.006)
    cut(blk, ring_of(9, lambda a, i: place(cyl(0.04, 0.4, 'x', 20), 'x', 0, 0.14, a)))
    obj(ring_of(9, lambda a, i: place(merge([tf(cyl(0.038, 0.26, 'x', 20), (-0.18 + 0.04 * sin(a), 0, 0)), tf(cyl(0.05, 0.03, 'x', 20), (-0.31 + 0.04 * sin(a), 0, 0))]), 'x', 0, 0.14, a)), 'steel', rot, 'pump')
    obj(tf(cyl(0.04, 1.0, 'x', 20), (0.1, 0, 0)), 'steel', rot)
    obj(tf(lathe([(0, 0.04)] + [(0.012 * k, 0.046 if k % 2 else 0.04) for k in range(1, 9)] + [(0.1, 0.04), (0.1, 0)], 'x', 24), (0.48, 0, 0)), 'steel', rot)
    line = [(0.35, 0.1, 0), (0.7, 0.25, 0), (0.9, 0.55, 0), (0.9, 0.86, 0)]
    pipe(line, 0.045, 'steel' if hydraulic else 'alu', root, 'cooler|lines', res=16)
    if hydraulic:
        obj(merge([tf(tube(0.1, 0.045, 0.012, 'y', 32), (0.9, 0.62 + k * 0.03, 0)) for k in range(7)]), 'copper_bare', root, 'cooler|lines')
    obj(merge([tf(cyl(0.06, 0.05, 'x', 6), (0.37, 0.1, 0)), tf(cyl(0.06, 0.05, 'y', 6), (0.9, 0.84, 0))]), 'anod_blue' if not hydraulic else 'steel', root)
    sv = 'valve|filter'
    obj(box(0.34, 0.3, 0.3, (0.9, 1.0, 0)), 'alu', root, sv, bevel=0.02)
    obj(merge([tf(cyl(0.035, 0.04, 'z', 6), (0.85 + dx, 1.02 + dy, 0.17)) for dx in (-0.06, 0.08) for dy in (-0.06, 0.07)]), 'steel', root)
    obj(merge([tf(cyl(0.06, 0.16, 'y', 24), (0.82, 1.23, 0)), tf(cyl(0.035, 0.06, 'x', 16), (0.9, 1.28, 0))]), 'anod_black', root, sv, bevel=0.006)
    obj(tf(cyl(0.07, 0.22, 'y', 32), (1.0, 0.75, 0.0)), 'anod_red' if hydraulic else 'alu', root, sv, bevel=0.008)
    obj(tf(cyl(0.018, 0.03, 'y', 12), (1.0, 1.16, 0.08)), 'anod_red', root, sv)
    if hydraulic:
        obj(merge([sphere(0.3, 32, (-0.7, 0.62, 0)), tf(cyl(0.05, 0.08, 'y', 6), (-0.7, 0.95, 0)), tf(cyl(0.025, 0.08, 'y', 16), (-0.7, 1.02, 0))]), 'steel', root, 'accumulator|tank')
        obj(merge([tf(lathe([(-0.02, 0.04), (-0.02, 0.32), (0.02, 0.32), (0.02, 0.04)], 'z', 48, LO, HI, close=True), (-0.7, 0.62, 0)) for _ in (0,)]), 'anod_black', root)
        obj(tf(cyl(0.07, 0.03, 'z', 32), (-0.42, 0.85, 0.12)), 'glass', root)
        obj(tf(cyl(0.075, 0.035, 'z', 32), (-0.42, 0.85, 0.1)), 'polish', root)
        pipe([(-0.7, 0.32, 0), (-0.6, 0.15, 0.05), (-0.42, 0.2, 0.1), (-0.3, 0.32, 0.05)], 0.025, 'steel', root, 'cooler|lines')
    else:
        obj(box(0.8, 0.6, 0.6, (-0.8, 0.55, 0)), 'shell', root, bevel=0.03)
        obj(box(0.76, 0.36, 0.56, (-0.8, 0.45, 0)), 'fuel', root, 'tank')
        b = obj(merge([box(0.012, 0.56, 0.56, (-0.8 + dx, 0.55, 0)) for dx in (-0.2, 0.2)]), 'alu', root, 'tank')
        cut(b, merge([tf(cyl(0.12, 0.2, 'x', 24), (-0.8 + dx, 0.55, 0)) for dx in (-0.2, 0.2)]))
        obj(merge([tf(tube(0.025, 0.018, 0.56, 'y', 16), (-0.8 + dx, 0.55, 0.15)) for dx in (-0.3, 0.05)]), 'steel', root, 'tank')
        obj(tf(cyl(0.07, 0.16, 'y', 24), (-0.55, 0.32, -0.15)), 'anod_black', root, 'pump')
        pipe([(-0.55, 0.3, -0.15), (-0.45, 0.12, -0.1), (-0.3, 0.1, -0.05), (-0.2, 0.25, 0)], 0.03, 'alu', root, 'cooler|lines')
    if hydraulic:
        return [['pump', 'Pump', [-0.2, 0.18, 0.32]], ['valve', 'Valve block', [0.7, 0.98, 0.2]], ['accumulator', 'Accumulator', [-0.9, 0.55, 0.22]], ['cooler', 'Cooler line', [0.78, 0.25, 0.12]]]
    return [['pump', 'Boost pump', [-0.2, 0.18, 0.32]], ['filter', 'Filter', [0.7, 0.98, 0.2]], ['tank', 'Tank & gauging', [-1.0, 0.45, 0.35]], ['lines', 'Fuel lines', [0.78, 0.25, 0.12]]]


# ======================================================================================== generator
def generator():
    fins = []
    for k in range(14):
        x = -0.62 + k * 0.09
        fins += [(x, 0.62), (x + 0.02, 0.66), (x + 0.04, 0.66), (x + 0.06, 0.62)]
    obj(lathe([(-0.7, 0.58), (-0.7, 0.62)] + fins + [(0.7, 0.62), (0.7, 0.58)], 'x', 72, LO, HI, close=True), 'cast', bevel=0.002)
    obj(merge([tf(lathe([(-0.03, 0.08), (-0.03, 0.66), (0.03, 0.66), (0.03, 0.08)], 'x', 64, close=True), (x, 0, 0)) for x in (0.73,)]), 'cast', bevel=0.006)
    obj(bolts(12, 0.6, 'x', 0.76, 0.016, 0.014), 'steel')
    obj(box(0.4, 0.14, 0.3, (-0.1, -0.68, 0)), 'cast', bevel=0.02)
    obj(merge([tf(cyl(0.025, 0.05, 'y', 6), (-0.2 + k * 0.1, -0.77, 0.06)) for k in range(3)]), 'brass')
    prof = []
    for k in range(30):
        x = -0.45 + k * 0.03
        prof += [(x, 0.36), (x + 0.026, 0.36)]
    obj(lathe([(-0.45, 0.56)] + [(p[0], p[1] + 0.2) for p in prof][1:-1] + [(0.45, 0.56), (0.45, 0.36), (-0.45, 0.36)], 'x', 72, LO, HI, close=True), 'lamination', None, 'winding|generator')
    obj(merge([tf(lathe([(-0.06, 0.38), (-0.08, 0.44), (-0.06, 0.52), (0.06, 0.52), (0.08, 0.44), (0.06, 0.38)], 'x', 64, LO, HI, close=True), (x, 0, 0)) for x in (-0.53, 0.53)]), 'copper', None, 'winding|generator')
    obj(ring_of(12, lambda a, i: place(box(0.9, 0.03, 0.03), 'x', 0, 0.37, a), LO, HI, full=False), 'copper', None, 'winding|generator')
    rot = grp(name='rotor', spin='x:5')
    obj(cyl(0.2, 0.9, 'x', 40), 'lamination', rot, 'rotor')
    obj(ring_of(4, lambda a, i: place(rot_about(box(0.86, 0.12, 0.2), 'x', a), 'x', 0, 0.26, a)), 'lamination', rot, 'rotor', bevel=0.01)
    poles = []
    for i in range(4):
        a = i * TAU / 4
        for k in range(3):
            w, h, r = 0.13 + k * 0.012, 0.44 + k * 0.012, 0.22 + k * 0.03
            pts = [(-h, -w), (0, -w - 0.005), (h, -w), (h, 0), (h, w), (0, w + 0.005), (-h, w), (-h, 0)]
            poles.append([(px, r * sin(a) + pz * cos(a), -r * cos(a) + pz * sin(a)) for px, pz in pts])
    pipe(poles, 0.016, 'copper', rot, 'rotor', closed=True, res=4, bres=1)
    obj(merge([tf(cyl(0.14, 0.12, 'x', 32), (-0.55, 0, 0)), tf(tube(0.12, 0.05, 0.03, 'x', 32), (-0.63, 0, 0))]), 'lamination', rot)
    obj(ring_of(6, lambda a, i: place(box(0.04, 0.04, 0.03), 'x', -0.65, 0.1, a)), 'chip', rot)
    obj(merge([tf(tube(0.2, 0.06, 0.02, 'x', 32), (0.6, 0, 0))] + [rot_about(box(0.06, 0.16, 0.012, (0.6, 0.13, 0)), 'x', k * TAU / 12) for k in range(12)]), 'alu', rot)
    obj(merge([cyl(0.05, 1.8, 'x', 24), tf(lathe([(0, 0.05)] + [(0.012 * k, 0.056 if k % 2 else 0.05) for k in range(1, 10)] + [(0.12, 0.05), (0.12, 0)], 'x', 24), (0.88, 0, 0))]), 'steel', rot)
    bearing('x', 0.72, 0.05, 0.11, 0.05, 'bearing')
    bearing('x', -0.72, 0.05, 0.11, 0.05, 'bearing')
    return [['winding', 'Stator windings', [0.0, 0.62, 0.25]], ['rotor', 'Rotor', [0.3, 0.12, 0.38]], ['bearing', 'Bearings', [0.72, -0.22, 0.05]]]


# ======================================================================================== environmental control (air cycle machine)
def ecs():
    hx = grp((-0.55, 0, 0), name='heat_exchanger')
    obj(merge([box(0.012, 0.86, 0.86, (-0.34 + k * 0.048, 0, 0)) for k in range(15)]), 'alu', hx, 'heat exchanger')
    zig = []
    for k in range(14):
        x = -0.316 + k * 0.048
        for j in range(6):
            zig.append([(x, -0.42 + j * 0.15, z) for z in (-0.4, 0.4)])
    pipe(zig, 0.004, 'alu', hx, 'heat exchanger', kind='POLY', res=1, bres=0)
    obj(merge([box(0.76, 0.04, 0.9, (0, y, 0)) for y in (-0.45, 0.45)]), 'alu_dark', hx, bevel=0.008)
    obj(merge([tf(lathe([(-0.42, 0.0), (-0.42, 0.18), (0.42, 0.18), (0.42, 0)], 'y', 32, 0, pi), (0, 0, s * 0.46), (0, 0, 0), (1, 1, 1)) for s in (-1,)] +
              [tf(lathe([(-0.42, 0.0), (-0.42, 0.18), (0.42, 0.18), (0.42, 0)], 'x', 32, 0.5 * pi, 1.5 * pi), (0, 0, 0.46))]), 'alu_dark', hx, bevel=0.004)
    obj(merge([box(0.8, 0.95, 0.95)]), 'shell', hx)
    # air cycle machine: compressor, turbine and fan on one shaft, in cut-open scrolls
    obj(tf(lathe([(-0.32, 0.18), (-0.32, 0.2), (0.32, 0.2), (0.32, 0.18)], 'x', 48, LO, HI, close=True), (0.5, 0, 0)), 'cast', None, 'air cycle machine', bevel=0.003)
    for x, m in ((0.22, 'alu'), (0.74, 'alu_dark')):
        obj(tf(torus(0.28, 0.08, 'x', 48, 12, LO, HI), (x, 0, 0)), m, None, 'air cycle machine')
        obj(tf(tube(0.36, 0.18, 0.04, 'x', 48, LO, HI), (x + (0.06 if x > 0.5 else -0.06), 0, 0)), m)
    acm = grp((0.5, 0, 0), name='acm_rotor', spin='x:12')
    for x, m in ((-0.28, 'titan'), (0.24, 'inconel')):
        obj(tf(lathe([(0.07, 0.0), (0.07, 0.04), (-0.05, 0.2), (-0.07, 0.2), (-0.07, 0)], 'x', 40), (x, 0, 0), (0, 0, pi) if x > 0 else (0, 0, 0)), m, acm, 'air cycle machine')
        obj(ring_of(12, lambda a, i: place(rot_about(box(0.1, 0.16, 0.008, (0, 0, 0)), 'x', a), 'x', x, 0.12, a)), m, acm, 'air cycle machine')
    obj(cyl(0.03, 0.9, 'x', 16), 'steel', acm)
    obj(tf(lathe([(0.9, 0.24), (0.9, 0.27), (1.02, 0.27), (1.02, 0.24)], 'x', 48, close=True), (0, 0, 0)), 'case_paint')
    fan = grp((0.95, 0, 0), name='fan', spin='x:12')
    obj(merge([cyl(0.07, 0.08, 'x', 24), blade_row(11, 'x', 0, 0.07, 0.235, 0.07, 0.06, 30, 50, t0=0.08, ns=3, n=6)]), 'dark', fan, 'fan')
    pipe([[(-0.15, 0.3, 0), (0.05, 0.3, 0), (0.18, 0.18, 0), (0.2, 0.06, 0)], [(-0.15, -0.3, 0), (0.1, -0.35, 0), (0.6, -0.38, 0), (0.78, -0.22, 0)]], 0.07, 'alu', res=12)
    obj(merge([tf(torus(0.075, 0.012, 'y', 32, 6), (0.03, 0.3, 0)) if False else tf(torus(0.075, 0.012, 'x', 32, 6), (-0.08, 0.3, 0)), tf(torus(0.075, 0.012, 'x', 32, 6), (-0.08, -0.3, 0))]), 'steel')
    return [['heat exchanger', 'Heat exchanger', [-0.55, 0.58, 0.3]], ['air cycle machine', 'Air cycle machine', [0.5, 0.42, 0.2]], ['fan', 'Fan', [0.95, -0.34, 0]]]


# ======================================================================================== fuselage structure
def structure():
    zf = [(-0.02, 0.62), (-0.02, 0.6), (-0.006, 0.6), (-0.006, 0.52), (0.02, 0.52), (0.02, 0.535), (0.006, 0.535), (0.006, 0.614), (-0.02, 0.614)]
    obj(merge([tf(lathe(zf, 'x', 72, close=True), (x, 0, 0)) for x in (-0.9, -0.45, 0, 0.45, 0.9)]), 'primer', None, 'frames')
    hat = [(-0.03, 0.0), (-0.012, 0.0), (-0.008, 0.028), (0.008, 0.028), (0.012, 0.0), (0.03, 0.0), (0.03, 0.004), (0.015, 0.004), (0.011, 0.032), (-0.011, 0.032), (-0.015, 0.004), (-0.03, 0.004)]
    st = bmesh.new()
    for i in range(24):
        a = i * TAU / 24
        s = prism([(z, -y) for z, y in hat], 1.95, 'yz')
        bmesh.ops.transform(s, matrix=Matrix.Translation((0, 0.618, 0)), verts=s.verts)
        rot_about(s, 'x', a)
        add(st, s)
    obj(st, 'alu', None, 'stringers')
    obj(lathe([(-0.98, 0.62), (0.98, 0.62), (0.98, 0.627), (-0.98, 0.627)], 'x', 96, LO, HI, close=True), 'alu', None, 'skin')
    riv = bmesh.new()
    for x in (-0.9, -0.45, 0, 0.45, 0.9):
        for k in range(48):
            a = LO + (k + 0.5) * pi / 48
            add(riv, place(sphere(0.006, 6, scale=(1, 1, 1)), 'x', x, 0.629, a))
    for i in range(24):
        a = i * TAU / 24
        if LO <= a % TAU <= HI or a % TAU == 0:
            for k in range(20):
                add(riv, place(sphere(0.006, 6), 'x', -0.95 + k * 0.1, 0.629, a))
    obj(riv, 'dark', smooth=None)
    obj(merge([box(1.95, 0.08, 0.012, (0, -0.2, 0)), box(1.95, 0.01, 0.06, (0, -0.16, 0)), box(1.95, 0.01, 0.06, (0, -0.24, 0))] +
              [box(0.03, 0.08, 1.12, (x, -0.2, 0)) for x in (-0.9, -0.45, 0, 0.45, 0.9)]), 'alu_dark', bevel=0.002)
    obj(merge([box(1.95, 0.02, 0.04, (0, -0.15, z)) for z in (-0.35, 0.35)]), 'alu')
    return [['frames', 'Frames', [0.45, 0.66, 0.2]], ['stringers', 'Stringers', [-0.6, 0.1, 0.66]], ['skin', 'Skin panels', [0, -0.7, -0.2]]]


# ======================================================================================== drive shaft
def shaft():
    s = grp(name='shaft', spin='x:7')
    obj(tube(0.07, 0.06, 2.2, 'x', 40), 'alu', s, 'shaft')
    for x in (-0.6, 0.2, 1.0):
        obj(tf(tube(0.11, 0.07, 0.08, 'x', 40), (x, 0, 0)), 'rubber', None, 'bearings')
        obj(tf(tube(0.15, 0.11, 0.1, 'x', 40), (x, 0, 0)), 'brass', None, 'bearings', bevel=0.004)
        obj(merge([box(0.1, 0.38, 0.06, (x, -0.28, 0)), box(0.22, 0.03, 0.3, (x, -0.46, 0))]), 'cast', bevel=0.01)
        obj(merge([tf(cyl(0.012, 0.03, 'y', 6), (x + dx, -0.44, dz)) for dx in (-0.07, 0.07) for dz in (-0.1, 0.1)]), 'steel')
        obj(tf(tube(0.085, 0.07, 0.03, 'x', 32), (x + 0.15, 0, 0)), 'steel', s)
    for x in (-1.15, 1.15):
        obj(merge([tf(cyl(0.17, 0.012, 'x', 6), (x + dx, 0, 0)) for dx in (-0.03, -0.015, 0, 0.015, 0.03)]), 'steel', s, 'couplings', bevel=0.004)
        obj(merge([tf(cyl(0.18, 0.03, 'x', 6), (x + d, 0, 0)) for d in (-0.06, 0.06)]), 'cast', s, 'couplings', bevel=0.006)
        obj(ring_of(6, lambda a, i: place(cyl(0.016, 0.16, 'x', 8), 'x', x, 0.14, a + pi / 6)), 'steel', s)
    return [['shaft', 'Drive shaft', [-0.2, 0.16, 0]], ['bearings', 'Hanger bearings', [0.2, 0.26, 0]], ['couplings', 'Flexible couplings', [1.15, 0.28, 0]]]


# ======================================================================================== helicopter turboshaft
def turboshaft():
    gg = grp(name='gas_generator', spin='x:12')
    pt = grp(name='power_turbine', spin='x:7')
    obj(lathe([(0.75, 0.33), (0.75, 0.36), (-0.85, 0.36), (-0.85, 0.33)], 'x', 72, LO, HI, close=True), 'cast', bevel=0.003)
    for x in (0.7, 0.24, -0.06, -0.38, -0.82):
        flange('x', x, 0.36, nb=16)
    obj(merge([tf(lathe([(-0.15, 0.25), (0.0, 0.22), (0.12, 0.2), (0.15, 0.1), (0.15, 0.0)], 'x', 48), (0.93, 0, 0)), tf(box(0.2, 0.28, 0.3), (0.88, -0.2, 0))]), 'cast', bevel=0.01)
    obj(merge([tf(tube(0.13, 0.04, 0.05, 'x', 32), (1.12, 0, 0))]), 'steel', pt, 'gearbox')
    obj(bolts(8, 0.1, 'x', 1.145, 0.012, 0.01), 'steel', pt)
    obj(tf(lathe([(-0.1, 0.44), (0.1, 0.44), (0.1, 0.442), (-0.1, 0.442)], 'x', 64, LO, HI, close=True), (0.63, 0, 0)), 'shell')
    sc = bmesh.new()
    for k in range(5):
        add(sc, tf(torus(0.44, 0.004, 'x', 64, 4), (0.55 + k * 0.04, 0, 0)))
    for k in range(32):
        add(sc, place(cyl(0.004, 0.2, 'x', 4), 'x', 0.63, 0.44, k * TAU / 32))
    obj(sc, 'dark')
    hub = lathe([(0.09 - i * 0.03, r) for i, r in enumerate((0.04, 0.06, 0.09, 0.14, 0.2, 0.25, 0.27))] + [(-0.09, 0.0)], 'x', 40)
    for x in (0.42, 0.12):
        obj(tf(lathe([(0.09 - i * 0.03, r) for i, r in enumerate((0.04, 0.06, 0.09, 0.14, 0.2, 0.25, 0.27))] + [(-0.09, 0.0)], 'x', 40), (x, 0, 0)), 'titan', gg, 'compressor')
        vanes = bmesh.new()
        for i in range(15):
            a = i * TAU / 15
            v = box(0.11, 0.17, 0.012, (0, 0.15, 0))
            bmesh.ops.transform(v, matrix=Matrix.Rotation(0.4, 4, 'Y'), verts=v.verts)
            rot_about(v, 'x', a)
            add(vanes, tf(v, (x, 0, 0)))
        obj(vanes, 'titan', gg, 'compressor')
        obj(tf(torus(0.31, 0.035, 'x', 48, 12, LO, HI), (x - 0.08, 0, 0)), 'alu')
    hub.free()
    obj(blade_row(36, 'x', -0.46, 0.17, 0.3, 0.045, 0.04, 40, 52, t0=0.14, camber=0.1, ns=3, n=6), 'hot', gg, 'turbine')
    obj(lathe([(-0.48, 0.03), (-0.44, 0.03), (-0.45, 0.17), (-0.48, 0.17)], 'x', 40, close=True), 'hot', gg)
    obj(tf(cyl(0.03, 1.1, 'x', 16), (0.0, 0, 0)), 'steel', gg)
    obj(lathe([(-0.2 + 0.11 * cos(t), 0.22 + 0.075 * sin(t)) for t in [radians(25 + k * 15.5) for k in range(21)]] +
              [(-0.2 + 0.09 * cos(t), 0.22 + 0.055 * sin(t)) for t in [radians(335 - k * 15.5) for k in range(21)]], 'x', 64, LO, HI, close=True), 'tbc', None, 'combustor')
    obj(tf(torus(0.4, 0.012, 'x', 64, 8, LO, HI), (-0.2, 0, 0)), 'brass', None, 'combustor')
    obj(ring_of(6, lambda a, i: place(rod((0, 0, 0), (0, 0.1, 0), 0.012, 8), 'x', -0.2, 0, 0) and tf(rot_about(rod((0, 0.4, 0), (0, 0.3, 0), 0.012, 8), 'x', a), (-0.2, 0, 0)), LO + pi / 12, HI + pi / 12), 'brass', None, 'combustor')
    for i in range(10):
        obj(place(sphere(0.022, 10, scale=(3, 1, 1)), 'x', -0.22, 0.22, i * TAU / 10), 'flame', name='flame', flicker=round(i * 1.7, 2), solo=1)
    for x, r in ((-0.6, 0.32), (-0.72, 0.33)):
        obj(blade_row(40, 'x', x, r * 0.55, r * 0.97, 0.04, 0.036, 38, 55, t0=0.12, camber=0.09, ns=3, n=6), 'inconel', pt, 'turbine')
        obj(lathe([(x - 0.02, 0.02), (x + 0.02, 0.02), (x + 0.015, r * 0.55), (x - 0.015, r * 0.55)], 'x', 40, close=True), 'inconel', pt)
    obj(tf(cyl(0.016, 1.9, 'x', 12), (0.2, 0, 0)), 'steel', pt)
    pipe([(-0.86, 0, 0), (-0.98, 0.01, 0.02), (-1.07, 0.12, 0.16), (-1.1, 0.3, 0.34)], 0.17, 'hot', None, 'exhaust', res=16, bres=6)
    obj(merge([box(0.62, 0.14, 0.26, (0.3, -0.45, 0))]), 'cast', bevel=0.03, bseg=3)
    obj(tf(cyl(0.08, 0.26, 'x', 24), (0.12, -0.47, 0.22)), 'dark', bevel=0.008)
    obj(box(0.24, 0.12, 0.18, (-0.2, -0.45, 0.02)), 'anod_black', bevel=0.02)
    obj(box(0.22, 0.16, 0.16, (0.56, -0.47, -0.2)), 'case_paint', None, 'oil system', bevel=0.04, bseg=3)
    pipe([[(0.56, -0.38, -0.2), (0.45, -0.3, -0.25), (0.36, -0.2, -0.25), (0.3, -0.1, -0.2)], [(0.5, -0.5, -0.12), (0.2, -0.52, -0.1), (-0.4, -0.4, -0.2), (-0.7, -0.33, -0.1)]], 0.012, 'steel', None, 'oil system')
    return [['gearbox', 'Reduction gearbox', [1.05, -0.3, 0.1]], ['compressor', 'Centrifugal compressor', [0.3, 0.5, 0]], ['combustor', 'Annular combustor', [-0.15, -0.42, 0.3]],
            ['turbine', 'Gas-generator and power turbines', [-0.62, 0.5, 0]], ['exhaust', 'Exhaust', [-1.12, 0.58, 0.4]], ['oil system', 'Oil system', [0.56, -0.68, -0.2]]]


# ======================================================================================== wing box
def wing_panel():
    up = lambda x: 0.13 * math.sqrt(max(0, 1 - ((x + 0.05) / 0.85) ** 2)) + 0.015
    lo = lambda x: -0.1 * math.sqrt(max(0, 1 - ((x + 0.05) / 0.85) ** 2))
    xs = [-0.9 + (i / 48) * 1.7 for i in range(49)]
    outline = [(x, up(x)) for x in xs] + [(x, lo(x)) for x in reversed(xs)]
    obj(prism(outline, 2.0, 'xy'), 'glass', None, 'skin', smooth=30)
    bx = [-0.5 + (i / 24) * 0.95 for i in range(25)]
    ribp = [(x, up(x) - 0.013) for x in bx] + [(x, lo(x) + 0.013) for x in reversed(bx)]
    for z in (-0.9, -0.45, 0, 0.45, 0.9):
        r = obj(tf(prism(ribp, 0.016, 'xy'), (0, 0, z)), 'primer', None, 'ribs')
        cut(r, merge([tf(cyl(min(0.07, (up(hx) - lo(hx)) * 0.28), 0.1, 'z', 28), (hx, (up(hx) + lo(hx)) / 2, z)) for hx in (-0.3, -0.02, 0.25)]))
        obj(merge([tf(torus(min(0.07, (up(hx) - lo(hx)) * 0.28) + 0.006, 0.006, 'z', 28, 6), (hx, (up(hx) + lo(hx)) / 2, z)) for hx in (-0.3, -0.02, 0.25)]), 'primer', None, 'ribs')
    for x in (-0.5, 0.45):
        h = up(x) - lo(x)
        obj(merge([box(0.016, h - 0.03, 2, (x, (up(x) + lo(x)) / 2, 0)), box(0.09, 0.014, 2, (x, up(x) - 0.02, 0)), box(0.09, 0.014, 2, (x, lo(x) + 0.02, 0))] +
                  [box(0.03, h - 0.05, 0.012, (x + 0.015, (up(x) + lo(x)) / 2, z)) for z in (-0.675, -0.225, 0.225, 0.675)]), 'alu', None, 'spars', bevel=0.002)
        obj(merge([sphere(0.008, 6, (x + dx, up(x) + 0.002, -0.97 + i * 0.06), scale=(1, 0.5, 1)) for i in range(33) for dx in (-0.025, 0.025)]), 'dark', smooth=None)
    zs = bmesh.new()
    for x in (-0.36, -0.22, -0.08, 0.06, 0.2, 0.33):
        for y, s in ((up(x) - 0.016, -1), (lo(x) + 0.016, 1)):
            add(zs, box(0.008, 0.028, 2, (x, y + s * 0.0, 0)))
            add(zs, box(0.026, 0.006, 2, (x + 0.009, y + s * 0.012, 0)))
            add(zs, box(0.026, 0.006, 2, (x - 0.009, y - s * 0.012, 0)))
    obj(zs, 'alu', None, 'stringers')
    for i, (y, m) in enumerate(((0.02, 'brass'), (-0.03, 'steel'))):
        obj(tf(cyl(0.012, 2, 'z', 12), (0.39, y, 0)), m)
    obj(merge([tf(torus(0.018, 0.004, 'z', 12, 4), (0.39, 0.02, z)) for z in (-0.6, 0, 0.6)] + [box(0.04, 0.008, 0.02, (0.42, 0.02, z)) for z in (-0.6, 0, 0.6)]), 'steel')
    obj(box(0.3, 0.012, 0.36, (-0.05, lo(-0.05) - 0.004, 0.22)), 'paint_grey', bevel=0.004)
    obj(merge([sphere(0.007, 6, (-0.05 + dx, lo(-0.05) - 0.011, 0.22 + dz), scale=(1, 0.5, 1)) for dx in (-0.13, -0.065, 0, 0.065, 0.13) for dz in (-0.16, 0.16)] +
              [sphere(0.007, 6, (-0.05 + dx, lo(-0.05) - 0.011, 0.22 + dz), scale=(1, 0.5, 1)) for dx in (-0.13, 0.13) for dz in (-0.08, 0, 0.08)]), 'dark', smooth=None)
    return [['spars', 'Front and rear spars', [-0.5, 0.3, 1.0]], ['ribs', 'Ribs', [0, 0.28, 0.45]], ['stringers', 'Stringers', [-0.22, 0.25, -0.95]], ['skin', 'Skin panels', [0.6, 0.2, -0.4]]]


# ======================================================================================== electronic speed controller
def esc():
    obj(box(1.8, 0.05, 0.9), 'pcb', bevel=0.006)
    obj(merge([box(1.7, 0.012, 0.03, (0, 0.03, z)) for z in (-0.38, 0.38)]), 'copper_bare')
    for i in range(6):
        x = -0.6 + i * 0.24
        obj(box(0.15, 0.06, 0.17, (x, 0.055, -0.2)), 'chip', None, 'switches', bevel=0.006)
        obj(merge([box(0.13, 0.012, 0.06, (x, 0.032, -0.32)), box(0.03, 0.01, 0.05, (x - 0.04, 0.03, -0.08)), box(0.03, 0.01, 0.05, (x + 0.04, 0.03, -0.08))]), 'solder', None, 'switches')
    for x in (-0.5, -0.2, 0.1):
        obj(tf(cyl(0.1, 0.34, 'y', 32), (x, 0.2, 0.25)), 'black', None, 'capacitors', bevel=0.008)
        obj(tf(cyl(0.094, 0.01, 'y', 32), (x, 0.372, 0.25)), 'alu', None, 'capacitors')
        obj(merge([box(0.14, 0.003, 0.012, (x, 0.378, 0.25)), box(0.012, 0.003, 0.14, (x, 0.378, 0.25))]), 'dark')
        obj(tf(tube(0.101, 0.098, 0.08, 'y', 32), (x, 0.06, 0.25)), 'wire_blue')
    obj(box(0.18, 0.02, 0.18, (0.5, 0.035, 0.2)), 'chip', bevel=0.004)
    obj(merge([box(0.012, 0.006, 0.03, (0.5 + (k - 7) * 0.013, 0.028, 0.2 + s * 0.105)) for k in range(15) for s in (-1, 1)] +
              [box(0.03, 0.006, 0.012, (0.5 + s * 0.105, 0.028, 0.2 + (k - 7) * 0.013)) for k in range(15) for s in (-1, 1)]), 'solder')
    obj(merge([box(0.05, 0.015, 0.03, (0.3 + (k % 6) * 0.07, 0.032, -0.05 - (k // 6) * 0.06)) for k in range(18)]), 'ceramic')
    obj(box(0.3, 0.02, 0.06, (0.4, 0.035, 0.4)), 'copper_bare')
    obj(merge([box(0.03, 0.34, 0.86, (-0.8 + i * 0.145, -0.2, 0)) for i in range(12)] + [box(1.75, 0.04, 0.88, (0, -0.045, 0))]), 'alu', bevel=0.004)
    for z, m in ((-0.3, 'wire_black'), (0, 'wire_black'), (0.3, 'wire_black')):
        pipe([(0.85, 0.04, z), (1.0, 0.06, z), (1.15, 0.02, z * 1.2)], 0.035, m)
        obj(tf(cyl(0.04, 0.1, 'x', 16), (0.85, 0.04, z)), 'copper_bare')
    pipe([(-0.88, 0.04, -0.12), (-1.05, 0.05, -0.15), (-1.2, 0.0, -0.1)], 0.04, 'wire_red')
    pipe([(-0.88, 0.04, 0.12), (-1.05, 0.05, 0.15), (-1.2, 0.0, 0.1)], 0.04, 'wire_black')
    return [['switches', 'Power switches (MOSFETs)', [-0.2, 0.2, -0.2]], ['capacitors', 'Capacitors', [-0.2, 0.52, 0.25]]]


MODELS = {
    'turbofan': turbofan, 'apu': lambda: turbofan(True), 'piston': piston_engine, 'motor': motor,
    'prop': lambda: rotor(2, True), 'rotor4': lambda: rotor(4), 'rotor2': lambda: rotor(2), 'gearbox': gearbox, 'battery': battery,
    'gear': landing_gear, 'gear_twin': lambda: landing_gear(True), 'skid': skid_gear, 'actuator': actuator, 'avionics': avionics,
    'hydraulic': pump, 'fuel': lambda: pump(False), 'generator': generator, 'ecs': ecs, 'structure': structure, 'shaft': shaft,
    'turboshaft': turboshaft, 'wing': wing_panel, 'esc': esc,
}
