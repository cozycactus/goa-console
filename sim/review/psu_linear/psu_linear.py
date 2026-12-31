"""Linear PSU with one common reference (docs/proposals/psu_linear_proposal.md): mains toroid 2 x 18 V, a bridge and
20 mF per rail, two floating regulators with an N-channel MOSFET follower each, -V slaved to +V, one soft-start /
soft-stop reference, crowbars that fire together. Console load and unmuted DRV135 outputs: the output-mute study's
decks (../output_mute/om_linpsu.py, om_rails.py), imported unchanged. No TI models needed.

    python3 psu_linear.py [steady] [up] [step] [down] [hybrid] [fault] > psu_linear.out      (ngspice, numpy)

Real parts at component level: transformer (three coupled windings), bridges, reservoirs, gate-supply doublers, MOSFETs
(level 1), gate resistors, dividers, compensation, output capacitors. Behavioural: op-amps (3 MHz single pole, clamped to
their supplies), constant-current limit, supply supervisor (thresholds and latch), SCRs. NOT modelled: core saturation at
switch-on, the DC fuses, MOSFET heating. Every figure is a model estimate.
"""
import os, re, sys, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'output_mute'))
import tipatch
tipatch.models_dir = lambda *a, **k: ''        # only the behavioural DRV135 models are used here
import om_rails, om_linpsu as L
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)

# Block RKD data: no-load factor, short-circuit loss split equally between primary and secondaries, no-load loss
#            Vsec  VA   k_nl  Pcu   Pfe
TX = {'300/18': (18., 300, 1.06, 19.8, 1.93), '400/18': (18., 400, 1.05, 24.6, 3.2),
      '400/20': (20., 400, 1.05, 24.6, 3.2)}      # 400/20: the same data scaled, for the heat comparison only


def tx(name):
    v, va, k, pcu, pfe = TX[name]
    n = 230 / (v * k)
    ls = L.LM / n ** 2
    return dict(rp=pcu / 2 / (va / 230) ** 2, rs=pcu / 4 / (va / 2 / v) ** 2, rfe=230 ** 2 / pfe, ls=ls,
                kc=1 - L.LLK / (2 * ls))


D = dict(L.LDEF)
D.update(tx('400/18'), ilim=6.5, uvth=17.9, uvon=20.5, rup=85, rdn=250, marg=1.0, rshort=0, tshort=100, vos=0,
         tcrowa=100, tcrowb=100, xtrig=1, sstop=1,
         tdly=0.4, rinr=47.0, tbyp=0.3, imbt=2.5, tstep=100)      # 47 ohm in the primary for 0.3 s; start 0.4 s after the raw supplies are up


def rail(r, raw, out, rtn, s, st):
    """one floating regulator; r = suffix, st = the op-amp's drive (inp, inn nodes)"""
    return f"""* ---- rail {r}: gate supply (doubler from the secondary, 33 V zener), MOSFET follower, 10 mohm sense, output caps
CD{r} {s} dx{r} 100u
DD1{r} {raw} dx{r} D1A
DD2{r} dx{r} dy{r} D1A
CBST{r} dy{r} {rtn} 100u
RZ{r} dy{r} vb{r} 1k
DZ{r} {rtn} vb{r} DZ33
CZ{r} vb{r} {rtn} 10u
BO{r} {rtn} ox{r} I=max(-2e-3,min(2e-3, 0.02*(V({st[0]})-V({st[1]})+{{vos}})))
CO{r} ox{r} {rtn} 1n
BOC{r} ox{r} {rtn} I=0.1*max(0,V(ox{r})-V(vb{r})+1)-0.1*max(0,V({rtn})-V(ox{r}))
BOB{r} oy{r} {rtn} V=V(ox{r})-V({rtn})
RO{r} oy{r} o{r} 50
RG{r} o{r} g{r} 100
BOFF{r} g{r} {out} I=0.05*max(V(la),V(lb))*max(0,V(g{r})-V({out}))
BIL{r} g{r} {out} I=0.2*max(0,(V(sr{r})-V({out}))-0.01*{{ilim}})/0.01
DGS{r} {out} g{r} DZ15
M{r} {raw} g{r} sr{r} sr{r} NPWR
CGS{r} g{r} sr{r} 3.6n
CGD{r} g{r} {raw} 245p
VR{r} sr{r} si{r} 0
RSN{r} si{r} {out} 10m
CU{r} {out} cu{r} 220u
RCU{r} cu{r} {rtn} 0.1
CV{r} {out} {rtn} 100n
RMIN{r} {out} {rtn} 1.5k
DR{r} {rtn} {out} DSK54
DP{r} {out} {raw} D1A
"""


