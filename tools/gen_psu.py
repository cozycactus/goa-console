"""Generate the external PSU regulator board schematic (psu_spec.md v0.3, option H): two Mean Well LRS-150-24 as raw
supplies, each -> LC 10 uH / 2200 uF -> an N-MOSFET follower regulator, 17 V. +V rail: OUT = +V, RTN = 0V; -V rail: OUT = 0V,
RTN = -V. One reference ramp starts and stops both rails: +V follows it, -V follows +V. Per rail a TL431 / PNP / SCR crowbar at
19.1 V; rails more than 2.5 V apart fire both; either raw supply missing stops both rails, 0.4 s before every start.
usage: .venv/bin/python tools/gen_psu.py   ->  psu.kicad_sch (+ psu.kicad_pro, psu_intended.json)
The SMPS modules, mains wiring and the NC7FD-LX output socket are chassis parts wired to the terminals."""
import collections, json, os
import schgen
from schgen import block, P, build, SYM, FP, MPN

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SYM.update({'PASS': ('Transistor_FET', 'Q_NMOS_GDS'), 'SCR': ('Device', 'Q_SCR_KAG'),
            'TL431': ('Reference_Voltage', 'TL431DBZ'), 'PNP': ('Transistor_BJT', 'MMBT3906'), 'NPN': ('Transistor_BJT', 'MMBT3904'),
            'NMOS': ('Transistor_FET', 'BSS138'), 'OPTO': ('Isolator', 'LTV-817S'),
            'ZEN': ('Diode', 'BZX84Cxx'), 'L': ('Device', 'L'), 'DS': ('Device', 'D_Schottky'),
            'TERM2': ('Connector', 'Screw_Terminal_01x02'), 'TERM7': ('Connector', 'Screw_Terminal_01x07'),
            # the three rails as power symbols local to the sheet (goa-console.kicad_sym): the nets stay /+V, /0V, /-V
            '+V': ('goa-console', '+V'), '0V': ('goa-console', '0V'), '-V': ('goa-console', '-V')})
