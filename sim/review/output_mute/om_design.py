"""Output mute without relays in the signal path (docs/proposals/output_mute_proposal.md), workflow item "design":
the open details of the signed-off design (option 4-c2 for K1-K5, phones option D, the control fix QG, R55 4M7; sign-off
2026-11-13) pinned down by simulation before the end-to-end deck is built. Round-4 PhotoMOS model (item pmfix).

Run:  cd sim/review/output_mute && python3 om_design.py [SECTION ...] > om_design.out
      SECTION = parts coil thr busq mon cm q1 rph timer glitch latch clamp extra; none = all, in this order.
      Repair pass (2026-11-14, after the check): the G6K guarantee is now applied in BOTH readings (ampere-turns =
      'design', and the literal per-coil voltage = 'strict'); the drive gains a bus qualifier (UM-D, the LM2901B's
      spare section) that closes the strict reading's window; the threshold is also stated as a coil current (thr);
      dips at the bbm RC's fast end (glitch); latent monitor faults, 25 C rows, operate time near the threshold (mon,
      extra); the comparators' common-mode headroom (cm); the +VBUS cost (extra).
      At most 2 ngspice processes at once (OM_CTRL_JOBS, default 2); 'ngspice' on PATH (the shim). Raw files: raw/
      (deleted after reading). Every run is checked as om_ctrl.run() does (no 'aborted' / 'Timestep too small' /
      'singular matrix' / 'doAnalyses' / 'run simulation(s) aborted', time vector strictly increasing up to tstop, no
      '.options interp', no 'linearize'; om_phones3.run_tran for the phones decks, plus a strictly increasing check);
      rejected runs are counted per section and in total.

THE DESIGN THIS FILE SETTLES (provisional references; every value is checked in the section named):
  control  Q1 MMBT3904 -> BC817-40 (same SOT-23 B-E-C pinout; R58 / R59 / R240 4K7 as built)              (q1)
           QG BSS138 in Q1's emitter, gate from RAIL_OK through RG1 1M, RG2 470K -> 1M to GNDD                (q1)
           R55 2M2 -> 4M7 (provisional): MUTE_T states and spread                                               (timer)
  c2       K1-K5 G6K-2F-Y as shunts; their series resistors R46-R48, R127, R128 560R -> 280R              (coil)
           coil-current monitor (fail-safe interlock, point 2): UM LM2901B on +VL / GNDD; UREF LM4040-2.0
           (2.048 V) from +VBUS to MON_X, RX 47K to GNDD; DM1-DM5 BAS16 from each coil top (K1_T..K5_T) to MON_M
           (max-selector = the lowest coil current), RMM 470K to GNDD; DMR BAS16 MON_X -> MON_R, RMR 470K; UM-A
           (+ MON_M, - MON_R) sinks MON_EN when every coil carries >= 7.34-7.69 mA (thr): QEN MMBT3906 (REN1 10K B-E, REN2 4K3
           to MON_EN) then feeds the three A strings (VS); UM-B (+ MON_R, - MON_M) empties C_g (G2) whenever a coil is
           short of it, so A closes at least one bbm delay after the last relay reached its guaranteed pull-in
           current; UM-C (+ MON_N, - VREF6) + 5 BAW56 halves (min-selector, MON_N 1M to +VL) also empties C_g when a
           coil top sits implausibly low (its series resistor open: the coil pulls it to RLY_DRV)       (coil, thr, mon)
           bus qualifier (repair pass; the strict reading): UM-D (+ MON_V, - MON_Q) empties C_g while the drive voltage
           V_D = +VBUS - RLY_DRV (across R_s + coil) is under 15.20 V: UREF2 LM4040-2.0 with its anode on RLY_DRV and
           RQ 47K from +VL (MON_Q = RLY_DRV + 2.048 V), RD1 64K2 / RD2 10K0 0.1 % from +VBUS to RLY_DRV (MON_V)  (busq)
           the A strings (S_main / S_cr 1K0, S_mono 1K3), Q2 (BSS138), R_g 2M2 / C_g 47n, Q_r as om_opt4hw; R_pu 4K7
  phones   R_ph 1K5 recommended (1210; the system runs use 1K69: Q1's load +1.2 mA at most), TLP3555A x 2, BAW56
           (D_s / D_ap), Q_d / Q_sh shunt as om_phones3                                                     (rph)
           latch: QL MMBT3904 (FLT_N to GNDD), RL1 470K from DRV_H, RL2 100K B-E, a BAV199 (clamp GNDD ->
           QL_B and steering QL_B -> RL3), RL3 22K to MUTE_GO: a detector or window trip holds DRV_H high
           until MUTE_GO goes low                                                                            (latch)
           +/-VP rail clamp: BAT54S (common GNDD; D1 -VP -> GNDD, D2 GNDD -> +VP)                                (clamp)
  RAIL_OK  glitches of 0.005-0.5 ms with the final drive: no filter needed                                   (glitch)

MODELS (labels used in every table; ESTIMATES unless a datasheet is named):
  ctrl      om_ctrl.control(): the as-built control at component level (values asserted against master.net there),
            sim/mute.cir's device cards; CMP (LM393B / LM2901B) isnk 16 mA typ / 6 mA min (the datasheet's 6 mA at VOL
            1.5 V held at any VOL: the minimum-sink corner); QG / Q2 / Q_r and the strings as om_opt4hw.
  Q1        '3904' sim/mute.cir's MMBT3904 card; '3904ds' BF scaled to onsemi MMBT3904LT1/D Rev. 15 p.2's minimum
            interpolated at 70 mA (42.9); 'bc817' NXP's BC817-40 card (LTspice standard.bjt, XTB 0); 'bc817m' its BF
            scaled to hFE 250 at 100 mA (BC817-40 minimum, Nexperia data sheet NOT ON DISK: est.) with XTB 1.5;
            'bss' a BSS138 (level-1 card below) in Q1's place.
  QG / Q2   BSS138 (onsemi BSS138/D Rev. 7): VGS(th) 0.8 / 1.3 / 1.5 V, RDS(on) 1.0 / 6.0 ohm at 4.5 V; level-1 cards of
            om_opt4hw ('typ' Vth 1.3 V KP 0.31, 'max' Vth 1.5 V KP 0.056, 'min' Vth 0.8 V KP 0.27 = 1 ohm at 4.5 V).
  G6K       Omron G6K (on disk) p.2: G6K-2F-Y DC12 1,315 ohm +/-10 % and 9.1 mA rated at 23 C, must operate 80 % max,
            must release 10 % min (coil at 23 C), max voltage 150 % ("instantaneous"; p.4: "not a continuous voltage");
            p.4 figure (10 G6K-2G samples): must operate mean 52.5 -> 76.5 %, max 55 -> 81 % of 12 V from -40 to 70 C.
            Pull-in rules as a coil CURRENT (operate is set by ampere-turns; the +/-10 % is the wire, not the turns):
              copper  80 % x 12 V on a +10 % coil at 23 C: 6.637 mA at any T (the voltage guarantee carried with the
                      copper);   fig  the same 80 % moved with the p.4 'max' line's ratio to its 23 C value;
              design  max(copper, fig) = 6.73 mA at 0 C, 6.64 mA from 23 C on (the ampere-turns reading);
              strict  the literal reading (repair pass): every coil needs 80 % x 12 V x max(Rc(T) / Rc(23), fig ratio)
                      ACROSS ITSELF, = design x 1.1 / krc as a current (a -10 % coil: 8.11 mA). No current threshold
                      serves both coil extremes; the bus qualifier covers it as a voltage (busq).
              allowance: the guarantee x 1.05 (a definite force margin for the armature near the threshold, est.).
            Self-heating: coil temperature = ambient + theta x I^2 Rc, theta 120 C/W (ESTIMATE: no Omron figure on disk;
            200 C/W as a sensitivity). Transient relays: om_ctrl.g6k with its pick-up current forced to a rule, its
            latch leak removed (g6k_mon(): the operate / release timers run only once the latch has flipped).
  monitor   LM4040-2.0 as 2.020 V + a diode of IS 0.1 mA, flat in T (2.048 V +/-7 mV over 0.2-0.4 mA); band (est.,
            LM4040 datasheet not on disk) +/-2.4 %: B grade 0.2 % + 100 ppm/C x 45 C, R_s 1 %, BAS16 VF match 10 mV,
            LM2901B VIO 5.5 mV (SLCS006Z, on disk); comparator = CMP; BAS16 = the 1N4148 card; QEN = om_phones3's
            2N3906 card ('min' = BF x 0.4, est.). LM2901B input bias 25 nA max (SLCS006Z family table): <= 12 mV on
            the 470K nodes, the same direction on both inputs. Bus qualifier band (est.) +/-1.6 %: LM4040B 0.2 % +
            100 ppm/C x 60 C, RD1 / RD2 0.1 % (0.17 %) + 25 ppm/C tracking (0.3 %), VIO 5.5 mV (0.27 %).
  LEDs      om_opt4hw's Panasonic card (AQW212S, VF max +0.15 V; +0.25 V = om_pmfix's worst) and om_phones3's TLP3555A
            card (VF +0.16 / -0.14 V); PhotoMOS states: om_ctrl round 4 (r4) tracker, corners typ / max / min / fon.
  phones    om_phones3's (d) fault deck (om_phones2 beh composites, vmin 0, on om_ctrl's bus): the phones string,
            Q_d / Q_sh, the detector (LM2901B) and the +/-VP window (LM393B), comparators on +VL / GNDD, with this
            file's control, c2 load, latch and clamp patched in; TLP3555A elements photomos(dc=1).
  bus       om_ctrl's cached om_rails events (16.72 V at the master in play, beh0 PSU); lowest normal +VBUS 16.0 V
            (est.: LM1084 VREF 1.225 V full-range minimum (TI LM1084 datasheet, on disk), R1 / R2 1 % against it,
            cable + SS54 drops at the 4.54 A worst load scaled from om_rails' 0.24 V at the typical load); RAIL_OK's
            lowest +V threshold 12.512 V (D7 5.8 V est., R50 / R51 1 %; om_pmfix).
  DUT       the main L Sense node's first move (> 10 mV) after a crowbar: 1.66 ms (bdm0, the earliest of beh0 / bds0 /
            bdm0; om_ctrl.out (6)); below +/-4.5 V of supply the DRV135 models disagree (model-dependent).
"""
import os, re, sys, math, time, json, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(HERE)
import om_ctrl as oc                                        # noqa: E402
import om_opt4hw as H                                       # noqa: E402
import om_phones3 as P3                                     # noqa: E402

SCR = os.environ.get('OM_SCRATCH', os.path.join(HERE, 'raw', 'design'))     # scratch files of the study
JOBS = min(2, int(os.environ.get('OM_CTRL_JOBS', '2')))
LTLIB = os.environ.get('LTSPICE_LIB', os.path.expanduser('~/Library/Application Support/LTspice/lib/cmp'))
REJ = []
COUNT = {'runs': 0}
# om_ctrl.run() does not reject a transient whose initial operating point failed (ngspice prints 'source stepping
# failed' and carries on from a non-converged point); this file rejects it too (om_ctrl.BAD extended in this process)
oc.BAD = tuple(oc.BAD) + ('source stepping failed',)
P3.BAD = tuple(P3.BAD) + ('source stepping failed',)


def _call(arg):
    fn, job = arg
    for L in (oc.REJECTED, H.REJECTED, P3.REJECTED):
        del L[:]
    try:
        r = fn(job)
    except (oc.SimError, P3.SimError) as e:
        r = ('ERROR', str(e)[:400])
    return r, list(oc.REJECTED) + list(H.REJECTED) + list(P3.REJECTED)


def pool(fn, jobs):
    """fn(job) for every job in at most JOBS processes; the children's rejected runs land in REJ"""
    from concurrent.futures import ProcessPoolExecutor
    if not jobs:
        return []
    with ProcessPoolExecutor(max_workers=JOBS) as ex:
        res = list(ex.map(_call, [(fn, j) for j in jobs]))
    out = []
    for r, rej in res:
        REJ.extend(rej)
        COUNT['runs'] += 1
        out.append(r)
    return out


def sub1(txt, old, new):
    assert txt.count(old) == 1, (old, txt.count(old))
    return txt.replace(old, new)


def ok(r):
    return not isinstance(r, tuple)


# ===================================================================================================== device models
def lt_model(fname, name, rename):
    """one .model card from LTspice's component library (read at run time, not copied), ngspice-friendly"""
    lines = open(os.path.join(LTLIB, fname), 'rb').read().decode('latin-1').replace('\r', '').split('\n')
    cards, cur = [], None
    for l in lines:
        if l.startswith('+') and cur is not None:
            cur += ' ' + l[1:]
        else:
            if cur is not None:
                cards.append(cur)
            cur = l
    for c in cards:
        m = re.match(r'(?i)\s*\.model\s+(\S+)\s+(.*)$', c)
        if m and m.group(1).lower() == name.lower():
            body = re.sub(r'(?i)\b(mfg|type|Vds|Ron|Qg|Vceo|Icrating|Iave|Vpk)\s*=\s*[^\s)]+', '', m.group(2))
            return f'.model {rename} {body}'
    raise KeyError(f'{name} not in {fname}')


Q3904_BODY = ('IS=6.734f XTI=3 EG=1.11 VAF=74.03 BF={bf} NE=1.259 ISE=6.734f IKF={ikf} XTB=1.5 BR=.7371 NC=2 ISC=0 '
              'IKR=0 RC=1 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75 TR=239.5n TF=301.2p ITF=.4 VTF=4 '
              'XTF=2 RB=10')
CAL = {}
CAL_FILE = os.path.join(oc.RAW, 'om_design_cal.json')


def q1_card(kind, name='QQ1'):
    if kind == '3904':
        return f'.model {name} NPN({Q3904_BODY.format(bf=416.4, ikf="66.78m")})\n'
    if kind == '3904ds':
        bf, ikf = CAL['3904ds']
        return f'.model {name} NPN({Q3904_BODY.format(bf=f"{bf:.5g}", ikf=f"{ikf:.5g}")})\n'
    card = lt_model('standard.bjt', 'BC817-40', name)
    if kind == 'bc817':
        return card + '\n'
    if kind == 'bc817m':
        bf0 = re.search(r'BF=([0-9.eE+-]+)', card).group(1)
        card = card.replace(f'BF={bf0}', f'BF={float(bf0) * CAL["bc817m"]:.5g}')
        card = card.replace('XTB=0 ', 'XTB=1.5 ')
        assert 'XTB=1.5' in card
        return card + '\n'
    raise KeyError(kind)


def hfe_sweep(card, T=25.0, vce=1.0, ibmax=25e-3, tag='hfe'):
    out = os.path.join(oc.RAW, f'om_design_{tag}_{os.getpid()}.txt')
    cir = out.replace('.txt', '.cir')
    deck = (f'* om_design hFE sweep\n{card.replace("QQ1", "QX")}\nVC c 0 {vce}\nIB 0 b 1u\nQ1 c b 0 QX\n'
            f'.options temp={T} tnom=27\n.control\nset noaskquit\nset wr_singlescale\ndc IB 1e-6 {ibmax} 2.5e-6\n'
            f'wrdata {out} i(VC)\nquit\n.endc\n.end\n')
    open(cir, 'w').write(deck)
    r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=120)
    low = (r.stdout + r.stderr).lower()
    bad = [b for b in oc.BAD if b in low]
    if bad or not os.path.exists(out):
        oc.REJECTED.append((tag, ','.join(bad) or 'no output'))
        raise oc.SimError(f'{tag}: {bad}')
    d = np.loadtxt(out, ndmin=2)
    os.unlink(out); os.unlink(cir)
    ib, ic = d[:, 0], -d[:, 1]
    return ic, ic / ib


def hfe_at(card, ic, T=25.0, vce=1.0):
    icv, h = hfe_sweep(card, T, vce)
    if icv[-1] <= ic:
        return float(ic / 25e-3 * 0.999)
    return float(np.interp(ic, icv, h))


def calibrate():
    """'3904ds': BF scaled so that hFE(70 mA, 1 V, 25 C) = the datasheet minimum interpolated there (60 @ 50 mA and
    30 @ 100 mA, log-log: 42.9; a Gummel-Poon card cannot hold both points). 'bc817m': BF factor for hFE 250 at 100 mA
    (Nexperia BC817-40 minimum, ESTIMATE)"""
    if os.path.exists(CAL_FILE):
        CAL.update(json.load(open(CAL_FILE)))
        if CAL.get('ver') == 2:
            return
    CAL.clear()
    card = lambda k: f'.model QQ1 NPN({Q3904_BODY.format(bf=f"{416.4 * k:.6g}", ikf="66.78m")})\n'
    k = 0.3
    target = hfe_min('3904', 70e-3, 25.0)
    for _ in range(6):
        k *= target / hfe_at(card(k), 70e-3)
    CAL['3904ds'] = (416.4 * k, 66.78e-3)
    b = lt_model('standard.bjt', 'BC817-40', 'QQ1')
    k = 250.0 / hfe_at(b + '\n', 100e-3)
    for _ in range(4):
        CAL['bc817m'] = k
        k *= 250.0 / hfe_at(q1_card('bc817m'), 100e-3)
    CAL['bc817m'] = k
    CAL['ver'] = 2
    json.dump(CAL, open(CAL_FILE, 'w'))


HFE3904 = [(0.1e-3, 40.0), (1e-3, 70.0), (10e-3, 100.0), (50e-3, 60.0), (100e-3, 30.0)]


def hfe_min(kind, ic, T):
    """datasheet minimum hFE at IC (VCE 1 V) and T: MMBT3904 p.2 table, log-log interpolated, x0.90 at 0 C (fig. 15);
    BC817-40 250 at 100 mA (Nexperia, ESTIMATE: not on disk), flat below, x0.80 at 0 C"""
    kt = 1.0 if T >= 25 else (1.0 - 0.10 * (25 - T) / 25 if kind.startswith('3904') else 1.0 - 0.20 * (25 - T) / 25)
    if kind.startswith('bc817'):
        return 250.0 * kt
    pts = HFE3904
    if ic <= pts[0][0]:
        return pts[0][1] * kt
    for (i0, h0), (i1, h1) in zip(pts, pts[1:]):
        if ic <= i1:
            f = math.log(ic / i0) / math.log(i1 / i0)
            return math.exp(math.log(h0) + f * (math.log(h1) - math.log(h0))) * kt
    return pts[-1][1] * (pts[-1][0] / ic) * kt


LED_DV = {'typ': 0.0, 'max': 0.15, 'vmax': 0.25, 'min': -0.15}


def aqw_led(corner):
    IS = H.LED_IS['pan'] * math.exp(-LED_DV[corner] / (H.N_LED * H.VT25))
    return f'.model DL_AQW_{corner} D(IS={IS:.4e} N={H.N_LED} RS={H.LED_RS["AQW212S"]} EG=1.47 XTI=3 CJO=30p)\n'


_EXTRA = []


def extra_models():
    if not _EXTRA:
        _EXTRA.append('\n'.join([
            P3.Q3906.format(s='M', bf=P3.BF_TYP['3906']), P3.Q3906.format(s='MLO', bf=P3.BF_TYP['3906'] * 0.4),
            lt_model('standard.dio', 'BAV199HY', 'DBAV199'), lt_model('standard.dio', 'BAT54', 'DBAT'),
            '.model DBAW D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100)']) + '\n')
    return _EXTRA[0]


# ===================================================================================================== the design
BUILT = dict(r55=2.2e6, c57=2.2e-6, r57=22e6, r58=4.7e3, r59=4.7e3, r240=4.7e3, q1='3904', qg=True, rg1=1e6, rg2=470e3,
             rpu=4.7e3, rser=560.0, rph=1690.0, latch=False, isnk='16m', vz=6.2, r50=1.0, r51=1.0, mon=False)
MON = dict(vref=2.048, kref=1.0, rx=47e3, rm=470e3, ren1=10e3, ren2=4.3e3, vio=0.0, qen='typ', gross=True, rn=1e6,
           busq=True, rd1=64.2e3, rd2=10e3, rq=47e3, kq=1.0, vioq=0.0, latent=None)
MON_TOL = 0.0241            # threshold band (est.): LM4040B 0.2 % + 100 ppm/C x 45 C + R_s 1 % + BAS16 match 10 mV
                            # (0.49 % of 2.048 V) + LM2901B VIO 5.5 mV (0.27 %)
BUSQ_TOL = 0.016            # bus qualifier band (est.): LM4040B 0.2 % + 100 ppm/C x 60 C + RD1 / RD2 0.1 % and 25 ppm/C
                            # tracking + VIO 5.5 mV


