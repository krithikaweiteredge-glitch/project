# The gas-turbine engines, refined toward the real engines each vehicle flies with. Stage counts, layout and
# proportions follow the manufacturers' published data and cut-away drawings; dimensions are to scale between
# the major sections but the small hardware (pipes, brackets, harnesses) is representative, not copied.
#
#   CFM56-5B (A320 family)   fan 1.735 m, length 2.6 m; 36 fan blades, 4-stage booster, 9-stage HPC (IGV + 3 rows of
#                            variable stators), single annular combustor with 20 fuel nozzles, 1-stage HPT, 4-stage LPT
#   GE F404-IN20 (Tejas)     length 3.9 m, diameter 0.89 m; 3-stage fan with variable inlet guide vanes, 7-stage HPC,
#                            annular combustor, 1-stage HPT, 1-stage LPT, afterburner, variable convergent-divergent nozzle
#   AL-31FP (Su-30MKI)       length 5.0 m, inlet 0.9 m, max 1.28 m; 4-stage fan, 9-stage HPC, annular combustor,
#                            1-stage HPT, 1-stage LPT, afterburner, axisymmetric thrust-vectoring nozzle, gearbox on top
#   APS3200 (A320 APU)       single shaft: centrifugal load compressor, centrifugal power compressor, reverse-flow
#                            annular combustor, 2-stage axial turbine, front gearbox with the generator and starter
from lib import *

LO, HI = pi, TAU


def _bearing(axis, at, ri, ro, w, sub):
    rm, rb = (ri + ro) / 2, (ro - ri) * 0.32
    races = merge([tf(tube(ri + (ro - ri) * 0.3, ri, w, axis), (at, 0, 0)), tf(tube(ro, ro - (ro - ri) * 0.3, w, axis), (at, 0, 0))])
    obj(races, 'steel', None, sub)
    obj(ring_of(14, lambda a, i: place(sphere(rb, 10), axis, at, rm, a)), 'chrome', None, sub, smooth=None)


def _flange(at, r, nb, w=0.018, h=0.022, m='cast'):
    obj(tf(lathe([(-w / 2, r), (-w / 2, r + h), (w / 2, r + h), (w / 2, r)], 'x', 72, LO, HI, close=True), (at, 0, 0)), m)
    if nb:
        obj(bolts(nb, r + h * 0.55, 'x', at + w / 2, 0.009, 0.008, LO, HI, full=False), 'steel')


def _interp(prof):
    def f(x):
        for (x0, r0), (x1, r1) in zip(prof, prof[1:]):
            if x1 <= x <= x0:
                return r0 + (r1 - r0) * (x - x0) / (x1 - x0)
        return prof[0][1] if x > prof[0][0] else prof[-1][1]
    return f


def _stage(parent, x, rh, rt, n, chord, m, sub, rotor=True, ns=3):
    """one bladed row: rotor blades (twisted) or stator vanes (straight, opposite stagger)"""
    if rotor:
        obj(blade_row(n, 'x', x, rh, rt, chord, chord * 0.85, 34, 52, t0=0.07, camber=0.05, ns=ns, n=6), m, parent, sub)
    else:
        obj(blade_row(n, 'x', x, rh, rt, chord * 0.8, chord * 0.8, -30, -30, t0=0.06, camber=0.05, ns=2, n=6), m, parent, sub)


def _disc(parent, x, rh, w, m, bore=0.04):
    obj(lathe([(x - w / 2, bore), (x + w / 2, bore), (x + w * 0.3, rh * 0.6), (x + w * 0.6, rh), (x - w * 0.6, rh), (x - w * 0.3, rh * 0.6)], 'x', 48, close=True), m, parent)


def _flames(x, rc, n, r=0.016, k=3.2):
    for i in range(n):
        obj(place(sphere(r, 10, scale=(k, 1, 1)), 'x', x, rc, i * TAU / n), 'flame', name='flame', flicker=round(i * 1.7, 2), solo=1)


def _liner(xc, rc, ax, ar, sub='combustor', a0=LO, a1=HI):
    pts = [(xc + ax * cos(t), rc + ar * sin(t)) for t in [radians(25 + k * 15.5) for k in range(21)]]
    pts += [(xc + ax * 0.82 * cos(t), rc + ar * 0.74 * sin(t)) for t in [radians(335 - k * 15.5) for k in range(21)]]
    obj(lathe(pts, 'x', 64, a0, a1, close=True), 'tbc', None, sub)
    for d in (-0.4, 0, 0.4):
        obj(lathe([(xc + d * ax - 0.003, rc + ar * 1.02), (xc + d * ax + 0.003, rc + ar * 1.02), (xc + d * ax + 0.003, rc + ar * 1.08), (xc + d * ax - 0.003, rc + ar * 1.08)], 'x', 64, a0, a1, close=True), 'inconel', None, sub)


