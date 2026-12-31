"""Upstream power-up / power-down transients at the master's outputs (output-mute study, rounds 2-3, item "upstream").

Round 3 (2026-11-13, item "upstream3"):
  - Abort detection. ngspice's 'linearize' pads an aborted run's vectors to tstop with zeros, so the old check (last
    time >= tstop) accepted 30 of the checker's 248 scanned runs that had aborted. run() now rejects a run unless (1) the
    log has no 'aborted' / 'Timestep too small' / 'singular matrix' / 'doAnalyses' message, (2) the RAW time vector
    (read in the .control block before 'linearize', line OMCHK) ends at tstop and its largest step is <= the maximum
    step (no hole), and (3) the deck does not use '.options interp'. A rejected run is retried once with a 4x finer
    maximum step; if it still fails, every table cell that needs it prints REJ. The accounting (runs, retries,
    rejections) is printed at the end of each invocation.
  - Convergence at m_u26am (the phones composite's U26A inverting input, where every aborted run stopped): that node
    had no capacitance to ground, only C146 100p to the U26A output, which switches on with the supply (vmin). Added
    CU26IN 10 pF from m_u26am to GNDA in every run: the OPA1612's input capacitance (SBOS450C Table 6.4 p. 5:
    differential 20K || 8 pF, common-mode 1e9 || 2 pF). With it, all 30 aborted runs complete; it moves no main / mono /
    C/R figure and the phones figures by at most a few uV (om_upstream.out, round 2 against round 3).
  - Hooks for om_upstream_skew.py (defaults leave every round-2 run unchanged): per-unit offsets (c['units'] =
    {instance: dict(ibp=, ibn=, vos=)}; OPU now takes the two input currents separately, ibp = ibn = ib by default),
    separate +VBUS / -VBUS waveforms (c['rails'] = dict(p=[(t, V)...], n=[(t, V)...]); RAIL_OK = +V > 13.6 V and
    -V < -14.3 V, master spec section 8), and a text transform applied to the deck before it runs (run(p, xform)).

What reaches main L / mono / C/Room L / phones L (and aux 5, never muted, for reference) from the op-amps AHEAD of the
output drivers when the rails rise or fall together: each OPA1612's input bias current through the large resistor at
its input (100K at every post-amp / follower, 47K + 1K at the insert-return buffers, 47K + 9.4K at the strip's mute
buffer), passed by the AC couplers, summed over the routed strips on the mix bus. Today the 2.8 s relay mute hides
these steps; a relay-free design must handle them. The DRV135s' own rail-skew terms are another item's (the rails here
always move together); the "drv-only" rows (no upstream offsets) are the round-1 baseline the upstream terms add to.

Facts (TI SBOS450C, OPA1611/OPA1612, Table 6.4 p. 5 and Figs 22-23 p. 10): IB +/-60 nA typ, +/-250 nA max (VCM = 0,
+/-300 nA DRG package, 350 nA over -40..85 C), IOS +/-25 nA typ, +/-175 nA max, VOS +/-100 uV typ, +/-500 uV max.
The datasheet does not say whether the input stage is bias-current cancelled. The typical curves show both inputs'
currents positive (into the pins), +IB ~57 nA and -IB ~82 nA at 25 C rising with temperature (Fig. 22), and at
VS = +/-18 V +IB 40-58 nA, -IB 2-23 nA across the common-mode range (Fig. 23). A plain bipolar input's IB falls with
temperature (beta rises); rising IB and an IB that nears zero at one end of the common-mode range point to bias-current
cancellation (inference, not stated by TI), which makes the sign of a given unit's IB uncertain (the table's +/-).
TI's OPA161x.LIB: +60 nA into IN+, +35 nA into IN-, VOS +97 uV. OPA1656 (SBOS901C Table p. 5): VOS +/-0.5 / +/-1 mV,
IB +/-10 / +/-20 pA (CMOS: no IB term).

Circuit (boards/master/master.net, boards/channel_strip/channel_strip.net of 2026-11-13; refs as in the netlists):
  strip (one strip, lumped: its MIX L / MIX R / AUX 5 currents are injected N times; identical strips, coherent IB):
    EQ output (TI .op: -8 uV, taken as 0) - C51 33u - EQOUT 47K - R11 75R - insert normal - C10 33u - R12 47K - R99 1K -
    U7B follower (PRESRC; TI .op -2.78 mV) - C11 100u NP - PRE (R13 47K; C96 2.2u + R32 22K, PFL off) - R16 4K7 -
    Q1 J112 - R17 4K7 - Q2 J112 (C81 10p; gates R42 220K from -VL, C28 100n: ON latched) - U3B follower (MUTEOUT,
    TI .op -3.29 mV) - RV1 fader 10K A - C13 2.2u - FPIN (R18 100K, C82 10p) - U2A x3.14 (R19 4K7 || C14 100p, R38 2K2;
    FPOST, TI .op -18.3 mV) - C15 100u NP - POST (R35 47K; aux 1-4, 6 post: 5 x 10K; aux 5 pot 10K A to R24 22K - AUX5)
    - RV8 pan 10K B dual (centre) - U8B / U3A x1.22 (R137 / R140 2K2 || 22p, R138 / R141 10K, R136 / R139 3K3 back to
    the wiper, C79 / C80 10p) - C16 / C17 100u NP - PANL / PANR (R36 / R37 47K; PAN on: SUBSRC = PANL / PANR, two 4K7
    each to AGND through the unrouted DG413s) - R26 / R27 4K7 - U9 DG413 (25R, on from ~5 V of strip supply) - MIX L / R.
    Strip rails: 10R + 220u (VA), 10R + 47u (VL) from the bus.
  master, L side (R identical by symmetry; POST_R for the mono sum is a copy of POST_L: coherent L = R):
    MIXL bus (1 nF) - U1B summer (R11 4K7 || C11 100p, + on GCANCEL 0.357R) - U2A re-inverter (4 x 2K2, + leg from the
    GCANCEL_BUF follower U1A) - MIX_L - R16 75R - insert normal - C16 33u NP - R17 47K - R18 1K (C17 100p) - U2B follower
    - R19 75R - C18 100u NP - PRE_L (R20 47K) - RV1 master fader 10K A - MW_L - C29 2.2u film - [input mute] - U5A + (R31
    100K, C32 10p) - U5A x3.14 (R33 4K7 || C33 100p, R34 2K2) - R32 47R - C34 100u NP - POST_L (R35 47K) - U7 DRV135;
    POST_L / POST_R - R41 / R42 10K - U4B (R43 10K || C39 100p) - R44 10K - U6A (R45 10K || C40 22p) - MONO - U9 DRV135;
    POST_L - SW3 (MIX) - C111 33u NP - SWML_S (R105 1M) - U20 DG413 SW2 (25R, PFL off) - CRS_L (R109 100K) - U21A
    OPA1656 follower - R110 100R - CRSB_L (meter feed R138 100R + 6.7K) - [DIM released] - RV5 C/Room 10K A - C124 2.2u
    - [input mute] - U23A + (R125 100K, C127 22p) - U23A follower - CRO_L - U24 DRV135;
    CRSB_L - RV6 Phones 10K A - C138 2.2u - [input mute] - U26A + (R129 100K, C141 22p) - U26A + U27 LME49600 composite
    (C146 100p out to -, R131 4K7 from PHO_L, R132 2K2 + C196 33u NP) - R130 2R2 - PHO_L - [K6 or nothing] - 32R + 220p;
    AUX5 bus (1 nF) - U12A (R61 22K || C62 100p) - U12B re-inverter - A5_MIX - C65 33u NP - RV2 aux 5 master 10K A - C66
    2.2u - U13A + (R66 100K, C70 10p) - U13A follower - A5_OUT - U14 DRV135 (never muted).
    Each DRV135: 22R + 10u / 10.2u (CS11b pair 2 % apart) in the Sense loop, 10K + 100p per leg at the connector.
    Master rails: VA 1R + 470u, VP 2R2 + 1000u (+ 2 x 10u), VL 10R + 47u from +/-VBUS (or from the "2c" switch).

Models (every number says which):
  OPA1612 (behavioural, OPU): om_drv.OA's 10 MHz single pole, output clamped to the rails - 0.6 V, 40 mA limit, plus
    IB into both inputs and VOS that appear between v1 and v2 volts of total supply (smoothstep; default 1.5-4.5 V,
    bracket 'early' 1.0-1.5 V and 'late' 4.0-4.5 V). typ: IB 60 nA, VOS +0.1 mV (TI's sign); max: IB 250 nA, VOS +0.1 mV;
    mxv: IB 250 nA and VOS -0.5 mV in every unit, adding to the IB term (a bound: VOS has a random sign). Output stage:
    vmin 0 drives at any supply (pessimistic), vmin 3 off below 3 V total.
    TI's OPA161x macro is not used: it does not converge while its supply ramps from 0 V (round-1 phones item).
  OPA1656: the same with IB 0 and VOS 0.5 mV typ / 1 mV max.
  DRV135: 'beh' = om_drv.DRV_BEH (SBOS094B block diagram; vmin as above) or 'tip' = TI's DRV134 macro with tipatch.py's
    clamp fix (TI's +0.78 dB gain error not normalised); LME49600 = om_phones.LMEB; J112 = NJF VTO -2.5 V, beta 6 mA/V^2
    (the repo's JMOD, 33R on) + CGS 10p / CGD 5p (estimate; the J111-J113 family sheet gives Cdg(off) = Csg(off) <= 5 pF,
    Cdg(on) + Csg(on) 28 pF, rDS(on) <= 50R, VGS(off) -1..-5 V, onsemi/Fairchild MMBFJ112, read through a search summary).
  Strips: N identical strips routed to MIX (coherent IB, the typical-curve case and the worst case); random-sign strips
    add as sqrt(N) (superposition: the chain is linear once powered; not simulated separately).
  Group modules (group_feeds(), 'groups' table): Nsub sub pans ("Sub to MIX") and Nret stereo-return L sides ("Return
    MIX") lumped like the strip, on the strips' rails (boards/group/group.net).

Mute configurations ('mute'):
  none   no output mute at all (option 2 alone / "neither"): what reaches the connectors
  relay  as built (series G6K: COM connector, NO Sense node, NC ground; K6 on the phones): NO closes 3 ms after the
         coil is energised 2.80 s after RAIL_OK; released: NO opens 8.5 ms, NC closes 9.5 ms after RAIL_OK falls
  jref   reference J112 input mute: C - 4K7 - J112 - 4K7 - J112 - op-amp + input (100K stays at the + input), at U5A,
         U23A, U26A; gates to -VL 2.80 s after RAIL_OK (22 ms ramp, 220K / 100n), back to 0 V in ~1 ms when it falls
  jpre   the same ladder AHEAD of the coupling cap (wiper - 4K7 - J112 - 4K7 - J112 - C - + input with its 100K): the
         input's IB x 100K never changes, so muting / releasing does not move the op-amp's DC
  shunt  option 1: the six relays as shunts (line wired to the Sense node, NC to ground while muted, NO unused), the
         same coil timing as 'relay'; the phones are left unmuted in these runs (their options are the phones items')
  shunt+jref / shunt+jpre  option 1 + the input mute; timing 'seq' (COMBO): input mute released 1.0 s before the
         shunt opens (1.8 / 2.8 s after RAIL_OK) and engaged 15 ms after RAIL_OK falls (after the NC has closed at
         9.5 ms); without COMBO both release at 2.8 s and the input mute engages 0.5 ms after RAIL_OK falls
  RAIL_OK = +VBUS > 13.6 V and -VBUS < -14.3 V (with symmetric rails: |VBUS| > 14.3 V), as master spec section 8.
  "2c" (sw2c = delay in s): the master's +/-VA and +/-VP fed through an ideal switch that closes with a linear ramp
  (tr2c) 'delay' after RAIL_OK and opens 0.1 ms after RAIL_OK falls; the master's rails then fall by their own loads.

Rails: +/-VBUS ramp together 0 -> 17 V in tr (0.18 s, the LM1084 soft start of om_drv / om_track; 0.03 s bracket),
fall together at 0.25 V/ms (68 ms), optionally fall and return (interruptions: bus off-time toff from the start of the
fall to the start of the next ramp).

Tables ('all' = om_upstream.out): facts (DC levels against TI's models) and a hand cross-check (ideal couplers, no
deck); main ((a), (b), (c), (c') at power-up and power-down, N = 0 / 1 / 8 / 24, IB typ / max / mxv, levels A / B / C);
mutetime (the step left when the mute ends at T); sw2c ((d), delays 0.1 / 0.5 / 1 s, with and without the input mute);
intr ((e), 0.1 / 0.3 / 1 s off and a dip to 10 V); groups (the group modules' MIX feeds); cj (the J112's own gate-charge
term); alt (OPA1656 at the muted stages / the strips' post-amps); models (DRV135 beh vmin 0 / 3, tip; IB onset brackets;
a 30 ms ramp; strip variants); aux (aux 5 for reference); prog (programme into the unpowered master, the 2c side
effect); opt1 (option 1 shunt contacts alone and with the input mute); intrx (the 0.3 s interruption with beh vmin 0
against vmin 3).

usage: python3 sim/review/output_mute/om_upstream.py [all|facts|main|mutetime|sw2c|intr|groups|cj|alt|models|aux|prog|opt1|intrx]
       [workers]  -> prints the tables (om_upstream.out = one 'all' invocation, 2 workers: 18 min on a shared machine,
       542 ngspice runs, round 3); raw files in raw/om_upstream_* (decks and data files removed after a good run;
       OM_KEEP=1 keeps the decks). The run accounting (retries, rejections) is the last table.
"""
import os, re, sys, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
KEEP = os.environ.get('OM_KEEP')          # keep each run's deck in raw/ (default: removed after a good run)
from om_drv import OA, DRV_BEH            # behavioural op-amp core and DRV135 of round 1
from om_phones import LMEB                # LME49600 of round 1
TIMEOUT = float(os.environ.get('OM_TIMEOUT', 900))

