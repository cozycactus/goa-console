"""Option 2 of the output-mute proposal: the PSU's two rails made to rise and fall together, and what that leaves at an
un-muted DRV135 output (no relay: the "none" map of om_drv.py). This file holds the shared two-rail deck (also used by
om_entry.py) and the option 2a runs: a tracking clamp on the two LM1084 ADJ nodes.

PSU (psu_spec.md v0.2, sim/psu.cir, both rails): two isolated LRS-150-24 at 21.6 V (a voltage source with an 8 A limit,
no sinking, 30 ms rise; Mean Well LRS-150-SPEC 2025-04-07: set-up 500 ms, rise 30 ms, hold-up 40 ms typ. at 230 VAC
and full load), 10 uH / 2200 uF, LM1084-ADJ, 120R / 1K5 / 47 uF on ADJ, 220 uF out, SS54 reverse diode, LED, an SCR
crowbar (latching; fired by time or by the other rail's SCR). The -V rail is the same regulator with its output on 0 V
and its return on -V.
  LM1084 model: 1.25 V reference, ~1.1-1.3 V dropout, and the FOLD-BACK current limit of TI SNVS037H fig. 5-2 (25 C typ.:
  ~8 A up to 8 V input-output differential, 4 A at 15 V, 1 A at 18 V, 0.7 A at 20 V, 0.55 A at 25 V; table row: 5.5 A min
  at 5 V, 0.3 A min at 25 V), scaled by kila / kilb (1 = typ., 0.69 = the 5 V minimum). sim/psu.cir has a flat 6 A.
Cable: 2 m, 34 mR + 3 uH per rail. Console (netlists of 2026-11-12): master entry SS54 D1 / D2; wing PTCs; 24 strips
(10R + 220u VA, 10R + 47u VL each, MBR140 reverse clamps), 4 groups (10R + 220u, 10R + 47u), master VA 1R + 470u, VP
2R2 + 1000u, VM / VL 10R + 47u: 9.0 mF per rail. Loads at +/-17 V: 2.60 A rail to rail (op-amps, drivers: full current
above ~4 V of total supply, nothing below ~1.5 V), 0.19 A per rail to ground, +V LEDs 0.52 A (from 2.5 V up):
3.31 / 2.79 A as master spec section 27. The DRV135 under test sits on the master's VA branch (post-amp, 47R, 100 uF,
22R + 10 uF in the Sense loop, 100 pF + 10K per leg), models 'beh' / 'ti' from om_drv.py.

Option 2a, tracking clamp (three transistors): a 4K7 + 4K7 divider between the two regulator outputs has its midpoint M
at (V+ + V-) / 2. M above ~+0.65 V: QA (NPN, emitter 0 V, base from M through 470R) sinks the +V regulator's ADJ through
22R. M below ~-0.65 V: QB1 (PNP) turns on QB2 (NPN, emitter -V), which sinks the -V regulator's ADJ. Generic
BC817-40 / BC807-40 class models (not the makers').

Other options in the deck (om_entry.py uses them): sw = none / relay / fet (one MOSFET per rail, body diode) / fet2 (back to
back, no body-diode path) between each regulator output and the PSU's output terminal; pd = a power-down latch armed
once both rails are in regulation, set when either regulated rail leaves 16.2 V or either SMPS input (the LC node) falls
below 20 V (the early warning: the LM1084 drops out at ~18.3 V); pdadj pulls both ADJ nodes when pd sets; bal = an active
balancing load at the output terminals (enabled by pd; loads whichever rail is larger so |V+| = |V-|); dump = a load of rd
on each rail at the terminals when pd sets; xtrig = either SCR fires the other 20 us later.

usage: python3 sim/review/output_mute/om_track.py [beh|ti] [vmin]     -> prints the tables (om_track.out)
"""
import os, sys, subprocess, numpy as np
from om_drv import OA, DRV_BEH, DRV_TI, M, HAVE_TI, RAW, HERE, pk

# LM1084 fold-back current limit, SNVS037H fig. 5-2 at 25 C (read off the plot): (input - output, A)
FB = '0,8, 8,8, 10,6.8, 12,5.6, 14,4.5, 15,4.0, 16,3.2, 17,2.2, 17.5,1.5, 18,1.0, 20,0.72, 25,0.55, 30,0.55'