def lrs_tf(q):
    """hybrid: two LRS-150-24 (21.6 V, 8 A limit, om_rails' model: rise 30 ms from ta / tb, fall 10 ms from toffa / toffb)
    through 10 uH into the same reservoirs; the gate supplies are ideal 14 V above the raw supply (a small boost)"""
    out = 'VPRI prx 0 0\nRPRI prx 0 1\n'
    for r, a, b, rtn, raw in (('A', 'ta', 'toffa', '0', 'lca'), ('B', 'tb', 'toffb', 'vn', 'lcb')):
        out += f"""BVS{r} vs{r} 0 V=21.6*max(0,min(1,(time-{{{a}}})/0.03))*max(0,min(1,1-(time-{{{b}}})/0.01))
BS{r} {rtn} sx{r} I=max(0,min(8,(V(vs{r})-V(sx{r},{rtn}))/0.02))
CS{r} sx{r} {rtn} 470u
LS{r} sx{r} sy{r} 10u
RS{r} sy{r} {raw} 5m
VCR{r} {raw} cr{r} 0
CR{r} cr{r} cr{r}2 {{cres}}
RCR{r} cr{r}2 {rtn} 15m
"""
    return out + 'RX1 s1a lca 1k\nRX2 s2a lcb 1k\nVXA xga lca 14\nRXGA xga dyA 10\nVXB xgb lcb 14\nRXGB xgb dyB 10\n'


def psu(q):
    uv = '0.5*(1+tanh((min(V(lca),V(lcb)-V(vn))-{%s})/0.02))'
    return (lrs_tf(q) if q.get('lrs') else L.mains_tf(q)) + f"""{rail('A', 'lca', 'vp', '0', 's1a', ('pa', 'na'))}{rail('B', 'lcb', '0', 'vn', 's2a', ('pb', 'nb'))}
.model NPWR NMOS(LEVEL=1 VTO=3.3 KP=20 W=1 L=1 LAMBDA=0.005 RD=17m)
.model D1A D(IS=1e-9 N=1.8 RS=0.05)
.model DZ33 D(IS=1e-12 N=1.5 RS=5 BV=33 IBV=1m)
.model DZ15 D(IS=1e-12 N=1.5 RS=5 BV=15 IBV=1m)
* ---- +V error amp: reference (2.5 V) against 5K8 / 1K; also held to |-V| + marg
BPA pa 0 V=(1-max(V(la),V(lb)))*min(V(vr), (max(0,-V(vn))+{{marg}})/6.8)
RF1 vp na 5.8k
RF2 na 0 1k
CFA oA na 5.6n
* ---- -V error amp: the sum of the rails (10K / 10K) against 0 V: -V follows +V
RSU1 vp pb 10k
RSU2 pb vn 10k
CSUM pb vn 10n
RFB 0 nb 5.8k
CFB oB nb 5.6n
* ---- supervisor: run after both raw supplies > uvon for tdly; stop (ramp down) when either < uvth or a crowbar fires
BUV up 0 V={uv % 'uvth'}
BTM 0 tm I=(1/{{tdly}})*(1-{L.S('V(tm)-1.2', '0.01')})*u(min(V(lca),V(lcb)-V(vn))-{{uvon}})*u(0.05-V(vr))
CTM tm 0 1
RTM tm 0 1e9
BTR tm 0 I=1e3*V(tm)*(1-V(up))
BST 0 st I=1e-3*max(0,1-V(st))*u(V(tm)-1)-1e-3*V(st)*max((1-V(up))*{{sstop}},max(V(la),V(lb)))
CST st 0 100n
RST st 0 1e9
BVR 0 vr I=u(V(st)-0.5)*{{rup}}/6.8*(1-{L.S('V(vr)-2.5', '2m')})-(1-u(V(st)-0.5))*{{rdn}}/6.8*tanh(V(vr)/5m)
CVR vr 0 1
RVR vr 0 1e6
BSCRA vp 0 I=V(la)*max(0,V(vp)-0.7)/0.03
BSCRB 0 vn I=V(lb)*max(0,-V(vn)-0.7)/0.03
BLA 0 la I=1e-3*max(0,1-V(la))*max(u(time-{{tcrowa}}), {{xtrig}}*max(u(V(lbd)-0.5),u(-V(vp)-V(vn)-{{imbt}})))
CLA la 0 10n
RLA la 0 1e9
RLBD lb lbd 15k
CLBD lbd 0 1n
BLB 0 lb I=1e-3*max(0,1-V(lb))*max(u(time-{{tcrowb}}), {{xtrig}}*max(u(V(lad)-0.5),u(V(vp)+V(vn)-{{imbt}})))
CLB lb 0 10n
RLB lb 0 1e9
RLAD la lad 15k
CLAD lad 0 1n
""" + (f"BSH vp 0 I=V(vp)/{q['rshort']}*u(time-{{tshort}})\n" if q['rshort'] else '') + \
        (f"BSTEP tp 0 I={q['istep']}*u(time-{{tstep}})\n".format(**q) if q.get('istep') else '') + (f"BSTEN 0 tn I={q['istepn']}*u(time-{{tstep}})\n".format(**q) if q.get('istepn') else '') + (f"RXA tp 0 {q['rxa']}\n" if q['rxa'] else '') + (f"RXB 0 tn {q['rxb']}\n" if q['rxb'] else '')