def busq_vth(m=None):
    """the bus qualifier's nominal threshold on V_D = +VBUS - RLY_DRV (V)"""
    m = dict(MON, **(m or {}))
    return 2.048 * m['kq'] * (m['rd1'] + m['rd2']) / m['rd2']
SIGNED = dict(BUILT, r55=4.7e6)                                         # c2 as signed off (om_opt4hw's drive)
FINAL = dict(BUILT, r55=4.7e6, q1='bc817', rg2=1e6, latch=True, rser=280.0, mon=True)
STR_LINE = [('S_main', 4, 1000.0), ('S_cr', 4, 1000.0), ('S_mono', 2, 1300.0)]
LATCH = dict(rl1=470e3, rl2=100e3, rl3=22e3)
LOWTHR = dict(vz=5.8, r50=0.99, r51=1.01)       # RAIL_OK's lowest +V threshold (om_pmfix: 12.512 V)
V_LOW = 12.53                                   # 20 mV over it
V_NLO, V_NOM, V_NHI, V_PEAK = 16.0, 16.72, 17.3, 19.7
THETA = 120.0                                   # C/W, G6K coil to ambient (ESTIMATE)
Q2C = {'typ': (1.3, 0.31), 'max': (1.5, 0.056), 'min': (0.8, 0.27)}


def ctrl_text(p, T=25.0, qgc='typ', base=None):
    """om_ctrl.control() (as built, master.net values) with the design's changes: R55, C57, R57, R58 / R59 / R240,
    D7's BV, R50 / R51 scale, Q1's part, QG (BSS138 in Q1's emitter, RG1 / RG2 from RAIL_OK) at its corner"""
    txt, _ = (base or oc.control)(bp='vbusp', bn='vbusn', coils=0, isnk=p['isnk'], master=True)
    for old, new in (('R55 rail_ok mute_t 2.2meg', f"R55 rail_ok mute_t {p['r55']:.6g}"),
                     ('C57 mute_t 0 2.2u', f"C57 mute_t 0 {p['c57']:.6g}"),
                     ('R57 mute_go mute_t 22meg', f"R57 mute_go mute_t {p['r57']:.6g}"),
                     ('R58 vlp mute_go 4.7k', f"R58 vlp mute_go {p['r58']:.6g}"),
                     ('R59 mute_go rly_b 4.7k', f"R59 mute_go rly_b {p['r59']:.6g}"),
                     ('R240 rly_b 0 4.7k', f"R240 rly_b 0 {p['r240']:.6g}"),
                     ('R50 vbusp sense_p 56k', f"R50 vbusp sense_p {56e3 * p['r50']:.6g}"),
                     ('R51 sense_p 0 47k', f"R51 sense_p 0 {47e3 * p['r51']:.6g}"),
                     ('D7 0 vref6 DZ62', 'D7 0 vref6 DZ62D')):
        txt = sub1(txt, old, new)
    txt += f".model DZ62D D(BV={p['vz']:g} IBV=5m IS=1e-14 RS=10)\n"
    old = 'Q1 rly_drv rly_b 0 Q3904'
    q1e = 'q1e' if p['qg'] else '0'
    if p['q1'].startswith('bss'):
        vth, kp = (1.3, 0.31) if p['q1'] == 'bss' else (1.5, 0.056)
        q1 = f"VIC rly_drv q1c 0\nVIB rly_b q1b 0\nMQ1 q1c q1b {q1e} {q1e} NQ1 W=1 L=1\nCQ1GS q1b {q1e} 27p\n" + \
             H.nmos_model('NQ1', vth, kp, T)
    else:
        q1 = f"VIC rly_drv q1c 0\nVIB rly_b q1b 0\nQ1 q1c q1b {q1e} QQ1\n" + q1_card(p['q1'])
    if p['qg']:
        vth, kp = Q2C[qgc]
        q1 += (f"MQG q1e qgg 0 0 NQG W=1 L=1\nCQGGS qgg 0 27p\nCQGGD qgg q1e 6p\nRG1 rail_ok qgg {p['rg1']:.6g}\n"
               f"RG2 qgg 0 {p['rg2']:.6g}\n" + H.nmos_model('NQG', vth, kp, T))
    return sub1(txt, old, q1)


def coil_rc(T, krc=1.0):
    return oc.G6K_RC * (1 + oc.G6K_ALPHA * (T - 23)) * krc


def g6k_mon(name, mon, open_=False, **kw):
    """om_ctrl.g6k with (a) the latch leak removed: the operate / release timers run only once the latch s has flipped
    (om_ctrl's commit = 1 lets s ~ 0.01 just below pick-up start the operate timer at 1 % rate: a false, late pull-in);
    (b) with the monitor, a BAS16 from the coil top (cp) to MON_M and one BAW56 half from MON_N to cp; (c) open_: the
    coil winding open (no current through R_s; the coil top floats up to +VBUS)"""
    s, inst = oc.g6k(name, **kw)
    a, b = 'max(V(s),', 'max(1-V(s),'
    assert s.count(a) == 1 and s.count(b) == 1
    s = s.replace(a, 'max(0.5*(1+tanh((V(s)-0.5)/(0.02))),').replace(b, 'max(0.5*(1+tanh((0.5-V(s))/(0.02))),')
    if open_:
        rw = re.search(r'\nRW cp m (\S+)\n', s).group(1)
        s = sub1(s, f'\nRW cp m {rw}\n', '\nRW cp m 1e9\n')
        assert s.count(f'(V(cp,m)/{rw})') >= 2
        s = s.replace(f'(V(cp,m)/{rw})', '(V(cp,m)/1e9)')       # the latch's coil-current sense
    if mon:
        head = f'.subckt G6K_{name} top drv coma noa nca comb nob ncb sno snc'
        s = sub1(s, head, head + ' msel nsel')
        line = f"R560 top cp {kw['rser']}\n"
        s = sub1(s, line, line + 'DSEL cp msel D1N4148\nDNSEL nsel cp D1N4148\n')
        inst = inst.replace(f' G6K_{name}\n', f' mon_m mon_n G6K_{name}\n', 1)
    return s, inst


def mon_text(p):
    """the coil-current monitor (see the header)"""
    m = dict(MON, **p.get('monv', {}))
    qen = 'Q3906MLO' if m['qen'] == 'min' else 'Q3906M'
    # UREF (LM4040-2.0) as a source and a large-IS diode: 2.048 V +/-7 mV over its 0.2-0.4 mA here; a breakdown-diode
    # model with NBV 0.1 (+/-2 mV) made gmin / source stepping fail below ~13.5 V (singular matrix at MON_R)
    t = (f"* coil-current monitor (this item)\nVREFM vbusp lmk {m['vref'] * m['kref'] - 0.028:.6g}\nDREF lmk mon_x DLMR\n"
         f"RX mon_x 0 {m['rx']:g}\nDMR mon_x mon_r D1N4148\n"
         f"RMR mon_r 0 {m['rm']:g}\nRMM mon_m 0 {m['rm']:g}\nVIOA mon_rv mon_r {m['vio']:g}\n"
         f"XUMA mon_m mon_rv mon_en vlp 0 CMP isnk={p['isnk']}\nXUMB mon_rv mon_m g2 vlp 0 CMP isnk={p['isnk']}\n"
         f"REN1 vbusp mon_b {m['ren1']:g}\nREN2 mon_b mon_en {m['ren2']:g}\nQEN vs mon_b vbusp {qen}\n"
         ".model DLMR D(IS=1e-4 N=1 RS=0.3 XTI=0 EG=0.01)\n")
    if m['gross']:      # UM-C: an implausibly low coil top (series resistor open) empties C_g, as UM-B does
        t += f"RNN vlp mon_n {m['rn']:g}\nXUMC mon_n vref6 g2 vlp 0 CMP isnk={p['isnk']}\n"
    else:
        t += 'RNN mon_n 0 1e9\n'
    if m['busq']:       # UM-D: the drive voltage V_D = +VBUS - RLY_DRV under 2.048 V x (RD1 + RD2) / RD2 empties C_g
        t += (f"* bus qualifier (repair pass): UREF2 LM4040-2.0 cathode MON_Q, anode RLY_DRV; RQ from +VL; RD1 / RD2\n"
              f"RQ vlp mon_q {m['rq']:g}\nVREFQ mon_q lmq {2.048 * m['kq'] - 0.036:.6g}\nDREFQ lmq rly_drv DLMR\n"
              f"RD1 vbusp mon_v {m['rd1']:g}\nRD2 mon_v rly_drv {m['rd2']:g}\nVIOD mon_qv mon_q {m['vioq']:g}\n"
              f"XUMD mon_v mon_qv g2 vlp 0 CMP isnk={p['isnk']}\n")
    lat = m.get('latent')
    if lat:             # one latent (silent) monitor fault
        rep = {'dmr_short': ('DMR mon_x mon_r D1N4148', 'RDMRS mon_x mon_r 1'),
               'rmr_open': (f"RMR mon_r 0 {m['rm']:g}", 'RMR mon_r 0 1e9'),
               'uref_short': (f"VREFM vbusp lmk {m['vref'] * m['kref'] - 0.028:.6g}", 'VREFM vbusp lmk 0'),
               'uref2_short': (f"VREFQ mon_q lmq {2.048 * m['kq'] - 0.036:.6g}", 'VREFQ mon_q lmq 0'),
               'rd2_open': (f"RD2 mon_v rly_drv {m['rd2']:g}", 'RD2 mon_v rly_drv 1e9'),
               'umd_dead': (f"XUMD mon_v mon_qv g2 vlp 0 CMP isnk={p['isnk']}",
                            f"XUMD mon_v mon_qv umd_o vlp 0 CMP isnk={p['isnk']}\nRUMDO vlp umd_o 1meg"),
               'uma_stuck': (f"XUMA mon_m mon_rv mon_en vlp 0 CMP isnk={p['isnk']}",
                            f"XUMA mon_m mon_rv uma_o vlp 0 CMP isnk={p['isnk']}\nRUMAO vlp uma_o 1meg\nRUMAEN mon_en 0 1"),
               'umb_dead': (f"XUMB mon_rv mon_m g2 vlp 0 CMP isnk={p['isnk']}",
                            f"XUMB mon_rv mon_m umb_o vlp 0 CMP isnk={p['isnk']}\nRUMBO vlp umb_o 1meg")}
        old, new = rep[lat]
        t = sub1(t, old, new)
    return t


def mon_nodeset(p, bus, state='play', T=25.0, krc=1.0):
    """.nodeset for the monitor's comparator chain (its operating point does not converge without one: gmin and source
    stepping fail), consistent with the state the coil currents give: the play state (every coil on; OK or not from the
    highest coil resistance at T) or the muted state (coils off)"""
    if not p.get('mon'):
        return ''
    rs = p['rser']
    m = dict(MON, **p.get('monv', {}))
    kl = list(krc) if isinstance(krc, (list, tuple)) else [krc] * 5
    mr = bus - m['vref'] - 0.45
    if state == 'play':
        imin = (bus - 0.25) / (rs + coil_rc(T, max(kl)))
        imax = (bus - 0.25) / (rs + coil_rc(T, min(kl)))
        mm = bus - imin * rs - 0.45
        good = mm < mr
        v = dict(mon_m=mm, mon_r=mr, mon_x=mr + 0.45, mon_n=min(bus - imax * rs + 0.45, bus - 0.2),
                 mon_en=0.2 if good else bus, mon_b=bus - 0.75 if good else bus, vs=bus - 0.15 if good else bus - 3.0)
        if m['busq']:
            rly = 0.15
            mv = rly + (bus - rly) * m['rd2'] / (m['rd1'] + m['rd2'])
            v.update(mon_v=mv, mon_q=rly + 2.048 * m['kq'])
    else:
        v = dict(mon_m=bus - 0.45, mon_r=mr, mon_x=mr + 0.45, mon_n=bus - 0.2, mon_en=bus, mon_b=bus, vs=bus - 3.0)
        if m['busq']:
            v.update(mon_v=bus, mon_q=bus - 0.15)
    return '.nodeset ' + ' '.join(f'v({k})={x:.4g}' for k, x in v.items()) + '\n'


def c2_text(p, T=25.0, ledc='typ', qgc='typ', coils='R', krc=1.0, relay=None, phled='typ', with_phones=True,
            open_k=None, stuck_k=None, rsopen_k=None, q2c=None):
    """the c2 drive: K1-K5 (R_s + coil, 1N4148 across the coil), R_pu, the A strings S_main / S_cr / S_mono from +VBUS
    (or from VS behind the monitor's QEN) to Y, Q2 (BSS138) with R_g 2M2 / C_g 47n from VREF6 and Q_r (MMBT3904,
    100K / 100K from RLY_DRV), the monitor, and the phones string +VBUS - R_ph - PH_LED - 2 x TLP3555A LED - PH_K - D_s -
    RLY_DRV with D_ap. coils = 'R' (resistive, steady states: coil Rc(T) x krc, current meters VK1..5) or 'G6K'
    (g6k_mon at the relay dict). open_k: that coil's winding open; rsopen_k: that series resistor open; stuck_k: that
    relay's armature never moves (pick-up out of reach). q2c: Q2's corner (default = qgc)."""
    t = ''
    mon = p.get('mon')
    rs = p['rser']
    if coils == 'R':
        kl = list(krc) if isinstance(krc, (list, tuple)) else [krc] * 5
        for k in range(1, 6):
            rck = 1e9 if open_k == k else coil_rc(T, kl[k - 1])
            rsk = 1e9 if rsopen_k == k else rs
            t += (f"VK{k} vbusp k{k}a 0\nRK{k} k{k}a k{k}t {rsk:.6g}\nRCK{k} k{k}t rly_drv {rck:.4f}\n"
                  f"DK{k} rly_drv k{k}t D1N4148\n")
            if mon:
                t += f"DSEL{k} k{k}t mon_m D1N4148\nDNSEL{k} mon_n k{k}t D1N4148\n"
    else:
        old = oc.G6K_RC
        try:
            oc.G6K_RC = 1315.0 * krc
            for k in range(1, 6):
                rl = dict(relay or {})
                if stuck_k == k:
                    rl['ipu_pct'] = 1000.0
                s, inst = g6k_mon(f'K{k}', mon, open_=(open_k == k), T=T, rser=(1e9 if rsopen_k == k else rs), **rl)
                t += s + inst
        finally:
            oc.G6K_RC = old
    top = 'vs' if mon else 'vbusp'
    for nm, n, R in STR_LINE:
        t += H.string(nm, top, 'y', n, R, f'DL_AQW_{ledc}')
    vth, kp = Q2C[q2c or qgc]
    t += (f"RPU vbusp rly_drv {p['rpu']:.6g}\nVQ2 y y2 0\nMQ2 y2 g2 0 0 NQ2 W=1 L=1\nCQ2GS g2 0 27p\nCQ2GD g2 y2 6p\n"
          f"RGQ vref6 g2 {H.R_G * p.get('rgk', 1.0):g}\nCGQ g2 0 {H.C_G * p.get('cgk', 1.0):g}\nQR g2 qrb 0 Q3904\n"
          f"RBQ rly_drv qrb {H.R_B:g}\nRBBQ qrb 0 {H.R_BB:g}\n" + H.nmos_model('NQ2', vth, kp, T) + aqw_led(ledc))
    if mon:
        t += mon_text(p)
    if with_phones:
        t += (f"V_S_ph vbusp S_ph_t 0\nR_S_ph S_ph_t ph_led {p['rph']:.6g}\nD_S_ph_0 ph_led ph_m DL_TLP3555A_{phled}\n"
              f"D_S_ph_1 ph_m ph_k DL_TLP3555A_{phled}\nDAP ph_k ph_led DBAW\nDSER ph_k S_ph_e DBAW\nV_S_ph_E S_ph_e rly_drv 0\n"
              + H.tlp_led_model(phled) + shunt_text(p))
    return t + extra_models()


def shunt_text(p, comparators=False):
    """om_phones3's LED shunt (Q_d MMBT3906 from +VL, Q_sh MMBT3904 on PH_LED; FLT_N pulled up through 47K + 47K) and,
    with p['latch'], the latch"""
    s = P3.SHUNT
    t = (f"RBE1 vlp qd_b {s['rbe1']:g}\nRS qd_b flt_n {s['rs']:g}\nQD drv_h qd_b vlp Q3906M\nRB2 drv_h sh_b {s['rb2']:g}\n"
         f"RBE2 sh_b 0 {s['rbe2']:g}\nQSH ph_led sh_b 0 Q3904\n")
    if not comparators:
        t += 'CFLT flt_n 0 100p\n'
    return t + latch_lines(p)


def latch_lines(p):
    if not p.get('latch'):
        return ''
    L = dict(LATCH, **p.get('latchv', {}))
    return (f"* latch (this item)\nQL flt_n ql_b 0 Q3904\nRL1 drv_h ql_b {L['rl1']:g}\nRL2 ql_b 0 {L['rl2']:g}\n"
            f"DLC 0 ql_b DBAV199\nDLR ql_b ql_r DBAV199\nRL3 ql_r mute_go {L['rl3']:g}\n")


VEC_ST = ['rail_ok', 'mute_go', 'mute_t', 'rly_b', 'rly_drv', 'q1c', 'q1e', 'qgg', 'vref6', 'vlp', 'g2', 'y', 'ph_led',
          'flt_n', 'drv_h', 'i(VIC)', 'i(VIB)', 'i(VQ2)', 'i(V_S_ph)', 'i(VBP)'] + [f'i(V_{s})' for s, _, _ in STR_LINE] + \
         [f'i(VK{k})' for k in range(1, 6)] + [f'k{k}t' for k in range(1, 6)]
VEC_MON = ['mon_m', 'mon_r', 'mon_x', 'mon_en', 'mon_n', 'vs', 'vbusp']
VEC_BQ = ['mon_v', 'mon_q', 'mon_qv']


def latch_ic(p):
    return ' v(drv_h)=0 v(ql_b)=-0.3' if p.get('latch') else ' v(drv_h)=0'


def mt_steady(p, bus):
    """MUTE_T's steady (60 s) value for the run's bus: R55 from RAIL_OK (~+VL - 0.15 V), R57 from MUTE_GO's high level
    (om_opt4hw._steady starts every bus at the 17 V bus's 16.11 V instead: om_pmfix's bug note)"""
    vl = bus - 0.2
    go = (vl * p['r59'] + 0.85 * p['r58']) / (p['r58'] + p['r59'])
    return ((vl - 0.15) * p['r57'] + go * p['r55']) / (p['r55'] + p['r57'])


def _st_job(job):
    """one steady play state (MUTE_T at its 60 s value, everything on): job = (p, bus, T, ledc, qgc, krc, phled[, kw])"""
    p, bus, T, ledc, qgc, krc, phled = job[:7]
    kw = job[7] if len(job) > 7 else {}
    calibrate()
    txt = ctrl_text(p, T, qgc) + c2_text(p, T, ledc, qgc, 'R', krc, phled=phled, **kw) + mon_nodeset(p, bus, 'play', T, krc)
    src = f'VBP vbusp 0 {bus:.6g}\nVBN vbusn 0 -17\n'
    ks = '-'.join(f'{x:g}' for x in krc) if isinstance(krc, (list, tuple)) else f'{krc:g}'
    tag = f"des_st_{p['q1']}_{bus:.3f}_{T:g}_{ledc}_{qgc}_{ks}_{p['rser']:g}"
    bq = p.get('mon') and dict(MON, **p.get('monv', {}))['busq']
    vecs = VEC_ST + (VEC_MON if p.get('mon') else []) + (VEC_BQ if bq else [])
    d = oc.run(src + txt, tag, 4e-3, vecs, tstep='10u', tmax='20u',
               ic=f'v(mute_t)={mt_steady(p, bus):.5f} v(g2)={p["vz"] - 0.05:.3f}' + latch_ic(p), options=f'temp={T}')
    e = {k: float(v[-1]) for k, v in d.items()}
    assert e['drv_h'] < 1.0, 'the LED shunt is on in a no-fault run'
    assert e['rly_b'] > 0.5 and e['mute_go'] > 1.5 and e['rail_ok'] > 8, ('control not in its play state', e['mute_go'], e['rail_ok'])
    kl = list(krc) if isinstance(krc, (list, tuple)) else [krc] * 5
    rck = [1e9 if kw.get('open_k') == k else float(f'{coil_rc(T, kl[k - 1]):.4f}') for k in range(1, 6)]
    return dict(job=job, e=e, ic=e['i(VIC)'], ib=e['i(VIB)'], vce=e['q1c'] - e['q1e'], vds=e['q1e'],
                coils=[e[f'i(VK{k})'] for k in range(1, 6)], s={s: e[f'i(V_{s})'] for s, _, _ in STR_LINE},
                ph=e['i(V_S_ph)'], vgs=e['qgg'] - e['q1e'], ibus=-e['i(VBP)'],
                coil_i=[(e[f'k{k}t'] - e['rly_drv']) / rck[k - 1] for k in range(1, 6)],
                coil_v=[e[f'k{k}t'] - e['rly_drv'] for k in range(1, 6)], vd=bus - e['rly_drv'])