DEF = dict(gc=2.6, gw=0.5, fold=1, ta=0, tb=0, tr=0.03, toffa=100, toffb=100, tf=0.01, ca=47e-6, cb=47e-6, kila=1,
           kilb=1, clamp=0, rc=22, tcrowa=100, tcrowb=100, xtrig=0, pdscr=0, pdadj=0, bal=0, gb=20, imax=3, db=0,
           vbmin=3, dump=0, rd=1.0, kcon=1, srate=100, sfast=100, vknee=3, tdon=0.1, mute=0, eps=0, slave=1, dn=0,
           tdn=1e-6, top=0.010, trel=0.005, rpre=0, skew=0.5e-3, rsw=0.02, thr_raw=20, thr_reg=16.2, sw='none')


def sm(x, w):
    """smooth step 0 -> 1 around x = 0, width w (as text for a B source)"""
    return f'0.5*(1+tanh(({x})/{w}))'


def g(a, b):
    """rail-to-rail load factor: half current at gc volts of total supply, width gw (default: full above ~4 V, nothing
    below ~1.5 V)"""
    return f'0.5*(1+tanh((V({a})-V({b})-{{gc}})/{{gw}}))'


def psu(q):
    return f"""* ---- SMPS A (+V rail, return 0 V): LRS-150-24 at 21.6 V, 8 A limit, no sinking, rise tr from ta; hold-up ends at toffa
BVSA vsa 0 V=21.6*max(0,min(1,(time-{{ta}})/{{tr}}))*max(0,min(1,1-(time-{{toffa}})/{{tf}}))
BSA 0 sai I=max(0, min(8, (V(vsa)-V(rawa))/0.02))
VSA sai rawa 0
CSA rawa 0 470u
L1A rawa l1a 10u
RL1A l1a lca 5m
C1A lca c1ea 2200u
RC1A c1ea 0 18m
C1BA lca 0 100n
* LM1084 U1: fold-back limit (fig. 5-2) x kila, 1.25 V reference, dropout
BPA lca vp I={{kila}}*({{fold}} > 0 ? pwl(V(lca)-V(vp),{FB}) : 6)*max(0,tanh(50*(1.25-(V(vp)-V(adja)))))*max(0,tanh((V(lca)-V(vp)-1.1)/0.15))
RQA lca 0 4.3k
R1A vp adja 120
R2A adja 0 1.5k
CADJA adja 0 {{ca}}
IADJA 0 adja DC 55u
DADJA adja vp DPROT
DINA vp lca DPROT
COUTA vp coa 220u
RCOA coa 0 0.1
CO2A vp 0 100n
DREVA 0 vp DSK54
RLEDA vp 0 4.7k
* SCR Q2 (latch la): about 0.9 V at 8 A once fired
BSCRA vp 0 I=V(la)*max(0,V(vp)-0.7)/0.03
* ---- SMPS B (-V rail: regulator output on 0 V, return vn), from tb; hold-up ends at toffb
BVSB vsb 0 V=21.6*max(0,min(1,(time-{{tb}})/{{tr}}))*max(0,min(1,1-(time-{{toffb}})/{{tf}}))
BSB vn sbi I=max(0, min(8, (V(vsb)-(V(rawb)-V(vn)))/0.02))
VSB sbi rawb 0
CSB rawb vn 470u
L1B rawb l1b 10u
RL1B l1b lcb 5m
C1B lcb c1eb 2200u
RC1B c1eb vn 18m
C1BB lcb vn 100n
BPB lcb 0 I={{kilb}}*({{fold}} > 0 ? pwl(V(lcb),{FB}) : 6)*max(0,tanh(50*(1.25-(0-V(adjb)))))*max(0,tanh((V(lcb)-1.1)/0.15))
RQB lcb vn 4.3k
R1B 0 adjb 120
R2B adjb vn 1.5k
CADJB adjb vn {{cb}}
IADJB vn adjb DC 55u
DADJB adjb 0 DPROT
DINB 0 lcb DPROT
COUTB 0 cob 220u
RCOB cob vn 0.1
CO2B 0 vn 100n
DREVB vn 0 DSK54
RLEDB 0 vn 4.7k
BSCRB 0 vn I=V(lb)*max(0,-V(vn)-0.7)/0.03
* ---- SCR latches: fired at tcrowa / tcrowb, or (xtrig) ~20 us after the other one
BLA 0 la I=1e-3*max(0,1-V(la))*max(max(u(time-{{tcrowa}}), {{xtrig}}*u(V(lbd)-0.5)), {{pdscr}}*u(V(pd)-0.5))
CLA la 0 10n
RLA la 0 1e9
RLBD lb lbd 15k
CLBD lbd 0 1n
BLB 0 lb I=1e-3*max(0,1-V(lb))*max(max(u(time-{{tcrowb}}), {{xtrig}}*u(V(lad)-0.5)), {{pdscr}}*u(V(pd)-0.5))
CLB lb 0 10n
RLB lb 0 1e9
RLAD la lad 15k
CLAD lad 0 1n
"""


