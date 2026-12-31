"""Drawing fragments for the master_lib circuits (group and master schematics). A circuit function registers
schgen.frag(b, w, h, fn): fn(d) draws its parts with schdraw.Drawing calls in grid units from the fragment's
top-left corner; the block lays its fragments out in rows (schgen.flow) and puts any part no fragment drew in labelled
rows under them. Op-amp pins per unit: PP[unit] = (+, -, out); comparators of the LM2901 have their own (CPP)."""
PP = {1: (3, 2, 1), 2: (5, 6, 7)}
CPP = {1: (5, 4, 2), 2: (7, 6, 1), 3: (11, 10, 13), 4: (9, 8, 14)}


def pins(u, lm2901=False):
    return (CPP if lm2901 else PP)[u[1]]


def inv(d, src, out, u, rin, rf, cf, plus, src2=None, rin2=None):
    """Inverting stage (summer): src -> rin -> - input (and src2 -> rin2), rf // cf over the top, + to the net
    'plus' (a ground symbol when it is a ground). Parts turned by their nets.  24 x 15"""
    p = pins(u); node = d.nets(u[0])[str(p[1])]
    d.at(u[0], 16, 9, mirror='x', unit=u[1])
    d.h(rin, 3.5, 8, left=src, text='U' if rin.startswith('FB') else 'D'); d.w((0, 8), (2, 8)); d.port(src, (0, 8)); d.w((5, 8), (9, 8), (u[0], p[1]))
    d.w((9, 1), (9, 12 if rin2 else 8))
    d.h(rf, 12.5, 5, left=node, text='U'); d.w((9, 5), (11, 5)); d.w((14, 5), (20, 5))
    d.h(cf, 12.5, 1, left=node, text='U'); d.w((9, 1), (11, 1)); d.w((14, 1), (20, 1))
    d.w((20, 1), (20, 9)); d.w((u[0], p[2]), (23, 9)); d.port(out, (23, 9), 'R')
    if rin2:
        d.h(rin2, 3.5, 12, left=src2, text='D'); d.w((0, 12), (2, 12)); d.port(src2, (0, 12)); d.w((5, 12), (9, 12))
    if plus in ('GNDA', 'GNDD', 'GNDM'): d.w((u[0], p[0]), (12, 10), (12, 11)); ground(d, (12, 11), plus)
    else: d.w((u[0], p[0]), (11, 10)); d.port(plus, (11, 10))


def wiper_follower(d, src, out, u, cin, rsh, csh, rbo=None, final=None):
    """Follower on a pot wiper: src -> cin -> +, rsh and csh to ground; optional build-out rbo to 'final'.  24 x 10"""
    p = pins(u)
    d.at(u[0], 15, 4, unit=u[1], text='U')
    d.h(cin, 3.5, 3, left=src, text='U'); d.w((0, 3), (2, 3)); d.port(src, (0, 3)); d.w((5, 3), (u[0], p[0]))
    d.w((5, 3), (5, 4)); d.v(rsh, 5, 5.5, top=d.nets(cin)['2'] if d.nets(cin)['1'] == src else d.nets(cin)['1'], text='L')
    d.at(csh, 10.5, 4.5, text='L')
    d.w((u[0], p[2]), (19, 4), (19, 7), (12, 7), (u[0], p[1]))
    if rbo:
        d.h(rbo, 21.5, 4, left=d.nets(u[0])[str(p[2])], text='U'); d.w((19, 4), (20, 4))
        d.w((23, 4), (26, 4)); d.port(final, (26, 4), 'R')
    else:
        d.w((19, 4), (22, 4)); d.port(out, (22, 4), 'R')


def phones(d, src, u, cin, rsh, csh, buf, rout, rf, cf, rg, cg, caps, out):
    """Headphone composite: wiper follower-style input, OPA1612 driving the LME49600 inside the loop, 2R2 out; the
    4K7 from the output (after the 2R2) and the 100p from the op-amp's own output to the - node, 2K2 and its series capacitor
    (DC gain 1) to ground.  40 x 22"""
    p = pins(u); fin = d.nets(u[0])[str(p[0])]; fn = d.nets(u[0])[str(p[1])]; drv = d.nets(u[0])[str(p[2])]
    d.at(u[0], 16, 4, unit=u[1], text='U')
    d.h(cin, 3.5, 3, left=src, text='U'); d.w((0, 3), (2, 3)); d.port(src, (0, 3)); d.w((5, 3), (u[0], p[0]))
    d.w((5, 3), (5, 4)); d.v(rsh, 5, 5.5, top=fin, text='L'); d.at(csh, 11, 4.5, text='L')
    d.at(buf, 25, 4)                                                   # LME49600: in (2) left, out (4) right
    d.w((u[0], p[2]), (buf, 2))
    d.h(rout, 33.5, 4, left=d.nets(buf)['4'], text='U'); d.w((buf, 4), (32, 4)); d.w((35, 4), (39, 4)); d.port(out, (39, 4), 'R')
    d.w((u[0], p[1]), (13, 5), (13, 14))
    d.h(cf, 16.5, 10, left=fn, text='D'); d.w((13, 10), (15, 10)); d.w((18, 10), (20, 10), (20, 4))
    d.h(rf, 22.5, 14, left=fn, text='D'); d.w((13, 14), (21, 14)); d.w((24, 14), (37, 14), (37, 4))
    gn = d.v(rg, 13, 15.5, top=fn, text='L'); d.w((13, 17), (13, 17.5), (13, 18)); d.v(cg, 13, 19.5, top=gn)
    d.w((13, 17.5), (14, 17.5)); d.port(gn, (14, 17.5), 'R')
    for i, c in enumerate(caps): d.at(c, 27 + 7 * i, 19.5, rot=180 if d.nets(c)['1'] in GROUNDS else 0)


def part(d, r, x, y, unit=None):
    """One part, its pins labelled (connectors, headers, single parts)."""
    d.at(r, x, y, unit=unit)



def diff(d, inn, inp, out, u, r1, r2, r3, r4, c0, c1, shunts=(), c0n=2):
    """Difference amplifier (re-inverter, balanced receiver): inn -> r1 -> -, r2 // c0 over the top; inp -> r3 -> +,
    r4 and c1 from + to ground. shunts: (ring cap, tip cap, tip 1M) of a receiver's inputs.  30 x 18"""
    p = pins(u)
    d.at(u[0], 22, 9, mirror='x', unit=u[1])
    d.at(r1, 10.5, 8, rot=90, text='U'); d.w((0, 8), (r1, 1)); d.port(inn, (0, 8)); d.w((r1, 2), (u[0], p[1]))
    d.w((14, 1), (14, 8))
    d.at(r2, 18.5, 5, rot=90, text='U'); d.w((14, 5), (r2, 1)); d.w((r2, 2), (26, 5))
    d.at(c0, 18.5, 1, rot=270 if c0n == 2 else 90, text='U'); d.w((14, 1), (c0, c0n)); d.w((c0, 3 - c0n), (26, 1))
    d.w((26, 1), (26, 9)); d.w((u[0], p[2]), (29, 9)); d.port(out, (29, 9), 'R')
    d.at(r3, 10.5, 14, rot=90, text='U'); d.w((0, 14), (r3, 1)); d.port(inp, (0, 14))
    d.w((r3, 2), (15, 14), (15, 10), (u[0], p[0]))
    d.at(r4, 15, 15.5, text='L'); d.w((15, 14), (17, 14)); d.at(c1, 17, 15.5)
    if shunts:
        cr, ct, rt = shunts
        d.at(cr, 3, 9.5, text='L'); d.at(ct, 3, 15.5, text='L'); d.at(rt, 6, 15.5)


def noninv(d, src, out, u, cin, rsh, csh, rf, cf, rg, rb=None, cout=None, rout=None, post=None):
    """Non-inverting stage on a pot wiper: src -> cin -> +, rsh and csh to ground; - node with cf and rf to the output
    line below the stage and rg to ground. With rb / cout / rout: 47R build-out, coupler, 47K, then 'post'.  38 x 17"""
    p = pins(u)
    d.at(u[0], 18, 4, unit=u[1], text='U')
    d.at(cin, 3.5, 3, rot=90, text='U'); d.w((0, 3), (cin, 1)); d.port(src, (0, 3)); d.w((cin, 2), (u[0], p[0]))
    d.w((5, 3), (5, 4)); d.at(rsh, 5, 5.5, text='L'); d.at(csh, 11, 4.5, text='L')
    d.w((u[0], p[1]), (13, 5), (13, 13))
    d.at(cf, 16.5, 9, rot=270, text='D'); d.w((13, 9), (cf, 2)); d.w((cf, 1), (22, 9))
    d.at(rf, 16.5, 13, rot=270, text='D'); d.w((13, 13), (rf, 2)); d.w((rf, 1), (22, 13))
    d.at(rg, 13, 14.5, text='L')
    d.w((u[0], p[2]), (22, 4), (22, 13))
    if rb:
        d.at(rb, 25.5, 4, rot=90, text='U'); d.w((22, 4), (rb, 1))
        d.at(cout, 30.5, 4, rot=90, text='U'); d.w((rb, 2), (cout, 1))
        d.w((cout, 2), (37, 4)); d.port(post, (37, 4), 'R'); d.at(rout, 35, 5.5)
    else:
        d.w((22, 4), (25, 4)); d.port(out, (25, 4), 'R')


def follower(d, src, out, u, cap=None):
    """Unity follower, + on top, the loop under it; cap: a C from + to ground.  16 x 9"""
    p = pins(u)
    d.at(u[0], 8, 3, unit=u[1], text='U')
    d.w((0, 2), (u[0], p[0])); d.port(src, (0, 2))
    d.w((u[0], p[2]), (12, 3), (12, 6), (4, 6), (4, 4), (u[0], p[1]))
    d.w((12, 3), (15, 3)); d.port(out, (15, 3), 'R')
    if cap: d.at(cap, 2, 3.5, text='L')


def law_buffer(d, src, out, u, cap, parts):
    """The Delta's pan buffer (ED3344C, CS2 / CS2b): + on top, 1.22x (rf 2K2 // cf 22p out -> -, rg 10K - -> ground),
    rlaw 3K3 from the output back to the + input (the wiper); cap: a C from + to ground. parts: [rlaw, rf, rg, cf],
    filled when they are created (last, so no other ref moves).  16 x 14"""
    p = pins(u); rlaw, rf, rg, cf = parts
    d.at(u[0], 8, 3, unit=u[1], text='U')
    d.w((0, 2), (u[0], p[0])); d.port(src, (0, 2))
    d.w((u[0], p[2]), (12, 3)); d.w((12, 3), (15, 3)); d.port(out, (15, 3), 'R')
    d.at(rf, 8, 7, rot=90, text='U'); d.w((12, 3), (12, 7), (rf, 2)); d.w((rf, 1), (4, 7), (4, 4), (u[0], p[1]))
    d.at(cf, 8, 9, rot=90, text='D'); d.w((6.5, 7), (6.5, 9), (cf, 1)); d.w((cf, 2), (9.5, 9), (9.5, 7))
    d.at(rg, 4, 8.5, text='L'); d.gnd((rg, 2))
    d.at(rlaw, 7.5, -2, rot=90, text='U'); d.w((12, 3), (12, -2), (rlaw, 2)); d.w((rlaw, 1), (2, -2), (2, 2))
    if cap: d.at(cap, 2, 3.5, text='L')


def dim(d, src, dst, r, sw, unit):
    """C/Room dim, one side (CS7): r from src to dst with one pole of the DIM key across it; released, the pole shorts
    r (full level), latched it leaves r in (-20 dB into the C/ROOM pot). The latched throw is unconnected.  16 x 8"""
    com, rel = (2, 3) if unit == 1 else (5, 6)
    d.at(r, 7.5, 6, rot=90, text='D'); d.w((0, 6), (r, 1)); d.port(src, (0, 6)); d.w((r, 2), (15, 6)); d.port(dst, (15, 6), 'R')
    d.at(sw, 7.5, 2, unit=unit, text='U'); d.w((sw, com), (3, 2), (3, 6)); d.w((sw, rel), (12, 3), (12, 6))


def rx_buffers(d, tip, ring, tb, rb, ut, ur, st, sr, rt, rr, ot, orr, ct, cr):
    """Balanced receiver's input followers (docs/studies/ground_study.md G3b): per leg 1M to ground, 220R, 100p at the + input, a
    unity follower, a 100R build-out to the bridge.  32 x 17"""
    for src, dst, u, rs, rbias, cs, ro, y in ((tip, tb, ut, st, rt, ct, ot, 0), (ring, rb, ur, sr, rr, cr, orr, 9)):
        p = pins(u)
        d.at(rs, 7.5, y + 2, rot=90, text='U'); d.w((0, y + 2), (rs, 1)); d.port(src, (0, y + 2))
        d.at(rbias, 3, y + 3.5, text='L'); d.at(cs, 11, y + 3.5, text='L')
        d.at(u[0], 18, y + 3, unit=u[1], text='U'); d.w((rs, 2), (u[0], p[0]))
        d.w((u[0], p[2]), (22, y + 3), (22, y + 6), (14, y + 6), (14, y + 4), (u[0], p[1]))
        d.at(ro, 25.5, y + 3, rot=90, text='U'); d.w((22, y + 3), (ro, 1))
        d.w((ro, 2), (30, y + 3)); d.port(dst, (30, y + 3), 'R')


def insert(d, src, send, rr, dst, rs, cin, rin, rprot, cprot, u, rbo, cout, rout):
    """Insert: send through 75R; return: coupler, 47K, 1K + 100p, follower, 75R build-out, coupler, 47K.  39 x 12"""
    d.at(rs, 3.5, 1, rot=90); d.w((0, 1), (rs, 1)); d.port(src, (0, 1)); d.w((rs, 2), (8, 1)); d.port(send, (8, 1), 'R')
    d.at(cin, 3.5, 6, rot=90, text='U'); d.w((0, 6), (cin, 1)); d.port(rr, (0, 6))
    d.w((cin, 2), (7, 6)); d.at(rin, 7, 7.5, text='L')
    d.at(rprot, 10.5, 6, rot=90, text='U'); d.w((7, 6), (rprot, 1))
    d.at(cprot, 14, 7.5, text='L')
    p = pins(u)
    d.at(u[0], 20, 7, unit=u[1], text='U'); d.w((rprot, 2), (u[0], p[0]))
    d.w((u[0], p[2]), (24, 7), (24, 10), (16, 10), (16, 8), (u[0], p[1]))
    d.at(rbo, 26.5, 7, rot=90, text='U'); d.w((24, 7), (rbo, 1))
    d.at(cout, 31.5, 7, rot=90, text='U'); d.w((rbo, 2), (cout, 1))
    d.w((cout, 2), (38, 7)); d.port(dst, (38, 7), 'R'); d.at(rout, 36, 8.5)