# ===================================================================================================== G6K pull-in rules
def _figmax(T):
    a, b = oc._PU['max']
    return a + (b - a) * (T + 40) / 110.0


def i_mo(T, rule='design', krc=1.1):
    """the guaranteed must-operate as a coil CURRENT (A) at coil temperature T (see the header): copper / fig / design;
    'volt' = the stricter reading for a coil of krc (its own resistance)"""
    rc23 = 1315.0 * 1.1
    cop = 9.6 / rc23
    fig = 9.6 * _figmax(T) / _figmax(23.0) / (rc23 * (1 + oc.G6K_ALPHA * (T - 23)))
    if rule == 'copper':
        return cop
    if rule == 'fig':
        return fig
    if rule == 'design':
        return max(cop, fig)
    if rule == 'strict':                         # the literal reading: 80 % x 12 V across this coil (krc) at 23 C,
        return max(cop, fig) * 1.1 / krc         # carried with the copper / the p.4 ratio as the design rule is
    if rule == 'volt':
        return 9.6 / (1315.0 * krc)
    if rule in ('fig mean', 'fig max'):          # the p.4 sample lines as currents at the nominal coil (information)
        a, b = oc._PU['mean' if rule == 'fig mean' else 'max']
        return (a + (b - a) * (T + 40) / 110.0) / 100 * 12 / coil_rc(T)
    raise KeyError(rule)


I_MO_MAX = max(i_mo(T) for T in np.arange(0, 85.1, 1.0))        # 6.73 mA at 0 C


def self_heat(veff, rs, T, krc, theta=THETA):
    """coil temperature and current with self-heating: veff = the voltage across R_s + coil (from a run at the coil's
    ambient resistance), solved for Tc = T + theta I^2 Rc(Tc)"""
    tc = T
    for _ in range(40):
        rc = coil_rc(tc, krc)
        i = veff / (rs + rc)
        tc = T + theta * i * i * rc
    rc = coil_rc(tc, krc)
    return tc, veff / (rs + rc)


def mon_ith(p):
    """the monitor's nominal threshold (A): V_ref / R_s less the selector diode's own current through R_s"""
    m = dict(MON, **p.get('monv', {}))
    return m['vref'] / p['rser'] - (V_NOM - 2.5) / m['rm']


# ============================================================================================== (parts) data used
def t_parts():
    print('=== (parts) DATASHEET NUMBERS USED HERE (read from the PDFs on disk unless marked; "est." = not on disk)')
    rows = [
        ('MMBT3904 (Q1 as built)', 'onsemi MMBT3904LT1/D Rev. 15 p.2: hFE min 40 / 70 / 100 / 60 / 30 at 0.1 / 1 / 10 / 50 / 100 mA (1 V); '
         'VCE(sat) max 0.2 V (10 mA / 1 mA), 0.3 V (50 mA / 5 mA); IC 200 mA'),
        ('BC817-40 (Q1 proposed)', "NXP card in LTspice standard.bjt; minimum hFE 250 at 100 mA / 1 V, IC 500 mA, SOT-23 B-E-C as MMBT3904: "
         "Nexperia BC817 series data sheet, NOT ON DISK (est.)"),
        ('BSS138 (QG, Q2)', 'onsemi BSS138/D Rev. 7 p.2: VGS(th) 0.8 / 1.3 / 1.5 V (1 mA), -2 mV/C; RDS(on) 1.0 / 6.0 ohm at 4.5 V, '
         '0.7 / 3.5 at 10 V; IDSS 0.5 uA (25 C) / 5 uA (125 C); VGS +/-20 V'),
        ('G6K-2F-Y DC12 (K1-K5)', 'Omron G6K p.2: 9.1 mA rated, 1,315 ohm +/-10 % (coil at 23 C), must operate 80 % max, must release '
         '10 % min, max voltage 150 % (instantaneous; p.4: not a continuous voltage), power approx. 100 mW; ambient -40..70 C; '
         'p.3 precautions: "the rated voltage must be applied to the coil" as a rule, continuous over-voltage heats the coil; '
         '"we recommend using a fail-safe circuit design that provides protection against contact failure or coil burnout"'),
        ('LM2901B / LM393B', 'TI SLCS006Z (LM339B / LM2901B; the B family): VIO 3.5 / 5.5 mV (25 C / full), VOL 400 / 550 mV at <= 4 mA, '
         'IOL >= 6 mA at 1.5 V, input range (V-) - 0.1 .. (V+) - 2 V, "only one input needs to be in the valid common mode range, '
         'the other input can go up the maximum VCC level"; below -0.3 V "the output can be incorrect"'),
        ('LM4040-2.0 (UREF)', '2.048 V shunt, B grade +/-0.2 %, 100 ppm/C, 60 uA minimum current: TI LM4040 data sheet NOT ON DISK (est.)'),
        ('LM1084-ADJ (PSU)', 'TI LM1084 datasheet: VREF 1.238 / 1.250 / 1.262 V (25 C), 1.225-1.270 V over line, load and temperature; '
         'with 120R / 1K5 (psu_spec): 16.3-17.5 V at the PSU'),
        ('DRV135', 'TI SBOS094B: ISC +/-85 mA; "output short-circuit (to ground): continuous"; theta_JA 150 C/W (SO-8)'),
        ('TLP3555A (phones)', 'Toshiba Rev.4.0.A: IF 30 mA abs, -0.3 mA/C above 25 C (12 mA at 85 C); recommended IF 5 / 10 / 25 mA; '
         'IFT 0.3 / 3 mA (typ / max)'),
        ('AQW212S (A)', 'Panasonic ASCTB141E: operate 0.9 / 3 mA, turn-off 0.4 min / 0.8 typ mA at 25 C (r4 ratio-scaled with T)'),
        ('C57', 'KEMET MMK5225K63J06L4BULK (bom): 2.2 uF, K = +/-10 %, PET film (temperature coefficient not on disk: est. +/-2 % over 0-70 C)'),
        ('BZT52C6V2 (D7, VREF6)', 'family table (est.): VZ 5.8 / 6.2 / 6.6 V at 5 mA'),
    ]
    for a, b in rows:
        print(f'    {a:24s} {b}')
    print(f"    Q1 cards (ngspice, VCE 1 V): '3904ds' BF {CAL['3904ds'][0]:.1f} (x{CAL['3904ds'][0] / 416.4:.3f}): hFE {hfe_at(q1_card('3904ds'), 70e-3):.1f} "
          f"at 70 mA, {hfe_at(q1_card('3904ds'), 70e-3, 0):.1f} at 0 C; 'bc817' hFE {hfe_at(q1_card('bc817'), 100e-3):.0f} at 100 mA; "
          f"'bc817m' BF x{CAL['bc817m']:.3f}: {hfe_at(q1_card('bc817m'), 100e-3):.0f} at 100 mA, {hfe_at(q1_card('bc817m'), 90e-3, 0):.0f} at 90 mA 0 C")
    print('    G6K must-operate as a coil current (design rule, A): ' +
          ', '.join(f'{T} C copper {i_mo(T, "copper") * 1e3:.3f} / fig {i_mo(T, "fig") * 1e3:.3f} mA' for T in (0, 23, 70, 85)) +
          f'; design maximum over 0-85 C {I_MO_MAX * 1e3:.3f} mA; volt reading for a -10 % coil {i_mo(23, "volt", 0.9) * 1e3:.2f} mA')
    print()


# ============================================================================================== (coil) point 2a
COIL_BUS = (V_LOW, 13.0, 13.55, 14.0, 14.5, 15.0, 15.5, V_NLO, 16.4, V_NOM, V_NHI, V_PEAK)
COIL_T = (0, 25, 70, 85)
KRC = (0.9, 1.1)
RSER = (560.0, 390.0, 280.0, 220.0, 169.0)


def coil_jobs():
    jobs = []
    for rs in RSER:
        for bus in COIL_BUS:
            for T in COIL_T:
                for krc in KRC:
                    p = dict(FINAL, mon=False, rser=rs, **(LOWTHR if bus < 13.55 else {}))
                    jobs.append((dict(p, q1='bc817m'), bus, float(T), 'typ', 'max', krc, 'typ'))
                    if bus in (V_NOM, V_PEAK):
                        jobs.append((p, bus, float(T), 'typ', 'typ', krc, 'typ'))
    return jobs


def pull_bus(pts):
    """bus at which a margin crosses 0 (linear interpolation; 0.0 = above 0 at the lowest bus; None = never)"""
    pts = sorted(pts)
    for (b0, m0), (b1, m1) in zip(pts, pts[1:]):
        if m0 < 0 <= m1:
            return b0 + (0 - m0) * (b1 - b0) / (m1 - m0)
    if pts and pts[0][1] >= 0:
        return 0.0
    return None


def fb(v):
    return '<12.53' if v == 0.0 else ('>19.7' if v is None else f'{v:.2f}')


