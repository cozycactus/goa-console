"""Phones output, round 2 of the output-mute study (item "phones2"): what replaces K6 (the G6K-2F-Y in series with
the phones line, master v0.14 spec section 21) under each reading of "no relays in the signal path".

  a  det    a DC detector on PHO_L / PHO_R: a compensated RC low-pass into a window comparator (LM2901B on +VL / GNDD,
            not +/-VL: its open-collector outputs sink to its V-, and they pull the PhotoMOS LED string's anode),
            response time against the fault levels, false trips on full-level bass (time-domain, hand-built signals),
            and what it covers that RAIL_OK does not (an open R3 / R4, a failed U26 / U27 / U28); chosen: tau 0.33 s,
            +/-1.5 V at PHO (a1: worst programme 0.92 V)
  b  ssr    option D with an active PhotoMOS in place of K6's NO contact, its LEDs shunted by the detector: Panasonic
            AQV252G3S (SOP6, 60 V, 3.3 A, 0.033 / 0.06 ohm, datasheet ASCTB388E 2022.4) and AQY212G3HS (SOP4, 60 V,
            1.8 A, 0.08 / 0.15 ohm; Coff estimated), Toshiba TLP3547 (DIP8, 850 pF, 1 ms) as a slow bound: power-up
            skews, mains-off, both crowbars, a rail lost, each with and without 0 dBu programme (beh); TI on the
            typical part in silence (TI with programme does not finish: section ssrtiprog; TI power-ups with a dead
            rail fail the DC point: section ssrtiup); open-switch feedthrough (AC); a +/-VP window on the same LED
            node for an open R3 / R4 (section vpok)
  c  rfree  no switch in the path: the reference J112 input mute (4K7 - J112 - 4K7 - J112) at U26A / B + inputs, the
            +/-VP feed switched by the local MOSFET switch "2c" (symmetric ramp after RAIL_OK, off within 100 us when it
            falls), the detector latching 2c off; power-up click against the ramp, mains-off, crowbars, a rail lost at
            the master, an open R3 / R4, a failed U26 / U27; DC on the cans, how long, energy into 32 ohm; bleeds
  d  k6     K6's release time as built (G6K coil inductance estimated from Omron's published inductances of its other
            signal relays and the G6K's own operate / release figures), against the phones output's first move
  e  b2     option B2 (K6 as a shunt, tap moved, R_out) re-checked with the corrected LME49600 output resistance

Circuit per side as om_phones.py (master v0.14): CRS 100R - RV6 A10K - C138 2.2u film - [input mute] - U26 + input
(R129 100K, C141 22p) - OPA1612 (100p C146 to its - input) - LME49600 - R130 2R2 - PHO; 4K7 from PHO, 2K2 + 33u NP to
GNDA; output map; BAV199 to +/-VA at the jack; cans 32R + 220p. Rails: om_phones.py's behavioural +/-VBUS (180 ms ramps,
0.25 V/ms falls, 1 ms crowbar to 0.9 V, rail lost to -/+0.45 V in 68 ms) with the round-1 checker's correction that a
rail that has not started yet sits at the SS54 clamp level (-/+0.45 V) once the other is up (param late); +/-VP =
R3 / R4 2R2 + C3 / C4 1000u + 2 x (10u + 100n) at the amps; +/-VA 1R + 470u, 120R load; +/-VL 10R + 47u, 1K load.

Models (every table says which):
  beh   om_phones.py's behavioural OPA1612 (10 MHz, clamps 0.4 V from the rails, 55 mA) and LMEB, with the LMEB's
        output resistance corrected to 4.3 ohm both ways (SNAS422E p. 4: AV 0.93 / 0.95 / 0.99 at 67 / 100 / 1k ohm,
        +/-10 V; a two-point fit gives 4.6 ohm and A0 0.993); swing clamps unchanged (VCC-1.4 / VEE+1.5 V, 10 mA
        figures). vmin 0 = output stages active at any supply (pessimistic), 4.5 = off below 4.5 V total.
  ti    TI's OPA161x macro (git-ignored, sim/review/master/models or $TI_MODELS) + the same LMEB. Its input common
        mode is clamped to (V-)+2 .. (V+)-2 V, so with a dead rail it follows that edge.
  J112  MMBFJ112: the Fairchild card J112F (Vp -1.68 V, sim/review/pflswitch/models.lib) and the datasheet corners
        J112P5 (Vp -5 V, 50 ohm) / J112P1 (Vp -1 V, 50 ohm).
  2c    behavioural back-to-back MOSFET pair per rail: off = open; on = a source follower whose output is held to a
        linear ramp (0 -> 17 V over tramp; the -V side's ramp mramp x longer and skew2c late), then a 50 mohm channel
        (bidirectional); off within toff2c of its enable falling. An optional active bleed (blact = 1 / R) loads +/-VP
        while the switch is off, a permanent one with blperm.
  det   R1 300K from PHO, R2 100K to VREF6 (6.2 V from +VBUS), C_ref = 3/4 cd from S to VREF6, C_gnd = 1/4 cd from S
        to GND (a compensated divider: S = PHO/4 + 0.75 VREF6 at DC and at any VREF6 step); window VREF6 x (0.75 +/-
        vth / 24.8), i.e. +/-vth referred to PHO; comparators ideal (LM2901 ~1 us), outputs wired: low = fault.
        tau = 75K x cd. D: the outputs shunt the PhotoMOS LED string; c: they set a latch that holds 2c off.
  ssr   PhotoMOS: Ron (A connection), Coff (constant: the 0 V value, pessimistic), on 0.5 ton after its LED current
        starts then tau ton / 4, off 0.5 toff after it stops then tau toff / 4; 10K from the jack to PHONESGND.

Simulator notes (2026-11-13, after the restart): no '.options interp' (with a maximum step above the print step
ngspice 46 wrote one row per internal step onto the print grid, so power-up outputs stopped half-way and jumped to
tstop; run2 now rejects any output with a hole); the mute timer and the 2c ramps are pinned to tm0 / rp0 at time 0
(their DC points were ill-conditioned: with the max-part timing the operating point started muted); the PhotoMOS state
node has 1 M to its target (max()/min() have no slope at the kink: singular DC matrix); the 2c (switch-free)
configurations' DC point does not converge, so their fault and muted-programme runs power up from zero and the fault
comes PRE2C = 0.6 s later; their detector latch's arm is itself latched (as a plain function of the ramp node it fell
as the latch began to set and left 2c half open); configurations without a PhotoMOS report no switch time (it read as
'open at t0'); c3 reports the jack's AC rms (the 6 mV DC offset dominated the plain rms). One ngspice at a time.

usage: python3 sim/review/output_mute/om_phones2.py [section] [workers, default 1]
       sections in the 'all' order: det vpok detc ssr aqy ssrti ssrtiup rfree k6 b2; not in 'all': ssrtiprog,
       rfreeti, c3, rfree23 -> tables on stdout (om_phones2.out = 'all'); decks in raw/om_phones2_*
"""
import os, re, sys, math, subprocess, numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import om_phones as P                     # round 1: OPX models, LMEB, law(), dbu_pk(), the jobs reused in section e
from om_drv import OA, M

RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
PFX = 'om_phones2'
HAVE_OPA_TI = os.path.exists(os.path.join(M, 'OPA161x.LIB'))
JLIB = os.path.normpath(os.path.join(HERE, '..', 'pflswitch', 'models.lib'))

# ---- the LME49600 output resistance (round-1 checker): 4.3 ohm both ways instead of 6 R sourcing / 16 R sinking
RLME = 4.3
_BRO = 'Bro ro 0 V=16-10*0.5*(1+tanh((V(y)-V(out))/0.01))'
assert _BRO in P.LMEB, 'om_phones.LMEB changed: update the Ro patch'
LMEB2 = P.LMEB.replace(_BRO, f'Bro ro 0 V={RLME}')
P.LMEB = LMEB2                            # om_phones' own decks (section e) use the corrected buffer as well

# ---- PhotoMOS candidates (datasheet values; see the section b notes)
SSR = {
    # Panasonic AQV252G3S (ASCTB388E 2022.4): Ron A 0.033 typ / 0.06 max (IF 5 mA); Coff ~510 pF at 0 V, ~180 pF at
    # 10 V (fig. 12, read); ton 1.8 / 5 ms at 5 mA, ~0.75 ms at 10 mA (fig. 10); toff 0.15 / 0.5 ms (fig. 11: ~0.12 ms
    # at 10 mA); IFon 0.5 / 3 mA; IFoff >= 0.2 mA; leakage 1 uA max
    'AQV252G3S': dict(ron=0.033, coff=510e-12, ton=0.75e-3, toff=0.15e-3),
    'AQV252G3S max': dict(ron=0.06, coff=510e-12, ton=5e-3, toff=0.5e-3),
    # Toshiba TLP3547 (web listing): Ron <= 0.05, Coff 850 pF typ, ton <= 5 ms, toff <= 1 ms
    'TLP3547 max': dict(ron=0.05, coff=850e-12, ton=5e-3, toff=1e-3),
    # Panasonic AQY212G3HS (GU SOP4 High Capacity; Panasonic product page 2026-11-13): Ron 0.08 typ / 0.15 max, ton
    # 2.2 / 7.5 ms, toff 0.1 / 0.5 ms, IFon 1 / 3 mA, IFoff >= 0.2 mA, 1.8 A. Its output capacitance was not read
    # (datasheet not reachable): 250 pF is an ESTIMATE from Panasonic's 60 V Ron x Coff (~17-19 pF.ohm: AQV252G3S
    # 0.033 x 510, AQV252G 0.08 x 240); the AC table also runs it at 500 pF
    'AQY212G3HS': dict(ron=0.08, coff=250e-12, ton=2.2e-3, toff=0.1e-3),
    'AQY212G3HS max': dict(ron=0.15, coff=250e-12, ton=7.5e-3, toff=0.5e-3),
}

DEF2 = dict(
    # bus rails (om_phones conventions) + the level of a rail that has not started (checker: SS54 clamps, -/+0.45 V)
    tdp=0, tdn=0, rupp=0.18, rupn=0.18, tpp=100, tpn=100, fallp=0.068, falln=0.068, flp=0, fln=0,
    dip=0, tdip=100, ddip=0.02, late=0.45,
    # programme at CRS (both sides), PHONES pot position
    vsig=0, fsig=1000, tsig=0, pot=1.0,
    # mute control (sim/mute.cir reduced): un-mute tdel after RAIL_OK; K6 contact delays (series / shunt maps)
    tdel=2.8, hold=0, mute=0, tno=8.5e-3, trel=9.5e-3, rc=0.075,
    # state at t = 0 (and in the DC operating point) of the mute timer and the 2c ramps: 0 = power-up from scratch,
    # tm0 1.3 / rp0 1.02 = playing (timer elapsed, ramps done); pinned by a 1 S pull that exists only at time 0
    tm0=0, rp0=0,
    # amplifier
    vosl=6e-3, vosr=-6e-3, hop=0.4, ilme=0.49, vmin=0, rl=32, cl=220e-12, rshl=1e9, rshr=1e9, rf=4.7e3, rg=2.2e3,
    c3=1000e-6, c4=1000e-6, clp=20.2e-6, cln=20.2e-6,
    # PhotoMOS (AQV252G3S typ)
    ron=0.033, coff=510e-12, ton=0.75e-3, toff=0.15e-3, rbd=10e3,
    # DC detector; +/-VP window threshold (cfg vpok)
    rd1=300e3, rd2=100e3, cd=3.0e-6, vth=1.0, vpth=12.0,
    # 2c switch on the +/-VP feed
    tramp=0.03, mramp=1.0, skew2c=0, ron2c=0.05, toff2c=1e-4, blact=0, blperm=0,
    # input mute (strip values): ladder, gate RC (slow release), fast mute path
    rlad=4.7e3, rgm=220e3, cgm=100e-9, tgf=1e-3,
    # injected failure
    tfail=100, rfail=0.5,
)


