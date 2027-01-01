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
    b = block(f'{name} RAIL  {smps}, {volts}')
    P(b, ref('J'), 'TERM2', f'{smps} DC in', {1: x + '_IN', 2: rtn})
    P(b, ref('L'), 'L', '10u 11A', {1: x + '_IN', 2: x + '_LC'})
    CP(b, '2200u 35V low-ESR', x + '_LC', rtn); C(b, '100n', x + '_LC', rtn)
    P(b, ref('Q'), 'PASS', 'IXTP80N075L2', {1: x + '_GT', 2: x + '_LC', 3: x + '_S'})
    R(b, '0R05 1%', x + '_S', out, fp='Resistor_SMD:R_2512_6332Metric', mpn='Bourns CRA2512-FZ-R050ELF')
    R(b, '100R', x + '_S', x + '_LB'); P(b, ref('Q'), 'NPN', 'MMBT3904', {1: x + '_LB', 2: out, 3: x + '_GT'})   # 13 A peak limit
    R(b, '470R', x + '_EO', x + '_GT'); R(b, '47K', x + '_GT', out)
    P(b, ref('D'), 'ZEN', 'BZX84C12', {3: x + '_GT', 1: out, 2: 'NC'})
    CP(b, '220u 25V', out, rtn); C(b, '100n', out, rtn)
    P(b, ref('D'), 'DS', 'SS54', {1: out, 2: rtn})                     # reverse voltage on the rail
    R(b, '4K7', out, x + '_LA'); P(b, ref('D'), 'LED', f'{name} rail green', {2: x + '_LA', 1: rtn})
    b = block(f'{name} CROWBAR  19.1 V')
    R(b, '66K5 1%', out, x + '_REF'); R(b, '10K 1%', x + '_REF', rtn); C(b, '2n2', x + '_REF', rtn)
    P(b, ref('U'), 'TL431', 'TL431', {1: x + '_K', 2: x + '_REF', 3: rtn})
    R(b, '4K7', out, x + '_PB'); R(b, '1K', x + '_PB', x + '_K')
    P(b, ref('Q'), 'PNP', 'MMBT3906', {1: x + '_PB', 2: out, 3: x + '_GC'})
    R(b, '100R', x + '_GC', x + '_G'); R(b, '1K', x + '_G', rtn)
    P(b, ref('Q'), 'SCR', '2N6505G', {1: rtn, 2: out, 3: x + '_G'})
    return x + '_LC'

lcs = [rail('POS', '+V', '0V', 'LRS-150-24 #1', '24.0 V'), rail('NEG', '0V', '-V', 'LRS-150-24 #2', '21.6 V')]

b = block('REFERENCE RAMP  150 ms up, 75 ms down: both rails start and stop on it')
R(b, '4K7', 'POS_LC', 'VREF', fp='Resistor_SMD:R_1206_3216Metric', mpn='Panasonic ERJ-P08J472V'); P(b, ref('U'), 'TL431', 'TL431', {1: 'VREF', 2: 'VREF', 3: '0V'})
R(b, '75K 1%', 'VREF', 'RAMP_M'); R(b, '75K 1%', 'RAMP_M', 'RAMP')
CT(b, '1u 50V X7R', 'RAMP', '0V', mpn='Samsung CL21B105KBFNNNE (X7R 50V)')
P(b, ref('Q'), 'NMOS', 'BSS138', {1: 'STOP', 2: '0V', 3: 'RAMP_M'})

b = block('+V ERROR AMPLIFIER')
ua = ref('U')
P(b, ua, 'OPA1656', 'OPA1656', {5: '0V', 6: 'SPARE', 7: 'SPARE'}, unit=2)
P(b, ua, 'OPA1656', 'OPA1656', {3: 'RAMP', 2: 'POS_FB', 1: 'POS_EO'}, unit=1)
P(b, ua, 'OPA1656', 'OPA1656', {8: 'POS_LC', 4: '0V'}, unit=3); C(b, '100n', 'POS_LC', '0V')
R(b, '10K5 1%', '+V', 'POS_FB'); R(b, '1K8 1%', 'POS_FB', '0V'); R(b, '150K', 'VREF', 'POS_FB')   # 24 mV: +V is off at ramp = 0
CT(b, '3n3 C0G', 'POS_EO', 'POS_FB', mpn='KEMET C0805C332J5GACTU (C0G)')