CLAMP = """* ---- option 2a: tracking clamp on the two ADJ nodes
RDA vp m 4.7k
RDB m vn 4.7k
RBA m ba 470
QA ca1 ba 0 QN40
RCA adja ca1 {rc}
RBB m bb 470
QB1 cb1 bb 0 QP40
RB2 cb1 b2 1k
RBE2 b2 vn 10k
QB2 cb2 b2 vn QN40
RCB adjb cb2 {rc}
"""


def control(q):
    """ok: both regulated rails in regulation and both SMPS inputs up; arm: ok seen for ~80 ms; pd: power-down latch
    (set when ok is lost after arming); tm / en: the switch's on-delay and enable."""
    ok = '*'.join(sm(x, 0.02) for x in ('V(vp)-{thr_reg}', '-{thr_reg}-V(vn)', 'V(lca)-{thr_raw}',
                                         'V(lcb)-V(vn)-{thr_raw}'))
    return f"""* ---- control (behavioural): ok, arming, power-down latch, on-delay and switch enable
BOK ok 0 V={ok}
BARM 0 arm I=V(ok)*15*max(0,1.2-V(arm))
CARM arm 0 1
RARM arm 0 1e9
BPD 0 pd I=1e-3*max(0,1-V(pd))*u(V(arm)-1)*max(0,1-V(ok))
CPD pd 0 10n
RPD pd 0 1e9
BTM 0 tm I=V(ok)*(1/{{tdon}})*(1-{sm('V(tm)-1.1', 0.01)}) - (1-V(ok))*1e3*V(tm)
CTM tm 0 1
RTM tm 0 1e9
BEN en 0 V={sm('V(tm)-1', 0.005)}*V(ok)*(1-V(pd))
"""


