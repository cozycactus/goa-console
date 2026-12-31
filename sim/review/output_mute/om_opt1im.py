"""Output mute without relays in the signal path (docs/proposals/output_mute_proposal.md), round 3, item "opt1im":
option 1 (K1-K6 rewired as shunts: COM on the line, NC to GNDA, NO unused) + the relay-free input mute of round 2
(om_inmute.py: a J112 ladder 'pre' each pot wiper, all gates on MGATE), closing the round-2 critic's gaps 1 and 3.

Run:  cd sim/review/output_mute && python3 om_opt1im.py [SECTION ...] > om_opt1im.out
      SECTION = gate (a1 + a2), gate2 (a1b), dipctl (b1), dipsens (b1s), dipdrv (b2), events (c + c2), tiponly (the tip
      runs of c2 / d-i), crmono (d), soft (e), depth (f), place (g: tools/freespot.py through KiCad's python, $KPY, on a
      scratch copy of the board in $OM_PLACE_DIR, default raw/om_opt1im_place), parts (h); none = all (in the order
      gate dipctl dipdrv events crmono soft depth parts place dipsens gate2 tiponly).
      om_opt1im.out on disk was assembled from one run per section (2026-11-13). Raw files: raw/om_ctrl_opt1im_<tag>_<pid>.*,
      deleted after reading. At most OM_JOBS ngspice processes (default 2).
RESULT IN ONE LINE: v3 (and v3b = v3 with Rd 12K, recommended) fixes both round-2 gaps: no engage on +VBUS sags, and no
      NC closed while the input plays after any RAIL_OK dip; what stays is the input mute's own release tail.

WHAT IS NEW HERE (everything else is imported, nothing imported is edited):
  om_ctrl.control()      the as-built mute control at component level (master.net values), the G6K model (om_ctrl.g6k:
                         L 0.4 / 1 / 3 H, mechanics typ / max, commit, bounce), the cached master bus (om_ctrl.bus_pwl),
                         the run() validity checks (no abort message, time vector to tstop, no interp / linearize).
  drive_text(q)          the input mute's gate drive on that control. Two versions:
    v2  round 2 (om_inmute.py GDEF): MUTE_GO - Rd 10K (Dd across) - GD, Cd 2.2u to +VL, BZT52C3V3 - Rb2 2K2 - Qe
        (MMBT3906, emitter GNDD) base; Rbias 100K to -VL; Df + Rf 10K from the base to RAIL_OK; Dbc; Reng 470R, Cg 47n,
        Rrel 47K to -VL, Dcl.
    v3  this item: Cd returned to GNDD (a +VL sag no longer pulls GD down: the engage depends only on RAIL_OK / MUTE_GO),
        and a reset of the delay on ANY RAIL_OK low: Qr (MMBT3906) E = GD, C = -VL, B - Dr (1N4148) - Rr 22K - RAIL_OK,
        Rbe 100K B-E, so every release waits the full delay after RAIL_OK has come back (the round-2 drive released
        0.1-0.8 ms after RAIL_OK returned while a G6K NC could still be closed).
  the DUT text          main L / C/R / mono / phones-less: wiper source - ladder B (1K + 1K, F card) - 2.2u film - post-amp
                         (om_shunt.OAX) - (main: 47R, 100u, POST 47K || 10K mono) - DRV135 (om_shunt.DRVB = beh0 with rail
                         currents and pin diodes, or TI's macro patched by tipatch.py = tip) - 22R + 10u / 10.2u per leg -
                         Sense node = the line - G6K contacts (COM on the line, NC to GNDA) - BAV199 to +/-VA - 10K + 100p.
Models and labels: beh0 (om_shunt.DRVB, vmin 0), tip (TI DRV134 patched; +0.78 dB gain error not normalised), J112 F
card (Fairchild MMBFJ112), P1 / P5 (onsemi corners on the F card), the control's sim/mute.cir devices, MMBT3906 = the
2N3906 LTspice card (om_inmute.MODELS_CTL), BZT52C3V3 = om_inmute's DZ33 (sharp) or a soft knee (NBV 3 / 8).
"""
import os, sys, math, json, time, subprocess, itertools
import re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import om_ctrl as oc                       # noqa: E402
import om_inmute as im                     # noqa: E402  (imports om_drv, om_shunt, tipatch; edits nothing)
import om_shunt                            # noqa: E402
import tipatch                             # noqa: E402

RAW = oc.RAW
JOBS = int(os.environ.get('OM_JOBS', '2'))
JLIB = im.JLIB
MT60, MT100MS = oc.MT60, 6.4173           # MUTE_T 60 s / 0.1 s after un-mute (om_ctrl section (3) header)
VGS = (1.0, 1.68, 2.06, 5.0)              # |VGS(off)|: J112 range ends and the F / L cards

EXTRA_MODELS = """* om_opt1im: models used beside om_ctrl.MODELS (om_inmute.MODELS_CTL: BZT52C3V3, 2N3906 card)
.model DZ33 D(BV=3.3 IBV=5m IS=1e-14 RS=20)
.model DZ33S3 D(BV=3.3 IBV=5m IS=1e-14 RS=20 NBV=3)
.model DZ33S8 D(BV=3.3 IBV=5m IS=1e-14 RS=20 NBV=8)
.model Q3906 PNP(IS=1.41f XTI=3 EG=1.11 VAF=18.7 BF=180.7 NE=1.5 ISE=0 IKF=80m XTB=1.5 BR=4.977 NC=2 ISC=0 IKR=0 RC=2.5
+ CJC=9.728p MJC=.5776 VJC=.75 FC=.5 CJE=8.063p MJE=.3677 VJE=.75 TR=33.42n TF=179.3p ITF=.4 VTF=4 XTF=6 RB=10)
"""

# ------------------------------------------------------------------------------------------------- the gate drives
V2 = dict(ver='v2', rd=10e3, cd=2.2e-6, cdref='vlp', rb2=2.2e3, rbias=100e3, rf=10e3, reng=470, cg=47e-9, rrel=47e3,
          zen='DZ33', reset=0)
V3 = dict(V2, ver='v3', cdref='0', reset=1, rr=22e3, rbe=100e3, rqc=0.0)


def drive_text(q, mg='mg'):
    """the gate drive on om_ctrl.control()'s nodes (mute_go, rail_ok, vlp, vln; GNDD = GNDA = 0); MGATE = mg"""
    q = dict(q)
    L = [f"* ---- input-mute gate drive {q['ver']} (Cd to {'+VL' if q['cdref'] == 'vlp' else 'GNDD'}"
         f"{', RAIL_OK reset Qr' if q['reset'] else ''})",
         f"RD mute_go gd {q['rd']}", f"CD gd {q['cdref']} {q['cd']}", "DD gd mute_go D1N4148",
         (f"DZR gdz gd {q['zen']}" if q['zen'] else 'RZR gd gdz 1m'), f"RB2 gdz qeb {q['rb2']}",
         f"RBIAS qeb vln {q['rbias']}", "DF qeb dfk D1N4148", f"RF dfk rail_ok {q['rf']}", "DBC qeb 0 D1N4148",
         "QE qec qeb 0 Q3906", f"RENG qec {mg} {q['reng']}", f"CG {mg} 0 {q['cg']}", f"RREL {mg} vln {q['rrel']}",
         f"DCL vln {mg} D1N4148"]
    if q['reset']:
        coll = 'vln' if not q['rqc'] else 'qrc'
        L += [f"QR {coll} qrb gd Q3906", f"RBE qrb gd {q['rbe']}", "DR qrb drk D1N4148", f"RR drk rail_ok {q['rr']}"]
        if q['rqc']:
            L.append(f"RQC qrc vln {q['rqc']}")
    return '\n'.join(L) + '\n'


