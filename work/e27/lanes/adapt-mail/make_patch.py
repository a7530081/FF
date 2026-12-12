"""Build adapt-mail.patch (new files only) from a staging tree. Usage:
  python -I -B -X utf8 make_patch.py <staging-tree-root> <out.patch>
The staging tree mirrors repo paths; every file listed in FILES must exist there and must NOT exist in the repo."""
import sys
from pathlib import Path

FILES = [
    'src/Reimagined.Runs/ClientMail.cs',
    'src/Reimagined.Runs/RunService.Mail.cs',
    'src/Reimagined.OriginalFront/MailHost.cs',
    'tests/Reimagined.AdaptMail.Checks/Reimagined.AdaptMail.Checks.csproj',
    'tests/Reimagined.AdaptMail.Checks/Program.cs',
    'tests/Reimagined.AdaptMail.Checks/replay.jsonl',
    'work/original-client-run/adapt_mail.py',
    'work/original-client-run/test_adapt_mail.py',
    'work/original-client-run/fixtures/adapt-mail-replay.json',
]


def main(src, out):
    src = Path(src); parts = []
    for rel in FILES:
        text = (src / rel).read_bytes().decode('utf-8').replace('\r\n', '\n')
        lines = text.split('\n')
        tail_nl = text.endswith('\n')
        if tail_nl:
            lines = lines[:-1]
        body = ''.join('+' + l + '\n' for l in lines)
        if not tail_nl:
            body += '\\ No newline at end of file\n'
        parts.append(f'diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n{body}')
    Path(out).write_bytes(''.join(parts).encode('utf-8'))
    print(f'{len(FILES)} files -> {out}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
