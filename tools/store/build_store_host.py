"""Build store-host.exe (OF_STORE_OVERLAY primary overlay) from store-host/Program.cs with Windows' own .NET Framework C# compiler, against
the LOCAL WebView2 package files (Microsoft.Web.WebView2 1.0.4370.26, downloaded and verified by the main line; never downloaded here).
Copies the three third-party DLLs next to the exe (local only, excluded from Git) after checking their SHA-256 against SOURCE.md.
Writes <out>/store-host.build.json (source/output/DLL sha256, compiler line).
Run: python -I -B build_store_host.py [<out-dir>] [--wv2 <third-party/webview2 dir>]
Defaults: out = work/original-client-run/store-host, wv2 = work/lane-store-impl/third-party/webview2"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'store-host' / 'Program.cs'
FW = Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319')
CSC = FW / 'csc.exe'
REPO = Path(__file__).resolve().parents[2]
DLLS = {   # relative path in the package -> SHA-256 recorded in third-party/webview2/SOURCE.md
    'x/lib/net462/Microsoft.Web.WebView2.Core.dll': '43319abb99f77a74cc7e05c987e8e3dc9029bfd95bb2bbb9eef61c4976998313',
    'x/lib/net462/Microsoft.Web.WebView2.WinForms.dll': 'ad7fa76950f997368c17e8cc83cbaa2e75f8f9b4e66ad793ced7db82cb66caec',
    'x/runtimes/win-x64/native/WebView2Loader.dll': '37996d81f0f3a13e93549f74f722fce25d70b00e93e4a470c34b75d7231bfd1d',
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def build(out, wv2):
    out, wv2 = Path(out), Path(wv2)
    for rel, want in DLLS.items():
        got = sha(wv2 / rel)
        if got != want:
            raise SystemExit('hash mismatch %s: %s' % (rel, got))
    out.mkdir(parents=True, exist_ok=True)
    for rel in DLLS:
        shutil.copy2(wv2 / rel, out / Path(rel).name)
    for lic in ('x/LICENSE.txt', 'x/NOTICE.txt'):
        if (wv2 / lic).is_file():
            shutil.copy2(wv2 / lic, out / ('WebView2-' + Path(lic).name))
    exe = out / 'store-host.exe'
    refs = ['System.dll', 'System.Core.dll', 'System.Drawing.dll', 'System.Windows.Forms.dll',
            str(out / 'Microsoft.Web.WebView2.Core.dll'), str(out / 'Microsoft.Web.WebView2.WinForms.dll')]
    cmd = [str(CSC), '/nologo', '/target:winexe', '/optimize+', '/platform:x64', '/langversion:5', '/utf8output', '/codepage:65001',
           '/out:' + str(exe)] + ['/reference:' + r for r in refs] + [str(SRC)]
    run = lambda c: subprocess.run(c, capture_output=True, text=True, encoding='utf-8', errors='replace')
    r = run(cmd)
    if r.returncode != 0 or not exe.is_file():
        raise SystemExit('csc failed:\n' + (r.stdout or '') + (r.stderr or ''))
    ver = ((run([str(CSC), '/help']).stdout or '').splitlines() or ['csc v4.0.30319'])[0].strip()
    info = dict(source=str(SRC), source_sha256=sha(SRC), output=str(exe), output_sha256=sha(exe), size=exe.stat().st_size,
                compiler=str(CSC), compiler_version=ver, warnings=[x for x in (r.stdout or '').splitlines() if 'warning' in x],
                thirdParty={Path(k).name: v for k, v in DLLS.items()},
                thirdPartySource=str(wv2 / 'SOURCE.md'), note='新製 host; WebView2 SDK 1.0.4370.26 (Microsoft, owner-approved 2026-12-08); local only, not in Git')
    (out / 'store-host.build.json').write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding='utf-8')
    return info


if __name__ == '__main__':
    a = sys.argv[1:]
    wv2 = a[a.index('--wv2') + 1] if '--wv2' in a else REPO / 'work' / 'lane-store-impl' / 'third-party' / 'webview2'
    pos = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] != '--wv2')]
    print(json.dumps(build(pos[0] if pos else HERE.parents[1] / 'work' / 'original-client-run' / 'store-host', wv2), ensure_ascii=False, indent=1))