FADER0 = 0.5 + (10 ** (-10 / 20) - 0.15) / 1.7      # A-law position of the "0" mark (-10 dB), tools/sim_console.py
POS = {'0': FADER0, 'top': 1.0, 'max': 1.0}


def law(x):
    """Alpha / Bourns A taper as tools/sim_console.py: 15 % at mid travel"""
    return 0.30 * x if x <= 0.5 else 0.15 + 1.70 * (x - 0.5)


OPU = """.subckt OPU p n o vp vn ibp=60n ibn=60n vos=0 v1=1.5 v2=4.5 h=0.6 ilim=40m iq=3.6m
* behavioural OPA1612 unit (om_drv.OA + input bias currents and offset that appear with the supply, quiescent current)
* ibp / ibn: current INTO the + / - input pin (positive = TI's model's sign)
Bon on 0 V=max(0,min(1,(V(vp)-V(vn)-{v1})/({v2}-{v1})))
Bf f 0 V=V(on)*V(on)*(3-2*V(on))
Bip p 0 I={ibp}*V(f)
Bin n 0 I={ibn}*V(f)
B1 0 y I=1e-3*(V(p)-V(n)+{vos}*V(f))
Ry y 0 1e8
Cy y 0 15.9p
Bmid mid 0 V=(V(vp)+V(vn))/2
Blo lo 0 V=min(V(vn)+{h}, V(mid))
Bhi hi 0 V=max(V(vp)-{h}, V(mid))
Bc y 0 I=0.01*(max(V(y)-V(hi),0)+min(V(y)-V(lo),0))
Bo o1 0 V=max(min(V(y),V(hi)),V(lo))
Bout o1 o I={ilim}*({vmin} > 0 ? 0.5*(1+tanh((V(vp)-V(vn)-{vmin})/0.1)) : 1)*tanh((V(o1)-V(o))/(5*{ilim}))
Bq vp vn I={iq}*max(0,tanh((V(vp)-V(vn))/1))
.ends"""

DRV_TIP = """.include {M}/DRV134.LIB
.subckt DRVX vin vop von sp sn vp vn
* TI pin order: -VO -Sense GND VIN V- V+ +Sense +VO (patched copy, tipatch.py)
X1 von sn 0 vin vn vp sp vop DRV134
.ends"""

DEF = dict(drv='beh', vmin=3, ib=60e-9, vos=1e-4, vos56=0.5e-3, v1=1.5, v2=4.5,
           N=24, Na5=24, Nsub=0, Nret=0, gfad='0', sfad='0', mfad='0', crl='0', phl='0', a5m='0', sa5='0', aux='post',
           pan='on',
           mute='none', sw2c=None, tr2c=0.05, tr=0.18, tf=0.068, tdown=4.0, intr=(), tstop=4.6, step=2e-4,
           tmute=2.8, tsh=None, tjd=0.5e-3, tgon=0.022, tgoff=0.2e-3, pho_map=None, start='off', vdip=0.0,
           cj=(10e-12, 5e-12),
           m1656=False, s1656=False, allvec=False, ostep=None, tag='x',
           rails=None, units=None, vec_extra=())


# ------------------------------------------------------------------------------------------------ rails and timing
def bus_pwl(c):
    """+VBUS as PWL points. start 'off': ramp 0 -> 17 V in tr from t = 0; 'on': at 17 V from t = 0 (the deck starts
    from its DC operating point, a settled console). A fall at tdown (to vdip, 0 V by default, at 17 V per tf); with
    'intr' = toff the bus starts its next ramp toff after the fall began."""
    tr, tf = c['tr'], c['tf']
    pts = [(0.0, 0.0), (tr, 17.0)] if c['start'] == 'off' else [(0.0, 17.0)]
    t = c['tdown']
    if t < c['tstop']:
        vl = c['vdip']
        pts += [(t, 17.0), (t + tf * (17.0 - vl) / 17.0, vl)]
        if c['intr']:
            t2 = t + c['intr']
            pts += [(t2, vl), (t2 + tr * (17.0 - vl) / 17.0, 17.0)]
    pts.append((c['tstop'] + 1.0, pts[-1][1]))
    return pts


def pwl_eval(pts, t):
    tt = np.array([p[0] for p in pts]); vv = np.array([p[1] for p in pts])
    return np.interp(t, tt, vv)


def ok_times(c):
    """RAIL_OK intervals (symmetric rails: |VBUS| > 14.3 V) as (t_true, t_false); a console that starts on has been
    OK since t = -10 s. With separate rails (c['rails']): +V > 13.6 V and -V < -14.3 V (master spec section 8), on a
    10 us grid."""
    if c.get('rails'):
        t = np.arange(0.0, c['tstop'] + 1e-5, 1e-5)
        ok = (pwl_eval(c['rails']['p'], t) > 13.6) & (pwl_eval(c['rails']['n'], t) < -14.3)
        ivs, t_on = [], (-10.0 if ok[0] else None)
        for i in range(1, len(t)):
            if ok[i] and not ok[i - 1]: t_on = float(t[i])
            if ok[i - 1] and not ok[i] and t_on is not None: ivs.append((t_on, float(t[i]))); t_on = None
        if t_on is not None: ivs.append((t_on, 1e3))
        return ivs
    pts = bus_pwl(c)
    th = 14.3
    ivs, t_on = [], (-10.0 if pts[0][1] >= th else None)
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if v0 < th <= v1 and v1 != v0:
            t_on = t0 + (th - v0) / (v1 - v0) * (t1 - t0)
        if v0 >= th > v1 and t_on is not None:
            ivs.append((t_on, t0 + (v0 - th) / (v0 - v1) * (t1 - t0))); t_on = None
    if t_on is not None: ivs.append((t_on, 1e3))
    return ivs


def pwl_text(pts):
    out, last = [], -1.0
    for t, v in pts:
        if t <= last: t = last + 1e-9
        out.append(f'{t:.9g} {v:.9g}'); last = t
    return ' '.join(out)


def ctl_pwl(intervals, rise=1e-4, fall=1e-4, tend=100.0, ramp=None):
    """0/1 control waveform, 1 inside each (t_on, t_off) interval (an interval may start before t = 0); ramp: rise
    linearly over that time instead of 'rise'"""
    r = ramp or rise
    pts = []
    v0 = 1.0 if any(a <= 0.0 < b for a, b in intervals) else 0.0
    pts.append((0.0, v0))
    for a, b in intervals:
        if a > 0.0:
            pts += [(a, 0.0), (a + r, 1.0)]
        if 0.0 < b < tend:
            pts += [(b, 1.0), (b + fall, 0.0)]
    pts.append((tend + 1.0, pts[-1][1]))
    return pwl_text(sorted(pts))


