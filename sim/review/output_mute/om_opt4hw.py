"""Output mute without relays in the signal path (docs/proposals/output_mute_proposal.md), round 3, item "opt4hw":
ONE LED drive, the parts, the placement and the BOM for option 4 (c1 / c2 / c3) together with phones D's LED string.

Run:  cd sim/review/output_mute && python3 om_opt4hw.py [SECTION ...] > om_opt4hw.out
      SECTION = parts (0), strings (a1), q1 (a2), rv9b (b), timing (a3), place (c: prints the allocator logs), bom (d),
      all = everything (default).
      One ngspice process at a time. Raw files: raw/om_opt4hw_<tag>_<pid>.*, deleted after reading. Placement (c) is
      a separate KiCad-Python script in the item's scratch folder (its output is pasted into om_opt4hw.out).

THE DRIVE (proposed here; every variant uses the same pieces):
  QG     BSS138 between Q1's emitter and GNDD, gate from RAIL_OK through 1M, 470K gate to GNDD. Q1 can then sink only
         while RAIL_OK is high. Reason: om_ctrl.out (6) found that after a -V crowbar -VL collapses, RAIL_OK's low level
         rises to ~0 V, D10 + R60 can no longer hold RLY_B, and Q1 is re-driven from ~0.7 ms to ~8.9 ms; and in RV9b
         (-V lost) Q1's base sits at 0.18-0.5 V, where an MMBT3904 at 85 C leaks 0.1-0.3 mA. RAIL_OK stays logically
         low (<= ~0.9 V) in both cases, so QG's gate sees <= 0.29 V and nothing on RLY_DRV can conduct.
  line   strings of PhotoMOS LEDs from +VBUS: S_main (main L + main R, 4 LEDs, 1K0), S_cr (C/R L + C/R R, 4 LEDs, 1K0),
         S_mono (mono, 2 LEDs, 1K3); resistors Panasonic ERJ-P06 (0805, 0.5 W at 70 C).
  phones +VBUS - R_ph 1K8 - PH_LED - LED U_L - LED U_R - series diode - RLY_DRV, anti-parallel diode across the LED
         pair (the fixed phones3 interface; the detector's shunt transistor from PH_LED to GNDD is phones3's and is off here).
         Since item pmfix (2026-11-13) the default phones part is section 5's TLP3555A with phones3's LED card and 1K69
         (ph_part(), drive_text(php=, rph=)); OM_PM_LEGACY=1 restores the round-3 AQV252G3S on 1K8.
  c1     the three A strings and the phones string on RLY_DRV.
  c2     K1-K5 coils as built (560R + coil + 1N4148) and the phones string on RLY_DRV; the three A strings on a delayed
         switch Q2 (bbm below).
  c3     B strings (TLP4176A or AQY412S LEDs, same three strings and values) and the phones string on RLY_DRV; the
         three A strings on Q2.
  bbm    (c2 / c3) Q2 BSS138, drain = the A strings' common bottom Y, source GNDD; gate G2: R_g 2.2M from VREF6, C_g 47n
         to GNDD; Q_r MMBT3904 empties C_g whenever RLY_DRV is high (drive off): base 100K from RLY_DRV, 100K to GNDD;
         R_pu 4K7 from +VBUS to RLY_DRV supplies Q_r's base so that no LED string carries it. Every drive interruption
         (dip, crowbar, MUTE_GO) therefore restarts the full delay, and A is dark within ~0.05 ms of RLY_DRV rising.

MODELS (ESTIMATES unless a datasheet is named):
  Q1 / Q_r  sim/mute.cir's MMBT3904 card (om_ctrl.MODELS Q3904); 'min' = the same card with BF scaled so that hFE at
            50 mA / 1 V is the datasheet minimum (60; onsemi MMBT3904LT1/D Rev. 15, p.2).
  QG / Q2   BSS138 as a level-1 NMOS fitted here to onsemi's BSS138 data (2024 issue read 2026-11-13: VGS(th) 0.8 / 1.3 /
            1.5 V at 1 mA; RDS(on) 1.0 typ / 6.0 max ohm at VGS 4.5 V, 0.7 / 3.5 at 10 V); VTO -2.5 mV/C (ESTIMATE; the
            datasheet coefficient is not legible); no subthreshold conduction (its off-state leakage is a hand estimate).
  LEDs      diodes N 2.05, EG 1.47, XTI 3 (dVF/dT -1.4 mV/C at 5 mA: AQW21xS fig. 7). Panasonic (AQW212S, AQV252G3S,
            AQY212G3HS): VF 1.14 V at 5 mA (ASCTB141E p.2, ASCTB133E p.2); the low-current shape from Toshiba's IF-VF
            curve (TLP4176A Rev.3.0.A fig. 12.3: 0.90 V at 0.1 mA, 1.03 V at 1 mA, 1.15 V at 10 mA). Corners: VF max /
            min = typ +/- 0.15 V at 5-10 mA (TLP4176A: its own 1.0 / 1.3 V limits at 10 mA; Panasonic: ESTIMATE).
  G6K       om_ctrl.g6k (L 1 H typ, an ESTIMATE). PhotoMOS states: om_ctrl.PM numbers through a state machine (pm_state,
            om_ctrl.pm_track's logic with a settable start state; since item pmfix om_ctrl.pm_track itself, round 4,
            unless OM_PM_LEGACY=1).
"""
import os, re, sys, math, json, time, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import om_ctrl as oc                                        # noqa: E402

RAW = oc.RAW
PFX = 'om_opt4hw'
REJECTED = []
COUNT = {'runs': 0}
BAD = oc.BAD

# --------------------------------------------------------------------------------------------- datasheet numbers
PARTS = {
    'AQW212S': dict(doc='Panasonic ASCTB141E 201209-T p.1-3 (on disk)', form='2 Form A', pkg='SOP8 4.4 x 9.37 x 2.1 mm, P2.54',
                    ifon=(0.9, 3.0), ifoff=(0.4, 0.8), if_rec='5 mA', if_abs='50 mA', vf='1.14 V at 5 mA, 1.25 / 1.5 V at 50 mA',
                    ron='0.83 / 2.5 ohm', ton='0.65 / 2 ms', toff='0.08 / 0.2 ms', coff='~85 pF at 0 V (fig. 12)',
                    hot='fig. 5: IFon typ 0.6 (-40 C) / 0.75 (0 C) / 0.9 (25 C) / 1.3 (40 C) / 1.85 (60 C) / 3.2 mA (85 C); '
                        'fig. 6: IFoff typ 0.55 (0 C) / 0.75 (25 C) / 3.0 mA (85 C)'),
    'TLP4176A': dict(doc='Toshiba TLP4176A Rev.3.0.A 2026-04-07 p.1-7 (on disk)', form='1 Form B', pkg='2.54SOP4 (11-5H1S): body 3.9 x 4.4, 7.0 over leads, h 2.1',
                     ifon=(1.0, 3.0), ifoff=(0.1, None), if_rec='5-25 mA', if_abs='50 mA, -0.5 mA/C above 25 C (20 mA at 85 C)',
                     vf='1.0 / 1.15 / 1.3 V at 10 mA', ron='1 / 2.5 ohm', ton='closes 0.3 / 1 ms', toff='opens 0.7 / 3 ms',
                     coff='100 pF typ', hot='fig. 12.6: IFC typ 0.57 (-40) / 0.85 (0) / 1.0 (25) / 1.35 (60) / 1.6 (85) / 2.0 mA (105 C); '
                         'fig. 12.7: tON 0.45 / 0.33 / 0.2 ms, tOFF 0.62 / 0.7 / 0.95 ms at 0 / 25 / 80 C'),
    'AQV252G3S': dict(doc='Panasonic ASCTB388E (phones2 / om_ctrl readings; not re-read here)', form='1 Form A', pkg='SOP6 6.3 x 4.4, P2.54',
                      ifon=(0.5, 3.0), ifoff=(0.2, 0.4), if_rec='5-30 mA', if_abs='50 mA', vf='1.14 V at 5 mA, 1.32 / 1.5 V at 50 mA',
                      ron='0.033 / 0.06 ohm', ton='1.8 / 5 ms', toff='0.15 / 0.5 ms', coff='~510 pF at 0 V', hot='-'),
    'AQY212G3HS': dict(doc='Panasonic ASCTB133E 202602 p.1-5 (on disk)', form='1 Form A', pkg='SOP4 4.4 x 4.3 x 2.1, 6.8 over leads, P2.54',
                       ifon=(1.0, 3.0), ifoff=(0.2, 0.9), if_rec='5 mA (test)', if_abs='50 mA', vf='1.14 V at 5 mA, 1.32 / 1.5 V at 50 mA',
                       ron='0.08 / 0.15 ohm', ton='2.2 / 7.5 ms', toff='0.12 / 0.5 ms', coff='~150-230 pF (fig. 12, phones2 checker)',
                       hot='Topr -40..105 C'),
}

