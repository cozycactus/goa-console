"""Generate the master module schematic from master_section_spec.md (16 HP, docs/studies/master_panel_study.md M1):
power entry and both wing headers, MIX L/R, master fader, mono, main outputs, power-on mute, aux masters
5-6, monitoring, PFL and meters. Subgroups, aux masters 1-4 and returns are on the group modules (gen_group.py).
Same builder as the strip (schgen.py). The parts, reference allocation and circuit blocks are in
master_lib.py (shared with gen_jig.py); this file is the master's netlist."""
import os, sys
from master_lib import *
from schgen import sibling_sch, WHOLE, FRAGS
BL = {}                          # blocks by short name, for the sheets drawn at the end (SR3)
LATE_AFL, LATE_PH = [], []        # docs/proposals/clicks_proposal.md RV7 / RV8: parts made last (after D13)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'boards', 'master', 'master.kicad_sch')
collect_jacks()                 # panel jacks and XLRs go on the master jack board (master_jack_board.kicad_sch)

# ================================================================ PART 5: power entry, grounding  [24-26]
b = block('POWER ENTRY  (7-pin XLR NC7MD-LX on the rear panel, two 5 A contacts per rail, 18 AWG to this terminal; +-17 V PSU)')
# terminal = XLR pin: 1 earth (pin 1 mates first), 2-3 +V, 4-5 0 V, 6-7 -V; up to ~3.8 A per rail (spec 27)
P(b, ref('J'), 'PWRIN', 'PSU in (NC7MD-LX)', {1: 'CHASSIS', 2: '+VBUS', 3: '+VBUS', 4: 'GNDA', 5: 'GNDA',
                                              6: '-VBUS', 7: '-VBUS'})
P(b, ref('D'), 'DS', 'SS54', {1: '+VBUS', 2: 'GNDA'}); P(b, ref('D'), 'DS', 'SS54', {1: 'GNDA', 2: '-VBUS'})
P(b, ref('CN'), 'TAB', 'Ground bar M4 (star point)', {1: 'GNDA'}, fp='MountingHole:MountingHole_4.3mm_M4_Pad', mpn='')
for n in ('GNDD', 'GNDM', 'PHONESGND', 'CHASSIS'):
    P(b, ref('NT'), 'NT', f'Star GNDA-{n}', {1: 'GNDA', 2: n})
pe = [pt['ref'] for pt in b]
# PWR_FLAGs sit beside pins of their own net (ERC wants one on the page), here and on the rail chains below
FLAGS = {n: f'#FLG{i + 1:02d}' for i, n in enumerate(['+VBUS', '-VBUS', '+VA', '-VA', '+VP', '-VP', '+VM', '-VM', '+VL', '-VL',
                                                      'GNDA', 'GNDD', 'GNDM', 'PHONESGND'])}
for n in ('+VBUS', '-VBUS', 'GNDA', 'GNDD', 'GNDM', 'PHONESGND'): P(b, FLAGS[n], 'FLAG', 'PWR_FLAG', {1: n})
frag(b, 58, 26, lambda d: frags.power_entry(d, pe[0], pe[1], pe[2], pe[3], pe[4:], flags=FLAGS))
b = BL['dist'] = block('DISTRIBUTION  (PTC per wing per rail, 72 V: 2.5 A hold on +V, 1.85 A on -V; local branches VA audio, VP phones, VM meters, VL logic)')
for w in 'LR':
    f1 = ref('F'); P(b, f1, 'PTC', 'MF-RX250/72', {1: '+VBUS', 2: f'+VBUS_{w}'}, **PTC250)   # +V: three conductors (W2)
    f2 = ref('F'); P(b, f2, 'PTC', 'MF-RX185/72', {1: '-VBUS', 2: f'-VBUS_{w}'}, **PTC185)
    chain(b, '+VBUS', [('s', f1)], f'+VBUS_{w}'); chain(b, '-VBUS', [('s', f2)], f'-VBUS_{w}')
# VA: anti-surge 0805 for the PSU-lead hot-plug pulse; VP: 2512, a mono plug in the phones jack can hold an LME49600
# at its current limit, DC, through one of these (docs/reviews/master_group_review.md MG11 / MG17)
RAIL_RES = {'VA': dict(mpn='Panasonic ERJ-P06J1R0V'), 'VP': dict(fp=RES_2512, mpn='Vishay CRCW25122R20FKEGHP')}
for rail, rv, cv, g in (('VA', '1R', '470u 25V', 'GNDA'), ('VP', '2R2', '1000u 25V', 'GNDA'),
                        ('VM', '10R', '47u 25V', 'GNDM'), ('VL', '10R', '47u 25V', 'GNDD')):
    r1 = R(b, rv, '+VBUS', '+' + rail, **RAIL_RES.get(rail, {})); c1 = CP(b, cv, '+' + rail, g)
    r2 = R(b, rv, '-VBUS', '-' + rail, **RAIL_RES.get(rail, {})); c2 = CP(b, cv, g, '-' + rail)
    for s_ in '+-': P(b, FLAGS[s_ + rail], 'FLAG', 'PWR_FLAG', {1: s_ + rail})
    chain(b, '+VBUS', [('s', r1), ('g', c1)], '+' + rail, flag=FLAGS['+' + rail])
    chain(b, '-VBUS', [('s', r2), ('g', c2)], '-' + rail, flag=FLAGS['-' + rail])
rl = R(b, '4K7', '+VL', 'PWR_LA'); led = ref('D'); P(b, led, 'LED', 'Power green', {2: 'PWR_LA', 1: 'GNDD'}, mpn=LED_MPN['green'])
chain(b, '+VL', [('s', rl), ('g', led)])

b = block('MOTHERLOOM  (master in the centre: CN2 = left wing, CN3 = right wing; Delta pinout)')
for w in 'LR':
    hdr = {1: 'SPARE1', 3: 'SPARE3', 5: 'SPARE5', 7: 'SPARE7', 19: 'SPARE19', 9: 'SUB4', 11: 'SUB3', 13: 'SUB2', 15: 'SUB1',
           17: 'MIXR', 18: 'MIXL', 20: 'AUX6', 21: 'AUX5', 22: 'AUX4', 23: 'AUX3', 24: 'AUX1', 25: 'AUX2', 26: 'GCANCEL',
           27: 'PFL', 28: 'PFLN', 29: 'PFLDET', 30: f'-VBUS_{w}', 31: f'-VBUS_{w}', 32: f'+VBUS_{w}', 33: f'+VBUS_{w}', 34: f'+VBUS_{w}'}   # 34: third +V (W1)
    hdr.update({k: 'GNDA' for k in range(2, 17, 2)})
    cn = ref('CN'); P(b, cn, 'HDR', f'Bus {w} wing 2x17', hdr); frag(b, 40, 22, lambda d, r=cn: frags.header(d, r, 18, 10))

