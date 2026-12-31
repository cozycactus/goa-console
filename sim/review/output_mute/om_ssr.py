"""Output mute, option 4: a PhotoMOS (MOSFET-output solid-state relay, form A) in place of each G6K's series contact on
the master's five DRV135 outputs (main L / R / mono U7-U9, C/Room L / R U24 / U25), item "ssr" of
docs/proposals/output_mute_proposal.md. The phones (K6) are the "phones2" item: a phones number here uses an
AQV252G-class placeholder.

Option 4 in circuit terms, per leg (K1 hot leg shown; every leg of K1-K5 the same):
  series A   MAIN_L_P (C43.2, U7.7 +Sense; today K1.4 NO) -> PhotoMOS form A -> MAIN_L_XP (CN5.10, D83.3; today K1.3 COM)
  c1         nothing else: the line is held only by the receiver and the BAV199s to +/-VA
  c2         the G6K kept, its NC only: COM on MAIN_L_XP, NC to GNDA, NO unused (a shunt on the line side of A); the
             relays, coils and their lead time stay (behaves as built, but the series element opens in < 1 ms)
  c3         a form B (normally closed) PhotoMOS from MAIN_L_XP to GNDA per leg: shorts the line while muted and while
             the console is off, like the G6K's NC today. Parts: A = AQW212S (2 Form A, one per output), B = TLP4176A
             (1 Form B, one per leg; AQY412S the same maxima); c3w = one AQW612S (1a + 1b) per leg, the alternative
  The LEDs replace the coils on RLY_DRV (Q1). With a shunt (c2, c3) the series A must close only after the shunt has
  opened (break before make, "bbm"): its LEDs light tbbm after Q1 turns on (a delayed switch Q2 in their string);
  every LED goes dark within microseconds of RAIL_OK falling (no coil inductance; 'drive' simulates Q1).

PhotoMOS model, per element: G = s / Ron + goff in parallel with Coff (linear, its 0 V value: the largest, so the
feedthrough is an upper bound) between the Sense node and the line (A) or the line and GNDA (B). s(t) follows the LED:
A starts closing 0.5 tAon after its LED lights and is fully closed at tAon; starts opening 0.5 tAoff after its LED goes
dark and is fully open (s = 0) at tAoff; B the same with tBoff (opening, LED lit) and tBon (closing, LED dark). So a
datasheet maximum time is the instant the element is fully open / closed: the conservative reading.

Circuit and models are om_shunt.py's deck (imported, not edited): post-amp chain or a source through 47R into VIN,
DRV135 ('beh' = om_drv's SBOS094B block-diagram model with om_shunt's pin diodes / class-B rails, vmin 0 pessimistic or
3 optimistic: the amps off below 3 V of total supply; 'tip' = TI's DRV134.LIB patched by tipatch.py so it is not an
active source below 5.6 V of supply), 22R + 10u / 10.2u couplers, the contact / switch map, BAV199 at the link's board
end to +/-VA, link, jack with 100 pF + rl per leg (+ rdif between the legs), optional phantom 48 V / 6K81 per leg;
rails +/-VBUS behind 1R + 470u (+/-VA), 100R load per rail; RAIL_OK = +V > 13.6 V and -V < -14.3 V, the 2.8 s timer;
the as-built relay map: NO opens 8.5 ms and NC closes 9.5 ms after RAIL_OK falls (spec section 8 worst case).
Every DRV135 figure below +/-4.5 V of supply is model-dependent (the part is not specified there).

usage: python3 om_ssr.py [section ...]      (no argument: every section, as om_ssr.out)
  sections: parts drive depth dist crowbar down up unmute phantom phantom_off surge short
  env OM_TIMEOUT (s per ngspice run, default 900), OM_MODELS (default 'beh0,beh3,tip')
"""
import os, sys, subprocess, itertools, time as _time, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tipatch                                              # noqa: E402
os.environ['TI_MODELS'] = tipatch.models_dir()              # 'tip': the patched macro everywhere (= TI's above 5.7 V)
import om_drv                                               # noqa: E402
import om_shunt                                             # noqa: E402

RAW = om_drv.RAW
HAVE_TI = om_drv.HAVE_TI
TIMEOUT = float(os.environ.get('OM_TIMEOUT', '900'))
_ctr = itertools.count()

# ------------------------------------------------------------------------------------------------ datasheet figures
# Every figure: document, revision, page. "fig" values are read by eye from the datasheet's typical curves.
PARTS = {
    'AQW212S': dict(
        doc='Panasonic ASCTB141E 201209-T (GU SOP 2 Form A, AQW21xS), 3 pp.',
        form='2 Form A (two independent channels), SOP8 4.4 x 9.37 x 2.1 mm, 2.54 mm pitch',
        VL='60 V peak AC/DC (p.1)', IL='0.4 A (0.5 A one channel), peak 1.5 A 100 ms (p.1)',
        ron='0.83 typ / 2.5 max ohm, IF 5 mA, IL max, < 1 s (p.2)',
        ton='0.65 typ / 2 max ms, IF 5 mA (p.2); ~0.2 ms at 10 mA (fig. 10, p.3); 1.25 ms typ at 85 C, IF 5 mA (fig. 3)',
        toff='0.08 typ / 0.2 max ms, IF 5 mA (p.2); 0.15 ms typ at -40 C (fig. 4)',
        led='operate 0.9 typ / 3 max mA; turn-off 0.4 min / 0.8 typ mA; VF 1.14 V at 5 mA, 1.25 typ / 1.5 max V at '
            '50 mA (p.2); operate typ 3.2 mA and turn-off typ 3 mA at 85 C (figs. 5, 6, p.3); IF 50 mA abs max; '
            'recommended IF 5 mA (p.2)',
        coff='~85 pF at 0 V, ~30 pF at 10 V, ~17 pF at 50 V (fig. 12, p.3, 1 MHz)',
        leak='1 uA max at VL max (p.2)', iso='1500 V AC (p.1); I/O capacitance 0.8 typ / 1.5 max pF (p.2)'),
    'AQW612S': dict(
        doc='Panasonic ASCTB137E 201404-T (GU SOP 1 Form A & 1 Form B, AQW61xS), 3 pp.',
        form='1 Form A + 1 Form B, SOP8 4.4 x 9.37 x 2.1 mm; LED 1-2 drives N.C. 7-8, LED 3-4 drives N.O. 5-6',
        VL='60 V (p.1)', IL='0.45 A (0.55 A one channel), peak 1.5 A 100 ms (p.1)',
        ron='1 typ / 2.5 max ohm, both forms (IF 5 mA N.O., 0 mA N.C.) (p.2); flat -40..85 C (fig. 2)',
        ton='operate time (LED lit): N.O. closes 0.65 typ, N.C. opens 0.9 typ, both 3.0 max ms (p.2); ~0.3 / ~0.4 ms '
            'at 10 mA (fig. 10, p.3)',
        toff='reverse time (LED dark): N.O. opens 0.08 typ, N.C. closes 0.2 typ, both 1.0 max ms (p.2); N.O. ~0.13 ms '
             'typ at -40 C (fig. 4, p.3)',
        led='operate 0.9 typ / 3 max mA; reverse 0.4 min / 0.8 typ mA; VF as AQW212S (p.2); operate typ ~3.3 (N.O.) / '
            '~2.2 (N.C.) mA and reverse typ ~3.1 / ~2.0 mA at 85 C (figs. 5, 6, p.3)',
        coff='N.O. (off, LED dark) ~90 pF at 0 V, ~20 pF above 20 V; N.C. (off, LED lit) ~420 pF at 0 V, ~60 pF at '
             '10 V, ~35 pF at 60 V (fig. 12, p.3, read by eye: the curves are close together near 0 V)',
        leak='1 uA max (p.2)', iso='1500 V AC (p.1)'),
    'TLP4176A': dict(
        doc='Toshiba TLP4176A datasheet Rev.3.0.A, 2026-04-07, 8 pp.; product page (Toshiba US) gives no lifecycle flag',
        form='1-Form-B (normally closed), 2.54SOP4 3.9 x 7.0 x 2.1 mm',
        VL='60 V (p.2)', IL='0.5 A (p.2)', ron='1 typ / 2.5 max ohm at ION 0.5 A (p.3); ~0.9 at -40, ~1.35 ohm at 105 C '
        '(fig. 12.5, p.4)', ton='tON (LED dark -> closed) 0.3 typ / 1 max ms (p.3)',
        toff='tOFF (LED lit -> open) 0.7 typ / 3 max ms, RL 200R, 20 V, IF 5 mA (p.3)',
        led='IFC (LED current to open) 1 typ / 3 max mA; IFT (return to closed) 0.1 min mA (p.3); IFC typ 2 mA at '
            '100 C (fig. 12.6); IF 5-25 mA recommended (p.2)',
        coff='100 pF typ at 0 V, 1 MHz (p.3)', leak='1 uA max at 60 V (p.3)', iso='1500 Vrms (p.2)'),
    'AQY412S (alternative B)': dict(
        doc='Panasonic GU SOP 1 Form B (AQY41xS), ASCTB140E; figures from the rating table as quoted by search results '
            '(copies not opened): treat as unverified; DigiKey 255-2697-ND page 2026-11-13',
        form='1 Form B, SOP4 (4-SMD gull wing)', VL='60 V', IL='0.5 A (DigiKey)', ron='2.5 ohm max (DigiKey)',
        ton='operate (LED lit -> open) 0.9 typ / 3 max ms', toff='reverse (LED dark -> closed) 0.21 typ / 1 max ms',
        led='not read', coff='not read (the AQW612S N.C. curve, ~420 pF at 0 V, is the same 60 V form-B class)',
        leak='-', iso='-'),
    'AQV252G (phones placeholder)': dict(
        doc='round 1 (facts / phones items): Panasonic ds_x615_en_aqv25_g 011212D', form='1 Form A, DIP6 / SMD6',
        VL='60 V', IL='2.5 A (A connection)', ron='0.08 typ / 0.12 max ohm', ton='1.1 typ / 5.0 max ms',
        toff='0.25 typ / 0.5 max ms', led='operate 0.5 / 3 mA, turn-off >= 0.2 mA', coff='~210 pF at 0 V (graph)',
        leak='1 uA', iso='1500 V AC'),
}