def side(s, cfg, q):
    """One side: CRS, RV6, C138, [J112 ladder], composite, R_out, tap, output map, failure, clamps, cans, detector."""
    x = P.law(q['pot'])
    tap = f'buf{s}' if cfg.get('tap', 'pho') == 'buf' else f'pho{s}'
    vos = q['vosl'] if s == 'l' else q['vosr']
    rout = cfg.get('rout', 2.2)
    jm = cfg.get('jfet', 'J112F')
    L = [f'VS{s} src{s} 0 DC 0 AC 0 SIN(0 {{vsig}} {{fsig}} {{tsig}})',
         f'RCRS{s} src{s} crsb{s} 100',
         f'RPT{s} crsb{s} phw{s} {10e3 * (1 - x) + 0.01}',
         f'RPB{s} phw{s} 0 {10e3 * x + 0.01}',
         f'CIN{s} phw{s} ina{s} 2.2u']
    if cfg.get('inmute'):
        L += [f'RL1{s} ina{s} m1{s} {{rlad}}', f'JM1{s} m1{s} gm 0 {jm}',
              f'RL2{s} m1{s} in{s} {{rlad}}', f'JM2{s} in{s} gm 0 {jm}']
    else:
        L += [f'RX{s} ina{s} in{s} 1m']
    L += [f'RIN{s} in{s} 0 100k', f'C22{s} in{s} 0 22p',
          f'XOP{s} in{s} n{s} drv{s} vpl vnl OPX vos={vos}',
          f'C146{s} drv{s} n{s} 100p',
          f'XLM{s} drv{s} buf{s} vpl vnl LMEB',
          f'ROUT{s} buf{s} pho{s} {rout}',
          f'RFB{s} {tap} n{s} {{rf}}', f'RG{s} n{s} g{s} {{rg}}', f'CG{s} g{s} 0 33u']
    m = cfg['out']
    if m == 'series':
        L += [f'SNO{s} pho{s} phj{s} noc 0 SWC', f'SNC{s} phj{s} 0 ncc 0 SWC']
    elif m == 'shunt':
        L += [f'RW{s} pho{s} phj{s} 1m', f'SNC{s} phj{s} 0 ncc 0 SWC']
    elif m == 'none':
        L += [f'RW{s} pho{s} phj{s} 1m']
    elif m == 'ssr':
        L += [f'BSR{s} pho{s} phj{s} I=(V(pho{s})-V(phj{s}))*(max(V(ssf),0)/{{ron}}+1e-9)',
              f'COF{s} pho{s} phj{s} {{coff}}', f'RBD{s} phj{s} 0 {{rbd}}']
    f = cfg.get('fail')
    if f and f[-1] == s:          # failures on one side: 'u27p_l', 'u27n_l', 'u26p_l', 'u26n_l'
        kind = f[:-2]
        node, rail, r = {'u27p': (f'buf{s}', 'vpl', '{rfail}'), 'u27n': (f'buf{s}', 'vnl', '{rfail}'),
                         'u26p': (f'drv{s}', 'vpl', '10'), 'u26n': (f'drv{s}', 'vnl', '10')}[kind]
        L += [f'BFL{s} {node} {rail} I=(V({node})-V({rail}))/{r}*0.5*(1+tanh((time-{{tfail}})/2e-6))']
    L += [f'DCP{s} phj{s} vap DBAV', f'DCN{s} van phj{s} DBAV',
          f'RL{s} phj{s} 0 {{rl}}', f'CL{s} phj{s} 0 {{cl}}', f'RSH{s} phj{s} 0 {{rsh{s}}}']
    if cfg.get('det'):
        L += [f'RD1{s} pho{s} sd{s} {{rd1}}', f'RD2{s} sd{s} vref {{rd2}}',
              f'CDG{s} sd{s} 0 {{cd/4}}', f'CDR{s} sd{s} vref {{3*cd/4}}']
    return L


def deck2(model, cfg, p, ctl):
    q = dict(DEF2); q.update(p)
    par = ' '.join(f'{k}={v}' for k, v in q.items())
    opx = P.OPX_TI.format(M=M) if model == 'ti' else P.OPX_BEH
    sw = cfg.get('vpsw')
    fail = cfg.get('fail') or ''
    L = [f'* om_phones2.py deck: {cfg}, model {model}', f'.param {par}', OA, LMEB2, opx,
         f'.include {JLIB}']
    # ---- bus rails
    RP = 'max(0,min(1,(time-{tdp})/{rupp}))'
    RN = 'max(0,min(1,(time-{tdn})/{rupn}))'
    DIP = '(1-{dip}*(5/17)*u(time-{tdip})*u({tdip}+{ddip}-time))'
    L += [f'BVP vbp 0 V=(17*{RP}-(17-{{flp}})*max(0,min(1,(time-{{tpp}})/{{fallp}}))-{{late}}*(1-{RP})*{RN})*{DIP}',
          f'BVN vbn 0 V=(-(17*{RN}-(17-{{fln}})*max(0,min(1,(time-{{tpn}})/{{falln}})))+{{late}}*(1-{RN})*{RP})*{DIP}']
    # ---- 2c: switched bus for the phones branch (+/-VP) and the clamps' +/-VA
    amp = sw and cfg.get('vploc') == 'amp'
    sp, sn = ('vbp', 'vbps', 'vbns', 'vbn') if not amp else ('vpp', 'vpl', 'vnl', 'vpn'), None
    if sw:
        a, b, c, d = sp
        L += ['* 2c: back-to-back MOSFET pair per rail; follower held to the ramp target, then a 50 mR channel'
              + (' (here between C3 / C4 and the amplifiers\' local decoupling)' if amp else ''),
              f'Bswp {a} {b} I=(V({a})-V({b}))*(V(swe)/{{ron2c}}*0.5*(1+tanh((17.6*V(rp)+0.2-V({b}))/0.05))+1e-9)',
              f'Bswn {c} {d} I=(V({c})-V({d}))*(min(V(swe),2*V(tskb))/{{ron2c}}*0.5*(1+tanh((V({c})+17.6*V(rn)+0.2)/0.05))+1e-9)',
              '* the +/-VA feed has its own pair on the same control (the clamps\' rails)',
              'Bswpa vbp vbpa I=(V(vbp)-V(vbpa))*(V(swe)/{ron2c}*0.5*(1+tanh((17.6*V(rp)+0.2-V(vbpa))/0.05))+1e-9)',
              'Bswna vbna vbn I=(V(vbna)-V(vbn))*(min(V(swe),2*V(tskb))/{ron2c}*0.5*(1+tanh((V(vbna)+17.6*V(rn)+0.2)/0.05))+1e-9)',
              'Bswe 0 swe I=(V(en2c)-V(swe))/({toff2c}/3)', 'Cswe swe 0 1',
              'Brp 0 rp I=V(swe)*(1/{tramp})*0.5*(1-tanh((V(rp)-1.02)/0.005))-(1-V(swe))*V(rp)/1e-4', 'Crp rp 0 1',
              'Brp0 rp 0 I=(time < 1e-12 ? V(rp)-{rp0} : 0)', 'Brn0 rn 0 I=(time < 1e-12 ? V(rn)-{rp0} : 0)',
              'RSK swe tska 50', 'TSK tska 0 tskb 0 Z0=50 TD={max(skew2c,1e-9)}', 'RTSK tskb 0 50',
              'Brn 0 rn I=min(V(swe),2*V(tskb))*(1/({tramp}*{mramp}))*0.5*(1-tanh((V(rn)-1.02)/0.005))-(1-V(swe))*V(rn)/1e-4',
              'Crn rn 0 1',
              f'Bblp {"vpl" if amp else "vpp"} 0 I=V({"vpl" if amp else "vpp"})*((1-V(swe))*{{blact}}+{{blperm}})',
              f'Bbln {"vnl" if amp else "vpn"} 0 I=V({"vnl" if amp else "vpn"})*((1-V(swe))*{{blact}}+{{blperm}})']
        if amp:
            L += ['RSWP vbp vbps 1m', 'RSWN vbns vbn 1m']
        lat = cfg.get('latch') and cfg.get('det')
        L += [f'Ben2c en2c 0 V=V(ok)*(1-{"V(lat)" if lat else "0"})']
        if lat:
            L += ['* detector latch: set by a fault once the ramp has ended, reset by RAIL_OK falling',
                  '* arm: itself latched (set when the 2c ramp completes, cleared when RAIL_OK falls); as a plain function of',
                  '* the ramp node it fell as soon as the latch began to set, and froze the latch at ~3 % (2c half open)',
                  'Barm 0 arm I=1e6*0.5*(1+tanh((V(rp)-1.0)/0.004))*(1-V(arm))-1000*(1-V(ok))*V(arm)', 'Carm arm 0 1',
                  'RARM arm 0 1e9',
                  '* set in ~1 us: with 1 ms the 2c enable dipped first, the ramp node collapsed, arm fell and the latch froze at',
                  '* ~3 % (2c left half open; found 2026-11-13); arm is the 2c ramp complete',
                  'Blat 0 lat I=1e6*V(arm)*V(flt)*(1-V(lat))-1000*(1-V(ok))*V(lat)', 'Clat lat 0 1', 'RLAT lat 0 1e9']
    else:
        L += ['RSWP vbp vbps 1m', 'RSWN vbns vbn 1m', 'RSWPA vbp vbpa 1m', 'RSWNA vbna vbn 1m', 'Vrp rp 0 1.02',
              'Vswe swe 0 1']
    # ---- +/-VA (clamps), +/-VL (logic), +/-VP (phones)
    L += ['RAP vbpa vap 1', 'CAP vap 0 470u', 'RLAP vap 0 120', 'RAN vbna van 1', 'CAN van 0 470u', 'RLAN van 0 120',
          'RVLP vbp vlp 10', 'CVLP vlp 0 47u', 'RLVLP vlp 0 1k', 'RVLN vbn vln 10', 'CVLN vln 0 47u', 'RLVLN vln 0 1k']
    if fail == 'r3':
        L += ['BR3 vbps vpp I=(V(vbps)-V(vpp))/2.2*0.5*(1-tanh((time-{tfail})/2e-6))+1e-9*(V(vbps)-V(vpp))']
    else:
        L += ['R3 vbps vpp 2.2']
    if fail == 'r4':
        L += ['BR4 vbns vpn I=(V(vbns)-V(vpn))/2.2*0.5*(1-tanh((time-{tfail})/2e-6))+1e-9*(V(vbns)-V(vpn))']
    else:
        L += ['R4 vbns vpn 2.2']
    L += ['C3 vpp c3e {c3}', 'RC3 c3e 0 0.03', 'C4 vpn c4e {c4}', 'RC4 c4e 0 0.03',
          'CLP vpl 0 {clp}', 'CLN vnl 0 {cln}']
    if not amp:
        L += ['RFP vpp vpl 1m', 'RFN vnl vpn 1m']
    for s in 'lr':
        L += side(s, cfg, q)
    L += ['.model SWC SW(RON={rc} ROFF=1e9 VT=0.5 VH=0.1)', '.model DBAV D(IS=2e-9 N=1.8 RS=0.8 CJO=2p)']
    # ---- mute control: RAIL_OK, the tdel timer (starts elapsed in a DC operating point), release at once
    L += ['BOK ok 0 V=0.25*(1+tanh((V(vbp)-13.6)/0.02))*(1+tanh((-14.3-V(vbn))/0.02))',
          'BTM 0 tm I=V(ok)*(1/{tdel})*0.5*(1-tanh((V(tm)-1.2)/0.01))-(1-V(ok))*1000*V(tm)', 'CTM tm 0 1', 'RTM tm 0 1e9',
          'Btm0 tm 0 I=(time < 1e-12 ? V(tm)-{tm0} : 0)',
          'BEN en 0 V=(1-{mute})*max({hold},0.25*(1+tanh((V(tm)-1)/0.002))*(1+tanh((V(ok)-0.5)/0.05)))']
    # ---- DC detector
    if cfg.get('det'):
        L += ['BVREF vref 0 V=6.2*0.5*(1+tanh((V(vbp)-7.5)/0.4))',
              'Bvh vh 0 V=V(vref)*(0.75+{vth}/24.8)', 'Bvl vl 0 V=V(vref)*(0.75-{vth}/24.8)',
              'Bflt flt 0 V=min(1,0.5*(1+tanh((V(sdl)-V(vh))/0.003))+0.5*(1+tanh((V(vl)-V(sdl))/0.003))'
              '+0.5*(1+tanh((V(sdr)-V(vh))/0.003))+0.5*(1+tanh((V(vl)-V(sdr))/0.003)))']
    else:
        L += ['Vflt flt 0 0', 'Vsdl sdl 0 0']
    # ---- input mute gate: released (to -VL through 220K / 100n) at 'play', back to 0 V through the fast path
    if cfg.get('inmute'):
        play = 'V(en)*0.5*(1+tanh((V(rp)-1.0)/0.004))' if sw else 'V(en)'
        L += [f'Bplay play 0 V={play}', 'Bgt gt 0 V=V(vln)*V(play)',
              'Bgm 0 gm I=(V(gt)-V(gm))*(1/{rgm}+({cgm}/{tgf}-1/{rgm})*0.5*(1+tanh((V(gt)-V(gm))/0.05)))',
              'Cgm gm 0 {cgm}']
    else:
        L += ['Vgm gm 0 0']
    # ---- K6 contacts (series / shunt maps)
    if cfg['out'] in ('series', 'shunt'):
        L += ['REN1 en ta1 50', 'T1 ta1 0 tb1 0 Z0=50 TD={tno}', 'RT1 tb1 0 50',
              'REN2 en ta2 50', 'T2 ta2 0 tb2 0 Z0=50 TD={trel}', 'RT2 tb2 0 50',
              'BNO noc 0 V=2*V(tb1)', 'BNC ncc 0 V=(1-V(en))*(1-2*V(tb2))']
    # ---- PhotoMOS: LED current = timer AND detector OK; on 0.5 ton after it starts then tau ton/4, off likewise
    if cfg['out'] == 'ssr':
        led = 'V(en)*(1-V(flt))' if cfg.get('det') else 'V(en)'
        if cfg.get('vpok'):
            # +/-VP window on the same LED node (an LM393B pair: +VP > vpth and -VP < -vpth), ideal comparators
            L += ['Bvpok vpok 0 V=0.25*(1+tanh((V(vpl)-{vpth})/0.05))*(1+tanh((-{vpth}-V(vnl))/0.05))']
            led += '*V(vpok)'
        L += [f'Bled led 0 V={led}',
              'REN3 led ta3 50', 'T3 ta3 0 tb3 0 Z0=50 TD={ton/2}', 'RT3 tb3 0 50',
              'REN4 led ta4 50', 'T4 ta4 0 tb4 0 Z0=50 TD={toff/2}', 'RT4 tb4 0 50',
              'BSS sraw 0 V=min(0.5*(1+tanh((2*V(tb3)-0.5)/0.02)),0.5*(1+tanh((2*V(tb4)-0.5)/0.02)))',
              '* on: tau ton/4, off: tau toff/4 (piecewise; om_phones.py blends the two with a tanh, which leaves a',
              '* tail of tau ~ton/8 near zero: harmless at round 1\'s 1.1 ms, a 0.6 ohm-class leak at ton = 5 ms)',
              'BSF 0 ssf I=max(V(sraw)-V(ssf),0)/({ton}/4)+min(V(sraw)-V(ssf),0)/({toff}/4)',
              '* 1 M to the target: max()/min() have no slope at their kink, so without it the DC point is singular',
              '* at ssf (the max-part runs then fell back to source stepping and started muted); 1 M x 1 F changes nothing',
              'CSF ssf 0 1', 'RSF ssf sraw 1meg']
    else:
        L += ['Vssf ssf 0 0']
    L += ['.options reltol=1e-4 abstol=1e-10 vntol=1e-7 method=gear cshunt=1e-12', ctl, '.end']
    return '\n'.join(L) + '\n'


