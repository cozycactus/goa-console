"""Output mute, option 1: shunt-only contacts on the master's five DRV135 outputs (main L / R / mono, C/Room L / R).
docs/proposals/output_mute_proposal.md, item "shunt". The phones (K6) are another item.

Option 1 in circuit terms, per relay K1-K5 and per pole (K1 shown; K2 MAIN_R, K3 MAIN_M, K4 CRL, K5 CRR the same):
  hot leg   MAIN_L_P {C43.2, U7.7 +Sense, K1.4 NO} and MAIN_L_XP {CN5.10, D83.3, K1.3 COM} merge into one net;
            K1.4 (NO) leaves that net and is left unconnected; K1.3 (COM) stays on it; K1.2 (NC) stays on GNDA.
  cold leg  MAIN_L_N {C44.2, U7.2 -Sense, K1.5 NO} and MAIN_L_XN {CN5.11, D84.3, K1.6 COM} merge; K1.5 (NO) left
            unconnected; K1.6 (COM) stays; K1.7 (NC) stays on GNDA.
  Coil, RLY_DRV, Q1 and the mute control unchanged. Released (muted): COM-NC shorts the line, which is now the
  driver's Sense node, to GNDA. Energised (playing): the line has no contact in it.

Circuit and rails as om_drv.py (one side of one output): post-amp (OPA1612, +9.9 dB) - 47R - 100u NP + 47K - DRV135
VIN; each output pin - 22R (CS4c) - 10u NP (10.2u on the cold leg: the pair within 2 %, CS11b) - Sense node - contact
map - link - jack, with 100 pF + 10K per leg (cable and receiver) at the jack. Rails: +/-VBUS behind the master's audio
branch, 1R + 470u per rail, 100R load per rail. Mute control: om_drv.py's reduction of sim/mute.cir (RAIL_OK = +V >
13.6 V and -V < -14.3 V; energised 2.8 s later; released at once; NO opens 8.5 ms, NC closes 9.5 ms after a release).
Additions here: the BAV199 at the link's board end to +/-VA (CS4b, sim/review/cs4/jack_protect.py's diode model), the
link's resistance, phantom (48 V through 6K81 per leg at the jack), shorts at the jack, a TS plug.

DRV135 models (both unproven below the +/-4.5 V minimum supply: only the bench settles what a real part does there):
  beh  om_drv.py's: the SBOS094B 8.2 block diagram with clamped single-pole amps and a +/-85 mA limit (A2 / A3), here
       with the output current drawn from the rails (class B) instead of from ground, the 5.2 mA quiescent current
       (SBOS094B typ.) and diodes from every signal pin to both rails (TI's model has them; the behavioural one had
       none), so the die's dissipation is the power into its pins and phantom on a Sense pin behaves
  ti   TI's DRV134.LIB (not in the repo: sim/review/master/models/, git-ignored, or $TI_MODELS); needs ngbehavior=psa
       (.spiceinit in this folder; ngspice runs with this folder as cwd)
The die's dissipation in both = the power into all of the DRV's pins (V+, V-, VIN, both Sense, both VO), averaged.

Junction temperature: steady state from theta_JA 150 C/W (SBOS094B, SO-8) at 40 C ambient; a 2.8 s pulse from the
published SOIC-8 Foster network of onsemi's NCV7356 (datasheet NCV7356/D Rev. 14, Feb 2026, Table 1 "SOIC-8 Thermal RC
Network Models": 53 mm2 / 719 mm2 of 1 oz copper on 1.6 mm FR4, theta_JA 187 / 128 C/W). That is another die in
another SOIC-8: an estimate for the DRV135.

usage: python3 sim/review/output_mute/om_shunt.py [section ...]       (no argument: every section, as om_shunt.out)
  sections: prog multi thermal depth make unmute phantom short ts film fail check
"""
import os, sys, subprocess, itertools, threading, numpy as np
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import om_drv                                           # noqa: E402  (paths, and the original deck for the checks)
RAW = om_drv.RAW
M, HAVE_TI = om_drv.M, om_drv.HAVE_TI
JOBS = int(os.environ.get('OM_JOBS', '6'))
_ctr = itertools.count()
_lock = threading.Lock()

OAX = """.subckt OAX p n o vp vn h=1.5 hn=1.5 vos=0 ilim=1
* om_drv.py's OA: 10 MHz single pole, output clamped to [V- + hn, V+ - h] (mid-supply when the supply is under the
* two), current limit, optional vmin; here the output current comes from V+ when sourcing and goes to V- when sinking
B1 0 y I=1e-3*(V(p)-V(n)+{vos})
Ry y 0 1e8
Cy y 0 15.9p
Bmid mid 0 V=(V(vp)+V(vn))/2
Blo lo 0 V=min(V(vn)+{hn}, V(mid))
Bhi hi 0 V=max(V(vp)-{h}, V(mid))
Bc y 0 I=0.01*(max(V(y)-V(hi),0)+min(V(y)-V(lo),0))
Bo o1 0 V=max(min(V(y),V(hi)),V(lo))
Bio io 0 V={ilim}*({vmin} > 0 ? 0.5*(1+tanh((V(vp)-V(vn)-{vmin})/0.1)) : 1)*tanh((V(o1)-V(o))/(5*{ilim}))
Bout o1 o I=V(io)
Bsp vp 0 I=max(V(io),0)
Bsn 0 vn I=max(-V(io),0)
.ends"""

DRVB = """.subckt DRVX vin vop von sp sn vp vn
* om_drv.py's DRV_BEH (SBOS094B 8.2): A1 inverter, A2 / A3 cross-coupled, 30K network, 10K from each Sense pin to
* ground, 50R outputs; OAX amps, 5.2 mA quiescent, a diode from each signal pin to each rail
XA1 0 n1 x vp vn OAX h={hdrv} hn={hdrvn}
R1 vin n1 30k
R2 n1 x 30k
XA2 n2p n2m a2 vp vn OAX h={hdrv} hn={hdrvn} vos=1m ilim={ilim}
R3 x n2m 30k
R4 n2m a2 30k
R5 vin n2p 30k
R6 n2p sn 30k
R7 sn 0 10k
XA3 n3p n3m a3 vp vn OAX h={hdrv} hn={hdrvn} vos=-1m ilim={ilim}
R8 vin n3m 30k
R9 n3m a3 30k
R10 x n3p 30k
R11 n3p sp 30k
R12 sp 0 10k
RO2 a2 vop 50
RO3 a3 von 50
BIQ vp vn I=5.2e-3*tanh(max(V(vp)-V(vn),0)/2)
{esd}
.ends"""


def _esd(on):
    if not on:
        return '* (no pin diodes: as om_drv.py)'
    return '\n'.join(f'DE{i}A {n} vp DESD\nDE{i}B vn {n} DESD' for i, n in enumerate(('vin', 'vop', 'von', 'sp', 'sn')))


DRVT = """.include {M}/DRV134.LIB
.subckt DRVX vin vop von sp sn vp vn
* TI pin order: -VO -Sense GND VIN V- V+ +Sense +VO
X1 von sn 0 vin vn vp sp vop DRV134
.ends"""

# contact maps: every probe source exists in every map (an open element where the contact is absent). A contact is a
# conductance 1 nS + x^3 / Rc, x = its drive snapped at 0.5 (as om_drv.py's switch) and then smoothed over tcon = 10 us
# (100 us in a retry; a real contact moves in microseconds and bounces for ~1 ms; the switch element's step stalled the
# solver at a make onto a live output)
def _ct(name, a, b, ctl, rc):
    return f'V{name} {a} {name.lower()}m 0\nB{name} {name.lower()}m {b} I=V({name.lower()}m,{b})*(1e-9+V({ctl}x)*V({ctl}x)*V({ctl}x)/{{{rc}}})'


MAPS = {
    'series': '\n'.join([_ct('NOP', 'op', 'xp', 'noc', 'rcp'), _ct('NON', 'on', 'xn', 'noc', 'rcn'),
                          _ct('NCP', 'xp', 'gr', 'ncc', 'rcp'), _ct('NCN', 'xn', 'gr', 'ncc', 'rcn')]),
    'shunt': '\n'.join(['RWP op xp 1m', 'RWN on xn 1m', 'VNOP op nopm 0', 'RNOP nopm 0 1e12', 'VNON on nonm 0',
                         'RNON nonm 0 1e12', _ct('NCP', 'xp', 'gr', 'ncc', 'rcp'), _ct('NCN', 'xn', 'gr', 'ncc', 'rcn')]),
    'none': '\n'.join(['RWP op xp 1m', 'RWN on xn 1m', 'VNOP op nopm 0', 'RNOP nopm 0 1e12', 'VNON on nonm 0',
                        'RNON nonm 0 1e12', 'VNCP xp ncpm 0', 'RNCP ncpm gr 1e12', 'VNCN xn ncnm 0',
                        'RNCN ncnm gr 1e12']),
}

