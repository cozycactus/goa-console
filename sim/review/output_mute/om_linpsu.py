"""Output mute without relays (docs/proposals/output_mute_proposal.md), round 3 side item "linpsu" (2026-11-13): one
LINEAR PSU (one mains toroid with two separate 20 V secondaries, a bridge and 2 x 10 000 uF per rail: psu_spec.md
section 2 option A, the way Soundcraft's CPS150 / CPS2000 fed the Delta / Series Five) in place of the two Mean Well
LRS-150-24 of option B, with NO output mute ("neither"): what it fixes and what it leaves at the master main L and the
group G1 sub outputs, side by side with om_rails.out's SMPS "neither" and 2b rows.

Run (cwd = sim/review/output_mute; tables to stdout, progress and run checks on stderr):
    python3 om_linpsu.py [SECTION ...] > om_linpsu.out 2> raw/om_linpsu_progress.log
    SECTION = facts | prac | r1 | r1b | up | down | intr | tip | r5var | cmp ; none = all, in that order.
    Raw files: raw/om_linpsu_<tag>_<pid>.* (git-ignored), each .txt deleted once read; at most OM_LINPSU_JOBS (2)
    ngspice processes at once, OM_LINPSU_TIMEOUT (1500 s) per run. Progress: one stderr line per finished run
    ("[time] k/N <case>: ok | ok after retry | REJECTED <why> (s)"), so `tail -f raw/om_linpsu_progress.log` shows how
    far a run is; the tables are printed per section once its runs are done; the run accounting closes the output.
    A full run is ~150 runs, ~45 min with 2 jobs. om_linpsu.out of 2026-11-13 was assembled from three invocations
    (its first lines say which sections came from which).
  facts  assumptions, data-sheet facts, hand figures      prac   R2 steady state, hold-up, inrush (no DUTs)
  r1     R1 power-up (stall check)                        r1b    R1 + 47 R inrush resistor: restarts, crowbar
  up     power-up R2 / R3 / R5                            down   power-down and faults R2 / R3 / R4 / R5
  intr   mains interruptions R2 / R3 / R5                 tip    a subset with the patched TI macro
  r5var  R5 tracking margin and slave offset              cmp    om_rails.out's SMPS "neither" / 2b reference rows

DECK (everything not named here is om_rails.py / om_track.py, imported and unchanged):
  mains     230 V x kmains, 50 Hz (sine 0 at t = 0); a mains switch that closes at ton (phase phon after a zero crossing),
            opens at toffm and closes again at tback (smooth, ~40 us edges); a sag to (1 - sag) from tsag for dsag;
            optional inrush resistor rinr in the primary, bypassed at tbyp.
  toroid    300 VA, 230 V : 2 x 20 V, two separate secondaries on one core (three coupled inductors). ASSUMED from the
            Nuvotem Talema 300 VA 230 V / 2 x 25 V data sheet (RS 223-8207: no-load 2 x 26.85 V, DC resistance primary
            ~4.7 ohm, secondary 2 x 0.1677 ohm, iron loss ~1.59 W), scaled to 2 x 20 V at the same VA: no-load 21.5 V
            (ratio 10.70), primary 4.7 ohm, each secondary 0.107 ohm (0.1677 x (20/25)^2), iron loss as 33 kohm across
            the primary, magnetising inductance 40 H (~18 mA, a typical toroid figure, not published there), leakage
            15 uH referred to each secondary (k = 0.9999785; NOT published: toroids have a mostly resistive short-circuit
            impedance; an estimate). LINEAR core: remanence / saturation inrush is not modelled.
  rectifier per rail a silicon bridge (DBR: ~0.95 V at 4 A, ~1.2 V at 20 A per diode, GBU8 / KBU8 class) and a
            reservoir of 2 x 10 000 uF (cres 20 mF x kresa / kresb, 7.5 mohm ESR); +V reservoir between lca and 0 V,
            -V reservoir floating between lcb and -V (the regulators stack as in option B: +V rail OUT = +V, RTN = 0 V;
            -V rail OUT = 0 V, RTN = -V). om_track's SMPS + 10 uH / 2200 uF blocks are cut out of its psu() text; its
            regulator lines are replaced per variant; the rest (ADJ network 120R / 1K5 / 47 uF, 220 uF out, SS54, LED,
            TL431 / SCR crowbar latches, cross-trigger) is om_track.psu() as is.
  regulators (reg / trk):
    R1  'lm1084' : the as-built LM1084-ADJ, om_track's model (fold-back limit of SNVS037H fig. 5-2, 1.1 V dropout).
    R2  'disc'   : psu_spec option A: a floating positive regulator with discrete pass transistors, CONSTANT current
                   limit ilim (5 A), dropout vdo + rdo x I (2.2 V + 0.2 ohm: 2.9 V at 3.3 A, 3.0 V at 4 A; psu_spec
                   section 2: "needs >= 20 V" at 4 A), the same 1.25 V / 120R / 1K5 / 47 uF ADJ soft start (tau 70 ms).
    R3  trk 'slave': R2 with -V slaved to +V (the -V regulator holds |V-| = V+ - eps; it can only source).
    R4  R3 + crowbar cross-trigger (om_track's xtrig: either SCR fires the other ~20 us later).
    R5  trk 'sym' + xtrig (this item's addition, for what R3 / R4 leave): +V is also held to |V-| + dtr (0.3 V), so
        whichever rail falls first the other follows; -V slaved as R3.
    The regulator models are static (an ideal transconductance of 250 A/V at the reference, ~18.5 A/V at the output:
    ~0.2 V of load regulation at 3.3 A, no loop dynamics); the tracking limits are ideal min() terms (offset eps,
    margin dtr); the slave can only source, as a series regulator.
  console   om_rails.console2() (2 m cable, conductor-open faults, SS54 entry, wing PTCs, 24 strips, 4 groups, master
            branches, re-counted load split: 3.31 / 2.79 A), cut at its DUT section.
  DUTs      om_rails.dut()'s network (post-amp x3.14, 47R, 100u + 47K, DRV135, 22R + 10u Sense loop, BAV199, 100 pF + 10K
            per leg) at the master main L (on +/-VA) and the group G1 sub (on G1's +/-VA), one copy per DRV135 model in
            the same deck (the beh DUTs' output currents come from ground, so the copies do not load the rails):
            b0 = beh0, b3 = beh3, s0 = bds0, m0 = bdm0 (om_rails' labels: om_drv's SBOS094B block diagram; vmin 0 / 3 =
            output stages driving at any supply / off below 3 V; bds / bdm = SBOS094B's typical / minimum output swing);
            each copy's post-amp OA has the same vmin. 'tp' = tip (TI DRV134.LIB patched by tipatch.py) in separate runs.
Every figure is a model estimate; no DRV135 model is backed below +/-4.5 V (SBOS094B's minimum supply).
"""
import os, re, sys, time, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import om_rails                      # sets TI_MODELS (vendor dir), imports om_drv and om_track
import om_drv, om_track, tipatch
from om_drv import RAW, pk

JOBS = int(os.environ.get('OM_LINPSU_JOBS', '2'))
TIMEOUT = float(os.environ.get('OM_LINPSU_TIMEOUT', '1500'))
TIP = None                            # tipatch.models_dir(), built on first use

# ------------------------------------------------------------------------------------------------ assumptions
VRMS, FMAINS = 230.0, 50.0
V2NL = 21.5                           # no-load secondary (20 V rated x 26.85 / 25)
NRAT = VRMS / V2NL
LM, LLK = 40.0, 15e-6
LS = LM / NRAT ** 2
KC = 1 - LLK / (2 * LS)

