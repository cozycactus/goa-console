"""Phones output without a series relay contact (output-mute study, item "phones"): the master's headphone amplifier
(master v0.14 spec section 21, tools/gen_master.py HEADPHONES) at power-up, power-down, supply faults, plug shorts and
with programme while muted, for these output options:

  A    as built: K6 G6K-2F-Y in series (COM = jack PHJ, NO = PHO, NC = PHONESGND), 4K7 feedback tap at PHO, R_out 2R2
  B    K6 as a shunt only (jack wired to PHO, COM on the line, NC to PHONESGND, NO unused), tap still at PHO
  B2   the same shunt map, the 4K7 tap moved to the buffer side of R_out (the LME49600 output), R_out 2R2 ... 47R
  N    no relay at all (tap at PHO, 2R2): the reference for "neither" and for E
  C    output coupling capacitors (NP, after PHO, outside the loop) + a bleed resistor at the jack, no relay
  D    a PhotoMOS in series instead of the contact (AQV252G class: Ron, Coff, turn-on / turn-off delays)
  E    N on rails that track at the source (common start, matched ramps, released together, cross-triggered crowbar)
  F1   no relay; the phones amplifier's own rails (after C3 / C4) switched off together by the mute control, with
       bleeders (an idealised FET pair: what disconnecting both phones rails at once would do)
  F1s  the same with one FET and one Schottky per rail and no bleeders (the Schottky stops the amplifier's local rail
       from emptying into a collapsed bus through the FET's body diode; the amplifiers' own current empties both)

Circuit per side (both sides modelled; they share +/-VP): CRS follower 100R build-out - RV6 A10K - 2.2u film + 100K
(+ 22p) - OPA1612 (100p from its output to its - input) - LME49600 - R_out (R130 / R134) - PHO; 4K7 from the tap,
2K2 + 33u NP to GNDA (DC gain 1, RV8); BAV199 from the jack line to +/-VA; cans 32R (16R, 300R) + 220 pF.
Rails: +/-VBUS behavioural (ramps, falls, a crowbar to the SCR's ~0.9 V, a dip); +/-VP = 2R2 + 1000u (R3 / R4,
C3 / C4) and 2 x (10u + 100n) per rail at the amplifiers; +/-VA = 1R + 470u (for the clamps).
Mute control as om_drv.py (sim/mute.cir reduced): RAIL_OK = +V > 13.6 V and -V < -14.3 V, relays energised 2.8 s
later, released at once; NO opens 8.5 ms and NC closes 9.5 ms after the release (spec section 8's worst case).

Models (every result says which):
  beh  OPA1612 = om_drv.OA (10 MHz single pole, output clamped to the rails - 0.4 V, +55 mA limit, input offset vos
       standing for Vos + IB x 100K: RV8's 6 mV typical / 25 mV worst); LME49600 = LMEB below (SNAS422E: unity gain,
       200R input, input-output clamp past ~3.3 V, swing VCC-1.4 / VEE+1.5 V at light load with 6R / 16R more at load
       (the table's 100 mA figures), +/-490 mA limit (table; p. 12 says ~450 mA), IQ 7.3 mA; no thermal shutdown).
  ti   TI's OPA161x model for the op-amp (git-ignored, sim/review/master/models) + the same LMEB. TI's model clamps
       the input common mode to (V-)+2 V .. (V+)-2 V (SBOS450C p. 5), so with a dead rail it follows that limit.
  vmin 0: amplifier output stages active at any supply (pessimistic, as sim/review/relays/drv134_pwr.cir); 4.5: off
       below 4.5 V total (optimistic). Neither the OPA1612 nor the LME49600 is specified below 4.5 V total, nor the
       OPA1612 with its inputs within 2 V of a rail: one-rail-fault levels are model estimates (bench item).
       TI's macro does not converge (ngspice 46) while a supply ramps up from 0 V, so power-up runs are beh only; its
       fault runs can take minutes each (OM_TIMEOUT, s per attempt, default 240).

usage: python3 sim/review/output_mute/om_phones.py [all|normal|up|down|muted|shorts|track|fet|ti|k6win] [workers]
       (stability with the tap moved: om_phones_stab.py)
       -> prints the tables (om_phones.out = 'all'); raw files in raw/om_phones_*
"""
import os, re, sys, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from om_drv import OA, M, HAVE_TI          # the behavioural op-amp of the DRV135 decks, TI's model folder
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
HAVE_OPA_TI = os.path.exists(os.path.join(M, 'OPA161x.LIB'))

LMEB = """.subckt LMEB in out vcc vee
* LME49600 (SNAS422E), BW pin open: unity buffer, 200R internal input resistor, input-output clamp past ~3.3 V
* (p. 12: diodes conduct beyond the 3 V absolute maximum), swing VCC-1.4 / VEE+1.5 V at 10 mA plus 6R sourcing /
* 16R sinking (the table's 100 mA figures at +/-15 V), output current limit +/-490 mA typ (table, p. 4), IQ 7.3 mA.
* vmin > 0: output stage off while VCC-VEE is under vmin. No thermal shutdown (dissipation is reported instead).
Rin in n1 200
Cin n1 0 3p
Bcl n1 out I=0.05*(max(V(n1)-V(out)-3.3,0)+min(V(n1)-V(out)+3.3,0))
Bmid mid 0 V=(V(vcc)+V(vee))/2
Bhi hi 0 V=max(V(vcc)-1.4,V(mid))
Blo lo 0 V=min(V(vee)+1.5,V(mid))
By y 0 V=max(min(V(n1),V(hi)),V(lo))
Bon son 0 V=({vmin} > 0 ? 0.5*(1+tanh((V(vcc)-V(vee)-{vmin})/0.1)) : 1)
Bro ro 0 V=16-10*0.5*(1+tanh((V(y)-V(out))/0.01))
Biv iv 0 V=V(son)*{ilme}*tanh((V(y)-V(out))/(V(ro)*{ilme}))
Bo 0 out I=V(iv)
Bsp vcc 0 I=7.3m*V(son)*max(0,tanh((V(vcc)-V(vee))/1))+max(V(iv),0)
Bsn 0 vee I=7.3m*V(son)*max(0,tanh((V(vcc)-V(vee))/1))+max(-V(iv),0)
.ends"""

OPX_BEH = """.subckt OPX p n o vp vn vos=0
XA p n o vp vn OA h={hop} vos={vos} ilim=55m
* quiescent current 3.6 mA per channel (SBOS450C)
Bq vp vn I=3.6m*max(0,tanh((V(vp)-V(vn))/1))
.ends"""

OPX_TI = """.include {M}/OPA161x.LIB
.subckt OPX p n o vp vn vos=0
* TI pin order IN+ IN- VCC VEE OUT; the model has its own Vos / IB (no extra offset)
X1 p n vp vn o OPA161x
.ends"""

# ---- output options
OPTS = {
    'A':  dict(map='series', tap='pho', rout=2.2),
    'B':  dict(map='shunt', tap='pho', rout=2.2),
    'B2': dict(map='shunt', tap='buf', rout=22),
    'N':  dict(map='none', tap='pho', rout=2.2),
    'C':  dict(map='cap', tap='pho', rout=2.2),
    'D':  dict(map='ssr', tap='pho', rout=2.2),
    'F1': dict(map='none', tap='pho', rout=2.2, fet=1),
    'F1s': dict(map='none', tap='pho', rout=2.2, fet=2),
}