def drv134(d, inp, op, on, u, cs_p, cs_n, cv_p, cv_n, rs=()):
    """DRV134 line driver: 10u NP from each Sense pin to its output, supply decoupling beside; rs: the CS4c resistors
    (output pin -> rs -> 10u), drawn in the loop ahead of each 10u.  30 x 15, 35 x 15 with rs"""
    k = 5 if rs else 0
    d.at(u, 8, 8)
    d.w((0, 8), (u, 4)); d.port(inp, (0, 8))
    d.w((u, 3), (3, 10), (3, 11)); d.gnd((3, 11))
    for (c, r, pin, sp, y, ys, side) in ((cs_p, rs[0] if rs else None, 8, 7, 4, 7, 'U'), (cs_n, rs[1] if rs else None, 1, 2, 12, 9, 'D')):
        d.at(c, 15.5 + k, y, rot=90, text=side)
        if r:
            d.at(r, 15.5, y, rot=90, text=side); d.w((u, pin), (13, (6 if pin == 8 else 10)), (13, y), (r, 1)); d.w((r, 2), (c, 1))
        else: d.w((u, pin), (13, (6 if pin == 8 else 10)), (13, y), (c, 1))
        d.w((u, sp), (18 + k, ys)); d.w((c, 2), (18 + k, y), (18 + k, ys)); d.w((18 + k, ys), (21 + k, ys))
        d.port(op if pin == 8 else on, (21 + k, ys), 'R')
    if cv_p: d.at(cv_p, 28 + k, 5.5); d.at(cv_n, 33 + k, 5.5, rot=180)


def relay(d, k, rcoil, dfly, nc_net):
    """G6K-2F-Y mute relay: coil from +VBUS through rcoil, flyback diode across the coil, driver at the bottom;
    contacts labelled (NO = driver side, COM = connector side, NC grounded).  24 x 15"""
    d.at(k, 9, 8)
    d.at(rcoil, 5, 2.5); d.w((rcoil, 1), (5, 0)); d.port('+VBUS', (5, 0), 'U'); d.w((rcoil, 2), (k, 1))
    d.at(dfly, 1, 8, rot=270, text='L'); d.w((dfly, 1), (1, 5), (k, 1)); d.w((dfly, 2), (1, 11), (k, 8))
    d.w((k, 8), (5, 13)); d.port('RLY_DRV', (5, 13), 'D')
    if True:                                        # NC contacts to ground: lifted clear of the contact labels, one symbol
        (x2, y2), (x7, y7) = d.pin(k, 2), d.pin(k, 7)
        g = lambda x, y: ((x - d.ox) / 2.54, (y - d.oy) / 2.54 - 5)
        d.w((k, 2), g(x2, y2), g(x7, y7)); d.w((k, 7), g(x7, y7)); d.gnd(g(x7, y7), nc_net, 'U')


def routing(d, srcl, srcr, busl, busr, rl, rr, sw):
    """Strip-style routing switch: 4K7 to the switch common, assigned = bus, off = ground.  16 x 11"""
    for (src, r, unit, com, bus_pin, gnd_pin, bus, y) in ((srcl, rl, 1, 2, 1, 3, busl, 2), (srcr, rr, 2, 5, 4, 6, busr, 8)):
        d.at(r, 3.5, y, rot=90); d.w((0, y), (r, 1)); d.port(src, (0, y))
        d.at(sw, 9, y, unit=unit); d.w((r, 2), (sw, com))
        d.w((sw, bus_pin), (14, y - 1)); d.port(bus, (14, y - 1), 'R')
        d.w((sw, gnd_pin), (12, y + 1), (12, y + 2)); d.gnd((12, y + 2))


def afl(d, junction, sw, r_det, r_led, led, feeds=()):
    """PFL / AFL key: pole A puts the junction on the PFL bus (else ground), pole B lights the LED and pulls PFLDET. feeds: the two
    summing resistors of a stereo signal, drawn into the junction (shifts the key 10 right).  20 x 15, 30 x 15 with feeds"""
    if feeds:
        for r, y, side in zip(feeds, (0, 4), 'UD'):
            src = next(n for n in d.nets(r).values() if n != junction)
            d.port(src, (0, y)); d.w((0, y), (2, y)); d.h(r, 3.5, y, left=src, text=side); d.w((5, y), (8, y), (8, 2))
        d.port(junction, (8, 4), 'D'); d.w((8, 2), (10, 2)); d.shift(10, 0)
    else: d.port(junction, (0, 2))
    d.at(sw, 6, 2, unit=1); d.w((0, 2), (sw, 2))
    d.w((sw, 1), (11, 1)); d.port('PFL', (11, 1), 'R'); d.w((sw, 3), (9, 3), (9, 4)); d.gnd((9, 4))
    d.at(sw, 6, 8, unit=2); d.w((sw, 5), (1, 8)); d.port('+VL', (1, 8))
    d.w((sw, 4), (10, 7)); d.at(r_det, 14.5, 7, rot=90, text='U'); d.w((10, 7), (r_det, 1))
    d.w((r_det, 2), (19, 7)); d.port('PFLDET', (19, 7), 'R')
    d.at(r_led, 10, 8.5); d.at(led, 10, 11.5, rot=90); d.gnd((led, 1), 'GNDD')
    if feeds: d.shift(-10, 0)


def power_unit(d, u, cp, cn):
    """An IC's power unit with its two decouplers (labels and ground symbols).  16 x 10"""
    d.at(u[0], 3, 5, unit=u[1]); d.at(cp, 7, 5); d.at(cn, 12, 5, rot=180)


def chain(d, start, elems, end=None, flag=None):
    """A signal line from the net 'start': ('s', ref) a series part, ('g', ref) a part from the line to its other net
    (ground or a rail, drawn down from the line); parts are turned by their nets. 'end' labels the far end. A node
    inside the line that other parts use too (a ladder's tap) gets its label hanging down from the wire (SR6)."""
    d.port(start, (0, 2)); x = 0; net = start
    def tap(i, x):                                       # the node after the series part i: label it? (the wire is split there: no dot)
        node = {elems[i][1]}
        for k, r in elems[i + 1:]:
            node.add(r)
            if k == 's': break
        else:
            if end or i + 1 == len(elems): return False                           # the last node: 'end' is its label
        if not d.leaves(net, node): return False
        d.port(net, (x + 1, 2), 'D'); return True
    tapped = False
    for i, (kind, r) in enumerate(elems):
        if kind == 's':
            val = next(p['value'] for p in d.parts if p['ref'] == r); pad = max(0, int(0.45 * len(val) / 2 - 1.5))
            led = next(p['key'] for p in d.parts if p['ref'] == r) == 'LED'    # its light arrows rise into texts above
            nxt = d.h(r, x + pad + 3.5, 2, left=net, text=None if led else 'U')
            d.w((x, 2), *([(x + 1, 2)] if tapped else []), (x + pad + 2, 2))
            if pad: d.w((x + pad + 5, 2), (x + 2 * pad + 5, 2))
            x += 5 + 2 * pad; net = nxt; tapped = tap(i, x)
        else:
            if tapped: d.w((x, 2), (x + 1, 2), (x + 2, 2)); x += 2; tapped = False      # the part clear of the hanging label
            d.w((x, 2), (x + 2, 2)); d.v(r, x + 2, 3.5, top=net)
            x += 2
            if i + 1 < len(elems):                       # room for the texts
                gap = max(4, int(0.45 * len(next(p['value'] for p in d.parts if p['ref'] == r))) + 2)
                d.w((x, 2), (x + gap, 2)); x += gap
    if flag: d.w((x, 2), (x + 3, 2)); d.at(flag, x + 2, 2); x += 3          # PWR_FLAG on the end node
    if end: d.w((x, 2), (x + 3, 2)); d.port(end, (x + 3, 2), 'R'); x += 3
    return x


def chain_w(elems, end=True):
    return sum(5 if k == 's' else 6 for k, _ in elems) + (3 if end else 0) + 5


def pot(d, r, top, wiper):
    """A pot (pin 1 = ground end) drawn vertically: hot end up, wiper to the right.  12 x 9"""
    val = next(p['value'] for p in d.parts if p['ref'] == r); x = max(3, int(0.45 * len(val)) + 2)
    d.at(r, x, 4, mirror='x', text='L'); d.w((r, 3), (x, 1)); d.port(top, (x, 1), 'U')
    d.w((r, 2), (x + 5, 4)); d.port(wiper, (x + 5, 4), 'R')


def pot2(d, r):
    """A dual pot: wipers up, the track ends down, each on a stub to its label or ground.  24 x 12"""
    val = next(p['value'] for p in d.parts if p['ref'] == r)
    d.at(r, max(11, round(6 + 0.45 * len(val))), 5); n = d.nets(r)
    for pn, net in n.items():
        x, y = d.pin(r, pn); gx = (x - d.ox) / 2.54; gy = (y - d.oy) / 2.54
        up = gy < 5; ey = gy - 2 if up else gy + 2
        d.w((gx, gy), (gx, ey))
        if net in GROUNDS: d.gnd((gx, ey), net, 'U' if up else 'D')
        else: d.port(net, (gx, ey), 'U' if up else 'D')


GROUNDS = ('GNDA', 'GNDD', 'GNDM', 'PHONESGND')


def ground(d, pt, net):
    """A ground symbol (GNDM / PHONESGND are project power symbols that show their name)."""
    d.gnd(pt, net)


def dg_pair(d, u, a, b):
    """Two DG413 sections into one D node (PFL switcher): a, b = (unit, S pin, D pin, IN pin); S from the left,
    the D sides joined on the right, IN labelled.  16 x 12"""
    for (unit, s, dd, c), y in ((a, 2), (b, 8)):
        sx = d.pins_of('DG', unit)[str(s)][0]
        d.at(u, 7, y, mirror='y' if sx > 0 else None, unit=unit)
        n = d.nets(u)
        d.w((u, s), (1, y)); d.port(n[str(s)], (1, y))
        d.w((u, c), (7, y + 3), (3, y + 3)); d.port(n[str(c)], (3, y + 3))
    d.w((u, a[2]), (12, 2), (12, 8), (u, b[2])); d.w((12, 2), (15, 2)); d.port(d.nets(u)[str(a[2])], (15, 2), 'R')


def halfwave(d, u, rin, da, db, rf):
    """Precision half-wave rectifier: inverting, db in the feedback, da to the HW output, rf from HW back to the
    - node.  26 x 12"""
    p = pins(u); n = d.nets(u[0]); node, out = n[str(p[1])], n[str(p[2])]
    src = d.nets(rin)['1'] if d.nets(rin)['2'] == node else d.nets(rin)['2']
    hw = d.nets(rf)['1'] if d.nets(rf)['2'] == node else d.nets(rf)['2']
    d.at(u[0], 12, 8, mirror='x', unit=u[1])
    d.h(rin, 4.5, 7, left=src, text='D'); d.w((0, 7), (3, 7)); d.port(src, (0, 7)); d.w((6, 7), (u[0], p[1]))
    d.w((7, 1), (7, 7))
    d.h(db, 11, 4, left=node); d.w((7, 4), (9.5, 4)); d.w((12.5, 4), (16, 4))
    d.h(rf, 11, 1, left=node, text='U'); d.w((7, 1), (9.5, 1)); d.w((12.5, 1), (20, 1))
    d.w((16, 4), (16, 8)); d.w((u[0], p[2]), (16, 8))
    d.h(da, 18, 6, left=out); d.w((16, 6), (16.5, 6)); d.w((19.5, 6), (20, 6)); d.w((20, 1), (20, 6))
    d.w((20, 1), (24, 1)); d.port(hw, (24, 1), 'R')
    d.w((u[0], p[0]), (8, 9), (8, 10)); ground(d, (8, 10), n[str(p[0])])


def meter_sum(d, u, ra, rb, rfx, trim, cf):
    """Meter summer: two inputs, rfx + the calibration trim (as a rheostat) and cf in the feedback.  26 x 15"""
    p = pins(u); n = d.nets(u[0]); node, out = n[str(p[1])], n[str(p[2])]
    other = lambda r: d.nets(r)['1'] if d.nets(r)['2'] == node else d.nets(r)['2']
    d.at(u[0], 16, 9, mirror='x', unit=u[1])
    d.h(ra, 3.5, 8, left=other(ra), text='D'); d.w((0, 8), (2, 8)); d.port(other(ra), (0, 8)); d.w((5, 8), (9, 8), (u[0], p[1]))
    d.h(rb, 3.5, 12, left=other(rb), text='D'); d.w((0, 12), (2, 12)); d.port(other(rb), (0, 12)); d.w((5, 12), (9, 12))
    d.w((9, 0), (9, 12))
    d.h(cf, 12.5, 0, left=node, text='U'); d.w((9, 0), (11, 0)); d.w((14, 0), (20, 0))
    d.at(trim, 11.5, 5, rot=270); d.w((9, 5), (trim, 3)); d.w((trim, 2), (11.5, 7), (9, 7))
    rg = d.nets(trim)['1']
    d.h(rfx, 15.5, 5, left=rg, text='U'); d.w((trim, 1), (14, 5)); d.w((17, 5), (20, 5))
    d.w((20, 0), (20, 9)); d.w((u[0], p[2]), (23, 9)); d.port(out, (23, 9), 'R')
    d.w((u[0], p[0]), (12, 10), (12, 11)); ground(d, (12, 11), n[str(p[0])])