LDEF = dict(om_rails.DEF)
LDEF.update(vpk=VRMS * 2 ** 0.5, kmains=1.0, ton=0.025, toffm=100, tback=100, sag=0.0, tsag=100, dsag=0.2, rinr=0.0,
            tbyp=0.3, lp=LM, rp=4.7, rfe=33e3, ls=LS, rs=0.107, kc=KC, cres=20e-3, kresa=1.0, kresb=1.0, esr=7.5e-3,
            ilim=5.0, vdo=2.2, rdo=0.2, eps=0.0, dtr=0.3, tlosta=100, tlostb=100, rxa=0, rxb=0, pdon=0,
            reg='disc', trk='none')
STR = ('sw', 'c2mode', 'reg', 'trk')
T0 = 1.0                              # power-down events (an integer number of mains cycles: phase 0)
UPA = 0.005                           # power-up windows start here: after the uic start transient (tip: ~31 mV CM at
                                      # ~55 us, round-2 checker), before the mains switch closes (20 / 25 ms)
VAR = {'R1': dict(reg='lm1084'), 'R2': dict(reg='disc'), 'R3': dict(reg='disc', trk='slave'),
       'R4': dict(reg='disc', trk='slave', xtrig=1), 'R5': dict(reg='disc', trk='sym', xtrig=1)}
VARTXT = {'R1': 'R1 LM1084-ADJ as built (fold-back), own ADJ soft starts',
          'R2': 'R2 discrete floating regulators, 5 A constant limit, own ADJ soft starts (psu_spec option A)',
          'R3': 'R3 = R2 with -V slaved to +V', 'R4': 'R4 = R3 + crowbar cross-trigger',
          'R5': 'R5 = symmetric tracking (+V also held to |-V| + 0.3 V) + crowbar cross-trigger'}
TAGS = ('b0', 'b3', 's0', 'm0')
TAGTXT = {'b0': 'beh0', 'b3': 'beh3', 's0': 'bds0', 'm0': 'bdm0', 'tp': 'tip'}


def S(x, w):
    return f'0.5*(1+tanh(({x})/{w}))'


# ------------------------------------------------------------------------------------------------ deck text
def mains_tf(q):
    gon = f"{S('time-{ton}', '20u')}*(1-{S('time-{toffm}', '20u')}*(1-{S('time-{tback}', '20u')}))"
    sag = f"(1-{{sag}}*{S('time-{tsag}', '1m')}*(1-{S('time-{tsag}-{dsag}', '1m')}))"
    return f"""* ---- mains 230 V x kmains 50 Hz; mains switch (on at ton, off at toffm, on again at tback); sag; inrush resistor
BMN mn 0 V={{vpk}}*{{kmains}}*sin(314.159265*time)*{sag}
BSW mn p1s I=V(mn,p1s)*(1e-8+{gon}/(0.05+{{rinr}}*(1-{S('time-{tbyp}', '1m')})))
VPRI p1s p1 0
* ---- toroid 300 VA, 230 V : 2 x 20 V (no-load 21.5 V), two secondaries on one core
RFE p1 0 {{rfe}}
CP1 p1 0 2n
LP p1 p2 {{lp}}
RP p2 0 {{rp}}
LS1 s1a s1b {{ls}}
RS1 s1b s1c {{rs}}
BLOSA s1c s1d I=V(s1c,s1d)/(1m+1e6*{S('time-{tlosta}', '0.2m')})
LS2 s2a s2b {{ls}}
RS2 s2b s2c {{rs}}
BLOSB s2c s2d I=V(s2c,s2d)/(1m+1e6*{S('time-{tlostb}', '0.2m')})
KPA LP LS1 {{kc}}
KPB LP LS2 {{kc}}
KAB LS1 LS2 {{kc}}
* ---- +V bridge into lca (+) / 0 V (-); -V bridge into lcb (+) / -V (-)
DBA1 s1a lca DBR
DBA2 s1d lca DBR
DBA3 0 s1a DBR
DBA4 0 s1d DBR
RBA1 s1a 0 1e7
RBA2 s1d 0 1e7
DBB1 s2a lcb DBR
DBB2 s2d lcb DBR
DBB3 vn s2a DBR
DBB4 vn s2d DBR
RBB1 s2a vn 1e7
RBB2 s2d vn 1e7
* ---- reservoirs 2 x 10 000 uF per rail (cres x kres), ESR esr
VCRA lca cra 0
CRA cra cra2 {{cres*kresa}}
RCRA cra2 0 {{esr}}
CBA lca 0 100n
VCRB lcb crb 0
CRB crb crb2 {{cres*kresb}}
RCRB crb2 vn {{esr}}
CBB lcb vn 100n
.model DBR D(IS=1e-9 N=1.6 RS=0.01 CJO=100p)
"""


def regulators(q):
    """the two regulator B-source lines (replacing om_track's BPA / BPB) and their current monitors VRA / VRB"""
    if q['reg'] == 'lm1084':
        fb = om_track.FB
        a = (f'{{kila}}*({{fold}} > 0 ? pwl(V(lca)-V(vp),{fb}) : 6)*max(0,tanh(50*(1.25-(V(vp)-V(adja)))))'
             f'*max(0,tanh((V(lca)-V(vp)-1.1)/0.15))')
        b = (f'{{kilb}}*({{fold}} > 0 ? pwl(V(lcb),{fb}) : 6)*max(0,tanh(50*(1.25-(0-V(adjb)))))'
             f'*max(0,tanh((V(lcb)-1.1)/0.15))')
        assert q['trk'] == 'none'
    else:
        ta = '1.25-(V(vp)-V(adja))'
        if q['trk'] == 'sym':
            ta = f'min({ta}, {{dtr}}-V(vp)-V(vn))'
        tb = '1.25-(0-V(adjb))' if q['trk'] == 'none' else 'V(vp)+V(vn)-{eps}'
        a = f'min({{ilim}}*max(0,tanh(50*({ta}))), max(0,(V(lca)-V(vp)-{{vdo}})/{{rdo}}))'
        b = f'min({{ilim}}*max(0,tanh(50*({tb}))), max(0,(V(lcb)-{{vdo}})/{{rdo}}))'
    return f'BPA lca vpx I={a}\nVRA vpx vp 0', f'BPB lcb vnx I={b}\nVRB vnx 0 0'


def psu_lin(q):
    """om_track.psu() with its two SMPS + LC blocks replaced by the linear raw supply and its regulators per variant"""
    lines = om_track.psu(q).split('\n')

    def cut(first, last):
        i = next(k for k, l in enumerate(lines) if l.startswith(first))
        j = next(k for k, l in enumerate(lines) if l.startswith(last))
        assert i < j and j - i in (9, 9), (first, last, i, j)
        del lines[i:j + 1]
    cut('* ---- SMPS A', 'C1BA lca 0 100n')
    cut('* ---- SMPS B', 'C1BB lcb vn 100n')
    ra, rb = regulators(q)
    ka = [k for k, l in enumerate(lines) if l.startswith('BPA lca vp I=')]
    kb = [k for k, l in enumerate(lines) if l.startswith('BPB lcb 0 I=')]
    assert len(ka) == 1 and len(kb) == 1
    lines[ka[0]] = ra
    lines[kb[0]] = rb
    for need in ('RQA lca 0 4.3k', 'R1A vp adja 120', 'CADJA adja 0 {ca}', 'BSCRA vp 0 I=', 'RQB lcb vn 4.3k',
                 'R2B adjb vn 1.5k', 'BSCRB 0 vn I=', 'BLA 0 la I=', 'BLB 0 lb I='):
        assert any(l.startswith(need) for l in lines), need
    extra = ''
    if q['rxa']:
        extra += 'RXA tp 0 {rxa}\n'
    if q['rxb']:
        extra += 'RXB 0 tn {rxb}\n'
    return mains_tf(q) + '\n'.join(lines) + '\n' + extra


