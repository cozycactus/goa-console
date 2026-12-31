"""Phones option D, round 3 of the output-mute study (item "phones3"): the PhotoMOS drive, the DC detector and the
+/-VP window made to work at component corners, the fault set with the transistor-level control, and the part.

Option D (round 2, om_phones2.py): a PhotoMOS in K6's series place per side (PHO_x -> PHJ_x), its LEDs in their own
string from +VBUS to RLY_DRV (Q1, the as-built mute driver), a DC detector on PHO_L / PHO_R and a +/-VP window that
turn the LEDs off. Interface fixed with item opt4hw:
    +VBUS -> R_ph -> PH_LED -> LED U_L -> LED U_R -> PH_K -> series diode -> RLY_DRV
    anti-parallel diode PH_K -> PH_LED (across the LED pair); shunt Q_sh PH_LED -> GNDD; the detector and the
    window act on PH_LED only.

Sections (python3 om_phones3.py [section ...]; none = all, in this order; om_phones3.out = all):
  shunt   (a) the LED-off guarantee at transistor level (DC operating points, ngspice): the comparators' open-collector
              outputs on FLT_N (minimum-spec LM2901B: V_OL 0.55 V at <= 4 mA over temperature, 100 nA leakage when
              off, SLCS006Z sec. 6.8) -> PNP Q_d (MMBT3906, emitter on +VL) -> NPN shunt Q_sh (MMBT3904) on PH_LED;
              +VBUS 13.6 / 17 / 19.7 V, 0 / 25 / 85 C, transistors at typical and datasheet-minimum hFE, LED VF typical
              and maximum, both LED families (Panasonic AQV252G3S / AQY212G3HS; Toshiba TLP3555A); states: playing,
              tripped with Q1 on, tripped with Q1 off (LED reverse voltage with / without the anti-parallel diode),
              comparator leakage, Q1 leakage (RV9b)
  det     (b) the DC detector at component corners: numpy chain (CRS -> C138 / R129 -> composite with C196, clipped
              inside the loop -> first- or second-order filter) against full-level and 2x overdriven content >= 10 Hz
              and >= 15 Hz, the threshold spread from the network (1 % or 0.1 % resistors, VREF6 +/-5 %, V_IO, I_B)
              and the X7R time-constant spread; trip times for a stuck output; then the chosen network in ngspice
              with om_phones2's behavioural composite (worst stimuli at the fast corner, stuck outputs at the slow one)
  vp      (c) the +/-VP window: programme sag across R3 / R4 at +VBUS 13.6-14 V, full level into 16 / 32 ohm, the
              filter and hysteresis; an open R3 / R4 still caught before the output moves
  faults  (d) the fault set with the transistor-level control (om_ctrl.control(), om_ctrl.photomos() if present)
  part    (e) the part: AQV252G3S / AQY212G3HS / TLP3555A level and feedthrough (om_phones2's AC job), timing
  bom     (f) the parts list (text)

Models (every table says which): beh = om_phones2's behavioural OPA1612 + LME49600 (Ro 4.3 ohm), vmin 0;
transistors: sim/mute.cir's MMBT3904 card and the common 2N3906 card, BF scaled to the onsemi datasheet minimum hFE
(MMBT3904 / MMBT3906: 100 at 10 mA, 1 V) for the 'min' corner; LEDs: diode fits to the datasheet VF curves (Panasonic
ASCTB133E 202601 fig. 7 / ASCTB388E 202204: 1.14 V at 5 mA, 1.32 V at 50 mA, slope -1.4 mV/K; Toshiba TLP3555A
Rev.4.0.A fig. 16.1.3: 1.64 V at 10 mA, 1.45 V at 1 mA, 1.42 / 1.68 V at 5 mA and 85 / -40 C), +0.18 / +0.16 V
for the maximum VF corner (the 50 mA / 10 mA maxima minus typical); diodes BAW56 = sim/mute.cir's 1N4148 card.

om_phones3.out was assembled from per-section runs in this order (shunt det detspice vp faults part bom); each
section prints its own rejected-run count. Bench / proposal numbers quote the section and the model.

Simulator rules (round 3): every ngspice run is checked for 'aborted', 'Timestep too small', 'singular matrix',
'doAnalyses', 'run simulation(s) aborted'; a transient's time vector must reach tstop, be strictly increasing and have
no step larger than 2.5 x its maximum step (no zero padding: wrdata, never linearize); '.options interp' is never
used. Rejected runs are counted and printed. One ngspice process at a time (this item's budget).
"""
import os, re, sys, math, itertools, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
PFX = 'om_phones3'
REJECTED = []
_N = [0]
BAD = ('aborted', 'Timestep too small', 'singular matrix', 'doAnalyses', 'run simulation(s) aborted')


class SimError(RuntimeError):
    pass


def run_ng(text, tag, timeout=600):
    """run one ngspice deck (text includes its .control block); return the log. Raises SimError on a bad message."""
    _N[0] += 1
    base = os.path.join(RAW, f'{PFX}_{tag}_{os.getpid()}_{_N[0]}')
    assert '.options interp' not in text.lower() and 'linearize' not in text.lower()
    open(base + '.cir', 'w').write(text)
    try:
        r = subprocess.run(['ngspice', '-b', base + '.cir'], capture_output=True, text=True, cwd=HERE, timeout=timeout)
        log = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        REJECTED.append((tag, 'timeout'))
        raise SimError(f'{tag}: timeout')
    bad = [b for b in BAD if b.lower() in log.lower()]
    if bad:
        REJECTED.append((tag, bad[0]))
        raise SimError(f'{tag}: {bad[0]} | ' + log[-300:].replace('\n', ' '))
    os.unlink(base + '.cir')
    return log, base


def run_op(text, tag, names):
    """DC operating point; returns {name: value} for the expressions in names (ngspice 'print')."""
    ctl = '.control\nset noaskquit\nop\n' + ''.join(f'print {n}\n' for n in names) + 'quit\n.endc\n.end\n'
    log, base = run_ng(text + ctl, tag)
    out = {}
    for n in names:
        m = re.search(re.escape(n) + r'\s*=\s*([-+0-9.eE]+)', log)
        if not m:
            REJECTED.append((tag, 'no value ' + n))
            raise SimError(f'{tag}: no value for {n} | ' + log[-300:].replace('\n', ' '))
        out[n] = float(m.group(1))
    return out


def run_tran(text, tag, tstop, tstep, tmax, vecs, cols, uic=False, timeout=900):
    """transient with the round-3 checks; returns {col: array}"""
    out = os.path.join(RAW, f'{PFX}_{tag}_{os.getpid()}_{_N[0] + 1}.txt')
    ctl = (f'.control\nset noaskquit\nset wr_singlescale\ntran {tstep} {tstop} 0 {tmax}{" uic" if uic else ""}\n'
           f'wrdata {out} {vecs}\nquit\n.endc\n.end\n')
    log, base = run_ng(text + ctl, tag, timeout)
    if not os.path.exists(out):
        REJECTED.append((tag, 'no output')); raise SimError(f'{tag}: no output | ' + log[-300:])
    d = np.loadtxt(out); os.unlink(out)
    t = d[:, 0]
    dt = np.diff(t)
    # non-decreasing (ngspice repeats a time point at some breakpoints), reaching tstop, no step above 2.5 tmax
    if not (abs(t[-1] - tstop) <= 1e-9 + 1e-6 * tstop and np.all(dt >= 0) and dt.max() <= 2.5 * tmax + 1e-12):
        REJECTED.append((tag, f'time vector: end {t[-1]:.6g} / {tstop}, max step {dt.max():.3g}'))
        raise SimError(f'{tag}: bad time vector (end {t[-1]}, max step {dt.max()})')
    return {c: d[:, i] for i, c in enumerate(cols)}


# ===================================================================================================== device models
Q3904 = ('.model Q3904{s} NPN(IS=6.734f XTI=3 EG=1.11 VAF=74.03 BF={bf} NE=1.259 ISE=6.734f IKF=66.78m XTB=1.5 BR=.7371'
         ' NC=2 ISC=0 IKR=0 RC=1 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75 TR=239.5n TF=301.2p'
         ' ITF=.4 VTF=4 XTF=2 RB=10)')
Q3906 = ('.model Q3906{s} PNP(IS=1.41f XTI=3 EG=1.11 VAF=18.7 BF={bf} NE=1.5 ISE=0 IKF=80m XTB=1.5 BR=4.977 NC=2 ISC=0'
         ' IKR=0 RC=2.5 CJC=9.728p MJC=.5776 VJC=.75 FC=.5 CJE=8.063p MJE=.3677 VJE=.75 TR=33.42n TF=179.3p ITF=.4 VTF=4'
         ' XTF=6 RB=10)')
# BF scale for the datasheet minimum: hFE(10 mA, 25 C) of the typical cards (found by the 'hfe' check below) -> 100
BF_TYP = {'3904': 416.4, '3906': 180.7}
LEDM = {
    # Panasonic PhotoMOS LED (AQV252G3S / AQY212G3HS): fit to 1.14 V at 5 mA, 1.32 V at 50 mA (25 C), -1.4 mV/K
    'PAN': '.model DLED_PAN D(IS=1.3645e-13 N=1.8 RS=1.619 EG=1.49 XTI=3 CJO=20p BV=5 IBV=10u)',
    # Toshiba TLP3555A LED: fit to 1.45 V at 1 mA, 1.64 V at 10 mA (25 C), 1.42 / 1.68 V at 5 mA, 85 / -40 C
    'TLP': '.model DLED_TLP D(IS=1.2822e-21 N=1.35 RS=12.18 EG=2.04 XTI=3 CJO=70p BV=6 IBV=10u)',
}
VFMAX = {'PAN': 0.18, 'TLP': 0.16}      # V added per LED for the maximum-VF corner (datasheet max - typ)
D4148 = '.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100)'


def hfe_cards(corner):
    """model cards for the 'typ' or 'min' transistor corner; the min BF puts hFE(10 mA, 1 V, 25 C) at 100"""
    if corner == 'typ':
        return Q3904.format(s='', bf=BF_TYP['3904']) + '\n' + Q3906.format(s='', bf=BF_TYP['3906'])
    return Q3904.format(s='', bf=BF_MIN['3904']) + '\n' + Q3906.format(s='', bf=BF_MIN['3906'])


BF_MIN = {}


def calibrate_bf():
    """find BF giving hFE = 100 at Ic 10 mA, Vce 1 V, 25 C for each card (datasheet minimum, onsemi MMBT3904 / 3906)"""
    for dev, card, pol in (('3904', Q3904, 1), ('3906', Q3906, -1)):
        def hfe(bf):
            t = (f'* hfe\n{card.format(s="", bf=bf)}\nVC c 0 {pol * 1.0}\nIB 0 b {pol * 1e-4}\n'
                 f'Q1 c b 0 Q{dev}\n.temp 25\n')
            # sweep the base current to land Ic at 10 mA
            lo, hi = 1e-6, 1e-3
            for _ in range(40):
                ib = math.sqrt(lo * hi)
                v = run_op(t.replace(f'IB 0 b {pol * 1e-4}', f'IB 0 b {pol * ib}'), 'hfe', ['i(vc)'])
                ic = abs(v['i(vc)'])
                if ic > 10e-3: hi = ib
                else: lo = ib
            return 10e-3 / ib
        h0 = hfe(BF_TYP[dev])
        bf, h = BF_TYP[dev], h0
        for _ in range(6):                     # BF -> hFE is not proportional (ISE / NE): iterate
            bf = bf * 100.0 / h
            h = hfe(bf)
            if abs(h - 100) < 1: break
        BF_MIN[dev] = bf
        print(f'  {dev}: typical card hFE(10 mA, 1 V, 25 C) = {h0:.0f}; BF for the datasheet minimum (100) = '
              f'{bf:.1f} (check {h:.0f})')


