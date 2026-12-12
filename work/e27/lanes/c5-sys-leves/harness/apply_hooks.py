"""Scratch-only: inserts the HOOKS.md lines into a COPY of the tree (argv[1] = tree root). Never run on the main tree.
Each hook = (file, anchor that must occur exactly once, 'after'|'before', inserted line)."""
import os
import sys

HOOKS = [
    ('work/original-client-run/event_flow.py', '# ---------------------------------------------------------------- constants', 'before',
     'import e27_leves_talk as e27lv   # noqa: E402  (E27 c5-sys-leves: levemete talk note only when OF_E27_LEVES=1; packets unchanged)'),
    ('work/original-client-run/event_flow.py',
     "            step.notes.append('%s handler %#x: scene numbers are not traced, started and finished without a scene' % (kind, handler))", 'before',
     "            if e27lv.on() and kind == 'GuildleveAssignment': step.notes.append(e27lv.talk_note(handler, base))   # E27 c5-sys-leves"),
]


def main(root):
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
        j = text.index(nl, i + len(a)) + len(nl) if where == 'after' else text.rfind(nl, 0, i) + len(nl)
        text = text[:j] + line + nl + text[j:]
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print('hooked', rel, where, anchor[:50])


if __name__ == '__main__':
    main(sys.argv[1])