DEF = dict(tdp=0, tdn=0, rupp=0.18, rupn=0.18, tpp=100, tpn=100, fallp=0.068, falln=0.068, flp=0, fln=0,
           dip=0, tdip=100, ddip=0.02,
           vsig=0, fsig=1000, tsig=0, pot=1.0,
           trel=9.5e-3, tno=8.5e-3, hold=0, mute=0, rc=0.075,
           vosl=6e-3, vosr=-6e-3, hop=0.4, ilme=0.49, vmin=0,
           rl=32, cl=220e-12, rshl=1e9, rshr=1e9,
           cout=1000e-6, rbleed=1e3,
           ron=0.1, coff=200e-12, ton=1.1e-3, toff=0.25e-3, rbd=10e3,
           tfon=1e-3, fskew=0, rblf=470, roffet=1e6)


def law(th):
    return 0.30 * th if th <= 0.5 else 0.15 + 1.70 * (th - 0.5)


def side(s, o, q):
    """One side (s = 'l' or 'r'): RV6, input network, composite, R_out, tap, output map, clamps, cans."""
    x = law(q['pot'])
    tap = f'buf{s}' if o['tap'] == 'buf' else f'pho{s}'
    vos = q['vosl'] if s == 'l' else q['vosr']
    L = [f'VS{s} src{s} 0 DC 0 AC 0 SIN(0 {{vsig}} {{fsig}} {{tsig}})',
         f'RCRS{s} src{s} crsb{s} 100',
         f'RPT{s} crsb{s} phw{s} {10e3 * (1 - x) + 0.01}',
         f'RPB{s} phw{s} 0 {10e3 * x + 0.01}',
         f'CIN{s} phw{s} in{s} 2.2u', f'RIN{s} in{s} 0 100k', f'C22{s} in{s} 0 22p',
         f'XOP{s} in{s} n{s} drv{s} vpl vnl OPX vos={vos}',
         f'C146{s} drv{s} n{s} 100p',
         f'XLM{s} drv{s} buf{s} vpl vnl LMEB',
         f'ROUT{s} buf{s} pho{s} {o["rout"]}',
         f'RFB{s} {tap} n{s} 4.7k', f'RG{s} n{s} g{s} 2.2k', f'CG{s} g{s} 0 33u']
    m = o['map']
    if m == 'series':
        L += [f'SNO{s} pho{s} phj{s} noc 0 SWC', f'SNC{s} phj{s} 0 ncc 0 SWC']
    elif m == 'shunt':
        L += [f'RW{s} pho{s} phj{s} 1m', f'SNC{s} phj{s} 0 ncc 0 SWC']
    elif m == 'none':
        L += [f'RW{s} pho{s} phj{s} 1m']
    elif m == 'cap':
        L += [f'CO{s} pho{s} co{s} {{cout}}', f'RCO{s} co{s} phj{s} 0.05', f'RBL{s} phj{s} 0 {{rbleed}}']
    elif m == 'ssr':
        L += [f'BSR{s} pho{s} phj{s} I=(V(pho{s})-V(phj{s}))*(max(V(ssf),0)/{{ron}}+1e-9)', f'COF{s} pho{s} phj{s} {{coff}}',
              f'RBD{s} phj{s} 0 {{rbd}}']
    L += [f'DCP{s} phj{s} vap DBAV', f'DCN{s} van phj{s} DBAV',
          f'RL{s} phj{s} 0 {{rl}}', f'CL{s} phj{s} 0 {{cl}}', f'RSH{s} phj{s} 0 {{rsh{s}}}']
    return L


def deck(model, opt, p, ctl):
    o = dict(OPTS[opt]); o.update({k: p.pop(k) for k in ('rout',) if k in p})
    q = dict(DEF); q.update(p)
    par = ' '.join(f'{k}={v}' for k, v in q.items())
    opx = OPX_TI.format(M=M) if model == 'ti' else OPX_BEH
    fet = o.get('fet', 0)
    if fet:
        if fet == 2:
            sw = """* F1s: one FET (50 mR on) and one Schottky per rail; no bleeders (the amplifiers' own current empties the rails)
BFP vpp fpm I=(V(vpp)-V(fpm))*(max(V(fsp),0)*20+1/{roffet})
DFP fpm vpl DSCH
BFN fnm vpn I=(V(fnm)-V(vpn))*(max(V(fsn),0)*20+1/{roffet})
DFN vnl fnm DSCH
.model DSCH D(IS=5e-6 N=1.05 RS=0.05 CJO=50p)"""
        else:
            sw = """* F1: the phones amplifier's own rails switched together by the mute control (ideal FETs, 50 mR on), bleeders when off
BFP vpp vpl I=(V(vpp)-V(vpl))*(max(V(fsp),0)*20+1/{roffet})
BFN vnl vpn I=(V(vnl)-V(vpn))*(max(V(fsn),0)*20+1/{roffet})
BBP vpl 0 I=V(vpl)*max(1-V(fsp),0)/{rblf}
BBN vnl 0 I=V(vnl)*max(1-V(fsn),0)/{rblf}"""
        rails = sw + """
REF1 en tf1a 50
TF1 tf1a 0 tf1b 0 Z0=50 TD={max(fskew,1e-9)}
RTF1 tf1b 0 50
BFSD fsd 0 V=0.5*(1+tanh((V(en)-0.5)/0.02))
BFSP0 0 fsp I=(V(fsd)-V(fsp))/(2e-5+({tfon}/3-2e-5)*0.5*(1+tanh((V(fsd)-V(fsp))/0.01)))
CFSP fsp 0 1
BFSE fse 0 V=0.5*(1+tanh((2*V(tf1b)-0.5)/0.02))
BFSN0 0 fsn I=(V(fse)-V(fsn))/(2e-5+({tfon}/3-2e-5)*0.5*(1+tanh((V(fse)-V(fsn))/0.01)))
CFSN fsn 0 1"""
    else:
        rails = 'RFP vpp vpl 1m\nRFN vnl vpn 1m'
    return f"""* om_phones.py deck: master phones, option {opt} ({o}), model {model}
.param {par}
{OA}
{LMEB}
{opx}
* ---- rails at the bus: ramp from td over rup; fall from tp over fall to the floor fl (crowbar ~0.9 V); dip to +/-12 V
BVP vbp 0 V=(17*max(0,min(1,(time-{{tdp}})/{{rupp}}))-(17-{{flp}})*max(0,min(1,(time-{{tpp}})/{{fallp}})))*(1-{{dip}}*(5/17)*u(time-{{tdip}})*u({{tdip}}+{{ddip}}-time))
BVN vbn 0 V=-(17*max(0,min(1,(time-{{tdn}})/{{rupn}}))-(17-{{fln}})*max(0,min(1,(time-{{tpn}})/{{falln}})))*(1-{{dip}}*(5/17)*u(time-{{tdip}})*u({{tdip}}+{{ddip}}-time))
* +/-VA (1R + 470u, the master's audio load) for the BAV199 jack-line clamps
RAP vbp vap 1
CAP vap 0 470u
RLAP vap 0 120
RAN vbn van 1
CAN van 0 470u
RLAN van 0 120
* +/-VP: R3 / R4 2R2 2512, C3 / C4 1000u
R3 vbp vpp 2.2
C3 vpp c3e 1000u
RC3 c3e 0 0.03
R4 vbn vpn 2.2
C4 vpn c4e 1000u
RC4 c4e 0 0.03
{rails}
* local decoupling at the two LME49600s: 2 x (10u NP + 100n) per rail
CLP vpl 0 20.2u
CLN vnl 0 20.2u
* ---- both sides
{chr(10).join(side('l', o, q))}
{chr(10).join(side('r', o, q))}
.model SWC SW(RON={{rc}} ROFF=1e9 VT=0.5 VH=0.1)
.model DBAV D(IS=2e-9 N=1.8 RS=0.8 CJO=2p)
* ---- mute control: RAIL_OK, 2.8 s timer (starts elapsed in a DC operating point), release at once; contact delays
BOK ok 0 V=0.25*(1+tanh((V(vbp)-13.6)/0.02))*(1+tanh((-14.3-V(vbn))/0.02))
BTM 0 tm I=V(ok)*(1/2.8)*0.5*(1-tanh((V(tm)-1.2)/0.01)) - (1-V(ok))*1000*V(tm)
CTM tm 0 1
RTM tm 0 1e9
BEN en 0 V=(1-{{mute}})*max({{hold}}, 0.25*(1+tanh((V(tm)-1)/0.002))*(1+tanh((V(ok)-0.5)/0.05)))
REN1 en ta1 50
T1 ta1 0 tb1 0 Z0=50 TD={{tno}}
RT1 tb1 0 50
REN2 en ta2 50
T2 ta2 0 tb2 0 Z0=50 TD={{trel}}
RT2 tb2 0 50
BNO noc 0 V=2*V(tb1)
BNC ncc 0 V=(1-V(en))*(1-2*V(tb2))
* PhotoMOS state: on 0.5 ton after en rises then tau ton/4; off 0.5 toff after en falls then tau toff/4
REN3 en ta3 50
T3 ta3 0 tb3 0 Z0=50 TD={{ton/2}}
RT3 tb3 0 50
REN4 en ta4 50
T4 ta4 0 tb4 0 Z0=50 TD={{toff/2}}
RT4 tb4 0 50
BSS sraw 0 V=min(0.5*(1+tanh((2*V(tb3)-0.5)/0.02)),0.5*(1+tanh((2*V(tb4)-0.5)/0.02)))
BSF 0 ssf I=(V(sraw)-V(ssf))/({{toff}}/4+({{ton}}-{{toff}})/4*0.5*(1+tanh((V(sraw)-V(ssf))/0.01)))
CSF ssf 0 1
.options reltol=1e-4 abstol=1e-10 vntol=1e-7 method=gear cshunt=1e-12
{ctl}
.end
"""


