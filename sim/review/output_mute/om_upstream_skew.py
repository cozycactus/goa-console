"""Upstream op-amps with RAIL SKEW and ONE-RAIL FAULTS, and a RANDOM-SIGN offset population, at the master's outputs
(output-mute study, round 3, item "upstream3"). Built on om_upstream.py (its deck, run checks and measures are imported,
nothing there is changed by this file).

Why: om_upstream.py moves both rails together. With one supply late at power-up (the two LRS-150-24 start up to 500 ms
apart, psu_spec.md) or one rail lost while playing, every OPA1612 runs with its inputs outside the input common-mode
range ((V-) + 2 V to (V+) - 2 V, SBOS450C Table 6.4 p. 5) and its output at a swing limit; the AC couplers charge to
those levels (the master's insert return 33u x 48K = 1.55 s, C111 33u x (1M || 100K) = 3.0 s at the C/R source, the
strip's PRE coupler 100u x 47K = 4.7 s) and pass the decay to the outputs. What is left when the output mute releases
(2.8 s after RAIL_OK) is the un-mute step of every output-side mute: as built (series G6K), option 1 (shunt contacts),
option 4 (series PhotoMOS: the same closing instant within ~2 ms, so the same residual here) and option 1 + input mute.

Sections (python3 sim/review/output_mute/om_upstream_skew.py [all|ticheck|diag|skew|timer|pop|lost] [workers]):
  ticheck  TI's OPA161x macro (git-ignored, sim/review/master/models) with one rail absent, DC operating points: a
           follower, the x3.14 post-amp and the inverting summer with their inputs at 0 V, against this file's OPS
           model in its two modes. Tells which way TI's macro goes outside the CM range.
  diag     the chain's node voltages through a 300 ms skew (where the residual comes from).
  skew     power-up, one rail 10 / 100 / 300 ms late (+V first or -V first); configurations none / as built (series) /
           option 1 (shunt) / option 1 + input mute (ladder B 'pre', om_inmute timing); op-amp models below.
  lost     from a settled console, one rail lost (falls at 0.25 V/ms, the LRS stops) or crowbarred (to 0 V in 1 ms)
           while playing, back after 0.3 / 1.0 s (0.18 s ramp); the release 2.8 s after RAIL_OK returns.
  timer    the release time each output needs: series contact = the time from which the open Sense-node difference
           stays within 1 mV of its final value (the worst skews, cm1 v3 / opu v3); option 1 = runs released at T.
  pop      random-sign IB / IOS / VOS population (rails together): unit responses of every op-amp in the chain (strip,
           sub, return, master) simulated once per configuration (series, shunt), then 2000 draws of 24 strips + 4 subs
           + 8 stereo returns + the master summed waveform by waveform (the chain is linear in the offsets once powered:
           checked against om_upstream's coherent run), the step at the release taken per draw.
  om_upstream_skew.out (round 3) = two invocations of this file version: 'all' stopped by hand during 'timer' (its
  ticheck, diag and skew tables kept; 35 of its 130 skew runs rejected, all CM-limited runs in the first ~20 ms of the
  ramp, where cm1 / cm2 latch: their side decision uses (V(p)+V(n))/2, which a follower's own output drives), then
  'timer,pop'. The 'lost' section was written but not run in round 3 (time); 1 + input mute is not in 'pop'.

Models (every number says which):
  OPS (cm1 / cm2): om_upstream's behavioural OPA1612 (OPU: 10 MHz, swing to 0.6 V of the rails, 40 mA, IB / VOS with
    the supply) plus the input common-mode range (V-) + cml .. (V+) - cmh (2 V / 2 V, SBOS450C Table 6.4 p. 5), the
    input stage fading out over cmw = 0.5 V beyond each limit. What a real OPA1612 does outside that range is not
    specified; two brackets:
      cm1  "no output phase reversal" (SBOS450C 8.1, p. 13): outside the range the input stage is off and the output is
           driven to the swing limit on the side of the violated limit (inputs below (V-) + 2 V: output low); IB fades
           with the input stage. With one rail absent every output then sits ~0.6 V from 0 V towards the live rail.
      cm2  TI's macro (OPA161x.LIB: V_VCM_MIN = VEE + 2, V_VCM_MAX = VCC - 2): the inputs are clamped into the range,
           so a follower's output follows the CM limit (+/-2 V from the absent rail) and an inverting stage's virtual
           earth sits at the limit.
    opu = om_upstream's OPU (no CM limit), the round-2 reference. vmin 3 / 0 as om_upstream (output stages off below
    3 V of supply / driving at any supply). DRV135 = om_drv.DRV_BEH (block diagram, no CM limit; its own skew term is
    round 1's, om_drv / om_track).
  Absent rail: pulled to the wrong polarity by the console's load until the SS54 reverse diode (D1 / D2) and the
    parts' substrate diodes clamp it: parked at -/+0.45 V in proportion to the live rail (om_inmute's '-V lost' case).
  Offsets: 'typ' = om_upstream's (60 nA into every input, VOS +0.1 mV, coherent in all 24 strips), 'zero' = none (the
    saturation term alone).
  Configurations: none (no output mute), series (as built / option 4; phones: K6 series = option D), shunt (option 1;
    phones unmuted), 1+im (option 1 + input mute: ladder B 1K + 1K 'pre' at U5A / U23A / U26A, MMBFJ112 as om_upstream's
    JMOD; NC opens 3.7 ms after MUTE_GO (coil 0.7 ms + 3 ms, om_inmute), gates released 24 ms after MUTE_GO with
    Rrel 47K x Cg 47n = 2.2 ms; phones: input ladder only).
  Population: IB per unit N(mu, sigma) clipped at +/-250 nA, two sign assumptions: S0 zero mean, sigma 75 nA (|IB| typ
    60 nA as the mean magnitude); S1 mean +60 nA into the pins (TI's typical curves, Figs 22-23, and TI's model),
    sigma 60 nA. IOS N(0, 31 nA) clipped at 175 nA (IB+ = IB + IOS/2, IB- = IB - IOS/2); VOS N(0, 125 uV) clipped at
    500 uV; OPA1656 (U21A) VOS N(0, 0.63 mV) clipped at 1 mV. Strip front end (receiver, gain, HPF, EQ) not modelled
    (the round-2 checker: +11 % per strip).

Run checks: om_upstream.run() (round 3): no abort message, the raw time vector reaches tstop without holes, no
.options interp; one retry with a 4x finer step; rejected runs print REJ and are counted at the end.
"""
import os, re, sys, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import om_upstream as U

