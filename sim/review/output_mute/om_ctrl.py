"""Output mute without relays in the signal path (docs/proposals/output_mute_proposal.md), round 3, item "ctrl": one
common, validated control-level basis for every option's power events.

Run:  cd sim/review/output_mute && python3 om_ctrl.py [SECTION ...]  > om_ctrl.out
      SECTION = valid (1), relay (2), dip (3), bus (5: full-model runs, cached), pm (4), timing (6); none = all.
      Raw files: raw/om_ctrl_<tag>_<pid>.*, deleted after reading; the bus cache: raw/om_ctrl_bus/<event>.npz (small).
      At most OM_CTRL_JOBS ngspice processes at once (default 2).

WHAT A DEPENDENT DECK IMPORTS (cwd = sim/review/output_mute; nothing here writes outside raw/):
  import om_ctrl as oc
  oc.MODELS                       .model / .subckt cards the blocks below need (DZ62, D1N4148, Q3904, CMP; from
                                  sim/mute.cir; CMP gained an isnk parameter); include once per deck.
  oc.control(bp='vbusp', bn='vbusn', coils=..., isnk='16m', master=True)
                                  the as-built mute control at component level (values from boards/master/master.net,
                                  reference designators in the text), fed from the master bus nodes bp / bn (+VBUS /
                                  -VBUS after D1 / D2). Nodes it defines (all lower case, volts, ground = 0 = GNDA = GNDD):
                                    vlp / vln    +VL / -VL (R7 / R8 10R + C7 / C8 47u + 3 x 100n)
                                    vref6        D7 BZT52C6V2 via R49 4K7 from +VBUS
                                    sense_p, sense_n, sense_ref   the RAIL_OK dividers (R50 / R51, R52 / R53, R238 / R239)
                                    rail_ok      U10A / U10B (LM393B) wired-AND, R54 10K to +VL; low = about -VL + V_OL
                                    mute_t       C57 2.2u film; R55 2M2 from RAIL_OK; D8 + R56 4K7 discharge into RAIL_OK;
                                                 D9 clamp at -0.6 V
                                    mute_go      U11A (MUTE_T vs VREF6), R57 22M hysteresis, R58 4K7 pull-up
                                    rly_b        R59 4K7 from MUTE_GO, R240 4K7 to GNDD, D11 clamp, D10 + R60 4K7 to RAIL_OK
                                    rly_drv      Q1 MMBT3904 collector (the coils' low side)
                                    vap / van, vpp / vpn, vmp / vmn   (master=True) +/-VA (R1 / R2 1R + C1 / C2 470u, 154 mA),
                                                 +/-VP (R3 / R4 2R2 + C3 / C4 1000u, 22 mA idle), +/-VM (10R + 47u, 40 mA)
                                  coils: an int n (n G6K relays at oc.g6k() defaults, named XK1..XKn), a list of dicts (each
                                  passed to g6k(); 'name' sets the instance), or 0 / [] for none: a dependent deck then hangs
                                  its own load on rly_drv (PhotoMOS LED strings from +VBUS: a resistor string from bp to
                                  rly_drv) or on mute_go / rail_ok. Q1 sinks whatever is on rly_drv; nothing else changes.
                                  Each relay's contact pins are <inst>_coma, _noa, _nca, _comb, _nob, _ncb (free nodes the
                                  deck connects or leaves; 1 pF + 1 Gohm each to ground keep them defined) and its states
                                  <inst>_sno / <inst>_snc (V: 1 = contact closed, 0 = open, bounce included).
  oc.g6k(name, L=1.0, T=25, mech='typ', corner='mean', bounce=0, ttr=0.3, commit=1, diode=True, ron=0.05)
                                  -> (subckt_text, instance_line) for one G6K-2F-Y DC12 with its 560R from +VBUS and the
                                  1N4148 across the coil alone (as wired: R46 / D4 for K1, ...). See G6K MODEL below.
  oc.photomos(name, part, ...)    -> subckt text of a PhotoMOS element (section (4) below).
  oc.bus_event(name)              -> dict of numpy arrays t, cbp, cbn (the master bus +/-VBUS for a named event, from the
                                  cache; runs the full model if missing). oc.bus_pwl(name, t0) -> two PWL voltage-source
                                  cards ('VBUSP vbusp 0 PWL(...)' / 'VBUSN ...') starting at deck time t0, with the event
                                  at oc.EVENTS[name]['t_ev'] mapped to t0 + oc.PRE (PRE = 5 ms of steady bus first).
                                  oc.EVENTS lists every event; oc.dip_pwl(rail, level, ms, t0) gives the ideal dips of (3).
  oc.run(text, tag, tstop, vecs)  one ngspice run with the round-3 validity checks (no abort / 'Timestep too small' /
                                  'singular matrix' / 'doAnalyses' message, time vector strictly increasing up to tstop,
                                  no 'interp', no 'linearize'); raises SimError and counts the rejection in oc.REJECTED.
  oc.state(mute_t)                the steady control state for a given MUTE_T (.ic text); oc.MT_60S, oc.MT_100MS: MUTE_T
                                  60 s and 0.1 s after un-mute (how they are found: section (3) header).

G6K MODEL (ESTIMATES except where a datasheet figure is named; Omron G6K catalogue, the copy in the round-2 inmute
scratch, coil table p.1, characteristics p.1, figures p.4-5):
  coil  Rc(T) = 1315 ohm x (1 + 0.00393 (T - 23)) (+/-10 % not swept), L a parameter (not published; 0.4 / 1 / 3 H).
        Thresholds from fig. "Ambient Temperature vs. Must Operate or Must Release Voltage" (p.4, G6K-2G(F/P)-Y), read
        as straight lines from -40 to 70 C: must operate 52.5 -> 76.5 % mean (50 -> 73 min, 55 -> 81 max), must release
        16 -> 26 % mean (14 -> 23 min, 18 -> 29 max), % of 12 V at Rc(T); as currents both are nearly flat over
        temperature (pick-up ~6.0 mA, drop-out ~2.0 mA mean): the voltage figures rise with the coil's resistance.
  magnetic latch s: set when the coil current exceeds the pick-up current, reset below the drop-out current (1 us).
  mechanics: release: NC closes mrel after the drop-out crossing (1.3 typ / 3.0 max ms, the brief's figures; p.5's
        histogram of 50 relays at 23 C, no coil diode, shows 1.2-1.8 ms for operate and release), the NO opens ttr
        (0.3 ms, an ESTIMATE of the armature transit) before that. Operate: NO closes mop after the pick-up crossing,
        the NC opens ttr before; mop = min(mrel, datasheet operate time - the coil's own rise to pick-up), so that at
        rated voltage without the diode the operate time is 1.5 ms (typ, p.5 histogram centre) / 3.0 ms (max, p.1)
        (not possible for L = 3 H: its rise alone takes 2.5 ms (mean pick-up) / 3.7 ms (80 %); flagged, mop = 0.4 ms);
        the transit is at most half the mechanics.
  commit = 1 (default): once the current crosses a threshold the transfer completes even if the coil recovers
        meanwhile (conservative for a shunt contact); commit = 0: a recovery past the other threshold before the
        leaving contact moves cancels it.
  bounce: after each closure the closing contact opens three times inside tb (closed 0-12 %, open 12-30 %, closed
        30-50 %, open 50-62 %, closed 62-80 %, open 80-99 % of tb, closed from tb on; datasheet 3 ms max, p.5's
        histogram 0.2-0.6 ms operate / 0.4-0.85 ms release bounce): tb = 0 or 3 ms.
  contacts: G = s / ron + 1 nS (ron 0.05 ohm; 0.1 ohm max initial, p.1) with 1 pF.

PHOTOMOS MODEL (section (4)): photomos(name, part, corner, T, IF) -> subckt PM_<name> (la lk o1 o2), parts AQW212S,
  TLP4176A, AQY412S (form B), AQV252G3S, AQY212G3HS, TLP3555A; include oc.PM_MODELS once. LED VF 1.14 V at 5 mA. A lit /
  dark latch (the operate / turn-off currents), a timer at 1 / ton(IF(t), T) or 1 / toff(T), then a 20 us edge of a
  log-linear conductance (1 nS .. 1 / Ron), placed so that the datasheet test circuit (Panasonic 10 V / 100R, Toshiba 20 V
  / 200R, IF 5 mA) reaches its 10 % / 90 % point at the datasheet time (pm_check()). Coff linear (0 V value).
  pm_times(part, IF, T, corner) gives the times; pm_thresholds(part, T, corner) the currents; pm_track(t, IF, part,
  corner, T, IFn, start_lit) runs the element's state machine on a sampled LED current (the PhotoMOS rows of (6)).
  ROUND 4 (the default since item pmfix, 2026-11-13; om_pmfix.py): one threshold model for the element and the tracker,
  thresholds and times moving with T in every corner (datasheet figures, read in section (4)), corners typ / max (slow)
  / min (fast) / fon (fast-on bound: the lowest operate current the datasheets allow; repair pass). The element's
  latch switches exactly at the two currents (latch_centres()) and the tracker integrates the element's output edge
  (repair pass), so both agree also within 0.1 % of a threshold and when the light changes during the edge. ROUND 3
  (env OM_PM_LEGACY=1, or set_pm_legacy(True) before decks are built): the round-3 model exactly, for re-making the
  round-3 .out files (om_pmfix.out shows it reproduces their rows).
BUS (section (5)): EVENTS (crowbars, mains-off +V / -V first / together, one LRS stopping, +V SMPS sags aimed at 13.8 /
  14.0 / 14.3 / 14.6 V for 20 / 50 / 100 ms, J1 conductor open 2-50 ms, 2 s ramp, one rail 10 / 100 / 300 ms late),
  each run once in om_rails.py's full PSU + cable + console deck (bus(); _full_text() adds the J1 re-close) and cached;
  bus_pwl() replays it. reduced(name, model) = PWL bus + control() + the main-L DUT (dut_text(model): om_rails.dut()
  with om_rails.drvtext(model), models beh0 / beh3 / bds0 / bdm0 / tip) -> (data, t_event, relay names); the replay
  reproduces crow_realbus.log's -V crowbar first moves (beh0 1.98 ms, bds0 3.45 ms) within 0.01 ms.
RESULTS: om_ctrl.out. The one that changes the proposal: after a -V crowbar the as-built control re-drives Q1 from
  ~0.7 ms to ~8.9 ms (-VL collapses with -VBUS through R8 / C8, so RAIL_OK's low level rises and D10 + R60 can no longer
  hold RLY_B below V_BE while MUTE_GO is still high; MUTE_GO falls only when C57 has discharged into the now shallow
  RAIL_OK). Everything hung on RLY_DRV (G6Ks, PhotoMOS LED strings) is re-energised in that window.
"""
import os, re, sys, math, time, json, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
RAW = os.path.join(HERE, 'raw'); os.makedirs(RAW, exist_ok=True)
BUSDIR = os.path.join(RAW, 'om_ctrl_bus')
JOBS = int(os.environ.get('OM_CTRL_JOBS', '2'))
sys.path.insert(0, os.path.join(HERE, '..', 'master'))


# ------------------------------------------------------------------------------------------- values from master.net
def _netvalues():
    import netlib
    comps, pins, nets = netlib.load(os.environ.get('OM_NET') or os.path.join(REPO, 'boards', 'master', 'master.net'))   # the study's netlist is v0.14's
    want = {'R7': '10R', 'R8': '10R', 'R49': '4K7', 'R50': '56K', 'R51': '47K', 'R52': '22K', 'R53': '64K9',
            'R54': '10K', 'R55': '2M2', 'R56': '4K7', 'R57': '22M', 'R58': '4K7', 'R59': '4K7', 'R60': '4K7',
            'R238': '51K', 'R239': '10K', 'R240': '4K7', 'C57': '2.2u film 63V', 'D7': 'BZT52C6V2', 'D8': '1N4148',
            'D9': '1N4148', 'D10': '1N4148', 'D11': '1N4148', 'Q1': 'MMBT3904', 'U10': 'LM393', 'U11': 'LM393',
            'R1': '1R', 'R2': '1R', 'R3': '2R2', 'R4': '2R2', 'C1': '470u 25V', 'C2': '470u 25V', 'C3': '1000u 25V',
            'C4': '1000u 25V', 'C7': '47u 25V', 'C8': '47u 25V',
            'R46': '560R', 'R47': '560R', 'R48': '560R', 'R127': '560R', 'R128': '560R', 'R137': '560R',
            'D4': '1N4148', 'D5': '1N4148', 'D6': '1N4148', 'D20': '1N4148', 'D21': '1N4148', 'D22': '1N4148'}
    for r, v in want.items():
        assert comps[r]['value'] == v, (r, comps[r]['value'], v)
    P = lambda r, p: pins[(r, p)]
    # topology asserts (the deck below is written from these)
    assert [P('U10', k) for k in '12345678'] == ['RAIL_OK', 'VREF6', 'SENSE_P', '-VL', 'SENSE_REF', 'SENSE_N',
                                                 'RAIL_OK', '+VL']
    assert [P('U11', k) for k in '1234'] == ['MUTE_GO', 'VREF6', 'MUTE_T', '-VL'] and P('U11', '8') == '+VL'
    assert (P('R7', '1'), P('R7', '2'), P('R8', '1'), P('R8', '2')) == ('+VBUS', '+VL', '-VBUS', '-VL')
    assert (P('R49', '1'), P('R49', '2'), P('D7', '1'), P('D7', '2')) == ('+VBUS', 'VREF6', 'VREF6', 'GNDD')
    assert (P('R50', '1'), P('R50', '2'), P('R51', '2')) == ('+VBUS', 'SENSE_P', 'GNDD')
    assert (P('R52', '1'), P('R52', '2'), P('R53', '2')) == ('VREF6', 'SENSE_N', '-VBUS')
    assert (P('R238', '1'), P('R238', '2'), P('R239', '2')) == ('VREF6', 'SENSE_REF', 'GNDD')
    assert (P('R54', '1'), P('R54', '2'), P('R55', '1'), P('R55', '2')) == ('+VL', 'RAIL_OK', 'RAIL_OK', 'MUTE_T')
    assert (P('D8', '2'), P('D8', '1'), P('R56', '1'), P('R56', '2')) == ('MUTE_T', 'Net-(D8-K)', 'Net-(D8-K)', 'RAIL_OK')
    assert (P('D9', '1'), P('D9', '2'), P('C57', '1'), P('C57', '2')) == ('MUTE_T', 'GNDD', 'MUTE_T', 'GNDD')
    assert (P('R57', '1'), P('R57', '2'), P('R58', '1'), P('R58', '2')) == ('MUTE_GO', 'MUTE_T', '+VL', 'MUTE_GO')
    assert (P('R59', '1'), P('R59', '2'), P('R240', '1'), P('R240', '2')) == ('MUTE_GO', 'RLY_B', 'RLY_B', 'GNDD')
    assert (P('D10', '2'), P('D10', '1'), P('R60', '1'), P('R60', '2')) == ('RLY_B', 'Net-(D10-K)', 'Net-(D10-K)', 'RAIL_OK')
    assert (P('D11', '1'), P('D11', '2')) == ('RLY_B', 'GNDD')
    assert (P('Q1', '1'), P('Q1', '2'), P('Q1', '3')) == ('RLY_B', 'GNDD', 'RLY_DRV')
    for k, r, d in (('K1', 'R46', 'D4'), ('K2', 'R47', 'D5'), ('K3', 'R48', 'D6'), ('K4', 'R127', 'D20'),
                    ('K5', 'R128', 'D21'), ('K6', 'R137', 'D22')):
        top = P(k, '1')
        assert P(r, '1') == '+VBUS' and P(r, '2') == top and P(d, '1') == top and P(d, '2') == 'RLY_DRV' \
            and P(k, '8') == 'RLY_DRV', k          # 560R from +VBUS, the 1N4148 across the coil alone
    caps_vl = sorted(comps[r]['value'] for r, p in nets['+VL'] if r.startswith('C'))
    caps_vln = sorted(comps[r]['value'] for r, p in nets['-VL'] if r.startswith('C'))
    assert caps_vl == ['100n', '100n', '100n', '47u 25V'] and caps_vln == caps_vl
    return True


NET_OK = _netvalues()

# ------------------------------------------------------------------------------- device models (sim/mute.cir v5)
MODELS = """* om_ctrl.MODELS: device models as sim/mute.cir v5 (BZT52C6V2, 1N4148, MMBT3904, LM393 open-collector model)
.model DZ62 D(BV=6.2 IBV=5m IS=1e-14 RS=10)
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100)
.model Q3904 NPN(IS=6.734f XTI=3 EG=1.11 VAF=74.03 BF=416.4 NE=1.259 ISE=6.734f IKF=66.78m XTB=1.5 BR=.7371
+ NC=2 ISC=0 IKR=0 RC=1 CJC=3.638p MJC=.3085 VJC=.75 FC=.5 CJE=4.493p MJE=.2593 VJE=.75 TR=239.5n TF=301.2p ITF=.4 VTF=4 XTF=2 RB=10)
.subckt CMP inp inn out vp vn isnk=16m
* sim/mute.cir's LM393: sinks when inn > inp, only with > 2 V across the supply pins; isnk 16m typ (mute.cir), 6m min
B1 out vn I = 0.25*(1+tanh(1e3*(V(inn)-V(inp))))*(1+tanh(5*(V(vp)-V(vn)-2)))*{isnk}*tanh((V(out)-V(vn))/0.8)
COUT out 0 10p
.ends
"""


def sm(x, w):
    return f'0.5*(1+tanh(({x})/({w})))'


# --------------------------------------------------------------------------------------------------------- G6K model
G6K_RC = 1315.0          # ohm at 23 C (coil table, p.1)
G6K_ALPHA = 0.00393      # copper
TTR = 0.3                # ms, NO -> NC transit (ESTIMATE)
MECH = {'typ': 1.3, 'max': 3.0}           # ms, release mechanics after the drop-out crossing (brief; p.1 max)
OPT_DS = {'typ': 1.5, 'max': 3.0}         # ms, operate time at rated voltage, no diode (p.5 histogram centre; p.1 max)
_PU = {'mean': (52.5, 76.5), 'min': (50.0, 73.0), 'max': (55.0, 81.0)}    # % of rated V at -40 / 70 C (p.4)
_DO = {'mean': (16.0, 26.0), 'min': (14.0, 23.0), 'max': (18.0, 29.0)}