# ------------------------------------------------------------------------------------------------ deck
def deck(c, out):
    L = [f'* om_upstream.py: {c["tag"]}',
         f'.param vmin={c["vmin"]} hdrv=2.5 ilme=0.49',
         OA, OPU, LMEB]
    if c['drv'] == 'beh':
        L.append(DRV_BEH)
    else:
        import tipatch
        L.append(DRV_TIP.format(M=tipatch.models_dir()))
    L += [f'.model JMOD NJF(VTO=-2.5 BETA=6m LAMBDA=0.01 CGS={c["cj"][0]} CGD={c["cj"][1]})',
          '.model SWR SW(RON=0.05 ROFF=1e9 VT=0.5 VH=0.1)',
          '.model SWDG SW(RON=25 ROFF=1e9 VT=0.5 VH=0.05)',
          '.model DCL D(IS=1n N=1.8 RS=0.5)']
    ib, vos, v1, v2 = c['ib'], c['vos'], c['v1'], c['v2']
    op = lambda p, n, o, vp, vn, **k: (f' {p} {n} {o} {vp} {vn} OPU ibp={k.get("ib", ib)} ibn={k.get("ib", ib)} '
                                        f'vos={k.get("vos", vos)} v1={v1} v2={v2} h={k.get("h", 0.6)} '
                                        f'ilim={k.get("ilim", 0.04)}')
    op56 = lambda p, n, o, vp, vn, **k: op(p, n, o, vp, vn, ib=0, vos=c['vos56'], **k)
    opm = op56 if c['m1656'] else op          # the master's stages at a mute node (U5A, U23A, U26A, U13A)
    ops = op56 if c['s1656'] else op          # the strips' post-amp U2A
    pts = bus_pwl(c)
    ok = ok_times(c)
    tend = c['tstop'] + 1
    # ---------------- rails
    if c.get('rails'):     # separate +VBUS / -VBUS waveforms (om_upstream_skew.py)
        L += [f'VBP vbp 0 PWL({pwl_text(list(c["rails"]["p"]) + [(c["tstop"] + 1.0, c["rails"]["p"][-1][1])])})',
              f'VBN vbn 0 PWL({pwl_text(list(c["rails"]["n"]) + [(c["tstop"] + 1.0, c["rails"]["n"][-1][1])])})']
    else:
        L += [f'VBP vbp 0 PWL({pwl_text(pts)})', 'EVBN vbn 0 vbp 0 -1']
    L += [
          '* strip rails (10R + 220u VA, 10R + 47u VL) and the parts not modelled (~80 mA VA rail to rail, 10 mA VL)',
          'RS1 vbp svp 10', 'CS1 svp 0 220u', 'RS2 vbn svn 10', 'CS2 svn 0 220u',
          'BSL svp svn I=0.08*max(0,tanh((V(svp)-V(svn))/2))',
          'RS4 vbn svl 10', 'CS6 svl 0 47u', 'BSLL 0 svl I=0.01*max(0,tanh(-V(svl)/1))',
          'RS3 vbp spl 10', 'CS5 spl 0 47u', 'BSLP spl 0 I=0.01*max(0,tanh(V(spl)/1))',
          'DS16 0 svp DCL', 'DS17 svn 0 DCL']
    if c['sw2c'] is None:
        L += ['RVAI vbp vapi 1m', 'RVAN vbn vani 1m']
    else:
        # ideal symmetric switch: closes with a linear ramp tr2c, 'delay' after RAIL_OK; opens 0.1 ms after RAIL_OK falls
        ivs = [(a + c['sw2c'] if a > 0 else a, b + 1e-4) for a, b in ok]
        L += [f'VG2C g2c 0 PWL({ctl_pwl(ivs, tend=tend, ramp=c["tr2c"], fall=1e-5)})',
              f'VS2C s2c 0 PWL({ctl_pwl([(a - 1e-4 if a > 0 else a, b) for a, b in ivs], tend=tend, fall=1e-5)})',
              'BVAP vapx 0 V=V(vbp)*V(g2c)', 'BVAN vanx 0 V=V(vbn)*V(g2c)',
              'S2CP vapx vapi s2c 0 SWR', 'S2CN vanx vani s2c 0 SWR']
    L += ['* master rails: VA 1R + 470u, VP 2R2 + 1000u + 2 x 10u, VL 10R + 47u; loads beyond the modelled units',
          'RA1 vapi vap 1', 'CA1 vap 0 470u', 'RA2 vani van 1', 'CA2 van 0 470u',
          'BAL vap van I=0.10*max(0,tanh((V(vap)-V(van))/2))',
          'RP1 vapi vpp 2.2', 'CP1 vpp 0 1020u', 'RP2 vani vpn 2.2', 'CP2 vpn 0 1020u',
          'BPL vpp vpn I=0.011*max(0,tanh((V(vpp)-V(vpn))/2))',
          'RL1 vbp mpl 10', 'CL1 mpl 0 47u', 'RL2 vbn mvl 10', 'CL2 mvl 0 47u',
          'BMLL mpl mvl I=0.02*max(0,tanh((V(mpl)-V(mvl))/2))',
          '* reverse clamps (the ICs\' supply ESD paths): a rail cannot reverse by more than a diode',
          'DRA1 0 vap DCL', 'DRA2 van 0 DCL', 'DRP1 0 vpp DCL', 'DRP2 vpn 0 DCL']
    # ---------------- strip (one, lumped); routing DG413s on from ~5 V of strip supply
    sx = law(POS[c['sfad']])
    a5 = law(POS[c['sa5']])
    L += ['* ================= strip',
          'Brt srt 0 V=0.5*(1+tanh((V(svp)-V(svn)-5)/0.5))',
          '* EQ output (0 V) - C51 - EQOUT - 75R - insert normal - C10 - 47K - 1K - U7B follower',
          'C51 0 s_eqout 33u', 'R68 s_eqout 0 47k', 'R11 s_eqout s_ret 75', 'C10 s_ret s_c10 33u',
          'R12 s_c10 0 47k', 'R99 s_c10 s_u7bp 1k', 'C84 s_u7bp 0 100p',
          'XU7B' + op('s_u7bp', 's_presrc', 's_presrc', 'svp', 'svn'),
          'C11 s_presrc s_pre 100u', 'R13 s_pre 0 47k', 'C96 s_pre s_pfl 2.2u', 'R32 s_pfl 0 22k',
          'R16 s_pre s_q1d 4.7k', 'JQ1 s_q1d s_g 0 JMOD', 'R17 s_q1d s_q2d 4.7k', 'JQ2 s_q2d s_g 0 JMOD',
          'C81 s_q2d 0 10p', 'R42 svl s_g 220k', 'C28 s_g 0 100n',
          'XU3B' + op('s_q2d', 's_mute', 's_mute', 'svp', 'svn'),
          f'RV1a s_mute s_w {10e3 * (1 - sx) + 0.01}', f'RV1b s_w 0 {10e3 * sx + 0.01}',
          'C13 s_w s_fpin 2.2u', 'R18 s_fpin 0 100k', 'C82 s_fpin 0 10p',
          'XU2A' + ops('s_fpin', 's_u2am', 's_fpost', 'svp', 'svn'),
          'R19 s_fpost s_u2am 4.7k', 'C14 s_fpost s_u2am 100p', 'R38 s_u2am 0 2.2k',
          'C15 s_fpost s_post 100u', 'R35 s_post 0 47k']
    if c['aux'] == 'post':
        L += ['RAUXL s_post 0 2k', f'RV6a s_post s_a5w {10e3 * (1 - a5) + 0.01}', f'RV6b s_a5w 0 {10e3 * a5 + 0.01}']
    else:
        L += [f'RV6a s_mute s_a5w {10e3 * (1 - a5) + 0.01}', f'RV6b s_a5w 0 {10e3 * a5 + 0.01}']
    L += ['R24 s_a5w s_a5x 22k',
          '* pan 10K B dual at centre, U8B (L) / U3A (R) x1.22 with 3K3 back to the wiper',
          'RV8La s_post s_wl 5k', 'RV8Lb s_wl 0 5k', 'RV8Ra s_post s_wr 5k', 'RV8Rb s_wr 0 5k',
          'C79 s_wl 0 10p', 'C80 s_wr 0 10p',
          'XU8B' + op('s_wl', 's_u8bm', 's_pbl', 'svp', 'svn'),
          'R137 s_pbl s_u8bm 2.2k', 'C105 s_pbl s_u8bm 22p', 'R138 s_u8bm 0 10k', 'R136 s_pbl s_wl 3.3k',
          'XU3A' + op('s_wr', 's_u3am', 's_pbr', 'svp', 'svn'),
          'R140 s_pbr s_u3am 2.2k', 'C106 s_pbr s_u3am 22p', 'R141 s_u3am 0 10k', 'R139 s_pbr s_wr 3.3k',
          'C16 s_pbl s_panl 100u', 'R36 s_panl 0 47k', 'C17 s_pbr s_panr 100u', 'R37 s_panr 0 47k',
          'R26 s_panl s_r26 4.7k', 'SU9A s_r26 s_busl srt 0 SWDG',
          'R27 s_panr s_r27 4.7k', 'SU9B s_r27 s_busr srt 0 SWDG']
    if c['pan'] == 'on':     # SUBSRC = PANL / PANR, subs not routed: two 4K7 per side to AGND through the DG413s
        L += ['R28 s_panl s_r28 2.35k', 'SU10 s_r28 0 srt 0 SWDG', 'R29 s_panr s_r29 2.35k', 'SU11 s_r29 0 srt 0 SWDG']
    else:                    # SUBSRC = POST: four 4K7 from POST to AGND
        L += ['R28 s_post s_r28 1.175k', 'SU10 s_r28 0 srt 0 SWDG']
    L += ['* N strips: the modelled strip sees the bus voltage, the bus gets N times its current',
          'VSL s_busl s_busl2 0', 'ESL s_busl2 0 mixl 0 1', f'FSL 0 mixl VSL {c["N"]}',
          'VSR s_busr s_busr2 0', 'ESR s_busr2 0 mixr 0 1', f'FSR 0 mixr VSR {c["N"]}',
          'VSA s_a5x s_a5x2 0', 'ESA s_a5x2 0 aux5 0 1', f'FSA 0 aux5 VSA {c["Na5"]}']
    if c['Nsub'] or c['Nret']:
        L += group_feeds(c, op)
    # ---------------- master
    mx, cx, px, ax = law(POS[c['mfad']]), law(POS[c['crl']]), law(POS[c['phl']]), law(POS[c['a5m']])
    L += ['* ================= master (L; MIX R bus terminated by a copy of the L summer node)',
          'Bmdg mdg 0 V=0.5*(1+tanh((V(vap)-V(van)-5)/0.5))',
          'CBUSL mixl 0 1n', 'CBUSR mixr 0 1n', 'EMR mixr 0 mixl 0 1', 'RGC gcan 0 0.357',
          'XU1A' + op('gcan', 'gcbuf', 'gcbuf', 'vap', 'van'),
          'XU1B' + op('gcan', 'mixl', 'suml', 'vap', 'van'),
          'R11M suml mixl 4.7k', 'C11M suml mixl 100p',
          'XU2AM' + op('m_u2ap', 'm_u2am', 'mix_l', 'vap', 'van'),
          'R12M suml m_u2am 2.2k', 'R13M m_u2am mix_l 2.2k', 'C12M m_u2am mix_l 22p',
          'R14M gcbuf m_u2ap 2.2k', 'R15M m_u2ap 0 2.2k', 'C13M m_u2ap 0 22p',
          'R16M mix_l m_send 75', 'C16M m_send m_c16 33u', 'R17M m_c16 0 47k', 'R18M m_c16 m_u2bp 1k',
          'C17M m_u2bp 0 100p',
          'XU2BM' + op('m_u2bp', 'm_u2bo', 'm_u2bo', 'vap', 'van'),
          'R19M m_u2bo m_c18 75', 'C18M m_c18 pre_l 100u', 'R20M pre_l 0 47k',
          f'RV1Ma pre_l mw_l {10e3 * (1 - mx) + 0.01}', f'RV1Mb mw_l 0 {10e3 * mx + 0.01}']
    L += mute_in(c, 'mw_l', 'm_u5ap', 'C29M', 'R31M', '10p', 'mm')
    L += ['XU5A' + opm('m_u5ap', 'm_u5am', 'm_u5ao', 'vap', 'van'),
          'R33M m_u5ao m_u5am 4.7k', 'C33M m_u5ao m_u5am 100p', 'R34M m_u5am 0 2.2k',
          'R32M m_u5ao m_c34 47', 'C34M m_c34 post_l 100u', 'R35M post_l 0 47k',
          '* mono: POST_R is a copy of POST_L (coherent L = R)',
          'EPR post_r 0 post_l 0 1',
          'XU4B' + op('0', 'm_u4bm', 'mono_inv', 'vap', 'van'),
          'R41M post_l m_u4bm 10k', 'R42M post_r m_u4bm 10k', 'R43M mono_inv m_u4bm 10k', 'C39M mono_inv m_u4bm 100p',
          'XU6A' + op('0', 'm_u6am', 'mono', 'vap', 'van'),
          'R44M mono_inv m_u6am 10k', 'R45M m_u6am mono 10k', 'C40M mono m_u6am 22p',
          '* monitor source: POST_L (MIX) - 33u - 1M - DG413 SW2 - CRS_L 100K - OPA1656 follower - 100R - CRSB_L',
          'C111M post_l m_swml 33u', 'R105M m_swml 0 1meg', 'SU20 m_swml crs_l mdg 0 SWDG', 'R109M crs_l 0 100k',
          'XU21A' + op56('crs_l', 'crsb_lo', 'crsb_lo', 'vap', 'van'),
          'R110M crsb_lo crsb_l 100', 'R138M crsb_l m_mtr 100', 'RMTR m_mtr 0 6.7k',
          f'RV5Ma crsb_l crw_l {10e3 * (1 - cx) + 0.01}', f'RV5Mb crw_l 0 {10e3 * cx + 0.01}']
    L += mute_in(c, 'crw_l', 'm_u23ap', 'C124M', 'R125M', '22p', 'mc')
    L += ['XU23A' + opm('m_u23ap', 'cro_l', 'cro_l', 'vap', 'van'),
          f'RV6Ma crsb_l phw_l {10e3 * (1 - px) + 0.01}', f'RV6Mb phw_l 0 {10e3 * px + 0.01}']
    L += mute_in(c, 'phw_l', 'm_u26ap', 'C138M', 'R129M', '22p', 'mp')
    L += ['* phones composite: U26A + U27 LME49600 on +/-VP',
          'XU26A' + opm('m_u26ap', 'm_u26am', 'm_u27in', 'vpp', 'vpn', h=0.4, ilim=0.055),
          'XU27 m_u27in m_lmeo vpp vpn LMEB', 'R130M m_lmeo pho_l 2.2', 'R131M pho_l m_u26am 4.7k',
          'R132M m_u26am m_phg 2.2k', 'C196M m_phg 0 33u', 'C146M m_u27in m_u26am 100p',
          '* U26A input capacitance (SBOS450C Table 6.4: 20K || 8 pF differential, 2 pF common mode); round 3: without it',
          '* the node had no capacitance to ground and ngspice stopped there ("timestep too small") in 30 runs',
          'CU26IN m_u26am 0 10p']
    pmap = c['pho_map'] or ('series' if c['mute'] == 'relay' else 'none')
    if pmap == 'series':
        L += ['SK6NO pho_l phj_l rno 0 SWR', 'SK6NC phj_l 0 rnc 0 SWR']
    else:
        L += ['RK6 pho_l phj_l 0.05']
    L += ['RPHL phj_l 0 32', 'CPHL phj_l 0 220p',
          '* aux 5 master (never muted)',
          'CBUSA aux5 0 1n',
          'XU12A' + op('gcan', 'aux5', 'a5_sum', 'vap', 'van'),
          'R61M a5_sum aux5 22k', 'C62M a5_sum aux5 100p',
          'XU12B' + op('m_u12bp', 'm_u12bm', 'a5_mix', 'vap', 'van'),
          'R62M a5_sum m_u12bm 2.2k', 'R63M m_u12bm a5_mix 2.2k', 'C63M m_u12bm a5_mix 22p',
          'R64M gcbuf m_u12bp 2.2k', 'R65M m_u12bp 0 2.2k', 'C64M m_u12bp 0 22p',
          'C65M a5_mix a5_pt 33u',
          f'RV2Ma a5_pt a5_w {10e3 * (1 - ax) + 0.01}', f'RV2Mb a5_w 0 {10e3 * ax + 0.01}',
          'C66M a5_w m_u13ap 2.2u', 'R66M m_u13ap 0 100k', 'C70M m_u13ap 0 10p',
          'XU13A' + opm('m_u13ap', 'm_u13am', 'a5_out', 'vap', 'van'),
          'R67M a5_out m_u13am 4.7k', 'C69M a5_out m_u13am 100p']
    # ---------------- drivers, output maps, loads
    for nm, vin in (('ml', 'post_l'), ('mm', 'mono'), ('cl', 'cro_l'), ('a5', 'a5_out')):
        L += [f'XD{nm} {vin} {nm}_vop {nm}_von {nm}_sp {nm}_sn vap van DRVX',
              f'RXP{nm} {nm}_vop {nm}_vopr 22', f'CVP{nm} {nm}_vopr {nm}_sp 10u',
              f'RXN{nm} {nm}_von {nm}_vonr 22', f'CVN{nm} {nm}_vonr {nm}_sn 10.2u']
        if c['mute'] == 'relay' and nm != 'a5':
            L += [f'SNOP{nm} {nm}_sp {nm}_xp rno 0 SWR', f'SNCP{nm} {nm}_xp 0 rnc 0 SWR',
                  f'SNON{nm} {nm}_sn {nm}_xn rno 0 SWR', f'SNCN{nm} {nm}_xn 0 rnc 0 SWR']
        elif c['mute'].startswith('shunt') and nm != 'a5':   # option 1: line = Sense node, NC to ground, NO unused
            L += [f'RWP{nm} {nm}_sp {nm}_xp 1m', f'SNCP{nm} {nm}_xp 0 rnc 0 SWR',
                  f'RWN{nm} {nm}_sn {nm}_xn 1m', f'SNCN{nm} {nm}_xn 0 rnc 0 SWR']
        else:
            L += [f'RWP{nm} {nm}_sp {nm}_xp 1m', f'RWN{nm} {nm}_sn {nm}_xn 1m']
        L += [f'CCP{nm} {nm}_xp 0 100p', f'RRP{nm} {nm}_xp 0 10k', f'CCN{nm} {nm}_xn 0 100p', f'RRN{nm} {nm}_xn 0 10k']
    # ---------------- mute control (precomputed from the rail waveform)
    trl = c['tsh'] if (c['tsh'] is not None and c['mute'].startswith('shunt')) else c['tmute']
    rel = [(a + trl if a > 0 else a, b) for a, b in ok]
    rel = [(a, b) for a, b in rel if a < b]
    L.append(f'VRNO rno 0 PWL({ctl_pwl([(a + 3e-3 if a > 0 else a, b + 8.5e-3) for a, b in rel], tend=tend)})')
    ncl, t0 = [], -10.0                     # NC closed outside the relay-on intervals (opens 0.5 ms after energising)
    for a, b in rel:
        ncl.append((t0, a + 0.5e-3 if a > 0 else a)); t0 = b + 9.5e-3
    ncl.append((t0, 1e3))
    L.append(f'VRNC rnc 0 PWL({ctl_pwl([(a, b) for a, b in ncl if b > a], tend=tend)})')
    jon = []
    for a, b in ok:
        if a > 0:
            a = a + c['tmute']
            if c['sw2c'] is not None: a = max(a, a - c['tmute'] + c['sw2c'] + c['tr2c'])
        jon.append((a, b + c['tjd']))
    jon = [(a, b) for a, b in jon if a < b]
    L += [f'VGT gt 0 PWL({ctl_pwl(jon, tend=tend)})',
          f'Bgd 0 gd I=(V(gt)>V(gd)) ? (V(gt)-V(gd))/{c["tgon"]} : (V(gt)-V(gd))/{c["tgoff"]}',
          'Cgd gd 0 1', 'Rgd gd 0 1e12',
          'Bmg mg 0 V=V(mvl)*V(gd)']
    # leak every top-level node (floating nodes behind open switches)
    nodes, inside = set(), False
    for line in L:
        for ln in line.split('\n'):
            t = ln.split()
            if not t: continue
            if t[0].lower() == '.subckt': inside = True; continue
            if t[0].lower() == '.ends': inside = False; continue
            if inside or ln.startswith(('.', '*', '+')) or t[0][0] not in 'RCJXSBEFVD': continue
            if t[0][0] == 'X': nodes.update(t[1:-1] if '=' not in ln else [x for x in t[1:] if '=' not in x][:-1])
            elif t[0][0] == 'J': nodes.update(t[1:4])
            else: nodes.update(t[1:3])
    nodes -= {'0'}
    L += [f'RLK{i} {n} 0 1e10' for i, n in enumerate(sorted(nodes))]
    # the vectors the tables read (all of them for the short 'facts' runs); output grid ostep (default: 1 ms from cold,
    # 0.5 ms for interruptions, the internal step otherwise), internal step <= step. Small files: the disk was full.
    vec = ('mixl suml phj_l pho_l a5_sum a5_out ml_sp ml_sn ml_xp ml_xn mm_sp mm_sn mm_xp mm_xn cl_sp cl_sn cl_xp cl_xn '
           'a5_sp a5_sn a5_xp a5_xn').split()
    if c['allvec']:
        vec += ('vbp vap vpp mvl gd mix_l pre_l mw_l m_u5ap m_u5ao post_l mono crs_l crsb_l crw_l m_u23ap cro_l phw_l '
                'm_u26ap aux5 m_u13ap s_presrc s_pre s_mute s_fpin s_fpost s_post s_pbl s_panl s_busl').split()
    vec += [v for v in c['vec_extra'] if v not in vec]
    ostep = c['ostep'] or (1e-3 if c['start'] == 'off' else (5e-4 if c['intr'] else c['step']))
    # round 3: the RAW time vector's last point and largest step, printed before 'linearize' pads an aborted run
    L += ['.options reltol=1e-4 abstol=1e-11 vntol=1e-7 method=gear itl4=50',
          '.control', 'set noaskquit', 'set wr_singlescale',
          f'tran {ostep} {c["tstop"]} 0 {c["step"]}' + (' uic' if c['start'] == 'off' else ''),
          'let om_nt = length(time)', 'let om_tl = time[om_nt-1]',
          'let om_dt = vecmax(time[1,om_nt-1] - time[0,om_nt-2])', 'echo "OMCHK" $&om_tl $&om_nt $&om_dt',
          f'linearize {" ".join("v(" + v + ")" for v in vec)}',
          f'wrdata {out} ' + ' '.join(f'v({v})' for v in vec), 'quit', '.endc', '.end']
    text = '\n'.join(L)
    if c['units']:            # per-unit offsets: replace ibp / ibn / vos on the named instance lines
        lines = text.split('\n')
        for i, ln in enumerate(lines):
            t0 = ln.split(' ', 1)[0]
            if t0 in c['units']:
                for k, v in c['units'][t0].items():
                    ln, nsub = re.subn(rf'\b{k}=\S+', f'{k}={v:.6g}', ln)
                    assert nsub == 1, (t0, k)
                lines[i] = ln
        assert all(any(l.split(' ', 1)[0] == u for l in lines) for u in c['units']), c['units']
        text = '\n'.join(lines)
    return text, ['t'] + vec