# =========================================================================================== (a) LED string and shunt
SHUNT = dict(rs=47e3, rbe1=47e3, rb2=10e3, rbe2=47e3)        # Q_d base series / B-E; Q_sh base series / B-E
RPH = {'PAN': 1800.0, 'TLP': 1690.0}                         # string resistor per LED family (1 %)


def string_deck(led, vbus, T, hcorner, state, rph=None, vfmax=False, dap=True, other='coils', ibq1=1.55e-3,
                vbq1=None, ileak=100e-9, vol=0.55, dsleak=None):
    """state: 'play' (no fault, Q1 on), 'trip_on' (a comparator sinks, Q1 on), 'trip_off' (sinks, Q1 off),
    'leak' (no fault, comparators leaking, Q1 on), 'q1off' (no fault, Q1 off with its base at vbq1)."""
    rph = rph or RPH[led]
    vf = VFMAX[led] if vfmax else 0.0
    L = [f'* om_phones3 string: {led} {vbus} V {T} C hFE {hcorner} {state}', hfe_cards(hcorner), LEDM[led], D4148,
         f'VBP vbp 0 {vbus}', 'RVL vbp vlp 10', 'RVLL vlp 0 1k',
         f'RPH vbp ph_led {rph}',
         f'VFL ph_led a1 {vf}', f'DUL a1 n1 DLED_{led}', f'VFR n1 a2 {vf}', f'DUR a2 ph_k DLED_{led}',
         'DS ph_k rly_drv D1N4148']
    if dap:
        L.append('DAP ph_k ph_led D1N4148')
    if dsleak:                                   # BAS16 / BAW56 reverse leakage at temperature, as a resistor
        L.append(f'RDSL ph_k rly_drv {dsleak}')
    # the other loads on RLY_DRV: five G6K coils (560R + 1315R, with their 1N4148) or five AQW212S strings
    if other == 'coils':
        for k in range(5):
            L += [f'RK{k} vbp k{k} {560 + 1315}', f'DK{k} rly_drv k{k} D1N4148', f'VK{k} k{k} rly_drv 0']
    else:
        for k in range(5):
            L += [f'RS{k} vbp s{k} 1500', f'DSA{k} s{k} s{k}b DLED_PAN', f'DSB{k} s{k}b rly_drv DLED_PAN']
    # Q1 MMBT3904 with its base current from MUTE_GO / R59 (on) or a base voltage (off: RV9b level)
    if state in ('q1off', 'trip_off'):
        L += [f'VBQ1 rly_b 0 {vbq1 if vbq1 is not None else 0.0}']
    else:
        L += [f'IBQ1 0 rly_b {ibq1}', 'R240 rly_b 0 4.7k']
    L += ['Q1 rly_drv rly_b 0 Q3904']
    # the shunt: Q_d PNP from +VL, Q_sh NPN on PH_LED
    s = SHUNT
    L += [f'RBE1 vlp qd_b {s["rbe1"]}', f'RS qd_b flt_n {s["rs"]}', 'QD drv_h qd_b vlp Q3906',
          f'RB2 drv_h sh_b {s["rb2"]}', f'RBE2 sh_b 0 {s["rbe2"]}', 'QSH ph_led sh_b 0 Q3904']
    # six comparator outputs on FLT_N: off = 100 nA leakage each; tripped = one holds V_OL (0.55 V, the over-
    # temperature maximum at <= 4 mA: pessimistic at our ~0.4 mA)
    if state.startswith('trip'):
        L += [f'BOL flt_n 0 I=max(V(flt_n)-{vol},0)/1+5*{ileak}']
    else:
        L += [f'IOL flt_n 0 {6 * ileak}']
    L += [f'.temp {T}', '.options gmin=1e-15 reltol=1e-5 abstol=1e-14']
    return '\n'.join(L) + '\n'


STR_NAMES = ['v(ph_led)', 'v(ph_k)', 'v(rly_drv)', 'v(drv_h)', 'v(flt_n)', 'i(vfl)', 'v(vbp)', 'v(sh_b)']


def string_op(*a, **k):
    v = run_op(string_deck(*a, **k), 'str', STR_NAMES)
    return dict(iled=v['i(vfl)'], ph=v['v(ph_led)'], phk=v['v(ph_k)'], drv=v['v(rly_drv)'], drvh=v['v(drv_h)'],
                flt=v['v(flt_n)'], vrev=v['v(ph_k)'] - v['v(ph_led)'], vds=v['v(rly_drv)'] - v['v(ph_k)'],
                prph=(v['v(vbp)'] - v['v(ph_led)']) ** 2 / (k.get('rph') or RPH[a[0]]))


def t_shunt():
    print('\n=== (a) LED-off guarantee at transistor level (ngspice DC operating points) ===')
    print('Circuit: +VBUS - R_ph - PH_LED - LED U_L - LED U_R - PH_K - D_s (BAW56 K1) - RLY_DRV; D_ap (BAW56 K2) PH_K ->'
          ' PH_LED; Q_sh MMBT3904 PH_LED -> GNDD, base 10K from DRV_H, 47K B-E; Q_d MMBT3906 emitter +VL (= +VBUS via 10R),'
          ' base 47K to FLT_N, 47K B-E, collector DRV_H; FLT_N = the six comparators\' open-collector outputs.')
    print('Comparator corner (LM2901B / LM393B, SLCS006Z sec. 6.8): tripped = V_OL 0.55 V (max over -40..125 C at <= 4 mA'
          ' held at any current); off = 100 nA leakage each (max at 36 V). Q1: base current 1.55 mA (as built, R58 / R59),'
          ' other loads on RLY_DRV: five G6K coils (worst for the reverse case) or five AQW212S strings.')
    print('calibration of the minimum-hFE transistor cards:')
    calibrate_bf()
    rows = []
    hdr = (f'{"LED":4s} {"VBUS":>5s} {"T":>3s} {"hFE":>4s} {"VF":>4s} | {"play IF mA":>10s} | {"tripped, Q1 on":^31s} |'
           f' {"tripped, Q1 off (coils)":^38s} | {"leak":>8s}')
    print(hdr)
    print(f'{"":25s} | {"":10s} | {"PH_LED V":>9s} {"I_LED A":>10s} {"P_Rph mW":>9s} | {"PH_LED":>7s} {"RLY_DRV":>8s}'
          f' {"LED rev V":>9s} {"Ds rev V":>8s} {"I_LED A":>10s} | {"dIF uA":>8s}')
    worst = dict(trip_on=0.0, trip_off_rev=0.0, play_min=1e9, prph=0.0, leak=0.0)
    for led in ('PAN', 'TLP'):
        for vbus in (13.6, 17.0, 19.7):
            for T in (0, 25, 85):
                for hc in ('min', 'typ'):
                    for vfm in ((False, True) if vbus == 13.6 else (False,)):
                        p = string_op(led, vbus, T, hc, 'play', vfmax=vfm)
                        a = string_op(led, vbus, T, hc, 'trip_on', vfmax=vfm)
                        b = string_op(led, vbus, T, hc, 'trip_off', vfmax=vfm)
                        lk = string_op(led, vbus, T, hc, 'leak', vfmax=vfm)
                        worst['trip_on'] = max(worst['trip_on'], abs(a['iled']))
                        worst['trip_off_rev'] = max(worst['trip_off_rev'], b['vrev'])
                        worst['play_min'] = min(worst['play_min'], p['iled']) if led == 'PAN' else worst['play_min']
                        worst['prph'] = max(worst['prph'], a['prph'])
                        worst['leak'] = max(worst['leak'], abs(lk['iled'] - p['iled']))
                        rows.append((led, vbus, T, hc, vfm, p, a, b))
                        print(f'{led:4s} {vbus:5.1f} {T:3d} {hc:>4s} {"max" if vfm else "typ":>4s} | {p["iled"] * 1e3:10.2f} | '
                              f'{a["ph"]:9.3f} {a["iled"]:10.2e} {a["prph"] * 1e3:9.0f} | {b["ph"]:7.3f} {b["drv"]:8.2f}'
                              f' {b["vrev"]:9.3f} {b["vds"]:8.2f} {b["iled"]:10.2e} | {(lk["iled"] - p["iled"]) * 1e6:8.3f}')
    # the series diode alone (no anti-parallel diode): the reverse voltage divides by leakage
    print('\nwithout the anti-parallel diode (phones2 as drawn), tripped with Q1 off, coils on RLY_DRV, 85 C: the reverse'
          ' voltage divides between D_s and the LEDs by leakage (D_s leakage modelled as a resistor; the LED cards have'
          ' no leakage below their 5 / 6 V breakdown, so the split is set by D_s):')
    for led in ('PAN', 'TLP'):
        for rl in (1e12, 20e6, 2e6):
            b = string_op(led, 19.7, 85, 'typ', 'trip_off', dap=False, dsleak=rl)
            b2 = string_op(led, 19.7, 85, 'typ', 'trip_off', dap=True, dsleak=rl)
            print(f'  {led} D_s leakage {"none" if rl > 1e11 else f"{19.7 / rl * 1e6:.1f} uA at 19.7 V"}: LED pair reverse'
                  f' {b["vrev"]:6.2f} V without D_ap, {b2["vrev"]:6.3f} V with it (rating 5 V PAN / 6 V TLP, per LED)')
    # Q1 off with its base at the RV9b level (-V lost): the phones string's share of Q1's leakage
    print('\nQ1 off, no fault (RV9b: -V lost, Q1 base at 0.18-0.5 V, the as-built R59 / R240 divider; opt4hw covers the'
          ' split over all strings): phones LED current')
    for led in ('PAN', 'TLP'):
        for vb in (0.18, 0.5):
            for T in (25, 85):
                q = string_op(led, 17.0, T, 'typ', 'q1off', vbq1=vb)
                print(f'  {led} Q1 base {vb:.2f} V, {T:2d} C: I_LED {q["iled"]:.2e} A  (turn-off minimum 0.2 mA PAN / 0.1 mA TLP)')
    print(f'\nworst over the table: I_LED tripped with Q1 on {worst["trip_on"]:.2e} A (needs < 2e-4 A PAN / 1e-4 A TLP);'
          f' LED pair reverse with D_ap {worst["trip_off_rev"]:.3f} V; R_ph while tripped {worst["prph"] * 1e3:.0f} mW;'
          f' comparator leakage moves IF by <= {worst["leak"] * 1e6:.3f} uA; PAN IF while playing >= {worst["play_min"] * 1e3:.2f} mA')
    assert worst['trip_on'] < 1e-6, 'shunt does not hold the LEDs off'
    assert worst['trip_off_rev'] < 1.0
    return rows