# Distributor status read 2026-11-13 (DigiKey product pages; prices USD per piece, tube / cut tape)
STOCK = [
    ('AQW212S', '255-4191-5-ND', 'Active', '660 in stock', '5.83 (1) / 5.196 (10) / 4.628 (100)', '34 weeks'),
    ('AQW612S', '255-2678-ND', 'Active', '819 in stock', '9.49 (1) / 8.454 (10) / 7.529 (100)', '34 weeks'),
    ('TLP4176A(TP,F', '264-TLP4176A(TP,FCT-ND', 'Active', '0, backorder (TLP4176A(F: 2,500 due 2027-02-01)',
     '1.93 (1) / 1.719 (10) / 1.532 (100)', '14 weeks'),
    ('AQY412S', '255-2697-ND', 'Active', '6,809 in stock', '5.50 (1) / 4.899 (10) / 4.364 (100)', '28 weeks'),
    ('CPC2014N (2 Form A, SOIC-8, 2 ohm max)', 'CPC2014N-ND', 'Obsolete (tube); CPC2014NTR offered as substitute',
     '4,246 (TR)', '5.77 (1) / 5.137 (10)', '-'),
    ('CPC2907B (2 Form A, 0.15 ohm)', 'CPC2907B-ND', 'Obsolete', '93', '20.13 (1)', '-'),
    ('CPC2317N (1a + 1b, SOIC-8)', '-', 'Not Available', '-', '-', '-'),
    ('G6K-2F-Y DC12 (as built)', 'Z129-ND', 'Active (spec section 8)', '-', '~5.05 (master_parts_review.md)', '26 weeks'),
]

# Model parameters per element and case (seconds, ohms, farads). 'max' = the datasheet maximum time (25 C). 'cold' =
# an ESTIMATE for 0 C from the typical curves' ratio 0 C / 25 C: AQW21xS fig. 4 (toff x1.25) and AQW61xS fig. 4 (N.C.
# reverse time x1.5; N.O. x1.25); the TLP4176A gives no time-temperature curve, so the AQW61xS N.C. ratio is used.
SW = {
    # c1: the series A only, AQW212S (one per output, two channels = the two legs)
    'c1 typ': dict(ronA=0.83, coffA=85e-12, tAon=0.65e-3, tAoff=0.08e-3),
    'c1 max': dict(ronA=2.5, coffA=85e-12, tAon=2.0e-3, tAoff=0.2e-3),
    'c1 cold': dict(ronA=2.5, coffA=85e-12, tAon=2.0e-3, tAoff=0.25e-3),
    # c3 (recommended form): A = AQW212S (one per output), B = TLP4176A (one per leg; AQY412S has the same maxima);
    # bbm = the delayed A drive (Q2, 'drive')
    'c3 typ': dict(ronA=0.83, coffA=85e-12, tAon=0.65e-3, tAoff=0.08e-3, ronB=1.0, coffB=100e-12, tBoff=0.7e-3,
                   tBon=0.3e-3),
    'c3 max': dict(ronA=2.5, coffA=85e-12, tAon=2.0e-3, tAoff=0.2e-3, ronB=2.5, coffB=100e-12, tBoff=3.0e-3,
                   tBon=1.0e-3),
    'c3 cold': dict(ronA=2.5, coffA=85e-12, tAon=2.0e-3, tAoff=0.25e-3, ronB=2.5, coffB=100e-12, tBoff=3.0e-3,
                    tBon=1.5e-3),
    # c3w (alternative): one AQW612S per leg, A = its N.O., B = its N.C.
    'c3w typ': dict(ronA=1.0, coffA=100e-12, tAon=0.65e-3, tAoff=0.08e-3, ronB=1.0, coffB=420e-12, tBoff=0.9e-3,
                    tBon=0.2e-3),
    'c3w max': dict(ronA=2.5, coffA=100e-12, tAon=3.0e-3, tAoff=1.0e-3, ronB=2.5, coffB=420e-12, tBoff=3.0e-3,
                    tBon=1.0e-3),
    'c3w cold': dict(ronA=2.5, coffA=100e-12, tAon=3.0e-3, tAoff=1.25e-3, ronB=2.5, coffB=420e-12, tBoff=3.0e-3,
                     tBon=1.5e-3),
}
P0 = dict(ronA=2.5, coffA=85e-12, tAon=0.65e-3, tAoff=0.08e-3, ronB=2.5, coffB=420e-12, tBoff=0.9e-3, tBon=0.2e-3,
          tbbm=0.0, goff=1e-9, rdif=1e12, rlr=100, tsg=1, vsg=0, tsr=1e-9)
TBBM = 10e-3       # the break-before-make delay of the recommended c3 drive (Q2's gate RC: 8.6-17 ms, see 'drive')

STATE = """* ---- om_ssr.py: PhotoMOS LED drive and element states
* enb = the form-B (shunt) LEDs, lit with Q1 (en); ena = the form-A (series) LEDs: lit with Q1 and, with the
* break-before-make network, only tbbm after Q1 turned on; all go dark within microseconds of Q1 turning off
BENB enb 0 V=V(en)
RAD1 en ad1 50
TAD ad1 0 ad2 0 Z0=50 TD={max(tbbm,1e-7)}
RAD2 ad2 0 50
BENA ena 0 V=min(V(en), ({tbbm} > 0 ? 2*V(ad2) : V(en)))
* sa: A 0 open .. 1 closed (closing from 0.5 tAon, closed at tAon; opening from 0.5 tAoff, open at tAoff)
RAQ1 ena aq1 50
TAQ1 aq1 0 aq2 0 Z0=50 TD={tAon/2}
RAQ2 aq2 0 50
RAQ3 ena aq3 50
TAQ2 aq3 0 aq4 0 Z0=50 TD={tAoff/2}
RAQ4 aq4 0 50
BAT atg 0 V=-0.05+1.1*min(0.5*(1+tanh((2*V(aq2)-0.5)/0.02)), 0.5*(1+tanh((2*V(aq4)-0.5)/0.02)))
BAS 0 sa I=(V(atg) > V(sa) ? 2.2/{tAon} : 2.2/{tAoff})*tanh((V(atg)-V(sa))/0.002)
CAS sa 0 1
RAS sa 0 1e12
* bo: B 0 closed (shunting) .. 1 open (opening from 0.5 tBoff after its LED lights, open at tBoff; closing from
* 0.5 tBon after it goes dark, closed at tBon)
RBQ1 enb bq1 50
TBQ1 bq1 0 bq2 0 Z0=50 TD={tBoff/2}
RBQ2 bq2 0 50
RBQ3 enb bq3 50
TBQ2 bq3 0 bq4 0 Z0=50 TD={tBon/2}
RBQ4 bq4 0 50
BBT btg 0 V=-0.05+1.1*min(0.5*(1+tanh((2*V(bq2)-0.5)/0.02)), 0.5*(1+tanh((2*V(bq4)-0.5)/0.02)))
BBS 0 bo I=(V(btg) > V(bo) ? 2.2/{tBoff} : 2.2/{tBon})*tanh((V(btg)-V(bo))/0.002)
CBS bo 0 1
RBS bo 0 1e12"""

SER_A = """* ---- series A per leg: Sense node -> line (xp / xn), G = sa / ronA + goff, Coff at its 0 V value
VNOP op nopm 0
BSAP nopm xp I=V(nopm,xp)*(min(max(V(sa),0),1)/{ronA}+{goff})
CSAP nopm xp {coffA}
VNON on nonm 0
BSAN nonm xn I=V(nonm,xn)*(min(max(V(sa),0),1)/{ronA}+{goff})
CSAN nonm xn {coffA}"""
SHUNT_B = """* ---- shunt B per leg: line -> GNDA, G = (1 - bo) / ronB + goff, Coff (off state) at its 0 V value
VNCP xp ncpm 0
BSBP ncpm gr I=V(ncpm,gr)*((1-min(max(V(bo),0),1))/{ronB}+{goff})
CSBP ncpm gr {coffB}
VNCN xn ncnm 0
BSBN ncnm gr I=V(ncnm,gr)*((1-min(max(V(bo),0),1))/{ronB}+{goff})
CSBN ncnm gr {coffB}"""
NO_B = 'VNCP xp ncpm 0\nRNCP ncpm gr 1e12\nVNCN xn ncnm 0\nRNCN ncnm gr 1e12'
# c2: the G6K's NC as the line-side shunt (om_shunt's contact model, NC closes trel after release, opens on energising)
G6K_NC = '\n'.join([om_shunt._ct('NCP', 'xp', 'gr', 'ncc', 'rcp'), om_shunt._ct('NCN', 'xn', 'gr', 'ncc', 'rcn')])

om_shunt.MAPS['c1'] = SER_A + '\n' + NO_B
om_shunt.MAPS['c2'] = SER_A + '\n' + G6K_NC
om_shunt.MAPS['c3'] = SER_A + '\n' + SHUNT_B
MAPNAME = {'none': 'no relay', 'series': 'as built (G6K series)', 'shunt': 'option 1 (G6K shunt)',
           'c1': 'opt 4 c1 (A only)', 'c2': 'opt 4 c2 (A + G6K NC)', 'c3': 'opt 4 c3 (A + B)'}
COLS = om_shunt.COLS + ('sa', 'bo', 'ena')
# what ngspice writes (the disk was full once: each run writes only what its section reads)
VEC = dict(vbp='v(vbp)', vbn='v(vbn)', vap='v(vap)', van='v(van)', vin='v(dvin)', vop='v(vop)', von='v(von)',
           op='v(op)', on='v(on)', xp='v(xp)', xn='v(xn)', jp='v(jp)', jn='v(jn)', ipo='i(VPOP)', ino='i(VPON)',
           incp='i(VNCP)', incn='i(VNCN)', inop='i(VNOP)', inon='i(VNON)', ibp1='i(VBP1)', ibp2='i(VBP2)',
           isp='i(VPSP)', pdie='v(pdie)', en='v(en)', ncc='v(ncc)', ivp='i(VPVP)', ipa='i(VPA)', sa='v(sa)',
           bo='v(bo)', ena='v(ena)')
BASE = ('op', 'on', 'jp', 'jn', 'ipo', 'ino', 'en', 'sa', 'bo')


def model_args(mlabel):
    """'beh0' / 'beh3' (behavioural, vmin 0 / 3) or 'tip' -> (om_shunt model name, extra params)."""
    if mlabel.startswith('beh'):
        return 'beh', dict(vmin=float(mlabel[3:] or 0))
    return 'ti', {}


RETRIES = (('', {}), ('gmin=1e-10', {}), ('method=trap', {}), ('', {'tcon': 1e-4}))
RETRIED = []


