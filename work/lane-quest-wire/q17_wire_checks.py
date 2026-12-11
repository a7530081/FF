# Re-runnable consolidation of the inline analyses behind: CT 830 arming chain, op 247 sender,
# UpdateClassInfo 126 handler, ModelEquip 420 ClassJob write, 419 quest-complete handler,
# hand-over/trade op 760 senders, AC case bodies that call the event refresh 0xb69f70.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _q import *
from _lf import _seg
DUMPS = {
    'ct830_send_b6c9f2.asm': (0xb6c9d8, 0x70),
    'b69f70_event_dirty.asm': (0xb69f70, 0x45),
    'b67a00_inventory_dirty.asm': (0xb67a00, 0x2d),
    'ac_cases_b69f70.asm': (0xa7c0a7, 0x160),
    'ac903_case.asm': (0xa7d7b3, 0x2f),
    'a71110_op247.asm': (0xa71110, 0x140),
    'e8eae0_op247_caller.asm': (0xe8eae0, 0x1a0),
    'a724f0_updateclassinfo.asm': (0xa724f0, 0xee),
    'a73070_modelequip.asm': (0xa73070, 0x36),
    '86b030_equip_classjob.asm': (0x86b034, 0x50),
    '85a040_set_classjob.asm': (0x85a040, 0x1d),
    'a8c220_419_questcomplete.asm': (0xa8c220, 0x130),
    'a6f960_op760.asm': (0xa6f960, 0x8a),
    '83b6c0_trade_state4.asm': (0x83b6c0, 0xb0),
    'b138e0_trade_ui.asm': (0xb138e0, 0xe0),
    'b72dd0_event_refresh.asm': (0xb72dd0, 0x200),
}
for name, (a, n) in DUMPS.items():
    save(name, dfunc(a, n) + '\n')
lines = []
r = callers_many([0xb69f70, 0xb67a00, 0xa6f960, 0xa71110, 0xe8eae0])
for k, v in sorted(r.items()):
    for a, kind in v:
        f = func_of(a)
        # value of ecx/edx just before the call
        prev = [f'{i.mnemonic} {i.op_str}' for i in dis(a - 0x28, 0x28) if i.op_str.split(',')[0] in ('ecx', 'edx')]
        lines.append(f'{k:x} <- {a:x} ({kind}) fn {f[0] if f else 0:x} last-args {prev[-2:]}')
save('q17_callers.txt', '\n'.join(lines) + '\n')
print('\n'.join(lines))