def switch(q):
    s = q['sw']
    if s == 'none':
        return ('* ---- no switch: regulator outputs straight to the output terminals\nRSWP vp tp 1m\nRSWN vn tn 1m\n'
                'VKP kp 0 1\nVKN kn 0 1\n')
    if s == 'relay':
        return f"""* ---- 2-pole power relay: closes top after en, opens trel after en drops; the -V pole skew later both ways
REN1 en ta1 50
T1 ta1 0 tb1 0 Z0=50 TD={{top}}
RT1 tb1 0 50
REN2 en ta2 50
T2 ta2 0 tb2 0 Z0=50 TD={{trel}}
RT2 tb2 0 50
REN3 en ta3 50
T3 ta3 0 tb3 0 Z0=50 TD={{top+skew}}
RT3 tb3 0 50
REN4 en ta4 50
T4 ta4 0 tb4 0 Z0=50 TD={{trel+skew}}
RT4 tb4 0 50
BPDB pdb 0 V=V(pd)
REN6 pdb ta6 50
T6 ta6 0 tb6 0 Z0=50 TD={{trel}}
RT6 tb6 0 50
REN7 pdb ta7 50
T7 ta7 0 tb7 0 Z0=50 TD={{trel+skew}}
RT7 tb7 0 50
* rpre = 1: contacts closed from the start (the console powered as built), opened trel after pd (power-down runs)
BKP kp 0 V={sm('max({rpre}*(1-2*V(tb6)), 4*V(tb1)*V(tb2))-0.5', 0.05)}
BKN kn 0 V={sm('max({rpre}*(1-2*V(tb7)), 4*V(tb3)*V(tb4))-0.5', 0.05)}
BSWP vp tp I=V(kp)*(V(vp)-V(tp))/{{rsw}}
BSWN tn vn I=V(kn)*(V(tn)-V(vn))/{{rsw}}
RSWPL vp tp 1e7
RSWNL tn vn 1e7
* the opening contact's arc as a ~60 V clamp, either direction
DZP1 vp zp DZ60
DZP2 tp zp DZ60
DZN1 vn zn DZ60
DZN2 tn zn DZ60
"""
    # MOSFETs: +V follows the ramp reference vr (srate V/s from en; off in ~10 us when en drops); -V slaved to +V
    # (|V(tn)| held to V(tp) - eps) or (slave=0) following its own reference vrn (rate x (1 + dn), started tdn later).
    body = '' if s == 'fet2' else '* body diodes of the single MOSFETs\nDBP tp vp DBODY\nDBN vn tn DBODY\n'
    if q['slave']:
        trk = sm('V(tp)+V(tn)-{eps}-0.05', 0.01)
        kn = f"{sm('V(vr)-0.2', 0.05)}*max({trk}, {sm('V(vr)-19', 0.05)})"
        vrn = ''
    else:
        kn = f"max({sm('V(vrn)+V(tn)-0.05', 0.01)}, {sm('V(vrn)-19', 0.05)})*{sm('V(vrn)-0.2', 0.05)}"
        vrn = f"""REN5 en ta5 50
T5 ta5 0 tb5 0 Z0=50 TD={{tdn}}
RT5 tb5 0 50
BVRN 0 vrn I=2*V(tb5)*{{srate}}*(1+{{dn}})*(1-{sm('V(vrn)-19.5', 0.02)}) - (1-2*V(tb5))*1e5*V(vrn)
CVRN vrn 0 1
RVRN vrn 0 1e9
"""
    return f"""* ---- MOSFET pair ({'back to back' if s == 'fet2' else 'one per rail'}): servo ramp; both gates pulled off
*      through 2 us (gon) when en drops, whatever the servo asks
BVR 0 vr I=V(en)*({{srate}}+({{sfast}}-{{srate}})*(1-{sm('V(vr)-{vknee}', 0.05)}))*(1-{sm('V(vr)-19.5', 0.02)}) - (1-V(en))*1e5*V(vr)
CVR vr 0 1
RVR vr 0 1e9
BGON gon1 0 V={sm('V(en)-0.5', 0.05)}
RGON gon1 gon 2k
CGON gon 0 1n
{vrn}BKP kp 0 V=V(gon)*max({sm('V(vr)-V(tp)-0.05', 0.01)}, {sm('V(vr)-19', 0.05)})*{sm('V(vr)-0.2', 0.05)}
BKN kn 0 V=V(gon)*{kn}
* output terminal decoupling on the console side of the switch (10 uF + 100 nF per rail)
CTP tp ctp 10u
RCTP ctp 0 0.1
CTN 0 ctn 10u
RCTN ctn tn 0.1
CTP2 tp 0 100n
CTN2 0 tn 100n
BSWP vp tp I=V(kp)*(V(vp)-V(tp))/{{rsw}}
BSWN tn vn I=V(kn)*(V(tn)-V(vn))/{{rsw}}
RSWPL vp tp 1e7
RSWNL tn vn 1e7
* avalanche of the off MOSFET (~60 V), either direction (the cable's 3 uH current when the switch opens)
DZP1 vp zp DZ60
DZP2 tp zp DZ60
DZN1 vn zn DZ60
DZN2 tn zn DZ60
{body}"""


