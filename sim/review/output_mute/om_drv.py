"""Output mute without a series contact (docs/proposals/output_mute_proposal.md): one DRV135 output of the master at
power-up, power-down and supply faults, for three contact maps of its G6K-2F-Y:

  series  as built (S1): COM = connector, NO = Sense node, NC = GNDA; the signal passes the closed NO contact
  shunt   option 1: the connector wired to the Sense node, COM on the line, NC = GNDA, NO unused
  none    no relay at all (the ten aux / sub outputs as built; "neither")

Circuit (master v0.14, one side): post-amp (OPA1612, +9.9 dB) - 47R - 100u NP + 47K - DRV135 VIN; each output pin -
22R (CS4c) - 10u NP (pair within 2 %, CS11b) - Sense node - contact map - 100 pF + 10K per leg (cable and receiver).
Rails: the master's audio branch, 1R + 470u per rail behind +/-VBUS, 100R load per rail.
Mute control: as sim/mute.cir reduces to: RAIL_OK = +V > 13.6 V and -V < -14.3 V, relays energised 2.8 s later,
released at once; contacts: NO opens `tno` after the release, NC closes `trel` after it (8.5 / 9.5 ms: the spec's
worst case with the 1N4148 flyback plus 1 ms of transfer), NC opens at once on energising.

Two DRV135 models, both unproven below the +/-4.5 V minimum supply (only the bench settles what a real part does there):
  beh  the datasheet block diagram (SBOS094B 8.2) with clamped op-amps, as sim/review/relays/drv134_pwr.cir (the deck
       behind master spec section 8), plus a +/-85 mA output current limit (SBOS094B: I_SC typ.)
  ti   TI's DRV134.LIB (not in the repo: sim/review/master/models/, git-ignored, or $TI_MODELS)

usage: python3 sim/review/output_mute/om_drv.py [beh|ti|both] [cases|tone|track|all]   -> prints tables (om_drv.out)
"""
import os, sys, subprocess, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
M = os.environ.get('TI_MODELS', os.path.join(HERE, '..', 'master', 'models'))
HAVE_TI = os.path.exists(os.path.join(M, 'DRV134.LIB'))

OA = """.subckt OA p n o vp vn h=1.5 vos=0 ilim=1
* 10 MHz single pole, output clamped to [V- + h, V+ - h] (mid-supply when the supply is under 2h), current limit.
* vmin = 0: the output stage drives at any supply, as the deck behind master spec section 8 assumed (the pessimistic
* case); vmin > 0: it is off (open) while V+ - V- is under vmin (the optimistic case: real parts are not specified there)
B1 0 y I=1e-3*(V(p)-V(n)+{vos})
Ry y 0 1e8
Cy y 0 15.9p
Bmid mid 0 V=(V(vp)+V(vn))/2
Blo lo 0 V=min(V(vn)+{h}, V(mid))
Bhi hi 0 V=max(V(vp)-{h}, V(mid))
Bc y 0 I=0.01*(max(V(y)-V(hi),0)+min(V(y)-V(lo),0))
Bo o1 0 V=max(min(V(y),V(hi)),V(lo))
Bout o1 o I={ilim}*({vmin} > 0 ? 0.5*(1+tanh((V(vp)-V(vn)-{vmin})/0.1)) : 1)*tanh((V(o1)-V(o))/(5*{ilim}))
.ends"""

DRV_BEH = """.subckt DRVX vin vop von sp sn vp vn
* SBOS094B 8.2: A1 inverter, A2 / A3 cross-coupled, 30K network, 10K from each Sense pin to ground, 50R outputs
XA1 0 n1 x vp vn OA h={hdrv}
R1 vin n1 30k
R2 n1 x 30k
XA2 n2p n2m a2 vp vn OA h={hdrv} vos=1m ilim=85m
R3 x n2m 30k
R4 n2m a2 30k
R5 vin n2p 30k
R6 n2p sn 30k
R7 sn 0 10k
XA3 n3p n3m a3 vp vn OA h={hdrv} vos=-1m ilim=85m
R8 vin n3m 30k
R9 n3m a3 30k
R10 x n3p 30k
R11 n3p sp 30k
R12 sp 0 10k
RO2 a2 vop 50
RO3 a3 von 50
.ends"""