# --------------------------------------------------------------------------------------------------- models
VT25 = 0.025693
N_LED = 2.05
LED_IS = {'pan': 2.0e-12, 'tlp': 3.2e-12}       # VF(5 mA) 1.141 V (pan), VF(10 mA) 1.167 V (tlp) at 25 C
LED_RS = {'AQW212S': 0.3, 'AQV252G3S': 1.3, 'AQY212G3HS': 1.3, 'TLP4176A': 1.6, 'AQY412S': 0.3}
LED_FAM = {'AQW212S': 'pan', 'AQV252G3S': 'pan', 'AQY212G3HS': 'pan', 'TLP4176A': 'tlp', 'AQY412S': 'pan'}


def led_model(part, corner='typ'):
    """.model card for one LED type and VF corner (typ / max = +0.15 V / min = -0.15 V at 5-10 mA)"""
    dv = {'typ': 0.0, 'max': 0.15, 'min': -0.15}[corner]
    IS = LED_IS[LED_FAM[part]] * math.exp(-dv / (N_LED * VT25))
    return f'.model DL_{part}_{corner} D(IS={IS:.4e} N={N_LED} RS={LED_RS[part]} EG=1.47 XTI=3 CJO=30p)\n'


def nmos_model(name, vth=1.3, kp=0.31, T=25.0):
    """BSS138, level 1, its own temperature (TNOM = T so ngspice does not shift it again)"""
    v = vth - 0.0025 * (T - 25.0)
    k = kp * ((T + 273.15) / 298.15) ** -1.5
    return f'.model {name} NMOS(LEVEL=1 VTO={v:.4f} KP={k:.4f} LAMBDA=0.01 RD=0.15 RS=0.15 TNOM={T})\n'


QMIN_BF = None      # set by q1min_cal()


def q3904_card(name, bf_scale=1.0, is_scale=1.0):
    m = re.search(r'\.model Q3904 NPN\((.*?)\)\n', oc.MODELS, re.S)
    body = m.group(1)
    bf = float(re.search(r'BF=([0-9.]+)', body).group(1))
    body = body.replace(f"BF={bf}", f"BF={bf * bf_scale:.4g}")
    if is_scale != 1.0:
        assert 'IS=6.734f' in body
        body = body.replace('IS=6.734f', f'IS={6.734 * is_scale:.4g}f', 1)
    return f'.model {name} NPN({body})\n'


# --------------------------------------------------------------------------------------------------- running
def run(text, tag, tstop, vecs, tstep='10u', tmax='10u', ic='', options='', timeout=600):
    """one transient with the round-3 validity checks (om_ctrl.run's rules, this item's prefix)"""
    assert 'interp' not in text.lower() and 'linearize' not in text.lower()
    COUNT['runs'] += 1
    base = os.path.join(RAW, f'{PFX}_{tag}_{os.getpid()}')
    out, cir = base + '.txt', base + '.cir'
    deck = f"""* om_opt4hw.py {tag}
{oc.MODELS}
{text}
{('.ic ' + ic) if ic else ''}
.options reltol=1e-4 abstol=1e-12 vntol=1e-6 method=gear itl4=200 {options}
.control
set noaskquit
set wr_singlescale
set numdgt=12
tran {tstep} {tstop} 0 {tmax}
wrdata {out} {' '.join(v if v.startswith(('i(', 'v(')) else f'v({v})' for v in vecs)}
quit
.endc
.end
"""
    open(cir, 'w').write(deck)
    if os.path.exists(out):
        os.unlink(out)
    try:
        r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=timeout)
        log = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        REJECTED.append((tag, 'timeout')); os.path.exists(cir) and os.unlink(cir)
        raise oc.SimError(f'{tag}: timeout')
    low = log.lower()
    bad = [b for b in BAD if b in low]
    if bad or not os.path.exists(out):
        REJECTED.append((tag, ','.join(bad) or 'no output'))
        for f in (out, cir):
            if os.path.exists(f):
                os.unlink(f)
        raise oc.SimError(f'{tag}: {bad or "no output"}\n' + log[-600:])
    d = np.loadtxt(out, ndmin=2)
    os.unlink(out); os.unlink(cir)
    t = d[:, 0]
    tstop_f = float(oc._num(tstop))
    dt = np.diff(t)
    if np.any(dt == 0):
        keep = np.append(dt != 0, True); d, t = d[keep], d[keep, 0]; dt = np.diff(t)
    if not (np.all(dt > 0) and t[-1] >= tstop_f * (1 - 1e-6) and t[0] == 0.0):
        REJECTED.append((tag, f'time vector ends at {t[-1]:.6g}'))
        raise oc.SimError(f'{tag}: bad time vector, ends at {t[-1]}')
    # wrdata writes (t, v) pairs per vector: keep the first time column and every value column
    names = ['t'] + [v[2:-1] if v.startswith('v(') else v for v in vecs]
    cols = [0] + [2 * k + 1 for k in range(len(vecs))]
    if d.shape[1] == len(vecs) + 1:
        cols = list(range(len(vecs) + 1))
    return {k: d[:, c] for k, c in zip(names, cols)}


# ------------------------------------------------------------------------------------------------- the drive
STR_LINE = [('S_main', 4, 1000.0), ('S_cr', 4, 1000.0), ('S_mono', 2, 1300.0)]
R_PH = 1800.0
R_PU, R_B, R_BB, R_G, C_G = 4700.0, 100e3, 100e3, 2.2e6, 47e-9
RG1, RG2 = 1e6, 470e3


def string(name, top, bot, n, R, model, extra=''):
    """R from top, n LEDs (model), to bot; current meter V_<name> at the top"""
    s = f'V_{name} {top} {name}_t 0\nR_{name} {name}_t {name}_0 {R}\n'
    for k in range(n):
        s += f'D_{name}_{k} {name}_{k} {name}_{k + 1 if k < n - 1 else "e"} {model}\n'
    s += f'V_{name}_E {name}_e {bot} 0\n'
    return s


