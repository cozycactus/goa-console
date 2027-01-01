"""The PSU regulator board as drawn (psu_spec.md v0.3): the deck is built from the board's netlist, boards/psu/psu.net, part
by part, so what is simulated is the schematic. Console load and unmuted DRV135 outputs: as psu_linear.py.

    python3 psu_board.py [up] [down] [fault] [step] [loop] [margin] > psu_board.out      (ngspice, numpy; no TI models needed)
    PSU_NET=path   another netlist;   JOBS=n   parallel runs

Models: R / C / L at the netlist's values (2200 uF 15 mohm, 220 uF 60 mohm ESR), MOSFET level 1 + capacitances from the
IXTP80N075L2 data sheet (gfs 24 / 30 / 36 S at 40 A: KP 7.2 / 11 / 16; VTO 2.5-4.5 V), BJTs and diodes generic, OPA1656 / LM393 / TL431 / LTV-817S / SCRs
behavioural (gain-bandwidth, slew, output current and swing; thresholds; latch and holding current). LRS-150-24: a source
behind a current limit that rises in 30 ms and falls in 10 ms. NOT modelled: heating, the LRS's hiccup (the limit is
held for ever, which is worse for the MOSFET and the SCR). Every figure is a model estimate.
"""
import os, re, subprocess, sys, numpy as np
import psu_linear as P
L, om_rails = P.L, P.om_rails
HERE = os.path.dirname(os.path.abspath(__file__))
NET = os.environ.get('PSU_NET', os.path.join(HERE, '..', '..', '..', 'boards', 'psu', 'psu.net'))


def netlist():
    s = open(NET).read()
    val = dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)', s))
    pins = {}
    for m in re.finditer(r'\(net\s*\(code "[^"]*"\)\s*\(name "([^"]*)"\)(.*?)(?=\(net\s*\(code|\Z)', s, re.S):
        for r, p in re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', m[2]):
            pins.setdefault(r, {})[p] = m[1].split('/')[-1]
    return val, pins


def num(v):
    m = re.match(r'(\d+)([RKMunp]?)(\d*)', v)
    return float(f'{m[1]}.{m[3] or 0}') * {'': 1, 'R': 1, 'K': 1e3, 'M': 1e6, 'u': 1e-6, 'n': 1e-9, 'p': 1e-12}[m[2]]


NODE = {'+V': 'vp', '0V': '0', '-V': 'vn', 'POS_LC': 'lca', 'NEG_LC': 'lcb', 'RAMP': 'vr', 'STOP': 'st'}
DEFQ = dict(vseta=24.0, vsetb=21.6, ilrs=9.0, vto=3.5, kp=11, tpsa=100, tpsb=100, tshb=100, rshb=0.05)