b = block('-V ERROR AMPLIFIER  -V follows +V')
ub = ref('U')
R(b, '10K 1%', '+V', 'SUM'); R(b, '10K 1%', 'SUM', '-V'); CT(b, '10n C0G', 'SUM', '-V', mpn='KEMET C0805C103J5GACTU (C0G)')
R(b, '10K5 1%', '0V', 'NEG_FB'); CT(b, '3n3 C0G', 'NEG_EO', 'NEG_FB', mpn='KEMET C0805C332J5GACTU (C0G)')
P(b, ub, 'OPA1656', 'OPA1656', {3: 'SUM', 2: 'NEG_FB', 1: 'NEG_EO'}, unit=1)
P(b, ub, 'OPA1656', 'OPA1656', {8: 'VB12', 4: '-V'}, unit=3); C(b, '100n', 'VB12', '-V')
R(b, '680R', 'POS_LC', 'VB12', fp='Resistor_SMD:R_1206_3216Metric', mpn='Panasonic ERJ-P08J681V')   # 16 mA: the OPA1656's 8 mA + the zener
P(b, ref('D'), 'ZEN', 'BZX84C12', {3: 'VB12', 1: '0V', 2: 'NC'}); CP(b, '47u 25V', 'VB12', '0V')   # holds the amplifier while the raw supplies fall

b = block('SUPERVISOR  both raw supplies up for 0.4 s -> STOP low')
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

b = block('RAILS APART  over 2.5 V: both crowbars fire')
R(b, '100K 1%', 'VREF', 'LAG_T'); R(b, '3K9 1%', 'LAG_T', '0V')
P(b, ub, 'OPA1656', 'OPA1656', {5: 'SUM', 6: 'LAG_T', 7: 'LAG_O'}, unit=2); R(b, '10K', 'LAG_O', 'LAG_G')
P(b, ref('Q'), 'NMOS', 'BSS138', {1: 'LAG_G', 2: '0V', 3: 'LAG_D'}); R(b, '1K', 'RAMP', 'LAG_D')
R(b, '10K 1%', '+V', 'DIFF'); R(b, '10K 1%', 'DIFF', '-V'); R(b, '4K7', 'DIFF', 'DIFF_2'); R(b, '10K 1%', 'DIFF_2', '0V')
C(b, '2n2', 'DIFF_2', '0V')
P(b, ref('Q'), 'NPN', 'MMBT3904', {1: 'DIFF_2', 2: '0V', 3: 'POS_K'})
P(b, ref('Q'), 'PNP', 'MMBT3906', {1: 'DIFF_2', 2: '0V', 3: 'XF_C'}); R(b, '220R', 'XF_C', 'NEG_G')

b = block('OUTPUT')
P(b, ref('J'), 'TERM7', 'Console out (NC7FD-LX)', {1: 'EARTH', 2: '+V', 3: '+V', 4: '0V', 5: '0V', 6: '-V', 7: '-V'})
P(b, ref('J'), 'TERM2', 'Earth stud (case)', {1: 'EARTH', 2: 'EARTH'})
for i, n in enumerate(lcs + ['-V', '+V', '0V', 'VB12']): P(b, f'#FLG{i + 1:02d}', 'FLAG', 'PWR_FLAG', {1: n})

# ---------------------------------------------------------------- the drawing
# One wired drawing of all the parts above (their order, references and nets are untouched), in signal order. The two rails are
# identical rows, POS over NEG, each from its raw supply to the output. Between them, left to right, the control both share:
# supervisor -> STOP -> ramp -> error amplifiers -> the MOSFETs' gates. The POS_LC line runs over it and feeds it from above.
# A label only names its wire: no net is joined by labels.
HEAD = [t for t, _ in schgen.blocks]
PARTS = [pt for _, ps in schgen.blocks for pt in ps]
REFS = [list(dict.fromkeys(pt['ref'] for pt in ps)) for _, ps in schgen.blocks]      # per block, in order, each once

# Layout (grid units of 2.54 mm, y down, from the POS line). A rail row's power path is its line at y = 0; the gate's parts hang
# under the MOSFET at U, every return symbol of that tier is at y = 11. Under the output capacitors the crowbar on its bus
# (y = B), its returns at B + 13. XR: the riser to the crowbar bus and, in the POS row, on to J3.
ROLES = ('J', 'L', 'CIN', 'CINF', 'QP', 'RS', 'RLB', 'QL', 'REO', 'RGS', 'DZ', 'COUT', 'COUTF', 'DRV', 'RLED', 'LED',
         'RT', 'RBOT', 'CF', 'TL', 'RBE', 'RK', 'Q', 'RG', 'RGK', 'SCR')     # one rail's parts, in their order above
