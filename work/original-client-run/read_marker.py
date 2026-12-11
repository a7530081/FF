# Read the E5 hit counters (launch_mem.py E5_NO_NET_VERIFY) from a running game process. Read-only access.
# usage: python read_marker.py <pid>
#   A = hits of WinVerifyTrust site 0x1c7044b (Logitech LED SDK DLL check), B = site 0x1f2d432 (NVIDIA NGX loader check).
import ctypes, sys
from ctypes import wintypes as w
MARK_A, MARK_B = 0x2df0f80, 0x2df0f84
pid = int(sys.argv[1])
k = ctypes.WinDLL('kernel32', use_last_error=True); nt = ctypes.WinDLL('ntdll')
class PBI(ctypes.Structure): _fields_ = [('es', ctypes.c_void_p), ('peb', ctypes.c_void_p), ('am', ctypes.c_void_p), ('bp', ctypes.c_void_p), ('upid', ctypes.c_void_p), ('ipid', ctypes.c_void_p)]
k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
nt.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
h = k.OpenProcess(0x0010 | 0x1000, False, pid)   # PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION
if not h: raise ctypes.WinError(ctypes.get_last_error())
try:
    pbi = PBI(); st = nt.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None)
    assert st == 0, hex(st & 0xffffffff)
    buf = ctypes.c_uint64(); n = ctypes.c_size_t()
    assert k.ReadProcessMemory(h, pbi.peb + 0x10, ctypes.byref(buf), 8, ctypes.byref(n)), ctypes.get_last_error()
    base = buf.value; v = (ctypes.c_uint32 * 2)()
    assert k.ReadProcessMemory(h, base + MARK_A, v, 8, ctypes.byref(n)) and n.value == 8, ctypes.get_last_error()
    print('base=0x%x E5 A(0x1c7044b Logitech)=%d B(0x1f2d432 NGX)=%d' % (base, v[0], v[1]))
finally:
    k.CloseHandle(h)