DRV_TI = """.include {M}/DRV134.LIB
.subckt DRVX vin vop von sp sn vp vn
* TI pin order: -VO -Sense GND VIN V- V+ +Sense +VO
X1 von sn 0 vin vn vp sp vop DRV134
.ends"""

MAPS = {
    'series': """SNOP op xp noc 0 SWP
SNCP xp gr ncc 0 SWP
SNON on xn noc 0 SWN
SNCN xn gr ncc 0 SWN""",
    'shunt': """RWP op xp 1m
SNCP xp gr ncc 0 SWP
RWN on xn 1m
SNCN xn gr ncc 0 SWN""",
    'none': """RWP op xp 1m
RWN on xn 1m""",
}

# rail waveform parameters (seconds): start of each ramp, ramp length, start of each fall, fall length; an optional dip
DEF = dict(tdp=0, tdn=0, rupp=0.18, rupn=0.18, tpp=100, tpn=100, fallp=0.068, falln=0.068, dip=0, tdip=100, ddip=0.02,
           vsig=0, fsig=1000, tsig=0, trel=9.5e-3, tno=8.5e-3, rcp=0.1, rcn=0.05, rgr=0.01, cn=10.2e-6, rl=10e3,
           hold=0)


def deck(model, cmap, p, tstop, tstep, out, tstart=0.0):
    q = dict(DEF); q.update(p); vmin = q.pop('vmin', 0)
    drv = DRV_BEH if model == 'beh' else DRV_TI.format(M=M)
    par = ' '.join(f'{k}={v}' for k, v in q.items())
    return f"""* output mute deck (om_drv.py): model {model}, contact map {cmap}
.param {par}
.param hopa=0.6 hdrv=2.5 vmin={vmin}
{OA}
{drv}
* ---- rails at the master's bus (+/-VBUS) and its audio branch 1R + 470u (+/-VA)
BVP vbp 0 V=17*max(0,min(1,(time-{{tdp}})/{{rupp}}))*max(0,min(1,1-(time-{{tpp}})/{{fallp}}))*(1-{{dip}}*(5/17)*u(time-{{tdip}})*u({{tdip}}+{{ddip}}-time))
BVN vbn 0 V=-17*max(0,min(1,(time-{{tdn}})/{{rupn}}))*max(0,min(1,1-(time-{{tpn}})/{{falln}}))*(1-{{dip}}*(5/17)*u(time-{{tdip}})*u({{tdip}}+{{ddip}}-time))
RAP vbp vap 1
CAP vap 0 470u
RLAP vap 0 100
RAN vbn van 1
CAN van 0 470u
RLAN van 0 100
* ---- post-amp, build-out, coupler, DRV135, in-loop 22R and 10u, Sense nodes op / on
VSIG fs 0 SIN(0 {{vsig}} {{fsig}} {{tsig}})
CFIN fs fin 2.2u
RFIN fin 0 100k
XPA fin fn fo vap van OA h={{hopa}} vos=0.5m
RF1 fo fn 4.7k
RF2 fn 0 2.2k
RBO fo fo2 47
CPOST fo2 post 100u
RPOST post 0 47k
XD post vop von op on vap van DRVX
RXP vop vopr 22
CVP vopr op 10u
RXN von vonr 22
CVN vonr on {{cn}}
* ---- contact map; cable and receiver per leg
{MAPS[cmap]}
RGR gr 0 {{rgr}}
CCP xp 0 100p
RRP xp 0 {{rl}}
CCN xn 0 100p
RRN xn 0 {{rl}}
.model SWP SW(RON={{rcp}} ROFF=1e9 VT=0.5 VH=0.1)
.model SWN SW(RON={{rcn}} ROFF=1e9 VT=0.5 VH=0.1)
* ---- mute control: RAIL_OK, 2.8 s timer (reset in ~1 ms), contact delays as ideal lines
BOK ok 0 V=0.25*(1+tanh((V(vbp)-13.6)/0.02))*(1+tanh((-14.3-V(vbn))/0.02))
BTM 0 tm I=V(ok)*(1/2.8)*(1-u(V(tm)-1.2)) - (1-V(ok))*1000*V(tm)
CTM tm 0 1
RTM tm 0 1e9
BEN en 0 V=max({{hold}}, 0.25*(1+tanh((V(tm)-1)/0.002))*(1+tanh((V(ok)-0.5)/0.05)))
REN1 en ta1 50
T1 ta1 0 tb1 0 Z0=50 TD={{tno}}
RT1 tb1 0 50
REN2 en ta2 50
T2 ta2 0 tb2 0 Z0=50 TD={{trel}}
RT2 tb2 0 50
BNO noc 0 V=2*V(tb1)
BNC ncc 0 V=(1-V(en))*(1-2*V(tb2))
* ---- measured quantities
BIP ip 0 V=(V(vop)-V(vopr))/22
BIN in 0 V=(V(von)-V(vonr))/22
.options reltol=1e-4 abstol=1e-10 method=gear
.control
set noaskquit
set wr_singlescale
tran {tstep} {tstop} {tstart} {tstep} uic
wrdata {out} v(vbp) v(vbn) v(vap) v(van) v(post) v(vop) v(von) v(op) v(on) v(xp) v(xn) v(ip) v(in) v(en) v(ncc)
quit
.endc
.end
"""