# ======================================================================================================= (b) detector
FS = 4000.0
DT = 1 / FS
GAIN = 6.9 / 2.2                     # composite in-band gain 1 + 4K7 / 2K2


def chain(crs, vsw=15.0):
    """CRS (at FS) -> PHO: C138 2.2u / R129 100K high-pass, the composite PHO = Vc + 3.136 (V+ - Vc) clipped at
    +/-vsw INSIDE the loop, C196 33u charged from PHO through 4K7 + 2K2 (72.6 ms linear, 228 ms while clipped)."""
    a1 = math.exp(-DT / 0.22)
    k196 = DT / (6.9e3 * 33e-6)
    vc138 = vc = 0.0
    out = np.empty_like(crs)
    for i, x in enumerate(crs):
        vp = x - vc138
        vc138 += vp * (1 - a1)
        dem = vc + GAIN * (vp - vc)
        pho = vsw if dem > vsw else (-vsw if dem < -vsw else dem)
        vc += (pho - vc) * k196
        out[i] = pho
    return out


def lp1(x, tau):
    tau = np.atleast_1d(tau)
    a = np.exp(-DT / tau)
    y = np.zeros((len(tau), len(x)))
    s = np.zeros(len(tau))
    for i, xi in enumerate(x):
        s = a * s + (1 - a) * xi
        y[:, i] = s
    return y


def lp2(x, tau):
    Y = lp1(x, tau)
    tau = np.atleast_1d(tau)
    a = np.exp(-DT / tau)
    out = np.zeros_like(Y)
    s = np.zeros(len(tau))
    for i in range(Y.shape[1]):
        s = a * s + (1 - a) * Y[:, i]
        out[:, i] = s
    return out


def stim(kind, A, f=None, n=None, duty=0.5, T=1.6, t0=0.1):
    """CRS waveform for an in-band PHO peak A (V; CRS capped at its 14 V swing). sine / square: n + 1/2 cycles from
    phase 0 (n = 0: one isolated half-cycle); pulse: n zero-mean periods (peak either side = A) then the high side
    once more; saw: n periods; kick: 145 BPM, 120 -> 45 Hz in 20 ms, 0.15 s decay; am: 45 Hz gated by f (50 %)."""
    t = np.arange(0, T, DT)
    c = min(A / GAIN, 14.0)
    x = np.zeros_like(t)
    if kind in ('sine', 'square', 'pulse', 'saw'):
        dur = (n + 0.5) / f if kind in ('sine', 'square') else (n / f + (duty / f if kind == 'pulse' else 0.0))
        m = (t >= t0) & (t < t0 + dur)
        u = (t[m] - t0) * f
        if kind == 'sine':
            x[m] = c * np.sin(2 * np.pi * u)
        elif kind == 'square':
            x[m] = c * np.where((u % 1.0) < 0.5, 1.0, -1.0)
        elif kind == 'pulse':
            vpp = c / max(duty, 1 - duty)
            x[m] = np.where((u % 1.0) < duty, (1 - duty) * vpp, -duty * vpp)
        else:
            x[m] = -c * (2 * (u % 1.0) - 1)
    elif kind == 'kick':
        k = t0
        while k < T - 0.05:
            mm = t >= k; tt = t[mm] - k
            ph = 2 * np.pi * np.cumsum(45 + 75 * np.exp(-tt / 0.02)) * DT
            x[mm] += c * np.sin(ph) * np.exp(-tt / 0.15)
            k += 60 / 145.0
    elif kind == 'am':
        m = (t >= t0) & (t < t0 + n / f)
        x[m] = c * np.sin(2 * np.pi * 45 * (t[m] - t0)) * (((t[m] - t0) * f % 1.0) < 0.5)
    return t, x


def stim_set(fmin=10.0, cls='A'):
    """A: full level (in-band PHO peak 15 V), every shape; B: 2x overdriven (30 V) and the CRS swing limit (44 V),
    symmetric shapes (symmetric clipping makes no DC); C: overdriven asymmetric shapes (asymmetric clipping makes a
    real DC at the cans: reported, not a pass / fail case)."""
    S = []
    fs = [f for f in (10, 12.5, 15, 20, 25, 30, 40, 50) if f >= fmin]
    if cls == 'A':
        for f in fs:
            for n in (0, 1, 2, 5, 20):
                S += [('square', 15, f, n, 0.5), ('sine', 15, f, n, 0.5)]
            S += [('pulse', 15, f, 5, d) for d in (0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9)] + [('saw', 15, f, 5, 0.5)]
        S += [('kick', 15, None, None, 0.5), ('am', 15, 10, 10, 0.5)]
    elif cls == 'B':
        for A in (30, 44):
            for f in fs:
                for n in (0, 1, 2, 5, 20):
                    S += [('square', A, f, n, 0.5), ('sine', A, f, n, 0.5)]
            S += [('kick', A, None, None, 0.5), ('am', A, 10, 10, 0.5)]
    else:
        for A in (30, 44):
            for f in fs:
                S += [('pulse', A, f, 5, d) for d in (0.2, 0.3, 0.4, 0.6, 0.7, 0.8)] + [('saw', A, f, 5, 0.5)]
    return S


E96 = [1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30, 1.33, 1.37, 1.40, 1.43, 1.47, 1.50, 1.54,
       1.58, 1.62, 1.65, 1.69, 1.74, 1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32, 2.37, 2.43,
       2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09, 3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74, 3.83,
       3.92, 4.02, 4.12, 4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49, 5.62, 5.76, 5.90, 6.04,
       6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32, 7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31, 9.53,
       9.76]


def e96(x):
    d = 10 ** math.floor(math.log10(x))
    return min((v * d for v in E96 + [10.0]), key=lambda v: abs(v - x))


def ladder(vth, R1, R2, vref=6.2, tot=100e3):
    """VREF6 - Ra - VH - Rb - VL - Rc - GNDD for a window of +/-vth at PHO with DET = a PHO + b VREF6"""
    a, b = R2 / (R1 + R2), R1 / (R1 + R2)
    kh, kl = b + a * vth / vref, b - a * vth / vref
    return e96((1 - kh) * tot), e96((kh - kl) * tot), e96(kl * tot)


VIO, IB = 5.5e-3, 50e-9              # LM2901B over -40..125 C: |V_IO| <= 5.5 mV, I_B 0..50 nA out of each pin


def thresholds(R1, R2, Ra, Rb, Rc, tol=0.01, vref_tol=0.05, vio=VIO, ib=IB, detail=False):
    """trip levels at PHO over the corners (every resistor at +/-tol, VREF6 +/-vref_tol, V_IO +/-vio, I_B 0 / ib):
    (high min, high max, |low| min, |low| max), or with detail the corner values for the fast / slow ngspice runs.
    DET has two comparator inputs (L-high, L-low), VH and VL two each (the L and R comparators)."""
    res = []
    for s in itertools.product((-1, 1), repeat=5):
        r1, r2, ra, rb, rc = (R * (1 + k * tol) for R, k in zip((R1, R2, Ra, Rb, Rc), s))
        for vr in (6.2 * (1 - vref_tol), 6.2 * (1 + vref_tol)):
            for ibv in (0.0, ib):
                Gm = np.array([[1 / ra + 1 / rb, -1 / rb], [-1 / rb, 1 / rb + 1 / rc]])
                vh, vl = np.linalg.solve(Gm, [vr / ra + 2 * ibv, 2 * ibv])
                g = 1 / r1 + 1 / r2
                for v in (-vio, vio):
                    hi = ((vh + v) * g - vr / r2 - 2 * ibv) * r1
                    lo = ((vl - v) * g - vr / r2 - 2 * ibv) * r1
                    res.append((hi, -lo, dict(r1=r1, r2=r2, vref=vr, ib=ibv, vh=vh + v, vl=vl - v)))
    hmin = min(res, key=lambda x: x[0]); hmax = max(res, key=lambda x: x[0])
    lmin = min(res, key=lambda x: x[1]); lmax = max(res, key=lambda x: x[1])
    if detail:
        return dict(hmin=hmin, hmax=hmax, lmin=lmin, lmax=lmax)
    return hmin[0], hmax[0], lmin[1], lmax[1]


def trip_time(A, vth, tau, order=1):
    if A <= vth:
        return float('inf')
    if order == 1:
        return tau * math.log(A / (A - vth))
    lo, hi = 0.0, 60.0
    for _ in range(80):
        u = 0.5 * (lo + hi)
        if A * (1 - (1 + u) * math.exp(-u)) > vth: hi = u
        else: lo = u
    return u * tau


# X7R time-constant corners (ESTIMATES: tolerance +/-10 %, DC bias, 0-85 C [0.92, 1.02], R 1 %); film / C0G 5 %
def tau_factors(kind='x7r', cg=1e-6, cr=4.7e-6, bias_g=0.80, bias_r=0.90):
    if kind == 'film':
        return 0.95 * 0.99, 1.05 * 1.01
    lo = 0.99 * 0.92 * 0.90 * (cg * bias_g + cr * bias_r) / (cg + cr)
    hi = 1.01 * 1.02 * 1.10
    return lo, hi


def peak_table(order, taus, fmin, classes=('A', 'B')):
    pk = np.zeros(len(taus)); arg = [None] * len(taus)
    for cls in classes:
        for s in stim_set(fmin=fmin, cls=cls):
            t, x = stim(*s)
            pho = chain(x)
            y = (lp1 if order == 1 else lp2)(pho, taus)
            p = np.maximum(y.max(axis=1), -y.min(axis=1))
            for j in range(len(taus)):
                if p[j] > pk[j]:
                    pk[j], arg[j] = p[j], s
    return pk, arg


DESIGN = dict(R1=590e3, R2=147e3, Cg=1e-6, Cr=4.7e-6, vth=2.0)     # the chosen network (per side)