def group_feeds(c, op):
    """The group modules' feeds onto MIX L (boards/group/group.net), each lumped like the strip: one sub pan injected
    Nsub times (its "Sub to MIX" SW1 pressed) and one stereo-return L side injected Nret times (SW4 / SW8 "Return MIX";
    two returns per group module). Group rails: the strips' (both are 10R + capacitor branches from the bus).
      sub: insert return C12 33u - R12 47K - R13 1K - U2B follower - R14 75R - C14 100u - S_PRE (R15 47K) - RV1 sub fader
           10K A - C15 2.2u - U3A + (R16 100K, C18 10p) x3.14 (R18 4K7 || C19 100p, R19 2K2) - R17 47R - C20 100u -
           S_POST (R20 47K, R25 22K to the unpressed AFL key, U4 DRV135 VIN ~10K, pan) - RV2 pan 10K B dual at centre -
           U3B / U3A' x1.22 (R124 2K2 || 22p, R125 10K, R123 3K3 back to the wiper) - C29 100u - S_PANL (R21 47K) - R23
           4K7 - SW1 - MIX L. The sub's summer / re-inverter are not modelled (their DC is blocked by C12).
      return: receiver (OPA1656, VOS only: taken as 0) - C54 33u - RT_PREL (R49 47K, R65 43K to the unpressed PFL key) -
           RV4 return level 10K A - C56 2.2u - U9A + (R51 100K, C60 10p) follower (R52 4K7 || C59 100p) - C61 100u -
           RT_RTNL (R54 47K; R61 / R63 4K7 to the unpressed sub keys' AGND) - R59 4K7 - SW4 - MIX L."""
    gx = law(POS[c['gfad']])
    L = ['* ================= group feeds on MIX L (sub pan x Nsub, stereo-return side x Nret)',
         'C12G 0 g_c12 33u', 'R12G g_c12 0 47k', 'R13G g_c12 g_u2bp 1k', 'C13G g_u2bp 0 100p',
         'XU2BG' + op('g_u2bp', 'g_u2bo', 'g_u2bo', 'svp', 'svn'),
         'R14G g_u2bo g_c14 75', 'C14G g_c14 g_spre 100u', 'R15G g_spre 0 47k',
         f'RV1Ga g_spre g_sw {10e3 * (1 - gx) + 0.01}', f'RV1Gb g_sw 0 {10e3 * gx + 0.01}',
         'C15G g_sw g_u3ap 2.2u', 'R16G g_u3ap 0 100k', 'C18G g_u3ap 0 10p',
         'XU3AG' + op('g_u3ap', 'g_u3am', 'g_u3ao', 'svp', 'svn'),
         'R18G g_u3ao g_u3am 4.7k', 'C19G g_u3ao g_u3am 100p', 'R19G g_u3am 0 2.2k',
         'R17G g_u3ao g_c20 47', 'C20G g_c20 g_spost 100u', 'R20G g_spost 0 47k', 'R25G g_spost 0 22k',
         'RDRVG g_spost 0 10k',
         'RV2La g_spost g_pwl 5k', 'RV2Lb g_pwl 0 5k', 'RV2Ra g_spost g_pwr 5k', 'RV2Rb g_pwr 0 5k',
         'C25G g_pwl 0 10p', 'C26G g_pwr 0 10p',
         'XU3BG' + op('g_pwl', 'g_u3bm', 'g_pbl', 'svp', 'svn'),
         'R124G g_pbl g_u3bm 2.2k', 'C96G g_pbl g_u3bm 22p', 'R125G g_u3bm 0 10k', 'R123G g_pbl g_pwl 3.3k',
         'XU3RG' + op('g_pwr', 'g_u3rm', 'g_pbr', 'svp', 'svn'),
         'R126G g_pbr g_u3rm 2.2k', 'C97G g_pbr g_u3rm 22p', 'R127G g_u3rm 0 10k', 'R128G g_pbr g_pwr 3.3k',
         'C30G g_pbr g_spanr 100u', 'R22G g_spanr 0 47k', 'R24G g_spanr 0 4.7k',
         'C29G g_pbl g_spanl 100u', 'R21G g_spanl 0 47k', 'R23G g_spanl g_subx 4.7k',
         'VSG g_subx g_subx2 0', 'ESG g_subx2 0 mixl 0 1', f'FSG 0 mixl VSG {c["Nsub"]}',
         'C54G 0 g_rtprel 33u', 'R49G g_rtprel 0 47k', 'R65G g_rtprel 0 43k',
         f'RV4Ga g_rtprel g_rtwl {10e3 * (1 - gx) + 0.01}', f'RV4Gb g_rtwl 0 {10e3 * gx + 0.01}',
         'C56G g_rtwl g_u9ap 2.2u', 'R51G g_u9ap 0 100k', 'C60G g_u9ap 0 10p',
         'XU9AG' + op('g_u9ap', 'g_u9am', 'g_rtbl', 'svp', 'svn'),
         'R52G g_rtbl g_u9am 4.7k', 'C59G g_rtbl g_u9am 100p',
         'C61G g_rtbl g_rtrtnl 100u', 'R54G g_rtrtnl 0 47k', 'R61G g_rtrtnl 0 4.7k', 'R63G g_rtrtnl 0 4.7k',
         'R59G g_rtrtnl g_rtx 4.7k', 'VRG g_rtx g_rtx2 0', 'ERG g_rtx2 0 mixl 0 1', f'FRG 0 mixl VRG {c["Nret"]}']
    return L


def mute_in(c, wiper, plus, cname, rname, cin, tag):
    """coupling cap, 100K, input C and the optional J112 ladder between the pot wiper and the op-amp + input"""
    m = c['mute']
    if m.endswith('jref'):   # C - 4K7 - J112 - 4K7 - J112 - + input (100K and Cin at the + input)
        return [f'{cname} {wiper} {tag}_a 2.2u', f'R{tag}1 {tag}_a {tag}_b 4.7k', f'J{tag}1 {tag}_b mg 0 JMOD',
                f'R{tag}2 {tag}_b {plus} 4.7k', f'J{tag}2 {plus} mg 0 JMOD',
                f'{rname} {plus} 0 100k', f'C{tag}in {plus} 0 {cin}']
    if m.endswith('jpre'):   # wiper - 4K7 - J112 - 4K7 - J112 - C - + input
        return [f'R{tag}1 {wiper} {tag}_b 4.7k', f'J{tag}1 {tag}_b mg 0 JMOD', f'R{tag}2 {tag}_b {tag}_c 4.7k',
                f'J{tag}2 {tag}_c mg 0 JMOD', f'{cname} {tag}_c {plus} 2.2u',
                f'{rname} {plus} 0 100k', f'C{tag}in {plus} 0 {cin}']
    return [f'{cname} {wiper} {plus} 2.2u', f'{rname} {plus} 0 100k', f'C{tag}in {plus} 0 {cin}']


# ------------------------------------------------------------------------------------------------ running
BADLOG = re.compile(r'aborted|timestep too small|singular matrix|doAnalyses', re.I)


def check_run(c, text, log):
    """round 3: the three conditions a run must meet to count; '' if it does, else the reason"""
    if re.search(r'^\s*\.options\b[^\n]*\binterp\b', text, re.I | re.M):
        return '.options interp'
    m = BADLOG.search(log)
    if m:
        return 'ngspice: ' + m.group(0)
    m = re.search(r'OMCHK\s+(\S+)\s+(\S+)\s+(\S+)', log)
    if not m:
        return 'no OMCHK line (raw time vector not checked)'
    tl, dtmax = float(m.group(1)), float(m.group(3))
    if tl < c['tstop'] * (1 - 1e-5):
        return f'raw time vector ends at {tl:g} s < tstop {c["tstop"]:g} s'
    if dtmax > c['step'] * 1.001:
        return f'hole in the raw time vector: step {dtmax:g} s > {c["step"]:g} s'
    return ''


def run(p, xform=None):
    """one run, checked (check_run); a failed run is retried once with a 4x finer maximum step (the output grid kept);
    a run that still fails comes back with every vector NaN (tables print REJ). c['_tries'] / c['_why'] record it.
    xform: optional text transform applied to the deck (om_upstream_skew.py)."""
    c0 = dict(DEF); c0.update(p)
    why = []
    for attempt in range(2):
        c = dict(c0)
        if attempt:
            c['ostep'] = c0['ostep'] or (1e-3 if c0['start'] == 'off' else (5e-4 if c0['intr'] else c0['step']))
            c['step'] = c0['step'] / 4
        base = os.path.join(RAW, f'om_upstream_{c["tag"]}_{os.getpid()}')
        out, cir = base + '.txt', base + '.cir'
        if os.path.exists(out): os.unlink(out)
        text, cols = deck(c, out)
        if xform: text = xform(text, c)
        open(cir, 'w').write(text)
        try:
            r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=TIMEOUT)
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            log = f'TIMEOUT ({TIMEOUT} s): run simulation(s) aborted'
        bad = check_run(c, text, log)
        if not bad and not os.path.exists(out): bad = 'no output file'
        if not bad:
            d = np.loadtxt(out)
            if d.ndim != 2 or abs(d[-1, 0] - c['tstop']) > 1.5e-3:
                bad = f'output grid ends at {d[-1, 0] if d.ndim == 2 else "?"}'
        if os.path.exists(out): os.unlink(out)
        if not bad:
            if not KEEP: os.unlink(cir)             # OM_KEEP=1 keeps the decks
            c['_tries'], c['_why'] = attempt + 1, why
            return c, {k: d[:, i] for i, k in enumerate(cols)}
        why.append(bad)
        if not KEEP and os.path.exists(cir): os.unlink(cir)
    c = dict(c0); c['_tries'], c['_why'] = 2, why
    nan = np.full(2, np.nan)
    d = {k: nan.copy() for k in cols}; d['t'] = np.array([0.0, c['tstop']])
    return c, d