COLS = ('t', 'vbp', 'vbn', 'vap', 'van', 'post', 'vop', 'von', 'op', 'on', 'xp', 'xn', 'ip', 'in', 'en', 'ncc')


def run(model, cmap, p, tstop=4.4, tstep=50e-6, tag='x', tstart=0.0):
    base = os.path.join(RAW, f'{tag}_{os.getpid()}')      # one name per process: several runs may share raw/
    out, cir = base + '.txt', base + '.cir'
    if os.path.exists(out): os.unlink(out)
    open(cir, 'w').write(deck(model, cmap, p, tstop, tstep, out, tstart))
    r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=1800)
    if not os.path.exists(out): raise RuntimeError(f'{tag}: no output\n' + (r.stdout + r.stderr)[-1500:])
    d = np.loadtxt(out)
    if d[-1, 0] < tstop * 0.999: raise RuntimeError(f'{tag}: stopped at {d[-1, 0]} s\n' + (r.stdout + r.stderr)[-800:])
    return {k: d[:, i] for i, k in enumerate(COLS)}


def win(d, a, b):
    m = (d['t'] >= a) & (d['t'] <= b)
    return {k: v[m] for k, v in d.items()}


def pk(x):
    return float(np.max(np.abs(x))) if len(x) else float('nan')


def resid(w):
    """Peak at the connector: differential, common mode, either leg; and the DRV135 pin current."""
    return dict(diff=pk(w['xp'] - w['xn']), cm=pk((w['xp'] + w['xn']) / 2), leg=max(pk(w['xp']), pk(w['xn'])),
                i=max(pk(w['ip']), pk(w['in'])))


def mv(x):
    return f'{x * 1e3:8.3f}' if x < 0.9995 else f'{x * 1e3:8.0f}'


def unmute_time(d):
    k = np.where(np.diff((d['en'] > 0.5).astype(int)) > 0)[0]
    return float(d['t'][k[0]]) if len(k) else None


# ---- the cases of master spec section 8 / drv134_pwr.cir, plus the late rail's delay swept
UP = [('both rails together', dict()),
      ('-V 10 ms late', dict(tdn=0.010)), ('-V 30 ms late', dict(tdn=0.030)), ('-V 100 ms late', dict(tdn=0.100)),
      ('-V 300 ms late', dict(tdn=0.300)), ('+V 100 ms late', dict(tdp=0.100)), ('+V 300 ms late', dict(tdp=0.300))]
DOWN = [('mains-off, +V falls 30 ms first (0.25 V/ms)', dict(tpp=4.0, tpn=4.03)),
        ('mains-off, -V falls 30 ms first', dict(tpn=4.0, tpp=4.03)),
        ('mains-off, both together, +V 0.288 / -V 0.243 V/ms', dict(tpp=4.0, tpn=4.0, fallp=17 / 288, falln=17 / 243)),
        ('-V crowbar (1 ms), +V stays', dict(tpn=4.0, falln=1e-3)),
        ('+V crowbar (1 ms), -V stays', dict(tpp=4.0, fallp=1e-3)),
        ('-V lost in 68 ms, +V stays', dict(tpn=4.0)),
        ('20 ms dip to +/-12 V', dict(dip=1, tdip=4.0))]