COLS = ('t', 'vbp', 'vbn', 'vpp', 'vpn', 'phol', 'phjl', 'phor', 'phjr', 'bufl', 'ivl', 'ivr', 'ok', 'en', 'flt',
        'ssf', 'swe', 'rp', 'gm', 'sdl', 'srcl')
VECS = ('v(vbp) v(vbn) v(vpp) v(vpn) v(phol) v(phjl) v(phor) v(phjr) v(bufl) v(xlml.iv) v(xlmr.iv) v(ok) v(en) '
        'v(flt) v(ssf) v(swe) v(rp) v(gm) v(sdl) v(srcl)')
RELAX = ['', '.options reltol=1e-3 abstol=1e-9 vntol=1e-6 gmin=1e-11 itl4=200\n',
         '.options reltol=3e-3 abstol=1e-8 vntol=1e-5 gmin=1e-10 itl4=500 method=trap\n']
_N = [0]


def run2(model, cfg, p, tstop, tstep, tmax=None, uic=True, tag='x', timeout=None, nodeset=''):
    """One transient (retried with looser tolerances after a failure or a timeout; the relaxed runs are flagged)."""
    timeout = timeout or float(os.environ.get('OM_TIMEOUT', 300))
    _N[0] += 1
    base = os.path.join(RAW, f'{PFX}_{tag}_{os.getpid()}_{_N[0]}')
    out, cir = base + '.txt', base + '.cir'
    err = ''
    k0 = 1 if (model == 'ti' or cfg.get('vpsw')) else 0          # floating, decaying rails: looser tolerances
    for k, rx in enumerate(RELAX[k0:]):
        if os.path.exists(out): os.unlink(out)
        ctl = nodeset + rx + (('.options itl1=500\n') if model == 'ti' else '') + f""".control
set noaskquit
set wr_singlescale
tran {tstep} {tstop} 0 {tmax or tstep}{' uic' if uic else ''}
wrdata {out} {VECS}
quit
.endc"""
        open(cir, 'w').write(deck2(model, cfg, dict(p), ctl))
        try:
            r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=timeout)
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            log = 'TIMEOUT'
        if os.path.exists(out):
            d = np.loadtxt(out)
            gap = float(np.max(np.diff(d[:, 0]))) if d.ndim == 2 and len(d) > 2 else 1e9
            if d.ndim == 2 and d[-1, 0] >= tstop * 0.999 and gap <= 2.5 * max(tmax or tstep, tstep):
                os.unlink(out)
                res = {c: d[:, i] for i, c in enumerate(COLS)}
                res['relaxed'] = k + k0
                return res
            err = f'stopped at {d[-1, 0] if d.ndim == 2 else "?"} s, largest step {gap:.3g} s'
        else:
            err = 'no output'
        err += ' | ' + log[-400:].replace('\n', ' ')
    raise RuntimeError(f'{tag}: {err}')


# =====================================================================================================================
# measures

TRAP = getattr(np, 'trapezoid', None) or getattr(np, 'trapz')


def win(d, a, b):
    m = (d['t'] >= a) & (d['t'] <= b)
    return {k: v[m] for k, v in d.items() if isinstance(v, np.ndarray)}


def pk(x):
    return float(np.max(np.abs(x))) if len(x) else float('nan')


def uniform(d, keys, a, b, dt=10e-6):
    t = np.arange(a, b, dt)
    return t, {k: np.interp(t, d['t'], d[k]) for k in keys}


def mavg(x, n):
    """Centred moving average over n samples (removes a programme whose period is n samples)."""
    if n <= 1: return x
    c = np.cumsum(np.insert(x, 0, 0.0))
    y = (c[n:] - c[:-n]) / n
    pad = n // 2
    return np.concatenate([np.full(pad, y[0]), y, np.full(len(x) - len(y) - pad, y[-1])])


def first(t, cond):
    k = np.where(cond)[0]
    return float(t[k[0]]) if len(k) else None


def fault_metrics(d, t0, tend, rl, per=1e-3, ref=None):
    """After t0: the low-frequency part of the jack voltage (moving average over one programme period: what is not
    programme), its peak, the time it spends above 10 / 100 mV, the energy it puts into RL, the first time it moves,
    and the level at the end; the detector / switch / 2c events; the jack's peak after the switch opened."""
    t, u = uniform(d, ('phjl', 'phjr', 'phol', 'phor', 'flt', 'ssf', 'swe', 'ok', 'gm'), t0 - 0.01, tend)
    n = max(1, int(round(per / (t[1] - t[0]))))
    res = {}
    for s in 'lr':
        lf = mavg(u[f'phj{s}'], n)
        pre = float(np.mean(lf[(t >= t0 - 0.008) & (t < t0 - 0.002)]))
        lf = lf - pre
        m = t >= t0
        res[s] = dict(lf=lf[m], pre=pre)
    lfl, lfr = res['l']['lf'], res['r']['lf']
    tt = t[t >= t0]
    dt = t[1] - t[0]
    big = np.maximum(np.abs(lfl), np.abs(lfr))
    out = dict(thump=float(np.max(big)), t10=float(np.sum(big > 0.01) * dt), t100=float(np.sum(big > 0.1) * dt),
               e=float(max(np.sum(lfl ** 2), np.sum(lfr ** 2)) * dt / rl),
               first=(lambda v: None if v is None else v - t0)(first(tt, big > 0.01)),
               end=float(max(abs(np.mean(lfl[-int(0.02 / dt):])), abs(np.mean(lfr[-int(0.02 / dt):])))))
    um = {k: v[t >= t0] for k, v in u.items()}
    out['t_ok'] = (lambda v: None if v is None else v - t0)(first(tt, um['ok'] < 0.5))
    out['t_det'] = (lambda v: None if v is None else v - t0)(first(tt, um['flt'] > 0.5))
    # no PhotoMOS in the configuration (ssf tied to 0): no switch time (it read as 'open at t0' before 2026-11-13)
    out['t_ssr'] = None if np.max(np.abs(u['ssf'])) < 1e-6 else (lambda v: None if v is None else v - t0)(first(tt, um['ssf'] < 0.1))
    out['t_2c'] = (lambda v: None if v is None else v - t0)(first(tt, um['swe'] < 0.1))
    t_off = None if out['t_ssr'] is None else (lambda v: None if v is None else v - t0)(first(tt, um['ssf'] < 1e-4))
    topen = [x for x in (t_off, out['t_2c']) if x is not None]
    if topen:
        a = t0 + min(topen) + 0.001
        w = (t >= a)
        out['after'] = float(max(np.max(np.abs(u['phjl'][w])), np.max(np.abs(u['phjr'][w])))) if np.any(w) else None
    else:
        out['after'] = None
    return out