b = BL['gc'] = block('GROUND CANCEL BUFFER  (feeds every re-inverter; summing amps use the raw GCANCEL line; 100K keeper)')
amp(b, 'GCANCEL', 'GCANCEL_BUF', 'GCANCEL_BUF')     # output straight to the net: no series R outside the loop, <= 50 pF
gcu = LAST[0]; frag(b, 16, 9, lambda d: frags.follower(d, 'GCANCEL', 'GCANCEL_BUF', gcu))
rk = R(b, '100K', 'GCANCEL', 'GNDA')     # keeper: defines the line with no strip or group on a wing; leaks -79 dB at N = 32
chain(b, 'GCANCEL', [('g', rk)])

# ================================================================ PART 1: stereo mix  [1-8]
for side, bus in (('L', 'MIXL'), ('R', 'MIXR')):
    b = BL['mix' + side] = block(f'MIX {side}: summing amp (GCANCEL-referenced), re-inverter, master insert')
    summer(b, bus, f'SUM_{side}', '4K7', '100p')
    reinv(b, f'SUM_{side}', f'MIX_{side}')
    insert(b, f'MIX_{side}', f'PRE_{side}', f'MIX_{side}')
b = BL['fader'] = block('MASTER FADER (dual 100 mm A10K, pin 1 = GNDA) + post-amps +10 dB')
rvf = ref('RV'); P(b, rvf, 'POT2', 'Master fader 10K log 100mm dual', {1: 'GNDA', 3: 'PRE_L', 2: 'MW_L', 4: 'GNDA', 6: 'PRE_R', 5: 'MW_R'},
  fp=FADER2_FP, mpn='Bourns PTB0144-2010BPA103')
frag(b, 14, 8, lambda d: frags.pot2(d, rvf))
with new_package():                     # both post-amps in one OPA1612, beside the fader wiper
    post_amp(b, 'MW_L', 'POST_L', 'MST_L'); post_amp(b, 'MW_R', 'POST_R', 'MST_R')
b = BL['mono'] = block('MONO: inverting sum of POST L+R, re-inverter')
m1, m2 = R(b, '10K', 'POST_L', 'MONO_N'), R(b, '10K', 'POST_R', 'MONO_N')
amp(b, 'GNDA', 'MONO_N', 'MONO_INV'); mu1 = LAST[0]; mf, mc = R(b, '10K', 'MONO_INV', 'MONO_N'), C(b, '100p C0G', 'MONO_INV', 'MONO_N')
frag(b, 24, 15, lambda d: frags.inv(d, 'POST_L', 'MONO_INV', mu1, m1, mf, mc, 'GNDA', 'POST_R', m2))
m3, m4 = R(b, '10K', 'MONO_INV', 'MONO_N2'), R(b, '10K', 'MONO_N2', 'MONO'); c = C(b, '22p C0G', 'MONO', 'MONO_N2')
near(c, amp(b, 'GNDA', 'MONO_N2', 'MONO'))              # 22p: stability against the input capacitance, at the pins
mu2 = LAST[0]; frag(b, 24, 15, lambda d: frags.inv(d, 'MONO_INV', 'MONO', mu2, m3, m4, c, 'GNDA'))
spares(b)       # the summer area's odd op-amp half stays a spare: a later block would pull its package to another zone
b = BL['main'] = block('MAIN OUTPUTS: DRV135 -> 10u NP in the Sense loop -> PhotoMOS, the relay grounds the line while muted -> XLR male, pin 2 hot')
for src, nm in (('POST_L', 'MAIN_L'), ('POST_R', 'MAIN_R'), ('MONO', 'MAIN_M')):
    u = drv134(b, src, nm + '_P', nm + '_N')
    relay(b, nm + '_P', nm + '_XP', nm + '_N', nm + '_XN', anchor=u, shunt=True)
    jack(b, 'XLR3', nm.replace('_', ' ') + ' out', {1: 'CHASSIS', 2: nm + '_XP', 3: nm + '_XN', 'G': 'CHASSIS'})   # shell pad G to the panel (2026-10-28)

b = BL['mute'] = block('POWER-ON MUTE: rails > ~14 V for ~7 s lift the relays off the lines, then close the PhotoMOS; either rail low opens the PhotoMOS at once')
dz = ref('D'); P(b, dz, 'DZ', 'BZT52C6V2', {2: 'GNDD', 1: 'VREF6'}, mpn='Diodes BZT52C6V2-7-F'); rz = R(b, '4K7', '+VBUS', 'VREF6')
sp1, sp2 = R(b, '56K', '+VBUS', 'SENSE_P'), R(b, '47K', 'SENSE_P', 'GNDD')       # +V < 13.6 V -> fault
rn = R(b, '22K', 'VREF6', 'SENSE_N'); sn2 = R(b, '64K9', 'SENSE_N', '-VBUS')    # -V above -14.3 V -> fault (crosses +1.0 V, RV9; was -14.4 with 51K to GNDD)
MUTE = dict(dz=dz, rz=rz, rp1=sp1, rp2=sp2, rn1=rn, rn2=sn2)        # the parts by role, for the one drawing (SR2)
WHOLE.add(id(b)); frag(b, 104, 30, lambda d: frags.power_on_mute(d, MUTE))
uc = cmp(b, 'SENSE_P', 'VREF6', 'RAIL_OK'); ca = LAST[0]; cmp(b, 'SENSE_REF', 'SENSE_N', 'RAIL_OK'); cb = LAST[0]
# RV9: the - V detector's + input on +1.0 V (VREF6 / 61K x 10K), not GNDD: with -V lost -VL sits at ~+0.5 V and GNDD would
# be below the LM393B's own V-; SENSE_N reads +0.34 V normally, +4.7 V with -V gone, both inside the input range
LATE_RV9 = b                                      # the divider is made last (docs/proposals/clicks_proposal.md): no other ref moves
MUTE.update(ua=ca, ub=cb)              # window: wired-AND
for x in (dz, rz, rn): near(x, uc)     # the 6.2 V reference beside both comparators that read it (it ran ~110 mm)
MUTE['rpu'] = R(b, '10K', '+VL', 'RAIL_OK', mpn='Panasonic ERJ-P06J103V')   # ~33 V in a one-rail brown-out (MG12)
# timer and Schmitt: values from sim/mute.cir (closes 2.6-2.8 s after both rails pass threshold; contacts open
# <= ~8.5 ms after either rail drops; any fault longer than ~8 ms re-arms the full delay). The reset and fast-release
# resistors are 4K7, not 2K2: at a one-rail loss one LM393 output sinks ~12 mA instead of ~23 mA
rt = R(b, '4M7', 'RAIL_OK', 'MUTE_T')      # ~7.3 s (2M2: 2.8 s), provisional: longer than the two LRS supplies' start skew, to be measured
ct = ref('C'); P(b, ct, 'C', '2.2u film 63V', {1: 'MUTE_T', 2: 'GNDD'}, fp=FILM_2U2, mpn='KEMET MMK5225K63J06L4BULK (PET 63V; replaces the obsolete WIMA MKS2C042201K00KSSD)')
dr, rr_, dc = D(b, 'MUTE_T', 'MUTE_TX'), R(b, '4K7', 'MUTE_TX', 'RAIL_OK'), D(b, 'GNDD', 'MUTE_T')   # reset path, clamp at -0.7 V
near(cmp(b, 'MUTE_T', 'VREF6', 'MUTE_GO'), uc)
MUTE.update(rt=rt, ct=ct, drs=dr, rrs=rr_, dct=dc, us=LAST[0], rh=R(b, '22M', 'MUTE_GO', 'MUTE_T', mpn='Yageo RC0805JR-0722ML'))
MUTE['rgo'] = R(b, '4K7', '+VL', 'MUTE_GO', mpn='Panasonic ERJ-P06J472V')   # sinks to -VL: 230 mW per power-up (MG12)
rb4 = R(b, '4K7', 'MUTE_GO', 'RLY_B')
df, rf4, db_ = D(b, 'RLY_B', 'RLY_BX'), R(b, '4K7', 'RLY_BX', 'RAIL_OK'), D(b, 'GNDD', 'RLY_B')      # fast release, base clamp
qd = ref('Q'); P(b, qd, 'NPN', 'BC817-40', {1: 'RLY_B', 2: 'Q1_E', 3: 'RLY_DRV'}, mpn='onsemi BC817-40LT1G')   # five coils + the strings, ~80 mA: hFE >= 250
MUTE.update(rb=rb4, drl=df, rrl=rf4, db=db_, q=qd)

