"""wire-shops FINAL: inserts the 7 HOOKS.md lines into a COPY of the tree (argv[1] = tree root, wire-shops.patch already applied).
Scratch/integrator helper; fails on a missing or duplicate anchor; keeps CRLF/LF. Do not run it on the live tree while the game session runs."""
import sys, os
root = sys.argv[1]
sys.path.insert(0, os.path.join(root, 'work/original-client-run'))
P = 'src/Reimagined.OriginalFront/Program.cs'
HOOKS = [
 (P, '    private QuestHost? questHost;   // events lane: quest log / aetherytes / shops (RunService.Quests.cs), see work/lane-events/PATCH.md', 'after',
  '    private E27ShopsWire? e27Shops;     // E27 wire-shops: buy-back shop check, null unless OF_SHOP_BUYBACK_VALIDATE=1 (E27/E27ShopsWire.cs)'),
 (P, '            questHost = new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true));', 'after',
  '            e27Shops = E27ShopsWire.Attach(project, runs, Op, Say);   // E27 wire-shops (null unless OF_SHOP_BUYBACK_VALIDATE=1)'),
 (P, '            case "quest-op" or "shop-op" or "aetheryte-op":', 'before',
  '            case "shop-op" when e27Shops?.Guard(m) is { } e27ShopAnswer: Emit(e27ShopAnswer); break;   // E27 wire-shops: stale-shop buy-back refusal, else QuestHost below'),
 (P, '        DutyOpeningChecks.Run(a, dir, Check);   // E26-duty (DutyOpeningChecks.cs): sets and restores its own switches', 'after',
  '        E27ShopsChecks.Run(a.ProjectRoot, Check);   // E27 wire-shops (E27/E27ShopsChecks.cs): sets and restores its own switch'),
]
for rel, anchor, where, line in HOOKS:
    p = os.path.join(root, rel)
    t = open(p, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    ls = t.split(nl)
    idx = [i for i, l in enumerate(ls) if l == anchor]
    assert len(idx) == 1, (rel, anchor, len(idx))
    i = idx[0]
    ls.insert(i + 1 if where == 'after' else i, line)
    open(p, 'w', encoding='utf-8', newline='').write(nl.join(ls))
    print('hooked', rel, where, anchor[:50])
import e27_shops_wire as W
p = os.path.join(root, 'work/original-client-run/event_flow.py')
t = open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in t
t2 = W.apply_hooks(t.replace('\r\n', '\n'))
if crlf: t2 = t2.replace('\n', '\r\n')
assert t2 != t
open(p, 'w', encoding='utf-8', newline='').write(t2)
print('front hooks F1-F3', t2.count('e27sh'), 'crlf', crlf)
