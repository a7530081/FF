import os, sys, json
sys.path.insert(0, sys.argv[1])
os.environ.pop('OF_CRAFT', None)
import bridge_front as bf
import e27_crafting_replay as R
cls = [c for c in vars(bf).values() if isinstance(c, type) and hasattr(c, 'r_craft_result')]
assert len(cls) == 1, cls
B = cls[0]
fb = R.FakeBridge()
B.r_craft_result(fb, R.A['complete']); B.r_craft_state(fb, R.A['sync'])
assert fb.unknown == [R.A['complete'], R.A['sync']] and fb.packets == [], 'off dispatch'
os.environ['OF_CRAFT'] = '1'
fb = R.FakeBridge()
B.command(fb, 'craft start 1', 'control')
assert fb.link.sent == [{'type': 'craft-op', 'ctx': 1, 'op': 'start', 'recipeId': 1}], fb.link.sent
B.r_craft_result(fb, dict(R.A['start'], ctx=1))
B.command(fb, 'craft complete', 'control')
B.r_craft_result(fb, dict(R.A['complete'], ctx=2))
assert [n for n, _, _ in fb.packets] == ['UpdateInventorySlot'] * 4, fb.packets
print('HOOKED bridge_front: class %s, off -> r_unknown, on -> command/r_craft_result path OK' % B.__name__)