def board(q):
    val, pins = netlist()
    n = lambda r, p: (lambda x: NODE.get(x, x.lower()))(pins[r][str(p)])
    o = []
    tol = q.get('tol', {})
    for r, v in sorted(val.items()):
        k = re.match(r'[A-Z]+', r)[0]
        if r not in pins or k == 'J': continue
        a = lambda *ps: ' '.join(n(r, p) for p in ps)
        if k == 'R': o.append(f'R_{r} {a(1, 2)} {num(v) * tol.get(r, 1):g}')
        elif k == 'C':
            esr = {2200e-6: .015, 220e-6: .06, 47e-6: .2}.get(round(num(v), 9), .005)
            o.append(f'C_{r} {n(r, 1)} x{r} {num(v):g}\nRE_{r} x{r} {n(r, 2)} {esr}')
        elif k == 'L': o.append(f'L_{r} {n(r, 1)} x{r} {num(v):g}\nRL_{r} x{r} {n(r, 2)} 7m')
        elif k == 'D':
            if 'BZX' in v: o.append(f"D_{r} {a(1, 3)} DZ{v.split('C')[-1].replace('V', 'P')}")
            elif 'LED' in v or 'green' in v: o.append(f'D_{r} {a(2, 1)} DLEDG')
            else: o.append(f'D_{r} {a(2, 1) if v == "SS54" else a(1, 3)} {"DSK54" if v == "SS54" else "DBAT"}')
        elif k == 'Q':
            if v.startswith('IXTP'):
                i = 'A' if n(r, 2) == 'lca' else 'B'
                o.append(f'M_{r} {a(2)} {a(1)} sm{r} sm{r} NPWR\nVR{i} sm{r} {a(3)} 0\nCGS_{r} {a(1, 3)} 3.4n\nCGD_{r} {a(1, 2)} 250p\nD_{r} {a(3, 2)} D1A')
            elif v in ('MMBT3904', 'MMBT3906'): o.append(f'Q_{r} {a(3, 1, 2)} Q{v[-4:]}')
            elif v == 'BSS138': o.append(f'M_{r} {a(3, 1, 2, 2)} NBSS')
            else:                                                       # SCR: 2N6505G K A G, MCR100 K G A
                big = v.startswith('2N'); g, an = (3, 2) if big else (2, 3); kk, an, g = n(r, 1), n(r, an), n(r, g)
                ih, ron, rg, igt = (20e-3, .03, 200, 8e-3) if big else (1e-3, .5, 1e3, 60e-6)
                o.append(f'D_{r} {g} g{r} D1A\nRG_{r} g{r} {kk} {rg}\n'
                         f'BL_{r} 0 l{r} I=1e-3*max(0,1-V(l{r}))*max(0.5+0.5*tanh((V(g{r},{kk})-{rg * igt})/0.05),0.9*(0.5+0.5*tanh((V(l{r})-0.3)/0.05))*(0.5+0.5*tanh((V({an},{kk})-0.78)/0.01)))-1e-4*V(l{r})\nCL_{r} l{r} 0 10n\n'
                         f'BS_{r} {an} {kk} I=(0.5+0.5*tanh((V(l{r})-0.5)/0.05))*max(0,V({an},{kk})-0.75)/{ron}')
        elif k == 'U':
            if v == 'TL431': o.append(f'BT_{r} {a(1, 3)} I=max(0,min(0.1,2*(V({n(r, 2)},{n(r, 3)})-2.495)))*(0.5+0.5*tanh((V({n(r, 1)},{n(r, 3)})-1.8)/0.1))+1e-6*V({n(r, 1)},{n(r, 3)})\nCT_{r} {a(1, 3)} 50p')
            elif v == 'LTV-817S': o.append(f'D_{r} {a(1)} y{r} DLED\nVO_{r} y{r} {a(2)} 0\nBO_{r} {a(4, 3)} I=max(0,i(VO_{r}))*tanh(max(0,V({n(r, 4)},{n(r, 3)}))/0.1)')
            elif v == 'LM393':
                for t, (ou, im, ip) in (('a', (1, 2, 3)), ('b', (7, 6, 5))):
                    o.append(f'BC_{r}{t} {n(r, ou)} 0 I=6e-3*tanh(max(0,V({n(r, ou)}))/0.15)*(0.5+0.5*tanh((V({n(r, im)})-V({n(r, ip)}))/0.5m))*(0.5+0.5*tanh((V({n(r, 8)})-2)/0.1))')
            elif v == 'OPA1656':
                hi, lo = n(r, 8), n(r, 4)
                for t, (ou, im, ip) in (('a', (1, 2, 3)), ('b', (7, 6, 5))):
                    if n(r, ou) == 'spare': continue
                    w = f'{r}{t}'; drv = n(r, ou)
                    o.append(f"""BG_{w} {lo} a{w} I=tanh(3.33e-2*(V({n(r, ip)})-V({n(r, im)}))/2.4e-3)*2.4e-3*(0.5+0.5*tanh((V({hi},{lo})-4)/0.2))
CG_{w} a{w} {lo} 100p
RG_{w} a{w} {lo} 300meg
BH_{w} a{w} {lo} I=0.01*max(0,V(a{w})-V({hi})+0.25)-0.01*max(0,V({lo})+0.25-V(a{w}))
BO_{w} o{w} {lo} V=min(max(V(a{w}),V({lo})),max(V({hi}),V({lo})))-V({lo})
BP_{w} {lo} {drv} I=0.05*tanh((V(o{w})-V({drv}))/(50*0.05))
IQ_{w} {hi} {lo} DC 7.8m""")
        else: raise SystemExit(f'no model for {r} {v}')
    for i, x, rtn, t in (('A', 'pos_in', '0', 'a'), ('B', 'neg_in', 'vn', 'b')):
        o.append(f"""BV{i} vs{i} 0 V={{vset{t}}}*max(0,min(1,(time-{{t{t}}})/0.03))*max(0,min(1,1-(time-{{toff{t}}})/0.01))
BX{i} {rtn} {x} I=max(0,min({{ilrs}},(V(vs{i})-V({x},{rtn}))/0.02))
CX{i} {x} {rtn} 470u
BPS{i} {'lca vp' if t == 'a' else 'lcb 0'} I=u(time-{{tps{t}}})*{'V(lca,vp)' if t == 'a' else 'V(lcb)'}/0.03""")
    o.append('BSHB 0 vn I=u(time-{tshb})*V(0,vn)/{rshb}')
    o.append("""VPRI prx 0 0
RPRI prx 0 1
VCRA cra 0 0
RCRA cra 0 1
VCRB crb 0 0
RCRB crb 0 1
.model NPWR NMOS(LEVEL=1 VTO={vto} KP={kp} W=1 L=1 LAMBDA=0.002 RD=12m)
.model NBSS NMOS(LEVEL=1 VTO=1.1 KP=0.35 W=1 L=1 RD=1)
.model Q3904 NPN(IS=7e-15 BF=200 VAF=75 IKF=0.07 RB=10 RC=1 CJE=5p CJC=4p TF=0.35n TR=200n)
.model Q3906 PNP(IS=1.4e-15 BF=180 VAF=20 IKF=0.08 RB=10 RC=2.5 CJE=8p CJC=10p TF=0.18n TR=180n)
.model D1A D(IS=1e-9 N=1.8 RS=0.02)
.model DBAT D(IS=1e-7 N=1.05 RS=2)
.model DLED D(IS=1e-14 N=1.8 RS=2)
.model DLEDG D(IS=1e-18 N=2 RS=5)
.model DZ12 D(IS=1e-12 N=1.5 RS=10 BV=12 IBV=5m CJO=130p)
.model DZ5P1 D(IS=1e-12 N=1.5 RS=20 BV=5.1 IBV=5m CJO=200p)""")
    return '\n'.join(o) + '\n' + (f"BSH vp 0 I=V(vp)/{q['rshort']}*u(time-{{tshort}})\n" if q['rshort'] else '') + \
        (f"BSTEP tp 0 I={q['istep']}*u(time-{{tstep}})\n" if q.get('istep') else '') + (f"BSTEN 0 tn I={q['istepn']}*u(time-{{tstep}})\n" if q.get('istepn') else '') + \
        (f"RXA tp 0 {q['rxa']}\n" if q['rxa'] else '') + (f"RXB 0 tn {q['rxb']}\n" if q['rxb'] else '')