def g6k_numbers(L=1.0, T=25.0, mech='typ', corner='mean', ttr=TTR, ido_pct=None, ipu_pct=None):
    """the numbers behind one G6K variant: Rc, pick-up / drop-out currents (A), mop / mrel (ms) and flags"""
    rc = G6K_RC * (1 + G6K_ALPHA * (T - 23))
    lin = lambda ab: ab[0] + (ab[1] - ab[0]) * (T + 40) / 110.0
    pu = ipu_pct if ipu_pct is not None else lin(_PU[corner])
    do = ido_pct if ido_pct is not None else lin(_DO[corner])
    ipu, ido = pu / 100 * 12 / rc, do / 100 * 12 / rc
    mrel = MECH[mech] if isinstance(mech, str) else float(mech)
    key = mech if isinstance(mech, str) else ('max' if mrel > 2 else 'typ')
    tau = L / G6K_RC * 1e3                                   # ms at 23 C, rated voltage, no series R
    # the datasheet's operate time is at 23 C: typ with the mean pick-up there (66.3 %), max with the guaranteed 80 %
    pu23 = (_PU['mean'][0] + (_PU['mean'][1] - _PU['mean'][0]) * 63 / 110.0) if key == 'typ' else 80.0
    te = tau * math.log(1 / (1 - pu23 / 100))
    mop_raw = OPT_DS[key] - te
    mop = min(mrel, max(0.4, mop_raw))
    return dict(rc=rc, ipu=ipu, ido=ido, pu_pct=pu, do_pct=do, mrel=mrel, mop=mop, te=te, ttr=ttr,
                ttr_op=min(ttr, mop / 2), ttr_rel=min(ttr, mrel / 2), op_ok=mop_raw >= 0.4, i0=16.9 / (560 + rc))


def g6k(name, L=1.0, T=25.0, mech='typ', corner='mean', bounce=0.0, ttr=TTR, commit=1, diode=True, ron=0.05,
        ido_pct=None, ipu_pct=None, top='vbusp', drv='rly_drv', rser=560):
    """one G6K-2F-Y DC12 with its 560R from +VBUS (top) and the 1N4148 across the coil alone (as R46 / D4 ... R137 /
    D22 in master.net); returns (subckt text, instance line). bounce in ms. Contacts: <name>_coma/_noa/_nca and
    _comb/_nob/_ncb; states <name>_sno / <name>_snc (1 = closed)."""
    n = g6k_numbers(L, T, mech, corner, ttr, ido_pct, ipu_pct)
    mop, mrel = n['mop'], n['mrel']
    tro, trr = n['ttr_op'], n['ttr_rel']          # the leaving contact moves this much before the arriving one
    i = f"(V(cp,m)/{n['rc']:.3f})"
    up, dn = sm(f"{i}-{n['ipu']:.6e}", f"{0.01 * n['ipu']:.3e}"), sm(f"{n['ido']:.6e}-{i}", f"{0.01 * n['ido']:.3e}")
    if commit:
        runr = f"V(p)*max(1-V(s),{sm('V(tr)-0.01', '0.001')})"
        resr = sm('0.3-V(p)', '0.03')
        runo = f"(1-V(p))*max(V(s),{sm('V(to)-0.01', '0.001')})"
        reso = sm('V(p)-0.7', '0.03')
    else:
        runr = f"V(p)*max(1-V(s),{sm(f'V(tr)-{mrel - trr}', '0.005')})"
        resr = f"max({sm('0.3-V(p)', '0.03')},V(s)*(1-{sm(f'V(tr)-{mrel - trr}', '0.005')}))"
        runo = f"(1-V(p))*max(V(s),{sm(f'V(to)-{mop - tro}', '0.005')})"
        reso = f"max({sm('V(p)-0.7', '0.03')},(1-V(s))*(1-{sm(f'V(to)-{mop - tro}', '0.005')}))"

    def bnc(x):
        if bounce <= 0:
            return '1'
        tb = float(bounce)
        f = [(0, 1), (.12, 1), (.13, 0), (.30, 0), (.31, 1), (.50, 1), (.51, 0), (.62, 0), (.63, 1), (.80, 1),
             (.81, 0), (.99, 0), (1.0, 1)]
        return f"pwl(min(max({x},0),{tb}),{','.join(f'{a * tb:.4f},{b}' for a, b in f)})"

    sub = f"""* G6K-2F-Y DC12 '{name}': L {L} H, {T} C, Rc {n['rc']:.0f} ohm, pick-up {n['ipu'] * 1e3:.3f} mA ({n['pu_pct']:.1f} %),
* drop-out {n['ido'] * 1e3:.3f} mA ({n['do_pct']:.1f} %), operate mech {mop:.2f} ms{'' if n['op_ok'] else ' (FLAG: L too large for p.1 operate time)'},
* release mech {mrel:.2f} ms, transit {ttr} ms, bounce {bounce} ms, commit {commit}, diode {'yes' if diode else 'NO'}
.subckt G6K_{name} top drv coma noa nca comb nob ncb sno snc
R560 top cp {rser}
RW cp m {n['rc']:.3f}
LW m drv {L}
{'DF drv cp D1N4148' if diode else 'RNOD drv cp 100k'}
Bs 0 s I=1m*({up}+(1-{up})*(1-{dn})*{sm('V(s)-0.5', '0.05')}-V(s))
Cs s 0 1n
Btr 0 tr I=1u*{runr}*{sm('100-V(tr)', '0.2')}-1m*V(tr)*{resr}
Ctr tr 0 1n
Rtr tr 0 1e9
Bto 0 to I=1u*{runo}*{sm('100-V(to)', '0.2')}-1m*V(to)*{reso}
Cto to 0 1n
Rto to 0 1e9
Bp 0 p I=1m*({sm(f'V(to)-{mop}', '0.002')}*(1-V(p))-{sm(f'V(tr)-{mrel}', '0.002')}*V(p)+(1-{sm(f'V(to)-{mop}', '0.002')})*(1-{sm(f'V(tr)-{mrel}', '0.002')})*({sm('V(p)-0.5', '0.05')}-V(p)))
Cp p 0 1n
Bt0 0 tp0 I=1u*{sm('0.5-V(p)', '0.05')}*{sm('100-V(tp0)', '0.2')}-1m*V(tp0)*{sm('V(p)-0.7', '0.03')}
Ct0 tp0 0 1n
Rt0 tp0 0 1e9
Bt1 0 tp1 I=1u*{sm('V(p)-0.5', '0.05')}*{sm('100-V(tp1)', '0.2')}-1m*V(tp1)*{sm('0.3-V(p)', '0.03')}
Ct1 tp1 0 1n
Rt1 tp1 0 1e9
Bsno sno 0 V={sm('V(p)-0.5', '0.02')}*(1-{sm(f'V(tr)-{mrel - trr}', '0.002')})*{bnc('V(tp1)')}
Bsnc snc 0 V={sm('0.5-V(p)', '0.02')}*(1-{sm(f'V(to)-{mop - tro}', '0.002')})*{bnc('V(tp0)')}
BNOA coma noa I=V(coma,noa)*({1 / ron}*V(sno)+1n)
BNCA coma nca I=V(coma,nca)*({1 / ron}*V(snc)+1n)
BNOB comb nob I=V(comb,nob)*({1 / ron}*V(sno)+1n)
BNCB comb ncb I=V(comb,ncb)*({1 / ron}*V(snc)+1n)
CNOA coma noa 1p
CNCA coma nca 1p
CNOB comb nob 1p
CNCB comb ncb 1p
.ends
"""
    pins = ' '.join(f'{name}_{s}' for s in ('coma', 'noa', 'nca', 'comb', 'nob', 'ncb', 'sno', 'snc'))
    inst = f"X{name} {top} {drv} {pins} G6K_{name}\n" + ''.join(
        f"C{name}{s} {name}_{s} 0 1p\nR{name}{s} {name}_{s} 0 1e9\n" for s in ('coma', 'noa', 'nca', 'comb', 'nob', 'ncb'))
    return sub, inst


def g6k_ic(name, energised):
    """.ic entries for one relay instance: at rest for a long time, or energised for a long time"""
    x = f'x{name.lower()}'
    if energised:
        return f'v({x}.s)=1 v({x}.p)=1 v({x}.tp1)=100 v({x}.tp0)=0 v({x}.tr)=0 v({x}.to)=0'
    return f'v({x}.s)=0 v({x}.p)=0 v({x}.tp0)=100 v({x}.tp1)=0 v({x}.tr)=0 v({x}.to)=0'


# ------------------------------------------------------------------------------------------------------ control()
IVLG, IVLL = '12m', '0.8m'     # other +VL loads to GNDD (power / AFL LEDs, U11B, pull-ups) and rail to rail (U22): ESTIMATE


def control(bp='vbusp', bn='vbusn', coils=6, isnk='16m', master=True, ivlg=IVLG, ivll=IVLL):
    """the as-built mute control (master.net), fed from bp / bn; returns (netlist text, list of relay instance names)"""
    t = f"""* ==== om_ctrl.control(): mute control as built (boards/master/master.net), bus {bp} / {bn}
* logic rails: R7 / R8 10R, C7 / C8 47u, C55 C58 C121 / C56 C59 C122 100n
R7 {bp} vlp 10
C7 vlp 0 47u
C7H vlp 0 300n
R8 {bn} vln 10
C8 vln 0 47u
C8H vln 0 300n
* other VL loads (ESTIMATE, spec section 27: VL 17 mA in all): +VL -> GNDD {ivlg}, rail to rail {ivll}; U10, U11 0.4 mA each
BVLG vlp 0 I={ivlg}*{sm('V(vlp)-2', '0.5')}
BVLL vlp vln I={ivll}*{sm('V(vlp)-V(vln)-2', '0.5')}
BIQ vlp vln I=0.8m*{sm('V(vlp)-V(vln)-2', '0.5')}
* reference D7 BZT52C6V2 from +VBUS via R49 4K7
R49 {bp} vref6 4.7k
D7 0 vref6 DZ62
* rail sense: R50 56K / R51 47K (+V), R52 22K (VREF6) / R53 64K9 (-VBUS), R238 51K / R239 10K (SENSE_REF)
R50 {bp} sense_p 56k
R51 sense_p 0 47k
R52 vref6 sense_n 22k
R53 sense_n {bn} 64.9k
R238 vref6 sense_ref 51k
R239 sense_ref 0 10k
* U10A (+ SENSE_P, - VREF6), U10B (+ SENSE_REF, - SENSE_N): wired-AND on RAIL_OK, R54 10K to +VL
XU10A sense_p vref6 rail_ok vlp vln CMP isnk={isnk}
XU10B sense_ref sense_n rail_ok vlp vln CMP isnk={isnk}
R54 vlp rail_ok 10k
* timer: R55 2M2, C57 2.2u film, D8 + R56 4K7 discharge into RAIL_OK, D9 clamp
R55 rail_ok mute_t 2.2meg
C57 mute_t 0 2.2u
D8 mute_t d8k D1N4148
R56 d8k rail_ok 4.7k
D9 0 mute_t D1N4148
* U11A (+ MUTE_T, - VREF6) -> MUTE_GO, R57 22M hysteresis, R58 4K7 pull-up
XU11A mute_t vref6 mute_go vlp vln CMP isnk={isnk}
R57 mute_go mute_t 22meg
R58 vlp mute_go 4.7k
* driver: R59 4K7, R240 4K7, D11 clamp, D10 + R60 4K7 fast release into RAIL_OK, Q1 MMBT3904
R59 mute_go rly_b 4.7k
R240 rly_b 0 4.7k
D11 0 rly_b D1N4148
D10 rly_b d10k D1N4148
R60 d10k rail_ok 4.7k
Q1 rly_drv rly_b 0 Q3904
"""
    if master:
        t += f"""* master supplies on the bus (as om_rails.py): VA R1 / R2 1R + C1 / C2 470u, 154 mA rail to rail; VP R3 / R4 2R2 +
* C3 / C4 1000u, 22 mA; VM 10R + 47u, 40 mA
R1 {bp} vap 1
C1 vap 0 470u
R2 {bn} van 1
C2 van 0 470u
BRA vap van I=0.154*{sm('V(vap)-V(van)-2.6', '0.5')}
R3 {bp} vpp 2.2
C3 vpp 0 1000u
R4 {bn} vpn 2.2
C4 vpn 0 1000u
BRP vpp vpn I=0.022*{sm('V(vpp)-V(vpn)-2.6', '0.5')}
RVMP {bp} vmp 10
CVMP vmp 0 47u
RVMN {bn} vmn 10
CVMN vmn 0 47u
BRM vmp vmn I=0.04*{sm('V(vmp)-V(vmn)-2.6', '0.5')}
"""
    names, subs = [], []
    if isinstance(coils, int):
        coils = [dict(name=f'K{k + 1}') for k in range(coils)]
    for c in coils or []:
        c = dict(c)
        nm = c.pop('name')
        s, inst = g6k(nm, top=bp, **c)
        subs.append(s); t += inst; names.append(nm)
    return '\n'.join(subs) + t, names


# ------------------------------------------------------------------------------------------------------- running
class SimError(RuntimeError):
    pass


REJECTED = []
BAD = ('aborted', 'timestep too small', 'singular matrix', 'doanalyses', 'run simulation(s) aborted')


def run(text, tag, tstop, vecs, timeout=900, tstep='10u', tmax='10u', ic='', options=''):
    """one transient with the round-3 validity checks; returns {name: array} with 't' first"""
    assert 'interp' not in text.lower() and 'linearize' not in text.lower()
    base = os.path.join(RAW, f'om_ctrl_{tag}_{os.getpid()}')
    out, cir = base + '.txt', base + '.cir'
    deck = f"""* om_ctrl.py {tag}
{MODELS}
{text}
{('.ic ' + ic) if ic else ''}
.options reltol=1e-4 abstol=1e-11 vntol=1e-6 method=gear itl4=200 {options}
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
        REJECTED.append((tag, 'timeout')); raise SimError(f'{tag}: timeout')
    low = log.lower()
    bad = [b for b in BAD if b in low]
    if bad or not os.path.exists(out):
        REJECTED.append((tag, ','.join(bad) or 'no output'))
        for f in (out, cir):
            if os.path.exists(f):
                os.unlink(f)
        raise SimError(f'{tag}: {bad or "no output"}\n' + log[-800:])
    d = np.loadtxt(out, ndmin=2)
    os.unlink(out); os.unlink(cir)
    t = d[:, 0]
    tstop_f = float(_num(tstop))
    dt = np.diff(t)
    if np.any(dt == 0):                       # a repeated print of the same time point (printed digits): keep the last
        keep = np.append(dt != 0, True)
        d, t = d[keep], d[keep, 0]
        dt = np.diff(t)
    if not (np.all(dt > 0) and t[-1] >= tstop_f * (1 - 1e-6) and t[0] == 0.0):
        REJECTED.append((tag, f'time vector ends at {t[-1]:.6g} / not increasing'))
        raise SimError(f'{tag}: bad time vector, ends at {t[-1]}')
    names = ['t'] + [v[2:-1] if v.startswith('v(') else v for v in vecs]
    return {k: d[:, i] for i, k in enumerate(names)}


def _num(s):
    if isinstance(s, (int, float)):
        return s
    m = re.match(r'^([-+0-9.eE]+)\s*([a-zA-Z]*)$', str(s).strip())
    f = {'': 1, 'm': 1e-3, 'u': 1e-6, 'n': 1e-9, 'p': 1e-12, 'k': 1e3, 'meg': 1e6}
    return float(m.group(1)) * f[m.group(2).lower()]


def _call(arg):
    fn, job = arg
    del REJECTED[:]
    try:
        r = fn(job)
    except SimError as e:
        r = SimError(str(e)[:300])
    return r, list(REJECTED)


def pool(fn, jobs, workers=None, allow_fail=False):
    """runs fn(job) for every job in at most JOBS processes; collects the children's rejected runs into REJECTED;
    a failed job raises unless allow_fail (then its result is the SimError)"""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=workers or JOBS) as ex:
        res = list(ex.map(_call, [(fn, j) for j in jobs]))
    out = []
    for r, rej in res:
        REJECTED.extend(rej)
        if isinstance(r, SimError) and not allow_fail:
            raise r
        out.append(r)
    return out


def cross(t, x, level, after=0.0, rising=None):
    """first time x crosses level after 'after' (linear interpolation); rising True / False / None (either)"""
    m = t >= after
    tt, xx = t[m], x[m] - level
    s = np.sign(xx)
    for k in range(1, len(xx)):
        if s[k] != s[k - 1] and s[k - 1] != 0 or (s[k] == 0 and s[k - 1] != 0):
            if rising is None or (rising and xx[k] > xx[k - 1]) or (rising is False and xx[k] < xx[k - 1]):
                f = xx[k - 1] / (xx[k - 1] - xx[k]) if xx[k - 1] != xx[k] else 0
                return float(tt[k - 1] + f * (tt[k] - tt[k - 1]))
    return None


def intervals(t, cond):
    """list of (start, end) where cond is true"""
    out, on = [], None
    for k in range(len(t)):
        if cond[k] and on is None:
            on = t[k]
        if not cond[k] and on is not None:
            out.append((on, t[k])); on = None
    if on is not None:
        out.append((on, None))
    return out


# ================================================================================ (1) validation against sim/mute.cir
VEC_CTRL = ['rail_ok', 'mute_t', 'mute_go', 'rly_b', 'rly_drv', 'vlp', 'vln', 'vref6', 'vbusp', 'vbusn']
MUTECIR = {   # sim/mute.cir v5's own results (run 2026-11-13 from a scratch copy; ngspice 46): its echo lines
    1: dict(close=2.80009), 2: dict(open=3.03389, rails=(14.1193, -14.1193)), 3: dict(open=3.04211, rails=(13.4207, -17)),
    4: dict(open=3.03362, rails=(17, -14.1423)), 5: dict(open=3.00145, reclose=5.77718), 6: dict(close=4.4565, t14=1.64706)}


def mutecir_src(case):
    """sim/mute.cir's rail sources for its cases 1-6 (tr 50 ms; collapse over 200 ms at 3 s; 20 ms dip to +/-12 V)"""
    tr, tp, tn, dip = 0.05, 1e9, 1e9, 0
    if case == 2: tp = tn = 3
    if case == 3: tp = 3
    if case == 4: tn = 3
    if case == 5: dip = 1
    if case == 6: tr = 2
    d = f"(1-{dip}*(5/17)*(time>3)*(time<3.02))"
    return (f"BVP vbusp 0 V=17*min(time/{tr},1)*max(0,min(1,1-(time-{tp})/0.2))*{d}\n"
            f"BVN vbusn 0 V=-17*min(time/{tr},1)*max(0,min(1,1-(time-{tn})/0.2))*{d}\n")