# ================================================================ PART 2: aux masters 5-6  [13]
# Subgroups 1-4, aux masters 1-4 and stereo returns 1-4 are on the four group modules (tools/gen_group.py,
# docs/studies/master_panel_study.md M1); they sit on the ribbon like strips and sum their own buses.
for n in range(5, 7):
    a = f'A{n}'
    b = BL[f'aux{n}'] = block(f'AUX MASTER {n}: OPA1612 sum (22K || 100p) + re-invert, level, buffer, DRV135 out, AFL')
    with new_package():                 # all 24 strips' 22K are always on an aux bus: noise gain 25, so the OPA1612
        summer(b, f'AUX{n}', a + '_SUM', '22K', '100p')
        reinv(b, a + '_SUM', a + '_MIX')
    chain(b, a + '_MIX', [('s', C(b, '47u NP 25V', a + '_MIX', a + '_PT'))], a + '_PT')
    ra = ref('RV'); P(b, ra, 'POT', f'Aux {n} master 10K log', {1: 'GNDA', 3: a + '_PT', 2: a + '_W'})
    frag(b, 12, 9, lambda d, ra=ra, a=a: frags.pot(d, ra, a + '_PT', a + '_W'))
    level_buffer(b, a + '_W', a + '_OUT', a)
    drv134(b, a + '_OUT', a + '_OP', a + '_ON')
    jack(b, 'JACK', f'Aux {n} out TRS', {'T': a + '_OP', 'R': a + '_ON', 'S': 'CHASSIS'})   # G2b
    # RV7: a 2.2u film ahead of the AFL 22K (as the strip's K1), else the buffer's ~6-25 mV DC ticks onto the PFL bus;
    # the cap is created last (LATE_AFL, after D13) so no existing ref moves
    chain(b, a + '_AFLC', [('s', R(b, '22K', a + '_AFLC', a + '_AFLJ'))], a + '_AFLJ'); afl(b, a + '_AFLJ', f'Aux {n} AFL')
    LATE_AFL.append((b, a))

# ================================================================ PART 4: monitoring  [17-22]
b = BL['ext'] = block('EXT INPUT (2-track / DAW) and MIX / EXT monitor select  (SW latched = EXT)')
# outputs EXT_BL/BR (EXT_RR was the R jack's ring: docs/reviews/master_group_review.md MG1); 100R build-out at the pin, because
# with EXT selected the receivers drive the EXT -> SW -> MON -> DG413 run
for sd, u in zip('LR', stereo_in(b, 'EXT', 'EXT_BL', 'EXT_BR')):
    rb = R(b, '100R', f'EXT_B{sd}', f'EXT_B{sd}O'); near(rb, u)
    chain(b, f'EXT_B{sd}', [('s', rb), ('s', C(b, '47u NP 25V', f'EXT_B{sd}O', f'EXT_{sd}')), ('g', R(b, '47K', f'EXT_{sd}', 'GNDA'))], f'EXT_{sd}')
sw = ref('SW')
P(b, sw, 'SW', 'EXT select', {2: 'MON_L', 1: 'EXT_L', 3: 'POST_L'}, unit=1)
P(b, sw, 'SW', 'EXT select', {5: 'MON_R', 4: 'EXT_R', 6: 'POST_R'}, unit=2)
frag(b, 14, 14, lambda d: (frags.part(d, sw, 6, 3, 1), frags.part(d, sw, 6, 10, 2)))

b = BL['pfl'] = block('PFL / AFL: OPA1656 sum (22K || 100p) + re-invert, SOLO LEVEL, follower')
summer(b, 'PFL', 'PFL_SUM', '22K', '100p', 'OPA1656')      # switched bus, 1-4 sources: the CMOS part is quieter
reinv(b, 'PFL_SUM', 'PFL_MIX', 'OPA1656')
chain(b, 'PFL_MIX', [('s', C(b, '47u NP 25V', 'PFL_MIX', 'PFL_PT'))], 'PFL_PT')
rs_ = ref('RV'); P(b, rs_, 'POT', 'Solo level 10K log', {1: 'GNDA', 3: 'PFL_PT', 2: 'PFL_W'})
frag(b, 12, 9, lambda d: frags.pot(d, rs_, 'PFL_PT', 'PFL_W'))
sc, sr = C(b, '2.2u', 'PFL_W', 'PFL_FIN'), R(b, '100K', 'PFL_FIN', 'GNDA')
# 22p against the wiper's Cdiff lag; 100R build-out at the pin: with a key pressed two DG413 on-switches and both CRS
# inputs hang on PFL_SIG, and the bare follower oscillated (docs/reviews/master_group_review.md MG3)
u = amp(b, 'PFL_FIN', 'PFL_SIGO', 'PFL_SIGO'); su = LAST[0]
s22, s100 = C(b, '22p C0G', 'PFL_FIN', 'GNDA'), R(b, '100R', 'PFL_SIGO', 'PFL_SIG'); near(s22, u); near(s100, u)
frag(b, 28, 10, lambda d: frags.wiper_follower(d, 'PFL_W', 'PFL_SIGO', su, sc, sr, s22, s100, 'PFL_SIG'))