def t_det():
    print('\n=== (b) DC detector at component corners ===')
    print('numpy chain (CRS -> C138 2.2u / R129 100K -> composite clipped inside the loop at +/-15 V, C196 33u -> filter);'
          ' stimuli: A = full level (in-band PHO peak 15 V: sine / square bursts of n + 1/2 cycles, n = 0, 1, 2, 5, 20, zero-'
          'mean pulse waves 10-90 % duty, saw, kicks, gated bass), B = 2x overdriven and the CRS swing limit (30 / 44 V'
          ' demanded, symmetric shapes); fundamental >= fmin. Margin: the lowest trip level of the fast corner over the'
          ' worst peak, >= 10 % required.')
    # --- 1. why ~50 ms cannot coexist with 10 Hz immunity
    print('\n(b1) the bound: a 10 Hz half-cycle is 50 ms at the same level as a stuck output (15 V). For a first-order'
          ' filter at the no-trip boundary, a stuck output at the music\'s level trips after exactly that half-period'
          ' (t = tau ln(A / (A - vth)) = T/2 for any tau and vth), before any component spread is added.')
    # --- 2. design scan
    taus = np.round(np.arange(0.15, 1.41, 0.01), 3)
    pk1 = {f: peak_table(1, taus, f)[0] for f in (10, 15)}
    taus2 = np.round(np.arange(0.03, 0.61, 0.01), 3)
    pk2 = {f: peak_table(2, taus2, f)[0] for f in (10, 15)}
    print('\n(b2) design scan (R1:R2 = 4:1 compensated divider, E96 ladder of ~100K; for each threshold the smallest'
          ' nominal tau with >= 10 % margin at the fast corner; trip times of a stuck output at the slow corner and,'
          ' in brackets, the fast corner; ms)')
    print(f'{"filter, parts":34s} {"fmin":>4s} {"vth":>4s} {"trip levels":>13s} {"tau nom":>7s} {"tau corners":>13s}'
          f' {"stuck 7.8 V":>11s} {"12 V":>9s} {"15 V":>9s}')
    for order, lab, rtol, ck in ((1, '1st order, 1 % R, X7R 50 V', 0.01, 'x7r'), (1, '1st order, 0.1 % R, X7R 50 V', 0.001, 'x7r'),
                                 (1, '1st order, 0.1 % R, film / C0G 5 %', 0.001, 'film'), (2, '2nd order (2 x RC), 1 % R, X7R', 0.01, 'x7r')):
        fl, fh = tau_factors(ck)
        tg, P = (taus, pk1) if order == 1 else (taus2, pk2)
        for fmin in (10, 15):
            for vth in (1.5, 2.0, 3.0):
                Ra, Rb, Rc = ladder(vth, DESIGN['R1'], DESIGN['R2'])
                hmin, hmax, lmin, lmax = thresholds(DESIGN['R1'], DESIGN['R2'], Ra, Rb, Rc, tol=rtol)
                vmin, vmax = min(hmin, lmin), max(hmax, lmax)
                for tn in np.arange(tg[0], 2.0, 0.0025):
                    tmin, tmax = tn * fl, tn * fh
                    if tmin < tg[0]: continue
                    if tmin > tg[-1]: tn = None; break
                    if vmin > 1.10 * np.interp(tmin, tg, P[fmin]): break
                if tn is None:
                    print(f'{lab:34s} {fmin:4d} {vth:4.1f}  (beyond the tau grid)'); continue
                tt = [trip_time(A, vmax, tmax, order) * 1e3 for A in (7.8, 12, 15)]
                tf = [trip_time(A, vmin, tmin, order) * 1e3 for A in (7.8, 12, 15)]
                print(f'{lab:34s} {fmin:4d} {vth:4.1f} {vmin:5.2f}..{vmax:5.2f} {tn:7.3f} {tmin:5.3f}..{tmax:5.3f}'
                      + ''.join(f' {a:4.0f} ({b:3.0f})' for a, b in zip(tt, tf)))
    print('(7.8 V: an output stuck into 16 ohm sits at the LME49600\'s ~0.49 A limit; 12-15 V into 32 ohm; 16-17 V into a'
          ' high-impedance load)')
    # --- 3. the duration test (rejected) and asymmetric clipping
    def longest(pho, vt):
        best = cur = sgn = 0
        for v in pho:
            s = 1 if v > vt else (-1 if v < -vt else 0)
            cur = cur + 1 if (s != 0 and s == sgn) else (1 if s != 0 else 0)
            sgn = s
            best = max(best, cur)
        return best * DT
    L = max(longest(chain(stim(*s)[1]), 2.0) for cls in ('A', 'B') for s in stim_set(10, cls))
    print(f'\n(b3) a duration test (trip when |PHO| > 2 V continuously for T_c; level-independent) would need T_c >'
          f' {L * 1e3:.0f} ms for the same content (the C138 / C196 undershoot after an overdriven half-cycle stays beyond'
          ' 2 V that long): no better than the filter; rejected.')
    pkC = max(float(np.max(np.abs(lp1(chain(stim(*s)[1]), [0.671])))) for s in stim_set(10, 'C'))
    print(f'    class C (overdriven asymmetric pulse waves, CRS up to its swing): the cans carry a real rectified DC; the'
          f' chosen filter reads up to {pkC:.2f} V (it trips on the worst of them, correctly: that DC is on the cans).')
    # --- 4. the chosen network
    D = DESIGN
    Ra, Rb, Rc = ladder(D['vth'], D['R1'], D['R2'])
    tau = D['R1'] * D['R2'] / (D['R1'] + D['R2']) * (D['Cg'] + D['Cr'])
    fl, fh = tau_factors('x7r', D['Cg'], D['Cr'])
    th = thresholds(D['R1'], D['R2'], Ra, Rb, Rc, detail=True)
    nom = thresholds(D['R1'], D['R2'], Ra, Rb, Rc, tol=0, vref_tol=0, vio=0, ib=0)
    print(f'\n(b4) chosen: R1 {D["R1"] / 1e3:.0f}K (PHO -> DET), R2 {D["R2"] / 1e3:.0f}K (DET -> VREF6), C_g {D["Cg"] * 1e6:.1f}u'
          f' (DET -> GNDD), C_r {D["Cr"] * 1e6:.1f}u (DET -> VREF6), X7R 50 V 1206; ladder VREF6 - {Ra / 1e3:.3g}K - VH -'
          f' {Rb / 1e3:.3g}K - VL - {Rc / 1e3:.3g}K - GNDD; DET = PHO / 5 + 0.8 VREF6 (0.4..8.9 V for PHO +/-17 V and'
          f' VREF6 +/-5 %: inside 0..VL - 2 V)')
    print(f'     tau {tau:.3f} s nominal, {tau * fl:.3f}..{tau * fh:.3f} s (X7R corners, ESTIMATE); trip levels at PHO'
          f' nominal +{nom[0]:.2f} / -{nom[2]:.2f} V, corners +{th["hmin"][0]:.2f}..+{th["hmax"][0]:.2f} /'
          f' -{th["lmin"][1]:.2f}..-{th["lmax"][1]:.2f} V')
    print(f'     compensation: C_r / (C_r + C_g) = {D["Cr"] / (D["Cr"] + D["Cg"]):.3f} against 0.800: a VREF6 step of 6.2 V'
          f' moves DET by {(D["Cr"] / (D["Cr"] + D["Cg"]) - 0.8) * 6.2 * 1e3:.0f} mV ({(D["Cr"] / (D["Cr"] + D["Cg"]) - 0.8) * 6.2 * 5:.2f} V'
          f' at PHO) nominally; with C_g -10 % / -20 % bias and C_r +10 %: '
          f'{(D["Cr"] * 1.1 / (D["Cr"] * 1.1 + D["Cg"] * 0.72) - 0.8) * 6.2 * 5:.2f} V at PHO (a trip at power-up is harmless:'
          ' Q1 is off for 2.8 s and the string is reverse-protected)')
    fast_v = min(th['hmin'][0], th['lmin'][1])
    tg = taus
    for fmin in (10, 15):
        pkA, argA = peak_table(1, np.array([tau * fl]), fmin, ('A',))
        pkB, argB = peak_table(1, np.array([tau * fl]), fmin, ('B',))
        print(f'     fmin {fmin}: worst A {pkA[0]:.2f} V {argA[0]}, worst B {pkB[0]:.2f} V {argB[0]} at tau {tau * fl:.3f};'
              f' lowest trip {fast_v:.2f} V: margin {fast_v / max(pkA[0], pkB[0]) - 1:+.0%}')
    vmax = max(th['hmax'][0], th['lmax'][1])
    print('     stuck output (V at PHO): trip time slow corner / nominal / fast corner (ms, first order, numpy):')
    for A in (7.8, 10, 12, 14, 15, 16, 17):
        print(f'       {A:4.1f} V: {trip_time(A, vmax, tau * fh) * 1e3:6.0f} / {trip_time(A, 0.5 * (nom[0] + nom[2]), tau) * 1e3:6.0f} /'
              f' {trip_time(A, fast_v, tau * fl) * 1e3:6.0f}')
    return th, tau, fl, fh


# ----------------------------------------------------------------------------- (b) the chosen network in ngspice
TLP = dict(ron=0.045, coff=250e-12, ton=0.45e-3, toff=0.2e-3)          # TLP3555A typ (Rev.4.0.A, IF 5 mA, 25 C)
TLPMAX = dict(ron=0.1, coff=250e-12, ton=2e-3, toff=1e-3)              # TLP3555A max


def det_override(txt, cv, fac, side_stim=None):
    """om_phones2's deck with the chosen detector at a corner: cv = thresholds(detail)[k][2] (r1, r2, vref, ib, vh,
    vl), fac = (C_g factor, C_r factor); the window follows VREF6 at power-up; I_B injected into DET."""
    D = DESIGN
    for s in 'lr':
        txt = txt.replace(f'RD1{s} pho{s} sd{s} {{rd1}}', f'RD1{s} pho{s} sd{s} {cv["r1"]:.6g}')
        txt = txt.replace(f'RD2{s} sd{s} vref {{rd2}}', f'RD2{s} sd{s} vref {cv["r2"]:.6g}\nIBD{s} 0 sd{s} {2 * cv["ib"]:.4g}')
        txt = txt.replace(f'CDG{s} sd{s} 0 {{cd/4}}', f'CDG{s} sd{s} 0 {D["Cg"] * fac[0]:.6g}')
        txt = txt.replace(f'CDR{s} sd{s} vref {{3*cd/4}}', f'CDR{s} sd{s} vref {D["Cr"] * fac[1]:.6g}')
        if side_stim:
            txt = txt.replace(f'VS{s} src{s} 0 DC 0 AC 0 SIN(0 {{vsig}} {{fsig}} {{tsig}})', f'VS{s} src{s} 0 {side_stim}')
    vr = cv['vref']
    txt = txt.replace('BVREF vref 0 V=6.2*0.5*(1+tanh((V(vbp)-7.5)/0.4))', f'BVREF vref 0 V={vr:.5g}*0.5*(1+tanh((V(vbp)-7.5)/0.4))')
    txt = txt.replace('Bvh vh 0 V=V(vref)*(0.75+{vth}/24.8)', f'Bvh vh 0 V=V(vref)*{cv["vh"] / vr:.6g}')
    txt = txt.replace('Bvl vl 0 V=V(vref)*(0.75-{vth}/24.8)', f'Bvl vl 0 V=V(vref)*{cv["vl"] / vr:.6g}')
    assert txt.count(f'{cv["r1"]:.6g}') >= 2 and 'Bvh vh 0 V=V(vref)*' in txt and '{vth}' not in txt
    return txt


def pwl_halfsq(c, t0, w, edge=50e-6):
    return f'PWL(0 0 {t0} 0 {t0 + edge} {c} {t0 + w} {c} {t0 + w + edge} 0)'


def pwl_burst_sq(c, f, n, t0, edge=50e-6):
    """square burst of n + 1/2 cycles from phase 0"""
    pts = [(0, 0), (t0, 0)]
    T2 = 0.5 / f
    v = c
    for k in range(2 * n + 1):
        ta = t0 + k * T2
        pts += [(ta + edge, v), (ta + T2, v)]
        v = -v
    pts.append((pts[-1][0] + edge, 0))
    return 'PWL(' + ' '.join(f'{a:.6g} {b:.6g}' for a, b in pts) + ')'