DEF = dict(
    # rails (om_drv.py): ramp starts, ramp lengths, fall starts, fall lengths, a dip to vdip
    tdp=0, tdn=0, rupp=0.18, rupn=0.18, tpp=100, tpn=100, fallp=0.068, falln=0.068, dip=0, tdip=100, ddip=0.02,
    vdip=12,
    # mute control: timer delay, timer start value, forced states, contact delays
    tdel=2.8, tm0=0, hold=0, mute=0, tkill=100, ton=-1, q1s=0, q1v=13.7, trel=9.5e-3, tno=8.5e-3,
    # contacts (G6K-2F-Y: 100 mR max initial), GNDA copper shared by the two NC pins
    rcp=0.1, rcn=0.1, rgr=0.01, tcon=1e-5,
    # couplers, link (1 mR = none, as om_drv.py), cable and receiver per leg, shorts at the jack (1e12 = none)
    cp=10e-6, cn=10.2e-6, rlink=1e-3, ccab=100e-12, rl=10e3, rsp=1e12, rsn=1e12, tph=0,
    # models
    hdrv=2.5, hdrvn=2.5, ilim=0.085, vmin=0, hopa=0.6)

COLS = ('t', 'vbp', 'vbn', 'vap', 'van', 'vin', 'vop', 'von', 'op', 'on', 'xp', 'xn', 'jp', 'jn', 'ipo', 'ino',
        'incp', 'incn', 'inop', 'inon', 'ibp1', 'ibp2', 'ibn1', 'ibn2', 'isp', 'isn', 'pdie', 'en', 'ncc', 'ivp',
        'ivn', 'ipa')


def deck(model, p, tones, tstop, tstep, out, tstart=0.0, cmap='shunt', src='direct', esd=True, bav=True,
         phantom=False, analysis='tran', uic=True, opts=''):
    """tones: [(amplitude at VIN in V, f Hz, phase deg), ...]; src 'direct' (an ideal source through the post-amp's
    47R) or 'post' (om_drv.py's post-amp chain, amplitudes still given at VIN)."""
    q = dict(DEF); q.update(p)
    par = ' '.join(f'{k}={v}' for k, v in q.items() if k not in ('vmin', 'hopa'))
    drv = DRVB.replace('{esd}', _esd(esd)) if model == 'beh' else DRVT.format(M=M)
    g = 1 + 4.7 / 2.2 if src == 'post' else 1.0
    if tones:
        node, lines = '0', []
        for i, (a, f, ph) in enumerate(tones):
            nxt = 'fs' if i == len(tones) - 1 else f't{i}'
            lines.append(f'VT{i} {nxt} {node} SIN(0 {a / g:.6g} {f:.6g} 0 0 {ph:.4f})')
            node = nxt
        sig = '\n'.join(lines)
    else:
        sig = 'VT0 fs 0 0'
    if src == 'post':
        chain = """CFIN fs fin 2.2u
RFIN fin 0 100k
XPA fin fn fo vap van OAX h={hopa} hn={hopa} vos=0.5m
RF1 fo fn 4.7k
RF2 fn 0 2.2k
RBO fo fo2 47
CPOST fo2 post 100u
RPOST post 0 47k"""
    else:
        chain = 'RBO fs post 47\nRPOST post 0 47k'
    clamps = """DBP1 xp bp1 DBAV199
VBP1 bp1 vap 0
DBP2 bp2 xp DBAV199
VBP2 van bp2 0
DBN1 xn bn1 DBAV199
VBN1 bn1 vap 0
DBN2 bn2 xn DBAV199
VBN2 van bn2 0""" if bav else """VBP1 xp bp1 0
RBP1 bp1 0 1e12
VBP2 xp bp2 0
RBP2 bp2 0 1e12
VBN1 xn bn1 0
RBN1 bn1 0 1e12
VBN2 xn bn2 0
RBN2 bn2 0 1e12"""
    ph = (("VPH ph 0 DC 48" if analysis != 'tran' else "VPH ph 0 PWL(0 0 {tph+1e-6} 0 {tph+1e-3} 48)") +
          "\nRPHP ph jp 6.81k\nRPHN ph jn 6.81k") if phantom else '* (no phantom)'
    ctl = """* ---- mute control (om_drv.py), plus: tm0 = the timer's start value (with uic), mute = 1 holds the relays released,
* tkill = the drive lost at that time, ton = released until then, q1s = 1: Q1 shorted (coils on whenever the coil voltage passes must-operate,
* +V > q1v); the timer's stop at 1.2 is smooth, so a run without uic starts with the timer run out (relays energised);
* the Schmitt edge is 100x sharper than om_drv.py's (its 22M hysteresis snaps; a 5.6 ms edge at 2.8 s moved the
* contact's instant through the 9.5 ms delay line)
BOK ok 0 V=0.25*(1+tanh((V(vbp)-13.6)/0.02))*(1+tanh((-14.3-V(vbn))/0.02))
BTM 0 tm I=V(ok)*(1/{tdel})*0.5*(1-tanh((V(tm)-1.2)/0.01)) - (1-V(ok))*1000*V(tm)
CTM tm 0 1 IC={tm0}
RTM tm 0 1e9
BEN en 0 V=(1-{mute})*(1-u(time-{tkill}))*u(time-{ton})*({q1s} > 0 ? 0.5*(1+tanh((V(vbp)-{q1v})/0.05)) : max({hold}, 0.25*(1+tanh((V(tm)-1)/2e-5))*(1+tanh((V(ok)-0.5)/0.05))))
REN1 en ta1 50
T1 ta1 0 tb1 0 Z0=50 TD={tno}
RT1 tb1 0 50
REN2 en ta2 50
T2 ta2 0 tb2 0 Z0=50 TD={trel}
RT2 tb2 0 50
BNO noc 0 V=2*V(tb1)
BNC ncc 0 V=(1-V(en))*(1-2*V(tb2))"""
    if analysis == 'tran':
        ana = f"""tran {tstep} {tstop} {tstart} {tstep}{' uic' if uic else ''}
wrdata {out} v(vbp) v(vbn) v(vap) v(van) v(dvin) v(vop) v(von) v(op) v(on) v(xp) v(xn) v(jp) v(jn) i(VPOP) i(VPON) i(VNCP) i(VNCN) i(VNOP) i(VNON) i(VBP1) i(VBP2) i(VBN1) i(VBN2) i(VPSP) i(VPSN) v(pdie) v(en) v(ncc) i(VPVP) i(VPVN) i(VPA)"""
    else:   # operating point (couplers open), relays as forced by mute / hold
        ana = f"""op
print v(vap) v(van) v(dvin) v(vop) v(von) v(op) v(on) v(xp) v(xn) v(jp) v(jn) i(VPOP) i(VPON) i(VNCP) i(VNCN) i(VNOP) i(VNON) i(VBP1) i(VBP2) i(VBN1) i(VBN2) i(VPSP) i(VPSN) v(pdie) i(VPVP) i(VPVN) v(dsp) v(dsn) v(dvp) v(dvn) > {out}"""
    return f"""* om_shunt.py: model {model}, contact map {cmap}, source {src}, phantom {phantom}, BAV199 {bav}
.param {par}
.param vmin={q['vmin']} hopa={q['hopa']}
.model DESD D(IS=1e-14 N=1 RS=1)
.model DBAV199 D(IS=2e-13 N=1.3 RS=0.8 CJO=2p M=0.4 TT=3u)
{OAX}
{drv}
* ---- rails at +/-VBUS and the master's audio branch (+/-VA), 1R + 470u, 100R per rail; VPA = +VA's branch current
BVP vbp 0 V=17*max(0,min(1,(time-{{tdp}})/{{rupp}}))*max(0,min(1,1-(time-{{tpp}})/{{fallp}}))*(1-{{dip}}*((17-{{vdip}})/17)*u(time-{{tdip}})*u({{tdip}}+{{ddip}}-time))
BVN vbn 0 V=-17*max(0,min(1,(time-{{tdn}})/{{rupn}}))*max(0,min(1,1-(time-{{tpn}})/{{falln}}))*(1-{{dip}}*((17-{{vdip}})/17)*u(time-{{tdip}})*u({{tdip}}+{{ddip}}-time))
VPA vbp vbp2 0
RAP vbp2 vap 1
CAP vap 0 470u
RLAP vap 0 100
RAN vbn van 1
CAN van 0 470u
RLAN van 0 100
* ---- programme
{sig}
{chain}
* ---- DRV135 with a 0 V probe on every pin but GND
XD dvin dvop dvon dsp dsn dvp dvn DRVX
VPIN post dvin 0
VPOP dvop vop 0
VPON dvon von 0
VPSP op dsp 0
VPSN on dsn 0
VPVP vap dvp 0
VPVN van dvn 0
RXP vop vopr 22
CVP vopr op {{cp}}
RXN von vonr 22
CVN vonr on {{cn}}
* ---- contact map {cmap}
{MAPS[cmap]}
RGR gr 0 {{rgr}}
BNOD nocd 0 V=u(V(noc)-0.5)
RNOF nocd nocf 1k
CNOF nocf 0 {{tcon*1e-3}}
BNOX nocx 0 V=max(0,min(1,V(nocf)))
BNCD nccd 0 V=u(V(ncc)-0.5)
RNCF nccd nccf 1k
CNCF nccf 0 {{tcon*1e-3}}
BNCX nccx 0 V=max(0,min(1,V(nccf)))
* ---- BAV199 at the link's board end (CS4b), link, jack: cable + receiver, phantom, shorts
{clamps}
RLKP xp jp {{rlink}}
RLKN xn jn {{rlink}}
CCP jp 0 {{ccab}}
RRP jp 0 {{rl}}
CCN jn 0 {{ccab}}
RRN jn 0 {{rl}}
RSP jp 0 {{rsp}}
RSN jn 0 {{rsn}}
{ph}
{ctl}
* ---- the die's dissipation: the power into the DRV's pins
BPD pdie 0 V=V(dvp)*I(VPVP)+V(dvn)*I(VPVN)+V(dvin)*I(VPIN)+V(dsp)*I(VPSP)+V(dsn)*I(VPSN)-V(dvop)*I(VPOP)-V(dvon)*I(VPON)
.options reltol=1e-4 abstol=1e-10 method=gear {opts}
.control
set noaskquit
set wr_singlescale
{ana}
quit
.endc
.end
"""