def accounting(res):
    """the run accounting printed at the end of each invocation (round 3)"""
    cs = [c for c, d in res]
    first = sum(1 for c in cs if c['_tries'] == 1)
    L = [f'\n=== Run accounting (round 3 checks: no abort message, raw time vector to tstop without holes, no '
         f'.options interp): {len(cs)} runs, {first} good at the first attempt']
    rej, ret = [], []
    for c in cs:
        if c['_tries'] == 2:
            (rej if len(c['_why']) == 2 else ret).append(c)
    L.append(f'retried with a 4x finer maximum step and then good: {len(ret)}; REJECTED (tables print REJ): {len(rej)}')
    for c in ret + rej:
        L.append(f'  {"rejected" if c in rej else "retried "} {c["tag"]}: mute={c["mute"]} start={c["start"]} '
                 f'intr={c["intr"]} sw2c={c["sw2c"]} N={c["N"]} ib={c["ib"]:g}: ' + ' / '.join(c['_why']))
    return '\n'.join(L)


def runmany(ps, workers, fn=run):
    if workers <= 1:
        return [fn(p) for p in ps]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(fn, ps))


class REJR(dict):
    """measure() of a rejected run: every quantity NaN (printed REJ)"""
    def get(self, k, default=None): return float('nan')
    def __getitem__(self, k): return float('nan')


# ------------------------------------------------------------------------------------------------ measures
OUTS = {'main L': ('ml_xp', 'ml_xn'), 'mono': ('mm_xp', 'mm_xn'), 'C/R L': ('cl_xp', 'cl_xn'), 'aux 5': ('a5_xp', 'a5_xn')}


def sig(d, o):
    if o == 'phones L': return d['phj_l'], None
    a, b = OUTS[o]
    return d[a] - d[b], (d[a] + d[b]) / 2


def win(d, a, b):
    m = (d['t'] >= a) & (d['t'] < b)
    return {k: v[m] for k, v in d.items()}


def pk(x):
    return float(np.max(np.abs(x))) if len(x) else 0.0


def spk(x):
    """signed value of the largest excursion"""
    if not len(x): return 0.0
    i = int(np.argmax(np.abs(x))); return float(x[i])


def settle(t, x, lim, t0):
    """first time after which |x| stays below lim (from t0); None if never within the window"""
    m = t >= t0
    tt, xx = t[m], np.abs(x[m])
    big = np.where(xx >= lim)[0]
    if not len(big): return t0
    if big[-1] == len(tt) - 1: return None
    return float(tt[big[-1] + 1])


def mv(x):
    if x is None: return '     n/a'
    if x != x: return '     REJ'
    return f'{x * 1e3:8.2f}' if abs(x) < 0.99995 else f'{x * 1e3:8.0f}'


def t_unmute(c):
    """un-mute (relay NO closes / J112 gates start to ramp) of the first RAIL_OK interval that starts after t = 0"""
    for a, b in ok_times(c):
        if a > 0:
            t = a + c['tmute']
            if c['mute'].startswith('shunt') and c['tsh'] is not None:
                t = a + c['tsh']                   # the shunt's release (the input mute, if any, released earlier)
            if c['sw2c'] is not None and c['mute'] in ('jref', 'jpre'):
                t = max(t, a + c['sw2c'] + c['tr2c'])
            return t
    return None


def measure(c, d, o):
    """'up' runs (from cold): 'up' = peak before the un-mute (for 'none': the whole power-up), 'un' = the step at the
    un-mute relative to the value just before, s10 / s1 = time after which the Sense-node difference stays below
    10 mV / 1 mV (= the largest step a contact closing then would make), 'at' = Sense value at 2.95 s.
    'down' runs (settled start): 'dn' = peak from the fall on, relative to the settled value before it.
    'intr' runs: 'ev' = peak from the fall to the re-arm, relative to before; 'un' = the step at the re-arm."""
    x, cm = sig(d, o)
    if not np.isfinite(x).any(): return REJR()          # a rejected run (round 3)
    t = d['t']
    r = {}
    tu = t_unmute(c)
    if o in OUTS:
        a_, b_ = OUTS[o]
        xs = d[a_.replace('_x', '_s')] - d[b_.replace('_x', '_s')] if a_.replace('_x', '_s') in d else x
    else:
        xs = d['pho_l']
    if c['start'] == 'off':
        m = t < tu - 1e-3
        r['up'], r['up_cm'] = spk(x[m]), (spk(cm[m]) if cm is not None else None)
        r['up_t'] = float(t[m][np.argmax(np.abs(x[m]))])
        a = (t >= tu - 3e-3) & (t < tu - 1e-3); b = (t >= tu) & (t < tu + 1.0)
        x0 = float(np.mean(x[a])); r['un'] = spk(x[b] - x0)
        r['un_cm'] = spk(cm[b] - float(np.mean(cm[a]))) if cm is not None else None
        ref = float(np.mean(xs[(t > c['tstop'] - 0.05)]))     # the output's standing DC (C/R, phones, aux: IB x 100K)
        r['s10'] = settle(t, xs - ref, 0.01, 0.0); r['s1'] = settle(t, xs - ref, 0.001, 0.0)
        r['at'] = float(np.interp(min(2.95, c['tstop']), t, xs))
        return r
    pre = (t >= c['tdown'] - 0.01) & (t < c['tdown'] - 1e-3)
    x0 = float(np.mean(x[pre])); c0 = float(np.mean(cm[pre])) if cm is not None else 0.0
    m = t >= c['tdown'] - 1e-3
    if c['intr'] and tu is not None: m &= t < tu - 1e-3
    key = 'ev' if c['intr'] else 'dn'
    r[key], r[key + '_cm'] = spk(x[m] - x0), (spk(cm[m] - c0) if cm is not None else None)
    r[key + '_t'] = float(t[m][np.argmax(np.abs(x[m] - x0))]) - c['tdown']
    if c['intr'] and tu is not None and tu < c['tstop']:
        a = (t >= tu - 3e-3) & (t < tu - 1e-3); b = (t >= tu) & (t < tu + 1.0)
        x1 = float(np.mean(x[a])); r['un'] = spk(x[b] - x1)
        r['un_cm'] = spk(cm[b] - float(np.mean(cm[a]))) if cm is not None else None
    return r


def upstream(c, d, c0, d0, o):
    """the upstream share: the waveform difference against the same run without upstream offsets (same time grid)"""
    x, _ = sig(d, o); x0, _ = sig(d0, o)
    n = min(len(x), len(x0))
    return spk(x[:n] - x0[:n])


# ------------------------------------------------------------------------------------------------ cases and tables
O5 = ('main L', 'mono', 'C/R L', 'phones L', 'aux 5')
LEV = {'A': dict(mfad='0', crl='0', phl='0'), 'B': dict(mfad='0', crl='max', phl='max'),
       'C': dict(mfad='top', crl='max', phl='max')}
LEVTXT = {'A': 'master fader, C/R, phones at "0"', 'B': 'master fader "0", C/R and phones max',
          'C': 'master fader top, C/R and phones max'}
IB = {'typ': dict(ib=60e-9, vos=1e-4, vos56=0.5e-3), 'max': dict(ib=250e-9, vos=1e-4, vos56=0.5e-3),
      'mxv': dict(ib=250e-9, vos=-5e-4, vos56=1e-3)}     # mxv: VOS at its maximum in every unit, adding (a bound)
ZERO = dict(ib=0, vos=0, vos56=0, N=0, Na5=0)
UP = dict(start='off', tdown=100, tstop=3.95)
DN = dict(start='on', tdown=0.05, tstop=0.75)
MODEL = {'beh3': dict(drv='beh', vmin=3), 'beh0': dict(drv='beh', vmin=0), 'tip': dict(drv='tip', vmin=3)}
MUTES = ('none', 'relay', 'jref', 'jpre')
MUTETXT = {'none': '(a) no output mute', 'relay': '(b) as built, relays', 'jref': '(c) J112 at the + input',
           'jpre': "(c') J112 ahead of the cap", 'shunt': '(b1) option 1, shunt contacts',
           'shunt+jref': '(b1)+(c) shunt + J112 at + in', 'shunt+jpre': "(b1)+(c') shunt + J112 ahead"}


def key(p):
    return tuple(sorted((k, str(v)) for k, v in p.items() if k != 'tag'))


class Book:
    """collects run definitions, runs each distinct one once, hands back (c, d)"""
    def __init__(self): self.ps, self.res = {}, {}
    def add(self, p):
        k = key(p)
        if k not in self.ps: self.ps[k] = dict(p, tag=f'r{len(self.ps)}')
        return k
    def run(self, workers):
        todo = [p for k, p in self.ps.items() if k not in self.res]
        for p, r in zip(todo, runmany(todo, workers)): self.res[key(p)] = r
    def get(self, p): return self.res[key(p)]


def cell(r, k, cm=False):
    v = r.get(k)
    s = mv(v) if v is not None else '      --'
    if cm and r.get(k + '_cm') is not None: s += f' ({mv(r[k + "_cm"]).strip()})'
    return s


def plan_main(B):
    P = []
    for model in ('beh3',):
        for mute in MUTES:
            B.add(dict(UP, **MODEL[model], **ZERO, mute=mute)); B.add(dict(DN, **MODEL[model], **ZERO, mute=mute))
            for ib in ('typ', 'max'):
                for n in (0, 1, 8, 24):
                    P.append(B.add(dict(UP, **MODEL[model], **IB[ib], N=n, Na5=24, mute=mute, **LEV['A'])))
                for lv in ('B', 'C'):
                    B.add(dict(UP, **MODEL[model], **IB[ib], N=24, Na5=24, mute=mute, **LEV[lv]))
                for n in (0, 24):
                    for lv in ('A', 'C'):
                        B.add(dict(DN, **MODEL[model], **IB[ib], N=n, Na5=24, mute=mute, **LEV[lv]))
            for lv in ('A', 'C'):
                B.add(dict(UP, **MODEL[model], **IB['mxv'], N=24, Na5=24, mute=mute, **LEV[lv]))
                B.add(dict(DN, **MODEL[model], **IB['mxv'], N=24, Na5=24, mute=mute, **LEV[lv]))
    return P


def table_main(B):
    L = []
    for kind, base in (('POWER-UP from cold (rails 0 -> +/-17 V together in 0.18 s)', UP),
                       ('POWER-DOWN from a settled console (rails 17 -> 0 V together at 0.25 V/ms; fall starts at 0)', DN)):
        up = base is UP
        L.append(f'\n=== {kind}; beh vmin 3 (DRV135 and op-amps); strip faders "0", pan centre, PAN on, aux post ===')
        if up:
            L.append('Per output: peak before the un-mute [for (a): the whole power-up] / step at the un-mute (relative to just '
                     'before; for (a) ~0: nothing changes there) / time (s) from which the Sense-node difference (phones: the '
                     'jack) stays within 10 mV, 1 mV of its final value [the step a contact closing then would make, less the '
                     'standing DC]. Differential mV at the connector (CM in brackets for main L). IB: typ = 60 nA, VOS +0.1 mV; '
                     'max = 250 nA, VOS +0.1 mV; mxv = 250 nA and VOS -0.5 mV adding in every unit (a bound).')
        else:
            L.append('Per output: peak from the fall on, relative to the settled value before it (differential mV; CM for main L). '
                     'Phones: relative to its standing DC (IB x 100K at U26A, DC gain 1).')
        hdr = f'{"config":31s} {"IB":3s} {"N":>2s} {"lev":3s}'
        for o in O5: hdr += f' | {o:^27s}' if up else f' | {o:^16s}'
        L.append(hdr)
        for mute in MUTES:
            rows = [('drv-only', None, 0, 'A')] + [(ib, ib, n, 'A') for ib in ('typ', 'max') for n in (0, 1, 8, 24)] + \
                   [(ib, ib, 24, lv) for ib in ('typ', 'max') for lv in ('B', 'C')] + [('mxv', 'mxv', 24, lv) for lv in ('A', 'C')]
            if not up:
                rows = [('drv-only', None, 0, 'A')] + [(ib, ib, n, lv) for ib in ('typ', 'max') for n in (0, 24)
                                                       for lv in ('A', 'C')] + [('mxv', 'mxv', 24, lv) for lv in ('A', 'C')]
            for lab, ib, n, lv in rows:
                p = dict(base, **MODEL['beh3'], **(ZERO if ib is None else dict(IB[ib], N=n, Na5=24)), mute=mute,
                         **({} if ib is None else LEV[lv]))
                c, d = B.get(p)
                s = f'{MUTETXT[mute]:31s} {lab:3s} {n:2d} {lv:3s}' if ib else f'{MUTETXT[mute]:31s} {"drv-only (no upstream offsets)":40s}'[:43]
                for o in O5:
                    r = measure(c, d, o)
                    if up:
                        st = f'{r["s10"]:.2f}' if r['s10'] is not None else '>3.9'
                        st1 = f'{r["s1"]:.2f}' if r['s1'] is not None else '>3.9'
                        s += f' | {cell(r, "up", o == "main L"):>9s}/{cell(r, "un").strip():>6s} {st:>4s},{st1:>4s}'
                    else:
                        s += f' | {cell(r, "dn", o == "main L"):>16s}'
                L.append(s)
            L.append('')
    return '\n'.join(L)


