"""Output mute without relays in the signal path (docs/proposals/output_mute_proposal.md), round 3, item "opt4dyn":
option 4's muted-line variants c1 / c2 / c3 dynamically on the common basis of om_ctrl.py (the validated
component-level control, G6K model, PhotoMOS elements and the replayed real bus), the short-dip failure and its fix.

Run:  cd sim/review/output_mute && python3 om_opt4dyn.py SECTION > <log>   (one section per process; om_opt4dyn.out is
      the section logs concatenated in this order: bbm timing fixii_timing fixii_short fixboth dips crowbar crowbar2 slow
      powerup unmute mute; "tip" exists but was not run). SECTION = bbm (a), timing / fixii_timing / fixii_short /
      fixboth (b, c: stage A, control-level timing), dips (b, c: stage B, with programme), crowbar / crowbar2 (e),
      slow / powerup / unmute (d), mute (f), tip. Raw files raw/om_opt4dyn_<tag>_<pid>_<n>.*, deleted after reading;
      results also pickled to raw/om_opt4dyn_<section>.pkl (small). At most OM_OPT4_JOBS ngspice processes (default 2).

WHAT IS SIMULATED (main L only; one deck = master bus + om_ctrl.control() + the LED / coil drive on RLY_DRV + main L):
  bus      ideal one-rail dips (om_ctrl.dip_pwl: 20 us edges, the other rail at 17 V) or a replayed event of the full
           PSU + cable + console model (om_ctrl.bus_pwl: crowbars, mains-off, one LRS stopping, late rails).
  control  om_ctrl.control(): LM393B window, timer C57 / R55 / D8 + R56, U11A, R58 / R59 / R240 / D10 + R60 / D11, Q1
           MMBT3904, +/-VL, +/-VA (R1 / R2 1R + C1 / C2 470u, 154 mA), +/-VP, +/-VM; G6K-2F-Y coils where the variant
           keeps them (om_ctrl.g6k, L 0.4 / 1 / 3 H, mechanics typ / max: ESTIMATES).
  drive    per variant, the LED strings from +VBUS to RLY_DRV at transistor level (below), with om_ctrl.photomos()
           elements for main L's four switches (AQW212S A per leg, TLP4176A / AQY412S / AQW612S-N.C. B per leg) at the
           real LED current; the other outputs' LEDs as diodes of the same model (they load Q1 and Q2 the same way).
  main L   ideal programme at VIN through 47R + 47K (om_shunt's "direct"; the programme starts with a 3-cycle raised-
           cosine envelope so the couplers carry no start-up charge), DRV135 (om_rails.drvtext: beh0 / bds0 / tip),
           22R + 10u / 10.2u Sense loop, the variant's switches between the Sense node (op / on) and the line (xp / xn),
           BAV199 to +/-VA, link, 100 pF + rl per leg (10K unless stated).

VARIANTS (switch maps for main L; all others have the same drive load):
  built    K1-K6 G6K as built: COM line, NO Sense node, NC GNDA.
  opt1     option 1: K1-K6 rewired as shunts (COM on the merged Sense node / line, NC GNDA, NO unused).
  c1       AQW212S per output in the series place, nothing on the line; om_ssr's c1 drive: three strings of 2 x 560R
           + four LEDs (main L + main R, mono + phones, C/R L + C/R R) straight to RLY_DRV.
  c2       AQW212S series + each G6K kept as the line shunt (COM line, NC GNDA, NO unused), five coils (K1-K5) on
           RLY_DRV; the A LEDs behind a break-before-make switch Q2 (BSS138): three strings of 2 x 560R + LEDs (main L +
           main R, C/R L + C/R R, mono) to a common node Y, Q2 from Y to RLY_DRV, R_x 1K5 from string 1's top LED node
           X_1 to RLY_DRV (the current path while Q2 is off), Q2's gate charged from X_1 through R_g, C_g gate-source;
           phones (option D) on their own string 2 x 680R + 2 LEDs straight to RLY_DRV.
  c3       om_ssr's c3 as drawn: five strings 2 x 680R - B_P - B_N (TLP4176A LEDs) - X_k; R_x 1K5 X_k -> RLY_DRV; X_k -
           A_P - A_N (AQW212S LEDs) - Y; Q2 BSS138 Y -> RLY_DRV; R_g 100K from X_1, C_g 1 uF gate-source; phones
           2 x 680R + 2 LEDs to RLY_DRV.
  c3w      c3 with an AQW612S per leg (N.O. = A, N.C. = B), for the record.
  fixes    'fixi' (bbm reset): C_g 1 uF -> 47 nF, R_g 100K -> 2.2M (c3) / 4.7M (c2), a BAT54 from Q2's gate to X_1
           (anode at the gate): C_g discharges into X_1 -> R_x whenever the string current stops, so every Q1 turn-on
           starts the full delay; 'fixisi' the same with a low-leakage silicon diode (1N4148 card); 'fixboth' = fixisi +
           fixii (the recommended pair); 'fixii' (timer re-arm): an MMBT3906 from MUTE_T (emitter) to GNDD (collector), base 10K
           (collector 47R to GNDD), base through a 1N4148 (the 3906's VEBO is 5 V; RAIL_OK sits 16.8 V above an empty
           MUTE_T) and 10K to RAIL_OK: C57 is emptied within ~0.1 ms of any RAIL_OK low, so every dip becomes a full
           2.8 s mute.

MODELS: DRV135 beh0 / bds0 (om_rails), tip (TI's DRV134.LIB patched by tipatch.py); BSS138: a VDMOS written here from
onsemi's BSS138 data (VGS(th) 0.8 / 1.3 / 1.5 V at 1 mA, RDS(on) ~1 ohm typ at 4.5 V: ESTIMATE of the shape; the three
thresholds are the corners); MMBT3906 / BAT54: LTspice's standard.bjt / standard.dio cards (read at run time, not
copied); PhotoMOS LEDs: VF 1.14 V at 5 mA, 1.27 V at 50 mA (ASCTB141E p.2 typ, as om_ssr). Every DRV135 figure below
+/-4.5 V of supply is model-dependent (unproven).
"""
import os, re, sys, math, time, json, subprocess, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tipatch                                              # noqa: E402
os.environ['TI_MODELS'] = tipatch.models_dir()              # before any deck import
import om_ctrl as oc                                        # noqa: E402
import om_rails                                             # noqa: E402
import om_drv                                               # noqa: E402

RAW = oc.RAW
PFX = 'om_opt4dyn'
JOBS = int(os.environ.get('OM_OPT4_JOBS', '2'))
LTLIB = os.environ.get('LTSPICE_LIB', os.path.expanduser('~/Library/Application Support/LTspice/lib/cmp'))
_ctr = itertools.count()

# ------------------------------------------------------------------------------------------------------- models
def _lt(fname, name, rename=None):
    """one .model card from LTspice's component library (read at run time; not copied into the repository)"""
    txt = open(os.path.join(LTLIB, fname), 'rb').read().decode('latin-1')
    lines = txt.splitlines()
    out = []
    for i, ln in enumerate(lines):
        if re.match(rf'^\.model\s+{re.escape(name)}\s', ln, re.I):
            out.append(ln)
            j = i + 1
            while j < len(lines) and lines[j].startswith('+'):
                out.append(lines[j]); j += 1
            break
    assert out, (fname, name)
    card = '\n'.join(out)
    card = re.sub(r'\s(mfg|type|icrating|vceo|vpk|iave)=[^\s)]+', '', card, flags=re.I)
    if rename:
        card = re.sub(rf'^\.model\s+{re.escape(name)}', f'.model {rename}', card, flags=re.I)
    return card


def bss138(vth):
    """BSS138 as a VDMOS (ESTIMATE): Vto set so that ID = 1 mA at VGS = VDS = vth (onsemi's VGS(th) test point);
    Kp 0.3 A/V^2 gives ~1.1 ohm at VGS 4.5 V (datasheet typ ~1 ohm); ksubthres 0.1 V; Ciss ~30 pF."""
    kp = 0.3
    vto = vth - math.sqrt(2 * 1e-3 / kp)
    return (f'.model QBSS VDMOS(vto={vto:.4f} kp={kp} lambda=0.01 rd=0.2 rs=0.2 rg=5 ksubthres=0.1 cgs=25p '
            f'cgdmax=12p cgdmin=3p a=1 cjo=15p is=1e-12 rb=0.1 bv=50)')


LED_TYP = '.model DLEDPM D(IS=1.2e-13 N=1.8 RS=0.5)'          # VF 1.14 V at 5 mA, 1.27 V at 50 mA (typ)


LED_HI = '.model DLEDPM D(IS=1.2e-18 N=1.45 RS=1.5)'        # om_ctrl's card: VF 1.35 V at 5 mA (high-VF corner)


def models(vth=1.3, ledhi=False):
    return '\n'.join([oc.MODELS, LED_HI if ledhi else LED_TYP, bss138(vth), _lt('standard.bjt', '2N3906', 'Q3906'),
                      _lt('standard.dio', 'BAT54', 'DBAT54'),
                      '.model DBAV D(IS=2e-13 N=1.3 RS=0.8 CJO=2p M=0.4 TT=3u)'])


# AQW612S (c3w) halves, from om_ssr.PARTS (ASCTB137E 201404-T p.2): N.O. on 0.65 / 3.0, off 0.08 / 1.0 ms; N.C. opens
# (lit) 0.9 / 3.0, closes (dark) 0.2 / 1.0 ms; Coff N.O. ~100 pF, N.C. ~420 pF (fig. 12, by eye): SECOND-HAND figures
oc.PM.setdefault('AQW612S_NO', dict(form='A', ron=(1.0, 2.5), coff=100e-12, ton=(0.65e-3, 3.0e-3), toff=(0.08e-3, 1.0e-3),
                                    iref=5e-3, ifon=0.9e-3, ifoff=0.8e-3, test=(10.0, 100.0), a_on=1.7,
                                    kt_on=(1.92, 0.85), kt_off=(0.8, 1.33), src='ASCTB137E p.2 via om_ssr (N.O.)'))
oc.PM.setdefault('AQW612S_NC', dict(form='B', ron=(1.0, 2.5), coff=420e-12, ton=(0.9e-3, 3.0e-3), toff=(0.2e-3, 1.0e-3),
                                    iref=5e-3, ifon=0.9e-3, ifoff=0.8e-3, test=(10.0, 100.0), a_on=1.7,
                                    kt_on=(1.9, 0.85), kt_off=(1.0, 1.5), src='ASCTB137E p.2 via om_ssr (N.C.)'))


# ------------------------------------------------------------------------------------------------- deck building
MT60 = oc.MT60                 # MUTE_T 60 s after un-mute (the DC state; om_ctrl section (3))
MT01 = 6.4173                  # MUTE_T 0.1 s after MUTE_GO's rise (om_ctrl.out (3) header)
VARIANTS = ('built', 'opt1', 'c1', 'c2', 'c3', 'c3w')
ML_PARTS = {'c1': ('AQW212S', None), 'c2': ('AQW212S', None), 'c3': ('AQW212S', 'TLP4176A'),
            'c3y': ('AQW212S', 'AQY412S'), 'c3w': ('AQW612S_NO', 'AQW612S_NC')}