# a run that stalls (a contact making onto a dead rail's driver, or onto a phantom-held line) is re-run with gmin 1e-10,
# trapezoidal integration, then the contact's edge at 100 us; every retry is listed at the end of the output
RETRIES = (('', {}), ('gmin=1e-10', {}), ('method=trap', {}), ('', {'tcon': 1e-4}), ('gmin=1e-10', {'tcon': 1e-4}))
RETRIED = []


def run(model, p, tones=(), tstop=0.1, tstep=10e-6, tag='x', tstart=0.0, **kw):
    with _lock:
        n = next(_ctr)
    base = os.path.join(RAW, f'om_shunt_{tag}_{os.getpid()}_{n}')
    out, cir = base + '.txt', base + '.cir'
    msg = ''
    for opt, extra in RETRIES:
        if os.path.exists(out): os.unlink(out)
        open(cir, 'w').write(deck(model, dict(p, **extra), list(tones), tstop, tstep, out, tstart, opts=opt, **kw))
        r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=7200)
        if not os.path.exists(out):
            msg = f'{tag}: no output\n' + (r.stdout + r.stderr)[-2000:]; continue
        if kw.get('analysis', 'tran') != 'tran':
            return _parse_op(open(out).read())
        d = np.loadtxt(out)
        if d.ndim == 2 and d[-1, 0] >= tstop * 0.999:
            if opt or extra:
                with _lock: RETRIED.append(f'{os.path.basename(cir)} ({tag}, {model}): {opt} {extra}'.replace('  ', ' '))
            os.unlink(out)                               # the deck stays; the data are re-made by re-running
            return {k: d[:, i] for i, k in enumerate(COLS)}
        msg = f'{tag}: stopped at {d[-1, 0] if d.ndim == 2 else "?"} s\n' + (r.stdout + r.stderr)[-800:]
    raise RuntimeError(msg)


def _parse_op(txt):
    res = {}
    for line in txt.splitlines():
        if '=' in line:
            k, v = line.split('=', 1)
            try: res[k.strip().lower()] = float(v.split()[0])
            except ValueError: pass
    return res


def pmap(fn, items):
    """Run fn over items JOBS at a time (each run is its own ngspice process); results in order."""
    with ThreadPoolExecutor(JOBS) as ex:
        return list(ex.map(fn, items))


# ---------------------------------------------------------------------------------------------------- helpers
def win(d, a, b):
    m = (d['t'] >= a) & (d['t'] <= b)
    return {k: v[m] for k, v in d.items()}


def avg(w, x):
    t = w['t']; return float(np.trapezoid(x, t) / (t[-1] - t[0]))


def rms(w, x):
    return float(np.sqrt(avg(w, x * x)))


def pk(x):
    return float(np.max(np.abs(x))) if len(x) else float('nan')


def vpk(dbu):
    return 0.7746 * 10 ** (dbu / 20) * np.sqrt(2)


def vrms(dbu):
    return 0.7746 * 10 ** (dbu / 20)


def db(x):
    return 20 * np.log10(max(x, 1e-30))


def mv(x):
    return f'{x * 1e3:9.3f}' if abs(x) < 0.9995 else f'{x * 1e3:9.0f}'


def hdr(s):
    print('\n' + s, flush=True)


MODELS = ['beh', 'ti'] if HAVE_TI else ['beh']
TA = 40.0                    # ambient, C
THJA = 150.0                 # SBOS094B, SO-8, C/W
P_IDLE = 5.2e-3 * 34         # SBOS094B IQ typ. at +/-17 V: the un-muted driver into 10K loads (W)


# ---------------------------------------------------------------------------------------------------- multitones
TO3 = [30, 40, 50, 60, 80, 100, 130, 160, 200, 250, 320, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000,
       5000, 6300, 8000, 10000, 12500, 16000]           # 1/3-octave centres 31.5 Hz-16 kHz on a 10 Hz grid: 0.1 s period
KINDS = {'pink': 'pink: one tone per 1/3 octave, equal amplitudes (equal power per octave), 31.5 Hz-16 kHz',
         'bass': 'pink + 6 dB below 160 Hz (kick and bass ahead, as goa trance)',
         'flat': 'flat ("white": amplitude ~ sqrt(f), power ~ bandwidth), an upper bound for the HF content'}


def multitone(kind, dbu, cf_target=4.0):
    f = np.array(TO3, float)
    a = np.ones_like(f)
    if kind == 'bass': a[f < 160] *= 2.0
    if kind == 'flat': a = np.sqrt(f / 1000.0)
    t = np.arange(65536) / 65536 * 0.1
    best = None
    for seed in range(400):
        ph = np.random.default_rng(seed).uniform(0, 360, len(f))
        x = (a[:, None] * np.sin(2 * np.pi * f[:, None] * t[None, :] + np.radians(ph)[:, None])).sum(0)
        cf = np.max(np.abs(x)) / np.sqrt(np.mean(x * x))
        if best is None or abs(cf - cf_target) < abs(best[0] - cf_target): best = (cf, seed, ph)
        if abs(cf - cf_target) < 0.02: break
    cf, seed, ph = best
    k = vrms(dbu) / np.sqrt(np.sum(a * a) / 2)
    return [(float(ai * k), float(fi), float(p)) for ai, fi, p in zip(a, f, ph)], float(cf), seed


# ---------------------------------------------------------------------------------------------------- (a) programme while muted
RES = {}                    # results shared by the sections: (model, case) -> dict


def muted_run(model, tones, per, nper, tag, p=None, settle=0.015, **kw):
    """The shunt (or another map) held released, both rails up from t = 0, programme at VIN from t = 0."""
    q = dict(mute=1, tdp=-1, tdn=-1)
    if p: q.update(p)
    tstop = settle + nper * per
    step = kw.pop('tstep', min(per / 200, 1e-4))
    d = run(model, q, tones, tstop=tstop, tstep=step, tag=tag, uic=False, **kw)
    return win(d, tstop - nper * per, tstop)


def measure(w, vin_rms):
    r = dict(ipk=max(pk(w['ipo']), pk(w['ino'])), irms=rms(w, w['ipo']), pdie=avg(w, w['pdie']),
             p22=22 * avg(w, w['ipo'] ** 2), inc=rms(w, w['incp']), inet=rms(w, w['incp'] + w['incn']),
             dif=rms(w, w['jp'] - w['jn']), difpk=pk(w['jp'] - w['jn']), cm=rms(w, (w['jp'] + w['jn']) / 2),
             leg=rms(w, w['jp']), ipa=avg(w, w['ipa']), ivp=avg(w, w['ivp']))
    r['depth'] = db(r['dif'] / (2 * vin_rms)) if vin_rms > 0 else float('nan')
    r['depth_leg'] = db(r['leg'] / vin_rms) if vin_rms > 0 else float('nan')
    return r


