"""Shared circuit library for the master-section generators: gen_master.py (the master) and gen_jig.py
(test-jig master stub and load board). Part maps, automatic references, op-amp / comparator unit
allocation with decoupling, and one function per master circuit (spec sections in brackets).
reset() clears the reference counters so one script can build several schematics."""
import collections
import schgen, frags
from schgen import frag, redraw, merge, low, WHOLE
from schgen import block, P, build, SYM, FP, MPN, CAP_FP, FADER_FP

# ---------------------------------------------------------------- extra parts for the master
SYM.update({
 'OPA1656': ('Amplifier_Operational', 'OPA1656ID'), 'TL072': ('Amplifier_Operational', 'TL072'),
 'LM2901': ('Comparator', 'LM2901'), 'LME49600': ('Amplifier_Audio', 'LME49600'),
 'DRV134': ('goa-console', 'DRV134'), 'RELAY': ('Relay', 'G6K-2'),
 'XLR3': ('goa-console', 'XLR3_Shell'),   # pin G = the NC3MAV / NC3MAH shell pad, on CHASSIS (2026-10-28)
 'PWRIN': ('Connector', 'Screw_Terminal_01x07'),
 'FB': ('Device', 'FerriteBead'), 'PTC': ('Device', 'Polyfuse'), 'DS': ('Device', 'D_Schottky'),
 'DZ': ('Device', 'D_Zener'), 'NPN': ('Transistor_BJT', 'MMBT3904'), 'PNP': ('Transistor_BJT', 'BCP53'),
 'TRIM': ('Device', 'R_Potentiometer_Trim'), 'HDR5': ('Connector_Generic', 'Conn_01x05'),
 'DG': ('Analog_Switch', 'DG413xY'), 'ZEN': ('Diode', 'BZX84Cxx'), 'SCH': ('Diode', 'BAT54W'),
})
FP.update({
 'OPA1656': 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'TL072': 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
 'LM2901': 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', 'DRV134': 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
 'RELAY': 'Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y', 'XLR3': 'Connector_Audio:Jack_XLR_Neutrik_NC3MAH_Horizontal',
 'PWRIN': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-7-5.08_1x07_P5.08mm_Horizontal',
 'FB': 'Inductor_SMD:L_0805_2012Metric',
 'PTC': 'goa-console:Fuse_Bourns_MF-RX160-72_Radial_P5.08mm', 'DS': 'Diode_SMD:D_SMC',
 'DZ': 'Diode_SMD:D_SOD-123', 'TRIM': 'Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical',
 'HDR5': 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical', 'JACK': FP['JACKSW'],
 'PNP': 'Package_TO_SOT_SMD:SOT-223',     # pads 1-4 = the BCEC symbol's pins (tab = 4 = C); TabPin2 has no pad 4
})
MPN.update({'DRV134': 'TI DRV135UA',   # SO-8: the DRV134 is DIP-8 / SOL-16 only (docs/reviews/design_review.md R1)
            'RELAY': 'Omron G6K-2F-Y DC12', 'XLR3': 'Neutrik NC3MAH',
            'PWRIN': 'Phoenix 1755897 MKDS 1,5/7-5,08 (wired to a Neutrik NC7MD-LX inlet)', 'PTC': 'Bourns MF-RX160/72-0',
            'DS': 'SS54', 'FB': '220R@100MHz 0805',
            'LME49600': 'TI LME49600TS/NOPB', 'OPA1656': 'TI OPA1656IDR', 'JACK': 'Neutrik NRJ6HF',
            # B grades: the comparators run from +-17 V (34 V), over the non-B parts' 30 V recommended maximum
            'CMP': 'TI LM393BIDR', 'LM2901': 'TI LM2901BIDR',
            'DG': 'Vishay DG413DY-E3', 'ZEN': 'Diodes BZX84C5V1-7-F', 'PNP': 'onsemi BCP53-16T1G', 'SCH': 'Nexperia BAT54W,115',
            # docs/reviews/master_group_review.md MG9 / MG16. TL072H: the H suffix fixes the die (SLOS080W Table 9-1) and is rated 42 V
            'OPA': 'TI OPA1612AIDR', 'TL072': 'TI TL072HIDR', 'NPN': 'onsemi MMBT3904LT1G', 'D': 'Vishay 1N4148-TAP',
            'POT': 'Alpha RD901F-40-15R1-A10K', 'HDR': 'Wurth 61203421621 (2x17 box header)',
            # the ferrite is a stability part: the aux summer's margin follows its inductance (MG16)
            'FB': 'Murata BLM21PG221SN1D'})
MPN['DS'] = 'Diodes B540C-13-F (SS54 class, SMC 40 V 5 A)'
# CS10: a reverse Schottky across each audio rail of a ribbon board (group), as the strip's D16 / D17
SYM['DSK'] = ('Device', 'D_Schottky'); FP['DSK'] = 'Diode_SMD:D_SOD-123F'; MPN['DSK'] = 'onsemi MBR140SFT1G'
# CS4b: a BAV199 per jack-link signal at the link header, as the strip's D18-D22 (pin 3 the signal, 2 +VA, 1 -VA)
SYM['DD'] = ('Diode', 'BAV99'); FP['DD'] = 'Package_TO_SOT_SMD:SOT-23'; MPN['DD'] = 'Nexperia BAV199,215'
# the output mute (docs/proposals/output_mute_proposal.md, options c2 + D + QG): PhotoMOS switches, their drive, the phones' fault detector
SYM.update({'PM1': ('Relay_SolidState', 'TLP222A'), 'NMOS': ('Transistor_FET', 'BSS138'),
            'PNPS': ('Transistor_BJT', 'MMBT3906'), 'KKA': ('Device', 'D_Dual_CommonAnode_KKA_Parallel'), 'SCH2': ('Diode', 'BAT54S')})
FP.update({'PM1': 'Package_DIP:SMDIP-4_W9.53mm', 'KKA': 'Package_TO_SOT_SMD:SOT-23'})
MPN.update({'PM1': 'Toshiba TLP3555A(TP1,F', 'NMOS': 'onsemi BSS138LT1G', 'PNPS': 'onsemi MMBT3906LT1G',
            'KKA': 'Nexperia BAW56,215', 'SCH2': 'Nexperia BAT54S,215'})