def jfet_load(n=12, lad=(1000, 1000), mg='mg', jm='J112F'):
    """n ladder JFETs on MGATE (their gate charge is the drive's load); drains through the ladder to a 1K 'wiper'"""
    L = ['* ---- the other ladders on MGATE (load only)']
    for i in range(n // 2):
        L += [f'RWL{i} 0 wl{i} 1k', f'RAL{i} wl{i} al{i} {lad[0]}', f'JAL{i} al{i} {mg} 0 {jm}',
              f'RBL{i} al{i} bl{i} {lad[1]}', f'JBL{i} bl{i} {mg} 0 {jm}']
    return '\n'.join(L) + '\n'


def coils_list(variants=('0.4typ', '0.4max', '1typ', '1max', '3typ', '3max'), bounce=0.0, T=25.0, commit=1):
    out = []
    for v in variants:
        L = float(v[:-3]); m = v[-3:]
        out.append(dict(name='K' + v.replace('.', 'p'), L=L, mech=m, bounce=bounce, T=T, commit=commit))
    return out


VEC_G = ['rail_ok', 'mute_t', 'mute_go', 'rly_drv', 'vlp', 'vln', 'vbusp', 'vbusn', 'gd', 'qeb', 'mg']


def ctl_deck(src, q, coils, jload=True, extra=''):
    txt, names = oc.control(coils=coils, isnk=q.get('isnk', '16m'))
    return (f'.include {JLIB}\n{EXTRA_MODELS}{src}{txt}{drive_text(q)}' + (jfet_load() if jload else '') + extra,
            names)


def ctl_run(src, q, coils, tag, tstop, mt, energised, tmax='10u', extra='', vecs=(), jload=True):
    text, names = ctl_deck(src, q, coils, jload, extra)
    ic = f'v(mute_t)={mt:.6f} ' + ' '.join(oc.g6k_ic(n, energised) for n in names)
    v = list(VEC_G) + [f'{n.lower()}_{s}' for n in names for s in ('sno', 'snc')] + list(vecs)
    d = oc.run(text, f'opt1im_{safe_tag(tag)}', tstop, v, tstep=tmax, tmax=tmax, ic=ic)
    return d, names


def released(t, mg, vgs, after=None):
    """intervals where a JFET of |VGS(off)| = vgs is pinched off (MGATE below -vgs): the input plays"""
    return oc.intervals(t, mg < -vgs)


def fmt(ivs, t0, scale=1e3, nd=2):
    if not ivs:
        return '-'
    return ','.join(f'{(a - t0) * scale:.{nd}f}-' + ('end' if b is None else f'{(b - t0) * scale:.{nd}f}') for a, b in ivs)


def overlap(a, b, tend):
    """total length of the intersection of two interval lists (None = until tend)"""
    s = 0.0
    for a0, a1 in a:
        a1 = tend if a1 is None else a1
        for b0, b1 in b:
            b1 = tend if b1 is None else b1
            s += max(0.0, min(a1, b1) - max(a0, b0))
    return s


def safe_tag(s):
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', str(s))


def hdr(s):
    print('\n' + s, flush=True)


def pool(fn, jobs, workers=None):
    return oc.pool(fn, jobs, workers=workers or JOBS, allow_fail=True)


# ===================================================================================================== (a) gate drive
SRC17 = 'VBP vbusp 0 17\nVBN vbusn 0 -17\n'
SRC191 = 'VBP vbusp 0 19.1\nVBN vbusn 0 -19.1\n'
UPC = coils_list(bounce=3.0)            # six G6K variants, 3 ms bounce on every closure (datasheet max, p.1)


def _up_job(job):
    """power-up release: rails steady, MUTE_T 45 mV under VREF6 (MUTE_GO rises ~20 ms in), relays at rest, gates muted"""
    name, q, isnk = job
    extra = ''
    src = SRC17
    text, names = ctl_deck(src, q, UPC)
    if isnk != '16m':
        text = text.replace('isnk=16m', f'isnk={isnk}')
    ic = 'v(mute_t)=6.15 ' + ' '.join(oc.g6k_ic(n, False) for n in names)
    v = list(VEC_G) + [f'{n.lower()}_{s}' for n in names for s in ('sno', 'snc')] + ['v(cd_v)']
    text += f"BCDV cd_v 0 V=V(gd)-V({q['cdref']})\n"
    d = oc.run(text, f'opt1im_up_{safe_tag(name)}', 0.16, v, tstep='10u', tmax='10u', ic=ic)
    t = d['t']
    g0 = oc.cross(t, d['mute_go'], 3.0, rising=True)
    r = dict(name=name, g0=g0, go_lo=float(d['mute_go'][t < g0 - 1e-3].min()), go_hi=float(d['mute_go'][-1]),
             gd_lo=float(d['gd'][t < g0 - 1e-3].min()), gd_hi=float(d['gd'][-1]), qeb_hi=float(d['qeb'][-1]),
             mg_muted=(float(d['mg'][t < g0].min()), float(d['mg'][t < g0].max())), mg_play=float(d['mg'][-1]),
             cdv=float(np.max(np.abs(d['cd_v']))))
    r['rel'] = {v_: (lambda c: None if c is None else c - g0)(oc.cross(t, -d['mg'], v_, after=g0, rising=True))
                for v_ in VGS}
    nc, nolast = [], []
    for n in names:
        nc.append(oc.cross(t, d[f'{n.lower()}_snc'], 0.5, after=g0, rising=False) - g0)
        ups = oc.intervals(t, d[f'{n.lower()}_sno'] > 0.5)
        nolast.append(ups[-1][0] - g0 if ups else None)
    r['nc_open'], r['no_last'] = nc, nolast
    return r


def gate():
    hdr('=== (a) GATE DRIVE: v2 (round 2, om_inmute GDEF) against v3 (this item). Component-level control (om_ctrl.control,\n'
        '    master.net values), twelve J112 (F card) on MGATE, six G6Ks on Q1 (L 0.4 / 1 / 3 H x mechanics typ / max, 25 C, mean\n'
        '    thresholds, commit 1, 3 ms bounce on every closure: om_ctrl.g6k). ESTIMATES: the G6K model (L not published).')
    print('    v2: MUTE_GO - Rd 10K (Dd) - GD, Cd 2.2u to +VL - BZT52C3V3 - Rb2 2K2 - Qe base; Rbias 100K to -VL; Df + Rf 10K to RAIL_OK;\n'
          '        Dbc; Qe MMBT3906 (E GNDD) - Reng 470R - MGATE; Cg 47n; Rrel 47K to -VL; Dcl.\n'
          '    v3: v2 with Cd returned to GNDD, plus the reset: Qr MMBT3906 (E = GD, C = -VL, B - Dr 1N4148 - Rr 22K - RAIL_OK, Rbe 100K\n'
          '        B-E): any RAIL_OK low pulls GD towards -VL, so every release waits the full Rd x Cd delay after RAIL_OK returns.')
    # ---- (a1) power-up release timing and the corners
    variants = [('v2', V2, '16m'), ('v3', V3, '16m'), ('v3 zener NBV 3', dict(V3, zen='DZ33S3'), '16m'),
                ('v3 zener NBV 8', dict(V3, zen='DZ33S8'), '16m'), ('v3 Rbias open', dict(V3, rbias=1e12), '16m'),
                ('v3 Cd -20 %', dict(V3, cd=1.76e-6), '16m'), ('v3 Cd +20 %', dict(V3, cd=2.64e-6), '16m'),
                ('v3 Cd 1.0u (X7R derated)', dict(V3, cd=1.0e-6), '16m'), ('v3 Rd 8K2', dict(V3, rd=8.2e3), '16m'),
                ('v3 LM393 6 mA sink', V3, '6m'), ('v3 no zener', dict(V3, zen=''), '16m'),
                ('v3 reset Rr 47K', dict(V3, rr=47e3), '16m'), ('v3 Qr collector 220R', dict(V3, rqc=220.0), '16m')]
    res = pool(_up_job, variants)
    hdr('(a1) Power-up release. Rails steady at +/-17 V; MUTE_T starts 45 mV under VREF6, so MUTE_GO rises ~20 ms into the run with the\n'
        '     relays at rest and the gates muted. Times in ms after MUTE_GO passes +3 V. "NC open" = first opening of each relay\'s NC\n'
        '     (L 0.4 typ / 0.4 max / 1 typ / 1 max / 3 typ / 3 max); "NO settled" = the NO\'s last closure after its 3 ms bounce; JFET\n'
        '     released = MGATE below -|VGS(off)| for 1 / 1.68 / 2.06 / 5 V parts; margin = the -1 V part\'s release minus the latest\n'
        '     NO settling (the brief: >= ~14 ms). Levels: MUTE_GO / GD muted (min) and playing (end), Qe base playing, MGATE.')
    print(f'  {"variant":28s} {"NC open (6 relays)":>34s} {"NO settled max":>14s} {"JFET released -1/-1.68/-2.06/-5 V":>34s} '
          f'{"margin":>7s} | {"GO lo/hi":>13s} {"GD lo/hi":>13s} {"Qe B":>6s} {"MGATE muted / play":>20s} {"|Cd| max":>8s}')
    A1 = {}
    for (name, q, isnk), r in zip(variants, res):
        if isinstance(r, oc.SimError):
            print(f'  {name:28s} FAILED {str(r)[:120]}'); continue
        A1[name] = r
        nol = max(x for x in r['no_last'] if x is not None)
        rel = r['rel']
        mar = (rel[1.0] - nol) * 1e3 if rel[1.0] is not None else float('nan')
        print(f'  {name:28s} {" ".join(f"{x * 1e3:4.2f}" for x in r["nc_open"]):>34s} {nol * 1e3:14.2f} '
              f'{" / ".join("--" if rel[v] is None else f"{rel[v] * 1e3:5.1f}" for v in VGS):>34s} {mar:7.1f} | '
              f'{r["go_lo"]:+6.2f}/{r["go_hi"]:+5.2f} {r["gd_lo"]:+6.2f}/{r["gd_hi"]:+5.2f} {r["qeb_hi"]:+6.2f} '
              f'{r["mg_muted"][0]:+6.3f}..{r["mg_muted"][1]:+6.3f}/{r["mg_play"]:+6.2f} {r["cdv"]:8.2f}')
    # Cd's voltage with the rails at the crowbar threshold (19.1 V): muted and playing DC states
    def cdv(q, src, mt):
        text, names = ctl_deck(src, q, coils_list())
        text += f"BCDV cd_v 0 V=V(gd)-V({q['cdref']})\n"
        d = oc.run(text, f'opt1im_cdv_{q["ver"]}', 2e-3, ['cd_v', 'gd', 'mute_go'], tstep='10u', tmax='10u',
                   ic=f'v(mute_t)={mt} ' + ' '.join(oc.g6k_ic(n, mt > 7) for n in names))
        return float(d['cd_v'][-1]), float(d['gd'][-1])
    print('  Cd voltage (DC), V: ' + '; '.join(
        f'{q["ver"]} rails {lab}: muted {cdv(q, src, 5.0)[0]:+.1f}, playing {cdv(q, src, MT60)[0]:+.1f}'
        for q in (V2, V3) for lab, src in (('17', SRC17), ('19.1', SRC191))))
    return A1


def _bus_ctl_job(job):
    """a cached bus event replayed (om_ctrl.bus_pwl) into the control + a gate drive; MUTE_T at its 60 s state, relays
    energised; returns the event-relative timing of RAIL_OK, MUTE_GO, MGATE and every relay's NO / NC"""
    ev, q, coils, window = job
    z = oc.bus_event(ev)
    tev = float(z['t_ev']) - float(z['t'][0])
    src = oc.bus_pwl(ev)
    tstop = window if window else float(z['t'][-1] - z['t'][0])
    up = float(z['t_ev']) == 0.0
    d, names = ctl_run(src, q, coils, f'bus_{ev}_{q["ver"]}', tstop, 0.0 if up else MT60, not up, tmax='10u')
    t = d['t']
    r = dict(ev=ev, ver=q['ver'], tev=tev, tstop=tstop, rok=oc.intervals(t, d['rail_ok'] < 0),
             go=oc.intervals(t, d['mute_go'] < 0), bmin=(float(d['vbusp'][t >= tev].min()), float(d['vbusn'][t >= tev].max())),
             mgmax=float(d['mg'][t >= tev].max()), gdmin=float(d['gd'][t >= tev].min()), qebmin=float(d['qeb'][t >= tev].min()),
             names=names)
    r['jrel'] = {v: released(t, d['mg'], v) for v in VGS}               # JFET pinched off (playing) intervals
    r['jon'] = {v: oc.intervals(t, d['mg'] > -v) for v in VGS}           # JFET conducting (muting) intervals
    r['nc'] = {n: oc.intervals(t, d[f'{n.lower()}_snc'] > 0.5) for n in names}
    r['no_open'] = {n: oc.intervals(t, d[f'{n.lower()}_sno'] < 0.5) for n in names}
    return r


SAGS = [f'sag_{l}_{ms}' for l in (13.8, 14.0, 14.3, 14.6) for ms in (20, 50, 100)]


def sags():
    hdr('(a2) +VBUS sags that do not trip RAIL_OK (om_ctrl section (5) bus: +V SMPS sags through the LM1084 dropout, the full PSU +\n'
        '     2 m cable + console model, replayed): does the input mute engage in play? MUTE_T 60 s state, relays energised, six G6K\n'
        '     variants. Columns: bus minimum; RAIL_OK low?; GD min; Qe base min; MGATE max (play level -16.8 V; a -1.68 V part\n'
        '     conducts above -1.68 V, a -5 V part above -5 V); input muted (MGATE above -1.68 V) intervals, ms after the sag start.')
    jobs = [(ev, q, coils_list(), None) for ev in SAGS for q in (V2, V3)]
    res = pool(_bus_ctl_job, jobs)
    print(f'  {"event":14s} {"drive":5s} {"+VBUS min":>9s} {"RAIL_OK":>8s} {"GD min":>7s} {"QeB min":>7s} {"MGATE max":>9s}  muted (-1.68 V part) ms')
    for r in res:
        if isinstance(r, oc.SimError):
            print('  FAILED', str(r)[:200]); continue
        m = r['jon'][1.68]
        print(f'  {r["ev"]:14s} {r["ver"]:5s} {r["bmin"][0]:9.2f} {"low" if r["rok"] else "ok":>8s} {r["gdmin"]:7.2f} '
              f'{r["qebmin"]:7.2f} {r["mgmax"]:9.2f}  {fmt([x for x in m if x[0] >= r["tev"] - 1e-4], r["tev"])}')
    return res


# ========================================================================== (b) short RAIL_OK dips: control level
DIP_MS = oc.DIP_MS                       # 0.1 ... 20 ms
T_DIP = oc.T_DIP                         # the dip starts 2 ms into each run
VARS = ('0.4typ', '0.4max', '1typ', '1max', '3typ', '3max')


def _dipc_job(job):
    rail, level, ms, start, mt, q = job
    coils = coils_list(VARS)
    tstop = T_DIP + ms * 1e-3 + 45e-3
    d, names = ctl_run(oc.dip_src(rail, level, ms), q, coils, f'dipc_{rail}{level}_{ms}_{start}_{q["ver"]}', tstop, mt,
                       True, tmax='5u')
    t = d['t']
    te = T_DIP + ms * 1e-3
    r = dict(rail=rail, level=level, ms=ms, start=start, ver=q['ver'], te=te, tstop=tstop,
             rok=oc.intervals(t, d['rail_ok'] < 0), go=oc.intervals(t, d['mute_go'] < 0),
             go_end=float(d['mute_go'][-1]), gdmin=float(d['gd'].min()))
    r['jrel'] = {v: [x for x in released(t, d['mg'], v) if x[1] is None or x[1] > T_DIP] for v in VGS}
    r['jon'] = {v: oc.intervals(t, d['mg'] > -v) for v in VGS}
    r['nc'] = {v: oc.intervals(t, d[f'{n.lower()}_snc'] > 0.5) for v, n in zip(VARS, names)}
    # overlap: an NC closed while the input plays (JFET pinched off), per relay and per |VGS(off)|
    r['ov'] = {(v, g): overlap(r['nc'][v], [x for x in r['jrel'][g] if x[0] > T_DIP], tstop) for v in VARS for g in VGS}
    # the input's re-release after the dip (first pinch-off of a -1 V part after the engage), ms after RAIL_OK returns
    rok_back = r['rok'][-1][1] if r['rok'] and r['rok'][-1][1] is not None else None
    rr = [x[0] for x in r['jrel'][1.0] if x[0] > T_DIP]
    r['rerel'] = (rr[0] - rok_back) if (rr and rok_back) else None
    r['nc_last_open'] = max((x[1] for v in VARS for x in r['nc'][v] if x[1] is not None), default=None)
    return r


def dipctl():
    hdr('=== (b1) SHORT RAIL_OK DIPS, control level: om_ctrl\'s dip table (ideal +/-VBUS dips with 20 us edges at the master bus,\n'
        '    one rail, the other at 17 V; start (a) 0.1 s / (b) 60 s after un-mute) with the gate drive v2 / v3 and six G6Ks on Q1\n'
        '    (L 0.4 / 1 / 3 H x typ / max mechanics, 25 C, commit 1, no bounce: bounce on the NC\'s closure only shortens its\n'
        '    closed time). For each dip: RAIL_OK low (ms); MUTE_GO ("-" = stays high, "RA" = re-armed: low to the window end);\n'
        '    the input\'s re-release after RAIL_OK returns (-1 V part pinched off, ms; "RA" = only after the re-arm); the relays\'\n'
        '    NC closed intervals (ms after the dip start); OVERLAP = the time an NC is closed while the input plays (a -1 V / -5 V\n'
        '    part pinched off): the DRV135 then drives programme into the shorted line. Window: the dip + 45 ms.')
    jobs = []
    for start, mt in (('a', MT100MS), ('b', MT60)):
        for rail in ('p', 'n'):
            for lev in (12.0, 'thr'):
                level = (12.0 if rail == 'p' else -12.0) if lev == 12.0 else (13.434 if rail == 'p' else -14.166)
                for ms in DIP_MS:
                    for q in (V2, V3):
                        jobs.append((rail, level, ms, start, mt, q))
    res = pool(_dipc_job, jobs)
    bad = [r for r in res if isinstance(r, oc.SimError)]
    for b in bad:
        print('  FAILED', str(b)[:200])
    res = [r for r in res if not isinstance(r, oc.SimError)]
    for start in ('a', 'b'):
        for rail in ('p', 'n'):
            for level in sorted(set(r['level'] for r in res if r['rail'] == rail), key=abs):
                hdr(f'  ({start}) {"0.1 s" if start == "a" else "60 s"} after un-mute, {"+VBUS" if rail == "p" else "-VBUS"} to {level:+.3f} V')
                print(f'  {"ms":>5s} {"drv":3s} {"ROK":>5s} {"MUTE_GO":>8s} {"re-rel":>7s} | NC closed (ms) 0.4typ / 0.4max / 1typ / 1max / 3typ / 3max'
                      f' | OVERLAP ms (-1 V part; -5 V part) per relay')
                for r in sorted([x for x in res if x['start'] == start and x['rail'] == rail and x['level'] == level],
                                key=lambda x: (x['ms'], x['ver'])):
                    rok = sum(((b if b is not None else r['tstop']) - a) for a, b in r['rok']) * 1e3
                    go = '-' if not r['go'] else ('RA' if r['go'][-1][1] is None else
                                                    f'{sum(b - a for a, b in r["go"]) * 1e3:.1f}')
                    rerel = 'RA' if r['rerel'] is None else f'{r["rerel"] * 1e3:+.2f}'
                    nc = ' / '.join(fmt(r['nc'][v], T_DIP, nd=1) for v in VARS)
                    ov = ' '.join(f'{r["ov"][(v, 1.0)] * 1e3:.2f};{r["ov"][(v, 5.0)] * 1e3:.2f}' for v in VARS)
                    print(f'  {r["ms"]:5.1f} {r["ver"]:3s} {rok:5.2f} {go:>8s} {rerel:>7s} | {nc} | {ov}')
    return res


# ================================================================================================ DRV-level DUTs
DRV_PAR = '.param vmin=0 hdrv=2.5 hdrvn=2.5 ilim=0.085\n'
DUT_MODELS = ('.model DESD D(IS=1e-14 N=1 RS=1)\n.model DBAV199 D(IS=2e-13 N=1.3 RS=0.8 CJO=2p M=0.4 TT=3u)\n'
              + om_shunt.OAX + '\n')


def drv_model(model):
    """'beh0': om_shunt.DRVB (om_drv's SBOS094B block diagram, vmin 0, class-B rail currents, pin diodes);
    'tip': TI's DRV134 macro with tipatch.py's clamp patch (needs ngbehavior=psa: .spiceinit in this folder)"""
    if model == 'beh0':
        return DRV_PAR + om_shunt.DRVB.replace('{esd}', om_shunt._esd(True)) + '\n'
    return DRV_PAR + om_shunt.DRVT.format(M=tipatch.models_dir()) + '\n'      # vmin etc. for the OAX post-amps


GAIN_MAIN = 1 + 4.7 / 2.2


def ladder_text(tag, win, wout, gate, lad=(1000, 1000), jm='J112F', fb=None):
    """win - Ra - m1 - Rb - m2 (= wout) with a J112 from m1 and m2 to GNDA; fb = (Rfb_drain, Rfb_ctrl): the linearised
    variant of (e): each gate gets Rfb_drain from its drain and Rfb_ctrl from the control net 'gate'"""
    L = [f'R{tag}LA {win} {tag}m1 {lad[0]}', f'R{tag}LB {tag}m1 {wout} {lad[1]}']
    for k, m in ((1, f'{tag}m1'), (2, wout)):
        if fb:
            L += [f'J{tag}{k} {m} {tag}g{k} 0 {jm}', f'R{tag}FD{k} {m} {tag}g{k} {fb[0]}', f'R{tag}FC{k} {gate} {tag}g{k} {fb[1]}']
        else:
            L.append(f'J{tag}{k} {m} {gate} 0 {jm}')
    return '\n'.join(L) + '\n'


def drv_out(tag, vin, contacts, vp='vap', vn='van'):
    """DRV135 from vin with probes, 22R + 10u / 10.2u per leg to the Sense nodes {tag}op / {tag}on (= the line under
    option 1), the contacts (relay instance name: COM on the line, NC to GNDA via 10 mohm; None = no contact), BAV199 to
    +/-VA at the link, 100 pF + 10K per leg (cable + receiver); B{tag}PD = die power (V)"""
    t = tag
    L = [f'X{t}D {t}dvin {t}dvop {t}dvon {t}dsp {t}dsn {t}dvp {t}dvn DRVX',
         f'V{t}PIN {vin} {t}dvin 0', f'V{t}POP {t}dvop {t}vop 0', f'V{t}PON {t}dvon {t}von 0',
         f'V{t}PSP {t}op {t}dsp 0', f'V{t}PSN {t}on {t}dsn 0', f'V{t}PVP {vp} {t}dvp 0', f'V{t}PVN {vn} {t}dvn 0',
         f'R{t}XP {t}vop {t}vopr 22', f'C{t}VP {t}vopr {t}op 10u', f'R{t}XN {t}von {t}vonr 22', f'C{t}VN {t}vonr {t}on 10.2u',
         f'D{t}B1 {t}op {vp} DBAV199', f'D{t}B2 {vn} {t}op DBAV199', f'D{t}B3 {t}on {vp} DBAV199', f'D{t}B4 {vn} {t}on DBAV199',
         f'C{t}CP {t}op 0 100p', f'R{t}RP {t}op {t}jgp 10k', f'C{t}CN {t}on 0 100p', f'R{t}RN {t}on {t}jgn 10k',
         f'V{t}JP {t}jgp 0 0', f'V{t}JN {t}jgn 0 0',
         f'B{t}PD {t}pdie 0 V=V({t}dvp)*I(V{t}PVP)+V({t}dvn)*I(V{t}PVN)+V({t}dvin)*I(V{t}PIN)+V({t}dsp)*I(V{t}PSP)'
         f'+V({t}dsn)*I(V{t}PSN)-V({t}dvop)*I(V{t}POP)-V({t}dvon)*I(V{t}PON)']
    L += [f'V{t}IA {t}op {t}opc 0', f'V{t}IB {t}on {t}onc 0']          # contact current probes (A: hot, B: cold)
    if contacts:
        # the relay's NC state (om_ctrl.g6k: V(<inst>_snc), 1 = closed, bounce included) smoothed over TCON (10 us; 100 us
        # in a retry: om_shunt.py's contact element, x^3 / R; a 2 us step onto a live output stalls the solver), then a
        # conductance from each leg to GNDA: 0.05 ohm contact (om_ctrl ron) + 10 mohm of GNDA copper
        k = contacts.lower()
        L += [f'B{t}SN {t}ncr 0 V=max(0,min(1,V({k}_snc)))', f'R{t}SN {t}ncr {t}ncf 1k', f'C{t}SN {t}ncf 0 {{tcon}}',
              f'B{t}CA {t}opc 0 I=V({t}opc)*(1e-9+V({t}ncf)*V({t}ncf)*V({t}ncf)/0.06)',
              f'B{t}CB {t}onc 0 I=V({t}onc)*(1e-9+V({t}ncf)*V({t}ncf)*V({t}ncf)/0.06)']
    else:
        L += [f'R{t}CA {t}opc 0 1e12', f'R{t}CB {t}onc 0 1e12']
    return '\n'.join(L) + '\n'


def dut_main(tag, src, gate, contacts, lad=(1000, 1000), jm='J112F', fb=None, rw=2160.0, ib=60e-9, ts=False):
    """main L: the programme node src (ideal) - rw (the fader's source at the "0" mark) - ladder - C29 2.2u - U5A x3.14
    (OAX) - R32 47R - C34 100u - POST (R35 47K, mono R41 10K to a virtual earth) - DRV135 ... ; gate None = no ladder"""
    t = tag
    L = [f'R{t}W {src} {t}w {rw}']
    if gate is None:
        L.append(f'R{t}LN {t}w {t}m2 1m')
    else:
        L.append(ladder_text(t, f'{t}w', f'{t}m2', gate, lad, jm, fb).strip())
    L += [f'C{t}29 {t}m2 {t}pin 2.2u', f'R{t}31 {t}pin 0 100k', f'C{t}32 {t}pin 0 10p', f'I{t}B {t}pin 0 {ib}',
          f'X{t}PA {t}pin {t}fn {t}fo vap van OAX h=0.6 hn=0.6 vos=0.1m ilim=50m', f'R{t}F1 {t}fo {t}fn 4.7k',
          f'C{t}F1 {t}fo {t}fn 100p', f'R{t}F2 {t}fn 0 2.2k', f'R{t}BO {t}fo {t}fo2 47', f'C{t}34 {t}fo2 {t}post 100u',
          f'R{t}35 {t}post 0 47k', f'R{t}MO {t}post 0 10k']
    s = '\n'.join(L) + '\n' + drv_out(t, f'{t}post', contacts)
    if ts:          # TS plug: the cold leg shorted to ground at the jack
        s += f'R{t}TS {t}on 0 1m\n'
    return s


def dut_cr(tag, src, gate, contacts, lad=(1000, 1000), jm='J112F', fb=None, rw=2450.0, ib=60e-9):
    """C/Room L: src - rw (pot at 0.75) - ladder - C124 2.2u - U23A follower (+ input R125 100K, C127 22p) - CRO_L -
    U24 VIN directly (DC-coupled)"""
    t = tag
    L = [f'R{t}W {src} {t}w {rw}']
    if gate is None:
        L.append(f'R{t}LN {t}w {t}m2 1m')
    else:
        L.append(ladder_text(t, f'{t}w', f'{t}m2', gate, lad, jm, fb).strip())
    L += [f'C{t}124 {t}m2 {t}pin 2.2u', f'R{t}125 {t}pin 0 100k', f'C{t}127 {t}pin 0 22p', f'I{t}B {t}pin 0 {ib}',
          f'X{t}PA {t}pin {t}cro {t}cro vap van OAX h=0.6 hn=0.6 vos=0.1m ilim=50m']
    return '\n'.join(L) + '\n' + drv_out(t, f'{t}cro', contacts)


def dut_mono(tag, src, gate, contacts, lad=(1000, 1000), jm='J112F', rw=2160.0, ib=60e-9):
    """mono: main L and main R chains (both ladders on 'gate', the same programme on both), POST_L / POST_R - R41 / R42
    10K - U4B inverting sum (R43 10K, C39 100p) - MONO_INV - R44 10K - U6A inverting (R45 10K, C40 22p) - MONO - U9
    (DRV135) with K3's contacts. MONO = POST_L + POST_R."""
    t = tag
    s = ''
    for side in ('l', 'r'):
        u = t + side
        L = [f'R{u}W {src} {u}w {rw}']
        L.append(ladder_text(u, f'{u}w', f'{u}m2', gate, lad, jm).strip() if gate else f'R{u}LN {u}w {u}m2 1m')
        L += [f'C{u}29 {u}m2 {u}pin 2.2u', f'R{u}31 {u}pin 0 100k', f'C{u}32 {u}pin 0 10p', f'I{u}B {u}pin 0 {ib}',
              f'X{u}PA {u}pin {u}fn {u}fo vap van OAX h=0.6 hn=0.6 vos=0.1m ilim=50m', f'R{u}F1 {u}fo {u}fn 4.7k',
              f'C{u}F1 {u}fo {u}fn 100p', f'R{u}F2 {u}fn 0 2.2k', f'R{u}BO {u}fo {u}fo2 47', f'C{u}34 {u}fo2 {u}post 100u',
              f'R{u}35 {u}post 0 47k', f'R{u}DRV {u}post 0 10k', f'R{u}41 {u}post {t}sj 10k']
        s += '\n'.join(L) + '\n'
    s += (f'R{t}43 {t}minv {t}sj 10k\nC{t}39 {t}minv {t}sj 100p\nX{t}U4B 0 {t}sj {t}minv vap van OAX h=0.6 hn=0.6 ilim=50m\n'
          f'R{t}44 {t}minv {t}sj2 10k\nR{t}45 {t}sj2 {t}mono 10k\nC{t}40 {t}mono {t}sj2 22p\n'
          f'X{t}U6A 0 {t}sj2 {t}mono vap van OAX h=0.6 hn=0.6 ilim=50m\n')
    return s + drv_out(t, f'{t}mono', contacts)


DUT_VECS = lambda t: [f'{t}op', f'{t}on', f'i(V{t}POP)', f'i(V{t}PON)', f'{t}pdie']


# solver retries (each failed attempt is counted in om_ctrl.REJECTED and reported): a 5 us maximum step (10 us stalls a
# ladder JFET when an NC closes onto a live output), then 2 us, then 100 us contact smoothing, then trap integration
RETRY = (('5u', '10n', ''), ('2u', '10n', ''), ('2u', '100n', 'reltol=1e-3'), ('1u', '100n', 'reltol=1e-3 method=trap'))
RETRIED = []


def run_retry(text, tag, tstop, vecs, ic, tmax0=None):
    """tmax0 (when given) is tried first, then RETRY in order, skipping a repeat of the same settings"""
    last = None
    tries = ([(tmax0, '10n', '')] if tmax0 else []) + [r for r in RETRY if not (tmax0 and r == (tmax0, '10n', ''))]
    for k, (tmax, tcon, opts) in enumerate(tries):
        try:
            d = oc.run(f'.param tcon={tcon}\n' + text, f'opt1im_{tag}', tstop, vecs, tstep=tmax, tmax=tmax, ic=ic,
                       options=opts)
            if k:
                RETRIED.append((tag, k))
            return d
        except oc.SimError as e:
            last = e
    raise last


# =============================================================================== (b2) short dips at DRV level, main L
T0D = 0.030                                     # (kept for the control-level helpers; the DRV-level runs use t0d(f))


def tramp(f):
    """the programme's amplitude ramp (linear, from 0 at t = 0): a sine switched on at full amplitude leaves the couplers
    (C29 / C124 2.2u into 100K, C34 100u, the DRV135's 10u) a DC charge of about A / (w RC) that a long-running programme
    does not have (and any start phase other than 0 / 180 deg puts the source's instantaneous value on C29 in the operating
    point); a ramp over T leaves ~1 / (w T) of that: 60 ms at 50 Hz, 10 ms at 1 kHz"""
    return 0.06 if f < 200 else 0.01


def t0d(f):
    return tramp(f) + 0.01                      # the dip starts 10 ms after the ramp ends


def prog_src(name, node, amp, f, ph):
    return (f'B{name} {node} 0 V={amp:.6g}*sin(2*3.141592653589793*{f}*time+{math.radians(ph):.6f})'
            f'*min(1,time/{tramp(f)})\n')


def vpk(dbu):
    return 0.7746 * 10 ** (dbu / 20) * math.sqrt(2)


def movavg(t, x, T):
    return im.movavg(t, x, T)


def _dipd_job(job):
    """main L at DRV level through a short dip: one DUT per G6K variant (each on its own relay's contacts), all twelve
    ladder JFETs on MGATE, plus a reference DUT (no contact, gates held at -16.85 V) on the same rails and programme"""
    rail, level, ms, start, q, f, lvl, ph, model, variants, post = job
    coils = coils_list(variants)
    txt, names = oc.control(coils=coils)
    A = vpk(lvl) / GAIN_MAIN
    text = (f'.include {JLIB}\n{EXTRA_MODELS}{DUT_MODELS}{drv_model(model)}'
            f'{oc.dip_src(rail, level, ms, t0=t0d(f))}{txt}{drive_text(q)}'
            + prog_src('PROG', 'prog', A, f, ph) + 'VREFG mgref 0 -16.85\n')
    for v, n in zip(variants, names):
        text += dut_main('d' + v.replace('.', 'p'), 'prog', 'mg', n)
    text += dut_main('rf', 'prog', 'mgref', None)
    if len(variants) < 6:
        text += jfet_load(12 - 2 * len(variants))
    tstop = t0d(f) + ms * 1e-3 + post
    vecs = ['rail_ok', 'mute_go', 'mg'] + [f'{n.lower()}_snc' for n in names] + DUT_VECS('rf')
    for v in variants:
        vecs += DUT_VECS('d' + v.replace('.', 'p'))
    tag = safe_tag(f'dipd_{rail}{level}_{ms}_{start}_{q["ver"]}_{f}_{lvl}_{ph}_{model}')
    ic = f'v(mute_t)={MT60 if start == "b" else MT100MS:.6f} ' + ' '.join(oc.g6k_ic(n, True) for n in names)
    d = run_retry(text, tag, tstop, vecs, ic)
    return _dipd_metrics(d, job, names)


def _dipd_metrics(d, job, names):
    """per DUT, against the reference DUT (same programme and rails, never muted): t_un = the later of the last NC
    opening and the input's release (F card, -1.68 V); onset = peak |diff deviation| over t_un .. +3 ms; dev = peak
    |diff deviation| from t_un + 3 ms to the window end; LF = peak of its one-period moving average from t_un on; CM =
    peak |CM deviation| from t_un on (all at the connector, V); ivo = peak DRV135 output-pin current over the event;
    pdie = peak of the die power averaged over max(one period, 2 ms); ov = time an NC was closed while the input played"""
    rail, level, ms, start, q, f, lvl, ph, model, variants, post = job[:11]
    T0 = t0d(f)
    t = d['t']
    per = 1.0 / f
    rdif = d['rfop'] - d['rfon']
    rcm = (d['rfop'] + d['rfon']) / 2
    jr = [x for x in released(t, d['mg'], 1.68) if x[1] is None or x[1] > T0]
    rel = [x[0] for x in jr if x[0] > T0]
    out = dict(rail=rail, level=level, ms=ms, start=start, ver=q['ver'], f=f, lvl=lvl, ph=ph, model=model,
               prog_pk=float(np.max(np.abs(rdif[t > T0 - 2 * per]))), per={}, rel=rel)
    ev = t >= T0
    for v, n in zip(variants, names):
        k = 'd' + v.replace('.', 'p')
        dif = d[f'{k}op'] - d[f'{k}on']
        cm = (d[f'{k}op'] + d[f'{k}on']) / 2
        nc = [x for x in oc.intervals(t, d[f'{n.lower()}_snc'] > 0.5) if x[1] is None or x[1] > T0]
        ov = overlap(nc, [x for x in jr if x[0] > T0], t[-1])
        r = dict(nc=nc, ov=ov, ivo_pk=float(max(np.max(np.abs(d[_ik(d, k, 'POP')][ev])), np.max(np.abs(d[_ik(d, k, 'PON')][ev])))),
                 pdie_max=float(np.max(movavg(t[ev], d[f'{k}pdie'][ev], max(per, 2e-3))[1])))
        if nc and nc[-1][1] is None:
            r['note'] = 'NC still closed at the window end'
            out['per'][v] = r; continue
        last_nc = max((x[1] for x in nc), default=None)
        t_un = max([x for x in (last_nc, rel[-1] if rel else None) if x is not None], default=None)
        if t_un is None or t_un > t[-1] - 4e-3:
            r['note'] = 'still muted at the window end'
            out['per'][v] = r; continue
        dd, dc = dif - rdif, cm - rcm
        w0 = (t >= t_un) & (t < t_un + 3e-3)
        w1 = t >= t_un + 3e-3
        ta, xa = movavg(t[t >= t_un], dd[t >= t_un], per)
        r.update(t_un=t_un, onset=float(np.max(np.abs(dd[w0]))), dev_pk=float(np.max(np.abs(dd[w1]))),
                 dev_lf=float(np.max(np.abs(xa))) if len(xa) else float('nan'), cm_pk=float(np.max(np.abs(dc[t >= t_un]))))
        out['per'][v] = r
    return out


def _ik(d, k, which):
    for key in d:
        if key.lower() == f'i(v{k}{which})'.lower():
            return key
    raise KeyError(f'i(V{k}{which})')


PH6 = (0, 60, 120, 180, 240, 300)
DIPD_CASES = {'v2': [('p', 12.0, 0.5, 'b'), ('n', -12.0, 4, 'b')],
              'v3': [('p', 12.0, 0.5, 'b'), ('p', 12.0, 3, 'b')]}
PROGS = [(1000, 20, PH6), (50, 20, PH6), (1000, 10, None), (50, 10, None)]     # None = the +20 dBu worst phase and +90


def dipdrv(model='beh0', post=0.075):
    hdr(f'=== (b2) SHORT DIPS WITH PROGRAMME, main L at DRV level [{model}]: wiper (2.16K) - ladder B (F card) - C29 - U5A x3.14 -\n'
        '    47R - 100u - POST - DRV135 - 22R + 10u - line (Sense) - G6K shunt contacts (COM on the line, NC to GNDA) - BAV199 -\n'
        '    10K + 100p per leg. One DUT per G6K variant (each on its own relay, all six coils on Q1, all twelve JFETs on MGATE)\n'
        '    plus a reference DUT that is never muted (same programme, same rails): deviations are DUT minus reference, diff at\n'
        '    the connector. The programme ramps up linearly over 60 ms (50 Hz) / 10 ms (1 kHz) from t = 0 (no start-up charge on\n'
        '    the couplers), the dip starts 10 ms after the ramp; window: the dip + 75 ms. Programme levels at POST (the XLR carries\n'
        '    ~2x, diff). Phases: the programme\'s phase swept 0..300 deg in 60 deg steps (the dip\'s timing against the\n'
        '    cycle); +10 dBu at the +20 dBu worst phase. Columns per relay: OVERLAP (ms the NC was closed while\n'
        '    the input played), DRV135 VO peak mA and peak die power (W, averaged over max(1 period, 2 ms)) over the event;\n'
        '    after the output is un-muted again (t_un = the later of the last NC opening and the input release): onset peak\n'
        '    (first 3 ms), dev peak (after 3 ms), LF (one-period moving average) peak, CM peak; volts. "-": the NC never closed\n'
        '    and the input mute alone acted (its own release onset / tail).')
    jobs = []
    for ver, cases in DIPD_CASES.items():
        q = V2 if ver == 'v2' else V3
        vs = VARS if ver == 'v2' else ('0.4max', '1max')      # v3 never overlaps (b1): two DUTs are enough
        for (rail, level, ms, start) in cases:
            for f, lvl, phs in PROGS:
                if phs is None:
                    continue
                for ph in phs:
                    jobs.append((rail, level, ms, start, q, f, lvl, ph, model, vs, post))
    res = pool(_dipd_job, jobs)
    # +10 dBu at the worst +20 dBu phase (by the largest LF over the relays) and that + 90 deg
    worst = {}
    for j, r in zip(jobs, res):
        if isinstance(r, oc.SimError):
            continue
        key = (r['ver'], r['rail'], r['ms'], r['f'])
        val = max((x.get('dev_lf', 0) for x in r['per'].values()), default=0)
        if val >= worst.get(key, (-1, 0))[0]:
            worst[key] = (val, r['ph'])
    jobs2 = []
    for ver, cases in DIPD_CASES.items():
        q = V2 if ver == 'v2' else V3
        for (rail, level, ms, start) in cases:
            for f in (1000, 50):
                ph0 = worst.get((ver, rail, ms, f), (0, 0))[1]
                jobs2.append((rail, level, ms, start, q, f, 10, ph0, model, VARS if ver == 'v2' else ('0.4max', '1max'), post))
    res += pool(_dipd_job, jobs2)
    jobs += jobs2
    rows = [r for r in res if not isinstance(r, oc.SimError)]
    for r in res:
        if isinstance(r, oc.SimError):
            print('  FAILED', str(r)[:160])
    for ver in ('v2', 'v3'):
        for (rail, level, ms, start) in DIPD_CASES[ver]:
            for f, lvl in ((1000, 20), (50, 20), (1000, 10), (50, 10)):
                sel = [r for r in rows if r['ver'] == ver and r['rail'] == rail and r['ms'] == ms and r['f'] == f and r['lvl'] == lvl]
                if not sel:
                    continue
                print(f'\n  {ver} | {"+VBUS" if rail == "p" else "-VBUS"} to {level:+.0f} V for {ms} ms, {"60 s" if start == "b" else "0.1 s"} after '
                      f'un-mute | {f} Hz {lvl:+d} dBu (programme {sel[0]["prog_pk"]:.1f} V pk at the XLR) | phases {",".join(str(r["ph"]) for r in sel)}')
                print(f'    {"relay":7s} {"OVERLAP ms":>10s} {"VO mA":>6s} {"Pdie W":>6s} | {"onset V":>8s} {"dev pk V":>9s} {"LF V":>7s} {"CM V":>6s}  (worst phase for each)')
                for v in VARS:
                    pv = [(r['per'][v], r['ph']) for r in sel if v in r['per']]
                    if not pv:
                        continue
                    def mx(key):
                        c = [(x[0].get(key, float('nan')), x[1]) for x in pv if key in x[0]]
                        return max(c, key=lambda z: z[0]) if c else (float('nan'), '-')
                    ov = max(x[0]['ov'] for x in pv) * 1e3
                    ivo, pd = mx('ivo_pk'), mx('pdie_max')
                    on, dv, lf, cm = mx('onset'), mx('dev_pk'), mx('dev_lf'), mx('cm_pk')
                    note = '; '.join(sorted(set(x[0]['note'] for x in pv if 'note' in x[0])))
                    print(f'    {v:7s} {ov:10.2f} {ivo[0] * 1e3:6.1f} {pd[0]:6.2f} | {on[0]:8.3f} {dv[0]:9.3f} {lf[0]:7.3f} {cm[0]:6.3f}'
                          f'   (ph {on[1]}/{dv[1]}/{lf[1]}/{cm[1]}) {note}')
    return rows


# ================================================================ (c) / (d): main L, C/R L and mono on one control
COILS3 = [dict(name=f'K{k}', L=1.0, mech='typ') for k in range(1, 7)]      # K1 main L, K3 mono, K4 C/R L carry DUTs
DUT3 = (('ml', 'K1', dut_main), ('cr', 'K4', dut_cr), ('mo', 'K3', dut_mono))


def deck3(src, q, prog, model, ref=False):
    """control + gate drive + six G6Ks (1 H, typ) + main L (K1), C/R L (K4) and mono (K3) DUTs; prog = (f, dBu at the
    DRV135 VIN, phase) or None; the wiper programme is scaled per path (main / mono x 1 / 3.14, C/R x 1; mono = POST_L +
    POST_R, so each main chain of the mono DUT gets half). 4 extra JFETs make MGATE's load the real twelve."""
    txt, names = oc.control(coils=COILS3)
    text = f'.include {JLIB}\n{EXTRA_MODELS}{DUT_MODELS}{drv_model(model)}{src}{txt}{drive_text(q)}{jfet_load(4)}'
    if prog:
        f, lvl, ph = prog
        A = vpk(lvl)
        text += prog_src('PM', 'pm', A / GAIN_MAIN, f, ph) + prog_src('PC', 'pc', A, f, ph) + \
            prog_src('PO', 'po', A / GAIN_MAIN / 2, f, ph)
    else:
        text += 'VPM pm 0 0\nVPC pc 0 0\nVPO po 0 0\n'
    text += dut_main('ml', 'pm', 'mg', 'K1') + dut_cr('cr', 'pc', 'mg', 'K4') + dut_mono('mo', 'po', 'mg', 'K3')
    return text, names


def vec3():
    v = ['rail_ok', 'mute_go', 'mg', 'vbusp', 'vbusn', 'k1_snc', 'k3_snc', 'k4_snc', 'mlpost', 'crcro', 'momono']
    for t in ('ml', 'cr', 'mo'):
        v += [f'{t}op', f'{t}on', f'i(V{t}POP)', f'i(V{t}PON)', f'{t}pdie', f'i(V{t}IA)', f'i(V{t}IB)', f'{t}vopr', f'{t}vonr']
    return v


def _k(d, name):
    for key in d:
        if key.lower() == name.lower():
            return d[key]
    raise KeyError(name)


def _muted_job(job):
    """(d)(i): muted with programme: MUTE_T 2 V (muted throughout), relays at rest (NC closed), gates engaged; 0.3 s,
    measured over the last 0.1 s"""
    f, lvl, model = job
    text, names = deck3(SRC17, V3, (f, lvl, 0), model)
    ic = 'v(mute_t)=2.0 ' + ' '.join(oc.g6k_ic(n, False) for n in names)
    d = run_retry(text, safe_tag(f'muted_{f}_{lvl}_{model}'), 0.3, vec3(), ic, tmax0='20u' if f > 100 else '25u')
    t = d['t']; w = t >= 0.2
    out = dict(f=f, lvl=lvl, model=model)
    for tg, vin in (('ml', 'mlpost'), ('cr', 'crcro'), ('mo', 'momono')):
        out[tg] = dict(pdie=float(np.mean(d[f'{tg}pdie'][w])),
                       ivo=float(max(np.max(np.abs(_k(d, f'i(V{tg}POP)')[w])), np.max(np.abs(_k(d, f'i(V{tg}PON)')[w])))),
                       cpl=float(max(np.ptp((d[f'{tg}vopr'] - d[f'{tg}op'])[w]), np.ptp((d[f'{tg}vonr'] - d[f'{tg}on'])[w])) / 2),
                       vin=float(np.sqrt(np.mean((d[vin][w] - np.mean(d[vin][w])) ** 2))),
                       line=float(np.sqrt(np.mean(((d[f'{tg}op'] - d[f'{tg}on'])[w]) ** 2))))
    return out


def _unmute_job(job):
    """(d)(ii): un-mute with programme: MUTE_T 0.2 V under VREF6 (MUTE_GO rises ~0.09 s in), relays at rest, then the
    NC opens and the input releases ~24 ms later; 0.65 s"""
    f, lvl, ph, model = job
    text, names = deck3(SRC17, V3, (f, lvl, ph), model)
    ic = 'v(mute_t)=5.995 ' + ' '.join(oc.g6k_ic(n, False) for n in names)
    vecs = ['rail_ok', 'mute_go', 'mg', 'k1_snc', 'k3_snc', 'k4_snc'] + [f'{tg}{s}' for tg in ('ml', 'cr', 'mo') for s in ('op', 'on')]
    d = run_retry(text, safe_tag(f'unmute_{f}_{lvl}_{ph}_{model}'), 0.65, vecs, ic, tmax0='20u' if f > 100 else '25u')
    t = d['t']
    tj = oc.cross(t, -d['mg'], 1.68, after=0.02, rising=True)
    per = 1.0 / f
    out = dict(f=f, lvl=lvl, ph=ph, model=model, tj=tj)
    for tg, k in (('ml', 'k1'), ('cr', 'k4'), ('mo', 'k3')):
        tc = oc.cross(t, d[f'{k}_snc'], 0.5, after=0.02, rising=False)
        dif = d[f'{tg}op'] - d[f'{tg}on']; cm = (d[f'{tg}op'] + d[f'{tg}on']) / 2
        pre = (t > tc - 3e-3) & (t < tc - 1e-4)
        tr = oc.cross(t, -d['mg'], 0.3, after=0.02, rising=True)
        m = (t > tc + 1e-4) & (t < tr)
        sd = float(np.max(np.abs(dif[m] - np.mean(dif[pre])))) if m.any() else float('nan')
        sc = float(np.max(np.abs(cm[m] - np.mean(cm[pre])))) if m.any() else float('nan')
        pk, on, tail, prog = im.unmute_metrics(t, dif, [f], tj, per, t[-1], 3e-3, split=True)
        out[tg] = dict(tc=tc, step=sd, step_cm=sc, dev=pk, onset=on, tail=tail, prog=prog)
    return out


def _make_job(job):
    """(d)(iv) / (c): the NC making at a power-down with programme: a cached bus event replayed, MUTE_T 60 s state"""
    ev, f, lvl, model = job
    z = oc.bus_event(ev)
    tsh = 0.075 if f else 0.0                        # the bus held at its first value until tsh (the programme ramps up)
    tev = tsh + float(z['t_ev']) - float(z['t'][0])
    text, names = deck3(oc.bus_pwl(ev, t0=tsh), V3, (f, lvl, 0) if f else None, model)
    ic = f'v(mute_t)={MT60:.6f} ' + ' '.join(oc.g6k_ic(n, True) for n in names)
    tstop = min(tsh + float(z['t'][-1] - z['t'][0]), tev + 0.06)
    vecs = ['rail_ok', 'mute_go', 'mg', 'vbusp', 'vbusn', 'k1_snc', 'k3_snc', 'k4_snc'] + \
        [f'{tg}{s}' for tg in ('ml', 'cr', 'mo') for s in ('op', 'on')] + \
        [f'i(V{tg}{s})' for tg in ('ml', 'cr', 'mo') for s in ('IA', 'IB')]
    d = run_retry(text, safe_tag(f'make_{ev}_{f}_{lvl}_{model}'), tstop, vecs, ic, tmax0='5u')
    t = d['t']
    out = dict(ev=ev, f=f, lvl=lvl, model=model, tev=tev,
               rok=oc.cross(t, d['rail_ok'], 0, after=tev - 1e-4, rising=False),
               eng=oc.cross(t, d['mg'], -1.68, after=tev - 1e-4, rising=True))
    for tg, k in (('ml', 'k1'), ('cr', 'k4'), ('mo', 'k3')):
        tc = oc.cross(t, d[f'{k}_snc'], 0.5, after=tev, rising=True)
        dif = d[f'{tg}op'] - d[f'{tg}on']; cm = (d[f'{tg}op'] + d[f'{tg}on']) / 2
        ia, ib = np.abs(_k(d, f'i(V{tg}IA)')), np.abs(_k(d, f'i(V{tg}IB)'))
        r = dict(tc=tc)
        if tc is not None:
            pre = (t > tc - 0.2e-3) & (t < tc)
            r['vline'] = float(max(np.max(np.abs(d[f'{tg}op'][pre])), np.max(np.abs(d[f'{tg}on'][pre]))))
            w = (t >= tc) & (t <= tc + 0.02)
            r['ipk'] = float(max(np.max(ia[w]), np.max(ib[w])))
            r['irms'] = float(max(np.sqrt(np.mean(ia[w] ** 2)), np.sqrt(np.mean(ib[w] ** 2))))
        wl = (t >= tev) & (t <= (tc if tc is not None else t[-1]))
        r['leak_d'] = float(np.max(np.abs(dif[wl] - np.mean(dif[(t > tev - 3e-3) & (t < tev)])))) if wl.any() else float('nan')
        r['leak_c'] = float(np.max(np.abs(cm[wl] - np.mean(cm[(t > tev - 3e-3) & (t < tev)])))) if wl.any() else float('nan')
        out[tg] = r
    return out


def crmono(models=('beh0', 'tip')):
    hdr('=== (d) C/ROOM AND MONO AT DRV LEVEL (with main L on the same control for comparison), gate drive v3, ladder B (F card),\n'
        '    option 1 shunt contacts (G6K 1 H typ). C/R L: wiper (2.45K, pot 0.75) - ladder - C124 2.2u - U23A follower - CRO_L - U24\n'
        '    (DC-coupled, no C34). Mono: two main chains (each wiper - ladder - C29 - U5x x3.14 - 47R - 100u - POST, R35 47K, 10K\n'
        '    DRV load) - R41 / R42 10K - U4B inverting sum (R43 10K, C39 100p) - R44 10K - U6A inverting (R45 10K, C40 22p) - MONO\n'
        '    - U9 (MONO = POST_L + POST_R; the same programme on L and R, each at half the MONO level). Levels at the DRV135 VIN.')
    jobs = [(f, l, 'beh0') for (f, l) in ((1000, 20), (50, 20))] + [(1000, 20, 'tip')]
    res = pool(_muted_job, jobs)
    hdr('(d)(i) Muted with programme (relays at rest, gates engaged), over the last 0.1 s of 0.3 s: die power W (mean), VO peak mA,\n'
        '       10u coupler AC peak V, VIN rms mV, line (= connector) diff rms mV')
    print(f'  {"programme":14s} {"model":5s} | ' + ' | '.join(f'{p:^38s}' for p in ('main L', 'C/R L', 'mono')))
    for (f, l, m), r in zip(jobs, res):
        if isinstance(r, oc.SimError):
            print(f'  {f} Hz {l:+d} dBu {m}: FAILED {str(r)[:100]}'); continue
        print(f'  {f:5d} Hz {l:+3d} dBu {m:5s} | ' + ' | '.join(
            f'{r[tg]["pdie"]:5.3f} W {r[tg]["ivo"] * 1e3:5.2f} mA {r[tg]["cpl"]:6.4f} V {r[tg]["vin"] * 1e3:6.2f} {r[tg]["line"] * 1e3:6.3f}'
            for tg in ('ml', 'cr', 'mo')))
    D = dict(muted=res, mjobs=jobs)
    # (ii) un-mute, worst phase
    jobs = [(f, 20, ph, 'beh0') for f in (1000, 50) for ph in PH6]
    res = pool(_unmute_job, jobs)
    worst = {}
    for j, r in zip(jobs, res):
        if isinstance(r, oc.SimError):
            continue
        for tg in ('ml', 'cr', 'mo'):
            k = (r['f'], tg)
            if r[tg]['tail'] > worst.get(k, (-1, 0))[0]:
                worst[k] = (r[tg]['tail'], r['ph'])
    jobs2 = []
    for f in (50,):
        phs = sorted(set(worst[(f, tg)][1] for tg in ('ml', 'cr', 'mo') if (f, tg) in worst))
        jobs2 += [(f, 10, ph, 'beh0') for ph in phs]
    res2 = pool(_unmute_job, jobs2)
    hdr('(d)(ii) Un-mute with programme (NC opens ~1 ms after MUTE_GO, the input releases ~24 ms after MUTE_GO). Per path: contact\n'
        '       step (diff / CM mV: the connector change from the NC opening to the gate release, VIN still muted); then after the\n'
        '       release (F card -1.68 V): dev pk (3 ms-0.3 s, against the output\'s own fitted steady state), LF onset / LF tail\n'
        '       (one-period moving average, windows starting in the first 3 ms / later), mV; prog = the programme\'s peak at the XLR, V.\n'
        '       Phase = the programme phase at t = 0 (the release instant is fixed by the control).')
    print(f'  {"programme":12s} {"ph":>4s} {"model":5s} | ' + ' | '.join(f'{p:^44s}' for p in ('main L', 'C/R L', 'mono')))
    for (f, l, ph, m), r in zip(jobs + jobs2, list(res) + list(res2)):
        if isinstance(r, oc.SimError):
            print(f'  {f} Hz {l:+d} dBu ph {ph} {m}: FAILED {str(r)[:100]}'); continue
        print(f'  {f:5d} Hz {l:+3d} {ph:4d} {m:5s} | ' + ' | '.join(
            f'{r[tg]["step"] * 1e3:5.1f}/{r[tg]["step_cm"] * 1e3:4.1f} {r[tg]["dev"] * 1e3:7.1f} {r[tg]["onset"] * 1e3:7.1f} '
            f'{r[tg]["tail"] * 1e3:7.1f} {r[tg]["prog"]:5.1f}' for tg in ('ml', 'cr', 'mo')))
    D.update(unmute=list(res) + list(res2), ujobs=jobs + jobs2)
    # (iv) NC make at a power-down with programme
    jobs = [(ev, f, l, 'beh0') for ev in ('off_pfirst', 'off_nfirst') for (f, l) in ((1000, 20), (50, 10))]
    res = pool(_make_job, jobs)
    hdr('(d)(iv) The NC making at mains-off with programme (bus replayed: om_ctrl off_pfirst / off_nfirst, MUTE_T 60 s state):\n'
        '       RAIL_OK low and the input engaged (-1.68 V part conducting), ms after the event; per path: NC closed (ms), line\n'
        '       voltage just before the make (V, max of the legs), NC make peak / rms over 20 ms (mA).')
    for (ev, f, l, m), r in zip(jobs, res):
        if isinstance(r, oc.SimError):
            print(f'  {ev} {f} Hz {l:+d}: FAILED {str(r)[:100]}'); continue
        tev = r['tev']
        ms_ = lambda x: f'{(x - tev) * 1e3:6.2f}' if x is not None else '    --'
        print(f'  {ev:11s} {f:5d} Hz {l:+3d} dBu {m:5s} | ROK {ms_(r["rok"])} eng {ms_(r["eng"])} | ' + ' | '.join(
            (f'{tg} NC {(r[tg]["tc"] - tev) * 1e3:6.2f} {r[tg]["vline"]:6.3f} V {r[tg]["ipk"] * 1e3:6.2f}/{r[tg]["irms"] * 1e3:5.2f} mA'
             if r[tg]['tc'] is not None else f'{tg} NC never') for tg in ('ml', 'cr', 'mo')))
    D.update(make=res, kjobs=jobs)
    return D


# ============================================================================================ (f) depth, real gate
JCARDS_T = """* P1 / P5 with the F card's temperature coefficients (BETATCE -0.46, VTOTC -2.1 mV/C), as the round-2 checker did
.MODEL J112P1T NJF VTO=-1.0 BETA=10.0E-003 BETATCE=-0.46 VTOTC=-2.10E-3 RD=0.334 RS=0.334 LAMBDA=0.00398 IS=181.30E-15
+ CGD=6.9920E-12 CGS=13.267E-12 M=0.49314 PB=1.4440 FC=0.5
.MODEL J112P5T NJF VTO=-5.0 BETA=2.0E-003 BETATCE=-0.46 VTOTC=-2.10E-3 RD=0.334 RS=0.334 LAMBDA=0.00398 IS=181.30E-15
+ CGD=6.9920E-12 CGS=13.267E-12 M=0.49314 PB=1.4440 FC=0.5
"""


def _depth_job(job):
    """ladder B into C29 + 100K (+ 10 pF): |V(+in)| muted (gates at vg) / playing (gates at -16.85 V) at 1 kHz and
    20 kHz; rs = the wiper's source resistance (0 ohm + 1: the fader at its top, 2.16K: the '0' mark)"""
    jm, temp, vg, rs = job
    out = {}
    for lab, g in (('m', vg), ('p', -16.85)):
        text = (f'* depth\n.include {JLIB}\n{JCARDS_T}.temp {temp}\nVS s 0 DC 0 AC 1\nRS s w {rs + 1}\nVG g 0 {g}\n'
                + ladder_text('x', 'w', 'xm2', 'g', (1000, 1000), jm) +
                'CX29 xm2 xpin 2.2u\nRX31 xpin 0 100k\nCX32 xpin 0 10p\n.options gmin=1e-15\n.control\nset noaskquit\n'
                'ac lin 1 1k 1k\nprint mag(v(xpin))\nac lin 1 20k 20k\nprint mag(v(xpin))\nquit\n.endc\n.end\n')
        cir = os.path.join(RAW, f'om_opt1im_depth_{safe_tag(jm)}_{temp}_{lab}_{os.getpid()}.cir')
        open(cir, 'w').write(text)
        r = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True, cwd=HERE, timeout=120)
        os.unlink(cir)
        vals = [float(re.match(r'^\s*mag\(v\(xpin\)\)\s*=\s*([-0-9.eE+]+)', l).group(1)) for l in r.stdout.splitlines()
                if re.match(r'^\s*mag\(v\(xpin\)\)\s*=', l)]
        if len(vals) != 2 or any(b in (r.stdout + r.stderr).lower() for b in oc.BAD):
            raise oc.SimError(f'depth {job}: {r.stdout[-300:]}')
        out[lab] = vals
    return dict(jm=jm, temp=temp, vg=vg, rs=rs, d1k=20 * math.log10(out['m'][0] / out['p'][0]),
                d20k=20 * math.log10(out['m'][1] / out['p'][1]))