DVECS = 'v(phol) v(phjl) v(sdl) v(vh) v(vl) v(flt) v(ssf) v(vpp) v(vpn) v(vref)'
DCOLS = ('t', 'phol', 'phjl', 'sdl', 'vh', 'vl', 'flt', 'ssf', 'vpp', 'vpn', 'vref')


def det_run(tag, cv, fac, cfg, p, tstop, stim=None, tstep=50e-6):
    import om_phones2 as P2
    q = dict(P2.PLAY0); q.update(P2.DETP); q.update(p); q.update(tdp=-1, tdn=-1)
    txt = P2.deck2('beh', cfg, q, '')
    txt = det_override(txt, cv, fac, stim)
    # 1 G from each op-amp output node: without it the DC point reports 'singular matrix: check node drvl' (gmin
    # stepping then recovers, but the round-3 rule rejects any run with that message)
    txt = txt.replace('\n.end\n', '\n') + 'RGDL drvl 0 1e9\nRGDR drvr 0 1e9\n' + P2.ns_play(cfg)
    return run_tran(txt, tag, tstop, tstep, tstep, DVECS, DCOLS)


def t_det_spice(th=None, tau=None, fl=None, fh=None):
    """the chosen network in om_phones2's deck (beh vmin 0): worst stimuli at the fast corner, stuck outputs at the
    slow and nominal corners"""
    import om_phones2 as P2
    if th is None:
        D = DESIGN
        Ra, Rb, Rc = ladder(D['vth'], D['R1'], D['R2'])
        th = thresholds(D['R1'], D['R2'], Ra, Rb, Rc, detail=True)
    print('\n(b5) the chosen network in ngspice (om_phones2 deck, beh vmin 0, PHONES at the top, TLP3555A element;'
          ' the window follows VREF6; I_B injected into DET; corner values from (b4))')
    fast_c = (0.9 * 0.8 * 0.92, 0.9 * 0.9 * 0.92)          # C_g, C_r: -10 % tolerance, DC bias, 85 C
    slow_c = (1.1 * 1.02, 1.1 * 1.02)
    D = DESIGN
    Ra, Rb, Rc = ladder(D['vth'], D['R1'], D['R2'])
    nomv = thresholds(D['R1'], D['R2'], Ra, Rb, Rc, tol=0, vref_tol=0, vio=0, ib=0, detail=True)['hmin'][2]
    rows = []
    # --- false trips at the fast corner (positive stimuli -> the high side, its lowest trip level)
    print(f'  fast corner (high side trips at +{th["hmin"][0]:.2f} V; C_g x {fast_c[0]:.3f}, C_r x {fast_c[1]:.3f}):'
          ' peak DET excursion referred to PHO, trip flag, PhotoMOS minimum conductance')
    cases = [('10 Hz half-square, 2x overdriven (CRS 9.57 V), 300R', pwl_halfsq(30 / GAIN, 0.1, 0.05), 300),
             ('10 Hz half-square, CRS swing 14 V, 300R', pwl_halfsq(14.0, 0.1, 0.05), 300),
             ('10 Hz half-square, full level 15 V, 300R', pwl_halfsq(15 / GAIN, 0.1, 0.05), 300),
             ('15 Hz square x20.5, full level, 300R (checker)', pwl_burst_sq(15 / GAIN, 15, 20, 0.1), 300),
             ('15 Hz square x20.5, 2x overdriven, 300R', pwl_burst_sq(30 / GAIN, 15, 20, 0.1), 300),
             ('10 Hz half-square, 2x overdriven, 32R', pwl_halfsq(30 / GAIN, 0.1, 0.05), 32)]
    for nm, st, rl in cases:
        d = det_run('detf', th['hmin'][2], fast_c, dict(out='ssr', det=True), dict(TLP, rl=rl), 1.6, stim=st)
        cv = th['hmin'][2]
        a = cv['r2'] / (cv['r1'] + cv['r2'])
        base = float(np.mean(d['sdl'][(d['t'] > 0.05) & (d['t'] < 0.095)]))
        exc = (d['sdl'] - base) / a
        trip_lvl = (cv['vh'] - base) / a
        print(f'    {nm:46s} PHO pk {np.max(np.abs(d["phol"])):5.2f} V | DET excursion {np.max(exc):+.3f} / {np.min(exc):+.3f} V'
              f' (trip at +{trip_lvl:.3f}) | flt max {np.max(d["flt"]):.3f} | ssf min {np.min(d["ssf"]):.3f}')
        rows.append((nm, float(np.max(exc)), trip_lvl, float(np.max(d['flt']))))
    # --- stuck outputs (slow and nominal corners): detector trip and PhotoMOS open (1e-4 of on-conductance)
    print('  stuck outputs at t = 50 ms, 32R (and 16R): detector trip / PhotoMOS below 1e-4 of its on-conductance (ms after'
          ' the fault), PHO and energy into the load until then')
    for nm, fk, rl in (('U27 out -> +VP 0.5R', 'u27p_l', 32), ('U27 out -> -VP 0.5R', 'u27n_l', 32),
                       ('U26A out -> +VP 10R', 'u26p_l', 32), ('U26A out -> -VP 10R', 'u26n_l', 32),
                       ('U27 out -> +VP 0.5R', 'u27p_l', 16)):
        for cn, side, fac, part in (('slow', 'hmax' if fk.endswith('p_l') and 'u2' in fk and fk[3] == 'p' else 'lmax', slow_c, TLPMAX),
                                    ('nom', None, (1.0, 1.0), TLP)):
            cv = th[side][2] if side else nomv
            d = det_run('dets', cv, fac, dict(out='ssr', det=True, fail=fk), dict(part, rl=rl, tfail=0.05), 0.5)
            t = d['t']
            tt = first_t(t, d['flt'] > 0.5)
            to = first_t(t, d['ssf'] < 1e-4)
            m = (t >= 0.05) & (t <= (to if to else 0.5))
            e = float(np.trapezoid(d['phjl'][m] ** 2, t[m]) / rl) if np.any(m) else float('nan')
            pk = float(np.max(np.abs(d['phol'][(t > 0.06) & (t < 0.1)])))
            print(f'    {nm:22s} {rl:3d}R {cn:4s}: PHO {pk:5.2f} V, trip {fmt_ms(tt, 0.05)}, open {fmt_ms(to, 0.05)};'
                  f' {e:.2f} J into the load')
    return rows


def first_t(t, cond):
    k = np.where(cond)[0]
    return float(t[k[0]]) if len(k) else None


def fmt_ms(x, t0=0.0):
    return '  never' if x is None else f'{(x - t0) * 1e3:7.1f} ms'


# ======================================================================================================= (c) VP window
# +VP: +VP - 68K - S_P - 29.4K - GNDD, 1u on S_P (20.5 ms); REF_P = VREF6 x 100K / 215K; comparator + S_P, - REF_P;
#      hysteresis 2M from DRV_H to REF_P.  -VP: VREF6 - 27K - S_N - 100K - -VP, 1u on S_N (21.3 ms); REF_N = VREF6 x
#      100K / 215K; comparator + REF_N, - S_N; hysteresis 2M from DRV_H to S_N. Trip at +/-9.5 V nominal.
VPW = dict(kp=29.4 / 97.4, rpp=68e3 * 29.4e3 / 97.4e3, cf=1e-6, rn1=27e3, rn2=100e3, rref=(115e3, 100e3), rh=2e6)


def vp_levels(vref=6.2, vl=15.0):
    """trip / release of the window at +VP and -VP (nominal parts), with DRV_H at vl when tripped"""
    W = VPW
    ra, rb = W['rref']
    ref = vref * rb / (ra + rb)
    rth = ra * rb / (ra + rb)
    ref_t = ref + (vl - ref) * rth / (rth + W['rh'])            # REF_P while tripped (hysteresis)
    p_trip, p_rel = ref / W['kp'], ref_t / W['kp']
    # -VP: S_N = (vref rn2 + vn rn1) / (rn1 + rn2); tripped adds (vl - S_N) rsn / (rsn + rh)
    n_trip = (ref * (W['rn1'] + W['rn2']) - vref * W['rn2']) / W['rn1']
    rsn = W['rn1'] * W['rn2'] / (W['rn1'] + W['rn2'])
    sn_rel = ref - (vl - ref) * rsn / (rsn + W['rh'])            # S_N must fall below this to release
    n_rel = (sn_rel * (W['rn1'] + W['rn2']) - vref * W['rn2']) / W['rn1']
    return p_trip, p_rel, n_trip, n_rel


def vp_override(txt, vref=6.2, vl=15.0):
    """replace om_phones2's ideal 12 V window by the filtered window with hysteresis (behavioural comparator)"""
    W = VPW
    ra, rb = W['rref']
    ref = vref * rb / (ra + rb)
    rth = ra * rb / (ra + rb)
    refh = ref + (vl - ref) * rth / (rth + W['rh'])
    rsn = W['rn1'] * W['rn2'] / (W['rn1'] + W['rn2'])
    snh = (vl - ref) * rsn / (rsn + W['rh'])
    old = 'Bvpok vpok 0 V=0.25*(1+tanh((V(vpl)-{vpth})/0.05))*(1+tanh((-{vpth}-V(vnl))/0.05))'
    assert old in txt
    sm_ = lambda x: f'0.5*(1+tanh(({x})/0.003))'
    new = '\n'.join([
        f'Bsp0 sp0 0 V=V(vpl)*{W["kp"]:.6g}', f'Rspf sp0 spf {W["rpp"]:.6g}', f'Cspf spf 0 {W["cf"]}',
        f'Bsn0 sn0 0 V=({vref}*{W["rn2"]}+V(vnl)*{W["rn1"]})/{W["rn1"] + W["rn2"]}', f'Rsnf sn0 snf {rsn:.6g}',
        f'Csnf snf 0 {W["cf"]}',
        # tripped (vpok < 0.5): REF_P raised to refh, S_N raised by snh; ok needs S_P > REF_P and S_N < REF_N
        f'Bvpt vpt 0 V=V(vpok) > 0.5 ? {sm_(f"V(spf)-{ref:.5g}")}*{sm_(f"{ref:.5g}-V(snf)")} : '
        f'{sm_(f"V(spf)-{refh:.5g}")}*{sm_(f"{ref:.5g}-V(snf)-{snh:.5g}")}',
        'Bvpk 0 vpok I=(V(vpt)-V(vpok))/10', 'Cvpk vpok 0 1u', 'Rvpk vpok 0 1e9'])
    return txt.replace(old, new)