def coil_i(d, name, rc):
    x = f'x{name.lower()}'
    return (d[f'{x}.cp'] - d[f'{x}.m']) / rc


def _valid_job(case):
    txt, names = control(coils=[dict(name=f'K{k + 1}', L=1.0) for k in range(6)])
    ic = ' '.join(g6k_ic(n, False) for n in names)
    tstop = {5: 6.0, 6: 6.0}.get(case, 4.0)
    d = run(mutecir_src(case) + txt, f'valid{case}', tstop, VEC_CTRL + ['xk1.cp', 'xk1.m', 'k1_sno', 'k1_snc'],
            tstep='100u', tmax='100u', ic=ic)
    d['_case'] = case
    return d


def valid(verbose=True):
    """(1): the six sim/mute.cir cases on control(), L = 1 H as mute.cir; asserts the agreement"""
    rc = g6k_numbers(1.0, 25)['rc']
    res = pool(_valid_job, [1, 2, 3, 4, 5, 6])
    rows = []
    for d in res:
        c = d['_case']; t = d['t']; ik = coil_i(d, 'K1', rc)
        r = dict(case=c, glitch=float(np.max(np.abs(ik[t < 1.5]))), close=cross(t, ik, 7.3e-3, rising=True))
        if c in (2, 3, 4, 5):
            r['open'] = cross(t, ik, 0.91e-3, after=2.9, rising=False)
            k = np.searchsorted(t, r['open'])
            r['rails'] = (float(d['vbusp'][k]), float(d['vbusn'][k]))
            r['rok_low'] = cross(t, d['rail_ok'], 0, after=2.9, rising=False)
            r['drv_rel'] = cross(t, d['rly_drv'], 8.5, after=2.9, rising=True)
            r['nc_close'] = cross(t, d['k1_snc'], 0.5, after=2.9, rising=True)
            r['no_open'] = cross(t, d['k1_sno'], 0.5, after=2.9, rising=False)
        if c == 5:
            r['reclose'] = cross(t, ik, 7.3e-3, after=3.03, rising=True)
        if c == 6:
            r['t14'] = cross(t, d['vbusp'], 14, rising=True)
        if c == 1:
            go = cross(t, d['mute_go'], 0, after=1.0, rising=True)
            r['t_go'] = go
            k = np.searchsorted(t, go + 0.1)
            r['mt_100ms'] = float(d['mute_t'][k])
            r['mt_at_go'] = float(np.interp(go, t, d['mute_t']))
            tp = cross(t, d['vbusp'], 13.59, rising=True); tn = cross(t, -d['vbusn'], 14.27, rising=True)
            r['t_both'] = max(tp, tn)
            r['vlp'] = float(d['vlp'][-1]); r['rok_hi'] = float(d['rail_ok'][-1]); r['go_hi'] = float(d['mute_go'][-1])
            r['rly_b'] = float(d['rly_b'][-1]); r['mt_end'] = float(d['mute_t'][-1]); r['vref6'] = float(d['vref6'][-1])
        rows.append(r)
    rows.sort(key=lambda r: r['case'])
    # agreement with sim/mute.cir (same rails, models, 1 H): 10 ms (0.4 %) on the 2.8 s release (+VL's other loads
    # differ: mute.cir 1K per rail, here 12 + 0.8 mA + the comparators), 0.5 ms on the opens
    for r in rows:
        m = MUTECIR[r['case']]
        if 'close' in m and r['case'] in (1, 6):
            assert abs(r['close'] - m['close']) < 10e-3, (r['case'], r['close'], m['close'])
        if 'open' in m:
            assert abs(r['open'] - m['open']) < 0.5e-3, (r['case'], r['open'], m['open'])
        if 'reclose' in m:
            assert abs(r['reclose'] - m['reclose']) < 10e-3, (r['reclose'], m['reclose'])
        assert r['glitch'] < 1e-4
    return rows


def print_valid(rows):
    print('=== (1) control() against sim/mute.cir v5 (its own cases: rails from 0 in 50 ms, collapse 17 -> 0 V over 200 ms '
          'at 3 s,\n    20 ms dip of both rails to +/-12 V at 3 s, 2 s ramp; six coils, L = 1 H, criteria 7.3 mA close / '
          '0.91 mA open as mute.cir).\n    om_ctrl = component-level control (master.net values), sim/mute.cir = its echo '
          'lines (scratch copy run 2026-11-13). Times in s.')
    print(f'{"case":34s} {"om_ctrl":>12s} {"mute.cir":>12s}   other (om_ctrl)')
    lab = {1: 'power-up: coil closes', 2: 'both collapse: coil opens', 3: '+V lost: coil opens', 4: '-V lost: coil opens',
           5: '20 ms dip: coil opens', 6: '2 s ramp: coil closes'}
    for r in rows:
        c = r['case']; m = MUTECIR[c]
        key = 'close' if c in (1, 6) else 'open'
        extra = ''
        if c == 1:
            extra = (f"both rails past threshold at {r['t_both']:.4f} s -> close {r['close'] - r['t_both']:.4f} s later; "
                     f"MUTE_T {r['mt_at_go']:.3f} V at MUTE_GO's rise")
        if c in (2, 3, 4, 5):
            extra = (f"RAIL_OK low {r['rok_low']:.5f}, RLY_DRV released {r['drv_rel']:.5f}, K1 NO open {r['no_open']:.5f}, "
                     f"NC closed {r['nc_close']:.5f}; rails at the coil's open +{r['rails'][0]:.2f} / {r['rails'][1]:.2f} V "
                     f"(mute.cir {m.get('rails', ('-', '-'))[0]} / {m.get('rails', ('-', '-'))[1]})")
        print(f'{lab[c]:34s} {r[key]:12.5f} {m[key]:12.5f}   {extra}')
        if c == 5:
            print(f'{"20 ms dip: coil re-closes":34s} {r["reclose"]:12.5f} {m["reclose"]:12.5f}   (dip ended 3.02 s)')
        if c == 6:
            print(f'{"   (+V reached 14 V)":34s} {r["t14"]:12.5f} {m["t14"]:12.5f}')
    r1 = rows[0]
    ib = (r1['go_hi'] - r1['rly_b']) / 4.7e3 - r1['rly_b'] / 4.7e3
    print(f'steady play state (om_ctrl): +VL {r1["vlp"]:.3f} V, RAIL_OK {r1["rok_hi"]:.3f} V, MUTE_GO {r1["go_hi"]:.3f} V, '
          f'RLY_B {r1["rly_b"]:.3f} V, VREF6 {r1["vref6"]:.3f} V;\n  Q1 base current {ib * 1e3:.2f} mA (R59 in, R240 out) '
          f'for six coils of {6 * 16.9 / (560 + 1325) * 1e3:.1f} mA: forced beta {6 * 16.9 / (560 + 1325) / ib:.0f} '
          f'(spec section 8 says "3.3 mA base current": wrong, see caveats)')
    print(f'worst coil current before 1.5 s: {max(r["glitch"] for r in rows) * 1e6:.3f} uA (mute.cir: 0.001 uA)')
    print()


# ======================================================================================= (2) the G6K timing table
def _relay_job(job):
    T, Ls, mechs = job
    coils = [dict(name=f'K{i}{j}', L=L, T=T, mech=m) for i, L in enumerate(Ls) for j, m in enumerate(mechs)]
    txt, names = control(coils=coils)
    # rails steady; MUTE_T starts 50 mV under VREF6 (operate ~20-30 ms later); at 100 ms -VBUS steps to -12 V for
    # 100 ms (RAIL_OK falls, the coils decay through their 1N4148s)
    src = ("VBP vbusp 0 17\n"
           "VBN vbusn 0 PWL(0 -17 0.1 -17 0.10002 -12 0.2 -12 0.20002 -17)\n")
    ic = f'v(mute_t)=6.15 ' + ' '.join(g6k_ic(n, False) for n in names)
    vecs = VEC_CTRL + [f'{n.lower()}_{s}' for n in names for s in ('sno', 'snc')] + \
        [f'x{n.lower()}.{s}' for n in names for s in ('cp', 'm')]
    d = run(src + txt, f'relay_T{T}', 0.13, vecs, tstep='5u', tmax='5u', ic=ic)
    t = d['t']
    t_drv = cross(t, d['rly_drv'], 8.5, rising=False)
    t_rok = cross(t, d['rail_ok'], 0, after=0.09, rising=False)
    out = []
    for c, n in zip(coils, names):
        g = g6k_numbers(c['L'], T, c['mech'])
        out.append(dict(L=c['L'], T=T, mech=c['mech'], ipu=g['ipu'], ido=g['ido'], mop=g['mop'], op_ok=g['op_ok'],
                        i0=float(coil_i(d, n, g['rc'])[np.searchsorted(t, 0.095)]),
                        nc_open=cross(t, d[f'{n.lower()}_snc'], 0.5, rising=False) - t_drv,
                        no_close=cross(t, d[f'{n.lower()}_sno'], 0.5, rising=True) - t_drv,
                        no_open=cross(t, d[f'{n.lower()}_sno'], 0.5, after=0.09, rising=False) - t_rok,
                        nc_close=cross(t, d[f'{n.lower()}_snc'], 0.5, after=0.09, rising=True) - t_rok,
                        drop=cross(t, coil_i(d, n, g['rc']), g['ido'], after=0.09, rising=False) - t_rok))
    return out


def _ds_job(job):
    """datasheet test circuit: rated 12 V switched straight onto the coil, no diode, no series R, 23 C"""
    L, mech = job
    sub, inst = g6k('KD', L=L, T=23, mech=mech, diode=False, rser=0.001, top='v12', drv='sw')
    src = "VS v12 0 12\nSW1 sw 0 ctl 0 SWM\nVC ctl 0 PWL(0 0 1m 0 1.001m 1 20m 1 20.001m 0)\n.model SWM SW(VT=0.5 VH=0.1 RON=0.01 ROFF=1e9)\n"
    d = run(sub + src + inst, f'ds_{L}_{mech}', 0.03, ['kd_sno', 'kd_snc'], tstep='2u', tmax='2u',
            ic=g6k_ic('KD', False))
    t = d['t']
    return dict(L=L, mech=mech, operate=cross(t, d['kd_sno'], 0.5, rising=True) - 1.001e-3,
                release_nc=cross(t, d['kd_snc'], 0.5, after=0.01, rising=True) - 20.001e-3,
                release_no=cross(t, d['kd_sno'], 0.5, after=0.01, rising=False) - 20.001e-3)


LS = (0.4, 1.0, 3.0)


def relay():
    ds = pool(_ds_job, [(L, m) for L in LS for m in ('typ', 'max')])
    rows = sum(pool(_relay_job, [(T, LS, ('typ', 'max')) for T in (0, 25, 70)]), [])
    for r in ds:
        if r['L'] < 3:
            assert r['operate'] <= OPT_DS[r['mech']] * 1e-3 + 3e-5 and r['release_nc'] <= 3.0e-3 + 3e-5, r
    return ds, rows


def print_relay(ds, rows):
    print('=== (2) G6K-2F-Y DC12 timing (ESTIMATES: L not published; thresholds from the catalogue figure p.4, mean line;\n'
          '    mechanics 1.3 typ / 3.0 max ms after the threshold, NO -> NC transit 0.3 ms; no bounce; commit 1)')
    print('  (a) datasheet test circuit (12 V straight onto the coil, no diode, 23 C; p.1: operate 3 ms max, release 3 ms max;\n'
          '      p.5 histogram 1.2-1.8 ms): operate = 12 V on -> NO closed; release = 12 V off -> NO open / NC closed, ms')
    for r in ds:
        flag = '' if r['L'] < 3 else '   <- FLAG: the coil alone needs 2.5 ms (mean pick-up) / 3.7 ms (80 %) to pick up: L = 3 H ' \
                                     'cannot meet p.1 / p.5 unless the open-armature inductance is lower'
        print(f'      L {r["L"]:.1f} H, mechanics {r["mech"]:3s}: operate {r["operate"] * 1e3:5.2f}, release NO open '
              f'{r["release_no"] * 1e3:5.2f} / NC closed {r["release_nc"] * 1e3:5.2f}{flag}')
    print('  (b) in the circuit (control() on a stiff +/-17 V bus; 560R + 1N4148 across the coil alone). Release: -VBUS stepped to\n'
          '      -12 V, times after RAIL_OK falls (V(rail_ok) < 0). Operate: MUTE_T released 50 mV under VREF6, times after\n'
          '      RLY_DRV is pulled low (< 8.5 V). Coil current before the release, thresholds (mean line at T), ms:')
    print(f'      {"L H":>5s} {"T C":>4s} {"mech":>4s} {"I0 mA":>6s} {"pu mA":>6s} {"do mA":>6s} | {"drop":>5s} {"NO open":>7s} '
          f'{"NC closed":>9s} | {"NC open":>7s} {"NO closed":>9s}')
    for r in sorted(rows, key=lambda r: (r['L'], r['mech'], r['T'])):
        print(f'      {r["L"]:5.1f} {r["T"]:4.0f} {r["mech"]:>4s} {r["i0"] * 1e3:6.2f} {r["ipu"] * 1e3:6.2f} {r["ido"] * 1e3:6.2f} | '
              f'{r["drop"] * 1e3:5.2f} {r["no_open"] * 1e3:7.2f} {r["nc_close"] * 1e3:9.2f} | {r["nc_open"] * 1e3:7.2f} '
              f'{r["no_close"] * 1e3:9.2f}{"" if r["op_ok"] else "  (operate mech floored at 0.4 ms, see (a))"}')
    print()


# ============================================================================================ (3) THE DIP TABLE
DIP_MS = (0.1, 0.2, 0.3, 0.5, 1, 2, 3, 4, 5, 7, 10, 20)
DIP_COILS = [dict(name=f'L{str(L).replace(".", "")}{m}', L=L, mech=m) for L in LS for m in ('typ', 'max')]
T_DIP = 2e-3            # the dip starts 2 ms into each run
EDGE = 20e-6            # dip edges


def thresholds():
    """RAIL_OK's bus thresholds in this model: +VBUS ramped 14 -> 13 V and -VBUS -15 -> -13.5 V over 100 ms each"""
    txt, names = control(coils=0)
    out = {}
    for rail, src in (('p', 'VBP vbusp 0 PWL(0 14 2m 14 102m 13)\nVBN vbusn 0 -17\n'),
                      ('n', 'VBP vbusp 0 17\nVBN vbusn 0 PWL(0 -15 2m -15 102m -13.5)\n')):
        d = run(src + txt, f'thr{rail}', 0.102, ['rail_ok', 'vbusp', 'vbusn'], tstep='20u', tmax='20u')
        tc = cross(d['t'], d['rail_ok'], 0, rising=False)
        out[rail] = float(np.interp(tc, d['t'], d['vbusp' if rail == 'p' else 'vbusn']))
    return out


def steady_mt():
    """MUTE_T long after un-mute (the DC state with every capacitor charged), relays energised"""
    txt, names = control(coils=6)
    d = run('VBP vbusp 0 17\nVBN vbusn 0 -17\n' + txt, 'mt60', 1e-3, ['mute_t', 'mute_go', 'rail_ok'],
            tstep='10u', tmax='10u', ic=' '.join(g6k_ic(n, True) for n in names))
    assert d['mute_go'][-1] > 5 and abs(d['mute_t'][-1] - d['mute_t'][0]) < 1e-3
    return float(d['mute_t'][0])


def dip_src(rail, level, ms, t0=T_DIP, edge=EDGE):
    a, b = t0, t0 + ms * 1e-3
    if rail == 'p':
        return (f'VBP vbusp 0 PWL(0 17 {a:.7g} 17 {a + edge:.7g} {level} {b:.7g} {level} {b + edge:.7g} 17)\n'
                'VBN vbusn 0 -17\n')
    return (f'VBP vbusp 0 17\nVBN vbusn 0 PWL(0 -17 {a:.7g} -17 {a + edge:.7g} {level} {b:.7g} {level} '
            f'{b + edge:.7g} -17)\n')


def dip_pwl(rail, level, ms, t0=T_DIP, edge=EDGE):
    """the ideal dip of (3) as two PWL sources on vbusp / vbusn (for dependent decks)"""
    return dip_src(rail, level, ms, t0, edge)


def _dip_job(job):
    rail, level, ms, start, mt = job[:5]
    commit = job[5] if len(job) > 5 else 1
    txt, names = control(coils=[dict(c, commit=commit) for c in DIP_COILS])
    tstop = T_DIP + ms * 1e-3 + 20e-3
    vecs = VEC_CTRL + [f'{n.lower()}_{s}' for n in names for s in ('sno', 'snc')]
    d = run(dip_src(rail, level, ms) + txt, f'dip_{rail}_{level}_{ms}_{start}', tstop, vecs, tstep='5u', tmax='5u',
            ic=f'v(mute_t)={mt:.6f} ' + ' '.join(g6k_ic(n, True) for n in names))
    t = d['t']
    te = T_DIP + ms * 1e-3
    rok = intervals(t, d['rail_ok'] < 0)
    go = intervals(t, d['mute_go'] < 0)
    drv = intervals(t, d['rly_drv'] > 8.5)
    r = dict(rail=rail, level=level, ms=ms, start=start, mt0=mt, commit=commit,
             rok=sum(((b if b is not None else t[-1]) - a) for a, b in rok), rok_first=rok[0][0] - T_DIP if rok else None,
             go=go, drv=drv, mt_min=float(d['mute_t'].min()), mt_end=float(d['mute_t'][-1]),
             go_end=float(d['mute_go'][-1]), rok_end=float(d['rail_ok'][-1]), vref=float(d['vref6'][-1]))
    rel = {}
    for c, n in zip(DIP_COILS, names):
        no = intervals(t, d[f'{n.lower()}_sno'] < 0.5)
        nc = intervals(t, d[f'{n.lower()}_snc'] > 0.5)
        rel[(c['L'], c['mech'])] = dict(no_open=no, nc_closed=nc)
    r['rel'] = rel
    # re-arm: MUTE_GO still low at the window end -> the analytic charge from MUTE_T's end value
    if r['go_end'] < 0:
        vinf = (r['rok_end'] / 2.2e6 + r['go_end'] / 22e6) / (1 / 2.2e6 + 1 / 22e6)
        tau = 2.2e-6 * (2.2e6 * 22e6 / 24.2e6)
        r['t_rearm'] = (t[-1] - te) + tau * math.log((vinf - r['mt_end']) / (vinf - r['vref']))
        r['vinf'] = vinf
    return r