def deck_text(mlabel, cmap, p, tones, tstop, tstep, out, tstart=0.0, tmax=None, surge=False, vecs=BASE,
              railfloat=False, **kw):
    """om_shunt.deck() with: the PhotoMOS state machine (inert for the relay maps), a differential load rdif, the
    unpowered-rail load rlr (om_shunt: 100R per rail), an optional ESD-like pulse into the hot jack (a step of vsg
    volts through 150 pF + 330R at tsg: the charged-150 pF discharge of IEC 61000-4-2's network, without its 50 ns
    tail), an optional maximum time step tmax, and three more vectors (sa, bo, ena)."""
    model, extra = model_args(mlabel)
    q = dict(P0); q.update(extra); q.update(p)
    txt = om_shunt.deck(model, q, list(tones), tstop, tstep, out, tstart, cmap=cmap, **kw)
    txt = txt.replace('RRN jn 0 {rl}', 'RRN jn 0 {rl}\nRDIF jp jn {rdif}', 1)
    txt = txt.replace('RLAP vap 0 100', 'RLAP vap 0 {rlr}', 1).replace('RLAN van 0 100', 'RLAN van 0 {rlr}', 1)
    if railfloat:     # the PSU off and disconnected: +/-VA held only by rlr (the unpowered console's load) and 470u
        txt = txt.replace('RAP vbp2 vap 1', 'RAP vbp2 vap 1e6', 1).replace('RAN vbn van 1', 'RAN vbn van 1e6', 1)
    txt = txt.replace('* ---- BAV199 at the link', STATE + '\n* ---- BAV199 at the link', 1)
    if surge:
        lsg = q.get('lsg', 0)
        txt = txt.replace('RDIF jp jn {rdif}', 'RDIF jp jn {rdif}\nVSG sgs 0 PWL(0 0 {tsg} 0 {tsg+tsr} {vsg})\n'
                          'CSG sgs sgc 150p\n' + (f'RSG sgc sgl 330\nLSG sgl jp {lsg}' if lsg else 'RSG sgc jp 330'), 1)
    if kw.get('analysis', 'tran') == 'tran':
        i0 = txt.index('wrdata {out} '.replace('{out}', out)); i1 = txt.index('\n', i0)
        txt = txt[:i0] + f'wrdata {out} ' + ' '.join(VEC[k] for k in vecs) + txt[i1:]
        if tmax:
            txt = txt.replace(f'tran {tstep} {tstop} {tstart} {tstep}', f'tran {tstep} {tstop} {tstart} {tmax}', 1)
    return txt


def _rm(*paths):
    for x in paths:
        if os.path.exists(x): os.unlink(x)


FAILED = []


def run(mlabel, cmap, p, tones=(), tstop=0.1, tstep=10e-6, tag='x', tstart=0.0, vecs=BASE, **kw):
    """One ngspice run (one process at a time), retried with other solver options if it stalls. The output file is
    deleted as soon as it is read, failed or not (disk space); the deck is kept only when every retry failed. A stall
    is cut at min(OM_TIMEOUT, 120 s + 60 s per simulated second); when every retry fails the run returns None, the
    section prints 'run failed' for that row and goes on (listed at the end)."""
    n = next(_ctr)
    tmo = min(TIMEOUT, 120 + 60 * tstop)
    base = os.path.join(RAW, f'om_ssr_{tag}_{os.getpid()}_{n}')
    out, cir = base + '.txt', base + '.cir'
    msg = ''
    for opt, extra in RETRIES:
        _rm(out)
        txt = deck_text(mlabel, cmap, dict(p, **extra), tones, tstop, tstep, out, tstart, opts=opt, vecs=vecs, **kw)
        open(cir, 'w').write(txt)
        try:
            r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=tmo)
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            _rm(out); msg = f'{tag}: timeout {tmo:.0f} s'; continue
        if not os.path.exists(out):
            msg = f'{tag}: no output\n' + log[-1500:]; continue
        if os.path.getsize(out) > 50e6:
            print(f'WARNING {tag}: output {os.path.getsize(out) / 1e6:.0f} MB (> 50 MB)', file=sys.stderr, flush=True)
        try:
            if kw.get('analysis', 'tran') != 'tran':
                res = om_shunt._parse_op(open(out).read()); _rm(cir); return res
            d = np.loadtxt(out)
        finally:
            _rm(out)
        if d.ndim == 2 and d[-1, 0] >= tstop * 0.999:
            if opt or extra: RETRIED.append(f'{os.path.basename(cir)} ({tag}, {mlabel}): {opt} {extra}')
            _rm(cir)
            return {k: d[:, i] for i, k in enumerate(('t',) + tuple(vecs))}
        msg = f'{tag}: stopped at {d[-1, 0] if d.ndim == 2 else "?"} s\n' + log[-800:]
    FAILED.append(f'{os.path.basename(cir)} ({tag}, {mlabel}, {cmap}): {msg.splitlines()[0]}')
    print(f'WARNING run failed: {FAILED[-1]}', file=sys.stderr, flush=True)
    if kw.get('analysis', 'tran') != 'tran':
        return {}
    return None


win, pk, avg, rms, db, vpk, vrms = om_shunt.win, om_shunt.pk, om_shunt.avg, om_shunt.rms, om_shunt.db, om_shunt.vpk, om_shunt.vrms


def mv(x):
    return f'{x * 1e3:9.3f}' if abs(x) < 0.9995 else f'{x * 1e3:9.0f}'


def hdr(s):
    print('\n' + s, flush=True)


MODELS = [m for m in os.environ.get('OM_MODELS', 'beh0,beh3,tip').split(',') if m != 'tip' or HAVE_TI]
MLAB = {'beh0': 'beh vmin 0', 'beh3': 'beh vmin 3', 'tip': 'tip'}


def first_after(t, mask, t0):
    idx = np.where((t >= t0) & mask)[0]
    return float(t[idx[0]] - t0) if len(idx) else float('nan')


def ms(x):
    return '      -' if x != x else f'{x * 1e3:7.2f}'


# the switch maps compared in the fault sections: (label, map, element parameters)
CMP = [('no relay', 'none', {}), ('as built: G6K series', 'series', {}), ('option 1: G6K shunt', 'shunt', {}),
       ('c1 AQW212S max', 'c1', SW['c1 max']), ('c3 AQW212S+TLP4176A max', 'c3', dict(SW['c3 max'], tbbm=TBBM))]


def down_table(name, d, t0, label, cmap):
    t = d['t']
    pre = win(d, t0 - 0.004, t0 - 0.0005)
    sd0, sc0 = np.mean(pre['op'] - pre['on']), np.mean((pre['op'] + pre['on']) / 2)
    tok = first_after(t, d['en'] < 0.5, t0)
    topen = first_after(t, d['sa'] <= 0, t0) if cmap in ('c1', 'c2', 'c3') else (tok + 8.5e-3 if cmap == 'series' else float('nan'))
    tbcl = first_after(t, d['bo'] <= 0, t0) if cmap == 'c3' else float('nan')
    dev = np.maximum(np.abs(d['op'] - d['on'] - sd0), np.abs((d['op'] + d['on']) / 2 - sc0))
    ts10, ts100 = first_after(t, dev > 0.01, t0), first_after(t, dev > 0.1, t0)
    w = win(d, t0 - 0.0005, t[-1])
    jp0, jn0 = np.mean(pre['jp']), np.mean(pre['jn'])          # the playing state's own offset is not the event's
    w['jp'], w['jn'] = w['jp'] - jp0, w['jn'] - jn0
    jd, jc = w['jp'] - w['jn'], (w['jp'] + w['jn']) / 2
    tj = first_after(w['t'], (np.abs(w['jp']) > 0.01) | (np.abs(w['jn']) > 0.01), t0)
    e = win(d, t[-1] - 0.01, t[-1])
    print(f'{name:44s} {label:22s} {ms(tok)} {ms(topen)} {ms(tbcl)} {ms(ts10)} {ms(ts100)} {mv(pk(w["op"] - w["on"]))} '
          f'{mv(pk(jd))} {mv(pk(jc))} {mv(max(pk(w["jp"]), pk(w["jn"])))} {ms(tj)} {mv(max(abs(np.mean(e["jp"])), abs(np.mean(e["jn"]))))}',
          flush=True)


def down_hdr():
    print(f'{"event (at t0)":44s} {"map":22s} {"RAIL_OK":>7s} {"A open":>7s} {"B shut":>7s} {"Sense>10mV":>7s} '
          f'{"Sense>0.1V":>7s} {"Sense diff":>9s} {"jack diff":>9s} {"jack CM":>9s} {"jack leg":>9s} {"jack>10mV":>7s} '
          f'{"jack end":>9s}')
    print(f'{"":44s} {"":22s} {"ms":>7s} {"ms":>7s} {"ms":>7s} {"ms":>7s} {"ms":>7s} {"pk mV":>9s} {"chg mV":>9s} '
          f'{"chg mV":>9s} {"chg mV":>9s} {"ms":>7s} {"mV":>9s}')


DOWN = [('mains-off, +V first by 7 ms, load rates', dict(tpp=0.3, tpn=0.307, fallp=17 / 288, falln=17 / 243)),
        ('mains-off, +V first by 30 ms, load rates', dict(tpp=0.3, tpn=0.33, fallp=17 / 288, falln=17 / 243)),
        ('mains-off, -V first by 7 ms, load rates', dict(tpn=0.3, tpp=0.307, fallp=17 / 288, falln=17 / 243)),
        ('mains-off, -V first by 30 ms, load rates', dict(tpn=0.3, tpp=0.33, fallp=17 / 288, falln=17 / 243)),
        ('mains-off, together, +V 0.288 / -V 0.243 V/ms', dict(tpp=0.3, tpn=0.3, fallp=17 / 288, falln=17 / 243)),
        ('-V lost in 68 ms, +V stays', dict(tpn=0.3)),
        ('+V lost in 68 ms, -V stays', dict(tpp=0.3)),
        ('20 ms dip to +/-12 V', dict(dip=1, tdip=0.3))]


def down():
    hdr('=== Power-down and supply faults at t0 = 0.300 s, playing before (relays energised / LEDs lit), no programme ===\n'
        'Times after t0: RAIL_OK falls (= the LEDs go dark: no coil, Q1 off in microseconds), the series element fully open\n'
        '(as built: the NO 8.5 ms after RAIL_OK, spec section 8), the B shunt fully closed (c3), the driver\'s Sense node first\n'
        'moving (diff or CM, > 10 mV / > 0.1 V); peaks over t0 .. t0 + 150 ms: the Sense node (diff), the jack\'s change from\n'
        'its value before t0 (10K + 100 pF per leg); "jack end" = the standing |leg| over the last 10 ms. c1 / c3 at the\n'
        'datasheet maximum Ron and times (AQW212S, AQW212S + TLP4176A; 25 C); c3 with the 10 ms break-before-make\n'
        '(irrelevant at a mute). beh vmin 3 differs from vmin 0 only below 3 V of supply, after every switch has opened:\n'
        'not run here (see "crowbar", "up").')
    for m in [x for x in MODELS if x != 'beh3']:
        print(f'\n[{MLAB[m]}]'); down_hdr()
        for name, ev in DOWN:
            for lab, cmap, sw in CMP[1:]:          # 'no relay' = the Sense columns (the driver behind the switch)
                p = dict(tdp=-1, tdn=-1); p.update(ev); p.update(sw)
                d = run(m, cmap, p, tstop=0.45, tstep=10e-6, tag=f'down_{m}', uic=False, tstart=0.29, src='post')
                if d is None: print(f'{name:44s} {lab:22s} run failed'); continue
                down_table(name, d, 0.3, lab, cmap)


