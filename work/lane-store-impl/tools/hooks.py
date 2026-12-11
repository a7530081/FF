"""Exact edits to EXISTING files (HOOKS.md). Each edit is (anchor, replacement) applied once to a COPY; apply_file refuses when the anchor is
missing or not unique, so a drifted source is noticed instead of patched blindly. The owner of src/ applies the same edits by hand or with
`python -B hooks.py --apply <repo root>` (never run by this lane against the real tree)."""
import sys

STATE_CS = [
    ("    public ClientQuestLog? ClientQuests { get; set; }\n",
     "    public ClientQuestLog? ClientQuests { get; set; }\n"
     "    /// <summary>水晶商城 (改編) unlock lists, mailbox and award keys of the original-client route (ClientStore.cs). Null until first used.</summary>\n"
     "    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n"
     "    public ClientStoreState? ClientStore { get; set; }\n"),
]

PROGRAM_CS = []      # filled below (kept next to the text of HOOKS.md)
DUTYHOST_CS = []


CRLF, LF, BOM = chr(13) + chr(10), chr(10), bytes([0xEF, 0xBB, 0xBF])


def _variants(x):
    lf = x.replace(CRLF, LF)
    return [lf, lf.replace(LF, CRLF)]


def apply_text(text, edits, name='?'):
    """Idempotent: an edit whose replacement is already in the file is skipped (the owner may have merged an earlier drop). Anchors are
    tried with LF and with CRLF line ends (files with mixed line ends exist). Otherwise the anchor must occur exactly once."""
    for anchor, repl in edits:
        if any(r in text for r in _variants(repl)):
            continue
        for a, r in zip(_variants(anchor), _variants(repl)):
            n = text.count(a)
            if n == 1:
                text = text.replace(a, r)
                break
            if n > 1:
                raise SystemExit('%s: anchor found %d times: %r' % (name, n, anchor[:120]))
        else:
            raise SystemExit('%s: anchor found 0 times: %r' % (name, anchor[:120]))
    return text


def apply_file(path, edits):
    with open(path, 'rb') as f:
        data = f.read()
    bom = data.startswith(BOM)
    raw = data[3:].decode('utf-8') if bom else data.decode('utf-8')
    out = apply_text(raw, edits, path)
    with open(path, 'wb') as f:
        f.write((BOM if bom else b'') + out.encode('utf-8'))


try:
    from hooks_program import PROGRAM_CS, DUTYHOST_CS   # noqa: E402,F401
except ImportError:
    pass

if __name__ == '__main__' and '--apply' in sys.argv:
    import os
    root = sys.argv[sys.argv.index('--apply') + 1]
    apply_file(os.path.join(root, 'src', 'Reimagined.Runs', 'State.cs'), STATE_CS)
    apply_file(os.path.join(root, 'src', 'Reimagined.OriginalFront', 'Program.cs'), PROGRAM_CS)
    apply_file(os.path.join(root, 'src', 'Reimagined.OriginalFront', 'DutyHost.cs'), DUTYHOST_CS)
    print('applied')