def vp_run(tag, cfg, p, tstop, tstep, stim=None, vecs=None, cols=None, vref=6.2):
    import om_phones2 as P2
    q = dict(P2.PLAY0); q.update(P2.DETP); q.update(p)
    q.setdefault('tdp', -1); q.setdefault('tdn', -1)
    txt = P2.deck2('beh', cfg, q, '')
    D = DESIGN
    Ra, Rb, Rc = ladder(D['vth'], D['R1'], D['R2'])
    nomv = thresholds(D['R1'], D['R2'], Ra, Rb, Rc, tol=0, vref_tol=0, vio=0, ib=0, detail=True)['hmin'][2]
    txt = det_override(txt, nomv, (1.0, 1.0), stim)
    if cfg.get('vpok'):
        txt = vp_override(txt, vref)
    ns = P2.ns_play(cfg) + ('.nodeset v(vpok)=1 v(spf)=5.1 v(snf)=1.27\n' if cfg.get('vpok') else '')
    txt = txt.replace('\n.end\n', '\n') + 'RGDL drvl 0 1e9\nRGDR drvr 0 1e9\n' + ns
    vecs = vecs or 'v(phol) v(phjl) v(phor) v(phjr) v(vpp) v(vpn) v(flt) v(ssf) v(ok) v(vbp) v(vbn)' + (' v(vpok) v(spf) v(snf)' if cfg.get('vpok') else '')
    cols = cols or ('t', 'phol', 'phjl', 'phor', 'phjr', 'vpp', 'vpn', 'flt', 'ssf', 'ok', 'vbp', 'vbn') + (('vpok', 'spf', 'snf') if cfg.get('vpok') else ())
    return run_tran(txt, tag, tstop, tstep, tstep, vecs, cols)


def lpf(t, x, tau):
    y = np.empty_like(x); s = x[0]
    for i in range(len(x)):
        if i:
            a = math.exp(-(t[i] - t[i - 1]) / tau)
            s = a * s + (1 - a) * x[i]
        y[i] = s
    return y


def t_vp():
    print('\n=== (c) +/-VP window: filter, threshold and hysteresis against programme sag at the RAIL_OK edge ===')
    pt, pr, nt, nr = vp_levels()
    pt2, pr2, nt2, nr2 = vp_levels(vl=19.6)
    print(f'window (nominal parts): +VP trips below {pt:.2f} V, releases above {pr:.2f} V (DRV_H at 15 V; {pr2:.2f} V at'
          f' 19.6 V); -VP trips above {nt:.2f} V, releases below {nr:.2f} V ({nr2:.2f}); filters 20.5 / 21.3 ms;'
          ' VREF6 +/-5 % moves every level by +/-5 %, 1 % resistors by ~+/-2 %')
    print('(c1) programme sag (beh, om_phones2 deck with the chosen detector; both channels in phase; programme 2x'
          ' overdriven at CRS; +VBUS / -VBUS held at the level given): +VP / -VP at the amplifiers, raw and through the'
          ' window\'s 20.5 ms filter; margin = filtered extreme - trip level (nominal / with VREF6 +5 %)')
    print(f'  {"bus":>14s} {"load":>4s} {"programme":22s} {"+VP min":>8s} {"filt":>6s} {"-VP max":>8s} {"filt":>6s}'
          f' {"margin + / -":>14s} {"det":>4s}')
    sig = 30 / GAIN
    worst = 1e9
    # 0.1 V inside RAIL_OK's thresholds: om_phones2's behavioural RAIL_OK is a tanh, and its timer collapses when ok
    # is not ~1 (at 13.65 V the switch stayed open: found while debugging this section)
    for vb, vn in ((13.7, -14.4), (14.0, -14.6), (17.0, -17.0)):
        for rl in (16, 32):
            for nm, st in (('40 Hz sine', f'SIN(0 {sig:.4g} 40 0.02)'), ('20 Hz sine', f'SIN(0 {sig:.4g} 20 0.02)'),
                           ('40 Hz square', 'PULSE(-{0} {0} 0.02 50u 50u 12.45m 25m)'.format(f'{sig:.4g}')),
                           ('1 kHz sine', f'SIN(0 {sig:.4g} 1000 0.02)')):
                if vb == 17.0 and nm != '40 Hz square':
                    continue
                p = dict(TLP, rl=rl, tpp=-0.5, fallp=0.01, flp=vb, tpn=-0.5, falln=0.01, fln=-vn)
                try:
                    d = vp_run('vpsag', dict(out='ssr', det=True), p, 0.4, 20e-6, stim=st)
                except SimError as e:
                    print(f'  {vb:5.2f} / {vn:6.2f} {rl:3d}R {nm:22s} ERROR {str(e)[:100]}'); continue
                t = d['t']; m = t > 0.15
                fp = lpf(t, d['vpp'], 0.0205); fn = lpf(t, d['vpn'], 0.0213)
                mp = float(np.min(fp[m])) - pt; mn = nt - float(np.max(fn[m]))
                mp5 = float(np.min(fp[m])) - pt * 1.05; mn5 = nt * 1.05 - float(np.max(fn[m]))
                worst = min(worst, mp5, mn5)
                print(f'  {vb:5.2f} / {vn:6.2f} {rl:3d}R {nm:22s} {np.min(d["vpp"][m]):8.2f} {np.min(fp[m]):6.2f}'
                      f' {np.max(d["vpn"][m]):8.2f} {np.max(fn[m]):6.2f} {mp:+5.2f}/{mp5:+5.2f} {mn:+5.2f}/{mn5:+5.2f}'
                      f' {np.max(d["flt"]):4.2f}')
    print(f'  worst margin with VREF6 +5 %: {worst:+.2f} V')
    # --- (c2) open feed with the window (filtered, hysteresis) in silence and with programme
    print('\n(c2) an open R3 / R4 at t = 50 ms (beh, 32R, AQV / TLP element TLP3555A typ; the window as above, behavioural'
          ' comparator with hysteresis): window trip, PhotoMOS open (1e-4 of on-conductance), the jack\'s LF peak after the'
          ' fault (1 ms average, re before) and when it first exceeds 10 mV; the detector alone for comparison')
    for fk in ('r3', 'r4'):
        for prog, st in (('silence', None), ('0 dBu 1 kHz', 'SIN(0 {:.4g} 1000 0)'.format(0.7746 * 1.4142)),
                         ('2x overdriven 40 Hz', f'SIN(0 {sig:.4g} 40 0)')):
            for cfgn, cfg in (('window', dict(out='ssr', det=True, vpok=True, fail=fk)), ('det only', dict(out='ssr', det=True, fail=fk))):
                try:
                    d = vp_run('vpopen', cfg, dict(TLP, rl=32, tfail=0.05), 1.6 if prog == 'silence' else 0.8, 20e-6 if prog != 'silence' else 50e-6, stim=st)
                except SimError as e:
                    print(f'  {fk} {prog:20s} {cfgn:9s} ERROR {str(e)[:120]}'); continue
                t = d['t']
                per = 1e-3 if '1 kHz' in prog else (0.025 if '40' in prog else 1e-3)
                tu = np.arange(0.03, t[-1], 20e-6)
                j = np.interp(tu, t, d['phjl'])
                n = max(1, int(round(per / 20e-6)))
                lf = np.convolve(j, np.ones(n) / n, mode='same')
                pre = float(np.mean(lf[(tu > 0.035) & (tu < 0.045)]))
                post = tu > 0.05
                dev = np.abs(lf - pre)
                tw = first_t(t, d['vpok'] < 0.5) if 'vpok' in d else None
                to = first_t(t, (d['ssf'] < 1e-4) & (t > 0.05))
                tf = first_t(tu, post & (dev > 0.01))
                tdet = first_t(t, (d['flt'] > 0.5) & (t > 0.05))
                # what reaches the cans before the switch opened (LF part), and after it
                mb = post & (tu <= (to if to else tu[-1]))
                print(f'  {fk} {prog:20s} {cfgn:9s} window {fmt_ms(tw, 0.05)} det {fmt_ms(tdet, 0.05)} open {fmt_ms(to, 0.05)}'
                      f' | jack LF peak {np.max(dev[post]) * 1e3:8.1f} mV, first >10 mV {fmt_ms(tf, 0.05)},'
                      f' before open {np.max(dev[mb]) * 1e3 if np.any(mb) else 0:7.1f} mV | +VP {d["vpp"][-1]:6.2f} -VP {d["vpn"][-1]:6.2f} at end')


# ================================================================================ (d) fault set, transistor-level drive
# om_ctrl.control() (the as-built control at component level, on the master bus) + om_ctrl.bus_pwl() (the real bus of
# each event, cached from om_rails.py's full PSU + cable + console model) + om_phones2's two composites on +/-VP + the
# phones string at transistor level (R_ph, two PhotoMOS elements from om_ctrl.photomos(), BAW56, Q_sh / Q_d) + the
# detector (the chosen network, LM2901B as an open-collector comparator on +VL / GNDD) + the +/-VP window (dividers,
# 1 uF filters, LM393B, 2M hysteresis from DRV_H) all wired onto FLT_N. Overrides of om_ctrl's PhotoMOS table (this
# file only): TLP3555A added (Toshiba Rev.4.0.A: Ron 45 / 100 mohm, Coff 250 pF, tON 0.45 / 2 ms, tOFF 0.2 / 1 ms at
# IF 5 mA, RL 200R, 20 V; IFT 0.3 typ, IFC 0.2 typ / 0.1 min mA; fig. 16.1.7 / 16.1.8 for the IF and T shapes), its
# LED card (DLED_TLP above), and the AQV252G3S output capacitance corrected to 510 pF (ASCTB388E fig. 12; om_ctrl has
# 210 pF, the AQV252G's).
def pm_override(oc):
    """round 4 (default, item pmfix): the TLP3555A and the AQV252G3S's 510 pF are om_ctrl.PM entries with their figure
    data (thresholds and times moving with T), so nothing is added; round 3 (OM_PM_LEGACY=1): phones3's own entries,
    unchanged (_pm_override_r3)"""
    if not oc.PM_LEGACY:
        assert 'TLP3555A' in oc.PM and 'ifon_max' in oc.PM['TLP3555A'] and oc.PM['AQV252G3S']['coff'] == 510e-12
        return
    _pm_override_r3(oc)


def _pm_override_r3(oc):
    oc.PM['TLP3555A'] = dict(form='A', ron=(0.045, 0.1), coff=250e-12, ton=(0.45e-3, 2.0e-3), toff=(0.2e-3, 1.0e-3),
                             iref=5e-3, ifon=0.3e-3, ifoff=0.2e-3, test=(20.0, 200.0), a_on=0.85, kt_on=(1.1, 0.93),
                             kt_off=(0.8, 1.25), src='TLP3555A Rev.4.0.A (2026-04-07) p.4-7, read 2026-11-13 (phones3)')
    oc.PM['AQV252G3S'] = dict(oc.PM['AQV252G3S'], coff=510e-12)