CROW = [('-V crowbar, 1 ms fall, +V stays', dict(tpn=0.3, falln=1e-3)),
        ('+V crowbar, 1 ms fall, -V stays', dict(tpp=0.3, fallp=1e-3)),
        ('-V crowbar, 0.1 ms fall, +V stays', dict(tpn=0.3, falln=1e-4)),
        ('+V crowbar, 0.1 ms fall, -V stays', dict(tpp=0.3, fallp=1e-4))]
CROWMAPS = [('no relay', 'none', {}), ('as built: G6K series', 'series', {}), ('option 1: G6K shunt', 'shunt', {}),
            ('c1 AQW212S typ', 'c1', SW['c1 typ']), ('c1 AQW212S max', 'c1', SW['c1 max']),
            ('c1 max, 0 C est', 'c1', SW['c1 cold']),
            ('c3 AQW212S+TLP4176A typ', 'c3', dict(SW['c3 typ'], tbbm=TBBM)),
            ('c3 max', 'c3', dict(SW['c3 max'], tbbm=TBBM)),
            ('c3 max, 0 C est', 'c3', dict(SW['c3 cold'], tbbm=TBBM)),
            ('c3w AQW612S typ', 'c3', dict(SW['c3w typ'], tbbm=TBBM)),
            ('c3w max', 'c3', dict(SW['c3w max'], tbbm=TBBM)),
            ('c3w max, 0 C est', 'c3', dict(SW['c3w cold'], tbbm=TBBM))]


def crowbar():
    hdr('=== One-rail crowbar at t0 = 0.300 s (the rail at the bus falls linearly to 0 V in 1 ms or 0.1 ms; +/-VA follows\n'
        'through 1R + 470u): does the series element open before the driver\'s output moves? Columns as "down"; the run\n'
        'ends 60 ms after t0. "0 C est": the maximum times scaled by the typical curves\' 0 C / 25 C ratio (an ESTIMATE).')
    for m in MODELS:
        print(f'\n[{MLAB[m]}]'); down_hdr()
        for name, ev in CROW:
            for lab, cmap, sw in CROWMAPS:
                p = dict(tdp=-1, tdn=-1); p.update(ev); p.update(sw)
                d = run(m, cmap, p, tstop=0.36, tstep=5e-6, tag=f'crow_{m}', uic=False, tstart=0.29, src='post')
                if d is None: print(f'{name:44s} {lab:22s} run failed'); continue
                down_table(name, d, 0.3, lab, cmap)


UP = om_drv.UP


def up():
    hdr('=== Power-up with a late rail, no programme (rails ramp in 180 ms; the late rail starts later) ===\n'
        'Peak at the jack while muted (t = 0 .. un-mute - 2 ms) and the step at un-mute (the jack against its mean over the\n'
        '2 ms before, peak over 0.3 s). Un-mute: RAIL_OK + 2.8 s; c1 / c3: the A closes 0.5-1 tAon later (c3 + tbbm);\n'
        'as built: the NO 8.5 ms later. c1 / c3 at the maximum Ron / times; "Sense" = the driver side (behind the switch).')
    print(f'{"model":10s} {"case":22s} {"map":22s} {"Sense diff":>10s} {"Sense CM":>9s} {"jack diff":>9s} {"jack CM":>9s} '
          f'{"jack leg":>9s} {"I pin mA":>8s} | {"un-mute s":>9s} {"step diff":>9s} {"step CM":>9s}')
    for m in MODELS:
        for name, p0 in UP:
            if name == '-V 30 ms late': continue   # between 10 and 100 ms late (om_drv.out has it)
            for lab, cmap, sw in CMP[1:]:          # 'no relay' = the Sense columns of c1 (the driver behind the switch)
                if m == 'beh3' and cmap in ('series', 'shunt'): continue   # the NC holds the line: as beh vmin 0
                p = dict(p0); p.update(sw)
                tl = max(p0.get('tdp', 0), p0.get('tdn', 0))
                d = run(m, cmap, p, tstop=tl + 3.35, tstep=50e-6, tag=f'up_{m}', uic=True, src='post')
                if d is None: print(f'{MLAB[m]:10s} {name:22s} {lab:22s} run failed'); continue
                t = d['t']
                ie = np.where(np.diff((d['en'] > 0.5).astype(int)) > 0)[0]
                tu = float(t[ie[0]]) if len(ie) else float('nan')
                w = win(d, 0, tu - 0.002)
                a, b = win(d, tu - 0.003, tu - 0.001), win(d, tu, tu + 0.3)
                d0, c0 = np.mean(a['jp'] - a['jn']), np.mean((a['jp'] + a['jn']) / 2)
                print(f'{MLAB[m]:10s} {name:22s} {lab:22s} {mv(pk(w["op"] - w["on"]))} {mv(pk((w["op"] + w["on"]) / 2))} '
                      f'{mv(pk(w["jp"] - w["jn"]))} {mv(pk((w["jp"] + w["jn"]) / 2))} {mv(max(pk(w["jp"]), pk(w["jn"])))} '
                      f'{max(pk(w["ipo"]), pk(w["ino"])) * 1e3:8.2f} | {tu:9.3f} {mv(pk(b["jp"] - b["jn"] - d0))} '
                      f'{mv(pk((b["jp"] + b["jn"]) / 2 - c0))}', flush=True)


def prog_set():
    pink0, pink10 = om_shunt.multitone('pink', 0)[0], om_shunt.multitone('pink', 10)[0]
    return [('none', [], 2e-5), ('1 kHz 0 dBu', [(vpk(0), 1000, 0)], 5e-6),
            ('1 kHz +10 dBu', [(vpk(10), 1000, 0)], 5e-6), ('1 kHz +20 dBu', [(vpk(20), 1000, 0)], 5e-6),
            ('50 Hz +10 dBu, 90 deg', [(vpk(10), 50, 90)], 2e-5), ('50 Hz +20 dBu, 90 deg', [(vpk(20), 50, 90)], 2e-5),
            ('pink 0 dBu', pink0, 3e-6), ('pink +10 dBu', pink10, 3e-6)]


UNMUTE_MAPS = [('as built: G6K series', 'series', {}), ('option 1: G6K shunt', 'shunt', {}),
               ('c1 AQW212S typ', 'c1', SW['c1 typ']),
               ('c3 typ, bbm 10 ms', 'c3', dict(SW['c3 typ'], tbbm=TBBM)),
               ('c3 typ, no bbm', 'c3', dict(SW['c3 typ'], tbbm=0)),
               ('c3 worst, no bbm', 'c3', dict(SW['c3 max'], tAon=0.3e-3, tbbm=0))]


def unmute():
    hdr('=== Un-mute with programme present: a 20 ms dip to +/-12 V at 0.300 s releases everything, the re-arm follows\n'
        'after the timer (0.25 s here, as om_shunt.py: the muted driver settles in ~5 ms; one 2.8 s check at the end) ===\n'
        'Reference = the same run with no relay; "step" = run - reference after the line is connected again (series: the NO\n'
        'closes; shunt: the NC opens; c1 / c3: A closed half-way), peak over 300 ms; "LF" = the same through a 5 ms moving\n'
        'average (the thump, not the hard gate of the programme itself); "overlap" = how long A conducted while B still\n'
        'shorted the line (c3). "worst, no bbm": A closes at 0.15-0.3 ms (no minimum is published), B opens at its\n'
        '3 ms maximum. Programme at VIN from an ideal source through 47R (om_shunt\'s "direct").')
    sigs = prog_set()
    for m in [x for x in MODELS if x != 'beh3']:
        print(f'\n[{MLAB[m]}]')
        print(f'{"programme":22s} {"map":24s} {"t on s":>7s} {"overlap ms":>10s} {"step diff":>9s} {"step CM":>9s} '
              f'{"LF diff":>9s} {"LF CM":>9s}   (mV)')
        for sn, tones, st in sigs:
            if m == 'tip' and sn not in ('none', '1 kHz +10 dBu', '50 Hz +20 dBu, 90 deg', 'pink 0 dBu'):
                continue                       # tip: a subset (the driver runs at full rails here; beh has the grid)
            if sn == '1 kHz 0 dBu': continue   # between none and +10 dBu (om_shunt.out has the shunt's 0 dBu row)
            def go(cmap, sw, td=0.25):
                p = dict(tdp=-1, tdn=-1, dip=1, tdip=0.15, tdel=td); p.update(sw)
                return run(m, cmap, p, tones, tstop=0.17 + td + 0.33, tstep=st, tag=f'unm_{m}', src='direct',
                           uic=False, tstart=0.17 + td - 0.05)
            ref = go('none', {})
            if ref is None: print(f'{sn:22s} reference run failed'); continue
            for lab, cmap, sw in UNMUTE_MAPS:
                d = go(cmap, sw)
                if d is None: print(f'{sn:22s} {lab:24s} run failed'); continue
                unmute_row(sn, lab, cmap, d, ref)
    # one 2.8 s check (beh): the 50 Hz +10 dBu 90 deg case for c3 no bbm and c1
    print('\n2.8 s timer check (beh vmin 0, 50 Hz +10 dBu 90 deg): the same rows with the real timer')
    tones = [(vpk(10), 50, 90)]
    for lab, cmap, sw in [('no relay', 'none', {})] + [x for x in UNMUTE_MAPS if x[1] in ('c1', 'c3')][:3]:
        p = dict(tdp=-1, tdn=-1, dip=1, tdip=0.15, tdel=2.8); p.update(sw)
        d = run('beh0', cmap, p, tones, tstop=0.17 + 2.8 + 0.33, tstep=2e-5, tag='unm28', src='direct', uic=False,
                tstart=0.17 + 2.8 - 0.05)
        if d is None: print(f'{lab}: run failed'); continue
        if cmap == 'none': ref = d; continue
        unmute_row('50 Hz +10 dBu 90 (2.8 s)', lab, cmap, d, ref)


def unmute_row(sn, lab, cmap, d, ref):
    t = d['t']
    ie = np.where(d['en'] > 0.5)[0]
    if not len(ie):
        print(f'{sn:22s} {lab:22s} (no un-mute)'); return
    if cmap == 'series': ton = t[ie[0]] + om_shunt.DEF['tno']
    elif cmap == 'shunt': ton = t[ie[0]]
    else:
        ia = np.where(d['sa'] > 0.5)[0]; ton = t[ia[0]] if len(ia) else float('nan')
    ov = 0.0
    if cmap == 'c3':
        both = (d['sa'] > 0.002) & (d['bo'] < 0.998)
        ov = float(np.sum(np.diff(t)[both[:-1]]))
    mk = (t > ton + 1e-4) & (t < ton + 0.3)
    dd = {k: d[k][mk] - np.interp(t[mk], ref['t'], ref[k]) for k in ('jp', 'jn')}
    dif, cm = dd['jp'] - dd['jn'], (dd['jp'] + dd['jn']) / 2
    tt = t[mk]
    k = max(1, int(round(5e-3 / np.median(np.diff(tt)))))
    ma = lambda x: np.convolve(np.interp(np.linspace(tt[0], tt[-1], len(tt)), tt, x), np.ones(k) / k, 'valid')
    print(f'{sn:22s} {lab:24s} {ton:7.4f} {ov * 1e3:10.3f} {mv(pk(dif))} {mv(pk(cm))} {mv(pk(ma(dif)))} {mv(pk(ma(cm)))}',
          flush=True)