# The phones part (item pmfix, 2026-11-13): round 4 (default) the TLP3555A of section 5 / om_phones3, with its LED card
# (om_phones3.LEDM['TLP']: 1.45 V at 1 mA, 1.64 V at 10 mA; VF corners +0.16 / -0.14 V per LED, the Rev.4.0.A limits
# 1.50 / 1.80 V at 10 mA) and phones3's string resistor 1K69 (R_PH_TLP); round 3 (OM_PM_LEGACY=1) the AQV252G3S on
# 1K8 (R_PH) as before. drive_text(php=..., rph=...) overrides either.
R_PH_TLP = 1690.0
TLP_LED = dict(IS=1.2822e-21, N=1.35, RS=12.18, EG=2.04, XTI=3, CJO='70p', BV=6, IBV='10u')
TLP_DV = {'typ': 0.0, 'max': 0.16, 'min': -0.14}


def ph_part():
    return 'AQV252G3S' if oc.PM_LEGACY else 'TLP3555A'


def tlp_led_model(corner='typ'):
    """.model DL_TLP3555A_<corner>: om_phones3's DLED_TLP card, its VF moved by TLP_DV at every current"""
    q = dict(TLP_LED)
    q['IS'] = TLP_LED['IS'] * math.exp(-TLP_DV[corner] / (TLP_LED['N'] * VT25))
    return f".model DL_TLP3555A_{corner} D({' '.join(f'{k}={v:.5g}' if isinstance(v, float) else f'{k}={v}' for k, v in q.items())})\n"


def drive_text(var, T=25.0, qg=True, q1='typ', qgv=1.3, qgk=0.31, ledc='typ', bpart='TLP4176A', php=None,
               coils_L=1.0, bbm=None, isnk='16m', q1is=1.0, rph=None):
    """var: c1 / c2 / c3 / built; returns (text, string names on RLY_DRV, string names on Y, relay names). php: the
    phones PhotoMOS (None = ph_part()), rph: its string resistor (None = 1K69 for the TLP3555A, R_PH 1K8 otherwise)"""
    php = php or ph_part()
    rph = rph or (R_PH_TLP if php == 'TLP3555A' else R_PH)
    coils = []
    if var == 'c2':
        coils = [dict(name=f'K{k}', L=coils_L, T=T) for k in range(1, 6)]
    elif var == 'built':
        coils = [dict(name=f'K{k}', L=coils_L, T=T) for k in range(1, 7)]
    ctrl, names = oc.control(coils=coils, isnk=isnk)
    q1m = {'typ': 'Q3904', 'min': 'Q3904MIN', 'leak': 'Q3904LK'}[q1]
    old = 'Q1 rly_drv rly_b 0 Q3904'
    assert ctrl.count(old) == 1
    if qg:
        new = (f'VIC rly_drv q1c 0\nVIB rly_b q1b 0\nQ1 q1c q1b q1e {q1m}\nMQG q1e qgg 0 0 NQG W=1 L=1\n'
               f'CQGGS qgg 0 27p\nCQGGD qgg q1e 6p\nRG1 rail_ok qgg {RG1:g}\nRG2 qgg 0 {RG2:g}\n')
    else:
        new = f'VIC rly_drv q1c 0\nVIB rly_b q1b 0\nQ1 q1c q1b 0 {q1m}\n'
    ctrl = ctrl.replace(old, new)
    t = ctrl + nmos_model('NQG', qgv, qgk, T) + q3904_card('Q3904MIN', QMIN_BF or 1.0) + q3904_card('Q3904LK', 1.0, q1is)
    for p in {'AQW212S', 'TLP4176A', 'AQY412S', php} - {'TLP3555A'}:
        for c in ('typ', 'max', 'min'):
            t += led_model(p, c)
    if php == 'TLP3555A':
        t += ''.join(tlp_led_model(c) for c in ('typ', 'max', 'min'))
    on_drv, on_y = [], []
    # phones string (phones3's interface)
    t += (f'V_S_ph vbusp S_ph_t 0\nR_S_ph S_ph_t ph_led {rph}\nD_S_ph_0 ph_led ph_m DL_{php}_{ledc}\n'
          f'D_S_ph_1 ph_m ph_k DL_{php}_{ledc}\nDAP ph_k ph_led D1N4148\nDSER ph_k S_ph_e D1N4148\n'
          f'V_S_ph_E S_ph_e rly_drv 0\n')
    on_drv.append('S_ph')
    if var in ('c1',):
        for nm, n, R in STR_LINE:
            t += string(nm, 'vbusp', 'rly_drv', n, R, f'DL_AQW212S_{ledc}'); on_drv.append(nm)
    if var in ('c2', 'c3'):
        for nm, n, R in STR_LINE:
            t += string(nm, 'vbusp', 'y', n, R, f'DL_AQW212S_{ledc}'); on_y.append(nm)
        if var == 'c3':
            for nm, n, R in STR_LINE:
                t += string(nm + 'B', 'vbusp', 'rly_drv', n, R, f'DL_{bpart}_{ledc}'); on_drv.append(nm + 'B')
        b = dict(rpu=R_PU, rb=R_B, rbb=R_BB, rg=R_G, cg=C_G, q2v=qgv, q2k=qgk)
        b.update(bbm or {})
        t += (f"* bbm: Q2 (A strings' return), gate RC from VREF6, Q_r empties C_g while RLY_DRV is high\n"
              f"RPU vbusp rly_drv {b['rpu']:g}\nVQ2 y y2 0\nMQ2 y2 g2 0 0 NQ2 W=1 L=1\nCQ2GS g2 0 27p\nCQ2GD g2 y2 6p\n"
              f"RGQ vref6 g2 {b['rg']:g}\nCGQ g2 0 {b['cg']:g}\nQR g2 qrb 0 Q3904\nRBQ rly_drv qrb {b['rb']:g}\n"
              f"RBBQ qrb 0 {b['rbb']:g}\n" + nmos_model('NQ2', b['q2v'], b['q2k'], T))
    return t, on_drv, on_y, names


def ic_text(names, mt=oc.MT60, g2=None, energised=True):
    s = f'v(mute_t)={mt:.6f} ' + ' '.join(oc.g6k_ic(n, energised) for n in names)
    if g2 is not None:
        s += f' v(g2)={g2}'
    return s


# --------------------------------------------------------------------------- (0) Q1 'min' calibration (hFE 60 @ 50 mA)
def hfe_at(bf_scale, ic=50e-3, vce=1.0):
    txt = (q3904_card('QX', bf_scale) + f'VC c 0 {vce}\nIB 0 b 1u\nQ1 c b 0 QX\n')
    # find IB by a short transient ramp of the base current and interpolate IC = ic
    txt = (q3904_card('QX', bf_scale) + f'VC c 0 {vce}\nIB 0 b PWL(0 0 1m 5m)\nVM c c2 0\nQ1 c2 b 0 QX\n')
    d = run(txt, f'hfe_{bf_scale:.3f}', 1e-3, ['i(VM)', 'b'], tstep='1u', tmax='1u')
    t, icv = d['t'], d['i(VM)']
    ib = t / 1e-3 * 5e-3
    k = np.searchsorted(icv, ic)
    k = min(max(k, 1), len(t) - 1)
    ibx = np.interp(ic, icv[:k + 1], ib[:k + 1])
    return ic / ibx


def q1min_cal():
    global QMIN_BF
    h0 = hfe_at(1.0)
    lo, hi = 0.01, 1.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if hfe_at(mid) > 60:
            hi = mid
        else:
            lo = mid
    QMIN_BF = (lo + hi) / 2
    return h0, QMIN_BF, hfe_at(QMIN_BF), hfe_at(QMIN_BF, ic=100e-3), hfe_at(1.0, ic=100e-3)