COLS = ('t', 'vbp', 'vbn', 'vpp', 'vpn', 'vpl', 'vnl', 'en', 'ncc', 'ssf', 'fsp',
        'bufl', 'phol', 'phjl', 'ivl', 'bufr', 'phor', 'phjr', 'ivr')
VECS = ('v(vbp) v(vbn) v(vpp) v(vpn) v(vpl) v(vnl) v(en) v(ncc) v(ssf) {fsp} '
        'v(bufl) v(phol) v(phjl) v(xlml.iv) v(bufr) v(phor) v(phjr) v(xlmr.iv)')
_N = [0]


RELAX = ['', '.options reltol=1e-3 abstol=1e-9 vntol=1e-6 gmin=1e-11 itl4=200\n',
         '.options reltol=3e-3 abstol=1e-8 vntol=1e-5 gmin=1e-10 itl4=500 method=trap\n']


def run(model, opt, p, tstop, tstep, tmax=None, tstart=0.0, uic=True, tag='x', timeout=None):
    """One transient; on a failure or a timeout it is retried with looser tolerances (the relaxed runs are flagged)."""
    p = dict(p)
    timeout = timeout or float(os.environ.get('OM_TIMEOUT', 240))     # per attempt, s (TI runs on a loaded machine: raise it)
    _N[0] += 1
    base = os.path.join(RAW, f'om_phones_{tag}_{os.getpid()}_{_N[0]}')
    out, cir = base + '.txt', base + '.cir'
    vecs = VECS.format(fsp='v(fsp)' if OPTS[opt].get('fet') else 'v(en)')
    # a DC start (faults, programme): guide the operating point to the playing state (or muted)
    en0 = 0 if p.get('mute') else 1
    ns = ('' if uic else f'.nodeset v(tm)=1.3 v(ok)=1 v(en)={en0} v(fsp)={en0} v(fsn)={en0} v(ssf)={en0} v(sraw)={en0} '
          'v(vpl)=16.9 v(vnl)=-16.9 v(vpp)=16.9 v(vpn)=-16.9 v(vap)=16.8 v(van)=-16.8\n')
    err = ''
    k0 = 1 if (model == 'ti' or OPTS[opt].get('fet')) else 0
    for k, rx in enumerate(RELAX[k0:]):
        if os.path.exists(out): os.unlink(out)
        ctl = ns + rx + f""".control
set noaskquit
set wr_singlescale
tran {tstep} {tstop} {tstart} {tmax or tstep}{' uic' if uic else ''}
wrdata {out} {vecs}
quit
.endc"""
        open(cir, 'w').write(deck(model, opt, dict(p), ctl))
        try:
            r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=timeout)
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            log = 'TIMEOUT'
        if os.path.exists(out):
            d = np.loadtxt(out)
            if d.ndim == 2 and d[-1, 0] >= tstop * 0.999:
                os.unlink(out)                  # keep the deck, not the 10-30 MB of data
                res = {c: d[:, i] for i, c in enumerate(COLS)}
                res['relaxed'] = k + k0
                return res
            err = f'stopped at {d[-1, 0] if d.ndim == 2 else "?"} s'
        else:
            err = 'no output'
        err += ' | ' + log[-300:].replace('\n', ' ')
    raise RuntimeError(f'{tag}: {err}')


TRAP = getattr(np, 'trapezoid', None) or getattr(np, 'trapz')


def win(d, a, b):
    m = (d['t'] >= a) & (d['t'] <= b)
    return {k: v[m] for k, v in d.items() if isinstance(v, np.ndarray)}


def pk(x):
    return float(np.max(np.abs(x))) if len(x) else float('nan')


def tabove(w, key, thr):
    """Total time the waveform spends above |thr| (s), on a non-uniform time grid."""
    t = w['t']; x = np.abs(w[key]) > thr
    if len(t) < 2: return 0.0
    dt = np.diff(t)
    return float(np.sum(dt[x[:-1]]))


def lme_stress(w, q, opt, rout):
    """Per side: LME49600 output current peak / mean, its dissipation, R_out dissipation (time averages over w)."""
    t = w['t']; T = t[-1] - t[0]
    out = {}
    for s in 'lr':
        i = w[f'iv{s}']; vb = w[f'buf{s}']
        plme = np.where(i > 0, (w['vpl'] - vb) * i, (vb - w['vnl']) * (-i)) + 7.3e-3 * (w['vpl'] - w['vnl'])
        pro = (w[f'buf{s}'] - w[f'pho{s}']) ** 2 / rout
        avg = lambda x: float(TRAP(x, t) / T) if T > 0 else float(x[-1])
        out[s] = dict(ipk=pk(i), iavg=avg(i), irms=float(np.sqrt(max(avg(i ** 2), 0))), plme=avg(plme), prout=avg(pro))
    pr3 = (w['vbp'] - w['vpp']) ** 2 / 2.2; pr4 = (w['vbn'] - w['vpn']) ** 2 / 2.2
    avg = lambda x: float(TRAP(x, t) / T) if T > 0 else float(x[-1])
    out['pr3'] = avg(pr3); out['pr4'] = avg(pr4)
    return out