FIX = {   # gate network of Q2 per variant and fix: (R_g, C_g, reset diode model or False)
    ('c3', None): (100e3, 1e-6, False), ('c3', 'fixi'): (2.2e6, 47e-9, 'DBAT54'), ('c3', 'fixii'): (100e3, 1e-6, False),
    ('c2', None): (100e3, 1e-6, False), ('c2', 'fixi'): (4.7e6, 47e-9, 'DBAT54'), ('c2', 'fixii'): (100e3, 1e-6, False),
    # fix (i) with a low-leakage silicon diode (1N4148 card, IS 2.5 nA) instead of the BAT54, and fixes (i) + (ii) together
    ('c3', 'fixisi'): (2.2e6, 47e-9, 'D1N4148'), ('c2', 'fixisi'): (4.7e6, 47e-9, 'D1N4148'),
    ('c3', 'fixboth'): (2.2e6, 47e-9, 'D1N4148'), ('c2', 'fixboth'): (4.7e6, 47e-9, 'D1N4148'),
}


def pm_ic(name):
    """photomos() internal state: lit for a long time (A closed / B open)"""
    x = f'x{name.lower()}'
    return f'v({x}.h)=1 v({x}.u)=1.5 v({x}.w)=0 v({x}.x)=1'


def led(name, a, k, main=None):
    """one PhotoMOS LED in a string: main = (part, o1, o2, corner, T) for main L's elements (full photomos() with a
    0 V probe VL<name> in series), else a plain diode of the same LED model"""
    if main is None:
        return '', f'D{name} {a} {k} DLEDPM\n', ''
    part, o1, o2, corner, T = main
    sub = oc.photomos(name, part, corner, T)
    return sub, f'VL{name} {a} {a}_{name.lower()} 0\nX{name} {a}_{name.lower()} {k} {o1} {o2} PM_{name}\n', pm_ic(name)


def k1_contacts(c, no):
    """main L's relay contacts as om_shunt.py draws them: conductance 1 nS + s^3 / 0.05 ohm, s = the G6K state
    (om_ctrl.g6k's <c>_snc / <c>_sno) through a 10 us RC; the G6K's own contact pins stay unwired (wiring them onto
    the line made ngspice stall at every make: a 0.05 ohm step onto 1 pF nodes)"""
    t = (f'BK1SC k1sc 0 V=V({c}_snc)\nRK1SC k1sc k1fc 1k\nCK1SC k1fc 0 10n\n'
         'BNCP xp gr I=V(xp,gr)*(1e-9+pow(max(min(V(k1fc),1),0),3)/0.05)\n'
         'BNCN xn gr I=V(xn,gr)*(1e-9+pow(max(min(V(k1fc),1),0),3)/0.05)\n')
    if no:
        t += (f'BK1SO k1so 0 V=V({c}_sno)\nRK1SO k1so k1fo 1k\nCK1SO k1fo 0 10n\n'
              'BNOP op xp I=V(op,xp)*(1e-9+pow(max(min(V(k1fo),1),0),3)/0.05)\n'
              'BNON on xn I=V(on,xn)*(1e-9+pow(max(min(V(k1fo),1),0),3)/0.05)\n')
    return t


def drive(var, fix=None, corner='typ', T=25.0, coils=None, part_b=None, corner_b=None):
    """the variant's load on RLY_DRV and main L's switches: returns (subckts, netlist, coil list for control(), ic)"""
    subs, net, ic = [], [], []

    def add(s):
        sb, n, i = s
        if sb: subs.append(sb)
        net.append(n)
        if i: ic.append(i)
    coil = coils if coils is not None else []
    if var in ('built', 'opt1'):
        coil = coils if coils is not None else [dict(name=f'K{k + 1}') for k in range(6)]
        c = coil[0]['name'].lower()
        net.append(k1_contacts(c, no=(var == 'built')))
        if var == 'opt1':
            net.append('RWP op xp 1m\nRWN on xn 1m\n')
        return subs, ''.join(net), coil, ' '.join(ic)
    pa, pb = ML_PARTS['c3' if var == 'c3' and part_b is None else (var if part_b is None else part_b)]
    A = lambda leg: (pa, 'op' if leg == 'P' else 'on', 'xp' if leg == 'P' else 'xn', corner, T)
    B = lambda leg: (pb, 'xp' if leg == 'P' else 'xn', 'gr', corner_b or corner, T)
    if var == 'c1':
        # om_ssr c1: three strings 2 x 560R + 4 LEDs straight to RLY_DRV (main L + main R, mono + phones, C/R L + C/R R)
        for s in (1, 2, 3):
            net.append(f'RS{s}A vbusp s{s}a 560\nRS{s}B s{s}a s{s}b 560\n')
        add(led('AP', 's1b', 's1c', A('P'))); add(led('AN', 's1c', 's1d', A('N')))
        add(led('R1', 's1d', 's1e')); add(led('R2', 's1e', 'rly_drv'))
        for s in (2, 3):
            add(led(f'S{s}1', f's{s}b', f's{s}c')); add(led(f'S{s}2', f's{s}c', f's{s}d'))
            add(led(f'S{s}3', f's{s}d', f's{s}e')); add(led(f'S{s}4', f's{s}e', 'rly_drv'))
        return subs, ''.join(net), coil, ' '.join(ic)
    rg, cg, rst = FIX[('c3' if var.startswith('c3') else 'c2', fix)]
    if var == 'c2':
        coil = coils if coils is not None else [dict(name=f'K{k + 1}') for k in range(5)]
        c = coil[0]['name'].lower()
        net.append(k1_contacts(c, no=False))
        # strings: S1 main L + main R (X_1 = top of main L's LEDs), S2 C/R L + C/R R, S3 mono (2 x 680R, 2 LEDs)
        net.append('RS1A vbusp s1a 560\nRS1B s1a x1 560\nRS2A vbusp s2a 560\nRS2B s2a s2b 560\n'
                   'RS3A vbusp s3a 680\nRS3B s3a s3b 680\nRX1 x1 rly_drv 1.5k\n')
        add(led('AP', 'x1', 's1c', A('P'))); add(led('AN', 's1c', 's1d', A('N')))
        add(led('R1', 's1d', 's1e')); add(led('R2', 's1e', 'y'))
        add(led('S21', 's2b', 's2c')); add(led('S22', 's2c', 's2d')); add(led('S23', 's2d', 's2e'))
        add(led('S24', 's2e', 'y'))
        add(led('S31', 's3b', 's3c')); add(led('S32', 's3c', 'y'))
    else:
        # c3 / c3w (om_ssr): five strings 2 x 680R - B_P - B_N - X_k; R_x 1K5 X_k -> RLY_DRV; X_k - A_P - A_N - Y
        for k in range(1, 6):
            net.append(f'RS{k}A vbusp s{k}a 680\nRS{k}B s{k}a s{k}b 680\nRX{k} x{k} rly_drv 1.5k\n')
            if k == 1:
                add(led('BP', 's1b', 's1c', B('P'))); add(led('BN', 's1c', 'x1', B('N')))
                add(led('AP', 'x1', 'a1m', A('P'))); add(led('AN', 'a1m', 'y', A('N')))
            else:
                add(led(f'B{k}P', f's{k}b', f's{k}c')); add(led(f'B{k}N', f's{k}c', f'x{k}'))
                add(led(f'A{k}P', f'x{k}', f'a{k}m')); add(led(f'A{k}N', f'a{k}m', 'y'))
    # Q2 and its gate network
    net.append(f'M2 y g2 rly_drv QBSS\nRG x1 g2 {rg:.6g}\nCG g2 rly_drv {cg:.6g}\n')
    if rst:
        net.append(f'DG g2 x1 {rst}\n')
    # phones (option D): 2 x 680R + 2 LEDs straight to RLY_DRV
    net.append('RPH1 vbusp ph1 680\nRPH2 ph1 ph2 680\nDPH1 ph2 ph3 DLEDPM\nDPH2 ph3 rly_drv DLEDPM\n')
    return subs, ''.join(net), coil, ' '.join(ic)


FIXII = """* fix (ii): C57 emptied on any RAIL_OK low: Q3 MMBT3906, emitter MUTE_T, collector 47R to GNDD, base through a
* 1N4148 (blocks the 16.8 V reverse base-emitter voltage while RAIL_OK is high: VEBO 5 V) and 10K to RAIL_OK
Q3 q3c q3b mute_t Q3906
RQ3C q3c 0 47
D3 q3b q3d D1N4148
RQ3 q3d rail_ok 10k
"""


def prog_text(tones, tr):
    """ideal programme at VIN (fs), [(V pk at VIN, f, phase deg)], raised-cosine envelope over tr seconds"""
    if not tones:
        return 'VPG fs 0 0\n'
    terms = '+'.join(f'{a:.6g}*sin(6.283185307*{f:.6g}*time+{math.radians(ph):.6f})' for a, f, ph in tones)
    return f'BPG fs 0 V=(0.5*(1-cos(3.14159265*min(time,{tr:.6g})/{tr:.6g})))*({terms})\n'


def dut(model, rl=10e3):
    """main L from VIN (fs) to the jack: DRV135 (om_rails.drvtext), probes on the output and Sense pins, 22R + 10u /
    10.2u, the switch map is in drive(), BAV199 at the link's board end, link, 100 pF + rl per leg"""
    return (f"{om_rails.drvtext(model)}\n{om_drv.OA}\n.param hopa=0.6\n"
            "RBO fs post 47\nRPOST post 0 47k\nXD post dvop dvon dsp dsn vap van DRVX\n"
            "VPOP dvop vop 0\nVPON dvon von 0\nVPSP op dsp 0\nVPSN on dsn 0\n"
            "RXP vop vopr 22\nCVP vopr op 10u\nRXN von vonr 22\nCVN vonr on 10.2u\nRGR gr 0 0.01\n"
            "DBP1 xp vap DBAV\nDBP2 van xp DBAV\nDBN1 xn vap DBAV\nDBN2 van xn DBAV\n"
            f"RLKP xp jp 1m\nRLKN xn jn 1m\nCCP jp 0 100p\nRRP jp 0 {rl:.6g}\nCCN jn 0 100p\nRRN jn 0 {rl:.6g}\n"
            "BGA vap 0 I=max(0,V(vap)-5.1)/4.7k\n"
            "* keep the line nodes defined when every element is open\nRKP xp 0 1e9\nRKN xn 0 1e9\n")


class SimError(RuntimeError):
    pass


REJECTED = []


RETRY = ('gmin=1e-10', 'gmin=1e-9 method=trap', 'gmin=1e-9 reltol=3e-4')
RETRIED = []


def run(text, tag, tstop, vecs, tstep=10e-6, tmax=10e-6, ic='', options='', timeout=900):
    """run1() with the solver options of RETRY in turn (default gmin 1e-10: the dip-end edge stalls ngspice's default
    gmin 1e-12 at the Sense pins); every attempt that fails is counted in REJECTED, a pass after a retry in RETRIED"""
    err = None
    for k, opt in enumerate(RETRY):
        try:
            d = run1(text, tag, tstop, vecs, tstep, tmax, ic, (opt + ' ' + options).strip(), timeout)
            if k:
                RETRIED.append((tag, opt))
            return d
        except SimError as e:
            err = e
    raise err