def depth(vg_real=-0.175):
    hdr(f'=== (f) MUTE DEPTH OF LADDER B (1K + 1K) with the real muted gate ({vg_real:+.3f} V, section (a1): Reng 470R against Rrel\n'
        '    47K plus Qe\'s saturation) against 0 V (round 2\'s assumption): |V(+ input)| muted / playing, the ladder into C29 2.2u +\n'
        '    100K. Source: the fader at its top (0 ohm: the worst case) or at the "0" mark (2.16K). Cards: F (Fairchild, VGS(off)\n'
        '    -1.68 V, with tempcos), L (LTspice J112, tempcos), P1 / P5 (onsemi corners, no tempcos), P1T / P5T (the corners with the\n'
        '    F card\'s tempcos). dB at 1 kHz / 20 kHz.')
    jobs = [(jm, T, vg, rs) for jm in ('J112F', 'J112L', 'J112P1', 'J112P5', 'J112P1T', 'J112P5T') for T in (25, 70)
            for vg in (0.0, vg_real) for rs in (0.0, 2160.0)]
    res = pool(_depth_job, jobs)
    print(f'  {"card":8s} {"T":>3s} | {"top, 0 V":>15s} {"top, real":>15s} | {"\"0\", 0 V":>15s} {"\"0\", real":>15s}')
    rows = [r for r in res if not isinstance(r, oc.SimError)]
    for jm in ('J112F', 'J112L', 'J112P1', 'J112P5', 'J112P1T', 'J112P5T'):
        for T in (25, 70):
            c = {(r['vg'], r['rs']): r for r in rows if r['jm'] == jm and r['temp'] == T}
            cell = lambda k: f'{c[k]["d1k"]:6.1f} / {c[k]["d20k"]:6.1f}' if k in c else '--'
            print(f'  {jm:8s} {T:3d} | {cell((0.0, 0.0)):>15s} {cell((vg_real, 0.0)):>15s} | {cell((0.0, 2160.0)):>15s} {cell((vg_real, 2160.0)):>15s}')
    w = max((r for r in rows if r['vg'] == vg_real and r['rs'] == 0.0), key=lambda r: r['d1k'])
    print(f'  worst (least depth), real gate, fader top, 1 kHz: {w["d1k"]:.1f} dB ({w["jm"]}, {w["temp"]} C)')
    return rows