def plan_models(B):
    var = [('beh vmin 3 (reference)', dict(**MODEL['beh3'])), ('beh vmin 0', dict(**MODEL['beh0'])),
           ('tip (TI DRV134 patched), op-amps beh vmin 3', dict(**MODEL['tip'])),
           ('IB onset 1.0-1.5 V total ("early")', dict(**MODEL['beh3'], v1=1.0, v2=1.5)),
           ('IB onset 4.0-4.5 V total ("late")', dict(**MODEL['beh3'], v1=4.0, v2=4.5)),
           ('IB at full value in a 10 mV step at 1.5 V', dict(**MODEL['beh3'], v1=1.5, v2=1.51)),
           ('rail ramp 30 ms (no soft start)', dict(**MODEL['beh3'], tr=0.03)),
           ('strips: aux sends pre (POST load 4.5K)', dict(**MODEL['beh3'], aux='pre')),
           ('strips: PAN off (subs from POST)', dict(**MODEL['beh3'], pan='off')),
           ('strips: fader at the top', dict(**MODEL['beh3'], sfad='top'))]
    for _, v in var:
        for mute in ('none', 'jref'):
            for base in (UP, DN):
                B.add(dict(base, **v, **IB['typ'], N=24, Na5=24, mute=mute, **LEV['A']))
                B.add(dict(base, **v, **ZERO, mute=mute, **LEV['A']))
    return var


def table_models(B, var):
    L = ['\n=== Model and circuit variants: N = 24 coherent, IB typ, levels A; peak differential mV (main L CM in brackets); '
         '"up." = the upstream share (waveform minus the same run without upstream offsets) ===']
    hdr = f'{"variant":44s} {"run":11s}'
    for o in O5: hdr += f' | {o:^22s}'
    L.append(hdr)
    for name, v in var:
        for mute, base, what in (('none', UP, 'up, (a)'), ('none', DN, 'down, (a)'), ('jref', UP, 'release (c)'),
                                 ('jref', DN, 'engage (c)')):
            p = dict(base, **v, **IB['typ'], N=24, Na5=24, mute=mute, **LEV['A'])
            p0 = dict(base, **v, **ZERO, mute=mute, **LEV['A'])
            c, d = B.get(p); c0, d0 = B.get(p0)
            s = f'{name:44s} {what:11s}'
            for o in O5:
                r = measure(c, d, o)
                k = 'up' if (base is UP and mute == 'none') else ('un' if base is UP else 'dn')
                if base is UP and mute != 'none':
                    s += f' | {cell(r, k):>9s} up. {"":8s}'
                else:
                    s += f' | {cell(r, k, o == "main L"):>9s} up.{mv(upstream(c, d, c0, d0, o)):>8s}'
            L.append(s)
    return '\n'.join(L)


TMUTE = (0.3, 0.6, 1.0, 1.5, 2.0, 2.8)


def plan_mutetime(B):
    for mute in ('jref', 'jpre'):
        for tm in TMUTE:
            for ib in ('typ', 'max'):
                for lv in ('A', 'C'):
                    B.add(dict(UP, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, tmute=tm, **LEV[lv]))


def table_mutetime(B):
    L = ['\n=== Minimum mute time. Relay (contact after the driver): the step a contact closing at T would make = the Sense-node '
         'difference at T (from the (b) runs). J112 input mute released at T (gates to -VL, 22 ms ramp): the step at the '
         'release. N = 24 coherent, beh vmin 3, differential mV ===']
    hdr = f'{"mute":8s} {"IB":3s} {"lev":3s} {"T s":>4s}'
    for o in O5[:4]: hdr += f' | {o:>8s}'
    L.append(hdr)
    for ib in ('typ', 'max'):
        for lv in ('A', 'C'):
            c, d = B.get(dict(UP, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute='relay', **LEV[lv]))
            for tm in TMUTE:
                s = f'{"relay":8s} {ib:3s} {lv:3s} {tm:4.1f}'
                tt = ok_times(c)[0][0] + tm
                for o in O5[:4]:
                    if o == 'phones L':
                        v = float(np.interp(tt, d['t'], d['pho_l'])); s += f' | {mv(v)}'
                    else:
                        a_, b_ = OUTS[o]
                        v = float(np.interp(tt, d['t'], d[a_.replace('_x', '_s')] - d[b_.replace('_x', '_s')])); s += f' | {mv(v)}'
                L.append(s)
            for mute in ('jref', 'jpre'):
                for tm in TMUTE:
                    c, d = B.get(dict(UP, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, tmute=tm, **LEV[lv]))
                    s = f'{mute:8s} {ib:3s} {lv:3s} {tm:4.1f}'
                    for o in O5[:4]:
                        s += f' | {cell(measure(c, d, o), "un")}'
                    L.append(s)
            L.append('')
    L.append('(phones in the relay rows: the composite output at T, its standing DC included: IB x 100K at U26A, DC gain 1)')
    return '\n'.join(L)


SW2C = (0.1, 0.5, 1.0)


def plan_sw2c(B):
    for vmin in (3, 0):
        mod = dict(drv='beh', vmin=vmin)
        for dl in SW2C:
            for mute in ('none', 'jref', 'jpre'):
                B.add(dict(UP, **mod, **IB['typ'], N=24, Na5=24, mute=mute, sw2c=dl, **LEV['A']))
                B.add(dict(UP, **mod, **ZERO, mute=mute, sw2c=dl, **LEV['A']))
                if vmin == 3:
                    B.add(dict(UP, **mod, **IB['typ'], N=0, Na5=0, mute=mute, sw2c=dl, **LEV['A']))
                    B.add(dict(UP, **mod, **IB['max'], N=24, Na5=24, mute=mute, sw2c=dl, **LEV['A']))
    for mute in ('none', 'jref', 'jpre'):
        for ib in ('typ', 'max'):
            B.add(dict(DN, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, sw2c=0.1, **LEV['A']))
        B.add(dict(DN, **MODEL['beh3'], **ZERO, mute=mute, sw2c=0.1, **LEV['A']))


def table_sw2c(B):
    L = ['\n=== (d) "2c": the master\'s +/-VA, +/-VP switched on `delay` after RAIL_OK (linear 50 ms ramp), the strips on the bus '
         'from t = 0. While the master is off: peak of the MIX L bus node and of the master mix amp\'s output; after the '
         'master\'s switch-on: peak at the outputs before the un-mute and the step at the un-mute (input mute released 2.80 s '
         'after RAIL_OK). Differential mV; levels A ===']
    hdr = f'{"model":6s} {"delay":5s} {"config":31s} {"IB":3s} {"N":>2s} | {"bus pk":>7s} {"SUM_L pk":>8s}'
    for o in O5: hdr += f' | {o:^17s}'
    L.append(hdr)
    for vmin in (3, 0):
        mod = dict(drv='beh', vmin=vmin)
        for dl in SW2C:
            for mute in ('none', 'jref', 'jpre'):
                rows = [('typ', 24), ('typ', 0), ('max', 24), (None, 0)] if vmin == 3 else [('typ', 24), (None, 0)]
                for ib, n in rows:
                    p = dict(UP, **mod, **(dict(IB[ib], N=n, Na5=n) if ib else ZERO), mute=mute, sw2c=dl, **LEV['A'])
                    c, d = B.get(p)
                    ton = ok_times(c)[0][0] + dl
                    off = d['t'] < ton
                    s = f'beh {vmin:<2d} {dl:5.1f} {MUTETXT[mute]:31s} {ib or "drv-only":3s} {n:2d} | {mv(spk(d["mixl"][off]))[-7:]:>7s} {mv(spk(d["suml"][off])):>8s}'
                    for o in O5:
                        r = measure(c, d, o)
                        s += f' | {cell(r, "up"):>8s}/{cell(r, "un").strip():>7s}'
                    L.append(s)
        L.append('')
    L.append('Power-down with 2c (switch opens 0.1 ms after RAIL_OK falls; the master\'s rails then fall by their own loads; '
             'the strips stay on the falling bus): peak from the fall on, relative to before (differential mV)')
    for mute in ('none', 'jref', 'jpre'):
        for ib in ('typ', 'max', None):
            p = dict(DN, **MODEL['beh3'], **(dict(IB[ib], N=24, Na5=24) if ib else ZERO), mute=mute, sw2c=0.1,
                     **LEV['A'])
            c, d = B.get(p)
            s = f'beh 3  down  {MUTETXT[mute]:31s} {ib or "drv-only":8s}'
            for o in O5: s += f' | {cell(measure(c, d, o), "dn", o == "main L"):>16s}'
            L.append(s)
    return '\n'.join(L)


INTR = ((0.1, 0.0), (0.3, 0.0), (1.0, 0.0), (0.1, 10.0))
ICONF = (('(a) no output mute', dict(mute='none')), ('(b) as built, relays', dict(mute='relay')),
         ('(c) J112 at the + input', dict(mute='jref')), ("(c') J112 ahead of the cap", dict(mute='jpre')),
         ('(d) 2c 0.1 s, no input mute', dict(mute='none', sw2c=0.1)), ('(d) 2c 0.1 s + (c)', dict(mute='jref', sw2c=0.1)),
         ("(d) 2c 0.1 s + (c')", dict(mute='jpre', sw2c=0.1)))


def iparams(toff, vdip):
    return dict(start='on', tdown=0.05, intr=toff, vdip=vdip, tstop=0.05 + toff + 0.18 + 2.8 + 0.6)


def plan_intr(B):
    for toff, vdip in INTR:
        for _, cf in ICONF:
            B.add(dict(iparams(toff, vdip), **MODEL['beh3'], **IB['typ'], N=24, Na5=24, **cf, **LEV['A']))
            B.add(dict(iparams(toff, vdip), **MODEL['beh3'], **ZERO, **cf, **LEV['A']))
            if vdip == 0.0 and toff == 0.3:
                B.add(dict(iparams(toff, vdip), **MODEL['beh3'], **IB['max'], N=24, Na5=24, **cf, **LEV['A']))


def table_intr(B):
    L = ['\n=== (e) Mains interruptions, from a settled console: the bus falls at 0.25 V/ms (to 0 V, or to 10 V: a dip that '
         'trips RAIL_OK but keeps every part powered) and starts its 0.18 s ramp back toff after the fall began. Per '
         'output: peak from the fall to the re-arm (relative to before) / the step at the re-arm (2.80 s after RAIL_OK '
         'returns). Differential mV; N = 24 coherent, levels A, beh vmin 3 ===']
    hdr = f'{"event":16s} {"config":30s} {"IB":8s}'
    for o in O5: hdr += f' | {o:^17s}'
    L.append(hdr)
    for toff, vdip in INTR:
        ev = f'off {toff:.1f} s' if vdip == 0 else f'dip to {vdip:.0f} V, {toff:.1f} s'
        for name, cf in ICONF:
            for ib in (('typ', 'max', None) if (vdip == 0 and toff == 0.3) else ('typ', None)):
                p = dict(iparams(toff, vdip), **MODEL['beh3'], **(IB[ib] if ib else ZERO), **({} if ib else {}),
                         **(dict(N=24, Na5=24) if ib else {}), **cf, **LEV['A'])
                c, d = B.get(p)
                s = f'{ev:16s} {name:30s} {ib or "drv-only":8s}'
                for o in O5:
                    r = measure(c, d, o)
                    s += f' | {cell(r, "ev"):>8s}/{cell(r, "un").strip():>7s}'
                L.append(s)
        L.append('')
    return '\n'.join(L)


ALT = (('OPA1656 at U5A, U23A, U26A, U13A (master)', dict(m1656=True)),
       ('OPA1656 at the strips\' U2A', dict(s1656=True)),
       ('OPA1656 at both', dict(m1656=True, s1656=True)))


def plan_alt(B):
    for _, v in ALT:
        for mute in ('none', 'jref', 'jpre'):
            for ib in ('typ', 'max'):
                for base in (UP, DN):
                    B.add(dict(base, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, **v, **LEV['A']))


def table_alt(B):
    L = ['\n=== Removing the IB x 100K terms: OPA1656 (CMOS, IB pA; VOS 0.5 mV typ / 1 mV max, both units the same sign) at '
         'the stages behind a mute node and / or at the strips\' post-amps. N = 24, levels A, beh vmin 3; per output: power-up '
         'peak before the un-mute / step at the un-mute / power-down peak (differential mV) ===']
    hdr = f'{"variant":44s} {"config":31s} {"IB":3s}'
    for o in O5: hdr += f' | {o:^25s}'
    L.append(hdr)
    for name, v in ALT:
        for mute in ('none', 'jref', 'jpre'):
            for ib in ('typ', 'max'):
                cu, du = B.get(dict(UP, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, **v, **LEV['A']))
                cd, dd = B.get(dict(DN, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, **v, **LEV['A']))
                s = f'{name:44s} {MUTETXT[mute]:31s} {ib:3s}'
                for o in O5:
                    ru, rd = measure(cu, du, o), measure(cd, dd, o)
                    s += f' | {cell(ru, "up"):>8s}/{cell(ru, "un").strip():>6s}/{cell(rd, "dn").strip():>7s}'
                L.append(s)
        L.append('')
    return '\n'.join(L)