VEC = ['vp', 'vn', 'vap', 'van', 'g1p', 'g1n', 'lca', 'lcb', 'vr', 'st', 'cbp', 'cbn',
       'i(VRA)', 'i(VRB)', 'i(VPRI)', 'i(VCRA)', 'i(VCRB)']


def run(j):
    name, p, tstop, a, tags = j
    q = dict(D); q.update(p)
    par = ' '.join(f'{k}={v}' for k, v in q.items() if k not in L.STR + ('lrs',))
    con = om_rails.console2(q); con = con[:con.find('* ---- DUT 1: master main L')]
    vecs = VEC + [f'{s}{t}_{n}' for t in tags for s in 'mg' for n in ('op', 'on')]
    base = os.path.join(RAW, re.sub(r'\W+', '_', name) + f'_{os.getpid()}')
    body = f"""* {name}
.param {par}
.param hopa=0.6 hdrv=2.5
{''.join(L.submodel(t) + chr(10) for t in tags)}
{psu(q)}
VPD pd 0 0
{om_rails.om_track.switch(q)}
{con}
{L.duts(tags)}
.model DPROT D(IS=1e-12 N=1.8 RS=0.05)
.model DSK54 D(IS=1e-5 N=1.2 RS=0.02)
.model DMBR12 D(IS=6e-6 N=1.05 RS=0.008)
.model DMBR1 D(IS=0.5e-6 N=1.05 RS=0.08)
.model DBAV D(IS=2e-12 N=1.4 RS=1 CJO=1.5p)
"""
    log = ''
    for opts in L.OPTS:
        open(base + '.cir', 'w').write(body + f"""{opts}
.control
set noaskquit
set wr_singlescale
set numdgt=10
tran 20u {tstop} 0 50u uic
wrdata {base}.txt {' '.join(v if v.startswith('i(') else f'v({v})' for v in vecs)}
quit
.endc
.end
""")
        r = subprocess.run(['ngspice', '-b', base + '.cir'], capture_output=True, text=True, timeout=1500)
        log = r.stdout + r.stderr
        if L.BADLOG.search(log) or not os.path.exists(base + '.txt'):
            continue
        x = np.loadtxt(base + '.txt'); os.unlink(base + '.txt')
        if x[-1, 0] < tstop * (1 - 1e-6):
            continue
        d = {k: x[:, i] for i, k in enumerate(['t'] + vecs)}
        os.unlink(base + '.cir')
        return name, q, measure(d, a, tags), None
    return name, q, None, ' '.join(log.split()[-40:])