def unmute_time(d):
    k = np.where(np.diff((d['en'] > 0.5).astype(int)) > 0)[0]
    return float(d['t'][k[0]]) if len(k) else None


def dbu_pk(l):
    return 0.7746 * 10 ** (l / 20) * np.sqrt(2)


# =====================================================================================================================
# jobs: each returns a small dict (run in worker processes)

def job_up(model, opt, name, p, rl, vmin, tstop):
    q = dict(p, rl=rl, vmin=vmin)
    d = run(model, opt, q, tstop=tstop, tstep=100e-6, tmax=200e-6, tag=f'up_{opt}')
    k = np.where(d['en'] > 0.02)[0]
    tu = float(d['t'][k[0]]) if len(k) else None          # the release of the mute starts (en leaves 0)
    res = dict(tu=tu, rx=d.get('relaxed', 0))
    rout = q.get('rout', OPTS[opt]['rout'])
    end_mute = (tu - 0.001) if tu else d['t'][-1]
    w = win(d, 0, end_mute)
    res['cans'] = max(pk(w['phjl']), pk(w['phjr']))
    res['t10'] = max(tabove(w, 'phjl', 0.01), tabove(w, 'phjr', 0.01))
    res['t100'] = max(tabove(w, 'phjl', 0.1), tabove(w, 'phjr', 0.1))
    res['pho'] = max(pk(w['phol']), pk(w['phor']))
    st = lme_stress(w, q, opt, rout)
    res['ilme'] = max(st['l']['ipk'], st['r']['ipk'])
    # worst 10 ms mean LME dissipation while muted
    res['plme10'] = 0.0
    if len(w['t']) > 10:
        for a in np.arange(0, end_mute - 0.01, 0.005):
            ww = win(w, a, a + 0.01)
            if len(ww['t']) > 3:
                s2 = lme_stress(ww, q, opt, rout)
                res['plme10'] = max(res['plme10'], s2['l']['plme'], s2['r']['plme'])
    if tu:
        a, b = win(d, tu - 0.003, tu - 0.001), win(d, tu, min(tu + 0.3, d['t'][-1]))
        res['step'] = max(pk(b['phjl'] - np.mean(a['phjl'])), pk(b['phjr'] - np.mean(a['phjr'])))
        e = win(d, min(tu + 0.25, d['t'][-1] - 0.05), min(tu + 0.3, d['t'][-1]))
        res['step_set'] = max(abs(np.mean(e['phjl']) - np.mean(a['phjl'])), abs(np.mean(e['phjr']) - np.mean(a['phjr'])))
        res['pho_at'] = max(abs(np.mean(a['phol'])), abs(np.mean(a['phor'])))
    else:
        res['step'] = res['step_set'] = None
    return res


def job_dn(model, opt, name, p, rl, vmin, tf=0.05, tstop=0.55):
    q = dict(p, rl=rl, vmin=vmin, tdp=-1, tdn=-1)
    d = run(model, opt, q, tstop=tstop, tstep=50e-6, tmax=100e-6, uic=False, tag=f'dn_{opt}')
    rout = q.get('rout', OPTS[opt]['rout'])
    pre = win(d, tf - 0.01, tf - 1e-4)
    p0 = {s: float(np.mean(pre[f'phj{s}'])) for s in 'lr'}
    w = win(d, tf, tstop)
    for s in 'lr': w[f'dj{s}'] = w[f'phj{s}'] - p0[s]
    res = dict(pre=max(abs(p0['l']), abs(p0['r'])), cans=max(pk(w['djl']), pk(w['djr'])), rx=d.get('relaxed', 0))
    big = np.where((np.abs(w['djl']) > 0.01) | (np.abs(w['djr']) > 0.01))[0]
    res['first10'] = (w['t'][big[0]] - tf) * 1e3 if len(big) else None
    res['t10'] = max(tabove(w, 'djl', 0.01), tabove(w, 'djr', 0.01))
    res['t100'] = max(tabove(w, 'djl', 0.1), tabove(w, 'djr', 0.1))
    e = win(d, tstop - 0.02, tstop)
    res['end'] = max(abs(np.mean(e['phjl'])), abs(np.mean(e['phjr'])))
    res['pho_end'] = max(abs(np.mean(e['phol'])), abs(np.mean(e['phor'])))
    st = lme_stress(e, q, opt, rout)
    res['ilme_end'] = max(abs(st['l']['iavg']), abs(st['r']['iavg']))
    res['plme_end'] = max(st['l']['plme'], st['r']['plme'])
    res['prout_end'] = max(st['l']['prout'], st['r']['prout'])
    sw = lme_stress(w, q, opt, rout)
    res['ilme_pk'] = max(sw['l']['ipk'], sw['r']['ipk'])
    k = np.where(np.diff((d['en'] > 0.5).astype(int)) < 0)[0]
    res['t_rel'] = (d['t'][k[0]] - tf) * 1e3 if len(k) else None
    res['vpl_end'], res['vnl_end'] = float(np.mean(e['vpl'])), float(np.mean(e['vnl']))
    return res


def job_prog(model, opt, name, p, f, lv, rl, mute, tf=0.0):
    """Programme at CRS (dBu) with the PHONES pot at the top; muted or playing; DC start with both rails up."""
    vs = dbu_pk(lv)
    per = 1 / f
    t0 = 0.03; n = 12 if f >= 500 else 6
    tstop = t0 + 0.05 + n * per
    q = dict(p, tdp=-1, tdn=-1, vsig=vs, fsig=f, tsig=t0, rl=rl, mute=mute)
    d = run(model, opt, q, tstop=tstop, tstep=per / 200, tmax=per / 200, uic=False, tag=f'prog_{opt}')
    rout = q.get('rout', OPTS[opt]['rout'])
    w = win(d, tstop - 4 * per, tstop)
    st = lme_stress(w, q, opt, rout)
    res = dict(st=st, rx=d.get('relaxed', 0), cans_l=pk(w['phjl']), cans_r=pk(w['phjr']), cansrms_l=float(np.sqrt(np.mean(w['phjl'] ** 2))),
               buf_l=pk(w['bufl']), vpl=float(np.min(w['vpl'])), vnl=float(np.max(w['vnl'])))
    return res