# =====================================================================================================================
# jobs (worker processes)

FAULTKEYS = ('tdp', 'tdn', 'tpp', 'tpn', 'fallp', 'falln', 'flp', 'fln', 'dip', 'tdip', 'tfail')
PRE2C = 0.6
_REF = {}
PLAY0 = dict(tm0=1.3, rp0=1.02)          # timer elapsed, 2c ramps done: the state of a console that is playing


def ns_play(cfg, en=1, gm=-16.7):
    """A .nodeset of the nodes this configuration has (ngspice rejects the whole line if one is missing; the source-
    driven nodes ok / en / rp / swe of the plain maps are left out). The timer and ramp states are pinned by tm0 / rp0."""
    n = ['v(vpl)=16.9', 'v(vnl)=-16.9', 'v(vpp)=16.9', 'v(vpn)=-16.9', 'v(vap)=16.8', 'v(van)=-16.8']
    if cfg['out'] == 'ssr': n.append(f'v(ssf)={en}')
    if cfg.get('vpsw'):
        n.append('v(swe)=1')
        if cfg.get('latch') and cfg.get('det'): n.append('v(lat)=0')
    if cfg.get('inmute'): n.append(f'v(gm)={gm}')
    return '.nodeset ' + ' '.join(n) + '\n'


def job_fault(model, cfg, p, rl, t0=0.05, tstop=0.6, tstep=20e-6, tag='flt', ref=True):
    """A fault at t0 while playing. In silence: fault_metrics. With programme present, the fault run is compared with
    a reference run without the fault (same programme): dev = peak |jack - reference| until the mute has acted (the
    PhotoMOS below 1e-4 of its on-conductance, or the J112 input mute's gate above -0.5 V and 1 ms more); after that
    the jack carries what is left: its peak, its low-frequency peak and its energy into RL."""
    q = dict(PLAY0); q.update(p); q.update(rl=rl, tdp=-1, tdn=-1)
    pre = PRE2C if cfg.get('vpsw') else 0.0
    if pre:
        # the 2c configurations' DC point does not converge (ngspice fell back to source stepping and started with
        # the ramp at 0.06, the rails at +/-1.4 V, muted): they power up from zero instead (both rails together, 2c
        # ramp, input mute released 0.2 s after RAIL_OK), and the fault comes PRE2C later
        q.update(tm0=0, rp0=0, tdp=0, tdn=0, tdel=0.2)
        for k in ('tpp', 'tpn', 'tdip'):
            if q.get(k, 100) < 50: q[k] += pre
        t0 += pre; tstop += pre
    if 'tfail' in q: q['tfail'] = t0
    d = run2(model, cfg, q, tstop=tstop, tstep=tstep, tmax=tstep, uic=bool(pre), tag=tag,
             nodeset='' if pre else ns_play(cfg))
    out = fault_metrics(d, t0, tstop, rl, per=1.0 / q.get('fsig', 1000) if q.get('vsig', 0) else 1e-3)
    out['rx'] = d.get('relaxed', 0)
    e = win(d, tstop - 0.02, tstop)
    out['vpp_end'], out['vpn_end'] = float(np.mean(e['vpp'])), float(np.mean(e['vpn']))
    out['pho_end'] = float(max(abs(np.mean(e['phol'])), abs(np.mean(e['phor']))))
    if q.get('vsig', 0) and not ref:
        # no reference run (TI): the programme's own peak is the jack's peak over the two periods before the fault
        per = 1.0 / q.get('fsig', 1000)
        t, u = uniform(d, ('phjl', 'phjr', 'ssf'), t0 - 2 * per, tstop, dt=min(10e-6, per / 100))
        ta = first(t, (t >= t0) & (u['ssf'] < 1e-4)) if cfg['out'] == 'ssr' else None
        ta = ta if ta is not None else tstop
        pre, mc, a = t < t0, (t >= t0) & (t <= ta + per), t >= ta + per
        out.update(dev=None, t_act=ta - t0, pk_ref=max(pk(u['phjl'][pre]), pk(u['phjr'][pre])),
                   pk_cut=max(pk(u['phjl'][mc]), pk(u['phjr'][mc])))
        if np.any(a):
            n = max(1, int(round(per / (t[1] - t[0]))))
            out['res_pk'] = max(pk(u['phjl'][a]), pk(u['phjr'][a]))
            out['res_lf'] = max(pk(mavg(u['phjl'], n)[a]), pk(mavg(u['phjr'], n)[a]))
            out['res_e'] = max(float(np.sum(u['phjl'][a] ** 2)), float(np.sum(u['phjr'][a] ** 2))) * (t[1] - t[0]) / rl
        else:
            out['res_pk'] = out['res_lf'] = out['res_e'] = None
    elif q.get('vsig', 0):
        qr = {k: v for k, v in q.items() if k not in FAULTKEYS}
        qr.update(tdp=q['tdp'], tdn=q['tdn'])
        cr = {k: v for k, v in cfg.items() if k != 'fail'}
        key = repr((model, sorted(cr.items()), sorted(qr.items()), tstop, tstep))
        if key not in _REF:                 # the no-fault reference is the same for every fault of a table
            _REF[key] = run2(model, cr, qr, tstop=tstop, tstep=tstep, tmax=tstep, uic=bool(pre), tag=tag + 'ref',
                             nodeset='' if pre else ns_play(cr))
        ref = _REF[key]
        t, u = uniform(d, ('phjl', 'phjr', 'ssf', 'gm', 'swe'), t0, tstop)
        tr, ur = uniform(ref, ('phjl', 'phjr'), t0, tstop)
        per = 1.0 / q.get('fsig', 1000)
        if cfg['out'] == 'ssr':
            ta = first(t, u['ssf'] < 1e-4)
        elif cfg.get('inmute'):
            ta = first(t, u['gm'] > -0.5)
            ta = ta + 1e-3 if ta is not None else None
        else:
            ta = None
        ta = ta if ta is not None else tstop
        # the fault's own effect: until the mute is commanded (RAIL_OK falls or the detector trips); after that the
        # programme is being cut on purpose
        tc = [x for x in (out['t_ok'], out['t_det']) if x is not None]
        tcmd = t0 + min(tc) if tc else tstop
        m = t <= tcmd
        out['dev'] = max(pk((u['phjl'] - ur['phjl'])[m]), pk((u['phjr'] - ur['phjr'])[m])) if np.any(m) else 0.0
        out['t_act'] = ta - t0
        # while the mute acts (command .. acted + one period): the jack's peak against the programme's own peak there
        mc = (t >= tcmd) & (t <= ta + per)
        out['pk_cut'] = max(pk(u['phjl'][mc]), pk(u['phjr'][mc])) if np.any(mc) else None
        out['pk_ref'] = max(pk(ur['phjl'][mc]), pk(ur['phjr'][mc])) if np.any(mc) else None
        a = t >= ta + per
        if np.any(a):
            n = max(1, int(round(per / (t[1] - t[0]))))
            lf = [mavg(u[f'phj{s}'], n)[a] for s in 'lr']
            out['res_pk'] = max(pk(u['phjl'][a]), pk(u['phjr'][a]))
            out['res_lf'] = max(pk(lf[0]), pk(lf[1]))
            out['res_e'] = max(float(np.sum(u['phjl'][a] ** 2)), float(np.sum(u['phjr'][a] ** 2))) * (t[1] - t[0]) / rl
        else:
            out['res_pk'] = out['res_lf'] = out['res_e'] = None
    return out


def job_up(model, cfg, p, rl, tstop, tstep=100e-6, tag='up', uic=True, ns=''):
    """Power-up: the jack while muted (its low-frequency part: a moving average over one programme period, so 0 dBu
    programme present at CRS does not count; and the programme that leaks, rms over the last 50 ms before the
    release), the click while 2c ramps, and the low-frequency step when the mute releases."""
    q = dict(p, rl=rl)
    d = run2(model, cfg, q, tstop=tstop, tstep=tstep, tmax=2 * tstep, uic=uic, tag=tag, nodeset=ns)
    res = dict(rx=d.get('relaxed', 0))
    per = 1.0 / q.get('fsig', 1000)
    t, u = uniform(d, ('phjl', 'phjr', 'phol', 'phor', 'ok', 'en', 'rp', 'ssf', 'ivl', 'ivr'), 0, d['t'][-1], dt=20e-6)
    n = max(1, int(round(per / 20e-6)))
    lf = {s: mavg(u[f'phj{s}'], n) for s in 'lr'}
    tok = first(t, u['ok'] > 0.5)
    tr = first(t, u['rp'] > 1.0) if cfg.get('vpsw') else None
    tu = first(t, (u['en'] > 0.02) & (u['rp'] > 0.99))
    res.update(tok=tok, tr=tr, tu=tu)
    end_m = (tu - 0.001) if tu else t[-1]
    m = t < end_m
    res['muted'] = max(pk(lf['l'][m]), pk(lf['r'][m]))
    res['pho'] = max(pk(mavg(u['phol'], n)[m]), pk(mavg(u['phor'], n)[m]))
    if tu:
        mm = (t > tu - 0.051) & (t < tu - 0.001)
        res['leak'] = max(float(np.sqrt(np.mean(u['phjl'][mm] ** 2))), float(np.sqrt(np.mean(u['phjr'][mm] ** 2))))
    if tok is not None and cfg.get('vpsw'):
        a = (t > tok - 0.003) & (t < tok - 0.0005)
        b = (t >= tok) & (t < min((tr or tok) + 0.3, end_m))
        x = {s: lf[s][b] - np.mean(lf[s][a]) for s in 'lr'}
        res['click'] = max(pk(x['l']), pk(x['r']))
        res['click_t10'] = max(float(np.sum(np.abs(x['l']) > 0.01)), float(np.sum(np.abs(x['r']) > 0.01))) * 20e-6
        res['e_click'] = max(float(np.sum(x['l'] ** 2)), float(np.sum(x['r'] ** 2))) * 20e-6 / rl
        res['ilme'] = max(pk(u['ivl'][b]), pk(u['ivr'][b]))
    if tu:
        a = (t > tu - 0.003) & (t < tu - 0.001)
        b = (t >= tu) & (t < min(tu + 0.4, t[-1]))
        e = (t >= min(tu + 0.35, t[-1] - 0.04)) & (t < min(tu + 0.4, t[-1]))
        res['step'] = max(pk(lf['l'][b] - np.mean(lf['l'][a])), pk(lf['r'][b] - np.mean(lf['r'][a])))
        res['step_set'] = max(abs(np.mean(lf['l'][e]) - np.mean(lf['l'][a])), abs(np.mean(lf['r'][e]) - np.mean(lf['r'][a])))
    return res