def submodel(tag):
    """DRV135 + post-amp models for one DUT copy, with vmin and the swing baked in (unique subckt names)"""
    global TIP
    spec = {'b0': ('beh', 0, None), 'b3': ('beh', 3, None), 's0': ('behs', 0, (2.5, 1.5)), 'm0': ('behs', 0, (3.0, 2.0)),
            'tp': ('ti', 0, None)}[tag]
    kind, vmin, sw = spec
    head = '.subckt OA p n o vp vn h=1.5 vos=0 ilim=1'
    assert om_drv.OA.count(head) == 1 and om_drv.OA.count('{vmin}') == 2
    oa = om_drv.OA.replace(head, f'.subckt OA_{tag} p n o vp vn h=1.5 vos=0 ilim=1').replace('{vmin}', str(vmin))
    if kind == 'beh':
        assert om_drv.DRV_BEH.count(' OA h={hdrv}') == 3
        drv = om_drv.DRV_BEH.replace('.subckt DRVX ', f'.subckt DRVX_{tag} ').replace(' OA h={hdrv}', f' OA_{tag} h=2.5')
        return oa + '\n' + drv
    if kind == 'behs':
        oas = om_rails.OAS.replace('.subckt OAS ', f'.subckt OAS_{tag} ').replace('{vmin}', str(vmin))
        assert om_rails.DRV_BEHS.count('OAS hp={hdp} hn={hdn}') == 3
        drv = om_rails.DRV_BEHS.replace('.subckt DRVX ', f'.subckt DRVX_{tag} ').replace(
            'OAS hp={hdp} hn={hdn}', f'OAS_{tag} hp={sw[0]} hn={sw[1]}')
        return oa + '\n' + oas + '\n' + drv
    if TIP is None:
        TIP = tipatch.models_dir()
    drv = om_drv.DRV_TI.format(M=TIP).replace('.subckt DRVX ', f'.subckt DRVX_{tag} ')
    return oa + '\n' + drv


def duts(tags):
    out = []
    for tag in tags:
        for site, vp, vn in (('m', 'vap', 'van'), ('g', 'g1p', 'g1n')):
            t = om_rails.dut(f'{site}{tag}_', vp, vn)
            assert t.count(' OA h={hopa} vos=0.5m') == 1 and t.count(' DRVX\n') == 1
            out.append(f'* ---- DUT {site}{tag}: {"master main L" if site == "m" else "group G1 sub"}, '
                       f'{TAGTXT[tag]}\n' + t.replace(' OA h={hopa} vos=0.5m', f' OA_{tag} h={{hopa}} vos=0.5m')
                       .replace(' DRVX\n', f' DRVX_{tag}\n'))
    return ''.join(out)


SUPV = ['vp', 'vn', 'cbp', 'cbn', 'vap', 'van', 'g1p', 'g1n', 'lca', 'lcb', 'adja', 'adjb', 'i(VRA)', 'i(VRB)']
FULLV = ['i(VPRI)', 'i(VCRA)', 'i(VCRB)', 's1a', 's1d']
OPTS = om_rails.OPTS


def deck(p, tstop, out, tags, full=False, tmax=50e-6, attempt=0):
    q = dict(LDEF); q.update(p)
    par = ' '.join(f'{k}={v}' for k, v in q.items() if k not in STR)
    con = om_rails.console2(q)
    k = con.find('* ---- DUT 1: master main L')
    assert k > 0
    vecs = SUPV + (FULLV if full else []) + [f'{s}{t}_{n}' for t in tags for s in 'mg' for n in ('op', 'on')]
    text = f"""* om_linpsu.py: linear PSU ({q['reg']}, tracking {q['trk']}, xtrig {q['xtrig']}), console, DUTs {','.join(tags)}
.param {par}
.param hopa=0.6 hdrv=2.5
{''.join(submodel(t) + chr(10) for t in tags)}
{psu_lin(q)}
* power-down latch node of om_track (unused here: pd = pdon)
VPD pd 0 {{pdon}}
{om_track.switch(q)}
{con[:k]}
{duts(tags)}
.model DPROT D(IS=1e-12 N=1.8 RS=0.05)
.model DSK54 D(IS=1e-5 N=1.2 RS=0.02)
.model DMBR12 D(IS=6e-6 N=1.05 RS=0.008)
.model DMBR1 D(IS=0.5e-6 N=1.05 RS=0.08)
.model DBODY D(IS=1e-9 N=1.3 RS=0.01)
.model DZ60 D(IS=1e-12 N=1.5 RS=0.05 BV=60 IBV=1m)
.model DBAV D(IS=2e-12 N=1.4 RS=1 CJO=1.5p)
{OPTS[attempt]}
.control
set noaskquit
set wr_singlescale
set numdgt=10
tran 20u {tstop} 0 {tmax} uic
wrdata {out} {' '.join(v if v.startswith('i(') else f'v({v})' for v in vecs)}
quit
.endc
.end
"""
    assert not re.search(r'^\s*\.options\b[^\n]*\binterp\b', text, re.I | re.M)
    return text, ['t'] + vecs


BADLOG = re.compile(r'aborted|timestep too small|singular matrix|doAnalyses|run simulation\(s\) aborted', re.I)


def check(d, tstop, tmax, log):
    """round-3 validity: no abort message, time vector strictly increasing to tstop, no hole, no zero padding"""
    m = BADLOG.search(log)
    if m:
        return 'ngspice: ' + m.group(0)
    t = d[:, 0]
    if t[-1] < tstop * (1 - 1e-6):
        return f'time vector ends at {t[-1]:.6g} < {tstop}'
    dt = np.diff(t)
    if np.any(dt < 0):
        return 'time vector not increasing'
    if dt.max() > tmax * 1.001:
        return f'hole in the time vector: {dt.max():.3g} s > tmax'
    if np.all(d[-3:, 1:] == 0.0):
        return 'zero-padded end'
    return ''


def run(p, tstop, tag, tags, full=False, tmax=50e-6):
    """one transient, checked; one retry with looser tolerances and tmax 20 us. Returns (dict of arrays, tries, why)"""
    base = os.path.join(RAW, f'om_linpsu_{tag}_{os.getpid()}')
    out, cir = base + '.txt', base + '.cir'
    why = []
    for attempt, tm in ((0, tmax), (1, min(tmax, 20e-6))):
        if os.path.exists(out):
            os.unlink(out)
        text, cols = deck(p, tstop, out, tags, full, tm, attempt)
        open(cir, 'w').write(text)
        try:
            r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=TIMEOUT)
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            why.append(f'timeout {TIMEOUT:.0f} s'); continue
        if not os.path.exists(out):
            why.append('no output: ' + ' '.join(log.split()[-30:])); continue
        d = np.loadtxt(out)
        os.unlink(out)
        bad = check(d, tstop, tm, log)
        if bad:
            why.append(bad); continue
        dup = np.where(np.diff(d[:, 0]) == 0)[0]      # steps below the printed time resolution (1e-10 s): keep the later row
        if len(dup):
            d = np.delete(d, dup, axis=0)
            why.append(f'{len(dup)} rows with a repeated printed time dropped')
        os.unlink(cir)
        return {k: d[:, i] for i, k in enumerate(cols)}, attempt + 1, why
    return None, 2, why


# ------------------------------------------------------------------------------------------------ measures
def site(d, tag, s, a, b):
    rp, rn = ('vap', 'van') if s == 'm' else ('g1p', 'g1n')
    k = (d['t'] >= a) & (d['t'] <= b)
    x, y = d[f'{s}{tag}_op'][k], d[f'{s}{tag}_on'][k]
    vp_, vn_ = d[rp][k], d[rn][k]
    df, cm = x - y, (x + y) / 2
    o = dict(diff=pk(df), cm=pk(cm), leg=max(pk(x), pk(y)))
    for lim in (2.8, 4.5):
        kk = np.minimum(vp_, -vn_) > lim
        o[f'd{lim}'] = pk(df[kk]) if kk.any() else 0.0
        o[f'c{lim}'] = pk(cm[kk]) if kk.any() else 0.0
    i, j = int(np.argmax(np.abs(df))), int(np.argmax(np.abs(cm)))
    o['at'] = (float(vp_[i]), float(vn_[i]), float(vp_[j]), float(vn_[j]))
    return o