def peak(d, u3, dpk, rpk, cpk, c22, r330, r220, r10, dcl, ravg, cavg, jp, u4, rbo):
    """Meter detector: U3 + diode precision peak (220R / 1u, 330K / 220K bleed), the RC average, the PEAK / AVG jumper,
    the U4 follower and its 470R build-out to DET; R10K, wired back from DETO, and the clamp diode close U3's loop.  38 x 19"""
    p = pins(u3); n = d.nets(u3[0]); x2, node, u3o = n[str(p[0])], n[str(p[1])], n[str(p[2])]
    d.at(u3[0], 8, 4, unit=u3[1], text='U')
    d.w((0, 3), (u3[0], p[0])); d.port(x2, (0, 3))
    d.w((u3[0], p[1]), (4, 5), (4, 12))
    deto = d.nets(r10)['1'] if d.nets(r10)['2'] == node else d.nets(r10)['2']
    d.h(r10, 1.5, 9, left=deto, text='D'); d.w((26, 21), (-2, 21), (-2, 9), (0, 9)); d.w((3, 9), (4, 9))
    d.h(c22, 7.5, 7, left=node, text='D'); d.w((4, 7), (6, 7)); d.w((9, 7), (13, 7))
    d.h(dcl, 8, 12, left=node); d.w((4, 12), (6.5, 12)); d.w((9.5, 12), (13, 12))
    d.w((u3[0], p[2]), (13, 4), (13, 12))
    pk1 = d.h(dpk, 15.5, 4, left=u3o, text='U'); d.w((13, 4), (14, 4))
    pk = d.h(rpk, 19.5, 4, left=pk1, text='U'); d.w((17, 4), (18, 4))
    d.v(cpk, 23, 5.5, top=pk); pkr = d.h(r330, 25.5, 4, left=pk, text='U'); d.w((21, 4), (24, 4))
    d.v(r220, 28, 5.5, top=pkr); d.w((27, 4), (28, 4))
    d.at(jp, 19, 11, text='R'); d.w((17, 4), (17, 11))
    av = d.nets(jp)['3']
    d.w((21, 11), (26, 11)); d.v(cavg, 24, 12.5, top=av)
    xs = d.h(ravg, 30.5, 11, left=av, text='D'); d.w((26, 11), (29, 11)); d.w((32, 11), (35, 11)); d.port(xs, (35, 11), 'R')
    q = pins(u4)
    d.at(u4[0], 30, 18, unit=u4[1], text='U'); d.w((jp, 2), (19, 17), (u4[0], q[0]))
    d.w((u4[0], q[2]), (35, 18), (35, 21), (26, 21), (26, 19), (u4[0], q[1])); d.port(deto, (35, 21), 'R')
    det = d.h(rbo, 37.5, 18, left=deto, text='U'); d.w((35, 18), (36, 18)); d.w((39, 18), (42, 18)); d.port(det, (42, 18), 'R')


def spare(d, u):
    """An unused op-amp half: + to ground, output tied to -.  14 x 8"""
    p = pins(u); n = d.nets(u[0])
    d.at(u[0], 8, 3, unit=u[1], text='U')
    d.w((u[0], p[0]), (2, 2), (2, 3)); ground(d, (2, 3), n[str(p[0])])
    d.w((u[0], p[2]), (12, 3), (12, 6), (4, 6), (4, 4), (u[0], p[1]))