OPS = """.subckt OPS p n o vp vn ibp=60n ibn=60n vos=0 v1=1.5 v2=4.5 h=0.6 ilim=40m iq=3.6m cml=2 cmh=2
* om_upstream's OPU + the input common-mode range (cml / cmh from the rails, fade cmw); cmode 1: no phase reversal
* (outside the range the output goes to the swing limit on the side of the violated limit), 2: TI's macro (inputs
* clamped into the range). OPA1612: cml = cmh = 2 V (SBOS450C Table 6.4); OPA1656 (U21A): cml 0, cmh 2.25 V
* (SBOS901C: (V-) to (V+) - 2.25 V)
Bon on 0 V=max(0,min(1,(V(vp)-V(vn)-{v1})/({v2}-{v1})))
Bf f 0 V=V(on)*V(on)*(3-2*V(on))
Bmid mid 0 V=(V(vp)+V(vn))/2
Bcm cm 0 V=(V(p)+V(n))/2
Bkl kl 0 V=max(0,min(1,(V(cm)-V(vn)-{cml}+{cmw})/{cmw}))
Bkh kh 0 V=max(0,min(1,(V(vp)-{cmh}+{cmw}-V(cm))/{cmw}))
Bk k 0 V=V(kl)*V(kh)
Bip p 0 I={ibp}*V(f)*({cmode} == 1 ? V(k) : 1)
Bin n 0 I={ibn}*V(f)*({cmode} == 1 ? V(k) : 1)
Bpc pc 0 V=max(min(V(p),max(V(vp)-{cmh},V(mid))),min(V(vn)+{cml},V(mid)))
Bnc nc 0 V=max(min(V(n),max(V(vp)-{cmh},V(mid))),min(V(vn)+{cml},V(mid)))
B1 0 y I=1e-3*({cmode} == 1 ? V(k)*(V(p)-V(n)+{vos}*V(f))+(1-V(k))*tanh((V(cm)-V(mid))/0.05) : V(pc)-V(nc)+{vos}*V(f))
Ry y 0 1e8
Cy y 0 15.9p
Blo lo 0 V=min(V(vn)+{h}, V(mid))
Bhi hi 0 V=max(V(vp)-{h}, V(mid))
Bc y 0 I=0.01*(max(V(y)-V(hi),0)+min(V(y)-V(lo),0))
Bo o1 0 V=max(min(V(y),V(hi)),V(lo))
Bout o1 o I={ilim}*({vmin} > 0 ? 0.5*(1+tanh((V(vp)-V(vn)-{vmin})/0.1)) : 1)*tanh((V(o1)-V(o))/(5*{ilim}))
Bq vp vn I={iq}*max(0,tanh((V(vp)-V(vn))/1))
.ends"""

PARK = 0.45          # the absent rail's wrong-polarity level (V)
TR = 0.18            # the LM1084 soft-start ramp, 0 -> 17 V (om_drv / om_track)
TF = 0.068           # the natural fall, 17 V at 0.25 V/ms
TMUTE = 2.8          # the as-built timer: un-mute 2.8 s after RAIL_OK


def xform(text, c):
    """deck transform: OPS in place of OPU ('opm' cm1 / cm2), ladder B, nothing else"""
    m = c.get('opm', 'opu')
    if m != 'opu':
        n0 = text.count(' OPU ibp=')
        cml, cmh = c.get('cml', 2), c.get('cmh', 2)
        text = text.replace(' OPU ibp=', f' OPS cml={cml} cmh={cmh} ibp=')
        assert n0 >= 18 and ' OPU ibp=' not in text
        text, n1 = re.subn(r'^(XU21A .* OPS) cml=\S+ cmh=\S+', r'\1 cml=0 cmh=2.25', text, flags=re.M)
        assert n1 == 1
        text = text.replace(U.OPU, U.OPU + '\n' + OPS, 1)
        text = text.replace('.param vmin=', f'.param cmode={1 if m == "cm1" else 2} cmw={c.get("cmw", 0.5)}\n'
                            '.param vmin=', 1)
        assert '.subckt OPS' in text
    if c.get('ladB'):
        text, n = re.subn(r'^(R(?:mm|mc|mp)[12] \S+ \S+) 4\.7k$', r'\1 1k', text, flags=re.M)
        assert n == 6, n
    return text


def runx(p):
    return U.run(p, xform)