# ------------------------------------------------------------------------------------------------ mute depth (AC)
AC_DECK = """* om_ssr.py: feedthrough of the open series element into the line, per leg in antiphase (the muted driver holds
* its Sense node at the programme; c1: nothing else; c3: B (on) to GNDA; as built: the open NO (~1 pF, est.) + NC)
VSP sp 0 AC 1
VSN sn 0 AC 1 180
{elems}
CLP xp 0 {ccab}
RLP xp 0 {rl}
CLN xn 0 {ccab}
RLN xn 0 {rl}
RDF xp xn {rdif}
.ac dec 40 10 100k
.control
set noaskquit
run
wrdata {out} vm(xp,xn)
quit
.endc
.end
"""


def ac_depth(elems, rl, rdif=1e12, ccab=100e-12):
    n = next(_ctr)
    out = os.path.join(RAW, f'om_ssr_ac_{os.getpid()}_{n}.txt'); cir = out[:-4] + '.cir'
    open(cir, 'w').write(AC_DECK.format(elems=elems, rl=rl, rdif=rdif, ccab=ccab, out=out))
    subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=120)
    try:
        d = np.loadtxt(out)
    finally:
        _rm(out)
    _rm(cir)
    return d[:, 0], d[:, 1] / 2.0          # relative to the driver's differential output (2 V)


def depth():
    hdr('=== Mute depth: programme at the muted driver\'s Sense node, the series element open (AC, linear Coff at its\n'
        '0 V value = the largest) ===\n'
        'dB re the un-muted differential output; load per leg 10K + 100 pF, 600R per leg to ground, or 600R differential\n'
        '(+ 100 pF per leg). As built: the open NO contact ~1 pF (no figure published for the G6K-2F-Y: ESTIMATE) and the\n'
        'NC 0.1 ohm. Option 1 (shunt NC on the Sense node) is in om_shunt.out (c): -50.7 dB at 1 kHz with 0.1 ohm contacts.')
    cases = [('c1 AQW212S (85 pF)', 'CA sp xp 85p\nCB sn xn 85p'),
             ('c1 with 30 pF (A biased ~10 V, est)', 'CA sp xp 30p\nCB sn xn 30p'),
             ('c1 phones-class (210 pF)', 'CA sp xp 210p\nCB sn xn 210p'),
             ('c3 AQW212S + TLP4176A, B 2.5 ohm', 'CA sp xp 85p\nCB sn xn 85p\nRBP xp 0 2.5\nRBN xn 0 2.5'),
             ('c3 AQW212S + TLP4176A, B 1 ohm', 'CA sp xp 85p\nCB sn xn 85p\nRBP xp 0 1\nRBN xn 0 1'),
             ('c3w AQW612S, B 2.5 ohm', 'CA sp xp 100p\nCB sn xn 100p\nRBP xp 0 2.5\nRBN xn 0 2.5'),
             ('c2: A + G6K NC 0.1 ohm', 'CA sp xp 85p\nCB sn xn 85p\nRBP xp 0 0.1\nRBN xn 0 0.1'),
             ('as built: NO ~1 pF + NC 0.1 ohm', 'CA sp xp 1p\nCB sn xn 1p\nRBP xp 0 0.1\nRBN xn 0 0.1')]
    loads = [('10K+100p', dict(rl=10e3)), ('600R/leg', dict(rl=600)), ('600R diff', dict(rl=1e9, rdif=600))]
    fr = (20, 100, 1000, 10000, 20000)
    print(f'{"case":34s} {"load":10s}' + ''.join(f'{f:>9d}' for f in fr) + '   Hz')
    for name, el in cases:
        for ln, lk in loads:
            f, g = ac_depth(el, **lk)
            print(f'{name:34s} {ln:10s}' + ''.join(f'{db(np.interp(x, f, g)):9.1f}' for x in fr))
    # a transient check on the full deck: muted, programme at VIN, c1 and c3, into 10K + 100 pF
    print('\ntransient check (full deck, beh, muted with mute=1, programme at VIN; dB re the un-muted diff output):')
    for lab, cmap, sw in [('c1 AQW212S max', 'c1', SW['c1 max']), ('c3 max', 'c3', dict(SW['c3 max'], tbbm=TBBM))]:
        for f in (1000, 10000):
            per = 1 / f
            p = dict(mute=1, tdp=-1, tdn=-1); p.update(sw)
            d = run('beh0', cmap, p, [(vpk(0), f, 0)], tstop=0.012 + 10 * per, tstep=per / 200, tag='depthtr',
                    uic=False, src='direct')
            w = win(d, d['t'][-1] - 4 * per, d['t'][-1])
            x = w['jp'] - w['jn']
            c, s_ = avg(w, x * np.cos(2 * np.pi * f * w['t'])), avg(w, x * np.sin(2 * np.pi * f * w['t']))
            amp = 2 * np.hypot(c, s_) / np.sqrt(2)
            print(f'  {lab:18s} {f:6d} Hz 0 dBu: {db(amp / (2 * vrms(0))):7.1f} dB')


# ------------------------------------------------------------------------------------------------ phantom
def phantom():
    hdr('=== Phantom (48 V through 6K81 per leg at the jack) with the console off, muted and playing: DC operating point ===\n'
        '"off" = rails at 0 V with rlr ohm per rail as the unpowered console\'s load (om_shunt: 100R; 1K / 10K: a lighter\n'
        'load, the line rises further), behavioural model only (TI\'s macro is not valid unpowered). Columns: the line at\n'
        'the link, the current in the series element A (or the NO), in the shunt (B / NC), in the BAV199 into +VA, into\n'
        'the Sense pin; the voltage across A (driver side - line side); +VA; P die (W).')
    print(f'{"model":10s} {"state":8s} {"map":22s} {"rlr":>6s} {"line V":>7s} {"A mA":>8s} {"shunt mA":>8s} {"BAV mA":>7s} '
          f'{"Sense mA":>8s} {"V across A":>10s} {"+VA V":>7s} {"P die W":>7s}')
    STATES = [('off', dict(tdp=100, tdn=100, mute=1)), ('muted', dict(tdp=-1, tdn=-1, mute=1)),
              ('playing', dict(tdp=-1, tdn=-1, hold=1))]
    maps = [('as built: G6K series', 'series', {}), ('c1 AQW212S max', 'c1', SW['c1 max']),
            ('c2 AQW212S + G6K NC', 'c2', dict(SW['c1 max'], tbbm=TBBM)),
            ('c3 max', 'c3', dict(SW['c3 max'], tbbm=TBBM))]
    for m in ['beh0', 'tip'] if HAVE_TI else ['beh0']:
        for sn, sp in STATES:
            if m == 'tip' and sn == 'off': continue
            for lab, cmap, sw in maps:
                for rlr in ((100, 1000, 10000) if sn == 'off' else (100,)):
                    p = dict(sp, rlr=rlr); p.update(sw)
                    r = run(m, cmap, p, [], tag=f'ph_{m}', phantom=True, analysis='op', uic=False)
                    g = lambda k: r.get(k, float('nan'))
                    print(f'{MLAB[m]:10s} {sn:8s} {lab:22s} {rlr:6.0f} {g("v(xp)"):7.2f} {g("i(vnop)") * 1e3:8.3f} '
                          f'{g("i(vncp)") * 1e3:8.3f} {g("i(vbp1)") * 1e3:7.3f} {g("i(vpsp)") * 1e3:8.3f} '
                          f'{g("v(op)") - g("v(xp)"):10.2f} {g("v(vap)"):7.2f} {g("v(pdie)"):7.3f}', flush=True)
    hdr('Phantom transients (beh / tip): phantom on from t = 0 while muted, un-mute at 0.300 s (A closes onto the line\n'
        'that the phantom holds at the BAV199 clamp in c1; c3 releases its B first, then A after 10 ms; as built: the NC\n'
        'opens, the NO closes 8.5 ms later); 1 kHz 0 dBu at VIN. Peak currents in A / the NO and the driver pin, the Sense\n'
        'pin above +VA, the jack level 0.15-0.2 s later against no phantom.')
    print(f'{"model":10s} {"map":22s} {"line V before":>13s} {"A pk mA":>8s} {"pin pk mA":>9s} {"Sense-V+ pk":>11s} '
          f'{"jack dB":>8s}')
    for m in ['beh0', 'tip'] if HAVE_TI else ['beh0']:
        for lab, cmap, sw in maps:
            p = dict(tdp=-1, tdn=-1, ton=0.3, tph=0.0); p.update(sw)
            d = run(m, cmap, p, [(vpk(0), 1000, 0)], tstop=0.5, tstep=5e-6, tag=f'pht_{m}', phantom=True,
                    uic=False, tstart=0.25, vecs=BASE + ('xp', 'inop', 'inon', 'vap'))
            if d is None: print(f'{lab}: run failed'); continue
            b, a = win(d, 0.29, 0.2999), win(d, 0.2999, 0.5)
            w = win(d, 0.45, 0.5)
            x = w['jp'] - w['jn']
            c, s_ = avg(w, x * np.cos(2 * np.pi * 1000 * w['t'])), avg(w, x * np.sin(2 * np.pi * 1000 * w['t']))
            amp = 2 * np.hypot(c, s_) / np.sqrt(2)
            print(f'{MLAB[m]:10s} {lab:22s} {np.mean(b["xp"]):13.2f} {max(pk(a["inop"]), pk(a["inon"])) * 1e3:8.1f} '
                  f'{max(pk(a["ipo"]), pk(a["ino"])) * 1e3:9.1f} {np.max(a["op"] - a["vap"]):11.2f} '
                  f'{db(amp / (2 * vrms(0))):8.1f}', flush=True)