def run1(text, tag, tstop, vecs, tstep=10e-6, tmax=10e-6, ic='', options='', timeout=900):
    """one transient with the round-3 validity checks: (1) no abort / 'Timestep too small' / 'singular matrix' /
    'doAnalyses' / 'run simulation(s) aborted' message, (2) a time vector strictly increasing from 0 to tstop (no
    'linearize', so no zero padding), (3) no 'interp'. Raises SimError and counts the rejection."""
    assert 'interp' not in text.lower() and 'linearize' not in text.lower()
    base = os.path.join(RAW, f'{PFX}_{tag}_{os.getpid()}_{next(_ctr)}')
    out, cir = base + '.txt', base + '.cir'
    deck = f"""* om_opt4dyn.py {tag}
{text}
{('.ic ' + ic) if ic.strip() else ''}
.options reltol=1e-4 abstol=1e-10 vntol=1e-6 method=gear itl4=200 {options}
.control
set noaskquit
set wr_singlescale
set numdgt=10
tran {tstep:.6g} {tstop:.9g} 0 {tmax:.6g}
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
        REJECTED.append((tag, 'timeout'))
        if os.path.exists(out): os.unlink(out)
        raise SimError(f'{tag}: timeout')
    low = log.lower()
    bad = [b for b in oc.BAD if b in low]
    if bad or not os.path.exists(out):
        REJECTED.append((tag, ','.join(bad) or 'no output'))
        if os.path.exists(out): os.unlink(out)
        open(base + '.log', 'w').write(log[-4000:])
        raise SimError(f'{tag}: {bad or "no output"} ' + log[-600:])
    d = np.loadtxt(out, ndmin=2)
    os.unlink(out); os.unlink(cir)
    t = d[:, 0]
    dt = np.diff(t)
    if np.any(dt == 0):
        keep = np.append(dt != 0, True); d = d[keep]; t = d[:, 0]; dt = np.diff(t)
    if not (np.all(dt > 0) and t[0] == 0.0 and t[-1] >= tstop * (1 - 1e-6)):
        REJECTED.append((tag, f'time vector ends at {t[-1]:.6g}'))
        raise SimError(f'{tag}: bad time vector, ends at {t[-1]}')
    names = ['t'] + [v[2:-1] if v.startswith('v(') else v for v in vecs]
    return {k: d[:, i] for i, k in enumerate(names)}


def assemble(var, model, bus, fix=None, corner='typ', T=25.0, tones=(), tr=3e-3, rl=10e3, coils=None, mt=MT60,
             part_b=None, vth=1.3, extra='', corner_b=None, ledhi=False, muted=False):
    """the whole deck: models, bus sources, control(), the variant's drive, main L, programme; returns (text, ic, names)"""
    subs, net, coil, ic_pm = drive(var, fix, corner, T, coils, part_b, corner_b)
    ctl, names = oc.control(coils=coil)
    assert ctl.count('Q1 rly_drv rly_b 0 Q3904') == 1
    ctl = ctl.replace('Q1 rly_drv rly_b 0 Q3904', 'VQ1 rly_drv q1c 0\nQ1 q1c rly_b 0 Q3904')
    if 'M2 y g2 rly_drv QBSS' in net:
        net = net.replace('M2 y g2 rly_drv QBSS', 'VQ2 y yq 0\nM2 yq g2 rly_drv QBSS')
    if muted:     # released for a long time: LEDs dark, coils at rest
        ic_pm = ic_pm.replace('.h)=1', '.h)=0').replace('.u)=1.5', '.u)=0').replace('.w)=0', '.w)=1.5').replace('.x)=1', '.x)=0')
    txt = '\n'.join([models(vth, ledhi), oc.PM_MODELS.replace('.model DLEDPM', '* (om_ctrl LED model replaced) .model XLEDPM')]
                    + subs + [bus, ctl, net, FIXII if fix in ('fixii', 'fixboth') else '', dut(model, rl), prog_text(tones, tr), extra])
    ic = f'v(mute_t)={mt:.6f} ' + ' '.join(oc.g6k_ic(n, not muted) for n in names) + ' ' + ic_pm
    return txt, ic, names


# ------------------------------------------------------------------------------------------------------ helpers
def vpk(dbu):
    return 0.7746 * 10 ** (dbu / 20) * 2 ** 0.5


def cross(t, x, level, after=0.0, rising=None):
    return oc.cross(t, x, level, after, rising)


def ivs(t, cond, t0=0.0):
    """intervals (start, end) relative to t0 where cond holds; end None = to the window end"""
    return [(a - t0, None if b is None else b - t0) for a, b in oc.intervals(t, cond)]


def fiv(iv, scale=1e3):
    return ','.join(f'{a * scale:.2f}-' + ('end' if b is None else f'{b * scale:.2f}') for a, b in iv) if iv else '-'


def pool(fn, jobs, workers=None):
    """fn(job) for every job in at most JOBS processes; collects REJECTED / RETRIED from the children; a failed job
    returns its SimError"""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=workers or JOBS) as ex:
        res = list(ex.map(_call, [(fn, j) for j in jobs]))
    out = []
    for r, rej, ret in res:
        REJECTED.extend(rej); RETRIED.extend(ret)
        out.append(r)
    return out


def _call(arg):
    fn, job = arg
    del REJECTED[:]; del RETRIED[:]
    try:
        r = fn(job)
    except SimError as e:
        r = SimError(str(e)[:400])
    return r, list(REJECTED), list(RETRIED)


# ================================================================================ (a) the bbm networks, transistor level
BBM_NETS = [('c3', None), ('c3', 'fixi'), ('c2', None), ('c2', 'fixi')]
BBM_V = (13.7, 17.0, 19.0)
BBM_VTH = (0.8, 1.3, 1.5)


def _bbm_job(job):
    var, fix, vb, vth, ledhi = job
    bus = (f'VBP vbusp 0 {vb}\n'
           'VBN vbusn 0 PWL(0 -17 0.15 -17 0.15002 -12 0.2 -12)\n')     # un-mute ~30 ms in, mute at 150 ms (-V to -12 V)
    txt, ic, names = assemble(var, 'beh0', bus, fix=fix, vth=vth, ledhi=ledhi, mt=6.10, muted=True)
    vecs = ['rail_ok', 'rly_drv', 'g2', 'x1', 'y', 'i(vlap)', 'i(vlbp)' if var != 'c2' else 'i(vlap)', 'xap.x',
            'xbp.x' if var != 'c2' else 'xap.x', 'i(vq1)', 'i(vq2)', 'q1c', 'rly_b']
    if var == 'c2':
        vecs += [f'{names[0].lower()}_snc']
    d = run(txt, f'bbm_{var}_{fix}_{vb}_{vth}', 0.17, vecs, tstep=10e-6, tmax=20e-6, ic=ic)
    t = d['t']
    tq1 = cross(t, d['rly_drv'], 0.5 * vb, rising=False)
    trok = cross(t, d['rail_ok'], 0, after=0.12, rising=False)
    ia, ib = d['i(vlap)'], (d['i(vlbp)'] if var != 'c2' else None)
    r = dict(var=var, fix=fix, vb=vb, vth=vth, ledhi=ledhi, tq1=tq1)
    f = lambda x, lv, after, rising: (lambda c: None if c is None else c - after)(cross(t, x, lv, after, rising))
    r['a09'] = f(ia, 0.9e-3, tq1, True); r['a3'] = f(ia, 3e-3, tq1, True)
    k = np.searchsorted(t, 0.145)
    iaf = float(ia[k]); r['ia'] = iaf
    r['a10'] = f(ia, 0.1 * iaf, tq1, True); r['a90'] = f(ia, 0.9 * iaf, tq1, True)
    r['g_at_a10'] = None if r['a10'] is None else float(np.interp(tq1 + r['a10'], t, d['g2'] - d['rly_drv']))
    if ib is not None:
        kd = np.searchsorted(t, tq1 + 3e-3)
        r['ib_delay'] = float(ib[kd]); r['ib'] = float(ib[k]); r['x1_delay'] = float(d['x1'][kd] - d['rly_drv'][kd])
    else:
        kd = np.searchsorted(t, tq1 + 3e-3)
        r['ib_delay'] = r['ib'] = None; r['x1_delay'] = float(d['x1'][kd] - d['rly_drv'][kd])
    r['iq1'] = float(d['i(vq1)'][k]); r['iq2'] = float(d['i(vq2)'][k]); r['vce'] = float(d['q1c'][k])
    r['vds2'] = float(d['y'][k] - d['rly_drv'][k]); r['vgs'] = float(d['g2'][k] - d['rly_drv'][k])
    # A / B state from the elements (typ, 25 C) and pm_track corners on the LED currents
    r['A_cl'] = f(d['xap.x'], 0.5, tq1, True)
    if var != 'c2':
        r['B_op'] = f(d['xbp.x'], 0.5, tq1, True)
        for c in ('typ', 'max'):
            for part in ('TLP4176A', 'AQY412S'):
                st = _pm_from_dark(t, ib, part, c)              # 1 = closed (conducting)
                r[f'B_op_{part}_{c}'] = f(1 - st, 0.5, tq1, True)
    else:
        r['nc_open'] = f(1 - d[f'{names[0].lower()}_snc'], 0.5, tq1, True)
    for c in ('typ', 'max'):
        st = _pm_from_dark(t, ia, 'AQW212S', c)
        r[f'A_cl_{c}'] = f(st, 0.5, tq1, True)
    # the mute: A LED below 0.4 mA, VGS 0.1 / 0.3 / 1 ms after RAIL_OK falls
    r['a_dark'] = f(ia, 0.4e-3, trok, False)
    if ib is not None:
        r['b_dark'] = f(ib, 0.1e-3, trok, False)
    r['vgs_after'] = [float(np.interp(trok + x, t, d['g2'] - d['rly_drv'])) for x in (0.1e-3, 0.3e-3, 1e-3, 3e-3, 10e-3)]
    return r


def _pm_from_dark(t, IF, part, corner, T=25.0):
    """om_ctrl.pm_track() starts lit; here the element starts dark (muted for a long time): conducting state per sample"""
    p = oc.PM[part]
    on_th, off_th = (p['ifon'], p['ifoff']) if corner == 'typ' else (3e-3, 0.1e-3 if part == 'TLP4176A' else 0.4e-3)
    toff = oc.pm_times(part, p['iref'], T, corner)[1]
    h, u, w, x = 0, 0.0, 1.0, 0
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


def bbm():
    jobs = [(v, f, vb, vth, False) for v, f in BBM_NETS for vb in BBM_V for vth in BBM_VTH]
    jobs += [(v, f, 13.7, vth, True) for v, f in BBM_NETS for vth in (1.5,)]
    return pool(_bbm_job, jobs)