# the phones amplifiers' +-9 V (phones_supply): 1.5 A parts, both with adjust on pin 1; the tab is the LM317's output, the LM337's input
SYM.update({'VRP': ('Regulator_Linear', 'LM317_TO-263'), 'VRN': ('Regulator_Linear', 'LM337_TO252')})
FP.update({'VRP': 'Package_TO_SOT_SMD:TO-263-2', 'VRN': 'Package_TO_SOT_SMD:TO-252-2'})
MPN.update({'VRP': 'onsemi LM317D2TR4G', 'VRN': 'TI LM337KVURG3'})
# wing PTCs MF-RX185/72 (docs/proposals/hpf_proposal.md H4, 2026-10-24): same pads as the MF-RX160/72 (kept on the jig stub), a
# 1.24 mm wider body; hold 1.50 / 1.33 A at 40 / 50 C. On -V only since W2, below
# +V wing PTCs MF-RX250/72 (docs/proposals/wing_power_proposal.md W2, 2026-10-25): +V has three ribbon conductors (pin 34, W1), so its
# 2.5 A hold is 0.83 A per IDC contact (1 A rated); 10.2 mm lead spacing, its own footprint.
PTC250 = dict(fp='goa-console:Fuse_Bourns_MF-RX250-72_Radial_P10.16mm', mpn='Bourns MF-RX250/72-0')
# -V (master v0.19, docs/decisions.md 2027-01-02): a wing with its two group modules takes 1.26 A typical (1.59 A with every op-amp at maximum IQ), so
# the 185 has 5 % left at 50 C. Its spot takes either part: the 185 is fitted, the 250 goes in if the measured temperature asks for it
PTCDUAL = dict(fp='goa-console:Fuse_Bourns_MF-RX185-72_MF-RX250-72_Radial_P5.08mm_P10.16mm', mpn='Bourns MF-RX185/72-0')
# ceramics >= 25 V (50 V X7R; C0G 50 V) and electrolytics that fit the current footprints, filled by value before
# build() (docs/reviews/master_group_review.md MG16; docs/reviews/strip_parts_review.md T9). Value strings keep the minimum rating
CAP_MPN = {'100n': 'Samsung CL21B104KBCNNNC (X7R 50V)', '1u': 'Samsung CL31B105KBHNNNE (X7R 50V)',
           '2.2u': 'Murata GRM31CR71H225KA88L (X7R 50V)', '330n': 'Samsung CL21B334KBFNNNE (X7R 50V)',
           '47n': 'Samsung CL21B473KBCNNNC (X7R 50V)', '4.7u': 'Samsung CL31B475KBHNNNE (X7R 50V)',
           '10p C0G': 'KEMET C0805C100J5GACTU', '22p C0G': 'KEMET C0805C220J5GACTU',
           '22p C0G 5%': 'KEMET C0805C220J5GACTU', '33p C0G': 'KEMET C0805C330J5GACTU',
           '100p C0G': 'KEMET C0805C101J5GACTU', '1n C0G': 'KEMET C0805C102J5GACTU',
           '470u 25V': 'Nichicon UPW1E471MPD', '1000u 25V': 'Nichicon UPW1E102MHD',
           '47u 25V': 'Nichicon UPW1J470MPD (63V)', '220u 25V': 'Nichicon UHE1V221MPD6 (35V)',
           # 10u NP: DRV135 sense legs (inside its loop) and the LME49600 +-VP bypasses; UES1E100MDM is discontinued
           # (docs/build/sourcing.md S1, 2026-10-25), so a general-purpose bipolar in the same 5 x 11 / P2.0 can
           '10u NP 25V': 'Panasonic ECE-A1EN100U', '47u NP 25V': 'Panasonic ECE-A1VN470U (35V)',
           '220u NP 25V': 'Panasonic ECE-A1EN221U',
           # film couplers and audio bipolars (docs/proposals/film_np_proposal.md): MUSE ES 25 V in the existing footprints
           '2.2u film': 'KEMET MMK5225K63J06L4BULK (PET 63V; replaces the obsolete WIMA MKS2C042201K00KSSD)',
           '33u NP 25V': 'Nichicon UES1E330MPM (MUSE ES)', '100u NP 25V': 'Nichicon UES1E101MPM (MUSE ES)'}
FILM_2U2 = 'Capacitor_THT:C_Rect_L7.2mm_W7.2mm_P5.00mm_FKS2_FKP2_MKS2_MKP2'          # MKS2 2.2u 63V: 7.2 x 13 x 7.2
NP_VALUE = {'47u NP 25V': '33u NP 25V', '220u NP 25V': '100u NP 25V'}             # MUSE ES 8x11.5 / 10x16 cans
RES_2512 = 'Resistor_SMD:R_2512_6332Metric'
# 3 mm diffused LEDs, Vf <= 2.6 V max (GaP / GaAsP): ten in series must fit a meter string's ~31 V, so no InGaN
LED_MPN = {'green': 'Kingbright WP710A10GD', 'amber': 'Kingbright WP710A10ND', 'red': 'Kingbright WP710A10ID'}
FADER2_FP = 'goa-console:Potentiometer_Bourns_PTB0144_Slide_100mm_Dual'
POT2A_MPN = 'Alpha RD902F-40-15R1-A10K (dual, log)'
NPCAP = {'10u': 'Capacitor_THT:CP_Radial_D5.0mm_P2.00mm', '22u': 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm',
         '47u': CAP_FP['47u'], '220u': CAP_FP['220u'], '470u': 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm',
         '1000u': 'Capacitor_THT:CP_Radial_D12.5mm_P5.00mm', '1u': 'Capacitor_SMD:C_1206_3216Metric', '4.7u': 'Capacitor_SMD:C_1206_3216Metric',
         '2.2u': CAP_FP['2.2u']}