def console(q):
    G = {k: g(*v) for k, v in dict(s=('sap', 'san'), gr=('gap', 'gan'), a=('vap', 'van'), p=('vpp', 'vpn'),
                                   m=('vmp', 'vmn'), l=('vlp', 'vln')).items()}
    return f"""* ---- output terminals: power-down options (enabled by pd)
BBALP tp 0 I={{bal}}*V(pd)*min({{imax}}, {{gb}}*max(0, (V(tp)+V(tn))/2-{{db}}))*{sm('V(tp)-V(tn)-{vbmin}', 0.2)}
BBALN 0 tn I={{bal}}*V(pd)*min({{imax}}, {{gb}}*max(0, -(V(tp)+V(tn))/2-{{db}}))*{sm('V(tp)-V(tn)-{vbmin}', 0.2)}
BDMP tp 0 I={{dump}}*V(pd)*max(0,V(tp))/{{rd}}
BDMN 0 tn I={{dump}}*V(pd)*max(0,-V(tn))/{{rd}}
* ---- 2 m cable
RCABA tp cxp 34m
LCABA cxp cbp 3u
RCABB tn cxn 34m
LCABB cxn cbn 3u
* ---- console: master power entry (J1), SS54 D1 / D2
D1C 0 cbp DSK54
D2C cbn 0 DSK54
* wing PTCs F1 || F3, F2 || F4
RPTP cbp wbp 0.045
RPTN cbn wbn 0.065
* 24 strips: VA 10R + 220u, VL 10R + 47u each; MBR140 on VA
RSAP wbp sap 0.4167
CSAP sap 0 {{5.28e-3*kcon}}
RSLP wbp slp 0.4167
CSLP slp 0 {{1.128e-3*kcon}}
RSAN wbn san 0.4167
CSAN san 0 {{5.28e-3*kcon}}
RSLN wbn sln 0.4167
CSLN sln 0 {{1.128e-3*kcon}}
DSAP 0 sap DMBR24
DSAN san 0 DMBR24
* 4 groups
RGAP wbp gap 2.5
CGAP gap 0 {{0.88e-3*kcon}}
RGLP wbp glp 2.5
CGLP glp 0 {{0.188e-3*kcon}}
RGAN wbn gan 2.5
CGAN gan 0 {{0.88e-3*kcon}}
RGLN wbn gln 2.5
CGLN gln 0 {{0.188e-3*kcon}}
DGAP 0 gap DMBR4
DGAN gan 0 DMBR4
* master branches: VA 1R + 470u (the DRV135 under test), VP 2R2 + 1000u, VM and VL 10R + 47u
RVAP cbp vap 1
CVAP vap 0 {{470e-6*kcon}}
RVAN cbn van 1
CVAN van 0 {{470e-6*kcon}}
RVPP cbp vpp 2.2
CVPP vpp 0 {{1e-3*kcon}}
RVPN cbn vpn 2.2
CVPN vpn 0 {{1e-3*kcon}}
RVMP cbp vmp 10
CVMP vmp 0 {{47e-6*kcon}}
RVMN cbn vmn 10
CVMN vmn 0 {{47e-6*kcon}}
RVLP cbp vlp 10
CVLP vlp 0 {{47e-6*kcon}}
RVLN cbn vln 10
CVLN vln 0 {{47e-6*kcon}}
* loads: rail to rail (op-amps, drivers), symmetric to ground, +V LEDs
BRS sap san I=2.09*{G['s']}
BRG gap gan I=0.244*{G['gr']}
BRA vap van I=0.14*{G['a']}
BRP vpp vpn I=0.065*{G['p']}
BRM vmp vmn I=0.04*{G['m']}
BRL vlp vln I=0.017*{G['l']}
RSYP sap 0 87.6
RSYN san 0 87.6
BLED slp 0 I=0.52*max(0,V(slp)-2.5)/14.5
* ---- the DRV135 under test: post-amp, build-out, coupler, DRV135, in-loop 22R + 10u, Sense nodes op / on (un-muted)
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
CVN vonr on 10.2u
CCP op 0 100p
RRP op 0 10k
CCN on 0 100p
RRN on 0 10k
* option 1 (mute=1): the shunt contacts, NC from each Sense node to ground while the relays are released; RAIL_OK on the
* master's bus (+VBUS > 13.6 V, -VBUS < -14.3 V), energised 2.8 s later, released at once; NC closes 9.5 ms after release
BOKM okm 0 V=0.25*(1+tanh((V(cbp)-13.6)/0.02))*(1+tanh((-14.3-V(cbn))/0.02))
BTMM 0 tmm I=V(okm)*(1/2.8)*(1-u(V(tmm)-1.2)) - (1-V(okm))*1000*V(tmm)
CTMM tmm 0 1
RTMM tmm 0 1e9
BENM enm 0 V=0.25*(1+tanh((V(tmm)-1)/0.002))*(1+tanh((V(okm)-0.5)/0.05))
REM2 enm tam2 50
TM2 tam2 0 tbm2 0 Z0=50 TD=9.5e-3
RTM2 tbm2 0 50
BNCM ncm 0 V={{mute}}*(1-V(enm))*(1-2*V(tbm2))
SNCP op 0 ncm 0 SWM
SNCN on 0 ncm 0 SWM
.model SWM SW(RON=0.1 ROFF=1e9 VT=0.5 VH=0.1)
"""