def faults_deck(oc, event=None, fail=None, part='TLP3555A', corner='typ', vsig=0.0, fsig=1000.0, rl=32.0, tfail=0.02,
                det_cv=None, det_fac=(1.0, 1.0), window=True, ro=False):
    import om_phones2 as P2, om_phones as P1
    from om_drv import OA
    q = dict(P2.DEF2); q.update(P2.PLAY0); q.update(vsig=vsig, fsig=fsig, tsig=0.0, rl=rl, tfail=tfail, rfail=0.5)
    par = '.param ' + ' '.join(f'{k}={v}' for k, v in q.items())
    L = [f'* om_phones3 faults: event {event} fail {fail} part {part} {corner}', par, OA, P2.LMEB2, P1.OPX_BEH,
         oc.MODELS, oc.PM_MODELS, LEDM['PAN'], LEDM['TLP'], D4148, hfe_cards('typ'),
         '.model DBAV D(IS=2e-9 N=1.8 RS=0.8 CJO=2p)']
    # the bus
    if event:
        L.append(oc.bus_pwl(event, 0.0))
    else:
        L += ['VBUSP vbusp 0 17', 'VBUSN vbusn 0 -17']
    ctl, _ = oc.control(bp='vbusp', bn='vbusn', coils=0, master=True)
    # om_ctrl's 22 mA +/-VP idle load is the phones amplifiers' own quiescent current: the composites below draw it
    ctl = re.sub(r'^BRP vpp vpn .*$', '* (BRP removed: the phones composites are modelled)', ctl, flags=re.M)
    if fail in ('r3', 'r4'):
        rr = 'R3 vbusp vpp 2.2' if fail == 'r3' else 'R4 vbusn vpn 2.2'
        assert rr in ctl
        a, b = ('vbusp', 'vpp') if fail == 'r3' else ('vbusn', 'vpn')
        ctl = ctl.replace(rr, f'B{fail.upper()} {a} {b} I=(V({a})-V({b}))/2.2*0.5*(1-tanh((time-{tfail})/2e-6))+1e-9*(V({a})-V({b}))')
    L.append(ctl)
    # phones amplifiers on +/-VP (local 2 x (10u + 100n) per rail at the amps, as om_phones2)
    L += ['RFP vpp vpl 1m', 'RFN vnl vpn 1m', 'CLP vpl 0 20.2u', 'CLN vnl 0 20.2u']
    cfg = dict(out='none', fail=fail if fail and fail.startswith('u') else None)
    for s in 'lr':
        L += P2.side(s, cfg, q)
    # PhotoMOS: om_ctrl's element (TLP3555A's LED card swapped in)
    for s, la, lk in (('l', 'ph_led', 'n1'), ('r', 'n1', 'ph_k')):
        sub = oc.photomos(f'U{s.upper()}', part, corner)
        if part == 'TLP3555A':
            sub = sub.replace('DL la2 lk DLEDPM', 'DL la2 lk DLED_TLP')
        L.append(sub)
        L.append(f'XU{s.upper()} {la} {lk} pho{s} phj{s}_s PM_U{s.upper()}')
        assert f'RW{s} pho{s} phj{s} 1m' in '\n'.join(L)
    txt = '\n'.join(L)
    for s in 'lr':
        txt = txt.replace(f'RW{s} pho{s} phj{s} 1m', f'RJ{s} phj{s}_s phj{s} 1m\nRBD{s} phj{s} 0 10k')
    rph = RPH['TLP' if part == 'TLP3555A' else 'PAN']
    s_ = SHUNT
    D = DESIGN
    Ra, Rb, Rc = ladder(D['vth'], D['R1'], D['R2'])
    cv = det_cv or dict(r1=D['R1'], r2=D['R2'], ib=0.0)
    W = VPW
    ra, rb = W['rref']
    # comparator: open collector to GNDD, sinks when V(-) > V(+), works above 2 V of +VL; 16 mA typ, 6 mA min
    cmp = lambda nm, inp, inn: (f'B{nm} flt_n 0 I=0.5*(1+tanh((({inn})-({inp}))/0.5e-3))*0.5*(1+tanh((V(vlp)-2)/0.2))'
                                f'*16m*tanh(V(flt_n)/0.3)')
    E = ['* ---- phones string (transistor level)',
         f'RPH vbusp ph_led {rph}', 'DS ph_k rly_drv D1N4148', 'DAP ph_k ph_led D1N4148',
         f'RBE1 vlp qd_b {s_["rbe1"]}', f'RS qd_b flt_n {s_["rs"]}', 'QD drv_h qd_b vlp Q3906',
         f'RB2 drv_h sh_b {s_["rb2"]}', f'RBE2 sh_b 0 {s_["rbe2"]}', 'QSH ph_led sh_b 0 Q3904',
         'CFLT flt_n 0 100p',
         '* ---- DC detector (the chosen network, both sides) and its window ladder from VREF6',
         f'RLA vref6 vh {Ra}', f'RLB vh vl {Rb}', f'RLC vl 0 {Rc}']
    for s in 'lr':
        E += [f'RD1{s} pho{s} sd{s} {cv["r1"]:.6g}', f'RD2{s} sd{s} vref6 {cv["r2"]:.6g}',
              f'CDG{s} sd{s} 0 {D["Cg"] * det_fac[0]:.6g}', f'CDR{s} sd{s} vref6 {D["Cr"] * det_fac[1]:.6g}',
              cmp(f'CH{s}', 'V(vh)', f'V(sd{s})'), cmp(f'CL{s}', f'V(sd{s})', 'V(vl)')]
    if window:
        rsn = W['rn1'] * W['rn2'] / (W['rn1'] + W['rn2'])
        E += ['* ---- +/-VP window: dividers, 1 uF filters, references, 2M hysteresis from DRV_H',
              f'RP1 vpp spv {68e3}', f'RP2 spv 0 {29.4e3}', f'CSP spv 0 {W["cf"]}',
              f'RRA vref6 refp {ra}', f'RRB refp 0 {rb}', f'RHP drv_h refp {W["rh"]}',
              f'RN1 vref6 snv {W["rn1"]}', f'RN2 snv vpn {W["rn2"]}', f'CSN snv 0 {W["cf"]}',
              f'RRC vref6 refn {ra}', f'RRD refn 0 {rb}', f'RHN drv_h snv {W["rh"]}',
              cmp('CVP', 'V(spv)', 'V(refp)'), cmp('CVN', 'V(refn)', 'V(snv)')]
    if ro:   # D_ro: FLT_N -> RAIL_OK (1N4148 / BAS16): the shunt also follows RAIL_OK, whatever Q1 does
        E += ['DRO flt_n rail_ok D1N4148']
    E += ['.nodeset v(flt_n)=17 v(drv_h)=0 v(ph_led)=3.2 v(xul.x)=1 v(xur.x)=1 v(xul.h)=1 v(xur.h)=1 v(xul.u)=1.5'
          ' v(xur.u)=1.5 v(xul.w)=0 v(xur.w)=0 v(vpl)=16.9 v(vnl)=-16.9 v(sdl)=4.96 v(sdr)=4.96',
          'RGDL drvl 0 1e9', 'RGDR drvr 0 1e9']
    return txt + '\n' + '\n'.join(E) + '\n'


FVECS = ('v(vbusp) v(vbusn) v(rail_ok) v(rly_drv) v(ph_led) v(flt_n) i(v.xul.vf) v(xul.x) v(xur.x) v(phol) v(phjl) '
         'v(phor) v(phjr) v(vpp) v(vpn) v(sdl) v(sdr) v(mute_go)')
FCOLS = ('t', 'vbp', 'vbn', 'ok', 'drv', 'phled', 'flt', 'iled', 'xl', 'xr', 'phol', 'phjl', 'phor', 'phjr', 'vpp',
         'vpn', 'sdl', 'sdr', 'mgo')


def faults_run(tag, tstop, tstep=20e-6, **kw):
    import om_ctrl as oc
    pm_override(oc)
    txt = faults_deck(oc, **kw) + '.options reltol=1e-4 abstol=1e-10 vntol=1e-6 method=gear itl4=200 cshunt=1e-12\n'
    return run_tran(txt, tag, tstop, tstep, tstep, FVECS, FCOLS, timeout=1800)


def fault_summary(d, t_ev, rl, per=1e-3):
    """times after t_ev: RAIL_OK low, LED current below 0.1 mA, both PhotoMOS open (x < 0.02); the jack: LF peak (one
    programme period average, re its level before t_ev), first > 10 mV, energy into rl, and the PHO excursion held off"""
    t = d['t']
    tu = np.arange(max(t[0], t_ev - 0.01), t[-1], 20e-6)
    g = lambda k: np.interp(tu, t, d[k])
    n = max(1, int(round(per / 20e-6)))
    res = {}
    for s in 'lr':
        j = g(f'phj{s}')
        lf = np.convolve(j, np.ones(n) / n, mode='same')
        pre = float(np.mean(lf[(tu > t_ev - 0.008) & (tu < t_ev - 0.002)]))
        res[s] = (lf - pre, j)
    post = tu >= t_ev
    lfm = np.maximum(np.abs(res['l'][0]), np.abs(res['r'][0]))
    out = dict(
        t_ok=first_t(t, (d['ok'] < 0.0) & (t >= t_ev)), t_led=first_t(t, (d['iled'] < 1e-4) & (t >= t_ev)),
        t_open=first_t(t, (np.maximum(d['xl'], d['xr']) < 0.02) & (t >= t_ev)),
        t_det=first_t(t, (d['flt'] < 2.0) & (t >= t_ev)),
        lf=float(np.max(lfm[post])), first=first_t(tu, post & (lfm > 0.01)),
        e=float(max(np.sum(res['l'][1][post] ** 2), np.sum(res['r'][1][post] ** 2)) * 20e-6 / rl),
        pho=float(np.max(np.maximum(np.abs(g('phol')), np.abs(g('phor')))[post])),
        led_end=float(d['iled'][-1]))
    # did the switch close again after it first opened (Q1 back on, the LEDs re-lit)? and what reaches the jack after
    # the first opening + 1 ms (peak, instantaneous: programme, Coff feedthrough or a DC excursion)
    xo = np.maximum(d['xl'], d['xr'])
    if out['t_open'] is not None:
        rc = first_t(t, (t > out['t_open']) & (xo > 0.5))
        out['reclose'] = rc
        out['reopen'] = first_t(t, (t > rc) & (xo < 0.02)) if rc is not None else None
        a = tu >= out['t_open'] + 1e-3
        out['after'] = float(np.max(np.maximum(np.abs(res['l'][1]), np.abs(res['r'][1]))[a])) if np.any(a) else None
        out['iled_after'] = float(np.max(d['iled'][t > out['t_open']]))
    else:
        out.update(reclose=None, reopen=None, after=None, iled_after=None)
    return out


def fmv3(x):
    return '    -  ' if x is None else f'{x * 1e3:7.2f}'


