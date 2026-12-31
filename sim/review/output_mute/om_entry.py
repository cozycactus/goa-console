"""Option 2b of the output-mute proposal: a switch in the supply path, between the PSU's two regulators and the console,
and the power-down measures of item (c); also option 3 ("both together" = option 1's shunt contacts + 2b, and
"neither" = the PSU as built, no relay). The deck is om_track.py's (PSU with the LM1084 fold-back limit, cable, console
with its rail-to-rail op-amp load, one un-muted DRV135); this file only chooses its options and prints the tables.

The switch sits in the PSU, between each LM1084's output (+V node / 0 V node of the -V regulator) and the output
terminal J3 (10 uF + 100 nF per rail on the console side), so the whole console (strips, groups, master: aux and sub
too) is behind it:
  relay  2-pole power relay, closes 10 ms after enable, opens 5 ms (trel) after it drops, the -V pole 0.5 ms later both
         ways. It stalls the LM1084s when it closes (fold-back), so its power-down rows start with the contacts already
         closed (rpre = 1: the console powered as built) and open them trel after the power-down latch
  ramp   section 'ramp': a 3 / 4 V pedestal (sfast up to vknee) before the srate ramp, and the slave servo's offset
  fet    one MOSFET per rail (P on +V, N on -V; sources at the regulators, body diodes conduct console -> PSU)
  fet2   back-to-back pairs (no body-diode path while off)
  MOSFET control (behavioural): ok = both regulated outputs beyond 16.2 V and both SMPS inputs (the LC nodes) above
  20 V; after tdon (100 ms) of ok the +V MOSFET's drain follows a ramp reference at srate V/s (servo) and the -V MOSFET
  is slaved to it (|V-| held to V+ - eps), both fully on at the top; when ok drops (an input below 20 V: the early
  warning, ~1.3 ms before the LM1084 drops out; a regulated rail below 16.2 V; a crowbar) both gates are pulled off
  within ~5 us whatever the servo asks.
Power-down measures (enabled by the power-down latch pd, set when ok drops after it has been up):
  (i)   nothing more: the console's rails decay at their own load rates (+V has 0.52 A more to ground)
  (ii)  both SCRs fired as a dump (pdscr; with 'fet' the console discharges through the body diodes and the cable), or
        a 1R load per rail at J3 (dump, rd); for the crowbar fault: xtrig = either SCR fires the other ~20 us later
  (iii) an active balancing load at J3 (bal): loads the larger rail, gb = 20 A/V of (V+ + V-)/2, at most imax = 3 A,
        working while the total supply is above 3 V (an op-amp's minimum)
Both together: mute = option 1's shunt contacts on the DUT (NC from each Sense node to ground until 2.8 s after RAIL_OK).

usage: python3 sim/review/output_mute/om_entry.py [beh|ti] [vmin] [all|up|ramp|down|both|neither]  -> om_entry.out
"""
import sys, numpy as np
from om_track import runmany, row, mv, HDR, HAVE_TI

# one strip's 10R (VA) sees V(sap) - V(wbp); the M25SI fuses at >= 3 W, the fastest in ~1 ms at 6.5 W (CS6)
UPC = [('both SMPS together', dict()), ('SMPS B 100 ms late', dict(tb=0.1)), ('SMPS B 300 ms late', dict(tb=0.3)),
       ('SMPS A 300 ms late', dict(ta=0.3)), ('together, SMPS rise 10 ms', dict(tr=0.01)),
       ('together, LM1084 limits x0.69', dict(kila=0.69, kilb=0.69)),
       ('SMPS B 300 ms late, limits x0.69', dict(tb=0.3, kila=0.69, kilb=0.69))]
DNC = [('mains-off: SMPS A (+V) stops 16 ms before B', dict(toffa=1.6, toffb=1.616)),
       ('mains-off: SMPS A stops 7 ms before B', dict(toffa=1.6, toffb=1.607)),
       ('mains-off: SMPS B stops 7 ms before A', dict(toffa=1.607, toffb=1.6)),
       ('mains-off: both stop together', dict(toffa=1.6, toffb=1.6)),
       ('SMPS B alone stops', dict(toffb=1.6)), ('SMPS A alone stops', dict(toffa=1.6)),
       ('-V crowbar (SCR Q4)', dict(tcrowb=1.6)), ('+V crowbar (SCR Q2)', dict(tcrowa=1.6))]