# ====================================================================== (e) a slow, linearised release (main L, C/R)
def _soft_job(job):
    """main L or C/R at DRV level, no relays (the NC opened long before): the gates held muted, then released at
    TREL: 'abrupt' = v3's own release (Rrel 47K x Cg 47n from 0 V towards -16.85 V), 'linT' = a linear control ramp
    0 -> -16.85 V over T ms on a linearised ladder (each gate: Rfb from its drain and from the control, equal); the
    deviation from the fitted steady state after the release; returns LF (one-period moving average) peak, V"""
    path, f, lvl, ph, mode, rfb, jm = job
    T = 0.0 if mode == 'abrupt' else float(mode[3:]) * 1e-3
    trel = 0.08
    if mode == 'abrupt':
        ctl = f'VCTL mgs 0 PWL(0 0 {trel} 0 {trel + 1e-6} -16.85)\nRCTL mgs mgc 47k\nCCTL mgc 0 47n\n'
        fb = None
    else:
        ctl = f'VCTL mgc 0 PWL(0 0 {trel} 0 {trel + T} -16.85)\n'
        fb = (rfb, rfb)
    A = vpk(lvl)
    if path == 'ml':
        dut = dut_main('ml', 'pm', 'mgc', None, jm=jm, fb=fb)
        src = f'VPM pm 0 SIN(0 {A / GAIN_MAIN:.6g} {f} 0 0 {ph})\n'
    else:
        dut = dut_cr('ml', 'pm', 'mgc', None, jm=jm, fb=fb)
        src = f'VPM pm 0 SIN(0 {A:.6g} {f} 0 0 {ph})\n'
    text = (f'.include {JLIB}\n{JCARDS_T}{EXTRA_MODELS}{DUT_MODELS}{drv_model("beh0")}VAP vap 0 16.85\nVAN van 0 -16.85\n'
            + ctl + src + dut)
    tstop = trel + T + 0.55
    tmax = '10u' if f > 100 else '25u'
    d = oc.run(text, f'opt1im_soft_{safe_tag(f"{path}_{f}_{lvl}_{ph}_{mode}_{jm}")}', tstop, ['mlop', 'mlon', 'mgc'],
               tstep=tmax, tmax=tmax)
    t = d['t']
    dif = d['mlop'] - d['mlon']
    per = 1.0 / f
    xs = im.ssfit(t, dif, [f], trel + T + 0.15, t[-1])
    e = dif - xs
    m = (t >= trel) & (t <= trel + T + 0.3 + per)
    ta, ea = movavg(t[m], e[m], per)
    ts = ta - per
    lf = float(np.max(np.abs(ea[(ts >= trel) & (ta <= trel + T + 0.3)])))
    pre = (t > trel - 0.03) & (t < trel)
    return dict(path=path, f=f, lvl=lvl, ph=ph, mode=mode, rfb=rfb, jm=jm, lf=lf,
                prog=float(np.max(np.abs(xs[t > trel + T + 0.15]))), muted=float(np.max(np.abs(dif[pre]))))


