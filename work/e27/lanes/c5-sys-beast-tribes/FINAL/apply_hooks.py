"""Scratch-only: inserts the HOOKS.md lines into a COPY of the tree (argv[1] = tree root) to prove they compile. Never run on the main tree.
Each hook = (file, anchor text that must occur exactly once, 'after' | 'before', line to insert)."""
import sys
from pathlib import Path

P, F = 'src/Reimagined.OriginalFront/Program.cs', 'work/original-client-run/bridge_front.py'
HOOKS = [
    (P, '    private RoomWarpHost? roomWarps;', 'after',
     '    private E27.BeastTribeHost? e27Tribes;   // E27 c5-sys-beast-tribes (OF_TRIBE=1 only): 友好部族 ledger, work/e27/lanes/c5-sys-beast-tribes/HOOKS.md'),
    (P, '            questHost = new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true));', 'after',
     '            e27Tribes = E27.BeastTribeHost.Attach(project, Say);   // E27 c5-sys-beast-tribes: null unless OF_TRIBE=1'),
    (P, 'if ((questHost is not null ? questHost.Handle(m) : QuestHost.NotAttached(m)) is { } questAnswer)', 'before',
     '                if (type == "quest-op" && e27Tribes?.BeforeAccept(m, DateTimeOffset.UtcNow) is { } tribeRefused) { Emit(tribeRefused); break; }   // E27 c5-sys-beast-tribes: allowance / rank refusal'),
    (P, '                    Emit(questAnswer);', 'after',
     '                    if (type == "quest-op" && e27Tribes?.AfterQuest(m, questAnswer, DateTimeOffset.UtcNow) is { } tribeResult) Emit(tribeResult);   // E27 c5-sys-beast-tribes: ledger after the quest host'),
    (P, '        TrialMoveChecks.Run(a, dir, Check);', 'after',
     '        E27.BeastTribeChecks.Run(a.ProjectRoot, Check);   // E27 c5-sys-beast-tribes (E27/BeastTribeHost.cs): replays e27_beast_tribes_replay.json; sets and restores OF_TRIBE'),
    (F, '    rwp = None', 'after',
     "try:   # E27 c5-sys-beast-tribes: tribe-result log (OF_TRIBE=1, default off); every use below tests btf.on() first\n"
     "    import e27_beast_tribes_front as btf\n"
     "except ImportError:   # pragma: no cover\n"
     "    btf = None"),
    (F, "            self.L('RULES %s' % m.get('text')); return", 'after',
     "        if t == 'tribe-result' and btf is not None and btf.on(): btf.on_host(self, m); return   # E27 c5-sys-beast-tribes: log only (display OPEN)"),
]


def main(root):
    root = Path(root)
    for rel, anchor, where, line in HOOKS:
        path = root / rel
        text = path.read_text('utf-8')
        lines = text.split('\n')
        hits = [i for i, l in enumerate(lines) if anchor in l]
        if len(hits) != 1:
            raise SystemExit(f'{rel}: anchor found {len(hits)} times: {anchor!r}')
        i = hits[0] + (1 if where == 'after' else 0)
        lines[i:i] = line.split('\n')
        path.write_text('\n'.join(lines), 'utf-8', newline='')
        print(f'{rel}: hook at line {i + 1}')


if __name__ == '__main__':
    main(sys.argv[1])