def job_prog(model, cfg, p, rl, lv, f=1000, tstop=None, tag='prog'):
    """Programme at CRS (dBu), DC start with both rails up, muted (p['mute'] = 1) or playing: the jack (rms, peak),
    the LME49600 (mean dissipation, peak current), R_out's dissipation, worst side; over the last 4 periods."""
    per = 1.0 / f
    tstop = tstop or (0.08 + 12 * per)
    q = dict(PLAY0); q.update(p); q.update(rl=rl, tdp=-1, tdn=-1, vsig=P.dbu_pk(lv) if lv > -100 else 0, fsig=f, tsig=0.03)
    ns = ns_play(cfg, en=0 if q.get('mute') else 1, gm=0 if q.get('mute') else -16.7)
    pre = PRE2C if cfg.get('vpsw') else 0.0
    if pre:                                   # see job_fault: 2c configurations power up from zero
        q.update(tm0=0, rp0=0, tdp=0, tdn=0, tdel=0.2, tsig=0.03 + pre)
        tstop += pre; ns = ''
    d = run2(model, cfg, q, tstop=tstop, tstep=per / 200, tmax=per / 200, uic=bool(pre), tag=tag, nodeset=ns)
    t, u = uniform(d, ('phjl', 'phjr', 'phol', 'bufl', 'ivl', 'vpp', 'vpn'), tstop - 4 * per, tstop, dt=per / 400)
    rout = cfg.get('rout', 2.2)
    i = u['ivl']
    plme = np.where(i > 0, (u['vpp'] - u['bufl']) * i, (u['bufl'] - u['vpn']) * (-i)) + 7.3e-3 * (u['vpp'] - u['vpn'])
    return dict(rx=d.get('relaxed', 0), jrms=max(float(np.sqrt(np.mean(u['phjl'] ** 2))), float(np.sqrt(np.mean(u['phjr'] ** 2)))),
                jac=max(float(np.std(u['phjl'])), float(np.std(u['phjr']))),
                jdc=max(abs(float(np.mean(u['phjl']))), abs(float(np.mean(u['phjr'])))),
                jpk=max(pk(u['phjl']), pk(u['phjr'])), plme=float(np.mean(plme)), ipk=pk(i),
                prout=float(np.mean((u['bufl'] - u['phol']) ** 2) / rout))


def job_ac(model, cfg, p, rl, state):
    """Gain CRS -> jack (state 'on' / 'off' for the PhotoMOS: its Ron or Coff + 10K), pot at the top."""
    q = dict(p, rl=rl, tdp=-1, tdn=-1)
    _N[0] += 1
    base = os.path.join(RAW, f'{PFX}_ac_{os.getpid()}_{_N[0]}')
    fg = base + '_g.txt'
    ctl = f""".control
set noaskquit
set wr_singlescale
op
ac dec 40 5 100k
wrdata {fg} v(phjl) v(srcl)
quit
.endc"""
    txt = deck2(model, cfg, q, ctl).replace('VSl srcl 0 DC 0 AC 0', 'VSl srcl 0 DC 0 AC 1')
    # the PhotoMOS state is fixed for AC: a resistor (on) or nothing but Coff (off)
    txt = re.sub(r'^BSR(\w) (\S+) (\S+) I=.*$', lambda mm: f'RSR{mm.group(1)} {mm.group(2)} {mm.group(3)} '
                 + ('{ron}' if state == 'on' else '1e12'), txt, flags=re.M)
    open(base + '.cir', 'w').write(txt)
    r = subprocess.run(['ngspice', '-b', base + '.cir'], capture_output=True, text=True, cwd=HERE, timeout=300)
    if not os.path.exists(fg): raise RuntimeError('ac: no output ' + (r.stdout + r.stderr)[-600:])
    g = np.loadtxt(fg); os.unlink(fg)
    f = g[:, 0]; H = (g[:, 1] + 1j * g[:, 2]) / (g[:, 3] + 1j * g[:, 4] + 1e-30)
    at = lambda fx: 20 * np.log10(abs(complex(np.interp(np.log(fx), np.log(f), H.real), np.interp(np.log(fx), np.log(f), H.imag))))
    return {fx: at(fx) for fx in (20, 1000, 20000)}


def _call(a):
    fn, args = a
    try:
        return fn(*args)
    except Exception as e:
        return dict(err=str(e)[:500])


def pmap(jobs, nw):
    """Run the jobs; nw <= 1 (the default since the 2026-11-13 restart: one ngspice process for this item) runs them
    one after another in this process, so the no-fault references cached by job_fault are shared."""
    nw = min(nw, 2)
    if nw <= 1:
        return [_call(j) for j in jobs]
    with ProcessPoolExecutor(max_workers=nw) as ex:
        return list(ex.map(_call, jobs))


def fault_row(r):
    """Columns of a fault row: in silence, the jack's LF change (thump), t>100mV, energy, first move; with programme,
    dev (the jack's departure from the no-fault programme until the mute acted), when it acted, and what is left after."""
    if 'dev' in r:
        return (f'P: dev {fmv(r["dev"])} muted {fms(r["t_act"], 7)} cut pk {fmv(r.get("pk_cut"))} (prog {fmv(r.get("pk_ref"))}) '
                f'| left: pk {fmv(r["res_pk"])} LF {fmv(r["res_lf"])} '
                f'E {r["res_e"] * 1e6 if r["res_e"] is not None else float("nan"):8.2f} uJ')
    fst = f'{r["first"] * 1e3:7.2f}' if r['first'] is not None else '  never'
    return (f'S: thump {fmv(r["thump"])} t>100 {r["t100"] * 1e3:6.1f} E {r["e"] * 1e6:9.2f} uJ first {fst} '
            f'end {fmv(r["end"], 7)}')


def fmv(x, w=8):
    if x is None: return f'{"-":>{w}s}'
    return f'{x * 1e3:{w}.1f}' if abs(x) < 9.9995 else f'{x * 1e3:{w}.0f}'


def fms(x, w=7):
    return f'{"-":>{w}s}' if x is None else f'{x * 1e3:{w}.2f}'


# =====================================================================================================================
# a: the DC detector - false trips on programme (time domain, numpy) and trip times

FS = 20000.0


def _hp(x, tau, fs=FS):
    a = tau / (tau + 1 / fs)
    y = np.zeros_like(x); px = py = 0.0
    for i, xi in enumerate(x):
        py = a * (py + xi - px); px = xi; y[i] = py
    return y


def _lp(x, tau, fs=FS):
    a = (1 / fs) / (tau + 1 / fs)
    y = np.zeros_like(x); s = 0.0
    for i, xi in enumerate(x):
        s += a * (xi - s); y[i] = s
    return y


def chain(x):
    """CRS -> PHO, linear: C138 2.2u + R129 100K (0.72 Hz high-pass), then the composite: 1 at DC, 1 + 4K7/2K2 above
    the 2K2 + 33u corner (RV8); the caller clips the result at the composite's swing."""
    y = _hp(x, 2.2e-6 * 100.1e3)
    return y + (4.7 / 2.2) * _hp(y, 2.2e3 * 33e-6)


def stim(kind, A, f=None, n=None, T=1.5, t0=0.1):
    """Full-level LF test signals at CRS, scaled so that PHO's in-band peak is A (before clipping)."""
    t = np.arange(0, T, 1 / FS)
    g = 1 / 3.14
    if kind == 'sine':                       # n cycles and a half, starting at phase 0 (the worst start and stop)
        m = (t >= t0) & (t < t0 + (n + 0.5) / f)
        x = np.where(m, A * g * np.sin(2 * np.pi * f * (t - t0)), 0.0)
    elif kind == 'square':
        m = (t >= t0) & (t < t0 + (n + 0.5) / f)
        x = np.where(m, A * g * np.sign(np.sin(2 * np.pi * f * (t - t0) + 1e-9)), 0.0)
    elif kind == 'saw':
        m = (t >= t0) & (t < t0 + n / f)
        x = np.where(m, -A * g * (2 * (((t - t0) * f) % 1.0) - 1), 0.0)
    elif kind == 'half':                     # one isolated half-sine
        m = (t >= t0) & (t < t0 + 0.5 / f)
        x = np.where(m, A * g * np.sin(2 * np.pi * f * (t - t0)), 0.0)
    elif kind == 'kick':                     # 145 BPM kicks: 120 -> 45 Hz sweep (20 ms), 0.15 s decay
        x = np.zeros_like(t); k = t0
        while k < T - 0.05:
            m = t >= k; tt = t[m] - k
            ph = 2 * np.pi * np.cumsum(45 + 75 * np.exp(-tt / 0.02)) / FS
            x[m] += A * g * np.sin(ph) * np.exp(-tt / 0.15)
            k += 60 / 145.0
    return t, x


DET_CASES = [('sine', 15, 20, 20), ('sine', 15, 30, 20), ('sine', 15, 40, 20), ('sine', 30, 20, 20),
             ('sine', 30, 40, 20), ('square', 15, 20, 20), ('square', 15, 30, 20), ('square', 15, 40, 20),
             ('saw', 15, 20, 20), ('saw', 15, 40, 20), ('half', 15, 20, None), ('half', 30, 20, None),
             ('half', 15, 40, None), ('kick', 15, None, None), ('kick', 30, None, None)]
TAUS = (0.15, 0.22, 0.33, 0.47)


def t_det_design():
    print('\n=== a1. DC detector against full-level programme (numpy: CRS -> 0.72 Hz input high-pass -> composite (1 at DC, '
          '3.14 in band) -> clip at +/-15 V (the LME49600 swing) -> first-order low-pass tau) ===')
    print('peak |PHO low-passed| (V); a window of +/-vth trips when this exceeds vth. "A V" = in-band peak asked of PHO '
          '(30 V = driven 2x into clipping); sine / square bursts of 20.5 cycles starting at phase 0; one isolated '
          'half-sine; four-on-the-floor kicks at 145 BPM')
    print(f'{"stimulus":26s} {"PHO pk":>6s} ' + ' '.join(f'{"tau " + str(x):>9s}' for x in TAUS))
    for kind, A, f, n in DET_CASES:
        t, x = stim(kind, A, f, n)
        y = np.clip(chain(x), -15, 15)
        row = [float(np.max(np.abs(_lp(y, tau)))) for tau in TAUS]
        nm = f'{kind} {A} V' + (f' {f} Hz' if f else '') + (f' x{n}' if n else '')
        print(f'{nm:26s} {np.max(np.abs(y)):6.1f} ' + ' '.join(f'{r:9.2f}' for r in row))
    print('\ntime from a DC step at PHO to the trip (ms; first order: tau ln(V / (V - vth)))')
    lv = (1.2, 1.6, 2.6, 4.0, 6.4, 15.0)
    print(f'{"vth":>4s} {"tau":>5s} ' + ' '.join(f'{v:>6.1f}V' for v in lv))
    for vth in (1.0, 1.5):
        for tau in TAUS:
            print(f'{vth:4.1f} {tau:5.2f} ' + ' '.join(f'{(tau * math.log(v / (v - vth)) * 1e3 if v > vth else float("inf")):7.0f}' for v in lv))


DCFG = dict(out='ssr', det=True)                                      # D with the detector on its LEDs
CCFG = dict(out='none', det=True, inmute=True, vpsw=True, latch=True)  # c: no switch in the path
NCFG = dict(out='none')                                               # no mute at all (as built minus K6 = A's DC)
DETP = dict(cd=4.4e-6, vth=1.5)                                       # tau = 75K x 4.4u = 0.33 s, +/-1.5 V (a1)


DET_FAULTS = [('R3 open (+VP feed)', 'r3', 2.5), ('R4 open (-VP feed)', 'r4', 2.5), ('U27 out -> +VP 0.5R', 'u27p_l', 0.6),
              ('U27 out -> -VP 0.5R', 'u27n_l', 0.6), ('U26A out -> +VP 10R', 'u26p_l', 0.6), ('U26A out -> -VP 10R', 'u26n_l', 0.6)]
