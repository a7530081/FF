# Read the E14 net_guard logs (net_guard.py) from a running game process. Read-only access.
# usage: python -B net_guard_read.py <pid> [detail file]
# Prints one summary line (calls / forced / blocked per hook, distinct strings and calling modules); with a detail file,
# appends every ring entry with its caller and the stack values that fall into non-Windows modules (exe, NVIDIA, ...).
import ctypes, struct, sys, os
from ctypes import wintypes as w
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net_guard as G

pid = int(sys.argv[1]); detail = sys.argv[2] if len(sys.argv) > 2 else None
k = ctypes.WinDLL('kernel32', use_last_error=True); nt = ctypes.WinDLL('ntdll'); ps = ctypes.WinDLL('psapi')
class PBI(ctypes.Structure): _fields_ = [('es', ctypes.c_void_p), ('peb', ctypes.c_void_p), ('am', ctypes.c_void_p), ('bp', ctypes.c_void_p), ('upid', ctypes.c_void_p), ('ipid', ctypes.c_void_p)]
class MI(ctypes.Structure): _fields_ = [('base', ctypes.c_void_p), ('size', w.DWORD), ('entry', ctypes.c_void_p)]
k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
nt.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
ps.EnumProcessModulesEx.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD), w.DWORD]
ps.GetModuleBaseNameW.argtypes = [w.HANDLE, ctypes.c_void_p, w.LPWSTR, w.DWORD]
ps.GetModuleInformation.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.POINTER(MI), w.DWORD]
h = k.OpenProcess(0x0010 | 0x0400, False, pid)   # PROCESS_VM_READ | PROCESS_QUERY_INFORMATION
if not h: raise ctypes.WinError(ctypes.get_last_error())

def rd(a, n):
    b = ctypes.create_string_buffer(n); m = ctypes.c_size_t()
    assert k.ReadProcessMemory(h, a, b, n, ctypes.byref(m)) and m.value == n, (hex(a), ctypes.get_last_error())
    return b.raw

try:
    pbi = PBI(); assert nt.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None) == 0
    base = struct.unpack('<Q', rd(pbi.peb + 0x10, 8))[0]
    D = struct.unpack('<Q', rd(base + G.PTR_RVA, 8))[0]
    if not D: print('net_guard: not installed'); sys.exit(0)
    assert rd(D + G.O_MAGIC, 8) == G.MAGIC
    arr = (ctypes.c_void_p * 1024)(); need = w.DWORD()
    ps.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(need), 3)
    mods = []
    for i in range(need.value // 8):
        nm = ctypes.create_unicode_buffer(260); ps.GetModuleBaseNameW(h, arr[i], nm, 260)
        mi = MI(); ps.GetModuleInformation(h, arr[i], ctypes.byref(mi), ctypes.sizeof(mi)); mods.append((mi.base, mi.size, nm.value))
    def where(a):
        for b, s, n in mods:
            if b <= a < b + s: return '%s+0x%x' % (n, a - b)
        return None
    WIN = ('ntdll', 'kernel', 'wintrust', 'crypt', 'winhttp', 'ucrtbase', 'msvcp', 'vcruntime', 'combase', 'rpcrt4', 'sechost', 'advapi', 'bcrypt', 'msasn1', 'gdi32', 'win32u', 'user32', 'dxgi', 'd3d11', 'shell32', 'wldp')
    summ = []; lines = []
    ents = []
    for hk, (name, dll, fn, n) in enumerate(G.HOOKS):
        calls, forced, ring, fa = struct.unpack('<4Q', rd(D + G.o_ctl(hk), 32))
        summ.append('%s calls=%d %s=%d' % (name, calls, 'blocked' if hk == 0 else 'forced', forced))
        for i in range(min(calls, G.NENT)):
            e = rd(ring + i * G.ENT, G.ENT)
            seq, tid, ret, a8, a2, a1 = struct.unpack_from('<6Q', e, 0); x0, x1, x2 = struct.unpack_from('<3I', e, 0x30)
            s = e[0x40:0xc0].decode('utf-16le', 'replace').split('\0')[0]
            stack = struct.unpack_from('<128Q', e, 0xc0)
            ents.append((seq, name, tid, ret, a8, x0, x1, x2, s, stack))
    ents.sort()
    callers = {}
    for seq, name, tid, ret, a8, x0, x1, x2, s, stack in ents:
        ext = []
        for v in stack[1:]:
            wh = where(v)
            if wh and not any(wh.lower().startswith(p) for p in WIN) and wh not in ext: ext.append(wh)
        own = [x.split('+')[0] for x in ext]
        key = '%s<-%s' % (name, (where(ret) or hex(ret)).split('+')[0] + ('/' + ','.join(dict.fromkeys(own)) if own else ''))
        callers[key] = callers.get(key, 0) + 1
        if name == 'WinHttpConnect': extra = 'port=%d blocked=%d' % (a8 & 0xffff, x0)
        elif name == 'WinVerifyTrust': extra = 'origRevocation=%d origProvFlags=0x%x union=%d' % (x0, x1, x2)
        else: extra = 'origFlags=0x%x' % x0
        lines.append('seq=%d %s tid=%d ret=%s %s str=%r stack-non-windows=%s' % (seq, name, tid, where(ret) or hex(ret), extra, s, ext[:12]))
    wire = sum(1 for e in ents if e[1] == 'CryptRetrieveObjectByUrlW' and not e[5] & 2)
    wvt_open = sum(1 for e in ents if e[1] == 'WinVerifyTrust' and not e[6] & 0x1000 and not e[6] & 0x10)
    summ.append('url-retrievals-without-cache-only-bit=%d wvt-calls-without-cache-only-or-no-revocation=%d (of logged)' % (wire, wvt_open))
    urls = sorted(set(s.split('/')[2] if s.startswith('http') and s.count('/') >= 2 else s[:60] for _, nm, *_r in ents if nm != 'WinVerifyTrust' for s in [_r[-2]]))
    print('net_guard D=0x%x %s | callers %s | hosts/urls %s' % (D, '; '.join(summ), callers, urls))
    if detail:
        with open(detail, 'a', encoding='utf-8') as f:
            f.write('== pid %d D=0x%x %s\n' % (pid, D, '; '.join(summ)))
            for l in lines: f.write(l + '\n')
finally:
    k.CloseHandle(h)