# --------------------------------------------------------------------------------------- (a1) hand string table
VF_TYP = {   # VF (V) per LED at about the string current, typ, by temperature (AQW21xS fig. 7, 5-20 mA lines)
    0: 1.18, 25: 1.15, 70: 1.09, 85: 1.07}
VD_SER = {0: 0.74, 25: 0.70, 70: 0.61, 85: 0.58}     # 1N4148 / BAS16 at ~8 mA (om_ctrl D1N4148 card, -2 mV/C)


def hand_strings():
    rows = []
    for bus in (13.6, 17.0, 19.1, 19.7):
        for T in (0, 25, 70, 85):
            for corner, dv in (('max', 0.15), ('typ', 0.0), ('min', -0.15)):
                vf = VF_TYP[T] + dv
                vsw = 0.15 if corner == 'max' else 0.06          # Q1 VCE(sat) + QG VDS (SPICE (a2) range)
                r = dict(bus=bus, T=T, corner=corner)
                for nm, n, R in STR_LINE:
                    i = max(0.0, (bus - n * vf - vsw) / R)
                    r[nm] = i; r[nm + '_P'] = i * i * R
                ip = max(0.0, (bus - 2 * vf - VD_SER[T] - vsw) / R_PH)
                r['S_ph'] = ip; r['S_ph_P'] = ip * ip * R_PH
                r['S_ph_Pshunt'] = bus ** 2 / R_PH
                r['coil'] = (bus - 0.06) / (560 + 1315 * (1 + 0.00393 * (T - 23)))
                rows.append(r)
    return rows


def erj_p06_rating(T):
    """Panasonic ERJ-P06 (0805 anti-surge thick film): 0.5 W at 70 C, linear to 0 at 155 C"""
    return 0.5 if T <= 70 else 0.5 * (155 - T) / 85.0


def rt0805_rating(T):
    """Yageo RT0805 (thin film, the 560R / 680R lines today): 0.125 W at 70 C, linear to 0 at 155 C"""
    return 0.125 if T <= 70 else 0.125 * (155 - T) / 85.0


def print_hand(rows):
    print('=== (a1) LED STRINGS, hand calculation (VF per LED from AQW21xS fig. 7 at ~5-20 mA: 1.18 / 1.15 / 1.09 / 1.07 V at\n'
          '    0 / 25 / 70 / 85 C typ; corners +/-0.15 V = ESTIMATE for Panasonic, TLP4176A datasheet 1.0 / 1.3 V at 10 mA; series\n'
          '    diode 1N4148 card; Q1 VCE(sat) + QG VDS 0.06 V (typ) / 0.15 V (max corner), the SPICE range of (a2)). mA; P in mW.')
    print('    strings: S_main = main L + main R (4 LEDs, 1K0), S_cr = C/R L + C/R R (4 LEDs, 1K0), S_mono (2 LEDs, 1K3), '
          'S_ph (phones, 2 LEDs + diode, 1K8)')
    print('    +VBUS  T C  VF   | S_main  S_cr  S_mono  S_ph | P(1K0) P(1K3) P(1K8) P(1K8, detector shunt on) | coil (as built)')
    for r in rows:
        if r['corner'] == 'typ' or (r['corner'] == 'max' and r['bus'] == 13.6) or (r['corner'] == 'min' and r['bus'] >= 19.1):
            print(f"    {r['bus']:5.1f} {r['T']:4d} {r['corner']:4s} | {r['S_main'] * 1e3:6.2f} {r['S_cr'] * 1e3:6.2f} {r['S_mono'] * 1e3:6.2f} "
                  f"{r['S_ph'] * 1e3:6.2f} | {r['S_main_P'] * 1e3:6.0f} {r['S_mono_P'] * 1e3:6.0f} {r['S_ph_P'] * 1e3:6.0f} "
                  f"{r['S_ph_Pshunt'] * 1e3:6.0f} | {r['coil'] * 1e3:5.2f}")
    worst = max(rows, key=lambda r: r['S_main_P'])
    wph = max(r['S_ph_Pshunt'] for r in rows)
    print(f"    worst string resistor {worst['S_main_P'] * 1e3:.0f} mW ({worst['bus']} V, {worst['T']} C, VF {worst['corner']}); "
          f"R_ph with the detector shunt on {wph * 1e3:.0f} mW at 19.7 V.")
    print(f"    ratings at 85 C: ERJ-P06 (0805, 0.5 W at 70 C) {erj_p06_rating(85) * 1e3:.0f} mW; Yageo RT0805 (0805 thin film, "
          f"today's 560R / 680R lines) {rt0805_rating(85) * 1e3:.0f} mW; 1206 RT1206 0.25 W -> {0.25 * 70 / 85 * 1e3:.0f} mW.")
    lo = [r for r in rows if r['bus'] == 13.6 and r['corner'] == 'max']
    print('    minimum string current at the RAIL_OK threshold (13.6 V, VF max): ' +
          ', '.join(f"{r['T']} C: main {r['S_main'] * 1e3:.2f} / mono {r['S_mono'] * 1e3:.2f} / ph {r['S_ph'] * 1e3:.2f} mA" for r in lo))
    hi = [r for r in rows if r['bus'] == 19.7 and r['corner'] == 'min']
    print('    maximum string current at the 19.7 V fault peak (VF min): ' +
          ', '.join(f"{r['T']} C: main {r['S_main'] * 1e3:.2f} / mono {r['S_mono'] * 1e3:.2f} / ph {r['S_ph'] * 1e3:.2f} mA" for r in hi))
    print()


# ------------------------------------------------------------------------- (a2) Q1, QG, strings at transistor level
def _steady(var, bus, T, q1, qgv, qgk, ledc, bpart='TLP4176A', qg=True):
    t, on_drv, on_y, names = drive_text(var, T=T, qg=qg, q1=q1, qgv=qgv, qgk=qgk, ledc=ledc, bpart=bpart)
    src = f'VBP vbusp 0 {bus}\nVBN vbusn 0 -17\n'
    allstr = on_drv + on_y
    vecs = ['rail_ok', 'mute_go', 'rly_b', 'rly_drv', 'q1c', 'vref6'] + (['q1e', 'qgg'] if qg else []) + \
           ['i(VIC)', 'i(VIB)'] + [f'i(V_{s})' for s in allstr] + (['g2', 'y', 'i(VQ2)'] if on_y else [])
    if var in ('c2', 'built'):
        vecs += [f'{n.lower()}_sno' for n in names[:1]]
    d = run(src + t, f'st_{var}_{bus}_{T}_{q1}_{qgv}_{ledc}', 4e-3, vecs, tstep='10u', tmax='20u',
            ic=ic_text(names, g2=6.2 if on_y else None), options=f'temp={T}')
    e = {k: float(v[-1]) for k, v in d.items()}
    r = dict(var=var, bus=bus, T=T, q1=q1, qgv=qgv, qgk=qgk, ledc=ledc, ic=e['i(VIC)'], ib=e['i(VIB)'],
             vce=e['q1c'] - (e['q1e'] if qg else 0.0), vds=(e['q1e'] if qg else 0.0), rok=e['rail_ok'], go=e['mute_go'],
             strings={s: e[f'i(V_{s})'] for s in allstr})
    if on_y:
        r['iq2'] = e['i(VQ2)']; r['vy'] = e['y']; r['g2'] = e['g2']
    return r