P.psu = board
P.D.update(DEFQ, ta=.01, tb=.01, toffa=100, toffb=100)
L.STR = tuple(L.STR) + ('tol',)


LOOPNETS = {'+V', '0V', '-V', 'NC', 'POS_LC', 'NEG_LC', 'POS_GT', 'NEG_GT', 'POS_S', 'NEG_S', 'POS_LB', 'NEG_LB', 'POS_EO', 'NEG_EO',
            'POS_FB', 'NEG_FB', 'SUM', 'VB12', 'RAMP', 'VREF', 'LAG_T', 'LAG_O', 'SPARE'}


def loops():
    """loop gain of the outer loop, broken between the op-amp output (with its integrator capacitor) and the 470 ohm gate resistor: only the parts that sit wholly on the regulators' own
    nets, with the raw supplies, the reference, the ramp and VB12 as DC sources"""
    print('\n=== loop gain, injected between the error amplifier and the gate resistor: crossover, phase margin, gain margin ===')
    global netlist
    full = netlist
    val, pins = full()
    keep = {r: v for r, v in val.items() if r in pins and r[0] != 'J' and {x for x in pins[r].values() if not x.startswith('unconnected')} <= LOOPNETS}
    netlist = lambda: (keep, pins)
    for drv, nm in (('pos_eo', '+V'), ('neg_eo', '-V')):
        for ln, p in (('3.3 / 2.8 A', {}), ('0.2 / 0.2 A', dict(ia=.2, ib=.2)), ('4.5 / 4 A', dict(ia=4.5, ib=4)), ('3.3 / 2.8 A, +2 mF', dict(cx=2e-3)), ('0.2 A, +2 mF', dict(ia=.2, ib=.2, cx=2e-3)), ('0.2 A, +2 mF, gfs min', dict(ia=.2, ib=.2, cx=2e-3, kp=7.2)), ('4.5 / 4 A, Vth 4.5 V, gfs min', dict(ia=4.5, ib=4, vto=4.5, kp=7.2)),
                      ('3.3 / 2.8 A, no console C', dict(cw=1e-9)), ('3.3 / 2.8 A, 220u ESR 20 mohm', dict(esr2=.02))):
            x = dict(ia=3.3, ib=2.8, cx=1e-9, cw=1e-3, esr2=.06); x.update(p); q = dict(P.D); q.update({k: p[k] for k in ('kp', 'vto') if k in p})
            par = ' '.join(f'{k}={v}' for k, v in q.items() if k not in L.STR + ('lrs',))
            b = board(q); b = re.sub(r'(?m)^(B[VXP][AB]|BPS[AB]|BSHB|VPRI|RPRI|[VR]CR[AB]|CX[AB]) .*$', '', b)
            b = re.sub(r'(?m)^(RE_C\d+ .*) 0\.06$', rf'\1 {x["esr2"]}', b)
            b += f"""VA lca 0 {P.D['vseta']}
VB lcb vn 21.6
VC vr 0 2.495
VD vref 0 2.495
VE vb12 0 12
RLA tp 0 {17 / x['ia']}
RLB 0 tn {17 / x['ib']}
RWA vp tp 34m
RWB vn tn 34m
CWA tp wa {x['cw']}
RWC wa 0 0.05
CWB tn wb {x['cw']}
RWD wb 0 0.05
CWX tp 0 {x['cx']}
CWY tn 0 {x['cx']}
"""
            b = re.sub(rf'(?m)^(R_\w+) {drv} (\w+) 470$', rf'\1 brk \2 470\nVLOOP {drv} brk DC 0 AC 1', b); assert 'VLOOP' in b
            base = os.path.join(P.RAW, f'loop_{os.getpid()}')
            open(base + '.cir', 'w').write(f"""* loop
.param {par}
{b}
.model DSK54 D(IS=1e-5 N=1.2 RS=0.02)
.nodeset v(vp)=17 v(vn)=-17 v(lcb)=4.6 v(pos_eo)=21.3 v(neg_eo)=4.2 v(pos_gt)=21.3 v(neg_gt)=4.2 v(pos_s)=17.2 v(neg_s)=0.2
.options itl1=2000 gmin=1e-11 reltol=1e-3
.control
op
print v(vp) v(vn) v(pos_eo) v(neg_eo)
ac dec 60 10 5meg
let t=-v({drv})/v(brk)
wrdata {base}.txt vr(t) vi(t)
.endc
.end
""")
            r = subprocess.run(['ngspice', '-b', base + '.cir'], capture_output=True, text=True, timeout=200)
            try: d = np.loadtxt(base + '.txt')
            except OSError: print(nm, ln, 'FAILED', r.stdout[-200:], r.stderr[-200:]); continue
            os.unlink(base + '.txt'); f = d[:, 0]; T = d[:, 1] + 1j * d[:, 3]
            g = 20 * np.log10(abs(T)); ph = np.degrees(np.unwrap(np.angle(T)))
            c = np.where((g[:-1] > 0) & (g[1:] <= 0))[0]; z = np.where((ph[:-1] > -180) & (ph[1:] <= -180))[0]
            op = re.findall(r'v\((\w+)\) = (\S+)', r.stdout)
            print(f"{nm} {ln:30s} " + (', '.join(f'{f[i]:.0f} Hz PM {180 + ph[i]:.0f}' for i in c) or 'no crossing') + ' ; GM ' +
                  (', '.join(f'{-g[i]:.0f} dB at {f[i] / 1e3:.0f} kHz' for i in z[:2]) or '-') + '   op ' + ' '.join(f'{a}={float(b):.2f}' for a, b in op))
    netlist = full