DET_CFGS = [('N  no mute', NCFG, {}), ('D  AQV252G3S + det', DCFG, {})]
DET_CFGS_C = [('c  2c + det latch', CCFG, {}), ('c  + active bleed 22R', CCFG, dict(blact=1 / 22.0))]


def t_det_faults(nw, cfgs=None, faults=None, title='a2', progs=(0, 1)):
    cfgs = cfgs or DET_CFGS
    faults = faults or DET_FAULTS
    print(f'\n=== {title}. Faults RAIL_OK cannot see (beh vmin 0, 32R, playing before; detector tau {75e3 * DETP["cd"]:.2f} s, '
          f'+/-{DETP["vth"]:.1f} V): without (N), with D (PhotoMOS opened by the detector), with c (detector latches 2c off) ===')
    print('det = detector trip after the fault (ms); open = PhotoMOS (10 % conductance) or 2c open (ms). S (silence): '
          'thump = peak of the jack\'s low-frequency part (1 ms moving average, re its level before) after the fault '
          '(mV), t>100mV (ms), E = its energy into 32R, first = first change > 10 mV (ms), end = at the end (mV). '
          'P (0 dBu programme at CRS): dev = peak |jack - the same programme without the fault| until the mute is '
          'commanded (RAIL_OK falls or the detector trips; mV), muted = when the mute has acted (PhotoMOS below 1e-4 '
          'of its on-conductance / J112 gate above -0.5 V + 1 ms; ms), then what is left at the jack: peak, LF peak (mV), '
          'energy into 32R')
    jobs, names = [], []
    for fn, fk, ts in faults:
        for cn, cfg, cp in cfgs:
            for prog in progs:
                if prog and cn.startswith('c  +'): continue
                p = dict(DETP, tfail=0.05, **cp)
                if prog: p.update(vsig=P.dbu_pk(0), tsig=0.0)
                jobs.append((job_fault, ('beh', dict(cfg, fail=fk), p, 32, 0.05, ts, 50e-6, 'det')))
                names.append((fn, cn + (' P' if prog else '')))
    res = pmap(jobs, nw)
    for (fn, cn), r in zip(names, res):
        if 'err' in r: print(f'{fn:24s} {cn:26s} ERROR {r["err"][:160]}'); continue
        op = [x for x in (r['t_ssr'], r['t_2c']) if x is not None]
        print(f'{fn:24s} {cn + ("*" if r["rx"] and "c " not in cn[:2] else ""):26s} det {fms(r["t_det"], 8)} open '
              f'{fms(min(op) if op else None, 8)} ms  {fault_row(r)}')


# =====================================================================================================================
# b: option D with the AQV252G3S

DOWN2 = [('mains-off, +V falls 30 ms first', dict(tpp=0.05, tpn=0.08)),
         ('mains-off, -V falls 30 ms first', dict(tpn=0.05, tpp=0.08)),
         ('mains-off, both, load rates', dict(tpp=0.05, tpn=0.05, fallp=17 / 288, falln=17 / 243)),
         ('-V crowbar (1 ms to -0.9 V)', dict(tpn=0.05, falln=1e-3, fln=0.9)),
         ('+V crowbar (1 ms to +0.9 V)', dict(tpp=0.05, fallp=1e-3, flp=0.9)),
         ('-V lost (to +0.45 V, 68 ms)', dict(tpn=0.05, fln=-0.45)),
         ('+V lost (to -0.45 V, 68 ms)', dict(tpp=0.05, flp=-0.45))]
UP2 = [('both rails together', dict()), ('-V 30 ms late', dict(tdn=0.030)), ('-V 100 ms late', dict(tdn=0.100)),
       ('-V 300 ms late', dict(tdn=0.300)), ('+V 100 ms late', dict(tdp=0.100)), ('+V 300 ms late', dict(tdp=0.300))]


def t_ssr_up(nw, model='beh'):
    for vmin in (0, 4.5):
        print(f'\n=== b1. D (AQV252G3S typ, detector on its LEDs) power-up, {model}, vmin {vmin} V, 32R; late rail at the '
              f'SS54 clamp level ===')
        print('PHO = peak LF amplifier output while the switch is open (mV: what it holds off); muted = peak LF jack '
              'voltage while open (mV); leak = programme through Coff, rms over the last 50 ms before the release (mV); '
              'step = LF step in the 0.4 s after the release (mV); settled = DC step')
        jobs, names = [], []
        for nm, cp in UP2:
            for prog in (0, 1):
                p = dict(DETP, vmin=vmin, **cp)
                if prog: p.update(vsig=P.dbu_pk(0), tsig=0.0)
                jobs.append((job_up, (model, DCFG, p, 32, 3.5, 100e-6 if not prog else 50e-6, 'ssrup')))
                names.append((nm, prog))
        res = pmap(jobs, nw)
        print(f'{"case":22s} {"prog":>5s} {"PHO":>8s} {"muted":>8s} {"leak":>8s} {"step":>8s} {"settled":>8s}')
        for (nm, prog), r in zip(names, res):
            if 'err' in r: print(f'{nm:22s} ERROR {r["err"][:160]}'); continue
            print(f'{nm:22s} {"0dBu" if prog else "-":>5s} {fmv(r["pho"])} {fmv(r["muted"])} {fmv(r.get("leak"))} '
                  f'{fmv(r.get("step"))} {fmv(r.get("step_set"))}')


def t_ssr_up_ti(nw):
    """TI's OPA161x macro does not converge while a supply ramps from 0 V (round 1), so the late-rail power-ups start
    from a DC operating point with one rail up and the other at the SS54 clamp level, and ramp the late one at 50 ms."""
    print('\n=== b1-ti. D power-up with one rail late, ti (DC start: the early rail up, the late one at -/+0.45 V; it ramps '
          'from 50 ms over 180 ms), 32R; the PhotoMOS stays open until 2.8 s after RAIL_OK ===')
    print('pho = peak amplifier output change while muted (mV, what the switch holds off); muted = peak LF jack voltage '
          'while open (mV); step = LF step at the release (mV)')
    rows = [('-V late (ramps at 50 ms)', dict(tdp=-1, tdn=0.05)), ('+V late (ramps at 50 ms)', dict(tdn=-1, tdp=0.05))]
    jobs = []
    for nm, cp in rows:
        ns = '.nodeset v(ssf)=0\n'
        jobs.append((job_up, ('ti', DCFG, dict(DETP, **cp), 32, 3.3, 100e-6, 'ssrupti', False, ns)))
    res = pmap(jobs, nw)
    for (nm, _), r in zip(rows, res):
        if 'err' in r: print(f'{nm:28s} ERROR {r["err"][:200]}'); continue
        print(f'{nm:28s} pho {fmv(r["pho"])} muted {fmv(r["muted"])} step {fmv(r.get("step"))} settled {fmv(r.get("step_set"))}')


def t_ssr_faults(nw, model='beh', cases=None, tstop=0.6, parts=None, title='b2'):
    parts = parts or [('AQV252G3S typ', SSR['AQV252G3S']), ('AQV252G3S max', SSR['AQV252G3S max']),
                      ('TLP3547 max', SSR['TLP3547 max'])]
    print(f'\n=== {title}. D: mains-off and bus faults, playing before, {model} vmin 0, 32R; with and without 0 dBu programme ===')
    print('open = PhotoMOS at 10 % of its on-conductance (the datasheet\'s toff point, ms after t0); after = jack peak '
          'from 1 ms after it is below 1e-4 to the end (mV: what Coff and the 10K pass); S / P columns as a2')
    jobs, names = [], []
    for nm, cp in (cases or DOWN2):
        for pn, pp in parts:
            for prog in (0, 1):
                p = dict(DETP, **cp, **pp)
                if prog: p.update(vsig=P.dbu_pk(0), tsig=0.0)
                jobs.append((job_fault, (model, DCFG, p, 32, 0.05, tstop if model == 'beh' else min(tstop, 0.15),
                                         20e-6 if model == 'beh' else 10e-6, f'ssr{model}')))
                names.append((nm, pn, prog))
    res = pmap(jobs, nw)
    for (nm, pn, prog), r in zip(names, res):
        if 'err' in r: print(f'{nm:34s} {pn:15s} ERROR {r["err"][:150]}'); continue
        print(f'{nm:34s} {pn:15s} open {fms(r["t_ssr"], 6)} ms after {fmv(r["after"])}  {fault_row(r)}')


def shift(cp, dt):
    """A DOWN2 case moved in time by dt (its fault times are written for t0 = 0.05 s)."""
    return {k: (v + dt if k in ('tpp', 'tpn', 'tdip') else v) for k, v in cp.items()}


def t_ssr_faults_ti(nw, prog=False, t0=0.01, span=None, parts=None, fsig=1000, cases=None, tstep=None):
    """TI's OPA161x macro is fast in silence (~1 s per run) but very slow with programme (a 40 ms run with 1 kHz did
    not finish in 12 min on 2026-11-13), so: silence = every case, fault 10 ms after a DC operating point, run to 30
    ms after it (the 1 ms crowbar ran in ~1 s; a mains-off case with a 100 ms window ran over 10 min);
    programme = the cases given, short windows and no reference run (the programme's own peak is the
    jack's peak over the two periods before the fault; there is no 'dev' column)."""
    span = span or (0.02 if prog else 0.03)
    parts = parts or [('AQV252G3S typ', SSR['AQV252G3S'])]       # the maxima (toff 0.5 ms) are run on beh (b2)
    tstep = tstep or (min(20e-6, 0.02 / fsig) if prog else 20e-6)
    print(f'\n=== b2-ti{"-prog" if prog else ""}. D (detector on the LEDs) mains-off and bus faults, ti vmin 0, 32R, '
          f'{f"0 dBu {fsig:.0f} Hz programme at CRS" if prog else "silence"}; fault at {t0 * 1e3:.0f} ms after a DC '
          f'start, run to {span * 1e3:.0f} ms after it; columns as b2 ===')
    jobs, names = [], []
    for nm, cp in (cases or [c for c in DOWN2 if not c[0].startswith('mains-off, both')]):
        for pn, pp in parts:
            p = dict(DETP, **shift(cp, t0 - 0.05), **pp)
            if prog: p.update(vsig=P.dbu_pk(0), tsig=0.0, fsig=fsig)
            jobs.append((job_fault, ('ti', DCFG, p, 32, t0, t0 + span, tstep, 'ssrti', not prog)))
            names.append((nm, pn))
    res = pmap(jobs, nw)
    for (nm, pn), r in zip(names, res):
        if 'err' in r: print(f'{nm:34s} {pn:15s} ERROR {r["err"][:200]}'); continue
        print(f'{nm:34s} {pn:15s} open {fms(r["t_ssr"], 6)} ms after {fmv(r["after"])} PHO end {fmv(r["pho_end"])}  '
              f'{fault_row(r)}')


AQY_PARTS = (('AQY212G3HS typ (0.08R, 250p est)', SSR['AQY212G3HS']),
             ('AQY212G3HS max (0.15R, 250p est)', SSR['AQY212G3HS max']),
             ('AQY212G3HS max, Coff 500p', dict(SSR['AQY212G3HS max'], coff=500e-12)))