def _hr_job(job):
    """C/R node headroom with the linearised ladder playing: THD of the + input at 1 kHz vs level (ideal source,
    gates' control at -16.85 V), card jm"""
    lvl, jm, rfb = job
    A = vpk(lvl)
    fb = (rfb, rfb) if rfb else None
    text = (f'.include {JLIB}\n{JCARDS_T}VS s 0 SIN(0 {A:.6g} 1000)\nRS s w 2450\nVC g 0 -16.85\n'
            + ladder_text('x', 'w', 'xm2', 'g', (1000, 1000), jm, fb) + 'CX xm2 xpin 2.2u\nRX xpin 0 100k\nCXP xpin 0 22p\n')
    d = oc.run(text, f'opt1im_hr_{safe_tag(f"{lvl}_{jm}_{rfb}")}', 0.012, ['xpin', 'w'], tstep='1u', tmax='1u')
    t = d['t']; w = t >= 0.002
    h = im.harm(t[w], d['xpin'][w], 1000)
    return dict(lvl=lvl, jm=jm, rfb=rfb, thd=20 * math.log10(math.sqrt(float(np.sum(h[1:] ** 2))) / h[0]))


def soft():
    hdr('=== (e) A SLOW, LINEARISED RELEASE against v3\'s abrupt one (2.2 ms RC), DRV level (beh0), no relays (the NC opened ~23 ms\n'
        '    earlier): main L (POST levels) and C/R L (CRO levels); the deviation of the connector diff from its own fitted steady\n'
        '    state, one-period moving average (the thump; the fade itself averages out), peak over the release + ramp + 0.3 s, V.\n'
        '    linT: the control ramps linearly 0 -> -16.85 V over T ms; each JFET gate sits on two equal resistors (Rfb from its\n'
        '    drain, Rfb from the control), which cancels the VDS^2 term of Rds (the classic half-drain linearisation).')
    jobs = []
    for path in ('ml', 'cr'):
        for mode in ('abrupt', 'lin50', 'lin100', 'lin200'):
            for ph in (PH6 if mode in ('abrupt', 'lin100') else (0, 90)):
                jobs.append((path, 50, 20, ph, mode, 470e3, 'J112F'))
            if mode in ('abrupt', 'lin100'):
                jobs.append((path, 1000, 20, 0, mode, 470e3, 'J112F'))
    res = pool(_soft_job, jobs)
    rows = [r for r in res if not isinstance(r, oc.SimError)]
    for r in res:
        if isinstance(r, oc.SimError):
            print('  FAILED', str(r)[:160])
    print(f'  {"path":5s} {"programme":13s} | ' + ' | '.join(f'{m:>22s}' for m in ('abrupt (v3)', 'lin 50 ms', 'lin 100 ms', 'lin 200 ms')))
    for path in ('ml', 'cr'):
        for f in (50, 1000):
            cells = []
            for mode in ('abrupt', 'lin50', 'lin100', 'lin200'):
                c = [r for r in rows if r['path'] == path and r['f'] == f and r['mode'] == mode]
                if not c:
                    cells.append('--'); continue
                w = max(c, key=lambda r: r['lf'])
                cells.append(f'{w["lf"] * 1e3:8.1f} mV (ph {w["ph"]:3d})')
            prog = max((r['prog'] for r in rows if r['path'] == path and r['f'] == f), default=float('nan'))
            print(f'  {"main L" if path == "ml" else "C/R L":5s} {f:5d} Hz +20 dBu | ' + ' | '.join(f'{c:>22s}' for c in cells)
                  + f'   (programme {prog:.1f} V pk at the XLR)')
    hdr('(e2) The linearised ladder\'s cost: C/R node headroom playing (control at -16.85 V). THD (H2-H6) of the C/R + input at\n'
        '     1 kHz, ladder B fed from 2.45K, levels at the node (dBu). With Rfb the gate sits at (Vctl + Vd) / 2, so a part with\n'
        '     |VGS(off)| = Vp conducts once |Vd| > VL - 2 Vp (hand: -5 V part 6.85 V pk = +16.0 dBu; -2.3 V 12.25 V pk = +21.0 dBu;\n'
        '     -1.68 V 13.5 V pk = +21.8 dBu); without Rfb a -5 V part conducts on negative peaks below -11.85 V (+20.7 dBu).')
    jobs = [(l, jm, rfb) for jm in ('J112P1', 'J112F', 'J112L', 'J112P5') for rfb in (470e3, 0) for l in (14, 16, 18, 20, 22)]
    hr = pool(_hr_job, jobs)
    print(f'  {"card":7s} {"Rfb":>5s} | ' + ' '.join(f'{l:+4d} dBu' for l in (14, 16, 18, 20, 22)))
    for jm in ('J112P1', 'J112F', 'J112L', 'J112P5'):
        for rfb in (470e3, 0):
            c = {r['lvl']: r for r in hr if not isinstance(r, oc.SimError) and r['jm'] == jm and r['rfb'] == rfb}
            print(f'  {jm:7s} {("470K" if rfb else "none"):>5s} | ' + ' '.join(f'{c[l]["thd"]:8.1f}' if l in c else '      --' for l in (14, 16, 18, 20, 22)))
    return rows, hr