b = BL['sw'] = block('PFL SWITCHER: DG413 (PFL pressed = SW1/SW4, else SW2/SW3; break-before-make) -> CRS L/R OPA1656 followers')
# +5VL for the DG413 logic, as on the strip: from +VA so VL never exceeds V+
net5 = [R(b, '4K7', '+VA', '+5VL'), ref('D')]
P(b, net5[1], 'ZEN', 'BZX84C5V1', {3: '+5VL', 1: 'GNDD', 2: 'NC'}); net5.append(C(b, '1u', '+5VL', 'GNDD'))
net5.append(ref('D')); P(b, net5[-1], 'SCH', 'BAT54W', {1: '+5VL', 3: '+VA', 2: 'NC'})   # VL <= V+ + 0.3 V at power-down
P(b, '#FLG15', 'FLAG', 'PWR_FLAG', {1: '+5VL'})
frag(b, 30, 9, lambda d, a=tuple(net5): frags.vl_supply(d, *a, '#FLG15'))
for src, s in (('MON_L', 'SWML_S'), ('PFL_SIG', 'SWPL_S'), ('MON_R', 'SWMR_S'), ('PFL_SIG', 'SWPR_S')):
    net5 += [C(b, '47u NP 25V', src, s), R(b, '1M', s, 'GNDA')]
    chain(b, src, [('s', net5[-2]), ('g', net5[-1])], s)
dg = ref('U')                   # CRS on the D side: it sees ~5 pC of charge injection, the S side ~25 pC
P(b, dg, 'DG', 'DG413', {1: 'PFL_ON', 3: 'SWPL_S', 2: 'CRS_L'}, unit=1)      # SW1 (NO): PFL to L
P(b, dg, 'DG', 'DG413', {16: 'PFL_ON', 14: 'SWML_S', 15: 'CRS_L'}, unit=4)   # SW2 (NC): MON L
P(b, dg, 'DG', 'DG413', {8: 'PFL_ON', 6: 'SWPR_S', 7: 'CRS_R'}, unit=2)      # SW4 (NO): PFL to R
P(b, dg, 'DG', 'DG413', {9: 'PFL_ON', 11: 'SWMR_S', 10: 'CRS_R'}, unit=3)    # SW3 (NC): MON R
P(b, dg, 'DG', 'DG413', {13: '+VA', 4: '-VA', 12: '+5VL', 5: 'GNDD'}, unit=5)
frag(b, 18, 13, lambda d: frags.dg_pair(d, dg, (1, 3, 2, 1), (4, 14, 15, 16)))      # L: PFL (NO) / MON (NC) into CRS_L
frag(b, 18, 13, lambda d: frags.dg_pair(d, dg, (2, 6, 7, 8), (3, 11, 10, 9)))       # R
dgc = [C(b, '100n', '+5VL', 'GNDD'), C(b, '100n', '+VA', 'GNDA'), C(b, '100n', 'GNDA', '-VA')]
frag(b, 24, 14, lambda d: frags.dg_power(d, (dg, 5), dgc), last=True)
for x in dgc + net5: near(x, dg)
for sd in 'LR':                 # FET-input followers: an OPA1612's bias current would step CRS at every switch
    rk_ = R(b, '100K', f'CRS_{sd}', 'GNDA'); chain(b, f'CRS_{sd}', [('g', rk_)])
    u = amp(b, f'CRS_{sd}', f'CRSB_{sd}O', f'CRSB_{sd}O', 'OPA1656'); near(u, dg)
    frag(b, 16, 9, lambda d, u_=LAST[0], sd=sd: frags.follower(d, f'CRS_{sd}', f'CRSB_{sd}O', u_))
    rb_ = R(b, '100R', f'CRSB_{sd}O', f'CRSB_{sd}'); near(rb_, u)    # build-out at the pin: CRSB runs ~214 mm (MG6)
    chain(b, f'CRSB_{sd}O', [('s', rb_)], f'CRSB_{sd}')

b = BL['det'] = block('PFL DETECT (0.92 V per press vs 0.50 V; 2 x 1N4148 clamp, 1u debounce) and DG413 logic, beside the switcher')
# The clamp keeps PFLDET from back-feeding the released keys' 100K + 4K7 + LED paths (24 presses read 1.29 V, released
# LEDs <= 20 nA); the 1u filters the PVA2's <= 3 ms bounce (one threshold crossing per press); 10M adds ~20 mV
# hysteresis. Both comparators sink while no key is pressed: A is the DG413 logic (MON), B holds the flasher off
pd1, pr1, pr2 = R(b, '10K', 'PFLDET', 'GNDD'), R(b, '330K', '+VL', 'PFL_REF'), R(b, '10K', 'PFL_REF', 'GNDD')
pdd1, pdd2, pdc = D(b, 'PFLDET', 'PFL_CL'), D(b, 'PFL_CL', 'GNDD'), C(b, '1u', 'PFLDET', 'GNDD')
with new_package('LM393', 'VL'):        # one package for both, beside the DG413 so PFL_ON_RAW stays short
    pc = cmp(b, 'PFLDET', 'PFL_REF', 'PFL_ON_RAW'); pa = LAST[0]; cmp(b, 'PFLDET', 'PFL_REF', 'FL_HOLD'); pb = LAST[0]
pu1, ph1 = R(b, '100K', '+5VL', 'PFL_ON_RAW'), R(b, '10M', 'PFL_ON_RAW', 'PFLDET'); near(pu1, pc); near(ph1, pc)   # logic level, hysteresis
r = R(b, '10K', 'PFL_ON_RAW', 'PFL_ON'); near(r, dg); near(pc, r)    # bounds IN clamp current while rails settle
PFLD = dict(rin=pd1, c=pdc, d1=pdd1, d2=pdd2, r1=pr1, r2=pr2, ua=pa, ub=pb, rpu=pu1, rh=ph1, rs=r)
WHOLE.add(id(b)); frag(b, 60, 24, lambda d: frags.pfl_detect(d, PFLD))

b = BL['rude'] = block('RUDE SOLO: ~2 Hz flasher, PFL ACTIVE LED; held off through FL_N while no key is pressed')
# while released, the hold comparator pulls FL_N to about -VL through the 1N4148, so FL_OUT stays high (LED off); on a
# press it lets go, the first flash comes ~0.6 s later, then ~0.17 s on every ~0.53 s (sim/flasher.cir)
f1, f2, f3 = R(b, '100K', '+VL', 'FL_P'), R(b, '100K', 'FL_P', 'GNDD'), R(b, '100K', 'FL_OUT', 'FL_P')
f4, f5, f6 = R(b, '1M', 'FL_OUT', 'FL_N'), C(b, '330n', 'FL_N', 'GNDD'), D(b, 'FL_N', 'FL_HOLD')
cmp(b, 'FL_P', 'FL_N', 'FL_OUT'); fc = LAST[0]
f7 = R(b, '10K', '+VL', 'FL_OUT')
f8 = R(b, '3K3', '+VL', 'FL_LA', mpn='Panasonic ERJ-P06J332V')     # the LED returns to -VL: ~31 V, 297 mW peak (MG13)
f9 = ref('D'); P(b, f9, 'LED', 'PFL ACTIVE red 5mm', {2: 'FL_LA', 1: 'FL_OUT'}, fp='LED_THT:LED_D5.0mm', mpn='Kingbright WP7113ID')
RUDE = dict(r1=f1, r2=f2, rh=f3, rt=f4, c=f5, dh=f6, u=fc, ru=f7, rl=f8, led=f9)
WHOLE.add(id(b)); frag(b, 54, 21, lambda d: frags.flasher(d, RUDE))