def print_bbm(rows):
    ms = lambda x: '   -  ' if x is None else f'{x * 1e3:6.2f}'
    print('=== (a) THE BREAK-BEFORE-MAKE NETWORKS AT TRANSISTOR LEVEL (om_ctrl.control() + the strings + Q2 BSS138 VDMOS; beh0 DUT;\n'
          '    -VBUS -17 V, +VBUS as given; muted start, MUTE_T 6.10 V: Q1 turns on ~30-40 ms in; -VBUS to -12 V at 150 ms mutes).\n'
          '    Times in ms after Q1 turns on (RLY_DRV < half of +VBUS): A LED > 0.9 mA (typ operate) / > 3 mA (max operate),\n'
          '    10 % / 90 % of its final current (the slow linear turn-on of Q2), VGS at the 10 % point; A closed (the element,\n'
          '    typ 25 C) and from the LED current (pm_track: typ / max); B open (TLP4176A typ / max, AQY412S typ / max) or c2\'s\n'
          '    NC open (K1 1 H typ). Steady play: LED currents (mA), Q1 / Q2 currents, Q1 VCE, Q2 VDS / VGS. Mute: A LED < 0.4 mA,\n'
          '    B LED < 0.1 mA after RAIL_OK falls (ms); VGS 0.1 / 0.3 / 1 / 3 / 10 ms after it (V).')
    for r in rows:
        if isinstance(r, SimError):
            print('    run failed:', str(r)[:200]); continue
        lab = f"{r['var']}{'' if r['fix'] is None else ' ' + r['fix']}"
        led = ' (LED VF 1.35 V)' if r['ledhi'] else ''
        if r['var'] != 'c2':
            bb = (f"B open {ms(r['B_op'])} | TLP {ms(r['B_op_TLP4176A_typ'])}/{ms(r['B_op_TLP4176A_max'])} "
                  f"AQY {ms(r['B_op_AQY412S_typ'])}/{ms(r['B_op_AQY412S_max'])}; I_B delay {r['ib_delay'] * 1e3:5.2f} play {r['ib'] * 1e3:5.2f}")
            dk = f"; dark A {ms(r['a_dark'])} B {ms(r['b_dark'])}"
        else:
            bb = f"NC open {ms(r['nc_open'])}"
            dk = f"; dark A {ms(r['a_dark'])}"
        print(f"  {lab:10s} +VBUS {r['vb']:4.1f} Vth {r['vth']:.1f}{led}: A>0.9 {ms(r['a09'])} >3 {ms(r['a3'])} 10% {ms(r['a10'])} "
              f"90% {ms(r['a90'])} (VGS {r['g_at_a10'] if r['g_at_a10'] is not None else float('nan'):4.2f}) | A closed {ms(r['A_cl'])} "
              f"[{ms(r['A_cl_typ'])}/{ms(r['A_cl_max'])}] | {bb}")
        print(f"  {'':10s} play: I_A {r['ia'] * 1e3:5.2f}, X_1 in delay {r['x1_delay']:5.2f} V, Q1 {r['iq1'] * 1e3:5.1f} mA VCE "
              f"{r['vce'] * 1e3:4.0f} mV, Q2 {r['iq2'] * 1e3:5.1f} mA VDS {r['vds2'] * 1e3:4.0f} mV VGS {r['vgs']:4.2f}{dk}; VGS after "
              + '/'.join(f'{v:4.2f}' for v in r['vgs_after']))
    print()


# ======================================================================= (b) / (c) short RAIL_OK dips: the timing (stage A)
DIP_MS = (0.1, 0.3, 0.5, 1, 2, 3, 4, 5, 7, 10, 20)
DIP_NETS = [('built', None), ('c1', None), ('c2', None), ('c2', 'fixi'), ('c2', 'fixii'), ('c3', None), ('c3', 'fixi'),
            ('c3', 'fixii')]
K_CORNERS = [(0.4, 'typ'), (0.4, 'max'), (1.0, 'typ'), (1.0, 'max'), (3.0, 'typ'), (3.0, 'max')]
T_DIP = 10e-3                    # the dip starts 10 ms into each run (3 cycles of 1 kHz envelope + 7 of steady play)


def kname(L, m):
    return f'K{str(L).replace(".", "")}{m}'


def coils_for(var, k1=(1.0, 'typ'), all_corners=False):
    """built: six coils, c2: five; with all_corners every coil is one (L, mech) corner (K1 = the first: wired)"""
    n = 6 if var in ('built', 'opt1') else 5
    if all_corners:
        cs = K_CORNERS[:n] if n == 6 else [K_CORNERS[i] for i in (2, 0, 1, 3, 5)]
        return [dict(name=kname(L, m), L=L, mech=m) for L, m in cs]
    return [dict(name=kname(*k1), L=k1[0], mech=k1[1])] + [dict(name=f'K{j + 2}') for j in range(n - 1)]


def _rearm(d, te):
    """om_ctrl's analytic re-arm: C57's charge from MUTE_T at the window end (MUTE_GO still low)"""
    vinf = (d['rail_ok'][-1] / 2.2e6 + d['mute_go'][-1] / 22e6) / (1 / 2.2e6 + 1 / 22e6)
    tau = 2.2e-6 * (2.2e6 * 22e6 / 24.2e6)
    vref = d['vref6'][-1]
    if vinf <= vref:
        return None
    return (d['t'][-1] - te) + tau * math.log((vinf - d['mute_t'][-1]) / (vinf - vref))


def _timing_job(job):
    var, fix, rail, ms_, start, vth = job
    lev = 12.0 if rail == 'p' else -12.0
    bus = oc.dip_pwl(rail, lev, ms_, t0=T_DIP)
    mt = MT60 if start == 'b' else MT01
    coils = coils_for(var, all_corners=True) if var in ('built', 'c2') else None
    te = T_DIP + ms_ * 1e-3
    tstop = te + 0.06
    txt, ic, names = assemble(var, 'beh0', bus, fix=fix, vth=vth, coils=coils, mt=mt)
    vecs = ['rail_ok', 'mute_go', 'mute_t', 'vref6', 'rly_drv', 'jp', 'jn']
    if var not in ('built', 'opt1'):
        vecs += ['i(vlap)']
    if var.startswith('c3'):
        vecs += ['i(vlbp)']
    if var in ('c2', 'c3'):
        vecs += ['g2']
    vecs += [f'{n.lower()}_{s}' for n in names for s in ('sno', 'snc')]
    d = run(txt, f'tim_{var}_{fix}_{rail}{ms_}_{start}_{vth}', tstop, vecs, tstep=5e-6, tmax=10e-6, ic=ic)
    r = dict(var=var, fix=fix, rail=rail, ms=ms_, start=start, vth=vth)
    t = d['t']
    r['rok'] = ivs(t, d['rail_ok'] < 0, T_DIP)
    r['drv'] = ivs(t, d['rly_drv'] > 8.5, T_DIP)
    r['go_low'] = bool(np.any(d['mute_go'] < 0))
    r['rearm'] = _rearm(d, te) if d['mute_go'][-1] < 0 else None
    r['long'] = None
    if var in ('c2', 'c3') and fix in (None, 'fixii', 'fixboth') and r['rearm'] is not None and r['rearm'] < 1.0:
        # the un-mute after the re-arm, with C_g as it decayed meanwhile (the original network only)
        tl = te + r['rearm'] + 0.06
        d2 = run(txt, f'timL_{var}_{rail}{ms_}_{start}_{vth}', tl, vecs, tstep=20e-6, tmax=100e-6, ic=ic)
        r['long'] = _states(d2, var, names, T_DIP)
        r['long']['t_back'] = cross(d2['t'], d2['rly_drv'], 8.5, after=te + 1e-3, rising=False)
        r['long']['t_back'] = None if r['long']['t_back'] is None else r['long']['t_back'] - T_DIP
    r.update(_states(d, var, names, T_DIP))
    return r


def _states(d, var, names, t0):
    """intervals relative to t0: A conducting / B closed for the PhotoMOS corners (pm_track on the LED currents, 25 C),
    G6K NO open / NC closed per coil corner, and the overlaps (A conducting while the line is shunted)"""
    t = d['t']
    out = {}
    if var not in ('built', 'opt1'):
        for c in ('typ', 'max'):
            out[('A', c)] = oc.pm_track(t, d['i(vlap)'], 'AQW212S', c, 25.0) > 0.5
    if var.startswith('c3'):
        for part in ('TLP4176A', 'AQY412S'):
            for c in ('typ', 'max'):
                out[('B', part, c)] = oc.pm_track(t, d['i(vlbp)'], part, c, 25.0) > 0.5
    for n in names:
        out[('NC', n)] = d[f'{n.lower()}_snc'] > 0.5
        out[('NO', n)] = d[f'{n.lower()}_sno'] > 0.5
    res = {'iv': {k: ivs(t, v, t0) if k[0] != 'A' else ivs(t, ~v, t0) for k, v in out.items()}}   # A: OPEN intervals
    ov = {}
    dt = np.append(np.diff(t), 0)
    for ka in [k for k in out if k[0] == 'A']:
        for ks in [k for k in out if k[0] in ('B', 'NC')]:
            both = out[ka] & out[ks]
            if np.any(both):
                ov[(ka[1],) + ks] = (float(np.sum(dt[both])), ivs(t, both, t0))
    res['ov'] = ov
    if 'g2' in d:
        res['vgs_end'] = float(d['g2'][-1] - d['rly_drv'][-1])
    return res


def timing_dips(nets=DIP_NETS, starts=('b', 'a'), vth=0.8):
    """built / c1: -V dips; c2 / c3 (each network): both rails, BSS138 Vth 0.8 V (the shortest bbm delay)"""
    jobs = []
    for var, fix in nets:
        for start in starts:
            for rail in (('n', 'p') if var in ('c2', 'c3') and fix != 'fixii' else ('n',)):
                for ms_ in DIP_MS:
                    jobs.append((var, fix, rail, ms_, start, vth if var in ('c2', 'c3') else 1.3))
    return pool(_timing_job, jobs)


def print_timing_dips(rows):
    print('=== (b) / (c) STAGE A: THE SWITCH TIMING IN SHORT RAIL_OK DIPS (no programme; control as built at component level,\n'
          '    one rail dipping to 12 V for the given time with 20 us edges, the other at 17 V; start (b) 60 s / (a) 0.1 s after\n'
          '    un-mute). PhotoMOS states: om_ctrl.pm_track on the simulated LED currents, 25 C, typ / max (datasheet times and\n'
          '    operate / turn-off currents). G6K: six (built) / five (c2) coils on RLY_DRV, each one (L, mechanics) corner, 25 C\n'
          '    mean thresholds, commit 1, no bounce (ESTIMATES). Times in ms from the dip start. "RA x s" = the timer re-armed\n'
          '    (analytic, om_ctrl). OVERLAP = A conducting while the line is shunted (B closed / NC closed): total ms, worst\n'
          '    corner pair; "-" = none in any corner pair. c2 / c3 rows: BSS138 Vth 0.8 V (the shortest bbm delay).')
    by = {}
    for r in rows:
        if isinstance(r, SimError):
            print('    run failed:', str(r)[:200]); continue
        by.setdefault((r['var'], r['fix'], r['vth'], r['start'], r['rail']), []).append(r)
    nets_ = DIP_NETS + [('c2', 'fixisi'), ('c2', 'fixboth'), ('c3', 'fixisi'), ('c3', 'fixboth')]
    for key in sorted(by, key=lambda k: (nets_.index((k[0], k[1])), k[2], k[3], k[4])):
        var, fix, vth, start, rail = key
        lab = f"{var}{'' if fix is None else ' ' + fix}"
        print(f"\n  {lab}, {'60 s' if start == 'b' else '0.1 s'} after un-mute, {'+VBUS' if rail == 'p' else '-VBUS'} dip"
              f"{'' if var not in ('c2', 'c3') else f', Vth {vth}'}")
        for r in sorted(by[key], key=lambda r: r['ms']):
            back = f"RA {r['rearm']:.3f} s" if r['rearm'] is not None else ('drive back at once' if r['drv'] else 'no release')
            iv = r['iv']
            if var == 'built':
                cells = ' | '.join(f"{n}: NO open {fiv(iv[('NO', n)][1:] if False else [x for x in iv[('NO', n)] if True])}"
                                   for n in [kname(L, m) for L, m in K_CORNERS[:1]])
                nc = ' '.join(f"{kname(L, m)} {fiv(iv[('NC', kname(L, m))])}" for L, m in K_CORNERS)
                print(f"    {r['ms']:5.1f} ms: Q1 off {fiv(r['drv'])}; {back}; NC closed: {nc}")
                continue
            ao = f"A open typ {fiv(iv[('A', 'typ')])} max {fiv(iv[('A', 'max')])}"
            if var.startswith('c3'):
                sh = f"B(TLP) closed typ {fiv(iv[('B', 'TLP4176A', 'typ')])} max {fiv(iv[('B', 'TLP4176A', 'max')])}"
            elif var == 'c2':
                sh = 'NC closed ' + ' '.join(f"{n} {fiv(iv[('NC', n)])}" for n in [c['name'] for c in coils_for('c2', all_corners=True)])
            else:
                sh = ''
            if r['ov']:
                k, (tot, ivv) = max(r['ov'].items(), key=lambda kv: kv[1][0])
                ovs = f"OVERLAP {tot * 1e3:.2f} ms ({'/'.join(str(x) for x in k)}: {fiv(ivv)}); {len(r['ov'])} corner pairs"
            else:
                ovs = 'overlap -'
            extra = ''
            if r.get('long'):
                L_ = r['long']
                if L_['ov']:
                    k, (tot, ivv) = max(L_['ov'].items(), key=lambda kv: kv[1][0])
                    extra = f"; after the re-arm (drive back {L_['t_back'] * 1e3:.1f} ms): OVERLAP {tot * 1e3:.2f} ms ({'/'.join(str(x) for x in k)})"
                else:
                    extra = f"; after the re-arm (drive back {L_['t_back'] * 1e3:.1f} ms): overlap -"
            print(f"    {r['ms']:5.2f} ms: Q1 off {fiv(r['drv'])}; {back}; {ao}; {sh}; {ovs}{extra}")
    print()