COLS = ('t', 'vp', 'vn', 'tp', 'tn', 'cbp', 'cbn', 'vap', 'van', 'adja', 'adjb', 'lca', 'lcb', 'op', 'on', 'ia', 'ib',
        'pd', 'en', 'kp', 'kn', 'vop', 'von', 'sap', 'san', 'la', 'lb', 'vopr', 'vonr', 'enm', 'wbp', 'wbn')


def deck(model, p, tstop, out, tmax=50e-6):
    q = dict(DEF); q.update(p); vmin = q.pop('vmin', 0)
    sw = q['sw']
    par = ' '.join(f'{k}={v}' for k, v in q.items() if k not in ('sw',))
    drv = DRV_BEH if model == 'beh' else DRV_TI.format(M=M)
    return f"""* two-rail PSU, option switches, console, one un-muted DRV135 output (om_track.py), model {model}, switch {sw}
.param {par}
.param hopa=0.6 hdrv=2.5 vmin={vmin}
{OA}
{drv}
{psu(q)}
{CLAMP if q['clamp'] else '* (no tracking clamp)'}
* 2a + early warning: both ADJ nodes pulled to their returns when pd sets
BPULA adja 0 I={{pdadj}}*V(pd)*max(0,V(adja))/22
BPULB adjb vn I={{pdadj}}*V(pd)*max(0,V(adjb)-V(vn))/22
{control(q)}
{switch(q)}
{console(q)}
.model DPROT D(IS=1e-12 N=1.8 RS=0.05)
.model DSK54 D(IS=1e-5 N=1.2 RS=0.02)
.model DMBR24 D(IS=1.2e-5 N=1.05 RS=0.004)
.model DMBR4 D(IS=2e-6 N=1.05 RS=0.02)
.model DBODY D(IS=1e-9 N=1.3 RS=0.01)
.model DZ60 D(IS=1e-12 N=1.5 RS=0.05 BV=60 IBV=1m)
* generic 45 V 500 mA high-gain pair (BC817-40 / BC807-40 class, hFE 400 / 300): not the makers' models
.model QN40 NPN(IS=3.3e-14 BF=400 VAF=100 IKF=0.8 ISE=5e-15 NE=1.5 RB=5 RC=0.3 RE=0.1 CJE=30p CJC=8p TF=0.6n TR=50n)
.model QP40 PNP(IS=3.3e-14 BF=300 VAF=60 IKF=0.6 ISE=5e-15 NE=1.5 RB=5 RC=0.4 RE=0.1 CJE=30p CJC=12p TF=0.7n TR=60n)
.options reltol=1e-4 abstol=1e-10 method=gear cshunt=1e-12
.control
set noaskquit
set wr_singlescale
tran 20u {tstop} 0 {tmax} uic
wrdata {out} v(vp) v(vn) v(tp) v(tn) v(cbp) v(cbn) v(vap) v(van) v(adja) v(adjb,vn) v(lca) v(lcb,vn) v(op) v(on) i(VSA) i(VSB) v(pd) v(en) v(kp) v(kn) v(vop) v(von) v(sap) v(san) v(la) v(lb) v(vopr) v(vonr) v(enm) v(wbp) v(wbn)
quit
.endc
.end
"""


def run(model, p, tstop, tag='om_track', tmax=50e-6):
    base = os.path.join(RAW, f'{tag}_{os.getpid()}')      # one name per process: several runs may share raw/
    out, cir = base + '.txt', base + '.cir'
    if os.path.exists(out): os.unlink(out)
    open(cir, 'w').write(deck(model, p, tstop, out, tmax))
    r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=3600)
    if not os.path.exists(out): raise RuntimeError(f'{tag}: no output\n' + (r.stdout + r.stderr)[-2000:])
    d = np.loadtxt(out)
    if d[-1, 0] < tstop * 0.999: raise RuntimeError(f'{tag}: stopped at {d[-1, 0]} s\n' + (r.stdout + r.stderr)[-800:])
    d = {k: d[:, i] for i, k in enumerate(COLS)}
    os.unlink(out)                                       # the raw text files are large; keep the deck (.cir)
    return d


def win(d, a, b):
    m = (d['t'] >= a) & (d['t'] <= b)
    return {k: v[m] for k, v in d.items()}