schgen.POWER_SYMBOL_NETS += ('+V', '0V', '-V')
SOT = 'Package_TO_SOT_SMD:SOT-23'
FP.update({'PASS': 'Package_TO_SOT_THT:TO-220-3_Vertical', 'SCR': 'Package_TO_SOT_THT:TO-220-3_Vertical',
           'TL431': SOT, 'PNP': SOT, 'NPN': SOT, 'NMOS': SOT, 'ZEN': SOT,
           'OPTO': 'Package_DIP:SMDIP-4_W9.53mm',
           'L': 'Inductor_THT:L_Toroid_Horizontal_D21.8mm_P19.10mm_Bourns_2100', 'DS': 'Diode_SMD:D_SMC',
           'TERM2': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal',
           'TERM7': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-7-5.08_1x07_P5.08mm_Horizontal'})
MPN.update({'PASS': 'Littelfuse IXTP80N075L2', 'SCR': 'onsemi 2N6505G', 'TL431': 'TI TL431AIDBZR',
            'PNP': 'onsemi MMBT3906LT1G', 'NPN': 'onsemi MMBT3904LT1G', 'NMOS': 'onsemi BSS138LT1G', 'ZEN': 'Diodes BZX84C12-7-F', 'CMP': 'TI LM393BIDR', 'OPTO': 'Lite-On LTV-817S-TA1-B', 'L': 'Bourns 2100LL-100-H-RC', 'DS': 'Diodes B540C-13-F (SS54 class, SMC 40 V 5 A)', 'LED': 'Kingbright WP710A10GD',
            'TERM2': 'Phoenix 1715721 MKDS 1,5/2-5,08', 'TERM7': 'Phoenix 1755897 MKDS 1,5/7-5,08 (to a Neutrik NC7FD-LX)'})
CPFP = {'2200u': 'Capacitor_THT:CP_Radial_D16.0mm_P7.50mm', '220u': 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm',
        '47u': 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm'}
CAP_MPN = {'2200u 35V low-ESR': 'Rubycon 35ZLH2200MEFC16X25', '220u 25V': 'Panasonic EEU-FR1E221',
           '47u 25V': 'Rubycon 63ZLH47MEFC6.3X11 (63V)', '100n': 'Samsung CL21B104KBCNNNC (X7R 50V)',
           '2n2': 'KEMET C0805C222J5GACTU (C0G)'}

cnt = collections.Counter()
def ref(p): cnt[p] += 1; return f'{p}{cnt[p]}'
def R(b, v, a, c, **kw): P(b, ref('R'), 'R', v, {1: a, 2: c}, **kw)
def C(b, v, a, c): P(b, ref('C'), 'C', v, {1: a, 2: c}, mpn=CAP_MPN[v])
def CP(b, v, plus, minus): P(b, ref('C'), 'CP', v, {1: plus, 2: minus}, fp=CPFP[v.split()[0]], mpn=CAP_MPN[v])

def CT(b, v, a, c, **kw): P(b, ref('C'), 'C', v, {1: a, 2: c}, **kw)

def rail(name, out, rtn, smps, volts):
    """One floating rail: x = net prefix. OUT and RTN are the rail's own output and return; x_LC is its raw supply."""
    x = name
    b = block(f'{name} RAIL  {smps} ({volts}) -> LC -> MOSFET follower -> {out};  return {rtn}')
    P(b, ref('J'), 'TERM2', f'{smps} DC in', {1: x + '_IN', 2: rtn})
    P(b, ref('L'), 'L', '10u 11A', {1: x + '_IN', 2: x + '_LC'})
    CP(b, '2200u 35V low-ESR', x + '_LC', rtn); C(b, '100n', x + '_LC', rtn)
    P(b, ref('Q'), 'PASS', 'IXTP80N075L2', {1: x + '_GT', 2: x + '_LC', 3: x + '_S'})
    R(b, '0R05 1%', x + '_S', out, fp='Resistor_SMD:R_2512_6332Metric', mpn='Vishay WSLP2512R0500FEA')
    R(b, '100R', x + '_S', x + '_LB'); P(b, ref('Q'), 'NPN', 'MMBT3904', {1: x + '_LB', 2: out, 3: x + '_GT'})   # 13 A peak limit
    R(b, '470R', x + '_EO', x + '_GT'); R(b, '47K', x + '_GT', out)
    P(b, ref('D'), 'ZEN', 'BZX84C12', {3: x + '_GT', 1: out, 2: 'NC'})
    CP(b, '220u 25V', out, rtn); C(b, '100n', out, rtn)
    P(b, ref('D'), 'DS', 'SS54', {1: out, 2: rtn})                     # reverse voltage on the rail
    R(b, '4K7', out, x + '_LA'); P(b, ref('D'), 'LED', f'{name} rail green', {2: x + '_LA', 1: rtn})
    b = block(f'{name} CROWBAR  TL431 at 66K5 / 10K = 19.1 V -> PNP -> SCR gate; SCR 2N6505G across the rail')
    R(b, '66K5 1%', out, x + '_REF'); R(b, '10K 1%', x + '_REF', rtn); C(b, '2n2', x + '_REF', rtn)
    P(b, ref('U'), 'TL431', 'TL431', {1: x + '_K', 2: x + '_REF', 3: rtn})
    R(b, '4K7', out, x + '_PB'); R(b, '1K', x + '_PB', x + '_K')
    P(b, ref('Q'), 'PNP', 'MMBT3906', {1: x + '_PB', 2: out, 3: x + '_GC'})
    R(b, '100R', x + '_GC', x + '_G'); R(b, '1K', x + '_G', rtn)
    P(b, ref('Q'), 'SCR', '2N6505G', {1: rtn, 2: out, 3: x + '_G'})
    return x + '_LC'

lcs = [rail('POS', '+V', '0V', 'LRS-150-24 #1', '23.0 V'), rail('NEG', '0V', '-V', 'LRS-150-24 #2', '21.6 V')]

b = block('REFERENCE RAMP  2.5 V, 150 ms up, 75 ms down: both rails start and stop on it')
R(b, '4K7', 'POS_LC', 'VREF', fp='Resistor_SMD:R_1206_3216Metric', mpn='Panasonic ERJ-P08J472V'); P(b, ref('U'), 'TL431', 'TL431', {1: 'VREF', 2: 'VREF', 3: '0V'})
R(b, '75K 1%', 'VREF', 'RAMP_M'); R(b, '75K 1%', 'RAMP_M', 'RAMP')
CT(b, '1u 50V X7R', 'RAMP', '0V', mpn='Samsung CL21B105KBFNNNE (X7R 50V)')
P(b, ref('Q'), 'NMOS', 'BSS138', {1: 'STOP', 2: '0V', 3: 'RAMP_M'})

b = block('+V ERROR AMPLIFIER  +V = ramp x (1 + 10K5 / 1K8) = 17.05 V')
ua = ref('U')
P(b, ua, 'OPA1656', 'OPA1656', {5: '0V', 6: 'SPARE', 7: 'SPARE'}, unit=2)
P(b, ua, 'OPA1656', 'OPA1656', {3: 'RAMP', 2: 'POS_FB', 1: 'POS_EO'}, unit=1)
P(b, ua, 'OPA1656', 'OPA1656', {8: 'POS_LC', 4: '0V'}, unit=3); C(b, '100n', 'POS_LC', '0V')
R(b, '10K5 1%', '+V', 'POS_FB'); R(b, '1K8 1%', 'POS_FB', '0V'); R(b, '150K', 'VREF', 'POS_FB')   # 24 mV: +V is off at ramp = 0
CT(b, '3n3 C0G', 'POS_EO', 'POS_FB', mpn='KEMET C0805C332J5GACTU (C0G)')

b = block('-V ERROR AMPLIFIER  holds (+V) + (-V) = 0, so -V follows +V')
ub = ref('U')
R(b, '10K 1%', '+V', 'SUM'); R(b, '10K 1%', 'SUM', '-V'); CT(b, '10n C0G', 'SUM', '-V', mpn='KEMET C0805C103J5GACTU (C0G)')
R(b, '10K5 1%', '0V', 'NEG_FB'); CT(b, '3n3 C0G', 'NEG_EO', 'NEG_FB', mpn='KEMET C0805C332J5GACTU (C0G)')
P(b, ub, 'OPA1656', 'OPA1656', {3: 'SUM', 2: 'NEG_FB', 1: 'NEG_EO'}, unit=1)
P(b, ub, 'OPA1656', 'OPA1656', {8: 'VB12', 4: '-V'}, unit=3); C(b, '100n', 'VB12', '-V')
R(b, '680R', 'POS_LC', 'VB12', fp='Resistor_SMD:R_1206_3216Metric', mpn='Panasonic ERJ-P08J681V')   # 16 mA: the OPA1656's 8 mA + the zener
P(b, ref('D'), 'ZEN', 'BZX84C12', {3: 'VB12', 1: '0V', 2: 'NC'}); CP(b, '47u 25V', 'VB12', '0V')   # holds the amplifier while the raw supplies fall

b = block('SUPERVISOR  both raw supplies up for 0.4 s -> STOP low;  start at 22.2 V, stop at 21.0 V on POS_LC;  NEG_LC > 20 V by the optocoupler')
uo = ref('U'); ut = ref('U'); uc = ref('U')
R(b, '4K7', 'NEG_LC', 'UVB_A', fp='Resistor_SMD:R_1206_3216Metric', mpn='Panasonic ERJ-P08J472V'); R(b, '1K', 'UVB_A', 'UVB_K')
P(b, uo, 'OPTO', 'LTV-817S', {1: 'UVB_A', 2: 'UVB_K', 3: 'UVB_E', 4: 'POS_LC'})
P(b, ut, 'TL431', 'TL431', {1: 'UVB_K', 2: 'UVB_R', 3: '-V'}); R(b, '69K8 1%', 'NEG_LC', 'UVB_R'); R(b, '10K 1%', 'UVB_R', '-V')
R(b, '75K 1%', 'UVB_E', 'UV'); R(b, '10K 1%', 'UV', '0V'); C(b, '100n', 'UV', '0V')
P(b, uc, 'CMP', 'LM393', {3: 'UV', 2: 'UV_T', 1: 'TMR'}, unit=1)
R(b, '10K 1%', 'VREF', 'UV_T'); R(b, '1M', 'UV_T', 'STOP')
R(b, '2M2', 'POS_LC', 'TMR'); R(b, '470K', 'TMR', '0V'); CT(b, '1u 50V X7R', 'TMR', '0V', mpn='Samsung CL21B105KBFNNNE (X7R 50V)')
P(b, uc, 'CMP', 'LM393', {5: 'UV_T', 6: 'TMR', 7: 'STOP'}, unit=2)
R(b, '100K', 'POS_LC', 'STOP'); R(b, '100K', 'STOP', '0V')
P(b, uc, 'CMP', 'LM393', {8: 'POS_LC', 4: '0V'}, unit=3); C(b, '100n', 'POS_LC', '0V')

b = block('RAILS APART  -V lagging +V by 0.2 V pulls the ramp down;  over 2.5 V apart both crowbars fire')
R(b, '100K 1%', 'VREF', 'LAG_T'); R(b, '3K9 1%', 'LAG_T', '0V')
P(b, ub, 'OPA1656', 'OPA1656', {5: 'SUM', 6: 'LAG_T', 7: 'LAG_O'}, unit=2); R(b, '10K', 'LAG_O', 'LAG_G')
P(b, ref('Q'), 'NMOS', 'BSS138', {1: 'LAG_G', 2: '0V', 3: 'LAG_D'}); R(b, '1K', 'RAMP', 'LAG_D')
R(b, '10K 1%', '+V', 'DIFF'); R(b, '10K 1%', 'DIFF', '-V'); R(b, '4K7', 'DIFF', 'DIFF_2'); R(b, '10K 1%', 'DIFF_2', '0V')
C(b, '2n2', 'DIFF_2', '0V')
P(b, ref('Q'), 'NPN', 'MMBT3904', {1: 'DIFF_2', 2: '0V', 3: 'POS_K'})
P(b, ref('Q'), 'PNP', 'MMBT3906', {1: 'DIFF_2', 2: '0V', 3: 'XF_C'}); R(b, '220R', 'XF_C', 'NEG_G')

b = block('OUTPUT  7-way terminal to the NC7FD-LX on the PSU panel: 1 earth, 2-3 +V, 4-5 0 V, 6-7 -V (0 V not earthed here)')
P(b, ref('J'), 'TERM7', 'Console out (NC7FD-LX)', {1: 'EARTH', 2: '+V', 3: '+V', 4: '0V', 5: '0V', 6: '-V', 7: '-V'})
P(b, ref('J'), 'TERM2', 'Earth stud (case)', {1: 'EARTH', 2: 'EARTH'})
for i, n in enumerate(lcs + ['-V', '+V', '0V', 'VB12']): P(b, f'#FLG{i + 1:02d}', 'FLAG', 'PWR_FLAG', {1: n})

# ---------------------------------------------------------------- the drawing
# One wired drawing of all the parts above (their order, references and nets are untouched): the two rails as identical
# rows, the output between them, and under them the control circuits that both rails share. HEAD holds the block headings:
# build() writes HEAD[0] over the drawing's origin, the drawing places the others.
HEAD = [t for t, _ in schgen.blocks]
PARTS = [pt for _, ps in schgen.blocks for pt in ps]
REFS = [list(dict.fromkeys(pt['ref'] for pt in ps)) for _, ps in schgen.blocks]      # per block, in order, each once

# Layout (grid units of 2.54 mm, y down). A rail row's power path is its line at y = 0: SMPS terminal -> L -> MOSFET ->
# sense resistor -> output -> riser at XR, which feeds the crowbar bus (y = B) and goes on to J3. The gate's parts hang
# under the MOSFET; every return symbol of that tier is at y = 11. Tier 2 is the crowbar on its bus, its returns at B + 13.
ROLES = ('J', 'L', 'CIN', 'CINF', 'QP', 'RS', 'RLB', 'QL', 'REO', 'RGS', 'DZ', 'COUT', 'COUTF', 'DRV', 'RLED', 'LED',
         'RT', 'RBOT', 'CF', 'TL', 'RBE', 'RK', 'Q', 'RG', 'RGK', 'SCR')     # one rail's parts, in their order above
NR = len(ROLES)
RAILS = (('POS', '+V', '0V'), ('NEG', '0V', '-V'))                            # name, OUT, RTN: rail() above
Y1, ROW, B = 5, 57, 27          # the POS line under the drawing's origin; NEG line under the POS line; crowbar bus
XR, XN = 69, 71                 # the riser to the crowbar bus (and, in the POS row, down to J3); the NEG row's turn to J3
JX, JY = 79, 28                 # J3, from the POS line
T1 = dict(lin=3, l=8.5, llc=11, flg=15.5, cin=17, cinf=20.5, u=31, cout=47, coutf=53, drv=57.5, led=62)          # tier-1 columns
CB = dict(dv=8, cf=11.5, tl=19, rk=22.5, pb=29, q=37, rg=41.5, g=46.5, scr=56)                   # crowbar columns
L1, L2, L3, L4 = 120, 142, 166, 196                                           # the control rows, from the POS line


def note(d, lines, x, top, size=1.27):
    """A note of one text per line, its first line's top at grid y = top, one grid unit per line."""
    for i, line in enumerate(lines): d.note(line, (x, top + 0.42 + i), size)


# What the wires cannot show, per block. Every figure is from psu_spec.md.
NOTES = {
    'POS': (["J1: LRS-150-24 #1 (+ pin 1, - pin 2), set to 23.0 V:",
             "the gate needs up to 22.3 V. 150 mV pk-pk ripple at",
             "about 65 kHz; L / C: -47 dB, 0.7 mV at the MOSFET."],
            ["MOSFET follower on the heatsink: 20 W typical, 26 W at 4.5 A. The sense",
             "resistor and its NPN cap a discharge peak at about 13 A; the lasting limit",
             "is the LRS's own (6.8-9.1 A, hiccup)."],
            ["SS54: clamps a reversed rail.",
             "LED lit: rail up."],
            ["Trips at 2.495 V x (1 + 66K5 / 10K) = 19.1 V (18.6-19.9 V worst",
             "case): 2.1 V over the output, 0.9 V under the OPA1612's 20 V abs max.",
             "Running: POS_REF at 2.21 V, the gate never moves. A TL431, not a",
             "zener: the gate's up to 30 mA would move a zener's trip by over 1 V."],
            ["2N6505G (25 A, 250 A surge): fires on a shorted MOSFET and holds",
             "the rail near 1 V; the other crowbar follows (RAILS APART)."]),
    'NEG': (["J2: LRS-150-24 #2 (+ pin 1, - pin 2), isolated from #1,",
             "set to 21.6 V: its - output is -V, so this copy of the",
             "POS rail makes 0V, 17.0 V above -V."],
            ["As the POS rail, 13 W typical; the gate is driven from VB12,",
             "12 V above 0V, so LRS #2 needs no extra headroom."],
            ["As the POS rail."],
            ["Trips when 0V rises 19.1 V above -V: the",
             "POS crowbar's figures, between 0V and -V."],
            ["Fires as the POS SCR does and holds 0V near 1 V above -V."]),
}


def rail_row(d, k):
    """One rail as a row (k = 0 POS, 1 NEG), drawn from its line at y = 0."""
    name, out, rtn = RAILS[k]
    r = dict(zip(ROLES, REFS[2 * k] + REFS[2 * k + 1]))
    n = lambda s: f'{name}_{s}'
    on = lambda role, net: (r[role], next(p for p, v in d.nets(r[role]).items() if v == net))     # a pin by its net
    ret = lambda x, y: d.gnd((x, y), rtn)                      # a return symbol, pointing down
    c = T1
    # entry: the SMPS terminal (pins to the right), its return straight down to the row's return level
    d.at(r['J'], 0, 0, mirror='y')
    d.fld(r['J'], ref_at=(-1, 1.5, 'right'), val_at=(-0.6, -1.6, 'left'))
    d.w(on('J', n('IN')), (c['lin'], 0)); d.port(n('IN'), (c['lin'], 0), 'R')
    d.w(on('J', rtn), (4, 1), (4, 11)); ret(4, 11)
    if rtn == '-V':                                            # -V has no driver: its PWR_FLAG where it enters
        d.w((4, 6), (7, 6)); d.at('#FLG03', 7, 6)
    # LC filter; the PWR_FLAG where X_LC begins
    d.h(r['L'], c['l'], 0, left=n('IN'), text='D'); d.w((c['lin'], 0), on('L', n('IN')))
    d.w(on('L', n('LC')), (c['llc'], 0)); d.port(n('LC'), (c['llc'], 0), 'R')
    d.w((c['flg'], 0), (c['flg'], -1)); d.at('#FLG%02d' % (k + 1), c['flg'], -1)
    for role, text in (('CIN', 'L'), ('CINF', None)):
        x = c[role.lower()]
        d.v(r[role], x, 8.5, top=n('LC'), text=text); d.w((x, 0), (x, 7)); d.w((x, 10), (x, 11)); ret(x, 11)
    # the MOSFET in the line (drain left, gate down), the sense resistor, the peak limiter, the gate's parts to OUT
    u = c['u']; o = u + 11
    d.at(r['QP'], u, 1, rot=90); d.fld(r['QP'], ref_at=(-2.5, -3.6, 'left'), val_at=(-2.5, -2.5, 'left'))
    d.w((c['llc'], 0), (c['flg'], 0), (c['cin'], 0), (c['cinf'], 0), (r['QP'], 2))
    d.h(r['RS'], u + 7.5, 0, left=n('S'), text='U')
    d.w((r['QP'], 3), (u + 4, 0), on('RS', n('S'))); d.port(n('S'), (u + 4, 0), 'U')
    d.v(r['RLB'], u + 4, 2.5, top=n('S')); d.w((u + 4, 0), (u + 4, 1)); d.w((u + 4, 4), (u + 4, 5)); d.port(n('LB'), (u + 4, 4.5), 'L')
    d.at(r['QL'], u + 4, 7, rot=90, mirror='x'); d.fld(r['QL'], ref_at=(2.4, -1.1, 'left'), val_at=(2.4, -0.1, 'left'))
    d.w((r['QP'], 1), (u, 8), (r['QL'], 3)); d.w((r['QL'], 2), (o, 8))
    d.h(r['REO'], u - 4, 8, left=n('EO'), text='U'); d.w(on('REO', n('GT')), (u, 8)); d.w(on('REO', n('EO')), (u - 6, 8)); d.port(n('EO'), (u - 6, 8), 'D')
    d.port(n('GT'), (u, 5), 'L')
    d.h(r['RGS'], u + 5, 10.5, left=n('GT'), text='D'); d.h(r['DZ'], u + 5, 15, left=out, text='D')      # BZX84C: pin 3 (K) is the left one
    d.w((u, 8), (u, 10.5), on('RGS', n('GT'))); d.w((u, 10.5), (u, 15), on('DZ', n('GT')))
    d.w(on('RGS', out), (o, 10.5)); d.w(on('DZ', out), (o, 15), (o, 10.5), (o, 8), (o, 0))
    # output: the caps, the reverse Schottky, the rail LED and its resistor
    for role in ('COUT', 'COUTF', 'DRV'):
        x = c[role.lower()]
        d.v(r[role], x, 8.5, top=out); d.w((x, 0), (x, 7)); d.w((x, 10), (x, 11)); ret(x, 11)
    x = c['led']
    d.v(r['RLED'], x, 2.5, top=out); d.w((x, 0), (x, 1)); d.w((x, 4), (x, 5)); d.port(n('LA'), (x, 5), 'R')
    d.v(r['LED'], x, 8.5, top=n('LA')); d.w((x, 5), (x, 7)); d.w((x, 10), (x, 11)); ret(x, 11)
    d.w(on('RS', out), (o, 0), (c['cout'], 0), (c['coutf'], 0), (c['drv'], 0), (x, 0), (XR, 0))
    # crowbar on its bus: divider (tap to the left), TL431, PNP, gate drive, SCR across the rail
    d.w((XR, 0), (XR, B))
    dv, cf, tl, rk, pb, q, rg, g, scr = (CB[k_] for k_ in ('dv', 'cf', 'tl', 'rk', 'pb', 'q', 'rg', 'g', 'scr'))
    d.v(r['RT'], dv, B + 2.5, top=out, text='L'); d.w((dv, B), (dv, B + 1)); d.w((dv, B + 4), (dv, B + 7))
    d.v(r['RBOT'], dv, B + 10.5, top=n('REF'), text='L'); d.w((dv, B + 7), (dv, B + 9)); d.w((dv, B + 12), (dv, B + 13)); ret(dv, B + 13)
    d.port(n('REF'), (dv, B + 7), 'L')
    d.v(r['CF'], cf, B + 10.5, top=n('REF')); d.w((cf, B + 7), (cf, B + 9)); d.w((cf, B + 12), (cf, B + 13)); ret(cf, B + 13)
    d.at(r['TL'], tl, B + 7, rot=90)
    d.w((dv, B + 7), (cf, B + 7), (r['TL'], 2))
    d.w((r['TL'], 3), (tl, B + 13)); ret(tl, B + 13)
    d.w((r['TL'], 1), (tl, B + 5)); d.port(n('K'), (tl, B + 5), 'L')
    d.h(r['RK'], rk, B + 5, left=n('K'), text='U'); d.w((tl, B + 5), on('RK', n('K')))
    d.v(r['RBE'], pb, B + 2.5, top=out); d.w((pb, B), (pb, B + 1)); d.w((pb, B + 4), (pb, B + 5))
    d.w(on('RK', n('PB')), (pb, B + 5)); d.port(n('PB'), (pb, B + 5), 'R')
    d.at(r['Q'], q, B + 5, mirror='x'); d.w((pb, B + 5), (r['Q'], 1))
    d.w((r['Q'], 2), (q + 1, B)); d.w((r['Q'], 3), (q + 1, B + 8)); d.port(n('GC'), (q + 1, B + 8), 'L')
    d.h(r['RG'], rg, B + 8, left=n('GC'), text='D'); d.w((q + 1, B + 8), on('RG', n('GC')))
    d.w(on('RG', n('G')), (g, B + 8))
    d.v(r['RGK'], g, B + 10.5, top=n('G')); d.w((g, B + 8), (g, B + 9)); d.w((g, B + 12), (g, B + 13)); ret(g, B + 13)
    d.port(n('G'), (g, B + 8), 'R')
    d.at(r['SCR'], scr, B + 7); d.w((g, B + 8), (r['SCR'], 3))
    d.w((r['SCR'], 1), (scr, B + 13)); ret(scr, B + 13)
    d.w((r['SCR'], 2), (scr, B))
    d.w((dv, B), (pb, B), (q + 1, B), (scr, B), (XR, B))
    d.note(HEAD[2 * k + 1], (0, B - 3), 2.0)
    if k: d.note(HEAD[2], (0, -8.5), 2.0)                     # HEAD[0] is the builder's, over the POS row
    na, nb, nc, nd, ne = NOTES[name]
    note(d, na, -0.5, 13.8); note(d, nb, 23, 18.5); note(d, nc, 47, 13.8)
    note(d, nd, -0.5, B + 14.8); note(d, ne, 33, B + 14.8)


def output(d):
    """J3 between the rows at the right with J4 over it, drawn from the POS line: +V comes down the POS riser past the
    crowbar bus, 0V up from the NEG line, -V by its symbol; EARTH is the labelled wire from J3 pin 1 to J4."""
    px = JX - 2                                                # J3's and J4's pin column
    d.at('J3', JX, JY); d.at('J4', JX, JY - 7)
    d.fld('J3', ref_at=(1.6, -3, 'left'), val_at=(1.6, -2, 'left'))
    d.fld('J4', ref_at=(1.6, 0, 'left'), val_at=(1.6, 1, 'left'))
    d.w((XR, 0), (XR, -1)); d.gnd((XR, -1), '+V', 'U')
    d.w((XR, 0), (XR + 3, 0), (XR + 3, -1)); d.at('#FLG04', XR + 3, -1)
    d.w((XR, B), (XR, JY - 2), (px, JY - 2)) if B < JY - 2 else d.w((XR, JY - 2), (px, JY - 2))
    d.w((px - 1, JY - 2), (px - 1, JY - 1), (px, JY - 1))
    d.w((XR, ROW), (XN, ROW), (XN, ROW + 1)); d.gnd((XN, ROW + 1), '0V')
    d.w((XN, ROW), (XN + 3, ROW), (XN + 3, ROW - 1)); d.at('#FLG05', XN + 3, ROW - 1)
    d.w((XN, ROW), (XN, JY + 1), (px, JY + 1)); d.w((px - 1, JY + 1), (px - 1, JY), (px, JY))
    d.w((px, JY + 2), (px - 1, JY + 2), (px - 1, JY + 3)); d.w((px, JY + 3), (px - 1, JY + 3), (px - 1, JY + 5)); d.gnd((px - 1, JY + 5), '-V')
    d.w((px, JY - 3), (px - 2, JY - 3), (px - 2, JY - 7), (px, JY - 7)); d.w((px, JY - 6), (px - 2, JY - 6))
    d.port('EARTH', (px - 2, JY - 7), 'L')
    d.note(HEAD[-1], (XN + 1, JY - 10), 2.0)
    d.note('+V = 17.0 V @ (, 3.31, 4.54) A (min, typ, max); 4.54 A is the accepted worst corner; design 4 A per rail.',
           (XR + 5, -1.6), 1.27)
    d.note('0V: the NEG regulator\'s output, 17.0 V above -V.   -V = -17.0 V @ (, 2.79, ) A (min, typ, max); design 4 A.',
           (XN + 5, ROW + 2.2), 1.27)
    note(d, ["J3: to the NC7FD-LX (female) on the PSU panel, each rail on two contacts; cable NC7MX - NC7FX,",
             "   7 x 1.0 mm2, <= 2 m.",
             "0V is not earthed in the PSU: it meets mains earth only at the console's star point.",
             "J4: to the earth stud on the case, where the LRS-150 FG terminals go too; J3 pin 1 takes earth to the console."],
         XN + 1, JY + 7)
    note(d, ["Layout: the 4 A paths (J1 / J2 -> L -> MOSFET -> sense resistor -> J3) want >= 3 mm tracks or pours on both",
             "   layers; take the dividers' +V, 0V and -V from the J3 end.",
             "Heatsink: the two MOSFETs and the two SCRs (TO-220) share one, each on a silicone pad and a shoulder washer:",
             "   the MOSFET tabs sit at the raw supplies (POS_LC, NEG_LC), the SCR tabs at +V and 0V.",
             "Stacking: the two SMPS outputs are isolated, so both rails are the same positive regulator and crowbar:",
             "   POS OUT = +V over RTN = 0V, NEG OUT = 0V over RTN = -V.",
             "The SMPS modules, the mains wiring, the NC7 socket and the earth stud are chassis parts."],
         XN + 1, ROW + 41)


def power(d, u, x, hi, lo, cap, px=0):
    """An op-amp's / comparator's power unit at (x, 3) with its 100n; hi / lo = supply nets, px = its
    supply pins' column."""
    d.at(u, x, 3, unit=3); d.w((u, 8), (x + px, -1), (x + 3, -1), (x + 3, 1.5)); d.v(cap, x + 3, 3, top=hi)
    d.w((u, 4), (x + px, 7)); d.w((x + 3, 4.5), (x + 3, 7))
    for gx in (x + px, x + 3): d.gnd((gx, 7), lo) if lo in ('0V', '-V') else d.port(lo, (gx, 7), 'D')


def ramp(d):
    rs, tl, ra, rb, c, q = REFS[4]
    d.port('POS_LC', (0, 0), 'L'); d.h(rs, 2.5, 0, left='POS_LC', text='U'); d.w((0, 0), (1, 0))
    d.at(tl, 7, 4, rot=90); d.w((4, 0), (7, 0), (tl, 1)); d.w((tl, 2), (4.5, 4), (4.5, 1.5), (7, 1.5)); d.w((tl, 3), (7, 8)); d.gnd((7, 8), '0V')
    d.port('VREF', (7, 0), 'U')
    d.h(ra, 11.5, 0, left='VREF', text='U'); d.w((7, 0), (10, 0)); d.w((13, 0), (15, 0), (18, 0)); d.port('RAMP_M', (14, 0), 'U')
    d.at(q, 14, 4); d.fld(q, ref_at=(2, -0.4, 'left'), val_at=(2, 0.6, 'left')); d.w((15, 0), (q, 3)); d.w((q, 2), (15, 8)); d.gnd((15, 8), '0V'); d.w((q, 1), (11.5, 4)); d.port('STOP', (11.5, 4), 'L')
    d.h(rb, 19.5, 0, left='RAMP_M', text='U'); d.w((21, 0), (24, 0), (26, 0)); d.port('RAMP', (26, 0), 'R')
    d.v(c, 24, 4, top='RAMP'); d.w((24, 0), (24, 2.5)); d.w((24, 5.5), (24, 8)); d.gnd((24, 8), '0V')
    note(d, ["RAMP -> VREF with 150 ms, both rails up in about 0.5 s;", "STOP high: down with 75 ms."], 0, 10.5)


def pos_ea(d):
    u, c8, rt, rb, rv, cc = REFS[5]
    d.at(u, 12, 3, unit=1); d.w((u, 3), (8, 2)); d.port('RAMP', (8, 2), 'L')
    d.v(rt, 4, 0, top='+V', text='L'); d.w((4, -1.5), (4, -2.5)); d.gnd((4, -2.5), '+V', 'U')
    d.v(rb, 4, 7.5, top='POS_FB', text='L'); d.w((4, 1.5), (4, 4), (4, 6)); d.w((4, 9), (4, 10)); d.gnd((4, 10), '0V')
    d.h(rv, 0.5, 4, left='VREF', text='U'); d.port('VREF', (-1.5, 4), 'L'); d.w((-1.5, 4), (-1, 4)); d.w((2, 4), (4, 4), (8, 4), (u, 2))
    d.port('POS_FB', (6.5, 4), 'D')
    d.h(cc, 12, 8, left='POS_FB', text='D'); d.w((8, 4), (8, 8), (10.5, 8)); d.w((13.5, 8), (17, 8), (17, 3), (u, 1)); d.w((17, 3), (18, 3)); d.port('POS_EO', (18, 3), 'R')
    d.at(u, 30, 3, unit=2); d.w((u, 5), (26, 2)); d.gnd((26, 2), '0V', 'L'); d.w((u, 6), (26.5, 4), (26.5, 7), (34, 7), (34, 3), (u, 7)); d.port('SPARE', (34, 3), 'R')
    power(d, u, 42, 'POS_LC', '0V', c8, -1); d.port('POS_LC', (45, -1), 'R')
    note(d, ["150K: 24 mV at POS_FB holds +V off while RAMP is at 0."], 0, 12)


def neg_ea(d):
    ra, rb, cs, rf, cc, u, c8, rz, dz, c12 = REFS[6]
    d.at(u, 14, 3, unit=1)
    d.v(ra, 3, -1, top='+V', text='L'); d.w((3, -2.5), (3, -3)); d.gnd((3, -3), '+V', 'U'); d.w((3, 0.5), (3, 2), (6.5, 2), (u, 3))
    d.v(rb, 3, 5.5, top='SUM', text='L'); d.w((3, 2), (3, 4)); d.w((3, 7), (3, 8)); d.gnd((3, 8), '-V')
    d.v(cs, 6.5, 5.5, top='SUM'); d.w((6.5, 2), (6.5, 4)); d.w((6.5, 7), (6.5, 8)); d.gnd((6.5, 8), '-V'); d.port('SUM', (5, 2), 'U')
    d.w((u, 2), (10.5, 4), (10.5, 9), (12.5, 9)); d.h(cc, 14, 9, left='NEG_FB', text='D'); d.w((15.5, 9), (19, 9), (19, 3), (u, 1)); d.w((19, 3), (20, 3)); d.port('NEG_EO', (20, 3), 'R')
    d.v(rf, 10.5, 12.5, top='NEG_FB', text='L'); d.w((10.5, 9), (10.5, 11)); d.w((10.5, 14), (10.5, 15)); d.gnd((10.5, 15), '0V'); d.port('NEG_FB', (10.5, 10.3), 'L')
    power(d, u, 30, 'VB12', '-V', c8, -1); d.w((33, -1), (38, -1), (45, -1), (48.5, -1)); d.h(rz, 50, -1, left='VB12', text='U'); d.w((51.5, -1), (52.5, -1)); d.port('POS_LC', (52.5, -1), 'R')
    d.port('VB12', (36, -1), 'U'); d.w((40, -1), (40, -2)); d.at('#FLG06', 40, -2)
    for r_, x in ((dz, 38), (c12, 45)):
        d.v(r_, x, 3, top='0V' if r_ == dz else 'VB12'); d.w((x, -1), (x, 1.5)); d.w((x, 4.5), (x, 7)); d.gnd((x, 7), '0V')


def supervisor(d):
    r1, r2, uo, tl, rt, rb, re_, ru, cu, uc, rv, rh, rm, rn, ct, rp, rq, c8 = REFS[7]
    # NEG_LC: TL431 comparator, its LED current crosses to the 0V side in the optocoupler
    d.port('NEG_LC', (0, 3), 'L'); d.w((0, 3), (1, 3), (2, 3)); d.h(r1, 3.5, 3, left='NEG_LC', text='U')
    d.at(uo, 15, 4); d.w((5, 3), (8, 3), (uo, 1)); d.v(r2, 8, 5.5, top='UVB_A', text='L'); d.w((8, 3), (8, 4)); d.port('UVB_A', (10, 3), 'U')
    d.w((uo, 2), (10.5, 5), (10.5, 8), (8, 8)); d.w((8, 7), (8, 8)); d.at(tl, 8, 11, rot=90); d.w((8, 8), (tl, 1)); d.port('UVB_K', (10.5, 7), 'R')
    d.v(rt, 1, 7, top='NEG_LC', text='L'); d.w((1, 3), (1, 5.5)); d.w((1, 8.5), (1, 11), (1, 12.5)); d.w((1, 11), (tl, 2)); d.port('UVB_R', (3, 11), 'D')
    d.v(rb, 1, 14, top='UVB_R', text='L'); d.w((1, 15.5), (1, 16.5)); d.gnd((1, 16.5), '-V'); d.w((tl, 3), (8, 16.5)); d.gnd((8, 16.5), '-V')
    # POS_LC through the optocoupler's transistor to UV; comparator 1 empties the delay capacitor
    d.w((uo, 4), (20, 3)); d.port('POS_LC', (20, 3), 'R'); d.w((uo, 3), (21.5, 5)); d.port('UVB_E', (20, 5), 'D')
    d.h(re_, 23, 5, left='UVB_E', text='D'); d.at(uc, 37, 6, unit=1); d.w((24.5, 5), (27, 5), (30.5, 5), (uc, 3)); d.port('UV', (28.5, 5), 'U')
    for r_, x, t in ((ru, 27, 'L'), (cu, 30.5, None)):
        d.v(r_, x, 8.5, top='UV', text=t); d.w((x, 5), (x, 7)); d.w((x, 10), (x, 11)); d.gnd((x, 11), '0V')
    d.w((uc, 2), (33.5, 7), (33.5, 17)); d.h(rv, 28, 17, left='VREF', text='U'); d.w((26.5, 17), (25, 17)); d.port('VREF', (25, 17), 'L'); d.w((29.5, 17), (33.5, 17), (52.5, 17), (55.5, 17))
    d.port('UV_T', (37, 17), 'U')
    d.w((uc, 1), (41, 6), (41, 9), (43, 9), (46.5, 9)); d.at(uc, 57, 8, unit=2); d.w((46.5, 9), (uc, 6)); d.w((uc, 5), (52.5, 7), (52.5, 17)); d.port('TMR', (48, 9), 'D')
    d.v(rm, 43, 4, top='POS_LC'); d.w((43, 2.5), (43, 1.5)); d.port('POS_LC', (43, 1.5), 'U'); d.w((43, 5.5), (43, 9), (43, 10.5))
    d.v(rn, 43, 12, top='TMR', text='L'); d.w((43, 13.5), (43, 14)); d.gnd((43, 14), '0V')
    d.v(ct, 46, 12, top='TMR', text='R'); d.w((46, 9), (46, 10.5)); d.w((46, 13.5), (46, 14)); d.gnd((46, 14), '0V')
    d.w((uc, 7), (63, 8), (67, 8), (68.5, 8)); d.port('STOP', (68.5, 8), 'R')
    d.v(rp, 63, 4, top='POS_LC'); d.w((63, 2.5), (63, 1.5)); d.port('POS_LC', (63, 1.5), 'U'); d.w((63, 5.5), (63, 8), (63, 10.5))
    d.v(rq, 63, 12, top='STOP', text='L'); d.w((63, 13.5), (63, 14)); d.gnd((63, 14), '0V')
    d.h(rh, 57, 17, left='UV_T', text='U'); d.w((58.5, 17), (67, 17), (67, 8))
    d.shift(0, 3); power(d, uc, 77, 'POS_LC', '0V', c8, -1); d.port('POS_LC', (80, -1), 'R'); d.shift(0, -3)
    note(d, ["Either raw supply low: STOP high within 2 ms. Both back: TMR fills for 0.4 s, then STOP low, so a shorted rail",
             "retries about twice a second. A lost LRS #2 opens the optocoupler and reads as a low POS_LC."], 11, 20)


def lag(d):
    rt, rb, u, rg, q, rd = REFS[8][:6]
    u = REFS[6][5]
    d.at(u, 15, 3, unit=2); d.w((u, 5), (11, 2)); d.port('SUM', (11, 2), 'L')
    d.h(rt, 2.5, 4, left='VREF', text='U'); d.port('VREF', (0, 4), 'L'); d.w((0, 4), (1, 4)); d.w((4, 4), (7, 4), (u, 6)); d.port('LAG_T', (5.5, 4), 'D')
    d.v(rb, 7, 7.5, top='LAG_T'); d.w((7, 4), (7, 6)); d.w((7, 9), (7, 10)); d.gnd((7, 10), '0V')
    d.h(rg, 22, 3, left='LAG_O', text='U'); d.w((u, 7), (20.5, 3)); d.port('LAG_O', (19.5, 3), 'D')
    d.at(q, 28, 3); d.fld(q, ref_at=(2, -0.4, 'left'), val_at=(2, 0.6, 'left')); d.w((23.5, 3), (q, 1)); d.port('LAG_G', (25, 3), 'D'); d.w((q, 2), (29, 7)); d.gnd((29, 7), '0V')
    d.h(rd, 32.5, -1, left='LAG_D', text='U'); d.w((q, 3), (29, -1), (31, -1)); d.port('LAG_D', (29, -1), 'L'); d.w((34, -1), (35, -1)); d.port('RAMP', (35, -1), 'R')
    note(d, ["SUM over 94 mV = -V lags +V by 0.2 V:", "the ramp waits for it."], 12, 10)


def apart(d):
    ra, rb, rs, rg, c, qn, qp, rx = REFS[8][6:]
    d.v(ra, 2, 0, top='+V'); d.w((2, -1.5), (2, -2)); d.gnd((2, -2), '+V', 'U'); d.w((2, 1.5), (2, 3), (2, 4.5)); d.port('DIFF', (2, 3), 'L')
    d.v(rb, 2, 6, top='DIFF'); d.w((2, 7.5), (2, 8.5)); d.gnd((2, 8.5), '-V')
    d.h(rs, 6.5, 3, left='DIFF', text='D'); d.w((2, 3), (5, 3)); d.w((8, 3), (11, 3), (16.5, 3), (19, 3)); d.port('DIFF_2', (14, 3), 'U')
    for r_, x in ((rg, 11), (c, 16.5)):
        d.v(r_, x, 6, top='DIFF_2'); d.w((x, 3), (x, 4.5)); d.w((x, 7.5), (x, 8.5)); d.gnd((x, 8.5), '0V')
    d.at(qn, 21, -1); d.at(qp, 21, 7, mirror='x'); d.w((qn, 1), (19, 3), (qp, 1)); d.w((qn, 2), (22, 3), (qp, 2)); d.w((22, 3), (24, 3)); d.gnd((24, 3), '0V', 'R')
    d.w((qn, 3), (22, -4), (24, -4)); d.port('POS_K', (24, -4), 'R')
    d.w((qp, 3), (22, 10), (25, 10)); d.port('XF_C', (23.5, 10), 'D'); d.h(rx, 26.5, 10, left='XF_C', text='D'); d.w((28, 10), (29, 10)); d.port('NEG_G', (29, 10), 'R')
    note(d, ["+V more than 2.5 V over |-V|: the NPN pulls POS_K and the POS crowbar fires, which takes +V down with -V.",
             "|-V| more than 2.5 V over +V: the PNP drives the NEG SCR's gate (about 70 mA)."], 36, 1)


def draw_sheet(d):
    d.shift(0, Y1)
    rail_row(d, 0)
    output(d)
    d.shift(0, ROW); rail_row(d, 1); d.shift(0, -ROW)
    for fn, x, y, h in ((ramp, 4, L1, 4), (pos_ea, 62, L1, 5), (neg_ea, 4, L2, 6), (lag, 66, L2, None), (supervisor, 4, L3, 7), (apart, 4, L4, 8)):
        if h: d.note(HEAD[h], (x - 4, y - 5.5), 2.0)
        d.shift(x, y); fn(d); d.shift(-x, -y)
    d.shift(0, -Y1)


schgen.blocks[:] = []
block(HEAD[0], draw_sheet).extend(PARTS)

d = json.load(open(os.path.join(ROOT, 'boards', 'master', 'master.kicad_pro')))
d['meta']['filename'] = 'psu.kicad_pro'; d['sheets'] = []
from schgen import keep_net_settings, own_sheet; keep_net_settings(d, os.path.join(ROOT, 'boards', 'psu', 'psu.kicad_pro')); own_sheet(d, 'psu')
with open(os.path.join(ROOT, 'boards', 'psu', 'psu.kicad_pro'), 'w') as f: json.dump(d, f, indent=2); f.write('\n')
build(os.path.join(ROOT, 'boards', 'psu', 'psu.kicad_sch'), 'psu', 'External PSU regulator board - goa console (+-17 V, 4 A per rail)',
      {1: 'Generated by tools/gen_psu.py from psu_spec.md v0.3 (option H)',
       2: 'Two floating rails: LRS-150-24 -> LC -> MOSFET follower -> crowbar; one reference ramp'},
      paper='auto', perrow=14, revision='0.3')