FS = (50, 100, 200, 500, 1000, 2000, 5000)
LV = (-10, 0, 4, 10, 20)


def prog():
    hdr('=== (a) Programme while muted, option 1 (shunt held closed, both rails at +/-17 V): a sine at VIN (= POST) ===\n'
        'contacts 0.1 ohm each (G6K-2F-Y initial maximum) + 0.01 ohm of GNDA copper shared by the two NC pins; the\n'
        'residual is at the jack (10K + 100 pF per leg); mute depth = the residual (diff, rms) against the un-muted diff\n'
        'output (+6 dB on VIN). I pin = a DRV135 VO pin (22R) current; P die = the power into the DRV\'s pins (both legs);\n'
        'P 22R = one 22R; +VA = the master audio branch\'s extra average current for this one driver.')
    for model in MODELS:
        w0 = muted_run(model, [], 1e-3, 5, 'idle')
        p0 = avg(w0, w0['pdie']); RES[(model, 'idle')] = dict(pdie=p0)
        print(f'\n[{model}] idle, muted, no programme: P die {p0:.3f} W ({model}), +VA {avg(w0, w0["ivp"]) * 1e3:.1f} mA into the DRV')
        print(f'{"VIN dBu":>7s} {"f Hz":>5s} {"I pin pk mA":>11s} {"rms mA":>7s} {"P die W":>8s} {"P 22R mW":>9s} '
              f'{"diff mV rms":>11s} {"pk":>8s} {"CM mV rms":>9s} {"depth dB":>8s} {"leg dB":>7s} {"+VA mA":>7s}')
        jobs = [(lv, f) for lv in LV for f in FS]

        def one(j):
            lv, f = j
            per = 1 / f
            nper = 4 if f >= 100 else 2
            return muted_run(model, [(vpk(lv), f, 0)], per, nper, f'prog_{model}', settle=max(0.015, 2 * per))
        ws = pmap(one, jobs)
        for (lv, f), w in zip(jobs, ws):
            r = measure(w, vrms(lv)); RES[(model, f'sine {lv:+d} dBu {f} Hz')] = dict(r, w=(w['t'], w['pdie']))
            print(f'{lv:+7d} {f:5d} {r["ipk"]*1e3:11.1f} {r["irms"]*1e3:7.1f} {r["pdie"]:8.3f} {r["p22"]*1e3:9.1f} '
                  f'{r["dif"]*1e3:11.3f} {r["difpk"]*1e3:8.2f} {r["cm"]*1e3:9.3f} {r["depth"]:8.1f} {r["depth_leg"]:7.1f} {(r["ivp"]-avg(w0, w0["ivp"]))*1e3:7.1f}')


def multi():
    hdr('=== (a) Programme while muted: multitones (crest factor ~4), shunt held closed, rails +/-17 V ===\n' +
        '\n'.join(f'  {k}: {v}' for k, v in KINDS.items()) +
        '\n  phases random, the seed chosen for the crest factor; levels are rms at VIN (= POST); 0 dBu = the mix nominal')
    cases = [('pink', -10), ('pink', 0), ('pink', 4), ('pink', 10), ('bass', 0), ('bass', 4), ('flat', 0), ('flat', 4)]
    for model in MODELS:
        print(f'\n[{model}]')
        print(f'{"signal":14s} {"CF":>5s} {"I pin pk mA":>11s} {"rms mA":>7s} {"P die W":>8s} {"P 22R mW":>9s} '
              f'{"diff mV rms":>11s} {"CM mV rms":>9s} {"depth dB":>8s} {"net GNDA mA rms":>15s} {"+VA mA":>7s}')

        def one(c):
            kind, lv = c
            tones, cf, seed = multitone(kind, lv)
            return muted_run(model, tones, 0.1, 1, f'multi_{model}', settle=0.02, tstep=2e-6), cf
        out = pmap(one, cases)
        p0 = RES.get((model, 'idle'), dict(pdie=P_IDLE))['pdie']
        for (kind, lv), (w, cf) in zip(cases, out):
            r = measure(w, vrms(lv)); RES[(model, f'{kind} {lv:+d} dBu')] = dict(r, w=(w['t'], w['pdie']), cf=cf)
            print(f'{kind + f" {lv:+d} dBu":14s} {cf:5.2f} {r["ipk"]*1e3:11.1f} {r["irms"]*1e3:7.1f} {r["pdie"]:8.3f} '
                  f'{r["p22"]*1e3:9.1f} {r["dif"]*1e3:11.3f} {r["cm"]*1e3:9.3f} {r["depth"]:8.1f} {r["inet"]*1e3:15.3f} {r["ivp"]*1e3 - 5.2:7.1f}')


# ---------------------------------------------------------------------------------------------------- junction temperature
# onsemi NCV7356/D Rev. 14 (Feb 2026), Table 1, SOIC-8 Foster network: (tau s, R C/W)
FOSTER = {'NCV7356 SOIC-8, 53 mm2 Cu (theta_JA 187)':
          ([1e-6, 1e-5, 1e-4, 1.99e-4, 1e-3, 1.64e-2, 0.56, 4.5, 76.1, 30.0],
           [0.13, 0.282, 0.891, 0.17, 1.88, 7.15, 19.8, 30.1, 14.1, 109.0]),
          'NCV7356 SOIC-8, 719 mm2 Cu (theta_JA 128)':
          ([1e-6, 1e-5, 1e-4, 1.99e-4, 1e-3, 1.64e-2, 0.56, 4.5, 76.1, 30.0],
           [0.13, 0.282, 0.891, 0.18, 1.88, 7.24, 16.27, 54.7, 23.3, 21.3])}


def zth(t, net, scale=1.0):
    tau, r = FOSTER[net]
    return scale * sum(ri * (1 - np.exp(-t / ti)) for ti, ri in zip(tau, r))


def ripple(tw, pw, net):
    """Peak junction ripple above the mean from a periodic P(t) (one period given), every Foster stage, by FFT."""
    n = 8192
    t = np.linspace(tw[0], tw[-1], n, endpoint=False)
    p = np.interp(t, tw, pw); p = p - p.mean()
    P = np.fft.rfft(p)
    fr = np.fft.rfftfreq(n, t[1] - t[0])
    tau, r = FOSTER[net]
    H = sum(ri / (1 + 2j * np.pi * fr * ti) for ti, ri in zip(tau, r))
    return float(np.max(np.fft.irfft(P * H, n)))


def t_to(pw, t0, tlim, net, scale):
    """Time for the junction to go from t0 to tlim with pw applied (the Foster net scaled to theta_JA 150)."""
    if t0 + zth(1e5, net, scale) * pw < tlim: return float('inf')
    lo, hi = 1e-6, 1e5
    for _ in range(80):
        mid = np.sqrt(lo * hi)
        if t0 + zth(mid, net, scale) * pw < tlim: lo = mid
        else: hi = mid
    return hi