def resid(w):
    """Peak at the un-muted connector (= the Sense nodes): differential, common mode, either leg (V)."""
    return dict(diff=pk(w['op'] - w['on']), cm=pk((w['op'] + w['on']) / 2), leg=max(pk(w['op']), pk(w['on'])))


def imbal(w, alive=2.5):
    """Largest |V+ - |V-|| on the DRV135's own rails (master VA) while either is above `alive` volts."""
    a = np.maximum(w['vap'], -w['van']) > alive
    return float(np.max(np.abs(w['vap'][a] + w['van'][a]))) if a.any() else 0.0


def mv(x):
    return f'{x * 1e3:8.2f}' if x < 0.9995 else f'{x * 1e3:8.0f}'


def _one(job):
    """worker: run one case, return the metrics (and a few arrays) so the pool moves little data"""
    model, p, tstop, tag, a, b = job
    try:
        d = run(model, p, tstop, tag=tag)
    except Exception as e:
        return dict(err=str(e)[-300:])
    w = win(d, a, b); r = resid(w); e = win(d, tstop - 0.01, tstop)
    rsw = DEF['rsw']
    pp = w['kp'] * (w['vp'] - w['tp']) ** 2 / rsw
    pn = w['kn'] * (w['tn'] - w['vn']) ** 2 / rsw
    dt = np.diff(w['t'], prepend=w['t'][0])
    q = dict(DEF); q.update(p)
    m2 = (w['tp'] + w['tn']) / 2
    sup = 0.5 * (1 + np.tanh((w['tp'] - w['tn'] - q['vbmin']) / 0.2))
    ibp = q['bal'] * w['pd'] * np.minimum(q['imax'], q['gb'] * np.maximum(0, m2 - q['db'])) * sup
    ibn = q['bal'] * w['pd'] * np.minimum(q['imax'], q['gb'] * np.maximum(0, -m2 - q['db'])) * sup
    pb = ibp * w['tp'] + ibn * (-w['tn'])
    ipin = np.maximum(np.abs(w['vop'] - w['vopr']), np.abs(w['von'] - w['vonr'])) / 22
    p10 = np.maximum((w['sap'] - w['wbp']) ** 2, (w['san'] - w['wbn']) ** 2) / 10    # one strip's VA 10R
    t65 = float(np.sum(dt * (p10 > 6.5)))
    iscr = np.maximum(w['la'] * np.maximum(0, w['vp'] - 0.7), w['lb'] * np.maximum(0, -w['vn'] - 0.7)) / 0.03
    k0 = np.searchsorted(d['t'], a)
    return dict(vpre=(float(d['vap'][k0]), float(d['van'][k0])), r=r, imb=imbal(w), vend=(float(np.mean(e['vap'])), float(np.mean(e['van']))),
                pp=float(pp.max()), ep=float(np.sum(pp * dt)), pn=float(pn.max()), en=float(np.sum(pn * dt)),
                ia=float(w['ia'].max()), ib=float(w['ib'].max()), ibal=float(max(ibp.max(), ibn.max())),
                pb=float(pb.max()), eb=float(np.sum(pb * dt)), ipin=float(ipin.max()), p10=float(p10.max()), t65=t65, iscr=float(iscr.max()))


def runmany(jobs, workers=6):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_one, jobs))


def status(m, up=True):
    if 'err' in m: return 'ERROR'
    a, b = m['vend']
    if up and (a < 15 or b > -15): return f'STALL {a:+.1f}/{b:+.1f}'
    if not up and 'vpre' in m and (m['vpre'][0] < 15 or m['vpre'][1] > -15): return 'never up'
    return 'up' if up else 'ok'


def row(name, m, up=True, extra=''):
    if 'err' in m: return f'{name:70s} ERROR {m["err"][:120]}'
    r = m['r']
    return (f'{name:70s} {status(m, up):>15s} {mv(r["diff"])} {mv(r["cm"])} {mv(r["leg"])} {m["imb"]:7.2f}' + extra)


HDR = f'{"case":70s} {"state":>15s} {"diff mV":>8s} {"CM mV":>8s} {"leg mV":>8s} {"imbal V":>7s}'
NOTE = ('peaks at the un-muted connector (Sense node + 100 pF + 10K per leg); imbal = largest |V+ - |V-|| on the DRV135 '
        'rails (master VA) while either is above 2.5 V; state at the end of the run: up, or STALL with the VA rails '
        '(the LM1084s held in fold-back, the console never powers up)')