def sw_up(model, vmin):
    print('\n-- 2b power-up: the switch closes / ramps after both regulators are in regulation (+100 ms); 0-1.4 s')
    print(HDR + '  +V FET peak W / J   -V FET peak W / J   SMPS A / B peak A')
    jobs, names = [], []
    for sw in ('relay', 'fet', 'fet2'):
        for name, p in UPC:
            if sw == 'relay' and name not in ('both SMPS together', 'SMPS B 300 ms late'): continue
            if sw == 'fet' and name not in ('both SMPS together', 'SMPS B 300 ms late'): continue
            jobs.append((model, dict(p, sw=sw, vmin=vmin), 1.4, f'om_entry_{model}', 0, 1.4))
            names.append(f'{sw:5s} srate 100 V/s  {name}')
    for sr in (50, 200):
        jobs.append((model, dict(sw='fet2', srate=sr, vmin=vmin), 1.4, f'om_entry_{model}', 0, 1.4))
        names.append(f'fet2  srate {sr:3d} V/s  both SMPS together')
    for nm, p in [('-V slaved, servo offset eps 0.2 V', dict(eps=0.2)),
                  ('own ramps (no slave), -V 2 % faster', dict(slave=0, dn=0.02)),
                  ('own ramps, -V 5 % faster', dict(slave=0, dn=0.05)),
                  ('own ramps, -V 10 % faster', dict(slave=0, dn=0.10)),
                  ('own ramps, equal, -V started 1 ms later', dict(slave=0, tdn=1e-3)),
                  ('own ramps, equal, -V started 5 ms later', dict(slave=0, tdn=5e-3))]:
        jobs.append((model, dict(sw='fet2', vmin=vmin, **p), 1.4, f'om_entry_{model}', 0, 1.4))
        names.append(f'fet2  srate 100 V/s  together, {nm}')
    for n, m in zip(names, runmany(jobs)):
        ex = '' if 'err' in m else (f'  {m["pp"]:8.1f} / {m["ep"]:5.2f}    {m["pn"]:8.1f} / {m["en"]:5.2f}    '
                                    f'{m["ia"]:5.2f} / {m["ib"]:5.2f}')
        print(row(n, m, extra=ex))


VARS = [('fet2 (i)            ', dict(sw='fet2')),
        ('fet2 (ii) 1R dump   ', dict(sw='fet2', dump=1, rd=1.0)),
        ('fet2 (iii) balancer ', dict(sw='fet2', bal=1)),
        ('fet  (i)            ', dict(sw='fet')),
        ('fet  (ii) SCR dump  ', dict(sw='fet', pdscr=1, xtrig=1)),
        ('fet  (iii) balancer ', dict(sw='fet', bal=1)),
        ('fet  (iii) + xtrig  ', dict(sw='fet', bal=1, xtrig=1)),
        ('relay (i)           ', dict(sw='relay', rpre=1)),
        ('relay (iii) balancer', dict(sw='relay', rpre=1, bal=1)),
        ('relay (i) 15 ms     ', dict(sw='relay', rpre=1, trel=0.015)),
        ('none (as built)     ', dict(sw='none')),
        ('none + xtrig        ', dict(sw='none', xtrig=1))]


def sw_down(model, vmin):
    print('\n-- 2b power-down and faults at 1.6 s (rails up, switch closed); 1.59-2.2 s. Balancer and the strips\' 10R '
          '(M25SI: fuses at >= 3 W, the fastest in ~1 ms at 6.5 W)')
    print(HDR + '  balancer pk W / J  bal pk A   strip 10R pk W / ms > 6.5 W   SCR pk A')
    jobs, names = [], []
    for name, p in DNC:
        for vn, v in VARS:
            if v.get('xtrig') and v['sw'] == 'none' and 'crowbar' not in name: continue
            if vn.startswith('relay') and 'crowbar' in name and ('balancer' in vn or '15 ms' in vn): continue
            jobs.append((model, dict(p, vmin=vmin, **v), 2.2, f'om_entry_{model}', 1.59, 2.2))
            names.append(f'{vn} {name}')
    for n, m in zip(names, runmany(jobs)):
        ex = '' if 'err' in m else (f'  {m["pb"]:6.1f} / {m["eb"]:5.2f}  {m["ibal"]:6.2f}   '
                                    f'{m["p10"]:7.1f} / {m["t65"]*1e3:5.2f}   {m["iscr"]:6.1f}')
        print(row(n, m, up=False, extra=ex))


def both(model, vmin):
    print('\n-- option 3 "both together": option 1 (shunt contacts, mute=1) with the PSU as built, and with 2b '
          '(fet2 + balancer). DRV135 pin current (largest |I| in either 22R) and the connector, whole run')
    print(HDR + '  pin mA')
    jobs, names = [], []
    for name, p, t, a in [('power-up, SMPS B 100 ms late (un-mute at ~3.3 s)', dict(tb=0.1), 3.6, 0),
                          ('power-up, both together', dict(), 3.6, 0),
                          ('mains-off at 3.6 s, SMPS A stops 16 ms before B', dict(toffa=3.6, toffb=3.616), 4.2, 3.59),
                          ('-V crowbar at 3.6 s', dict(tcrowb=3.6), 4.2, 3.59)]:
        for vn, v in [('1 alone (as built)', dict(sw='none', mute=1)), ('1 + 2b fet2 + bal ', dict(sw='fet2', bal=1, mute=1)),
                      ('2b alone (no relay)', dict(sw='fet2', bal=1))]:
            jobs.append((model, dict(p, vmin=vmin, **v), t, f'om_entry_{model}', a, t))
            names.append(f'{vn}  {name}')
    for n, m in zip(names, runmany(jobs)):
        ex = '' if 'err' in m else f'  {m["ipin"]*1e3:6.2f}'
        print(row(n, m, up=('power-up' in n), extra=ex))