def runmany(ps, workers):
    return U.runmany(ps, workers, runx)


class Book(U.Book):
    def run(self, workers):
        todo = [p for k, p in self.ps.items() if k not in self.res]
        for p, r in zip(todo, runmany(todo, workers)): self.res[U.key(p)] = r


# ------------------------------------------------------------------------------------------------ rails
def rails_up(first, late):
    """power-up from cold: the first rail ('p' or 'n') ramps 0 -> 17 V in TR from t = 0; the other is parked at PARK of
    the wrong polarity (in proportion to the first rail) and starts its own ramp `late` s later"""
    park = lambda t: PARK * min(1.0, t / TR)
    lv = [(0.0, 0.0)]
    if late > 0:
        if late <= TR: lv.append((late, park(late)))
        else: lv += [(TR, PARK), (late, PARK)]
    v0 = park(late) if late > 0 else 0.0
    lv.append((late + TR * (17.0 + v0) / 17.0, -17.0))
    fv = [(0.0, 0.0), (TR, 17.0)]
    if first == 'p':
        return dict(p=fv, n=lv)
    return dict(p=[(t, -v) for t, v in lv], n=[(t, -v) for t, v in fv])


def rails_lost(rail, kind, toff, t0=0.05):
    """from a settled console: `rail` ('p' / 'n') lost at t0 ('fall': 0.25 V/ms to PARK of the wrong polarity, the LRS
    stops; 'crow': to 0 V in 1 ms, the crowbar) and back toff after t0 (0.18 s ramp); the other rail stays at 17 V"""
    vl = PARK if kind == 'fall' else 0.0
    tfall = TF * (17.0 + vl) / 17.0 if kind == 'fall' else 1e-3
    lv = [(0.0, -17.0), (t0, -17.0), (t0 + tfall, vl), (t0 + toff, vl), (t0 + toff + TR * (17.0 + vl) / 17.0, -17.0)]
    fv = [(0.0, 17.0)]
    if rail == 'n':
        return dict(p=fv, n=lv)
    return dict(p=[(t, -v) for t, v in lv], n=[(t, -v) for t, v in fv])


# ------------------------------------------------------------------------------------------------ configurations
CONF = {'none': dict(mute='none'),
        'series': dict(mute='relay'),
        'shunt': dict(mute='shunt'),
        '1+im': dict(mute='shunt+jpre', ladB=True, tsh=TMUTE + 3.2e-3, tmute=TMUTE + 0.024, tgon=2.2e-3,
                     tjd=0.3e-3)}
CTXT = {'none': 'no output mute', 'series': 'as built / option 4 (series)', 'shunt': 'option 1 (shunt)',
        '1+im': 'option 1 + input mute (pre, B)'}
MODELS = {'cm1 v3': dict(opm='cm1', drv='beh', vmin=3), 'cm1 v0': dict(opm='cm1', drv='beh', vmin=0),
          'cm2 v3': dict(opm='cm2', drv='beh', vmin=3), 'opu v3': dict(opm='opu', drv='beh', vmin=3)}
OFFS = {'typ': dict(ib=60e-9, vos=1e-4, vos56=0.5e-3, N=24, Na5=24), 'zero': dict(ib=0, vos=0, vos56=0, N=24, Na5=24)}
O4 = ('main L', 'mono', 'C/R L', 'phones L')


def t_release(c):
    """(RAIL_OK rise, the un-mute instant: series = NO closing 3 ms after the coil; shunt = NC opening 0.5 ms after
    it; 1+im = NC opening, the ladder following 20 ms later) of the last RAIL_OK interval that starts after t = 0"""
    ivs = [a for a, b in U.ok_times(c) if a > 0]
    if not ivs: return None, None
    a = ivs[-1]
    if c['mute'] == 'relay': return a, a + c['tmute'] + 3e-3
    if c['mute'].startswith('shunt'): return a, a + (c['tsh'] if c['tsh'] is not None else c['tmute']) + 0.5e-3
    return a, a + c['tmute']


def sig2(d, o):
    """(line at the connector, the driver side: Sense-node difference / phones amp output) as differential V"""
    if o == 'phones L': return d['phj_l'], d['pho_l']
    a, b = U.OUTS[o]
    return d[a] - d[b], d[a.replace('_x', '_s')] - d[b.replace('_x', '_s')]


def meas(c, d, o):
    """'pk' = largest line excursion before the un-mute (relative to t = 0 for a settled start); 'un' = the step at the
    un-mute (peak over the next 1 s relative to just before; for 1+im it includes the ladder release); 'dc' = the
    driver side's final value (the standing DC); 't1' / 't10' = time after RAIL_OK from which the driver side stays
    within 1 / 10 mV of 'dc' (the step a series contact closing then would make, less the standing DC)"""
    x, xs = sig2(d, o)
    if not np.isfinite(x).any(): return dict(pk=np.nan, un=np.nan, dc=np.nan, t1=np.nan, t10=np.nan, ok=np.nan)
    t = d['t']
    tok, tu = t_release(c)
    x0 = float(x[0]) if c['start'] == 'on' else 0.0
    r = dict(ok=tok)
    m = t < tu - 1e-3
    r['pk'] = U.spk(x[m] - x0)
    a = (t >= tu - 3e-3) & (t < tu - 1e-3); b = (t >= tu) & (t < tu + 1.0)
    r['un'] = U.spk(x[b] - float(np.mean(x[a])))
    ref = float(np.mean(xs[t > c['tstop'] - 0.05]))
    r['dc'] = ref
    for k, lim in (('t1', 1e-3), ('t10', 1e-2)):
        s = U.settle(t, xs - ref, lim, tok)
        r[k] = (s - tok) if s is not None else np.inf
    return r