def t_faults():
    import om_ctrl as oc
    print('\n=== (d) fault set with the transistor-level drive (om_ctrl.control() on the real bus of om_ctrl.bus_pwl(), the'
          ' phones string, shunt, detector and VP window at component level; om_phones2 beh composites, vmin 0; TLP3555A'
          ' element from om_ctrl.photomos() with the TLP3555A table added here) ===')
    print('times in ms after the event (the bus event t_ev, or the injected failure): RAIL_OK below 0 V, the LED current'
          ' below 0.1 mA, both PhotoMOS open (state x < 0.02: past the datasheet tOFF point), the detector / window pulling'
          ' FLT_N low; the jack: LF peak (1 ms average, re before), first > 10 mV, energy into 32R after the event,'
          ' the largest PHO held off')
    rows = []
    cases = [('-V crowbar (real bus)', dict(event='crow_n'), 0.06, oc.PRE),
             ('+V crowbar (real bus)', dict(event='crow_p'), 0.06, oc.PRE),
             ('mains-off, +V first', dict(event='off_pfirst'), 0.3, oc.PRE),
             ('mains-off, -V first', dict(event='off_nfirst'), 0.3, oc.PRE),
             ('one LRS stops: +V (rail lost)', dict(event='lrs_a'), 0.3, oc.PRE),
             ('one LRS stops: -V (rail lost)', dict(event='lrs_b'), 0.3, oc.PRE),
             ('U27 out -> +VP 0.5R', dict(fail='u27p_l'), 0.35, 0.02),
             ('U26A out -> -VP 10R', dict(fail='u26n_l'), 0.35, 0.02),
             ('R3 open (+VP feed)', dict(fail='r3'), 1.0, 0.02),
             ('R4 open (-VP feed)', dict(fail='r4'), 1.0, 0.02)]
    for nm, kw, span, tev in cases:
        for prog, ro in ((0, False), (1, False), (1, True)):
            if prog and kw.get('event', '').startswith('off'):
                continue
            if ro and not kw.get('event'):
                continue
            kw = dict(kw, ro=ro)
            vs = 0.7746 * 1.4142 if prog else 0.0
            try:
                d = faults_run('flt', tev + span, vsig=vs, **kw)
            except SimError as e:
                print(f'  {nm:32s} {"0dBu" if prog else "sil":4s} ERROR {str(e)[:160]}'); continue
            r = fault_summary(d, tev, 32)
            rows.append((nm, prog, r))
            ms = lambda x: '   -  ' if x is None else f'{(x - tev) * 1e3:6.2f}'
            rcl = '' if r.get('reclose') is None else f' RECLOSED {ms(r["reclose"])}-{ms(r["reopen"])}'
            print(f'  {nm:32s} {"0dBu" if prog else "sil":4s}{" +D_ro" if ro else "      "} ok {ms(r["t_ok"])} led {ms(r["t_led"])} open {ms(r["t_open"])}{rcl}'
                  f' flt {ms(r["t_det"])} | jack after open+1ms {fmv3(r["after"])} mV, LF {r["lf"] * 1e3:7.1f} mV first {ms(r["first"])}'
                  f' E {r["e"] * 1e6:8.2f} uJ | PHO {r["pho"]:5.2f} V | LED max after open {fmv3(r["iled_after"])} mA')
    return rows


# ================================================================================================= (e) the part, (f) BOM
PARTS = [
    # name, Ron typ / max (ohm), Coff at 0 V (F), ton typ / max, toff typ / max (s, IF 5 mA, 25 C), IF on max / off min (A),
    # LED VF at 5 mA 25 C, package, Digi-Key 2026-11-13 (phones2 checker's reading), source
    ('AQV252G3S', 0.033, 0.06, 510e-12, 1.8e-3, 5e-3, 0.15e-3, 0.5e-3, 3e-3, 0.2e-3, 1.14, 'SOP6 6.3 x 4.4, P2.54 (pin 3 NC)',
     'Active, 2,221 in stock, $10.81 / $9.63 (10), 23 wk', 'ASCTB388E 202204 p.2, fig. 12'),
    ('AQY212G3HS', 0.08, 0.15, 230e-12, 2.2e-3, 7.5e-3, 0.12e-3, 0.5e-3, 3e-3, 0.2e-3, 1.14, 'SOP4 4.3 x 4.4, 6.8 over leads, P2.54',
     'Active, 258 in stock (tube), $9.29 / $8.28, 23 wk', 'ASCTB133E 202601 p.2-4 (fig. 2-4, 7, 10-12)'),
    ('TLP3555A', 0.045, 0.10, 250e-12, 0.45e-3, 2e-3, 0.2e-3, 1e-3, 3e-3, 0.1e-3, 1.55, 'DIP4 SMD (TP1): 4.58 x 6.4, 10.0 over leads, P2.54',
     'Active, ~3,000 in stock, $3.38-3.58', 'Toshiba Rev.4.0.A 2026-04-07 p.3-7, 12'),
]


def t_part():
    print('\n=== (e) the part: AQV252G3S / AQY212G3HS / TLP3555A (hand calculation on the linear network: PHO is the'
          ' composite\'s feedback point, so the switch sees ~0 ohm of source; open: Coff into the load || 10K bleed || 220 pF) ===')
    print(f'{"part":11s} {"closed loss 32R / 16R dB (typ / max Ron)":>42s} {"open 1 kHz: 32R / 300R / 10K only":>36s}'
          f' {"open 20 kHz: 32R / 300R":>25s} {"toff max":>8s}')
    for nm, rt, rm, co, tnt, tnm, tft, tfm, ifon, ifoff, vf, pkg, stock, srcd in PARTS:
        cl = lambda rl, r: 20 * math.log10(rl / (rl + r))
        def op(rl, f):
            zl = 1 / (1 / complex(rl) + 1 / 10e3 + 2j * math.pi * f * 220e-12)
            zc = 1 / (2j * math.pi * f * co)
            return 20 * math.log10(abs(zl / (zl + zc)))
        print(f'{nm:11s} {cl(32, rt):8.3f} / {cl(32, rm):6.3f}  {cl(16, rt):8.3f} / {cl(16, rm):6.3f}      '
              f'{op(32, 1e3):7.1f} / {op(300, 1e3):6.1f} / {op(1e9, 1e3):6.1f}      {op(32, 2e4):7.1f} / {op(300, 2e4):6.1f}'
              f' {tfm * 1e3:6.2f} ms')
    print('\npackage, lifecycle, stock and price (Digi-Key pages read 2026-11-13 by the phones2 checker; datasheets read here):')
    for nm, rt, rm, co, tnt, tnm, tft, tfm, ifon, ifoff, vf, pkg, stock, srcd in PARTS:
        print(f'  {nm:11s} {pkg:48s} LED {vf:.2f} V at 5 mA; IFon max {ifon * 1e3:.0f} mA, turn-off min {ifoff * 1e3:.1f} mA |'
              f' {stock} | {srcd}')
    print('\ncrowbar margin (om_ctrl.out common timing table, real bus, AQV252G3S on a c3 string): the phones switch opens'
          ' 0.16 (typ) / 0.51 (max) ms after the SCR fires; PHO first moves 6.5 ms (ti) / 7.8-9.0 ms (beh) later (round 1-2).'
          ' TLP3555A toff max 1 ms (25 C; ~1.25 ms at 0 C by fig. 16.1.8): still >= 5 ms of margin - BUT see (d): in a -V'
          ' crowbar om_ctrl\'s control turns Q1 back on from 0.69 to 8.89 ms (MUTE_GO is still high and RAIL_OK can only fall'
          ' to -VL + V_OL ~ +0.5 V), so the string re-lights unless the shunt also follows RAIL_OK (D_ro).')


def t_bom():
    D = DESIGN
    Ra, Rb, Rc = ladder(D['vth'], D['R1'], D['R2'])
    print('\n=== (f) parts list for phones option D (per master; K6, R137, D22 DNP) ===')
    rows = [
        ('U_L, U_R', 2, 'TLP3555A(TP1,F) photorelay, DIP4 SMD (alt. AQY212G3HSX SOP4)', 'PHO_x -> PHJ_x (pins 3 / 4); LED 1 -> 2'),
        ('R_ph', 1, '1K69 1 % 1210 0.5 W (1K8 for the Panasonic parts)', '+VBUS -> PH_LED; 0.23 W while shunted at 19.7 V'),
        ('D_s / D_ap', 1, 'BAW56 (common anode, SOT-23)', 'A = PH_K; K1 -> RLY_DRV (series), K2 -> PH_LED (anti-parallel)'),
        ('Q_sh', 1, 'MMBT3904 (SOT-23)', 'C PH_LED, E GNDD, B 10K from DRV_H + 47K B-E'),
        ('Q_d', 1, 'MMBT3906 (SOT-23)', 'E +VL, B 47K to FLT_N + 47K B-E, C DRV_H'),
        ('R_rs, R_be1, R_b2, R_be2', 4, '47K, 47K, 10K, 47K 0805', 'shunt drive'),
        ('D_ro', 1, 'BAS16 (SOD-323) or 1N4148W', 'FLT_N -> RAIL_OK: the shunt follows RAIL_OK as well (see (d))'),
        ('U_det', 1, 'LM2901B (SOIC-14) on +VL / GNDD + 100 nF', 'L-high, L-low, R-high, R-low onto FLT_N'),
        ('R1 x2, R2 x2', 4, f'{D["R1"] / 1e3:.0f}K, {D["R2"] / 1e3:.0f}K 1 % 0805', 'PHO_x -> DET_x -> VREF6'),
        ('C_g x2, C_r x2', 4, f'{D["Cg"] * 1e6:.1f} uF, {D["Cr"] * 1e6:.1f} uF X7R 50 V 1206', 'DET_x -> GNDD, DET_x -> VREF6'),
        ('ladder', 3, f'{Ra / 1e3:.3g}K, {Rb / 1e3:.3g}K, {Rc / 1e3:.3g}K 1 % 0805', 'VREF6 - VH - VL - GNDD'),
        ('U_vp', 1, 'LM393B (SOIC-8) on +VL / GNDD + 100 nF', '+VP and -VP comparators onto FLT_N'),
        ('VP window R', 10, '68K, 29.4K (+VP); 27K, 100K (-VP); 2 x (115K + 100K) refs; 2 x 2M hysteresis; 0805 1 %', ''),
        ('VP window C', 2, '1 uF X7R 25 V 0805', 'S_P, S_N filters (20 ms)'),
        ('bleeds', 2, '10K 0805', 'PHJ_x -> PHONESGND (muted feedthrough into a high-impedance load; phones2 BOM omitted them)'),
        ('decoupling', 2, '100 nF 0805', 'U_det, U_vp'),
    ]
    n = 0
    for ref, q, part, note in rows:
        n += q
        print(f'  {ref:24s} x{q:<2d} {part:72s} {note}')
    print(f'  total {n} placed parts (+2 PhotoMOS counted); DNP: K6, R137, D22 (3 parts stay on the BOM as DNP)')
    print('  new nets: PH_LED, PH_K, PH_N1 (LED middle), FLT_N, DRV_H, QD_B, SH_B, DET_L, DET_R, VH_D, VL_D, S_P, S_N, REF_P,'
          ' REF_N; PH_LED / PHJ_x Default, the DET / ladder / window nodes high impedance (HighZ class, as DETECTOR)')
    print('  supply: +VBUS 5.4-9.4 mA string (K6\'s 9.0 mA coil removed), +VL ~1.5 mA comparators typ (2.6 mA max), +2 mA in a'
          ' fault (R_b2); VREF6 ~0.14 mA (ladder 62 uA, refs 2 x 29 uA, DET 2 x 8 uA)')


# ============================================================================================================== main
SECTIONS = ['shunt', 'det', 'detspice', 'vp', 'faults', 'part', 'bom']


def t_detspice():
    t_det_spice()


if __name__ == '__main__':
    want = sys.argv[1:] or SECTIONS
    for s in want:
        globals()['t_' + s]()
    print(f'\nrejected ngspice runs: {len(REJECTED)}' + (''.join(f'\n  {t}: {m}' for t, m in REJECTED) if REJECTED else ''))
