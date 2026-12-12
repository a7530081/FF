"""Scratch-only (2026-12-12 FINAL): inserts the FINAL/HOOKS.md H1-H4 / P1-P3 lines into a COPY of the tree (argv[1] = tree root).
Never run on the main tree. Each hook = (file, anchor that must occur exactly once, 'after' | 'before', lines)."""
import os, sys

PROG = 'src/Reimagined.OriginalFront/Program.cs'
BF = 'work/original-client-run/bridge_front.py'
HOOKS = [
    (PROG, '    private StoreHost? storeHost;', 'after',
     ['    private E27.GatheringWireHost? gatherHost;   // E27 wire-gathering (work/e27/lanes/wire-gathering): only with OF_GATHER=1']),
    (PROG, 'if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange', 'before',
     ['        gatherHost = E27.GatheringWireHost.TryAttach(runs, Op, Say, () => territory, () => Career().SelectedJobId, project);   // E27 wire-gathering (null unless OF_GATHER=1)']),
    (PROG, '            case "inv-sync":', 'before',
     ['            case E27.GatheringWireHost.MessageType: Emit(E27.GatheringWireHost.Handle(gatherHost, m)); break;   // E27 wire-gathering (refused gathering-disabled when off)']),
    (PROG, '        TrialMoveChecks.Run(a, dir, Check);', 'after',
     ['        E27.GatheringWireChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-gathering (own save, switches passed in, never from the shell)']),
    (BF, 'try:   # E26-ranges: indoor room doors (OF_ROOM_WARP=1', 'before',
     ['try:   # E27 wire-gathering (HOOKS.md P1): inert unless OF_GATHER=1 and OF_GATHER_HANDLER_TYPE are set; the front runs without it',
      '    import e27_gathering_wire as e27g',
      'except ImportError:   # pragma: no cover',
      '    e27g = None']),
    (BF, '        self._events_client(op, p)         # events lane: Talk 766', 'before',
     ['        if e27g is not None and e27g.bridge_client(self, op, p): return   # E27 wire-gathering (HOOKS.md P2): False unless OF_GATHER=1 + OF_GATHER_HANDLER_TYPE']),
    (BF, '    def r_inv_loot(self, m):', 'before',
     ['    r_gather_result = lambda self, m: e27g.bridge_host(self, m) if e27g is not None else self.r_unknown(m)   # E27 wire-gathering (HOOKS.md P3): the rules host gather-result']),
]


def main(root):
    for rel, anchor, where, lines in HOOKS:
        p = os.path.join(root, rel)
        with open(p, encoding='utf-8', newline='') as f:
            text = f.read()
        nl = '\r\n' if '\r\n' in text else '\n'
        n = text.count(anchor)
        if n != 1:
            raise SystemExit('anchor count %d in %s: %r' % (n, rel, anchor))
        i = text.index(anchor)
        if where == 'after':
            j = text.index(nl, i + len(anchor)) + len(nl)
        else:
            j = text.rfind(nl, 0, i) + len(nl)
        text = text[:j] + nl.join(lines) + nl + text[j:]
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print('hooked', rel, where, anchor.strip()[:50])


if __name__ == '__main__':
    main(sys.argv[1])