def ramp(model, vmin):
    """the ramp's shape: a 3 V pedestal (1000 V/s up to vknee, then srate) passes the DRV135's dead zone quickly"""
    print('\n-- 2b ramp shape and the slave servo\'s offset (fet2, both SMPS together); 0-1.4 s')
    print(HDR + '  +V FET peak W / J   -V FET peak W / J   SMPS A / B peak A')
    jobs, names = [], []
    for nm, p in [('linear 70 V/s', dict(srate=70, sfast=70)),
                  ('3 V pedestal (1000 V/s), then 70 V/s', dict(srate=70, sfast=1000, vknee=3)),
                  ('4 V pedestal (3000 V/s), then 70 V/s', dict(srate=70, sfast=3000, vknee=4)),
                  ('3 V pedestal, then 70 V/s, slave offset ~5 mV', dict(srate=70, sfast=1000, vknee=3, eps=-0.045)),
                  ('3 V pedestal, then 70 V/s, slave offset ~-45 mV (-V ahead)', dict(srate=70, sfast=1000, vknee=3, eps=-0.095)),
                  ('3 V pedestal, then 70 V/s, slave offset 0.25 V', dict(srate=70, sfast=1000, vknee=3, eps=0.2)),
                  ('3 V pedestal, then 70 V/s, SMPS B 300 ms late, limits x0.69',
                   dict(srate=70, sfast=1000, vknee=3, tb=0.3, kila=0.69, kilb=0.69))]:
        jobs.append((model, dict(sw='fet2', vmin=vmin, **p), 1.4, f'om_entry_{model}', 0, 1.4))
        names.append(f'fet2  {nm}')
    for n, m in zip(names, runmany(jobs)):
        ex = '' if 'err' in m else (f'  {m["pp"]:8.1f} / {m["ep"]:5.2f}    {m["pn"]:8.1f} / {m["en"]:5.2f}    '
                                    f'{m["ia"]:5.2f} / {m["ib"]:5.2f}')
        print(row(n, m, extra=ex))


def neither(model, vmin):
    """the PSU as built, no relay: what a powered monitor's input sees, in dB against +4 dBu's peak (1.74 V)"""
    print('\n-- option 3 "neither": the PSU as built, no output relay. What a powered monitor sees at each event; '
          'dB re the peak of +4 dBu (1.74 V); balanced input = the differential, unbalanced (TS) = one leg')
    print(f'{"event":56s} {"state":>15s} {"diff mV":>8s} {"dB":>6s} {"leg mV":>8s} {"dB":>6s} {"CM mV":>8s}')
    ev = [('power-up, both SMPS together', dict(), 1.4, 0, True), ('power-up, SMPS B 100 ms late', dict(tb=0.1), 1.4, 0, True),
          ('power-up, SMPS B 300 ms late', dict(tb=0.3), 1.4, 0, True),
          ('power-up, SMPS A 300 ms late', dict(ta=0.3), 1.4, 0, True)] + \
         [(n, p, 2.2, 1.59, False) for n, p in DNC]
    jobs = [(model, dict(p, vmin=vmin, sw='none'), t, f'om_entry_{model}', a, t) for n, p, t, a, u in ev]
    for (n, p, t, a, u), m in zip(ev, runmany(jobs)):
        if 'err' in m: print(f'{n:56s} ERROR'); continue
        r = m['r']; st = row('', m, up=u).split()[0] if u else 'ok'
        db = lambda v: 20 * np.log10(max(v, 1e-9) / 1.74)
        print(f'{n:56s} {st:>15s} {mv(r["diff"])} {db(r["diff"]):6.1f} {mv(r["leg"])} {db(r["leg"]):6.1f} {mv(r["cm"])}')


if __name__ == '__main__':
    model = sys.argv[1] if len(sys.argv) > 1 else 'beh'
    vmin = float(sys.argv[2]) if len(sys.argv) > 2 else 0
    what = sys.argv[3] if len(sys.argv) > 3 else 'all'
    if model == 'ti' and not HAVE_TI:
        print("(TI's DRV134.LIB not found: set TI_MODELS)"); sys.exit(0)
    print(f'\n=== {model}{f", vmin {vmin:g} V" if model == "beh" else " (TI DRV134.LIB)"}: option 2b (switch in the PSU '
          f'output), the power-down measures, option 3 ===')
    if what in ('all', 'up'): sw_up(model, vmin)
    if what in ('all', 'ramp'): ramp(model, vmin)
    if what in ('all', 'down'): sw_down(model, vmin)
    if what in ('all', 'both'): both(model, vmin)
    if what in ('all', 'neither'): neither(model, vmin)