NP_FP = {'10u': NPCAP['10u'], '33u': NPCAP['47u'], '100u': NPCAP['220u']}   # MUSE ES in the 47u / 220u footprints

# ---------------------------------------------------------------- reference and unit allocation
cnt = collections.Counter()
def ref(prefix): cnt[prefix] += 1; return f'{prefix}{cnt[prefix]}'
def retired(**n):
    """Leave n[prefix] reference numbers unused: parts taken out of a finished board, so every later part keeps its ref."""
    for prefix, k in n.items(): cnt[prefix] += k

GND_OF = {'VA': 'GNDA', 'VP': 'GNDA', 'VM': 'GNDM', 'VL': 'GNDD'}
DUAL = {'OPA1612': ('OPA', 2), 'OPA1656': ('OPA1656', 2), 'TL072': ('TL072', 2), 'LM393': ('CMP', 2), 'LM2901': ('LM2901', 4)}
free = {}
decoupling = {}                 # cap ref -> IC ref, for placement beside the IC
def unit_of(part, rail, b):
    """Next free unit of a multi-unit IC on the given rail; a new package brings power and decoupling."""
    key = (part, rail)
    if not free.get(key):
        k, n = DUAL[part]
        r = ref('U'); free[key] = [(r, u) for u in range(1, n + 1)]
        g = GND_OF[rail]
        if part == 'LM2901': P(b, r, k, part, {3: '+' + rail, 12: '-' + rail}, unit=5)
        else: P(b, r, k, part, {8: '+' + rail, 4: '-' + rail}, unit=3)
        cs = []
        for a, c in (('+' + rail, g), (g, '-' + rail)):
            cr = ref('C'); decoupling[cr] = r; P(b, cr, 'C', '100n', {1: a, 2: c}); cs.append(cr)
        pu = (r, 5 if part == 'LM2901' else 3)
        frag(b, 16, 10, lambda d: frags.power_unit(d, pu, *cs), last=True)
    return free[key].pop(0)

def supplies(b, rail='VA'):
    """(w, h, fn) of one rail pair with every IC of the block on this rail and its capacitors, the DRV135s' last (frags.rail_pair)."""
    pos, neg, g = '+' + rail, '-' + rail, GND_OF[rail]
    of = lambda u, a, c: next(p['ref'] for p in b if decoupling.get(p['ref']) == u and p['pins'] == {'1': a, '2': c})
    both = lambda u: (of(u, pos, g), of(u, g, neg))
    ics = [((p['ref'], p['unit']), *both(p['ref'])) for p in b if p['pins'] in ({'8': pos, '4': neg}, {'3': pos, '12': neg}) and p['key'] != 'DG']
    drv = [p['ref'] for p in b if p['key'] == 'DRV134'] if rail == 'VA' else []
    return (9 * (len(ics) + len(drv)), 16, lambda d: frags.rail_pair(d, ics, [both(u) for u in drv], pos, neg, g, at=', '.join(f'at {u}' for u in drv)))

def spare_halves(b):
    """(w, h, fn) per unused op-amp half that spares() tied off in this block."""
    us = [(p['ref'], p['unit']) for p in b if any('_SPARE' in n and n.startswith(p['ref'] + '_') for n in p['pins'].values())]
    return [(14, 8, lambda d, u=u: frags.spare(d, u)) for u in us]

class new_package:
    """with new_package(): amp() calls inside start a fresh package, so a pair that belongs together on the board
    (the two fader post-amps) shares one; the free units held back meanwhile are used first afterwards."""
    def __init__(self, part='OPA1612', rail='VA'): self.key = (part, rail)
    def __enter__(self): self.held = free.pop(self.key, [])
    def __exit__(self, *exc): free[self.key] = self.held + free.get(self.key, [])

def near(part, anchor):
    """Place part beside anchor (written to <name>_parts.json with the decouplers, read by the placement layouts)."""
    decoupling[part] = anchor

PINS = {1: (3, 2, 1), 2: (5, 6, 7)}                    # op-amp unit: (+, -, out)
CPINS = {1: (5, 4, 2), 2: (7, 6, 1), 3: (11, 10, 13), 4: (9, 8, 14)}   # LM2901 unit: (+, -, out)
LAST = [None]                                           # (ref, unit) of the last amp() / cmp(), for the drawings
def amp(b, inp, inn, out, part='OPA1612', rail='VA'):
    r, u = unit_of(part, rail, b); p, n, o = PINS[u]
    P(b, r, DUAL[part][0], part, {p: inp, n: inn, o: out}, unit=u); LAST[0] = (r, u); return r
def cmp(b, inp, inn, out, part='LM393', rail='VL'):
    r, u = unit_of(part, rail, b); p, n, o = (CPINS if part == 'LM2901' else PINS)[u]
    P(b, r, DUAL[part][0], part, {p: inp, n: inn, o: out}, unit=u); LAST[0] = (r, u); return r

def R(b, v, a, c, **k): r = ref('R'); P(b, r, 'R', v, {1: a, 2: c}, **k); return r
def chain(b, start, elems, end=None, flag=None):
    """Draw a series / shunt line (frags.chain) of parts already created: elems [('s' | 'g', ref)]; flag: a PWR_FLAG
    on the end node."""
    frag(b, frags.chain_w(elems, end is not None), 6, lambda d: frags.chain(d, start, elems, end, flag))
def C(b, v, a, c):
    """A capacitor: '2.2u' is a film coupler, an 'NP' value an audio bipolar (MUSE ES), the rest by value."""
    v = '2.2u film' if v == '2.2u' else NP_VALUE.get(v, v)
    fp = FILM_2U2 if v == '2.2u film' else NP_FP.get(v.split()[0]) if ' NP' in v else NPCAP.get(v.split()[0])
    r = ref('C'); P(b, r, 'C', v, {1: a, 2: c}, fp=fp); return r
def CP(b, v, plus, minus, **k): r = ref('C'); P(b, r, 'CP', v, {1: plus, 2: minus}, fp=NPCAP.get(v.split()[0]), **k); return r
def D(b, anode, cathode, v='1N4148', **k): r = ref('D'); P(b, r, 'D', v, {2: anode, 1: cathode}, **k); return r

