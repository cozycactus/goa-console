"""Routing rules for the placed boards: net classes in each project (.kicad_pro) and custom DRC rules (.kicad_dru), from
routing_guide.md and docs/studies/emc_placement_study.md. Settings only, no copper. Run with KiCad's Python after any re-placement
or netlist change (the classes are assigned by exact net name, and unnamed nets are named by their pins):
  $KPY tools/netrules.py [board ...]          (default: the strip, group, master and jig boards with their jack boards)
It also writes the board-wide fab limits (FAB, JLCPCB's capabilities) into every project, the PSU's too.
Classes, first match wins:
  Ground       GNDA, GNDD, GNDM, PHONESGND (pours; tracks where a pour can't reach)
  WingFeed     nets through a wing PTC (the master's +-VBUS and +-VBUS_L / _R): a whole wing, up to ~2 A
  HighCurrent  the PSU's 4 A paths (SMPS in, after the chokes, the outputs, 0 V); the PSU's EARTH is Chassis
  Chassis      CHASSIS (jack sleeves and the plated standoffs)
  Power        the bus and op-amp rails (+-VBUS*, +-VA, +-VP and +-VPR before its regulators, +-VM)
  LogicSupply  +-VL, +5VL
  Bus          signal lines on the 34-way bus header (summing buses, PFL, PFLDET, GCANCEL)
  Entry        signal lines on a jack or a board-to-board link (they arrive from outside the board)
  HighZ        op-amp input nets with no op-amp output on them (summing nodes, resistor-fed + inputs, pot wipers),
               and the phones guard's detector dividers (MUTE_HIGHZ)
  Switching    LED, comparator-output, DG413-logic, relay-coil and transistor nets (tools/emc_check.py aggressors)
  Default      everything else (op-amp outputs and the low-impedance audio between stages)
The rules keep HighZ / Entry / Bus copper 1 mm from Switching and 0.5 mm from LogicSupply (tracks, vias and zones;
pad to pad is placement, which tools/emc_check.py measures: a DG413's logic pin sits 0.67 mm from a bus pin), GNDD 0.5 mm from GNDA (the two
grounds meet only at the net tie), CHASSIS 0.5 mm from everything else, Power and Ground tracks wide, and flag a HighZ
net routed longer than 60 mm. On the 4-layer boards (the strip, group and master mains) they also keep In1.Cu (GND) free
of tracks and of anything but ground zones, HighZ / Entry / Bus tracks off In2.Cu (GND2), the rails and GNDD on In2
inside the rail corridor (the RAILS rule area), and HighZ / Entry / Bus tracks on B.Cu out of that corridor."""
import json, os, re, sys
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emc_check import load, classify

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BOARDS = ('channel_strip', 'jack_board', 'group', 'group_jack_board', 'master', 'master_jack_board',
          'jig_master_stub', 'jig_load_board')
# the board-wide fab limits (Board Setup > Constraints), every project incl. the PSU: JLCPCB's published capabilities
# (jlcpcb.com/capabilities/pcb-capabilities, read 2026-10-27) or our own stricter choice where noted
FAB = {'min_clearance': 0.15,                 # pad to pad, different nets (JLCPCB 0.15)
       'min_track_width': 0.1,                # JLCPCB 0.10 on 2 layers, 0.09 on 4; the net classes use >= 0.2
       'min_through_hole_diameter': 0.3,      # ours: 0.3 mm holes cost nothing extra (JLCPCB from 0.15)
       'min_via_diameter': 0.5,               # ours (the classes use 0.6 / 0.8); JLCPCB from 0.25
       'min_via_annular_width': 0.1,          # JLCPCB: via pad 0.1 (0.15 preferred) over the hole
       'min_hole_clearance': 0.28,            # JLCPCB: plated hole to track 0.28 (0.35 recommended)
       'min_hole_to_hole': 0.45,              # JLCPCB: pad holes 0.45 apart (vias 0.2)
       'min_copper_edge_clearance': 0.5,      # ours (JLCPCB 0.2 to a routed edge)
       'min_silk_clearance': 0.15,            # JLCPCB: silk 0.15 from pads
       'min_text_height': 1.0,                # JLCPCB: text >= 1.0 mm high
       'min_text_thickness': 0.15}            # JLCPCB: silk lines >= 0.15 mm
GROUND = {'GNDA', 'GNDD', 'GNDM', 'PHONESGND'}
POWER = re.compile(r'^[+-](VBUS(_[LR])?|VA|VPR?|VM)$')
LOGIC = {'+VL', '-VL', '+5VL'}
OPAMP = ('OPA', 'TL072')      # SOIC-8 duals: inputs on pins 2 / 3 / 5 / 6, outputs 1 / 7 (the DRV135's pins are not: 2 / 3 / 5 / 6 are Sense- / GND / V- / V+)
# name: (track width, clearance, via diameter, via drill), mm
CLASSES = {'Default': (0.25, 0.2, 0.6, 0.3), 'Ground': (0.6, 0.2, 0.6, 0.3), 'Chassis': (1.5, 0.5, 0.8, 0.4),
           'Power': (0.8, 0.2, 0.8, 0.4), 'LogicSupply': (0.4, 0.2, 0.6, 0.3), 'Bus': (0.3, 0.2, 0.6, 0.3),
           'Entry': (0.3, 0.2, 0.6, 0.3), 'HighZ': (0.2, 0.2, 0.6, 0.3), 'Switching': (0.25, 0.2, 0.6, 0.3),
           'WingFeed': (2.0, 0.3, 1.0, 0.5), 'HighCurrent': (3.0, 0.3, 1.0, 0.5)}