def measure(d, a, tags):
    t = d['t']; k = t >= a; e = t >= t[-1] - 0.1          # 0.1 s = 5 mains cycles
    dt = np.gradient(t); w = lambda x: float(np.sum(x[e] * dt[e]) / dt[e].sum())
    rawb = d['lcb'] - d['vn']
    pa, pb = (d['lca'] - d['vp']) * d['i(VRA)'], d['lcb'] * d['i(VRB)']
    m = dict(out=(w(d['vp']), w(d['vn'])), raw=[(float(x[e].min()), w(x), float(x[e].max())) for x in (d['lca'], rawb)],
             i=(w(d['i(VRA)']), w(d['i(VRB)'])), p=(w(pa), w(pb)), ripi=[w(d[f'i(VCR{r})'] ** 2) ** .5 for r in 'AB'],
             ipri=w(d['i(VPRI)'] ** 2) ** .5, pin=None, pkpri=float(np.abs(d['i(VPRI)'][k]).max()),
             ripple=[float(np.ptp(d[x][e] - np.polyval(np.polyfit(t[e], d[x][e], 1), t[e]))) * 1e3 for x in ('vp', 'vn')], ppk=(float(pa[k].max()), float(pb[k].max())),
             e=(float(np.sum((pa * dt)[k])), float(np.sum((pb * dt)[k]))),
             imb=float(np.abs(d['vap'] + d['van'])[k].max()), imbp=float(np.abs(d['vp'] + d['vn'])[k].max()),
             ipk=(float(d['i(VRA)'][k].max()), float(d['i(VRB)'][k].max())), vmax=(float(d['vp'].max()), float(-d['vn'].min())))
    dn = np.where(k & (d['vp'] < 16.0))[0]
    if a > 1.19:                                          # load-step runs: deviation from the value just before the step
        for i, x in enumerate(('vp', 'vn')):
            b = d[x][(t > a - 1e-3) & (t < a)].mean(); y = (d[x] - b)[k] * (1, -1)[i] * 1e3; tt = t[k] - a
            fin = y[tt > .008].mean(); z = np.sign(y - fin)[tt > 2e-5]
            m['dev%d' % i] = (float(y.min()), float(y.max()), float(fin), int(np.sum(np.abs(np.diff(z)) > 1)))
    m['tdn'] = float(t[dn[0]] - a) * 1e3 if len(dn) else None
    for s in 'mg':
        df = [float(np.abs(d[f'{s}{g}_op'] - d[f'{s}{g}_on'])[k].max()) * 1e3 for g in tags]
        cm = [float(np.abs(d[f'{s}{g}_op'] + d[f'{s}{g}_on'])[k].max()) * 500 for g in tags]
        m[s] = (min(df), max(df), min(cm), max(cm)) if tags else None
    return m


def table(jobs):
    with ProcessPoolExecutor(int(os.environ.get('JOBS', os.cpu_count() or 2))) as ex:
        return list(ex.map(run, jobs))


ALL = ('b0', 'b3', 's0', 'm0')
LOAD = {'typ 3.3 / 2.8 A': {}, '4 / 4 A': dict(rxa=17 / .70, rxb=17 / 1.21), '4.5 / 2.8 A': dict(rxa=17 / 1.2)}


def ev(title, jobs, up):
    print(f'\n=== {title} ===\nunmuted DRV135 outputs, peak mV, range over 4 DRV135 models: main L diff | CM ; group sub diff | CM;  '
          'max |V+ + V-| at the PSU / master, V; +V < 16 V after the event, ms; end state')
    for name, q, m, err in table(jobs):
        if err:
            print(f'{name:52s} FAILED {err}'); continue
        f = lambda x: f'{x[0]:6.1f}-{x[1]:6.1f} | {x[2]:6.1f}-{x[3]:6.1f}'
        td = f"{m['tdn']:.0f}" if m['tdn'] else '-'
        print(f"{name:52s} {f(m['m'])} ; {f(m['g'])} ; {m['imbp']:.2f} / {m['imb']:.2f} ; {td:>4s} ; "
              f"{m['out'][0]:+.2f} / {m['out'][1]:+.2f}  Ipk {m['ipk'][0]:.1f}/{m['ipk'][1]:.1f} A Ppk {m['ppk'][0]:.0f}/{m['ppk'][1]:.0f} W "
              f"E {m['e'][0]:.0f}/{m['e'][1]:.0f} J  Ipri pk {m['pkpri']:.1f} A  Vmax {m['vmax'][0]:.2f}/{m['vmax'][1]:.2f}")