# ---------------------------------------------------------------- circuit blocks (spec sections in brackets)
def summer(b, bus, out, rf, cf, part='OPA1612', gref='GCANCEL'):   # [2, 12, 13, 18]
    n = bus + '_VE'; fb = ref('FB')
    P(b, fb, 'FB', 'Ferrite 220R@100MHz', {1: bus, 2: n})
    u = amp(b, gref, n, out, part); uu = LAST[0]
    rr, cc = R(b, rf + ' 1%', out, n), C(b, cf + ' C0G', out, n)
    for x in (fb, rr, cc): near(x, u)   # summing junction short
    frag(b, 24, 15, lambda d: frags.inv(d, bus, out, uu, fb, rr, cc, gref))
    return u

def reinv(b, src, out, part='OPA1612', gref='GCANCEL_BUF'):  # [3]
    dn, dp = out + '_DN', out + '_DP'
    # the input capacitance against 2K2 leaves ~11 deg phase margin (TI OPA161x model); 22p on both legs, same value
    # and tolerance so the GCANCEL balance holds (docs/reviews/master_parts_review.md, item 2). Created first and placed beside
    # the op-amp's pins, ahead of the resistors: they only work at the pins
    cs = C(b, '22p C0G 5%', out, dn), C(b, '22p C0G 5%', dp, 'GNDA')
    k = dict(mpn='Panasonic ERA-6AEB222V')          # 0.1 % 25 ppm: they set the GCANCEL rejection
    rs = (R(b, '2K2 0.1%', src, dn, **k), R(b, '2K2 0.1%', dn, out, **k),
          R(b, '2K2 0.1%', gref, dp, **k), R(b, '2K2 0.1%', dp, 'GNDA', **k))
    u = amp(b, dp, dn, out, part); uu = LAST[0]
    for c in cs: near(c, u)
    frag(b, 30, 18, lambda d: frags.diff(d, src, gref, out, uu, *rs, cs[0], cs[1]))
    return u

def insert(b, src, dst, name):                              # [4]
    s, rr, rt, ri, bf = name + '_SEND', name + '_RETRAW', name + '_RET', name + '_RETIN', name + '_RBUF'
    rs_ = R(b, '75R', src, s, mpn='Panasonic ERJ-P06J750V')       # anti-surge: 258 mW into a shorted send lead
    jack(b, 'JACKSW', name.replace('_', ' ') + ' insert', {'T': s, 'RN': s, 'R': rr, 'TN': 'NC', 'S': 'GNDA'}, split=True)
    cin, rin = C(b, '47u NP 25V', rr, rt), R(b, '47K', rt, 'GNDA')
    # input protection as strip R99/C84, never the 1K alone (it costs the follower 25-45 deg); 75R build-out at the pin:
    # the follower otherwise drives PRE and, at the fader top, the wiper run (docs/reviews/master_group_review.md MG7)
    rp = R(b, '1K', rt, ri); ci = C(b, '100p C0G', ri, 'GNDA')
    u = amp(b, ri, bf, bf); uu = LAST[0]
    rbo = R(b, '75R', bf, bf + 'O'); near(ci, u); near(rbo, u)
    c = C(b, '220u NP 25V', bf + 'O', dst); ro = R(b, '47K', dst, 'GNDA'); near(ro, c)
    frag(b, 39, 12, lambda d: frags.insert(d, src, s, rr, dst, rs_, cin, rin, rp, ci, uu, rbo, c, ro))

def post_amp(b, wiper, post, name):                         # [5] fader wiper -> +10 dB -> POST
    fin, fn, fo = name + '_FIN', name + '_FN', name + '_FPOST'
    cin, rsh = C(b, '2.2u', wiper, fin), R(b, '100K', fin, 'GNDA')
    u = amp(b, fin, fn, fo); uu = LAST[0]
    # 10p: the wiper's 1-2.5 kohm against Cdiff; 47R build-out at the pin, outside the loop, so POST's run and the
    # DG413 on-capacitance (master) or the pan pot (group) don't load the follower (docs/reviews/master_group_review.md MG4)
    csh, rb = C(b, '10p C0G', fin, 'GNDA'), R(b, '47R', fo, fo + 'O'); near(csh, u); near(rb, u)
    rf, cf, rg = R(b, '4K7', fo, fn), C(b, '100p C0G', fo, fn), R(b, '2K2', fn, 'GNDA')
    cout, rout = C(b, '220u NP 25V', fo + 'O', post), R(b, '47K', post, 'GNDA')
    frag(b, 38, 17, lambda d: frags.noninv(d, wiper, fo, uu, cin, rsh, csh, rf, cf, rg, rb, cout, rout, post))

def level_buffer(b, wiper, out, name, unity=True):          # [13, 16] pot wiper -> buffer, Rg not fitted
    fin, fn = name + '_LIN', name + '_LN'
    cin, rsh = C(b, '2.2u', wiper, fin), R(b, '100K', fin, 'GNDA')
    u = amp(b, fin, fn, out); uu = LAST[0]
    # 100p as post_amp(): without it the follower rings at ~15 MHz (TI OPA161x model). 10p at the + input against
    # the wiper's Cdiff lag; 22p would cost the stage driving the pot top more (docs/reviews/master_group_review.md MG5)
    rf, cf, csh = R(b, '4K7', out, fn), C(b, '100p C0G', out, fn), C(b, '10p C0G', fin, 'GNDA')
    for x in (rf, cf, csh): near(x, u)
    rg = R(b, 'DNF (2K2 = +10 dB)', fn, 'GNDA', dnp=True)
    frag(b, 26, 17, lambda d: frags.noninv(d, wiper, out, uu, cin, rsh, csh, rf, cf, rg))

DRV_RX = []                     # CS4c: the resistors inside the DRV135 loops, created last by drv_loop_rs()
# CS11b (docs/proposals/cs11b_proposal.md): each DRV135's two 10 uF couplers are a pair sorted within 2 % (LCR meter, 100 Hz): output
# balance at 100 Hz / 1 kHz, worst 5 %, -20 / -32 dB as bought (+-20 %) -> -47 / -60 dB (sim/review/cs11/drv_couplers.py)
DRV_PAIR = 'Panasonic ECE-A1EN100U (matched pair: the two at one DRV135 within 2 %, sorted at 100 Hz)'