def dips(mts, thr, commit=1):
    jobs = []
    for start, mt in mts.items():
        for rail in ('p', 'n'):
            for lev in ('12', 'thr'):
                level = (12.0 if rail == 'p' else -12.0) if lev == '12' else \
                    (round(thr['p'] - 0.1, 3) if rail == 'p' else round(thr['n'] + 0.1, 3))
                for ms in DIP_MS:
                    jobs.append((rail, level, ms, start, mt, commit))
    return pool(_dip_job, jobs)


def rearm_check(mt60):
    """the analytic re-arm against a simulated one: +VBUS to 12 V for 20 ms from the 60 s state, run to 3.3 s"""
    txt, names = control(coils=[dict(name='K1', L=1.0)])
    d = run(dip_src('p', 12.0, 20) + txt, 'rearm', 3.3, ['mute_t', 'mute_go', 'rail_ok', 'vref6', 'k1_sno'],
            tstep='100u', tmax='100u', ic=f'v(mute_t)={mt60:.6f} ' + g6k_ic('K1', True))
    t = d['t']
    te = T_DIP + 20e-3
    k = np.searchsorted(t, te + 20e-3)
    vinf = (d['rail_ok'][k] / 2.2e6 + d['mute_go'][k] / 22e6) / (1 / 2.2e6 + 1 / 22e6)
    tau = 2.2e-6 * (2.2e6 * 22e6 / 24.2e6)
    ta = (t[k] - te) + tau * math.log((vinf - d['mute_t'][k]) / (vinf - d['vref6'][k]))
    ts = cross(t, d['mute_go'], 0, after=te + 0.05, rising=True) - te
    tno = cross(t, d['k1_sno'], 0.5, after=te + 0.05, rising=True) - te
    assert abs(ta - ts) < 0.01 * ts, (ta, ts)
    return dict(analytic=ta, sim=ts, no_close=tno)


def fmt_iv(ivs, te, tlast):
    """intervals relative to the dip start, ms; an open end = until the window end"""
    if not ivs:
        return '-'
    s = []
    for a, b in ivs:
        a_ = (a - T_DIP) * 1e3
        s.append(f'{a_:.2f}-' + (f'{(b - T_DIP) * 1e3:.2f}' if b is not None else 'RA'))
    return ','.join(s)


def print_dips(rows, mts, thr, rc):
    print('=== (3) THE DIP TABLE: control() on the master rails (ideal +/-VBUS sources; R1 / R2 1R + C1 / C2 470u, VP, VM and '
          'VL\n    networks as built), one rail dipping (20 us edges) while the other stays at 17 V, starting (a) 0.1 s or '
          '(b) 60 s after\n    un-mute. Six G6Ks at 25 C (mean thresholds), L 0.4 / 1 / 3 H, mechanics typ (1.3 ms) / max '
          '(3 ms), commit 1, no bounce.')
    print(f'    Initial state: MUTE_T set by .ic (the op then holds it there, every other node at its steady value): (a) '
          f'{mts["a"]:.4f} V = MUTE_T 0.1 s after\n    MUTE_GO\'s rise in the simulated power-up of (1); (b) {mts["b"]:.4f} V '
          f'= the DC state (60 s is 13.5 x the 4.44 s time constant\n    C57 x (R55 || R57): within 2 uV of it). Levels: '
          f'12 V magnitude, and 0.1 V past this model\'s thresholds (+{thr["p"]:.3f} / {thr["n"]:.3f} V,\n    found by slow '
          f'ramps): +{thr["p"] - 0.1:.3f} / {thr["n"] + 0.1:.3f} V.')
    print(f'    Re-arm check (+VBUS 12 V for 20 ms from (b), run to 3.3 s): MUTE_GO back {rc["sim"]:.4f} s after the dip, '
          f'analytic {rc["analytic"]:.4f} s; K1 (1 H typ) NO closed {rc["no_close"]:.4f} s after.')
    print('    Columns: RAIL_OK low (ms, V < 0); MUTE_GO low (ms; "-" = stays high); MUTE_T min (V); RLY_DRV released (ms, V > 8.5 V);\n'
          '    drive back = RLY_DRV pulled low again after the dip ends (ms) or, when the timer re-armed, "RA x.xxx s" (analytic\n'
          '    charge from MUTE_T at the window end, checked above); then per relay the NO-open and NC-closed intervals, ms from the\n'
          '    dip start ("RA" = until the re-arm; "-" = the contact never moved). Window: the dip + 20 ms.')
    for start in ('a', 'b'):
        for rail in ('p', 'n'):
            sel = [r for r in rows if r['start'] == start and r['rail'] == rail]
            for lev in sorted(set(r['level'] for r in sel), key=abs):
                print(f'\n  ({start}) {"0.1 s" if start == "a" else "60 s"} after un-mute, {"+VBUS" if rail == "p" else "-VBUS"} '
                      f'to {lev:+.3f} V')
                print(f'  {"ms":>5s} {"ROK":>6s} {"GO low":>7s} {"MT min":>6s} {"DRV rel":>7s} {"back":>9s} | ' +
                      ' | '.join(f'{L:.1f} H {m}: NO open / NC closed' for L in LS for m in ('typ', 'max')))
                for r in sorted([x for x in sel if x['level'] == lev], key=lambda x: x['ms']):
                    te = T_DIP + r['ms'] * 1e-3
                    go = sum(((b if b is not None else te + 0.02) - a) for a, b in r['go']) * 1e3
                    drv = r['drv']
                    drel = sum(((b if b is not None else te + 0.02) - a) for a, b in drv) * 1e3
                    if 't_rearm' in r:
                        back = f'RA {r["t_rearm"]:.3f} s'
                    elif drv and drv[-1][1] is not None:
                        back = f'{(drv[-1][1] - te) * 1e3:+.2f} ms'
                    else:
                        back = '-'
                    cells = []
                    for L in LS:
                        for m in ('typ', 'max'):
                            x = r['rel'][(L, m)]
                            cells.append(f'{fmt_iv(x["no_open"], te, None)} / {fmt_iv(x["nc_closed"], te, None)}')
                    print(f'  {r["ms"]:5.1f} {r["rok"] * 1e3:6.2f} {("-" if not r["go"] else f"{go:.2f}" + ("+" if "t_rearm" in r else "")):>7s} '
                          f'{r["mt_min"]:6.2f} {drel if drv else 0:7.2f} {back:>9s} | ' + ' | '.join(cells))
    print()


# ================================================================================================= (5) the bus
T0 = 1.6                # event time in the full model (the PSU and console settle from 0 by then)
PRE = 5e-3              # steady bus kept before an event in the tabulation
# events: om_rails.py parameters (om_track.py's PSU: SMPS A = +V, B = -V); t_ev = the event's start in the full model
EVENTS = {
    'crow_n': dict(p=dict(tcrowb=T0), tstop=T0 + 0.06, what='-V crowbar (SCR Q4 fires)'),
    'crow_p': dict(p=dict(tcrowa=T0), tstop=T0 + 0.06, what='+V crowbar (SCR Q2 fires)'),
    'off_pfirst': dict(p=dict(toffa=T0, toffb=T0 + 0.016), tstop=T0 + 0.3, what='mains-off, +V unit stops 16 ms first'),
    'off_nfirst': dict(p=dict(toffb=T0, toffa=T0 + 0.016), tstop=T0 + 0.3, what='mains-off, -V unit stops 16 ms first'),
    'off_tog': dict(p=dict(toffa=T0, toffb=T0), tstop=T0 + 0.3, what='mains-off, both units stop together'),
    'lrs_a': dict(p=dict(toffa=T0), tstop=T0 + 0.3, what='one LRS stops: A (+V); B stays'),
    'lrs_b': dict(p=dict(toffb=T0), tstop=T0 + 0.3, what='one LRS stops: B (-V); A stays'),
}
for _lvl in (13.8, 14.0, 14.3, 14.6):
    for _ms in (20, 50, 100):
        # an SMPS A sag to (target + 1.28 V): the LM1084 drops out (~1.17 V at 3.3 A in om_track's model) and the cable
        # drops 0.11 V; the console's 9 mF sets the fall (~0.37 V/ms); the bus minimum reached is reported, not assumed
        EVENTS[f'sag_{_lvl}_{_ms}'] = dict(p=dict(dipa=round(1 - (_lvl + 1.28) / 21.6, 4), tdip=T0, ddip=_ms * 1e-3),
                                           tstop=T0 + _ms * 1e-3 + 0.08,
                                           what=f'+V SMPS sag for {_ms} ms aimed at +VBUS {_lvl} V')
for _r in ('p', 'n'):
    for _ms in (2, 5, 10, 20, 50):
        # a J1 / cable conductor open at the master's end for ms (1 mohm -> 1 kohm in ~1 ms, then back): contact chatter
        EVENTS[f'open_{_r}_{_ms}'] = dict(p={('tcoa' if _r == 'p' else 'tcob'): T0, ('dcoa' if _r == 'p' else 'dcob'): _ms * 1e-3},
                                          tstop=T0 + _ms * 1e-3 + 0.06,
                                          what=f'{"+V" if _r == "p" else "-V"} conductor open at J1 for {_ms} ms')
EVENTS['ramp2s'] = dict(p=dict(tr=2.0), tstop=3.2, t_ev=0.0, what='power-up, both LRS ramping over 2 s')
for _x in (0.01, 0.1, 0.3):
    EVENTS[f'late_p_{int(_x * 1e3)}'] = dict(p=dict(ta=_x), tstop=_x + 1.2, t_ev=0.0, what=f'power-up, +V {int(_x * 1e3)} ms late')
    EVENTS[f'late_n_{int(_x * 1e3)}'] = dict(p=dict(tb=_x), tstop=_x + 1.2, t_ev=0.0, what=f'power-up, -V {int(_x * 1e3)} ms late')
for _k, _e in EVENTS.items():
    _e.setdefault('t_ev', T0)


def _full_text(model, p, tstop, out, tmax=20e-6):
    """om_rails.py's full PSU + cable + console deck (unchanged), with a J1 conductor that can re-close (dcoa / dcob)
    and only the vectors read here"""
    import om_rails
    q = dict(p)
    dco = {k: q.pop(k) for k in ('dcoa', 'dcob') if k in q}
    text, cols = om_rails.deck(model, q, tstop, out, tmax, 0)
    for node, par in (('tcoa', 'dcoa'), ('tcob', 'dcob')):
        old = f'pow(1e6, 0.5*(1+tanh((time-{{{node}}}-0.5m)/0.15m))))'
        new = (f'pow(1e6, 0.5*(1+tanh((time-{{{node}}}-0.5m)/0.15m))*(1-0.5*(1+tanh((time-{{{node}}}-0.5m-{{{par}}})/0.15m)))))')
        assert text.count(old) == 1, node
        text = text.replace(old, new)
    text = text.replace('.param hopa=0.6', f'.param hopa=0.6 dcoa={dco.get("dcoa", 100)} dcob={dco.get("dcob", 100)}')
    vec = ['cbp', 'cbn', 'vap', 'van', 'op', 'on', 'vlp', 'vln']
    text, n = re.subn(r'^wrdata .*$', f'wrdata {out} ' + ' '.join(f'v({v})' for v in vec), text, flags=re.M)
    assert n == 1 and 'interp' not in text.lower() and 'linearize' not in text.lower()
    return text, ['t'] + vec


def _decimate(t, ys, tol=1e-3):
    """greedy: keep the points needed so that linear interpolation of every y stays within tol (V)"""
    keep = [0]
    i = 0
    n = len(t)
    while i < n - 1:
        j = min(n - 1, i + 2)
        best = i + 1
        while j < n:
            seg = slice(i, j + 1)
            ok = True
            for y in ys:
                yl = y[i] + (y[j] - y[i]) * (t[seg] - t[i]) / (t[j] - t[i])
                if np.max(np.abs(yl - y[seg])) > tol:
                    ok = False; break
            if not ok:
                break
            best = j
            j = j + max(1, (j - i) // 2)
        keep.append(best)
        i = best
    return np.array(sorted(set(keep)))


def _bus_job(job):
    name, model = job
    e = EVENTS[name]
    base = os.path.join(RAW, f'om_ctrl_full_{name}_{model}_{os.getpid()}')
    out, cir = base + '.txt', base + '.cir'
    text, cols = _full_text(model, e['p'], e['tstop'], out)
    open(cir, 'w').write(text)
    t0 = time.time()
    try:
        r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=1500)
        log = (r.stdout + r.stderr).lower()
    except subprocess.TimeoutExpired:
        return SimError(f'{name}: timeout'), [(name, 'timeout')]
    bad = [b for b in BAD if b in log]
    if bad or not os.path.exists(out):
        if os.path.exists(out): os.unlink(out)
        return SimError(f'{name} {model}: {bad or "no output"}'), [(f'full {name} {model}', ','.join(bad) or 'no output')]
    d = np.loadtxt(out, ndmin=2)
    os.unlink(out); os.unlink(cir)
    dt = np.diff(d[:, 0])
    if np.any(dt == 0):
        k = np.append(dt != 0, True); d = d[k]; dt = np.diff(d[:, 0])
    if not (np.all(dt > 0) and d[-1, 0] >= e['tstop'] * (1 - 1e-6)):
        return SimError(f'{name}: time vector'), [(f'full {name} {model}', 'time vector')]
    res = {k: d[:, i] for i, k in enumerate(cols)}
    res['_wall'] = time.time() - t0
    return res, []


def bus_full(name, model='beh0'):
    r, rej = _bus_job((name, model))
    REJECTED.extend(rej)
    if isinstance(r, SimError):
        raise r
    return r


def _cache_path(name):
    return os.path.join(BUSDIR, f'{name}.npz')


def _store(name, d):
    os.makedirs(BUSDIR, exist_ok=True)
    e = EVENTS[name]
    t = d['t']
    a = max(0.0, e['t_ev'] - PRE)
    m = t >= a
    tt, bp, bn = t[m], d['cbp'][m], d['cbn'][m]
    k = _decimate(tt, [bp, bn], 1e-3)
    w = (t >= e['t_ev'] - PRE) & (t <= e['t_ev'] + 0.06)
    np.savez_compressed(_cache_path(name), t=tt[k], cbp=bp[k], cbn=bn[k], t_full=t[w], op=d['op'][w], on=d['on'][w],
                        vap=d['vap'][w], van=d['van'][w], t_ev=e['t_ev'], what=e['what'], wall=d.get('_wall', 0))


def _bus_worker(name):
    r, rej = _bus_job((name, 'beh0'))
    if not isinstance(r, SimError):
        _store(name, r)
        return name, True, rej
    return name, str(r), rej


def bus(names=None):
    """(5): runs the full model (beh0 DUT) once per event and caches the bus; returns the list of failures"""
    names = names or [n for n in EVENTS if not os.path.exists(_cache_path(n))]
    res = pool(_bus_job_cached, names) if names else []
    return [r for r in res if r[1] is not True]


def _bus_job_cached(name):
    return _bus_worker(name)


def bus_event(name):
    """the master bus for an event: {'t', 'cbp', 'cbn', 't_ev', ...} (runs the full model if not cached)"""
    p = _cache_path(name)
    if not os.path.exists(p):
        r = _bus_worker(name)
        REJECTED.extend(r[2])
        if r[1] is not True:
            raise SimError(r[1])
    z = np.load(p)
    return {k: z[k] for k in z.files}


def bus_pwl(name, t0=0.0, bp='vbusp', bn='vbusn'):
    """two PWL voltage sources replaying the cached bus: deck time t0 = the event's t_ev - PRE (t0 = 0 and t_ev = 0 for
    the power-up events: their tabulation starts at the full model's t = 0)"""
    z = bus_event(name)
    t = z['t'] - z['t'][0] + t0
    pts = lambda y: ' '.join(f'{a:.9g} {b:.6g}' for a, b in zip(t, y))
    head = '' if t0 == 0 else f'0 {z["cbp"][0]:.6g} '
    headn = '' if t0 == 0 else f'0 {z["cbn"][0]:.6g} '
    return f'VBUSP {bp} 0 PWL({head}{pts(z["cbp"])})\nVBUSN {bn} 0 PWL({headn}{pts(z["cbn"])})\n'


# ============================================================================================== (4) PhotoMOS
# Two PhotoMOS models (item pmfix, 2026-11-13; om_pmfix.py checks both and re-runs the rows that depend on them):
#   round 4 (the default): ONE threshold model, pm_thresholds(part, T, corner), shared by the SPICE element photomos()
#       and the state tracker pm_track() (om_opt4hw.pm_state() calls pm_track()); thresholds and times move with the
#       ambient temperature in every corner (datasheet figures read below); corners 'typ', 'max' (slow), 'min' (fast),
#       'fon' (fast-on bound, repair pass); the tracker runs the element's own equations (same thresholds, timers and
#       output edge; the element's latch centred by latch_centres() so that it switches exactly at the thresholds), so for
#       the same LED current, T and corner both give the same state (om_pmfix.py section 'selftest' asserts it).
#   round 3 (legacy): env OM_PM_LEGACY=1 (read at import) or set_pm_legacy(True) before a deck is built: _PM_R3 and the
#       *_r3 functions below, unchanged, so the round-3 .out files can be re-made to the printed digits. Its faults
#       (Sol's review, proposal section 16, findings 1-2): photomos() kept the typical operate / turn-off currents at
#       every corner while pm_track() used 3 mA / 0.1-0.4 mA at 'max'; no threshold moved with temperature; the
#       TLP4176A's dark time did not fall with temperature (0.30 ms at 85 C against the figure's 0.16 ms); the AQV252G3S
#       had 210 pF (its sister AQV252G's); the AQY212G3HS row was a placeholder; the TLP3555A was not an entry.
# A deck that adds its own entry in the round-3 schema (om_opt4dyn's AQW612S halves) still works in round 4: flat
# thresholds over T, IFon,max 3 mA, IFoff,min 0.4 mA (0.1 mA for a Toshiba part), its a_on power law and its kt_on /
# kt_off straight lines (_pm4()). Set OM_PM_LEGACY before importing a deck that copies an entry at import time
# (om_opt4dyn's TLP4176A_FAST).
PM_LEGACY = os.environ.get('OM_PM_LEGACY', '').strip() not in ('', '0')