b = BL['cr'] = block('CONTROL ROOM: C/ROOM dual A10K, followers, DRV135, PhotoMOS + mute relays, TRS outs')
rvc = ref('RV'); P(b, rvc, 'POT2', 'C/Room level 10K log dual', {1: 'GNDA', 3: 'CRP_L', 2: 'CRW_L', 4: 'GNDA', 6: 'CRP_R', 5: 'CRW_R'}, mpn=POT2A_MPN)
frag(b, 14, 8, lambda d: frags.pot2(d, rvc))
# CS7 (docs/proposals/cs7_proposal.md): DIM, -20 dB on C/Room only (phones and the meters keep CRSB): 91K in series with each C/ROOM pot
# top, shorted by the DIM key while it is released. Key and resistors are made last (after drv_loop_rs()): no ref moves
DIM = []
for sd, unit in (('L', 1), ('R', 2)):
    DIM.append((b, sd, unit, []))
    frag(b, 16, 8, lambda d, sd=sd, unit=unit, ps=DIM[-1][3]: frags.dim(d, f'CRSB_{sd}', f'CRP_{sd}', ps[0], ps[1], unit))
with new_package():                     # both C/Room followers in one dual, in the C/Room area
    for sd in 'LR':
        cc_, cr_ = C(b, '2.2u', f'CRW_{sd}', f'CR_FIN{sd}'), R(b, '100K', f'CR_FIN{sd}', 'GNDA')
        u = amp(b, f'CR_FIN{sd}', f'CRO_{sd}', f'CRO_{sd}'); cu_ = LAST[0]
        c22 = C(b, '22p C0G', f'CR_FIN{sd}', 'GNDA'); near(c22, u)    # against the wiper's Cdiff lag (MG5)
        frag(b, 24, 10, lambda d, sd=sd, u_=cu_, a=cc_, r=cr_, c=c22: frags.wiper_follower(d, f'CRW_{sd}', f'CRO_{sd}', u_, a, r, c))
for sd in 'LR':
    u = drv134(b, f'CRO_{sd}', f'CR{sd}_P', f'CR{sd}_N')
    relay(b, f'CR{sd}_P', f'CR{sd}_XP', f'CR{sd}_N', f'CR{sd}_XN', anchor=u, shunt=True)
    jack(b, 'JACK', f'C/Room {sd} out TRS', {'T': f'CR{sd}_XP', 'R': f'CR{sd}_XN', 'S': 'CHASSIS'})   # G2b

b = BL['ph'] = block('HEADPHONES: PHONES dual A10K, OPA1612 + LME49600 composite (+9.9 dB), 2R2 out, PhotoMOS mute, PHONESGND')
PH_CAPS = {}
rvp = ref('RV'); P(b, rvp, 'POT2', 'Phones level 10K log dual', {1: 'GNDA', 3: 'CRSB_L', 2: 'PHW_L', 4: 'GNDA', 6: 'CRSB_R', 5: 'PHW_R'}, mpn=POT2A_MPN)
frag(b, 14, 8, lambda d: frags.pot2(d, rvp))
for sd in 'LR':
    pin, pn, drv, buf, out = f'PH_IN{sd}', f'PH_N{sd}', f'PH_DRV{sd}', f'PH_BUF{sd}', f'PHO_{sd}'
    pc_, pr_ = C(b, '2.2u', f'PHW_{sd}', pin), R(b, '100K', pin, 'GNDA')
    ua = amp(b, pin, pn, drv, rail='VP'); pu_ = LAST[0]
    p22 = C(b, '22p C0G', pin, 'GNDA'); near(p22, ua)
    u = ref('U'); P(b, u, 'LME49600', 'LME49600', {2: drv, 4: buf, 5: '+VP', 3: '-VP', 1: 'NC'}); near(u, ua)
    # 2R2 in 2512: a mono plug grounds PHO_R and holds the LME49600 at its current limit, programme or not (MG11)
    xs = (C(b, '100n', '+VP', 'GNDA'), C(b, '100n', 'GNDA', '-VP'), C(b, '10u NP 25V', '+VP', 'GNDA'),
          C(b, '10u NP 25V', 'GNDA', '-VP'), R(b, '2R2', buf, out, fp=RES_2512, mpn='Vishay CRCW25122R20FKEGHP'))
    for x in xs: near(x, u)
    PH_CAPS[sd] = xs[:4]
    # the 100p from the op-amp's output, not from PHO: the LME49600 stays out of the HF loop (hand-over at 339 kHz);
    # from PHO the composite was unstable (docs/reviews/master_group_review.md MG2)
    prf = R(b, '4K7', out, pn); pcf = C(b, '100p C0G', drv, pn); near(pcf, ua); prg = R(b, '2K2', pn, f'PH_G{sd}')
    LATE_PH.append((b, sd, []))                       # RV8: the 33u NP is made last (DC gain 1, 2.2 Hz; ~19-79 mV off the cans)
    frag(b, 44, 22, lambda d, sd=sd, cg=LATE_PH[-1][2], a=(pc_, pr_, p22, pu_, u, xs, prf, pcf, prg, out):
         frags.phones(d, f'PHW_{sd}', a[3], a[0], a[1], a[2], a[4], a[5][4], a[6], a[7], a[8], cg[0], a[5][:4], a[9]))
# the composite is DC-coupled: a one-rail fault would hold ~1 V DC on the phones, so they get a mute switch too;
# it sits after the feedback tap (<= 0.1 ohm outside the loop)
relay(b, 'PHO_L', 'PHJ_L', 'PHO_R', 'PHJ_R', gnd='PHONESGND', dnp=True)      # not fitted: the PhotoMOS of phones_mute()
jack(b, 'JACK', 'Phones TRS', {'T': 'PHJ_L', 'R': 'PHJ_R', 'S': 'PHONESGND'})

b = block('REMOTE METER HEADER (for a meter bridge)')
cnm = ref('CN'); P(b, cnm, 'HDR5', 'Remote meter', {1: 'MTR_L', 2: 'MTR_R', 3: '+VM', 4: 'GNDM', 5: '-VM'}, mpn='Sullins PRPC005SAAN-RC')
frag(b, 22, 9, lambda d: frags.header(d, cnm, 10, 4))