def drv134(b, inp, op, on, rx=True):                        # [7]
    """rx (CS4c): a 22R between each output pin and its 10u, inside the Sense loop; created last (drv_loop_rs), so
    every other ref stays. The jig stub passes rx=False."""
    vop, von, u = op + '_VO', on + '_VO', ref('U')
    pp, pn = (op + '_DRV', on + '_DRV') if rx else (vop, von)
    P(b, u, 'DRV134', 'DRV135', {4: inp, 3: 'GNDA', 6: '+VA', 5: '-VA', 8: pp, 1: pn, 7: op, 2: on})
    cs = (C(b, '10u NP 25V', vop, op), C(b, '10u NP 25V', von, on), C(b, '1u', '+VA', 'GNDA'), C(b, '1u', 'GNDA', '-VA'))
    for c in cs: near(c, u)
    if rx:                      # CS11b: the two couplers' match sets the output balance (the DRV floats its outputs)
        for pt in b:
            if pt['ref'] in cs[:2]: pt['mpn'] = DRV_PAIR
    rs = []
    if rx: DRV_RX.append((b, u, ((pp, vop), (pn, von)), rs))
    frag(b, 35 if rx else 30, 15, lambda d: frags.drv134(d, inp, op, on, u, *cs, rs=rs))
    return u

def drv_loop_rs():
    """CS4c: create the resistors inside the DRV135 loops (output pin -> 22R -> 10u), anti-surge 0805, each in its
    DRV135's block: an 8 kV discharge on a leg leaves the output pin 0.84 A with the CS4b clamp (5.9 A without). Call
    it last: they take the next free R refs, so every other part keeps its ref."""
    out = []
    while DRV_RX:
        b, u, legs, rs = DRV_RX.pop(0)
        for a, c in legs:
            r = R(b, '22R', a, c, mpn='Panasonic ERJ-P06J220V'); rs.append(r); out.append(r)   # placed by moves alone
    return out

def relay(b, a_in, a_out, b_in, b_out, gnd='GNDA', dnp=False):   # [8] G6K-2F-Y: COM 3/6, NC 2/7, NO 4/5
    """Mute relay: COM on the connector side, NC to ground, so a de-energised relay grounds the line. Only the phones' is left, not
    fitted (dnp) beside the PhotoMOS: its place is the way back."""
    k = ref('K'); coil = k + '_COIL'
    P(b, k, 'RELAY', 'G6K-2F-Y DC12', {1: coil, 8: 'RLY_DRV', 3: a_out, 4: a_in, 2: gnd, 6: b_out, 5: b_in, 7: gnd}, dnp=dnp)
    rc, df = R(b, '560R', '+VBUS', coil, dnp=dnp), D(b, 'RLY_DRV', coil, dnp=dnp); near(rc, k); near(df, k)
    frag(b, 24, 15, lambda d: frags.relay(d, k, rc, df, gnd))
    return k

def phones_mute(b):
    """Output mute option D: a TLP3555A after each phones amplifier's feedback tap, its LED string from +VBUS to RLY_DRV; a DC detector on
    both outputs and a window on +-VP pull FLT_N low, which shorts the string and latches until MUTE_GO next falls. Made last."""
    F = lambda k, v, pins, **o: (lambda r: (P(b, r, k, v, pins, **o), r)[1])(ref({'PM1': 'U', 'LM2901': 'U', 'CMP': 'U'}.get(k, 'D' if k in ('KKA', 'DD', 'SCH2') else 'Q')))
    F('PM1', 'TLP3555A', {1: 'PH_LED', 2: 'PH_M', 4: 'PHO_L', 3: 'PHJ_L'}); F('PM1', 'TLP3555A', {1: 'PH_M', 2: 'PH_K', 4: 'PHO_R', 3: 'PHJ_R'})
    R(b, '1K5', '+VBUS', 'PH_LED', fp='Resistor_SMD:R_1210_3225Metric', mpn='Vishay CRCW12101K50FKEA')       # 0.26 W while shunted at 19.7 V
    F('KKA', 'BAW56', {3: 'PH_K', 1: 'RLY_DRV', 2: 'PH_LED'})          # series, and anti-parallel over the LEDs (their VR is 5 V)
    for sd in 'LR': R(b, '10K', f'PHJ_{sd}', 'PHONESGND')
    # DC detector: +-2 V at PHO, 0.33 s (half of v0.16's: the swing halved with +-VP): no full-level programme at 10 Hz or above trips it
    det = ref('U'); q = {}
    for sd in 'LR':
        R(b, '294K', f'PHO_{sd}', f'DET_{sd}'); R(b, '73K2', f'DET_{sd}', 'VREF6'); C(b, '1u', f'DET_{sd}', 'GNDD'); C(b, '4.7u', f'DET_{sd}', 'VREF6')
    R(b, '13K7', 'VREF6', 'VH_D'); R(b, '13K', 'VH_D', 'VL_D'); R(b, '73K2', 'VL_D', 'GNDD')
    for u, p, n in ((1, 'VH_D', 'DET_L'), (2, 'DET_L', 'VL_D'), (3, 'VH_D', 'DET_R'), (4, 'DET_R', 'VL_D')):
        i, j, o = CPINS[u]; P(b, det, 'LM2901', 'LM2901', {i: p, j: n, o: 'FLT_N'}, unit=u)
    P(b, det, 'LM2901', 'LM2901', {3: '+VL', 12: 'GNDD'}, unit=5); C(b, '100n', '+VL', 'GNDD')
    # +-VP window, trips at +-6.1 V (an open R3 / R4 or a dead regulator), 20 ms, hysteresis from DRV_H
    win = ref('U')
    P(b, win, 'CMP', 'LM393', {3: 'S_P', 2: 'REF_P', 1: 'FLT_N'}, unit=1); P(b, win, 'CMP', 'LM393', {5: 'REF_N', 6: 'S_N', 7: 'FLT_N'}, unit=2)
    P(b, win, 'CMP', 'LM393', {8: '+VL', 4: 'GNDD'}, unit=3); C(b, '100n', '+VL', 'GNDD')
    R(b, '33K', '+VP', 'S_P'); R(b, '29K4', 'S_P', 'GNDD'); C(b, '1u', 'S_P', 'GNDD')
    R(b, '27K', 'VREF6', 'S_N'); R(b, '73K2', 'S_N', '-VP'); C(b, '1u', 'S_N', 'GNDD')
    for x in 'PN': R(b, '115K', 'VREF6', f'REF_{x}'); R(b, '100K', f'REF_{x}', 'GNDD')
    R(b, '2M', 'DRV_H', 'REF_P'); R(b, '2M', 'DRV_H', 'S_N')
    # the shunt across the string: a comparator alone guarantees 6 mA, the string forces up to 11
    R(b, '47K', '+VL', 'QD_B'); R(b, '47K', 'QD_B', 'FLT_N'); F('PNPS', 'MMBT3906', {1: 'QD_B', 2: '+VL', 3: 'DRV_H'})
    R(b, '10K', 'DRV_H', 'SH_B'); R(b, '47K', 'SH_B', 'GNDD'); F('NPN', 'MMBT3904', {1: 'SH_B', 2: 'GNDD', 3: 'PH_LED'})
    # the latch: DRV_H holds FLT_N low through QL until MUTE_GO falls and takes QL's base down
    F('NPN', 'MMBT3904', {1: 'QL_B', 2: 'GNDD', 3: 'FLT_N'}); R(b, '470K', 'DRV_H', 'QL_B'); R(b, '100K', 'QL_B', 'GNDD')
    F('DD', 'BAV199', {1: 'GNDD', 3: 'QL_B', 2: 'QL_R'}); R(b, '22K', 'QL_R', 'MUTE_GO')
    F('SCH2', 'BAT54S', {1: '-VP', 3: 'GNDD', 2: '+VP'})               # an open R3 / R4: the dead rail stays within 0.4 V of ground (S_P)