def phantom_off():
    hdr('=== Phantom (48 V / 6K81 per leg) with the console off and its rails floating (the PSU off: +/-VA held only by rlr\n'
        'per rail, a stand-in for the unpowered console\'s load, and the DRV135\'s own quiescent draw above ~2 V; beh only).\n'
        '"phantom" above held +/-VBUS at 0 V through ideal sources, so the line could not rise. The real load of the\n'
        'whole console\'s +V rail below ~2 V is not known (bench): rlr 100R .. 10K brackets it. One output, both legs.')
    print(f'{"map":22s} {"rlr":>6s} {"line V":>7s} {"BAV mA":>7s} {"shunt mA":>8s} {"V across A":>10s} {"+VA V":>7s} '
          f'{"-VA V":>7s}')
    for lab, cmap, sw in [('as built: G6K series', 'series', {}), ('c1 AQW212S max', 'c1', SW['c1 max']),
                          ('c3 max', 'c3', dict(SW['c3 max'], tbbm=TBBM))]:
        for rlr in (100, 1000, 10000, 100000):
            p = dict(tdp=100, tdn=100, mute=1, rlr=rlr); p.update(sw)
            r = run('beh0', cmap, p, [], tag='phoff', phantom=True, analysis='op', uic=False, railfloat=True)
            g = lambda k: r.get(k, float('nan'))
            print(f'{lab:22s} {rlr:6.0f} {g("v(xp)"):7.2f} {g("i(vbp1)") * 1e3:7.3f} {g("i(vncp)") * 1e3:8.3f} '
                  f'{g("v(op)") - g("v(xp)"):10.2f} {g("v(vap)"):7.2f} {g("v(van)"):7.2f}', flush=True)


# ------------------------------------------------------------------------------------------------ ESD-like surge
def surge():
    hdr('=== ESD-like pulse into the hot leg at the jack: a step of +/-2 kV through 150 pF + 330R (the IEC 61000-4-2\n'
        'network\'s charge, ~6 A peak, without its 1 ns spike; 8 kV did not converge with the PhotoMOS maps: scale by hand),\n'
        'BAV199 at the link to +/-VA (its SPICE model: RS 0.8R; no package or trace\n'
        'inductance: an ESTIMATE of the clamp level). Peaks: the line at the link, across the open A (driver side - line\n'
        'side), the BAV199 and B currents, the driver\'s Sense node and pin current.')
    print(f'{"model":10s} {"state":8s} {"map":22s} {"kV":>4s} {"line pk V":>9s} {"across A pk V":>13s} {"BAV pk A":>8s} '
          f'{"B pk A":>7s} {"Sense pk V":>10s} {"pin pk mA":>9s}')
    STATES = [('off', dict(tdp=100, tdn=100, mute=1)), ('muted', dict(tdp=-1, tdn=-1, mute=1)),
              ('playing', dict(tdp=-1, tdn=-1, hold=1))]
    maps = [('as built: G6K series', 'series', {}), ('c1 AQW212S max', 'c1', SW['c1 max']),
            ('c2 AQW212S + G6K NC', 'c2', dict(SW['c1 max'], tbbm=TBBM)),
            ('c3 max', 'c3', dict(SW['c3 max'], tbbm=TBBM))]
    for m in ['beh0', 'tip'] if HAVE_TI else ['beh0']:
        for sn, sp in STATES:
            if m == 'tip' and sn == 'off': continue
            for lab, cmap, sw in maps:
                for kv in (2.0, -2.0):
                    p = dict(sp, tsg=1e-3, vsg=kv * 1e3); p.update(sw)
                    d = run(m, cmap, p, [], tstop=1.2e-3, tstep=1e-10, tmax=2e-6, tag=f'sg_{m}', uic=False,
                            surge=True, tstart=0.99e-3, vecs=BASE + ('xp', 'ibp1', 'ibp2', 'incp'))
                    if d is None: print(f'{lab}: run failed'); continue
                    w = win(d, 0.999e-3, 1.2e-3)
                    across = w['op'] - w['xp']
                    ibav = np.maximum(np.abs(w['ibp1']), np.abs(w['ibp2']))
                    s0 = np.mean(win(d, 0.99e-3, 0.999e-3)['op'])
                    print(f'{MLAB[m]:10s} {sn:8s} {lab:22s} {kv:+4.0f} {np.max(np.abs(w["xp"])):9.2f} '
                          f'{np.max(np.abs(across)):13.2f} {pk(ibav):8.2f} {pk(w["incp"]):7.2f} '
                          f'{np.max(np.abs(w["op"] - s0)):10.3f} {pk(w["ipo"]) * 1e3:9.1f}', flush=True)


# ------------------------------------------------------------------------------------------------ shorts, TS
def short():
    hdr('=== A TS plug (cold leg grounded at the jack) and a cable with both legs shorted, muted and playing; link 0.1R per\n'
        'conductor + 20 mR at the plug; programme at VIN. "A W" = both series elements\' dissipation (I^2 Ron); "short mA"\n'
        '= rms into the grounded cold leg; "hot-sleeve dB" = what an unbalanced receiver sees, against +6 dB on VIN ===')
    print(f'{"model":10s} {"short":10s} {"state":8s} {"map":22s} {"signal":11s} {"P die W":>8s} {"I pin pk mA":>11s} '
          f'{"short mA":>8s} {"A mA rms":>8s} {"A mW":>7s} {"B mA rms":>8s} {"hot-sleeve dB":>13s}')
    sh = [('cold leg', dict(rsn=0.02)), ('both legs', dict(rsn=0.02, rsp=0.02))]
    st = [('muted', dict(mute=1)), ('playing', dict(hold=1, mute=0))]
    sg = [('1k +4 dBu', [(vpk(4), 1000, 0)], 1e-3, 4, 4, None), ('pink 0 dBu', om_shunt.multitone('pink', 0)[0], 0.1, 1, 0, 2e-6)]
    # c2 = c1 while playing and = as built while muted: not run
    maps = [('as built: G6K series', 'series', {}), ('c1 AQW212S max', 'c1', SW['c1 max']),
            ('c3 max', 'c3', dict(SW['c3 max'], tbbm=TBBM))]
    for m in [x for x in MODELS if x != 'beh3']:
        for sn, spp in sh:
            for xn, xp in st:
                for lab, cmap, sw in maps:
                    for gn, tones, per, nper, lv, stp in sg:
                        p = dict(rlink=0.1, tdp=-1, tdn=-1); p.update(spp); p.update(xp); p.update(sw)
                        tstop = 0.02 + nper * per
                        d = run(m, cmap, p, tones, tstop=tstop, tstep=stp or min(per / 200, 1e-4), tag=f'sh_{m}',
                                uic=False, src='direct', vecs=BASE + ('pdie', 'inop', 'inon', 'incp'))
                        if d is None: print(f'{lab}: run failed'); continue
                        w = win(d, tstop - nper * per, tstop)
                        ron = sw.get('ronA', 0.1)
                        ia = (rms(w, w['inop']), rms(w, w['inon']))
                        pa = (ia[0] ** 2 + ia[1] ** 2) * ron
                        print(f'{MLAB[m]:10s} {sn:10s} {xn:8s} {lab:22s} {gn:11s} {avg(w, w["pdie"]):8.3f} '
                              f'{max(pk(w["ipo"]), pk(w["ino"])) * 1e3:11.1f} {rms(w, w["jn"] / 0.02) * 1e3:8.2f} '
                              f'{max(ia) * 1e3:8.2f} {pa * 1e3:7.3f} {rms(w, w["incp"]) * 1e3:8.2f} '
                              f'{db(rms(w, w["jp"] - w["jn"]) / (2 * vrms(lv))):13.1f}', flush=True)


# ------------------------------------------------------------------------------------------------ distortion
DIST_DECK = """* om_ssr.py: PhotoMOS output (A connection: two N-MOSFETs in anti-series, common source s, gates g on a floating
* gate source vgs = vth + vov from the photovoltaic stack) between an ideal Sense-node source and the line load.
* Level-1 square-law triode, its bulk diode = the body diode. Ron(total) = 2 / (kp (vgs - vth)). Reference: a resistor.
VSP sp 0 SIN(0 {vp} {f})
VSN sn 0 SIN(0 {vp} {f} 0 0 180)
{sw_p}
{sw_n}
{bcap}
CLP xp 0 {ccab}
RLP xp 0 {rl}
CLN xn 0 {ccab}
RLN xn 0 {rl}
RDF xp xn {rdif}
.model NPM NMOS(LEVEL=1 VTO={vth} KP={kp} LAMBDA=0 IS=1e-12 CBD=0 CBS=0)
.options reltol=1e-6 abstol=1e-13 vntol=1e-9 method=gear
.control
set noaskquit
set wr_singlescale
tran {tstep} {tstop} {tstart} {tstep}
wrdata {out} v(xp) v(xn) i(VSP) {extra}
quit
.endc
.end
"""


def sw_text(leg, mode, ron, vov, vth=2.0):
    a, b = ('sp', 'xp') if leg == 'p' else ('sn', 'xn')
    if mode == 'r':
        return f'RS{leg} {a} {b} {ron}'
    kp = 2.0 / (ron * vov)                 # per device r = 1 / (kp vov) = ron / 2 (checked: one device, 10 mV, 8 mA)
    return (f'M1{leg} {a} gg{leg} cs{leg} cs{leg} NPM L=1u W=1u\nM2{leg} {b} gg{leg} cs{leg} cs{leg} NPM L=1u W=1u\n'
            f'VG{leg} gg{leg} cs{leg} DC {vth + vov}\nRGS{leg} cs{leg} 0 1e12').replace('NPM', f'NPM{leg}') + \
        f'\n.model NPM{leg} NMOS(LEVEL=1 VTO={vth} KP={kp} LAMBDA=0 IS=1e-12 CBD=0 CBS=0)'


def bcap_text(scale=1.0, c0=395e-12, cp=25e-12, v0=0.35, m=0.716):
    """The B element off (LED lit, playing): C(V) = cp + c0 / (1 + |V| / v0)^m from line to GNDA, fitted to the AQW612S
    N.C. curve, fig. 12 (~420 pF at 0 V, ~60 pF at 10 V, ~35 pF at 60 V: read by eye), times scale (0.238 = the
    TLP4176A's 100 pF at 0 V with the same shape: an ESTIMATE, Toshiba gives no curve), as a charge source."""
    c0, cp = c0 * scale, cp * scale
    # ngspice's charge-defined capacitor (a B-source with ddt() stalls the solver); |V| smoothed over 1 mV
    q = lambda n: (f'{cp}*v({n})+v({n})/sqrt(v({n})*v({n})+1e-6)*{c0}*{v0}/{1 - m:.4f}*'
                   f'(pow(1+sqrt(v({n})*v({n})+1e-6)/{v0},{1 - m:.4f})-pow(1+1e-3/{v0},{1 - m:.4f}))')
    return f"CBP xp 0 Q='{q('xp')}'\nCBN xn 0 Q='{q('xn')}'"


def thd(t, x, f, nh=9):
    per = 1 / f
    m = t >= t[-1] - 4 * per
    tt, xx = t[m], x[m]
    n = 1 << 14
    tu = np.linspace(tt[0], tt[0] + 4 * per, n, endpoint=False)
    xu = np.interp(tu, tt, xx)
    X = np.fft.rfft(xu) / (n / 2)
    h = [abs(X[4 * k]) for k in range(1, nh + 1)]
    return h[0], h[1:]


