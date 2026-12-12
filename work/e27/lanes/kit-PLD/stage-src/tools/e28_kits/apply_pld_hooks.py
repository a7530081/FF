"""E28 kit-PLD: inserts the five hook lines into the existing sources. Idempotent. Usage: python -I -B -X utf8 apply_pld_hooks.py <repo root>
Line endings are preserved (the file's own CRLF or LF)."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
edits = [
    ('src/Reimagined.Combat/Planning.cs',
     '    private static bool NaturallyInstant(ActorState actor, AbilityDefinition ability) =>',
     '    private bool NaturallyInstant(ActorState actor, AbilityDefinition ability) =>'),   # E28 kit-PLD hook 1a: needs the tick
    ('src/Reimagined.Combat/Planning.cs',
     '        Gameplay.Number(ability, "instantAtPermanentLevel", 101) <= actor.PermanentLevel;',
     '        Gameplay.Number(ability, "instantAtPermanentLevel", 101) <= actor.PermanentLevel || PaladinKit.InstantWithStatus(actor, ability, Tick);   // E28 kit-PLD hook 1b'),
    ('src/Reimagined.Combat/Casting.cs',
     '        var cost = Gameplay.Number(ability, "manaCost", 0);',
     '        var cost = Gameplay.Number(ability, "manaCost", 0);\n        cost = PaladinKit.ManaCostAt(actor, ability, cost);   // E28 kit-PLD hook 2'),
    ('src/Reimagined.Combat/Casting.cs',
     '        potency += Gameplay.Number(ability, "potencyPerRank") * (actor.Abilities.GetValueOrDefault(ability.Id, 1) - 1);',
     '        potency += Gameplay.Number(ability, "potencyPerRank") * (actor.Abilities.GetValueOrDefault(ability.Id, 1) - 1);\n        var pldStatus = PldStatusSnapshot(actor, ability); potency = PaladinKit.StatusPotency(actor, ability, potency, Tick);   // E28 kit-PLD hook 3'),
    ('src/Reimagined.Combat/Casting.cs',
     '        AfterAttackResolved(actor, ability, enemy, cast.Id);',
     '        AfterAttackResolved(actor, ability, enemy, cast.Id);\n        PldAfterResolve(actor, ability, comboMet, cast.Id, pldStatus);   // E28 kit-PLD hook 4'),
    ('src/Reimagined.Runs/RunService.cs',
     '        return (ability.RequiredQuestId == 0 || quests.Contains(ability.RequiredQuestId)) && ability.MinPermanentLevel <= level &&',
     '        return (ability.RequiredQuestId == 0 || quests.Contains(ability.RequiredQuestId)) && ability.MinPermanentLevel <= level && !SupersededAbilities.IsSuperseded(ability, level) &&   // E28 kit-PLD hook 5'),
]
for rel, old, new in edits:
    p = root / rel
    raw = p.read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    text = raw.replace('\r\n', '\n')
    if new in text:
        print('already', rel, new.split('\n')[0][:60])
        continue
    if text.count(old) != 1:
        sys.exit('E28 hook: %s: expected exactly one site, found %d: %s' % (rel, text.count(old), old.strip()[:70]))
    text = text.replace(old, new)
    p.write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))
    print('hooked', rel, new.split('\n')[-1].strip()[:70])