def phones_supply(b, ph):
    """+-VP for the phones amplifiers, 8.94 V (docs/proposals/phones_safety_proposal.md, 2027-01-01): an amplifier stuck at a rail puts half the
    voltage and a third of the energy into the headphones. An LM317 and an LM337 behind R3 / C3 and R4 / C4; the diodes empty the output
    capacitors when a bus is shorted. Then a 2K2 per side in the amplifier's + input (returned, L and R): CRS swings to +-15 V, past these rails, and the
    OPA1612's input clamps take 10 mA. Made last, and after it 100n at the LM317's input:
    C3 is 45 mm away, and onsemi asks for an input capacitor there (U55 has C4 at 9 mm)."""
    for s, key, val in (('+', 'VRP', 'LM317'), ('-', 'VRN', 'LM337')):
        i, o, a = s + 'VPR', s + 'VP', 'VP_ADJ' + ('P' if s == '+' else 'N')
        P(b, ref('U'), key, val, {1: a, 3: i, 2: o} if s == '+' else {1: a, 2: i, 3: o})
        R(b, '180R', o, a); R(b, '1K1', a, 'GNDA')
        # C208 (-VP) stands on the front, 11.5 mm under the panel, and the usual 47u can is 11.5 mm high: a 7 mm one, same pads (v0.19)
        CP(b, '47u 25V', *((o, 'GNDA') if s == '+' else ('GNDA', o)), **({} if s == '+' else dict(mpn='Panasonic EEAGA1V470 (35V, 7 mm high)'))); P(b, ref('D'), 'DSK', 'MBR140SFT1G', dict(zip((2, 1), (o, i) if s == '+' else (i, o))))
    out = [R(ph, '2K2', f'PH_IN{sd}', f'PH_P{sd}') for sd in 'LR']; C(b, '100n', '+VPR', 'GNDA'); return out

def routing(b, srcl, srcr, busl, busr, name):               # strip-style routing switch, off grounds the resistor
    sw = ref('SW'); a, c = f'RT_{sw}A', f'RT_{sw}B'
    rl, rr = R(b, '4K7 1%', srcl, a), R(b, '4K7 1%', srcr, c)
    P(b, sw, 'SW', name, {2: a, 1: busl, 3: 'GNDA'}, unit=1)
    P(b, sw, 'SW', name, {5: c, 4: busr, 6: 'GNDA'}, unit=2)
    frag(b, 16, 11, lambda d: frags.routing(d, srcl, srcr, busl, busr, rl, rr, sw))

def afl(b, junction, name, feeds=()):                                 # PFL/AFL switch: 22K (or 43K pair) junction -> PFL bus
    sw = ref('SW'); on, la = f'{sw}_ON', f'{sw}_LA'
    P(b, sw, 'SW', name, {2: junction, 1: 'PFL', 3: 'GNDA'}, unit=1)
    P(b, sw, 'SW', name, {5: '+VL', 4: on, 6: 'NC'}, unit=2)
    rd, rl = R(b, '100K', on, 'PFLDET'), R(b, '4K7', on, la); led = ref('D')
    P(b, led, 'LED', name + ' red', {2: la, 1: 'GNDD'}, mpn=LED_MPN['red'])
    frag(b, 30 if feeds else 20, 15, lambda d: frags.afl(d, junction, sw, rd, rl, led, feeds))

DEFER = []                      # parts created at the end (before the spares): new circuits keep every other ref