LADDER = [1500, 1100, 910, 680, 620, 470, 330, 300, 220, 180, 150, 110, 91, 68, 62, 47, 33, 27, 20]   # Delta R310-R328
COLOUR = ['green'] * 11 + ['amber'] * 5 + ['red'] * 4                                                  # LED 1 (-20 dB) .. 20 (+18 dB)
def fmt_r(v): return f'{v}R' if v < 1000 else (f'{v // 1000}K{v % 1000 // 100}' if v % 1000 else f'{v // 1000}K')
for sd in 'LR':
    m = f'M{sd}'
    b = BL['met' + sd] = block(f'METER {sd}: full-wave rectifier, precision peak / average, follower (TL072), 2 dB ladder, 2 x 10-LED strings')
    chain(b, f'CRSB_{sd}', [('s', R(b, '100R', f'CRSB_{sd}', f'MTR_{sd}'))], f'MTR_{sd}')
    h1, h2 = R(b, '10K', f'MTR_{sd}', m + '_N1'), R(b, '10K', m + '_N1', m + '_HW')
    amp(b, 'GNDM', m + '_N1', m + '_U1O', 'TL072', 'VM'); hu = LAST[0]
    hda, hdb = D(b, m + '_HW', m + '_U1O'), D(b, m + '_U1O', m + '_N1')
    frag(b, 27, 13, lambda d, a=(hu, h1, hda, hdb, h2): frags.halfwave(d, *a))
    s1, s2 = R(b, '20K', f'MTR_{sd}', m + '_N2'), R(b, '10K', m + '_HW', m + '_N2')
    s3 = R(b, '10K', m + '_X2', m + '_RG')
    rv = ref('RV'); P(b, rv, 'TRIM', 'Cal 10K', {1: m + '_RG', 2: m + '_N2', 3: m + '_N2'}, mpn='Bourns 3296W-1-103LF')
    u2 = amp(b, 'GNDM', m + '_N2', m + '_X2', 'TL072', 'VM'); su2 = LAST[0]
    s4 = C(b, '22p C0G', m + '_X2', m + '_N2'); near(rv, u2); near(s4, u2)     # short summing junction (MG9)
    frag(b, 27, 16, lambda d, a=(su2, s1, s2, s3, rv, s4): frags.meter_sum(d, *a))
    av1, av2 = R(b, '33K', m + '_X2', m + '_AV'), C(b, '2.2u', m + '_AV', 'GNDM')
    u3 = amp(b, m + '_X2', m + '_N4', m + '_U3O', 'TL072', 'VM'); pu3 = LAST[0]
    # peak: the follower reads the diode cathode (PK1), so its loop holds one integrator, not the op-amp plus
    # 1K / 1u (0-1.5 deg, +5 dB on 10 kHz at -20 dBu); 220R: 0.22 ms first-order attack (docs/reviews/master_group_review.md MG8)
    k1, k2, k3 = D(b, m + '_U3O', m + '_PK1'), R(b, '220R', m + '_PK1', m + '_PK'), C(b, '1u', m + '_PK', 'GNDM')
    k4 = C(b, '22p C0G', m + '_U3O', m + '_N4'); near(k4, u3)
    k5, k6 = R(b, '330K', m + '_PK', m + '_PKR'), R(b, '220K', m + '_PKR', 'GNDM')
    # the 10K back to U3's - input from the follower's pin side: through the 470R the clamp current would read
    # 0.4 dB low and ripple 0.5 dB (MG9)
    k7, k8 = R(b, '10K', m + '_DETO', m + '_N4'), D(b, m + '_N4', m + '_U3O')
    kj = ref('JP'); P(b, kj, 'SJ3', 'PEAK(1-2) / AVG', {1: m + '_PK1', 3: m + '_AV', 2: m + '_JSEL'})
    u4 = amp(b, m + '_JSEL', m + '_DETO', m + '_DETO', 'TL072', 'VM'); pu4 = LAST[0]
    k9 = R(b, '470R', m + '_DETO', m + '_DET'); near(k9, u4)       # build-out: DET drives 20 comparator inputs + ~165 mm
    frag(b, 40, 23, lambda d, a=(pu3, k1, k2, k3, k4, k5, k6, k7, k8, av1, av2, kj, pu4, k9): frags.peak(d, *a))
    # threshold ladder: +VM - 16K - T20 ... T1 - 91R - GNDM
    lad = [R(b, '16K', '+VM', f'{m}_T20')]
    for k, rv in zip(range(20, 1, -1), LADDER): lad.append(R(b, fmt_r(rv), f'{m}_T{k}', f'{m}_T{k - 1}'))
    lad.append(R(b, '91R', f'{m}_T1', 'GNDM'))
    chain(b, '+VM', [('s', x) for x in lad[:10]], f'{m}_T11')           # the threshold ladder in two rows
    chain(b, f'{m}_T11', [('s', x) for x in lad[10:20]] + [('g', lad[20])])
    # two series LED strings, each from a PNP current source; comparator k pulls the anode of LED k to -VM (its GND
    # pin), bypassing the rest of the string, so the source current is constant. Dark, a source holds ~32 V: SOT-223
    # with >= 1 cm2 collector copper, 120R for ~4.9 mA (4.2-5.7 mA over junction tolerances, under the 6 mA IOL)
    for s0, ks in (('A', range(1, 11)), ('B', range(11, 21))):
        src = f'{m}{s0}_0'; base, emit = f'{m}{s0}_QB', f'{m}{s0}_QE'
        e1, e2, e3, e4 = R(b, '120R', '+VM', emit), D(b, '+VM', f'{m}{s0}_D1'), D(b, f'{m}{s0}_D1', base), R(b, '27K', base, '-VM')
        q = ref('Q'); P(b, q, 'PNP', 'BCP53-16', {1: base, 2: src, 3: emit, 4: src}); leds, cus = [], []
        for i, k in enumerate(ks):
            node = f'{m}{s0}_{i}'; nxt = f'{m}{s0}_{i + 1}' if i < 9 else '-VM'
            led = ref('D'); P(b, led, 'LED', f'{COLOUR[k - 1]} {-20 + 2 * (k - 1):+d} dB', {2: node, 1: nxt}, mpn=LED_MPN[COLOUR[k - 1]]); leds.append(led)
            if i == 0: near(q, led)     # current source at the top of its string (the collector node is the string's)
            u = cmp(b, f'{m}_DET', f'{m}_T{k}', node, 'LM2901', 'VM'); cus.append(LAST[0])
            if u not in decoupling: near(u, led)        # each LM2901 beside the first LED it drives
        frag(b, 58, 50, lambda d, a=(q, leds, cus, (e1, e2, e3, e4)): frags.bar(d, *a, per=5))   # the string in two columns (A4 pages)
spares(b)