# ------------------------------------------------------------------------------------------ round 3 (legacy), verbatim
# Datasheet numbers per part (25 C, the datasheet's own test condition): ton = LED lit -> output at the datasheet's
# point (form A closed: output voltage down to 10 %; form B opened: up to 90 %), toff = LED dark -> form A open (output
# up to 90 %) / form B closed (down to 10 %). Sources: ASCTB388E 201703-T p.1-2 read here (AQV252G3S); the others are
# om_ssr.py's PARTS readings (ASCTB141E 201209-T, TLP4176A Rev.3.0.A, ASCTB140E via distributors) - SECOND-HAND: the
# AQW212S / TLP4176A / AQY412S / AQY212G3HS PDFs are not on disk and this run did not download them (no permission to
# download), so their figures were not re-read; AQY212G3HS: the on-disk ASCTB133E 202204 lists AQY211G2S / AQY212G2S /
# AQY212GS only, so its row uses AQY212G2S's table values (1.0 / 3.0 ms on, 0.12 / 0.5 ms off) as a placeholder.
_PM_R3 = {
    #           form, ron typ/max, coff0 (F), ton typ/max (s), toff typ/max (s), IF ref, LED operate / turn-off typ (A),
    #           test load (V, ohm), ton IF exponent, ton T ratio at 85 C / 0 C, toff T ratio at 85 C / 0 C
    'AQW212S': dict(form='A', ron=(0.83, 2.5), coff=85e-12, ton=(0.65e-3, 2.0e-3), toff=(0.08e-3, 0.2e-3), iref=5e-3,
                    ifon=0.9e-3, ifoff=0.8e-3, test=(10.0, 100.0), a_on=1.7, kt_on=(1.92, 0.85), kt_off=(0.8, 1.33),
                    src='ASCTB141E p.2 table; fig. 3 / 4 / 10 per om_ssr (ton 1.25 ms at 85 C, toff 0.15 ms at -40 C, '
                        'ton ~0.2 ms at 10 mA); 0 C and 85 C toff ratios: straight lines, ESTIMATE'),
    'TLP4176A': dict(form='B', ron=(1.0, 2.5), coff=100e-12, ton=(0.7e-3, 3.0e-3), toff=(0.3e-3, 1.0e-3), iref=5e-3,
                     ifon=1.0e-3, ifoff=0.5e-3, test=(20.0, 200.0), a_on=1.0, kt_on=(1.3, 0.9), kt_off=(1.0, 1.5),
                     src='Rev.3.0.A p.3: tOFF (lit -> open) 0.7 / 3 ms, tON (dark -> closed) 0.3 / 1 ms, RL 200R, 20 V, '
                         'IF 5 mA; no time-temperature figure read (fig. 12.7 not on disk): T ratios ESTIMATE (AQW61xS)'),
    'AQY412S': dict(form='B', ron=(1.0, 2.5), coff=420e-12, ton=(0.9e-3, 3.0e-3), toff=(0.21e-3, 1.0e-3), iref=5e-3,
                    ifon=0.9e-3, ifoff=0.8e-3, test=(10.0, 100.0), a_on=1.7, kt_on=(1.9, 0.85), kt_off=(1.0, 1.5),
                    src='ASCTB140E table values as quoted by om_ssr (unverified there); T ratios ESTIMATE (AQW61xS)'),
    'AQV252G3S': dict(form='A', ron=(0.033, 0.06), coff=210e-12, ton=(1.8e-3, 5.0e-3), toff=(0.15e-3, 0.5e-3), iref=5e-3,
                      ifon=0.5e-3, ifoff=0.4e-3, test=(10.0, 100.0), a_on=1.7, kt_on=(1.9, 0.85), kt_off=(0.8, 1.3),
                      src='ASCTB388E 201703-T p.2 (read here): Ron 0.033 / 0.06 ohm (A connection), Ton 1.8 / 5 ms, '
                          'Toff 0.15 / 0.5 ms at IF 5 mA, IL 100 mA, VL 10 V; IFon 0.5 / 3 mA, IFoff 0.2 min / 0.4 typ; '
                          'Coff ~210 pF at 0 V per round 1; IF and T shapes as AQW212S: ESTIMATE'),
    'AQY212G3HS': dict(form='A', ron=(0.2, 0.5), coff=190e-12, ton=(1.0e-3, 3.0e-3), toff=(0.12e-3, 0.5e-3), iref=5e-3,
                       ifon=0.9e-3, ifoff=0.8e-3, test=(10.0, 100.0), a_on=1.7, kt_on=(1.9, 0.85), kt_off=(0.8, 1.3),
                       src='placeholder: ASCTB133E 202204 AQY212G2S values (G3HS not in that copy); Coff 150-230 pF '
                           '(phones2 checker, fig. 12)'),
}


def _pm_times_r3(part, IF=5e-3, T=25.0, corner='typ'):
    """(ton, toff) in s for a part at LED current IF and ambient T (typ: the datasheet typ scaled by the typical
    curves' IF and T shapes; max: the datasheet max scaled by the same ratios - an ESTIMATE beyond 25 C / IF ref)"""
    p = PM[part]
    k = 0 if corner == 'typ' else 1
    fon = (p['iref'] / max(IF, 1e-4)) ** p['a_on']
    lin = lambda r85, r0: (1 + (r85 - 1) * (T - 25) / 60) if T >= 25 else (1 + (r0 - 1) * (25 - T) / 25)
    return p['ton'][k] * fon * lin(*p['kt_on']), p['toff'][k] * lin(*p['kt_off'])


def _photomos_r3(name, part, corner='typ', T=25.0, IF=None, tsw=20e-6):
    """subckt PM_<name> (la lk o1 o2): LED (la -> lk, VF 1.14 V at 5 mA) and the output switch o1-o2. The LED is 'lit'
    above the operate current and 'dark' below the turn-off current; a timer then runs at 1 / ton(IF(t), T) (lit) or
    1 / toff(IF, T) (dark, IF = the parameter, default the datasheet's 5 mA) and at 1 the output moves with a 20 us
    first-order edge; the delay is placed so that the datasheet test circuit reaches its 10 % / 90 % point at the
    datasheet time (checked by pm_check()). Form A: closed when lit; form B: open when lit. Coff linear at its 0 V value."""
    p = PM[part]
    k = 0 if corner == 'typ' else 1
    ron = p['ron'][k]
    IFn = IF or p['iref']
    _, toff = _pm_times_r3(part, IFn, T, corner)
    ton_ref, _ = _pm_times_r3(part, p['iref'], T, corner)
    # the edge from the timer's end to the datasheet point: form A on (V down to 10 %) / B on-open (up to 90 %) etc.
    VL, RL = p['test']
    g_on = 1 / ron
    # time for x to reach the conductance at which the test output crosses its 10 / 90 % point (x: 0 -> 1, tau = tsw)
    g_close = (VL / (0.1 * VL) - 1) / RL       # form A closing: V_out = VL / (1 + g RL) = 10 % -> g = 9 / RL
    g_open = (1 / 0.9 - 1) / RL                 # opening: V_out = 90 % -> g = 0.111 / RL
    # the conductance moves log-linearly with x (G = 1 nS x (g_on / 1 nS)^x: a decaying gate drive, subthreshold-like)
    lg = math.log(g_on / 1e-9)
    xc = math.log(g_close / 1e-9) / lg
    xo = math.log(g_open / 1e-9) / lg
    d_close = -tsw * math.log(1 - xc)           # x rising from 0 reaches xc
    d_open = -tsw * math.log(xo)                # x falling from 1 reaches xo
    # timer ends tsw-edges before the datasheet time
    dl_lit = (d_close if p['form'] == 'A' else d_open)
    dl_dark = (d_open if p['form'] == 'A' else d_close)
    i = 'I(VF)'
    on_th, off_th = p['ifon'], p['ifoff']
    # timer rate while lit: 1 / (ton(IF(t)) - dl_lit) ; while dark: 1 / (toff - dl_dark)
    a = p['a_on']
    tonx = f"(max({ton_ref * 1e3:.6g}*pow({p['iref']}/max({i},1e-4),{a})-{dl_lit * 1e3:.6g},0.005))"
    toffx = f"{max(toff - dl_dark, 5e-6) * 1e3:.6g}"
    lit = sm(f'{i}-{on_th}', f'{0.02 * on_th}')
    dark = sm(f'{off_th}-{i}', f'{0.02 * off_th}')
    xs = 'V(x)' if p['form'] == 'A' else '(1-V(x))'
    return f"""* PhotoMOS {part} '{name}' ({p['form']}), {corner}, {T} C, ron {ron} ohm, Coff {p['coff'] * 1e12:.0f} pF, toff {toff * 1e3:.3f} ms
* at IF {IFn * 1e3:.1f} mA; ton(IF) = {ton_ref * 1e3:.3f} ms x (IF / {p['iref'] * 1e3:.0f} mA)^-{a}; source: {p['src']}
.subckt PM_{name} la lk o1 o2
VF la la2 0
DL la2 lk DLEDPM
* lit / dark latch (h), lit timer (u, ms of ton), dark timer (w), output state x (1 = lit long enough)
Bh 0 h I=1m*({lit}+(1-{lit})*(1-{dark})*{sm('V(h)-0.5', '0.05')}-V(h))
Ch h 0 1n
Bu 0 u I=1u*{sm('V(h)-0.5', '0.05')}/{tonx}*{sm('1.5-V(u)', '0.01')}-1m*V(u)*{sm('0.5-V(h)', '0.05')}
Cu u 0 1n
Ru u 0 1e9
Bw 0 w I=1u*{sm('0.5-V(h)', '0.05')}/{toffx}*{sm('1.5-V(w)', '0.01')}-1m*V(w)*{sm('V(h)-0.5', '0.05')}
Cw w 0 1n
Rw w 0 1e9
Bx 0 x I=1n/{tsw}*({sm('V(u)-1', '0.002')}*(1-V(x))-{sm('V(w)-1', '0.002')}*V(x))
Cx x 0 1n
Rx x 0 1e12
BO o1 o2 I=V(o1,o2)*{g_on:.6g}*exp({lg:.6g}*({xs}-1))
CO o1 o2 {p['coff']:.4g}
.ends
"""


def _pm_job_r3(job):
    part, corner = job
    p = PM[part]
    VL, RL = p['test']
    sub = _photomos_r3('T', part, corner)
    src = (f"VIN in 0 PWL(0 0 1m 0 1.001m 1 10m 1 10.001m 0)\nRIN in la {1 / 5e-3:.6g}\nVCC vl 0 {VL}\nRL vl o1 {RL}\n"
           f"XT la 0 o1 0 PM_T\n")
    # drive: 1 V / 200R ... the LED needs ~1.14 V: use a current source instead
    src = (f"IIN 0 la PWL(0 0 1m 0 1.001m 5m 10m 5m 10.001m 0)\nVCC vl 0 {VL}\nRL vl o1 {RL}\nXT la 0 o1 0 PM_T\n")
    d = run(PM_MODELS + sub + src, f'pm_{part}_{corner}', 0.02, ['o1'], tstep='2u', tmax='2u',
            ic='v(xt.h)=0 v(xt.u)=0 v(xt.w)=1.5 v(xt.x)=0')
    t, v = d['t'], d['o1']
    if p['form'] == 'A':
        on = cross(t, v, 0.1 * VL, rising=False) - 1.001e-3
        off = cross(t, v, 0.9 * VL, after=10e-3, rising=True) - 10.001e-3
    else:
        on = cross(t, v, 0.9 * VL * (1 if True else 1), rising=True)
        on = (on - 1.001e-3) if on is not None else None
        off = cross(t, v, 0.1 * VL, after=10e-3, rising=False)
        off = (off - 10.001e-3) if off is not None else None
    want_on, want_off = _pm_times_r3(part, 5e-3, 25, corner)
    return dict(part=part, corner=corner, ton=on, toff=off, want_on=want_on, want_off=want_off)


def _pm_check_r3():
    """(4) each element in its datasheet test circuit (IF 5 mA step, VL / RL of the datasheet, 25 C)"""
    rows = pool(_pm_job_r3, [(p, c) for p in PM for c in ('typ', 'max')])
    for r in rows:
        assert r['ton'] is not None and r['toff'] is not None, r
        assert abs(r['ton'] - r['want_on']) < 0.03 * r['want_on'] + 10e-6, r
        assert abs(r['toff'] - r['want_off']) < 0.03 * r['want_off'] + 10e-6, r
    return rows


def _pm_track_r3(t, IF, part, corner='typ', T=25.0, IFn=None):
    """photomos()'s state machine on a sampled LED current (A): returns the output's conducting state (1 / 0) per sample.
    Starts lit for a long time (un-muted). typ: the typical operate / turn-off currents; max: 3 mA operate, the
    minimum turn-off current (0.4 mA Panasonic, 0.1 mA TLP4176A) and the maximum times."""
    p = PM[part]
    on_th, off_th = (p['ifon'], p['ifoff']) if corner == 'typ' else (3e-3, 0.1e-3 if part == 'TLP4176A' else 0.4e-3)
    toff = _pm_times_r3(part, IFn or p['iref'], T, corner)[1]
    h, u, w, x = 1, 0.0, 1.0, 1
    out = np.empty(len(t))
    for k in range(len(t)):
        dt = t[k] - t[k - 1] if k else 0.0
        if IF[k] > on_th: h = 1
        elif IF[k] < off_th: h = 0
        if h:
            w = 0.0; u += dt / _pm_times_r3(part, max(IF[k], 1e-4), T, corner)[0]
            if u >= 1: x = 1
        else:
            u = 0.0; w += dt / toff
            if w >= 1: x = 0
        out[k] = x if p['form'] == 'A' else 1 - x
    return out


