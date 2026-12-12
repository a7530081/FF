"""Scratch-only: inserts the HOOKS.md lines into a COPY of the tree (argv[1] = tree root) to prove they compile. Never run on the main tree.
Each hook = (file, anchor text that must occur exactly once, line inserted AFTER the anchor's line, or BEFORE when the flag is 'before')."""
import sys

HOOKS = [
    ('src/Reimagined.OriginalFront/Program.cs', 'private TravelHost? travelHost;', 'after',
     '    private E27.TeleportWire? e27Teleport;   // E27 wire-teleport (OF_E27_TELEPORT=1 only): aethernet source-territory guard, work/e27/lanes/wire-teleport/HOOKS.md'),
    ('src/Reimagined.OriginalFront/Program.cs', 'openingOn ? t => territories.Maps.TryGetValue(t, out var om) && om.Kind == "opening" : null);', 'after',
     '            e27Teleport = E27.TeleportWire.Attach(travelCatalog, Console.WriteLine);   // E27 wire-teleport: null unless OF_E27_TELEPORT=1'),
    ('src/Reimagined.OriginalFront/Program.cs', 'if (travelHost is null) { Emit(TravelHost.NotAttached(m)); break; }', 'after',
     '                if (e27Teleport?.Before(m, territory) is { } e27Refused) { Emit(e27Refused); Console.WriteLine($"TRAVEL {type} {(string?)m["op"]} -> {JsonSerializer.Serialize(e27Refused, json)} (E27 wire-teleport guard)"); break; }'),
    ('work/original-client-run/bridge_front.py', '    tfl = tpk = None', 'after',
     'import e27_teleport_wire as e27tp   # noqa: E402  (E27 wire-teleport: every hook tests e27tp.on() = OF_E27_TELEPORT=1 first)'),
    ('work/original-client-run/bridge_front.py', "            if meta.get('reply'):\n                self._tsteps(tfl.teleport_reply_steps(m, meta.get('aeth', 0)), 'teleport-query reply (ACS 203)')", 'before',
     "            if meta.get('reply') and not meta.get('testaid') and e27tp.on(): self._tsteps(e27tp.teleport_reply_steps(m, meta.get('aeth', 0)), 'teleport-query reply (ACS 203, E27 code guard)'); return"),
    ('work/original-client-run/event_flow.py', '# ---------------------------------------------------------------- constants\nINVALID = ep.INVALID_ACTOR', 'before',
     'import e27_teleport_wire as e27tp   # noqa: E402  (E27 wire-teleport: aethernet_note only when OF_E27_TELEPORT=1)'),
    ('work/original-client-run/event_flow.py', "            step.travel.append({'op': 'aethernet', 'from': aid, 'to': int(params[1])})", 'after',
     "            if e27tp.on(): step.notes.append(e27tp.aethernet_note(self, aid, int(params[1])))"),
]


def main(root):
    import os
    for rel, anchor, where, line in HOOKS:
        p = os.path.join(root, rel)
        with open(p, encoding='utf-8', newline='') as f:
            text = f.read()
        nl = '\r\n' if '\r\n' in text else '\n'
        a = anchor.replace('\n', nl)
        n = text.count(a)
        if n != 1:
            raise SystemExit('anchor count %d in %s: %r' % (n, rel, anchor[:60]))
        i = text.index(a)
        if where == 'after':
            j = text.index(nl, i + len(a)) + len(nl)
        else:
            j = text.rfind(nl, 0, i) + len(nl)
        text = text[:j] + line + nl + text[j:]
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print('hooked', rel, where, anchor[:50].replace('\n', ' '))


if __name__ == '__main__':
    main(sys.argv[1])