def thermal():
    hdr('=== (a) Junction temperature, ambient 40 C ===\n'
        'steady state: theta_JA 150 C/W (SBOS094B, SO-8). A 2.8 s pulse: the SOIC-8 Foster networks published for onsemi\n'
        'NCV7356 (NCV7356/D Rev. 14, Table 1): another die in another SOIC-8, so an ESTIMATE for the DRV135.')
    print(f'{"Zth(t) C/W":44s}' + ''.join(f'{t:>9g}s' for t in (0.01, 0.1, 1, 2.8, 10, 100, 1e4)))
    for net in FOSTER:
        print(f'{net:44s}' + ''.join(f'{zth(t, net):10.1f}' for t in (0.01, 0.1, 1, 2.8, 10, 100, 1e4)))
    nets = list(FOSTER)
    z28 = [zth(2.8, n) for n in nets]
    zs = [zth(2.8, n, THJA / sum(FOSTER[n][1])) for n in nets]
    print(f'used: Zth(2.8 s) = {min(z28):.1f}-{max(z28):.1f} C/W (both boards; {max(z28):.1f} below). Each network scaled to '
          f'theta_JA 150 C/W gives {min(zs):.1f} / {max(zs):.1f} C/W:\nthe pulse rise below is +/-20 % uncertain on that '
          f'alone. The DRV135 die is likely smaller than the NCV7356\'s, which raises the short-time part\n(< 0.1 s, '
          f'~10-15 C/W of the total) more than the 2.8 s value.')
    print('Tj columns: power-up = 2.8 s from 40 C; re-arm = 2.8 s from the idle steady state (40 + 150 x 0.18 W = '
          f'{TA + THJA * P_IDLE:.0f} C); failed coil = steady state; each + the peak ripple of the fast stages (FFT of P(t)).\n'
          '"t to 150 C" = from the idle steady state, the Foster nets scaled to theta_JA 150 (both boards; the shorter).')
    print(f'{"case":24s} {"model":5s} {"P die W":>8s} {"Tj power-up":>11s} {"Tj re-arm":>10s} {"Tj failed coil":>14s} '
          f'{"t to 150 C":>11s}')
    keys = [k for k in RES if k[1] != 'idle']
    sel = [k for k in keys if not k[1].startswith('sine') or k[1].endswith(' 50 Hz') or k[1].endswith(' 1000 Hz')
           or k[1].endswith(' 5000 Hz')]
    for model, case in sorted(sel, key=lambda k: (k[1].startswith('sine'), k[1], k[0])):
        r = RES[(model, case)]; P = r['pdie']; tw, pw = r['w']
        rp = max(ripple(tw, pw, n) for n in nets)
        tu = TA + max(z28) * P + rp
        tr = TA + THJA * P_IDLE + max(z28) * (P - P_IDLE) + rp
        ts = TA + THJA * P + rp
        tt = min(t_to(P - P_IDLE, TA + THJA * P_IDLE, 150, n, THJA / sum(FOSTER[n][1])) for n in nets)
        tts = ('never' if tt == float('inf') else f'{tt:9.1f} s')
        print(f'{case:24s} {model:5s} {P:8.3f} {tu:9.0f} C {tr:8.0f} C {ts:12.0f} C {tts:>11s}')
    pmax = (150 - TA) / THJA
    print(f'Steady-state limit for Tj <= 150 C at 40 C: P die <= {pmax:.2f} W (theta_JA 150); the abs-max Tj is 150 C and '
          f'SBOS094B shows no thermal shutdown.')


# ---------------------------------------------------------------------------------------------------- (c) mute depth, GNDA
def depth():
    hdr('=== (c) Mute depth with programme against the contact resistance, and the shunt current in GNDA ===\n'
        'shunt held closed; Rc = each NC contact (G6K-2F-Y: 100 mohm max initial; typical not published), + 10 mohm\n'
        'of GNDA shared by the two NC pins. "unbal" = the hot leg alone against ground (a TS / unbalanced receiver).\n'
        'Series map (as built) for reference: the line on the NC, the driver behind the open NO (1 Gohm here).')
    rcs = (0.03, 0.05, 0.1, 0.3, 1.0, 3.0, 10.0)
    sigs = [('1 kHz 0 dBu', [(vpk(0), 1000, 0)], 1e-3, 4, 0), ('50 Hz +10 dBu', [(vpk(10), 50, 0)], 0.02, 2, 10),
            ('pink 0 dBu', multitone('pink', 0)[0], 0.1, 1, 0)]
    for model in MODELS:
        print(f'\n[{model}]')
        print(f'{"signal":14s} {"map":6s} {"Rc ohm":>7s} {"diff mV rms":>11s} {"depth dB":>8s} {"unbal dB":>8s} '
              f'{"NC mA rms":>9s} {"net GNDA mA rms":>15s} {"I pin pk mA":>11s}')
        jobs = [(s, 'shunt', rc) for s in sigs for rc in rcs] + [(s, 'series', 0.1) for s in sigs]

        def one(j):
            (name, tones, per, nper, lv), cmap, rc = j
            st = 2e-6 if name.startswith('pink') else None
            kw = dict(tstep=st) if st else {}
            return muted_run(model, tones, per, nper, f'depth_{model}', p=dict(rcp=rc, rcn=rc), cmap=cmap,
                             settle=0.02 if per >= 0.02 else 0.015, **kw)
        ws = pmap(one, jobs)
        for ((name, tones, per, nper, lv), cmap, rc), w in zip(jobs, ws):
            r = measure(w, vrms(lv))
            print(f'{name:14s} {cmap:6s} {rc:7.2f} {r["dif"]*1e3:11.4f} {r["depth"]:8.1f} {r["depth_leg"]:8.1f} '
                  f'{r["inc"]*1e3:9.2f} {r["inet"]*1e3:15.3f} {r["ipk"]*1e3:11.1f}')
    print('\nGNDA (ESTIMATE, layout not drawn yet): each relay\'s two NC pins (2 and 7, across the body, ~8 mm apart)\n'
          'carry equal and opposite leg currents; only their mismatch (the "net" column: the 2 % coupler pair, the 22R pair,\n'
          'the DRV135\'s own CM) leaves the relay: 0.09-0.31 mA rms per relay here, x5 relays = 0.5-1.6 mA. A 1 oz GNDA\n'
          'plane is 0.49 mohm/sq; a current spreading between two vias 1-10 mm apart sees ~(0.49 / 2 pi) ln(r2 / r1) =\n'
          '0.2-0.4 mohm, so the net current makes ~0.1-0.6 uV. The leg current itself (17-80 mA rms, programme 0 to +20\n'
          'dBu) flows from pin 2 to pin 7 as a dipole: ~0.49 mohm x I x 8 mm / (2 pi d) = 0.5-2.5 uV at d = 20 mm,\n'
          '0.2-1.0 uV at 50 mm. The aux 5 / 6 DRV135s (U14 / U16, un-muted, same GNDA) amplify an offset between their\n'
          'GND pin and their source\'s ground by ~2 (differential): ~1-5 uV, -118 to -104 dBu, for the 2.8 s, against\n'
          'their -98 dBu noise floor in 20 kHz -- if each NC pin has its own via to the plane at the pad and no aux ground\n'
          'shares a trace with it. Through the rails instead: +VA / -VA each carry the full-wave |I| of the five drivers\n'
          '(2f and up), e.g. ~0.2 A at 2 kHz with +10 dBu at 1 kHz, ~20-30 mV across the 470u / 1R branch, which the aux\n'
          'outputs see only through their supply rejection (not simulated).')


# ---------------------------------------------------------------------------------------------------- (b) make with programme
EVENTS = [('mains-off, +V falls first', dict(tpp=0.3, tpn=0.33)),
          ('mains-off, -V falls first', dict(tpn=0.3, tpp=0.33)),
          ('20 ms dip to +/-12 V', dict(dip=1, tdip=0.3)),
          ('-V crowbar (1 ms), +V stays', dict(tpn=0.3, falln=1e-3)),
          ('+V crowbar (1 ms), -V stays', dict(tpp=0.3, fallp=1e-3)),
          ('drive lost at full rails (Q1 / coil / RAIL_OK)', dict(tkill=0.3))]


def prog_set():
    return [('1 kHz 0 dBu', [(vpk(0), 1000, 0)], 5e-6, 'post'), ('1 kHz +10 dBu', [(vpk(10), 1000, 0)], 5e-6, 'post'),
            ('1 kHz +20 dBu', [(vpk(20), 1000, 0)], 5e-6, 'post'), ('50 Hz +10 dBu', [(vpk(10), 50, 0)], 2e-5, 'post'),
            ('pink 0 dBu', multitone('pink', 0)[0], 2e-6, 'direct')]