def job_ac(model, opt, p, rl, muted=False):
    """Gain CRS -> jack at 20 Hz / 1 kHz / 20 kHz (pot at the top) and Zout at the jack (source quiet, cans removed)."""
    q = dict(DEF); q.update(p); q.update(tdp=-1, tdn=-1, rl=rl, hold=0 if muted else 1, mute=1 if muted else 0)
    _N[0] += 1
    base = os.path.join(RAW, f'om_phones_ac_{opt}_{os.getpid()}_{_N[0]}')
    fg, fz = base + '_g.txt', base + '_z.txt'
    ctl = f""".control
set noaskquit
set wr_singlescale
op
ac dec 40 5 100k
wrdata {fg} v(phjl) v(srcl)
alter @VSL[acmag] = 0
alter @IZL[acmag] = 1
alter @RLL[resistance] = 1e9
ac dec 40 5 100k
wrdata {fz} v(phjl)
quit
.endc"""
    txt = deck(model, opt, dict((k, v) for k, v in q.items() if k in DEF or k == 'rout'), ctl)
    txt = txt.replace('VSl srcl 0 DC 0 AC 0', 'VSL srcl 0 DC 0 AC 1').replace('RLl phjl', 'RLL phjl')
    txt = txt.replace('.model SWC', 'IZL 0 phjl DC 0 AC 0\n.model SWC')
    # ngspice's SW keeps an open state in AC here: the contacts become fixed resistors in their intended state
    on = lambda closed: '{rc}' if closed else '1e9'
    txt = re.sub(r'^SNO(\w) (\S+) (\S+) noc 0 SWC$', lambda m: f'RNO{m.group(1)} {m.group(2)} {m.group(3)} {on(not muted)}', txt, flags=re.M)
    txt = re.sub(r'^SNC(\w) (\S+) (\S+) ncc 0 SWC$', lambda m: f'RNC{m.group(1)} {m.group(2)} {m.group(3)} {on(muted)}', txt, flags=re.M)
    open(base + '.cir', 'w').write(txt)
    r = subprocess.run(['ngspice', '-b', base + '.cir'], capture_output=True, text=True, cwd=HERE, timeout=600)
    if not os.path.exists(fz): raise RuntimeError('ac: no output\n' + (r.stdout + r.stderr)[-1500:])
    g = np.loadtxt(fg); z = np.loadtxt(fz)
    f = g[:, 0]; H = (g[:, 1] + 1j * g[:, 2]) / (g[:, 3] + 1j * g[:, 4] + 1e-30)
    Z = z[:, 1] + 1j * z[:, 2]
    os.unlink(fg); os.unlink(fz)
    at = lambda arr, fx: complex(np.interp(np.log(fx), np.log(f), arr.real), np.interp(np.log(fx), np.log(f), arr.imag))
    gain = {fx: 20 * np.log10(abs(at(H, fx))) for fx in (20, 1000, 20000)}
    zout = {fx: abs(at(Z, fx)) for fx in (20, 1000, 20000)}
    # -3 dB corner relative to 1 kHz
    gdb = 20 * np.log10(np.abs(H)); ref = gain[1000]
    lo = f[(gdb < ref - 3) & (f < 1000)]
    return dict(gain=gain, zout=zout, f3=float(lo.max()) if len(lo) else None)


def _call(a):
    fn, args = a
    try:
        return fn(*args)
    except Exception as e:
        return dict(err=str(e)[:400])


def pmap(jobs, nw):
    with ProcessPoolExecutor(max_workers=nw) as ex:
        return list(ex.map(_call, jobs))


# =====================================================================================================================
# tables

def fmt(x, unit='mV', w=8):
    if x is None: return f'{"-":>{w}s}'
    if unit == 'mV':
        return f'{x * 1e3:{w}.1f}' if x < 9.9995 else f'{x * 1e3:{w}.0f}'
    return f'{x:{w}.3g}'


OPT_ROWS_NORMAL = [('A', {}, 'as built: series K6, tap PHO, 2R2'), ('B', {}, 'shunt K6, tap PHO, 2R2'),
                   ('B2', dict(rout=2.2), 'shunt, tap BUF, R_out 2R2'), ('B2', dict(rout=4.7), 'shunt, tap BUF, R_out 4R7'),
                   ('B2', dict(rout=10), 'shunt, tap BUF, R_out 10R'), ('B2', dict(rout=22), 'shunt, tap BUF, R_out 22R'),
                   ('B2', dict(rout=47), 'shunt, tap BUF, R_out 47R'),
                   ('C', dict(cout=470e-6), 'C 470u NP after PHO + 1K bleed'), ('C', dict(cout=1000e-6), 'C 1000u'),
                   ('C', dict(cout=2200e-6), 'C 2200u'),
                   ('D', dict(ron=0.08), 'PhotoMOS AQV252G, Ron 0.08 typ'), ('D', dict(ron=0.12), 'PhotoMOS, Ron 0.12 max'),
                   ('F1', {}, 'F1 rail switch (no change in the path)')]


def t_normal(nw):
    print('\n=== Normal operation (beh, AC about the operating point, PHONES at the top, relays / switches closed) ===')
    print('gain CRS -> jack (dB; the composite is +9.9 dB), loss into the cans re no load, Zout at the jack (ohm), '
          'LF -3 dB corner into 32R (Hz)')
    jobs = []
    for opt, p, _ in OPT_ROWS_NORMAL:
        for rl in (1e9, 300, 32, 16):
            jobs.append((job_ac, ('beh', opt, p, rl)))
    res = pmap(jobs, nw)
    print(f'{"option":42s} {"open 1k":>8s} {"300R":>7s} {"32R":>7s} {"16R":>7s} {"32R 20Hz":>9s} {"16R 20Hz":>9s} {"Zout 20":>8s} {"1k":>7s} {"20k":>7s} {"f-3dB 32R":>9s}')
    k = 0
    for opt, p, nm in OPT_ROWS_NORMAL:
        r = res[k:k + 4]; k += 4
        if any('err' in x for x in r):
            print(f'{nm:42s} ERROR {[x.get("err") for x in r if "err" in x][0][:200]}'); continue
        g0 = r[0]['gain'][1000]
        f3 = f'{r[2]["f3"]:9.1f}' if r[2]["f3"] else '      < 5'
        print(f'{nm:42s} {g0:8.2f} {r[1]["gain"][1000] - g0:7.2f} {r[2]["gain"][1000] - g0:7.2f} {r[3]["gain"][1000] - g0:7.2f} '
              f'{r[2]["gain"][20] - g0:9.2f} {r[3]["gain"][20] - g0:9.2f} {r[0]["zout"][20]:8.3f} {r[0]["zout"][1000]:7.3f} {r[0]["zout"][20000]:7.3f} '
              + f3)
    # PhotoMOS off: feedthrough of programme through Coff while muted (10K bleed at the jack as well)
    jobs = [(job_ac, ('beh', 'D', dict(coff=c), rl, m)) for c in (200e-12, 850e-12) for rl in (32, 300) for m in (False, True)]
    res = pmap(jobs, nw)
    print('PhotoMOS open (muted), programme feedthrough re the playing level (dB): Coff 200 pF (AQV252G at 0 V) / 850 pF (TLP3547)')
    k = 0
    for c in (200e-12, 850e-12):
        for rl in (32, 300):
            on, off = res[k], res[k + 1]; k += 2
            if 'err' in on or 'err' in off: print('  ERROR', (on.get('err') or off.get('err'))[:200]); continue
            print(f'  Coff {c * 1e12:4.0f} pF into {rl:4.0f}R: 1 kHz {off["gain"][1000] - on["gain"][1000]:7.1f} dB, '
                  f'20 kHz {off["gain"][20000] - on["gain"][20000]:7.1f} dB')


UP = [('both rails together', dict()),
      ('-V 10 ms late', dict(tdn=0.010)), ('-V 30 ms late', dict(tdn=0.030)), ('-V 100 ms late', dict(tdn=0.100)),
      ('-V 300 ms late', dict(tdn=0.300)), ('+V 100 ms late', dict(tdp=0.100)), ('+V 300 ms late', dict(tdp=0.300))]