def first(t, cond):
    k = np.where(cond)[0]
    return float(t[k[0]]) if len(k) else None


def psu_m(d, q, a, b, full):
    t = d['t']
    k = (t >= a) & (t <= b)
    e = t >= t[-1] - 0.01
    m = dict(vend=(float(d['vap'][e].mean()), float(d['van'][e].mean())),
             vendg=(float(d['g1p'][e].mean()), float(d['g1n'][e].mean())),
             vendp=(float(d['vp'][e].mean()), float(d['vn'][e].mean())))
    for nm, x, y in (('imb', 'vap', 'van'), ('imbg', 'g1p', 'g1n'), ('imbp', 'vp', 'vn')):
        kk = k & (np.maximum(d[x], -d[y]) > 2.5)
        m[nm] = float(np.max(np.abs(d[x][kk] + d[y][kk]))) if kk.any() else 0.0
    # regulation lost after the event: first time each PSU output falls 0.2 V below its value at the window start
    k0 = (t >= a) & (t <= a + 0.008)
    m['tdp'] = first(t[k], d['vp'][k] < d['vp'][k0].mean() - 0.2)
    m['tdn'] = first(t[k], -d['vn'][k] < -d['vn'][k0].mean() - 0.2)
    lcbn = d['lcb'] - d['vn']
    pa = (d['lca'] - d['vp']) * d['i(VRA)']
    pb = d['lcb'] * d['i(VRB)']
    dtv = np.diff(t, prepend=t[0])
    m.update(pa_pk=float(pa[k].max()), pb_pk=float(pb[k].max()), ea=float(np.sum((pa * dtv)[k])),
             eb=float(np.sum((pb * dtv)[k])), dfa=float((d['lca'] - d['vp'])[k].max()), dfb=float(d['lcb'][k].max()),
             ia_pk=float(d['i(VRA)'][k].max()), ib_pk=float(d['i(VRB)'][k].max()),
             resa=(float(d['lca'][k].min()), float(d['lca'][k].max())), resb=(float(lcbn[k].min()), float(lcbn[k].max())))
    # LM1084 differential while its current limit could act (the R1 stall check)
    if full:
        m['ipri_pk'] = float(np.abs(d['i(VPRI)'][k]).max())
        m['icra_pk'] = float(np.abs(d['i(VCRA)'][k]).max())
    return m


def steady(d, q, a, b):
    """steady-state figures over [a, b] (an integer number of mains cycles)"""
    t = d['t']
    k = (t >= a) & (t <= b)
    dtv = np.diff(t, prepend=t[0])[k]
    T = dtv.sum()
    rms = lambda x: float(np.sqrt(np.sum(x[k] ** 2 * dtv) / T))
    mean = lambda x: float(np.sum(x[k] * dtv) / T)
    lcbn = d['lcb'] - d['vn']
    isec_a = d['i(VCRA)'] + d['i(VRA)']          # bridge current into the +V reservoir node (ignores RQA / CBA)
    return dict(va=(float(d['lca'][k].min()), mean(d['lca']), float(d['lca'][k].max())),
                vb=(float(lcbn[k].min()), mean(lcbn), float(lcbn[k].max())),
                icra=rms(d['i(VCRA)']), icrb=rms(d['i(VCRB)']), ira=mean(d['i(VRA)']), irb=mean(d['i(VRB)']),
                pa=mean((d['lca'] - d['vp']) * d['i(VRA)']), pb=mean(d['lcb'] * d['i(VRB)']),
                ipri=rms(d['i(VPRI)']), ipk=float(np.abs(d['i(VPRI)'][k]).max()),
                isa=float(np.sqrt(rms(isec_a) ** 2)), vout=(mean(d['vp']), mean(d['vn'])))


def job(j):
    """worker: j = dict(name, p, tstop, a, b, tags, full, kind, key)"""
    t0 = time.time()
    tag = re.sub(r'[^A-Za-z0-9]+', '_', j['key'])[:40]
    d, tries, why = run(j['p'], j['tstop'], tag, j['tags'], j.get('full', False), j.get('tmax', 50e-6))
    res = dict(j, tries=tries, why=why, secs=time.time() - t0)
    if d is None:
        res['err'] = ' / '.join(why)[-300:]
        return res
    q = dict(LDEF); q.update(j['p'])
    try:
        res['psu'] = psu_m(d, q, j['a'], j['b'], j.get('full', False))
        res['m'] = {tg: site(d, tg, 'm', j['a'], j['b']) for tg in j['tags']}
        res['g'] = {tg: site(d, tg, 'g', j['a'], j['b']) for tg in j['tags']}
        if j.get('steady'):
            res['st'] = steady(d, q, *j['steady'])
        if j.get('keep'):
            res['arr'] = {k: d[k][::j['keep']] for k in j['keepv']}
    except Exception as e:
        res['err'] = 'metrics: ' + repr(e)[-300:]
    return res


REJECTED, RETRIED, NRUN = [], [], [0]


def runall(jobs):
    """at most JOBS ngspice processes; one progress line per finished run on stderr"""
    res = [None] * len(jobs)
    t0 = time.time()
    with ProcessPoolExecutor(JOBS) as ex:
        fut = {ex.submit(job, j): i for i, j in enumerate(jobs)}
        for n, f in enumerate(as_completed(fut), 1):
            i = fut[f]
            r = f.result()
            res[i] = r
            NRUN[0] += 1
            st = 'REJECTED ' + r['err'][:120] if 'err' in r else ('ok' if r['tries'] == 1 else 'ok after retry')
            if 'err' in r:
                REJECTED.append(r)
            elif r['tries'] > 1:
                RETRIED.append(r)
            print(f'[{time.strftime("%H:%M:%S")}] {n}/{len(jobs)} {r["key"]}: {st} ({r["secs"]:.0f} s; '
                  f'{time.time() - t0:.0f} s in this batch)', file=sys.stderr, flush=True)
    return res


# ------------------------------------------------------------------------------------------------ output
def mv(x):
    return '    n/a' if x is None or x != x else (f'{x * 1e3:7.1f}' if abs(x) < 0.9995 else f'{x * 1e3:7.0f}')


def rng(vals):
    v = [x for x in vals if x == x]
    if not v:
        return 'n/a'
    lo, hi = min(v), max(v)
    f = lambda x: f'{x * 1e3:.1f}' if x < 0.9995 else f'{x * 1e3:.0f}'
    return f(lo) if abs(hi - lo) < 0.05 * max(hi, 1e-6) else f'{f(lo)}-{f(hi)}'


def state(r, up):
    """up / STALL (master VA at the end) for power-up runs; for runs whose mains comes back (interruptions), 'back up'
    or STALL at the end; else 'ok'"""
    if 'err' in r:
        return 'REJ'
    a, b = r['psu']['vend']
    back = r['p'].get('tback', 100) < r['tstop']
    if (up or back) and (a < 15 or b > -15):
        return f'STALL {a:+.1f}/{b:+.1f}'
    return 'up' if up else ('back up' if back else 'ok')


HDR = (f'{"case":58s} {"state":>14s} | {"main L diff / CM mV:  beh0":>27s} {"beh3":>15s} {"bds0":>15s} {"bdm0":>15s} | '
       f'{"leg mV":>7s} | {">2.8 V diff / CM":>20s} | {">4.5 V diff / CM":>20s} | {"G1 sub diff / CM (4 models)":>28s} | '
       f'{"G >4.5 V":>14s} | imbal V')