def cases(model):
    print(f'\n=== {model}: power-up, no programme. Peak at the connector while muted (mV), then the step at un-mute ===')
    print(f'{"case":26s} {"map":7s} {"diff":>8s} {"CM":>8s} {"leg":>8s} {"I pin mA":>9s} | un-mute at  step diff / CM (mV)  coupler V at un-mute')
    for name, p in UP:
        for cmap in ('none', 'series', 'shunt'):
            d = run(model, cmap, p, tag=f'{model}_{cmap}_up')
            tu = unmute_time(d)
            if cmap == 'none':
                r = resid(win(d, 0, 2.9)); print(f'{name:26s} {cmap:7s} {mv(r["diff"])} {mv(r["cm"])} {mv(r["leg"])} {r["i"]*1e3:9.2f} |')
                continue
            r = resid(win(d, 0, tu - 0.002))
            a, b = win(d, tu - 0.003, tu - 0.001), win(d, tu, tu + 0.3)
            d0, c0 = np.mean(a['xp'] - a['xn']), np.mean((a['xp'] + a['xn']) / 2)
            sd, sc = pk(b['xp'] - b['xn'] - d0), pk((b['xp'] + b['xn']) / 2 - c0)
            cp, cn = np.mean(a['vop'] - a['op']), np.mean(a['von'] - a['on'])
            print(f'{name:26s} {cmap:7s} {mv(r["diff"])} {mv(r["cm"])} {mv(r["leg"])} {r["i"]*1e3:9.2f} | {tu:6.3f} s   {sd*1e3:7.3f} / {sc*1e3:7.3f}       {cp*1e3:+.2f} / {cn*1e3:+.2f} mV')
    print(f'\n=== {model}: power-down and faults at 4.000 s, relays closed before. Peak at the connector from 3.99 s (mV) ===')
    print(f'{"case":50s} {"map":7s} {"diff":>8s} {"CM":>8s} {"leg":>8s} {"I pin mA":>9s}  first |leg| > 10 mV after  coupler V at the end')
    for name, p in DOWN:
        for cmap in ('none', 'series', 'shunt'):
            d = run(model, cmap, p, tag=f'{model}_{cmap}_dn')
            w = win(d, 3.99, 4.4); r = resid(w)
            big = np.where((np.abs(w['xp']) > 0.01) | (np.abs(w['xn']) > 0.01))[0]
            t10 = f'{(w["t"][big[0]] - 4.0) * 1e3:6.1f} ms' if len(big) else '     never'
            e = win(d, 4.38, 4.4)
            print(f'{name:50s} {cmap:7s} {mv(r["diff"])} {mv(r["cm"])} {mv(r["leg"])} {r["i"]*1e3:9.2f}  {t10}                 {np.mean(e["vop"]-e["op"]):+.2f} / {np.mean(e["von"]-e["on"]):+.2f} V')


def dbu_pk(l):
    return 0.7746 * 10 ** (l / 20) * np.sqrt(2)