# ------------------------------------------------------------------------------------------------------ round 4 data
# Figure readings (read 2026-11-13 from the PDFs in the Sol review's _datasheets folder): Panasonic figures are vector
# paths, evaluated exactly from the page's path coordinates (pdftocairo -svg, calibrated on the figure's own grid
# lines); Toshiba figures are embedded images, read by pixel runs (the curve's centre; +/-0.5 px ~ +/-0.3 % of a
# linear axis, +/-0.5 % on a log decade). (T C, value) in the figure's own units; ratios are taken against the
# figure's own 25 C value, so the 25 C datasheet table stays the anchor. Readings and fits: om_pmfix.out section 'data'.
PM_FIG = {
    # Panasonic ASCTB141E 201209-T (GU SOP 2 Form A, AQW21xS) p.3. Fig. 5 / 6: 'Sample: All types', IL max; fig. 3 / 4:
    # AQW212S curve, IF 5 mA (fig. 3's curve ends at 82.7 C: its 85 C point is extrapolated on the last slope); fig. 10
    # / 11: IF dependence at 25 C; fig. 12: Coff 77 / 69 / 42 / 30 / 21.5 pF at 0.5 / 1 / 5 / 10 / 17.6 V (~85 pF at 0 V)
    'AQW212S_f5_ifon_mA': ((-39.5, 0.5968), (-30, 0.6148), (-20, 0.6676), (-10, 0.7513), (0, 0.8636), (10, 1.003),
                           (20, 1.169), (25, 1.262), (30, 1.363), (40, 1.585), (50, 1.84), (60, 2.136), (70, 2.487),
                           (80, 2.934), (84.5, 3.206)),
    'AQW212S_f6_ifoff_mA': ((-39.5, 0.3843), (-30, 0.4275), (-20, 0.4914), (-10, 0.5768), (0, 0.6869), (10, 0.8251),
                            (20, 0.9952), (25, 1.093), (30, 1.201), (40, 1.445), (50, 1.729), (60, 2.053), (70, 2.413),
                            (80, 2.799), (84.5, 2.979)),
    'AQW212S_f3_ton_ms': ((-39.5, 0.4032), (-30, 0.4093), (-20, 0.4269), (-10, 0.4501), (0, 0.49), (10, 0.5396),
                          (20, 0.5978), (25, 0.6302), (30, 0.6648), (40, 0.7416), (50, 0.8299), (60, 0.9323), (70, 1.053),
                          (80, 1.202), (82.5, 1.245), (85, 1.288)),
    'AQW212S_f4_toff_ms': ((-39.5, 0.1472), (-30, 0.1317), (-20, 0.1179), (-10, 0.1065), (0, 0.09754), (10, 0.08962),
                           (20, 0.08241), (25, 0.07902), (30, 0.07577), (40, 0.06966), (50, 0.06408), (60, 0.05907),
                           (70, 0.05475), (80, 0.05136), (84.5, 0.05025)),
    'AQW212S_f10_ton_IF': ((7.5, 0.3623), (10, 0.2804), (15, 0.2039), (20, 0.1754), (30, 0.1546), (40, 0.1339)),
    'AQW212S_f11_toff_IF': ((2, 0.09396), (5, 0.08925), (10, 0.08331), (20, 0.0864), (40, 0.09407)),
    # Panasonic ASCTB388E 201703-T (AQV25xG3S) p.3-4: fig. 3 ton, 4 toff (upper curve, AQV252G3S), 5 IFon, 6 IFoff
    # ('Tested sample: All', IL 100 mA, VL 10 V); fig. 10 / 11 IF dependence at 25 C; fig. 12 Coff 510 pF at 0 V
    # (483 / 403 / 245 / 183 / 146 pF at 0.2 / 1 / 5 / 10 / 17.6 V)
    'AQV252G3S_f5_ifon_mA': ((-39.5, 0.3102), (-20, 0.3702), (0, 0.4317), (10, 0.4686), (20, 0.5055), (25, 0.524),
                             (30, 0.5428), (40, 0.5805), (50, 0.6185), (60, 0.6715), (70, 0.7244), (80, 0.7774),
                             (84.5, 0.8012)),
    'AQV252G3S_f6_ifoff_mA': ((-39.5, 0.171), (-20, 0.2159), (0, 0.262), (10, 0.2988), (20, 0.3358), (25, 0.3543),
                              (30, 0.3731), (40, 0.4107), (50, 0.4484), (60, 0.4926), (70, 0.5367), (80, 0.5809),
                              (84.5, 0.6007)),
    'AQV252G3S_f3_ton_ms': ((-39.5, 1.13), (-20, 1.28), (0, 1.434), (10, 1.551), (20, 1.668), (25, 1.726), (30, 1.804),
                            (40, 1.961), (50, 2.118), (60, 2.313), (70, 2.507), (80, 2.701), (84.5, 2.788)),
    'AQV252G3S_f4_toff_ms': ((-39.5, 0.3026), (-20, 0.2445), (0, 0.1988), (10, 0.181), (20, 0.1661), (25, 0.1597),
                             (30, 0.1538), (40, 0.1436), (50, 0.1351), (60, 0.1279), (70, 0.1218), (80, 0.1164),
                             (84.5, 0.1142)),
    'AQV252G3S_f10_ton_IF': ((5, 1.705), (6, 1.457), (7.5, 1.15), (10, 0.7829), (12, 0.5961), (15, 0.4524), (20, 0.3201),
                             (30, 0.1963), (40, 0.1412)),
    'AQV252G3S_f11_toff_IF': ((5, 0.1564), (7.5, 0.1407), (10, 0.1311), (15, 0.1215), (20, 0.1178), (30, 0.1158)),
    # Panasonic ASCTB133E 202602 (GU SOP4 1 Form A catalogue; on disk as Panasonic_GU_SOP4_1FormB_AQY412S.pdf) table
    # p.2, figures p.3-4 (PDF p.3-5); the AQY212G3HS curve is the one that runs to 105 C. Fig. 12 Coff: ~235 pF at 0 V
    # (217 / 161 / 97 / 74 / 59 pF at 0.2 / 1 / 5 / 10 / 17.6 V; the label's pointer, the inner of the two top curves)
    'AQY212G3HS_f5_ifon_mA': ((-39, 0.5794), (-20, 0.6935), (0, 0.8318), (10, 0.9071), (20, 0.9861), (25, 1.028),
                              (30, 1.071), (40, 1.16), (50, 1.258), (60, 1.363), (70, 1.472), (80, 1.583), (85, 1.64),
                              (95, 1.764), (99, 1.817)),
    'AQY212G3HS_f6_ifoff_mA': ((-39, 0.4941), (-20, 0.6084), (0, 0.7388), (10, 0.8163), (20, 0.8981), (25, 0.9396),
                               (30, 0.9805), (40, 1.063), (50, 1.154), (60, 1.255), (70, 1.359), (80, 1.466), (85, 1.522),
                               (95, 1.644), (99, 1.698)),
    'AQY212G3HS_f3_ton_ms': ((-39, 1.636), (-20, 1.833), (0, 2.02), (10, 2.174), (20, 2.351), (25, 2.443), (30, 2.535),
                             (40, 2.727), (50, 2.951), (60, 3.205), (70, 3.474), (80, 3.755), (85, 3.9), (95, 4.225),
                             (99, 4.368)),
    'AQY212G3HS_f4_toff_ms': ((-39, 0.1085), (-20, 0.1038), (0, 0.09944), (10, 0.09922), (20, 0.09956), (25, 0.09969),
                              (30, 0.09985), (40, 0.1003), (50, 0.1003), (60, 0.1), (70, 0.09954), (80, 0.09886),
                              (85, 0.09836), (95, 0.09651), (99, 0.0954)),
    'AQY212G3HS_f10_ton_IF': ((4, 3.22), (5, 2.378), (6, 1.906), (7.5, 1.417), (10, 0.9579), (12, 0.7678), (15, 0.6094),
                              (20, 0.4444), (30, 0.288), (40, 0.2091)),
    'AQY212G3HS_f11_toff_IF': ((3, 0.1075), (5, 0.1119), (7.5, 0.1149), (10, 0.1169), (15, 0.1193), (20, 0.1216),
                               (30, 0.1253), (40, 0.1283)),
    # Toshiba TLP3555A Rev.4.0.A (2026-04-07) p.6-7 (images): fig. 16.1.6 IFT (trigger) vs Ta, ION 1 A; fig. 16.1.8
    # tON / tOFF vs Ta at IF 5 mA (us); fig. 16.1.7 vs IF at 25 C (us). No IFC (return) vs Ta figure is published.
    'TLP3555A_f16.1.6_ift_mA': ((-39, 0.2277), (-30, 0.2354), (-20, 0.2462), (-10, 0.2558), (0, 0.2673), (10, 0.2823),
                                (20, 0.3004), (25, 0.31), (30, 0.3181), (40, 0.335), (50, 0.3631), (60, 0.4019),
                                (70, 0.4477), (80, 0.4992), (85, 0.5269), (90, 0.5573), (100, 0.6308), (110, 0.7008)),
    'TLP3555A_f16.1.8_ton_us': ((-39, 395.4), (-30, 399.7), (-20, 405.0), (-10, 411.5), (0, 414.8), (10, 426.0),
                                (20, 435.2), (25, 439.8), (30, 444.5), (40, 454.1), (50, 463.9), (60, 478.9), (70, 485.4),
                                (80, 498.4), (85, 505.1), (90, 511.9), (100, 521.5), (110, 541.3)),
    'TLP3555A_f16.1.8_toff_us': ((-39, 359.3), (-30, 333.5), (-20, 302.2), (-10, 275.4), (0, 250.9), (10, 233.5),
                                 (20, 218.5), (25, 208.8), (30, 205.5), (40, 194.8), (50, 184.3), (60, 176.6),
                                 (70, 169.7), (80, 162.6), (85, 160.0), (90, 157.5), (100, 152.9), (110, 148.5)),
    'TLP3555A_f16.1.7_ton_IF': ((1, 3052), (1.5, 2218), (2, 1536), (2.5, 1047), (3, 781.5), (4, 532.7), (5, 461.4),
                                (6, 367.0), (7.5, 295.1), (10, 219.6), (12.5, 167.9), (15, 141.2), (20, 104.0), (25, 87.0),
                                (30, 72.41)),
    'TLP3555A_f16.1.7_toff_IF': ((1, 147.7), (1.5, 156.6), (2, 167.0), (2.5, 178.9), (3, 190.7), (4, 202.2), (5, 207.7),
                                 (6, 215.6), (7.5, 220.2), (12.5, 234.7), (15, 237.2), (20, 242.3), (25, 246.9),
                                 (30, 250.2)),
    # Toshiba TLP4176A Rev.3.0.A p.4-5 (images): fig. 12.6 IFC (trigger: lit -> output off) vs Ta; fig. 12.7 at IF 5 mA
    # (ms): tOFF = lit -> open (this model's 'ton' of a form B part), tON = dark -> closed ('toff'). The two cross near
    # -25 C. No IFT (return) vs Ta and no IF-dependence figure is published.
    'TLP4176A_f12.6_ifc_mA': ((-39, 0.5862), (-30, 0.6346), (-20, 0.69), (-10, 0.75), (0, 0.8088), (10, 0.8792),
                              (20, 0.9577), (25, 1.002), (30, 1.043), (40, 1.131), (50, 1.237), (60, 1.344), (70, 1.461),
                              (80, 1.58), (85, 1.645), (90, 1.724), (100, 1.902), (105, 1.996)),
    'TLP4176A_f12.7_lit_open_ms': ((-39, 0.5129), (-34, 0.5211), (-25, 0.547), (-15, 0.5643), (-10, 0.5795), (0, 0.5999),
                                   (10, 0.6276), (20, 0.6707), (25, 0.6906), (30, 0.7054), (40, 0.7479), (50, 0.7929),
                                   (60, 0.8407), (70, 0.9056), (80, 0.9781), (85, 1.012), (90, 1.04), (100, 1.153),
                                   (105, 1.213)),
    'TLP4176A_f12.7_dark_closed_ms': ((-39, 0.6479), (-34, 0.6112), (-25, 0.547), (-15, 0.4889), (-10, 0.4612),
                                      (0, 0.4103), (10, 0.3612), (20, 0.3196), (25, 0.3015), (30, 0.2874), (40, 0.253),
                                      (50, 0.2263), (60, 0.2051), (70, 0.1849), (80, 0.1685), (85, 0.161), (90, 0.1543),
                                      (100, 0.1421), (105, 0.1359)),
}
# the lit-time shape ton(IF) / ton(iref) = c0 + c1 (iref / IF)^a, fitted to the IF figures (om_pmfix.out 'data': rms /
# worst error 3.4 / 5.2 % AQW212S (7.5-40 mA, anchored at the table's 0.65 ms at 5 mA: the figure's own curve starts at
# 4.7 mA, 0.95 ms at 5 mA), 4.4 / 8.7 % AQV252G3S (6-40 mA), 2.0 / 2.9 % AQY212G3HS (4-40 mA), 5.4 / 12.6 % TLP3555A
# (2-30 mA; within 3 % from 6 mA up)); the dark-time IF exponent b: toff ~ (IFn / iref)^b from fig. 11 / 16.1.7, 5-20 mA
PM_IF_FIT = {'AQW212S': ((0.1960, 0.8040, 1.783), 0.0), 'AQV252G3S': ((0.0, 1.0, 1.196), -0.20),
             'AQY212G3HS': ((0.0289, 0.9711, 1.332), 0.06), 'TLP3555A': ((0.0591, 0.9409, 1.241), 0.11)}

TFAST = 0.5          # 'min' / 'fon' corners: times = typical x TFAST (no part publishes a minimum time: ESTIMATE)
MIN_HYST = 1.03      # 'min' / 'fon': operate current = MIN_HYST x the turn-off current of the corner (ESTIMATE; see below)
# 'fon' (fast-on bound, repair pass 2026-11-13, pmfix check): the lowest operate current any unit can have. No part
# publishes a minimum operate current, but every unit has IFon >= its own IFoff >= IFoff,min, so 'fon' = IFoff,min x r(T)
# as the turn-off current and MIN_HYST x that as the operate current, times x TFAST, Ron typ: the earliest closing on a
# rising LED current (it minimises the up / dip margins). 'min' keeps the typical turn-off current (the item's definition).
PM_CORNERS = ('typ', 'max', 'min', 'fon')
LATCH_W = 0.02       # the element's lit / dark tanh widths, fraction of each threshold (round 4)
LATCH_H = 0.05       # width of the latch's own feedback term sm(V(h)-0.5, LATCH_H)

# Round 4 entries: the round-3 fields (same meaning; ifon / ifoff = typical, A, 25 C) plus ifon_max, ifoff_min (A, 25 C;
# for a form B part Toshiba's trigger current IFC is the operate current, its return current IFT the turn-off current),
# on_if (c0, c1, a), off_if (b), and the figure readings ith_on_T / ith_off_T (operate / turn-off current vs T),
# t_on_T / t_off_T (lit / dark time vs T): None = no figure (held flat, or as noted).
_PM_R4 = {
    'AQW212S': dict(form='A', ron=(0.83, 2.5), coff=85e-12, ton=(0.65e-3, 2.0e-3), toff=(0.08e-3, 0.2e-3), iref=5e-3,
                    ifon=0.9e-3, ifon_max=3e-3, ifoff=0.8e-3, ifoff_min=0.4e-3, test=(10.0, 100.0),
                    on_if=PM_IF_FIT['AQW212S'][0], off_if=PM_IF_FIT['AQW212S'][1],
                    ith_on_T=PM_FIG['AQW212S_f5_ifon_mA'], ith_off_T=PM_FIG['AQW212S_f6_ifoff_mA'],
                    t_on_T=PM_FIG['AQW212S_f3_ton_ms'], t_off_T=PM_FIG['AQW212S_f4_toff_ms'],
                    src='ASCTB141E 201209-T p.2 table (IFon 0.9 / 3, IFoff 0.4 min / 0.8 typ mA, Ron 0.83 / 2.5 ohm, '
                        'Ton 0.65 / 2, Toff 0.08 / 0.2 ms at 5 mA); p.3 fig. 3, 4, 5, 6 (T), 10, 11 (IF), 12 (Coff '
                        '~85 pF at 0 V): read here'),
    'TLP4176A': dict(form='B', ron=(1.0, 2.5), coff=100e-12, ton=(0.7e-3, 3.0e-3), toff=(0.3e-3, 1.0e-3), iref=5e-3,
                     ifon=1.0e-3, ifon_max=3e-3, ifoff=0.5e-3, ifoff_min=0.1e-3, test=(20.0, 200.0),
                     on_if=(0.0, 1.0, 1.0), off_if=0.0,
                     ith_on_T=PM_FIG['TLP4176A_f12.6_ifc_mA'], ith_off_T=None,
                     t_on_T=PM_FIG['TLP4176A_f12.7_lit_open_ms'], t_off_T=PM_FIG['TLP4176A_f12.7_dark_closed_ms'],
                     src='Rev.3.0.A p.3: IFC (trigger, opens) 1 / 3 mA, IFT (return, closes) >= 0.1 mA (its typical '
                         '0.5 mA: ESTIMATE, not published), Ron 1 / 2.5 ohm, tOFF (lit -> open) 0.7 / 3 ms, tON '
                         '(dark -> closed) 0.3 / 1 ms, IF 5 mA, RL 200R, 20 V; fig. 12.6 IFC vs T, fig. 12.7 times vs T '
                         '(dark -> closed 0.16 ms at 85 C): read here; the return current follows fig. 12.6 (ESTIMATE); '
                         'IF shape of the lit time a = 1 (ESTIMATE: no figure)'),
    'AQY412S': dict(form='B', ron=(1.0, 2.5), coff=420e-12, ton=(0.9e-3, 3.0e-3), toff=(0.21e-3, 1.0e-3), iref=5e-3,
                    ifon=0.9e-3, ifon_max=3e-3, ifoff=0.8e-3, ifoff_min=0.4e-3, test=(10.0, 100.0),
                    on_if=PM_IF_FIT['AQW212S'][0], off_if=0.0,
                    ith_on_T=PM_FIG['AQW212S_f5_ifon_mA'], ith_off_T=PM_FIG['AQW212S_f6_ifoff_mA'],
                    t_on_T=PM_FIG['AQW212S_f3_ton_ms'], t_off_T=PM_FIG['AQW212S_f4_toff_ms'],
                    src='SECOND-HAND: ASCTB140E table values as quoted by om_ssr (no AQY412S datasheet on disk: the '
                        'file named for it is the GU SOP4 1 Form A catalogue); IF / T shapes and IFon,max / IFoff,min '
                        'from the AQW212S (Panasonic GU family): ESTIMATE'),
    'AQV252G3S': dict(form='A', ron=(0.033, 0.06), coff=510e-12, ton=(1.8e-3, 5.0e-3), toff=(0.15e-3, 0.5e-3), iref=5e-3,
                      ifon=0.5e-3, ifon_max=3e-3, ifoff=0.4e-3, ifoff_min=0.2e-3, test=(10.0, 100.0),
                      on_if=PM_IF_FIT['AQV252G3S'][0], off_if=PM_IF_FIT['AQV252G3S'][1],
                      ith_on_T=PM_FIG['AQV252G3S_f5_ifon_mA'], ith_off_T=PM_FIG['AQV252G3S_f6_ifoff_mA'],
                      t_on_T=PM_FIG['AQV252G3S_f3_ton_ms'], t_off_T=PM_FIG['AQV252G3S_f4_toff_ms'],
                      src='ASCTB388E 201703-T p.2 table (IFon 0.5 / 3, IFoff 0.2 min / 0.4 typ mA, Ron 0.033 / 0.06 ohm '
                          'A connection, Ton 1.8 / 5, Toff 0.15 / 0.5 ms at 5 mA, IL 100 mA, VL 10 V); p.3 fig. 3-6 (T), '
                          'p.4 fig. 10, 11 (IF), 12 (Coff 510 pF at 0 V): read here'),
    'AQY212G3HS': dict(form='A', ron=(0.08, 0.15), coff=235e-12, ton=(2.2e-3, 7.5e-3), toff=(0.1e-3, 0.5e-3), iref=5e-3,
                       ifon=1.0e-3, ifon_max=3e-3, ifoff=0.9e-3, ifoff_min=0.2e-3, test=(10.0, 100.0),
                       on_if=PM_IF_FIT['AQY212G3HS'][0], off_if=PM_IF_FIT['AQY212G3HS'][1],
                       ith_on_T=PM_FIG['AQY212G3HS_f5_ifon_mA'], ith_off_T=PM_FIG['AQY212G3HS_f6_ifoff_mA'],
                       t_on_T=PM_FIG['AQY212G3HS_f3_ton_ms'], t_off_T=PM_FIG['AQY212G3HS_f4_toff_ms'],
                       src='ASCTB133E 202602 p.2 table (IFon 1 / 3, IFoff 0.2 min / 0.9 typ mA, Ron 0.08 / 0.15 ohm, '
                           'Ton 2.2 / 7.5, Toff 0.1 / 0.5 ms at 5 mA, IL 100 mA, VL 10 V; Topr -40..105 C); p.3 fig. '
                           '3-6 (T), p.4 fig. 10, 11 (IF), 12 (Coff ~235 pF at 0 V): read here'),
    'TLP3555A': dict(form='A', ron=(0.045, 0.1), coff=250e-12, ton=(0.45e-3, 2.0e-3), toff=(0.2e-3, 1.0e-3), iref=5e-3,
                     ifon=0.3e-3, ifon_max=3e-3, ifoff=0.2e-3, ifoff_min=0.1e-3, test=(20.0, 200.0),
                     on_if=PM_IF_FIT['TLP3555A'][0], off_if=PM_IF_FIT['TLP3555A'][1],
                     ith_on_T=PM_FIG['TLP3555A_f16.1.6_ift_mA'], ith_off_T=None,
                     t_on_T=PM_FIG['TLP3555A_f16.1.8_ton_us'], t_off_T=PM_FIG['TLP3555A_f16.1.8_toff_us'],
                     src='Rev.4.0.A (2026-04-07) p.4-5 tables (IFT (trigger) 0.3 / 3 mA, IFC (return) 0.1 min / 0.2 '
                         'typ mA, Ron 45 / 100 mohm, Coff 250 pF at 0 V, tON 0.45 / 2, tOFF 0.2 / 1 ms at IF 5 mA, RL '
                         '200R, 20 V); p.6-7 fig. 16.1.6 (IFT vs T), 16.1.7 (IF), 16.1.8 (T): read here; the return '
                         'current follows fig. 16.1.6 (ESTIMATE: no IFC vs T figure)'),
}

PM = {}


def set_pm_legacy(flag):
    """switch the PhotoMOS model: True = round 3 exactly, False = round 4. Replaces the base parts' entries in PM in
    place (entries added by other decks stay); call it before decks are built."""
    global PM_LEGACY
    PM_LEGACY = bool(flag)
    os.environ['OM_PM_LEGACY'] = '1' if PM_LEGACY else '0'      # pool()'s spawned workers re-import this module
    for k in set(_PM_R3) | set(_PM_R4):
        PM.pop(k, None)
    PM.update({k: dict(v) for k, v in (_PM_R3 if PM_LEGACY else _PM_R4).items()})


set_pm_legacy(PM_LEGACY)


# ------------------------------------------------------------------------------------------------- round 4 functions
def _tab(tab, T):
    """a figure reading at T divided by its 25 C value (piecewise linear; flat outside the figure's range)"""
    if not tab:
        return 1.0
    xs, ys = [a for a, _ in tab], [b for _, b in tab]
    return float(np.interp(T, xs, ys)) / float(np.interp(25.0, xs, ys))


def _lin_r3(r85, r0, T):
    return (1 + (r85 - 1) * (T - 25) / 60) if T >= 25 else (1 + (r0 - 1) * (25 - T) / 25)