def q1_table():
    rows = []
    for var in ('c1', 'c2', 'c3'):
        for bus in (13.6, 17.0, 19.7):
            for T in (0, 25, 85):
                for q1, qgv, qgk, ledc in (('typ', 1.3, 0.31, 'typ'), ('min', 1.5, 0.056, 'max' if bus == 13.6 else 'typ')):
                    try:
                        rows.append(_steady(var, bus, T, q1, qgv, qgk, ledc))
                    except oc.SimError as ex:
                        rows.append(dict(var=var, bus=bus, T=T, q1=q1, err=str(ex)[:120]))
    return rows


def print_q1(rows, cal):
    h0, s, h50, h100, h100typ = cal
    print('=== (a2) Q1 / QG / STRINGS AT TRANSISTOR LEVEL: om_ctrl.control() (base network as built: R58 / R59 / R240 4K7,\n'
          '    D10 + R60, D11) with QG (BSS138, gate 1M / 470K from RAIL_OK) in Q1\'s emitter; steady play state (MUTE_T 60 s\n'
          '    state, relays energised), stiff bus. Q1 "typ" = sim/mute.cir\'s MMBT3904 card (hFE at 50 mA / 1 V = '
          f'{h0:.0f}); "min" = BF x {s:.3f}\n'
          f'    -> hFE {h50:.1f} at 50 mA (datasheet min 60) and {h100:.1f} at 100 mA (datasheet min 30; typ card {h100typ:.0f}); '
          '"min" rows also take QG at VGS(th) 1.5 V /\n'
          '    RDS(on) 6 ohm at 4.5 V (KP 0.056) and, at 13.6 V, the LEDs at VF max. Currents mA, voltages V.')
    print('    var  +VBUS  T  corner | Q1 IC   IB   forced beta  VCE    QG VDS | strings on RLY_DRV (mA) | on Q2 (A strings; c2/c3) mA, Q2 VDS')
    for r in rows:
        if 'err' in r:
            print(f"    {r['var']} {r['bus']} {r['T']} {r['q1']}: run failed {r['err']}"); continue
        st = ' '.join(f"{k}={v * 1e3:.2f}" for k, v in r['strings'].items() if not (r['var'] in ('c2', 'c3') and k in ('S_main', 'S_cr', 'S_mono')))
        sy = ''
        if 'iq2' in r:
            sy = ' '.join(f"{k}={r['strings'][k] * 1e3:.2f}" for k in ('S_main', 'S_cr', 'S_mono')) + f" | Q2 {r['iq2'] * 1e3:.1f} mA, VDS {r['vy']:.3f}"
        print(f"    {r['var']:4s} {r['bus']:5.1f} {r['T']:3d} {r['q1']:4s} | {r['ic'] * 1e3:6.2f} {r['ib'] * 1e3:5.3f} "
              f"{r['ic'] / max(r['ib'], 1e-9):6.1f} {r['vce']:7.4f} {r['vds']:7.4f} | {st} | {sy}")
    print()


# ---------------------------------------------------------------------------------------- (b) RV9b: -V lost, leakage
def _rv9b(var, T, qg, isx=1.0, isnk='16m'):
    t, on_drv, on_y, names = drive_text(var, T=T, qg=qg, q1='leak' if isx != 1.0 else 'typ', isnk=isnk, q1is=isx)
    z = oc.bus_event('lrs_b')
    tstop = float(z['t'][-1] - z['t'][0])
    allstr = on_drv + on_y
    vecs = ['rail_ok', 'mute_go', 'rly_b', 'rly_drv', 'vlp', 'vln', 'vbusp', 'vbusn', 'i(VIC)'] + [f'i(V_{s})' for s in allstr]
    if qg:
        vecs += ['qgg']
    if on_y:
        vecs += ['g2', 'i(VQ2)']
    d = run(oc.bus_pwl('lrs_b') + t, f'rv9b_{var}_{T}_{qg}_{isx}_{isnk}', tstop, vecs, tstep='20u', tmax='50u',
            ic=ic_text(names, g2=6.2 if on_y else None), options=f'temp={T}')
    m = d['t'] >= d['t'][-1] - 0.02           # the last 20 ms (one LRS stopped ~0.3 s ago; -VL near +0.3 V)
    e = {k: float(np.mean(v[m])) for k, v in d.items()}
    return dict(var=var, T=T, qg=qg, isx=isx, isnk=isnk, rok=e['rail_ok'], go=e['mute_go'], rlyb=e['rly_b'], vln=e['vln'],
                vbusn=e['vbusn'], ic=e['i(VIC)'], qgg=e.get('qgg'), strings={s: e[f'i(V_{s})'] for s in allstr},
                g2=e.get('g2'), iq2=e.get('i(VQ2)'))


def rv9b_table():
    rows = []
    for var in ('c1', 'c3', 'c2'):
        for qg in (False, True):
            for T, isx, isnk in ((25, 1.0, '16m'), (85, 1.0, '16m'), (85, 1.0, '6m'), (85, 3.0, '6m')):
                if var == 'c2' and isx != 1.0:
                    continue
                try:
                    rows.append(_rv9b(var, T, qg, isx, isnk))
                except oc.SimError as ex:
                    rows.append(dict(var=var, T=T, qg=qg, isx=isx, isnk=isnk, err=str(ex)[:120]))
    return rows


def vbe_ds(T, ic):
    """MMBT3904 VBE(on) at VCE 1 V, typical, onsemi MMBT3904LT1/D Rev. 15 fig. 19 read by eye: 25 C 0.62 V at 0.1 mA,
    0.665 V at 1 mA; 150 C 0.31 / 0.39 V; straight lines in T between 25 and 150 C (ESTIMATE)"""
    a25, b25 = 0.62, 0.665
    a150, b150 = 0.31, 0.39
    f = (T - 25) / 125.0
    a, b = a25 + (a150 - a25) * f, b25 + (b150 - b25) * f
    slope = max(b - a, 0.06 * (T + 273.15) / 298.15)      # mV / decade, >= the ideal-diode slope
    return a + slope * math.log10(ic / 1e-4)


def ic_ds(T, vbe):
    """inverse of vbe_ds: collector current at a given VBE (typical part, ESTIMATE below 0.1 mA)"""
    lo, hi = 1e-12, 1e-1
    for _ in range(80):
        mid = math.sqrt(lo * hi)
        if vbe_ds(T, mid) > vbe:
            hi = mid
        else:
            lo = mid
    return math.sqrt(lo * hi)


def qg_leak(T, vgs):
    """BSS138 off-state drain current with the gate at vgs (hand ESTIMATE): IDSS (0.5 uA max at 25 C, 5 uA at 125 C,
    onsemi BSS138, log-interpolated) + subthreshold from VGS(th) min 0.8 V at 1 mA, -2.5 mV/C, 1.5 kT/q per e-fold"""
    idss = 0.5e-6 * 10 ** ((T - 25) / 100.0)
    vth = 0.8 - 0.0025 * (T - 25)
    s = 1.5 * 8.617e-5 * (T + 273.15) * math.log(10)
    return idss + 1e-3 * 10 ** (-(vth - vgs) / s)