import os
JACKS = collected(); NL, LINK = link_pins(JACKS)
b = block(f'JACK BOARD LINK  2x{NL} IDC ribbon to the master jack board (9 jacks, 3 XLRs)')
link_header(b, NL, LINK, f'Jack board link 2x{NL}')
# CS4b (docs/proposals/cs4b_proposal.md): a BAV199 rail clamp on every jack-link signal at the link (EXT, inserts, DRV135 and main
# outputs, phones), as the strip's D18-D22. Created last: no other ref moves
b = block('JACK LINK CLAMPS: a BAV199 to the audio rails on every jack signal at the link (CS4b)')
link_clamps(b, list(LINK.values()))
# CS4c (docs/proposals/cs4c_proposal.md): 22R inside each DRV135 loop, drawn with its driver; created last as well
drv_loop_rs()
# CS7: the DIM key (latched = dim) and its two 91K, made last so every other ref stays
dk = ref('SW')
for bb, sd, unit, ps in DIM:
    com, nc, rel = (2, 1, 3) if unit == 1 else (5, 4, 6)
    P(bb, dk, 'SW', 'C/Room DIM', {com: f'CRSB_{sd}', rel: f'CRP_{sd}', nc: 'NC'}, unit=unit)
    ps += [R(bb, '91K', f'CRSB_{sd}', f'CRP_{sd}'), dk]
# docs/reviews/delta_crosscheck.md D13 (signed off 2026-10-28): the spare bus conductors (1 / 3 / 5 / 7 = SUB 5-8, and 19) are grounded
# at the master through bridged solder jumpers, as the Delta's LH master grounds every group bus no module sums (ED2779A
# J2-J9): a floating conductor between grounded ones picks up its neighbours. Open them for an 8-group build. Made last
b = block('SPARE BUS GROUNDING  bridged solder jumpers from each spare conductor to GNDA (D13; open for SUB 5-8)')
for n in (1, 3, 5, 7, 19): P(b, ref('JP'), 'SJ2', f'SPARE{n} to GNDA', {1: f'SPARE{n}', 2: 'GNDA'})
# docs/proposals/clicks_proposal.md RV7 / RV8 / RV9 (signed off 2026-10-28), made last so every ref above stays: the aux 5 / 6 AFL
# films, the phones gain-set 100u NP, the -V-loss comparator's +1.0 V reference divider
for bb, a in LATE_AFL: C(bb, '2.2u', a + '_OUT', a + '_AFLC')
for bb, sd, cg in LATE_PH: cg.append(C(bb, '33u NP 25V', f'PH_G{sd}', 'GNDA'))     # 33u (D8 can; a D10 finds no spot on the full bottom): 2.2 Hz
MUTE.update(rr1=R(LATE_RV9, '51K', 'VREF6', 'SENSE_REF'), rr2=R(LATE_RV9, '10K', 'SENSE_REF', 'GNDD'))
# RV9b (docs/proposals/clicks_followup_proposal.md, 2026-10-29): base-emitter 4K7 on the relay driver. With -V lost, -VL sits at ~+0.5 V and the
# comparators' low output is referenced to it: 0.65-1.0 V on Q's base through the 4K7 alone held a closed relay at 11-21 % of
# its coil current at the LM393B's V_OL corner (sim/review/clicks/mute_rbe.cir); divided 2:1 it is 0.2 uA. Made last.
MUTE['rbe'] = R(LATE_RV9, '4K7', 'RLY_B', 'GNDD')
# The output mute (docs/proposals/output_mute_proposal.md, signed off 2026-11-13: c2 + D + QG), made last so every ref above stays.
# c2: the signal passes a PhotoMOS (opens in ~0.2 ms, before the DRV135s move at a supply fault); the relay only grounds the line behind it
STR = 'STR_K'; J1K0, J1K3 = ('1K0', 'Panasonic ERJ-P06F1001V'), ('1K3', 'Panasonic ERJ-P06F1301V')
line_switches(BL['main'], 'S_MAIN', ('MAIN_L', 'MAIN_R'), J1K0, STR); line_switches(BL['main'], 'S_MONO', ('MAIN_M',), J1K3, STR)
line_switches(BL['cr'], 'S_CR', ('CRL', 'CRR'), J1K0, STR)
b = BL['mute']
# QG in Q1's emitter follows RAIL_OK directly: without it the falling -VL lifts Q1's base and re-drives the relays after a -V crowbar
MUTE.update(qg=ref('Q'), rg1=R(b, '1M', 'RAIL_OK', 'QG_G'), rg2=R(b, '1M', 'QG_G', 'GNDD'))
P(b, MUTE['qg'], 'NMOS', 'BSS138', {1: 'QG_G', 2: 'GNDD', 3: 'Q1_E'})
# the strings' switch Q2: on ~25 ms after RLY_DRV falls (the relays have left the lines by then), off at once through Qr
MUTE.update(rpu=MUTE['rpu'], rp=R(b, '4K7', '+VBUS', 'RLY_DRV'), rqb=R(b, '100K', 'RLY_DRV', 'QR_B'), rqe=R(b, '100K', 'QR_B', 'GNDD'), qr=ref('Q'),
            rbb=R(b, '2M2', 'VREF6', 'BBM_G'), cbb=C(b, '47n', 'BBM_G', 'GNDD'), q2=ref('Q'))
P(b, MUTE['qr'], 'NPN', 'MMBT3904', {1: 'QR_B', 2: 'GNDD', 3: 'BBM_G'}); P(b, MUTE['q2'], 'NMOS', 'BSS138', {1: 'BBM_G', 2: 'GNDD', 3: STR})
phones_mute(BL['ph'])
parts_sidecar(OUT)

# SR3: each circuit as whole sheets in signal order, L and R as identical rows, the supplies as one rail pair. Drawn here, once every
# part exists; the placement's block list above keeps the blocks as they were made
def sheet(b, w, h, fn, *more, rail='VA', then=()):
    """Redraw b: fn(d, *more, rails) with its rail pair inside, then further sheets and the spare halves."""
    s = supplies(b, rail)[2]; redraw(b, (w, h, low(lambda d: fn(d, *more, s))), *then, *spare_halves(b))
merge('MIX L / MIX R: summing amps (GCANCEL-referenced), re-inverters, master inserts; ground cancel buffer (feeds every re-inverter)',
      BL['gc'], BL['mixL'], BL['mixR']); sheet(BL['gc'], 90, 53, frags.mix_sheet)