def row(name, r, up):
    up = r.get('up') if up is None else up
    if 'err' in r:
        return f'{name:58s} {"REJ":>14s} | {r["err"][:150]}'
    tags = [t for t in TAGS if t in r['m']]
    cells = ' '.join(f'{mv(r["m"][t]["diff"])} / {mv(r["m"][t]["cm"])}' for t in tags)
    leg = max(r['m'][t]['leg'] for t in tags)
    w28 = f'{rng([r["m"][t]["d2.8"] for t in tags])} / {rng([r["m"][t]["c2.8"] for t in tags])}'
    w45 = f'{rng([r["m"][t]["d4.5"] for t in tags])} / {rng([r["m"][t]["c4.5"] for t in tags])}'
    g = f'{rng([r["g"][t]["diff"] for t in tags])} / {rng([r["g"][t]["cm"] for t in tags])}'
    g45 = f'{rng([r["g"][t]["d4.5"] for t in tags])} / {rng([r["g"][t]["c4.5"] for t in tags])}'
    ps = r['psu']
    return (f'{name:58s} {state(r, up):>14s} | {cells} | {mv(leg)} | {w28:>20s} | {w45:>20s} | {g:>28s} | {g45:>14s} | '
            f'{ps["imb"]:.2f} / {ps["imbg"]:.2f}{"*" if r["tries"] > 1 else ""}')


def psurow(name, r):
    if 'err' in r:
        return f'{name:58s} REJ'
    ps = r['psu']
    tdp = '-' if ps['tdp'] is None else f'{(ps["tdp"] - r["tev"]) * 1e3:7.1f}'
    tdn = '-' if ps['tdn'] is None else f'{(ps["tdn"] - r["tev"]) * 1e3:7.1f}'
    return (f'{name:58s} reg lost +V / -V at {tdp:>7s} / {tdn:>7s} ms; PSU |V+ + V-| max {ps["imbp"]:5.2f} V; '
            f'reservoirs {ps["resa"][0]:5.1f}-{ps["resa"][1]:5.1f} / {ps["resb"][0]:5.1f}-{ps["resb"][1]:5.1f} V; '
            f'reg pk {ps["pa_pk"]:5.1f} / {ps["pb_pk"]:5.1f} W, {ps["ea"]:5.2f} / {ps["eb"]:5.2f} J, '
            f'I pk {ps["ia_pk"]:4.2f} / {ps["ib_pk"]:4.2f} A, Vin-Vout max {ps["dfa"]:4.1f} / {ps["dfb"]:4.1f} V')


# ------------------------------------------------------------------------------------------------ cases
PH = {0: 0.020, 90: 0.025}            # switch-on times: phase 0 / 90 deg of the mains sine
UPC = [('power-up, mains phase 0', dict(ton=PH[0])), ('power-up, mains phase 90', dict(ton=PH[90])),
       ('power-up, ADJ caps +V +20 % / -V -20 %', dict(ca=47e-6 * 1.2, cb=47e-6 * 0.8)),
       ('power-up, ADJ caps +V -20 % / -V +20 %', dict(ca=47e-6 * 0.8, cb=47e-6 * 1.2)),
       ('power-up, mains -10 %', dict(kmains=0.9)), ('power-up, mains +10 %', dict(kmains=1.1)),
       ('power-up, reservoirs +V -20 % / -V +20 %', dict(kresa=0.8, kresb=1.2)),
       ('power-up, reservoirs +V +20 % / -V -20 %', dict(kresa=1.2, kresb=0.8)),
       ('power-up, 22 R inrush resistor (primary, bypassed at 0.3 s)', dict(rinr=22.0))]
DNC = [('mains-off at phase 0', dict(toffm=T0)), ('mains-off at phase 90', dict(toffm=T0 + 0.005)),
       ('mains-off, reservoirs +V -20 % / -V +20 %', dict(toffm=T0, kresa=0.8, kresb=1.2)),
       ('mains-off, reservoirs +V +20 % / -V -20 %', dict(toffm=T0, kresa=1.2, kresb=0.8)),
       ('+V rail lost (its secondary / bridge opens)', dict(tlosta=T0)),
       ('-V rail lost (its secondary / bridge opens)', dict(tlostb=T0)),
       ('+V crowbar', dict(tcrowa=T0)), ('-V crowbar', dict(tcrowb=T0)),
       ('+V conductor opens at the master', dict(tcoa=T0)), ('-V conductor opens at the master', dict(tcob=T0)),
       ('F1 (+V, left wing PTC) trips', dict(tptcp=T0)), ('F2 (-V, left wing PTC) trips', dict(tptcn=T0)),
       ('mains sag to -20 % for 0.2 s', dict(sag=0.2, tsag=T0, dsag=0.2))]
INC = [(f'mains interruption {int(d * 1e3)} ms' if d < 0.25 else f'mains interruption {d:g} s', d)
       for d in (0.01, 0.02, 0.05, 0.1, 0.3, 1.0)]
CONSOLE_SIDE = ('conductor', 'PTC')


def mk(var, name, p, tstop, a, tags=TAGS, up=False, tev=None, **kw):
    pp = dict(VAR[var]); pp.update(p)
    return dict(key=f'{var} {name}', var=var, name=name, p=pp, tstop=tstop, a=a, b=tstop, tags=tags, up=up,
                tev=(T0 if tev is None else tev), **kw)


def plan_up(vars_=('R2', 'R3', 'R5')):
    jobs = []
    for v in vars_:
        for n, p in UPC:
            if v != 'R2' and ('reservoirs' in n and 'phase' in n):
                continue
            if v == 'R5' and not any(s in n for s in ('phase 90', 'ADJ caps', 'reservoirs +V +20')):
                continue
            jobs.append(mk(v, n, p, 1.0, UPA, up=True, tev=0.0))
    return jobs


def plan_r1():
    jobs = []
    for n, p in [UPC[0], UPC[1], UPC[4], UPC[5]]:
        jobs.append(mk('R1', n, p, 1.0, UPA, up=True, tev=0.0))
    for r in (22.0, 47.0, 100.0):
        for n, p in [UPC[1], UPC[5]]:
            jobs.append(mk('R1', f'{n}, {r:g} R inrush resistor (bypassed 0.3 s)', dict(p, rinr=r), 1.0, UPA, up=True, tev=0.0))
    return jobs


def plan_down():
    jobs = []
    for v in ('R2', 'R3', 'R4', 'R5'):
        for n, p in DNC:
            cs = any(s in n for s in CONSOLE_SIDE)
            if v == 'R3' and cs:
                continue                         # the PSU cannot see these: R3 = R2 there (run for R2, R4)
            if v == 'R4' and not ('crowbar' in n or cs):
                continue                         # R4 differs from R3 only when an SCR fires
            if v == 'R5' and cs:
                continue
            jobs.append(mk(v, n, p, T0 + 0.8, T0 - 0.01))
    return jobs


def plan_intr():
    jobs = []
    for v in ('R2', 'R3', 'R5'):
        for n, dd in INC:
            jobs.append(mk(v, n, dict(toffm=T0, tback=T0 + dd), T0 + dd + (0.5 if dd < 0.05 else 0.8), T0 - 0.01))
    return jobs


def plan_tip():
    jobs = []
    for v, n, p, up in [('R2', *UPC[1], True), ('R3', *UPC[1], True), ('R2', *UPC[2], True), ('R3', *UPC[2], True),
                        ('R2', *DNC[0], False), ('R3', *DNC[0], False), ('R3', *DNC[3], False), ('R5', *DNC[3], False),
                        ('R3', *DNC[5], False), ('R5', *DNC[5], False), ('R3', *DNC[7], False), ('R4', *DNC[7], False),
                        ('R2', *DNC[9], False)]:
        if up:
            jobs.append(mk(v, n, p, 1.0, UPA, tags=('tp',), up=True, tev=0.0))
        else:
            jobs.append(mk(v, n, p, T0 + 0.8, T0 - 0.01, tags=('tp',)))
    return jobs