def t_ssr_ac(nw, parts=None, title='b3'):
    print(f'\n=== {title}. D: level with the PhotoMOS closed, and programme through it while open (beh AC, PHONES at the top) ===')
    jobs, names = [], []
    for pn, pp in (parts or (('AQV252G3S typ (0.033R, 510p)', SSR['AQV252G3S']), ('AQV252G3S max (0.06R)', SSR['AQV252G3S max']),
                   ('TLP3547 (0.05R, 850p)', SSR['TLP3547 max']))):
        for rl in (1e9, 300, 32, 16):
            for st in ('on', 'off'):
                jobs.append((job_ac, ('beh', DCFG, dict(DETP, **pp), rl, st)))
                names.append((pn, rl, st))
    res = pmap(jobs, nw)
    ref = {}
    for (pn, rl, st), r in zip(names, res):
        if 'err' not in r and st == 'on' and rl == 1e9: ref[pn] = r[1000]
    print(f'{"part":30s} {"load":>6s} {"closed 1k re open-circuit":>26s} {"20 Hz":>7s} {"open 1k re closed":>18s} {"open 20k":>9s}')
    k = 0
    while k < len(names):
        (pn, rl, _), on, off = names[k], res[k], res[k + 1]
        k += 2
        if 'err' in on or 'err' in off: print(pn, 'ERROR', (on.get('err') or off.get('err'))[:150]); continue
        print(f'{pn:30s} {("none" if rl > 1e6 else f"{rl:.0f}R"):>6s} {on[1000] - ref.get(pn, on[1000]):26.3f} '
              f'{on[20] - ref.get(pn, on[1000]):7.3f} {off[1000] - on[1000]:18.1f} {off[20000] - on[20000]:9.1f}')


# =====================================================================================================================
# c: no switch in the path (J112 input mute + 2c on +/-VP + detector latch)

def t_rfree_up(nw, model='beh', reduced=False):
    for vmin in (0, 4.5):
        print(f'\n=== c1. Power-up, no switch in the path, {model}, vmin {vmin} V, 32R: 2c closes at RAIL_OK with a ramp; '
              f'the J112 input mute releases 2.8 s after RAIL_OK ===')
        print('click = peak jack change while 2c ramps (LF, mV); t>10mV (ms); E (nJ into 32R); ILME = peak LME49600 '
              'current then (mA); muted / leak / step as b1; ramp = 2c ramp time, mm = -V ramp longer by, sk = -V switch late')
        rows = [('together, ramp 10 ms', dict(tramp=0.01)), ('together, ramp 30 ms', dict(tramp=0.03)),
                ('together, ramp 100 ms', dict(tramp=0.1)), ('-V 100 ms late, ramp 30 ms', dict(tdn=0.1, tramp=0.03)),
                ('-V 300 ms late, ramp 30 ms', dict(tdn=0.3, tramp=0.03)), ('+V 300 ms late, ramp 30 ms', dict(tdp=0.3, tramp=0.03)),
                ('ramp 30 ms, mm 5 %', dict(tramp=0.03, mramp=1.05)), ('ramp 30 ms, mm 20 %', dict(tramp=0.03, mramp=1.2)),
                ('ramp 10 ms, sk 0.1 ms', dict(tramp=0.01, skew2c=1e-4)), ('ramp 10 ms, sk 1 ms', dict(tramp=0.01, skew2c=1e-3)),
                ('ramp 30 ms, sk 3 ms', dict(tramp=0.03, skew2c=3e-3)), ('ramp 100 ms, sk 10 ms', dict(tramp=0.1, skew2c=1e-2)),
                ('ramp 30 ms, 0 dBu at CRS', dict(tramp=0.03, vsig=P.dbu_pk(0), tsig=0.0)),
                ('ramp 30 ms, 0 dBu, J112P5', dict(tramp=0.03, vsig=P.dbu_pk(0), tsig=0.0, _j='J112P5')),
                ('ramp 30 ms, 0 dBu, J112P1', dict(tramp=0.03, vsig=P.dbu_pk(0), tsig=0.0, _j='J112P1'))]
        if vmin > 0:
            rows = [r for r in rows if r[0] in ('together, ramp 10 ms', 'together, ramp 100 ms', '-V 300 ms late, ramp 30 ms',
                                               'ramp 30 ms, mm 20 %', 'ramp 10 ms, sk 1 ms', 'ramp 100 ms, sk 10 ms')]
        if reduced:
            keep = (('together, ramp 10 ms', 'together, ramp 100 ms', '-V 300 ms late, ramp 30 ms', 'ramp 30 ms, mm 20 %',
                     'ramp 10 ms, sk 1 ms', 'ramp 30 ms, 0 dBu at CRS') if vmin == 0 else
                    ('together, ramp 10 ms', 'ramp 10 ms, sk 1 ms'))
            rows = [r for r in rows if r[0] in keep]
        jobs, names = [], []
        for nm, cp in rows:
            cp = dict(cp); jm = cp.pop('_j', 'J112F')
            jobs.append((job_up, (model, dict(CCFG, jfet=jm), dict(DETP, vmin=vmin, **cp), 32, 3.5,
                                  50e-6 if cp.get('vsig') else 100e-6, 'cup')))
            names.append(nm)
        res = pmap(jobs, nw)
        print(f'{"case":28s} {"click":>8s} {"t>10mV":>7s} {"E nJ":>8s} {"ILME":>6s} {"muted":>8s} {"leak":>8s} {"step":>8s} {"settled":>8s}')
        for nm, r in zip(names, res):
            if 'err' in r: print(f'{nm:28s} ERROR {r["err"][:160]}'); continue
            print(f'{nm:28s} {fmv(r.get("click"))} {r.get("click_t10", 0) * 1e3:7.1f} {r.get("e_click", 0) * 1e9:8.2f} '
                  f'{r.get("ilme", 0) * 1e3:6.1f} {fmv(r["muted"])} {fmv(r.get("leak"))} {fmv(r.get("step"))} {fmv(r.get("step_set"))}')


def t_rfree_faults(nw, model='beh', cases=None, variants=None, tstop=1.5, prog=True):
    variants = variants or [('no bleed', {}), ('C3 0.8m / C4 1.2m', dict(c3=0.8e-3, c4=1.2e-3)),
                            ('C3 1.2m / C4 0.8m', dict(c3=1.2e-3, c4=0.8e-3)),
                            ('active bleed 22R, C +/-20 %', dict(blact=1 / 22.0, c3=0.8e-3, c4=1.2e-3)),
                            ('active bleed 22R, C -/+20 %', dict(blact=1 / 22.0, c3=1.2e-3, c4=0.8e-3))]
    print(f'\n=== c2. No switch in the path: mains-off and bus faults, playing before, {model} vmin 0, 32R; 2c opens at '
          f'RAIL_OK, the input mute engages (gate to 0 V, 1 ms), +/-VP then decays on C3 / C4 ===')
    print('columns as a2 (S: silence, P: 0 dBu programme); vp end = +/-VP at the end of the run (V)')
    jobs, names = [], []
    for nm, cp in (cases or DOWN2):
        for vn, vp in variants:
            for pg in ((0, 1) if (vn == 'no bleed' and prog) else (0,)):
                p = dict(DETP, **cp, **vp)
                if pg: p.update(vsig=P.dbu_pk(0), tsig=0.0)
                jobs.append((job_fault, (model, CCFG, p, 32, 0.05, tstop, 50e-6, f'c{model}')))
                names.append((nm, vn + (' P' if pg else '')))
    res = pmap(jobs, nw)
    for (nm, vn), r in zip(names, res):
        if 'err' in r: print(f'{nm:32s} {vn:30s} ERROR {r["err"][:150]}'); continue
        print(f'{nm:32s} {vn:30s} vp end {r["vpp_end"]:6.2f}/{r["vpn_end"]:6.2f}  {fault_row(r)}')


def t_rfree_muted(nw):
    print('\n=== c3. Programme while the input mute holds (both rails up, 2c closed; the 2.8 s of every power-up), beh, '
          '32R, PHONES at the top, 1 kHz; J112 corners ===')
    jobs, names = [], []
    for jm, lv in (('J112F', 0), ('J112F', 20), ('J112P5', 20), ('J112P1', 20)):
        jobs.append((job_prog, ('beh', dict(CCFG, jfet=jm), dict(DETP, mute=1), 32, lv)))
        names.append((jm, lv))
    for lv in (0,):
        jobs.append((job_prog, ('beh', CCFG, dict(DETP), 32, lv)))
        names.append(('playing', lv))
    res = pmap(jobs, nw)
    play = {lv: r for (jm, lv), r in zip(names, res) if jm == 'playing' and 'err' not in r}
    print('jack AC rms (mV, the DC offset removed) and DC (mV); depth = AC rms against the playing level at the same CRS '
          'level (0 dBu playing x 10^(L/20); +20 dBu would clip, so this is the mute\'s attenuation, not a level)')
    print(f'{"J112":10s} {"CRS":>7s} {"AC rms mV":>10s} {"DC mV":>7s} {"depth dB":>9s}')
    for (jm, lv), r in zip(names, res):
        if 'err' in r: print(jm, lv, 'ERROR', r['err'][:150]); continue
        rel = 20 * np.log10(max(r['jac'], 1e-12) / (play[0]['jac'] * 10 ** (lv / 20))) if 0 in play else float('nan')
        print(f'{jm:10s} {lv:+5d}dBu {r["jac"] * 1e3:10.3f} {r["jdc"] * 1e3:7.2f} {rel:9.1f}')


# =====================================================================================================================
# d: K6 release as built

def vd4148(i, T=23):
    vt = 0.02585 * (T + 273.15) / 300.0
    return 1.752 * vt * math.log(1 + max(i, 0) / 2.52e-9) + 0.568 * i


def k6_decay(L, frac, T=23, vbus=17.0, vce=0.1, dt=2e-7):
    """Coil current after Q1 opens, freewheeling through the 1N4148 (the 560R is outside that loop): from I0 to the
    current at the dropout voltage (frac x 12 V over the coil resistance at T)."""
    R = 1315 * (1 + 0.00393 * (T - 23))
    i = (vbus - vce) / (560 + R); i0 = i
    irel = frac * 12.0 / R
    t = 0.0
    while i > irel:
        i -= dt * (R * i + vd4148(i, T)) / L
        t += dt
    return t, i0, irel