merge('MASTER FADER (dual 100 mm A10K, pin 1 = GNDA) + post-amps +10 dB; MONO: inverting sum of POST L+R, re-inverter', BL['fader'], BL['mono'])
fs, fu = supplies(BL['fader'])[2], [(p['ref'], p['unit']) for p in BL['fader'] if any('_SPARE' in n for n in p['pins'].values())]
redraw(BL['fader'], (90, 53, low(lambda d: frags.fader_mono(d, fs, fu[0] if fu else None))))
OUT_NETS = lambda n: tuple(n + t for t in ('_P', '_N', '_XP', '_XN'))
sheet(BL['main'], 100, 53, lambda d, s: frags.line_outs(d, [(src, *OUT_NETS(n)) for src, n in (('POST_L', 'MAIN_L'), ('POST_R', 'MAIN_R'), ('MONO', 'MAIN_M'))], 18, s, starts=(0, 2)))
for k in (5, 6): sheet(BL[f'aux{k}'], 90, 53, lambda d, s, a=f'A{k}', bus=f'AUX{k}': frags.aux_master(d, a, bus, 'GCANCEL_BUF', s))
sheet(BL['ext'], 90, 53, frags.ext_in); sheet(BL['pfl'], 90, 40, frags.pfl_sum)
sheet(BL['sw'], 90, 48, frags.pfl_switch, dg, dgc)
sheet(BL['cr'], 90, 47, frags.control_room,
      then=[(75, 45, lambda d: frags.line_outs(d, [(f'CRO_{sd}', *OUT_NETS('CR' + sd)) for sd in 'LR'], 23))])
sheet(BL['ph'], 100, 53, frags.headphones, PH_CAPS, rail='VP', then=[(90, 53, low(frags.phones_guard))])
for sd in 'LR':
    b = BL['met' + sd]; bars = [f[:3] for f in FRAGS[id(b)] if f[0] == 58 and f[1] > 6]
    redraw(b, (70, 48, lambda d, sd=sd: frags.meter_in(d, 'M' + sd, sd)), (72, 40, lambda d, sd=sd, s=supplies(b, 'VM')[2]: frags.ladder(d, 'M' + sd, s)),
           *bars, *spare_halves(b))
redraw(BL['mute'], (104, 53, low(lambda d, s=supplies(BL['mute'], 'VL')[2]: frags.power_on_mute(d, MUTE, s))))
for k in ('det', 'rude'):                       # drawn whole already (SR2): their supplies only
    b = BL[k]; ics = any(p['pins'] == {'8': '+VL', '4': '-VL'} for p in b); redraw(b, *[f[:3] for f in FRAGS[id(b)] if not f[3]], *([supplies(b, 'VL')] if ics else []))
redraw(BL['dist'], (90, 45, lambda d: frags.distribution(d, FLAGS)))
# the root sheet's block diagram (SR4, schgen.root_diagram)
OUTS = lambda n: ' '.join(OUT_NETS(n)[2:])
TAPS = lambda m, a, b: dict(nets=' '.join(f'{m}_T{k}' for k in range(a, b + 1)), o=dict(text=f'{m}_T{a}-{b}'))
ROOT = dict(cells={29: (0, 0), 2: (1, 0), 3: (2, 0), 4: (3, 0), 30: (4, 0), 25: (5, 0), 6: (0, 1), 7: (2, 1), 5: (4, 1), 8: (0, 2), 10: (1, 2), 13: (2, 2), 14: (3, 2),
                   26: (5, 2), 9: (0, 3), 11: (2, 3), 12: (3, 3), 15: (4, 3), 16: (5, 3), 17: (0, 4), 19: (1, 4), 18: (2, 4), 21: (3, 4), 23: (4, 4), 22: (5, 4),
                   20: (1, 5), 27: (0, 6), 28: (1, 6), 24: (4, 5)},
            arrows=[(29, 2, 'MIXL MIXR', 'R>L'), (2, 3, 'PRE_L PRE_R', 'R>L'), (3, 4, 'POST_L POST_R MONO', 'R>L'),
                    (4, 30, ' '.join(OUTS(f'MAIN_{c}') for c in 'LRM'), 'R>L', dict(text='MAIN_L/R/M|_XP, _XN')),
                    (2, 30, 'MIX_L_SEND MIX_L_RETRAW MIX_R_SEND MIX_R_RETRAW', 'B.2>', dict(both=1, text='MIX_L/R_SEND, _RETRAW')),
                    (29, 6, 'AUX5', 'B.8>T.8'), (6, 30, 'A5_OP A5_ON', 'R>'), (29, 7, 'AUX6', '>L'), (7, 30, 'A6_OP A6_ON', 'R>'), (5, 4, 'RLY_DRV', 'R>', dict(text='RLY_DRV|(+ 14, 15)')),
                    (30, 8, 'EXT_LT EXT_LR EXT_RT EXT_RR', '>T.8', dict(text='EXT_L/R')), (3, 8, 'POST_L POST_R', '>B.2'), (8, 10, 'MON_L MON_R', 'R>L'), (9, 10, 'PFL_SIG', 'R>B.3'),
                    (29, 9, 'PFL', '>B.8'), (10, 13, 'CRSB_L CRSB_R', 'R>L'), (13, 14, 'CRO_L CRO_R', 'R>L'), (14, 30, OUTS('CRL') + ' ' + OUTS('CRR'), 'R>', dict(text='CRL/R_XP|CRL/R_XN')),
                    (11, 10, 'PFL_ON', 'L>B.8'), (29, 11, 'PFLDET', '>B.8'), (11, 12, 'FL_HOLD', 'R>L'), (10, 15, 'CRSB_L CRSB_R', '>L'), (15, 30, 'PHJ_L PHJ_R', 'R.25>'), (16, 15, 'PH_LED', 'L.7>R.7'),
                    *[a for m, c, p in (('ML', 'CRSB_L', (17, 18, 19, 20)), ('MR', 'CRSB_R', (21, 22, 23, 24))) for a in (
                        (10, p[0], c, '>L' if m == 'MR' else '>T.2'), (p[0], p[2], m + '_DET', 'R>L'), (p[0], p[3], m + '_DET', 'B.8>L'),
                        (p[1], p[2], TAPS(m, 1, 10)['nets'], 'L>R', TAPS(m, 1, 10)['o']), (p[1], p[3], TAPS(m, 11, 20)['nets'], 'B.2>R', TAPS(m, 11, 20)['o']))],
                    ])
build(OUT, 'master', 'Master section - goa console',
      {1: 'Generated by tools/gen_master.py from master_section_spec.md v0.15',
       2: 'Drawn by the master_lib fragments (tools/frags.py); refs auto-assigned'}, paper='auto', perrow=30, revision='0.15',
      flowed=True, last=('POWER ENTRY', 'DISTRIBUTION', 'MOTHERLOOM', 'REMOTE METER', 'JACK BOARD LINK'),
      pages=dict(paper='A4', folder='master_sheets', root=ROOT))      # A4 sub-sheets under a root sheet (prints on A4)

jack_board(sibling_sch(OUT, 'master_jack_board'), 'master_jack_board',
           'Master module jack board - goa console (main XLRs, inserts, EXT, C/Room, phones, aux 5-6)', JACKS, NL, LINK, holes=3)