def _pm4(part):
    """the round-4 view of a PM entry; an entry in the round-3 schema (another deck's) gets flat thresholds, IFon,max
    3 mA, IFoff,min 0.4 mA (0.1 mA Toshiba), its a_on power law and its kt_on / kt_off straight lines"""
    p = PM[part]
    if 'ifon_max' in p:
        return p
    q = dict(p)
    tosh = part.upper().startswith('TLP')
    q.update(ifon_max=3e-3, ifoff_min=0.1e-3 if tosh else 0.4e-3, on_if=(0.0, 1.0, p['a_on']), off_if=0.0,
             ith_on_T=None, ith_off_T=None, t_on_T=None, t_off_T=None, _r3_kt=(p['kt_on'], p['kt_off']))
    return q


def pm_thresholds(part, T=25.0, corner='typ'):
    """(operate current, turn-off current) in A at ambient T: THE threshold model of the SPICE element photomos() and
    the tracker pm_track() (round 4). typ: IFon,typ x r_on(T), IFoff,typ x r_off(T); max (slow): IFon,max x r_on(T),
    IFoff,min x r_off(T); min (fast): IFoff,typ x r_off(T) and MIN_HYST x that as the operate current (a unit cannot
    operate below its own turn-off current; the typical one is the fast corner's); fon (fast-on bound): IFoff,min x
    r_off(T) and MIN_HYST x that (the lowest operate current the datasheet allows). r(T): the figure / its 25 C value
    (the turn-off figure where one is published, else the operate one); the limits move with the typical curve."""
    if PM_LEGACY:
        p = PM[part]
        return p['ifon'], p['ifoff']           # round 3's photomos() (typical at every corner); _pm_track_r3 differs
    p = _pm4(part)
    r_on = _tab(p['ith_on_T'], T)
    r_off = _tab(p['ith_off_T'] or p['ith_on_T'], T)
    if corner == 'typ':
        return p['ifon'] * r_on, p['ifoff'] * r_off
    if corner == 'max':
        return p['ifon_max'] * r_on, p['ifoff_min'] * r_off
    if corner == 'min':
        off = p['ifoff'] * r_off
        return MIN_HYST * off, off
    if corner == 'fon':
        off = p['ifoff_min'] * r_off
        return MIN_HYST * off, off
    raise ValueError(corner)


def _kt(p, T):
    """(lit, dark) time ratios at T against 25 C"""
    if '_r3_kt' in p:
        (a85, a0), (b85, b0) = p['_r3_kt']
        return _lin_r3(a85, a0, T), _lin_r3(b85, b0, T)
    return _tab(p['t_on_T'], T), _tab(p['t_off_T'], T)


def _kc(p, corner):
    """(lit, dark) time factors of a corner against the typical datasheet times"""
    if corner == 'typ':
        return 1.0, 1.0
    if corner == 'max':
        return p['ton'][1] / p['ton'][0], p['toff'][1] / p['toff'][0]
    if corner in ('min', 'fon'):
        return TFAST, TFAST
    raise ValueError(corner)


_LATCH_CACHE = {}


def latch_centres(on, off, w=LATCH_W, hw=LATCH_H):
    """(c_on, c_off) in A: where photomos() centres its lit / dark tanh terms so that the latch's static switching
    points are exactly the operate current `on` (dark -> lit: the low branch of h ends) and the turn-off current `off`
    (lit -> dark: the high branch ends). The latch: h settles where g(h) = L + (1 - L)(1 - D) s(h) - h = 0, L =
    sm(I - c_on, w on), D = sm(c_off - I, w off), s(h) = sm(h - 0.5, hw); dark -> lit when g's left minimum rises
    through 0, lit -> dark when its right maximum falls through 0. With the centres on the thresholds themselves (the
    first round-4 run) the folds sat ~0.4 % inside them: a constant 0.997 x operate closed the element but not the
    tracker (pmfix check 'adv'). Solved by bisection + fixed-point iteration to 1e-9 relative; cached."""
    key = (round(on, 15), round(off, 15), w, hw)
    if key in _LATCH_CACHE:
        return _LATCH_CACHE[key]
    th = math.tanh
    wl, wd = w * on, w * off

    def gext(I, con, coff, side):
        A = 0.5 * (1 + th((I - con) / wl))
        B = (1 - A) * 0.5 * (1 - th((coff - I) / wd))
        q = B / (2 * hw)
        if q <= 1.0:                                   # g monotone: one root, judged by g(0.5)
            h = 0.5
        else:
            z = math.acosh(math.sqrt(q))
            h = 0.5 - hw * z if side == 'lo' else 0.5 + hw * z
        return A + B * 0.5 * (1 + th((h - 0.5) / hw)) - h

    def fold(con, coff, side, I0):
        lo, hi = 0.9 * I0, 1.1 * I0
        glo, ghi = gext(lo, con, coff, side), gext(hi, con, coff, side)
        assert glo < 0 < ghi, (on, off, side, glo, ghi)
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if gext(mid, con, coff, side) > 0:
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)

    con, coff = on, off
    for _ in range(60):
        fu, fd = fold(con, coff, 'lo', on), fold(con, coff, 'hi', off)
        con += on - fu
        coff += off - fd
        if abs(on - fu) < 1e-9 * on and abs(off - fd) < 1e-9 * off:
            break
    else:
        raise RuntimeError(f'latch_centres did not converge: {on} {off}')
    _LATCH_CACHE[key] = (con, coff)
    return con, coff


def _edges(p, ron, tsw=20e-6):
    """delays from a timer's end to the datasheet point (the x edge, time constant tsw) and the x values at the points"""
    VL, RL = p['test']
    g_on = 1 / ron
    g_close = (VL / (0.1 * VL) - 1) / RL
    g_open = (1 / 0.9 - 1) / RL
    lg = math.log(g_on / 1e-9)
    xc = math.log(g_close / 1e-9) / lg
    xo = math.log(g_open / 1e-9) / lg
    d_close, d_open = -tsw * math.log(1 - xc), -tsw * math.log(xo)
    if p['form'] == 'A':
        return dict(dl_lit=d_close, dl_dark=d_open, x_lit=xc, x_dark=xo, lg=lg, g_on=g_on)
    return dict(dl_lit=d_open, dl_dark=d_close, x_lit=1 - xo, x_dark=1 - xc, lg=lg, g_on=g_on)


def pm_numbers(part, T=25.0, corner='typ', IFn=None, tsw=20e-6):
    """everything the element and the tracker share (round 4): thresholds, Ron, the lit time at iref and its IF shape,
    the dark time after a lit period at IFn, the edge delays"""
    p = _pm4(part)
    on_th, off_th = pm_thresholds(part, T, corner)
    kon, koff = _kt(p, T)
    con, coff = _kc(p, corner)
    IFn = IFn or p['iref']
    ron = p['ron'][1] if corner == 'max' else p['ron'][0]
    n = dict(form=p['form'], on_th=on_th, off_th=off_th, ron=ron, iref=p['iref'], shape=tuple(p['on_if']),
             ton_ref=p['ton'][0] * con * kon, toff=p['toff'][0] * coff * koff * (IFn / p['iref']) ** p['off_if'],
             IFn=IFn, coff=p['coff'], src=p['src'], tsw=tsw)
    n.update(_edges(p, ron, tsw))
    return n


def _ton_if(n, I):
    c0, c1, a = n['shape']
    return n['ton_ref'] * (c0 + c1 * (n['iref'] / max(I, 1e-4)) ** a)


def pm_times(part, IF=5e-3, T=25.0, corner='typ'):
    """(ton, toff) in s: the lit time at LED current IF and the dark time after a lit period at IF, ambient T, corner"""
    if PM_LEGACY:
        return _pm_times_r3(part, IF, T, corner)
    n = pm_numbers(part, T, corner, IFn=IF)
    return _ton_if(n, IF), n['toff']


def photomos(name, part, corner='typ', T=25.0, IF=None, tsw=20e-6, dc=None):
    """subckt PM_<name> (la lk o1 o2): LED (la -> lk, the DLEDPM card) and the output switch o1-o2. Round 4 (round 3:
    _photomos_r3): 'lit' above the operate current, 'dark' below the turn-off current (pm_thresholds(part, T, corner));
    the latch's tanh terms are centred by latch_centres() so that a constant current switches it exactly at those two
    currents (repair pass: they were centred on the thresholds, which moved the switching points ~0.4 % inside);
    a timer runs at 1 / (ton(IF(t)) - dl) while lit and 1 / (toff(IF) - dl) while dark (IF = the parameter: the LED
    current before it goes dark, default the datasheet's 5 mA); at 1 the output state x moves with a first-order edge
    (tsw) that reaches the datasheet point dl later (form A closes when lit, form B opens). Internal nodes h (latch),
    u / w (timers), x (state) as round 3, so decks' .ic / .nodeset cards still apply. The timer nodes' leak is 1e12
    (round 3: 1e9 on 1 nF, which made a 25 ms lit time 1.3 % long). dc = 1 / 0: pin the state to 'lit (dark) for a
    long time' during the DC operating point only (released after 1 ns): the latch is bistable inside its hysteresis
    band, and a deck whose operating point steps through the band (om_phones3's fault deck at 0 C, or with the 'max'
    band of 0.17-5.1 mA at 85 C) otherwise ends in gmin / source-stepping failures (singular matrix at node h)."""
    if PM_LEGACY:
        assert dc is None, 'round 3 has no DC pin'
        return _photomos_r3(name, part, corner, T, IF, tsw)
    n = pm_numbers(part, T, corner, IF, tsw)
    i = 'I(VF)'
    c0, c1, a = n['shape']
    tonx = (f"(max({n['ton_ref'] * 1e3:.6g}*({c0:.6g}+{c1:.6g}*pow({n['iref']:.6g}/max({i},1e-4),{a:.6g}))"
            f"-{n['dl_lit'] * 1e3:.6g},0.005))")
    toffx = f"{max(n['toff'] - n['dl_dark'], 5e-6) * 1e3:.6g}"
    on_th, off_th = n['on_th'], n['off_th']
    c_on, c_off = latch_centres(on_th, off_th)
    lit = sm(f'{i}-{c_on:.9g}', f'{LATCH_W * on_th:.9g}')
    dark = sm(f'{c_off:.9g}-{i}', f'{LATCH_W * off_th:.9g}')
    xs = 'V(x)' if n['form'] == 'A' else '(1-V(x))'
    return f"""* PhotoMOS {part} '{name}' ({n['form']}), round 4, {corner}, {T} C: operate {on_th * 1e3:.3f} mA, turn-off {off_th * 1e3:.3f} mA,
* (latch tanh centres {c_on * 1e3:.5f} / {c_off * 1e3:.5f} mA put its static switching points on those two currents),
* ron {n['ron']} ohm, Coff {n['coff'] * 1e12:.0f} pF, ton {n['ton_ref'] * 1e3:.3f} ms x ({c0:.4g} + {c1:.4g} (IF / {n['iref'] * 1e3:.0f} mA)^-{a:.4g}),
* toff {n['toff'] * 1e3:.4f} ms after IF {n['IFn'] * 1e3:.2f} mA; source: {n['src']}
.subckt PM_{name} la lk o1 o2
VF la la2 0
DL la2 lk DLEDPM
* lit / dark latch (h), lit timer (u, ms of ton), dark timer (w), output state x (1 = lit long enough)
Bh 0 h I=1m*({lit}+(1-{lit})*(1-{dark})*{sm('V(h)-0.5', '0.05')}-V(h))
Ch h 0 1n
Bu 0 u I=1u*{sm('V(h)-0.5', '0.05')}/{tonx}*{sm('1.5-V(u)', '0.01')}-1m*V(u)*{sm('0.5-V(h)', '0.05')}
Cu u 0 1n
Ru u 0 1e12
Bw 0 w I=1u*{sm('0.5-V(h)', '0.05')}/{toffx}*{sm('1.5-V(w)', '0.01')}-1m*V(w)*{sm('V(h)-0.5', '0.05')}
Cw w 0 1n
Rw w 0 1e12
Bx 0 x I=1n/{tsw}*({sm('V(u)-1', '0.002')}*(1-V(x))-{sm('V(w)-1', '0.002')}*V(x))
Cx x 0 1n
Rx x 0 1e12
BO o1 o2 I=V(o1,o2)*{n['g_on']:.6g}*exp({n['lg']:.6g}*({xs}-1))
CO o1 o2 {n['coff']:.4g}
{_dc_pins(dc)}.ends
"""


def _dc_pins(dc):
    """B sources that hold h, u, w, x at the long-lit (dc = 1) / long-dark (0) state while time < 1 ns (the DC point)"""
    if dc is None:
        return ''
    h, u, w, x = (1, 1.5, 0, 1) if dc else (0, 0, 1.5, 0)
    return ('* DC pin: the operating point is solved with the element lit / dark for a long time; released after 1 ns\n' +
            ''.join(f'BP{k} 0 {k} I=1e3*(1-u(time-1e-9))*({v}-V({k}))\n' for k, v in (('h', h), ('u', u), ('w', w), ('x', x))))


PM_MODELS = '.model DLEDPM D(IS=1.2e-18 N=1.45 RS=1.5)\n'


def pm_track(t, IF, part, corner='typ', T=25.0, IFn=None, start_lit=True, times=False):
    """photomos()'s state machine on a sampled LED current IF (A) at times t (s): the output's conducting state (1 / 0)
    per sample (a transition shows at the first sample at / after it). Round 4: the element's own equations - the latch
    at pm_thresholds() (it flips where the current, linear between samples, crosses the threshold: the element's static
    switching points are put on the same currents by latch_centres()), the lit / dark timers at 1 / (ton(IF) - dl) and
    1 / (toff(IFn) - dl) (both reset at a latch flip), and the output state x integrated as the element's first-order
    edge (tsw), driven up once the lit timer has run out and down once the dark timer has, switched with the element's
    hysteresis at the datasheet points x_lit / x_dark. A partial edge (light back while x moves) is followed as the
    element follows it (repair pass 2026-11-13: the first round-4 tracker dropped such a transition and restarted the
    edge from zero, up to 22 us off the element). start_lit: lit (True) or dark (False) for a long time at t[0].
    times=True: returns (states, [(t, state), ...]) with the computed crossing times. Round 3: _pm_track_r3."""
    if PM_LEGACY:
        assert start_lit and not times, 'round 3 pm_track starts lit only (om_opt4hw.pm_state has its own start state)'
        return _pm_track_r3(t, IF, part, corner, T, IFn)
    n = pm_numbers(part, T, corner, IFn)
    on_th, off_th = n['on_th'], n['off_th']
    tsw, xl, xd = n['tsw'], n['x_lit'], n['x_dark']
    rd = 1.0 / max(n['toff'] - n['dl_dark'], 5e-6)
    rl = lambda I: 1.0 / max(_ton_if(n, I) - n['dl_lit'], 5e-6)
    t = np.asarray(t, float); IF = np.asarray(IF, float)
    st = dict(h=1 if start_lit else 0, u=1.5 if start_lit else 0.0, w=0.0 if start_lit else 1.5,
              x=1.0 if start_lit else 0.0, s=1 if start_lit else 0)
    trans = []
    form_a = n['form'] == 'A'
    out = np.empty(len(t))
    exp, log, sqrt = math.exp, math.log, math.sqrt

    def seg(ta, tb, Ia, Ib):
        """advance over [ta, tb] at the present latch state; I linear from Ia to Ib"""
        L = tb - ta
        if L <= 0:
            return
        if st['h']:
            st['w'] = 0.0
            u = st['u']
            if u >= 1.0:
                t1 = 0.0
            else:
                ra, rb = rl(Ia), rl(Ib)
                du = 0.5 * (ra + rb) * L
                t1 = None
                if u + du >= 1.0:          # u + ra s + A2 s^2 = 1 (the rate linear over the segment)
                    need, A2 = 1.0 - u, (rb - ra) / (2 * L)
                    t1 = min(max(2 * need / (ra + sqrt(max(ra * ra + 4 * A2 * need, 0.0))), 0.0), L)
                st['u'] = min(u + du, 1.5)
            if t1 is not None:
                x0 = st['x']
                if st['s'] == 0 and x0 < xl:
                    tc = t1 + tsw * log((1 - x0) / (1 - xl))
                    if tc <= L:
                        st['s'] = 1
                        trans.append((ta + tc, 1))
                st['x'] = 1 - (1 - x0) * exp(-(L - t1) / tsw)
        else:
            st['u'] = 0.0
            w = st['w']
            if w >= 1.0:
                t1 = 0.0
            else:
                dw = rd * L
                t1 = (1.0 - w) / rd if w + dw >= 1.0 else None
                st['w'] = min(w + dw, 1.5)
            if t1 is not None:
                x0 = st['x']
                if st['s'] == 1 and x0 > xd:
                    tc = t1 + tsw * log(x0 / xd)
                    if tc <= L:
                        st['s'] = 0
                        trans.append((ta + tc, 0))
                st['x'] = x0 * exp(-(L - t1) / tsw)

    for k in range(len(t)):
        if k == 0:
            hk = 1 if IF[0] > on_th else (0 if IF[0] < off_th else st['h'])
            if hk != st['h']:
                st['h'] = hk
                st['u'] = st['w'] = 0.0
        else:
            ta, tb, Ia, Ib = t[k - 1], t[k], IF[k - 1], IF[k]
            thr = on_th if (st['h'] == 0 and Ib > on_th) else (off_th if (st['h'] == 1 and Ib < off_th) else None)
            if thr is None:
                seg(ta, tb, Ia, Ib)
            else:
                f = min(max((thr - Ia) / (Ib - Ia) if Ib != Ia else 0.0, 0.0), 1.0)
                tf, If = ta + f * (tb - ta), Ia + f * (Ib - Ia)
                seg(ta, tf, Ia, If)
                st['h'] = 1 - st['h']
                st['u'] = st['w'] = 0.0          # the timer of the state left is reset, the new one starts from 0
                seg(tf, tb, If, Ib)
        out[k] = st['s'] if form_a else 1 - st['s']
    if times:
        return out, [(a, b if form_a else 1 - b) for a, b in trans]
    return out