def dist_run(ron, vov, f, rl=1e9, rdif=1e12, ccab=100e-12, mode='m', bcap=0.0, vp=None, vth=2.0):
    n = next(_ctr)
    out = os.path.join(RAW, f'om_ssr_dist_{os.getpid()}_{n}.txt'); cir = out[:-4] + '.cir'
    vp = vp if vp is not None else vpk(20)                   # +20 dBu at VIN: each leg = VIN (diff = 2 VIN)
    per = 1 / f
    txt = DIST_DECK.format(vp=vp, f=f, sw_p=sw_text('p', mode, ron, vov, vth), sw_n=sw_text('n', mode, ron, vov, vth),
                           bcap=bcap_text(bcap) if bcap else '', ccab=ccab, rl=rl, rdif=rdif, vth=vth, kp=1,
                           tstep=per / 20000, tstop=6 * per, tstart=1.9 * per, out=out, extra='')
    open(cir, 'w').write(txt)
    subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=600)
    try:
        d = np.loadtxt(out)
    finally:
        _rm(out)
    _rm(cir)
    return d[:, 0], d[:, 1], d[:, 2], d[:, 3]


def dist():
    hdr('=== Distortion from the series element\'s Ron modulation at +20 dBu at VIN (each leg 10.95 V peak, +26 dBu\n'
        'differential), driver side = an ideal source (the DRV135 holds its Sense node; the switch is outside the loop) ===\n'
        'Model (ESTIMATE): two square-law N-MOSFETs in anti-series, gates on a floating source (the photovoltaic stack),\n'
        'Vgs - Vth = vov (not published: 2 / 4 / 8 V), Ron as stated; their bulk diodes = the body diodes. Harmonics 2-9 of\n'
        'the load\'s differential voltage, dB re the fundamental; "floor" = the same deck with a linear resistor (numerical\n'
        'noise). Loads: 600R per leg to ground, 600R differential, 10K + 100 pF per leg. c3: the B element off across the\n'
        'line (its C(V): the AQW612S N.C. curve, fig. 12, or that curve scaled to the TLP4176A\'s 100 pF at 0 V, an\n'
        'ESTIMATE) driven through A\'s Ron (a linear resistor here).')
    print(f'{"case":40s} {"load":10s} {"f Hz":>6s} {"vov V":>6s} {"H2 dB":>7s} {"H3 dB":>7s} {"THD dB":>7s} '
          f'{"floor dB":>8s} {"drop mV pk":>10s} {"loss dB":>8s}')
    loads = [('600R/leg', dict(rl=600)), ('600R diff', dict(rdif=600)), ('10K+100p', dict(rl=10e3))]
    for f in (1000, 20):
        for ln, lk in loads:
            for ron in (0.83, 2.5):
                tr, xr, xnr, _ = dist_run(ron, 4, f, mode='r', **lk)
                h1r, hr = thd(tr, xr - xnr, f)
                fl = db(np.sqrt(np.sum(np.square(hr))) / h1r)
                for vov in (2, 4, 8):
                    t, x, xn_, isp = dist_run(ron, vov, f, **lk)
                    h1, h = thd(t, x - xn_, f)
                    drop = pk(vpk(20) * np.sin(2 * np.pi * f * t) - x)
                    loss = db(h1 / (2 * vpk(20)))
                    print(f'{"A only, Ron " + str(ron):40s} {ln:10s} {f:6d} {vov:6.0f} {db(h[0] / h1):7.1f} '
                          f'{db(h[1] / h1):7.1f} {db(np.sqrt(np.sum(np.square(h))) / h1):7.1f} {fl:8.1f} '
                          f'{drop * 1e3:10.2f} {loss:8.3f}', flush=True)
    for bname, bsc in (('TLP4176A est', 100 / 420), ('AQW612S/AQY412S', 1.0)):
      for f in (1000, 20000):
        for ron in (0.83, 2.5):
            for ln, lk in loads[1:]:
                tr, xr, xnr, _ = dist_run(ron, 4, f, mode='r', **lk)
                h1r, hr = thd(tr, xr - xnr, f)
                t, x, xn_, _ = dist_run(ron, 4, f, mode='r', bcap=bsc, **lk)
                h1, h = thd(t, x - xn_, f)
                print(f'{"c3: A " + str(ron) + "R + B off " + bname:40s} {ln:10s} {f:6d} {"-":>6s} '
                      f'{db(h[0] / h1):7.1f} {db(h[1] / h1):7.1f} {db(np.sqrt(np.sum(np.square(h))) / h1):7.1f} '
                      f'{db(np.sqrt(np.sum(np.square(hr))) / h1r):8.1f} {"":10s} {db(h1 / (2 * vpk(20))):8.3f}', flush=True)
    print('Hand estimates: two matched square-law devices in anti-series drop V = 2 r I + (r I)^3 / vov^2 (r = Ron / 2 per\n'
          'device): the even order cancels; H3 = r^3 I^2 / (4 vov^2 R_leg) relative = -137.5 dB for Ron 2.5R, 36.2 mA peak\n'
          '(600R differential: 300R per leg), vov 4 V. A 10 % vov mismatch of the two devices leaves an H2 of about\n'
          '0.05 r^2 I / (4 vov R_leg) = -122 dB. Self-heating at 20 Hz: I^2 Ron = 1.6 mW per element; even a 0.1 C ripple at\n'
          '40 Hz with Ron\'s ~+0.4 %/C (fig. 2) modulates the 0.8 % Ron / R_leg loss by 4e-4: ~-110 dB (ESTIMATE). The body\n'
          'diode needs ~0.5 V across one device; the largest on-state drop is the DRV135\'s short-circuit current x Ron =\n'
          '0.11 A x 1.25R = 0.14 V per device (-50 C, SBOS094B fig. 16): it never conducts in the on state; off, the two\n'
          'diodes are in anti-series and block to the 60 V rating.')


# ------------------------------------------------------------------------------------------------ the LED drive
Q3904 = ('.model Q3904 NPN(IS=6.734f XTI=3 EG=1.11 VAF=74.03 BF=416.4 NE=1.259 ISE=6.734f IKF=66.78m XTB=1.5 BR=.7371 '
         'NC=2 ISC=0 IKR=0 RC=1 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75 TR=239.5n TF=301.2p '
         'ITF=.4 VTF=4 XTF=2 RB=10)')


def q1_leak():
    """Q1's collector current with its base held at vbe (the RV9b corner: -V lost, the base divided 2:1 to 0.18-0.5 V,
    master spec section 8), the 2N3904 SPICE model of sim/review/clicks/mute_rbe.cir, collector at 10 V."""
    n = next(_ctr)
    out = os.path.join(RAW, f'om_ssr_q1_{os.getpid()}_{n}.txt'); cir = out[:-4] + '.cir'
    rows = []
    for T in (25, 40, 55, 70, 85):
        for vbe in (0.18, 0.3, 0.4, 0.45, 0.5):
            open(cir, 'w').write(f'* Q1 leakage\n{Q3904}\nVB b 0 {vbe}\nVC c 0 10\nQ1 c b 0 Q3904\n.temp {T}\n.control\n'
                                 f'set noaskquit\nop\necho "R $&i(VC)"\nquit\n.endc\n.end\n')
            o = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=60).stdout
            v = [float(x) for x in __import__('re').findall(r'R (\S+)', o)]
            rows.append((T, vbe, -v[0] if v else float('nan')))
    os.unlink(cir)
    return rows


# The LED drive as proposed (values all on the master BOM except Q2): R_s = 2 x 560R 0805 in series per c1 string,
# 2 x 680R per c3 string (5 strings of ~8.7 mA: the six coils' 55 mA, so Q1's forced beta stays as built), R_x 1K5,
# R_g 100K, C_g 1u 1206 X7R; Q2 BSS138 (new line). VF corners: AQW21xS fig. 7 at ~10 mA (85 C 1.05-1.1, 25 C
# 1.18-1.2, -40 C ~1.33 V); TLP4176A 1.0 / 1.15 / 1.3 V at 10 mA, 25 C (p.3), about -2 mV/C (assumed) -> 0.88 V at 85 C
# (min part), 1.45 V at -40 C (max part).
RS, RS3, RX, RG, CG, VDS2 = 1120.0, 1360.0, 1500.0, 100e3, 1e-6, 0.3
VFC = dict(cold=dict(a=1.45, b=1.45, q1=0.3), typ=dict(a=1.18, b=1.15, q1=0.15), hot=dict(a=1.05, b=0.88, q1=0.15))

LED_SW = """* om_ssr.py: Q1 (MMBT3904, the 2N3904 model of sim/mute.cir) switching the LED strings; base network as built
* (R58 4K7 pull-up -> MUTE_GO -> R59 4K7 -> RLY_B; R240 4K7 to GNDD; D11 clamp; D10 + R60 4K7 fast release to RAIL_OK);
* RAIL_OK: R54 10K pull-up to +VL, the LM393B sinking to -VL (mute.cir's comparator: 16 mA) from t0, its current
* ramping up over 0.3 us (the LM393B's own propagation delay, 0.3-1.3 us, comes before t0)
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100)
.model DLED D(IS=2.2e-13 N=1.85 RS=0.5 CJO=30p TT=1u)
{q}
VBUS vbus 0 17
VVLP vlp 0 16.8
VVLN vln 0 -16.8
RPU vlp rok 10k
BSINK rok vln I=16m*max(0,min(1,(time-{t0})/0.3u))*tanh((V(rok)-V(vln))/0.8)
CROK rok 0 20p
RGO vlp go 4.7k
RB go b 4.7k
DF b dfx D1N4148
RDF dfx rok 4.7k
DCL 0 b D1N4148
RBE b 0 4.7k
Q1 drv b 0 Q3904
{strings}
.options reltol=1e-5 abstol=1e-12
.control
set noaskquit
set wr_singlescale
tran 2n {tstop} 0 20n
wrdata {out} v(rok) v(b) v(drv) {ivecs}
quit
.endc
.end
"""