def make():
    hdr('=== (b) The contact closing onto a live output: every mute while the driver still runs ===\n'
        'Relays energised and programme running from t = 0 (rails up, timer run out); the event at 0.300 s. Shunt: the NC\n'
        'makes onto the line = the Sense node; "V line" = the line just before (across the open NC), "I make" = the NC\n'
        'current from 20 us to 20 ms after the make (the driver\'s output, current-limited, and the couplers), "I rms" over\n'
        'those 20 ms. Series (as built): the NO breaks first ("I NO" = its current just before, "V NO" = across it in the\n'
        '1 ms after), then the NC makes onto the floating line. The cable\'s own charge at the make is not resolved here:\n'
        '1/2 C V^2 = 10 nJ for 100 pF at 14 V, 1 uJ for 10 nF (~100 m of cable).\n'
        'Sines through the post-amp chain (om_drv.py), the multitone straight into VIN (its t = 0 value would sit on the\n'
        'post-amp\'s input coupler).')
    for model in MODELS:
        print(f'\n[{model}]')
        print(f'{"event":47s} {"programme":13s} {"map":6s} {"t make ms":>9s} {"V line V":>8s} {"I make mA":>9s} '
              f'{"I rms mA":>8s} {"I NO mA":>8s} {"V NO V":>7s}')
        jobs = [(e, s, cm) for e in EVENTS for s in prog_set() for cm in ('shunt', 'series')]

        def one(j):
            (en, ep), (sn, tones, st, src), cm = j
            p = dict(tdp=-1, tdn=-1); p.update(ep)
            return run(model, p, tones, tstop=0.36, tstep=st, tag=f'make_{model}', cmap=cm, src=src, uic=False,
                       tstart=0.25)
        ds = pmap(one, jobs)
        for ((en, ep), (sn, tones, st, src), cm), d in zip(jobs, ds):
            t = d['t']
            idx = np.where((t > 0.3) & (d['ncc'] > 0.5))[0]
            if not len(idx):
                print(f'{en:47s} {sn:13s} {cm:6s}   (no mute within 60 ms)'); continue
            tm = t[idx[0]]
            # the line before the NC makes (series: after its NO opened, 1 ms before the NC makes)
            b, a = win(d, tm - (2e-3 if cm == 'shunt' else 0.5e-3), tm - 1e-6), win(d, tm + 20e-6, tm + 20e-3)
            vl = max(pk(b['xp']), pk(b['xn']))
            im = max(pk(a['incp']), pk(a['incn']))
            ir = rms(a, a['incp'])
            extra = ''
            if cm == 'series':
                ie = np.where((t > 0.3) & (d['en'] < 0.5))[0]
                tb = t[ie[0]] + DEF['tno']
                bb, ab = win(d, tb - 2e-3, tb - 1e-5), win(d, tb + 1e-5, tb + 1e-3)
                extra = f' {max(pk(bb["inop"]), pk(bb["inon"]))*1e3:8.2f} {max(pk(ab["op"] - ab["xp"]), pk(ab["on"] - ab["xn"])):7.2f}'
            print(f'{en:47s} {sn:13s} {cm:6s} {(tm - 0.3) * 1e3:9.1f} {vl:8.2f} {im * 1e3:9.1f} {ir * 1e3:8.1f}{extra}')
    print('\nAgainst the G6K-2F-Y (Omron datasheet): rated load 1 A at 30 VDC / 0.3 A at 125 VAC, max switching 1 A, 60 VDC;\n'
          'carry 2 A. Minimum arc (R. Holm, Electric Contacts, 1967, the table quoted in US 7,486,488 B2): Au 0.38 A / 15 V\n'
          '(confirmed), Ag ~0.4 A / ~12 V (the usual citation; the table row was not legible); an arc needs both (TE,\n'
          '"Relay Contact Life", 2020). The driver\'s short-circuit current bounds every make and break of option 1 here:\n'
          '85 mA typ at 25 C, ~110 mA at -50 C (SBOS094B fig. 16), against 0.38-0.4 A.')


# ---------------------------------------------------------------------------------------------------- (b) break at un-mute
def unmute():
    hdr('=== (b) The contact opening at un-mute with programme present, after a 20 ms dip to +/-12 V at 0.300 s ===\n'
        'The relays release in the dip and re-arm after the timer (0.25 s here instead of 2.8 s: the muted driver settles\n'
        'within ~5 ms, tau = 72R x 10u; one 2.8 s run below checks it). Reference = the same run with no relay (the dip\n'
        'does not disturb the driver); "step" = run - reference after the line is connected again (shunt: the NC opens;\n'
        'series: the NO closes), peak over 300 ms; "LF" = the same through a 5 ms moving average (the thump, not the\n'
        'hard gate of the programme itself, which any relay makes); "50 Hz +10 dBu 45" = that sine started at 45 deg, so\n'
        'the contact moves at another phase; "coupler" = the mean of the two 10u\'s voltages (CM) and their difference\n'
        '(diff) over the 2 ms before.')
    sigs = [('none', [], 2e-5, 'post'), ('1 kHz 0 dBu', [(vpk(0), 1000, 0)], 1e-5, 'post'),
            ('1 kHz +10 dBu', [(vpk(10), 1000, 0)], 1e-5, 'post'), ('100 Hz +4 dBu', [(vpk(4), 100, 0)], 2e-5, 'post')] + \
           [(f'50 Hz +10 dBu {ph:d}', [(vpk(10), 50, ph)], 2e-5, 'post') for ph in (0, 45, 90, 135)] + \
           [('pink 0 dBu', multitone('pink', 0)[0], 3e-6, 'direct'), ('bass +4 dBu', multitone('bass', 4)[0], 3e-6, 'direct')]
    for model in MODELS:
        print(f'\n[{model}]')
        print(f'{"programme":20s} {"map":6s} {"t on s":>7s} {"step diff mV":>12s} {"CM mV":>8s} {"LF diff mV":>10s} '
              f'{"LF CM mV":>8s} {"coupler CM mV":>13s} {"coupler diff mV":>15s}')
        jobs = [(s, cm, 0.25) for s in sigs for cm in ('none', 'shunt', 'series')]
        if model == 'beh': jobs += [(sigs[4], cm, 2.8) for cm in ('none', 'shunt', 'series')]

        def one(j):
            (sn, tones, st, src), cm, td = j
            return run(model, dict(tdp=-1, tdn=-1, dip=1, tdip=0.3, tdel=td), tones, tstop=0.32 + td + 0.33,
                       tstep=st, tag=f'unmute_{model}', cmap=cm, src=src, uic=False, tstart=0.32 + td - 0.05)
        ds = pmap(one, jobs)
        refs = {(j[0][0], j[2]): d for j, d in zip(jobs, ds) if j[1] == 'none'}
        for ((sn, tones, st, src), cm, td), d in zip(jobs, ds):
            if cm == 'none': continue
            ref = refs[(sn, td)]
            t = d['t']
            ie = np.where(d['en'] > 0.5)[0]
            ton = t[ie[0]] + (DEF['tno'] if cm == 'series' else 0)
            m = (t > ton + 1e-4) & (t < ton + 0.3)
            dd = {k: d[k][m] - np.interp(t[m], ref['t'], ref[k]) for k in ('jp', 'jn')}
            dif, cmv = dd['jp'] - dd['jn'], (dd['jp'] + dd['jn']) / 2
            tt = t[m]
            k = max(1, int(round(5e-3 / np.median(np.diff(tt)))))
            ma = lambda x: np.convolve(np.interp(np.linspace(tt[0], tt[-1], len(tt)), tt, x), np.ones(k) / k, 'valid')
            a = win(d, t[ie[0]] - 2e-3, t[ie[0]] - 1e-6)
            ccm = np.mean((a['vop'] - a['op']) + (a['von'] - a['on'])) / 2
            cdf = (a['vop'] - a['op']) - (a['von'] - a['on'])
            lab = sn + (' (2.8 s)' if td == 2.8 else '')
            print(f'{lab:20s} {cm:6s} {ton:7.3f} {pk(dif)*1e3:12.3f} {pk(cmv)*1e3:8.3f} {pk(ma(dif))*1e3:10.3f} '
                  f'{pk(ma(cmv))*1e3:8.3f} {ccm*1e3:13.2f} {cdf[-1]*1e3:15.1f}')


# ---------------------------------------------------------------------------------------------------- (d) phantom
STATES = [('off', dict(tdp=100, tdn=100, mute=1)), ('muted', dict(tdp=-1, tdn=-1, mute=1)),
          ('playing', dict(tdp=-1, tdn=-1, hold=1))]