def receiver(b, tip, ring, out):                            # strip-style ground-compensated receiver
    """Buffered since 2026-10-25 (docs/studies/ground_study.md G3b, as the strip's U16): each leg 100p and 1M to GNDA, 220R, an
    OPA1656 follower and a 100R build-out (>= 48.5 deg for any load), then the 10K 0.1 % bridge. The followers are
    created last (DEFER), so the refs of everything else on the board stay as they were."""
    n, p = out + '_N', out + '_P'
    ti, ri, to, ro, tb, rb = (out + s for s in ('_TI', '_RI', '_TO', '_RO', '_TB', '_RB'))
    # the 100p sit at the followers' + inputs, after the 220R: there they stop the OPA1656's input capacitance and the
    # 220R from costing the follower ~10 deg (3.3 dB peaking on the fitted model); a 7 MHz RF low-pass as well
    ct, cr, rt = C(b, '100p C0G', ti, 'GNDA'), C(b, '100p C0G', ri, 'GNDA'), R(b, '1M', tip, 'GNDA')
    k = dict(mpn='Panasonic ERA-6AEB103V')          # 0.1 %: they set the CMRR
    r1, r2, cn = R(b, '10K 0.1%', rb, n, **k), R(b, '10K 0.1%', n, out, **k), C(b, '33p C0G', n, out)
    # 33p on the + leg too: with only the feedback cap the bridge is unbalanced (CMRR 60 / 40 / 34 dB at 1 / 10 / 20 kHz)
    # and the 5 kohm + node lags through Cdiff (45 deg); balanced: 86 dB flat, 85 deg (docs/reviews/strip_parts_review.md, T3)
    r3, r4, cp = R(b, '10K 0.1%', tb, p, **k), R(b, '10K 0.1%', p, 'GNDA', **k), C(b, '33p C0G', p, 'GNDA')
    u = amp(b, p, n, out); uu = LAST[0]
    near(cn, u); near(cp, u)
    buf = {}
    frag(b, 32, 17, lambda d: frags.rx_buffers(d, tip, ring, tb, rb, buf['ut'], buf['ur'], buf['st'], buf['sr'], rt,
                                               buf['rr'], buf['ot'], buf['or'], ct, cr))
    frag(b, 30, 18, lambda d: frags.diff(d, rb, tb, out, uu, r1, r2, r3, r4, cn, cp, (), c0n=1))
    def late():
        buf['rr'] = R(b, '1M', ring, 'GNDA')
        buf['st'], buf['sr'] = R(b, '220R', tip, ti), R(b, '220R', ring, ri)
        with new_package('OPA1656'):
            amp(b, ti, to, to, 'OPA1656'); buf['ut'] = LAST[0]
            amp(b, ri, ro, ro, 'OPA1656'); buf['ur'] = LAST[0]
        buf['ot'], buf['or'] = R(b, '100R', to, tb), R(b, '100R', ro, rb)
        for x in ('rr', 'st', 'sr', 'ot', 'or'): near(buf[x], buf['ut'][0])
    DEFER.append(late)
    return u

def stereo_in(b, name, outl, outr, label=None):            # two jacks, R normalled to L
    """The outputs must not be named name + '_LR' / '_RR': those are the jack rings (docs/reviews/master_group_review.md MG1).
    label: the jacks' value text (default name)."""
    lt, lr, rt, rr = name + '_LT', name + '_LR', name + '_RT', name + '_RR'
    assert not {outl, outr} & {lt, lr, rt, rr}, 'receiver output named like a jack net'
    # sleeves on CHASSIS (docs/studies/ground_study.md G2): cable-shield currents go to the panel, not through GNDA
    # L's own normals short an empty L input (and, through R's normals, an empty R): the 1M bias would hiss (G3b)
    jack(b, 'JACKSW', (label or name) + ' L in', {'T': lt, 'R': lr, 'S': 'CHASSIS', 'TN': 'GNDA', 'RN': 'GNDA'})
    jack(b, 'JACKSW', (label or name) + ' R in', {'T': rt, 'R': rr, 'S': 'CHASSIS', 'TN': lt, 'RN': lr})
    return receiver(b, lt, lr, outl), receiver(b, rt, rr, outr)

# ---------------------------------------------------------------- jack boards
# A 1/4" jack or an XLR needs ~25 mm behind a panel parallel to the board, so a module's panel connectors sit
# on a jack board under the panel, joined to the main board by an IDC ribbon (as the strip, spec 16.4).
jackboard = None                # None: jacks go on this board; a list: they are collected for the jack board
LINK_SIZES = (5, 8, 10, 13, 20)  # 2 x n IDC headers; never 2 x 17, the bus ribbon's size
JB_FP = {'JACK': 'goa-console:Jack_6.35mm_Neutrik_NJ6FD-V_Vertical',
         'JACKSW': 'goa-console:Jack_6.35mm_Neutrik_NJ6FD-V_Vertical',
         'XLR3': 'Connector_Audio:Jack_XLR_Neutrik_NC3MAV_Vertical'}
JB_MPN = {'JACK': 'Neutrik NJ6FD-V', 'JACKSW': 'Neutrik NJ6FD-V', 'XLR3': 'Neutrik NC3MAV'}

def collect_jacks():
    """From now on, jacks are recorded for a jack board instead of being placed (reset() turns this off)."""
    global jackboard
    jackboard = []

def collected(): return list(jackboard or [])

def project_file(out):
    """A .kicad_pro next to a generated schematic (settings from master.kicad_pro), so ERC uses them."""
    import json, os
    here, name = os.path.dirname(os.path.abspath(out)), os.path.splitext(os.path.basename(out))[0]
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    d = json.load(open(os.path.join(root, 'boards', 'master', 'master.kicad_pro')))
    d['meta']['filename'] = name + '.kicad_pro'; d['sheets'] = []
    from schgen import keep_net_settings, own_sheet; keep_net_settings(d, os.path.join(here, name + '.kicad_pro')); own_sheet(d, name)
    with open(os.path.join(here, name + '.kicad_pro'), 'w') as f: json.dump(d, f, indent=2); f.write('\n')

def jack(b, key, value, pins, split=False):
    """A panel jack or XLR: placed on this board, or recorded for the module's jack board. split = give every
    signal its own ground-separated place on the link (insert send and return)."""
    if jackboard is None: P(b, ref('J'), key, value, pins)
    else: jackboard.append(dict(key=key, value=value, pins=pins, split=split))