def f_mv(x, w=8):
    if x is None or (isinstance(x, float) and x != x): return f'{"REJ":>{w}s}'
    if abs(x) >= 0.99995: return f'{x * 1e3:{w}.0f}'
    return f'{x * 1e3:{w}.2f}'


def f_s(x, w=5):
    if x != x: return f'{"REJ":>{w}s}'
    if x == np.inf: return f'{">tst":>{w}s}'
    return f'{x:{w}.2f}'


# ------------------------------------------------------------------------------------------------ ticheck
TICHK = """* om_upstream_skew ticheck: one rail absent, inputs at 0 V
.param vmin=3 cmode={cmode} cml=2 cmh=2 cmw=0.5
{models}
VP vp 0 {vp}
VN vn 0 {vn}
* follower, + input 100K to ground
RF1 fp 0 100k
XF fp fo fo vp vn {op}
* x3.14 non-inverting (4K7 / 2K2), + input 100K to ground
RG1 gp 0 100k
XG gp gm go vp vn {op}
RG2 go gm 4.7k
RG3 gm 0 2.2k
* inverting summer: + to ground, 4K7 in from 0 V, 4K7 feedback
XS 0 sm so vp vn {op}
RS1 sm 0 4.7k
RS2 so sm 4.7k
* load 2K on each output
RL1 fo 0 2k
RL2 go 0 2k
RL3 so 0 2k
.control
op
let a1 = v(fo)
let a2 = v(go)
let a3 = v(so)
let a4 = v(sm)
echo "TICHK" $&a1 $&a2 $&a3 $&a4
quit
.endc
.end
"""


def ticheck():
    L = ['\n=== ticheck: one rail absent (parked at +/-0.45 V), every input at 0 V, DC operating point, output V (2K load): '
         'follower (+ 100K to 0 V) / x3.14 stage / inverting summer output (its virtual earth); "no operating point": ngspice finds no DC solution (OPS cm2 with -V absent: the clamped follower has a flat region; in the transient runs, section diag, its followers sit at ~(V-) + 2.4 V and the x3.14 stage near 9 V, as TI\'s macro) ===']
    tim = os.environ.get('TI_MODELS', os.path.join(HERE, '..', 'master', 'models'))
    have = os.path.exists(os.path.join(tim, 'OPA161x.LIB'))
    for rails, vp, vn in (('-V absent', 17.0, 0.45), ('+V absent', -0.45, -17.0)):
        for name in ('TI OPA161x', 'OPS cm1', 'OPS cm2', 'OPU (no CM limit)'):
            if name.startswith('TI'):
                if not have: L.append(f'{rails:10s} {name:18s}: TI model not on disk'); continue
                models = f'.include {tim}/OPA161x.LIB\n.subckt OPT p n o vp vn\nX1 p n vp vn o OPA161x\n.ends'
                op, cmode = 'OPT', 1
            else:
                models = U.OPU + '\n' + OPS
                op = 'OPS ibp=60n ibn=60n vos=0.1m' if 'OPS' in name else 'OPU ibp=60n ibn=60n vos=0.1m'
                cmode = 1 if 'cm1' in name else 2
            cir = os.path.join(U.RAW, f'om_upstream_skew_tichk_{os.getpid()}.cir')
            open(cir, 'w').write(TICHK.format(cmode=cmode, models=models, vp=vp, vn=vn, op=op))
            try:
                out = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=300)
                log = out.stdout + out.stderr
            except subprocess.TimeoutExpired:
                log = 'TIMEOUT'
            os.unlink(cir)
            m = re.search(r'TICHK\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)', log)
            if not m or U.BADLOG.search(log):
                L.append(f'{rails:10s} {name:18s}: no operating point'); continue
            fo, go, so, sm = (float(x) for x in m.groups())
            L.append(f'{rails:10s} V+ {vp:+6.2f} V- {vn:+6.2f}  {name:18s}: follower {fo:+7.3f}  x3.14 {go:+7.3f}  '
                     f'summer {so:+7.3f} (virtual earth {sm:+7.3f})')
    return '\n'.join(L)


# ------------------------------------------------------------------------------------------------ skew
SKEWS = [('p', 0.01), ('p', 0.1), ('p', 0.3), ('n', 0.01), ('n', 0.1), ('n', 0.3)]


def skew_p(first, late, conf, model, offs, **extra):
    tok_est = late + TR * 14.3 / 17.0 + 0.01
    p = dict(start='off', tdown=100.0, tstop=round(tok_est + TMUTE + 4.6, 2), rails=rails_up(first, late),
             **CONF[conf], **MODELS[model], **OFFS[offs], **U.LEV['A'], skew=f'{first}{late}')
    p.update(extra)
    return p


MOD_BY_CONF = {'none': ('cm1 v3', 'cm2 v3'), 'series': tuple(MODELS), 'shunt': tuple(MODELS), '1+im': tuple(MODELS)}
ZERO_CONF = ('series', 'shunt')