def phantom():
    hdr('=== (d) External phantom: 48 V through 6K81 per leg at the jack (a TRS-to-XLR lead into a powered mic input) ===\n'
        'DC operating point (couplers open), BAV199 at the link to +/-VA (CS4b). "NC" = the NC contact\'s current per\n'
        'leg; "BAV" = the BAV199 into +VA per leg; "Sense pin" = into the DRV135\'s Sense pin; "Sense - V+" = that pin\n'
        'above its V+ pin; "coupler" = the DC across the hot 10u (25 V part); P die in W; "off" on the behavioural model\n'
        'only (TI\'s macromodel keeps its quiescent source running with no supply).')
    print(f'{"model":5s} {"state":8s} {"map":6s} {"line V":>7s} {"NC mA":>7s} {"BAV mA":>7s} {"Sense pin mA":>12s} '
          f'{"Sense - V+":>10s} {"coupler V":>9s} {"P die W":>8s} {"PSU +VA mA":>10s}')
    # TI's macromodel is not valid with its rails at 0 V (its 4.2 mA quiescent source and 2.8 V clamp sources keep
    # running: the operating point has the model delivering power); "off" is the behavioural model only
    jobs = [(m, s, cm) for m in MODELS for s in STATES for cm in ('series', 'shunt') if not (m == 'ti' and s[0] == 'off')]

    def one(j):
        m, (sn, sp), cm = j
        return run(m, sp, [], tag=f'ph_{m}', cmap=cm, phantom=True, analysis='op', uic=False)
    rs = pmap(one, jobs)
    for (m, (sn, sp), cm), r in zip(jobs, rs):
        g = lambda k: r.get(k, float('nan'))
        print(f'{m:5s} {sn:8s} {cm:6s} {g("v(jp)"):7.2f} {g("i(vncp)")*1e3:7.2f} {g("i(vbp1)")*1e3:7.2f} '
              f'{g("i(vpsp)")*1e3:12.3f} {g("v(dsp)") - g("v(dvp)"):10.3f} {g("v(op)") - g("v(vop)"):9.2f} '
              f'{g("v(pdie)"):8.3f} {g("i(vpvp)")*1e3:10.2f}')
    hdr('Phantom, transients (both legs, from 0.300 s): playing with 1 kHz 0 dBu at VIN; the level at the jack\n'
        '(fundamental, diff) against the same run without phantom; then the relay released at 0.300 s (drive lost)\n'
        'with phantom already on, and the relay energised at 0.300 s (the end of the 2.8 s) with phantom on')
    print(f'{"model":5s} {"case":44s} {"map":6s} {"jack diff dB":>12s} {"NC/NO mA pk":>11s} {"pin mA pk":>9s} '
          f'{"Sense-V+ pk":>11s} {"coupler V":>9s}')
    tr = [('playing, phantom switched on at 0.3 s', dict(tdp=-1, tdn=-1, hold=1, tph=0.3), 'on'),
          ('playing, no phantom', dict(tdp=-1, tdn=-1, hold=1), 'off'),
          ('phantom on, relay released at 0.3 s (drive lost)', dict(tdp=-1, tdn=-1, tkill=0.3, tph=0.05), 'on'),
          ('phantom on, relay energised at 0.3 s', dict(tdp=-1, tdn=-1, ton=0.3, tph=0.0), 'on')]
    jobs = [(m, c, cm) for m in MODELS for c in tr for cm in ('series', 'shunt')]

    def one2(j):
        m, (cn, cp_, ph), cm = j
        p = dict(cp_)
        tones = [(vpk(0), 1000, 0)]
        return run(m, p, tones, tstop=0.5, tstep=5e-6, tag=f'pht_{m}', cmap=cm, phantom=(ph == 'on'), uic=False,
                   tstart=0.0)
    ds = pmap(one2, jobs)
    for (m, (cn, cp_, ph), cm), d in zip(jobs, ds):
        w = win(d, 0.45, 0.5)
        x = w['jp'] - w['jn']
        # 1 kHz fundamental by projection
        c, s_ = avg(w, x * np.cos(2 * np.pi * 1000 * w['t'])), avg(w, x * np.sin(2 * np.pi * 1000 * w['t']))
        amp = 2 * np.hypot(c, s_) / np.sqrt(2)
        a = win(d, 0.299, 0.5)
        ic = max(pk(a['incp']), pk(a['incn']), pk(a['inop']), pk(a['inon']))
        print(f'{m:5s} {cn:44s} {cm:6s} {db(amp / (2 * vrms(0))):12.1f} {ic*1e3:11.1f} {max(pk(a["ipo"]), pk(a["ino"]))*1e3:9.1f} '
              f'{np.max(a["op"] - a["vap"]):11.2f} {np.mean(w["op"] - w["vop"]):9.2f}')


# ---------------------------------------------------------------------------------------------------- (d)(e) shorts, TS
def short():
    hdr('=== (d) Shorted cable and (e) a TS plug: a leg grounded at the jack (link 0.1 ohm per conductor + 20 mohm in the\n'
        'plug / short), each state, series against shunt; programme 1 kHz +4 dBu and pink 0 dBu at VIN. "short mA" = the\n'
        'current into the short at the jack (the cold leg: rms); "hot - sleeve" = what an unbalanced receiver on the TS\n'
        'lead sees, dB against the un-muted single-ended level (+6 dB on VIN); "off": rails down, nothing to drive (both\n'
        'maps already short the line through the NC)')
    print(f'{"model":5s} {"short":10s} {"state":8s} {"map":6s} {"signal":11s} {"P die W":>8s} {"I pin pk mA":>11s} '
          f'{"short mA":>8s} {"NC mA rms":>9s} {"hot-sleeve dB":>13s}')
    sh = [('cold leg', dict(rsn=0.02)), ('both legs', dict(rsn=0.02, rsp=0.02))]
    st = [('muted', dict(mute=1)), ('playing', dict(hold=1))]
    sg = [('1k +4 dBu', [(vpk(4), 1000, 0)], 1e-3, 4, 4, None), ('pink 0 dBu', multitone('pink', 0)[0], 0.1, 1, 0, 2e-6)]
    jobs = [(m, s, x, cm, g) for m in MODELS for s in sh for x in st for cm in ('series', 'shunt') for g in sg]

    def one(j):
        m, (sn, sp), (xn, xp), cm, (gn, tones, per, nper, lv, stp) = j
        p = dict(rlink=0.1); p.update(sp); p.update(xp)
        if xn == 'playing': p['mute'] = 0
        kw = dict(tstep=stp) if stp else {}
        return muted_run(m, tones, per, nper, f'short_{m}', p=p, cmap=cm, settle=0.02, **kw)
    ws = pmap(one, jobs)
    for (m, (sn, sp), (xn, xp), cm, (gn, tones, per, nper, lv, stp)), w in zip(jobs, ws):
        r = measure(w, vrms(lv))
        ish = rms(w, w['jn'] / 0.02)
        hs = db(rms(w, w['jp'] - w['jn']) / (2 * vrms(lv)))
        print(f'{m:5s} {sn:10s} {xn:8s} {cm:6s} {gn:11s} {r["pdie"]:8.3f} {r["ipk"]*1e3:11.1f} {ish*1e3:8.2f} '
              f'{r["inc"]*1e3:9.2f} {hs:13.1f}')


# ---------------------------------------------------------------------------------------------------- (f) contact film
def film():
    hdr('=== (f) Contact film on the shunt NC (high contact resistance): the power-up with a late rail, muted ===\n'
        'peak at the connector while muted (0 to the un-mute, no programme), the shunt with Rc per contact, against the\n'
        'series map (Rc on its NC) and no relay; mute depth with programme is in (c)')
    ups = [('-V 100 ms late', dict(tdn=0.1)), ('+V 300 ms late', dict(tdp=0.3)), ('both together', dict())]
    print(f'{"model":5s} {"case":15s} {"map":6s} {"Rc ohm":>7s} {"diff mV":>9s} {"CM mV":>9s} {"leg mV":>9s} {"I pin mA":>8s}')
    jobs = [(m, u, cm, rc) for m in MODELS for u in ups for cm, rc in
            [('none', 0.1), ('series', 0.1), ('series', 10.0)] + [('shunt', r) for r in (0.1, 1.0, 3.0, 10.0)]]

    def one(j):
        m, (un, up), cm, rc = j
        p = dict(up, rcp=rc, rcn=rc)
        return run(m, p, [], tstop=3.3, tstep=5e-5, tag=f'film_{m}', cmap=cm, src='post', uic=True)
    ds = pmap(one, jobs)
    for (m, (un, up), cm, rc), d in zip(jobs, ds):
        ie = np.where(d['en'] > 0.5)[0]
        te = d['t'][ie[0]] if len(ie) else 3.3
        w = win(d, 0, te - 2e-3)
        print(f'{m:5s} {un:15s} {cm:6s} {rc:7.2f} {mv(pk(w["jp"] - w["jn"]))} {mv(pk((w["jp"] + w["jn"]) / 2))} '
              f'{mv(max(pk(w["jp"]), pk(w["jn"])))} {max(pk(w["ipo"]), pk(w["ino"]))*1e3:8.2f}')
    print('Series map, film on the NO (in the signal path): the loop holds the Sense node, so a linear film R loses\n'
          'R / (R + Rload) of the level: 10 ohm into 10K -0.009 dB, into 600 ohm -0.14 dB; a non-linear (sulphide /\n'
          'oxide) film at the receiver\'s ~0.1-1 mA is distortion and crackle, which no linear model shows (the dry-circuit\n'
          'risk the as-built map carries and option 1 removes from the signal path).')