UP_OPTS = [('N', {}, 'N  no relay'), ('A', {}, 'A  series K6 (as built)'), ('B', {}, 'B  shunt, tap PHO'),
           ('B2', dict(rout=2.2), 'B2 shunt, tap BUF, 2R2'), ('B2', dict(rout=10), 'B2 shunt, tap BUF, 10R'),
           ('B2', dict(rout=22), 'B2 shunt, tap BUF, 22R'), ('B2', dict(rout=47), 'B2 shunt, tap BUF, 47R'),
           ('C', dict(cout=1000e-6), 'C  1000u NP + 1K'), ('D', {}, 'D  PhotoMOS series'), ('F1', {}, 'F1 phones rails switched'),
           ('F1s', {}, 'F1s rails: FET + Schottky')]


def t_up(nw, model='beh', vmins=(0, 4.5), rls=(32,), opts=None, cases=None):
    for vmin in vmins:
        for rl in rls:
            print(f'\n=== Power-up, no programme, {model}, vmin {vmin} V, cans {rl}R: muted window (0 .. un-mute) and the step at un-mute ===')
            print('cans = peak at the jack while muted (mV); t>10mV / t>100mV = time the jack spends above (ms); '
                  'LME pk = peak LME49600 current (mA); P10 = worst 10 ms mean LME dissipation (W); step = peak jack change in the '
                  '0.3 s after un-mute (mV; for a shunt contact it includes a sub-ms spike at the opening instant whose size '
                  'depends on the time step: 2R2 6.5-31 mV, 10R 4.6-5.1, 22R 3.6-4.2 at 200 / 20 us); settled = the DC step '
                  '0.25-0.3 s later; for N / C there is no un-mute: the whole run counts')
            jobs, names = [], []
            for nm, cp in (cases or UP):
                for opt, op_, onm in (opts or UP_OPTS):
                    relay = opt in ('A', 'B', 'B2', 'D', 'F1', 'F1s')
                    jobs.append((job_up, (model, opt, nm, dict(cp, **op_), rl, vmin, 3.5 if relay else 1.2)))
                    names.append((nm, onm))
            res = pmap(jobs, nw)
            print(f'{"case":20s} {"option":30s} {"cans":>8s} {"t>10mV":>7s} {"t>100mV":>8s} {"LME pk":>7s} {"P10 W":>6s} {"step":>8s} {"settled":>8s}')
            for (nm, onm), r in zip(names, res):
                if 'err' in r: print(f'{nm:20s} {onm:30s} ERROR {r["err"][:150]}'); continue
                onm = onm + ('*' if r.get('rx') else '')
                print(f'{nm:20s} {onm:30s} {fmt(r["cans"])} {r["t10"] * 1e3:7.1f} {r["t100"] * 1e3:8.1f} {r["ilme"] * 1e3:7.1f} '
                      f'{r["plme10"]:6.2f} {fmt(r["step"])} {fmt(r.get("step_set"))}')


DOWN = [('mains-off, +V falls 30 ms first', dict(tpp=0.05, tpn=0.08)),
        ('mains-off, -V falls 30 ms first', dict(tpn=0.05, tpp=0.08)),
        ('mains-off, both, +V 0.288 / -V 0.243 V/ms', dict(tpp=0.05, tpn=0.05, fallp=17 / 288, falln=17 / 243)),
        ('-V crowbar (1 ms to -0.9 V), +V stays', dict(tpn=0.05, falln=1e-3, fln=0.9)),
        ('+V crowbar (1 ms to +0.9 V), -V stays', dict(tpp=0.05, fallp=1e-3, flp=0.9)),
        ('-V lost by its load (68 ms, to +0.45 V)', dict(tpn=0.05, fln=-0.45)),
        ('+V lost by its load (68 ms, to -0.45 V)', dict(tpp=0.05, flp=-0.45)),
        ('20 ms dip to +/-12 V', dict(dip=1, tdip=0.05))]
DN_OPTS = UP_OPTS + [('D', dict(toff=1e-3, ton=5e-3, coff=850e-12, ron=0.05), 'D  PhotoMOS, 1 ms off (TLP3547)')]


def t_down(nw, model='beh', vmins=(0,), rls=(32,), opts=None, cases=None, tstop=0.55):
    for vmin in vmins:
        for rl in rls:
            print(f'\n=== Power-down and faults at t0, playing before (relays closed), no programme, {model}, vmin {vmin} V, cans {rl}R ===')
            print('cans = peak change at the jack after t0 (mV, re its level before: the ~6 mV offset); first = first change > 10 mV '
                  '(ms after t0); t>10mV / t>100mV = time the change exceeds (ms); '
                  f'end = |jack| {tstop - 0.05:.2f} s after t0 (mV: a standing fault level); LME end = its mean current then (mA); '
                  'P_LME / P_Rout then (W); rel = relay / switch release (ms after t0)')
            jobs, names = [], []
            for nm, cp in (cases or DOWN):
                for opt, op_, onm in (opts or DN_OPTS):
                    jobs.append((job_dn, (model, opt, nm, dict(cp, **op_), rl, vmin, 0.05, tstop)))
                    names.append((nm, onm))
            res = pmap(jobs, nw)
            print(f'{"case":42s} {"option":34s} {"cans":>8s} {"first":>6s} {"t>10mV":>7s} {"t>100mV":>8s} {"end":>8s} {"LME end":>8s} {"P_LME":>6s} {"P_Rout":>6s} {"rel":>6s}')
            for (nm, onm), r in zip(names, res):
                if 'err' in r: print(f'{nm:42s} {onm:34s} ERROR {r["err"][:150]}'); continue
                fst = f'{r["first10"]:6.1f}' if r['first10'] is not None else ' never'
                rel = f'{r["t_rel"]:6.1f}' if r['t_rel'] is not None else '     -'
                onm = onm + ('*' if r.get('rx') else '')
                print(f'{nm:42s} {onm:34s} {fmt(r["cans"])} {fst} {r["t10"] * 1e3:7.1f} {r["t100"] * 1e3:8.1f} '
                      f'{fmt(r["end"])} {r["ilme_end"] * 1e3:8.1f} {r["plme_end"]:6.2f} {r["prout_end"]:6.3f} {rel}')


def t_muted(nw, model='beh'):
    print(f'\n=== Programme while muted (both rails up, relay released: the 2.8 s of every power-up, a re-arm after a dip, '
          f'a failed coil), {model}, PHONES at the top, 32R cans, 1 kHz ===')
    print('per side worst: LME49600 peak / rms current, its mean dissipation, R_out dissipation; residual at the jack '
          '(through the closed NC contact, 75 mR); the shunt options only (A disconnects, N / C / F1 have no mute)')
    rows = [('B', {}, 'B  shunt, tap PHO, 2R2'), ('B2', dict(rout=2.2), 'B2 2R2'), ('B2', dict(rout=4.7), 'B2 4R7'),
            ('B2', dict(rout=10), 'B2 10R'), ('B2', dict(rout=22), 'B2 22R'), ('B2', dict(rout=47), 'B2 47R'),
            ('A', {}, 'A  series (reference)')]
    lvls = (-100, 0, 10, 20)
    jobs, names = [], []
    for opt, op_, onm in rows:
        for lv in lvls:
            jobs.append((job_prog, (model, opt, onm, dict(op_, vsig=0) if lv < -50 else op_, 1000, lv if lv > -50 else -200, 32, 1)))
            names.append((onm, lv))
    res = pmap(jobs, nw)
    print(f'{"option":24s} {"CRS":>8s} {"I pk mA":>8s} {"I rms":>7s} {"P_LME W":>8s} {"P_Rout W":>9s} {"P_R3/R4 W":>10s} {"jack pk mV":>11s}')
    for (onm, lv), r in zip(names, res):
        if 'err' in r: print(f'{onm:24s} ERROR {r["err"][:150]}'); continue
        st = r['st']; s = max(('l', 'r'), key=lambda k: st[k]['plme'])
        lvs = 'silence' if lv < -50 else f'{lv:+d} dBu'
        print(f'{onm:24s} {lvs:>8s} {st[s]["ipk"] * 1e3:8.1f} {st[s]["irms"] * 1e3:7.1f} {st[s]["plme"]:8.2f} {st[s]["prout"]:9.3f} '
              f'{max(st["pr3"], st["pr4"]):10.3f} {max(r["cans_l"], r["cans_r"]) * 1e3:11.2f}')