# =========================================================================== (c) the bus events with the revised drive
EV_C = ['ramp2s', 'late_p_300', 'late_n_300', 'crow_n', 'crow_p', 'off_pfirst', 'off_nfirst', 'off_tog', 'lrs_a', 'lrs_b',
        'open_p_10', 'open_n_10', 'open_p_20', 'open_n_20']


def events():
    hdr('=== (c) THE BUS EVENTS WITH THE REVISED DRIVE v3 (om_ctrl section (5) bus replayed: full PSU + 2 m cable + console; MUTE_T 60 s\n'
        '    state and relays energised, except the power-up events, which start from 0 V with everything at rest; six G6K variants,\n'
        '    commit 1, no bounce). Times in ms after the event. "input muted" = MGATE above -5 V (a -5 V part conducts) / above -1 V\n'
        '    (a -1 V part conducts, so every part does); "NC closed" per relay (0.4 typ / 0.4 max / 1 typ / 1 max / 3 typ / 3 max);\n'
        '    "input muted first by" = the earliest NC closing minus the -1 V engage (the NC then makes dry; negative = the NC closes\n'
        '    while a part still plays). Power-up events: the input release (-1 V part pinched off) after the last NC opening.')
    jobs = [(ev, V3, coils_list(VARS), None) for ev in EV_C] + [(ev, V2, coils_list(VARS), None) for ev in ('crow_n', 'open_p_10')]
    res = pool(_bus_ctl_job, jobs)
    for (ev, q, c, w), r in zip(jobs, res):
        if isinstance(r, oc.SimError):
            print(f'  {ev} {q["ver"]}: FAILED {str(r)[:150]}'); continue
        tev = r['tev']
        up = ev.startswith(('ramp', 'late'))
        print(f'\n  {ev:11s} [{q["ver"]}] {oc.EVENTS[ev]["what"]}; bus min +{r["bmin"][0]:.2f} / {r["bmin"][1]:+.2f} V')
        print(f'    RAIL_OK low {fmt(r["rok"], tev)}; MUTE_GO low {fmt(r["go"], tev)}')
        print(f'    input muted (-5 V part conducts) {fmt(r["jon"][5.0], tev)}; (-1 V part conducts) {fmt(r["jon"][1.0], tev)}')
        nc = [r['nc'][n] for n in r['names']]
        print('    NC closed ' + ' / '.join(fmt(x, tev, nd=1) for x in nc))
        if up:
            last_open = max((x[1] for v in nc for x in v if x[1] is not None), default=None)
            rels = [x[0] for x in r['jrel'][1.0] if x[0] > (last_open or 0)]
            if last_open is not None and rels:
                print(f'    last NC opening {(last_open - tev) * 1e3:.1f} ms; input released (-1 V part) {(rels[0] - tev) * 1e3:.1f} ms: '
                      f'{(rels[0] - last_open) * 1e3:.1f} ms after it')
        else:
            eng = [x[0] for x in r['jon'][1.0] if x[0] >= tev - 1e-4]
            first_nc = min((x[0] for v in nc for x in v if x[0] >= tev - 1e-4), default=None)
            if eng and first_nc is not None:
                print(f'    engaged (-1 V part conducting) at {(eng[0] - tev) * 1e3:.2f} ms; first NC closing {(first_nc - tev) * 1e3:.2f} ms: '
                      f'input muted first by {(first_nc - eng[0]) * 1e3:.2f} ms')
            # re-release after the event while an NC is closed (the round-2 failure)
            ovs = [overlap(r['nc'][n], [x for x in r['jrel'][1.0] if x[0] > tev], r['tstop']) for n in r['names']]
            print('    NC closed while a -1 V part plays (ms per relay): ' + ' / '.join(f'{x * 1e3:.2f}' for x in ovs))
    return res