def plan_skew(B):
    for first, late in SKEWS:
        for conf in CONF:
            for model in MOD_BY_CONF[conf]:
                B.add(skew_p(first, late, conf, model, 'typ'))
            if conf in ZERO_CONF:
                B.add(skew_p(first, late, conf, 'cm1 v3', 'zero'))
        # all four group modules routed to MIX (4 sub pans, 8 return L sides), reference model
        for conf in ('series', 'shunt', '1+im'):
            B.add(skew_p(first, late, conf, 'cm1 v3', 'typ', **U.GRP))
    for conf in CONF:                      # rails together, the same models (the round-2 baseline with CM limits)
        for model in MOD_BY_CONF[conf]:
            B.add(skew_p('p', 0.0, conf, model, 'typ'))
        if conf in ZERO_CONF:
            B.add(skew_p('p', 0.0, conf, 'cm1 v3', 'zero'))


def skew_rows(B, conf, model, offs, extra=None, cases=None):
    rows = []
    for first, late in (cases or ([('p', 0.0)] + SKEWS)):
        c, d = B.get(skew_p(first, late, conf, model, offs, **(extra or {})))
        rows.append((first, late, c, d))
    return rows


def table_skew(B):
    L = ['\n=== (b) Power-up with one rail late, the upstream op-amps with their CM range. Per output: the step at the '
         'un-mute (2.80 s after RAIL_OK; differential mV at the connector, phones at the jack into 32R) | for "no output '
         'mute": the largest excursion during the power-up. N = 24 strips coherent, levels A (faders, C/R, phones at "0"). '
         'Models: cm1 = OPS no phase reversal, cm2 = OPS TI-like CM clamp, opu = round 2 (no CM limit); v3 / v0 = output '
         'stages off below 3 V / driving at any supply; offsets typ (60 nA, +0.1 mV, coherent) or zero (saturation term '
         'alone). RAIL_OK s = when RAIL_OK rises ===']
    hdr = f'{"configuration":30s} {"model":7s} {"offs":4s} {"case":15s} {"RAIL_OK":>7s}'
    for o in O4: hdr += f' | {o:>9s}'
    L.append(hdr)
    for conf in CONF:
        for model in list(MOD_BY_CONF[conf]) + (['cm1 v3 zero'] if conf in ZERO_CONF else []):
            mo, offs = (model, 'typ') if not model.endswith('zero') else ('cm1 v3', 'zero')
            for first, late, c, d in skew_rows(B, conf, mo, offs):
                case = 'together' if late == 0 else f'{"-V" if first == "p" else "+V"} {late * 1e3:.0f} ms late'
                tok, _ = t_release(c)
                s = f'{CTXT[conf]:30s} {mo:7s} {offs:4s} {case:15s} {tok:7.3f}'
                for o in O4:
                    r = meas(c, d, o)
                    if conf == 'none':
                        s += f' | {f_mv(r["pk"], 9)}'
                    elif o == 'phones L' and conf != 'series':     # phones without an output mute: peak / step
                        s += f' | {f_mv(r["pk"], 9).strip()}/{f_mv(r["un"], 9).strip()}'
                    else:
                        s += f' | {f_mv(r["un"], 9)}'
                L.append(s)
            L.append('')
    L.append('With the group modules (4 sub pans + 8 stereo-return L sides routed to MIX), cm1 v3, typ:')
    for conf in ('series', 'shunt', '1+im'):
        for first, late, c, d in skew_rows(B, conf, 'cm1 v3', 'typ', extra=U.GRP, cases=SKEWS):
            case = f'{"-V" if first == "p" else "+V"} {late * 1e3:.0f} ms late'
            s = f'{CTXT[conf]:30s} {"cm1 v3":7s} {"typ":4s} {case:15s} {t_release(c)[0]:7.3f}'
            for o in O4: s += f' | {f_mv(meas(c, d, o)["un"], 9)}'
            L.append(s)
    return '\n'.join(L)


def table_timer(B, Bt):
    L = ['\n=== Timer: series contact (as built / option 4). Time after RAIL_OK from which the open Sense-node difference '
         '(phones: the amp output) stays within 1 mV / 10 mV of its final value, and that final (standing) value, mV. '
         'A contact closing later makes a step < 1 mV plus the standing DC. ">tst" = not within the run (RAIL_OK + 7.4 s). '
         'N = 24 coherent, levels A ===']
    hdr = f'{"model":7s} {"offs":4s} {"case":15s}'
    for o in O4: hdr += f' | {o + " t1/t10 s, DC mV":>27s}'
    L.append(hdr)
    for model in TIMER_MODELS:
        mo, offs = model, 'typ'
        for first, late, c, d in skew_rows(B, 'series', mo, offs, cases=SERIES_T1):
            case = 'together' if late == 0 else f'{"-V" if first == "p" else "+V"} {late * 1e3:.0f} ms late'
            s = f'{mo:7s} {offs:4s} {case:15s}'
            for o in O4:
                r = meas(c, d, o)
                s += f' | {f_s(r["t1"])} / {f_s(r["t10"])}, {f_mv(r["dc"], 7)}'
            L.append(s)
    L.append('\nOption 1 (shunt) and option 1 + input mute released at T after RAIL_OK (worst skew cases of the table above, '
             'cm1 v3 / opu v3, typ): the step at the release, mV')
    hdr = f'{"configuration":30s} {"model":7s} {"case":15s} {"T s":>4s}'
    for o in O4[:3]: hdr += f' | {o:>9s}'
    L.append(hdr)
    for conf in TIMER_CONF:
        for model in TIMER_MODELS:
            for first, late in TIMER_CASES:
                for T in TIMER_T:
                    c, d = Bt.get(timer_p(first, late, conf, model, T))
                    case = f'{"-V" if first == "p" else "+V"} {late * 1e3:.0f} ms late'
                    s = f'{CTXT[conf]:30s} {model:7s} {case:15s} {T:4.1f}'
                    for o in O4[:3]: s += f' | {f_mv(meas(c, d, o)["un"], 9)}'
                    L.append(s)
    return '\n'.join(L)


