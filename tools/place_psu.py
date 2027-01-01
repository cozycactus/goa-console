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
# One small zone per function, in signal order. +V rail on the left: L1 over J1, C1 under the MOSFET, then the gate and the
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
place(os.path.join(PROJ, 'boards', 'psu', 'psu.net'), os.path.join(PROJ, 'boards', 'psu', 'psu.kicad_pcb'),
      dict(board=(0, 0, W, H), fix=fix, holes=[(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)],
           hole_value='M3 standoff', zones=zones, near=near, grounds=(), labels=labels,
           notes=((10, 'PSU REGULATOR BOARD'), (20, 'top edge: heatsink bar'), (30, 'bottom edge: wiring'))))
