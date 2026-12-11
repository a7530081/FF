"""Apply the catalog-sync patch to an isolated Codex clone, preserving pre-apply CRLF files."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def git(root, *args, check=True):
    return subprocess.run(['git', '-C', str(root), *args], capture_output=True, check=check)


def crlf(data):
    return b'\r\n' in data and b'\r' not in data.replace(b'\r\n', b'') and b'\n' not in data.replace(b'\r\n', b'')


def digest(data):
    return hashlib.sha256(data).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    layer = Path(__file__).resolve().parent
    patch = layer / '07b-catalog-sync.patch'
    if not root.is_relative_to(layer.parents[2]) or not (root / '.git').is_dir():
        parser.error('requires an independent clone inside work/codex')
    indexed = git(root, 'diff', '--quiet', check=False)
    if indexed.returncode:
        parser.error('unstaged source changes present; stage the 05 through 08 prerequisites only in the isolated clone first')
    paths = [line.split(' b/', 1)[1] for line in patch.read_text(encoding='utf8').splitlines() if line.startswith('diff --git a/')]
    before = {p: (root / p).read_bytes() for p in paths}
    flags = ['--whitespace=error']
    plain = git(root, 'apply', '--check', *flags, str(patch), check=False)
    if plain.returncode:
        flags.append('--ignore-whitespace')
        git(root, 'apply', '--check', *flags, str(patch))
    git(root, 'apply', *flags, str(patch))
    normalized = {}
    for p, prior in before.items():
        path = root / p
        after = path.read_bytes()
        lf = after.replace(b'\r\n', b'\n')
        if crlf(prior):
            if b'\r' in lf:
                raise ValueError('unexpected CR: ' + p)
            fixed = lf.replace(b'\n', b'\r\n')
            if after != fixed:
                path.write_bytes(fixed)
        checked = path.read_bytes()
        if lf != checked.replace(b'\r\n', b'\n') or prior.startswith(b'\xef\xbb\xbf') != checked.startswith(b'\xef\xbb\xbf'):
            raise ValueError('BOM or content drift: ' + p)
        normalized[p] = {'was_crlf': crlf(prior), 'after_crlf': crlf(checked), 'lf_sha256': digest(lf)}
    print(json.dumps({'plain_check': plain.returncode, 'apply_flags': flags, 'paths': normalized,
                      'ls_files_eol': git(root, 'ls-files', '--eol', '--', *paths).stdout.decode().splitlines()}, indent=2))