# ------------------------------------------------------------------------------------------------ om_rails.out rows
ROWX = re.compile(r'^\s*(?P<name>\S.*?)\s+(?P<st>up|ok|never up|ERROR|STALL \S+)\s+(?P<d>[\d.]+)\s+(?P<c>[\d.]+)\s+'
                  r'(?P<l>[\d.]+)\s+(?P<i>[\d.]+)\s+\[[^\]]*\]\*?\s*(?P<d28>[\d.]+)\s+(?P<c28>[\d.]+)\s+\|\s+'
                  r'(?P<gd>[\d.]+)\s+(?P<gc>[\d.]+)\s+(?P<gi>[\d.]+)(?P<rest>.*)$')
MLAB = {'beh vmin 0': 'beh0', 'beh vmin 3': 'beh3', 'beh SBOS094B swing typ, vmin 0': 'bds0',
        'beh SBOS094B swing typ, vmin 3': 'bds3', 'beh SBOS094B swing min, vmin 0': 'bdm0',
        'TI macro, patched (tip)': 'tip'}


def parse_rails(path=os.path.join(HERE, 'om_rails.out')):
    """{(section, model, row name): dict(d, c, l, d28, c28, gd, gc, d45, c45)} for sections 'neither', 'c2', 'group'"""
    res, sec, mod = {}, None, None
    for line in open(path):
        s = line.rstrip('\n')
        if s.startswith('=== (b)'):
            sec = 'neither'
        elif s.startswith('=== (c) 2c (local'):
            sec = 'c2'
        elif s.startswith('=== (d)'):
            sec = 'group'
        elif s.startswith('=== '):
            sec = None
        if sec is None:
            continue
        lab = s.strip().lstrip('-').strip()
        if lab in MLAB:
            mod = MLAB[lab]; continue
        m = ROWX.match(s)
        if m and mod:
            v = {k: float(m.group(k)) / 1e3 for k in ('d', 'c', 'l', 'd28', 'c28', 'gd', 'gc')}
            m45 = re.search(r'>4\.5V ([\d.]+) / ([\d.]+)', m.group('rest'))
            if m45:
                v['d45'], v['c45'] = float(m45.group(1)) / 1e3, float(m45.group(2)) / 1e3
            res[(sec, mod, m.group('name').strip())] = v
    return res


CMP = {  # my case -> om_rails rows (section, option prefix, names)
    'up': [('SMPS "neither": together', 'together'),
           ('SMPS "neither": one SMPS 10-300 ms late', ('SMPS B 10 ms late', 'SMPS B 30 ms late', 'SMPS B 100 ms late',
                                                         'SMPS B 300 ms late', 'SMPS A 100 ms late', 'SMPS A 300 ms late'))],
    'mains-off': [('SMPS "neither": mains-off, +V first 7-16 ms', ('mains-off, SMPS A 16 ms first', 'mains-off, SMPS A 7 ms first')),
                  ('SMPS "neither": mains-off, -V first / together', ('mains-off, SMPS B 7 ms first', 'mains-off, SMPS B 16 ms first', 'mains-off, together'))],
    '+V rail lost': [('SMPS "neither": SMPS A alone stops', 'SMPS A alone stops')],
    '-V rail lost': [('SMPS "neither": SMPS B alone stops', 'SMPS B alone stops')],
    '+V crowbar': [('SMPS "neither": +V crowbar', '+V crowbar')],
    '-V crowbar': [('SMPS "neither": -V crowbar', '-V crowbar')],
    '+V conductor': [('SMPS "neither": +V conductor opens', '+V conductor opens at the master')],
    '-V conductor': [('SMPS "neither": -V conductor opens', '-V conductor opens at the master')],
    'sag': [('SMPS "neither": 20 ms SMPS sag to 13.3 V', '20 ms SMPS sag to 13.3 V, both')],
    'interruption': [('SMPS "neither": mains off 100 ms (the +V unit drops at +87 ms, back at +0.6 s)',
                      'mains off 100 ms: +V unit drops at +87 ms, back at +0.6 s'),
                     ('SMPS "neither": mains off 0.15-0.3 s (both units drop; returns together or 100 ms apart)',
                      ('mains off 300 ms: both drop (+87 / +103 ms), back together at +0.8 s',
                       'mains off 300 ms, -V unit back 100 ms after +V', 'mains off 300 ms, +V unit back 100 ms after -V',
                       'mains off 150 ms, both back at +0.25 s (quick restart, partly charged console)'))],
    'F1': [('SMPS "neither": F1 (+V, left wing) trips, group G1 sub', 'F1 (+V, left wing) trips at 1.6 s')],
    'F2': [('SMPS "neither": F2 (-V, left wing) trips, group G1 sub', ('F2 (-V, left wing) trips at 1.6 s',
                                                                     'F2 trips, rptc 1 kohm (fully open)'))],
}


def cmp_lines(R, case):
    """the matching om_rails.out rows: as built ('neither') and 2b, per model"""
    if case == 'up' or case.startswith('power-up'):
        key = 'up'
    else:
        key = next((k for k in CMP if k != 'up' and k in case), None)
    if key is None:
        return []
    out = []
    grp = key in ('F1', 'F2')                      # group DUT columns of om_rails.out section (d)
    for title, names in CMP[key]:
        names = (names,) if isinstance(names, str) else names
        for opt, optname in (('as built', '"neither"'), ('2b', '2b (iii)')):
            if opt == '2b' and key == 'interruption':
                out.append('      om_rails 2b (iii) rows for interruptions: a dark console (om_track\'s 2b latch never '
                           'resets), not a result')
                continue
            cells = []
            for mod in ('beh0', 'beh3', 'bds0', 'bds3', 'bdm0', 'tip'):
                vals = []
                for nm in names:
                    for sec, nn in ((('group', f'{opt:9s} {nm}'),) if grp else
                                    (('neither', nm), ('c2', f'{opt:9s} {nm}'))):
                        if opt == '2b' and sec == 'neither':
                            continue
                        v = R.get((sec, mod, nn))
                        if v:
                            vals.append(dict(d=v['gd'], c=v['gc']) if grp else v)
                if vals:
                    cells.append(f'{mod} {rng([v["d"] for v in vals])} / {rng([v["c"] for v in vals])}')
            if cells:
                out.append(f'      om_rails {title.replace(chr(34) + "neither" + chr(34), optname)}: ' + '; '.join(cells))
    return out


def table(title, res, up, R=None, psu=True):
    print(f'\n-- {title}')
    print(HDR)
    for r in res:
        print(row(r['key'], r, up))
        if R is not None:
            for l in cmp_lines(R, r['name']):
                print(l)
    if psu:
        print('   PSU side (times from the event; "reg lost" = output first below 16.8 V; reg pk / J = pass-element '
              'peak power and energy over the window; Vin-Vout = largest input-output differential)')
        for r in res:
            print('   ' + psurow(r['key'], r))


NOTE = ('Peaks at the un-muted connectors (Sense node + 100 pF + 10K per leg), mV: master main L diff / CM per DRV135 model; '
        'leg = the worst single leg over the four models (what a TS input sees); ">2.8 V" / ">4.5 V" = the same peaks '
        '(range over the four models) taken only while both master VA rails are beyond +/-2.8 V (the TI macro\'s valid '
        'range) / +/-4.5 V (SBOS094B\'s minimum supply: the only window a datasheet backs); G1 sub = group G1\'s sub out '
        '(range over the four models; its windows on G1\'s own VA); imbal = largest |V+ + V-| on the master / group VA '
        'while either is above 2.5 V; * = converged only with looser tolerances (retry). The indented om_rails lines are '
        'om_rails.out\'s SMPS rows for the same event class (PSU option B as built, "neither", and 2b (iii)), diff / CM mV, '
        'range over that file\'s rows.')


