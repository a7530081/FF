# E14 task 0: exercise the net_guard hook stubs inside THIS python process (no game, no network I/O).
#  - WinHttpConnect: WinHttpOpen(NO_PROXY) + WinHttpConnect only create handles (no DNS, no socket). A non-loopback name must
#    come back NULL with last error 12007 and blocked=1; 127.0.0.1 / localhost must get a handle.
#  - WinVerifyTrust: input fdwRevocationChecks=1 (WHOLECHAIN), dwProvFlags=0x1000 (cache only, so even an unhooked call stays
#    offline); after the call the struct must read 0 / 0x1010|0x1000 (forced by the hook).
#  - CryptRetrieveObjectByUrlW: a file:// URL with flags 0 (no network either way); the log must show orig flags 0 and the
#    call must have been made cache-only.
import ctypes, struct, sys, os
from ctypes import wintypes as w
sys.path.insert(0, r'D:\Download\remake\work\original-client-run')
import net_guard as G
k = ctypes.WinDLL('kernel32', use_last_error=True)
k.VirtualAlloc.restype = ctypes.c_void_p; k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, w.DWORD, w.DWORD]
k.VirtualProtect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, w.DWORD, ctypes.POINTER(w.DWORD)]
D = k.VirtualAlloc(None, G.SIZE, 0x3000, 0x40)
ctypes.memmove(D + G.O_CONST, G.consts(), len(G.consts()))
for h in range(3): ctypes.memmove(D + G.o_ctl(h) + 0x10, struct.pack('<Q', D + G.o_ring(h)), 8)
for h, (name, dll, fn, n) in enumerate(G.HOOKS):
    f = G.local_fn(dll, fn); orig = G.check_reloc(f, n)
    stub = G.hook_stub(h, D + G.o_code(h), D, orig, f + n)
    ctypes.memmove(D + G.o_code(h), stub, len(stub))
    site = b'\x48\xb8' + struct.pack('<Q', D + G.o_code(h)) + b'\xff\xe0'; site += b'\x90' * (n - len(site))
    old = w.DWORD(); assert k.VirtualProtect(f, n, 0x40, ctypes.byref(old)); ctypes.memmove(f, site, n); k.VirtualProtect(f, n, old.value, ctypes.byref(old))
def ctl(h): return struct.unpack('<4Q', ctypes.string_at(D + G.o_ctl(h), 32))
def ent(h, i):
    e = ctypes.string_at(D + G.o_ring(h) + i * G.ENT, 0xc0)
    return struct.unpack_from('<6Q', e, 0), struct.unpack_from('<3I', e, 0x30), e[0x40:0xc0].decode('utf-16le').split('\0')[0]
ok = True
def check(c, msg):
    global ok; ok &= bool(c); print(('PASS ' if c else 'FAIL ') + msg)

wh = ctypes.WinDLL('winhttp', use_last_error=True)
wh.WinHttpOpen.restype = ctypes.c_void_p; wh.WinHttpOpen.argtypes = [w.LPCWSTR, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD]
wh.WinHttpConnect.restype = ctypes.c_void_p; wh.WinHttpConnect.argtypes = [ctypes.c_void_p, w.LPCWSTR, w.WORD, w.DWORD]
wh.WinHttpCloseHandle.argtypes = [ctypes.c_void_p]
s = wh.WinHttpOpen('netguard-selftest', 1, None, None, 0); assert s
for name, want in [('ocsp.digicert.com', False), ('162.159.142.9', False), ('127.0.0.1', True), ('localhost', True), ('::1', None), ('127.0.0.2', False)]:
    ctypes.set_last_error(0); c = wh.WinHttpConnect(s, name, 80, 0); err = ctypes.get_last_error()
    if want is None:   # passed by the guard; WinHTTP itself wants '[::1]' and answers 12005 (invalid URL) - not a guard block
        check(err != 12007, 'WinHttpConnect %-18s -> %s err=%d (guard passes it; WinHTTP may reject the unbracketed form)' % (name, 'handle' if c else 'NULL', err))
    else:
        check(bool(c) == want and (want or err == 12007), 'WinHttpConnect %-18s -> %s err=%d (want %s)' % (name, 'handle' if c else 'NULL', err, 'handle' if want else 'NULL/12007'))
    if c: wh.WinHttpCloseHandle(c)