def link_pins(jacks, ground='GNDA', own_ground=('PHONESGND',), skip=()):
    """IDC pinout for the jack-board link: each jack's signals adjacent, then a ground; a group that carries its
    own signal return (phones) gets none. Ribbon conductor = pin number. skip: nets that stay on the jack board
    (CHASSIS where the standoffs bond it to the panel). Returns (n, {pin: net})."""
    pins, seen = [], set(skip)
    for j in jacks:
        nets = [n for n in j['pins'].values() if n not in ('NC', ground) and n not in seen and not seen.add(n)]
        for g in ([[n] for n in nets] if j['split'] else [nets]):
            if g:
                pins += g
                if not any(n in own_ground for n in g): pins.append(ground)
    n = next(k for k in LINK_SIZES if 2 * k >= len(pins))
    pins += [ground] * (2 * n - len(pins))
    return n, {i + 1: net for i, net in enumerate(pins)}

LINK_GROUNDS = ('GNDA', 'CHASSIS', 'PHONESGND', 'NC')
def link_clamps(b, nets):
    """CS4b: one BAV199 per jack-link signal (pin 3 the signal, pin 2 +VA, pin 1 -VA), each its own fragment. Call it
    last: the clamps take the next free D refs, so every other part keeps its ref."""
    refs = []
    for net in [n for n in nets if n not in LINK_GROUNDS]:
        d_ = ref('D'); P(b, d_, 'DD', 'BAV199', {1: '-VA', 3: net, 2: '+VA'}); refs.append(d_)
        def draw(d, dd=d_, n=net):
            d.at(dd, 4, 3)
            d.w((dd, 1), (1, 1)); d.port('-VA', (1, 1), 'U'); d.w((dd, 2), (7, 1)); d.port('+VA', (7, 1), 'U')
            d.w((dd, 3), (4, 7)); d.port(n, (4, 7), 'D')
        frag(b, 10, 10, draw)
    return refs

def link_header(b, n, link, value):
    SYM[f'LINK{n}'] = ('Connector_Generic', f'Conn_02x{n:02d}_Odd_Even')
    FP[f'LINK{n}'] = f'Connector_IDC:IDC-Header_2x{n:02d}_P2.54mm_Vertical'
    cn = ref('CN'); P(b, cn, f'LINK{n}', value, link, mpn=f'Wurth 6120{2 * n:02d}21621 (2x{n} box header)')
    frag(b, 44, n + 6, lambda d: frags.header(d, cn, 20, n // 2 + 2))

def jack_board(out, project, title, jacks, n, link, holes=0, more=()):
    """Build the jack-board schematic: the collected jacks (NJ6FD-V / NC3MAV, vertical) and the mating link.
    holes: plated M3 standoff holes H1..Hn on CHASSIS (they bond the sleeves' CHASSIS to the panel).
    more: further links, [(n, link, value)], after the first."""
    reset()
    b = block(f'JACK BOARD  panel jacks under the panel (~24 mm deep); 2x{n} IDC ribbon to the main board, pin = conductor',
              frags.jack_board)
    for j in jacks:
        P(b, ref('J'), j['key'], j['value'], j['pins'], fp=JB_FP[j['key']], mpn=JB_MPN[j['key']])
    link_header(b, n, link, f'Main board link 2x{n}')
    for n2, link2, value in more: link_header(b, n2, link2, value)
    for i in range(1, holes + 1): P(b, f'H{i}', 'MHPAD', 'M3 standoff to panel', {1: 'CHASSIS'})
    P(b, '#FLG01', 'FLAG', 'PWR_FLAG', {1: 'GNDA'})
    if any('PHONESGND' in j['pins'].values() for j in jacks):         # a power symbol too: driven here as well
        P(b, '#FLG02', 'FLAG', 'PWR_FLAG', {1: 'PHONESGND'})
    project_file(out)
    build(out, project, title, {1: 'Generated with its main board (master_lib.jack_board)', 2: 'Link pinout = main board CN'},
          paper='auto', perrow=12, revision='0.1')

def spares(b):
    """Tie off the unused halves of every partly used package: op-amp as a grounded follower, comparator
    with + to its ground and - to its positive rail (output high, open)."""
    while DEFER: DEFER.pop(0)()                       # the deferred circuits first (receiver followers)
    for (part, rail), units in free.items():
        for r, u in units:
            g = GND_OF[rail]
            if part in ('LM393', 'LM2901'):
                p, n, o = (CPINS if part == 'LM2901' else PINS)[u]
                P(b, r, DUAL[part][0], part, {p: g, n: '+' + rail, o: 'NC'}, unit=u)
            else:
                p, n, o = PINS[u]
                P(b, r, DUAL[part][0], part, {p: g, n: f'{r}_SPARE{u}', o: f'{r}_SPARE{u}'}, unit=u)
                frag(b, 14, 8, lambda d, ru=(r, u): frags.spare(d, ru), last=True)
        units.clear()

def fill_mpns():
    """Capacitor MPNs by value for every C / CP still without one (the unit_of() decouplers included)."""
    for _, ps in schgen.blocks:
        for pt in ps:
            if pt['key'] in ('C', 'CP') and not pt['mpn']: pt['mpn'] = CAP_MPN.get(pt['value'], '')

def parts_sidecar(out):
    """Functional blocks (creation order) and decoupling pairs beside a schematic, as <name>_parts.json, for the
    placement layouts (KiCad's Python can't import the generators). Call before build(); fills the capacitor MPNs."""
    import json, os
    fill_mpns()
    blocks = []
    for t, ps in schgen.blocks:
        order = {}
        for i, p in enumerate(ps): order.setdefault(p['ref'], i)
        blocks.append([t, sorted({p['ref'] for p in ps if not p['ref'].startswith('#')}, key=order.get)])
    with open(os.path.splitext(os.path.abspath(out))[0] + '_parts.json', 'w') as f:
        json.dump({'blocks': blocks, 'near': dict(decoupling)}, f, indent=1)

def reset():
    """Start a new schematic: empty block list, references from 1, no half-used packages."""
    global jackboard
    schgen.blocks.clear(); cnt.clear(); free.clear(); decoupling.clear(); DEFER.clear(); DRV_RX.clear(); jackboard = None