def _pm_job(job):
    """round 4: one element in its datasheet test circuit at ambient T (VL / RL of the datasheet; a 5 mA step, or 1.5 x
    the operate current where that is above 5 mA: a 'max' unit at 85 C does not operate at 5 mA)"""
    if PM_LEGACY:
        return _pm_job_r3(job[:2])
    part, corner, T = job
    p = PM[part]
    VL, RL = p['test']
    ift = max(5e-3, 1.5 * pm_thresholds(part, T, corner)[0])
    want_on, want_off = pm_times(part, ift, T, corner)
    t1 = max(10e-3, 4 * want_on + 2e-3)
    t2 = t1 + max(10e-3, 4 * want_off + 2e-3)
    sub = photomos('T', part, corner, T, IF=ift)
    src = (f"IIN 0 la PWL(0 0 1m 0 1.001m {ift:.6g} {t1:.6g} {ift:.6g} {t1 + 1e-6:.6g} 0)\nVCC vl 0 {VL}\nRL vl o1 {RL}\n"
           f"XT la 0 o1 0 PM_T\n")
    d = run(PM_MODELS + sub + src, f'pm4_{part}_{corner}_{T:g}', t2, ['o1'], tstep='2u', tmax='2u',
            ic='v(xt.h)=0 v(xt.u)=0 v(xt.w)=1.5 v(xt.x)=0')
    t, v = d['t'], d['o1']
    if p['form'] == 'A':
        on = cross(t, v, 0.1 * VL, rising=False)
        off = cross(t, v, 0.9 * VL, after=t1, rising=True)
    else:
        on = cross(t, v, 0.9 * VL, rising=True)
        off = cross(t, v, 0.1 * VL, after=t1, rising=False)
    on = None if on is None else on - 1.001e-3
    off = None if off is None else off - (t1 + 1e-6)
    return dict(part=part, corner=corner, T=T, IF=ift, ton=on, toff=off, want_on=want_on, want_off=want_off)


def pm_check(temps=(0.0, 25.0, 85.0), parts=None):
    """(4) each element in its datasheet test circuit (IF 5 mA step, VL / RL of the datasheet): round 3 at 25 C, typ /
    max (its own numbers); round 4 at every corner and the given temperatures, against pm_times()"""
    if PM_LEGACY:
        return _pm_check_r3()
    rows = pool(_pm_job, [(p, c, T) for p in (parts or list(_PM_R4)) for c in PM_CORNERS for T in temps])
    for r in rows:
        assert r['ton'] is not None and r['toff'] is not None, r
        assert abs(r['ton'] - r['want_on']) < 0.01 * r['want_on'] + 5e-6, r
        assert abs(r['toff'] - r['want_off']) < 0.01 * r['want_off'] + 5e-6, r
    return rows


# ===================================================================== reduced deck (PWL bus) and (6) the timing table
DRV_MODELS = ('beh0', 'beh3', 'bds0', 'bdm0')
CROW_LOG = {'beh0': 1.98e-3, 'bds0': 3.45e-3}     # crow_realbus.log (critic2): main L Sense > 10 mV after the -V crowbar
STRING_IF = {'c1': 10.83e-3, 'c3': 8.68e-3}       # om_ssr.out (Q1 switching): A string currents at 17 V
MT60 = 16.1145                                     # steady_mt() (section (3)); asserted in __main__


def dut_text(model):
    """om_rails.py's main-L DUT on +/-VA (post-amp, 47R, 100u + 47K, DRV135, 22R + 10u Sense loop, BAV199, 10K + 100p)"""
    import om_rails, om_drv
    return (f"{om_rails.drvtext(model)}\n{om_drv.OA}\n.param hopa=0.6\nBGA vap 0 I=max(0,V(vap)-5.1)/4.7k\n"
            f"{om_rails.dut('', 'vap', 'van')}.model DBAV D(IS=2e-12 N=1.4 RS=1 CJO=1.5p)\n")


def reduced(name, model='beh0', coils=None, extra='', mt=None, window=None, tmax='10u'):
    """the event replayed: PWL bus (deck t = 0 at t_ev - PRE) + control() + the main-L DUT; returns (data, t_event)"""
    z = bus_event(name)
    tev = float(z['t_ev']) - float(z['t'][0])
    coils = DIP_COILS if coils is None else coils
    txt, names = control(coils=coils)
    tstop = window if window is not None else float(z['t'][-1] - z['t'][0])
    vecs = VEC_CTRL + ['op', 'on', 'vap', 'van'] + [f'{n.lower()}_{s}' for n in names for s in ('sno', 'snc')]
    d = run(bus_pwl(name) + txt + dut_text(model) + extra, f'red_{name}_{model}', tstop, vecs, tstep=tmax, tmax=tmax,
            ic=f'v(mute_t)={mt or MT60:.6f} ' + ' '.join(g6k_ic(n, True) for n in names))
    return d, tev, names


def first_move(d, tev, thr):
    t = d['t']
    pre = (t > tev - 4e-3) & (t < tev)
    dif, cm = d['op'] - d['on'], (d['op'] + d['on']) / 2
    d0, c0 = dif[pre].mean(), cm[pre].mean()
    k = np.where(((np.abs(dif - d0) > thr) | (np.abs(cm - c0) > thr)) & (t >= tev))[0]
    return float(t[k[0]] - tev) if len(k) else None


def _ivs(t, cond, tev):
    return [(a - tev, None if b is None else b - tev) for a, b in intervals(t, cond) if b is None or b >= tev - 1e-5]


def _red_job(job):
    name, model, with_coils = job
    d, tev, names = reduced(name, model, coils=None if with_coils else [])
    t = d['t']
    r = dict(name=name, model=model, m10=first_move(d, tev, 0.010), m100=first_move(d, tev, 0.100))
    if with_coils:
        f = lambda x, lv, rising: (lambda c: None if c is None else c - tev)(cross(t, x, lv, after=tev - 1e-4, rising=rising))
        q1 = d['rly_drv'] < 0.5 * np.maximum(d['vbusp'], 0.5)          # Q1 conducting: the coils' low side pulled down
        r.update(rok=f(d['rail_ok'], 0, False), go=f(d['mute_go'], 0, False),
                 bmin=(float(d['vbusp'][t >= tev].min()), float(d['vbusn'][t >= tev].max())),
                 rok_iv=_ivs(t, d['rail_ok'] < 0, tev), go_iv=_ivs(t, d['mute_go'] < 0, tev), q1off_iv=_ivs(t, ~q1, tev))
        r['drv'] = r['q1off_iv'][0][0] if r['q1off_iv'] and r['q1off_iv'][0][0] >= -1e-5 else None
        for c, n in zip(DIP_COILS, names):
            r[('no', c['L'], c['mech'])] = _ivs(t, d[f'{n.lower()}_sno'] < 0.5, tev)
            r[('nc', c['L'], c['mech'])] = _ivs(t, d[f'{n.lower()}_snc'] > 0.5, tev)
        # LED strings on RLY_DRV (om_ssr.py): c1 = +VBUS - 2 x 560R - 4 LEDs - RLY_DRV (10.8 mA at 17 V); c3's A string
        # ~ +VBUS - 2 x 680R - 4 LEDs - RLY_DRV (8.7 mA; its bbm network Q2 / R_g / C_g NOT modelled here); VF 1.15 V each
        i1 = np.maximum(0, d['vbusp'] - 4 * 1.15 - d['rly_drv']) / 1120
        i3 = np.maximum(0, d['vbusp'] - 4 * 1.15 - d['rly_drv'] - 0.1) / 1360
        pm = {}
        for lab, part, I, IFn in (('A c1', 'AQW212S', i1, STRING_IF['c1']), ('A c3', 'AQW212S', i3, STRING_IF['c3']),
                                  ('B TLP4176A', 'TLP4176A', i3, STRING_IF['c3']), ('B AQY412S', 'AQY412S', i3, STRING_IF['c3']),
                                  ('phones AQV252G3S', 'AQV252G3S', i3, STRING_IF['c3'])):
            for corner in ('typ', 'max'):
                for T in ((0, 25, 85) if lab.startswith('A') else (25,)):
                    st = pm_track(t, I, part, corner, T, IFn)
                    form = PM[part]['form']
                    pm[(lab, corner, T)] = _ivs(t, st < 0.5 if form == 'A' else st > 0.5, tev)   # A open / B closed
        r['pm'] = pm
    return r


MAIN_EVENTS = ('crow_n', 'crow_p', 'off_pfirst', 'off_nfirst', 'off_tog', 'lrs_a', 'lrs_b')


def validate_reduction():
    """the replay against the full model and crow_realbus.log: main-L Sense first move (> 10 mV) after the -V crowbar"""
    out = {}
    for model in ('beh0', 'bds0'):
        d, tev, _ = reduced('crow_n', model, coils=[], window=PRE + 0.03)
        out[model] = first_move(d, tev, 0.010)
        assert abs(out[model] - CROW_LOG[model]) < 0.1e-3, (model, out[model], CROW_LOG[model])
    z = bus_event('crow_n')
    t = z['t_full']; tev = float(z['t_ev'])
    full = first_move(dict(t=t, op=z['op'], on=z['on']), tev, 0.010)
    assert abs(full - CROW_LOG['beh0']) < 0.1e-3
    out['full_beh0'] = full
    return out


def timing():
    jobs = [(n, 'beh0', True) for n in EVENTS if not n.startswith(('ramp', 'late'))]
    jobs += [(n, m, False) for n in MAIN_EVENTS for m in DRV_MODELS[1:]]
    return pool(_red_job, jobs, allow_fail=True)


def print_timing(rows, val, pmrows):
    print('=== (5) the bus: om_rails.py\'s full PSU + 2 m cable + console (beh0 DUT; as built, no relay), each event once from '
          'power-up,\n    the event at 1.6 s (power-up events from 0); +/-VBUS at J1 after D1 / D2 cached in raw/om_ctrl_bus/<event>.npz '
          '(decimated to 1 mV)\n    and replayed by bus_pwl() as PWL sources (the reduction). Validation, main L Sense first move > 10 mV '
          'after the -V crowbar:')
    print(f'    full model (this run, beh0) {val["full_beh0"] * 1e3:.2f} ms; reduction beh0 {val["beh0"] * 1e3:.2f} ms, bds0 '
          f'{val["bds0"] * 1e3:.2f} ms; crow_realbus.log +1.98 / +3.45 ms (asserted within 0.1 ms).')
    print('    Events (bus minimum after the event, V):')
    by = {}
    for r in rows:
        if isinstance(r, SimError):
            continue
        by.setdefault(r['name'], {})[r['model']] = r
    for n, e in EVENTS.items():
        if n.startswith(('ramp', 'late')):
            z = bus_event(n)
            print(f'      {n:14s} {e["what"]:48s} (power-up: cached from t = 0, {len(z["t"])} points)')
            continue
        r = by.get(n, {}).get('beh0')
        if r:
            print(f'      {n:14s} {e["what"]:48s} +VBUS min {r["bmin"][0]:+6.2f} V, -VBUS max {r["bmin"][1]:+6.2f} V')
    print()
    print('=== (6) THE COMMON TIMING TABLE (intervals in ms after the event starts: the SCR firing, the SMPS output starting to\n'
          '    fall, the sag or the J1 opening starting; "end" = until the window ends: crowbar, sag, J1 the event + 60 ms, mains-off\n'
          '    and LRS + 300 ms). Component-level control (om_ctrl) on the replayed bus, MUTE_T at its 60 s state; G6K at 25 C mean\n'
          '    thresholds, commit 1, no bounce (ESTIMATES: L not published). RAIL_OK low = V < 0; MUTE_GO low = V < 0; Q1 off =\n'
          '    RLY_DRV above half of +VBUS. PhotoMOS: photomos()\'s state machine (pm_track) on the LED current of a c1 string\n'
          '    (+VBUS - 1120R - 4 LEDs - RLY_DRV, 10.8 mA) or a c3 A string (1360R, 8.7 mA; c3\'s bbm network NOT modelled); B and\n'
          '    the phones part on the c3 current. "A open" / "B closed" / "phones open" intervals; outside them A conducts.')
    fm = lambda x: '-' if x is None else f'{x * 1e3:.2f}'
    fi = lambda ivs: ','.join(f'{x * 1e3:.2f}-' + ('end' if y is None else f'{y * 1e3:.2f}') for x, y in ivs) if ivs else '-'
    for n in EVENTS:
        r = by.get(n, {}).get('beh0')
        if not r or not r['rok_iv']:
            if r:
                print(f'    {n:14s} RAIL_OK never low: nothing moves')
            continue
        print(f'    {n:14s} RAIL_OK low {fi(r["rok_iv"])}; MUTE_GO low from {fm(r["go"])}; Q1 off {fi(r["q1off_iv"])}')
        for L in LS:
            print(f'    {"":14s}   G6K {L:.1f} H: NO open typ {fi(r[("no", L, "typ")])}, max {fi(r[("no", L, "max")])}; '
                  f'NC closed typ {fi(r[("nc", L, "typ")])}, max {fi(r[("nc", L, "max")])}')
        pm = r['pm']
        for lab in ('A c1', 'A c3'):
            print(f'    {"":14s}   {lab} AQW212S open: ' + '; '.join(f'{c} {T} C {fi(pm[(lab, c, T)])}' for c in ('typ', 'max')
                                                                     for T in (0, 25, 85)))
        print(f'    {"":14s}   B closed: TLP4176A typ {fi(pm[("B TLP4176A", "typ", 25)])}, max {fi(pm[("B TLP4176A", "max", 25)])}; '
              f'AQY412S typ {fi(pm[("B AQY412S", "typ", 25)])}, max {fi(pm[("B AQY412S", "max", 25)])}; phones AQV252G3S open '
              f'typ {fi(pm[("phones AQV252G3S", "typ", 25)])}, max {fi(pm[("phones AQV252G3S", "max", 25)])}')
    print('\n    Main L Sense node first move (diff or CM, un-muted, no output switch: what any switch must beat), > 10 mV / > 100 mV:')
    print(f'    {"event":14s} ' + ' '.join(f'{m:>13s}' for m in DRV_MODELS))
    for n in MAIN_EVENTS + tuple(x for x in EVENTS if x.startswith(('sag', 'open'))):
        cells = []
        for m in DRV_MODELS:
            r = by.get(n, {}).get(m)
            cells.append(f'{fm(r["m10"]):>6s}/{fm(r["m100"]):<6s}' if r else f'{"":>13s}')
        print(f'    {n:14s} ' + ' '.join(cells))
    print('    PHO (phones amp output; not in this deck): om_phones2.out section (d) / round-1 checker: first move > 10 mV 6.5 ms (ti) /\n'
          '    7.8-8.2 ms (beh) after a 1 ms crowbar, 6.8-9.0 ms with the console capacitance holding the bus up.')
    print()
    if PM_LEGACY:
        print('=== (4) PhotoMOS elements in their datasheet test circuits (IF 5 mA step; Panasonic VL 10 V / RL 100R, Toshiba 20 V / 200R;\n'
              '    25 C): times to the datasheet point (form A: 10 % on / 90 % off; form B: 90 % open / 10 % closed), model vs datasheet, ms')
    else:
        print('=== (4) PhotoMOS elements (round 4: om_pmfix.py) in their datasheet test circuits (IF 5 mA step; Panasonic VL 10 V /\n'
              '    RL 100R, Toshiba 20 V / 200R) at 0 / 25 / 85 C: times to the datasheet point (form A: 10 % on / 90 % off; form B:\n'
              '    90 % open / 10 % closed), element vs pm_times() (the datasheet value at 25 C scaled by the figures and the corner), ms')
    for r in pmrows:
        tt = f' {r["T"]:3.0f} C {r["IF"] * 1e3:4.1f} mA' if 'T' in r else ''
        print(f'    {r["part"]:11s} {r["corner"]:3s}{tt}: lit {r["ton"] * 1e3:6.3f} (ds {r["want_on"] * 1e3:6.3f}), dark {r["toff"] * 1e3:6.3f} '
              f'(ds {r["want_off"] * 1e3:6.3f})')
    print('    Sources and ESTIMATES per part:')
    for p, v in PM.items():
        print(f'      {p}: {v["src"]}')
    print()


def print_dip_sens(rows0, rows1):
    """commit 0 vs 1 for start (b): which relays still transfer"""
    print('=== (3b) sensitivity, start (b) (60 s after un-mute): commit 0 (a coil current back past the other threshold before the\n'
          '    leaving contact moves cancels the transfer) against commit 1 (the table above). NC closed intervals, ms from the dip\n'
          '    start, per relay; only the dips whose drive returned at once (no re-arm).')
    k1 = {(r['rail'], r['level'], r['ms']): r for r in rows1 if r['start'] == 'b'}
    for r in sorted([x for x in rows0 if x['start'] == 'b' and 't_rearm' not in x], key=lambda x: (x['rail'], abs(x['level']), x['ms'])):
        r1 = k1.get((r['rail'], r['level'], r['ms']))
        cells = []
        for L in LS:
            for m in ('typ', 'max'):
                c0 = fmt_iv(r['rel'][(L, m)]['nc_closed'], 0, None)
                c1 = fmt_iv(r1['rel'][(L, m)]['nc_closed'], 0, None) if r1 else '?'
                cells.append(f'{c0} ({c1})')
        print(f'  {r["rail"]} {r["level"]:+8.3f} V {r["ms"]:5.1f} ms | ' + ' | '.join(cells))
    print('  (each cell: commit 0 (commit 1); columns L 0.4 typ, 0.4 max, 1 typ, 1 max, 3 typ, 3 max)')
    print()


if __name__ == '__main__':
    sec = set(sys.argv[1:]) or {'valid', 'relay', 'dip', 'bus', 'pm', 'timing'}
    t_start = time.time()
    print('om_ctrl.py (round 3, item ctrl), ngspice', subprocess.run(['ngspice', '-v'], capture_output=True, text=True)
          .stdout.split('\n')[1].strip()[:40], '- every run checked: no abort / timestep / singular-matrix message, time '
          'vector to tstop, no interp / linearize')
    print()
    v = None
    if sec & {'valid', 'dip'}:
        v = valid(); print_valid(v)
    if 'relay' in sec:
        ds, rr = relay(); print_relay(ds, rr)
    if 'dip' in sec:
        thr = thresholds(); mt_b = steady_mt()
        assert abs(mt_b - MT60) < 1e-3, mt_b
        mts = dict(a=v[0]['mt_100ms'], b=mt_b)
        rc = rearm_check(mt_b)
        rows = dips(mts, thr)
        print_dips(rows, mts, thr, rc)
        rows0 = dips(dict(b=mt_b), thr, commit=0)
        print_dip_sens(rows0, rows)
    if 'bus' in sec:
        fails = bus()
        assert not fails, fails
    if sec & {'timing', 'pm'}:
        val = validate_reduction()
        rows = timing()
        pm = pm_check()
        print_timing(rows, val, pm)
    print(f'rejected runs: {len(REJECTED)} {REJECTED}; wall {time.time() - t_start:.0f} s')