wh.WinHttpCloseHandle(s)
calls, blocked, _, _ = ctl(0)
check(calls == 6 and blocked == 3, 'WinHttpConnect calls=%d blocked=%d (want 6 / 3)' % (calls, blocked))
check(ent(0, 0)[2] == 'ocsp.digicert.com' and ent(0, 0)[1][0] == 1 and ent(0, 2)[1][0] == 0, 'ring entries record name and block flag')

class GUID(ctypes.Structure): _fields_ = [('a', w.DWORD), ('b', w.WORD), ('c', w.WORD), ('d', ctypes.c_ubyte * 8)]
V2 = GUID(0xaac56b, 0xcd44, 0x11d0, (ctypes.c_ubyte * 8)(0x8c, 0xc2, 0x00, 0xc0, 0x4f, 0xc2, 0x95, 0xee))
class WFI(ctypes.Structure): _fields_ = [('cb', w.DWORD), ('path', w.LPCWSTR), ('h', w.HANDLE), ('g', ctypes.c_void_p)]
class WTD(ctypes.Structure): _fields_ = [('cb', w.DWORD), ('pol', ctypes.c_void_p), ('sip', ctypes.c_void_p), ('ui', w.DWORD), ('rev', w.DWORD), ('union', w.DWORD), ('pfile', ctypes.POINTER(WFI)), ('state', w.DWORD), ('hstate', w.HANDLE), ('url', w.LPCWSTR), ('prov', w.DWORD), ('uictx', w.DWORD), ('sig', ctypes.c_void_p)]
assert ctypes.sizeof(WTD) == 0x58
fi = WFI(ctypes.sizeof(WFI), r'C:\Windows\System32\winhttp.dll', None, None)
d = WTD(0x58, None, None, 2, 1, 1, ctypes.pointer(fi), 0, None, None, 0x1000, 0, None)
wt = ctypes.WinDLL('wintrust'); wt.WinVerifyTrust.argtypes = [w.HANDLE, ctypes.POINTER(GUID), ctypes.POINTER(WTD)]; wt.WinVerifyTrust.restype = ctypes.c_long
r = wt.WinVerifyTrust(w.HANDLE(-1), ctypes.byref(V2), ctypes.byref(d))
check(d.rev == 0 and d.prov == 0x1010 | 0x1000, 'WinVerifyTrust flags after call rev=%d prov=0x%x (want 0 / 0x1010); result 0x%x' % (d.rev, d.prov, r & 0xffffffff))
e = ent(1, 0); check(e[1][0] == 1 and e[1][1] == 0x1000 and e[2].endswith('winhttp.dll'), 'WinVerifyTrust log orig rev=%d prov=0x%x file=%r' % (e[1][0], e[1][1], e[2]))

cn = ctypes.WinDLL('cryptnet', use_last_error=True)
cn.CryptRetrieveObjectByUrlW.argtypes = [w.LPCWSTR, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
obj = ctypes.c_void_p()
r = cn.CryptRetrieveObjectByUrlW('file:///C:/netguard-selftest-does-not-exist.crl', None, 0, 1000, ctypes.byref(obj), None, None, None, None)
e = ent(2, 0); c2 = ctl(2)
check(not r and c2[0] == 1 and c2[1] == 1 and e[1][0] == 0 and e[2].startswith('file:///'), 'CryptRetrieveObjectByUrlW logged orig flags 0x%x, forced=%d, result %d err=%d' % (e[1][0], c2[1], r, ctypes.get_last_error()))
print('ALL PASS' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