# the PSU (psu_spec.md section 7): its 4 A paths, SMPS in -> chokes -> MOSFETs -> sense resistors -> output, and the 0 V return
PSU_HIGH = {'POS_IN', 'NEG_IN', 'POS_LC', 'NEG_LC', 'POS_S', 'NEG_S', '+V', '-V', '0V'}
DETECTOR = {'PK', 'OL_NN'}     # strip overload peak lines (CS1): diode current pulses at overload, up to ~330 mm long
# the phones guard's detector and window dividers (15-590K at comparator inputs, which the op-amp rule doesn't see)
MUTE_HIGHZ = {'DET_L', 'DET_R', 'VH_D', 'VL_D', 'S_P', 'S_N', 'REF_P', 'REF_N'}
# class clearances stay at the board's 0.2 mm: footprints have pad gaps down to 0.25 mm (the load board's slide switches);
# the wider spacings are track rules in DRU
DRU = """(version 1)
# GENERATED by tools/netrules.py (routing_guide.md); edit the script, not this file
# KiCad: where several rules set the same constraint, the later one in this file wins, so the general
# track spacing comes first and the wider, more specific spacings after it
(rule "bus, entry and high-impedance tracks 0.3 mm from other copper"
  (condition "(A.NetClass == 'Bus' || A.NetClass == 'Entry' || A.NetClass == 'HighZ') && A.Type == 'Track' && A.NetName != B.NetName")
  (constraint clearance (min 0.3mm)))
(rule "sensitive lines 0.5 mm from logic supplies"
  (condition "(A.NetClass == 'HighZ' || A.NetClass == 'Entry' || A.NetClass == 'Bus') && B.NetClass == 'LogicSupply' && (A.Type != 'Pad' || B.Type != 'Pad')")
  (constraint clearance (min 0.5mm)))
(rule "sensitive lines 1 mm from switching lines"
  (condition "(A.NetClass == 'HighZ' || A.NetClass == 'Entry' || A.NetClass == 'Bus') && B.NetClass == 'Switching' && (A.Type != 'Pad' || B.Type != 'Pad')")
  (constraint clearance (min 1.0mm)))
(rule "GNDD 0.5 mm from GNDA (they meet only at the net tie)"
  (condition "A.NetName == 'GNDD' && B.NetName == 'GNDA'")
  (constraint clearance (min 0.5mm)))
(rule "CHASSIS 0.5 mm from everything else"
  (condition "A.NetClass == 'Chassis' && B.NetClass != 'Chassis'")
  (constraint clearance (min 0.5mm)))
(rule "high-impedance nets short"
  (condition "A.NetClass == 'HighZ'")
  (constraint length (max 60mm)))
(rule "power tracks wide"
  (condition "A.NetClass == 'Power' && A.Type == 'Track'")
  (constraint track_width (min 0.5mm) (opt 0.8mm)))
(rule "wing feeds wide (a whole wing, up to ~2 A)"
  (condition "A.NetClass == 'WingFeed' && A.Type == 'Track'")
  (constraint track_width (min 1.5mm) (opt 2.0mm)))
(rule "PSU 4 A paths wide (psu_spec.md: 3 mm tracks or pours)"
  (condition "A.NetClass == 'HighCurrent' && A.Type == 'Track'")
  (constraint track_width (min 3.0mm) (opt 4.0mm)))
(rule "ground tracks wide"
  (condition "A.NetClass == 'Ground' && A.Type == 'Track'")
  (constraint track_width (min 0.4mm) (opt 0.6mm)))
"""