def t_k6():
    print('\n=== d. K6 (G6K-2F-Y DC12) release as built: coil current decay through D22 (1N4148 across the coil alone; '
          'R137 560R is outside that loop) to the dropout current, plus the mechanical release (hand calculation) ===')
    print('Coil 1,315 R +/-10 % at 23 C (+0.393 %/K), R137 560R from +17 V: 9.0 mA. Dropout (Omron G6K datasheet p. 4, '
          '"Ambient temperature vs. must operate or must release voltage", G6K-2G): ~19-22 % of rated at 23 C, ~14-17 % '
          'at -40 C, ~23-28 % at 70 C; guaranteed >= 10 %. Release time 3 ms max (p. 2; measured without a coil diode); '
          'operate / release time distribution (p. 5, 50 relays, 23 C): 1.3-1.8 ms. The coil inductance is not published '
          'for the G6K. Omron publishes it for its other 12 V signal relays: G6H-2 (polarised, 5 mm profile, 1,028 R) '
          '0.43 / 0.37 H, L / R 0.42 / 0.36 ms (armature off / on); G6E 1.20 / 0.99 H on 720 R (1.67 / 1.38 ms); '
          'G5V-2 1.1 / 1.06 H on 720 R (1.53 / 1.47 ms). L / R scales with the relay\'s size squared, not with its coil '
          'voltage. The G6K\'s operate time (~1.5 ms at a 12 V step, pick-up ~65 % of rated, so t_pickup = 1.05 L / R) '
          'leaves armature travel only if L / R is under ~1 ms: estimate L ~0.5 H (G6H-like, L / R 0.38 ms), 1 H the '
          'conservative bound the operate time still allows; 2 H and 3 H (spec section 8\'s 8.5 ms) are pessimistic bounds')
    print(f'{"L (H)":>6s} {"L/R ms":>7s} {"T C":>4s} {"drop %":>7s} {"I0 mA":>6s} {"Irel mA":>8s} {"decay ms":>9s} '
          f'{"NO opens ms (typ mech 1.5)":>27s} {"(max mech 3.0)":>15s}')
    for L in (0.4, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0):
        for T, fr in ((23, 0.21), (23, 0.18), (23, 0.10), (-40, 0.13), (70, 0.24)):
            t, i0, ir = k6_decay(L, fr, T)
            R = 1315 * (1 + 0.00393 * (T - 23))
            print(f'{L:6.1f} {L / R * 1e3:7.2f} {T:4d} {fr * 100:7.0f} {i0 * 1e3:6.2f} {ir * 1e3:8.2f} {t * 1e3:9.2f} '
                  f'{(0.17e-3 + t + 1.5e-3) * 1e3:27.2f} {(0.17e-3 + t + 3.0e-3) * 1e3:15.2f}')
    print('NO opens = RAIL_OK 0.17 ms after the crowbar starts (om_phones.py k6win) + decay + mechanical release (G6K '
          'release time ~1.5 ms typ / 3 ms max, measured without a coil diode, so the mechanical part is at most that). '
          'The phones output first moves (> 10 mV) 6.5 ms (ti) / 7.8-8.2 ms (beh) after a 1 ms crowbar, 6.8-9.0 ms with '
          'the console capacitance holding the bus up (round-1 checker). The as-built leak needs the NO still closed '
          'when the output moves; the inductance at which that starts, per corner:')
    # the inductance at which the NO opens just as the phones output starts to move (ti, 6.5 ms), per corner
    for T, fr, mech in ((23, 0.21, 1.5e-3), (23, 0.10, 3.0e-3), (-40, 0.13, 3.0e-3)):
        lo, hi = 0.1, 20.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            t, _, _ = k6_decay(mid, fr, T, dt=1e-6)
            if 0.17e-3 + t + mech < 6.5e-3: lo = mid
            else: hi = mid
        print(f'  break-even L (NO open at 6.5 ms): {lo:.2f} H at {T} C, dropout {fr * 100:.0f} %, mechanics {mech * 1e3:.1f} ms')


# =====================================================================================================================
# e: B2 with the corrected LME49600 output resistance

B2ROWS = [('A as built (series K6, tap PHO, 2R2)', dict(out='series', tap='pho', rout=2.2), {}),
          ('B2 22R, gain as built', dict(out='shunt', tap='buf', rout=22), {}),
          ('B2 22R, Rg 1K1 (gain 5.27)', dict(out='shunt', tap='buf', rout=22), dict(rg=1.1e3)),
          ('B2 47R, gain as built', dict(out='shunt', tap='buf', rout=47), {}),
          ('B2 47R, Rg 715R (gain 7.57)', dict(out='shunt', tap='buf', rout=47), dict(rg=715.0))]


def job_ac_k6(cfg, p, rl, muted=False):
    """Gain CRS -> jack for the contact maps (contacts as fixed resistors in their state), pot at the top."""
    q = dict(p, rl=rl, tdp=-1, tdn=-1)
    _N[0] += 1
    base = os.path.join(RAW, f'{PFX}_acb2_{os.getpid()}_{_N[0]}')
    fg = base + '_g.txt'
    ctl = f""".control
set noaskquit
set wr_singlescale
op
ac dec 40 5 100k
wrdata {fg} v(phjl) v(srcl)
quit
.endc"""
    txt = deck2('beh', cfg, q, ctl).replace('VSl srcl 0 DC 0 AC 0', 'VSl srcl 0 DC 0 AC 1')
    on = lambda closed: '{rc}' if closed else '1e9'
    txt = re.sub(r'^SNO(\w) (\S+) (\S+) noc 0 SWC$', lambda mm: f'RNO{mm.group(1)} {mm.group(2)} {mm.group(3)} {on(not muted)}', txt, flags=re.M)
    txt = re.sub(r'^SNC(\w) (\S+) (\S+) ncc 0 SWC$', lambda mm: f'RNC{mm.group(1)} {mm.group(2)} {mm.group(3)} {on(muted)}', txt, flags=re.M)
    open(base + '.cir', 'w').write(txt)
    r = subprocess.run(['ngspice', '-b', base + '.cir'], capture_output=True, text=True, cwd=HERE, timeout=300)
    if not os.path.exists(fg): raise RuntimeError('ac: no output ' + (r.stdout + r.stderr)[-600:])
    g = np.loadtxt(fg); os.unlink(fg)
    f = g[:, 0]; H = (g[:, 1] + 1j * g[:, 2]) / (g[:, 3] + 1j * g[:, 4] + 1e-30)
    at = lambda fx: 20 * np.log10(abs(complex(np.interp(np.log(fx), np.log(f), H.real), np.interp(np.log(fx), np.log(f), H.imag))))
    return {fx: at(fx) for fx in (20, 1000, 20000)}


def t_b2(nw):
    print('\n=== e1. B2 level (beh AC, PHONES at the top; CRS 0 dBu -> jack): gain in dB and the 32R level at 0 dBu CRS ===')
    jobs, names = [], []
    for nm, cfg, cp in B2ROWS:
        for rl in (1e9, 300, 32, 16):
            jobs.append((job_ac_k6, (cfg, cp, rl)))
            names.append((nm, rl))
    res = pmap(jobs, nw)
    print(f'{"option":38s} {"open":>7s} {"300R":>7s} {"32R":>7s} {"16R":>7s} {"32R V rms @0dBu":>16s} {"mW":>6s}')
    for k in range(0, len(names), 4):
        r = res[k:k + 4]
        if any('err' in x for x in r): print(names[k][0], 'ERROR', [x.get('err') for x in r if 'err' in x][0][:150]); continue
        v32 = 0.7746 * 10 ** (r[2][1000] / 20)
        print(f'{names[k][0]:38s} {r[0][1000]:7.2f} {r[1][1000]:7.2f} {r[2][1000]:7.2f} {r[3][1000]:7.2f} {v32:16.2f} {v32 ** 2 / 32 * 1e3:6.0f}')
    print('\n=== e2. B2 stress (beh, LME Ro 4.3R): programme while muted (K6 released: the 2.8 s of every power-up, a '
          're-arm, a failed drive), 32R cans, 1 kHz, worst side ===')
    jobs, names = [], []
    for nm, cfg, cp in B2ROWS[1:]:
        for lv in (0, 10):
            jobs.append((job_prog, ('beh', cfg, dict(cp, mute=1), 32, lv)))
            names.append((nm, lv))
    res = pmap(jobs, nw)
    print(f'{"option":38s} {"CRS":>7s} {"I pk mA":>8s} {"P_LME W":>8s} {"P_Rout W":>9s} {"jack rms mV":>12s}')
    for (nm, lv), r in zip(names, res):
        if 'err' in r: print(nm, lv, 'ERROR', r['err'][:150]); continue
        print(f'{nm:38s} {lv:+5d}dBu {r["ipk"] * 1e3:8.0f} {r["plme"]:8.2f} {r["prout"]:9.2f} {r["jrms"] * 1e3:12.2f}')


# =====================================================================================================================

if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    nw = min(int(sys.argv[2]) if len(sys.argv) > 2 else 1, 2)
    print('om_phones2.py: phones round 2 (see the docstring). LME49600 output resistance 4.3 ohm (beh and ti). '
          'Option names ending in * ran with looser tolerances; every 2c (c) run uses reltol 1e-3; TI runs reltol 1e-3.')
    if what in ('det', 'all'):
        t_det_design(); t_det_faults(nw)
    if what in ('vpok', 'all'):            # an open R3 / R4 with a +/-VP window on the LEDs as well
        t_det_faults(nw, cfgs=[('D + VP window 12 V', dict(DCFG, vpok=True), {})],
                     faults=[f for f in DET_FAULTS if f[1] in ('r3', 'r4')], title='a2v')
    if what in ('detc', 'all'):            # the switch-free variant's detector rows (record only): amplifier failures
        t_det_faults(nw, cfgs=DET_CFGS_C, faults=[f for f in DET_FAULTS if f[1] in ('u27p_l', 'u26n_l')], title='a2c',
                     progs=(0,))
    if what in ('ssr', 'all'):
        t_ssr_ac(nw); t_ssr_up(nw); t_ssr_faults(nw)
    if what in ('aqy', 'all'):
        t_ssr_ac(nw, parts=AQY_PARTS, title='b3a')
        t_ssr_faults(nw, parts=[(n, SSR[k]) for n, k in (('AQY212G3HS typ', 'AQY212G3HS'), ('AQY212G3HS max', 'AQY212G3HS max'))],
                     cases=[c for c in DOWN2 if not c[0].startswith('mains-off, both')], title='b2a')
    if what in ('ssrti', 'all') and HAVE_OPA_TI:
        t_ssr_faults_ti(nw, prog=False)
    if what in ('ssrtiup', 'all') and HAVE_OPA_TI:
        t_ssr_up_ti(nw)
    if what == 'ssrtiprog' and HAVE_OPA_TI:    # not in 'all': 13-18 ms of programme did not finish in 6-7 min (TI macro)
        t_ssr_faults_ti(nw, prog=True, cases=[c for c in DOWN2 if 'crowbar' in c[0]])
    if what in ('rfree', 'all'):           # for the record only (2026-11-13: a PhotoMOS is allowed): a reduced set
        t_rfree_up(nw, reduced=True)
        t_rfree_faults(nw, cases=[c for c in DOWN2 if c[0].startswith(('mains-off, +V', '-V crowbar', '+V crowbar', '-V lost'))],
                       variants=[('no bleed', {}), ('C3 0.8m / C4 1.2m', dict(c3=0.8e-3, c4=1.2e-3)),
                                 ('active bleed 22R, C +/-20 %', dict(blact=1 / 22.0, c3=0.8e-3, c4=1.2e-3))])
        t_rfree_muted(nw)
    if what == 'c3':
        t_rfree_muted(nw)
    if what == 'rfree23':                 # c2 / c3 alone (re-run after the 2c DC-point fix)
        t_rfree_faults(nw, cases=[c for c in DOWN2 if c[0].startswith(('mains-off, +V', '-V crowbar', '+V crowbar', '-V lost'))],
                       variants=[('no bleed', {}), ('C3 0.8m / C4 1.2m', dict(c3=0.8e-3, c4=1.2e-3)),
                                 ('active bleed 22R, C +/-20 %', dict(blact=1 / 22.0, c3=0.8e-3, c4=1.2e-3))])
        t_rfree_muted(nw)
    if what == 'rfreeti' and HAVE_OPA_TI:       # not in 'all' (record-only variant; not run on 2026-11-13)
        t_rfree_faults(nw, model='ti', cases=[c for c in DOWN2 if c[0].startswith(('-V crowbar', '-V lost'))],
                       variants=[('no bleed', {}), ('active bleed 22R, C +/-20 %', dict(blact=1 / 22.0, c3=0.8e-3, c4=1.2e-3))],
                       tstop=1.0, prog=False)
    if what in ('k6', 'all'):
        t_k6()
    if what in ('b2', 'all'):
        t_b2(nw)