# ======================================================================= (b) / (c) the dips with programme (stage B)
PROG = {'1k10': (10, 1000.0), '1k20': (20, 1000.0), '50_10': (10, 50.0), '50_20': (20, 50.0)}
PHASES = (0, 60, 120, 180, 240, 300)
CACHE = os.path.join(RAW, 'om_opt4dyn_ref')          # reference runs (no event), small npz files; git-ignored (raw/)


def t_ev(f):
    """the event time in a programme deck: 3 cycles of raised-cosine envelope, then >= 7 ms (1 kHz) / 10 ms of steady play"""
    return 10e-3 if f >= 500 else 70e-3


def prog_tones(key, phase):
    if key.startswith('pink'):
        import om_shunt
        return om_shunt.multitone('pink', int(key[4:]))[0], 3e-3
    dbu, f = PROG[key]
    return [(vpk(dbu), f, phase)], 3.0 / f


def _bstate(d, var):
    """per sample: A conducting (G_A > 1 mS) and the line shunted (B / NC conducting), from the elements"""
    t = d['t']
    g = lambda part, k: oc.PM[part]['ron'][0 if k == 'typ' else 1]
    out = {}
    if 'xap.x' in d:
        lg = math.log((1 / 0.83) / 1e-9)
        out['A'] = d['xap.x'] > 1 + math.log(1e-3 * 0.83) / lg
    if 'xbp.x' in d:
        lg = math.log((1 / 1.0) / 1e-9)
        out['S'] = d['xbp.x'] < -math.log(1e-3 * 1.0) / lg
    if 'k1_snc' in d or any(k.endswith('_snc') for k in d):
        kk = [k for k in d if k.endswith('_snc')][0]
        out['S'] = d[kk] > 0.5
    if any(k.endswith('_sno') for k in d):
        kk = [k for k in d if k.endswith('_sno')][0]
        out['NO'] = d[kk] > 0.5
    return out


def _metrics(d, ref, var, tev, tstop):
    """deviation of the jack from the reference after the line is connected again; pin current; overlap"""
    t = d['t']
    st = _bstate(d, var)
    dt = np.append(np.diff(t), 0)
    m = {}
    if 'A' in st and 'S' in st:
        both = st['A'] & st['S']
        m['ov'] = float(np.sum(dt[both & (t >= tev)]))
    else:
        m['ov'] = 0.0
    # reconnection: the last instant after tev at which the line went from 'not connected' to 'connected'
    if var in ('built', 'opt1'):
        con = st['NO'] if var == 'built' else ~st['S']
    elif var == 'c1':
        con = st['A']
    else:
        con = st['A'] & ~st['S']
    k = np.where((t >= tev) & ~con)[0]
    if len(k) == 0:
        trc = tev                                    # never disconnected
        m['gap'] = 0.0
    else:
        trc = float(t[min(k[-1] + 1, len(t) - 1)])
        m['gap'] = float(np.sum(dt[(t >= tev) & ~con]))
    m['trc'] = trc - tev
    rj = {x: np.interp(t, ref['t'], ref[x]) for x in ('jp', 'jn')}
    dp, dn = d['jp'] - rj['jp'], d['jn'] - rj['jn']
    dif, cm = dp - dn, (dp + dn) / 2
    after = (t > trc + 0.2e-3) & (t <= tstop)
    whole = (t >= tev) & (t <= tstop)
    # 5 ms moving average on a uniform grid
    tu = np.arange(tev, tstop, 20e-6)
    def ma(x):
        xu = np.interp(tu, t, x)
        k5 = int(round(5e-3 / 20e-6))
        return tu[k5 - 1:], np.convolve(xu, np.ones(k5) / k5, 'valid')
    tm, mad = ma(dif)
    _, mac = ma(cm)
    am = tm > trc + 0.2e-3 + 5e-3          # windows entirely after the reconnection
    m['pk_after'] = float(np.max(np.abs(dif[after]))) if np.any(after) else 0.0
    m['cm_after'] = float(np.max(np.abs(cm[after]))) if np.any(after) else 0.0
    m['lf_after'] = float(np.max(np.abs(mad[am]))) if np.any(am) else 0.0
    m['lfcm_after'] = float(np.max(np.abs(mac[am]))) if np.any(am) else 0.0
    m['pk_whole'] = float(np.max(np.abs(dif[whole])))
    m['lf_whole'] = float(np.max(np.abs(mad)))
    ip = np.maximum(np.abs(d['i(vpop)']), np.abs(d['i(vpon)']))
    m['ipin'] = float(np.max(ip[whole]))
    m['ipin_ref'] = float(np.max(np.maximum(np.abs(ref['i(vpop)']), np.abs(ref['i(vpon)']))))
    return m


PVECS = ['jp', 'jn', 'i(vpop)', 'i(vpon)', 'rail_ok', 'mute_go', 'rly_drv']


def _pvecs(var, names):
    v = list(PVECS)
    if var not in ('built', 'opt1'):
        v += ['xap.x']
    if var.startswith('c3'):
        v += ['xbp.x']
    if var in ('built', 'opt1', 'c2'):
        v += [f'{names[0].lower()}_snc', f'{names[0].lower()}_sno']
    return v


def _refkey(var, model, prog, phase, cA, rl):
    return f"{var}_{model}_{prog}_{phase}_{cA}_{int(rl)}"


def _ref_job(job):
    var, model, prog, phase, cA, rl = job
    path = os.path.join(CACHE, _refkey(*job) + '.npz')
    if os.path.exists(path):
        return path
    tones, tr = prog_tones(prog, phase)
    f = tones[0][1] if not prog.startswith('pink') else 1000.0
    tstop = t_ev(f) + 0.09
    txt, ic, names = assemble(var, model, 'VBP vbusp 0 17\nVBN vbusn 0 -17\n', tones=tones, tr=tr, rl=rl,
                              corner=cA, coils=coils_for(var) if var in ('built', 'opt1', 'c2') else None)
    d = run(txt, f'ref_{var}_{model}_{prog}_{phase}', tstop, ['jp', 'jn', 'i(vpop)', 'i(vpon)'], tstep=10e-6,
            tmax=10e-6, ic=ic)
    os.makedirs(CACHE, exist_ok=True)
    np.savez_compressed(path + '.tmp.npz', **d)
    os.replace(path + '.tmp.npz', path)
    return path


def _dip_job(job):
    """one dip with programme: job = dict(var, fix, model, rail, ms, start, prog, phase, cA, cB, vth, k1, rl)"""
    j = dict(rl=10e3, cA='typ', cB='max', vth=0.8, k1=(0.4, 'max'), start='b', rail='n', fix=None)
    j.update(job)
    var = j['var']
    tones, tr = prog_tones(j['prog'], j['phase'])
    f = tones[0][1]
    tev = t_ev(f)
    lev = 12.0 if j['rail'] == 'p' else -12.0
    bus = oc.dip_pwl(j['rail'], lev, j['ms'], t0=tev)
    tstop = tev + j['ms'] * 1e-3 + 0.075
    coils = coils_for(var, j['k1']) if var in ('built', 'opt1', 'c2') else None
    txt, ic, names = assemble(var, j['model'], bus, fix=j['fix'], tones=tones, tr=tr, rl=j['rl'], corner=j['cA'],
                              corner_b=j['cB'], vth=j['vth'], coils=coils, mt=MT60 if j['start'] == 'b' else MT01)
    d = run(txt, f"dip_{var}_{j['fix']}_{j['model']}_{j['prog']}_{j['ms']}_{j['phase']}", tstop, _pvecs(var, names),
            tstep=10e-6, tmax=10e-6, ic=ic)
    ref = dict(np.load(os.path.join(CACHE, _refkey(var, j['model'], j['prog'], j['phase'], j['cA'], j['rl']) + '.npz')))
    m = _metrics(d, ref, var, tev, tstop)
    m['go_low'] = bool(np.any(d['mute_go'] < 0))
    m['ph_ev'] = (360 * f * tev + j['phase']) % 360
    j.update(m)
    return j


def dips_prog(jobs):
    """refs first (one per distinct key), then the dip runs"""
    keys = sorted({(j['var'], j['model'], j['prog'], j['phase'], j.get('cA', 'typ'), j.get('rl', 10e3)) for j in jobs})
    r = pool(_ref_job, keys)
    bad = [x for x in r if isinstance(x, SimError)]
    assert not bad, bad[:2]
    return pool(_dip_job, jobs)


def plan_dips():
    """stage B plan (see the section header in print_dips_prog)"""
    jobs = []
    core = (0.3, 0.5, 1, 2, 3, 4)
    rest = (0.1, 5, 7, 10, 20)
    nets_fail = [('c3', None, 'max', (0.4, 'max')), ('c2', None, 'typ', (0.4, 'max'))]
    nets_fix = [('c3', 'fixi', 'max', (0.4, 'max')), ('c3', 'fixii', 'max', (0.4, 'max')),
                ('c2', 'fixi', 'typ', (0.4, 'max')), ('c2', 'fixii', 'typ', (0.4, 'max'))]
    for var, fix, cB, k1 in nets_fail + nets_fix:
        for ms_ in core:
            for prog in ('1k20', '50_20'):
                for ph in (PHASES if fix is None else (0, 120, 240)):
                    jobs.append(dict(var=var, fix=fix, model='beh0', ms=ms_, prog=prog, phase=ph, cB=cB, k1=k1))
        for ms_ in rest:
            for prog in ('1k20', '50_20'):
                jobs.append(dict(var=var, fix=fix, model='beh0', ms=ms_, prog=prog, phase=0, cB=cB, k1=k1))
    for var in ('built', 'c1'):
        for ms_ in core + rest:
            for prog in ('1k20', '50_20'):
                jobs.append(dict(var=var, fix=None, model='beh0', ms=ms_, prog=prog, phase=0, k1=(1.0, 'typ')))
    return jobs