def main(what):
    A = P.ALL
    if 'up' in what:
        P.ev('power-up', [(n, p, 1.6, .005, A) for n, p in (
            ('both together', {}), ('-V unit 300 ms late', dict(tb=.31)), ('+V unit 300 ms late', dict(ta=.31)),
            ('MOSFET Vth 2.5 V', dict(vto=2.5)), ('MOSFET Vth 4.5 V, gfs min, 4.5 A on +V', dict(vto=4.5, kp=7.2, rxa=17 / 1.2)))], 1)
    if 'down' in what:
        P.ev('mains off at 1.4 s', [(n, p, 1.9, 1.4, A) for n, p in (
            ('+V unit first by 16 ms', dict(toffa=1.4, toffb=1.416)), ('-V unit first by 16 ms', dict(toffa=1.416, toffb=1.4)),
            ('both together', dict(toffa=1.4, toffb=1.4)), ('both, 4.5 A on +V', dict(toffa=1.4, toffb=1.4, rxa=17 / 1.2)),
            ('both, 4.5 A, Vth 4.5 V, gfs min', dict(toffa=1.4, toffb=1.4, rxa=17 / 1.2, vto=4.5, kp=7.2)))], 0)
    if 'fault' in what:
        P.ev('faults at 1.4 s', [(n, p, 2.0, 1.4, A) for n, p in (
            ('+V shorted, 0.05 ohm', dict(rshort=.05, tshort=1.4)), ('-V shorted, 0.05 ohm', dict(tshb=1.4)),
            ('+V MOSFET shorts', dict(tpsa=1.4)), ('-V MOSFET shorts', dict(tpsb=1.4)),
            ('LRS #1 dies', dict(toffa=1.4)), ('LRS #2 dies', dict(toffb=1.4)))], 0)
    if 'step' in what:
        print('\n=== +1 A load step at the console end, typical load: deviation of each output, mV: min, max, after 8-10 ms; crossings ===')
        for name, q, m, err in P.table([(n, p, 1.41, 1.4, ()) for n, p in (('step on +V', dict(istep=1, tstep=1.4)), ('step on -V', dict(istepn=1, tstep=1.4)))]):
            print(name, err or ('+V %.1f %.1f %.1f (%d)' % m['dev0'] + ' ; -V %.1f %.1f %.1f (%d)' % m['dev1'] + f"  heat {m['p'][0]:.1f} + {m['p'][1]:.1f} W at {m['i'][0]:.2f} / {m['i'][1]:.2f} A"))
    if 'loop' in what: loops()


if __name__ == '__main__':
    main(sys.argv[1:] or ('up', 'down', 'fault', 'step', 'loop'))
