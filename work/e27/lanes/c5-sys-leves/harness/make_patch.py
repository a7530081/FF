"""Builds c5-sys-leves-0001.patch (new files only) from stage/. Run: python -I -B -X utf8 make_patch.py"""
import os

LANE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(LANE, 'stage')
FILES = [
    'data/original-client/e27-sys-leves/build_leve_journal.py',
    'data/original-client/e27-sys-leves/check_leve_journal.py',
    'data/original-client/e27-sys-leves/leve-journal.json',
    'data/original-client/e27-sys-leves/register.json',
    'src/Reimagined.OriginalFront/E27/LeveJournal.cs',
    'work/original-client-run/e27_leves_talk.py',
    'work/original-client-run/e27_leves_replay.py',
]
out = []
for rel in FILES:
    with open(os.path.join(STAGE, rel), encoding='utf-8', newline='') as f:
        text = f.read().replace('\r\n', '\n')
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    out.append('diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n' % (rel, rel, rel, len(lines)))
    out.append(''.join('+' + l + '\n' for l in lines))
with open(os.path.join(LANE, 'c5-sys-leves-0001.patch'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(''.join(out))
print('wrote', len(FILES), 'files')