def _nozzles(x, r_out, rc, n, sub='combustor'):
    """fuel nozzles from the outer case into the combustor dome, and their manifold (lower half: the top is cut away)"""
    obj(tf(torus(r_out, 0.008, 'x', 64, 8, LO, HI), (x, 0, 0)), 'brass', None, sub)
    def one(a, i):
        b = merge([rod((x, r_out, 0), (x - 0.02, rc + 0.01, 0), 0.007, 8), tf(cyl(0.012, 0.025, 'x', 12), (x - 0.03, rc, 0))])
        return rot_about(b, 'x', a - pi)
    obj(ring_of(n // 2, one, LO + pi / n, HI + pi / n), 'steel', None, sub)


# ======================================================================================== CFM56-5B
def cfm56():
    RF = 0.65                                   # 1.735 m fan at 0.75 units / m
    lp = grp(name='lp_spool', spin='x:6')
    hp = grp(name='hp_spool', spin='x:11')
    # fan case and inlet lip (lower half), abradable rub strip, the containment ribs and flanges
    obj(lathe([(1.0, RF + 0.04), (0.97, RF + 0.11), (0.88, RF + 0.13), (0.62, RF + 0.125), (0.44, RF + 0.08), (0.44, RF + 0.045),
               (0.58, RF + 0.03), (0.74, RF + 0.008), (0.86, RF + 0.008), (0.98, RF + 0.025)], 'x', 96, LO, HI, close=True), 'case_paint', bevel=0.004)
    obj(lathe([(0.86, RF + 0.004), (0.72, RF + 0.004), (0.72, RF + 0.012), (0.86, RF + 0.012)], 'x', 96, LO, HI, close=True), 'paint_grey')
    for x in (0.84, 0.76, 0.6):
        _flange(x, RF + 0.125, 36 if x != 0.76 else 0)
    # conical spinner with the white swirl mark (it lets the ground crew see the fan is turning)
    obj(lathe([(1.03, 0.0), (1.025, 0.02)] + [(1.02 - 0.22 * s, 0.025 + 0.175 * s) for s in (0.1, 0.3, 0.5, 0.7, 0.9, 1.0)] + [(0.76, 0.2), (0.76, 0)], 'x', 64), 'polish', lp, smooth=35)
    sw = []
    for k in range(25):
        s = 0.1 + 0.9 * k / 24
        x, r, a = 1.02 - 0.22 * s, 0.025 + 0.175 * s + 0.003, s * 2.6
        sw.append((x, r * sin(a), -r * cos(a)))
    pipe(sw, 0.006, 'paint_white', lp, res=4, bres=1)
    # fan: 36 shroudless titanium blades on a dovetail disc
    obj(blade_row(36, 'x', 0.79, 0.205, RF - 0.006, 0.17, 0.24, 20, 63, t0=0.08, t1=0.028, camber=0.05, ns=9, n=10), 'titan', lp, 'fan')
    obj(lathe([(0.86, 0.06), (0.86, 0.205), (0.71, 0.205), (0.71, 0.06)], 'x', 64, close=True), 'titan', lp)
    # booster: 4 stages on the fan shaft, with its stators
    obj(lathe([(0.71, 0.2), (0.48, 0.21), (0.48, 0.19), (0.71, 0.18)], 'x', 48, close=True), 'titan', lp)
    for k in range(4):
        x = 0.66 - k * 0.05
        _stage(lp, x, 0.205, 0.33 - k * 0.012, 52 + 6 * k, 0.035, 'titan', 'compressor')
        _stage(None, x - 0.024, 0.21, 0.335 - k * 0.012, 60 + 6 * k, 0.03, 'steel', 'compressor', rotor=False)
    # splitter, booster case, outlet guide vanes and the fan-frame struts across the bypass duct
    obj(lathe([(0.7, 0.345), (0.67, 0.36), (0.46, 0.37), (0.46, 0.335), (0.67, 0.335)], 'x', 72, LO, HI, close=True), 'alu', bevel=0.003)
    obj(blade_row(60, 'x', 0.56, 0.37, RF + 0.015, 0.075, 0.08, 8, 8, t0=0.06, camber=0.09, ns=3, n=6), 'alu')
    obj(ring_of(12, lambda a, i: rot_about(box(0.06, RF - 0.36, 0.022, (0.47, (RF + 0.37) / 2, 0)), 'x', a)), 'cast', bevel=0.004)
    # core case (lower half)
    prof = [(0.46, 0.33), (0.4, 0.3), (0.0, 0.24), (-0.08, 0.3), (-0.3, 0.3), (-0.38, 0.28), (-0.76, 0.33)]
    core = _interp(prof)
    obj(lathe([(x, r + 0.02) for x, r in prof] + [(x, r + 0.004) for x, r in reversed(prof)], 'x', 72, LO, HI, close=True), 'cast', bevel=0.003)
    for x in (0.4, 0.2, 0.0, -0.08, -0.3, -0.38, -0.75):
        _flange(x, core(x) + 0.02, 24)
    # HPC: 9 stages; the inlet guide vanes and first three stator rows are variable, moved by unison rings
    for s in range(9):
        x = 0.39 - s * 0.046
        rh, rt = 0.12 + s * 0.008, core(x) - 0.004
        _stage(hp, x, rh, rt, 38 + 4 * s, 0.036 - s * 0.0015, 'titan', 'compressor')
        _disc(hp, x, rh, 0.026, 'titan')
        _stage(None, x - 0.024, rh + 0.004, rt + 0.004, 50 + 4 * s, 0.03, 'steel', 'compressor', rotor=False)
    rings = bmesh.new()
    for s in range(4):
        x = 0.39 + 0.024 - s * 0.046 - 0.048
        add(rings, tf(torus(core(x) + 0.06, 0.006, 'x', 64, 6, LO, HI), (x, 0, 0)))
        add(rings, ring_of(18, lambda a, i: place(box(0.03, 0.04, 0.006), 'x', x + 0.012, core(x) + 0.04, a), LO, HI, full=False))
    obj(rings, 'steel')
    obj(merge([rod((0.42, -0.3, 0.33), (0.12, -0.28, 0.32), 0.022, 16), rod((0.12, -0.28, 0.32), (0.0, -0.27, 0.31), 0.01, 10)]), 'case_paint', bevel=0.003)
    obj(tf(tube(0.05, 0.04, 0.78, 'x', 32), (0.03, 0, 0)), 'steel', hp)
    # single annular combustor, 20 fuel nozzles and two igniters, flame
    rc = 0.215
    _liner(-0.19, rc, 0.1, 0.05)
    _nozzles(-0.08, 0.31, rc, 20)
    obj(merge([rod((-0.15, -0.32, 0.05), (-0.15, -0.26, 0.04), 0.01, 10), rod((-0.15, -0.32, -0.05), (-0.15, -0.26, -0.04), 0.01, 10)]), 'ceramic', None, 'combustor')
    _flames(-0.2, rc, 20)
    # HPT (1 stage) on the HP spool; LPT (4 stages) on the fan shaft; turbine rear frame
    obj(blade_row(40, 'x', -0.285, 0.17, core(-0.285) - 0.006, 0.04, 0.04, -50, -50, t0=0.13, camber=0.1, ns=2, n=6), 'inconel', None, 'turbine')
    obj(blade_row(80, 'x', -0.32, 0.175, core(-0.32) - 0.008, 0.034, 0.03, 40, 52, t0=0.15, camber=0.1, ns=3, n=6), 'hot', hp, 'turbine')
    _disc(hp, -0.32, 0.175, 0.03, 'hot', 0.05)
    for s in range(4):
        x = -0.41 - s * 0.085
        rt = core(x) - 0.006
        obj(blade_row(110 - 6 * s, 'x', x, 0.17 + s * 0.006, rt, 0.034, 0.03, 38, 56, t0=0.12, camber=0.09, ns=3, n=6), 'inconel', lp, 'turbine')
        obj(blade_row(90, 'x', x + 0.04, 0.175 + s * 0.006, rt + 0.004, 0.03, 0.03, -42, -42, t0=0.1, camber=0.08, ns=2, n=6), 'inconel', None, 'turbine')
        _disc(lp, x, 0.17 + s * 0.006, 0.026, 'inconel')
    obj(blade_row(16, 'x', -0.74, 0.08, 0.32, 0.06, 0.06, 0, 0, t0=0.14, camber=0.0, ns=2, n=6), 'inconel')
    obj(tf(cyl(0.025, 1.65, 'x', 20), (0.04, 0, 0)), 'steel', lp)
    # bearings: #1 and #2 under the fan, #3 (HP thrust) at the HPC front, #4/#5 at the turbine rear frame
    for x, ri, ro in ((0.68, 0.025, 0.06), (0.6, 0.025, 0.06), (0.43, 0.05, 0.085), (-0.74, 0.025, 0.06)):
        _bearing('x', x, ri, ro, 0.028, 'bearings')
        obj(tf(tube(ro + 0.02, ro, 0.05, 'x', 40), (x, 0, 0)), 'cast')
    # exhaust plug and core nozzle
    obj(lathe([(-0.76, 0.17), (-0.86, 0.15), (-0.95, 0.09), (-1.0, 0.0)], 'x', 48), 'inconel', smooth=None)
    obj(lathe([(-0.76, 0.335), (-0.96, 0.28), (-0.96, 0.268), (-0.76, 0.322)], 'x', 72, LO, HI, close=True), 'inconel')
    # accessory gearbox at the bottom of the fan case (IDG, starter, fuel pump/HMU, hydraulic pump) and the oil tank
    yb = -(RF + 0.2)
    obj(box(0.42, 0.1, 0.5, (0.64, yb, 0)), 'cast', bevel=0.02)
    obj(merge([tf(cyl(0.09, 0.22, 'y', 32), (0.6, yb - 0.15, 0.14)), tf(cyl(0.07, 0.16, 'y', 32), (0.72, yb - 0.12, -0.14))]), 'case_paint', bevel=0.01)
    obj(tf(cyl(0.06, 0.14, 'y', 24), (0.56, yb - 0.11, -0.12)), 'alu', bevel=0.008)
    obj(rod((0.45, -0.24, 0), (0.6, yb + 0.05, 0), 0.016, 12), 'steel')
    a = 1.27 * pi
    tank = box(0.26, 0.09, 0.18, (0, RF + 0.2, 0))
    obj(tf(rot_about(tank, 'x', a - pi / 2), (0.66, 0, 0)), 'case_paint', None, 'oil system', bevel=0.03, bseg=3)
    gl = tf(cyl(0.025, 0.012, 'y', 20), (0, RF + 0.25, 0.0))
    obj(tf(rot_about(gl, 'x', a - pi / 2), (0.6, 0, 0)), 'glass', None, 'oil system')
    tp = lambda r, x: (x, r * sin(a), -r * cos(a))
    pipe([[tp(RF + 0.17, 0.6), (0.6, yb + 0.05, 0.12), (0.62, -0.36, 0.1), (0.66, -0.08, 0.02)],
          [(0.7, yb + 0.03, -0.1), (0.3, -0.42, -0.2), (-0.3, -0.38, -0.18), (-0.74, -0.32, -0.08), (-0.74, -0.08, -0.02)]], 0.01, 'steel', None, 'oil system')
    # dressings along the core
    pipe([[(0.4, -0.12, 0.33), (0.0, -0.12, 0.27), (-0.2, -0.1, 0.33), (-0.7, -0.12, 0.35)], [(0.4, -0.18, 0.31), (0.0, -0.17, 0.24), (-0.2, -0.17, 0.3), (-0.7, -0.17, 0.32)]], 0.01, 'brass')
    pipe([(0.4, -0.22, -0.28), (0.0, -0.2, -0.23), (-0.2, -0.22, -0.29), (-0.7, -0.2, -0.31)], 0.014, 'olive')
    return [['fan', 'Fan (36 blades)', [0.82, RF + 0.14, 0]], ['compressor', 'Booster & 9-stage HPC', [0.2, 0.36, 0]],
            ['combustor', 'Annular combustor', [-0.19, 0.31, 0.05]], ['turbine', 'HP & 4-stage LP turbine', [-0.5, 0.38, 0]],
            ['bearings', 'Bearings', [0.6, -0.06, 0.1]], ['oil system', 'Gearbox & oil system', [0.64, yb - 0.25, 0.1]]]


# ======================================================================================== afterburning fighter engines
def fighter(kind='f404'):
    al = kind == 'al31'
    RF = 0.205 if al else 0.235                  # fan tip
    RM = 0.29 if al else 0.25                    # max casing (afterburner)
    nf, nc = (4, 9) if al else (3, 7)
    lp = grp(name='lp_spool', spin='x:7')
    hp = grp(name='hp_spool', spin='x:12')
    xf = [1.06 - k * 0.07 for k in range(nf)]
    x_split = xf[-1] - 0.05
    xh = [x_split - 0.04 - k * 0.042 for k in range(nc)]
    xc = xh[-1] - 0.12                           # combustor
    xhpt, xlpt = xc - 0.13, xc - 0.2
    xab0, xab1 = xlpt - 0.08, -0.8               # afterburner duct
    # outer case: titanium over the fan and compressor, heat-tinted over the afterburner (lower half)
    outer = [(1.14, RF + 0.02), (x_split, RF + 0.025), (xc, RM - 0.02), (xab0, RM), (xab1, RM), (xab1 - 0.03, RM - 0.01)]
    oc = _interp(outer)
    front = [p for p in outer if p[0] >= xc]
    obj(lathe([(x, r + 0.015) for x, r in front] + [(x, r) for x, r in reversed(front)], 'x', 72, LO, HI, close=True), 'titan', bevel=0.002)
    back = [(xc, oc(xc)), (xab0, RM), (xab1, RM), (xab1 - 0.03, RM - 0.01)]
    obj(lathe([(x, r + 0.015) for x, r in back] + [(x, r) for x, r in reversed(back)], 'x', 72, LO, HI, close=True), 'hot', bevel=0.002)
    for x in [1.12, x_split, xh[nc // 2], xc, xab0, (xab0 + xab1) / 2, xab1 + 0.01]:
        _flange(x, oc(x) + 0.015, 20, 0.014, 0.016, 'cast')
    # variable inlet guide vanes, bullet nose
    obj(blade_row(20, 'x', 1.11, 0.07, RF + 0.01, 0.05, 0.05, -10, -10, t0=0.1, camber=0.06, ns=2, n=6), 'steel', None, 'fan')
    obj(lathe([(1.2, 0), (1.17, 0.04), (1.12, 0.065), (1.06, 0.07), (1.06, 0)], 'x', 40), 'titan', None, smooth=None)
    obj(tf(torus(RF + 0.04, 0.005, 'x', 64, 6, LO, HI), (1.11, 0, 0)), 'steel', None, 'fan')
    # fan: nf stages, blades getting shorter
    for k, x in enumerate(xf):
        rh, rt = 0.07 + k * 0.022, RF - k * 0.008
        obj(blade_row(28 + 8 * k, 'x', x, rh, rt, 0.06 - k * 0.006, 0.07 - k * 0.006, 30, 58, t0=0.07, t1=0.035, camber=0.05, ns=6, n=8), 'titan', lp, 'fan')
        _disc(lp, x, rh, 0.035, 'titan')
        if k < nf - 1:
            _stage(None, x - 0.035, rh + 0.01, rt + 0.006, 44 + 6 * k, 0.04, 'steel', 'fan', rotor=False)
    # splitter: the bypass duct is a thin annulus round the core
    core_prof = [(x_split, RF * 0.78), (xh[-1], RF * 0.62), (xc + 0.05, RF * 0.74), (xlpt - 0.03, RF * 0.78)]
    core = _interp(core_prof)
    obj(lathe([(x_split + 0.02, RF * 0.8)] + [(x, r + 0.012) for x, r in core_prof] + [(x, r) for x, r in reversed(core_prof)], 'x', 72, LO, HI, close=True), 'cast', bevel=0.002)
    # HPC
    for s, x in enumerate(xh):
        rh, rt = RF * (0.38 + 0.025 * s), core(x) - 0.004
        _stage(hp, x, rh, rt, 34 + 4 * s, 0.03 - s * 0.001, 'titan', 'compressor')
        _disc(hp, x, rh, 0.022, 'titan')
        _stage(None, x - 0.021, rh + 0.004, rt + 0.004, 44 + 4 * s, 0.026, 'steel', 'compressor', rotor=False)
    obj(tf(tube(0.045, 0.035, xh[0] - xhpt + 0.06, 'x', 24), ((xh[0] + xhpt) / 2, 0, 0)), 'steel', hp)
    # combustor
    rc = RF * 0.64
    _liner(xc, rc, 0.09, 0.04)
    _nozzles(xc + 0.1, oc(xc + 0.1) - 0.01, rc, 18)
    _flames(xc - 0.01, rc, 18, 0.013)
    # turbines
    obj(blade_row(36, 'x', xhpt + 0.04, RF * 0.5, core(xhpt + 0.04) - 0.004, 0.035, 0.035, -50, -50, t0=0.13, camber=0.1, ns=2, n=6), 'inconel', None, 'turbine')
    obj(blade_row(64, 'x', xhpt, RF * 0.52, core(xhpt) - 0.006, 0.03, 0.028, 40, 52, t0=0.15, camber=0.1, ns=3, n=6), 'hot', hp, 'turbine')
    _disc(hp, xhpt, RF * 0.52, 0.03, 'hot', 0.05)
    obj(blade_row(36, 'x', xlpt + 0.035, RF * 0.5, core(xlpt) - 0.002, 0.032, 0.032, -46, -46, t0=0.12, camber=0.09, ns=2, n=6), 'inconel', None, 'turbine')
    obj(blade_row(60, 'x', xlpt, RF * 0.5, core(xlpt) + 0.0, 0.03, 0.028, 40, 55, t0=0.12, camber=0.09, ns=3, n=6), 'inconel', lp, 'turbine')
    _disc(lp, xlpt, RF * 0.5, 0.028, 'inconel')
    obj(tf(cyl(0.022, 1.15 - xlpt, 'x', 16), ((1.1 + xlpt) / 2, 0, 0)), 'steel', lp)
    for x, ri, ro in ((xf[-1] - 0.03, 0.022, 0.05), (xh[0] + 0.03, 0.045, 0.07), (xlpt - 0.04, 0.022, 0.05)):
        _bearing('x', x, ri, ro, 0.022, 'bearings')
    # mixer and tail cone, afterburner: spray bars, V-gutter flame holders, perforated screech liner
    obj(lathe([(xlpt - 0.04, RF * 0.45), (xlpt - 0.22, 0.03), (xlpt - 0.24, 0)], 'x', 40), 'inconel', smooth=None)
    obj(ring_of(12, lambda a, i: rot_about(box(0.12, 0.05, 0.012, (xlpt - 0.08, core(xlpt) + 0.02, 0)), 'x', a)), 'inconel')
    xs = xab0 - 0.03
    obj(merge([tf(torus(r, 0.006, 'x', 48, 6), (xs, 0, 0)) for r in (RM * 0.35, RM * 0.65)] +
              [rot_about(tf(rod((0, RM * 0.2, 0), (0, RM * 0.85, 0), 0.005, 6), (xs, 0, 0)), 'x', k * TAU / 16) for k in range(16)]), 'brass', None, 'afterburner')
    vg = bmesh.new()
    for r in (RM * 0.3, RM * 0.6):
        add(vg, tf(lathe([(0.0, r), (-0.05, r + 0.025), (-0.05, r + 0.018), (-0.006, r), (-0.05, r - 0.018), (-0.05, r - 0.025)], 'x', 64, close=True), (xs - 0.07, 0, 0)))
    for k in range(8):
        add(vg, rot_about(tf(box(0.05, RM * 0.4, 0.02, (0, RM * 0.45, 0)), (xs - 0.095, 0, 0)), 'x', k * TAU / 8))
    obj(vg, 'inconel', None, 'afterburner')
    obj(lathe([(xab0, RM - 0.03), (xab1, RM - 0.03), (xab1, RM - 0.024), (xab0, RM - 0.024)], 'x', 72, LO, HI, close=True), 'inconel', None, 'afterburner')
    holes = bmesh.new()
    for k in range(14):
        for j in range(10):
            add(holes, place(sphere(0.005, 6), 'x', xab0 - 0.04 - k * (xab0 - xab1 - 0.08) / 13, RM - 0.031, LO + (j + 0.5) * pi / 10))
    obj(holes, 'dark', smooth=None)
    for i in range(16):
        obj(place(sphere(0.02, 10, scale=(4.5, 1, 1)), 'x', xs - 0.18, RM * (0.3 if i % 2 else 0.6), i * TAU / 16), 'flame', name='flame', flicker=round(i * 1.3, 2), solo=1)
    # nozzle: convergent petals and seals, then divergent petals; the AL-31FP's swivels on its gimbal ring
    nz = grp((xab1, 0, 0), name='nozzle', **({'wobble': '0.06:0.7'} if al else {}))
    n = 16
    pet, seal = bmesh.new(), bmesh.new()
    rt = RM * 0.68
    for k in range(n):
        a = k * TAU / n
        add(pet, lathe([(-0.02, RM - 0.012), (-0.17, rt), (-0.17, rt + 0.008), (-0.02, RM - 0.004)], 'x', 3, a - 0.17, a + 0.17, close=True))
        add(pet, lathe([(-0.17, rt), (-0.33, rt * 1.18), (-0.33, rt * 1.18 + 0.007), (-0.17, rt + 0.008)], 'x', 3, a - 0.16, a + 0.16, close=True))
        add(seal, lathe([(-0.02, RM - 0.003), (-0.17, rt + 0.009), (-0.33, rt * 1.18 + 0.008), (-0.33, rt * 1.18 + 0.013), (-0.17, rt + 0.014), (-0.02, RM + 0.002)], 'x', 2, a + pi / n - 0.06, a + pi / n + 0.06, close=True))
    obj(pet, 'inconel', nz, 'afterburner')
    obj(seal, 'hot', nz)
    obj(tf(torus(RM + 0.02, 0.012, 'x', 64, 8), (-0.03, 0, 0)), 'steel', nz)
    acts = []
    for k in range(4 if al else 3):
        a = LO + (k + 0.5) * pi / (4 if al else 3) - pi / 2     # on the lower half, with the case
        acts.append(rot_about(rod((xab1 + 0.28, RM + 0.04, 0), (xab1 - 0.02, RM + 0.03, 0), 0.018 if al else 0.014, 12), 'x', a))
    obj(merge(acts), 'case_paint', None, None, bevel=0.002)
    # accessories: the F404's gearbox hangs underneath, the AL-31FP's sits on top
    yg = (RF + 0.12) if al else -(RF + 0.1)
    obj(box(0.42, 0.09, 0.2, (x_split - 0.08, yg, 0)), 'cast', bevel=0.02)
    obj(merge([tf(cyl(0.05, 0.14, 'y', 24), (x_split - 0.2, yg + (0.1 if al else -0.1), 0.06)), tf(cyl(0.04, 0.12, 'y', 24), (x_split + 0.05, yg + (0.09 if al else -0.09), -0.06))]), 'case_paint', bevel=0.006)
    obj(rod((x_split - 0.02, 0, 0), (x_split - 0.02, yg, 0), 0.012, 10), 'steel')
    obj(box(0.2, 0.08, 0.12, (xh[2], -(RF + 0.06), 0.14)), 'case_paint', None, 'oil system', bevel=0.025, bseg=3)
    pipe([[(xh[2], -(RF + 0.06), 0.1), (xh[0], -(RF * 0.9), 0.04), (xh[0] + 0.03, -0.08, 0.0)],
          [(xh[2] - 0.08, -(RF + 0.05), 0.12), (xc, -(RM * 0.95), 0.1), (xlpt - 0.04, -(RM * 0.85), 0.06), (xlpt - 0.04, -0.06, 0)]], 0.008, 'steel', None, 'oil system')
    pipe([[(1.0, -0.06, RF + 0.04), (xc, -0.06, RM + 0.01), (xab1 + 0.1, -0.06, RM + 0.03)], [(1.0, -0.11, RF + 0.035), (xc, -0.11, RM - 0.0), (xab1 + 0.1, -0.11, RM + 0.025)]], 0.008, 'brass')
    pipe([(0.9, -0.14, -(RF + 0.035)), (xc, -0.13, -(RM + 0.0)), (xab1 + 0.15, -0.13, -(RM + 0.03))], 0.011, 'olive')
    return [['fan', f'{nf}-stage fan', [xf[1], RF + 0.1, 0]], ['compressor', f'{nc}-stage compressor', [xh[nc // 2], RF + 0.08, 0]],
            ['combustor', 'Annular combustor', [xc, -(RM + 0.06), 0.1]], ['turbine', 'HP & LP turbines', [xlpt + 0.05, RM + 0.08, 0]],
            ['afterburner', 'Afterburner', [(xab0 + xab1) / 2, RM + 0.08, 0]],
            ['nozzle', 'Thrust-vectoring nozzle' if al else 'Variable nozzle', [xab1 - 0.2, -(RM + 0.06), 0.1]],
            ['oil system', 'Oil system', [xh[2], -(RF + 0.16), 0.2]]]


# ======================================================================================== APS3200 APU
def apu():
    sh = grp(name='apu_shaft', spin='x:12')
    # front gearbox: generator, starter and fuel control on it, oil sump below
    obj(box(0.26, 0.5, 0.5, (0.86, -0.02, 0)), 'cast', None, 'oil system', bevel=0.03, bseg=3)
    obj(merge([tf(cyl(0.16, 0.34, 'x', 40), (1.15, 0.06, 0.0))]), 'case_paint', bevel=0.012)
    obj(bolts(12, 0.14, 'x', 0.99, 0.01, 0.01, face=-1), 'steel')
    obj(tf(cyl(0.07, 0.18, 'z', 32), (0.84, -0.12, 0.33)), 'dark', bevel=0.008)
    obj(box(0.16, 0.14, 0.12, (0.84, 0.12, -0.31)), 'alu', bevel=0.015)
    obj(box(0.24, 0.1, 0.4, (0.86, -0.32, 0)), 'cast', None, 'oil system', bevel=0.02)
    obj(tf(cyl(0.03, 0.01, 'z', 20), (0.86, -0.3, 0.205)), 'glass', None, 'oil system')
    obj(merge([tf(cyl(0.035, 0.05, 'y', 6), (0.92, -0.39, 0.1)), tf(cyl(0.025, 0.06, 'y', 16), (0.92, -0.42, 0.1))]), 'steel', None, 'oil system')
    # load compressor (feeds the bleed air) in its scroll, inlet plenum and screen above, bleed duct
    obj(tf(lathe([(0.12, 0.0), (0.12, 0.05), (0.0, 0.24), (-0.03, 0.27), (-0.05, 0.27), (-0.05, 0)], 'x', 48), (0.6, 0, 0)), 'titan', sh, 'compressor')
    obj(ring_of(17, lambda a, i: place(rot_about(box(0.14, 0.13, 0.008, (0, 0, 0)), 'x', a), 'x', 0.62, 0.15, a)), 'titan', sh, 'compressor')
    obj(tf(torus(0.33, 0.07, 'x', 48, 12, LO, HI), (0.53, 0, 0)), 'alu')
    pipe([(0.53, 0.36, 0.1), (0.53, 0.45, 0.25), (0.53, 0.55, 0.3)], 0.07, 'alu', res=10)
    obj(box(0.36, 0.12, 0.6, (0.62, 0.42, 0)), 'alu_dark', bevel=0.02)
    obj(tf(lathe([(-0.06, 0.29), (0.06, 0.29), (0.06, 0.295), (-0.06, 0.295)], 'x', 64, LO, HI, close=True), (0.66, 0, 0)), 'shell')
    obj(merge([tf(torus(0.29, 0.003, 'x', 64, 4, LO, HI), (0.62 + k * 0.025, 0, 0)) for k in range(5)]), 'dark')
    # power compressor and diffuser
    obj(tf(lathe([(0.1, 0.0), (0.1, 0.045), (0.0, 0.21), (-0.025, 0.23), (-0.04, 0.23), (-0.04, 0)], 'x', 48), (0.32, 0, 0)), 'titan', sh, 'compressor')
    obj(ring_of(15, lambda a, i: place(rot_about(box(0.12, 0.11, 0.008), 'x', a), 'x', 0.34, 0.13, a)), 'titan', sh, 'compressor')
    obj(tf(tube(0.34, 0.24, 0.03, 'x', 64, LO, HI), (0.26, 0, 0)), 'alu', None, 'compressor')
    obj(ring_of(10, lambda a, i: place(rot_about(box(0.02, 0.09, 0.02), 'x', a), 'x', 0.26, 0.29, a), LO, HI, full=False), 'alu', None, 'compressor')
    # case (lower half)
    obj(lathe([(0.28, 0.36), (0.0, 0.38), (-0.38, 0.38), (-0.45, 0.3), (-0.45, 0.28), (-0.36, 0.36), (0.0, 0.36), (0.28, 0.34)], 'x', 72, LO, HI, close=True), 'cast', bevel=0.003)
    for x in (0.27, -0.0, -0.4):
        _flange(x, 0.37, 16)
    # reverse-flow annular combustor: air runs back outside the liner, turns, burns and flows forward into the turbine
    pts = [(-0.18 + 0.15 * cos(t), 0.29 + 0.05 * sin(t)) for t in [radians(-155 + k * 15.5) for k in range(21)]]
    pts += [(-0.18 + 0.13 * cos(t), 0.29 + 0.035 * sin(t)) for t in [radians(155 - k * 15.5) for k in range(21)]]
    obj(lathe(pts, 'x', 64, LO, HI, close=True), 'tbc', None, 'combustor')
    obj(lathe([(-0.03, 0.17), (-0.03, 0.25), (-0.0, 0.27), (0.02, 0.27), (0.02, 0.255), (0.0, 0.255), (-0.015, 0.17)], 'x', 64, LO, HI, close=True), 'inconel', None, 'combustor')
    _nozzles(-0.33, 0.37, 0.29, 12)
    _flames(-0.24, 0.29, 14, 0.014, 4)
    # two-stage axial turbine
    for k, x in enumerate((-0.06, -0.13)):
        obj(blade_row(36, 'x', x + 0.032, 0.11, 0.2 + k * 0.01, 0.03, 0.03, -48, -48, t0=0.13, camber=0.1, ns=2, n=6), 'inconel', None, 'turbine')
        obj(blade_row(48, 'x', x, 0.12, 0.2 + k * 0.01, 0.03, 0.028, 40, 52, t0=0.15, camber=0.1, ns=3, n=6), 'hot', sh, 'turbine')
        _disc(sh, x, 0.12, 0.028, 'hot')
    obj(tf(cyl(0.03, 1.15, 'x', 20), (0.3, 0, 0)), 'steel', sh)
    for x in (0.72, 0.12, -0.2):
        _bearing('x', x, 0.03, 0.06, 0.024, 'bearings')
    # exhaust
    obj(lathe([(-0.2, 0.08), (-0.4, 0.05), (-0.48, 0)], 'x', 40), 'inconel', smooth=None)
    obj(lathe([(-0.18, 0.22), (-0.48, 0.26), (-0.92, 0.27), (-0.92, 0.255), (-0.48, 0.245), (-0.18, 0.205)], 'x', 64, LO, HI, close=True), 'hot', None, 'exhaust')
    pipe([[(0.7, -0.42, 0.12), (0.4, -0.42, 0.2), (0.1, -0.4, 0.22), (0.12, -0.08, 0.04)], [(0.7, -0.42, -0.12), (0.0, -0.42, -0.2), (-0.2, -0.38, -0.2), (-0.2, -0.08, -0.04)]], 0.01, 'steel', None, 'oil system')
    return [['compressor', 'Load & power compressors', [0.5, 0.62, 0.2]], ['combustor', 'Reverse-flow combustor', [-0.18, -0.46, 0.15]],
            ['turbine', 'Two-stage turbine', [-0.1, 0.3, 0.1]], ['oil system', 'Gearbox, generator & oil', [0.95, -0.55, 0.2]], ['exhaust', 'Exhaust', [-0.75, 0.35, 0]]]