def bar(d, q, leds, cmps, src, per=10):
    """Meter LED string with its current source: on top the PNP (emitter up, collector into the string), fed from the left:
    +V through the emitter resistor, two diodes and the bias resistor to -V on the base; LEDs down to -VM; comparator k
    beside the anode of LED k, its output pulling that node; + inputs on one DET line per column. src: (emitter R, diode,
    diode, bias R). per: LEDs per column; a longer string continues at the top of the next column, the node between
    joined by its label.  58 x 50 (per=5)"""
    n = d.nets(q); re_, da, db, rb = src; top = d.nets(re_)['1']
    d.at(q, 17, 3, mirror='x')
    d.port(top, (1, 2)); d.w((1, 2), (2, 2)); d.w((2, 0), (2, 3))                             # the rail
    d.h(re_, 8, 0, left=top, text='U'); d.w((2, 0), (6.5, 0)); d.w((9.5, 0), (18, 0), (q, 3))
    d.w((18, 0), (19, 0)); d.port(n['3'], (19, 0), 'R')
    mid = d.h(da, 4.5, 3, left=top); d.w((2, 3), (3, 3)); d.h(db, 8, 3, left=mid); d.w((6, 3), (6.5, 3)); d.w((9.5, 3), (q, 1))
    d.w((12, 3), (12, 4)); d.port(n['1'], (12, 4), 'R'); neg = d.v(rb, 12, 5.5, top=n['1'], text='L')
    d.w((12, 7), (12, 7.5)); d.port(neg, (12, 7.5), 'R')
    y0 = 9; d.w((q, 2), (18, y0)); d.w((q, 4), (19, 6), (18, 6))
    det = d.nets(cmps[0][0])[str(pins(cmps[0], True)[0])]
    for c in range(0, len(leds), per):
        X = 32 * (c // per); col = list(zip(leds, cmps))[c:c + per]
        if c:                                                    # the string's node from the previous column, by label
            d.port(d.nets(col[0][0])['2'], (X + 18, y0 - 2), 'U'); d.w((X + 18, y0 - 2), (X + 18, y0))
        for i, (led, u) in enumerate(col):
            y = y0 + 8 * i; p = pins(u, True); nu = d.nets(u[0])
            d.at(u[0], X + 8, y, unit=u[1])
            d.w((u[0], p[0]), (X + 3, y - 1)); d.w((u[0], p[1]), (X, y + 1)); d.port(nu[str(p[1])], (X, y + 1))
            d.w((u[0], p[2]), (X + 18, y))
            node = d.nets(led)['2']; d.v(led, X + 18, y + 4, top=node)
            d.w((X + 18, y), (X + 18, y + 2.5)); d.w((X + 18, y + 5.5), (X + 18, y + (6.5 if i == len(col) - 1 else 8)))
        yl = y0 + 8 * (len(col) - 1)
        d.w((X, y0 - 3), (X + 3, y0 - 3), (X + 3, yl - 1)); d.port(det, (X, y0 - 3))
        d.port(d.nets(col[-1][0])['1'], (X + 18, yl + 6.5), 'D')


def down(d, r, x, y, top, g='GNDD', text=None):
    """A two-pin part from the line at (x, y) down to its ground symbol, on a stub of one grid."""
    d.w((x, y), (x, y + 1)); d.v(r, x, y + 2.5, top=top, text=text); d.gnd((x, y + 4), g)


def power_on_mute(d, m, rails):
    """The master's power-on mute, one drawing: dividers -> window comparator (wired-AND) -> RAIL_OK -> 2M2 / 2.2u with its
    fast reset -> Schmitt -> relay driver; the fast release runs back under it. No wires cross; VREF6 reaches the Schmitt
    by its label. Under it the switch of the PhotoMOS strings and the supplies. m: the parts by role, filled as they are created.  104 x 53"""
    ua, ub, us = m['ua'], m['ub'], m['us']; (ap, an, ao), (bp, bn, bo), (sp, sn, so) = pins(ua), pins(ub), pins(us)
    d.at(ua[0], 30, 8, unit=ua[1]); d.at(ub[0], 30, 21, unit=ub[1], mirror='x'); d.at(us[0], 69, 14, unit=us[1])
    # +V: divider to U-A's +
    d.port('+VBUS', (3, 7)); d.h(m['rp1'], 7, 7, left='+VBUS', text='U'); d.w((3, 7), (5.5, 7)); d.w((8.5, 7), (ua[0], ap))
    down(d, m['rp2'], 11, 7, 'SENSE_P'); d.port('SENSE_P', (17, 7), 'U')
    # 6.2 V reference: to U-A's -, down to the two dividers of U-B
    d.port('+VBUS', (3, 15)); d.h(m['rz'], 7, 15, left='+VBUS', text='U'); d.w((3, 15), (5.5, 15))
    d.w((8.5, 15), (24, 15), (24, 9), (ua[0], an)); down(d, m['dz'], 11, 15, 'VREF6', text='L'); d.port('VREF6', (19, 15), 'U')
    d.w((22, 15), (22, 16)); d.v(m['rn1'], 22, 17.5, top='VREF6'); d.w((22, 19), (22, 21)); d.w((22, 20), (ub[0], bn))
    d.port(d.v(m['rn2'], 22, 22.5, top='SENSE_N'), (22, 24.5)); d.w((22, 24), (22, 24.5)); d.w((22, 20), (21, 20)); d.port('SENSE_N', (21, 20))
    d.w((15, 15), (15, 19.5)); d.v(m['rr1'], 15, 21, top='VREF6', text='L'); d.w((15, 22.5), (15, 26), (26, 26), (26, 22), (ub[0], bp))
    down(d, m['rr2'], 15, 26, 'SENSE_REF', text='L'); d.port('SENSE_REF', (19, 26), 'D')
    # wired-AND with its pull-up
    d.w((ua[0], ao), (36, 8)); d.w((ub[0], bo), (36, 21)); d.w((36, 5.5), (36, 25), (54.5, 25))
    d.v(m['rpu'], 36, 4, top='+VL'); d.port('+VL', (36, 2.5), 'U'); d.w((36, 18), (37, 18)); d.port('RAIL_OK', (37, 18), 'R')
    # timer: charge through 2M2, reset through 4K7 and the diode
    d.w((36, 13), (41.5, 13)); d.h(m['rt'], 43, 13, left='RAIL_OK', text='D'); d.w((44.5, 13), (us[0], sp))
    d.w((38, 13), (38, 9), (39.5, 9)); d.h(m['rrs'], 41, 9, left='RAIL_OK', text='U'); d.w((42.5, 9), (43.5, 9))
    d.h(m['drs'], 45, 9, left=d.nets(m['drs'])['1']); d.w((46.5, 9), (48, 9), (48, 13))
    down(d, m['dct'], 50, 13, 'MUTE_T'); down(d, m['ct'], 55, 13, 'MUTE_T'); d.port('MUTE_T', (59, 13), 'U')
    # Schmitt with its 22M and pull-up
    d.w((us[0], sn), (65, 15)); d.port('VREF6', (65, 15))
    d.w((64, 13), (64, 9), (67.5, 9)); d.h(m['rh'], 69, 9, left='MUTE_T', text='U'); d.w((70.5, 9), (74, 9), (74, 14))
    d.w((us[0], so), (79.5, 14)); d.v(m['rgo'], 77, 10.5, top='+VL'); d.port('+VL', (77, 9), 'U'); d.w((77, 12), (77, 14))
    d.port('MUTE_GO', (76, 14), 'D')
    # relay driver, and the fast release back to RAIL_OK
    q = m['q']; d.at(q, 97, 14); d.h(m['rb'], 81, 14, left='MUTE_GO', text='U'); d.w((82.5, 14), (q, 1))
    down(d, m['db'], 86, 14, 'RLY_B'); down(d, m['rbe'], 91.5, 14, 'RLY_B')
    d.w((q, 3), (98, 11)); d.port('RLY_DRV', (98, 11), 'U')
    # QG in its emitter, from RAIL_OK directly
    d.at(m['qg'], 97, 20); d.fld(m['qg'], (2.3, -.5, 'left'), (2.3, .8, 'left')); d.w((q, 2), (m['qg'], 3)); d.w((m['qg'], 2), (98, 23)); d.gnd((98, 23), 'GNDD')
    d.w((36, 25), (36, 31), (84.5, 31)); d.h(m['rg1'], 86, 31, left='RAIL_OK', text='U'); d.w((87.5, 31), (93, 31)); d.w((93, 31), (93, 20), (m['qg'], 1))
    down(d, m['rg2'], 93, 31, 'QG_G'); d.w((90, 31), (90, 30)); d.port('QG_G', (90, 30), 'U')
    d.w((84, 14), (84, 25), (65.5, 25)); d.w((84, 21), (85, 21)); d.port('RLY_B', (85, 21), 'R')
    d.h(m['drl'], 64, 25, left=d.nets(m['drl'])['1']); d.h(m['rrl'], 56, 25, left='RAIL_OK', text='U'); d.w((57.5, 25), (62.5, 25))
    for text, x, y in (('Window: both rails up', 25, 2), ('Delay, fast reset', 41, 5), ('Schmitt', 67, 5), ('Relay driver', 86, 5),
                       ('Fast release', 57, 28.5)):
        d.note(text, (x, y))
    # the strings' switch: break before make through Qr and the 2M2 / 47n
    stage(d, 2, 37, rails); x, y = 32, 45
    d.port('RLY_DRV', (x, y), 'L'); d.w((x, y), (x + 3, y)); d.port('+VBUS', (x + 3, y - 6), 'U'); d.w((x + 3, y - 6), (x + 3, y - 5)); d.v(m['rp'], x + 3, y - 3.5, top='+VBUS'); d.w((x + 3, y - 2), (x + 3, y))
    d.w((x + 3, y), (x + 6, y)); d.h(m['rqb'], x + 7.5, y, left='RLY_DRV', text='U'); d.w((x + 9, y), (x + 12, y)); down(d, m['rqe'], x + 12, y, 'QR_B')
    qr, q2 = m['qr'], m['q2']; d.at(qr, x + 19, y); d.w((x + 12, y), (qr, 1)); d.w((qr, 2), (x + 20, y + 3)); d.gnd((x + 20, y + 3), 'GNDD')
    d.port('VREF6', (x + 11, y - 4)); d.w((x + 11, y - 4), (x + 13, y - 4)); d.h(m['rbb'], x + 14.5, y - 4, left='VREF6', text='U'); d.w((x + 16, y - 4), (x + 20, y - 4)); d.w((x + 20, y - 4), (qr, 3))
    d.w((x + 20, y - 4), (x + 25, y - 4)); down(d, m['cbb'], x + 25, y - 4, 'BBM_G'); d.port('BBM_G', (x + 28, y - 4), 'U'); d.at(q2, x + 34, y - 4); d.fld(q2, (2.3, -.5, 'left'), (2.3, .8, 'left')); d.w((x + 25, y - 4), (x + 28, y - 4)); d.w((x + 28, y - 4), (q2, 1))
    d.w((q2, 3), (x + 35, y - 7)); d.port('STR_K', (x + 35, y - 7), 'U'); d.w((q2, 2), (x + 35, y - 1)); d.gnd((x + 35, y - 1), 'GNDD')
    d.note('Lines: the PhotoMOS strings close ~25 ms after the relays pull, open at once', (x - 2, y - 9.5))


def pfl_detect(d, m):
    """PFL detect: 10K, 1u and two diodes on PFLDET; the 0.50 V reference between the two comparators, PFLDET around it to
    both; U-A with its pull-up to +5VL, 10M hysteresis and 10K drives the DG413, U-B holds the flasher off.  60 x 24"""
    ua, ub = m['ua'], m['ub']; (ap, an, ao), (bp, bn, bo) = pins(ua), pins(ub)
    d.at(ua[0], 38, 9, unit=ua[1]); d.at(ub[0], 38, 21, unit=ub[1], mirror='x')
    d.port('PFLDET', (0, 8)); d.w((0, 8), (ua[0], ap)); d.w((19, 8), (19, 22), (ub[0], bp))
    down(d, m['rin'], 3, 8, 'PFLDET'); down(d, m['c'], 8, 8, 'PFLDET')
    d.w((13, 8), (13, 9)); cl = d.v(m['d1'], 13, 10.5, top='PFLDET'); d.w((13, 12), (13, 13)); d.v(m['d2'], 13, 14.5, top=cl); d.gnd((13, 16), 'GNDD')
    d.port('+VL', (23, 14)); d.w((23, 14), (24.5, 14)); d.h(m['r1'], 26, 14, left='+VL', text='U'); d.w((27.5, 14), (33, 14))
    down(d, m['r2'], 29, 14, 'PFL_REF', text='L'); d.port('PFL_REF', (31, 14), 'U')
    d.w((ua[0], an), (33, 10), (33, 20), (ub[0], bn))
    d.w((31, 8), (31, 4), (36.5, 4)); d.h(m['rh'], 38, 4, left='PFLDET', text='U'); d.w((39.5, 4), (43, 4), (43, 9))
    d.w((ua[0], ao), (51.5, 9)); d.v(m['rpu'], 46, 5.5, top='+5VL'); d.port('+5VL', (46, 4), 'U'); d.w((46, 7), (46, 9))
    d.port('PFL_ON_RAW', (48, 9), 'D'); d.h(m['rs'], 53, 9, left='PFL_ON_RAW', text='U'); d.w((54.5, 9), (57, 9)); d.port('PFL_ON', (57, 9), 'R')
    d.w((ub[0], bo), (44, 21)); d.port('FL_HOLD', (44, 21), 'R')
    d.note('DG413 logic', (51, 5)); d.note('Holds the flasher off', (44, 18.5))


def flasher(d, m):
    """Relaxation oscillator: the threshold divider with its hysteresis resistor over the comparator, the timing 1M / 330n
    under it, the hold diode on the timing node, the LED on the output.  54 x 21"""
    u = m['u']; p, n, o = pins(u); d.at(u[0], 26, 9, unit=u[1], text='U')
    d.port('+VL', (9, 8)); d.w((9, 8), (10.5, 8)); d.h(m['r1'], 12, 8, left='+VL', text='U'); d.w((13.5, 8), (u[0], p))
    down(d, m['r2'], 15, 8, 'FL_P', text='L'); d.port('FL_P', (17, 8), 'U')
    d.w((20, 8), (20, 3), (24.5, 3)); d.h(m['rh'], 26, 3, left='FL_P', text='U'); d.w((27.5, 3), (31, 3), (31, 16), (27.5, 16))
    d.port('FL_HOLD', (5, 16)); d.w((5, 16), (8.5, 16)); d.h(m['dh'], 10, 16, left='FL_HOLD'); d.w((11.5, 16), (24.5, 16))
    down(d, m['c'], 17, 16, 'FL_N'); d.h(m['rt'], 26, 16, left='FL_N', text='D'); d.w((u[0], n), (21, 10), (21, 16))
    d.w((21, 13), (22, 13)); d.port('FL_N', (22, 13), 'R')
    d.w((u[0], o), (31, 9), (43, 9), (43, 8)); d.v(m['ru'], 35, 5.5, top='+VL'); d.port('+VL', (35, 4), 'U'); d.w((35, 7), (35, 9))
    d.port('FL_OUT', (38, 9), 'D')
    d.port('+VL', (43, 0), 'U'); d.w((43, 0), (43, 1)); la = d.v(m['rl'], 43, 2.5, top='+VL'); d.w((43, 4), (43, 5)); d.v(m['led'], 43, 6.5, top=la)


def vl_supply(d, r, dz, c, ds, flag):
    """+5VL from +VA: 4K7, BZX84C5V1 and 1u to GNDD, BAT54W back to +VA, PWR_FLAG.  30 x 9"""
    d.port('+VA', (0, 4)); d.h(r, 3.5, 4, left='+VA', text='U'); d.w((0, 4), (2, 4)); d.w((5, 4), (31, 4))
    d.port('+5VL', (31, 4), 'R')
    d.at(dz, 7, 5.5, rot=270); d.gnd((dz, 1), 'GNDD')
    d.v(c, 14, 5.5, top='+5VL'); d.gnd((c, 2), 'GNDD')
    d.at(ds, 21, 2.5, rot=270); d.w((ds, 3), (21, 0)); d.port('+VA', (21, 0), 'U')
    d.at(flag, 28, 4)


def dg_supply(d, u, x, y):
    """A DG413's supply unit at (x, y): pins labelled, GND taken left on a stub, clear of the V- label beside it."""
    d.at(u, x, y, unit=5); d.w((u, 5), (x, y + 6), (x - 2, y + 6), (x - 2, y + 7)); d.gnd((x - 2, y + 7), 'GNDD')
    n = d.nets(u)                                   # short stubs: a label straight on a pin runs into its number
    for pn, dy, side in (('13', -1, 'U'), ('12', -3, 'U'), ('4', 1, 'D')):
        px, py = d.pin(u, pn); gx, gy = (px - d.ox) / 2.54, (py - d.oy) / 2.54
        d.w((gx, gy), (gx, gy + dy)); d.port(n[pn], (gx, gy + dy), side)


def dg_power(d, u, caps):
    """A DG413's supply unit (pins labelled) with its decouplers.  24 x 14"""
    dg_supply(d, u[0], 5, 7)
    for i, c in enumerate(caps): d.at(c, 10 + 5 * i, 7, rot=180 if d.nets(c)['2'] not in GROUNDS else 0)


def power_entry(d, j, d1, d2, tab, nts, flags=None):
    """PSU terminal (pin 1 chassis, 2-3 +VBUS, 4-5 GNDA, 6-7 -VBUS), SS54 reverse clamps, the M4 star tab on GNDA
    and the net ties from GNDA to each other ground.  58 x 26"""
    d.at(j, 4, 8, mirror='y')
    d.w((j, 1), (8, 5)); d.port('CHASSIS', (8, 5), 'R')
    d.w((j, 3), (12, 7), (12, 2)); d.w((j, 2), (12, 6)); d.w((12, 2), (30, 2)); d.port('+VBUS', (30, 2), 'R')
    d.w((j, 5), (14, 9), (14, 8)); d.w((j, 4), (44, 8)); d.w((30, 8), (30, 9)); d.gnd((30, 9))
    d.w((j, 7), (12, 11), (12, 10)); d.w((j, 6), (12, 10)); d.w((12, 11), (12, 14), (26, 14)); d.port('-VBUS', (26, 14), 'R')
    d.v(d1, 16, 5, top='+VBUS'); d.w((16, 2), (16, 3.5)); d.w((16, 6.5), (16, 8))
    d.v(d2, 16, 11, top='GNDA'); d.w((16, 8), (16, 9.5)); d.w((16, 12.5), (16, 14))
    d.at(tab, 24, 11); d.w((22, 8), (tab, 1))
    fl = flags or {}
    for net, pt in (('+VBUS', (21, 2)), ('-VBUS', (21, 14)), ('GNDA', (38, 8))):
        if net in fl: d.at(fl[net], *pt)
    d.w((44, 8), (44, 8 + 5 * (len(nts) - 1)))
    for i, nt in enumerate(nts):
        y = 8 + 5 * i; other = d.nets(nt)['2']
        d.at(nt, 46, y, text='R'); d.w((44, y), (nt, 1))
        d.w((nt, 2), (57, y))
        if other in GROUNDS: d.w((57, y), (57, y + 1)); d.gnd((57, y + 1), other)
        else: d.port(other, (57, y), 'R')
        if other in fl: d.at(fl[other], 54, y)


def flags(d, refs, per=7):
    """PWR_FLAGs in rows, each on a short wire to its power symbol or label.  5 x 7 per flag"""
    for i, r in enumerate(refs):
        x, y = 2 + 5 * (i % per), 2 + 7 * (i // per); net = d.nets(r)['1']
        d.at(r, x, y); d.w((x, y), (x, y + 2))
        if net in GROUNDS: ground(d, (x, y + 2), net)
        else: d.port(net, (x, y + 2), 'D')


def header(d, r, x, y, stub=3):
    """A connector with every pin on a short stub to a horizontal label (left pins left, right pins right); a run of
    neighbouring pins on one net is joined on a vertical and labelled once (grounds get one symbol)."""
    d.at(r, x, y); cx = d.xy(x, y)[0]; n = d.nets(r)
    G = 2.54; side = {'L': [], 'R': []}
    for pn in n:
        px, py = d.pin(r, pn); side['L' if px < cx else 'R'].append((py, px, pn))
    for s, pins_ in side.items():
        pins_.sort(); runs = []
        for py, px, pn in pins_:
            if runs and runs[-1][0] == n[pn] and abs(py - runs[-1][1][-1][0] - G) < 0.01: runs[-1][1].append((py, px, pn))
            else: runs.append((n[pn], [(py, px, pn)]))
        far = int(max([len(n_) for n_, _ in runs if n_ not in GROUNDS + ('NC',)] or [0]) * 0.45 + 2.5)
        for net, ps in runs:
            if net == 'NC': continue                     # left bare: the builder puts its no-connect flag on the pin
            gx = lambda px: (px - cx) / G + x + (-stub if s == 'L' else stub)
            for py, px, pn in ps: d.w((r, pn), (gx(px), (py - d.oy) / G))
            ex, y0, y1 = gx(ps[0][1]), (ps[0][0] - d.oy) / G, (ps[-1][0] - d.oy) / G
            if len(ps) > 1: d.w((ex, y0), (ex, y1))
            if net in GROUNDS:
                gx = ex - far - 3 if s == 'L' else ex + far + 3; d.w((ex, y0), (gx, y0)); d.gnd((gx, y0), net)      # past the labels and their page numbers
            else: d.port(net, (ex, y0), s); d.boxed.add(d.pt((ex, y0)))


def grounds(d, nt, tab, rgc):
    """A module's ground star: the GNDA-GNDD net tie, the ground spade on GNDA and the 10R to the GCANCEL line.  22 x 10"""
    d.at(nt, 5, 2); d.w((1, 2), (nt, 1)); d.w((1, 2), (1, 3)); d.gnd((1, 3))
    d.w((nt, 2), (10, 2), (10, 3)); d.gnd((10, 3), 'GNDD')
    d.at(tab, 5, 7); d.w((tab, 1), (3, 8)); d.gnd((3, 8))
    top = d.v(rgc, 15, 4, top='GCANCEL'); d.w((15, 1), (15, 2.5)); d.port('GCANCEL', (15, 1), 'U')
    d.w((15, 5.5), (15, 6)); d.gnd((15, 6))


def select(d, jps, common):
    """Solder jumpers from one common node (a vertical line) to their buses, one per row.  16 x 16"""
    d.port(common, (0, 2)); d.w((0, 2), (3, 2), (3, 2 + 4 * (len(jps) - 1)))
    for i, jp in enumerate(jps):
        y = 2 + 4 * i; d.at(jp, 7, y); d.w((3, y), (jp, 1)); d.w((jp, 2), (12, y)); d.port(d.nets(jp)['2'], (12, y), 'R')


# ---------------------------------------------------------------- connector pin lists and jack boards (2026-11-12)
# For a sheet that is one drawing (the jack boards, the jig's load board): symbols point down, CHASSIS has its own.
DOWN = GROUNDS + ('CHASSIS',)


def pin_list(d, r, x, y, stub=2, wired=(), short=()):
    """A two-row connector as the list of its pins: every signal pin on a stub with its net's name at the end (left
    pins to the left, right pins to the right); the pins of a ground net run out to one vertical rail beyond the
    names, which ends in one symbol under the connector, pointing down. NC pins stay bare (the builder flags them);
    the pins in `wired` are the caller's; a side in `short` ('L' / 'R') ends its rail under the rail's own last pin,
    not under the connector (nothing may stand there). Returns (the grid y under everything drawn,
    {(ground net, 'L' / 'R'): the top of its rail on that side})."""
    d.at(r, x, y); n = d.nets(r); cx = d.xy(x, y)[0]; g = 2.54; bottom = y; tops = {}
    for s in (-1, 1):
        rows = sorted((round((py - d.oy) / g, 2), round((px - d.ox) / g, 2), pn)
                      for pn in n for px, py in [d.pin(r, pn)] if (px < cx) == (s < 0))
        names = [n[pn] for _, _, pn in rows if n[pn] not in DOWN + ('NC',) and pn not in wired]
        far = stub + int(max([len(t) for t in names] or [0]) * 0.47 + 2.5)          # past the longest name
        last = rows[-1][0]; rails = {}
        for gy, gx, pn in rows:
            net = n[pn]
            if pn in wired or net == 'NC': continue
            if net in DOWN: rails.setdefault(net, []).append((gy, gx, pn)); continue
            d.w((r, pn), (gx + s * stub, gy)); d.port(net, (gx + s * stub, gy), 'L' if s < 0 else 'R')
        # the rail of the net whose first pin is lowest stands nearest, so that no stub crosses another net's rail
        for k, (net, ps) in enumerate(sorted(rails.items(), key=lambda kv: -kv[1][0][0])):
            rx = ps[0][1] + s * (far + 4 * k)
            for gy, gx, pn in ps: d.w((r, pn), (rx, gy))
            side = 'L' if s < 0 else 'R'; end = (ps[-1][0] if side in short else last) + 2
            d.w((rx, ps[0][0]), (rx, end)); d.gnd((rx, end), net); tops[(net, side)] = (rx, ps[0][0])
            bottom = max(bottom, end + 2)
        bottom = max(bottom, last + 1)
    return bottom, tops


def rail_flag(d, f, top):
    """A PWR_FLAG of the parts list standing on the top of its net's rail (pin_list): where the rail enters."""
    d.w(top, (top[0], top[1] - 1.5)); d.at(f, top[0], top[1] - 1.5)


def jack_fig(d, r, x, y, s=-1):
    """A panel jack or XLR with what is its own: the sleeve (an XLR's pin 1 and shell) on a symbol under it, a normal
    contact on GNDA on a ground column, a normal that is the jack's own tip or ring wired to it. s = -1: the contacts
    face left (the jack stands at the right), +1: right. Returns (sig, far): sig {net: (x, y)}, each signal's contact
    for the caller to wire on from; far {net: (x, y)}, the end of a normal that takes another jack's signal."""
    key = next(pt['key'] for pt in d.parts if pt['ref'] == r); n = d.nets(r); j = 'left' if s < 0 else 'right'
    if key == 'XLR3':
        d.at(r, x, y, mirror='y' if s < 0 else None)
        d.fld(r, ref_at=(-s * 5, -0.6, j), val_at=(-s * 5, 0.6, j))
        e = x - s * 4                                         # pin 1 and the shell meet behind the connector
        d.w((r, 'G'), (x, y - 4), (e, y - 4), (e, y + 5)); d.w((r, 1), (e, y)); d.gnd((e, y + 5), n['1'])
        d.w((r, 3), (x, y + 4))
        return {n['2']: (x + s * 3, y), n['3']: (x, y + 4)}, {}
    sw = key == 'JACKSW'; yt = y - 2 if sw else y - 1          # the tip's row; the ring's is y, the sleeve's y + 1
    d.at(r, x, y, **(dict(rot=180) if s < 0 else dict(mirror='x')))
    d.fld(r, ref_at=(-s * 3, yt - y + 0.4, j), val_at=(-s * 3, yt - y + 1.6, j))
    d.w((r, 'S'), (x + s * 3.5, y + 1), (x + s * 3.5, y + 2)); d.gnd((x + s * 3.5, y + 2), n['S'])
    sig = {n['T']: (x + s * 2, yt), n['R']: (x + s * 2, y)}; far = {}; gnd = []
    for pn, row, col in (('TN', y - 3, 10), ('RN', y - 1, 11)) if sw else ():
        net = n[pn]
        if net == 'NC': continue
        if net in GROUNDS: gnd.append((pn, row, net))
        elif net in (n['T'], n['R']): d.w((r, pn), (x + s * 3.5, row), (x + s * 3.5, yt if net == n['T'] else y))
        else: d.w((r, pn), (x + s * col, row)); far[net] = (x + s * col, row)
    if gnd:                                                    # the normals on ground: one column, one symbol
        for pn, row, net in gnd: d.w((r, pn), (x + s * 8.5, row))
        d.w((x + s * 8.5, gnd[0][1]), (x + s * 8.5, y + 2)); d.gnd((x + s * 8.5, y + 2), gnd[0][2])
    return sig, far


def standoffs(d, hs, x, y, flag=True):
    """The plated standoff holes in a row, each on its own CHASSIS symbol; the drawing's PWR_FLAG for CHASSIS (no
    power output pin drives it) on a stub at the first."""
    for i, h in enumerate(hs):
        hx = x + 12 * i
        d.at(h, hx, y); d.fld(h, ref_at=(1, -1, 'left'), val_at=(1, 0, 'left'))
        d.w((h, 1), (hx, y + 2)); d.gnd((hx, y + 2), 'CHASSIS')
    if flag and hs: d.w((x, y + 1.5), (x - 3, y + 1.5), (x - 3, y + 0.5)); d.flag((x - 3, y + 0.5))


def jack_board(d):
    """A jack board as one drawing: the link(s) to the main board at the left as pin lists, the panel jacks at the
    right in link order, each with its sleeve, normals and wires of its own; a signal's name stands at the jack and
    at its link pin (a two-row link can't be reached by wires from one side without a nest of crossings)."""
    ps = d.parts; of = lambda *keys: [p['ref'] for p in ps if p['key'] in keys or (keys == ('LINK',) and p['key'].startswith('LINK'))]
    links, jacks, holes = of('LINK'), of('JACK', 'JACKSW', 'XLR3'), of('MHPAD')
    XL, XJ, COL = 22, 72, 44
    y = 1; tops = {}
    for cn in links:                                           # the links, one under the other
        rows = len(d.nets(cn)) // 2
        y, t = pin_list(d, cn, XL, y + 2 + (rows + 1) // 2); y += 5; tops = {**t, **tops}
    standoffs(d, holes, XL - 14, y + 2)
    sw = [d.nets(j) for j in of('JACKSW')]
    notes = ['H: plated M3 standoffs, they bond CHASSIS (the sleeves' + (', XLR pin 1 and shell' if of('XLR3') else '') + ') to the panel.']
    if any(n.get('RN') == n['T'] for n in sw):
        notes.append('Insert: tip = send, ring = return; unplugged, the ring normal puts the send on the return.')
    if any(n.get('TN') in GROUNDS for n in sw):
        notes.append('L in: its normals put tip and ring on GNDA when nothing is plugged in.')
    if any(n.get('TN') not in GROUNDS + ('NC',) for n in sw):
        notes.append('R in: its normals take the L jack\'s tip and ring (R normalled to L).')
    for i, t in enumerate(notes): d.note(t, (XL - 18, y + 7.3 + 1.1 * i), 1.27)
    for f in ps_flags(ps):                                     # a parts' flag stands on its net's right-hand rail
        net = d.nets(f)['1']
        if (net, 'R') in tops: rail_flag(d, f, tops[(net, 'R')])
    # the jacks: lanes in link order, a new column when the sheet would grow past its height
    height = {'JACK': 6, 'JACKSW': 8, 'XLR3': 12}; key = {p['ref']: p['key'] for p in ps}
    col, ly, lines = 0, 0, {}
    late = {d.nets(f)['1']: f for f in ps_flags(ps) if (d.nets(f)['1'], 'R') not in tops}      # no right-hand rail: at a sleeve
    for i, j in enumerate(jacks):
        h = height[key[j]]; pair = h + (height[key[jacks[i + 1]]] if i + 1 < len(jacks) and key[j] == 'JACKSW' else 0)
        if ly and ly + pair > 54: col, ly = col + 1, 0
        x = XJ + COL * col; jy = ly + {'JACK': 2, 'JACKSW': 4, 'XLR3': 5}[key[j]]
        sig, far = jack_fig(d, j, x, jy)
        for net, (sx, sy) in sig.items():
            d.w((sx, sy), (x - 14, sy)); d.port(net, (x - 14, sy), 'L'); lines[net] = (x, sy)
        for net, (fx, fy) in far.items():                      # a normal on the jack above: R normalled to L
            assert net in lines and lines[net][0] == x, f'{j}: {net} is not on the jack above'
            d.w((fx, fy), (fx, lines[net][1]))
        sleeve = d.nets(j).get('S')
        if sleeve in late:                                     # its flag hangs beside the sleeve's symbol
            d.w((x - 3.5, jy + 1), (x - 6.5, jy + 1)); d.at(late.pop(sleeve), x - 6.5, jy + 1, rot=180)
        ly += h
    assert not late, f'no place for the flag of {sorted(late)}'


def ps_flags(ps): return [p['ref'] for p in ps if p['key'] == 'FLAG']


# ---------------------------------------------------------------- whole sheets (SR3): the stages above, joined by wires
class Find:
    """The parts of a block by the nets they join, so a sheet can be drawn from net names alone."""
    def __init__(self, d): self.d = d

    def two(self, kinds, a, b, value=None):
        """The one two-pin part of these kinds between nets a and b."""
        r = [p['ref'] for p in self.d.parts if p['key'] in kinds and sorted(p['pins'].values()) == sorted((a, b)) and value in (None, p['value'])]
        if len(r) != 1: raise SystemExit(f'{kinds} between {a} and {b}: {r}')
        return r[0]
    def r(self, a, b): return self.two(('R',), a, b)
    def c(self, a, b, value=None): return self.two(('C', 'CP'), a, b, value)

    def pin(self, key, pin, net):
        """(ref, unit) of the part of this kind with this pin on this net."""
        r = [(p['ref'], p['unit']) for p in self.d.parts if p['key'] == key and p['pins'].get(str(pin)) == net]
        if len(r) != 1: raise SystemExit(f'{key} with pin {pin} on {net}: {r}')
        return r[0]

    def amp(self, out):
        """(ref, unit) of the op-amp half that drives net out."""
        r = [(p['ref'], p['unit']) for p in self.d.parts if p['unit'] in PP and p['key'].startswith(('OPA', 'TL072')) and p['pins'].get(str(PP[p['unit']][2])) == out]
        if len(r) != 1: raise SystemExit(f'op-amp driving {out}: {r}')
        return r[0]


def stage(d, x, y, fn, *a, wired=(), **k):
    """Draw a stage with its origin at (x, y); the nets in wired get no label from it: the sheet joins them by wire."""
    n = len(d.ports); d.shift(x, y); fn(d, *a, **k); d.shift(-x, -y)
    d.ports[n:] = [p for p in d.ports[n:] if p[0] not in wired]


def sum_insert(d, y, bus, sm, mix, gref, name, pre):
    """A bus sum up to the fader: summing amp, re-inverter, insert, one row; ends on pre at (90, y + 18).  90 x 20"""
    f = Find(d); G = 'GNDA'; ve, dn, dp = bus + '_VE', mix + '_DN', mix + '_DP'
    sum_reinv(d, y, bus, sm, mix, gref)
    send, raw, ret, rin, buf = (name + t for t in ('_SEND', '_RETRAW', '_RET', '_RETIN', '_RBUF'))
    stage(d, 52, y + 11, insert, mix, send, raw, pre, f.r(mix, send), f.c(raw, ret), f.r(ret, G), f.r(ret, rin), f.c(rin, G),
          f.amp(buf), f.r(buf, buf + 'O'), f.c(buf + 'O', pre), f.r(pre, G), wired=(mix, pre))


def sum_reinv(d, y, bus, sm, mix, gref):
    """Summing amp and re-inverter, joined; ends on mix at (52, y + 12).  52 x 20"""
    f = Find(d); G = 'GNDA'; ve, dn, dp = bus + '_VE', mix + '_DN', mix + '_DP'
    stage(d, 0, y + 2, inv, bus, sm, f.amp(sm), f.two(('FB',), bus, ve), f.r(sm, ve), f.c(sm, ve), 'GCANCEL', wired=(sm,))
    d.port(sm, (23, y + 11), 'U')
    stage(d, 23, y + 3, diff, sm, gref, mix, f.amp(mix), f.r(sm, dn), f.r(dn, mix), f.r(gref, dp), f.r(dp, G),
          f.c(mix, dn), f.c(dp, G), wired=(sm, mix))
    d.port(mix, (52, y + 12), 'U')


def post_amp(d, x, y, n, wiper, post, wired=()):
    """The fader post-amp of nets n + '_FIN' ...: noninv() with its build-out and coupler, from (x, y + 3) to (x + 37, y + 4)."""
    f = Find(d); G = 'GNDA'; fin, fn_, fo = n + '_FIN', n + '_FN', n + '_FPOST'
    stage(d, x, y, noninv, wiper, fo, f.amp(fo), f.c(wiper, fin), f.r(fin, G), f.c(fin, G), f.r(fo, fn_), f.c(fo, fn_), f.r(fn_, G),
          f.r(fo, fo + 'O'), f.c(fo + 'O', post), f.r(post, G), post, wired=wired)


def level_stage(d, x, y, n, wiper, out, wired=()):
    """A level pot's buffer of nets n + '_LIN' ...: noninv(), from (x, y + 3) to (x + 25, y + 4)."""
    f = Find(d); G = 'GNDA'; fin, fn_ = n + '_LIN', n + '_LN'
    stage(d, x, y, noninv, wiper, out, f.amp(out), f.c(wiper, fin), f.r(fin, G), f.c(fin, G), f.r(out, fn_), f.c(out, fn_), f.r(fn_, G), wired=wired)


def drv_stage(d, x, y, src, op, on, wired=()):
    """A DRV135 with its loops; its supply capacitors are in the sheet's rail pair. In at (x, y + 8), out at (x + 26, y + 7 / y + 9)."""
    f = Find(d); u = f.pin('DRV134', 4, src)[0]
    stage(d, x, y, drv134, src, op, on, u, f.c(op + '_VO', op), f.c(on + '_VO', on), None, None,
          rs=(f.r(op + '_DRV', op + '_VO'), f.r(on + '_DRV', on + '_VO')), wired=wired)


def key_stage(d, x, y, j, wired=(), feeds=()):
    """The PFL / AFL key on junction j."""
    f = Find(d); sw = f.pin('SW', 2, j)[0]; sn, la = sw + '_ON', sw + '_LA'
    stage(d, x, y, afl, j, sw, f.r(sn, 'PFLDET'), f.r(sn, la), f.pin('LED', 2, la)[0], feeds, wired=wired)


def pot_dual(d, x, y, r, up=True, text=None):
    """A dual pot at (x, y): the wipers up (up) or down, the ground ends on symbols. Returns {pin: (x, y)}."""
    d.at(r, x, y, mirror=None if up else 'x'); s = 1 if up else -1
    d.fld(r, *(text or ((6, 1, 'left'), (6, 2.5, 'left'))))
    pts = {p: (x + dx, y + s * dy) for p, dx, dy in ((1, -4, 1), (2, -2.5, -1), (3, -1, 1), (4, 1, 1), (5, 2.5, -1), (6, 4, 1))}
    for p, net in d.nets(r).items():
        if net in GROUNDS: px, py = pts[int(p)]; d.w((px, py), (px, py + s)); d.gnd((px, py + s), net, 'D' if up else 'U')
    return pts


def subgroup(d, s='S', name='SUB', bus='SUB_SEL'):
    """The subgroup up to its output, one sheet in signal order: sum, re-invert, insert, fader; back to the left for the
    post-amp, the DRV135 and the AFL key. The pan follows on the next sheet from S_POST.  100 x 53"""
    f = Find(d); n = lambda t: f'{s}_{t}'; post, j = n('POST'), n('AFLJ')
    sum_insert(d, 0, bus, n('SUM'), n('MIX'), 'GC_BUF', name, n('PRE'))
    # the fader at the end of the row, its wiper back to the left under it
    rv = f.pin('POT', 2, n('W'))[0]
    d.at(rv, 96, 22, mirror='x', text='L'); d.w((90, 18), (96, 18), (rv, 3)); d.port(n('PRE'), (90, 18), 'U')
    d.w((rv, 2), (100, 22), (100, 26), (40, 26), (0, 26), (0, 32)); d.port(n('W'), (40, 26), 'D')
    post_amp(d, 0, 29, s, n('W'), post, wired=(n('W'), post))
    d.port(post, (37, 33), 'U'); d.w((37, 33), (41, 33)); d.w((41, 33), (44, 33))
    drv_stage(d, 44, 25, post, n('OP'), n('ON'), wired=(post,))
    d.h(f.r(post, j), 57, 40, left=post, text='U'); d.w((41, 33), (41, 40), (55.5, 40)); d.w((58.5, 40), (70, 40)); d.port(j, (70, 40), 'U')
    key_stage(d, 70, 38, j, wired=(j,))


def sum_level(d, a, bus, gref):
    """Sum, re-inverter, coupler and level pot in one row; the wiper back to the left under it, to (0, 32).  70 x 32"""
    f = Find(d); mix, pt, w = a + '_MIX', a + '_PT', a + '_W'; rv = f.pin('POT', 2, w)[0]
    sum_reinv(d, 0, bus, a + '_SUM', mix, gref)
    d.w((52, 12), (55.5, 12)); d.h(f.c(mix, pt), 57, 12, left=mix, text='U'); d.w((58.5, 12), (62, 12)); d.port(pt, (62, 12), 'U')
    d.at(rv, 66, 16, mirror='x', text='L'); d.w((62, 12), (66, 12), (rv, 3))
    d.w((rv, 2), (70, 16), (70, 26), (30, 26), (0, 26), (0, 32)); d.port(w, (30, 26), 'D')


def aux_master(d, a, bus, gref, rails):
    """An aux master on one sheet: sum, re-invert, level; buffer, DRV135, AFL key through its film.  103 x 53"""
    f = Find(d); out, c, j = a + '_OUT', a + '_AFLC', a + '_AFLJ'
    sum_level(d, a, bus, gref); level_stage(d, 0, 29, a, a + '_W', out, wired=(a + '_W', out))
    d.port(out, (25, 33), 'U'); d.w((25, 33), (29, 33)); d.w((29, 33), (33, 33))
    drv_stage(d, 33, 25, out, a + '_OP', a + '_ON', wired=(out,))
    d.w((29, 33), (29, 40), (34.5, 40)); d.h(f.c(out, c), 36, 40, left=out, text='U'); d.w((37.5, 40), (42, 40)); d.port(c, (42, 40), 'D')
    d.w((42, 40), (45.5, 40)); d.h(f.r(c, j), 47, 40, left=c, text='D'); d.w((48.5, 40), (57, 40)); d.port(j, (57, 40), 'D'); d.w((57, 40), (59, 40))
    key_stage(d, 59, 38, j, wired=(j,)); stage(d, 76, 2, rails)


def rx_row(d, y, tip, ring, out):
    """A buffered balanced receiver as one drawing, the ring leg on top so no wire crosses; ends on out at (61, y + 7).  61 x 18"""
    f = Find(d); G = 'GNDA'; ti, ri, to, ro, tb, rb, n, p = (out + t for t in ('_TI', '_RI', '_TO', '_RO', '_TB', '_RB', '_N', '_P'))
    stage(d, 0, y, rx_buffers, ring, tip, rb, tb, f.amp(ro), f.amp(to), f.r(ring, ri), f.r(tip, ti), f.r(ring, G), f.r(tip, G),
          f.r(ro, rb), f.r(to, tb), f.c(ri, G), f.c(ti, G), wired=(rb, tb))
    d.port(rb, (30, y + 3), 'U'); d.w((30, y + 3), (32, y + 3), (32, y + 6)); d.port(tb, (30, y + 12), 'U'); d.w((30, y + 12), (32, y + 12))
    stage(d, 32, y - 2, diff, rb, tb, out, f.amp(out), f.r(rb, n), f.r(n, out), f.r(tb, p), f.r(p, G), f.c(n, out), f.c(p, G), (), c0n=1, wired=(rb, tb, out))
    d.port(out, (61, y + 7), 'U')


def return_in(d, jn, r, rails):
    """A stereo return up to its level pot: two identical receiver rows, couplers, the dual pot.  103 x 53"""
    f = Find(d); rv = f.pin('POT2', 2, r + '_WL')[0]
    for sd, y in (('L', 2), ('R', 22)):
        out, pre = f'{r}_{sd}', f'{r}_PRE{sd}'
        rx_row(d, y, f'{jn}_{sd}T', f'{jn}_{sd}R', out)
        d.w((61, y + 7), (64, y + 7)); d.h(f.c(out, pre), 65.5, y + 7, left=out, text='U'); d.w((67, y + 7), (69, y + 7))
        d.v(f.r(pre, 'GNDA'), 69, y + 8.5, top=pre); d.w((69, y + 7), (73, y + 7)); d.port(pre, (73, y + 7), 'U')
    p = pot_dual(d, 82, 18, rv, up=False, text=((-5.5, 0, 'right'), (-5.5, 1.5, 'right')))
    d.w((73, 9), (81, 9), p[3]); d.w((73, 29), (89, 29), (89, 14), (86, 14), p[6])
    for pn, sd in ((2, 'L'), (5, 'R')): d.w(p[pn], (p[pn][0], 21)); d.port(f'{r}_W{sd}', (p[pn][0], 21), 'D')
    stage(d, 63, 38, rails)


def return_out(d, r, buses):
    """A stereo return from its level pot to the buses, two identical rows, and its PFL key.  100 x 40"""
    f = Find(d); G = 'GNDA'
    for sd, y, k in (('L', 1, 0), ('R', 22, 1)):
        w, b, rtn = f'{r}_W{sd}', f'{r}_B{sd}', f'{r}_RTN{sd}'; com, bp, gp = ((2, 1, 3), (5, 4, 6))[k]
        level_stage(d, 0, y, r + sd, w, b, wired=(b,)); d.port(b, (25, y + 4), 'U'); d.w((25, y + 4), (28, y + 4))
        d.h(f.c(b, rtn), 29.5, y + 4, left=b, text='U'); d.w((31, y + 4), (33, y + 4)); d.v(f.r(rtn, G), 33, y + 5.5, top=rtn, text='L')
        d.w((33, y + 4), (36, y + 4)); d.port(rtn, (36, y + 4), 'U'); d.w((36, y + 4), (38, y + 4)); d.w((38, y + 4), (38, y + 16))
        for i, pair in enumerate(buses):
            t = y + 4 + 6 * i; sw = f.pin('SW', bp, pair[k])[0]; a = d.nets(sw)[str(com)]
            d.w((38, t), (40, t)); d.h(f.r(rtn, a), 41.5, t, left=rtn, text='U'); d.at(sw, 48, t, unit=k + 1); d.w((43, t), (sw, com))
            d.w((sw, bp), (53, t - 1)); d.port(pair[k], (53, t - 1), 'R'); d.w((sw, gp), (51, t + 1), (51, t + 2)); d.gnd((51, t + 2))
    j = r + '_PFLJ'; key_stage(d, 67, 12, j, feeds=[f.r(f'{r}_PRE{sd}', j) for sd in 'LR'])


def ext_in(d, rails):
    """The EXT input and the monitor select: two identical rows, receiver, 100R, coupler, the EXT / MIX key.  97 x 53"""
    f = Find(d)
    for sd, y, unit, (com, ext, post) in (('L', 2, 1, (2, 1, 3)), ('R', 22, 2, (5, 4, 6))):
        o, bo, e = f'EXT_B{sd}', f'EXT_B{sd}O', f'EXT_{sd}'; sw = f.pin('SW', com, f'MON_{sd}')[0]
        rx_row(d, y, f'EXT_{sd}T', f'EXT_{sd}R', o); t = y + 7
        d.w((61, t), (63, t)); d.h(f.r(o, bo), 64.5, t, left=o, text='U'); d.w((66, t), (69, t)); d.h(f.c(bo, e), 70.5, t, left=bo, text='U')
        d.w((72, t), (74, t)); d.v(f.r(e, 'GNDA'), 74, t + 1.5, top=e); d.w((74, t), (77, t)); d.port(e, (77, t), 'U')
        d.at(sw, 88, t + 1, mirror='y', unit=unit); d.w((77, t), (sw, ext)); d.w((sw, post), (85, t + 2)); d.port(f'POST_{sd}', (85, t + 2))
        d.w((sw, com), (92, t + 1)); d.port(f'MON_{sd}', (92, t + 1), 'R')
    stage(d, 68, 38, rails)


def pfl_sum(d, rails):
    """The PFL / AFL bus: sum, re-invert, solo level, follower.  103 x 40"""
    f = Find(d); G = 'GNDA'; sum_level(d, 'PFL', 'PFL', 'GCANCEL_BUF')
    stage(d, 0, 29, wiper_follower, 'PFL_W', 'PFL_SIGO', f.amp('PFL_SIGO'), f.c('PFL_W', 'PFL_FIN'), f.r('PFL_FIN', G), f.c('PFL_FIN', G),
          f.r('PFL_SIGO', 'PFL_SIG'), 'PFL_SIG', wired=('PFL_W',)); stage(d, 76, 2, rails)


def mix_sheet(d, rails):
    """MIX L and R up to the master fader as two identical rows, the ground cancel buffer with its keeper under them."""
    f = Find(d)
    for sd, y in (('L', 0), ('R', 23)):
        sum_insert(d, y, 'MIX' + sd, 'SUM_' + sd, 'MIX_' + sd, 'GCANCEL_BUF', 'MIX_' + sd, 'PRE_' + sd)
        d.port('PRE_' + sd, (90, y + 18), 'R')
    stage(d, 2, 47, rails); d.note('GROUND CANCEL BUFFER', (49, 46), 1.5)
    d.port('GCANCEL', (44, 51), 'U'); d.v(f.r('GCANCEL', 'GNDA'), 44, 52.5, top='GCANCEL', text='L'); d.w((44, 51), (47, 51))
    stage(d, 47, 49, follower, 'GCANCEL', 'GCANCEL_BUF', f.amp('GCANCEL_BUF'), wired=('GCANCEL',))


def fader_mono(d, rails, spare_unit):
    """The master fader, two identical post-amp rows, and the mono sum with its re-inverter fed from both."""
    f = Find(d); G = 'GNDA'; p = pot_dual(d, 11, 38, f.pin('POT2', 2, 'MW_L')[0])
    for sd, y, wp, tp, ty in (('L', 1, 2, 3, 43), ('R', 20, 5, 6, 45)):
        w, post = 'MW_' + sd, 'POST_' + sd
        d.w(p[wp], (p[wp][0], y + 3), (18, y + 3)); d.port(w, (18, y + 3), 'U'); post_amp(d, 18, y, 'MST_' + sd, w, post, wired=(w, post))
        d.port(post, (55, y + 4), 'U'); d.w(p[tp], (p[tp][0], ty), (4, ty)); d.port('PRE_' + sd, (4, ty))
    d.w((55, 5), (59, 5), (59, 18), (64, 18)); d.w((55, 24), (60, 24), (60, 22), (64, 22))
    d.note('MONO', (64, 7), 1.5)
    stage(d, 64, 10, inv, 'POST_L', 'MONO_INV', f.amp('MONO_INV'), f.r('POST_L', 'MONO_N'), f.r('MONO_INV', 'MONO_N'), f.c('MONO_INV', 'MONO_N'), G,
          'POST_R', f.r('POST_R', 'MONO_N'), wired=('POST_L', 'POST_R', 'MONO_INV'))
    d.port('MONO_INV', (87, 19), 'U'); d.w((87, 19), (90, 19), (90, 27), (62, 27), (62, 38), (64, 38))
    stage(d, 64, 30, inv, 'MONO_INV', 'MONO', f.amp('MONO'), f.r('MONO_INV', 'MONO_N2'), f.r('MONO', 'MONO_N2'), f.c('MONO', 'MONO_N2'), G, wired=('MONO_INV',))
    stage(d, 22, 47, rails)
    if spare_unit: stage(d, 44, 48, spare, spare_unit)


def mute_relay(d, x, y, a, b, xa, xb, g):
    """The phones' G6K (not fitted: the way back from the PhotoMOS) at (x, y): the drivers' sides a, b on labels above, the normally
    closed contacts on one ground symbol, the coil, its 560R and diode at the right, the connector side xa, xb on labels.  17 x 15"""
    f = Find(d); k = relay_coil(d, x, y, xa, g)
    assert d.nets(k)['4'] == a and d.nets(k)['5'] == b and d.nets(k)['6'] == xb
    d.w((k, 4), (x - 1, y - 6)); d.port(a, (x - 1, y - 6), 'U'); d.w((k, 5), (x - 5, y - 6)); d.port(b, (x - 5, y - 6), 'U')
    d.w((k, 3), (x, y + 6), (x + 12, y + 6)); d.port(xa, (x + 12, y + 6), 'R'); d.w((k, 6), (x - 4, y + 8), (x + 12, y + 8)); d.port(xb, (x + 12, y + 8), 'R')


def relay_coil(d, x, y, xa, g):
    """A G6K with its connector-side pin 3 on xa, turned contacts left: the grounded contacts, the coil with its resistor and diode."""
    f = Find(d); k = f.pin('RELAY', 3, xa)[0]; coil = k + '_COIL'
    d.at(k, x, y, mirror='y'); d.fld(k, (-6.2, 2, 'right'), (-6.2, 3.5, 'right'))
    d.w((k, 7), (x - 3, y - 4), (x + 1, y - 4), (k, 2)); d.gnd((x + 1, y - 4), g, 'U')
    d.w((k, 1), (x + 4, y - 4), (x + 9, y - 4)); d.v(f.r('+VBUS', coil), x + 9, y - 5.5, top='+VBUS'); d.port('+VBUS', (x + 9, y - 7), 'R')
    d.v(f.two(('D',), 'RLY_DRV', coil), x + 9, y, top=coil); d.w((x + 9, y - 4), (x + 9, y - 1.5)); d.w((x + 9, y + 1.5), (x + 9, y + 4))
    d.w((k, 8), (x + 4, y + 4), (x + 9, y + 4)); d.w((x + 9, y + 4), (x + 12, y + 4)); d.port('RLY_DRV', (x + 12, y + 4), 'R')
    return k


def line_outs(d, chans, pitch, rails=None, starts=(0,)):
    """Balanced outputs as identical rows: DRV135, PhotoMOS in each leg, the relay that grounds the muted line, connector. The LEDs of the
    rows from one of 'starts' to the next are one string. chans: (source, + net, - net, + out, - out)."""
    f = Find(d); two = lambda key, pin, net: f.pin(key, pin, net)[0]
    for i, (src, p, n, xp, xn) in enumerate(chans):
        y = -1 + pitch * i; drv_stage(d, 0, y, src, p, n, wired=(p, n)); d.port(p, (26, y + 7), 'U'); d.port(n, (26, y + 9), 'D')
        u = two('PM2', 8, p); top = d.nets(u)['1']; end = d.nets(u)['4']
        d.at(u, 38, y + 4, rot=90, mirror='x', unit=1); d.at(u, 38, y + 12, rot=90, mirror='y', unit=2)
        d.fld(u, (2.6, -.4, 'left'), (2.6, .9, 'left'), unit=1); d.fld(u, (2.6, -.4, 'left'), (2.6, .9, 'left'), unit=2)
        d.w((26, y + 7), (u, 8)); d.w((26, y + 9), (u, 5)); d.w((u, 2), (45, y + 1), (45, y + 15), (u, 3))
        if i in starts:                                             # a string's top: +VBUS through its resistor
            d.port('+VBUS', (29, y + 1)); d.w((29, y + 1), (31.5, y + 1)); d.h(f.r('+VBUS', top), 33, y + 1, left='+VBUS', text='U'); d.w((34.5, y + 1), (u, 1))
        else: d.w((33, y + 15 - pitch), (33, y + 1), (u, 1))
        d.w((u, 4), (33, y + 15))
        if end == 'STR_K': d.port(end, (33, y + 15))
        x = 55; k = relay_coil(d, x, y + 1, xp, 'GNDA'); d.fld(k, (-6.2, -3.2, 'right'), (-6.2, -1.9, 'right')); assert d.nets(k)['6'] == xn
        d.w((u, 7), (x, y + 7), (k, 3)); d.w((x, y + 7), (x + 12, y + 7)); d.port(xp, (x + 12, y + 7), 'R')
        d.w((u, 6), (x - 4, y + 9), (k, 6)); d.w((x - 4, y + 9), (x + 12, y + 9)); d.port(xn, (x + 12, y + 9), 'R')
    if rails: stage(d, 75, 2, rails)


def control_room(d, rails):
    """C/Room level: per side the DIM key and its 91K, the dual pot, the follower; the DRV135s follow on the next sheet."""
    f = Find(d); G = 'GNDA'; p = pot_dual(d, 31, 30, f.pin('POT2', 2, 'CRW_L')[0])
    for sd, y, wp, tp, dy, unit in (('L', 2, 2, 3, 29, 1), ('R', 14, 5, 6, 39, 2)):
        w, fin, out, src, top = 'CRW_' + sd, 'CR_FIN' + sd, 'CRO_' + sd, 'CRSB_' + sd, 'CRP_' + sd
        stage(d, 0, dy, dim, src, top, f.r(src, top), f.pin('SW', (2, 5)[unit - 1], src)[0], unit, wired=(top,))
        d.port(top, (18, dy + 6), 'U'); d.w((15, dy + 6), (18, dy + 6)); d.w((18, dy + 6), (p[tp][0], dy + 6), p[tp])
        d.w(p[wp], (p[wp][0], y + 3), (40, y + 3)); d.port(w, (40, y + 3), 'U')
        stage(d, 40, y, wiper_follower, w, out, f.amp(out), f.c(w, fin), f.r(fin, G), f.c(fin, G), wired=(w,))
    stage(d, 74, 2, rails)


def headphones(d, bufs, rails):
    """The headphone amplifier: the dual pot, two identical composite rows, a PhotoMOS each. bufs: {side: the LME49600's four supply
    capacitors}.  98 x 53"""
    f = Find(d); G = 'GNDA'; p = pot_dual(d, 11, 50, f.pin('POT2', 2, 'PHW_L')[0])
    for sd, y, wp, tp, ty in (('L', 1, 2, 3, 55), ('R', 25, 5, 6, 57)):
        w, i, n, drv, buf, out, g = (t + sd for t in ('PHW_', 'PH_IN', 'PH_N', 'PH_DRV', 'PH_BUF', 'PHO_', 'PH_G'))
        d.w(p[wp], (p[wp][0], y + 3), (20, y + 3)); d.port(w, (20, y + 3), 'U'); d.w(p[tp], (p[tp][0], ty), (4, ty)); d.port('CRSB_' + sd, (4, ty))
        stage(d, 20, y, phones, w, f.amp(drv), f.c(w, i), f.r(i, G), f.c(i, G), f.pin('LME49600', 4, buf)[0], f.r(buf, out), f.r(out, n), f.c(drv, n),
              f.r(n, g), f.c(g, G), bufs[sd], out, wired=(w, out)); d.port(out, (59, y + 4), 'U')
    us = [f.pin('PM1', 4, 'PHO_' + sd)[0] for sd in 'LR']
    for sd, u, y in zip('LR', us, (5, 29)):                          # the switch, outside the loop, and the jack's bleed
        out = 'PHJ_' + sd; d.at(u, 76, y - 3, rot=90, mirror='x'); d.fld(u, (2.6, -.4, 'left'), (2.6, .9, 'left')); d.w((59, y), (u, 4)); d.w((u, 3), (82, y))
        d.w((82, y), (85, y)); d.port(out, (85, y), 'R'); down(d, f.r(out, 'PHONESGND'), 82, y, out, 'PHONESGND', text='L')
    # the LED string: +VBUS, 1K5, L, R, the series diode into RLY_DRV, its other half back over the LEDs
    d.port('+VBUS', (66.5, -1)); d.w((66.5, -1), (67.5, -1)); d.h(f.r('+VBUS', 'PH_LED'), 69, -1, left='+VBUS', text='U'); d.w((70.5, -1), (73, -1)); d.w((73, -1), (us[0], 1)); d.port('PH_LED', (73, -1), 'U')
    d.w((us[0], 2), (80, -1), (80, 15), (74, 15), (74, 23), (us[1], 1)); dd = f.pin('KKA', 3, 'PH_K')[0]; d.at(dd, 85, 23); d.w((us[1], 2), (dd, 3))
    d.w((dd, 1), (90, 22)); d.port('RLY_DRV', (90, 22), 'R'); d.w((dd, 2), (90, 24)); d.port('PH_LED', (90, 24), 'R')
    c = f.pin('SCH2', 3, 'GNDD')[0]; d.at(c, 96, 28); d.fld(c, (0, -3.2), (0, -1.9)); d.w((92, 28), (c, 1)); d.port('-VP', (92, 28)); d.w((c, 2), (100, 28)); d.port('+VP', (100, 28), 'R'); d.w((c, 3), (96, 31)); d.gnd((96, 31), 'GNDD')
    stage(d, 93, 6, rails)


def phones_guard(d):
    """What opens the phones' PhotoMOS besides the mute: a DC detector per side, a window on +VP and -VP, all wired-AND onto FLT_N; its
    shunt over the LED string and the latch MUTE_GO releases. The reference ladder and the two supplies at the right.  100 x 58"""
    f = Find(d); D = 'GNDD'; r = f.r; B = 33                         # B: the FLT_N line
    def cmpr(x, y, plus, minus):
        for key, tab in (('LM2901', CPP), ('CMP', PP)):
            for p in d.parts:
                t = tab.get(p['unit'])
                if p['key'] == key and t and p['pins'].get(str(t[2])) == 'FLT_N' and p['pins'][str(t[0])] == plus and p['pins'][str(t[1])] == minus:
                    u = (p['ref'], t); d.at(p['ref'], x, y, unit=p['unit']); d.w((p['ref'], t[2]), (B, y)); return [(p['ref'], q) for q in t[:2]]
        raise SystemExit(f'no comparator {plus} / {minus}')
    for sd, y in (('L', 0), ('R', 15)):                              # DC detector: +-2 V at PHO, 0.67 s
        a, n = 'PHO_' + sd, 'DET_' + sd
        d.port(a, (0, y + 6)); d.w((0, y + 6), (1.5, y + 6)); d.h(r(a, n), 3, y + 6, left=a, text='U'); d.w((4.5, y + 6), (8, y + 6))
        d.w((8, y + 6), (8, y + 5)); d.v(r('VREF6', n), 8, y + 3.5, top='VREF6'); d.w((8, y + 2), (8, y + 1)); d.port('VREF6', (8, y + 1), 'L')
        d.w((8, y + 1), (13, y + 1), (13, y + 2)); d.v(f.c('VREF6', n), 13, y + 3.5, top='VREF6'); d.w((13, y + 5), (13, y + 6)); d.w((8, y + 6), (13, y + 6))
        down(d, f.c(n, D), 10, y + 6, n); d.w((13, y + 6), (16, y + 6)); d.w((16, y + 6), (19, y + 6)); d.port(n, (16, y + 6), 'D')
        p, q = cmpr(26, y + 4, 'VH_D', n); d.w((19, y + 6), (19, y + 5), q); d.w((22, y + 3), p); d.port('VH_D', (22, y + 3))
        p, q = cmpr(26, y + 11, n, 'VL_D'); d.w((19, y + 6), (19, y + 10), p); d.w((22, y + 12), q); d.port('VL_D', (22, y + 12))
    y = 30                                                           # +VP: S_P against REF_P
    d.port('+VP', (4, y), 'U'); d.v(r('+VP', 'S_P'), 4, y + 2.5, top='+VP'); d.w((4, y), (4, y + 1)); d.w((4, y + 4), (4, y + 5)); down(d, r('S_P', D), 4, y + 5, 'S_P', text='L')
    p, q = cmpr(26, y + 6, 'S_P', 'REF_P'); d.w((4, y + 5), (8, y + 5)); down(d, f.c('S_P', D), 8, y + 5, 'S_P'); d.w((8, y + 5), (20, y + 5)); d.w((20, y + 5), p); d.port('S_P', (20, y + 5), 'U')
    d.port('VREF6', (13, y + 9)); d.h(r('VREF6', 'REF_P'), 14.5, y + 9, left='VREF6', text='U'); d.w((16, y + 9), (18, y + 9)); down(d, r('REF_P', D), 18, y + 9, 'REF_P', text='L')
    def hyst(y, n, q):
        d.w((18, y + 9), (21, y + 9)); d.w((21, y + 9), (21, y + 7), q); d.w((21, y + 9), (21, y + 12), (23, y + 12)); d.h(r('DRV_H', n), 24.5, y + 12, left=n, text='U')
        d.w((26, y + 12), (28, y + 12)); d.port('DRV_H', (28, y + 12), 'R'); d.port(n, (21, y + 12), 'D')
    hyst(y, 'REF_P', q)
    y = 45                                                           # -VP: S_N, lifted by VREF6, against REF_N
    d.port('VREF6', (4, y), 'U'); d.v(r('VREF6', 'REF_N'), 4, y + 2.5, top='VREF6'); d.w((4, y), (4, y + 1)); d.w((4, y + 4), (4, y + 5)); down(d, r('REF_N', D), 4, y + 5, 'REF_N', text='L')
    p, q = cmpr(26, y + 6, 'REF_N', 'S_N'); d.w((4, y + 5), (20, y + 5)); d.w((20, y + 5), p); d.port('REF_N', (20, y + 5), 'U')
    d.port('VREF6', (9, y + 9)); d.h(r('VREF6', 'S_N'), 10.5, y + 9, left='VREF6', text='U'); d.w((12, y + 9), (14, y + 9)); d.w((14, y + 9), (18, y + 9)); down(d, f.c('S_N', D), 18, y + 9, 'S_N')
    d.w((14, y + 9), (14, y + 10)); d.v(r('S_N', '-VP'), 14, y + 11.5, top='S_N', text='L'); d.w((14, y + 13), (14, y + 14)); d.port('-VP', (14, y + 14), 'D'); hyst(y, 'S_N', q)
    # FLT_N, the shunt over the string
    for a, b in zip((4, 9, 11, 19, 26, 36), (9, 11, 19, 26, 36, 51)): d.w((B, a), (B, b))
    qd, qs, ql = f.pin('PNPS', 1, 'QD_B')[0], f.pin('NPN', 1, 'SH_B')[0], f.pin('NPN', 1, 'QL_B')[0]
    d.w((B, 9), (38, 9)); d.port('FLT_N', (38, 9), 'U'); d.w((38, 9), (39.5, 9)); d.h(r('QD_B', 'FLT_N'), 41, 9, left='FLT_N', text='D'); d.w((42.5, 9), (45, 9))
    d.at(qd, 50, 9, mirror='x'); d.fld(qd, (2.3, -.5, 'left'), (2.3, .8, 'left')); d.w((45, 9), (qd, 1)); d.w((45, 9), (45, 8)); d.v(r('+VL', 'QD_B'), 45, 6.5, top='+VL', text='L'); d.w((45, 5), (45, 4), (51, 4)); d.w((51, 4), (qd, 2)); d.port('+VL', (51, 4), 'U')
    d.w((qd, 3), (51, 13)); d.w((51, 13), (55, 13)); d.port('DRV_H', (55, 13), 'U'); d.w((55, 13), (58, 13)); d.h(r('DRV_H', 'SH_B'), 59.5, 13, left='DRV_H', text='U'); d.w((61, 13), (64, 13)); down(d, r('SH_B', D), 64, 13, 'SH_B')
    d.at(qs, 70, 13); d.w((64, 13), (qs, 1)); d.w((qs, 3), (71, 9)); d.port('PH_LED', (71, 9), 'U'); d.w((qs, 2), (71, 16)); d.gnd((71, 16), D)
    # the latch
    d.at(ql, 40, 28, mirror='y'); d.w((ql, 3), (39, 19), (B, 19)); d.w((ql, 2), (39, 31)); d.gnd((39, 31), D)
    d.w((51, 13), (51, 21)); d.v(r('DRV_H', 'QL_B'), 51, 22.5, top='DRV_H'); d.w((51, 24), (51, 28)); d.w((ql, 1), (46, 28)); d.w((46, 28), (51, 28)); down(d, r('QL_B', D), 46, 28, 'QL_B')
    c = f.pin('DD', 3, 'QL_B')[0]; d.at(c, 61, 24); d.w((51, 28), (61, 28), (c, 3)); d.w((c, 1), (57, 24), (57, 25)); d.gnd((57, 25), D)
    d.w((c, 2), (66, 24)); d.h(r('QL_R', 'MUTE_GO'), 67.5, 24, left='QL_R', text='U'); d.w((69, 24), (72, 24)); d.port('MUTE_GO', (72, 24), 'R')
    mute_relay(d, 79, 39, 'PHO_L', 'PHO_R', 'PHJ_L', 'PHJ_R', 'PHONESGND'); d.note('Not fitted (the way back): a relay in place of the PhotoMOS', (71, 28))
    # thresholds and supplies
    x = 84; d.port('VREF6', (x, 3), 'U'); d.w((x, 3), (x, 4)); d.v(r('VREF6', 'VH_D'), x, 5.5, top='VREF6'); d.w((x, 7), (x, 8)); d.w((x, 8), (x + 3, 8)); d.port('VH_D', (x + 3, 8), 'R'); d.w((x, 8), (x, 9))
    d.v(r('VH_D', 'VL_D'), x, 10.5, top='VH_D'); d.w((x, 12), (x, 13)); d.w((x, 13), (x + 3, 13)); d.port('VL_D', (x + 3, 13), 'R'); down(d, r('VL_D', D), x, 13, 'VL_D')
    caps = sorted(p['ref'] for p in d.parts if p['key'] == 'C' and set(p['pins'].values()) == {'+VL', D})
    X, y = 42, 38; d.port('+VL', (X, y), 'U'); d.w((X, y), (X + 18, y)); d.w((X, y + 10), (X + 18, y + 10)); d.gnd((X, y + 10), D)
    for i, (key, un, a, b) in enumerate((('LM2901', 5, 3, 12), ('CMP', 3, 8, 4))):
        u = next(p['ref'] for p in d.parts if p['key'] == key and p['unit'] == un and p['pins'] == {str(a): '+VL', str(b): D}); xx = X + 3 + 11 * i
        d.at(u, xx, y + 5, unit=un); d.w((u, a), (xx - 1, y)); d.w((u, b), (xx - 1, y + 10)); d.v(caps[i], xx + 4, y + 5, top='+VL'); d.w((xx + 4, y + 3.5), (xx + 4, y)); d.w((xx + 4, y + 6.5), (xx + 4, y + 10))
    for t, xy in (('DC detector: 2 V at an output', (0, -2)), ('+VP and -VP window: an open R3 / R4', (0, 27)), ('Shunt over the LED string', (57, 5.5)), ('Latch, released by MUTE_GO', (54, 18.5)), ('Detector thresholds', (86, 3)), ('Supplies', (42, 35))): d.note(t, xy)


def pfl_switch(d, dg, caps, rails):
    """The PFL switcher: per side the solo and the monitor signal into one DG413 pair, the follower, its build-out; the DG413's logic
    supply and supply unit under them.  90 x 48"""
    f = Find(d); G = 'GNDA'
    for sd, y, a, b in (('L', 1, (1, 3, 2, 1), (4, 14, 15, 16)), ('R', 17, (2, 6, 7, 8), (3, 11, 10, 9))):
        crs, o, out = 'CRS_' + sd, f'CRSB_{sd}O', 'CRSB_' + sd; nodes = [f'SWP{sd}_S', f'SWM{sd}_S']
        for src, nd, t in zip(('PFL_SIG', 'MON_' + sd), nodes, (y + 2, y + 8)):
            d.port(src, (0, t)); d.w((0, t), (3, t)); d.h(f.c(src, nd), 4.5, t, left=src, text='U'); d.w((6, t), (10, t)); d.v(f.r(nd, G), 10, t + 1.5, top=nd)
            d.w((10, t), (15, t)); d.port(nd, (15, t), 'U'); d.w((15, t), (22, t))
        stage(d, 21, y, dg_pair, dg, a, b, wired=(*nodes, crs))
        d.port(crs, (36, y + 2), 'U'); d.w((36, y + 2), (39, y + 2)); d.v(f.r(crs, G), 39, y + 3.5, top=crs, text='L'); d.w((39, y + 2), (43, y + 2))
        stage(d, 43, y, follower, crs, o, f.amp(o), wired=(crs, o)); d.port(o, (58, y + 3), 'U'); d.w((58, y + 3), (61, y + 3))
        d.h(f.r(o, out), 62.5, y + 3, left=o, text='U'); d.w((64, y + 3), (67, y + 3)); d.port(out, (67, y + 3), 'R')
    stage(d, 0, 37, vl_supply, f.r('+VA', '+5VL'), f.pin('ZEN', 3, '+5VL')[0], f.c('+5VL', 'GNDD', '1u'), f.pin('SCH', 1, '+5VL')[0], '#FLG15')
    stage(d, 40, 34, dg_power, (dg, 5), caps); stage(d, 84, 2, rails)


def meter_in(d, m, sd):
    """A meter's rectifier and detector, joined: 100R, half-wave, sum with the direct signal (full wave), back to the left for the peak
    and average detector.  68 x 48"""
    f = Find(d); n = lambda t: f'{m}_{t}'; D = ('D',); src, mtr = 'CRSB_' + sd, 'MTR_' + sd; x2, hw = n('X2'), n('HW')
    d.port(src, (0, 9)); d.w((0, 9), (2, 9)); d.h(f.r(src, mtr), 3.5, 9, left=src, text='U'); d.w((5, 9), (9, 9)); d.port(mtr, (9, 9), 'U'); d.w((9, 9), (11, 9))
    stage(d, 11, 2, halfwave, f.amp(n('U1O')), f.r(mtr, n('N1')), f.two(D, hw, n('U1O')), f.two(D, n('U1O'), n('N1')), f.r(n('N1'), hw), wired=(mtr, hw))
    d.port(hw, (35, 3), 'U'); d.w((35, 3), (39, 3), (39, 11), (43, 11)); d.w((9, 9), (9, 15), (43, 15))
    stage(d, 43, 3, meter_sum, f.amp(x2), f.r(hw, n('N2')), f.r(mtr, n('N2')), f.r(x2, n('RG')), f.pin('TRIM', 1, n('RG'))[0], f.c(x2, n('N2')), wired=(mtr, hw, x2))
    d.port(x2, (66, 12), 'U'); d.w((66, 12), (69, 12), (69, 21), (41, 21), (0, 21), (0, 28), (4, 28)); d.w((41, 21), (41, 36), (39, 36))
    stage(d, 4, 25, peak, f.amp(n('U3O')), f.two(D, n('U3O'), n('PK1')), f.r(n('PK1'), n('PK')), f.c(n('PK'), 'GNDM'), f.c(n('U3O'), n('N4')),
          f.r(n('PK'), n('PKR')), f.r(n('PKR'), 'GNDM'), f.r(n('DETO'), n('N4')), f.two(D, n('N4'), n('U3O')), f.r(x2, n('AV')), f.c(n('AV'), 'GNDM'),
          f.pin('SJ3', 2, n('JSEL'))[0], f.amp(n('DETO')), f.r(n('DETO'), n('DET')), wired=(x2,))


def ladder(d, m, rails):
    """The meter's threshold ladder in two rows, joined, and every supply unit of the meter.  72 x 40"""
    f = Find(d); T = lambda k: f'{m}_T{k}'; steps = [f.r('+VM', T(20))] + [f.r(T(k), T(k - 1)) for k in range(20, 1, -1)]; end = [0]
    stage(d, 0, 0, lambda d: end.__setitem__(0, chain(d, '+VM', [('s', r) for r in steps[:10]], T(11))), wired=(T(11),))
    x = end[0]; d.port(T(11), (x, 2), 'U'); d.w((x, 2), (x + 2, 2), (x + 2, 9), (0, 9), (0, 14))
    stage(d, 0, 12, chain, T(11), [('s', r) for r in steps[10:]] + [('g', f.r(T(1), 'GNDM'))], wired=(T(11),))
    stage(d, 0, 26, rails)


def distribution(d, fl):
    """The master's supply branches: a PTC per wing and rail at the left, then per local branch the + and the - filter side by side."""
    f = Find(d); y = 0
    for w in 'LR':
        for s in '+-':
            a, b = s + 'VBUS', f'{s}VBUS_{w}'; stage(d, 0, y, chain, a, [('s', f.two(('PTC',), a, b))], b); y += 9
    for i, (rail, g) in enumerate((('VA', 'GNDA'), ('VP', 'GNDA'), ('VM', 'GNDM'), ('VL', 'GNDD'))):
        for s, x in (('+', 33), ('-', 67)):
            a, b = s + 'VBUS', s + rail; stage(d, x, 9 * i, chain, a, [('s', f.r(a, b)), ('g', f.two(('CP',), b, g))], b, flag=fl[b])
    stage(d, 33, 36, chain, '+VL', [('s', f.r('+VL', 'PWR_LA')), ('g', f.pin('LED', 2, 'PWR_LA')[0])])


def sub_pan(d, s='S', busl='MIXL', busr='MIXR'):
    """The subgroup's pan: the dual pot, then two identical rows, law buffer, coupler, 4K7 and the switch to the bus.  60 x 42"""
    f = Find(d); n = lambda t: f'{s}_{t}'; G = 'GNDA'; post = n('POST'); rv = f.pin('POT2', 2, n('PWL'))[0]
    d.at(rv, 11, 34); d.fld(rv, (6, 1, 'left'), (6, 2.5, 'left')); at = lambda p: ((d.pin(rv, p)[0] - d.ox) / 2.54, (d.pin(rv, p)[1] - d.oy) / 2.54)
    (x1, y1), (x6, y6) = at(1), at(6)
    d.w((rv, 1), (x1, y1 + 4), (x6, y6 + 4), (rv, 6)); d.w((x1 - 4, y1 + 4), (x1, y1 + 4)); d.port(post, (x1 - 4, y1 + 4))
    for p in (3, 4): d.w((rv, p), (at(p)[0], at(p)[1] + 1)); d.gnd((at(p)[0], at(p)[1] + 1))
    for sd, y, wp, unit, com, bp, gp, bus in (('L', 5, 2, 1, 2, 1, 3, busl), ('R', 22, 5, 2, 5, 4, 6, busr)):
        w, pb, pbn, pan = n('PW' + sd), n('PB' + sd), n('PBN' + sd), n('PAN' + sd)
        d.w((rv, wp), (at(wp)[0], y + 2), (18, y + 2)); d.port(w, (18, y + 2), 'U')
        stage(d, 18, y, law_buffer, w, pb, f.amp(pb), f.c(w, G), [f.r(w, pb), f.r(pbn, pb), f.r(pbn, G), f.c(pbn, pb)], wired=(w, pb))
        d.port(pb, (33, y + 3), 'U'); d.h(f.c(pb, pan), 37.5, y + 3, left=pb, text='U'); d.w((33, y + 3), (36, y + 3))
        sw = next(p['ref'] for p in d.parts if p['key'] == 'SW' and p['pins'].get(str(bp)) == bus); a = d.nets(sw)[str(com)]
        d.v(f.r(pan, G), 41, y + 4.5, top=pan); d.w((39, y + 3), (41, y + 3)); d.w((41, y + 3), (44, y + 3)); d.port(pan, (44, y + 3), 'U')
        d.h(f.r(pan, a), 47.5, y + 3, left=pan, text='U'); d.w((44, y + 3), (46, y + 3))
        d.at(sw, 53, y + 3, unit=unit); d.w((49, y + 3), (sw, com)); d.w((sw, bp), (58, y + 2)); d.port(bus, (58, y + 2), 'R')
        d.w((sw, gp), (56, y + 4), (56, y + 5)); d.gnd((56, y + 5))


def rail_pair(d, ics, pairs=(), pos='+VA', neg='-VA', g='GNDA', at=''):
    """The block's supplies as one figure, as the strip's sheets 17-18: every IC's supply unit between the two rails with its
    capacitors; pairs: decoupling with no supply unit of its own (a DRV135's), 'at' naming the IC."""
    N = len(ics) + len(pairs); w = 9 * (N - 1) + 5
    d.w((0, 2), (w, 2)); d.w((0, 12), (w, 12)); d.port(pos, (0, 2)); d.port(neg, (0, 12))
    for k, (u, cp, cn) in enumerate([*ics, *((None, *p) for p in pairs)]):
        x = 2 + 9 * k
        if u: p = (8, 4) if u[1] == 3 else (3, 12); d.at(u[0], x, 7, unit=u[1]); d.w((u[0], p[0]), (x - 1, 2)); d.w((u[0], p[1]), (x - 1, 12))
        d.v(cp, x + 3, 3.5, top=pos); d.v(cn, x + 3, 10.5, top=g); d.w((cp, 2 if d.nets(cp)['2'] == g else 1), (x + 3, 7)); d.w((x + 3, 7), (cn, 1 if d.nets(cn)['1'] == g else 2))
        d.w((x + 3, 7), (x + 1.5, 7), (x + 1.5, 7.5)); d.gnd((x + 1.5, 7.5), g)
    if at: d.note(at, (9 * len(ics) + 3, 15), 1.27)