def t_shorts(nw, model='beh'):
    print(f'\n=== Plug shorts while playing (relays closed), {model}, PHONES at the top: a TS (mono) plug grounds the ring '
          f'(R side); both sides shorted; offsets vos = Vos + IB x 100K at the input ===')
    print('worst side: LME49600 mean / peak current, mean dissipation; R_out; the +/-VP feed resistors R3 / R4 (2R2 2512, 1.5 W); '
          'the L level into 32R with a TS plug (dB re no plug)')
    rows = [('A', {}, 'A / B / N / D (tap at PHO, 2R2)'), ('B2', dict(rout=2.2), 'B2 2R2'), ('B2', dict(rout=4.7), 'B2 4R7'),
            ('B2', dict(rout=10), 'B2 10R'), ('B2', dict(rout=22), 'B2 22R'), ('B2', dict(rout=47), 'B2 47R'),
            ('C', dict(cout=1000e-6), 'C 1000u')]
    cases = [('TS plug, silence, vos 6 mV', dict(rshr=0.05), -200, dict(vosr=6e-3)),
             ('TS plug, silence, vos 25 mV', dict(rshr=0.05), -200, dict(vosr=25e-3)),
             ('TS plug, 0 dBu at CRS', dict(rshr=0.05), 0, {}),
             ('TS plug, +10 dBu at CRS', dict(rshr=0.05), 10, {}),
             ('both shorted, silence, vos +/-25 mV', dict(rshl=0.05, rshr=0.05), -200, dict(vosl=25e-3, vosr=25e-3)),
             ('both shorted, 0 dBu at CRS', dict(rshl=0.05, rshr=0.05), 0, {}),
             ('both shorted, +10 dBu at CRS', dict(rshl=0.05, rshr=0.05), 10, {})]
    jobs, names = [], []
    for opt, op_, onm in rows:
        for cn, cp, lv, extra in cases:
            jobs.append((job_prog, (model, opt, onm, dict(op_, **cp, **extra), 1000, lv, 32, 0)))
            names.append((onm, cn))
        jobs.append((job_prog, (model, opt, onm, dict(op_), 1000, 0, 32, 0)))       # no plug, the L reference
        names.append((onm, 'ref'))
    res = pmap(jobs, nw)
    print(f'{"option":34s} {"case":36s} {"I avg mA":>9s} {"I pk mA":>8s} {"P_LME W":>8s} {"P_Rout W":>9s} {"P_R3/R4 W":>10s} {"L dB":>6s}')
    k = 0
    for opt, op_, onm in rows:
        ref = res[k + len(cases)]
        for i, (cn, cp, lv, extra) in enumerate(cases):
            r = res[k + i]
            if 'err' in r: print(f'{onm:34s} {cn:36s} ERROR {r["err"][:120]}'); continue
            st = r['st']; s = max(('l', 'r'), key=lambda x: st[x]['plme'])
            ldb = 20 * np.log10(r['cansrms_l'] / ref['cansrms_l']) if lv > -50 and 'TS' in cn and 'err' not in ref else float('nan')
            print(f'{onm:34s} {cn:36s} {st[s]["iavg"] * 1e3:9.1f} {st[s]["ipk"] * 1e3:8.1f} {st[s]["plme"]:8.2f} '
                  f'{st[s]["prout"]:9.3f} {max(st["pr3"], st["pr4"]):10.3f} {ldb:6.2f}')
        k += len(cases) + 1


TRACK = [('up: common start, ramps equal', dict()),
         ('up: common start, -V ramp 2 % slower (ADJ caps sorted)', dict(rupn=0.18 * 1.02)),
         ('up: common start, -V ramp 5 % slower', dict(rupn=0.18 * 1.05)),
         ('up: common start, -V ramp 20 % slower (47u +/-20 %)', dict(rupn=0.18 * 1.2)),
         ('up: common start, -V ramp 40 % slower', dict(rupn=0.18 * 1.4)),
         ('up: -V 1 ms late, ramps equal', dict(tdn=1e-3)),
         ('up: -V 3 ms late, ramps equal', dict(tdn=3e-3)),
         ('up: fast common ramp 20 ms, -V 0.5 ms late', dict(rupp=0.02, rupn=0.02, tdn=0.5e-3)),
         ('down: both released together, +V 0.288 / -V 0.243 V/ms', dict(tpp=0.05, tpn=0.05, fallp=17 / 288, falln=17 / 243)),
         ('down: both together, equal rates 0.25 V/ms', dict(tpp=0.05, tpn=0.05)),
         ('down: -V crowbar 1 ms, +V switched off 0.1 ms later, falls by its load', dict(tpn=0.05, falln=1e-3, fln=0.9, tpp=0.0501, fallp=17 / 288)),
         ('down: -V crowbar 1 ms, +V crowbarred 0.2 ms later (cross-triggered)', dict(tpn=0.05, falln=1e-3, fln=0.9, tpp=0.0502, fallp=1e-3, flp=0.9)),
         ('down: +V crowbar 1 ms, -V crowbarred 0.2 ms later (cross-triggered)', dict(tpp=0.05, fallp=1e-3, flp=0.9, tpn=0.0502, falln=1e-3, fln=0.9)),
         ('down: -V lost by its load, +V switched off 1 ms later', dict(tpn=0.05, falln=17 / 243, tpp=0.051, fallp=17 / 288))]


def t_track(nw, model='beh', vmins=(0, 4.5)):
    for vmin in vmins:
        print(f'\n=== E: no relay (N), rails tracking at the source, {model}, vmin {vmin} V, cans 32R ===')
        print('cans = peak at the jack (mV); t>10mV / t>100mV (ms); end = |jack| at the end (mV)')
        jobs, names = [], []
        for nm, cp in TRACK:
            if nm.startswith('up'):
                jobs.append((job_up, (model, 'N', nm, cp, 32, vmin, 1.2)))
            else:
                jobs.append((job_dn, (model, 'N', nm, cp, 32, vmin)))
            names.append(nm)
        res = pmap(jobs, nw)
        print(f'{"case":72s} {"cans":>8s} {"t>10mV":>7s} {"t>100mV":>8s} {"end":>8s}')
        for nm, r in zip(names, res):
            if 'err' in r: print(f'{nm:72s} ERROR {r["err"][:150]}'); continue
            print(f'{nm:72s} {fmt(r["cans"])} {r["t10"] * 1e3:7.1f} {r["t100"] * 1e3:8.1f} {fmt(r.get("end"))}')