def plan_dips2(rows):
    """second pass: at each (net, dip, programme) the worst phase of pass 1 again with bds0, and +10 dBu with beh0"""
    jobs = []
    best = {}
    for r in rows:
        if isinstance(r, SimError):
            continue
        k = (r['var'], r['fix'], r['ms'], r['prog'])
        if k not in best or r['pk_after'] > best[k]['pk_after']:
            best[k] = r
    for (var, fix, ms_, prog), r in best.items():
        if ms_ not in (0.3, 0.5, 1, 2, 3, 4):
            continue
        base = dict(var=var, fix=fix, ms=ms_, phase=r['phase'], cB=r['cB'], k1=r['k1'])
        if var in ('c2', 'c3'):
            jobs.append(dict(base, model='bds0', prog=prog))
        if fix is None and var in ('c2', 'c3'):
            jobs.append(dict(base, model='beh0', prog=prog.replace('20', '10')))
    return jobs


def print_dips_prog(rows, title):
    print(title)
    by = {}
    for r in rows:
        if isinstance(r, SimError):
            print('    run failed:', str(r)[:160]); continue
        by.setdefault((r['var'], r['fix'], r['model'], r['prog'], r['ms']), []).append(r)
    order = lambda k: (['built', 'c1', 'c2', 'c3'].index(k[0]), str(k[1]), k[2], k[3], k[4])
    last = None
    for k in sorted(by, key=order):
        var, fix, model, prog, ms_ = k
        rr = by[k]
        w = max(rr, key=lambda r: (r['pk_after'], r['ipin']))
        if (var, fix, model, prog) != last:
            print(f"\n  {var}{'' if fix is None else ' ' + fix}, {model}, {prog.replace('_', ' Hz +').replace('1k', '1 kHz +')} dBu "
                  f"(phases run: {len(rr)})")
            print(f"    {'dip ms':>6s} {'worst ph':>8s} {'gap ms':>7s} {'reconn ms':>9s} {'overlap ms':>10s} {'pin mA':>7s} | "
                  f"{'after: pk diff':>14s} {'pk CM':>7s} {'LF diff':>8s} {'LF CM':>7s} | {'whole: pk':>9s} {'LF':>7s}  (mV)")
            last = (var, fix, model, prog)
        print(f"    {ms_:6.1f} {w['ph_ev']:8.0f} {w['gap'] * 1e3:7.2f} {w['trc'] * 1e3:9.2f} {max(r['ov'] for r in rr) * 1e3:10.3f} "
              f"{max(r['ipin'] for r in rr) * 1e3:7.1f} | {w['pk_after'] * 1e3:14.1f} {w['cm_after'] * 1e3:7.1f} "
              f"{max(r['lf_after'] for r in rr) * 1e3:8.1f} {max(r['lfcm_after'] for r in rr) * 1e3:7.1f} | "
              f"{max(r['pk_whole'] for r in rr) * 1e3:9.0f} {max(r['lf_whole'] for r in rr) * 1e3:7.0f}"
              + ('  (re-armed)' if w['go_low'] else ''))
    print()


# ============================================================================ (e) the crowbar on the real bus, every map
CROW_MAPS = ([('built', None, kc, 'typ') for kc in K_CORNERS] + [('opt1', None, kc, 'typ') for kc in K_CORNERS]
             + [('c1', None, None, c) for c in ('typ', 'max', 'cold')]
             + [('c2', fx, kc, c) for fx in (None, 'fixi', 'fixii') for kc, c in (((1.0, 'typ'), 'typ'), ((0.4, 'max'), 'max'),
                                                                                  ((3.0, 'max'), 'cold'))]
             + [('c3', fx, None, c) for fx in (None, 'fixi', 'fixii') for c in ('typ', 'max', 'cold')]
             + [('c3w', None, None, c) for c in ('typ', 'max', 'cold')])


def _corner(c):
    """PhotoMOS corner label -> (photomos corner, T): typ / max at 25 C, 'cold' = max times at the 0 C ESTIMATE"""
    return ('max', 0.0) if c == 'cold' else (c, 25.0)


def _event_job(job):
    """a replayed bus event with no programme: jack change from the playing value, switch timing, first move"""
    j = dict(model='beh0', rl=10e3, vth=0.8, t0=0.0, muted=False, tmax=10e-6, extra_t=0.0)
    j.update(job)
    var, ev = j['var'], j['ev']
    pc, T = _corner(j['c'])
    coils = coils_for(var, j['kc']) if var in ('built', 'opt1', 'c2') else None
    z = oc.bus_event(ev)
    tev = float(z['t_ev']) - float(z['t'][0]) + j['t0']
    tstop = float(z['t'][-1] - z['t'][0]) + j['t0'] + j['extra_t']
    bus = oc.bus_pwl(ev, t0=j['t0'])
    txt, ic, names = assemble(var, j['model'], bus, fix=j['fix'], corner=pc, T=T, coils=coils, vth=j['vth'], rl=j['rl'],
                              muted=j['muted'], mt=0.0 if j['muted'] else MT60)
    vecs = ['op', 'on', 'jp', 'jn', 'i(vpop)', 'i(vpon)', 'rail_ok', 'mute_go', 'rly_drv', 'vbusp', 'vbusn']
    vecs += [x for x in _pvecs(var, names) if x not in vecs]
    d = run(txt, f"ev_{ev}_{var}_{j['fix']}_{j['c']}_{j['model']}", tstop, vecs, tstep=min(j['tmax'], 10e-6), tmax=j['tmax'],
            ic=ic, timeout=1800)
    t = d['t']
    pre = (t > tev - 4e-3) & (t < tev)
    if not np.any(pre):
        pre = t < tev
    jp0, jn0 = d['jp'][pre].mean(), d['jn'][pre].mean()
    dp, dn = d['jp'] - jp0, d['jn'] - jn0
    w = t >= tev
    r = dict(j)
    r['diff'] = float(np.max(np.abs(dp - dn)[w])); r['cm'] = float(np.max(np.abs((dp + dn) / 2)[w]))
    r['leg'] = float(max(np.max(np.abs(dp[w])), np.max(np.abs(dn[w]))))
    r['end'] = float(max(abs(d['jp'][-1]), abs(d['jn'][-1])))
    r['m10'] = oc.first_move(dict(t=t, op=d['op'], on=d['on']), tev, 0.010)
    r['rok'] = ivs(t, d['rail_ok'] < 0, tev)
    r['q1off'] = ivs(t, d['rly_drv'] > 0.5 * np.maximum(d['vbusp'], 0.5), tev)
    st = _bstate(d, var)
    dt = np.append(np.diff(t), 0)
    if 'A' in st:
        r['A_open'] = ivs(t, ~st['A'], tev)
    if 'S' in st:
        r['S_closed'] = ivs(t, st['S'], tev)
    if 'NO' in st:
        r['NO_open'] = ivs(t, ~st['NO'], tev)
    r['ov'] = float(np.sum(dt[w & st['A'] & st['S']])) if ('A' in st and 'S' in st) else 0.0
    ip = np.maximum(np.abs(d['i(vpop)']), np.abs(d['i(vpon)']))
    r['ipin'] = float(np.max(ip[w]))
    if j.get('keep'):
        r['d'] = {k: d[k] for k in ('t', 'jp', 'jn', 'op', 'on', 'rly_drv')}
        r['tev'] = tev
    return r


def crowbar(models=('beh0', 'bds0')):
    jobs = [dict(var=v, fix=f, kc=kc, c=c, ev=ev, model=m) for ev in ('crow_n', 'crow_p') for m in models
            for v, f, kc, c in CROW_MAPS]
    return pool(_event_job, jobs)


def print_events(rows, title):
    print(title)
    ms = lambda x: '   -  ' if x is None else f'{x * 1e3:6.2f}'
    last = None
    for r in rows:
        if isinstance(r, SimError):
            print('    run failed:', str(r)[:200]); continue
        key = (r['ev'], r['model'])
        if key != last:
            print(f"\n  {r['ev']} ({oc.EVENTS[r['ev']]['what']}), {r['model']}: jack change from the playing value (mV), "
                  f"Sense first move > 10 mV (ms), switch intervals (ms after the event)")
            last = key
        lab = f"{r['var']}{'' if r['fix'] is None else ' ' + r['fix']}"
        cor = (f"K1 {r['kc'][0]} H {r['kc'][1]}" if r['var'] in ('built', 'opt1') else
               (f"{r['c']}, K1 {r['kc'][0]} H {r['kc'][1]}" if r['var'] == 'c2' else r['c']))
        sw = []
        if 'A_open' in r: sw.append(f"A open {fiv(r['A_open'])}")
        if 'NO_open' in r: sw.append(f"NO open {fiv(r['NO_open'])}")
        if 'S_closed' in r: sw.append(f"{'NC' if r['var'] in ('built', 'opt1', 'c2') else 'B'} closed {fiv(r['S_closed'])}")
        print(f"    {lab:10s} {cor:22s} diff {r['diff'] * 1e3:8.2f} CM {r['cm'] * 1e3:8.2f} leg {r['leg'] * 1e3:8.2f} end "
              f"{r['end'] * 1e3:7.2f} | Sense {ms(r['m10'])} | ov {r['ov'] * 1e3:5.2f} pin {r['ipin'] * 1e3:5.1f} mA | Q1 off "
              f"{fiv(r['q1off'])} | " + '; '.join(sw))
    print()


# ======================================================================================== (d) c2's other events
SLOW = ('off_pfirst', 'off_nfirst', 'lrs_a', 'lrs_b')
LATE = ('late_p_10', 'late_n_10', 'late_p_100', 'late_n_100', 'late_p_300', 'late_n_300')


def c2_events(models=('beh0', 'bds0')):
    jobs = [dict(var=v, fix=f, kc=kc, c=c, ev=ev, model=m, tmax=20e-6) for ev in SLOW for m in models
            for v, f, kc, c in (('c2', 'fixi', (1.0, 'typ'), 'typ'), ('c2', 'fixi', (3.0, 'max'), 'max'),
                                ('c3', 'fixi', None, 'max'), ('built', None, (3.0, 'max'), 'typ'))]
    return pool(_event_job, jobs)