# ------------------------------------------------------------------------------------------------ sections
def facts():
    print('\n=== (0) Assumptions, data-sheet facts and hand calculations (no simulation) ===')
    print(f'toroid: 230 V : 2 x 20 V 300 VA; no-load {V2NL} V (ratio {NRAT:.3f}); Rp 4.7 ohm, Rs 0.107 ohm each, '
          f'Lm {LM:g} H, leakage {LLK * 1e6:g} uH per secondary (k = {KC:.7f}), iron loss 33 kohm (1.6 W); source: Nuvotem '
          'Talema 300 VA 2 x 25 V data (RS 223-8207) scaled to 2 x 20 V; magnetising and leakage inductance are estimates')
    rs_eff = 0.107 + 2 * 4.7 / NRAT ** 2
    print(f'  per-secondary source resistance with both loaded: {rs_eff:.3f} ohm (Rs + 2 Rp / n^2); resistive regulation '
          f'at 7.5 A RMS {7.5 * rs_eff / V2NL * 100:.1f} % (hand)')
    for km in (0.9, 1.0, 1.1):
        vnl = V2NL * km * 2 ** 0.5 - 2 * 0.75
        print(f'  mains x{km}: reservoir no-load peak ~{vnl:.1f} V (hand: 21.5 V x {km} x 1.414 - 2 x 0.75 V)')
    print('LM1084 (TI SNVS037H, March 2024): abs. max input-output differential 29 V (LM1084-ADJ; p.4, 5.1); current '
          'limit 5.5 A min / 8.0 A typ at 5 V differential, 0.3 A min / 0.6 A typ at 25 V (p.6, 5.5); "Overload Recovery" '
          '(p.11, 6.3.3): with a large input-output differential the limited current may be too low to bring the output '
          'up and "it may be necessary to recycle the power". om_track models fig. 5-2 typ: 0.55 A at 25-30 V.')
    print('Console load (om_rails / spec section 27): 3.31 / 2.79 A typ (+V / -V), 2.77 A of it rail to rail above ~4 V of '
          'total supply; 4.54 A worst corner on +V; capacitance 9.0 mF per rail (om_rails console).')
    print('Hold-up and dissipation: see the (1) "prac" tables (simulated, R2).')


def prac():
    print('\n=== (1) Practical figures, R2 (no DUTs needed; steady state over 0.6-0.8 s = 10 mains cycles) ===')
    jobs = []
    for km in (0.9, 1.0, 1.1):
        for ld, rx in (('typ 3.31 / 2.79 A', dict()), ('4 A per rail', dict(rxa=17.0 / 0.69, rxb=17.0 / 1.21)),
                       ('4.54 / 2.79 A worst', dict(rxa=17.0 / 1.23))):
            p = dict(VAR['R2'], kmains=km, **rx)
            jobs.append(dict(key=f'R2 mains x{km} load {ld}', var='R2', name='steady', p=p, tstop=0.8, a=0.0, b=0.8,
                             tags=(), up=True, tev=0.0, full=True, steady=(0.6, 0.8)))
    # hold-up at 4 A: mains-off at phase 0 / 90, mains x0.9 and x1.0
    for km in (0.9, 1.0):
        for ph, toff in ((0, T0), (90, T0 + 0.005)):
            p = dict(VAR['R2'], kmains=km, toffm=toff, rxa=17.0 / 0.69, rxb=17.0 / 1.21)
            jobs.append(dict(key=f'R2 hold-up 4 A, mains x{km}, off at phase {ph}', var='R2', name='hold', p=p,
                             tstop=T0 + 0.25, a=T0 - 0.01, b=T0 + 0.25, tags=(), up=False, tev=toff, full=True))
            p = dict(VAR['R2'], kmains=km, toffm=toff)
            jobs.append(dict(key=f'R2 hold-up typ load, mains x{km}, off at phase {ph}', var='R2', name='hold', p=p,
                             tstop=T0 + 0.25, a=T0 - 0.01, b=T0 + 0.25, tags=(), up=False, tev=toff, full=True))
    # inrush (linear core: capacitor charging only)
    for ph in (0, 90):
        for r in (0.0, 22.0):
            p = dict(VAR['R2'], ton=PH[ph], rinr=r, kmains=1.1)
            jobs.append(dict(key=f'R2 inrush, mains x1.1, on at phase {ph}, rinr {r:g} ohm', var='R2', name='inrush', p=p,
                             tstop=0.3, a=0.0, b=0.3, tags=(), up=True, tev=0.0, full=True))
    res = runall(keepv_hold(jobs))
    print('\n-- steady state: reservoir min / mean / max (V), reservoir ripple current RMS (A, both capacitors of a rail), '
          'regulator mean current (A) and dissipation (W), primary RMS / peak (A), outputs (V)')
    for r in res:
        if r['name'] != 'steady':
            continue
        if 'err' in r:
            print(f'{r["key"]:44s} REJ {r["err"][:120]}'); continue
        s = r['st']
        va = 230 * r['p'].get('kmains', 1) * s['ipri']
        print(f'{r["key"]:44s} +V res {s["va"][0]:5.2f} / {s["va"][1]:5.2f} / {s["va"][2]:5.2f}  -V res {s["vb"][0]:5.2f} / '
              f'{s["vb"][1]:5.2f} / {s["vb"][2]:5.2f}  ripple I {s["icra"]:4.2f} / {s["icrb"]:4.2f} A  reg {s["ira"]:4.2f} / '
              f'{s["irb"]:4.2f} A {s["pa"]:5.1f} / {s["pb"]:5.1f} W  primary {s["ipri"]:5.3f} A rms ({va:4.0f} VA) pk '
              f'{s["ipk"]:5.2f} A  out {s["vout"][0]:+.3f} / {s["vout"][1]:+.3f}')
    print('\n-- hold-up after mains-off (R2, independent rails): time from the switch opening until each PSU output first '
          'falls 0.2 V below its value (regulation lost), and below 13.6 V (+V) / 14.3 V (-V) (the RAIL_OK thresholds, '
          'taken here at the PSU end of the cable); -V at the moment +V first falls below 4.5 V')
    for r in res:
        if r['name'] != 'hold':
            continue
        if 'err' in r:
            print(f'{r["key"]:52s} REJ'); continue
        a = r['arr']
        t = a['t'] - r['tev']
        f = lambda c: next((float(t[i]) * 1e3 for i in np.where(c & (t > 0))[0][:1]), float('nan'))
        k0 = (t > -0.008) & (t < 0)
        v0p, v0n = a['vp'][k0].mean(), a['vn'][k0].mean()
        k45 = np.where((a['vp'] < 4.5) & (t > 0))[0]
        vn45 = f'{a["vn"][k45[0]]:+.2f} V' if len(k45) else 'not reached'
        print(f'{r["key"]:52s} regulation lost (0.2 V below {v0p:.2f} / {v0n:.2f} V): +V {f(a["vp"] < v0p - 0.2):6.1f} ms, '
              f'-V {f(a["vn"] > v0n + 0.2):6.1f} ms;  RAIL_OK thresholds: +V<13.6 {f(a["vp"] < 13.6):6.1f}, '
              f'-V>-14.3 {f(-a["vn"] < 14.3):6.1f} ms;  -V when +V first < 4.5 V: {vn45}')
    print('\n-- switch-on inrush with the LINEAR core model (capacitor charging only; a toroid switched at a voltage '
          'zero also saturates: not modelled), mains x1.1')
    for r in res:
        if r['name'] != 'inrush':
            continue
        if 'err' in r:
            print(f'{r["key"]:52s} REJ'); continue
        ps = r['psu']
        print(f'{r["key"]:52s} primary peak {ps["ipri_pk"]:6.1f} A, +V reservoir current peak {ps["icra_pk"]:6.1f} A')


def keepv_hold(jobs):
    for j in jobs:
        if j['name'] == 'hold':
            j['keep'], j['keepv'] = 1, ('t', 'vp', 'vn')
    return jobs