def t_fet(nw, model='beh'):
    print(f'\n=== F1 / F1s detail, {model}, cans 32R: the click when the switches close 2.8 s after power-up, against the '
          f'turn-on ramp of the switch drive and the skew between the +V and -V switches ===')
    rows = [('1 ms ramp, no skew', dict()), ('1 ms ramp, -V switch 0.1 ms late', dict(fskew=1e-4)),
            ('1 ms ramp, -V switch 1 ms late', dict(fskew=1e-3)), ('10 ms ramp, no skew', dict(tfon=1e-2)),
            ('10 ms ramp, -V switch 2 ms late', dict(tfon=1e-2, fskew=2e-3)), ('30 ms ramp, no skew', dict(tfon=3e-2)),
            ('30 ms ramp, -V switch 5 ms late', dict(tfon=3e-2, fskew=5e-3))]
    jobs, names = [], []
    for vmin in (0, 4.5):
        for opt in ('F1', 'F1s'):
            for nm, cp in rows:
                jobs.append((job_up, (model, opt, nm, cp, 32, vmin, 3.5)))
                names.append((vmin, opt, nm))
    res = pmap(jobs, nw)
    print(f'{"vmin":>5s} {"option":6s} {"drive":36s} {"step at switch-on (mV)":>24s}')
    for (vmin, opt, nm), r in zip(names, res):
        if 'err' in r: print(f'{vmin:5.1f} {opt:6s} {nm:36s} ERROR {r["err"][:150]}'); continue
        print(f'{vmin:5.1f} {opt:6s} {nm:36s} {fmt(r["step"], w=24)}')


def job_k6win(model, name, cp):
    """The no-relay waveform up to the moment the as-built K6's NO contact opens (8.5 ms after RAIL_OK falls): until
    then A and N are the same circuit (a 75 mR contact instead of a 1 mR wire), so this is what K6 lets through."""
    q = dict(cp, rl=32, vmin=0, tdp=-1, tdn=-1)
    d = run(model, 'N', q, tstop=0.15, tstep=50e-6, tmax=100e-6 if model == 'beh' else 50e-6, uic=False, tag=f'k6win_{model}')
    tf = 0.05
    k = np.where(np.diff((d['en'] > 0.5).astype(int)) < 0)[0]
    trel = float(d['t'][k[0]]); topen = trel + 8.5e-3
    pre = win(d, tf - 0.01, tf - 1e-4)
    w = win(d, tf, topen)
    for s in 'lr': w[f'd{s}'] = w[f'phj{s}'] - float(np.mean(pre[f'phj{s}']))
    big = np.where((np.abs(w['dl']) > 0.01) | (np.abs(w['dr']) > 0.01))[0]
    return dict(rx=d.get('relaxed', 0), trel=(trel - tf) * 1e3, topen=(topen - tf) * 1e3, pk=max(pk(w['dl']), pk(w['dr'])),
                first=(w['t'][big[0]] - tf) * 1e3 if len(big) else None,
                t10=max(tabove(w, 'dl', 0.01), tabove(w, 'dr', 0.01)), t100=max(tabove(w, 'dl', 0.1), tabove(w, 'dr', 0.1)))


def t_k6win(nw):
    print('\n=== What the as-built K6 lets through in a one-rail crowbar: the no-relay jack waveform (32R, vmin 0) until K6\'s NO '
          'opens 8.5 ms after RAIL_OK falls (spec section 8 worst case) ===')
    cases = [('-V crowbar (1 ms to -0.9 V)', dict(tpn=0.05, falln=1e-3, fln=0.9)),
             ('+V crowbar (1 ms to +0.9 V)', dict(tpp=0.05, fallp=1e-3, flp=0.9))]
    models = ['beh'] + (['ti'] if HAVE_OPA_TI else [])
    jobs = [(job_k6win, (m, nm, cp)) for m in models for nm, cp in cases]
    res = pmap(jobs, nw)
    print(f'{"model":6s} {"case":30s} {"RAIL_OK ms":>10s} {"K6 open ms":>10s} {"first >10mV ms":>14s} {"peak mV":>8s} {"t>10mV ms":>9s} {"t>100mV ms":>10s}')
    for (m, nm), r in zip([(m, nm) for m in models for nm, _ in cases], res):
        if 'err' in r: print(f'{m:6s} {nm:30s} ERROR {r["err"][:150]}'); continue
        fst = f'{r["first"]:14.2f}' if r['first'] is not None else f'{"never":>14s}'
        print(f'{m + ("*" if r.get("rx") and m != "ti" else ""):6s} {nm:30s} {r["trel"]:10.2f} {r["topen"]:10.2f} {fst} {r["pk"] * 1e3:8.0f} '
              f'{r["t10"] * 1e3:9.2f} {r["t100"] * 1e3:10.2f}')


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    nw = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    print('om_phones.py: master phones output options (see the docstring). Option names ending in * ran with looser '
          'tolerances (reltol 1e-3 or 3e-3): F1 / F1s always, the others only after the default run failed; TI-model '
          'runs use reltol 1e-3 throughout.')
    if what in ('normal', 'all'): t_normal(nw)
    if what in ('up', 'all'):
        t_up(nw)
        t_up(nw, vmins=(0,), rls=(300,), opts=[o for o in UP_OPTS if o[2] in ('N  no relay', 'A  series K6 (as built)', 'B2 shunt, tap BUF, 22R',
                                                                          'C  1000u NP + 1K', 'D  PhotoMOS series')],
             cases=[c for c in UP if c[0] in ('both rails together', '-V 30 ms late', '-V 300 ms late', '+V 100 ms late')])
    if what in ('down', 'all'):
        t_down(nw)
        t_down(nw, rls=(300,), opts=[o for o in DN_OPTS if o[0] in ('N', 'C', 'B2')],
               cases=[c for c in DOWN if 'crowbar' in c[0] or 'lost' in c[0]])
        t_down(nw, vmins=(4.5,), opts=[o for o in DN_OPTS if o[2] in ('N  no relay', 'A  series K6 (as built)', 'B2 shunt, tap BUF, 22R',
                                                                    'C  1000u NP + 1K', 'D  PhotoMOS series', 'F1 phones rails switched',
                                                                    'F1s rails: FET + Schottky')])
    if what in ('muted', 'all'): t_muted(nw)
    if what in ('shorts', 'all'): t_shorts(nw)
    if what in ('track', 'all'): t_track(nw)
    if what in ('fet', 'all'): t_fet(nw)
    if what in ('ti', 'all'):
        if not HAVE_OPA_TI: print("\n(TI's OPA161x.LIB not found: the 'ti' runs are skipped)")
        else:
            # F1 / F1s are left out: TI's macro does not converge on the floating rails once their switches open
            sub = [o for o in DN_OPTS if o[2] in ('N  no relay', 'A  series K6 (as built)', 'B2 shunt, tap BUF, 22R',
                                                  'C  1000u NP + 1K', 'D  PhotoMOS series')]
            # power-up is not run on TI's model: its OPA161x macro stops converging (ngspice 46) once a supply ramps up from 0 V
            t_down(nw, model='ti', opts=sub, cases=[c for c in DOWN if 'crowbar' in c[0] or 'lost' in c[0]], tstop=0.15)
    if what in ('k6win', 'ti', 'all'): t_k6win(nw)