def print_rv9b(rows):
    print('=== (b) RV9b: -V LOST WITH THE OUTPUTS PLAYING (one LRS stops: om_ctrl\'s cached lrs_b bus, the -V unit off at\n'
          '    5 ms, +VBUS stays ~16.7 V, -VBUS ends at ~+0.3 V; component-level control, end state = mean of the last 20 ms\n'
          '    of the 0.3 s window, MUTE_GO and RAIL_OK logically low). Q1 at its SPICE card (IS x1; "IS x3" = a leakier\n'
          '    part); LEDs as diodes, so the strings share the leakage by their own exponential I-V. uA per string.')
    print('    "sink 6m" = the LM393B at its minimum sink (om_ctrl CMP isnk 6 mA): a higher V_OL, so RLY_B sits higher (the spec\'s\n'
          '    0.18-0.5 V range is its V_OL corner).')
    print('    var  QG   T  IS  sink | RAIL_OK MUTE_GO RLY_B  -VBUS | Q1 IC uA | strings (uA)')
    for r in rows:
        if 'err' in r:
            print(f"    {r['var']} qg={r['qg']} {r['T']} x{r['isx']} {r['isnk']}: run failed {r['err']}"); continue
        st = ' '.join(f"{k}={v * 1e6:.3f}" for k, v in r['strings'].items())
        ex = f" | Q2 {r['iq2'] * 1e6:.3f} uA, G2 {r['g2']:.3f} V" if r.get('iq2') is not None else ''
        print(f"    {r['var']:4s} {'yes' if r['qg'] else 'no ':3s} {r['T']:3d} x{r['isx']:.0f} {r['isnk']:4s} | {r['rok']:6.3f} {r['go']:6.3f} "
              f"{r['rlyb']:6.3f} {r['vbusn']:6.3f} | {r['ic'] * 1e6:9.3f} | {st}{ex}")
    print('    Datasheet view of the same base voltage (MMBT3904LT1/D Rev. 15 fig. 19, typical VBE(on), extrapolated below 0.1 mA:\n'
          '    ESTIMATE; ICEX 50 nA max applies only with the base reverse-biased by 3 V, not here):')
    for T in (25, 50, 70, 85):
        print(f"      {T:3d} C: IC at VBE 0.18 / 0.40 / 0.45 / 0.50 V = " +
              ' / '.join(f'{ic_ds(T, v) * 1e6:.3g}' for v in (0.18, 0.40, 0.45, 0.50)) + ' uA')
    print('    With QG, its gate sits at 0.32 x RAIL_OK low (<= 0.9 V) = <= 0.29 V; BSS138 off-state current (hand ESTIMATE:\n'
          '    IDSS 0.5 uA max 25 C / 5 uA 125 C, log-interpolated, + subthreshold from VGS(th) 0.8 V min, -2.5 mV/C):')
    for T in (25, 70, 85):
        print(f"      {T:3d} C: {qg_leak(T, 0.29) * 1e6:.2f} uA at VGS 0.29 V, {qg_leak(T, 0.0) * 1e6:.2f} uA at 0 V")
    print('    Thresholds (into ONE string, the worst split): AQW212S A turn-off >= 0.4 mA min (25 C; ASCTB141E p.2, typ rises\n'
          '    with T, fig. 6); TLP4176A B return IFT >= 0.1 mA min (25 C only, Rev.3.0.A p.3; IFC typ x1.6 at 85 C, fig. 12.6);\n'
          '    AQY412S: not read (ASCTB140E not on disk); AQV252G3S IFoff >= 0.2 mA min; AQY212G3HS IFoff >= 0.2 mA min\n'
          '    (ASCTB133E 202602 p.2).')
    print()


# ------------------------------------------------------------------------------------- (a3) timing: dips, crowbar, up
def pm_state(t, IF, part, corner='typ', T=25.0, start_lit=True, IFn=None):
    """the PhotoMOS output state per sample (1 = conducting) on a sampled LED current. Round 4 (default, item pmfix):
    om_ctrl.pm_track(), i.e. the SPICE element's own thresholds, timers and output edge at T and the corner (typ / max /
    min / fon). Round 3 (OM_PM_LEGACY=1): _pm_state_r3, unchanged."""
    if oc.PM_LEGACY:
        return _pm_state_r3(t, IF, part, corner, T, start_lit, IFn)
    return oc.pm_track(t, IF, part, corner, T, IFn, start_lit=start_lit)


def _pm_state_r3(t, IF, part, corner='typ', T=25.0, start_lit=True, IFn=None):
    """om_ctrl.pm_track's state machine with a settable start; returns 1 = output conducting"""
    p = oc.PM[part]
    on_th, off_th = (p['ifon'], p['ifoff']) if corner == 'typ' else (3e-3, 0.1e-3 if part == 'TLP4176A' else 0.4e-3)
    toff = oc.pm_times(part, IFn or p['iref'], T, corner)[1]
    h = 1 if start_lit else 0
    x = h
    u, w = (0.0, 1.0) if start_lit else (0.0, 1.0)
    out = np.empty(len(t))
    for k in range(len(t)):
        dt = t[k] - t[k - 1] if k else 0.0
        if IF[k] > on_th: h = 1
        elif IF[k] < off_th: h = 0
        if h:
            w = 0.0; u += dt / oc.pm_times(part, max(IF[k], 1e-4), T, corner)[0]
            if u >= 1: x = 1
        else:
            u = 0.0; w += dt / toff
            if w >= 1: x = 0
        out[k] = x if p['form'] == 'A' else 1 - x
    return out


def ivs(t, cond, t0):
    return [(round((a - t0) * 1e3, 2), None if b is None else round((b - t0) * 1e3, 2)) for a, b in oc.intervals(t, cond)]


def fiv(iv):
    return ','.join(f"{a:.2f}-{'end' if b is None else f'{b:.2f}'}" for a, b in iv) or '-'


def _timing(var, ev, T=25.0, qg=True, corners=('typ', 'max'), mt=oc.MT60, qgv=1.3, coilsL=1.0, bpart='TLP4176A'):
    t, on_drv, on_y, names = drive_text(var, T=T, qg=qg, qgv=qgv, bpart=bpart, coils_L=coilsL)
    if ev.startswith('dip'):
        _, rail, ms = ev.split('_')
        ms = float(ms)
        src = oc.dip_src(rail, 12.0 if rail == 'p' else -12.0, ms)
        t0, tstop = oc.T_DIP, oc.T_DIP + ms * 1e-3 + 45e-3
        g2 = 6.2
        ic = ic_text(names, mt=mt, g2=g2 if on_y else None)
    elif ev == 'up':
        # un-mute at power-up: MUTE_T 10 mV under VREF6 (it reaches VREF6 in ~4-5 ms), C_g empty, coils at rest
        src = 'VBP vbusp 0 17\nVBN vbusn 0 -17\n'
        t0, tstop = 0.0, 0.08
        ic = ic_text(names, mt=6.18, g2=0.0 if on_y else None, energised=False)
    else:
        z = oc.bus_event(ev)
        src = oc.bus_pwl(ev)
        t0 = float(z['t_ev']) - float(z['t'][0])
        tstop = t0 + 0.06
        ic = ic_text(names, mt=mt, g2=6.2 if on_y else None)
    vecs = ['rail_ok', 'mute_go', 'rly_drv', 'vbusp', 'vbusn'] + [f'i(V_{s})' for s in on_drv + on_y]
    if on_y:
        vecs += ['g2']
    if var == 'c2':
        vecs += ['k1_snc', 'k1_sno']
    d = run(src + t, f'tm_{var}_{ev}_{T}_{qg}_{qgv}', tstop, vecs, tstep='5u', tmax='10u', ic=ic, options=f'temp={T}')
    tt = d['t']
    start_lit = ev != 'up'
    r = dict(var=var, ev=ev, T=T, qg=qg, qgv=qgv, t0=t0)
    r['rok'] = ivs(tt, d['rail_ok'] < 1.0, t0)
    r['drv_off'] = ivs(tt, d['rly_drv'] > 0.5 * np.maximum(d['vbusp'], 1.0), t0)
    for c in corners:
        A = pm_state(tt, d['i(V_S_main)'], 'AQW212S', c, T, start_lit)
        r[('A', c)] = ivs(tt, A > 0.5, t0)                       # A conducting
        P = pm_state(tt, d['i(V_S_ph)'], ph_part(), c, T, start_lit)
        r[('P', c)] = ivs(tt, P > 0.5, t0)
        if var == 'c3':
            for bp in ('TLP4176A', 'AQY412S'):
                B = pm_state(tt, d['i(V_S_mainB)'], bp, c, T, start_lit)
                r[(bp, c)] = ivs(tt, B > 0.5, t0)                # B conducting = line shorted
                ov = (A > 0.5) & (B > 0.5)
                r[('ov', bp, c)] = ivs(tt, ov, t0)
        if var == 'c2':
            nc = d['k1_snc'] > 0.5
            r[('ov', 'NC', c)] = ivs(tt, (A > 0.5) & nc, t0)
    if var == 'c2':
        r['NC'] = ivs(tt, d['k1_snc'] > 0.5, t0)
    if on_y:
        r['g2max_after'] = float(d['g2'][tt > t0 + 0.2e-3].max()) if np.any(tt > t0 + 0.2e-3) else None
    r['imin_main'] = float(d['i(V_S_main)'].max())
    return r