def _powerup_job(job):
    """power-up with one rail late (the full model's bus from t = 0), muted start, the real 2.8 s timer"""
    j = dict(model='beh0', rl=10e3, vth=0.8, fix='fixi', kc=(1.0, 'typ'), c='typ')
    j.update(job)
    var, ev = j['var'], j['ev']
    z = oc.bus_event(ev)
    tl = float(z['t'][-1] - z['t'][0])
    tstop = 3.6 + float(ev.split('_')[-1]) * 1e-3
    coils = coils_for(var, j['kc']) if var in ('built', 'opt1', 'c2') else None
    txt, ic, names = assemble(var, j['model'], oc.bus_pwl(ev, t0=0.0), fix=j['fix'], corner=j['c'], coils=coils,
                              vth=j['vth'], rl=j['rl'], muted=True, mt=0.0)
    vecs = ['op', 'on', 'jp', 'jn', 'i(vpop)', 'i(vpon)', 'rly_drv', 'vbusp'] + \
        [x for x in _pvecs(var, names) if x not in ('jp', 'jn', 'i(vpop)', 'i(vpon)', 'rly_drv')]
    d = run(txt, f"up_{ev}_{var}_{j['model']}", tstop, vecs, tstep=50e-6, tmax=100e-6, ic=ic, timeout=2400)
    t = d['t']
    st = _bstate(d, var)
    con = st['A'] & ~st['S'] if 'S' in st else (st['NO'] if var == 'built' else st['A'])
    k = np.where(con)[0]
    r = dict(j)
    r['t_on'] = float(t[k[0]]) if len(k) else None
    tq = oc.cross(t, d['rly_drv'], 0.5 * 17, rising=False)
    r['t_q1'] = tq
    m = t < (r['t_on'] if r['t_on'] else t[-1]) - 1e-3
    r['muted_diff'] = float(np.max(np.abs(d['jp'] - d['jn'])[m])); r['muted_cm'] = float(np.max(np.abs(d['jp'] + d['jn'])[m] / 2))
    r['muted_leg'] = float(max(np.max(np.abs(d['jp'][m])), np.max(np.abs(d['jn'][m]))))
    r['sense_diff'] = float(np.max(np.abs(d['op'] - d['on'])[m])); r['sense_cm'] = float(np.max(np.abs(d['op'] + d['on'])[m] / 2))
    if r['t_on']:
        b = (t > r['t_on'] - 3e-3) & (t < r['t_on'] - 1e-3)
        a = (t >= r['t_on']) & (t < r['t_on'] + 0.3)
        d0 = np.mean((d['jp'] - d['jn'])[b]); c0 = np.mean((d['jp'] + d['jn'])[b] / 2)
        r['step_diff'] = float(np.max(np.abs((d['jp'] - d['jn'])[a] - d0)))
        r['step_cm'] = float(np.max(np.abs((d['jp'] + d['jn'])[a] / 2 - c0)))
    r['ipin'] = float(np.max(np.maximum(np.abs(d['i(vpop)']), np.abs(d['i(vpon)']))))
    r['S_closed'] = ivs(t, st['S'], 0.0) if 'S' in st else None
    return r


def powerup(models=('beh0',), var='c2'):
    return pool(_powerup_job, [dict(var=var, ev=ev, model=m) for ev in LATE for m in models])


def print_powerup(rows):
    print('=== (d) c2 POWER-UP WITH ONE RAIL LATE (the full model\'s bus from t = 0, as om_ctrl.EVENTS; control at component level\n'
          '    from a dead start; c2 fixi, K1 1 H typ, PhotoMOS typ; the real 2.8 s timer). Muted: the jack and the Sense node\n'
          '    (behind A) peaks until the line is connected (mV); un-mute: the step at the jack against its value 1-3 ms before,\n'
          '    over 0.3 s (mV); DRV pin current peak (mA).')
    for r in rows:
        if isinstance(r, SimError):
            print('    run failed:', str(r)[:200]); continue
        print(f"  {r['ev']:11s} {r['model']:5s}: Q1 on {r['t_q1'] if r['t_q1'] else float('nan'):6.3f} s, line connected "
              f"{r['t_on'] if r['t_on'] else float('nan'):6.3f} s | muted jack diff {r['muted_diff'] * 1e3:7.3f} CM "
              f"{r['muted_cm'] * 1e3:7.3f} leg {r['muted_leg'] * 1e3:7.3f} | Sense behind A diff {r['sense_diff'] * 1e3:7.1f} CM "
              f"{r['sense_cm'] * 1e3:7.1f} | un-mute step diff {r.get('step_diff', float('nan')) * 1e3:7.3f} CM "
              f"{r.get('step_cm', float('nan')) * 1e3:7.3f} | pin {r['ipin'] * 1e3:5.1f} mA")
    print()


# ============================================================================ un-mute with programme (c2, and the others)
def _unmute_job(job):
    """muted start (LEDs dark, coils at rest, the programme already playing into the open A), MUTE_T just under VREF6 so
    Q1 turns on ~0.1 s in; the reference = the same programme, always connected (the steady-play deck)"""
    j = dict(model='beh0', rl=10e3, vth=0.8, fix='fixi', kc=(1.0, 'typ'), c='typ', cB='typ')
    j.update(job)
    var = j['var']
    tones, tr = prog_tones(j['prog'], j['phase'])
    f = 1000.0 if j['prog'].startswith('pink') else tones[0][1]
    coils = coils_for(var, j['kc']) if var in ('built', 'opt1', 'c2') else None
    tstop = 0.30
    txt, ic, names = assemble(var, j['model'], 'VBP vbusp 0 17\nVBN vbusn 0 -17\n', fix=j['fix'], tones=tones, tr=tr,
                              rl=j['rl'], corner=j['c'], corner_b=j['cB'], coils=coils, vth=j['vth'], muted=True, mt=5.98)
    d = run(txt, f"unm_{var}_{j['fix']}_{j['model']}_{j['prog']}_{j['phase']}", tstop, _pvecs(var, names), tstep=10e-6,
            tmax=10e-6, ic=ic)
    rk = (var, j['model'], j['prog'], j['phase'], j['c'], j['rl'])
    path = _ref_job(rk) if not os.path.exists(os.path.join(CACHE, _refkey(*rk) + '.npz')) else os.path.join(CACHE, _refkey(*rk) + '.npz')
    ref = dict(np.load(path))
    if ref['t'][-1] < tstop:
        # a longer reference than the dip decks keep: run it here (not cached)
        tones_, tr_ = prog_tones(j['prog'], j['phase'])
        txr, icr, _ = assemble(var, j['model'], 'VBP vbusp 0 17\nVBN vbusn 0 -17\n', tones=tones_, tr=tr_, rl=j['rl'],
                               corner=j['c'], coils=coils)
        ref = run(txr, f"unmref_{var}_{j['prog']}_{j['phase']}", tstop, ['jp', 'jn', 'i(vpop)', 'i(vpon)'], tstep=10e-6,
                  tmax=10e-6, ic=icr)
    tq = oc.cross(d['t'], d['rly_drv'], 8.5, rising=False)
    m = _metrics(d, ref, var, tq, tstop)
    j.update(m); j['t_q1'] = tq
    j['ph_ev'] = (360 * f * (tq + m['trc']) + j['phase']) % 360
    return j


def print_unmute(rows):
    print('=== (d) UN-MUTE WITH PROGRAMME (muted start with the programme already playing behind the open A; Q1 turns on ~0.1 s\n'
          '    in; 17 V rails). "after" = jack minus the always-connected reference after the line is connected (A closed and\n'
          '    the shunt open), peak and 5 ms moving average (thump), mV; overlap = A conducting while the shunt still\n'
          '    conducts (ms); pin = DRV135 output-pin peak (mA). Worst over the phases run (phase = programme phase at the\n'
          '    connection).')
    by = {}
    for r in rows:
        if isinstance(r, SimError):
            print('    run failed:', str(r)[:200]); continue
        by.setdefault((r['var'], r['fix'], r['model'], r['prog']), []).append(r)
    for k in sorted(by, key=lambda k: (k[0], str(k[1]), k[2], k[3])):
        rr = by[k]
        w = max(rr, key=lambda r: r['pk_after'])
        print(f"  {k[0]}{'' if k[1] is None else ' ' + k[1]:7s} {k[2]:5s} {k[3]:6s} ({len(rr)} phases): connected "
              f"{w['trc'] * 1e3:6.2f} ms after Q1, overlap {max(r['ov'] for r in rr) * 1e3:6.3f} ms, pin "
              f"{max(r['ipin'] for r in rr) * 1e3:5.1f} mA | after: pk diff {w['pk_after'] * 1e3:8.2f} CM {w['cm_after'] * 1e3:7.2f}"
              f" LF diff {max(r['lf_after'] for r in rr) * 1e3:7.2f} LF CM {max(r['lfcm_after'] for r in rr) * 1e3:6.2f} "
              f"(worst phase {w['ph_ev']:.0f})")
    print()


def unmute(nets=(('c2', 'fixi'), ('c2', None), ('c3', 'fixi'), ('built', None))):
    jobs = []
    for var, fix in nets:
        for prog in ('1k10', '1k20', '50_10', '50_20'):
            for ph in (PHASES if prog.endswith('20') else (0, 180)):
                jobs.append(dict(var=var, fix=fix, prog=prog, phase=ph, model='beh0'))
        if var == 'c2':
            for prog in ('pink0', 'pink10'):
                jobs.append(dict(var=var, fix=fix, prog=prog, phase=0, model='beh0'))
            if fix == 'fixi':
                for prog in ('1k20', '50_20'):
                    for ph in (0, 120, 240):
                        jobs.append(dict(var=var, fix=fix, prog=prog, phase=ph, model='bds0'))
    return pool(_unmute_job, jobs)


# ================================================================ (f) muting with programme: the order of A and the shunt
oc.PM.setdefault('TLP4176A_FAST', dict(oc.PM['TLP4176A'], toff=(0.15e-3, 0.15e-3),
                                       src='HYPOTHETICAL fast B: closes (dark) in 0.15 ms (no minimum published)'))
ML_PARTS['c3f'] = ('AQW212S', 'TLP4176A_FAST')


def _mute_job(job):
    """a replayed fault while playing: the order of A opening and the shunt closing, the overlap's pin current and the
    jack while the line is being muted (the deviation from the playing reference until 10 ms after RAIL_OK falls)"""
    j = dict(model='beh0', rl=10e3, vth=0.8, fix='fixi', kc=(0.4, 'typ'), c='cold', cB='typ', part_b=None)
    j.update(job)
    var, ev = j['var'], j['ev']
    tones, tr = prog_tones(j['prog'], j['phase'])
    f = tones[0][1]
    t0 = t_ev(f) - oc.PRE
    z = oc.bus_event(ev)
    tev = t0 + oc.PRE
    tstop = tev + (0.03 if ev.startswith('crow') else 0.035)
    pa, T = _corner(j['c'])
    coils = coils_for(var, j['kc']) if var in ('built', 'opt1', 'c2') else None
    txt, ic, names = assemble(var, j['model'], oc.bus_pwl(ev, t0=t0), fix=j['fix'], tones=tones, tr=tr, rl=j['rl'],
                              corner=pa, T=T, corner_b=j['cB'], coils=coils, vth=j['vth'], part_b=j['part_b'])
    d = run(txt, f"mute_{ev}_{var}_{j['prog']}_{j['phase']}", tstop, _pvecs(var, names), tstep=10e-6, tmax=10e-6, ic=ic)
    t = d['t']
    st = _bstate(d, var)
    trok = oc.cross(t, d['rail_ok'], 0, after=tev - 1e-4, rising=False)
    r = dict(j)
    r['trok'] = trok - tev
    a_open = oc.cross(t, st['A'].astype(float), 0.5, after=trok, rising=False)
    s_cl = oc.cross(t, st['S'].astype(float), 0.5, after=trok, rising=True)
    r['a_open'] = None if a_open is None else a_open - trok
    r['s_closed'] = None if s_cl is None else s_cl - trok
    dt = np.append(np.diff(t), 0)
    w = (t >= trok) & (t <= trok + 0.01)
    r['ov'] = float(np.sum(dt[w & st['A'] & st['S']]))
    ip = np.maximum(np.abs(d['i(vpop)']), np.abs(d['i(vpon)']))
    r['ipin'] = float(np.max(ip[w]))
    r['ph_ev'] = (360 * f * trok + j['phase']) % 360
    return r


