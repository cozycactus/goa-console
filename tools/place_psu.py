"""Component placement for the PSU regulator board (psu_spec.md v0.3). Placement only: no copper.
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 tools/place_psu.py
+V rail on the left half, -V rail on the right; MOSFETs and SCRs in a row on the top edge with their tabs
1.68 mm proud of the edge (through the PSU case's front panel onto the heatsink) (insulating pads: the tabs sit at the raw supplies, +V and 0 V); DC inputs, earth and the
7-way output on the bottom edge with their wire openings outwards. Engine: placer.py."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from placer import place, PROJ

W, H = 120.0, 60.0
# TO-220 vertical: tab side 3.44 mm behind pin 1. The tabs stand 1.68 mm proud of the board edge (docs/proposals/psu_case_proposal.md,
# 2026-10-26): with the edge 0.3 mm inside the 1.63 mm front panel, they reach the heatsink through a 0.25 mm pad
OVERHANG = 1.68
TOP = 3.44 - OVERHANG
BOT = H - 0.3 - 5.75                  # MKDS turned 180: wire openings 5.75 mm beyond the pins; pin 1 now on the right
fix = {'Q1': (12, TOP, 0, 'F'), 'Q4': (36, TOP, 0, 'F'),          # +V MOSFET, +V crowbar SCR
       'Q5': (72, TOP, 0, 'F'), 'Q8': (96, TOP, 0, 'F'),          # -V MOSFET, -V crowbar SCR
       'J1': (17, BOT, 180, 'F'), 'J4': (35, BOT, 180, 'F'),      # SMPS #1 in (left), earth stud
       'J3': (75.24, BOT, 180, 'F'),                              # console out (7-way), centred between the rails
       'J2': (103, BOT, 180, 'F')}                                # SMPS #2 in (right)
# The starting layout, by function (`moves` below holds the final spots). One small zone per function, in signal order. +V rail on the left: L1 over J1, C1 under the MOSFET, then the gate and the
# sense resistor, the crowbar beside its SCR, the output parts over J3. -V rail the same on the right. The control circuits sit
# between the two chokes: ramp and +V amplifier, supervisor, -V amplifier with the lag and apart detectors.
T, M, E = 5.2, 22.3, 46.2                  # top tier from T to M, lower tier from M to E
zones = [('L1', (1, M, 25, E), ['L1'], 'F'), ('L2', (95, M, 119, E), ['L2'], 'F'),
         ('C1', (8.5, T - 0.4, 26, M), ['C1'], 'F'), ('C6', (65.5, T - 0.4, 83, M), ['C6'], 'F'),
         ('+V gate', (26.2, T, 40, M), ['R1', 'Q2', 'R2', 'D1', 'R4', 'R3', 'C2'], 'F'),
         ('+V crowbar', (40.3, T, 54, M), ['U1', 'R6', 'R7', 'C5', 'R9', 'Q3', 'R8', 'R10', 'R11'], 'F'),
         ('+V output', (54.3, T - 0.4, 65.3, M + 1), ['C3', 'D2'], 'F'),
         ('-V gate', (83.3, T, 97.5, M), ['R12', 'Q6', 'R13', 'D4', 'R15', 'R14', 'C7'], 'F'),
         ('-V crowbar', (97.8, T, 112, M), ['U2', 'R17', 'R18', 'C10', 'R20', 'Q7', 'R19', 'R21', 'R22', 'R53'], 'F'), ('-V LED', (98, 16.5, 112, M), ['D6', 'R16'], 'F'),
         ('ramp, +V amplifier', (25.3, M, 41, E), ['U4', 'C12', 'C13', 'R26', 'R27', 'R28', 'U3', 'R23', 'R24', 'Q9', 'R25', 'C11', 'R48'], 'F'),
         ('-V output, LEDs', (41.3, M, 51.6, E), ['D5', 'C8', 'C9', 'C4', 'D3', 'R5'], 'F'),
         ('supervisor', (51.9, M + 1.2, 73.5, E), ['U6', 'U7', 'R34', 'R33', 'R35', 'R36', 'U8', 'C20', 'R37', 'R38', 'C18', 'R39', 'R40',
                                            'R41', 'R42', 'C19', 'R43', 'R44'], 'F'),
         ('-V amplifier, rails apart', (73.8, M, 94.8, E), ['U5', 'C16', 'C15', 'R31', 'R29', 'R30', 'C14', 'D7', 'C17', 'R32', 'R45', 'R46',
                                            'Q10', 'R47', 'Q11', 'Q12', 'R51', 'R52', 'C21', 'R49', 'R50'], 'F')]
near = {}
for ic, refs in {'R1': ('Q2', 'R2', 'D1', 'R4', 'R3', 'C2'), 'R12': ('Q6', 'R13', 'D4', 'R15', 'R14', 'C7'), 'U1': ('R6', 'R7', 'C5', 'R9'),
                 'U2': ('R17', 'R18', 'C10', 'R20'), 'Q3': ('R8', 'R10', 'R11'), 'Q7': ('R19', 'R21', 'R22', 'R53'),
                 'U4': ('C12', 'C13', 'R26', 'R27', 'R28'), 'U3': ('R23', 'R24'), 'Q9': ('R25', 'C11', 'R48'),
                 'U6': ('U7', 'R34', 'R33', 'R37'), 'U7': ('R35', 'R36'), 'U8': ('C20', 'R38', 'C18', 'R39', 'R40', 'R41', 'R42', 'C19', 'R43', 'R44'),
                 'U5': ('C16', 'C15', 'R31', 'R29', 'R30', 'C14', 'R45', 'R46', 'R47'), 'D7': ('C17', 'R32'), 'Q11': ('Q12', 'R51', 'R52', 'C21'), 'R51': ('R49', 'R50'), 'D3': ('R5',), 'D6': ('R16',)}.items():
    near.update({r: ic for r in refs})
labels = [(19, 47.6, 'SMPS1 -  +', 1.0), (32.5, 47.6, 'EARTH', 1.0), (100.5, 47.6, 'SMPS2 -  +', 1.0),
          (60.0, 47.6, '-V  -V  0V  0V  +V  +V  E', 1.0), (56, 2.2, 'HEATSINK EDGE: INSULATE TABS', 1.0)]
# The final spots (2027-01-01): the packed layout above is only the start. A simulated annealing moved every free part for short
# 4 A paths, gate, feedback, bypass and sense links and few crossings, with the sensitive parts off the chokes and the sense
# resistors and the electrolytics off the MOSFET edge (docs/decisions.md). The fixed parts stay.
moves = {
    'C1': (14.5, 11.5, 270, 'F'), 'C2': (11.75, 5, 180, 'F'), 'C3': (67.5, 42, 180, 'F'),
    'C4': (59, 45.25, 180, 'F'), 'C5': (59.75, 19.25, 0, 'F'), 'C6': (85.75, 11.5, 270, 'F'),
    'C7': (75.75, 5.75, 270, 'F'), 'C8': (48, 42, 180, 'F'), 'C9': (53.25, 45.25, 180, 'F'),
    'C10': (98.75, 12.25, 180, 'F'), 'C11': (44, 27.75, 90, 'F'), 'C12': (35, 27, 270, 'F'),
    'C13': (39.75, 33.75, 0, 'F'), 'C14': (55, 9.75, 0, 'F'), 'C15': (52, 14.5, 90, 'F'), 'C16': (45.5, 16, 0, 'F'),
    'C17': (39.75, 17.25, 270, 'F'), 'C18': (72.5, 31.5, 270, 'F'), 'C19': (64, 27.25, 180, 'F'),
    'C20': (68, 34.5, 0, 'F'), 'C21': (69.5, 22.25, 270, 'F'), 'D1': (25.25, 6.25, 90, 'F'),
    'D2': (75.5, 43, 180, 'F'), 'D3': (35.75, 5.75, 270, 'F'), 'D4': (72.25, 6, 270, 'F'),
    'D5': (36.5, 43, 180, 'F'), 'D6': (74.5, 26.25, 90, 'F'), 'D7': (34, 19, 270, 'F'), 'L1': (9, 35.25, 0, 'F'),
    'L2': (105.75, 44.25, 90, 'F'), 'Q2': (29.25, 7.5, 90, 'F'), 'Q3': (48.25, 5.75, 180, 'F'),
    'Q6': (70.5, 13.5, 90, 'F'), 'Q7': (105.25, 8, 180, 'F'), 'Q9': (53.25, 31.5, 180, 'F'),
    'Q10': (48.25, 21.75, 270, 'F'), 'Q11': (64.5, 13.25, 180, 'F'), 'Q12': (70, 18, 90, 'F'),
    'R1': (30, 12, 0, 'F'), 'R2': (24.5, 10.5, 90, 'F'), 'R3': (15.75, 5, 180, 'F'), 'R4': (20.5, 5, 0, 'F'),
    'R5': (36.25, 11, 0, 'F'), 'R6': (58, 22, 180, 'F'), 'R7': (55.75, 19.5, 180, 'F'), 'R8': (52, 6.5, 270, 'F'),
    'R9': (58.25, 11.75, 270, 'F'), 'R10': (43.25, 5, 180, 'F'), 'R11': (40, 5.75, 270, 'F'),
    'R12': (74.75, 15.5, 270, 'F'), 'R13': (73.5, 10, 180, 'F'), 'R14': (68.25, 5, 0, 'F'),
    'R15': (69.25, 10, 180, 'F'), 'R16': (74.5, 21, 0, 'F'), 'R17': (97, 15.5, 90, 'F'),
    'R18': (99.5, 15.5, 270, 'F'), 'R19': (108.75, 8.25, 270, 'F'), 'R20': (106.75, 11.75, 180, 'F'),
    'R21': (101.75, 5.75, 90, 'F'), 'R22': (98.5, 5, 180, 'F'), 'R23': (49.5, 34.5, 90, 'F'),
    'R24': (49, 30.5, 0, 'F'), 'R25': (47.75, 28, 180, 'F'), 'R26': (53, 37.75, 180, 'F'), 'R27': (46, 36, 180, 'F'),
    'R28': (45.75, 33.5, 180, 'F'), 'R29': (55.25, 13, 90, 'F'), 'R30': (51.75, 10.5, 270, 'F'),
    'R31': (52, 18.5, 90, 'F'), 'R32': (32.25, 24, 90, 'F'), 'R33': (92, 28, 270, 'F'), 'R34': (89.25, 32, 90, 'F'),
    'R35': (89.25, 26, 270, 'F'), 'R36': (86, 26.5, 180, 'F'), 'R37': (75.75, 30.5, 180, 'F'),
    'R38': (69.75, 31, 270, 'F'), 'R39': (58, 32, 0, 'F'), 'R40': (58.75, 35.25, 270, 'F'),
    'R41': (67.25, 31, 90, 'F'), 'R42': (67.25, 26.75, 90, 'F'), 'R43': (56.25, 36, 90, 'F'),
    'R44': (53, 34.75, 180, 'F'), 'R45': (40.5, 13.5, 0, 'F'), 'R46': (40.5, 11, 180, 'F'),
    'R47': (48.75, 17.5, 270, 'F'), 'R48': (48, 25.5, 0, 'F'), 'R49': (62.5, 22, 0, 'F'),
    'R50': (65.75, 22.25, 270, 'F'), 'R51': (66, 19, 0, 'F'), 'R52': (64.75, 16.5, 180, 'F'),
    'R53': (97, 7.5, 0, 'F'), 'U1': (60, 15.75, 0, 'F'), 'U2': (102.75, 13, 270, 'F'), 'U3': (57.75, 28.75, 0, 'F'),
    'U4': (39.5, 28.25, 90, 'F'), 'U5': (46.5, 11.5, 180, 'F'), 'U6': (81.5, 35, 180, 'F'),
    'U7': (85.75, 29.75, 180, 'F'), 'U8': (63, 32.75, 270, 'F'),
}
place(os.path.join(PROJ, 'boards', 'psu', 'psu.net'), os.path.join(PROJ, 'boards', 'psu', 'psu.kicad_pcb'),
      dict(board=(0, 0, W, H), fix=fix, holes=[(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)],
           hole_value='M3 standoff', zones=zones, near=near, moves=moves, grounds=(), labels=labels,
           notes=((10, 'PSU REGULATOR BOARD'), (20, 'top edge: heatsink bar'), (30, 'bottom edge: wiring'))))