DIPS = ['dip_p_0.2', 'dip_p_0.5', 'dip_p_1', 'dip_p_2', 'dip_p_3', 'dip_p_5', 'dip_p_10',
        'dip_n_0.5', 'dip_n_2', 'dip_n_4', 'dip_n_10']


def timing_table():
    rows = []
    jobs = []
    for var in ('c1', 'c2', 'c3'):
        jobs += [(var, 'up', 25.0, True, 1.3), (var, 'up', 85.0, True, 0.8)]
        jobs += [(var, 'crow_n', 25.0, True, 1.3), (var, 'crow_n', 25.0, False, 1.3), (var, 'crow_p', 25.0, True, 1.3),
                 (var, 'lrs_b', 25.0, True, 1.3), (var, 'open_p_10', 25.0, True, 1.3)]
        jobs += [(var, ev, 25.0, True, 0.8) for ev in DIPS]
    for var, ev, T, qg, qgv in jobs:
        try:
            rows.append(_timing(var, ev, T=T, qg=qg, qgv=qgv))
        except oc.SimError as ex:
            rows.append(dict(var=var, ev=ev, T=T, qg=qg, qgv=qgv, err=str(ex)[:150]))
    return rows


def print_timing(rows):
    print('=== (a3) THE DRIVE IN TIME (component-level control as built + QG + this drive; no programme; ms after the event:\n'
          '    the dip start / the SCR firing / the -V unit stopping / the J1 opening; "up" = from MUTE_T 10 mV under VREF6 with\n'
          '    C_g empty). PhotoMOS states from the simulated LED currents of main L\'s string (A: AQW212S; B: TLP4176A or\n'
          '    AQY412S; phones: AQV252G3S on S_ph) through om_ctrl.PM\'s state machine, corner typ / max (max: operate 3 mA,\n'
          '    turn-off 0.4 mA (0.1 mA TLP4176A), maximum times). "A on" = intervals in which A conducts. Overlap = A conducting\n'
          '    while the line shunt (B, or K1\'s NC in c2) conducts: must be "-". Dips at the 60 s timer state, one rail to\n'
          '    +/-12 V (20 us edges); bbm rows with Q2 at VGS(th) 0.8 V (the shortest delay); up rows at 25 C / Vth 1.3 V and\n'
          '    85 C / Vth 0.8 V.')
    for r in rows:
        if 'err' in r:
            print(f"    {r['var']} {r['ev']} T{r['T']} qg={r['qg']}: run failed {r['err']}"); continue
        head = f"    {r['var']:3s} {r['ev']:10s} {'QG' if r['qg'] else 'noQG'} T{r['T']:.0f} Vth{r['qgv']}"
        s = f"{head}: RAIL_OK low {fiv(r['rok'])}; drive off {fiv(r['drv_off'])}; A on typ {fiv(r[('A', 'typ')])} / max {fiv(r[('A', 'max')])}"
        s += f"; phones on typ {fiv(r[('P', 'typ')])} / max {fiv(r[('P', 'max')])}"
        if r['var'] == 'c3':
            for bp in ('TLP4176A', 'AQY412S'):
                s += f"; {bp} closed typ {fiv(r[(bp, 'typ')])} / max {fiv(r[(bp, 'max')])}; overlap typ {fiv(r[('ov', bp, 'typ')])} / max {fiv(r[('ov', bp, 'max')])}"
        if r['var'] == 'c2':
            s += f"; K1 NC closed {fiv(r['NC'])}; overlap typ {fiv(r[('ov', 'NC', 'typ')])} / max {fiv(r[('ov', 'NC', 'max')])}"
        print(s)
    print()




# ------------------------------------------------------------------------------------------ (c) placement, (d) BOM
SCR = os.environ.get('OM_SCRATCH', os.path.join(HERE, 'raw', 'opt4hw'))     # the placement probe's scratch folder (not in the repository)


def print_place():
    print('=== (c) PLACEMENT PROBES (scratch allocator ' + SCR + '/pcb/alloc.py, KiCad 10 Python, on a copy of\n'
          '    boards/master/master.kicad_pcb = HEAD; freespot.py\'s rules + place_master.py\'s keep-outs; nothing saved). Footprints:\n'
          '    scratch ' + SCR + '/fp/opt4hw.pretty: AQW212S SOP8 (pads 0.8 x 1.2 on a 6.0 mm row, P2.54: INFERRED from\n'
          '    Panasonic\'s SOP4 pad, ASCTB133E 202602 p.5; courtyard 7.7 x 9.87), AQV252G3S SOP6 (0.8 x 1.2 on 6.0, phones2\'s\n'
          '    ASCTB388E reading; 7.7 x 6.8), one SOP4 land for TLP4176A + AQY412S (0.8 x 1.85 on 6.25: covers Toshiba 11-5H1S and\n'
          '    Panasonic SOP4; 8.6 x 4.8); KiCad SO-4_4.4x4.3mm_P2.54mm for AQY212G3HS (its pads = ASCTB133E\'s). Switches: the spot\n'
          '    (within 40 mm) whose output pads are closest to their nets (mm from each pad to the nearest board pad of its net;\n'
          '    "relays excluded" = K1-K6 and their 560R / 1N4148 excluded from the board, their pads kept as the reference points\n'
          '    of the as-built routes). Other parts: the nearest free spot to the anchor. Order: A2 first, then A1, A3-A5, phones,\n'
          '    B, resistors, QG, bbm.')
    for tag, title in (('c1', 'c1 (relays excluded from the board; phones AQV252G3S SOP6)'),
                       ('c1_aqy', 'c1 with phones AQY212G3HS (SOP4) - phones lines only'),
                       ('c3', 'c3 (relays excluded; B = SOP4 land; bbm)'),
                       ('c2', 'c2 (K1-K5 fitted as shunts, K6 + R137 + D22 excluded; the Sense distance measured without the relay\'s NO pad)')):
        f = os.path.join(SCR, 'pcb', f'alloc_{tag}.log')
        print(f'  -- {title}')
        if not os.path.exists(f):
            print('     (log not found)'); continue
        for line in open(f):
            if 'stdpbase' in line or not line.strip():
                continue
            if tag == 'c1_aqy' and not line.startswith('UPH'):
                continue
            print('     ' + line.rstrip())
    print()