def main(what):
    if 'steady' in what:
        print('=== steady state (last 0.1 s of 1.4 s): raw min / mean / max, output ripple pk-pk, regulator heat, primary ===')
        jobs = [(f'{x} VA/V mains x{km} {ln}', dict(tx(x), kmains=km, **ld), 1.4, .025, ())
                for x in TX for km in (0.9, 1.0, 1.1) for ln, ld in LOAD.items()]
        for name, q, m, err in table(jobs):
            if err:
                print(name, 'FAILED', err); continue
            a, b = m['raw']
            print(f"{name:42s} +V {a[0]:5.2f}/{a[1]:5.2f}/{a[2]:5.2f}  -V {b[0]:5.2f}/{b[1]:5.2f}/{b[2]:5.2f}  out {m['out'][0]:+.3f}/{m['out'][1]:+.3f}"
                  f"  rip {m['ripple'][0]:.2f}/{m['ripple'][1]:.2f} mV  I {m['i'][0]:.2f}/{m['i'][1]:.2f}  heat {m['p'][0]:4.1f}+{m['p'][1]:4.1f}={sum(m['p']):4.1f} W"
                  f"  Icap {m['ripi'][0]:.1f}/{m['ripi'][1]:.1f} A  pri {m['ipri']:.2f} A {m['ipri'] * 230 * q['kmains']:.0f} VA")
    if 'step' in what:
        print('\n=== +1 A load step at the PSU terminals, typical load: deviation of each output, mV: min, max, after 8-10 ms; crossings of the final value ===')
        for name, q, m, err in table([(n, p, 1.21, 1.2, ()) for n, p in (('step on +V', dict(istep=1, tstep=1.2)), ('step on -V', dict(istepn=1, tstep=1.2)))]):
            print(name, err or ('+V %.1f %.1f %.1f (%d)' % m['dev0'] + ' ; -V %.1f %.1f %.1f (%d)' % m['dev1']))
    if 'up' in what:
        ev('power-up', [(n, p, 1.2, .005, ALL) for n, p in (
            ('mains phase 0', {}), ('mains phase 90', dict(ton=.03)), ('mains -10 %', dict(kmains=.9)), ('mains +10 %', dict(kmains=1.1)),
            ('reservoirs +V -20 / -V +20 %', dict(kresa=.8, kresb=1.2)), ('reservoirs +V +20 / -V -20 %', dict(kresa=1.2, kresb=.8)),
            ('tracking offset +20 mV', dict(vos=.02)), ('tracking offset -20 mV', dict(vos=-.02)),
            ('4.5 A on +V, mains -10 %', dict(kmains=.9, rxa=17 / 1.2)),
            ('no inrush resistor', dict(rinr=0.0)))], 1)
    if 'down' in what:
        o = dict(toffm=1.0)
        ev('mains off at 1.0 s and interruptions', [(n, p, ts, 1.0, ALL) for n, p, ts in (
            ('off, phase 0', o, 1.5), ('off, phase 90', dict(toffm=1.005), 1.5), ('off, mains -10 %', dict(o, kmains=.9), 1.5),
            ('off, reservoirs +V -20 / -V +20 %', dict(o, kresa=.8, kresb=1.2), 1.5),
            ('off, reservoirs +V +20 / -V -20 %', dict(o, kresa=1.2, kresb=.8), 1.5),
            ('off, 4.5 A on +V', dict(o, rxa=17 / 1.2), 1.5), ('off, 4 A on -V', dict(o, rxb=17 / 1.2), 1.5),
            ('off, no soft stop (tracking alone)', dict(o, sstop=0), 1.5),
            ('off, no soft stop, reservoirs +20 / -20 %', dict(o, sstop=0, kresa=1.2, kresb=.8), 1.5),
            ('interruption 20 ms', dict(o, tback=1.02), 1.9), ('interruption 100 ms', dict(o, tback=1.1), 2.2),
            ('interruption 300 ms', dict(o, tback=1.3), 2.4))], 0)
    if 'hybrid' in what:
        h = lambda c, **k: dict(lrs=1, cres=c, uvth=20.0, uvon=21.0, tdly=0.1, **k)
        jobs = []
        for c, cn in ((2.2e-3, '2.2 mF'), (10e-3, '10 mF')):
            jobs += [(f'{cn} up, -V unit 300 ms late', h(c, ta=.01, tb=.31), 1.2, .005, ALL),
                     (f'{cn} up, +V unit 300 ms late', h(c, ta=.31, tb=.01), 1.2, .005, ALL),
                     (f'{cn} off, +V unit first by 16 ms', h(c, toffa=1.0, toffb=1.016), 1.5, 1.0, ALL),
                     (f'{cn} off, -V unit first by 16 ms', h(c, toffa=1.016, toffb=1.0), 1.5, 1.0, ALL)]
        ev('hybrid: two LRS-150-24 as raw supplies for the same regulators', jobs, 1)
    if 'fault' in what:
        ev('faults at 1.0 s', [(n, p, 1.5, 1.0, ALL) for n, p in (
            ('+V secondary opens', dict(tlosta=1.0)), ('-V secondary opens', dict(tlostb=1.0)),
            ('+V crowbar, both fire', dict(tcrowa=1.0)), ('-V crowbar, both fire', dict(tcrowb=1.0)),
            ('+V crowbar, no cross-fire', dict(tcrowa=1.0, xtrig=0)),
            ('+V shorted, 0.05 ohm at the PSU', dict(tshort=1.0, rshort=.05)),
            ('+V shorted, no imbalance trip', dict(tshort=1.0, rshort=.05, imbt=100)),
            ('+V conductor opens at the master', dict(tcoa=1.0)))], 0)


if __name__ == '__main__':
    main(sys.argv[1:] or ('steady', 'step', 'up', 'down', 'hybrid', 'fault'))