def _crow_job(job):
    """main L (no programme) through a crowbar / fault: one DUT per G6K variant, v3; the connector's peak diff / CM
    from the event until that relay's NC closes (what leaks: the DRV135's own fault step), and until the window end"""
    ev, model = job
    z = oc.bus_event(ev)
    tev = float(z['t_ev']) - float(z['t'][0])
    coils = coils_list(VARS)
    txt, names = oc.control(coils=coils)
    text = (f'.include {JLIB}\n{EXTRA_MODELS}{DUT_MODELS}{drv_model(model)}{oc.bus_pwl(ev)}{txt}{drive_text(V3)}'
            'VPROG prog 0 0\n')
    for v, n in zip(VARS, names):
        text += dut_main('d' + v.replace('.', 'p'), 'prog', 'mg', n)
    tstop = tev + 0.03
    vecs = ['mg', 'rail_ok'] + [f'{n.lower()}_snc' for n in names] + [f'd{v.replace(".", "p")}{s}' for v in VARS for s in ('op', 'on')]
    d = run_retry(text, safe_tag(f'crow_{ev}_{model}'), tstop, vecs, f'v(mute_t)={MT60:.6f} ' + ' '.join(oc.g6k_ic(n, True) for n in names))
    t = d['t']
    out = dict(ev=ev, model=model, per={})
    for v, n in zip(VARS, names):
        k = 'd' + v.replace('.', 'p')
        dif = d[f'{k}op'] - d[f'{k}on']; cm = (d[f'{k}op'] + d[f'{k}on']) / 2
        pre = (t > tev - 3e-3) & (t < tev)
        dif, cm = dif - dif[pre].mean(), cm - cm[pre].mean()
        ncs = [x for x in oc.intervals(t, d[f'{n.lower()}_snc'] > 0.5) if x[0] >= tev - 1e-4]
        tc = ncs[0][0] if ncs else t[-1]
        w = (t >= tev) & (t <= tc)
        out['per'][v] = dict(tc=tc - tev, d=float(np.max(np.abs(dif[w]))) if w.any() else 0.0,
                             c=float(np.max(np.abs(cm[w]))) if w.any() else 0.0,
                             d_all=float(np.max(np.abs(dif[t >= tev]))), c_all=float(np.max(np.abs(cm[t >= tev]))),
                             reopen=[(a - tev, None if b is None else b - tev) for a, b in ncs])
    return out


def crow(models=('beh0', 'tip')):
    hdr('(c2) Crowbars at DRV level, main L, no programme, v3 (the input mute is irrelevant here: VIN is ~0): the connector peak diff /\n'
        '     CM (V) from the event until each relay\'s NC first closes (what option 1 leaks: the DRV135\'s own fault step), the NC\n'
        '     closing time (ms) and the peak over the whole 30 ms window. beh0 = om_shunt.DRVB (vmin 0: drives at any supply,\n'
        '     pessimistic); tip = TI\'s macro patched (clamps cannot cross below 5.6 V of supply). Neither is proven below +/-4.5 V.')
    jobs = [(ev, m) for ev in ('crow_n', 'crow_p') for m in models]
    res = pool(_crow_job, jobs)
    for (ev, m), r in zip(jobs, res):
        if isinstance(r, oc.SimError):
            print(f'  {ev} {m}: FAILED {str(r)[:150]}'); continue
        print(f'  {ev:7s} {m:5s} | ' + ' | '.join(f'{v}: NC {x["tc"] * 1e3:5.2f} ms, {x["d"]:.3f} / {x["c"]:.3f} V (window {x["d_all"]:.2f} / {x["c_all"]:.2f})'
                                               for v, x in r['per'].items()))
    return res


# ======================================================================================= (h) parts and failure modes
PARTS_TXT = """=== (h) PARTS (option 1 + input mute, drive v3), created last in tools/gen_master.py, placed by moves_only
Per output x6 (main L / R, C/R L / R, phones L / R): Ra, Rb 1K 0805 thin film 1 %; J1, J2 MMBFJ112 SOT-23 (D = LADx_1 / LADx_2,
  G = MGATE, S = GNDA); the coupler's wiper-side pin moves to LADx_2: C29.1 MW_L -> LAD_ML_2, C35.1 MW_R -> LAD_MR_2, C124.1
  CRW_L -> LAD_CL_2, C128.1 CRW_R -> LAD_CR_2, C138.1 PHW_L -> LAD_PL_2, C147.1 PHW_R -> LAD_PR_2 (each wiper net then holds
  the pot's wiper and Ra.1 only). 24 parts, 60 pins.
Shared drive v3 (beside U10 / U11): 18 parts, 38 pins
  Qe   MMBT3906        E GNDD, B QE_B, C QE_C            | Reng 470R 0805   QE_C - MGATE        | Cg   47n X7R 50 V 0805  MGATE - GNDD
  Rrel 47K 0805        MGATE - -VL                       | Dcl  1N4148(W)   A -VL, K MGATE      | Rbias 100K 0805  QE_B - -VL
  Dbc  1N4148(W)       A QE_B, K GNDD                    | Df   1N4148(W)   A QE_B, K DF_K      | Rf   10K 0805    DF_K - RAIL_OK
  Rd   12K 0805        MUTE_GO - MUTE_GD                 | Dd   1N4148(W)   A MUTE_GD, K MUTE_GO
       (12K = v3b, recommended: sections (a1b) / (b1s); v3 = 10K as round 2, used in (b2)-(e), where the 16 % longer
       hold changes nothing but the release time)
  Cd   2.2u film 63 V (the C57 line, +/-10 % or better)  MUTE_GD - GNDD  [v2 had it to +VL]
  Dz   BZT52C3V3       K MUTE_GD, A MUTE_GZ              | Rb2  2K2 0805    MUTE_GZ - QE_B
  NEW in v3 (the reset on any RAIL_OK low):
  Qr   MMBT3906        E MUTE_GD, B QR_B, C -VL          | Rbe  100K 0805   QR_B - MUTE_GD      | Dr   1N4148(W)   A QR_B, K DR_K
  Rr   22K 0805        DR_K - RAIL_OK
Totals: 42 parts / 98 pins (round 2's v2: 38 / 89). Master 632 + 7 -> 674 + 7 parts, 1820 -> 1918 pins.
Option 1's own change: no parts; per relay K1-K6 the NO pins (4, 5) leave their nets (unconnected), COM (3, 6) stays on the line,
  NC (2, 7) stays on GNDA; the driver's Sense node and the link net merge (om_shunt.py's docstring).
Optional: 470K 0805 in series with each JFET gate (12 parts): a gate short then mutes only its own output (MGATE stays at
  -15.3 V for the others; ~10 us more on the engage, hand). Optional level trim: R34 / R39 / R132 / R136 2K2 -> 2K15 thin
  film (main and phones: +0.14 dB back of the ladder's -0.17 dB; C/R keeps -0.17 dB). R136, not R135 (R135 is the phones-R
  4K7 feedback resistor; round 2 named the wrong part).
BOM lines: MMBFJ112 +12; 1K thin film 0805 +12; MMBT3906 +2; BZT52C3V3 +1; 1N4148 (or 1N4148W / BAS16 SMD) +5 (Dcl, Dbc,
  Df, Dd, Dr); 47n X7R 50 V 0805 +1; Cd +1; 0805: 470R, 47K, 2 x 100K, 10K, 12K, 2K2, 22K.
Cd: it sets the release margin, so no class-2 ceramic at its nominal value (a 2.2u X7R derated to ~1 uF gives a 4.9 ms margin,
  section (a1)). v3 holds Cd at -14.4 / +4.5 V (muted / playing; 31-33 V in v2), so a 25 V part is enough on voltage and the
  round-2 '>= 50 V' rule was v2's. THT film (C57's line, +/-10 %): no free spot within 60 mm of the drive (section (g)); either
  put the film where there is room (MUTE_GD is a slow DC node) or use a 1812 SMD (a free spot 20 mm from the drive) of 2.2u
  100 V X7R with Rd 12K (v3b, section (a1b)), whose margin then survives -20 % of capacitance."""


FMEA_TXT = """=== (h2) FAILURE MODES, option 1 + input mute with drive v3 (from the circuit and the runs of (a) / (b) / (c); 'found' = shows
    at once in use; 'latent' = needs a bench / production check)
  part / fault                  | effect                                                                         | shows
  Qe C-E short, Cg short        | MGATE held at 0 V: all six inputs muted; option 1's drivers idle (0.18 W)      | found
  Rd open, Dz open, Rb2 open    | GD never lifts the base: all six muted for good                                | found
  Cd short, Qr C-E short        | GD held at 0 V / -VL: all six muted                                             | found
  Rrel open                     | MGATE never goes negative: all muted                                            | found
  Qe open, Reng open            | no input mute at any event; option 1 falls back to round 1 (0.6-2.6 W in a     | latent
                                | muted driver with programme, 0.4-14.6 V un-mute steps, a hot NC make)          |
  Dcl short                     | Reng 470R across GNDD to -VL while muting: 0.6 W, Reng opens -> as Qe open     | latent
  Cd open                       | no delay: the input releases ~0.1 ms after MUTE_GO, before the NC opens (0.8-  | latent
                                | 2.3 ms): the driver drives the closed NC for 1-2 ms at every power-up (a       |
                                | volts-level un-mute, as option 1 alone, shorter) and after every dip            |
  Rbias open                    | release threshold falls to GD ~ -1.4 V: power-up release +9.1 ms (3.5 ms after | latent,
                                | the latest NO settling, after every NC opening at <= 2.3 ms); after a dip the   | benign
                                | input re-releases 8.1-9.9 ms after RAIL_OK, 2.9-7.2 ms after the last NC opens  |
  Dz short (or a soft zener)    | release ~+10 ms (no zener) / +21 ms (NBV 8): still after the NC                 | latent
  Qr open, Dr open, Rr open     | no reset: back to v2 on dips that leave MUTE_GO high (the input plays while an  | latent
                                | NC is closed: volts at the dip's end, section (b2) v2 rows)                     |
  Rbe open                      | Qr's base floats while RAIL_OK is high (Dr blocks): leakage can only hold GD    | benign
                                | down (muted longer)                                                             |
  Df or Rf open                 | the engage waits for Qr to pull GD under the threshold (sub-ms, not simulated)  | latent
  Dd open                       | GD leaves only through Qr / Rd when MUTE_GO falls (RAIL_OK engages anyway)       | benign
  JFET D-S short / Ra or Rb open| that output silent                                                              | found
  JFET G-S or G-D short         | MGATE tied to the node: all six muted (the optional 470K per gate keeps it to   | found
                                | that output)                                                                    |
  one JFET open                 | that output's muted depth -38 / -42 dB instead of -58..-65 dB                   | latent
  Q1, R59 or RLY_DRV open; one  | that relay's NC stays closed in play while the input releases on MUTE_GO: the   | found (silent),
  coil open                     | DRV135 drives programme into the shorted line: 0.84-2.6 W (ti, round 1),        | driver heats
                                | Tj 140-210 C at 40 C ambient (est.)                                             |
  welded / stuck-closed NC      | the same for that output                                                        | found (silent)
  NC fails open (contact film)  | that output keeps the input mute's depth only (-46..-62 dB) and the DRV135's    | latent
                                | own power-up / -down steps (0.5-1.6 V diff, 0.9-3.2 V CM) reach its connector   |
  coil short, Q1 C-E short      | the NCs never close: as above for every output                                  | latent"""