AUXV = (('strips\' aux 5 "0" (post), aux 5 master "0"', dict(sa5='0', a5m='0', aux='post')),
        ('strips\' aux 5 max (post), aux 5 master max', dict(sa5='max', a5m='max', aux='post')),
        ('strips\' aux 5 "0" (pre), aux 5 master "0"', dict(sa5='0', a5m='0', aux='pre')),
        ('strips\' aux 5 max (pre), aux 5 master max', dict(sa5='max', a5m='max', aux='pre')))


def plan_aux(B):
    for _, v in AUXV:
        for ib in ('typ', 'max'):
            for base in (UP, DN):
                B.add(dict(base, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute='none', **dict(LEV['A'], **v)))


def table_aux(B):
    L = ['\n=== Aux 5 (master, never muted; aux 6 the same), 24 strips sending (every strip\'s aux pot hangs on the bus), beh vmin 3. '
         'Power-up peak / power-down peak (differential mV, CM in brackets) ===']
    for name, v in AUXV:
        for ib in ('typ', 'max'):
            cu, du = B.get(dict(UP, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute='none', **dict(LEV['A'], **v)))
            cd, dd = B.get(dict(DN, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute='none', **dict(LEV['A'], **v)))
            ru, rd = measure(cu, du, 'aux 5'), measure(cd, dd, 'aux 5')
            s10 = f'{ru["s10"]:.2f}' if ru['s10'] is not None else '>3.9'
            s1 = f'{ru["s1"]:.2f}' if ru['s1'] is not None else '>3.9'
            L.append(f'{name:46s} IB {ib}: up {cell(ru, "up", True)} at {ru["up_t"]:.3f} s, <10 mV from {s10} s, <1 mV '
                     f'from {s1} s | down {cell(rd, "dn", True)} at {rd["dn_t"]*1e3:.0f} ms after the fall began | A5_SUM DC '
                     f'{mv(float(np.mean(dd["a5_sum"][:20])))} mV, A5_OUT DC {mv(float(np.mean(dd["a5_out"][:20])))} mV')
    return '\n'.join(L)


GRP = dict(Nsub=4, Nret=8)


def plan_groups(B):
    for mute in MUTES:
        for ib in ('typ', 'max'):
            for base in (UP, DN):
                B.add(dict(base, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, **LEV['A']))
                B.add(dict(base, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=mute, **LEV['A'], **GRP))
                B.add(dict(base, **MODEL['beh3'], **IB[ib], N=0, Na5=24, mute=mute, **LEV['A']))
        B.add(dict(UP, **MODEL['beh3'], **IB['typ'], N=24, Na5=24, mute=mute, **LEV['C'], **GRP))


def table_groups(B):
    L = ['\n=== Group modules\' feeds on MIX L: 4 sub pans ("Sub to MIX") and 8 stereo-return L sides ("Return MIX", two returns '
         'per group module) added to the 24 strips; sub fader and return level at "0", sub pan centre; beh vmin 3. Per output: '
         'power-up peak before the un-mute / step at the un-mute / settled within 10 mV, 1 mV (s) | power-down peak '
         '(differential mV) ===']
    hdr = f'{"config":31s} {"IB":3s} {"feeds":22s} {"lev":3s}'
    for o in O5[:4]: hdr += f' | {o:^34s}'
    L.append(hdr)
    eq = {}
    for mute in MUTES:
        rows = [(ib, n, g, 'A') for ib in ('typ', 'max') for n, g in ((0, False), (24, False), (24, True))] + \
               [('typ', 24, True, 'C')]
        for ib, n, g, lv in rows:
            pu = dict(UP, **MODEL['beh3'], **IB[ib], N=n, Na5=24, mute=mute, **LEV[lv], **(GRP if g else {}))
            cu, du = B.get(pu)
            rd = None
            if lv == 'A':
                cd, dd = B.get(dict(pu, **DN))
            feeds = ('24 strips' if n else 'master only') + (' + 4 subs + 8 ret' if g else '')
            s = f'{MUTETXT[mute]:31s} {ib:3s} {feeds:22s} {lv:3s}'
            for o in O5[:4]:
                ru = measure(cu, du, o)
                st = f'{ru["s10"]:.2f}' if ru['s10'] is not None else '>3.9'
                st1 = f'{ru["s1"]:.2f}' if ru['s1'] is not None else '>3.9'
                dn = cell(measure(cd, dd, o), 'dn').strip() if lv == 'A' else '--'
                s += f' | {cell(ru, "up"):>8s}/{cell(ru, "un").strip():>6s} {st:>4s},{st1:>4s}|{dn:>6s}'
                if mute == 'none' and lv == 'A':
                    eq[(ib, n, g, o)] = measure(cu, du, o)['up']
            L.append(s)
        L.append('')
    L.append('Strip-equivalents of the group feeds (power-up peak, (a), levels A): (pk(24 + feeds) - pk(24)) / '
             '((pk(24) - pk(master only)) / 24)')
    for ib in ('typ', 'max'):
        s = f'  IB {ib}:'
        for o in O5[:4]:
            per = (eq[(ib, 24, False, o)] - eq[(ib, 0, False, o)]) / 24
            s += f'  {o} {((eq[(ib, 24, True, o)] - eq[(ib, 24, False, o)]) / per) if per else float("nan"):5.1f}'
        L.append(s)
    return '\n'.join(L)


CJV = (('J112 CGS 10p / CGD 5p, gate tau 0.2 ms (reference)', dict()),
       ('J112 capacitances 0', dict(cj=(0.0, 0.0))),
       ('gate tau 1 ms', dict(tgoff=1e-3)),
       ('gate tau 3 ms', dict(tgoff=3e-3)))


def plan_cj(B):
    for _, v in CJV:
        for mute in ('jref', 'jpre'):
            for ib in (None, 'typ'):
                B.add(dict(DN, **MODEL['beh3'], **(dict(IB[ib], N=24, Na5=24) if ib else ZERO), mute=mute,
                           **LEV['A'], **v))
                B.add(dict(UP, **MODEL['beh3'], **(dict(IB[ib], N=24, Na5=24) if ib else ZERO), mute=mute,
                           **LEV['A'], **v))


def table_cj(B):
    L = ['\n=== The input mute\'s own term: J112 gate charge (CGD / CGS) when the gate swings between -VL and 0 V. Engage at '
         'power-down (gate to 0 V with the time constant shown, starting 0.5 ms after RAIL_OK falls) and release at '
         'power-up (gate to -VL, 22 ms ramp). Levels A, beh vmin 3; differential mV (phones: at the jack) ===']
    hdr = f'{"variant":50s} {"config":27s} {"offsets":14s}'
    for o in O5[:4]: hdr += f' | {o:^17s}'
    L.append(hdr)
    for name, v in CJV:
        for mute in ('jref', 'jpre'):
            for ib in (None, 'typ'):
                q = dict(**(dict(IB[ib], N=24, Na5=24) if ib else ZERO), mute=mute, **LEV['A'], **v)
                cd, dd = B.get(dict(DN, **MODEL['beh3'], **q))
                cu, du = B.get(dict(UP, **MODEL['beh3'], **q))
                s = f'{name:50s} {MUTETXT[mute]:27s} {("none (drv-only)" if ib is None else "IB typ, N 24"):14s}'
                for o in O5[:4]:
                    s += f' | dn {cell(measure(cd, dd, o), "dn").strip():>6s} un {cell(measure(cu, du, o), "un").strip():>6s}'
                L.append(s)
        L.append('')
    L.append('(dn = power-down peak relative to before the fall; un = the step at the release 2.80 s after RAIL_OK)')
    return '\n'.join(L)


COMBO = dict(tmute=1.8, tsh=2.8, tjd=15e-3)


def plan_opt1(B):
    for base in (UP, DN):
        B.add(dict(base, **MODEL['beh3'], **ZERO, mute='shunt', **LEV['A']))
        for ib in ('typ', 'max'):
            for n, lv in ((0, 'A'), (24, 'A'), (24, 'C')):
                B.add(dict(base, **MODEL['beh3'], **IB[ib], N=n, Na5=24, mute='shunt', **LEV[lv]))
        for lv in ('A', 'C'):
            B.add(dict(base, **MODEL['beh3'], **IB['mxv'], N=24, Na5=24, mute='shunt', **LEV[lv]))
        for m in ('shunt+jref', 'shunt+jpre'):
            B.add(dict(base, **MODEL['beh3'], **ZERO, mute=m, **LEV['A'], **COMBO))
            for ib in ('typ', 'max'):
                B.add(dict(base, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=m, **LEV['A'], **COMBO))
                B.add(dict(base, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute=m, **LEV['A']))
    for tm in TMUTE:
        for ib in ('typ', 'max'):
            for lv in ('A', 'C'):
                B.add(dict(UP, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute='shunt', tmute=tm, **LEV[lv]))
    for toff in (0.1, 0.3, 1.0):
        for m, extra in (('shunt', {}), ('shunt+jref', COMBO), ('shunt+jpre', COMBO)):
            B.add(dict(iparams(toff, 0.0), **MODEL['beh3'], **IB['typ'], N=24, Na5=24, mute=m, **LEV['A'], **extra))


def table_opt1(B):
    L = ['\n=== Option 1 (the six relays as shunts: line = Sense node, NC to ground while muted, NO unused; the phones are not '
         'in this table, see the phones items) and option 1 + the input mute. beh vmin 3, rails together. Differential mV. '
         'Power-up: peak at the connector before the shunt opens / the step when it opens (relative to just before) / '
         'settled within 10 mV, 1 mV (s); power-down: peak from the fall on ===']
    L.append('"seq" = input mute released 1.0 s before the shunt opens (1.8 s / 2.8 s after RAIL_OK) and engaged 15 ms after '
             'RAIL_OK falls (after the NC contact closes at 9.5 ms); "same" = both at 2.8 s, input mute engaged 0.5 ms after '
             'RAIL_OK falls (before the contact closes)')
    hdr = f'{"config":33s} {"IB":3s} {"N":>2s} {"lev":3s} {"timing":6s}'
    for o in O5[:3]: hdr += f' | {o:^34s}'
    L.append(hdr)
    rows = [('shunt', None, 0, 'A', {})] + [('shunt', ib, n, lv, {}) for ib in ('typ', 'max')
                                             for n, lv in ((0, 'A'), (24, 'A'), (24, 'C'))] + \
           [('shunt', 'mxv', 24, lv, {}) for lv in ('A', 'C')]
    for m in ('shunt+jref', 'shunt+jpre'):
        rows += [(m, None, 0, 'A', COMBO)] + [(m, ib, 24, 'A', t) for ib in ('typ', 'max') for t in (COMBO, {})]
    for m, ib, n, lv, t in rows:
        q = dict(**(dict(IB[ib], N=n, Na5=24) if ib else ZERO), mute=m, **LEV[lv], **t)
        cu, du = B.get(dict(UP, **MODEL['beh3'], **q))
        cd, dd = B.get(dict(DN, **MODEL['beh3'], **q))
        s = f'{MUTETXT[m]:33s} {(ib or "drv"):3s} {n:2d} {lv:3s} {("seq" if t else "same") if "+" in m else "":6s}'
        for o in O5[:3]:
            ru, rd = measure(cu, du, o), measure(cd, dd, o)
            st = f'{ru["s10"]:.2f}' if ru['s10'] is not None else '>3.9'
            st1 = f'{ru["s1"]:.2f}' if ru['s1'] is not None else '>3.9'
            s += f' | {cell(ru, "up"):>7s}/{cell(ru, "un").strip():>6s} {st:>4s},{st1:>4s}|{cell(rd, "dn").strip():>6s}'
        L.append(s)
    L.append('\nOption 1 released at T after RAIL_OK (the NC contact opens 0.5 ms after the coil is energised): the step at '
             'the line, N = 24, beh vmin 3, differential mV')
    hdr = f'{"IB":3s} {"lev":3s} {"T s":>4s}'
    for o in O5[:3]: hdr += f' | {o:>8s}'
    L.append(hdr)
    for ib in ('typ', 'max'):
        for lv in ('A', 'C'):
            for tm in TMUTE:
                c, d = B.get(dict(UP, **MODEL['beh3'], **IB[ib], N=24, Na5=24, mute='shunt', tmute=tm, **LEV[lv]))
                s = f'{ib:3s} {lv:3s} {tm:4.1f}'
                for o in O5[:3]:
                    s += f' | {cell(measure(c, d, o), "un")}'
                L.append(s)
    L.append('\nOption 1 through a mains interruption (bus to 0 V, back after toff; N = 24, IB typ, levels A): peak from the '
             'fall to the re-arm / the step when the shunt opens again (differential mV)')
    for toff in (0.1, 0.3, 1.0):
        for m, extra in (('shunt', {}), ('shunt+jref', COMBO), ('shunt+jpre', COMBO)):
            c, d = B.get(dict(iparams(toff, 0.0), **MODEL['beh3'], **IB['typ'], N=24, Na5=24, mute=m, **LEV['A'], **extra))
            s = f'off {toff:.1f} s {MUTETXT[m]:33s} {"seq" if extra else "":4s}'
            for o in O5[:3]:
                r = measure(c, d, o)
                s += f' | {cell(r, "ev"):>8s}/{cell(r, "un").strip():>7s}'
            L.append(s)
    return '\n'.join(L)