def q1_switch(cmap):
    """Transient: RAIL_OK falls at t0 = 5 us; the LED currents of every string until they are below 0.4 mA (the LED
    turn-off current minimum of the AQW21xS / AQW61xS) and 0.1 mA (the TLP4176A's return current minimum)."""
    if cmap == 'c1':
        names = ['s1', 's2', 's3']
        st = '\n'.join(f'V{n} vbus {n}a 0\nR{n} {n}a {n}b {RS}\nD{n}1 {n}b {n}c DLED\nD{n}2 {n}c {n}d DLED\n'
                       f'D{n}3 {n}d {n}e DLED\nD{n}4 {n}e drv DLED' for n in names)
    else:
        names = ['s1', 's2', 's3', 's4', 's5']
        st = '\n'.join(f'V{n} vbus {n}a 0\nR{n} {n}a {n}b {RS3}\nD{n}1 {n}b {n}c DLED\nD{n}2 {n}c {n}x DLED\n'
                       f'R{n}X {n}x drv {RX}\nD{n}3 {n}x {n}e DLED\nD{n}4 {n}e y DLED' for n in names)
        st += f'\nRQ2 y drv 10\n* Q2 on (after the bbm delay): ~10 ohm\nVph vbus pha 0\nRph pha phb {RS3}\nDph1 phb phc DLED\nDph2 phc drv DLED'
        names = names + ['ph']
    n = next(_ctr)
    out = os.path.join(RAW, f'om_ssr_q1sw_{os.getpid()}_{n}.txt'); cir = out[:-4] + '.cir'
    open(cir, 'w').write(LED_SW.format(q=Q3904, t0=5e-6, strings=st, tstop=40e-6, out=out,
                                       ivecs=' '.join(f'i(V{x})' for x in names)))
    subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=120)
    try:
        d = np.loadtxt(out)
    finally:
        _rm(out)
    _rm(cir)
    t, rok, b, drv = d[:, 0], d[:, 1], d[:, 2], d[:, 3]
    il = d[:, 4:]
    on = il[t < 4e-6].mean(axis=0)
    t_ok = t[np.where((t > 5e-6) & (rok < 0))[0][0]]                    # RAIL_OK through 0 V
    t04 = max(t[np.where((t > 5e-6) & (il[:, k] < 0.4e-3))[0][0]] for k in range(il.shape[1]))
    t01 = max(t[np.where((t > 5e-6) & (il[:, k] < 0.1e-3))[0][0]] for k in range(il.shape[1]))
    ib = (16.8 - b[t < 4e-6].mean()) / 9.4e3 - b[t < 4e-6].mean() / 4.7e3     # base current before (R58 + R59, R240)
    return on, t_ok - 5e-6, t04 - 5e-6, t01 - 5e-6, ib


def drive():
    hdr('=== The LED drive (hand calculation from the datasheets; Q1 from the 2N3904 SPICE model of sim/mute.cir) ===')
    print('Values: R_s = 2 x 560R 0805 in series per c1 string, 2 x 680R per c3 string, R_x 1K5, R_g 100K, C_g 1u 1206 X7R,\n'
          'Q2 BSS138 (VDS 0.3 V on: ESTIMATE, up to 0.5 V), Q1 MMBT3904 as built (VCE(sat) 0.15 V typ / 0.3 V worst).\n'
          'LED VF at ~10 mA: AQW212S (A) 1.05 / 1.18 / 1.45 V and TLP4176A (B) 0.88 / 1.15 / 1.45 V hot / typ / cold\n'
          '(AQW21xS fig. 7, p.3; TLP4176A p.3 min / typ / max at 25 C with -2 mV/C assumed for 85 C / -40 C).')
    print('\nc1: three strings of four A LEDs, +VBUS - R_s - 4 LEDs - RLY_DRV (Q1): [main L, main R], [mono, phones L/R\n'
          '(placeholder AQV252G-class)], [C/R L, C/R R]')
    print(f'{"+VBUS V":>8s} {"corner":>6s} {"I string mA":>11s} {"P per 560R W":>12s} {"3 strings mA":>13s}')
    for vb in (13.6, 16.5, 17.0, 19.7):
        for k in ('cold', 'typ', 'hot'):
            c = VFC[k]
            i = (vb - 4 * c['a'] - c['q1']) / RS
            print(f'{vb:8.1f} {k:>6s} {i * 1e3:11.2f} {i * i * RS / 2:12.3f} {3 * i * 1e3:13.1f}')
    print('\nc3: per output one string, +VBUS - R_s - B_P - B_N (TLP4176A) - X - A_P - A_N (AQW212S) - Y; X - R_x 1K5 -\n'
          'RLY_DRV; Y (all five outputs) - Q2 drain, Q2 source - RLY_DRV; Q2 gate: R_g 100K from X of string 1, C_g 1u\n'
          'gate to source. Phones: +VBUS - R_s - 2 LEDs - RLY_DRV (placeholder). While Q2 is off (the bbm delay) only B is lit.')
    print(f'{"+VBUS V":>8s} {"corner":>6s} {"I_B delay mA":>12s} {"I string mA":>11s} {"I_A mA":>7s} {"I_Rx mA":>7s} '
          f'{"V(X) delay V":>12s} {"P per 680R W":>12s} {"total mA":>9s}')
    for vb in (13.6, 16.5, 17.0, 19.7):
        for k in ('cold', 'typ', 'hot'):
            c = VFC[k]
            ib = (vb - 2 * c['b'] - c['q1']) / (RS3 + RX)
            it = (vb - 2 * c['b'] - 2 * c['a'] - VDS2 - c['q1']) / RS3
            irx = (2 * c['a'] + VDS2) / RX
            iph = (vb - 2 * c['a'] - c['q1']) / RS3
            print(f'{vb:8.1f} {k:>6s} {ib * 1e3:12.2f} {it * 1e3:11.2f} {(it - irx) * 1e3:7.2f} {irx * 1e3:7.2f} '
                  f'{ib * RX:12.2f} {max(it, iph) ** 2 * RS3 / 2:12.3f} {(5 * it + iph) * 1e3:9.1f}')
    print('\nQ2 gate delay (break before make) = R_g C_g ln(V / (V - Vth)), V = V(X) - V(RLY_DRV) while Q2 is off; BSS138\n'
          'VGS(th) 0.8 / 1.3 / 1.5 V min / typ / max at 1 mA (onsemi BSS138 Rev. 7, 2024, via a search summary; on, Q2\n'
          'carries ~35-50 mA at VGS 2.4-3.2 V: BSS138L RDS(on) 3.78 typ / 10 max ohm at 2.75 V gives VDS <= 0.5 V):')
    for vb, k in ((13.6, 'cold'), (17.0, 'typ'), (19.7, 'hot')):
        c = VFC[k]
        vx = (vb - 2 * c['b'] - c['q1']) / (RS3 + RX) * RX
        ds = [RG * CG * np.log(vx / (vx - vth)) for vth in (0.8, 1.3, 1.5)]
        print(f'  +VBUS {vb:4.1f} V, {k:4s}: V(X) {vx:5.2f} V, delay {ds[0] * 1e3:5.1f} / {ds[1] * 1e3:5.1f} / '
              f'{ds[2] * 1e3:5.1f} ms (B open within 3 ms max, TLP4176A p.3)')
    print('  With Q2 on, its VGS settles at ~2 VF_A + VDS = 2.4-3.2 V (> 1.5 V); with Q1 off C_g discharges through R_g + R_x\n'
          '  (101.5K, tau 0.10 s): gone before the next un-mute (>= 2.8 s after RAIL_OK recovers).')
    print('\nQ1 switching (SPICE, 2N3904 model, LED strings as diodes fitted to VF 1.14 V at 5 mA / 1.25 V at 50 mA, 30 pF):\n'
          'RAIL_OK falls at t0; times after t0 for RAIL_OK to pass 0 V and for the last string to fall below 0.4 / 0.1 mA')
    for cm in ('c1', 'c3'):
        on, tok, t04, t01, ib = q1_switch(cm)
        print(f'  {cm}: string currents before {", ".join(f"{x * 1e3:.2f}" for x in on)} mA (Q1 base {ib * 1e3:.2f} mA, '
              f'forced beta {sum(on) / ib:.0f}); after the comparator starts to sink: RAIL_OK < 0 V at {tok * 1e6:.2f} us, '
              f'all strings < 0.4 mA at {t04 * 1e6:.2f} us, < 0.1 mA at {t01 * 1e6:.2f} us')
    print('  (then the PhotoMOS: A open within toff 0.08 typ / 0.2 max ms, B closed within 0.3 typ / 1 max ms)')
    print('\nQ1 collector current with its base at the RV9b corner (-V lost: base 0.18-0.5 V through R59 / R240, master spec\n'
          'section 8), 2N3904 SPICE model (mute_rbe.cir), VCE 10 V; against the LED turn-off current 0.4 mA min (AQW212S, 25 C;\n'
          'typ 0.8 mA, rising to ~3 mA at 85 C, fig. 6) and the TLP4176A return current 0.1 mA min (25 C, p.3):')
    rows = q1_leak()
    vbes = sorted({r[1] for r in rows})
    print(f'{"T C":>5s}' + ''.join(f'{"Vbe " + str(v):>12s}' for v in vbes))
    for T in sorted({r[0] for r in rows}):
        print(f'{T:5d}' + ''.join(f'{next(r[2] for r in rows if r[0] == T and r[1] == v) * 1e6:10.3f}uA' for v in vbes))
    print('  The leakage splits over the strings (3 in c1, 6 in c3).')


# ------------------------------------------------------------------------------------------------ parts
def parts():
    hdr('=== Candidate parts (datasheet figures: document, page; "fig" = read by eye from a typical curve) ===')
    for k, v in PARTS.items():
        print(f'\n{k}')
        for kk, vv in v.items():
            print(f'  {kk:5s} {vv}')
    print('\nDistributor status, DigiKey product pages read 2026-11-13 (USD per piece):')
    for row in STOCK:
        print('  ' + ' | '.join(row))
    print('Not chosen: Omron G3VM-62C1 (2 Form A, 60 V, 2 ohm) Obsolete at DigiKey (Omron suggests the single G3VM-61AY1);\n'
          'Vishay VOR2142B8 is a 400 V / 140 mA part; IXYS CPC1708 is DC-only; Toshiba TLP222A-2 has no product page\n'
          'any more. Single-channel fallback for A: Panasonic AQY212GS / G2S (SOP4, 0.34 / 0.2 ohm typ, toff 0.5 ms max;\n'
          'round 1 facts, ASCTB133E 202602).')


SECTIONS = dict(parts=parts, drive=drive, depth=depth, dist=dist, crowbar=crowbar, down=down, up=up, unmute=unmute,
                phantom=phantom, phantom_off=phantom_off, surge=surge, short=short)

if __name__ == '__main__':
    which = sys.argv[1:] or list(SECTIONS)
    if not HAVE_TI:
        print("(TI's DRV134.LIB not found: set TI_MODELS_VENDOR; only the behavioural model runs)")
    for s in which:
        t0 = _time.time()
        SECTIONS[s]()
        print(f'({s}: {_time.time() - t0:.0f} s)', flush=True)
    if RETRIED:
        print('\nRuns that needed a retry with another solver option: ' + '; '.join(RETRIED))
    if FAILED:
        print('\nRuns that failed every retry (rows printed as "run failed"): ' + '; '.join(FAILED))