def parts():
    print('\n' + PARTS_TXT)
    print('\n' + FMEA_TXT)


SECTIONS = dict(gate=lambda: (gate(), sags()), dipctl=dipctl, dipdrv=dipdrv, events=lambda: (events(), crow()),
                crmono=crmono, soft=soft, depth=depth, parts=parts)

# ================================================================================= (g) placement probes (scratch copy)
KPY = os.environ.get('KPY', '/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3')
FP_R, FP_SOT, FP_SOD = 'Resistor_SMD:R_0805_2012Metric', 'Package_TO_SOT_SMD:SOT-23', 'Diode_SMD:D_SOD-123'
FP_C, FP_FILM, FP_1812 = 'Capacitor_SMD:C_0805_2012Metric', 'Capacitor_THT:C_Rect_L7.2mm_W7.2mm_P5.00mm_FKS2_FKP2_MKS2_MKP2', \
    'Capacitor_SMD:C_1812_4532Metric'
# the couplers' wiper-side pads and the pot wiper pads (boards/master/master.kicad_pcb, read 2026-11-13)
LADDER_PADS = {'ML': ((29.82, 430.38), (33.6, 435.75)), 'MR': ((48.77, 430.65), (45.0, 435.75)),
               'CL': ((42.77, 152.88), (66.8, 134.0)), 'CR': ((49.22, 144.65), (69.3, 134.0)),
               'PL': ((11.77, 288.38), (56.98, 156.0)), 'PR': ((17.72, 288.65), (59.48, 156.0))}
DRIVE_ANCHOR = (52.0, 184.0)          # between U10 (RAIL_OK, +/-VL) and U11 (MUTE_GO)
KEEPOUTS = [(0, 186, 4.0, 299, 'FB'), (74.6, 186, 78.6, 299, 'FB'), (21.0, 202.2, 58.0, 220.0, 'B')]   # place_master.py


def place(workdir=None):
    """tools/freespot.py (the placer's guard rules) on a scratch copy of the board, one new part at a time, each spot
    added to OCC for the next (GAP 0.3 mm as the packer, RMAX 30 mm). Nothing in boards/ is written."""
    import shutil
    workdir = workdir or os.environ.get('OM_PLACE_DIR', os.path.join(RAW, 'om_opt1im_place'))
    os.makedirs(workdir, exist_ok=True)
    board = os.path.join(workdir, 'master_copy.kicad_pcb')
    shutil.copy(os.path.join(oc.REPO, 'boards', 'master', 'master.kicad_pcb'), board)
    hdr('=== (g) PLACEMENT PROBES: tools/freespot.py on a scratch copy of boards/master/master.kicad_pcb (GAP 0.3 mm, search radius\n'
        '    30 mm, place_master.py\'s keep-outs x < 4 / x > 74.6 for y 186-299 and J1\'s wire entries (B) as OCC boxes; every spot\n'
        '    taken is added to OCC for the next part). Ladders on the bottom (the 2.2u couplers are THT on B), anchored 3 mm from the\n'
        '    coupler\'s wiper-side pad towards the pot\'s wiper pad; the drive on the bottom between U10 and U11.')
    occ = []
    box = lambda x0, y0, x1, y1: f'{(x0 + x1) / 2:.2f},{(y0 + y1) / 2:.2f},{x1 - x0:.2f},{y1 - y0:.2f}'

    def spot(fp, side, ax, ay, rmax=60):
        keep = [box(*k[:4]) for k in KEEPOUTS if side in k[4]]
        env = dict(os.environ, OCC=';'.join(occ + keep), GAP='0.3', RMAX=str(rmax))
        r = subprocess.run([KPY, os.path.join(oc.REPO, 'tools', 'freespot.py'), board, fp, side, '0', str(ax), str(ay), '1'],
                           capture_output=True, text=True, env=env, timeout=900)
        m = re.findall(r'free at \(([-0-9.]+), ([-0-9.]+)\) ([0-9.]+) mm from the anchor; box \(([^)]*)\)', r.stdout)
        if not m:
            return None
        x, y, dist, b = m[0]
        bb = tuple(float(v) for v in b.split(','))
        occ.append(box(*bb))
        return float(x), float(y), float(dist)
    rows = []
    for o, (c, w) in LADDER_PADS.items():
        dd = math.dist(c, w)
        ax, ay = round(c[0] + 3 * (w[0] - c[0]) / dd, 2), round(c[1] + 3 * (w[1] - c[1]) / dd, 2)
        for nm, fp in (('Ra', FP_R), ('Rb', FP_R), ('J1', FP_SOT), ('J2', FP_SOT)):
            rows.append((f'{o} {nm}', fp, 'B', (ax, ay), spot(fp, 'B', ax, ay)))
    for nm, fp in (('Qe', FP_SOT), ('Reng', FP_R), ('Cg', FP_C), ('Rrel', FP_R), ('Dcl', FP_SOD), ('Rbias', FP_R), ('Dbc', FP_SOD),
                   ('Df', FP_SOD), ('Rf', FP_R), ('Rd', FP_R), ('Dd', FP_SOD), ('Dz', FP_SOD), ('Rb2', FP_R), ('Qr', FP_SOT),
                   ('Rbe', FP_R), ('Dr', FP_SOD), ('Rr', FP_R)):
        rows.append((f'drive {nm}', fp, 'B', DRIVE_ANCHOR, spot(fp, 'B', *DRIVE_ANCHOR)))
    for side in ('B', 'F'):
        rows.append(('drive Cd (THT film)', FP_FILM, side, DRIVE_ANCHOR, spot(FP_FILM, side, *DRIVE_ANCHOR, rmax=120)))
    rows.append(('drive Cd (1812)', FP_1812, 'B', DRIVE_ANCHOR, spot(FP_1812, 'B', *DRIVE_ANCHOR)))
    for nm, fp, side, a, r in rows:
        print(f'  {nm:22s} {fp.split(":")[1]:48s} {side} anchor {a} -> ' +
              (f'({r[0]:.2f}, {r[1]:.2f}), {r[2]:.1f} mm' if r else 'no free spot within the radius'))
    return rows


SECTIONS['place'] = place


def dipsens():
    hdr('(b1s) v3 corners on the dips that transfer relays while MUTE_GO stays high (60 s state): a weak LM393 (6 mA sink, the\n'
        '     LM393B minimum, for U10 and U11), a soft-knee zener (NBV 8), Rbias open, Cd -20 %. Re-release = the input\n'
        '     (-1 V part) pinched off again, ms after RAIL_OK returns; margin = re-release minus the last NC opening (the\n'
        '     brief: >= 3 ms bounce + 14 ms); OVERLAP = NC closed while a -1 V part plays, ms, max over the six relays.')
    corners = [('v3', V3), ('v3 LM393 6 mA', dict(V3, isnk='6m')), ('v3 zener NBV 8', dict(V3, zen='DZ33S8')),
               ('v3 Rbias open', dict(V3, rbias=1e12)), ('v3 Cd -20 %', dict(V3, cd=1.76e-6)),
               ('v3 Qr coll. 220R', dict(V3, rqc=220.0)), ('v3b (Rd 12K)', dict(V3, rd=12e3))]
    dips_ = [('p', 12.0, 0.5), ('p', 12.0, 2), ('p', 12.0, 3), ('n', -12.0, 0.5), ('n', -12.0, 4)]
    jobs = [(rail, lev, ms, 'b', MT60, dict(q, ver=name)) for name, q in corners for rail, lev, ms in dips_]
    res = pool(_dipc_job, jobs)
    print(f'  {"corner":16s} | ' + ' | '.join(f'{r}{abs(l):.0f} V {m} ms' for r, l, m in dips_) + '   (re-release / margin / overlap, ms)')
    for name, q in corners:
        cells = []
        for rail, lev, ms in dips_:
            r = next((x for x in res if not isinstance(x, oc.SimError) and x['ver'] == name and x['rail'] == rail and x['ms'] == ms), None)
            if r is None or r['rerel'] is None:
                cells.append('RA / - / -' if r is not None else 'FAILED'); continue
            rok_back = r['rok'][-1][1]
            lo = max((x[1] for v in VARS for x in r['nc'][v] if x[1] is not None), default=None)
            mar = (r['rerel'] + rok_back - lo) * 1e3 if lo is not None else float('nan')
            ov = max(r['ov'][(v, 1.0)] for v in VARS) * 1e3
            cells.append(f'{r["rerel"] * 1e3:5.1f} / {mar:5.1f} / {ov:4.2f}')
        print(f'  {name:16s} | ' + ' | '.join(f'{c:>20s}' for c in cells))
    return res


SECTIONS['dipsens'] = dipsens


V3B = dict(V3, ver='v3b', rd=12e3)       # v3 with Rd 12K: more release margin at the corners


def gate2():
    hdr('(a1b) Power-up release margin of v3 with Rd 12K (v3b) at the corners (same set-up as (a1); margin = the -1 V part\'s\n'
        '      release minus the latest NO settling incl. its 3 ms bounce; the brief: >= ~14 ms)')
    variants = [('v3b', V3B, '16m'), ('v3b Cd -10 %', dict(V3B, cd=1.98e-6), '16m'), ('v3b Cd -20 %', dict(V3B, cd=1.76e-6), '16m'),
                ('v3b zener NBV 8', dict(V3B, zen='DZ33S8'), '16m'), ('v3b LM393 6 mA sink', V3B, '6m'),
                ('v3 Cd -10 %', dict(V3, cd=1.98e-6), '16m'), ('v3b Cd -20 % + NBV 8 + 6 mA', dict(V3B, cd=1.76e-6, zen='DZ33S8'), '6m')]
    res = pool(_up_job, variants)
    for (name, q, isnk), r in zip(variants, res):
        if isinstance(r, oc.SimError):
            print(f'  {name:30s} FAILED {str(r)[:120]}'); continue
        nol = max(x for x in r['no_last'] if x is not None)
        rel = r['rel']
        print(f'  {name:30s} release (-1 V part) {rel[1.0] * 1e3:5.1f} ms after MUTE_GO; latest NO settled {nol * 1e3:4.2f} ms; '
              f'margin {(rel[1.0] - nol) * 1e3:5.1f} ms')
    return res


SECTIONS['gate2'] = gate2


def tiponly():
    """the 'tip' runs of (c2) and (d)(i). TI's macro is included from raw/models_tip (built by tipatch.py at run time);
    run with the local ngspice first in PATH when a remote-ngspice wrapper cannot see that folder"""
    crow(models=('tip',))
    hdr('(d)(i) tip: muted with programme, 1 kHz +20 dBu (as the beh0 rows of (d)(i))')
    r = pool(_muted_job, [(1000, 20, 'tip')])[0]
    if isinstance(r, oc.SimError):
        print('  FAILED', str(r)[:200]); return
    print('  ' + ' | '.join(f'{tg}: {r[tg]["pdie"]:5.3f} W {r[tg]["ivo"] * 1e3:5.2f} mA {r[tg]["cpl"]:6.4f} V {r[tg]["vin"] * 1e3:6.2f} '
                            f'{r[tg]["line"] * 1e3:6.3f}' for tg in ('ml', 'cr', 'mo')))


SECTIONS['tiponly'] = tiponly


if __name__ == '__main__':
    t0 = time.time()
    print(f'om_opt1im.py (round 3, item opt1im), {subprocess.run(["ngspice", "-v"], capture_output=True, text=True).stdout.split(chr(10))[1].strip()}'
          ' - every run checked by om_ctrl.run: no abort / timestep / singular-matrix message, time vector to tstop, no interp / linearize')
    for s in (sys.argv[1:] or list(SECTIONS)):
        SECTIONS[s]()
    print(f'\nrejected runs: {len(oc.REJECTED)} {oc.REJECTED[:20]}; retried and passed: {len(RETRIED)} {RETRIED[:20]}; wall {time.time() - t0:.0f} s')