NR = len(ROLES)
RAILS = (('POS', '+V', '0V'), ('NEG', '0V', '-V'))                            # name, OUT, RTN: rail() above
Y1, ROW, B, U = 16, 56, 18, 158
XR, XN = 218, 220               # XN: the NEG row's turn up to J3
JX, JY = 230, 36                # J3
T1 = dict(lin=3, l=8.5, llc=11, flg=15.5, cin=17, cinf=20.5, u=U, cout=U + 16, coutf=U + 22, drv=U + 26.5, led=U + 31)
CB = dict(dv=172, cf=175.5, tl=182.5, rk=186, pb=190.5, q=195.5, rg=201, g=205.5, scr=212)
SX, SY = 30, 18                 # the supervisor's origin


def note(d, lines, x, top, size=1.27):
    """A note of one text per line, its first line's top at grid y = top, one grid unit per line."""
    for i, line in enumerate(lines): d.note(line, (x, top + 0.42 + i), size)


# What the wires cannot show, per block. Every figure is from psu_spec.md.
NOTES = {
    'POS': (["LRS-150-24 #1, set to 24.0 V: the gate",
             "needs up to 22.9 V. 150 mV pk-pk ripple",
             "at 65 kHz; L / C: 0.7 mV at the MOSFET."],
            ["On the heatsink: 23 W, 31 W at 4.5 A.",
             "0R05 and the NPN cap a discharge peak",
             "at 13 A; the lasting limit is the LRS's",
             "own (6.8-9.1 A, hiccup)."],
            ["SS54: clamps a reversed rail.",
             "LED lit: rail up."],
            ["Trips at 2.495 V x (1 + 66K5 / 10K) = 19.1 V (18.6-19.9 V",
             "worst case), 0.9 V under the OPA1612's 20 V abs max.",
             "2N6505G (25 A, 250 A surge): fires on a shorted MOSFET",
             "and holds the rail near 1 V; the other crowbar follows."]),
    'NEG': (["LRS-150-24 #2, isolated from #1, set to",
             "21.6 V: its - output is -V, so this copy",
             "of the POS rail makes 0V, 17 V above -V."],
            ["13 W typical. The gate is driven from",
             "VB12, 12 V above 0V, so LRS #2 needs",
             "no extra headroom."],
            ["As the POS rail."],
            ["As the POS crowbar, between 0V and -V."]),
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
    d.fld(r['TL'], ref_at=(-0.8, 1.8, 'right'), val_at=(-0.8, 2.8, 'right'))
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
    d.note(HEAD[2 * k + 1], (dv + 4.5, B - 1.5), 2.0)
    if k: d.note(HEAD[2], (0, -4.5), 2.0)                     # HEAD[0] is the builder's, over the POS row
    na, nb, nc, nd = NOTES[name]
    note(d, na, -0.5, 13.8); note(d, nb, u - 9, 17.3); note(d, nc, c['led'] + 6.5, 4); note(d, nd, tl + 4.5, B + 14.8)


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
    d.note(HEAD[-1], (px - 2, JY - 10), 2.0)
    note(d, ["+V: 3.31 A typical, 4.54 A worst.", "-V: 2.79 A typical. Design 4 A each."], XR + 5, 2)
    note(d, ["J3: to the NC7FD-LX on the PSU panel, each rail on two contacts; cable NC7MX - NC7FX, 7 x 1.0 mm2, <= 2 m.",
             "0V is not earthed in the PSU: it meets mains earth only at the console's star point.",
             "J4: to the earth stud on the case, where the LRS-150 FG terminals go too; J3 pin 1 takes earth to the console.",
             "",
             "Layout: the 4 A paths (J1 / J2 -> L -> MOSFET -> sense resistor -> J3) want >= 3 mm tracks or pours on both layers;",
             "   take the dividers' +V, 0V and -V from the J3 end.",
             "Heatsink: the two MOSFETs and the two SCRs (TO-220) share one, each on a CHO-THERM T500 pad (0.25 mm) and a shoulder washer:",
             "   the MOSFET tabs sit at the raw supplies (POS_LC, NEG_LC), the SCR tabs at +V and 0V.",
             "Stacking: the two SMPS outputs are isolated, so both rails are the same positive regulator and crowbar:",
             "   POS OUT = +V over RTN = 0V, NEG OUT = 0V over RTN = -V.",
             "The SMPS modules, the mains wiring, the NC7 socket and the earth stud are chassis parts."],
         SX, ROW + 14)


def power(d, u, x, hi, lo, cap, px=0):
    """An op-amp's / comparator's power unit at (x, 3) with its 100n; hi / lo = supply nets, px = its
    supply pins' column."""
    d.at(u, x, 3, unit=3); d.w((u, 8), (x + px, -1), (x + 3, -1), (x + 3, 1.5)); d.v(cap, x + 3, 3, top=hi)
    d.w((u, 4), (x + px, 7)); d.w((x + 3, 4.5), (x + 3, 7))
    for gx in (x + px, x + 3): d.gnd((gx, 7), lo) if lo in ('0V', '-V') else d.port(lo, (gx, 7), 'D')


def supplies(d):
    """The supply pins of U8 and U4 over the POS_LC line they hang on, and U4's spare half."""
    for u, cap, x in ((REFS[7][9], REFS[7][17], 30), (REFS[5][0], REFS[5][1], 42)):
        d.w((x - 4, 0), (x - 4, -11), (x - 1, -11)); d.shift(0, -10); power(d, u, x, 'POS_LC', '0V', cap, -1); d.shift(0, 10)
    u = REFS[5][0]; d.at(u, 57, -7, unit=2); d.w((u, 5), (53, -8)); d.gnd((53, -8), '0V', 'L')
    d.w((u, 6), (53.5, -6), (53.5, -3), (61, -3), (61, -7), (u, 7)); d.port('SPARE', (61, -7), 'R')


def ramp(d):
    """POS_LC -> VREF (the TL431) -> RAMP along y = 7, over the supervisor; VREF also goes down to everything that compares with it."""
    rs, tl, ra, rb, c, q = REFS[4]
    d.v(rs, 62, 3, top='POS_LC'); d.w((62, 0), (62, 1.5))
    d.at(tl, 62, 11, rot=90); d.w((62, 4.5), (62, 7), (tl, 1)); d.w((tl, 2), (59.5, 11), (59.5, 8.5), (62, 8.5)); d.w((tl, 3), (62, 15)); d.gnd((62, 15), '0V')
    d.h(ra, 80, 7, left='VREF', text='U'); d.w((62, 7), (78.5, 7)); d.port('VREF', (66, 7), 'U')
    d.w((62, 7), (55.5, 7), (55.5, SY + 17), (55.5, SY + 20), (101, SY + 20), (101, 32), (101, 27), (129.5, 27), (129.5, 16))
    d.w((81.5, 7), (103, 7), (106, 7)); d.port('RAMP_M', (88, 7), 'U')
    d.at(q, 102, 12); d.fld(q, ref_at=(2, -0.4, 'left'), val_at=(2, 0.6, 'left')); d.w((103, 7), (q, 3)); d.w((q, 2), (103, 16)); d.gnd((103, 16), '0V')
    d.w((SX + 67, SY + 8), (98, SY + 8), (98, 12), (q, 1)); d.port('STOP', (98, 20), 'R')
    d.h(rb, 107.5, 7, left='RAMP_M', text='U'); d.v(c, 112, 11, top='RAMP'); d.w((112, 7), (112, 9.5)); d.w((112, 12.5), (112, 15)); d.gnd((112, 15), '0V')
    d.w((109, 7), (112, 7), (127, 7), (REFS[5][0], 3)); d.port('RAMP', (119, 7), 'U')
    d.note(HEAD[4], (64, -2.2), 2.0)


def pos_ea(d):
    """Its divider takes +V by a wire from the output (over the MOSFET), which goes on to R29 in neg_ea: the loops are closed on paper."""
    u, c8, rt, rb, rv, cc = REFS[5]
    d.w((u, 2), (142, 9), (137, 9), (137, 13), (137, 16), (137, 19.5)); d.port('POS_FB', (139, 9), 'D')
    d.h(rt, 133.5, 13, left='+V', text='U'); d.w((U + 14, 0), (U + 14, -6), (124.5, -6), (124.5, 13), (130.5, 13), (132, 13)); d.w((135, 13), (137, 13))
    d.h(rv, 133.5, 16, left='VREF', text='D'); d.w((129.5, 16), (132, 16)); d.w((135, 16), (137, 16))
    d.v(rb, 137, 21, top='POS_FB', text='L'); d.w((137, 22.5), (137, 23)); d.gnd((137, 23), '0V')
    d.h(cc, 146, 13, left='POS_FB', text='D'); d.w((142, 9), (142, 13), (144.5, 13)); d.w((147.5, 13), (151, 13), (151, 8)); d.w((u, 1), (151, 8), (U - 6, 8))
    d.note(HEAD[5], (126, -2.2), 2.0)
    note(d, ["+V = RAMP x (1 + 10K5 / 1K8)", "= 17.05 V. 150K: holds +V off", "while RAMP is at 0."], 140, -5.2)


def neg_ea(d):
    """In the NEG row as pos_ea in the POS row; its supply VB12 hangs on POS_LC over it."""
    ra, rb, cs, rf, cc, u, c8, rz, dz, c12 = REFS[6]; y = ROW + 7
    d.at(u, 146, y + 1, unit=1)
    d.v(ra, 128, ROW - 4, top='+V', text='L'); d.w((130.5, 13), (130.5, ROW - 6), (128, ROW - 6), (128, ROW - 5.5)); d.w((128, ROW - 2.5), (128, y), (128, y + 2))
    d.v(rb, 128, y + 3.5, top='SUM', text='L'); d.w((128, y + 5), (128, y + 6)); d.gnd((128, y + 6), '-V')
    d.v(cs, 132, y + 3.5, top='SUM'); d.w((132, y), (132, y + 2)); d.w((132, y + 5), (132, y + 6)); d.gnd((132, y + 6), '-V')
    d.w((111, y), (128, y), (132, y), (u, 3)); d.port('SUM', (137, y), 'U')
    d.w((u, 2), (142, y + 2), (142, y + 6), (144.5, y + 6)); d.h(cc, 146, y + 6, left='NEG_FB', text='D')
    d.w((147.5, y + 6), (151, y + 6), (151, y + 1)); d.w((u, 1), (151, y + 1), (U - 6, y + 1))
    d.v(rf, 142, y + 9.5, top='NEG_FB', text='L'); d.w((142, y + 6), (142, y + 8)); d.w((142, y + 11), (142, y + 12)); d.gnd((142, y + 12), '0V'); d.port('NEG_FB', (142, y + 4), 'L')
    d.note(HEAD[6], (118, y + 15), 2.0)
    d.v(rz, 139.5, 18, top='POS_LC'); d.w((139.5, 0), (139.5, 16.5)); d.w((139.5, 19.5), (139.5, 26), (141.5, 26), (144.5, 26), (151, 26), (159, 26)); d.port('VB12', (155, 26), 'U')
    d.w((141.5, 26), (141.5, 25)); d.at('#FLG06', 141.5, 25)
    for r_, x in ((dz, 144.5), (c12, 151)):
        d.v(r_, x, 30, top='0V' if r_ == dz else 'VB12'); d.w((x, 26), (x, 28.5)); d.w((x, 31.5), (x, 34)); d.gnd((x, 34), '0V')
    d.shift(0, 27); power(d, u, 160, 'VB12', '-V', c8, -1); d.shift(0, -27)


def supervisor(d):
    r1, r2, uo, tl, rt, rb, re_, ru, cu, uc, rv, rh, rm, rn, ct, rp, rq, c8 = REFS[7]
    # NEG_LC: TL431 comparator, its LED current crosses to the 0V side in the optocoupler
    d.w((-4, ROW - SY), (-4, 3), (1, 3), (2, 3)); d.h(r1, 3.5, 3, left='NEG_LC', text='U')
    d.at(uo, 15, 4); d.w((5, 3), (8, 3), (uo, 1)); d.v(r2, 8, 5.5, top='UVB_A', text='L'); d.w((8, 3), (8, 4)); d.port('UVB_A', (10, 3), 'U')
    d.w((uo, 2), (10.5, 5), (10.5, 8), (8, 8)); d.w((8, 7), (8, 8)); d.at(tl, 8, 11, rot=90); d.w((8, 8), (tl, 1)); d.port('UVB_K', (10.5, 7), 'R')
    d.v(rt, 1, 7, top='NEG_LC', text='L'); d.w((1, 3), (1, 5.5)); d.w((1, 8.5), (1, 11), (1, 12.5)); d.w((1, 11), (tl, 2)); d.port('UVB_R', (3, 11), 'D')
    d.v(rb, 1, 14, top='UVB_R', text='L'); d.w((1, 15.5), (1, 16.5)); d.gnd((1, 16.5), '-V'); d.w((tl, 3), (8, 16.5)); d.gnd((8, 16.5), '-V')
    # POS_LC through the optocoupler's transistor to UV; comparator 1 empties the delay capacitor
    d.w((uo, 4), (20, 3), (20, -SY)); d.w((uo, 3), (21.5, 5)); d.port('UVB_E', (20, 5), 'D')
    d.h(re_, 23, 5, left='UVB_E', text='D'); d.at(uc, 39, 6, unit=1); d.w((24.5, 5), (26.5, 5), (32, 5), (uc, 3)); d.port('UV', (29.5, 5), 'U')
    for r_, x, t in ((ru, 26.5, 'R'), (cu, 32, 'R')):
        d.v(r_, x, 8.5, top='UV', text=t); d.w((x, 5), (x, 7)); d.w((x, 10), (x, 11)); d.gnd((x, 11), '0V')
    d.w((uc, 2), (35.5, 7), (35.5, 17)); d.h(rv, 29, 17, left='VREF', text='U'); d.w((25.5, 17), (27.5, 17)); d.w((30.5, 17), (52.5, 17), (55.5, 17))
    d.port('UV_T', (37, 17), 'U')
    d.w((uc, 1), (43, 6)); d.w((43, 9), (46, 9), (46.5, 9)); d.at(uc, 57, 8, unit=2); d.w((46.5, 9), (uc, 6)); d.w((uc, 5), (52.5, 7), (52.5, 17)); d.port('TMR', (48, 9), 'D')
    d.v(rm, 43, 4, top='POS_LC'); d.w((43, 2.5), (43, -SY)); d.w((43, 5.5), (43, 6), (43, 9), (43, 10.5))
    d.v(rn, 43, 12, top='TMR', text='L'); d.w((43, 13.5), (43, 14)); d.gnd((43, 14), '0V')
    d.v(ct, 46, 12, top='TMR', text='R'); d.w((46, 9), (46, 10.5)); d.w((46, 13.5), (46, 14)); d.gnd((46, 14), '0V')
    d.w((uc, 7), (63, 8), (67, 8))
    d.v(rp, 63, 4, top='POS_LC'); d.w((63, 2.5), (63, -SY)); d.w((63, 5.5), (63, 8), (63, 10.5))
    d.v(rq, 63, 12, top='STOP', text='L'); d.w((63, 13.5), (63, 14)); d.gnd((63, 14), '0V')
    d.h(rh, 57, 17, left='UV_T', text='U'); d.w((58.5, 17), (67, 17), (67, 8))
    d.note(HEAD[7], (-1, 24), 2.0)
    note(d, ["Start at 22.2 V, stop at 21.0 V on POS_LC; NEG_LC over 20 V by the optocoupler.",
             "Either raw supply low: STOP high within 2 ms. Both back: TMR fills for 0.4 s, then STOP low, so a shorted rail",
             "retries about twice a second. A lost LRS #2 opens the optocoupler and reads as a low POS_LC."], -1, 25)


def lag(d):
    """SUM up from the -V amplifier, RAMP pulled down through R48."""
    rt, rb, _, rg, q, rd = REFS[8][:6]
    u = REFS[6][5]
    d.at(u, 115, 33, unit=2, mirror='x'); d.w((u, 5), (111, 34), (111, ROW + 7))
    d.h(rt, 104, 32, left='VREF', text='U'); d.w((101, 32), (102.5, 32)); d.w((105.5, 32), (108, 32), (u, 6)); d.port('LAG_T', (109, 32), 'U')
    d.v(rb, 108, 35.5, top='LAG_T', text='L'); d.w((108, 32), (108, 34)); d.w((108, 37), (108, 38)); d.gnd((108, 38), '0V')
    d.h(rg, 121, 33, left='LAG_O', text='U'); d.w((u, 7), (119.5, 33)); d.port('LAG_O', (118.7, 33), 'D')
    d.at(q, 126, 33); d.fld(q, ref_at=(2, -0.4, 'left'), val_at=(2, 0.6, 'left')); d.w((122.5, 33), (q, 1)); d.port('LAG_G', (123.3, 33), 'D'); d.w((q, 2), (127, 37)); d.gnd((127, 37), '0V')
    d.v(rd, 127, 20, top='RAMP', text='L'); d.w((q, 3), (127, 21.5)); d.port('LAG_D', (127, 29.5), 'L'); d.w((127, 18.5), (127, 7))
    note(d, ["SUM over 94 mV = -V lags +V by 0.2 V:", "the ramp waits for it."], 113, 40)


def apart(d):
    """Between the two crowbars: the NPN up to the POS one, the PNP down to the NEG one."""
    ra, rb, rs, rg, c, qn, qp, rx = REFS[8][6:]
    x, y = CB['tl'] + 1.5 - 22, 44
    d.shift(x, y)
    d.v(ra, 2, 0, top='+V'); d.w((2, -1.5), (2, -2)); d.gnd((2, -2), '+V', 'U'); d.w((2, 1.5), (2, 3), (2, 4.5)); d.port('DIFF', (2, 3), 'L')
    d.v(rb, 2, 6, top='DIFF'); d.w((2, 7.5), (2, 8)); d.gnd((2, 8), '-V')
    d.h(rs, 6.5, 3, left='DIFF', text='U'); d.w((2, 3), (5, 3)); d.w((8, 3), (11, 3), (16, 3), (19, 3)); d.port('DIFF_2', (14, 3), 'U')
    for r_, px in ((rg, 11), (c, 16)):
        d.v(r_, px, 6, top='DIFF_2'); d.w((px, 3), (px, 4.5)); d.w((px, 7.5), (px, 8)); d.gnd((px, 8), '0V')
    d.at(qn, 21, -1); d.at(qp, 21, 7, mirror='x'); d.w((qn, 1), (19, 3), (qp, 1)); d.w((qn, 2), (22, 3), (qp, 2)); d.w((22, 3), (24, 3)); d.gnd((24, 3), '0V', 'R')
    d.w((qn, 3), (22, B + 5 - y))                              # POS_K
    d.h(rx, 27, 10, left='XF_C', text='U'); d.w((qp, 3), (22, 10), (25.5, 10)); d.port('XF_C', (23.5, 10), 'D')
    gx = CB['g'] + 2 - x; d.w((28.5, 10), (gx, 10), (gx, ROW + B + 8 - y))                                   # NEG_G
    d.note(HEAD[8], (30, -3), 2.0)
    note(d, ["+V over |-V|: the NPN fires the POS crowbar,", "|-V| over +V: the PNP fires the NEG one (70 mA)."], 30, -2)
    d.shift(-x, -y)


def draw_sheet(d):
    d.shift(0, Y1)
    rail_row(d, 0)
    output(d)
    d.shift(0, ROW); rail_row(d, 1); d.shift(0, -ROW)
    d.at(REFS[5][0], 146, 8, unit=1)
    supplies(d); ramp(d); pos_ea(d); neg_ea(d); lag(d); apart(d)
    d.shift(SX, SY); supervisor(d); d.shift(-SX, -SY)
    d.shift(0, -Y1)


schgen.blocks[:] = []
block(HEAD[0], draw_sheet).extend(PARTS)

d = json.load(open(os.path.join(ROOT, 'boards', 'master', 'master.kicad_pro')))
d['meta']['filename'] = 'psu.kicad_pro'; d['sheets'] = []
from schgen import keep_net_settings, own_sheet; keep_net_settings(d, os.path.join(ROOT, 'boards', 'psu', 'psu.kicad_pro')); own_sheet(d, 'psu')
with open(os.path.join(ROOT, 'boards', 'psu', 'psu.kicad_pro'), 'w') as f: json.dump(d, f, indent=2); f.write('\n')
build(os.path.join(ROOT, 'boards', 'psu', 'psu.kicad_sch'), 'psu', 'PSU regulator board - goa console (+-17 V, 4 A)',
      {1: 'Generated by tools/gen_psu.py from psu_spec.md v0.3 (option H)',
       2: 'Two LRS-150-24 -> MOSFET followers; one reference ramp'},
      paper='auto', perrow=14, revision='0.3')