TIMER_CASES = [('p', 0.3), ('n', 0.3)]


SERIES_T1 = [('p', 0.1), ('p', 0.3), ('n', 0.3)]


def plan_series(B):
    """the worst series runs of plan_skew, for their open-Sense settling (the timer table reads them)"""
    for first, late in SERIES_T1:
        for model in TIMER_MODELS:
            B.add(skew_p(first, late, 'series', model, 'typ'))
TIMER_T = (3.5, 4.5, 6.0)
TIMER_CONF = ('shunt',)
TIMER_MODELS = ('cm1 v3', 'opu v3')


def timer_p(first, late, conf, model, T):
    extra = dict(tsh=T + (CONF[conf].get('tsh', TMUTE) - TMUTE) if conf == '1+im' else T)
    if conf == '1+im': extra['tmute'] = T + 0.024
    p = skew_p(first, late, conf, model, 'typ', **extra)
    p['tstop'] = round(late + TR * 14.3 / 17.0 + 0.01 + T + 2.0, 2)
    return p


def plan_timer(Bt):
    for conf in TIMER_CONF:
        for model in TIMER_MODELS:
            for first, late in TIMER_CASES:
                for T in TIMER_T:
                    Bt.add(timer_p(first, late, conf, model, T))


# ------------------------------------------------------------------------------------------------ lost rail
LOSTS = [('n', 'fall', 0.3), ('n', 'fall', 1.0), ('p', 'fall', 0.3), ('p', 'fall', 1.0), ('n', 'crow', 1.0),
         ('p', 'crow', 1.0)]


def lost_p(rail, kind, toff, conf, model, offs):
    tstop = round(0.05 + toff + TR + TMUTE + 4.0, 2)
    return dict(start='on', tdown=100.0, tstop=tstop, rails=rails_lost(rail, kind, toff), **CONF[conf], **MODELS[model],
                **OFFS[offs], **U.LEV['A'], lost=f'{rail}{kind}{toff}')


LOST_MODELS = {'none': ('opu v3',), 'series': ('cm1 v3', 'opu v3'), 'shunt': ('cm1 v3', 'opu v3'),
               '1+im': ('cm1 v3', 'opu v3')}


def plan_lost(B):
    for rail, kind, toff in LOSTS:
        for conf in CONF:
            for model in LOST_MODELS[conf]:
                B.add(lost_p(rail, kind, toff, conf, model, 'typ'))


def table_lost(B):
    L = ['\n=== (b) One rail lost while playing (fall: 0.25 V/ms to 0.45 V of the wrong polarity, the LRS stops; crow: to '
         '0 V in 1 ms, the crowbar), back after toff (0.18 s ramp); the other rail stays at 17 V. Per output: largest '
         'excursion while muted (relative to before) / the step at the un-mute 2.80 s after RAIL_OK returns, mV; '
         'T1 = time after RAIL_OK from which the open Sense node (series runs) stays within 1 mV of its final value. '
         'N = 24 coherent, typ, levels A ===']
    hdr = f'{"configuration":30s} {"model":7s} {"event":17s}'
    for o in O4: hdr += f' | {o:>19s}'
    hdr += ' | T1 main/mono s'
    L.append(hdr)
    for conf in CONF:
        for model in LOST_MODELS[conf]:
            for rail, kind, toff in LOSTS:
                c, d = B.get(lost_p(rail, kind, toff, conf, model, 'typ'))
                ev = f'{"+V" if rail == "p" else "-V"} {kind} {toff:.1f} s'
                s = f'{CTXT[conf]:30s} {model:7s} {ev:17s}'
                rr = {o: meas(c, d, o) for o in O4}
                for o in O4:
                    s += f' | {f_mv(rr[o]["pk"], 9)}/{f_mv(rr[o]["un"], 9).strip():>9s}'
                if conf == 'series':
                    s += f' | {f_s(rr["main L"]["t1"])} / {f_s(rr["mono"]["t1"])}'
                L.append(s)
        L.append('')
    return '\n'.join(L)


# ------------------------------------------------------------------------------------------------ mechanism
DIAGV = ('vap', 'van', 's_pre', 's_mute', 's_fpin', 's_fpost', 's_panl', 'mixl', 'mix_l', 'm_c16', 'm_u2bo', 'pre_l',
         'm_u5ap', 'post_l', 'mono', 'm_swml', 'crs_l', 'cro_l', 'pho_l', 'ml_sp', 'ml_sn')


def diag_p(first, late, model):
    return dict(skew_p(first, late, 'series', model, 'typ'), vec_extra=DIAGV)


def plan_diag(B):
    for model in ('cm1 v3', 'cm2 v3', 'opu v3'):
        for first in ('p', 'n'):
            B.add(diag_p(first, 0.3, model))