# ---------------------------------------------------------------------------------------------------- (f) failures
def fail():
    hdr('=== (f) Relay-drive failures: Q1 shorted (every coil on whenever +V > 13.7 V, the coil\'s must-operate through\n'
        '560R, off below ~1.7 V), power-up with a late rail and mains-off; peak at the connector (no programme) ===')
    cases = [('up, -V 100 ms late', dict(tdn=0.1), 0, 3.0), ('up, +V 300 ms late', dict(tdp=0.3), 0, 3.0),
             ('mains-off, +V first', dict(tpp=4.0, tpn=4.03), 3.99, 4.4),
             ('mains-off, -V first', dict(tpn=4.0, tpp=4.03), 3.99, 4.4)]
    print(f'{"model":5s} {"case":22s} {"map":6s} {"Q1":8s} {"diff mV":>9s} {"CM mV":>9s} {"leg mV":>9s}')
    jobs = [(m, c, cm, q) for m in MODELS for c in cases for cm in ('none', 'series', 'shunt') for q in (0, 1)
            if not (cm == 'none' and q)]

    def one(j):
        m, (cn, cp_, a, b), cm, q = j
        p = dict(cp_, q1s=q, q1v=13.7 if cn.startswith('up') else 1.7)
        return run(m, p, [], tstop=b, tstep=5e-5, tag=f'fail_{m}', cmap=cm, src='post', uic=True)
    ds = pmap(one, jobs)
    for (m, (cn, cp_, a, b), cm, q), d in zip(jobs, ds):
        w = win(d, a, b)
        print(f'{m:5s} {cn:22s} {cm:6s} {"shorted" if q else "ok":8s} {mv(pk(w["jp"] - w["jn"]))} '
              f'{mv(pk((w["jp"] + w["jn"]) / 2))} {mv(max(pk(w["jp"]), pk(w["jn"])))}')


# ---------------------------------------------------------------------------------------------------- (g) checks of om_drv.py
def _rm_drv_out(tag):
    f = os.path.join(RAW, f'{tag}_{os.getpid()}.txt')        # om_drv.run keeps its data file; the deck stays
    if os.path.exists(f): os.unlink(f)


def check():
    hdr('=== (g) Checks of om_drv.py ===')
    # 1. om_drv.tone()'s dissipation estimate (class B from the pin current, np.mean over the samples) against the power
    #    into the pins, on om_drv's own deck and on this one
    print('1. om_drv.tone() estimates P die from the VO-pin currents (class B: V+ x I when sourcing, |V-| x I when\n'
          '   sinking) + 5.2 mA x 34 V, with np.mean over the samples; here: the power into the pins (TI: its supply pins).')
    print(f'{"model":5s} {"case":18s} {"om_drv deck, its estimate W":>27s} {"this deck, pins W":>18s}')
    jobs = [(m, lv, f, k) for k, (m, (lv, f)) in enumerate((m, c) for m in MODELS for c in ((4, 1000), (4, 50), (20, 1000)))]

    def one1(j):
        m, lv, f, k = j
        per = 1 / f
        vs = vpk(lv) / (1 + 4.7 / 2.2)
        nper = 20 if f >= 1000 else 8
        tstop = 0.6 + nper * per
        d = om_drv.run(m, 'shunt', dict(vsig=vs, fsig=f, tsig=0.3), tstop=tstop, tstep=per / 400,
                       tag=f'om_shunt_chk1_{m}_{k}', tstart=0.6)
        _rm_drv_out(f'om_shunt_chk1_{m}_{k}')
        w = om_drv.win(d, tstop - 4 * per, tstop)
        psup = np.mean(np.where(w['ip'] > 0, w['vap'], -w['van']) * np.abs(w['ip'])) + \
            np.mean(np.where(w['in'] > 0, w['vap'], -w['van']) * np.abs(w['in']))
        pext = 22 * (np.mean(w['ip'] ** 2) + np.mean(w['in'] ** 2))
        w2 = muted_run(m, [(vpk(lv), f, 0)], per, 4, f'chk_{m}', src='post', settle=0.3)
        return psup - pext + 5.2e-3 * 34, avg(w2, w2['pdie'])
    for (m, lv, f, k), (pe, pp) in zip(jobs, pmap(one1, jobs)):
        print(f'{m:5s} {f"{lv:+d} dBu {f} Hz":18s} {pe:27.3f} {pp:18.3f}')
    # 2. the behavioural clamp: SBOS094B gives the negative swing as (V-) + 1.5 V typ / + 2 V min (no load), the
    #    positive (V+) - 2.5 typ / - 3 min; om_drv's model clamps both at 2.5 V. The late-rail step with no relay:
    print('\n2. Behavioural clamp, no relay, power-up with a late rail: om_drv\'s 2.5 V both ways against the datasheet\'s\n'
          '   negative swing (V-) + 1.5 V typ (+ 2 V min); peak at the connector over 0-2.9 s (beh, this deck)')
    print(f'{"case":16s} {"hn V":>5s} {"diff mV":>9s} {"CM mV":>9s} {"leg mV":>9s}')
    jobs = [(c, hn) for c in (('-V 100 ms late', dict(tdn=0.1)), ('+V 100 ms late', dict(tdp=0.1)),
                              ('-V 300 ms late', dict(tdn=0.3))) for hn in (2.5, 2.0, 1.5)]

    def one2(j):
        (cn, cp_), hn = j
        return run('beh', dict(cp_, hdrvn=hn), [], tstop=2.9, tstep=5e-5, tag='chk_clamp', cmap='none', src='post',
                   uic=True)
    for ((cn, cp_), hn), d in zip(jobs, pmap(one2, jobs)):
        print(f'{cn:16s} {hn:5.1f} {mv(pk(d["jp"] - d["jn"]))} {mv(pk((d["jp"] + d["jn"]) / 2))} '
              f'{mv(max(pk(d["jp"]), pk(d["jn"])))}')
    # 3. om_drv's shunt cases on its own deck against this deck (pin diodes, rails loaded by the driver)
    print('\n3. Shunt map, om_drv\'s deck against this one (no programme): peak at the connector, the pin current, and the\n'
          '   step at un-mute; this deck with om_drv\'s contacts (0.1 / 0.05 ohm)')
    print(f'{"model":5s} {"case":36s} {"deck":7s} {"diff mV":>9s} {"CM mV":>9s} {"I pin mA":>8s} {"un-mute step mV":>15s}')
    cs = [('up, -V 100 ms late', dict(tdn=0.100), 0, 'up'), ('up, both together', dict(), 0, 'up'),
          ('-V crowbar (1 ms), +V stays', dict(tpn=4.0, falln=1e-3), 3.99, 'dn'),
          ('mains-off, +V falls 30 ms first', dict(tpp=4.0, tpn=4.03), 3.99, 'dn')]
    jobs = [(m, c, which, k) for k, (m, c, which) in
            enumerate((m, c, w) for m in MODELS for c in cs for w in ('om_drv', 'this'))]

    def one3(j):
        m, (cn, cp_, a, kind), which, k = j
        if which == 'om_drv':
            d = om_drv.run(m, 'shunt', cp_, tstop=4.4, tag=f'om_shunt_chk3_{m}_{k}')
            _rm_drv_out(f'om_shunt_chk3_{m}_{k}')
            d['jp'], d['jn'], d['ipo'], d['ino'] = d['xp'], d['xn'], d['ip'], d['in']
            return d
        return run(m, dict(cp_, rcp=0.1, rcn=0.05), [], tstop=4.4, tstep=5e-5, tag=f'chk3_{m}', cmap='shunt',
                   src='post', uic=True)
    for (m, (cn, cp_, a, kind), which, k), d in zip(jobs, pmap(one3, jobs)):
        ie = np.where(np.diff((d['en'] > 0.5).astype(int)) > 0)[0]
        tu = d['t'][ie[0]] if len(ie) else None
        if kind == 'up':
            w = win(d, 0, tu - 0.002)
            aa, bb = win(d, tu - 0.003, tu - 0.001), win(d, tu, tu + 0.3)
            d0 = np.mean(aa['jp'] - aa['jn'])
            stp = f'{pk(bb["jp"] - bb["jn"] - d0) * 1e3:15.3f}'
        else:
            w = win(d, a, 4.4); stp = ''
        print(f'{m:5s} {cn:36s} {which:7s} {mv(pk(w["jp"] - w["jn"]))} {mv(pk((w["jp"] + w["jn"]) / 2))} '
              f'{max(pk(w["ipo"]), pk(w["ino"])) * 1e3:8.2f} {stp}')


SECTIONS = dict(prog=prog, multi=multi, thermal=thermal, depth=depth, make=make, unmute=unmute, phantom=phantom,
                short=short, film=film, fail=fail, check=check)

if __name__ == '__main__':
    which = sys.argv[1:] or list(SECTIONS)
    if not HAVE_TI:
        print("(TI's DRV134.LIB not found: set TI_MODELS; only the behavioural model runs)")
    if 'thermal' in which and not any(k in which for k in ('prog', 'multi')):
        prog(); multi()
    for s in which:
        SECTIONS[s]()
    if RETRIED:
        print('\nRuns that needed a retry with another solver option: ' + '; '.join(RETRIED))
