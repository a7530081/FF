# Regenerate the key disassembly dumps behind findings (read-only exe copy work/original-client-study/ffxiv_dx11.exe via e2_pe).
# The original s*.asm files were produced by one-off commands; this table reproduces the function-level dumps they rely on.
# Run: work/original-client-study/venv/Scripts/python.exe -I -B work/lane-flight/regen_dumps.py  -> work/lane-flight/regen/*.asm
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lf import *
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regen')
os.makedirs(OUT, exist_ok=True)
TABLE = [  # (name, rva) -- whole function via dfn (pdata bounds)
    ('flight_status_GetFlightAllowedStatus', 0x17222f0),
    ('flight_takeoff_ct616', 0x1722280),
    ('playerstate_SetCanFly', 0x9e46a0),
    ('playerstate_IsAetherCurrentZoneComplete', 0x9e42e0),
    ('move_IsFlying', 0x17066d0),
    ('move_IsDiving', 0x1707270),
    ('dive_status', 0x1721100),
    ('dismount_cond_check', 0xa4dc20),
    ('air_dismountable', 0xa4dfd0),
    ('pillion_RidePillion_ct106', 0xa33430),
    ('pillion_driver_check', 0xa335e0),
    ('pillion_HasExtraSeats', 0xa333a0),
    ('pillion_seat_pending_to_active', 0xa331b0),
    ('pillion_ct108_missing', 0xa332d0),
    ('chara_SetMode', 0x8bfc20),
    ('chara_mode10', 0x892110),
    ('mount_CreateAndSetupMount', 0x866880),
]
for name, rva in TABLE:
    with open(os.path.join(OUT, f'{rva:08x}_{name}.asm'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(dfn(rva)) + '\n')
    print('ok', hex(rva), name)
