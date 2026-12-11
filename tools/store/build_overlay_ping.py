"""Build overlay-ping.exe (OF_STORE_OVERLAY) from overlay-ping/Program.cs with Windows' own .NET Framework C# compiler. No package, no
download, no SDK: csc.exe ships with Windows (C:/Windows/Microsoft.NET/Framework64/v4.0.30319). Writes <out>/overlay-ping.exe and
<out>/overlay-ping.build.json (source and output sha256, compiler path and version line).
Run: python -I -B build_overlay_ping.py <out-dir>      (default out: work/original-client-run/overlay-ping)"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'overlay-ping' / 'Program.cs'
CSC = Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    exe = out / 'overlay-ping.exe'
    cmd = [str(CSC), '/nologo', '/target:winexe', '/optimize+', '/platform:anycpu', '/langversion:5', '/out:' + str(exe), str(SRC)]
    run = lambda c: subprocess.run(c, capture_output=True, text=True, encoding='mbcs', errors='replace')
    r = run(cmd)
    if r.returncode != 0 or not exe.is_file():
        raise SystemExit('csc failed:\n' + (r.stdout or '') + (r.stderr or ''))
    ver = ((run([str(CSC), '/help']).stdout or '').splitlines() or ['csc v4.0.30319'])[0].strip()
    info = dict(source=str(SRC), source_sha256=sha(SRC), output=str(exe), output_sha256=sha(exe), size=exe.stat().st_size,
                compiler=str(CSC), compiler_version=ver, note='新製 helper; .NET Framework 4 (part of Windows)')
    (out / 'overlay-ping.build.json').write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding='utf-8')
    return info


if __name__ == '__main__':
    print(json.dumps(build(sys.argv[1] if len(sys.argv) > 1 else HERE.parents[1] / 'work' / 'original-client-run' / 'overlay-ping'),
                     ensure_ascii=False, indent=1))