IXC = (('(a) no output mute', dict(mute='none')), ('(b) as built, relays', dict(mute='relay')),
       ("(c') J112 ahead of the cap", dict(mute='jpre')), ('(b1) option 1, shunt contacts', dict(mute='shunt')),
       ('(c) + OPA1656 at U5/U23/U26/U13', dict(mute='jref', m1656=True)),
       ('(a) + OPA1656 at U5/U23/U26/U13', dict(mute='none', m1656=True)))


def plan_intrx(B):
    for vmin in (3, 0):
        for _, cf in IXC:
            for ib in ('typ', None):
                B.add(dict(iparams(0.3, 0.0), drv='beh', vmin=vmin, **(dict(IB[ib], N=24, Na5=24) if ib else ZERO),
                           **cf, **LEV['A']))


def table_intrx(B):
    L = ['\n=== (e) bracket: the 0.3 s interruption with the output stages of every op-amp and DRV135 off below 3 V of supply '
         '(beh vmin 3, as table (e)) or driving at any supply (beh vmin 0: an unpowered output is pulled to mid-supply, 0 V); '
         'last rows: OPA1656 at the master\'s muted stages. N = 24, IB typ, levels A; peak from the fall to the re-arm / step '
         'at the re-arm, differential mV ===']
    hdr = f'{"model":9s} {"config":31s} {"offsets":9s}'
    for o in O5: hdr += f' | {o:^17s}'
    L.append(hdr)
    for vmin in (3, 0):
        for name, cf in IXC:
            for ib in ('typ', None):
                c, d = B.get(dict(iparams(0.3, 0.0), drv='beh', vmin=vmin, **(dict(IB[ib], N=24, Na5=24) if ib else ZERO),
                                  **cf, **LEV['A']))
                s = f'beh {vmin:<5d} {name:31s} {ib or "drv-only":9s}'
                for o in O5:
                    r = measure(c, d, o)
                    s += f' | {cell(r, "ev"):>8s}/{cell(r, "un").strip():>7s}'
                L.append(s)
        L.append('')
    return '\n'.join(L)



FACTS_RUNS = []


def table_facts():
    """DC levels at full supply from the deck's operating point, against TI's models"""
    L = ['\n=== DC levels at +/-17 V (the deck\'s operating point, start "on"), mV; TI = TI OPA161x.LIB .op of the whole strip '
         '(sim/review/strip/stripdeck.py deck, fader "0", ON, run 2026-11-13) and the critic\'s cr_dc.cir (master) ===']
    ti = dict(s_presrc=-2.779, s_pre=-2.821, s_mute=-3.285, s_fpin=-5.998, s_fpost=-18.333, s_pbl=0.202,
              m_u5ao=-18.3, cro_l=-5.9)
    nodes = ('s_presrc', 's_pre', 's_mute', 's_fpin', 's_fpost', 's_pbl', 's_panl', 'mix_l', 'pre_l', 'm_u5ap', 'm_u5ao',
             'post_l', 'mono', 'crs_l', 'crsb_l', 'cro_l', 'pho_l', 'a5_sum', 'a5_out')
    res = {}
    for ib in ('typ', 'max'):
        c, d = run(dict(DN, **MODEL['beh3'], **IB[ib], N=24, Na5=24, tstop=0.02, tdown=1.0, tag=f'facts_{ib}', allvec=True,
                        **LEV['A']))
        FACTS_RUNS.append((c, None))
        res[ib] = {k: float(d[k][0]) for k in nodes}
    L.append(f'{"node":10s} {"beh typ":>9s} {"beh max":>9s} {"TI":>8s}')
    for k in nodes:
        L.append(f'{k:10s} {res["typ"][k]*1e3:9.3f} {res["max"][k]*1e3:9.3f} {ti.get(k, float("nan")):8.3f}')
    return '\n'.join(L)


def table_hand():
    """Hand cross-check, independent of the deck: each IB x R level built through its coupler, then ideal first-order
    high-passes with the netlist's time constants (no loading between stages)"""
    dt = 1e-4; t = np.arange(0, 4, dt)

    def hp(x, tau):
        y = np.zeros_like(x); a = tau / (tau + dt)
        for i in range(1, len(x)): y[i] = a * (y[i - 1] + x[i] - x[i - 1])
        return y

    def pkv(x):
        i = int(np.argmax(np.abs(x))); return x[i] * 1e3, t[i]
    par = lambda *r: 1 / sum(1 / x for x in r)
    rw = par(6.84e3, 3.16e3)                                   # a 10K A pot at its "0" mark (ratio 0.316)
    tau1 = 2.2e-6 * (100e3 + rw)                               # strip U2A: C13 x (R18 + wiper)
    t_post, t_panl = 100e-6 * par(47e3, 2e3, 9.6e3, 6.25e3), 100e-6 * par(47e3, 4.7e3, 2.35e3)
    t_ins, t_pre = 33e-6 * 48e3, 100e-6 * par(47e3, 10e3)       # master insert-return coupler, PRE_L coupler
    t_c29, t_c34, t_drv = 2.2e-6 * (100e3 + rw), 100e-6 * par(47e3, 10e3, 10e3, 91e3), 0.091
    L = ['\n=== Hand cross-check (ideal first-order couplers in cascade, IB typ 60 nA, VOS 0; no deck) ===',
         f'time constants (s): strip U2A input {tau1:.3f}, POST {t_post:.3f}, PANL {t_panl:.3f}; master insert return '
         f'{t_ins:.2f}, PRE_L {t_pre:.3f}, U5A input {t_c29:.3f}, POST_L {t_c34:.3f}, DRV135 Sense loop {t_drv} '
         '(critic\'s drv_step.cir: 91 ms into 10K)']
    def chain(x, strip=True):
        if strip:
            for tau in (t_post, t_panl): x = hp(x, tau)
            x = hp(hp(0.733 * x, t_ins), t_pre)
            x = hp(0.3162 * x, t_c29) * 3.14
        for tau in (t_c34, t_drv): x = hp(x, tau)
        return 2 * x
    v, tp = pkv(chain(-18.2e-3 * (1 - np.exp(-t / tau1))))
    L.append(f'one strip (fader "0", pan centre) at main L, master fader "0": {v:.2f} mV at {tp:.3f} s')
    v, tp = pkv(chain(-18.2e-3 * np.minimum(1, t / 0.025)))
    L.append(f'the same chain with the strip post-amp\'s offset as a 25 ms ramp (the critic\'s upstream.cir): {v:.2f} mV '
             f'per strip, x24 = {24 * v:.0f} mV')
    v, tp = pkv(chain(-18.2e-3 * (1 - np.exp(-t / t_c29)), strip=False))
    L.append(f'master U5A alone (its IB x 100K through C29): {v:.2f} mV at {tp:.3f} s')
    v, tp = pkv(chain(-6e-3 * 3.14 * (1 - np.exp(-t / (2.2e-6 * (109.4e3 + rw)))), strip=False))
    L.append(f'(c) release at main L: U5A + input 0 -> -IB x 100K through C29 + 109.4K: {v:.2f} mV at {tp:.3f} s after it')
    L.append(f'(c) engage at main L (the + input shorted at once): 2 x 3.14 x 6.0 mV = {2 * 3.14 * 6:.1f} mV; '
             f'max IB {2 * 3.14 * 25:.0f} mV; mono twice that')
    L.append(f'C/R and aux 5/6: the DRV135 holds 2 x VIN_DC on each output coupler; when its outputs collapse at '
             f'power-down the line gets 4 x VIN_DC = {4 * 5.9:.1f} mV (follower at -5.9 mV, IB typ), {4 * 25.5:.0f} mV (IB max)')
    # group modules' MIX feeds (estimate): return side (unity buffer, 100K + 2.2u, 100u into 47K || 3 x 4K7), sub pan
    tb = 2.2e-6 * (100e3 + rw)
    s = 0.733 * hp(hp(-18.2e-3 * (1 - np.exp(-t / tau1)), t_post), t_panl)
    r = hp(-6e-3 * (1 - np.exp(-t / tb)), 100e-6 * par(47e3, 4.7e3, 4.7e3, 4.7e3))
    u = 0.733 * hp(hp(-18.2e-3 * (1 - np.exp(-t / tb)), 100e-6 * par(47e3, 10e3, 6.25e3, 22e3)), 100e-6 * par(47e3, 4.7e3))
    L.append(f'group feeds on MIX L (share of MIX_L per feed, mV): strip {pkv(s)[0]:.2f}, stereo-return side {pkv(r)[0]:.2f}, '
             f'sub pan {pkv(u)[0]:.2f} -> a return side ~{pkv(r)[0] / pkv(s)[0]:.1f} strip, a sub ~{pkv(u)[0] / pkv(s)[0]:.1f} '
             f'strip; all 4 subs + 8 return sides routed to MIX ~ +{4 * pkv(u)[0] / pkv(s)[0] + 8 * pkv(r)[0] / pkv(s)[0]:.0f} '
             'strip-equivalents (estimate)')
    return '\n'.join(L)


def table_prog():
    """2c holds the master off while live strips feed programme into the MIX L summer's inverting input: only the
    input steering diodes hold the bus (estimate: 1N4148-like diodes for the OPA1612's internal ones)"""
    L = ['\n=== (d) side effect: programme from live strips into the unpowered master (2c delay), MIX L summer input. N strips, '
         'coherent 1 kHz at PANL (x0.733, centre pan), each 4K7 to the bus; the + input on GCANCEL; the master\'s +/-VA '
         '470u with its load starting at ~2.5 V. Estimate (diode model generic) ===']
    for lv in (0, 4, 10, 20):
        for n in (1, 8, 24):
            vp = 0.7746 * 10 ** (lv / 20) * 0.733 * 2 ** 0.5
            cir = os.path.join(RAW, f'om_upstream_prog_{os.getpid()}.cir')
            open(cir, 'w').write(f"""* om_upstream.py prog
VS s 0 SIN(0 {vp} 1000)
RB s bus {4.7e3 / n}
CB bus 0 1n
D1 bus vap DE
D2 van bus DE
D3 bus 0 DE
D4 0 bus DE
R11 bus suml 4.7k
D5 suml vap DE
D6 van suml DE
CA1 vap 0 470u
CA2 van 0 470u
BL vap van I=0.15*max(0,0.5*(1+tanh((V(vap)-V(van)-2.5)/0.5)))
RL1 vap 0 100k
RL2 van 0 100k
.model DE D(IS=2.5n N=1.75 RS=0.6)
.tran 10u 0.5 0 10u
.control
set noaskquit
run
let ib = (v(s)-v(bus))/{4.7e3 / n}
meas tran ipk max ib from=0.4 to=0.5
meas tran mvbus max v(bus) from=0.4 to=0.5
meas tran mvap max v(vap) from=0.4 to=0.5
quit
.endc
.end
""")
            out = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, timeout=300, cwd=HERE).stdout
            g = lambda k: float([l for l in out.splitlines() if l.strip().startswith(k)][0].split('=')[1].split()[0])
            L.append(f'PANL {lv:+3d} dBu x 0.733, N = {n:2d}: bus clamped at {g("mvbus"):4.2f} V peak, {g("ipk") * 1e3:5.1f} mA '
                     f'peak into the summer\'s input diodes (OPA1612: 10 mA limit, SBOS450C 7.3.2 / 7.3.4), +VA pumped to '
                     f'{g("mvap"):4.2f} V')
    return '\n'.join(L)


if __name__ == '__main__':
    ORDER = ('facts', 'main', 'mutetime', 'sw2c', 'intr', 'groups', 'cj', 'alt', 'models', 'aux', 'prog', 'opt1',
             'intrx')
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    todo = ORDER if what == 'all' else tuple(w for w in what.split(',') if w in ORDER)
    print(f'om_upstream.py {what}: parts {", ".join(todo)} (each printed when its runs are done)', flush=True)
    B = Book()
    for part in todo:                          # one part at a time, printed as soon as it is done
        if part == 'facts': print(table_facts(), flush=True); print(table_hand(), flush=True); continue
        if part == 'prog': print(table_prog(), flush=True); continue
        if part == 'main': plan_main(B); f = lambda: table_main(B)
        if part == 'models': var = plan_models(B); f = lambda: table_models(B, var)
        if part == 'mutetime': plan_main(B); plan_mutetime(B); f = lambda: table_mutetime(B)
        if part == 'sw2c': plan_sw2c(B); f = lambda: table_sw2c(B)
        if part == 'intr': plan_intr(B); f = lambda: table_intr(B)
        if part == 'alt': plan_alt(B); f = lambda: table_alt(B)
        if part == 'aux': plan_aux(B); f = lambda: table_aux(B)
        if part == 'groups': plan_groups(B); f = lambda: table_groups(B)
        if part == 'cj': plan_cj(B); f = lambda: table_cj(B)
        if part == 'opt1': plan_opt1(B); f = lambda: table_opt1(B)
        if part == 'intrx': plan_intrx(B); f = lambda: table_intrx(B)
        B.run(workers)
        print(f(), flush=True)
    print(accounting(list(B.res.values()) + FACTS_RUNS), flush=True)