BOM = [   # Digi-Key product pages read 2026-11-13 (WebFetch); Mouser not reachable (two time-outs): no Mouser figures
    ('AQW212S', 'Panasonic', '255-4191-5-ND', 'Active', '720', '5.83 / 5.196 / 4.6282', '34 wk', '8-SOP 4.40 mm'),
    ('TLP4176A(TP,F', 'Toshiba', '264-TLP4176A(TP,FCT-ND', 'Active', '0 (backorder; "2,500 expected 01-Feb-2027")', '1.93 / 1.719 / 1.5315', '14 wk', '4-SOP'),
    ('TLP4176A(F', 'Toshiba', '264-TLP4176A(F-ND', '-', '0', '1.93', '-', '4-SOP'),
    ('AQY412S', 'Panasonic', '255-2697-ND', 'Active', '6,809', '5.50 / 4.899 / 4.3635', '28 wk', '4-SOP'),
    ('AQV252G3S', 'Panasonic', 'AQV252G3S-ND', 'Active', '145 (tube)', '11.46 / 10.205 / 9.2205 (75)', '23 wk', '6-SOP 4.40 mm'),
    ('AQV252G3SX', 'Panasonic', '255-5745-2-ND', '-', '2,221', '10.81 (1)', '-', '6-SOP, reel'),
    ('AQY212G3HS', 'Panasonic', '255-AQY212G3HS-ND', 'Active', '258', '9.29 / 8.277 / 7.3717', '23 wk', '4-SOP'),
    ('TLP3555A(TP1,F / (F', 'Toshiba', '-', 'Active', '1,519 / 1,474', '3.58 / 3.38 (1)', '-', '4-SMD 7.62 mm / 4-DIP'),
    ('BSS138', 'onsemi', '-', 'Active', '694,436', '0.33 (1), 0.06181 (3000)', '-', 'SOT-23-3'),
    ('BSS138LT1G', 'onsemi', '-', 'Active', '680,902', '0.35 (1)', '-', 'SOT-23-3'),
    ('G6K-2F-Y DC12', 'Aratas (Omron)', '(Z129-ND per spec)', '-', 'not shown', '5.05', '26 wk (spec section 8)', 'SMD'),
]


def print_bom():
    print('=== (d) PARTS, STOCK, PRICE (Digi-Key product / search pages read 2026-11-13; USD at qty 1 / 10 / 100 as shown;\n'
          '    Mouser: both fetches timed out, nothing read)')
    print('    MPN | maker | Digi-Key PN | status | stock | price 1 / 10 / 100 | lead | package')
    for r in BOM:
        print('    ' + ' | '.join(r))
    g6k, aqw, tlp, aqy4, aqv, aqyh, tlp35 = 5.05, 5.196, 1.719, 4.899, 10.205, 8.277, 3.38
    small = dict(c1=3 * 0.05 + 0.33 + 2 * 0.02, c2=3 * 0.05 + 0.33 + 2 * 0.02 + 0.33 + 0.10 + 5 * 0.03,
                 c3=6 * 0.05 + 0.33 + 2 * 0.02 + 0.33 + 0.10 + 5 * 0.03)
    k15 = 5 * g6k
    rows = [('c1', 5 * aqw + small['c1']), ('c2', k15 + 5 * aqw + small['c2']),
            ('c3 TLP4176A', 5 * aqw + 10 * tlp + small['c3']), ('c3 AQY412S', 5 * aqw + 10 * aqy4 + small['c3'])]
    print(f'    like-for-like against K1-K5 (5 x G6K at {g6k} = {k15:.2f}; their 5 x 560R + 5 x 1N4148 leave the order in c1 / c3):')
    for n, c in rows:
        print(f'      {n:12s} {c:6.2f} USD  ({c - k15:+.2f}); with one spare switch per type: +{aqw:.2f}' + (f' +{tlp:.2f}' if 'TLP' in n else f' +{aqy4:.2f}' if 'AQY' in n else ''))
    print(f'    spares today: bom/order_bom.csv line 84 orders 8 G6K (6 fitted + 2 spares) = {8 * g6k:.2f} USD.')
    print(f'    phones (against K6, {g6k}): 2 x AQV252G3S {2 * aqv:.2f} ({2 * aqv - g6k:+.2f}); 2 x AQY212G3HS {2 * aqyh:.2f} '
          f'({2 * aqyh - g6k:+.2f}); 2 x TLP3555A {2 * tlp35:.2f} ({2 * tlp35 - g6k:+.2f}); + R_ph, 2 diodes (~0.3); the detector is phones3\'s.')
    print('    small parts are existing master lines except BSS138 (new line) and the 1K0 / 1K3 / 1K8 ERJ-P06 values (new values of an\n'
          '    existing series): 1M (RT0805FRE071ML), 470K (RT0805FRE07470KL), 100K (RT0805FRE07100KL), 2M2 (RC0805FR-072M2L),\n'
          '    4K7 (ERJ-P06J472V), MMBT3904LT1G; C_g 47n 0805 (X7R 50 V or C0G) is a new line.')
    print('    +VBUS current at 17 V, 25 C (section (a2), SPICE): as built six coils 53.8 mA (om_ctrl); c1 42.7 mA (-11.1);\n'
          '    c2 55.6 + 35.5 (Q2) = 91.1 mA (+37.3); c3 46.3 + 35.5 = 81.8 mA (+28.0); spec section 27\'s 4.54 A +V corner moves by\n'
          '    <= +0.04 A (c2). Raising the line strings to 1K5 / 2K0 halves the A / B share at the cost of the hot operate margin.')
    print()

# ---------------------------------------------------------------------------------------------------------- main
def print_parts():
    print('=== (0) PARTS (datasheet numbers used here; "on disk" = read in this item from the copies fetched in this session)')
    for k, p in PARTS.items():
        print(f"    {k}: {p['doc']}; {p['form']}, {p['pkg']}; IFon typ/max {p['ifon'][0]} / {p['ifon'][1]} mA, IFoff min/typ "
              f"{p['ifoff'][0]} / {p['ifoff'][1]} mA; IF recommended {p['if_rec']}, abs max {p['if_abs']}; VF {p['vf']}; Ron {p['ron']}; "
              f"on {p['ton']}, off {p['toff']}; Coff {p['coff']}; {p['hot']}")
    print()


if __name__ == '__main__':
    sec = sys.argv[1:] or ['all']
    allsec = 'all' in sec
    t_start = time.time()
    print('om_opt4hw.py (round 3, item opt4hw), ngspice', subprocess.run(['ngspice', '-v'], capture_output=True, text=True).stdout.split('\n')[1].strip()[:60],
          '- every run checked: no abort / timestep / singular-matrix message, time vector to tstop, no interp / linearize')
    print()
    if allsec or 'parts' in sec:
        print_parts()
    if allsec or 'strings' in sec:
        print_hand(hand_strings())
    cal = q1min_cal() if (allsec or 'q1' in sec) else None
    if allsec or 'q1' in sec:
        print_q1(q1_table(), cal)
    if allsec or 'rv9b' in sec:
        print_rv9b(rv9b_table())
    if allsec or 'timing' in sec:
        print_timing(timing_table())
    if allsec or 'place' in sec:
        print_place()
    if allsec or 'bom' in sec:
        print_bom()
    print(f'runs {COUNT["runs"]}, rejected {len(REJECTED)} {REJECTED}; wall {time.time() - t_start:.0f} s')