def tone(model):
    """Programme present while the shunt is closed: pin current, the die's dissipation, the residual at the connector.
    hold=0 keeps the relay released (muted) with both rails up: the 2.8 s of every power-up, or a failed coil."""
    print(f'\n=== {model}: shunt map, muted with both rails at +/-17 V and a sine at POST (the DRV135 input) ===')
    print(f'{"POST":>9s} {"f Hz":>6s} {"I pin pk mA":>11s} {"rms mA":>7s} {"P die W":>8s} {"P 22R mW":>9s} {"connector diff pk mV":>21s} {"dB re un-muted":>15s}')
    for lv in (-10, 0, 4, 10, 20):
        for f in (50, 100, 1000, 5000):
            vs = dbu_pk(lv) / (1 + 4.7 / 2.2)
            per = 1 / f; n = 20 if f >= 1000 else 8
            t0 = 0.6; tstop = t0 + n * per
            d = run(model, 'shunt', dict(vsig=vs, fsig=f, tsig=0.3), tstop=tstop, tstep=per / 400, tag=f'{model}_tone', tstart=t0 - 0.0)
            w = win(d, tstop - 4 * per, tstop)
            # the supply power of the two output amps: each pin's current comes from +VA when it sources, -VA when it sinks
            psup = np.mean(np.where(w['ip'] > 0, w['vap'], -w['van']) * np.abs(w['ip'])) + \
                np.mean(np.where(w['in'] > 0, w['vap'], -w['van']) * np.abs(w['in']))
            pext = 22 * (np.mean(w['ip'] ** 2) + np.mean(w['in'] ** 2))
            pq = 5.2e-3 * 34
            dpk = pk(w['xp'] - w['xn'])
            ref = 2 * dbu_pk(lv)       # the un-muted differential output, +6 dB
            print(f'{lv:+6d} dBu {f:6d} {pk(w["ip"])*1e3:11.1f} {np.sqrt(np.mean(w["ip"]**2))*1e3:7.1f} {psup - pext + pq:8.2f} {pext/2*1e3:9.1f} {dpk*1e3:21.2f} {20*np.log10(dpk/ref):15.1f}')


def track(model):
    """Option 2: what is left with the rails switched or released together (no relay at all). The start is common; what
    remains is the two ramps' mismatch (ADJ capacitor tolerance) and, at mains-off, the two loads' different fall rates."""
    print(f'\n=== {model}: no relay ("none" map), rails tracking at the source. Peak at the connector (mV) ===')
    print(f'{"case":62s} {"diff":>8s} {"CM":>8s} {"leg":>8s}')
    T = [('up: common start, ramps equal', dict()),
         ('up: common start, -V ramp 2 % slower (ADJ caps sorted as CS11b)', dict(rupn=0.18 * 1.02)),
         ('up: common start, -V ramp 5 % slower', dict(rupn=0.18 * 1.05)),
         ('up: common start, -V ramp 20 % slower (47u +/-20 % as bought)', dict(rupn=0.18 * 1.2)),
         ('up: common start, -V ramp 40 % slower (both caps at their limits)', dict(rupn=0.18 * 1.4)),
         ('up: -V 1 ms late, ramps equal', dict(tdn=1e-3)),
         ('up: -V 3 ms late, ramps equal', dict(tdn=3e-3)),
         ('up: fast common ramp 20 ms (a switch at the power entry), -V 0.5 ms late', dict(rupp=0.02, rupn=0.02, tdn=0.5e-3)),
         ('down: both released together, +V 0.288 / -V 0.243 V/ms (the two loads)', dict(tpp=4.0, tpn=4.0, fallp=17 / 288, falln=17 / 243)),
         ('down: both together, equal rates 0.25 V/ms', dict(tpp=4.0, tpn=4.0)),
         ('down: -V crowbar 1 ms, +V switched off 0.1 ms later and falls by its load', dict(tpn=4.0, falln=1e-3, tpp=4.0001, fallp=17 / 288)),
         ('down: -V crowbar 1 ms, +V crowbarred 0.2 ms later (cross-triggered)', dict(tpn=4.0, falln=1e-3, tpp=4.0002, fallp=1e-3)),
         ('down: -V lost by its load, +V switched off 1 ms later', dict(tpn=4.0, falln=17 / 243, tpp=4.001, fallp=17 / 288))]
    for name, p in T:
        d = run(model, 'none', p, tag=f'{model}_track')
        r = resid(win(d, 0, 2.9) if name.startswith('up') else win(d, 3.99, 4.4))
        print(f'{name:62s} {mv(r["diff"])} {mv(r["cm"])} {mv(r["leg"])}')


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'both'
    what = sys.argv[2] if len(sys.argv) > 2 else 'all'
    models = ['beh', 'ti'] if which == 'both' else [which]
    for m in models:
        if m == 'ti' and not HAVE_TI:
            print("\n(TI's DRV134.LIB not found: set TI_MODELS; the 'ti' runs are skipped)"); continue
        if what in ('cases', 'all'): cases(m)
        if what in ('tone', 'all'): tone(m)
        if what in ('track', 'all'): track(m)