def r1():
    print('\n=== (2) R1: the as-built LM1084-ADJ (fold-back) on the linear raw supply, power-up (0-1.0 s) ===')
    print(NOTE)
    res = runall(plan_r1())
    table('R1 power-up', res, True, psu=True)


def up(R):
    print('\n=== (3) Power-up (0-1.0 s), no output mute ===')
    print(NOTE)
    res = runall(plan_up())
    for v in ('R2', 'R3', 'R5'):
        table(VARTXT[v], [r for r in res if r['var'] == v], True, R)


def down(R):
    print(f'\n=== (4) Power-down and faults at {T0:g} s (window {T0 - 0.01:g} s to {T0 + 0.8:g} s), no output mute ===')
    print(NOTE)
    res = runall(plan_down())
    for v in ('R2', 'R3', 'R4', 'R5'):
        table(VARTXT[v], [r for r in res if r['var'] == v], False, R)


def intr(R):
    print(f'\n=== (5) Mains interruptions at {T0:g} s (the switch reopens and recloses at a mains zero crossing; window '
          f'from {T0 - 0.01:g} s to the end, 0.5-0.8 s after the return), no output mute ===')
    print(NOTE)
    print('om_rails\' SMPS rows for interruptions ("mains interruptions at 1.6 s", as built): every interruption that '
          'drops an LRS unit (> ~87 / 103 ms hold-up) gives the full one-rail step at the drop and again at the skewed '
          'return (0.5 s set-up time): 1.4-1.5 V diff, 2.2-4.3 V CM; see the cmp section.')
    res = runall(plan_intr())
    for v in ('R2', 'R3', 'R5'):
        table(VARTXT[v], [r for r in res if r['var'] == v], False, R)


def tip():
    print('\n=== (6) tip (TI DRV134 macro, patched by tipatch.py; not normalised for its +0.78 dB gain error), a subset ===')
    print('Columns as above, but only the tip copy (printed in the beh0 column; the other three columns are blank)')
    res = runall(plan_tip())
    print(f'{"case":58s} {"state":>14s} | tip main L diff / CM | leg | >2.8 V | >4.5 V | G1 sub diff / CM | G >4.5 V')
    for r in res:
        if 'err' in r:
            print(f'{r["key"]:58s} REJ {r["err"][:150]}'); continue
        m, g = r['m']['tp'], r['g']['tp']
        print(f'{r["key"]:58s} {state(r, r["up"]):>14s} | {mv(m["diff"])} / {mv(m["cm"])} | {mv(m["leg"])} | '
              f'{mv(m["d2.8"])} / {mv(m["c2.8"])} | {mv(m["d4.5"])} / {mv(m["c4.5"])} | {mv(g["diff"])} / {mv(g["cm"])} | '
              f'{mv(g["d4.5"])} / {mv(g["c4.5"])}{"*" if r["tries"] > 1 else ""}')


def r1b(R):
    print('\n=== (2b) R1 (LM1084) with a 47 R primary inrush resistor (bypassed at 0.3 s and left bypassed): restarts after '
          'long mains interruptions, a crowbar, mains-off; no output mute ===')
    print(NOTE)
    jobs = []
    for km in (1.0, 1.1):
        for n, dd in INC[4:]:
            jobs.append(mk('R1', f'{n}, mains x{km}, 47 R inrush (bypassed)', dict(rinr=47.0, kmains=km, toffm=T0,
                                                                                    tback=T0 + dd), T0 + dd + 0.8, T0 - 0.01))
        jobs.append(mk('R1', f'-V crowbar, mains x{km}, 47 R inrush (bypassed)', dict(rinr=47.0, kmains=km, tcrowb=T0),
                       T0 + 0.8, T0 - 0.01))
    jobs.append(mk('R1', 'mains-off at phase 0, 47 R inrush (bypassed)', dict(rinr=47.0, toffm=T0), T0 + 0.8, T0 - 0.01))
    res = runall(jobs)
    table('R1 + 47 R inrush resistor: interruptions, crowbar, mains-off', res, False, R)


def r5var(R):
    print('\n=== (8) R5 spreads: the tracking margin dtr (0.3 V in the tables above) and a slave offset eps; no output mute ===')
    print(NOTE)
    cases = [('power-up, mains phase 90', dict(ton=PH[90]), True), ('mains-off at phase 0', dict(toffm=T0), False),
             ('mains-off, reservoirs +V +20 % / -V -20 %', dict(toffm=T0, kresa=1.2, kresb=0.8), False),
             ('-V rail lost (its secondary / bridge opens)', dict(tlostb=T0), False)]
    vv = [('dtr 0.1 V', dict(dtr=0.1)), ('dtr 0.05 V', dict(dtr=0.05)), ('dtr 0.3 V, slave eps +30 mV', dict(eps=0.03)),
          ('dtr 0.3 V, slave eps -30 mV', dict(eps=-0.03))]
    jobs = []
    for vn, v in vv:
        for n, p, upc in cases:
            if upc:
                jobs.append(mk('R5', f'{n} [{vn}]', dict(p, **v), 1.0, UPA, up=True, tev=0.0))
            else:
                jobs.append(mk('R5', f'{n} [{vn}]', dict(p, **v), T0 + 0.8, T0 - 0.01))
    res = runall(jobs)
    table('R5 variants', res, None, None)


def cmp_section(R):
    print('\n=== (7) om_rails.out reference rows (PSU option B as built: two LRS-150-24; "neither" and 2b (iii)), diff / CM '
          'mV, range over that file\'s rows; models as labelled there ===')
    for case in ('up', 'mains-off', '+V rail lost', '-V rail lost', '+V crowbar', '-V crowbar', '+V conductor',
                 '-V conductor', 'sag', 'interruption', 'F1', 'F2'):
        print(f'  {case}:')
        for l in cmp_lines(R, case):
            print(l)
    print('  mains interruptions (as built, beh0-3 / tip): 100 ms (+V unit drops) 1533 / 4281 ; 1443 / 4108; 300 ms both '
          '1391 / 2251-2382 ; 1443 / 2214; skewed returns 1391 / 3981-4184 ; 1443 / 3921-3938; 2b: dark console '
          '(latch, not a result). om_rails.out "mains interruptions at 1.6 s".')
    print('  wing PTC (as built / 2b / 2c, beh0-beh3-tip): 1476-1624 / 2911-3248 mV at the group sub, master 0.1 / 0 '
          '(om_rails.out section (d)).')


if __name__ == '__main__':
    what = sys.argv[1:] or ['facts', 'prac', 'r1', 'r1b', 'up', 'down', 'intr', 'tip', 'r5var', 'cmp']
    R = parse_rails()
    t0 = time.time()
    print(f'om_linpsu.py run {time.strftime("%Y-%m-%d %H:%M")}; sections {", ".join(what)}; {JOBS} ngspice jobs at once')
    for w in what:
        {'facts': facts, 'prac': prac, 'r1': r1, 'up': lambda: up(R), 'down': lambda: down(R),
         'intr': lambda: intr(R), 'tip': tip, 'r1b': lambda: r1b(R), 'r5var': lambda: r5var(R),
         'cmp': lambda: cmp_section(R)}[w]()
        sys.stdout.flush()
    print(f'\n=== Run accounting (round-3 checks: no abort / "Timestep too small" / "singular matrix" / "doAnalyses" '
          f'message, time vector strictly increasing to tstop with no step above tmax, no zero padding, no .options '
          f'interp): {NRUN[0]} runs, {len(RETRIED)} good only after the retry (looser tolerances, tmax 20 us), '
          f'{len(REJECTED)} REJECTED')
    for r in RETRIED:
        print(f'  retried  {r["key"]}: {" / ".join(r["why"])[:200]}')
    for r in REJECTED:
        print(f'  REJECTED {r["key"]}: {" / ".join(r["why"])[:200]}')
    print(f'wall time {time.time() - t0:.0f} s')