def table_diag(B):
    L = ['\n=== Mechanism: node voltages through a 300 ms skew (series configuration, typ, levels A), mV; '
         'times relative to RAIL_OK (negative = during the skew) ===']
    tt = (-0.2, -0.01, 0.05, 0.3, 1.0, 2.0, 2.8)
    for model in ('cm1 v3', 'cm2 v3', 'opu v3'):
        for first in ('p', 'n'):
            c, d = B.get(diag_p(first, 0.3, model))
            if not np.isfinite(d['ml_xp']).any():
                L.append(f'{model} {first}: REJ'); continue
            tok, _ = t_release(c)
            L.append(f'{model}, {"-V" if first == "p" else "+V"} 300 ms late (RAIL_OK at {tok:.3f} s); t = ' +
                     ' '.join(f'{x:+7.2f}' for x in tt) + ' s')
            for v in DIAGV:
                vals = [float(np.interp(tok + x, d['t'], d[v])) for x in tt]
                L.append(f'  {v:8s} ' + ' '.join(f_mv(x, 8) for x in vals))
            sd = d['ml_sp'] - d['ml_sn']
            L.append('  Sense diff ' + ' '.join(f_mv(float(np.interp(tok + x, d['t'], sd)), 8) for x in tt))
    return '\n'.join(L)


# ------------------------------------------------------------------------------------------------ population
UNITS = {   # unit: (where, instance in om_upstream's deck, sources)
    'strip U7B': ('strip', 'XU7B', 'pnv'), 'strip U3B': ('strip', 'XU3B', 'pnv'), 'strip U2A': ('strip', 'XU2A', 'pnv'),
    'strip U8B': ('stripL', 'XU8B', 'pnv'),                     # pan buffer L (U3A, R: the mirror)
    'sub U2B': ('sub', 'XU2BG', 'pnv'), 'sub U3A': ('sub', 'XU3AG', 'pnv'), 'sub U3B': ('subL', 'XU3BG', 'pnv'),
    'ret U9A': ('retL', 'XU9AG', 'pnv'),
    'U1A': ('mshared', 'XU1A', 'pnv'), 'U1B': ('mL', 'XU1B', 'pnv'), 'U2A': ('mL', 'XU2AM', 'pnv'),
    'U2B': ('mL', 'XU2BM', 'pnv'), 'U5A': ('mL', 'XU5A', 'pnv'), 'U4B': ('mono', 'XU4B', 'pnv'),
    'U6A': ('mono', 'XU6A', 'pnv'), 'U21A': ('crL', 'XU21A', 'v'), 'U23A': ('crL', 'XU23A', 'pnv'),
    'U26A': ('phL', 'XU26A', 'pnv')}
SRC = {'p': 'ibp', 'n': 'ibn', 'v': 'vos'}
XUNIT = {'ibp': 100e-9, 'ibn': 100e-9, 'vos': 1e-3}
PCONF = ('series', 'shunt')


def pop_p(conf, unit=None, src=None):
    p = dict(U.UP, **CONF[conf], drv='beh', vmin=3, ib=0, vos=0, vos56=0, N=1, Na5=0, Nsub=1, Nret=1, **U.LEV['A'])
    if unit:
        p['units'] = {UNITS[unit][1]: {SRC[src]: XUNIT[SRC[src]]}}
        p['pu'] = f'{unit}:{src}'
    return p


def plan_pop(B):
    for conf in PCONF:
        B.add(pop_p(conf))
        for u, (where, inst, srcs) in UNITS.items():
            for s in srcs:
                B.add(pop_p(conf, u, s))
        B.add(dict(U.UP, **CONF[conf], drv='beh', vmin=3, **U.IB['typ'], N=24, Na5=24, **U.LEV['A'], pu='coherent'))


def responses(B, conf):
    """per output: base waveform and the per-unit / per-source response (V per A or V per V)"""
    c0, d0 = B.get(pop_p(conf))
    t = d0['t']
    outs = {o: sig2(d0, o) for o in O4}
    R = {}
    for u, (where, inst, srcs) in UNITS.items():
        for s in srcs:
            c, d = B.get(pop_p(conf, u, s))
            assert len(d['t']) == len(t) or not np.isfinite(d['ml_xp']).any()
            for o in O4:
                x, xs = sig2(d, o)
                R[(u, s, o)] = ((x - outs[o][0]) / XUNIT[SRC[s]], (xs - outs[o][1]) / XUNIT[SRC[s]])
    return c0, t, outs, R


def compose(t, outs, R, X):
    """waveforms (line, driver side) per output for one population X = {(unit, src, side): summed offset}; side 'L' /
    'R' (R = the mirror chain, which reaches mono only)"""
    W = {}
    for o in O4:
        x, xs = outs[o][0].copy(), outs[o][1].copy()
        for (u, s, side), v in X.items():
            if v == 0.0: continue
            where = UNITS[u][0]
            rx, rs = R[(u, s, o)]
            if o == 'mono':
                # the deck copies POST_L into POST_R, so its mono response to a unit that reaches POST_L only is twice
                # the true one; units ahead of the pan (both sides) and the mono amps are as simulated
                k = 1.0 if where in ('strip', 'sub', 'mshared', 'mono') else 0.5
            else:
                if side == 'R': continue
                k = 1.0
            x += k * v * rx; xs += k * v * rs
        W[o] = (x, xs)
    return W