def mute_prog():
    jobs = []
    for ev in ('crow_n', 'crow_p', 'off_pfirst', 'off_nfirst'):
        for prog in ('1k20', '50_20'):
            for ph in (0, 120, 240):
                jobs.append(dict(var='c3', ev=ev, prog=prog, phase=ph, c='cold', cB='typ'))
                jobs.append(dict(var='c3', ev=ev, prog=prog, phase=ph, c='cold', cB='typ', part_b='c3f'))
                jobs.append(dict(var='c2', ev=ev, prog=prog, phase=ph, c='cold', kc=(0.4, 'typ')))
    return pool(_mute_job, jobs)


def print_mute(rows):
    print('=== (f) MUTING WITH PROGRAMME PRESENT (a replayed fault while playing +20 dBu at 1 kHz / 50 Hz, 3 phases each): the\n'
          '    order of A opening and the shunt closing, ms after RAIL_OK falls (worst = the latest A, the earliest shunt over\n'
          '    3 phases); overlap (A conducting while the shunt conducts) and the DRV135 pin peak within 10 ms of RAIL_OK.\n'
          '    A = AQW212S at the slow corner (max times x 0 C ESTIMATE: toff 0.27 ms); c3: TLP4176A typ (tON 0.3 ms) and a\n'
          '    HYPOTHETICAL fast B (0.15 ms; no minimum is published); c2: K1 0.4 H typ (the fastest NC). fixi networks, beh0.')
    by = {}
    for r in rows:
        if isinstance(r, SimError):
            print('    run failed:', str(r)[:200]); continue
        by.setdefault((r['ev'], r['var'], r['part_b'], r['prog']), []).append(r)
    for k in sorted(by, key=lambda k: (k[0], k[1], str(k[2]), k[3])):
        rr = by[k]
        lab = k[1] + (' fast-B' if k[2] == 'c3f' else '')
        am = max(r['a_open'] for r in rr if r['a_open'] is not None)
        sm_ = min((r['s_closed'] for r in rr if r['s_closed'] is not None), default=None)
        print(f"  {k[0]:11s} {lab:10s} {k[3]:6s}: RAIL_OK {rr[0]['trok'] * 1e3:6.2f} ms after the event; A open "
              f"{am * 1e3:5.3f} ms (latest), shunt closed {('%.3f' % (sm_ * 1e3)) if sm_ is not None else '  -  '} ms (earliest); "
              f"overlap {max(r['ov'] for r in rr) * 1e3:5.3f} ms; pin {max(r['ipin'] for r in rr) * 1e3:5.1f} mA")
    print()


# ===================================================================================== tip on the decisive rows
def tip_rows():
    jobs = [dict(var=v, fix=f, kc=kc, c=c, ev=ev, model='tip') for ev in ('crow_n', 'crow_p')
            for v, f, kc, c in (('built', None, (1.0, 'typ'), 'typ'), ('built', None, (3.0, 'max'), 'typ'),
                                ('opt1', None, (1.0, 'typ'), 'typ'), ('c1', None, None, 'max'),
                                ('c2', None, (1.0, 'typ'), 'typ'), ('c2', 'fixi', (1.0, 'typ'), 'typ'),
                                ('c2', 'fixii', (1.0, 'typ'), 'typ'), ('c3', None, None, 'max'), ('c3', 'fixi', None, 'max'),
                                ('c3', 'fixii', None, 'max'), ('c3', 'fixi', None, 'cold'))]
    return pool(_event_job, jobs)


def tip_dips():
    jobs = [dict(var=v, fix=f, model='tip', ms=2, prog=pr, phase=ph, cB=cb, k1=(0.4, 'max'))
            for v, f, cb in (('c3', None, 'max'), ('c3', 'fixi', 'max'), ('c3', 'fixii', 'max'), ('c2', None, 'typ'),
                             ('c2', 'fixi', 'typ'))
            for pr, ph in (('1k20', 0), ('50_20', 0))]
    return dips_prog(jobs)


def _dump(name, rows):
    import pickle
    pickle.dump(rows, open(os.path.join(RAW, f'{PFX}_{name}.pkl'), 'wb'))


if __name__ == '__main__':
    sec = sys.argv[1:]
    t0_ = time.time()
    if 'bbm' in sec:
        rows_ = bbm(); _dump('bbm', rows_); print_bbm(rows_)
    if 'timing' in sec:
        rows_ = timing_dips(); _dump('timing', rows_); print_timing_dips(rows_)
    if 'dips' in sec:
        rows_ = dips_prog(plan_dips()); _dump('dips1', rows_)
        rows2 = dips_prog(plan_dips2(rows_)); _dump('dips2', rows2)
        print_dips_prog(rows_ + rows2, '=== (b) / (c) STAGE B: SHORT -VBUS DIPS (to -12 V) WITH PROGRAMME, 60 s after un-mute (MUTE_T 16.11 V):\n'
                        '    main L, the deck of stage A plus the DRV135 and programme; "after" = the jack minus the no-dip reference\n'
                        '    after the line is connected again for good (A closed and the shunt open / the NO closed), peak and 5 ms\n'
                        '    moving average (thump), mV; "whole" = the same from the dip start (includes the gap itself); gap = time the\n'
                        '    line was not connected; overlap = A conducting while the shunt conducts; pin = DRV135 output-pin peak over\n'
                        '    the event (the reference plays 1-2 mA). PhotoMOS: A typ (fast close); c3 B TLP4176A max (slow open); c2 K1\n'
                        '    0.4 H max (longest NC closure, om_ctrl (3)); BSS138 Vth 0.8 V (shortest delay); 25 C. Phases: the original\n'
                        '    networks 6 at the dips 0.3-4 ms (+20 dBu), the fixed ones 3, as built / c1 and the other dips 1; bds0 (c2 /\n'
                        '    c3) and +10 dBu (the original networks) at the worst +20 dBu phase.')
    if 'crowbar' in sec:
        rows_ = crowbar(); _dump('crowbar', rows_)
        print_events(rows_, '=== (e) THE ONE-RAIL CROWBAR ON THE REAL BUS (om_ctrl.bus_pwl: the full PSU + cable + console model, as\n'
                     '    om_ctrl (5)), every map, no programme, 60 s after un-mute; component-level control; G6K corners for K1\n'
                     '    (L / mechanics; ESTIMATES), PhotoMOS typ / max (25 C) / cold (max times at the 0 C ESTIMATE). Jack = change\n'
                     '    from the playing value over 60 ms (10K + 100 pF per leg); "end" = standing |leg| at 60 ms.')
    if 'fixii_short' in sec:
        jobs = [(v, 'fixii', rail, ms_, start, 0.8) for v in ('c3', 'c2') for start in ('b', 'a') for rail in ('n', 'p')
                for ms_ in (0.03, 0.05, 0.07, 0.1, 0.15, 0.2)]
        rows_ = pool(_timing_job, jobs); _dump('fixii_short', rows_)
        print('=== (c) fix (ii): the shortest dips (a partial discharge of C57 re-arms the timer for less than 2.65 s), and the\n'
              '    un-mute after that short re-arm with the bbm network as om_ssr drew it (C_g 1 uF / R_g 100K still partly charged).')
        print_timing_dips(rows_)
    if 'fixboth' in sec:
        import pickle
        pk_ = os.path.join(RAW, f'{PFX}_fixboth_timing.pkl')
        if os.path.exists(pk_):       # stage A of this section already ran (its print failed on the net order: re-printed)
            rows_ = pickle.load(open(pk_, 'rb'))
        else:
            jobs = [(v, f, rail, ms_, start, 0.8) for v in ('c3', 'c2') for f in ('fixboth', 'fixisi') for start in ('b', 'a')
                    for rail in ('n',) for ms_ in (0.03, 0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 4)]
            rows_ = pool(_timing_job, jobs); _dump('fixboth_timing', rows_)
        print('=== (c) fix (i) with a silicon reset diode ("fixisi") and fixes (i) + (ii) together ("fixboth"): stage A timing at\n'
              '    the shortest dips (as the stage A table above; Vth 0.8 V).')
        print_timing_dips(rows_)
        jobs = [dict(var=v, fix=f, model='beh0', ms=ms_, prog=pr, phase=ph, cB=cb, k1=(0.4, 'max'))
                for v, cb in (('c3', 'max'), ('c2', 'typ')) for f in ('fixboth',) for ms_ in (0.1, 2)
                for pr in ('1k20', '50_20') for ph in (0, 120, 240)]
        rows_ = dips_prog(jobs); _dump('fixboth_dips', rows_)
        print_dips_prog(rows_, '=== (c) fixes (i) + (ii) together with programme (stage B as above; 3 phases).')
        jobs = [dict(var=v, fix='fixboth', kc=kc, c=c, ev=ev, model=m) for ev in ('crow_n', 'crow_p') for m in ('beh0', 'bds0')
                for v, kc, c in (('c3', None, 'max'), ('c3', None, 'cold'), ('c2', (0.4, 'max'), 'max'), ('c2', (3.0, 'max'), 'cold'))]
        rows_ = pool(_event_job, jobs); _dump('fixboth_crow', rows_)
        print_events(rows_, '=== (e) fixes (i) + (ii) together: the crowbar rows (as (e)).')
    if 'crowbar2' in sec:
        jobs = [dict(var=v, fix='fixii', kc=kc, c=c, ev=ev, model=m) for ev in ('crow_n', 'crow_p') for m in ('beh0', 'bds0')
                for v, kc, c in [('built', kc, 'typ') for kc in K_CORNERS] + [('opt1', kc, 'typ') for kc in K_CORNERS]
                + [('c1', None, c) for c in ('typ', 'max', 'cold')]]
        rows_ = pool(_event_job, jobs); _dump('crowbar2', rows_)
        print_events(rows_, '=== (e) continued: fix (ii) alone (Q3 empties C57 on any RAIL_OK low, so Q1 is not re-driven) on the\n'
                     '    maps without a bbm network: as built, option 1, c1. As (e) above.')
    if 'slow' in sec:
        rows_ = c2_events(); _dump('slow', rows_)
        print_events(rows_, '=== (d) c2 (and c3 fixi, as built for reference): MAINS-OFF BOTH ORDERS AND ONE LRS STOPPING on the real\n'
                     '    bus (om_ctrl (5)), no programme, 60 s after un-mute; jack change over 300 ms (mV).')
    if 'powerup' in sec:
        rows_ = powerup(); _dump('powerup', rows_); print_powerup(rows_)
    if 'unmute' in sec:
        rows_ = unmute(); _dump('unmute', rows_); print_unmute(rows_)
    if 'mute' in sec:
        rows_ = mute_prog(); _dump('mute', rows_); print_mute(rows_)
    if 'tip' in sec:
        rows_ = tip_rows(); _dump('tipcrow', rows_)
        print_events(rows_, '=== (e) tip: the crowbar rows with TI\'s DRV134 macro patched (tipatch.py); as (e) above.')
        rows_ = tip_dips(); _dump('tipdips', rows_)
        print_dips_prog(rows_, '=== (b) tip: a 2 ms -VBUS dip with programme, 60 s after un-mute, as stage B (one phase).')
    if 'fixii_timing' in sec:
        rows_ = timing_dips(nets=[('c2', 'fixii'), ('c3', 'fixii')]); _dump('timing_fixii', rows_); print_timing_dips(rows_)
    print(f'[{" ".join(sec)}] rejected runs: {len(REJECTED)} {REJECTED}; passed after a retry: {len(RETRIED)} {RETRIED}; '
          f'wall {time.time() - t0_:.0f} s')