UP = [('both SMPS together', dict()),
      ('SMPS B 30 ms late', dict(tb=0.03)), ('SMPS B 100 ms late', dict(tb=0.1)), ('SMPS B 300 ms late', dict(tb=0.3)),
      ('SMPS A 100 ms late', dict(ta=0.1)), ('SMPS A 300 ms late', dict(ta=0.3)),
      ('together, ADJ caps 47u +20 % / -20 %', dict(ca=47e-6 * 1.2, cb=47e-6 * 0.8)),
      ('together, SMPS rise 20 ms', dict(tr=0.02)), ('together, SMPS rise 10 ms', dict(tr=0.01)),
      ('together, LM1084 limits x0.8', dict(kila=0.8, kilb=0.8)),
      ('together, LM1084 limits x0.69 (the 5 V minimum)', dict(kila=0.69, kilb=0.69)),
      ('SMPS B 300 ms late, LM1084 limits x0.8', dict(tb=0.3, kila=0.8, kilb=0.8))]
DOWN = [('mains-off: SMPS A (+V) stops 16 ms before B', dict(toffa=1.6, toffb=1.616)),
        ('mains-off: SMPS A stops 7 ms before B', dict(toffa=1.6, toffb=1.607)),
        ('mains-off: SMPS B stops 7 ms before A', dict(toffa=1.607, toffb=1.6)),
        ('mains-off: both stop together', dict(toffa=1.6, toffb=1.6)),
        ('SMPS B alone stops (A stays)', dict(toffb=1.6)),
        ('SMPS A alone stops (B stays)', dict(toffa=1.6)),
        ('-V crowbar (SCR Q4 fires at 1.6 s)', dict(tcrowb=1.6)),
        ('+V crowbar (SCR Q2 fires)', dict(tcrowa=1.6))]
VUP = [('as built         ', dict()), ('2a clamp         ', dict(clamp=1)),
       ('2a clamp, flat 6 A', dict(clamp=1, fold=0))]
VDN = [('as built                     ', dict()), ('2a clamp                     ', dict(clamp=1)),
       ('2a + early ADJ pull          ', dict(clamp=1, pdadj=1)),
       ('2a + early pull + balancer   ', dict(clamp=1, pdadj=1, bal=1)),
       ('as built + SCR cross-trigger ', dict(xtrig=1))]


def main(model, vmin):
    print(f'\n=== {model}{f", vmin {vmin:g} V" if model == "beh" else " (TI DRV134.LIB; the post-amp is the behavioural OPA1612)"}:'
          f' option 2a (ADJ tracking clamp) against the PSU as built; no relay ===')
    print(NOTE)
    print('"flat 6 A" = the LM1084 without its fold-back (as sim/psu.cir): what the clamp would leave if the regulators '
          'could start from the parked state')
    print('\n-- power-up, 0-1.4 s')
    print(HDR)
    jobs, names = [], []
    for name, p in UP:
        for vn, v in VUP:
            jobs.append((model, dict(p, vmin=vmin, **v), 1.4, f'om_track_{model}', 0, 1.4)); names.append(vn + ' ' + name)
    for n, m in zip(names, runmany(jobs)):
        print(row(n, m))
    print('\n-- power-down and faults at 1.6 s (both SMPS up together at 0), 1.59-2.2 s')
    print(HDR + '  balancer peak W / J')
    jobs, names = [], []
    for name, p in DOWN:
        for vn, v in VDN:
            if v.get('xtrig') and 'crowbar' not in name: continue
            jobs.append((model, dict(p, vmin=vmin, **v), 2.2, f'om_track_{model}', 1.59, 2.2)); names.append(vn + ' ' + name)
    for n, m in zip(names, runmany(jobs)):
        ex = f'  {m["pb"]:6.1f} / {m["eb"]:5.2f}' if 'balancer' in n and 'err' not in m else ''
        print(row(n, m, up=False, extra=ex))


if __name__ == '__main__':
    model = sys.argv[1] if len(sys.argv) > 1 else 'beh'
    vmin = float(sys.argv[2]) if len(sys.argv) > 2 else 0
    if model == 'ti' and not HAVE_TI:
        print("(TI's DRV134.LIB not found: set TI_MODELS)"); sys.exit(0)
    main(model, vmin)