def draw(rng, S):
    """one population: summed offsets per (unit, source, side)"""
    mu, sg = (0.0, 75e-9) if S == 'S0' else (60e-9, 60e-9)
    def one(n):
        ib = np.clip(rng.normal(mu, sg, n), -250e-9, 250e-9)
        ios = np.clip(rng.normal(0, 31e-9, n), -175e-9, 175e-9)
        vos = np.clip(rng.normal(0, 125e-6, n), -500e-6, 500e-6)
        return dict(p=float(np.sum(ib + ios / 2)), n=float(np.sum(ib - ios / 2)), v=float(np.sum(vos)))
    X = {}
    count = {'strip': 24, 'stripL': 24, 'sub': 4, 'subL': 4, 'retL': 8, 'mshared': 1, 'mL': 1, 'mono': 1, 'crL': 1,
             'phL': 1}
    for u, (where, inst, srcs) in UNITS.items():
        sides = ('L', 'R') if where in ('stripL', 'subL', 'retL', 'mL') else ('L',)
        for side in sides:
            if u == 'U21A':
                X[(u, 'v', side)] = float(np.clip(rng.normal(0, 0.63e-3), -1e-3, 1e-3)); continue
            v = one(count[where])
            for s in srcs: X[(u, s, side)] = v[s]
    return X


def coherent_X():
    """om_upstream's 'typ' case (60 nA into every input, +0.1 mV, 24 strips, no group feeds, L = R) for the check"""
    X = {}
    count = {'strip': 24, 'stripL': 24, 'sub': 0, 'subL': 0, 'retL': 0, 'mshared': 1, 'mL': 1, 'mono': 1, 'crL': 1,
             'phL': 1}
    for u, (where, inst, srcs) in UNITS.items():
        for side in (('L', 'R') if where in ('stripL', 'subL', 'retL', 'mL') else ('L',)):
            for s in srcs:
                X[(u, s, side)] = count[where] * (60e-9 if s in 'pn' else (0.5e-3 if u == 'U21A' else 1e-4))
    return X


def step_at(c, t, x):
    tok, tu = t_release(c)
    a = (t >= tu - 3e-3) & (t < tu - 1e-3); b = (t >= tu) & (t < tu + 1.0)
    return U.spk(x[b] - float(np.mean(x[a])))


NDRAW = 2000


def table_pop(B):
    L = ['\n=== (c) Random-sign population (rails together, beh vmin 3, levels A): 24 strips + 4 sub pans + 8 stereo '
         'returns (all routed to MIX) + the master, every op-amp input drawn independently; the step at the un-mute '
         '(no output mute: the power-up peak), |mV|, median / 95th percentile over ' + str(NDRAW) + ' draws, and the '
         'signed coherent check against om_upstream (60 nA in every input, +0.1 mV, 24 strips, no groups) ===']
    for conf in PCONF:
        c0, t, outs, R = responses(B, conf)
        # superposition check: the coherent case composed from unit responses against om_upstream's direct run
        cc, dc = B.get(dict(U.UP, **CONF[conf], drv='beh', vmin=3, **U.IB['typ'], N=24, Na5=24, **U.LEV['A'],
                            pu='coherent'))
        W = compose(t, outs, R, coherent_X())
        chk = []
        for o in O4:
            xd, _ = sig2(dc, o)
            v_comp = U.spk(W[o][0]) if conf == 'none' else step_at(c0, t, W[o][0])
            v_dir = U.spk(xd) if conf == 'none' else step_at(cc, dc['t'], xd)
            chk.append(f'{o} {v_comp * 1e3:+.3f} / {v_dir * 1e3:+.3f}')
        L.append(f'{CTXT[conf]:30s} superposition check (composed / direct, mV): ' + '; '.join(chk))
        for S in ('S0', 'S1'):
            rng = np.random.default_rng(20261113)
            vals = {o: [] for o in O4}
            for i in range(NDRAW):
                W = compose(t, outs, R, draw(rng, S))
                for o in O4:
                    vals[o].append(U.spk(W[o][0]) if conf == 'none' else step_at(c0, t, W[o][0]))
            s = f'{CTXT[conf]:30s} {S}: '
            for o in O4:
                a = np.abs(np.array(vals[o]))
                s += f' {o} {np.median(a) * 1e3:7.3f} / {np.percentile(a, 95) * 1e3:7.3f} |'
            L.append(s)
        L.append('')
    L.append('S0: IB zero-mean (sigma 75 nA); S1: IB mean +60 nA into the pins (sigma 60 nA); IOS sigma 31 nA, VOS sigma '
             '125 uV (OPA1656 0.63 mV), all clipped at the SBOS450C / SBOS901C maxima. Phones: series K6 only in the '
             'series configuration; shunt: unmuted; 1+im: input ladder only.')
    return '\n'.join(L)


if __name__ == '__main__':
    ORDER = ('ticheck', 'diag', 'skew', 'timer', 'pop', 'lost')
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    todo = ORDER if what == 'all' else tuple(w for w in what.split(',') if w in ORDER)
    print(f'om_upstream_skew.py {what}: parts {", ".join(todo)}', flush=True)
    B = Book()
    allres = []
    for part in todo:
        if part == 'ticheck':
            print(ticheck(), flush=True); continue
        if part == 'diag':
            plan_diag(B); B.run(workers); print(table_diag(B), flush=True)
        if part == 'skew':
            plan_skew(B); B.run(workers); print(table_skew(B), flush=True)
        if part == 'timer':
            plan_series(B); Bt = Book(); plan_timer(Bt); B.run(workers); Bt.run(workers)
            print(table_timer(B, Bt), flush=True); allres += list(Bt.res.values())
        if part == 'lost':
            plan_lost(B); B.run(workers); print(table_lost(B), flush=True)
        if part == 'pop':
            plan_pop(B); B.run(workers); print(table_pop(B), flush=True)
    print(U.accounting(list(B.res.values()) + allres), flush=True)