DRU4 = """# 4-layer boards (layer_study.md): In1.Cu = GND, a solid GNDA plane (the return for F.Cu); In2.Cu = GND2, GNDA fill
# (the return for B.Cu) with the supply rails and the GNDD spine only inside the rail corridor, the rule area RAILS that
# placer.py draws along the board's left edge; rails reach their ICs on F.Cu / B.Cu, so GND2 stays whole outside it.
# KiCad negates a single function call (!A.insideArea(...)) but silently drops a negated expression !( ... ) and
# a comparison like insideArea(...) == 0: tools/netrules_test.py checks every rule fires
(rule "GND plane: no tracks"
  (layer "In1.Cu")
  (constraint disallow track))
(rule "GND plane: ground zones only"
  (layer "In1.Cu")
  (condition "A.Type == 'Zone' && A.NetClass != 'Ground'")
  (constraint disallow zone))
(rule "sensitive nets off GND2"
  (layer "In2.Cu")
  (condition "A.NetClass == 'HighZ' || A.NetClass == 'Entry' || A.NetClass == 'Bus'")
  (constraint disallow track))
(rule "GND2: rails and GNDD only in the rail corridor"
  (layer "In2.Cu")
  (condition "(A.NetClass == 'Power' || A.NetClass == 'LogicSupply' || A.NetName == 'GNDD') && !A.insideArea('RAILS')")
  (constraint disallow track))
(rule "no sensitive B.Cu track over the rail corridor"
  (layer "B.Cu")
  (condition "(A.NetClass == 'HighZ' || A.NetClass == 'Entry' || A.NetClass == 'Bus') && A.intersectsArea('RAILS')")
  (constraint disallow track))
"""

def classes_of(path):
    parts, nets = load(path)                          # names without the hierarchical '/'
    vict, agg, entry = classify(parts)
    b = pcbnew.LoadBoard(path)
    real = {p.GetNetname().lstrip('/'): p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()}
    bus = {n for r, c in parts.items() if r.startswith('CN') and 'x17' in c['fp'] for _, n, _ in c['pads']}
    out = {}
    for n, ps in nets.items():
        if n.startswith('unconnected'): continue
        ins = [p for r, p, xy, s in ps if r.startswith('U') and parts[r]['value'].startswith(OPAMP) and p in ('2', '3', '5', '6')]
        outs = [p for r, p, xy, s in ps if r.startswith('U') and parts[r]['value'].startswith(OPAMP) and p in ('1', '7')]
        if os.path.basename(path).startswith('psu'):     # the PSU: its own classes
            c = 'HighCurrent' if n in PSU_HIGH else 'Chassis' if n == 'EARTH' else 'Default'
        elif n in GROUND: c = 'Ground'
        elif any(r.startswith('F') and r[1:].isdigit() for r, p, xy, s in ps): c = 'WingFeed'   # through a wing PTC: up to ~2 A
        elif n == 'CHASSIS': c = 'Chassis'
        elif POWER.match(n): c = 'Power'
        elif n in LOGIC: c = 'LogicSupply'
        elif n in bus: c = 'Bus'
        elif n in entry: c = 'Entry'
        elif (ins and not outs and len(ins) < 3) or n in MUTE_HIGHZ: c = 'HighZ'
        elif n in agg or n in DETECTOR: c = 'Switching'
        else: c = 'Default'
        out[real.get(n, n)] = c
    return out

def fab(name):
    pro = os.path.join(ROOT, 'boards', name, name + '.kicad_pro'); d = json.load(open(pro))
    if 'design_settings' not in d.get('board', {}):     # a minimal project (the PSU's): start from the strip's settings
        d.setdefault('board', {})['design_settings'] = json.load(open(os.path.join(ROOT, 'boards', 'channel_strip', 'channel_strip.kicad_pro')))['board']['design_settings']
    d['board']['design_settings'].setdefault('rules', {}).update(FAB)
    with open(pro, 'w') as f: json.dump(d, f, indent=2); f.write('\n')

def write(name):
    pcb, pro = os.path.join(ROOT, 'boards', name, name + '.kicad_pcb'), os.path.join(ROOT, 'boards', name, name + '.kicad_pro')
    cls = classes_of(pcb)
    d = json.load(open(pro))
    if 'net_settings' not in d:                       # a project KiCad never saved with net settings: start from the strip's
        d['net_settings'] = json.load(open(os.path.join(ROOT, 'boards', 'channel_strip', 'channel_strip.kicad_pro')))['net_settings']
    ns = d['net_settings']
    base = next(c for c in ns['classes'] if c['name'] == 'Default')
    new = []
    for i, (cn, (w, cl, vd, vdr)) in enumerate(CLASSES.items()):
        c = dict(base); c.update(name=cn, track_width=w, clearance=cl, via_diameter=vd, via_drill=vdr)
        if cn != 'Default': c['priority'] = i
        new.append(c)
    ns['classes'] = new
    ns['netclass_patterns'] = [{'netclass': c, 'pattern': n} for n, c in sorted(cls.items()) if c != 'Default']
    ns['netclass_assignments'] = {}
    with open(pro, 'w') as f: json.dump(d, f, indent=2); f.write('\n')
    four = pcbnew.LoadBoard(pcb).GetCopperLayerCount() == 4
    with open(os.path.join(ROOT, 'boards', name, name + '.kicad_dru'), 'w') as f: f.write(DRU + (DRU4 if four else ''))
    count = {}
    for c in cls.values(): count[c] = count.get(c, 0) + 1
    print(f'{name}: ' + ', '.join(f'{k} {count.get(k, 0)}' for k in CLASSES))

if __name__ == '__main__':
    for n in sys.argv[1:] or BOARDS + ('psu',): write(n); fab(n)