def t_coil():
    t0 = time.time()
    n0 = len(REJ)
    print('=== (coil) POINT 2a: G6K PULL-IN IN c2 OVER THE BUS RANGE THE DRIVE CAN BE ON (ctrl + the c2 drive, steady play\n'
          '    state, resistive coils; Q1 bc817m + QG max = the largest drop unless "typ drive"; coil Rc(T) x 0.9 / 1.1). Coil\n'
          '    current from the run; "cold" = coil at ambient (a start after a long mute), "warm" = with self-heating (theta 120\n'
          '    C/W, est.; a re-pull-in after a dip). Margin = coil current of the +10 % coil / design rule - 1 (see MODELS).\n'
          f'    Buses: {V_LOW} = 20 mV over RAIL_OK\'s lowest +V threshold; 13.55 over the nominal 13.53; {V_NLO} lowest normal\n'
          f'    (est.); {V_NOM} nominal at the master (om_rails); {V_NHI} highest normal; {V_PEAK} the PSU fault peak (psu.cir).')
    res = [r for r in pool(_st_job, coil_jobs()) if ok(r)]
    tab = {}
    for r in res:
        p, bus, T, _, qgc, krc, _ = r['job']
        tab[(p['rser'], p['q1'], qgc, bus, T, krc)] = r
    out = {}
    for rs in RSER:
        print(f'\n    R_s = {rs:.0f}R' + (' (as built / as signed off)' if rs == 560 else ''))
        print(f'    {"bus":>6s} {"T":>3s} | {"I+10% cold":>10s} {"I+10% warm":>10s} {"Tc":>5s} | {"design":>7s} {"warm":>7s} {"copper":>7s} '
              f'{"fig mean":>8s} | {"volt -10%":>9s} | {"Q1 IC mA":>8s}')
        mg = {}
        for T in COIL_T:
            for bus in COIL_BUS:
                r1 = tab.get((rs, 'bc817m', 'max', bus, float(T), 1.1))
                r9 = tab.get((rs, 'bc817m', 'max', bus, float(T), 0.9))
                if not r1 or not r9:
                    continue
                i_c = min(r1['coils'])
                veff = i_c * (rs + coil_rc(T, 1.1))
                tc, i_w = self_heat(veff, rs, T, 1.1)
                m_cold = i_c / i_mo(T) - 1
                m_warm = i_w / i_mo(tc) - 1
                m_cop = i_c / i_mo(T, 'copper') - 1
                m_mean = i_c / i_mo(T, 'fig mean') - 1
                i9 = min(r9['coils'])
                v9 = i9 * coil_rc(T, 0.9)
                m_volt = v9 / (9.6 * (1 + oc.G6K_ALPHA * (T - 23))) - 1
                mg.setdefault(T, []).append((bus, m_cold, m_warm, m_volt))
                print(f'    {bus:6.2f} {T:3d} | {i_c * 1e3:10.3f} {i_w * 1e3:10.3f} {tc:5.1f} | {m_cold * 100:+6.1f}% {m_warm * 100:+6.1f}% '
                      f'{m_cop * 100:+6.1f}% {m_mean * 100:+7.1f}% | {m_volt * 100:+8.1f}% | {r9["ic"] * 1e3:8.2f}')
        print(f'    pull-in bus with R_s {rs:.0f}R (margin 0; "<12.53" = pulled in over the whole range): cold / warm (design) / volt -10 %')
        pb = {}
        for T in COIL_T:
            pts = mg.get(T, [])
            c = pull_bus([(b, m) for b, m, w, v in pts])
            w = pull_bus([(b, m) for b, m, w_, v in [(x[0], x[2], 0, 0) for x in pts]])
            v = pull_bus([(b, m) for b, m in [(x[0], x[3]) for x in pts]])
            pb[T] = (c, w, v)
            wmin = min(pts, key=lambda x: x[1]) if pts else None
            print(f'      {T:2d} C: {fb(c)} / {fb(w)} / {fb(v)} V' + (f'; least margin on the drive-on range {wmin[1] * 100:+.1f} % '
                  f'(cold, {wmin[0]:.2f} V)' if wmin else ''))
        # 150 % and the coil's continuous level
        hi = [tab.get((rs, 'bc817', 'typ', V_PEAK, float(T), 0.9)) for T in (0, 25)]
        nom = tab.get((rs, 'bc817', 'typ', V_NOM, 25.0, 0.9)), tab.get((rs, 'bc817', 'typ', V_NOM, 25.0, 1.1))
        if all(hi) and all(nom):
            v150 = max(max(x['coils']) * coil_rc(T, 0.9) / 12 * 100 for x, T in zip(hi, (0, 25)))
            inom = 0.5 * (max(nom[0]['coils']) + max(nom[1]['coils']))
            rcn = coil_rc(25)
            vn = (V_NOM - 0.1) * rcn / (rs + rcn)
            print(f'      coil at {V_PEAK} V (-10 % coil, 0-25 C, typ drive): {v150:.1f} % of 12 V (150 % max, instantaneous); at {V_NOM} V '
                  f'25 C (nominal coil): {vn:.2f} V = {vn / 12 * 100:.0f} % of rated, {vn ** 2 / rcn * 1e3:.0f} mW (rated '
                  f'{144 / 1315 * 1e3:.0f} mW); Q1 at {V_PEAK} V 0 C: {hi[0]["ic"] * 1e3:.1f} mA')
        out[rs] = dict(pb=pb, mg=mg)
    # --- the monitor's window for each R_s with the LM4040-2.0, and what R_s it needs
    print('\n    monitor window (point 2b): the threshold I_th = V_ref / R_s less the selector current, band +/-2.41 % (est.);')
    print(f'    safe if I_th,min >= {I_MO_MAX * 1e3:.3f} mA (design rule, its maximum over 0-85 C, at 0 C) x (1 + 5 % for a slow operate near\n'
          f'    threshold, est.); normal if the lowest coil current at {V_NLO} V (+10 % coil, warm, Q1 bc817m + QG max) >= I_th,max')
    for rs in RSER:
        for vref in (2.048, 2.5, 1.24 * (1 + 0.3)):
            p = dict(FINAL, rser=rs, monv=dict(vref=vref))
            ith = mon_ith(p)
            lo, hi_ = ith * (1 - MON_TOL), ith * (1 + MON_TOL)
            cells = []
            for T in (70, 85):
                r1 = tab.get((rs, 'bc817m', 'max', V_NLO, float(T), 1.1))
                if r1:
                    tc, iw = self_heat(min(r1['coils']) * (rs + coil_rc(T, 1.1)), rs, T, 1.1)
                    cells.append(f'{T} C {iw * 1e3:.2f} mA ({(iw / hi_ - 1) * 100:+.1f} %)')
            print(f'      R_s {rs:4.0f}R, V_ref {vref:5.3f} V: I_th {ith * 1e3:.3f} mA ({lo * 1e3:.3f}-{hi_ * 1e3:.3f}); safe margin '
                  f'{(lo / I_MO_MAX - 1) * 100:+.1f} %; lowest normal current ' + ', '.join(cells))
    print(f'    (coil) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()
    return out


# ============================================================================================== (thr) point 2c
THR_PAT = {'all +10 %': [1.1] * 5, 'all -10 %': [0.9] * 5, 'K3 +10 %, rest nominal': [1.0, 1.0, 1.1, 1.0, 1.0],
           'K3 +10 %, rest -10 %': [0.9, 0.9, 1.1, 0.9, 0.9], 'K3 +5 %, rest +4 %': [1.04, 1.04, 1.05, 1.04, 1.04]}


def t_thr():
    """the monitor's effective threshold from steady states: I_th = I_Rs,min - (V(MON_R) - V(MON_M)) / R_s (the
    comparator's decision point, extrapolated from the operating point; the selector diodes move little)"""
    t0 = time.time()
    n0 = len(REJ)
    print('=== (thr) POINT 2c: THE MONITOR\'S EFFECTIVE THRESHOLD (ctrl + final drive, steady play, resistive coils; nominal\n'
          '    monitor parts; LM2901B VIO 0 / +/-5.5 mV): the lowest series-resistor current at which UM-A switches, for coil\n'
          '    patterns where one coil carries clearly the least current (its selector diode alone conducts) or all five are\n'
          '    equal (the five diodes share RMM\'s current: each carries a fifth, so MON_M sits N VT ln 5 ~ 0.07 V higher). The\n'
          '    BAS16 card is the 1N4148 one (N 1.752).')
    jobs = []
    for T in (0.0, 25.0, 70.0, 85.0):
        for bus in (15.5, V_NOM):
            for nm, kl in THR_PAT.items():
                for vio in (0.0, 5.5e-3, -5.5e-3):
                    if vio and (T != 25.0 or bus != V_NOM):
                        continue
                    p = dict(FINAL, q1='bc817m', monv=dict(vio=vio))
                    jobs.append((p, bus, T, 'typ', 'max', kl, 'typ', dict()))
    res = [r for r in pool(_st_job, jobs) if ok(r)]
    print('    I_th(R_s) = the series-resistor current of the lowest coil at the decision point; I_sel = that coil\'s R_s current\n'
          '    less its coil current ((V(K_T) - V(RLY_DRV)) / Rc: the max-selector diode draws it from the coil top; repair pass:\n'
          '    the pull-in rules are coil currents, so the threshold is compared as a COIL current, I_th(coil) = I_th(R_s) - I_sel)')
    print(f'    {"pattern":24s} {"bus":>6s} {"T":>3s} {"VIO mV":>6s} | {"I_Rs min":>8s} {"V_R-V_M":>8s} | {"I_th(Rs)":>8s} {"I_sel uA":>8s} '
          f'{"I_th(coil)":>10s} | {"MON_EN":>6s}')
    ths, thc, isl = {}, {}, []
    for r in res:
        p, bus, T, _, _, kl, *_ = r['job']
        nm = [k for k, v in THR_PAT.items() if v == kl][0]
        e = r['e']
        kmin = int(np.argmin(r['coils']))
        irs = r['coils'][kmin]
        isel = irs - r['coil_i'][kmin]
        dv = e['mon_r'] - e['mon_m']
        ith = irs - dv / p['rser']
        vio = p['monv']['vio']
        ths.setdefault(nm, []).append(ith)
        thc.setdefault(nm, []).append(ith - isel)
        isl.append((isel, nm))
        print(f'    {nm:24s} {bus:6.2f} {T:3.0f} {vio * 1e3:6.1f} | {irs * 1e3:8.3f} {dv:8.4f} | {ith * 1e3:8.3f} {isel * 1e6:8.1f} '
              f'{(ith - isel) * 1e3:10.3f} | {e["mon_en"]:6.2f}')
    lo = min(min(v) for v in ths.values()); hi = max(max(v) for v in ths.values())
    loc = min(min(v) for v in thc.values()); hic = max(max(v) for v in thc.values())
    one = [x for x, nm in isl if not nm.startswith(('all', 'K3 +5'))]
    eq = [x for x, nm in isl if nm.startswith(('all', 'K3 +5'))]
    print(f'    simulated effective threshold over patterns, buses, 0-85 C and VIO: R_s current {lo * 1e3:.3f} .. {hi * 1e3:.3f} mA; '
          f'COIL current {loc * 1e3:.3f} .. {hic * 1e3:.3f} mA (selector current {min(one) * 1e6:.1f}-{max(one) * 1e6:.1f} uA with one coil '
          f'lowest, {min(eq) * 1e6:.1f}-{max(eq) * 1e6:.1f} uA with the five (nearly) equal; analytic one-coil value V_ref / R_s - I_sel '
          f'{mon_ith(FINAL) * 1e3:.3f} mA)')
    tol = MON_TOL                  # the full band (the VIO source shifts MON_RV, not MON_R, so the extraction above omits it)
    print(f'    with the parts\' band (LM4040B 0.65 %, R_s 1 %, BAS16 match 0.49 %, VIO 0.27 %; est.: +/-{tol * 100:.2f} %), as a COIL\n'
          f'    current: {loc * (1 - tol) * 1e3:.3f} .. {hic * (1 + tol) * 1e3:.3f} mA (R_s current {lo * (1 - tol) * 1e3:.3f} .. {hi * (1 + tol) * 1e3:.3f}). '
          f'Against the ampere-turns guarantee {I_MO_MAX * 1e3:.3f} mA x 1.05 = {I_MO_MAX * 1.05 * 1e3:.3f} mA: '
          f'{(loc * (1 - tol) / (I_MO_MAX * 1.05) - 1) * 100:+.1f} %; over the bare guarantee {(loc * (1 - tol) / I_MO_MAX - 1) * 100:+.1f} %.\n'
          f'    The R_s thick-film TC (+/-100 ppm/C, est.) is not in the band: it lowers the threshold at most 0.6 % at 85 C, where the\n'
          f'    guarantee itself is {i_mo(85.0) * 1e3:.3f} mA (margin there {(loc * (1 - tol) * (1 - 0.006) / (i_mo(85.0) * 1.05) - 1) * 100:+.1f} % '
          f'with the allowance). Under the strict reading a -10 % coil needs {i_mo(23.0, "strict", 0.9) * 1e3:.2f} mA: no current threshold\n'
          f'    serves it (busq).')
    THR.update(lo=loc * (1 - tol), hi=hic * (1 + tol), lo_nom=loc, hi_nom=hic, lo_rs=lo * (1 - tol), hi_rs=hi * (1 + tol))
    print(f'    (thr) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()


THR = {}


# ============================================================================================== (busq) point 2, strict
BQ_T = (0.0, 25.0, 50.0, 70.0, 85.0)
BQ_BUS = (13.0, 13.5, 14.0, 14.5, 15.0, 15.5, V_NLO, V_NOM)
BQ = {}


def _cross_vd(pts, m):
    """V_D at which a margin (coil quantity / requirement) reaches m, linear between the rows; None if never"""
    pts = sorted(pts)
    for (v0, a0), (v1, a1) in zip(pts, pts[1:]):
        if a0 < m <= a1:
            return v0 + (m - a0) * (v1 - v0) / (a1 - a0)
    if pts and pts[0][1] >= m:
        return -1.0
    return None


def t_busq():
    t0 = time.time()
    n0 = len(REJ)
    vth = busq_vth()
    lo_, hi_ = vth * (1 - BUSQ_TOL), vth * (1 + BUSQ_TOL)
    print('=== (busq) POINT 2, REPAIR PASS: THE G6K GUARANTEE READ LITERALLY, AND THE BUS QUALIFIER THAT COVERS IT\n'
          '    The datasheet guarantees "must operate 80 % max" as a VOLTAGE at 23 C (Omron G6K p.2, coil table, note 2). Read\n'
          '    per coil (the check\'s reading), a -10 % coil is guaranteed only at 9.6 V across itself = 8.11 mA; the monitor\'s\n'
          '    current threshold (thr) passes such coils at 7.1-7.9 mA, so on a low bus, hot, the literal reading leaves a window\n'
          '    (check: 13.2-14.4 V at 70-85 C). Current alone cannot close it (a +10 % coil would then mute on the normal bus).\n'
          '    The strict rule is a VOLTAGE across the coil, rising with its copper: V_coil >= 9.6 V x max(Rc(Tc) / Rc(23), fig ratio)\n'
          '    for EVERY coil whatever its resistance. With R_s in series the -10 % coil gets the smallest share, so the rule\n'
          '    becomes a floor on the drive V_D = +VBUS - RLY_DRV, which UM-D enforces. It is set from the hot end; cold coils need\n'
          '    much less, so it does not mute a cold console the way a coil-voltage threshold would (a -10 % coil at 0 C on 16.0 V has\n'
          '    only 12.6 V across it, against 12.9 V needed hot).\n'
          f'    Design: V_D threshold 2.048 V x (64K2 + 10K0) / 10K0 = {vth:.3f} V nominal, band +/-{BUSQ_TOL * 100:.1f} % (est.) = {lo_:.3f}-{hi_:.3f} V.')
    jobs = []
    for T in BQ_T:
        for krc in (0.9, 1.1):
            for bus in BQ_BUS:
                pp = dict(FINAL, q1='bc817m', **(LOWTHR if bus < 13.55 else {}))
                jobs.append((pp, bus, T, 'typ', 'max', krc, 'typ'))
    for vio in (5.5e-3, -5.5e-3):
        for T in (0.0, 85.0):
            jobs.append((dict(FINAL, q1='bc817m', monv=dict(vioq=vio)), 15.5, T, 'typ', 'max', 0.9, 'typ'))
    res = [r for r in pool(_st_job, jobs) if ok(r)]
    tab = {}
    for r in res:
        p, bus, T, _, _, krc, _ = r['job']
        tab[(bus, T, krc, p.get('monv', {}).get('vioq', 0.0))] = r
    rs = FINAL['rser']
    print('\n    (a) the drive each reading needs (ctrl + final drive, steady play, Q1 bc817m + QG max; coil current and voltage from\n'
          '        the run; warm = self-heating at that drive, theta 120 C/W est.). Margin = coil quantity / requirement - 1:\n'
          '        strict = V_coil / (9.6 V x max(c(Tc), fig ratio)) of the -10 % coil; AT = I_coil / design rule of the +10 % coil.')
    print(f'    {"T":>3s} {"bus":>6s} {"V_D":>6s} | {"-10% Vc":>7s} {"strict cold":>11s} {"strict warm":>11s} {"Tc":>5s} | '
          f'{"+10% mA":>7s} {"AT cold":>8s} {"AT warm":>8s}')
    need = {}
    for T in BQ_T:
        sc, sw, ac, aw = [], [], [], []
        for bus in BQ_BUS:
            r9, r1 = tab.get((bus, T, 0.9, 0.0)), tab.get((bus, T, 1.1, 0.0))
            if not r9 or not r1:
                continue
            k9 = int(np.argmin(r9['coil_v']))
            vc, ic9 = r9['coil_v'][k9], r9['coil_i'][k9]
            tc9, iw9 = self_heat(ic9 * (rs + coil_rc(T, 0.9)), rs, T, 0.9)
            m_sc = ic9 / i_mo(T, 'strict', 0.9)
            m_sw = iw9 / i_mo(tc9, 'strict', 0.9)
            k1 = int(np.argmin(r1['coil_i']))
            ic1 = r1['coil_i'][k1]
            tc1, iw1 = self_heat(ic1 * (rs + coil_rc(T, 1.1)), rs, T, 1.1)
            m_ac, m_aw = ic1 / i_mo(T), iw1 / i_mo(tc1)
            vd = r9['vd']
            sc.append((vd, m_sc)); sw.append((vd, m_sw)); ac.append((r1['vd'], m_ac)); aw.append((r1['vd'], m_aw))
            print(f'    {T:3.0f} {bus:6.2f} {vd:6.3f} | {vc:7.3f} {(m_sc - 1) * 100:+10.1f}% {(m_sw - 1) * 100:+10.1f}% {tc9:5.1f} | '
                  f'{ic1 * 1e3:7.3f} {(m_ac - 1) * 100:+7.1f}% {(m_aw - 1) * 100:+7.1f}%')
        need[T] = {(rd, mm): _cross_vd(pts, mm) for rd, pts in (('strict cold', sc), ('strict warm', sw), ('AT cold', ac), ('AT warm', aw))
                   for mm in (1.0, 1.05)}
    print(f'\n    V_D needed (V; margin 0 at the bare guarantee / with the 5 % allowance) against the qualifier\'s band {lo_:.3f}-{hi_:.3f} V:')
    rowfmt = lambda x: '   -  ' if x is None else ('<13.0 ' if x < 0 else f'{x:6.3f}')
    worst = {}
    for T in BQ_T:
        cells = []
        for rd in ('strict cold', 'strict warm', 'AT cold', 'AT warm'):
            a, b = need[T][(rd, 1.0)], need[T][(rd, 1.05)]
            cells.append(f'{rd} {rowfmt(a)} / {rowfmt(b)}')
            for mm, x in ((1.0, a), (1.05, b)):
                if x is not None and x > 0:
                    w = worst.setdefault((rd.split()[0], mm, T <= 70), (0, None))
                    if x > w[0]:
                        worst[(rd.split()[0], mm, T <= 70)] = (x, T)
        print(f'      {T:3.0f} C: ' + ' | '.join(cells))
    print('    covered = the band\'s low end is at or above the need (the qualifier alone; the current monitor adds the AT reading):')
    for (rd, mm, r70), (x, T) in sorted(worst.items()):
        print(f'      {rd:6s} x{mm:.2f} {"0-70 C" if r70 else "0-85 C"}: highest need {x:.3f} V ({T:.0f} C) -> '
              f'{"covered" if lo_ >= x else "NOT covered"} ({(lo_ / x - 1) * 100:+.1f} %)')
    BQ.update(need=need, lo=lo_, hi=hi_)
    # (b) the qualifier's trip point, extracted from each row's MON_V - MON_Q (the divider is linear)
    print('\n    (b) UM-D\'s trip point on V_D, from the operating point: V_D,th = V_D - (V(MON_V) - V(MON_Q) - VIO) x (RD1 + RD2) / RD2')
    k = FINAL.get('monv', {}).get('rd2', MON['rd2']) / (MON['rd1'] + MON['rd2'])
    ths = []
    for key, r in tab.items():
        bus, T, krc, vio = key
        e = r['e']
        x = r['vd'] - (e['mon_v'] - e['mon_qv']) / k
        ths.append((x, T, vio))
    for vio in (0.0, 5.5e-3, -5.5e-3):
        xs = [x for x, T, v in ths if v == vio]
        if xs:
            print(f'      VIO {vio * 1e3:+5.1f} mV: {min(xs):.3f} .. {max(xs):.3f} V over 0-85 C, 13-16.72 V (nominal {vth:.3f} V)')
    # (c) availability on the normal bus
    print(f'\n    (c) availability: V_D on the lowest normal bus ({V_NLO} V) and the nominal ({V_NOM} V), Q1 bc817m + QG max, against\n'
          f'        the band\'s top {hi_:.3f} V; and the lowest coil current against the current monitor\'s top ({THR.get("hi", float("nan")) * 1e3:.3f} mA, thr)')
    for bus in (V_NLO, V_NOM):
        for T in BQ_T:
            for krc in (0.9, 1.1):
                r = tab.get((bus, T, krc, 0.0))
                if not r:
                    continue
                imin = min(r['coil_i'])
                tc, iw = self_heat(imin * (rs + coil_rc(T, krc)), rs, T, krc)
                print(f'      {bus:6.2f} V {T:3.0f} C krc {krc:.1f}: V_D {r["vd"]:.3f} V ({(r["vd"] / hi_ - 1) * 100:+.1f} % over the top); '
                      f'coil {iw * 1e3:.3f} mA warm ({(iw / THR["hi"] - 1) * 100 if THR else float("nan"):+.1f} % over the monitor top, all equal)')
    # (d) transient: un-mute with the relays at the strict rule, -10 % coils (one reel), qualifier at its band's low end
    print('\n    (d) un-mute with the relays\' pick-up at the STRICT rule for their own coil (-10 % coils, one reel; L 1 H, mechanics\n'
          '        max), the qualifier at its band\'s LOW end (the unsafe corner) unless "nom"; warm = coil at Tc (self-heated)')
    F = dict(FINAL)
    lowq = dict(kq=1 - BUSQ_TOL)
    jobs = []
    for T, buses in ((70.0, (13.2, 13.5, 13.75, 14.5, 15.0, 15.3, 15.6, 16.0)), (85.0, (13.8, 14.05, 14.3, 15.0, 15.3, 15.6, 16.0, 16.72)),
                     (25.0, (V_LOW, 13.5, 15.0, 16.0)), (0.0, (V_LOW, 15.0, 16.0))):
        for bus in buses:
            jobs.append(dict(p=dict(F, monv=lowq, **(LOWTHR if bus < 13.55 else {})), bus=bus, T=T, krc=0.9, L=1.0, mech='max',
                             rule='strict', tag=f'bq_{bus}_{T:g}', tstop=0.1))
    for T in (70.0, 85.0):
        for bus in (15.0, 15.3, 15.6):
            vd = bus - 0.25
            tc, _ = self_heat(vd, FINAL['rser'], T, 0.9)
            jobs.append(dict(p=dict(F, monv=lowq), bus=bus, T=T, Tc=tc, krc=0.9, L=1.0, mech='max', rule='strict',
                             tag=f'bqw_{bus}_{T:g}', tstop=0.1))
    for bus, T in ((13.5, 70.0), (14.3, 85.0)):        # the check's overlap rows, the qualifier nominal
        jobs.append(dict(p=dict(F, **(LOWTHR if bus < 13.55 else {})), bus=bus, T=T, krc=0.9, L=1.0, mech='max', rule='strict',
                         tag=f'bqnom_{bus}_{T:g}', tstop=0.1))
    out = pool(_unmute_job, jobs)
    _print_unmute(out)
    # (e) latent monitor faults
    print('\n    (e) one latent (silent) monitor fault, then an un-mute where the relays do NOT pull in: AT rows = +10 % coils at the\n'
          '        design rule, 85 C, 13.55 V (the current monitor blocks; the qualifier also, V_D < its band); strict rows = -10 %\n'
          '        coils at the strict rule, 70 C, 13.5 V (only the qualifier blocks: the coils carry 7.9 mA, over the current\n'
          '        threshold); open-coil rows = K1\'s winding open at 16.72 V, 25 C (only the current monitor blocks).\n'
          '        uma_stuck = UM-A\'s output stuck sinking (QEN always on); umb_dead / umd_dead = output open (never sinks).')
    jobs = []
    for lat in (None, 'dmr_short', 'rmr_open', 'uref_short', 'uma_stuck', 'umb_dead', 'uref2_short', 'rd2_open', 'umd_dead'):
        jobs.append(dict(p=dict(F, monv=dict(latent=lat)), bus=13.55, T=85.0, krc=1.1, L=1.0, mech='max', rule='design',
                         tag=f'lat_AT_{lat}', tstop=0.1))
    for lat in (None, 'uref_short', 'uma_stuck', 'uref2_short', 'rd2_open', 'umd_dead'):
        jobs.append(dict(p=dict(F, monv=dict(latent=lat), **LOWTHR), bus=13.5, T=70.0, krc=0.9, L=1.0, mech='max', rule='strict',
                         tag=f'lat_ST_{lat}', tstop=0.1))
    for lat in (None, 'uref2_short', 'uref_short', 'uma_stuck'):
        jobs.append(dict(p=dict(F, monv=dict(latent=lat)), bus=V_NOM, T=25.0, krc=1.0, L=1.0, mech='typ', open_k=1,
                         tag=f'lat_OC_{lat}', tstop=0.1))
    _print_unmute(pool(_unmute_job, jobs))
    print(f'    (busq) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()


def _print_unmute(res):
    f = lambda x, t0_: '   -  ' if x is None else f'{(x - t0_) * 1e3:6.2f}'
    for r in res:
        if not ok(r):
            print('    run failed', r[1][:300]); continue
        j = r['job']
        tg = r['t_go'] or 0.0
        Afirst = min([a for a in r['A'].values() if a is not None], default=None)
        ncs = r['nc_open']
        nc_last = None if any(x is None for x in ncs) else max(ncs)
        nov = sum(len(v) for v in r['ov'].values())
        state = ('OVERLAP' if nov else ('A closed, NCs open' if Afirst is not None else 'muted (A open)'))
        okt = [x for x in (r['t_ok'], r.get('t_bq')) if x is not None]
        both = max(okt) if len(okt) == 2 else None
        tcs = (' (coil %.0f)' % j['Tc']) if 'Tc' in j else ''
        print(f"    {j['tag']:22s} {j.get('bus', 0):6.2f} V {j['T']:3.0f} C{tcs:11s} "
              f"krc {j['krc']:.1f} {j.get('rule', 'design'):6s} | coil {r['icoil_end'] * 1e3:6.3f} mA vs pick-up {r['ipu'] * 1e3:6.3f} "
              f"({(r['icoil_end'] / r['ipu'] - 1) * 100:+5.1f} %) V_D {r['vd_end']:6.3f} | OK cur {f(r['t_ok'], tg)} bus {f(r.get('t_bq'), tg)} | "
              f"NC {f(nc_last, tg)} | A {f(Afirst, tg)}"
              + (f" (after both OK {(Afirst - both) * 1e3:6.2f})" if (Afirst is not None and both is not None) else '') + f" | {state}")
def _unmute_job(job):
    """un-mute from the muted state (MUTE_T 0.15 V under VREF6, C57 22 nF for this run only so MUTE_GO rises ~1.5 ms in;
    coils at rest, C_g empty) at a fixed bus or a bus profile, K1-K5 as g6k_mon with the pick-up forced to a rule at
    the actual coil; job = dict(p, bus | src, T, krc, L, mech, rule, open_k, stuck_k, rsopen_k, tstop, tag, q2c)"""
    j = dict(job)
    p, T, krc = j['p'], j['T'], j['krc']
    calibrate()
    rc_act = coil_rc(j.get('Tc', T), krc)
    ipu = i_mo(j.get('Tc', T), j.get('rule', 'design'), krc)
    relay = dict(L=j['L'], mech=j['mech'], ipu_pct=ipu * rc_act / 12 * 100, corner='mean')
    txt = ctrl_text(p, T, 'max') + c2_text(p, j.get('Tc', T), 'typ', 'max', 'G6K', krc, relay=relay, open_k=j.get('open_k'),
                                           stuck_k=j.get('stuck_k'), rsopen_k=j.get('rsopen_k'), q2c=j.get('q2c'))
    if j.get('src') is None:
        txt = sub1(txt, f"C57 mute_t 0 {p['c57']:.6g}", 'C57 mute_t 0 22n') + mon_nodeset(p, j['bus'], 'muted')
        src = f"VBP vbusp 0 {j['bus']:.6g}\nVBN vbusn 0 -17\n"
        ic = f'v(mute_t)={p["vz"] - 0.15:.4f} v(g2)=0 ' + ' '.join(oc.g6k_ic(f'K{k}', False) for k in range(1, 6))
    else:
        src = j['src']
        txt += mon_nodeset(p, V_NOM, 'play', j.get('Tc', T), krc)
        ic = f'v(mute_t)={mt_steady(p, V_NOM):.4f} v(g2)={p["vz"] - 0.05:.3f} ' + ' '.join(oc.g6k_ic(f'K{k}', True) for k in range(1, 6))
    bq = p.get('mon') and dict(MON, **p.get('monv', {}))['busq']
    vecs = ['mute_go', 'rly_drv', 'g2', 'vbusp'] + (['mon_en', 'mon_m', 'mon_r'] if p.get('mon') else []) + \
           (['mon_v', 'mon_qv'] if bq else []) + \
           [f'k{k}_snc' for k in range(1, 6)] + [f'xk{k}.cp' for k in range(1, 6)] + [f'xk{k}.m' for k in range(1, 6)] + \
           [f'i(V_{s})' for s, _, _ in STR_LINE]
    d = oc.run(src + txt, f"des_um_{j['tag']}", j.get('tstop', 0.1), vecs, tstep='10u', tmax='20u', ic=ic + latch_ic(p),
               options=f'temp={T}')
    t = d['t']
    ic_ = np.array([(d['vbusp'] - d[f'xk{k}.cp']) / (1e9 if j.get('rsopen_k') == k else p['rser']) for k in range(1, 6)])   # R_s currents
    nc_any = np.max(np.array([d[f'k{k}_snc'] for k in range(1, 6)]), axis=0) > 0.5
    rcw = coil_rc(j.get('Tc', T), krc)
    vcoil = np.array([d[f'xk{k}.cp'] - d['rly_drv'] for k in range(1, 6)])        # across R_wire + L (= the coil)
    out = dict(job=job, t_go=oc.cross(t, d['mute_go'], 0, rising=True), i_end=float(ic_[:, -1].min()), i_min=ic_.min(axis=0),
               nc_open=[oc.cross(t, d[f'k{k}_snc'], 0.5, rising=False) for k in range(1, 6)], nc_end=bool(nc_any[-1]),
               ipu=ipu, icoil_end=float(min(vcoil[:, -1]) / rcw), vd_end=float(d['vbusp'][-1] - d['rly_drv'][-1]))
    out['t_ok'] = oc.cross(t, d['mon_en'], 1.0, rising=False) if p.get('mon') else None
    out['t_bq'] = None
    if bq:              # UM-D's inputs: OK = MON_V above MON_Q (+VIO); the time it last became OK (it reads OK while muted)
        okd = (d['mon_v'] > d['mon_qv']) & (d['rly_drv'] < 0.5 * d['vbusp'])
        ivs = oc.intervals(t, okd)
        out['bq_end'] = bool(okd[-1])
        out['t_bq'] = float(ivs[-1][0]) if (ivs and ivs[-1][1] is None) else None
    A, ov = {}, {}
    for c in oc.PM_CORNERS:
        st = np.zeros_like(t)
        for s, _, _ in STR_LINE:
            st = np.maximum(st, oc.pm_track(t, d[f'i(V_{s})'], 'AQW212S', c, T, None, start_lit=(j.get('src') is not None)))
        k = np.where(st > 0.5)[0]
        A[c] = float(t[k[0]]) if len(k) else None
        ovk = (st > 0.5) & nc_any
        ov[c] = oc.intervals(t, ovk)
    out['A'], out['ov'] = A, ov
    out['A_open'] = {}
    if j.get('src') is not None:            # profile runs: the A conducting intervals (union of corners)
        for c in oc.PM_CORNERS:
            st = np.zeros_like(t)
            for s, _, _ in STR_LINE:
                st = np.maximum(st, oc.pm_track(t, d[f'i(V_{s})'], 'AQW212S', c, T, None, start_lit=True))
            out['A_open'][c] = oc.intervals(t, st < 0.5)
        out['ok_iv'] = oc.intervals(t, d['mon_en'] < 1.0) if p.get('mon') else []
    return out


def mon_jobs():
    jobs = []
    F = dict(FINAL)
    # (a) the threshold from both sides: the bus where the +10 % coil sits at I_th, hot and cold (25 C: repair pass)
    for T in (0.0, 25.0, 70.0, 85.0):
        for bus in (V_LOW, 13.55, 14.5, 15.0, 15.5, V_NLO, V_NOM, V_PEAK):
            for L in (0.4, 3.0):
                jobs.append(dict(p=dict(F, **(LOWTHR if bus < 13.55 else {})), bus=bus, T=T, krc=1.1, L=L, mech='max',
                                 tag=f'a_{bus}_{T:g}_{L}', tstop=0.1))
    # (b) failures at the nominal bus: an open coil winding, an open series resistor, a stuck armature; and the
    # signed-off drive (no monitor) for comparison
    for T in (25.0, 85.0):
        for k in (1, 3):
            jobs.append(dict(p=F, bus=V_NOM, T=T, krc=1.0, L=1.0, mech='typ', open_k=k, tag=f'b_open{k}_{T:g}', tstop=0.1))
            jobs.append(dict(p=F, bus=V_NOM, T=T, krc=1.0, L=1.0, mech='typ', rsopen_k=k, tag=f'b_rsopen{k}_{T:g}', tstop=0.1))
            jobs.append(dict(p=dict(F, monv=dict(gross=False)), bus=V_NOM, T=T, krc=1.0, L=1.0, mech='typ', rsopen_k=k,
                             tag=f'b_rsopen{k}_nogross_{T:g}', tstop=0.1))
            jobs.append(dict(p=F, bus=V_NOM, T=T, krc=1.0, L=1.0, mech='typ', stuck_k=k, tag=f'b_stuck{k}_{T:g}', tstop=0.1))
        for bus in (V_LOW, 13.55, V_NOM):
            jobs.append(dict(p=dict(SIGNED, **(LOWTHR if bus < 13.55 else {})), bus=bus, T=T, krc=1.1, L=1.0, mech='max', tag=f'b_signed_{bus}_{T:g}', tstop=0.1))
            jobs.append(dict(p=dict(SIGNED, **(LOWTHR if bus < 13.55 else {})), bus=bus, T=T, krc=1.0, L=1.0, mech='typ', open_k=1, tag=f'b_signed_open_{bus}_{T:g}',
                             tstop=0.1))
    # (c) the fast bbm corner (R_g -1 %, C_g -10 %, D7 6.6 V, Q2 Vth 0.8 V) against the slowest pull-in: mech max, L 3 H,
    # the coil just over I_th (bus where the +10 % warm coil sits at I_th,max)
    for T in (0.0, 70.0):
        for bus in (V_NLO, V_NOM):
            jobs.append(dict(p=dict(F, rgk=0.99, cgk=0.9, vz=6.6), bus=bus, T=T, krc=1.1, L=3.0, mech='max', q2c='min',
                             tag=f'c_fastbbm_{bus}_{T:g}', tstop=0.1))
    # (d) a bus sag through the threshold while playing (70 C, +10 % coil warm): 16.72 V -> 15.0 / 14.0 V over 20 ms,
    # held 40 ms, back over 20 ms; the relays stay held (drop-out ~2 mA); A must open and re-close only a bbm after the
    # monitor's OK
    for lev in (15.0, 14.0):
        src = (f'VBP vbusp 0 PWL(0 {V_NOM} 20m {V_NOM} 40m {lev} 80m {lev} 100m {V_NOM})\nVBN vbusn 0 -17\n')
        for T in (70.0, 25.0):
            jobs.append(dict(p=F, src=src, T=T, Tc=T + 13.0, krc=1.1, L=1.0, mech='typ', tag=f'd_sag{lev}_{T:g}', tstop=0.2))
    return jobs


def t_mon():
    t0 = time.time()
    n0 = len(REJ)
    p = FINAL
    ith = mon_ith(p)
    print('=== (mon) POINT 2b: THE COIL-CURRENT MONITOR IN TRANSIENT (ctrl + the final drive: BC817-40, QG RG2 1M, R_s 280R,\n'
          '    the monitor with LM4040-2.0 / LM2901B / QEN and the bus qualifier UM-D (nominal); K1-K5 as g6k_mon with the pick-up\n'
          '    forced to the design (ampere-turns) rule at the actual coil (the worst unit), +10 % coil unless noted, mechanics\n'
          '    max; A = first closing of any string at any r4 corner (typ / max / min / fon); NC = the last of the five NCs to\n'
          '    open; times in ms after MUTE_GO rises). The strict reading and the latent faults are in (busq).\n'
          f'    Monitor threshold (nominal, R_s current): {ith * 1e3:.3f} mA ({ith * (1 - MON_TOL) * 1e3:.3f}-{ith * (1 + MON_TOL) * 1e3:.3f} with the band); '
          f'qualifier {busq_vth():.3f} V on V_D.')
    print('    Columns (repair pass): the coil current at the end against the relay\'s pick-up; V_D at the end; "OK cur" = UM-A\'s\n'
          '    OK (MON_EN low), "bus" = UM-D\'s inputs OK (V_D over its threshold); A after both OK = the bbm actually given.')
    res = pool(_unmute_job, mon_jobs())
    rows = []
    for r in res:
        if not ok(r):
            print('    run failed', r[1][:300]); continue
        j = r['job']
        rows.append((j, r))
    _print_unmute([r for j, r in rows if not j['tag'].startswith('d_')])
    print('    (d) a bus sag through the threshold while playing (relays held): monitor OK intervals, A open intervals (union of\n'
          '        corners), overlaps')
    for j, r in rows:
        if not j['tag'].startswith('d_'):
            continue
        aop = sorted(set((round(a, 4), None if b is None else round(b, 4)) for v in r['A_open'].values() for a, b in v))
        nov = sum(len(v) for v in r['ov'].values())
        print(f"      {j['tag']:16s}: monitor OK {', '.join(f'{a * 1e3:.1f}-' + ('end' if b is None else f'{b * 1e3:.1f}') for a, b in r['ok_iv'])} ms; "
              f"A open {', '.join(f'{a * 1e3:.1f}-' + ('end' if b is None else f'{b * 1e3:.1f}') for a, b in aop) or 'never'} ms; "
              f"NC closed at the end {r['nc_end']}; overlaps {nov}")
    print(f'    (mon) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()
    return rows


# ============================================================================================== (cm) common mode
def t_cm():
    """the monitor comparators' inputs against the LM2901B's common-mode range (SLCS006Z: (V-) - 0.1 V .. (V+) - 2.0 V over
    temperature; 'only one input needs to be in the valid common mode range'): steady play at the lowest buses where A can
    be on (the qualifier: V_D >= its band's low end) and up to 19.7 V"""
    t0 = time.time()
    n0 = len(REJ)
    print('=== (cm) THE MONITOR COMPARATORS\' INPUT RANGE (ctrl + final drive, steady play, Q1 bc817m + QG max; LM2901B on +VL /\n'
          '    GNDD; limit (V+) - 2.0 V over temperature, SLCS006Z 6.8; "only one input needs to be in the valid common mode range").\n'
          '    Margin = limit - input (positive = inside). UM-A / UM-B: MON_M vs MON_R (both near +VBUS - 2.5 V); UM-C: MON_N vs\n'
          '    VREF6; UM-D: MON_V vs MON_Q (near RLY_DRV + 2 V). Valid = the lower input inside.')
    jobs = []
    for bus in (15.3, V_NLO, V_NOM, V_PEAK):
        for T in (0.0, 25.0, 70.0, 85.0):
            for krc in (0.9, 1.1):
                jobs.append((dict(FINAL, q1='bc817m'), bus, T, 'typ', 'max', krc, 'typ'))
    res = [r for r in pool(_st_job, jobs) if ok(r)]
    least = {}
    for r in res:
        p, bus, T, _, _, krc, _ = r['job']
        e = r['e']
        lim = e['vlp'] - 2.0
        cells = []
        for nm, a, b in (('UM-A/B', 'mon_m', 'mon_r'), ('UM-C', 'mon_n', 'vref6'), ('UM-D', 'mon_v', 'mon_q')):
            ma, mb = lim - e[a], lim - e[b]
            valid = max(ma, mb) >= 0
            least.setdefault(nm, []).append((min(ma, mb), max(ma, mb), bus, T, krc))
            cells.append(f'{nm} {e[a]:6.3f}/{e[b]:6.3f} ({ma:+.3f}/{mb:+.3f}){"" if valid else " INVALID"}')
        print(f'    {bus:6.2f} V {T:3.0f} C krc {krc:.1f} | +VL {e["vlp"]:6.3f} | ' + ' | '.join(cells))
    for nm, v in least.items():
        a = min(v, key=lambda x: x[0]); b = min(v, key=lambda x: x[1])
        print(f'    {nm}: least margin of the higher input {a[0]:+.3f} V ({a[2]} V {a[3]:.0f} C krc {a[4]}); of the lower (the one that '
              f'must be inside) {b[1]:+.3f} V ({b[2]} V {b[3]:.0f} C krc {b[4]})')
    print(f'    (cm) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()


# ============================================================================================== (q1) point 1
DESIGNS = {
    'signed': dict(SIGNED, dk='signed'),                                         # MMBT3904, RG2 470K, 560R, no monitor
    'final': dict(FINAL, dk='final'),                                            # BC817-40, RG2 1M, 280R, monitor
    'bss': dict(FINAL, q1='bss', dk='bss'),                                      # BSS138 in Q1's place (datasheet on disk)
    'r59': dict(FINAL, q1='3904', r59=1e3, r240=10e3, rpu=47e3, dk='r59'),       # MMBT3904 with R59 1K0 / R240 10K, R_pu 47K
}
QMIN = {'3904': '3904ds', 'bc817': 'bc817m', 'bss': 'bssmax'}
Q1_BUS = (V_LOW, V_NOM, V_PEAK)
Q1_T = (0, 25, 70, 85)


def kind_of(q):
    return '3904' if q.startswith('3904') else ('bss' if q.startswith('bss') else 'bc817')


def q1_jobs():
    jobs = []
    for dk, p in DESIGNS.items():
        for qmin in (False, True):
            pq = dict(p, q1=QMIN[p['q1']] if qmin else p['q1'])
            for qgc in ('typ', 'max'):
                for bus in Q1_BUS:
                    for T in Q1_T:
                        jobs.append((dict(pq, **(LOWTHR if bus < 13.55 else {})), bus, T, 'typ', qgc, 0.9, 'min'))
    return jobs


def _muted_job(job):
    p, bus, T, isnk = job
    calibrate()
    p = dict(p, isnk=isnk)
    txt = ctrl_text(p, T, 'typ') + c2_text(p, T, 'typ', 'typ', 'R', 1.0)
    txt = sub1(txt, f'XU11A mute_t vref6 mute_go vlp vln CMP isnk={isnk}', f'XU11A mute_t vref6 u11o vlp vln CMP isnk={isnk}\nVU11 mute_go u11o 0')
    txt += mon_nodeset(p, bus, 'muted')
    src = f'VBP vbusp 0 {bus:.6g}\nVBN vbusn 0 -17\n'
    vecs = ['mute_go', 'rly_b', 'rail_ok', 'i(VIC)', 'i(VU11)', 'flt_n', 'drv_h'] + (['ql_b'] if p.get('latch') else [])
    d = oc.run(src + txt, f"des_mute_{p['dk']}_{bus}_{T}_{isnk}", 4e-3, vecs, tstep='10u', tmax='20u',
               ic='v(mute_t)=0 v(g2)=0' + latch_ic(p), options=f'temp={T}')
    return dict(job=job, e={k: float(v[-1]) for k, v in d.items()})


def _rv9b_job(job):
    p, T, isnk = job
    calibrate()
    p = dict(p, isnk=isnk)
    z = oc.bus_event('lrs_b')
    tstop = float(z['t'][-1] - z['t'][0])
    txt = ctrl_text(p, T, 'typ') + c2_text(p, T, 'typ', 'typ', 'R', 1.0) + mon_nodeset(p, float(z['cbp'][0]), 'play', T)
    vecs = ['rail_ok', 'mute_go', 'rly_b', 'qgg', 'q1e', 'rly_drv', 'i(VIC)', 'i(V_S_ph)', 'g2'] + \
           [f'i(V_{s})' for s, _, _ in STR_LINE] + [f'i(VK{k})' for k in range(1, 6)]
    d = oc.run(oc.bus_pwl('lrs_b') + txt, f"des_rv9b_{p['dk']}_{T}_{isnk}", tstop, vecs, tstep='20u', tmax='50u',
               ic=f'v(mute_t)={mt_steady(p, V_NOM):.4f} v(g2)={p["vz"] - 0.05:.3f}' + latch_ic(p), options=f'temp={T}')
    m = d['t'] >= d['t'][-1] - 0.02
    return dict(job=job, e={k: float(np.mean(v[m])) for k, v in d.items()})


def bss138_off(T, vgs):
    """BSS138 off-state drain current (hand ESTIMATE): IDSS 0.5 uA at 25 C / 5 uA at 125 C (log-interpolated) +
    subthreshold from VGS(th) min 0.8 V at 1 mA, -2 mV/C, 1.5 kT/q per e-fold"""
    idss = 0.5e-6 * 10 ** ((T - 25) / 100.0)
    vth = 0.8 - 0.002 * (T - 25)
    sl = 1.5 * 8.617e-5 * (T + 273.15) * math.log(10)
    return idss + 1e-3 * 10 ** (-(vth - vgs) / sl)


def t_q1():
    t0 = time.time()
    n0 = len(REJ)
    print('=== (q1) POINT 1: Q1 AND QG WITH c2\'s LOAD (ctrl + QG + the c2 drive; steady play state at the bus\'s own MUTE_T;\n'
          '    stiff bus, -VBUS -17 V). Q1\'s load at its largest: the five coils at Rc(T) x 0.9, the phones string at TLP3555A\n'
          '    VF min, R_pu. Designs: signed = as signed off (MMBT3904, 560R, RG2 470K, no monitor); final = BC817-40, 280R,\n'
          '    RG2 1M, monitor; bss = a BSS138 in Q1\'s place (gate via R59 / R240); r59 = MMBT3904 kept with R59 1K0, R240\n'
          '    10K, R_pu 47K. Q1 typ / min card; QG typ (Vth 1.3 V) / max (Vth 1.5 V, 6 ohm at 4.5 V).\n'
          '    Rule (item): saturated if forced beta <= hFE_min / 2 (datasheet minimum at IC and T) or VCE <= 0.2 V; for the\n'
          '    BSS138 VDS <= 0.2 V. "A on" = the A strings lit (S_main > 1 mA).')
    res = pool(_st_job, q1_jobs())
    rows = []
    print(f'    {"design":6s} {"Q1":7s} {"QG":4s} {"bus":>6s} {"T":>3s} | {"IC mA":>6s} {"IB mA":>6s} {"fb":>5s} {"hFEmin/2":>8s} {"VCE":>6s} '
          f'{"QG VDS":>6s} {"VGS":>5s} | {"rule":5s} {"A":3s} | coil mA  ph mA')
    for r in res:
        if not ok(r):
            print('    run failed', r[1][:200]); continue
        p, bus, T, ledc, qgc, krc, phled = r['job']
        kd = kind_of(p['q1'])
        hm = hfe_min(kd, r['ic'], T) / 2 if kd != 'bss' else float('nan')
        fbv = r['ic'] / r['ib'] if (kd != 'bss' and r['ib'] > 1e-9) else float('nan')
        good = (r['vce'] <= 0.2) if kd == 'bss' else (fbv <= hm or r['vce'] <= 0.2)
        alive = r['s']['S_main'] > 1e-3
        rows.append(dict(dk=p['dk'], q1=p['q1'], qgc=qgc, bus=bus, T=T, ic=r['ic'], fb=fbv, hm=hm, vce=r['vce'], vds=r['vds'],
                         ok=good, alive=alive))
        print(f"    {p['dk']:6s} {p['q1']:7s} {qgc:4s} {bus:6.2f} {T:3d} | {r['ic'] * 1e3:6.2f} {r['ib'] * 1e3:6.3f} {fbv:5.1f} {hm:8.1f} "
              f"{r['vce']:6.3f} {r['vds']:6.3f} {r['vgs']:5.2f} | {'sat' if good else 'FAIL':5s} {'on' if alive else 'OFF':3s} | "
              f"{r['coils'][0] * 1e3:6.3f} {r['ph'] * 1e3:6.2f}")
    print('    summary per design: corners failing the rule; least margin; largest Q1 + QG drop')
    for dk in DESIGNS:
        sel = [x for x in rows if x['dk'] == dk]
        if not sel:
            continue
        nf = sum(not x['ok'] for x in sel)
        dmax = max(sel, key=lambda x: x['vce'] + x['vds'])
        lst = min(sel, key=lambda x: (x['hm'] / x['fb'] if x['fb'] == x['fb'] else 0.2 / max(x['vce'], 1e-6)))
        print(f"      {dk:6s}: {nf} of {len(sel)} corners fail; A dark in {sum(not x['alive'] for x in sel)}; least {lst['q1']} QG {lst['qgc']} "
              f"{lst['bus']} V {lst['T']} C (fb {lst['fb']:.1f} vs {lst['hm']:.1f}, VCE {lst['vce']:.3f}); largest drop "
              f"{dmax['vce'] + dmax['vds']:.3f} V ({dmax['q1']} QG {dmax['qgc']} {dmax['bus']} V {dmax['T']} C)")
    print('\n    (q1b) MUTED (MUTE_GO low, RAIL_OK high) with U11A at its sink corners (CMP isnk 16 mA typ / 6 mA min): MUTE_GO,\n'
          '    RLY_B, Q1 current, U11A\'s sink; the latch\'s base QL_B (reset needs < ~0.4 V)')
    mj = [(DESIGNS[dk], bus, T, isnk) for dk in ('signed', 'final', 'bss', 'r59') for bus in (13.6, V_PEAK) for T in (25, 85)
          for isnk in ('16m', '6m')]
    for r in pool(_muted_job, mj):
        if not ok(r):
            print('    run failed', r); continue
        p, bus, T, isnk = r['job']
        e = r['e']
        print(f"    {p['dk']:6s} {bus:5.1f} {T:3d} {isnk:>4s} | MUTE_GO {e['mute_go']:8.3f} RLY_B {e['rly_b']:7.3f} Q1 {e['i(VIC)'] * 1e6:8.3f} uA "
              f"U11A sink {e['i(VU11)'] * 1e3:6.2f} mA QL_B {e.get('ql_b', float('nan')):7.3f}")
    print('\n    (q1c) RV9b (one LRS stops: -V lost while playing; om_ctrl\'s cached lrs_b bus; mean of the last 20 ms of the\n'
          '    0.3 s window; resistive coils): RAIL_OK, MUTE_GO, RLY_B, QG\'s gate, Q1 current, strings and coils')
    rj = [(DESIGNS[dk], T, isnk) for dk in ('signed', 'final', 'bss') for T in (25, 85) for isnk in ('16m', '6m')]
    for r in pool(_rv9b_job, rj):
        if not ok(r):
            print('    run failed', r); continue
        p, T, isnk = r['job']
        e = r['e']
        print(f"    {p['dk']:6s} {T:3d} {isnk:>4s} | RAIL_OK {e['rail_ok']:6.3f} MUTE_GO {e['mute_go']:6.3f} RLY_B {e['rly_b']:6.3f} QG gate "
              f"{e['qgg']:6.3f} | Q1 {e['i(VIC)'] * 1e6:8.4f} uA | strings {e['i(V_S_main)'] * 1e6:.4f} / {e['i(V_S_cr)'] * 1e6:.4f} / "
              f"{e['i(V_S_mono)'] * 1e6:.4f} / {e['i(V_S_ph)'] * 1e6:.4f} uA | coil {e['i(VK1)'] * 1e6:.3f} uA | QG hand off-current "
              f"{bss138_off(T, e['qgg']) * 1e6:.2f} uA")
    print(f'    turn-off minima: AQW212S fon {oc.pm_thresholds("AQW212S", 0, "fon")[1] * 1e3:.2f} mA (0 C), TLP3555A fon '
          f'{oc.pm_thresholds("TLP3555A", 0, "fon")[1] * 1e3:.3f} mA')
    print(f'    (q1) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()
    return rows


# ============================================================================================== (rph) point 7
RPH_BUS = (V_LOW, 13.55, V_NOM, V_PEAK)
RPH_T = (0, 25, 70, 85)


def rph_jobs():
    jobs = []
    for rph in (1500.0, 1690.0, 1800.0):
        for bus in RPH_BUS:
            for T in RPH_T:
                for q1, qgc, phled, ledc in (('bc817m', 'max', 'max', 'vmax'), ('bc817', 'typ', 'min', 'min')):
                    p = dict(FINAL, rph=rph, q1=q1, **(LOWTHR if bus < 13.55 else {}))
                    jobs.append((p, bus, float(T), ledc, qgc, 1.0, phled))
    return jobs


def erj14_rating(T):
    return 0.5 if T <= 70 else 0.5 * (155 - T) / 85.0


def t_rph():
    t0 = time.time()
    n0 = len(REJ)
    print('=== (rph) POINT 7: R_ph AND THE TLP3555A STRING (ctrl + the final drive, steady play state; R_ph 1K5 / 1K69 / 1K8; low end:\n'
          '    Q1 bc817m + QG max, TLP3555A VF max (+0.16 V per LED); high end: Q1 bc817 + QG typ, VF min (-0.14 V)). The phones\n'
          '    have no relay and no monitor: they play from RAIL_OK\'s threshold up. Limits: operate current of the slow corner at T\n'
          '    (r4 "max", ratio-scaled, est.), 5 mA recommended minimum (Rev.4.0.A sec. 9), IF 30 mA abs max derated -0.3 mA/C\n'
          '    above 25 C (fig. 16.1.1: 12 mA at 85 C); R_ph with the detector shunt on (VBUS^2 / R_ph) against a 1210\'s rating.')
    res = [r for r in pool(_st_job, rph_jobs()) if ok(r)]
    by = {}
    for r in res:
        p, bus, T, ledc, qgc, krc, phled = r['job']
        by[(p['rph'], bus, T, phled)] = r
    print(f'    {"R_ph":>5s} {"bus":>6s} {"T":>3s} | {"low mA":>7s} {"op max":>6s} {"marg":>7s} {"vs 5mA":>7s} | {"high mA":>7s} '
          f'{"abs(T)":>6s} {"hi/abs":>6s} | {"P_Rph W":>7s} {"rating":>6s}')
    worst = {}
    for rph in (1500.0, 1690.0, 1800.0):
        for bus in RPH_BUS:
            for T in RPH_T:
                lo, hi = by.get((rph, bus, float(T), 'max')), by.get((rph, bus, float(T), 'min'))
                if not lo or not hi:
                    continue
                on = oc.pm_thresholds('TLP3555A', T, 'max')[0]
                ab = 30e-3 - 0.3e-3 * max(0, T - 25)
                w = worst.setdefault(rph, dict(m=9, m5=9, hi=0))
                w['m'] = min(w['m'], lo['ph'] / on - 1); w['m5'] = min(w['m5'], lo['ph'] / 5e-3 - 1); w['hi'] = max(w['hi'], hi['ph'] / ab)
                print(f"    {rph:5.0f} {bus:6.2f} {T:3d} | {lo['ph'] * 1e3:7.2f} {on * 1e3:6.2f} {(lo['ph'] / on - 1) * 100:+6.1f}% "
                      f"{(lo['ph'] / 5e-3 - 1) * 100:+6.1f}% | {hi['ph'] * 1e3:7.2f} {ab * 1e3:6.1f} {hi['ph'] / ab * 100:5.0f}% | "
                      f"{bus ** 2 / rph:7.3f} {erj14_rating(T):6.2f}")
    for rph, w in worst.items():
        print(f'    R_ph {rph:.0f}: least margin over the slow-corner operate current {w["m"] * 100:+.1f} %, over 5 mA {w["m5"] * 100:+.1f} %; '
              f'highest current / derated abs max {w["hi"] * 100:.0f} %')
    print(f'    (rph) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()
    return worst


# ============================================================================================== (timer) point 5
VEC_TM = ['rail_ok', 'mute_t', 'mute_go', 'vref6', 'vlp', 'vln', 'rly_drv', 'ql_b']


def _up_job(job):
    """power-up from cold (both rails ramp together over 30 ms) to MUTE_GO's rise: job = (p, bus, isnk, tstop)"""
    p, bus, isnk, tstop = job
    calibrate()
    p = dict(p, isnk=isnk)
    txt = ctrl_text(p, 25.0, 'typ') + c2_text(p, 25.0, 'typ', 'typ', 'R', 1.0)
    src = f'VBP vbusp 0 PWL(0 0 30m {bus:.6g})\nVBN vbusn 0 PWL(0 0 30m -17)\n'
    d = oc.run(src + txt, f"des_up_{bus}_{isnk}_{p['c57']:g}_{p['vz']:g}_{p['r55']:g}", tstop, VEC_TM, tstep='200u', tmax='1m',
               ic='v(mute_t)=0 v(g2)=0' + latch_ic(p))
    t = d['t']
    tgo = oc.cross(t, d['mute_go'], 0, after=0.035, rising=True)
    up_k = np.where((d['rail_ok'][1:] >= 0) & (d['rail_ok'][:-1] < 0))[0]
    up_k = [k for k in up_k if tgo is None or t[k] < tgo]
    tok = oc.cross(t, d['rail_ok'], 0, after=float(t[up_k[-1]]) - 1e-9, rising=True) if up_k else None
    out = dict(job=job, tok=tok, tgo=tgo, delay=None if (tok is None or tgo is None) else tgo - tok)
    if tgo is not None:
        out['mt100'] = float(np.interp(tgo + 0.1, t, d['mute_t'])) if tgo + 0.1 < t[-1] else None
        out['go_hi'] = float(d['mute_go'][-1]); out['rok_hi'] = float(d['rail_ok'][-1]); out['vref'] = float(d['vref6'][-1])
    if tok is not None:
        m = (t > tok + 0.5) & (t < (tgo - 0.05 if tgo else t[-1]))
        out['go_lo'] = float(np.mean(d['mute_go'][m])); out['rok_mute'] = float(np.mean(d['rail_ok'][m]))
        out['vref_mute'] = float(np.mean(d['vref6'][m]))
        out['mt0'] = float(np.interp(tok + 0.5, t, d['mute_t'])); out['t0'] = 0.5
    return out


def analytic_delay(c57, r55, r57, vrok, vgo, vref, mt0):
    rp = r55 * r57 / (r55 + r57)
    vinf = (vrok / r55 + vgo / r57) * rp
    if vinf <= vref:
        return float('inf')
    return c57 * rp * math.log((vinf - mt0) / (vinf - vref))


def _dip_rearm_job(job):
    p, rail, level, ms, mt, tag = job
    calibrate()
    txt = ctrl_text(p, 25.0, 'typ') + c2_text(p, 25.0, 'typ', 'typ', 'R', 1.0)
    tstop = oc.T_DIP + ms * 1e-3 + 20e-3
    txt += mon_nodeset(p, 17.0)
    d = oc.run(oc.dip_src(rail, level, ms, edge=2e-6) + txt, f'des_dip_{tag}_{rail}_{level}_{ms}', tstop, VEC_TM,
               tstep='2u', tmax='5u', ic=f'v(mute_t)={mt:.6f} v(g2)={p["vz"] - 0.05:.3f}' + latch_ic(p))
    t = d['t']
    rok = oc.intervals(t, d['rail_ok'] < 0)
    go = oc.intervals(t, d['mute_go'] < 0)
    return dict(job=job, rok=sum(((b if b is not None else t[-1]) - a) for a, b in rok), go=go, mt_min=float(d['mute_t'].min()),
                mt_end=float(d['mute_t'][-1]), vref=float(d['vref6'][-1]))


def _rearm_full_job(job):
    p, mt = job
    calibrate()
    txt = ctrl_text(p, 25.0, 'typ') + c2_text(p, 25.0, 'typ', 'typ', 'R', 1.0)
    txt += mon_nodeset(p, 17.0)
    d = oc.run(oc.dip_src('p', 12.0, 20, edge=2e-6) + txt, 'des_rearm_full', 9.0, VEC_TM, tstep='200u', tmax='1m',
               ic=f'v(mute_t)={mt:.6f} v(g2)={p["vz"] - 0.05:.3f}' + latch_ic(p))
    te = oc.T_DIP + 20e-3
    tb = oc.cross(d['t'], d['mute_go'], 0, after=te + 0.05, rising=True)
    return None if tb is None else tb - te


TIMER_CORNERS = [(bus, isnk, c57, vz) for bus in (13.6, 17.0, 19.7) for isnk in ('16m', '6m')
                 for c57 in (1.98e-6, 2.2e-6, 2.42e-6) for vz in (5.8, 6.2, 6.6)]
MT_STATES = {}
MT_DEFAULT = {'a': 6.3019, 'b': 15.3510}


def t_timer():
    t0 = time.time()
    n0 = len(REJ)
    print('=== (timer) POINT 5: R55 2M2 -> 4M7 (ctrl: the final control: BC817-40, QG with RG2 1M, the latch\'s RL3 on MUTE_GO;\n'
          '    both rails ramped together over 30 ms from cold; delay = MUTE_GO\'s rise - RAIL_OK\'s rise). U11A\'s low level\n'
          '    enters through R57 (22M from MUTE_GO to MUTE_T) and pulls MUTE_T\'s target down while muted, so its sink corner\n'
          '    (CMP isnk 16 mA typ / 6 mA min) moves the delay. C57 +/-10 % (K), D7 5.8 / 6.2 / 6.6 V (BZT52C6V2 family, est.).')
    jobs = [(dict(FINAL, c57=c57, vz=vz), bus, isnk, 24.0) for bus, isnk, c57, vz in TIMER_CORNERS]
    jobs += [(dict(FINAL, r55=2.2e6), 17.0, '16m', 4.0), (dict(FINAL, r55=2.2e6), 17.0, '6m', 4.0)]
    res = [r for r in pool(_up_job, jobs) if ok(r)]
    print(f'    {"bus":>5s} {"sink":>4s} {"C57":>6s} {"D7":>4s} {"R55":>5s} | {"delay s":>7s} {"analytic":>8s} | {"RAIL_OK":>7s} '
          f'{"GO low":>7s} {"VREF6":>6s} {"MT@.5s":>6s} | {"MT 0.1 s":>8s} {"GO high":>7s}')
    nom, dl = None, []
    for r in res:
        p, bus, isnk, _ = r['job']
        if r['delay'] is None:
            why = ('RAIL_OK stays low: D7 at 6.6 V puts the +V threshold at ~14.4 V' if r['tok'] is None else
                   f"MUTE_GO did not rise within {r['job'][3]:.0f} s")
            print(f"    {bus:5.1f} {isnk:>4s} {p['c57'] * 1e6:6.2f} {p['vz']:4.1f} {p['r55'] / 1e6:5.1f} | {why}"); continue
        an = r['t0'] + analytic_delay(p['c57'], p['r55'], p['r57'], r['rok_mute'], r['go_lo'], r['vref_mute'], r['mt0'])
        print(f"    {bus:5.1f} {isnk:>4s} {p['c57'] * 1e6:6.2f} {p['vz']:4.1f} {p['r55'] / 1e6:5.1f} | {r['delay']:7.3f} {an:8.3f} | "
              f"{r['rok_mute']:7.3f} {r['go_lo']:7.2f} {r['vref_mute']:6.3f} {r['mt0']:6.3f} | "
              f"{r['mt100'] if r.get('mt100') is not None else float('nan'):8.4f} {r['go_hi']:7.3f}")
        assert abs(an - r['delay']) < 0.02 * r['delay'] + 0.01, ('analytic delay off', an, r['delay'])
        if p['r55'] == 4.7e6:
            dl.append((r['delay'], bus, isnk, p['c57'], p['vz'], r))
            if bus == 17.0 and isnk == '16m' and p['c57'] == 2.2e-6 and p['vz'] == 6.2:
                nom = r
    lo, hi = min(dl, key=lambda x: x[0]), max(dl, key=lambda x: x[0])
    print(f'    simulated spread (R55 4M7): {lo[0]:.2f} s ({lo[1]} V, sink {lo[2]}, C57 {lo[3] * 1e6:.2f} u, D7 {lo[4]} V) .. '
          f'{hi[0]:.2f} s ({hi[1]} V, sink {hi[2]}, C57 {hi[3] * 1e6:.2f} u, D7 {hi[4]} V); nominal {nom["delay"]:.3f} s')

    def spread(r, c57, vz_shift, k55, k57, vio):
        p = r['job'][0]
        return r['t0'] + analytic_delay(c57, p['r55'] * k55, p['r57'] * k57, r['rok_mute'], r['go_lo'], r['vref_mute'] + vz_shift + vio, r['mt0'])
    a = spread(lo[5], lo[3] * 0.98, -0.023 * 25 / 10, 0.99, 1.01, -5.5e-3)
    b = spread(hi[5], hi[3] * 1.02, +0.023 * 45 / 10, 1.01, 0.99, +5.5e-3)
    print(f'    with R55 / R57 1 %, the LM393B offset (+/-5.5 mV) and 0-70 C (VREF6 +2.3 mV/C from 25 C, C57 +/-2 %; est.) on the\n'
          f'    extreme rows: {a:.2f} .. {b:.2f} s (analytic from their simulated levels)')
    print('    MUTE_T states with R55 4M7 for .ic cards (nominal parts, typ sink): MT_100MS = MUTE_T 0.1 s after MUTE_GO\'s rise\n'
          '    (simulated); MT_60S = 60 s after (analytic toward the play-state target); DC = the play-state target')
    mts = {}
    for r in res:
        p, bus, isnk, _ = r['job']
        if p['r55'] != 4.7e6 or isnk != '16m' or p['c57'] != 2.2e-6 or p['vz'] != 6.2 or r.get('mt100') is None:
            continue
        rp = p['r55'] * p['r57'] / (p['r55'] + p['r57'])
        vinf = (r['rok_hi'] / p['r55'] + r['go_hi'] / p['r57']) * rp
        mt60 = vinf - (vinf - r['mt100']) * math.exp(-59.9 / (p['c57'] * rp))
        mts[bus] = (r['mt100'], mt60, vinf)
        print(f'      +VBUS {bus:4.1f} V: MT_100MS = {r["mt100"]:.4f} V, MT_60S = {mt60:.4f} V, DC {vinf:.4f} V (tau {p["c57"] * rp:.2f} s; '
              f'RAIL_OK {r["rok_hi"]:.3f} V, MUTE_GO high {r["go_hi"]:.3f} V)')
    print(f'      as built (R55 2M2) for comparison: om_ctrl.MT60 = {oc.MT60} V')
    MT_STATES.update(a=mts[17.0][0], b=mts[17.0][1])
    mt100, mt60 = mts[17.0][0], mts[17.0][1]
    print('    RAIL_OK lows that re-arm (MUTE_GO falls), from the 0.1 s and 60 s states (17 V), one rail dipping (2 us edges) to\n'
          '    12 V magnitude or 0.1 V past its threshold; re-arm time = MUTE_T\'s recharge to VREF6 with MUTE_GO low (analytic,\n'
          '    checked against one full simulation below); full = the power-up delay.')
    full = nom['delay']
    jobs = []
    for st, mt in (('a', mt100), ('b', mt60)):
        for rail in ('p', 'n'):
            for lev in (12.0, (13.53 - 0.1) if rail == 'p' else (-14.27 + 0.1)):
                level = lev if rail == 'p' else (-lev if lev > 0 else lev)
                for ms in (0.02, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5, 1, 2, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 10, 15, 20):
                    jobs.append((dict(FINAL), rail, level, ms, mt, st))
    dres = [r for r in pool(_dip_rearm_job, jobs) if ok(r)]
    p = FINAL
    rp = p['r55'] * p['r57'] / (p['r55'] + p['r57'])
    vinf_lo = (nom['rok_mute'] / p['r55'] + nom['go_lo'] / p['r57']) * rp
    table = {}
    for r in dres:
        _, rail, level, ms, mt, st = r['job']
        ta = 0.0
        if r['go']:
            ta = (p['c57'] * rp * math.log((vinf_lo - r['mt_end']) / (vinf_lo - r['vref'])) if r['mt_end'] < r['vref'] else 0.0) + 0.02
        table.setdefault((st, rail, level), []).append((ms, r['rok'], ta, r['mt_min'], bool(r['go'])))
    summ = []
    for key in sorted(table):
        rows = sorted(table[key])
        print(f'    {key[0]:1s} {key[1]} {key[2]:+7.2f} | ' + ' '.join(f'{ms:g}:{rok * 1e3:.2f}->' + (f'{ta:.2f}' if go else '-')
                                                             for ms, rok, ta, mtm, go in rows))
        first = next(((rok, ta) for ms, rok, ta, mtm, go in rows if go), None)
        f50 = next(((rok, ta) for ms, rok, ta, mtm, go in rows if go and ta >= 0.5 * full), None)
        f99 = next(((rok, ta) for ms, rok, ta, mtm, go in rows if go and ta >= 0.99 * full), None)
        summ.append((key, first, f50, f99))
    print(f'    summary (full delay {full:.2f} s): shortest RAIL_OK low (ms) that re-arms / re-arms >= 50 % / >= 99 %')
    for key, first, f50, f99 in summ:
        g = lambda x: '   > 20' if x is None else f'{x[0] * 1e3:7.3f}'
        print(f'      {"0.1 s" if key[0] == "a" else "60 s "} {key[1]} {key[2]:+7.2f} V: {g(first)} / {g(f50)} / {g(f99)}')
    chk = pool(_rearm_full_job, [(dict(FINAL), mt60)])[0]
    if ok(chk) and chk is not None:
        r20 = [x for x in table[('b', 'p', 12.0)] if x[0] == 20][0]
        print(f'    check: +VBUS 12 V for 20 ms from the 60 s state: MUTE_GO back {chk:.3f} s after the dip, analytic {r20[2]:.3f} s')
    print(f'    (timer) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()
    return dict(full=full, mts=mts)


# ============================================================================================== (glitch) point 6
RELAYS = {'nom': dict(L=1.0, mech='typ', corner='mean'), 'relF': dict(L=0.4, mech='typ', corner='max'),
          'opS04': dict(L=0.4, mech='max', corner='max')}
PM_C = ('typ', 'max', 'min', 'fon')


def _glitch_job(job):
    """a bus glitch (one rail to 12 V magnitude for w ms, 2 us edges) with the final drive (K1-K5 as g6k_mon, monitor,
    phones string, latch): job = (w, rail, state, mt, T, rk, p)"""
    w, rail, state, mt, T, rk, p = job
    calibrate()
    txt = ctrl_text(p, T, 'typ') + c2_text(p, T, 'typ', 'typ', 'G6K', 1.0, relay=RELAYS[rk])
    lev = p.get('glevel', 12.0)
    src = oc.dip_src(rail, lev if rail == 'p' else -lev, w, edge=2e-6)
    txt += mon_nodeset(p, 17.0, 'play', T)
    tstop = oc.T_DIP + w * 1e-3 + 60e-3
    vecs = ['rail_ok', 'mute_go', 'rly_drv', 'g2', 'k1_snc', 'i(V_S_main)', 'i(V_S_cr)', 'i(V_S_mono)', 'i(V_S_ph)'] + \
           (['mon_en'] if p.get('mon') else [])
    d = oc.run(src + txt, f'des_gl_{w}_{rail}_{state}_{T:g}_{rk}_{lev:g}', tstop, vecs, tstep='1u', tmax='2u',
               ic=f'v(mute_t)={mt:.5f} v(g2)={p["vz"] - 0.05:.3f} ' + ' '.join(oc.g6k_ic(f'K{k}', True) for k in range(1, 6)) + latch_ic(p),
               options=f'temp={T}')
    t = d['t']
    t0 = oc.T_DIP
    iv = lambda c: [(a - t0, None if b is None else b - t0) for a, b in oc.intervals(t, c)]
    r = dict(job=job, rok=iv(d['rail_ok'] < 0), go=iv(d['mute_go'] < 0), nc=iv(d['k1_snc'] > 0.5),
             mon=iv(d['mon_en'] > 1.0) if p.get('mon') else [])
    ifn = {k: float(d[f'i(V_{k})'][t < t0].mean()) for k in ('S_main', 'S_cr', 'S_mono', 'S_ph')}
    for c in PM_C:
        for k in ('S_main', 'S_cr', 'S_mono'):
            st = oc.pm_track(t, d[f'i(V_{k})'], 'AQW212S', c, T, ifn[k], start_lit=True)
            r[('A', k, c)] = iv(st < 0.5)
            r[('ov', k, c)] = iv((st > 0.5) & (d['k1_snc'] > 0.5))
        st = oc.pm_track(t, d['i(V_S_ph)'], 'TLP3555A', c, T, ifn['S_ph'], start_lit=True)
        r[('P', c)] = iv(st < 0.5)
    return r


def _gap(ivs):
    if not ivs:
        return None
    return (ivs[0][0] * 1e3, None if ivs[-1][1] is None else ivs[-1][1] * 1e3, len(ivs))


GL_W = (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5)


def _crow_job(job):
    """a crowbar or dip on the real bus (om_ctrl's cache) with the final drive: when A and the phones open (each corner)
    against the main L Sense / PHO first moves (1.66 / 6.5 ms), K1's NC closing, and A's re-closing after the NC
    re-opens (dips): job = (ev, T, rk, p, q2c)"""
    ev, T, rk, p, q2c = job
    calibrate()
    z = oc.bus_event(ev)
    t0 = float(z['t_ev']) - float(z['t'][0])
    rl = dict(RELAYS[rk]) if isinstance(rk, str) else dict(rk)
    txt = ctrl_text(p, T, q2c) + c2_text(p, T, 'typ', q2c, 'G6K', 1.0, relay=rl, q2c=q2c)
    vecs = ['rail_ok', 'mute_go', 'rly_drv'] + [f'k{k}_snc' for k in range(1, 6)] + ['i(V_S_main)', 'i(V_S_cr)', 'i(V_S_mono)', 'i(V_S_ph)']
    span = float(z['t'][-1] - z['t'][0])
    txt += mon_nodeset(p, float(z['cbp'][0]), 'play', T)
    rct = ('_frc' + (f"_vz{p['vz']:g}" if p['vz'] != 6.2 else '')) if p.get('cgk') == 0.9 else ''
    d = oc.run(oc.bus_pwl(ev) + txt, f'des_crow_{ev}_{T:g}_{rk if isinstance(rk, str) else "x"}_{q2c}{rct}', min(span, t0 + 0.1), vecs,
               tstep='2u', tmax='5u', ic=f'v(mute_t)={MT_STATES.get("b", MT_DEFAULT["b"]):.5f} v(g2)={p["vz"] - 0.05:.3f} ' +
               ' '.join(oc.g6k_ic(f'K{k}', True) for k in range(1, 6)) + latch_ic(p), options=f'temp={T}')
    t = d['t']
    pre = t < t0
    nc_any = np.max(np.array([d[f'k{k}_snc'] for k in range(1, 6)]), axis=0) > 0.5
    out = dict(job=job, A={}, P={}, back={}, ov={})
    k = np.where((d['rail_ok'] < 0) & (t >= t0))[0]
    out['rok'] = float(t[k[0]] - t0) if len(k) else None
    nck = np.where(nc_any & (t >= t0))[0]
    out['nc'] = float(t[nck[0]] - t0) if len(nck) else None
    ncr = oc.intervals(t, nc_any)
    out['nc_reopen'] = (ncr[-1][1] - t0) if (ncr and ncr[-1][1] is not None) else None
    for c in PM_C:
        last, back = 0.0, None
        stall = np.zeros_like(t)
        for s_ in ('S_main', 'S_cr', 'S_mono'):
            st = oc.pm_track(t, d[f'i(V_{s_})'], 'AQW212S', c, T, float(d[f'i(V_{s_})'][pre].mean()), start_lit=True)
            stall = np.maximum(stall, st)
            kk = np.where((st < 0.5) & (t >= t0))[0]
            last = max(last, float(t[kk[0]] - t0) if len(kk) else 1e9)
            if len(kk):
                kb = np.where((st > 0.5) & (t > t[kk[0]]))[0]
                if len(kb):
                    back = float(t[kb[0]] - t0) if back is None else min(back, float(t[kb[0]] - t0))
        out['A'][c] = last
        out['back'][c] = back
        out['ov'][c] = oc.intervals(t, (stall > 0.5) & nc_any)
        st = oc.pm_track(t, d['i(V_S_ph)'], 'TLP3555A', c, T, float(d['i(V_S_ph)'][pre].mean()), start_lit=True)
        kk = np.where((st < 0.5) & (t >= t0))[0]
        out['P'][c] = float(t[kk[0]] - t0) if len(kk) else 1e9
    return out


def t_glitch():
    t0 = time.time()
    n0 = len(REJ)
    mts = MT_STATES or MT_DEFAULT
    print('=== (glitch) POINT 6: SHORT RAIL_OK LOWS WITH THE FINAL DRIVE (ctrl: BC817-40, QG RG2 1M, R55 4M7, the latch; c2:\n'
          '    K1-K5 as g6k_mon at 280R, the monitor, A strings on QEN / Q2 with R_g / C_g / Q_r, phones string on RLY_DRV;\n'
          f'    +/-VBUS 17 V, one rail to 12 V magnitude for w ms (2 us edges) from the 0.1 s (MUTE_T {mts["a"]:.4f} V) or 60 s\n'
          f'    ({mts["b"]:.4f} V) timer state). Relay corners: relF = L 0.4 H, release mechanics 1.3 ms, drop-out max (the earliest\n'
          '    NC closing; om_pmfix); nom = L 1 H typ. PhotoMOS: r4 tracker on the simulated string currents, corners typ / max /\n'
          '    min / fon. Per width: A = first opening - last re-closing (ms after the dip start, "-" = never opened) over the\n'
          '    three strings and four corners, "xN" = N openings; NC = K1\'s NC closed; OV = A conducting while the NC conducts;\n'
          '    PH = phones gap; MON = monitor not OK; GO = MUTE_GO fell (re-arm).')
    jobs = [(w, rail, st, mts[st], T, rk, dict(FINAL)) for w in GL_W for rail in ('p', 'n') for st in ('a', 'b')
            for T in (0.0, 85.0) for rk in ('relF',)]
    jobs += [(w, rail, 'b', mts['b'], 25.0, 'nom', dict(FINAL)) for w in GL_W for rail in ('p', 'n')]
    # repair pass: +VBUS to 14.5 V (under the qualifier's V_D threshold, over RAIL_OK's): UM-D alone opens A
    jobs += [(w, 'p', 'b', mts['b'], T, rk, dict(FINAL, glevel=14.5)) for w in (0.005, 0.02, 0.1, 1.0, 10.0)
             for T, rk in ((25.0, 'nom'), (85.0, 'relF'))]
    res = [r for r in pool(_glitch_job, jobs) if ok(r)]
    by = {}
    for r in res:
        w, rail, st, mt, T, rk, p = r['job']
        by.setdefault((rail, st, T, rk, p.get('glevel', 12.0)), {})[w] = r
    worst = dict(ov=0, nc=[], go=[])
    for key in sorted(by):
        rail, st, T, rk, lev = key
        print(f'    {"+V" if rail == "p" else "-V"} dip to {lev:g} V, {"0.1 s" if st == "a" else "60 s "} state, {T:2.0f} C, {rk}:')
        for w in sorted(by[key]):
            r = by[key].get(w)
            if r is None:
                print(f'      {w:6.3f} ms: run failed'); continue
            gaps = [_gap(r[('A', k, c)]) for k in ('S_main', 'S_cr', 'S_mono') for c in PM_C if r[('A', k, c)]]
            ov = sum(1 for k in ('S_main', 'S_cr', 'S_mono') for c in PM_C if r[('ov', k, c)])
            ph = [_gap(r[('P', c)]) for c in PM_C if r[('P', c)]]
            fa = lambda g: '-' if not g else (f'{min(x[0] for x in g):.2f}-' + ('end' if any(x[1] is None for x in g) else
                                                                               f'{max(x[1] for x in g):.2f}') +
                                              (f' x{max(x[2] for x in g)}' if max(x[2] for x in g) > 1 else ''))
            nc = ','.join(f'{a * 1e3:.2f}-{"end" if b is None else f"{b * 1e3:.2f}"}' for a, b in r['nc']) or '-'
            worst['ov'] += ov
            if r['nc']:
                worst['nc'].append((w, key))
            if r['go']:
                worst['go'].append((w, key))
            rokms = sum(((b if b is not None else 0) - a) for a, b in r['rok']) * 1e3
            mon = ','.join(f'{a * 1e3:.2f}-{"end" if b is None else f"{b * 1e3:.2f}"}' for a, b in r['mon']) or '-'
            print(f'      {w:6.3f} ms (RAIL_OK low {rokms:5.3f}): A {fa(gaps):16s} {len(gaps):2d}/12 | NC {nc:11s} | OV {ov:2d} | '
                  f'PH {fa(ph):14s} | MON {mon:11s} | GO {"yes" if r["go"] else "-"}')
    print(f'    summary: {len(res)} runs ({len(jobs) - len(res)} failed); overlaps {worst["ov"]}; K1 NC closed at widths '
          f'{sorted(set(w for w, k in worst["nc"]))}; re-arms at widths {sorted(set(w for w, k in worst["go"]))}')
    print('    crowbars and dips on the real bus (om_ctrl cache), final drive, 60 s state: the LAST A opening over the strings per\n'
          '    corner and the phones opening (ms after the event), against the main L Sense first move 1.66 ms (bdm0) and PHO\'s\n'
          '    6.5 ms (ti); NC = the first NC closing; "back" = A\'s first re-closing after it opened; NC re-open = the last NC\n'
          '    opening again (dips). Relay relF (earliest NC) / opS04 (L 0.4 H, mechanics max, pick-up max: latest NC re-open);\n'
          '    QG / Q2 at Vth 1.3 V (typ) and 0.8 V (min: shortest bbm, latest QG cut-off)')
    cj = [(ev, T, rk, dict(FINAL), q2c) for ev in ('crow_n', 'crow_p') for T in (0.0, 85.0) for rk in ('relF',) for q2c in ('typ', 'min')]
    cj += [(ev, T, rk, dict(FINAL), 'min') for ev in ('open_p_2', 'open_p_10', 'open_n_10', 'sag_13.8_100') for T in (0.0, 85.0)
           for rk in ('relF', 'opS04')]
    # repair pass: the bbm RC at its fast end (R_g -1 %, C_g -10 %; Q2 Vth 0.8 V = 'min') with D7 nominal, and with D7 6.6 V
    FRC = dict(FINAL, rgk=0.99, cgk=0.9)
    cj += [(ev, T, rk, FRC, 'min') for ev in ('open_p_2', 'open_p_10', 'open_n_10', 'sag_13.8_100') for T in (0.0, 85.0)
           for rk in ('relF', 'opS04')]
    cj += [(ev, T, rk, dict(FRC, vz=6.6), 'min') for ev in ('open_p_10', 'open_n_10') for T in (0.0, 85.0) for rk in ('relF', 'opS04')]
    for r in pool(_crow_job, cj):
        if not ok(r):
            print('      run failed', r[1][:200]); continue
        ev, T, rk, p, q2c = r['job']
        aw = max(r['A'].values()); pw = max(r['P'].values())
        nov = sum(len(v) for v in r['ov'].values())
        bk = [v for v in r['back'].values() if v is not None]
        fm = lambda x, n=3: '   -  ' if (x is None or x >= 1e8) else f'{x * 1e3:6.{n}f}'
        crow = ev.startswith('crow')
        rc = ('fastRC' + (' D7 6.6' if p['vz'] == 6.6 else '')) if p.get('cgk') == 0.9 else 'nomRC'
        print(f"      {ev:12s} {T:3.0f} C {rk:5s} Q2 {q2c:3s} {rc:13s}: RAIL_OK low {fm(r['rok'])} | A open last {fm(aw)} ms"
              + (f" (vs 1.66: {1.66 - aw * 1e3:+.2f})" if crow else '') + f" | phones {fm(pw)}" + (f" ({6.5 - pw * 1e3:+.2f})" if crow else '')
              + f" | NC closes {fm(r['nc'])}" + (f" (after A {(r['nc'] - aw) * 1e3:+.2f})" if (r['nc'] and aw < 1e8) else '')
              + f" | NC re-open {fm(r['nc_reopen'], 2)} | A back {fm(min(bk) if bk else None, 2)}"
              + (f" (after NC {(min(bk) - r['nc_reopen']) * 1e3:+.2f})" if (bk and r['nc_reopen']) else '') + f" | overlaps {nov}")
    print(f'    (glitch) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()
    return worst


# ============================================================================================== (latch / clamp) phones D
FV = ('v(vbusp) v(vbusn) v(rail_ok) v(mute_go) v(rly_drv) v(ph_led) v(flt_n) v(drv_h) i(v.xul.vf) v(xul.x) v(xur.x) '
      'v(phol) v(phjl) v(phor) v(phjr) v(vpp) v(vpn) v(sdl) v(sdr) v(spv) v(snv) v(vlp) v(refp) v(refn) v(vh) v(vl) '
      'v(mute_t)')
FC = ('t', 'vbp', 'vbn', 'ok', 'go', 'drv', 'phled', 'flt', 'drvh', 'iled', 'xl', 'xr', 'phol', 'phjl', 'phor', 'phjr',
      'vpp', 'vpn', 'sdl', 'sdr', 'spv', 'snv', 'vlp', 'refp', 'refn', 'vh', 'vl', 'mt')
PH_IFN = 7.6e-3


def faults_text(p, T=25.0, corner='typ', clamp=None, fail_end=None, extra='', **kw):
    """om_phones3.faults_deck (the phones amps, string, shunt, detector, window on the real bus) with this design: the
    final control, the c2 load on RLY_DRV (resistive coils, A strings, monitor, Q2 / bbm, R_pu), the latch, the clamp
    ('rail' = BAT54S GNDD -> +VP and -VP -> GNDD; 'rail199' = the same with a BAV199; 'sp' = BAT54 GNDD -> S_P)"""
    orig_c, orig_pm = oc.control, oc.photomos
    oc.control = lambda *a, **k: (ctrl_text(p, T, 'typ', base=orig_c), [])
    oc.photomos = lambda name, part, c='typ', T_=25.0, IF=None, tsw=20e-6: orig_pm(name, part, corner, T, IF or PH_IFN, tsw, dc=1)
    try:
        P3.pm_override(oc)
        txt = P3.faults_deck(oc, **kw)
    finally:
        oc.control, oc.photomos = orig_c, orig_pm
    if fail_end is not None:
        s = '*0.5*(1+tanh((time-{tfail})/2e-6))'
        assert txt.count(s) == 1, txt.count(s)
        txt = txt.replace(s, s + f'*0.5*(1-tanh((time-{fail_end})/2e-6))')
    # the c2 load on +VBUS / RLY_DRV without the line-output monitor: the monitor only gates the A strings and does not
    # touch RLY_DRV or the phones string, and its comparator chain stops this deck's operating point from converging
    txt += c2_text(dict(p, mon=False), T, 'typ', 'typ', 'R', 1.0, with_phones=False) + latch_lines(p)
    if clamp == 'rail':
        txt += '* +/-VP rail clamp (BAT54S: D2 GNDD -> +VP, D1 -VP -> GNDD)\nDCLP 0 vpp DBAT\nDCLN vpn 0 DBAT\n'
    elif clamp == 'rail199':
        txt += '* +/-VP rail clamp (BAV199)\nDCLP 0 vpp DBAV199\nDCLN vpn 0 DBAV199\n'
    elif clamp == 'sp':
        txt += '* S_P clamp (BAT54 GNDD -> S_P)\nDCSP 0 spv DBAT\n'
    ev = kw.get('event')
    ns = ''
    if ev and ev.startswith(('late', 'ramp')):
        ns = ''
    if p.get('latch'):
        ns = (ns.rstrip('\n') + ' v(ql_b)=-0.3\n') if ns else '.nodeset v(ql_b)=-0.3\n'
    txt += ns
    return txt + extra + f'.options reltol=1e-4 abstol=1e-10 vntol=1e-6 method=gear itl4=200 cshunt=1e-12 temp={T:g}\n'


def run_faults(txt, tag, tstop, tmax=20e-6):
    d = P3.run_tran(txt, tag, tstop, tmax, tmax, FV, FC, timeout=3600)
    dt = np.diff(d['t'])
    if np.any(dt < 0):
        P3.REJECTED.append((tag, 'time vector decreasing'))
        raise P3.SimError('time vector decreasing')
    keep = np.append(dt != 0, True)
    return {k: v[keep] for k, v in d.items()}


def _first(t, cond, after=0.0):
    k = np.where(cond & (t >= after))[0]
    return float(t[k[0]]) if len(k) else None


def latch_summary(d, t_ev):
    t = d['t']
    post = t >= t_ev
    xo = np.maximum(d['xl'], d['xr'])
    det_in = (np.maximum(d['sdl'], d['sdr']) < d['vh']) & (np.minimum(d['sdl'], d['sdr']) > d['vl'])
    t_open = _first(t, xo < 0.02, t_ev)
    t_trip = _first(t, d['drvh'] > 2.0, t_ev)
    return dict(t_trip=t_trip, t_open=t_open,
                t_det_back=_first(t, det_in & (d['drvh'] > 2.0), (t_trip or 1e9) + 5e-3),
                drvh_end=float(d['drvh'][-1]), flt_end=float(d['flt'][-1]), iled_end=float(d['iled'][-1]),
                iled_max_after=float(np.max(d['iled'][post])), go_end=float(d['go'][-1]),
                reclosed=bool(t_open is not None and np.any((xo > 0.5) & (t > t_open))),
                lit_after=bool(t_open is not None and np.any((d['iled'] > 1e-3) & (t > t_open + 1e-3))))


def _latch_job(job):
    """job = (name, kw for faults_deck, t_ev, tstop, corner, T, clamp, fail_end, extra, tmax)"""
    name, kw, t_ev, tstop, corner, T, clamp, fail_end, extra, tmax = job
    calibrate()
    txt = faults_text(dict(FINAL), T, corner, clamp, fail_end, extra, **kw)
    d = run_faults(txt, f'des_l_{re.sub(r"[^A-Za-z0-9_.]", "", name)[:24]}_{corner}_{T:g}', tstop, tmax)
    r = latch_summary(d, t_ev)
    r['job'] = job
    return r


def _latch_job2(job):
    """the long latch runs: a timeline of MUTE_GO, DRV_H (latch), the LED current, the switches"""
    name, kw, t_ev, tstop, corner, T, clamp, fail_end, extra, tmax = job
    calibrate()
    busdip = extra == 'BUSDIPS'
    txt = faults_text(dict(FINAL), T, corner, clamp, fail_end, '' if busdip else extra, **kw)
    if busdip:
        old = 'VBUSP vbusp 0 17'
        assert txt.count(old) == 1
        txt = txt.replace(old, 'VBUSP vbusp 0 PWL(0 17 1.6 17 1.600002 12 1.602 12 1.602002 17 2.0 17 2.000002 12 2.01 12 2.010002 17)')
    d = run_faults(txt, f'des_l2_{re.sub(r"[^A-Za-z0-9_.]", "", name)[:24]}_{corner}_{T:g}', tstop, tmax)
    t = d['t']
    xo = np.maximum(d['xl'], d['xr'])
    ev = []
    for nm_, cond in (('MUTE_GO high', d['go'] > 0), ('latch/shunt on (DRV_H > 2 V)', d['drvh'] > 2.0),
                      ('phones closed', xo > 0.5), ('LED lit (> 1 mA)', d['iled'] > 1e-3), ('RAIL_OK high', d['ok'] > 0)):
        ivs = oc.intervals(t, cond)
        ev.append(f"{nm_}: " + (','.join(f'{a:.3f}-{"end" if b is None else f"{b:.3f}"}' for a, b in ivs) or 'never'))
    det_in = (np.maximum(d['sdl'], d['sdr']) < d['vh']) & (np.minimum(d['sdl'], d['sdr']) > d['vl'])
    tb = _first(t, det_in & (d['drvh'] > 2.0), t_ev + 0.4)
    return dict(job=job, line=' | '.join(ev) + (f' | DET back inside the window at {tb:.3f} s' if tb else ''))


def t_latch():
    t0 = time.time()
    n0 = len(REJ)
    print('=== (latch) POINT 3: THE DC-DETECTOR LATCH RELEASED BY MUTE_GO (phones: om_phones3 (d) deck - beh composites, the\n'
          '    detector (LM2901B) and the +/-VP window (LM393B) on +VL / GNDD, both on FLT_N - with this design: the final\n'
          '    control (BC817-40, QG RG2 1M, R55 4M7), the c2 load and monitor on RLY_DRV / +VBUS, TLP3555A elements (r4, dc pin),\n'
          f'    and the latch: QL MMBT3904 collector FLT_N, base from DRV_H through RL1 {LATCH["rl1"] / 1e3:.0f}K, RL2 {LATCH["rl2"] / 1e3:.0f}K B-E; BAV199: '
          f'D1 GNDD -> QL_B (clamp), D2 QL_B -> RL3 {LATCH["rl3"] / 1e3:.0f}K -> MUTE_GO.\n'
          '    A trip (detector or window) pulls FLT_N low -> Q_d -> DRV_H high -> Q_sh shunts PH_LED and QL holds FLT_N low; while\n'
          '    MUTE_GO is low D2 pulls QL_B to the D1 clamp: reset dominant. Times in ms after the event; "trip" = DRV_H above\n'
          '    2 V; "open" = both TLP3555A open; "DET back" = both detector nodes back inside the window (from 5 ms after the trip)\n'
          '    while DRV_H is still high (= held by the latch); "lit after" = the phones LEDs above 1 mA at any time from 1 ms after\n'
          '    the switches opened (a re-light).')
    cases = [
        ('U27 -> +VP, stays', dict(fail='u27p_l', tfail=0.02), 0.02, 0.6, None),
        ('U26A -> -VP, stays', dict(fail='u26n_l', tfail=0.02), 0.02, 0.6, None),
        ('U27 -> +VP 0.02-0.35 s, then gone', dict(fail='u27p_l', tfail=0.02), 0.02, 2.0, 0.35),
        ('U26A -> -VP 0.02-0.35 s, then gone', dict(fail='u26n_l', tfail=0.02), 0.02, 2.0, 0.35),
        ('R3 open (window)', dict(fail='r3', tfail=0.02), 0.02, 1.2, None),
    ]
    jobs = [(nm, kw, tev, ts, corner, T, 'rail', fe, '', 20e-6) for nm, kw, tev, ts, fe in cases for corner, T in
            (('typ', 25.0), ('max', 0.0), ('max', 85.0))]
    for ev in ('crow_n', 'crow_p', 'off_pfirst', 'off_nfirst', 'off_tog', 'lrs_a', 'lrs_b', 'open_p_2', 'open_n_2', 'open_p_10',
               'open_n_10', 'sag_13.8_100', 'sag_14.0_50'):
        z = oc.bus_event(ev)
        jobs.append((ev, dict(event=ev), oc.PRE, float(z['t'][-1] - z['t'][0]), 'typ', 25.0, 'rail', None, '', 20e-6))
    res = pool(_latch_job, jobs)
    print(f'    {"case":36s} {"corner":9s} | {"trip":>7s} {"open":>7s} {"DET back":>8s} | end: {"DRV_H":>6s} {"FLT_N":>6s} '
          f'{"I_LED mA":>8s} {"MUTE_GO":>7s} | lit after | reclosed')
    for r in res:
        if not ok(r):
            print('    run failed', r[1][:300]); continue
        nm, kw, tev, ts, corner, T, clamp, fe, extra, tmax = r['job']
        f = lambda x: '     - ' if x is None else f'{(x - tev) * 1e3:7.1f}'
        print(f"    {nm:36s} {corner:4s}{T:3.0f} C | {f(r['t_trip'])} {f(r['t_open'])} {f(r['t_det_back']):>8s} | "
              f"{r['drvh_end']:6.2f} {r['flt_end']:6.2f} {r['iled_end'] * 1e3:8.3f} {r['go_end']:7.2f} | "
              f"{'LIT' if r['lit_after'] else '-':9s} | {'RECLOSED' if r['reclosed'] else '-'}")
    print('\n    (latch b) hold and release (typ, 25 C): U27 -> +VP from 0.02 to 0.35 s (trips, then the DC goes away); at 1.6 s a\n'
          '    +VBUS dip to 12 V for 2 ms (60 s state: no re-arm, the latch must hold); at 2.0 s a dip to 12 V for 10 ms (re-arm:\n'
          '    MUTE_GO falls, the latch must reset; the fault is gone, so the phones come back when MUTE_GO rises, ~7.4 s later).\n'
          '    (latch c) a stuck output during the power-up mute (MUTE_GO low: the latch held reset), MUTE_GO rising with the\n'
          '    fault still there: the shunt must stay on (no LED pulse) and the latch sets. (latch d) power-up from cold, no fault.')
    lj = [('hold+release', dict(fail='u27p_l', tfail=0.02), 0.02, 10.0, 'typ', 25.0, 'rail', 0.35, 'BUSDIPS', 100e-6),
          ('stuck while muted', dict(fail='u27p_l', tfail=0.02), 0.02, 1.0, 'typ', 25.0, 'rail', None, '.ic v(mute_t)=5.95\n', 20e-6),
          ('stuck while muted', dict(fail='u26n_l', tfail=0.02), 0.02, 1.0, 'max', 0.0, 'rail', None, '.ic v(mute_t)=5.95\n', 20e-6)]
    for ev in ('ramp2s', 'late_p_300', 'late_n_300'):
        lj.append((ev, dict(event=ev), 0.0, 10.0 if ev != 'ramp2s' else 11.5, 'typ', 25.0, 'rail', None, '', 200e-6))
    for r in pool(_latch_job2, lj):
        if not ok(r):
            print('    run failed', r[1][:300]); continue
        print(f"    {r['job'][0]:20s} {r['job'][4]:4s}{r['job'][5]:3.0f} C | " + r['line'])
    print(f'    (latch) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()


def _clamp_job(job):
    name, kw, t_ev, tstop, clamp, T = job
    calibrate()
    txt = faults_text(dict(FINAL), T, 'typ', clamp, None, '', **kw)
    d = run_faults(txt, f'des_c_{re.sub(r"[^A-Za-z0-9_.]", "", name)}_{clamp}_{T:g}', tstop, 20e-6)
    t = d['t']
    pw = d['vlp'] > 2.0
    post = t >= t_ev
    r = dict(job=job)
    for k in ('spv', 'snv'):
        for lab, m in (('all', post), ('pw', post & pw)):
            if np.any(m):
                i = np.argmin(d[k][m])
                r[f'{k}_min_{lab}'] = (float(d[k][m][i]), float(t[m][i]), float(d['vlp'][m][i]))
    below = post & pw & ((d['spv'] < -0.3) | (d['snv'] < -0.3))
    r['below_ms'] = float(np.sum(np.diff(t, prepend=t[0])[below]) * 1e3)
    r['t_trip'] = _first(t, d['drvh'] > 2.0, t_ev)
    r['t_open'] = _first(t, np.maximum(d['xl'], d['xr']) < 0.02, t_ev)
    r['vpp_min'] = float(np.min(d['vpp'][post])); r['vpn_max'] = float(np.max(d['vpn'][post]))
    r['reclosed'] = bool(r['t_open'] is not None and np.any((np.maximum(d['xl'], d['xr']) > 0.5) & (t > r['t_open'])))
    return r


def t_clamp():
    t0 = time.time()
    n0 = len(REJ)
    print('=== (clamp) POINT 4: S_P / S_N AGAINST THE LM393B INPUT RANGE (the +/-VP window: +VP - 68K - S_P - 29.4K - GNDD with\n'
          '    1 uF; VREF6 - 27K - S_N - 100K - -VP with 1 uF; LM393B on +VL / GNDD, single supply: its inputs must stay above\n'
          '    -0.3 V; om_phones3 (d) deck with the final control, the c2 load, the latch, typ, 25 C). Clamps: rail = BAT54S,\n'
          '    D2 GNDD -> +VP and D1 -VP -> GNDD (at R3 / R4\'s amplifier side, i.e. on C3 / C4); rail199 = the same with a BAV199;\n'
          '    sp = BAT54 GNDD -> S_P. Columns: S_P / S_N minimum (V) with the time (s after the event) and +VL then; "pw" = only\n'
          '    while +VL > 2 V (comparator powered); ms below -0.3 V while powered; trip (DRV_H > 2 V) and open (ms); +VP min /\n'
          '    -VP max after the event (C3 / C4 reverse voltage).')
    jobs = []
    for nm, kw in (('R3 open', dict(fail='r3', tfail=0.02)), ('R4 open', dict(fail='r4', tfail=0.02))):
        for clamp in (None, 'rail', 'rail199'):
            jobs.append((nm, kw, 0.02, 1.6, clamp, 25.0))
    jobs.append(('R3 open', dict(fail='r3', tfail=0.02), 0.02, 1.6, 'rail', 85.0))
    for ev in ('crow_p', 'crow_n', 'off_pfirst', 'off_nfirst', 'lrs_a', 'lrs_b', 'late_p_300', 'late_n_300'):
        z = oc.bus_event(ev)
        span = float(z['t'][-1] - z['t'][0])
        tev = oc.PRE if not ev.startswith(('late', 'ramp')) else 0.0
        for clamp in (None, 'rail'):
            jobs.append((ev, dict(event=ev), tev, span, clamp, 25.0))
    res = pool(_clamp_job, jobs)
    print(f'    {"case":12s} {"clamp":7s} {"T":>3s} | {"S_P min (t, +VL)":>24s} {"pw":>24s} | {"S_N min pw":>24s} | '
          f'{"<-0.3 ms":>8s} | {"trip":>7s} {"open":>7s} | +VP min -VP max')
    for r in res:
        if not ok(r):
            print('    run failed', r[1][:300]); continue
        nm, kw, tev, ts, clamp, T = r['job']
        g = lambda k: '-' if k not in r else f'{r[k][0]:+7.3f} ({r[k][1] - tev:6.3f}, {r[k][2]:5.2f})'
        f = lambda x: '     - ' if x is None else f'{(x - tev) * 1e3:7.1f}'
        print(f"    {nm:12s} {str(clamp):7s} {T:3.0f} | {g('spv_min_all'):>24s} {g('spv_min_pw'):>24s} | {g('snv_min_pw'):>24s} | "
              f"{r['below_ms']:8.2f} | {f(r['t_trip'])} {f(r['t_open'])} | {r['vpp_min']:+6.2f} {r['vpn_max']:+6.2f}"
              f"{' RECLOSED' if r['reclosed'] else ''}")
    print(f'    (clamp) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()


# ============================================================================================== (extra) point 8
def t_extra():
    t0 = time.time()
    n0 = len(REJ)
    print('=== (extra) POINT 8: STRING CURRENTS AT THE DRIVE\'S OWN WORST CORNER WITH THE MONITOR, THE bbm RC TOLERANCE\n'
          '    (a) A strings (ctrl + final drive, steady play): Q1 bc817m, QG max, Q2 max (Vth 1.5 V, 6 ohm), QEN at hFE x 0.4,\n'
          '    LED VF +0.25 V; the lowest bus at which the monitor can let A on at 85 C (every coil at -10 % and at ambient: the\n'
          '    most current, so the lowest such bus) and the lowest bus the drive allows; against the AQW212S slow-corner\n'
          '    operate current at T (r4 "max", est.) - with the monitor a slow unit that does not close leaves a muted line with\n'
          '    the relays pulled in (no short).')
    p = dict(FINAL, q1='bc817m')
    ith = mon_ith(FINAL) + 0.075 / FINAL['rser'] + 0.0002   # all five coils equal: the shared selector's higher threshold
    vq = busq_vth() * (1 - BUSQ_TOL) + 0.30                 # repair pass: the qualifier's band low end on V_D + the largest drop
    rows = []
    for T in (0.0, 25.0, 70.0, 85.0):
        rc9 = coil_rc(T, 0.9)
        vmin = max(ith * (FINAL['rser'] + rc9) + 0.27, vq)  # the lowest bus where A can be on: five -10 % coils reach I_th
                                                            # and V_D reaches the qualifier
        for bus in sorted(set([round(vmin + 0.03, 2), round(vmin + 0.3, 2), V_NOM])):
            rows.append((dict(p, monv=dict(qen='min', kq=1 - BUSQ_TOL), **(LOWTHR if bus < 13.55 else {})), bus, T, 'vmax', 'max',
                         0.9, 'max', dict(q2c='max')))
    res = [r for r in pool(_st_job, rows) if ok(r)]
    print('    (repair pass: the qualifier at its band\'s LOW end, so A is let on from the lowest V_D it allows; "bus OK" = UM-D)')
    print(f'    {"bus":>6s} {"T":>3s} | {"S_main":>7s} {"S_cr":>7s} {"S_mono":>7s} mA | {"op max":>6s} | {"margin":>7s} | VS-drop {"mon OK":>6s} {"bus OK":>6s} {"V_D":>6s}')
    for r in res:
        p_, bus, T, *_ = r['job']
        on = oc.pm_thresholds('AQW212S', T, 'max')[0]
        s = r['s']
        m = min(s.values()) / on - 1
        e = r['e']
        print(f"    {bus:6.2f} {T:3.0f} | {s['S_main'] * 1e3:7.2f} {s['S_cr'] * 1e3:7.2f} {s['S_mono'] * 1e3:7.2f} | {on * 1e3:6.2f} | "
              f"{m * 100:+6.1f}% | {e['vbusp'] - e['vs']:6.3f} {'yes' if e['mon_en'] < 1 else 'no':>6s} "
              f"{'yes' if e['mon_v'] > e['mon_qv'] else 'no':>6s} {r['vd']:6.3f}")
    print('    (b) bbm delay over its tolerances (hand, from the RC: R_g 2M2 1 %, C_g 47n +/-10 % (X7R est.), VREF6 5.8-6.6 V,\n'
          '    Q2 Vth 0.8-1.5 V at 1 mA, -2.5 mV/C (model)); the simulated fast-corner rows are (mon) c_fastbbm and (glitch) Q2 min')
    for nm, rg, cg, vr, vth in (('fast', 0.99, 0.9, 6.6, 0.8 - 0.0025 * 60), ('typ', 1, 1, 6.2, 1.3), ('slow', 1.01, 1.1, 5.8, 1.5 + 0.0025 * 25)):
        tau = H.R_G * rg * H.C_G * cg
        print(f'      {nm:4s}: R_g {H.R_G * rg / 1e6:.3f}M C_g {H.C_G * cg * 1e9:.1f}n VREF6 {vr} V Vth {vth:.3f} V -> {tau * math.log(vr / (vr - vth)) * 1e3:6.2f} ms')
    print('      simulated at the fast RC end (R_g -1 %, C_g -10 %, Q2 Vth 0.8 V; D7 nominal and 6.6 V): (glitch) rows "fastRC"')
    # (c) the operate time near the threshold (hand, est.): the check found the transient rows show the timing only
    print('    (c) G6K operate time near its threshold (hand, ESTIMATE; no Omron figure of operate time against coil voltage on disk):\n'
          '        current rise to pick-up tau ln(1 / (1 - 1/x)) with tau = L / (R_s + Rc) (x = final current / pick-up), plus the\n'
          '        armature\'s travel, scaled from rated drive as 1 / sqrt(net force) with force ~ I^2 (constant-force bound): travel(x)\n'
          '        = travel(rated) x sqrt((1.25^2 - 1) / (x^2 - 1)); travel(rated) = 3 ms (p.2 operate max) - the rise at rated, L / Rc\n'
          '        ln(1 / (1 - 0.8)). Rated = 1.25 x the guaranteed 80 %.')
    for L in (0.4, 1.0, 3.0):
        trise_r = L / 1315.0 * math.log(1 / (1 - 0.8))
        trav_r = max(0.3e-3, 3e-3 - trise_r)
        cells = []
        for x in (1.05, 1.10, 1.25):
            tau = L / (FINAL['rser'] + 1315.0 * 1.2)
            t_op = tau * math.log(1 / (1 - 1 / x)) + trav_r * math.sqrt((1.25 ** 2 - 1) / (x ** 2 - 1))
            cells.append(f'x {x:.2f}: {t_op * 1e3:5.2f} ms')
        print(f'        L {L:.1f} H (rise at rated {trise_r * 1e3:.2f} ms{" > the 3 ms max: L too large" if trise_r > 3e-3 else ""}): ' + ', '.join(cells))
    print('        A closes at least one bbm (>= 9.5 ms hand, >= 14 ms simulated, mon c) after BOTH monitors are OK; the current\n'
          '        monitor is OK only at >= 1.05 x the guarantee (AT), so the pick-up crossing comes earlier and the armature has the\n'
          '        bbm plus that lead. Bench item: operate time at 84 % of 12 V across a hot coil.')
    # (d) the +VBUS cost of the final drive against the signed-off one (steady play, 16.72 V, 25 C, nominal coils, typ parts)
    print('    (d) +VBUS current, steady play 16.72 V, 25 C, nominal coils, typ parts (ctrl; the CMP model draws no supply current:\n'
          '        the LM2901B adds 0.8-1.0 mA, SLCS006Z family table)')
    jb = [(dict(SIGNED), V_NOM, 25.0, 'typ', 'typ', 1.0, 'typ'), (dict(FINAL), V_NOM, 25.0, 'typ', 'typ', 1.0, 'typ'),
          (dict(FINAL, monv=dict(busq=False)), V_NOM, 25.0, 'typ', 'typ', 1.0, 'typ')]
    rb = pool(_st_job, jb)
    if all(ok(x) for x in rb):
        a, b, c = (x['ibus'] for x in rb)
        print(f'      signed {a * 1e3:.2f} mA; final {b * 1e3:.2f} mA (+{(b - a) * 1e3:.2f} simulated, +{(b - a) * 1e3 + 0.8:.1f}-{(b - a) * 1e3 + 1.0:.1f} '
              f'with the LM2901B); of which the bus qualifier {(b - c) * 1e3:.2f} mA')
    print(f'    (extra) rejected runs {len(REJ) - n0}; wall {time.time() - t0:.0f} s')
    print()


SECTIONS = ['parts', 'coil', 'thr', 'busq', 'mon', 'cm', 'q1', 'rph', 'timer', 'glitch', 'latch', 'clamp', 'extra']

if __name__ == '__main__':
    sec = [s for s in sys.argv[1:]] or SECTIONS
    t0 = time.time()
    print('om_design.py (workflow item design), ngspice on PATH (the shim) - every run checked as om_ctrl.run(); at most', JOBS,
          'at once')
    calibrate()
    print()
    for name in SECTIONS:
        if name in sec:
            globals()['t_' + name]()
    print(f'rejected runs: {len(REJ)} {REJ[:10]}; jobs {COUNT["runs"]}; wall {time.time() - t0:.0f} s')
