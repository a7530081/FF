# E14 task 0 (2026-12-06): in-process egress guard for the game copy. Nothing on disk or in the system is changed:
# the hooks live only in the game process's own memory (its private copy-on-write pages of winhttp/wintrust/cryptnet).
#
# Why: E5 patched the exe's two WinVerifyTrust sites, yet e13-i1 (2026-12-06 20:52) still opened 162.159.142.9:80
# (ocsp.digicert.com) from the game pid at 4 s. The NVIDIA user-mode driver DLLs loaded into the game by d3d11
# (nvldumdx.dll, nvwgf2umx.dll, nvapi64.dll, _nvngx.dll ...) resolve WinVerifyTrust with GetProcAddress (no import entry,
# string only) and their signatures are timestamped by "DigiCert Trusted G4 TimeStamping RSA4096 SHA256 2025 CA1" -
# the same CA the E5 cache entry asked about. Their WinVerifyTrust calls are outside the exe, so the E5 site patches
# cannot reach them. Revocation fetches go crypt32 -> cryptnet (CryptRetrieveObjectByUrlW) -> winhttp (delay import).
#
# Hooks (entry of the exported function in the game process; same function for every caller, also GetProcAddress users):
#   H0 winhttp!WinHttpConnect      log server/port/caller; any server other than 127.0.0.1 / localhost / ::1 is refused
#                                  (returns NULL, last error 12007 ERROR_WINHTTP_NAME_NOT_RESOLVED). No socket is opened.
#   H1 wintrust!WinVerifyTrust     log caller, file, original fdwRevocationChecks / dwProvFlags; force WTD_REVOKE_NONE and
#                                  dwProvFlags |= WTD_REVOCATION_CHECK_NONE|WTD_CACHE_ONLY_URL_RETRIEVAL (0x1010). Signature,
#                                  chain-to-root and signer checks are unchanged (same as the E5 exe-site patch).
#   H2 cryptnet!CryptRetrieveObjectByUrlW  log URL/caller/flags; dwRetrievalFlags |= CRYPT_CACHE_ONLY_RETRIEVAL (2),
#                                  &= ~CRYPT_WIRE_ONLY_RETRIEVAL (4): cached OCSP/CRL/AIA objects still answer, nothing is fetched.
# Install timing: the exe entry point (CRT start, runs after all static imports and TLS callbacks are loaded) is replaced
# by a spin stub. launch_mem.py resumes the process, waits for the stub's flag, loads cryptnet.dll in the game with a
# remote LoadLibraryW (system DLL, same path as Windows would use), writes the hooks, restores the original entry bytes and
# releases the stub. d3d11 loads the NVIDIA driver only at device creation, i.e. after the entry point.
# Logs: 32-entry ring per hook (seq, thread id, return address, args, string, 64 qwords of stack). net_guard_read.py <pid>
# maps them to modules. The block address is stored at exe .data tail 0x2df0f90 (next to the E5 counters).
import ctypes, struct, os
from ctypes import wintypes as w

PTR_RVA = 0x2df0f90          # exe .data page tail (zero, unused; E5 counters are at 0x2df0f80/84)
ENTRY_RVA = 0x1c69130        # AddressOfEntryPoint: sub rsp,28h; call 0x1c69de4; add rsp,28h; jmp 0x1c68f38
ENTRY_ORIG = bytes.fromhex('4883ec28e8ab0c00004883c428')   # 13 bytes, 12 are overwritten
SIZE = 0x4000 + 3 * 0x500 * 256
MAGIC = b'NETGRD01'
ENT = 0x500; NENT = 256      # entry: 0x40 header, 0x80 string, 0x400 stack (128 qwords)
HOOKS = [  # name, dll, export, bytes relocated (whole instructions, >= 12; no rip-relative operands, checked below)
    ('WinHttpConnect', 'winhttp.dll', 'WinHttpConnect', 13),
    ('WinVerifyTrust', 'wintrust.dll', 'WinVerifyTrust', 15),
    ('CryptRetrieveObjectByUrlW', 'cryptnet.dll', 'CryptRetrieveObjectByUrlW', 13),
]
# layout inside the block D
O_SEQ, O_FLAG_A, O_FLAG_B, O_MAGIC, O_CONST = 0x00, 0x08, 0x09, 0x10, 0x40
def o_ctl(h): return 0x100 + h * 0x40      # calls, forced/blocked, ring ptr, function addr
def o_code(h): return 0x1000 + h * 0x400
O_SPIN = 0x1c00
def o_ring(h): return 0x4000 + h * ENT * NENT


class Asm:
    def __init__(s, base): s.base = base; s.items = []; s.labels = {}
    def b(s, hx): s.items.append(bytes.fromhex(hx.replace(' ', ''))); return s
    def raw(s, by): s.items.append(by); return s
    def q(s, v): s.items.append(struct.pack('<Q', v)); return s
    def L(s, name): s.items.append(('L', name)); return s
    def j(s, op, name): s.items.append(('J', op, name)); return s   # short jcc / jmp rel8
    def build(s):
        pos = 0
        for it in s.items:
            if isinstance(it, bytes): pos += len(it)
            elif it[0] == 'L': s.labels[it[1]] = pos
            else: pos += 2
        out = b''
        for it in s.items:
            if isinstance(it, bytes): out += it
            elif it[0] == 'J':
                rel = s.labels[it[2]] - (len(out) + 2); assert -128 <= rel <= 127, it
                out += bytes([it[1], rel & 0xff])
        return out


def hook_stub(h, base, D, reloc, back, force=True):
    a = Asm(base)
    a.b('51 52 4150 4151 56 57 53 4152 4153')                 # push rcx,rdx,r8,r9,rsi,rdi,rbx,r10,r11 -> ret at [rsp+0x48]
    a.b('49ba').q(D + o_ctl(h))                                # mov r10, ctl
    a.b('b801000000 f0490fc102 25ff000000 69c000050000')       # eax=1; lock xadd [r10],rax; and eax,255; imul eax,eax,0x500
    a.b('498b5a10 4801c3')                                     # rbx = [r10+0x10] + rax   (ring entry)
    a.b('49bb').q(D + O_SEQ)                                   # mov r11, &seq
    a.b('b801000000 f0490fc103 488903')                        # [rbx] = global seq
    a.b('658b042548000000 48894308')                           # [rbx+8] = TEB ClientId.UniqueThread
    a.b('488b442448 48894310')                                 # [rbx+0x10] = return address
    a.b('488b442430 48894318')                                 # [rbx+0x18] = r8
    a.b('488b442438 48894320')                                 # [rbx+0x20] = rdx
    a.b('488b442440 48894328')                                 # [rbx+0x28] = rcx
    a.b('48c7433000000000 48c7433800000000')                   # [rbx+0x30] = [rbx+0x38] = 0
    a.b('488d742448 488dbbc0000000')                           # stack copy: up to 128 qwords from the return address,
    a.b('65488b0c2508000000 4829f1 48c1e903 4881f980000000').j(0x76, 'scap')   # never past TEB StackBase (gs:[8])
    a.b('b980000000')
    a.L('scap'); a.b('f348a5')
    a.b('31f6')                                                # rsi = 0 (string source)
    if h == 0:   # WinHttpConnect(hSession, pswzServerName, nServerPort, dwReserved)
        a.b('488b742438')                                      # rsi = rdx (server name)
    elif h == 1:  # WinVerifyTrust(hwnd, pgActionID, pWVTData)
        a.b('4c8b442430 4d85c0').j(0x74, 'spec_end')           # r8 = pWVTData; jz
        a.b('418b00 418b481c 894b30 83f84c').j(0x72, 'noflags')  # eax=cbStruct; [rbx+0x30]=orig revocation; cbStruct<0x4c?
        a.b('418b4848 894b34')                                 # [rbx+0x34] = orig dwProvFlags
        if force:   # E14_GUARD_FORCE_WVT=0 (diagnosis only) logs without changing the caller's flags
            a.b('41c7401c00000000 4181484810100000 f049ff4208')    # fdwRevocationChecks=0; dwProvFlags|=0x1010; lock inc forced
        a.L('noflags')
        a.b('418b4820 894b38 83f901').j(0x74, 'file')           # dwUnionChoice -> [rbx+0x38]; 1 = file
        a.b('83f902').j(0x75, 'spec_end')                       # 2 = catalog
        a.L('file')
        a.b('498b4028 4885c0').j(0x74, 'spec_end')
        a.b('83f902').j(0x75, 'isfile')
        a.b('488b7018 4885f6').j(0x75, 'spec_end')             # catalog: pcwszMemberFilePath, else pcwszMemberTag
        a.b('488b7010').j(0xeb, 'spec_end')
        a.L('isfile')
        a.b('488b7008')                                        # rsi = pFile->pcwszFilePath
    elif h == 2:  # CryptRetrieveObjectByUrlW(pszUrl, pszObjectOid, dwRetrievalFlags, ...)
        a.b('488b742440')                                      # rsi = rcx (URL)
        a.b('8b442430 894330 83c802 83e0fb 89442430')          # orig flags -> [rbx+0x30]; saved r8 |= 2, &= ~4
        a.b('f049ff4208')                                      # lock inc forced
    a.L('spec_end')
    a.b('488d7b40 66c7070000 4885f6').j(0x74, 'sdone')        # string copy, max 63 wchar
    a.b('b93f000000')
    a.L('sloop')
    a.b('668b06 668907 6685c0').j(0x74, 'sdone')
    a.b('4883c602 4883c702 ffc9').j(0x75, 'sloop')
    a.b('66c7070000')
    a.L('sdone')
    if h == 0:   # allow only loopback names
        a.b('488b742438 4885f6').j(0x74, 'block')
        a.b('49bb').q(D + O_CONST)
        a.b('498d3b b914000000 f3a6').j(0x74, 'allow')         # "127.0.0.1"
        a.b('488b742438 498d7b20 b914000000 f3a6').j(0x74, 'allow')   # "localhost"
        a.b('488b742438 498d7b40 b908000000 f3a6').j(0x74, 'allow')   # "::1"
        a.L('block')
        a.b('f049ff4208 c7433001000000')                       # blocked count; entry marked
        a.b('415b 415a 5b 5f 5e 4159 4158 5a 59')
        a.b('65c7042568000000e72e0000 31c0 c3')                # SetLastError(12007); return NULL
        a.L('allow')
    a.b('415b 415a 5b 5f 5e 4159 4158 5a 59')                  # pop r11,r10,rbx,rdi,rsi,r9,r8,rdx,rcx
    a.raw(reloc)
    a.b('ff2500000000').q(back)                                # jmp [rip+0] -> original + len
    return a.build()


def spin_stub(D, entry):
    a = Asm(0)
    a.b('49bb').q(D)                                           # mov r11, D
    a.b('41c6430801')                                          # byte [D+8] = 1 (reached entry)
    a.L('spin'); a.b('f390 41807b0900').j(0x74, 'spin')        # pause; until byte [D+9] != 0
    a.b('48b8').q(entry).b('ffe0')                             # jmp original entry (restored by the launcher)
    return a.build()


def consts():
    return ('127.0.0.1\0'.encode('utf-16le').ljust(0x20, b'\0') + 'localhost\0'.encode('utf-16le').ljust(0x20, b'\0') +
            '::1\0'.encode('utf-16le').ljust(0x20, b'\0'))


_k = ctypes.WinDLL('kernel32', use_last_error=True)
_k.GetProcAddress.restype = ctypes.c_void_p; _k.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
_k.LoadLibraryW.restype = ctypes.c_void_p; _k.LoadLibraryW.argtypes = [w.LPCWSTR]
_k.GetModuleHandleW.restype = ctypes.c_void_p; _k.GetModuleHandleW.argtypes = [w.LPCWSTR]
_k.VirtualAllocEx.restype = ctypes.c_void_p; _k.VirtualAllocEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD, w.DWORD]
_k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
_k.WriteProcessMemory.argtypes = _k.ReadProcessMemory.argtypes
_k.VirtualProtectEx.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, w.DWORD, ctypes.POINTER(w.DWORD)]
_k.CreateRemoteThread.restype = w.HANDLE
_k.CreateRemoteThread.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
_k.FlushInstructionCache.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_size_t]
_k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
_k.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]


def local_fn(dll, fn):
    hm = _k.LoadLibraryW('C:\\Windows\\System32\\' + dll)
    a = _k.GetProcAddress(hm, fn.encode()); assert a, (dll, fn)
    return a


def check_reloc(addr, n):
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
    code = ctypes.string_at(addr, n + 16); pos = 0
    for i in md.disasm(code, addr):
        if pos >= n: break
        assert 'rip' not in i.op_str and i.mnemonic not in ('call', 'jmp') and not i.mnemonic.startswith('j'), (hex(addr), i.mnemonic, i.op_str)
        pos += i.size
    assert pos == n, ('relocation does not end on an instruction boundary', hex(addr), pos, n)
    return code[:n]


def _rd(hp, a, n):
    b = ctypes.create_string_buffer(n); m = ctypes.c_size_t()
    assert _k.ReadProcessMemory(hp, a, b, n, ctypes.byref(m)) and m.value == n, (hex(a), ctypes.get_last_error())
    return b.raw


def _wr(hp, a, data, prot=None):
    m = ctypes.c_size_t(); old = w.DWORD()
    if prot: assert _k.VirtualProtectEx(hp, a, len(data), prot, ctypes.byref(old)), ctypes.get_last_error()
    assert _k.WriteProcessMemory(hp, a, data, len(data), ctypes.byref(m)) and m.value == len(data), (hex(a), ctypes.get_last_error())
    if prot: _k.VirtualProtectEx(hp, a, len(data), old.value, ctypes.byref(old))


def prepare(hp, base):
    """Before resume: allocate the block, write constants and the spin stub, store the block pointer, patch the entry."""
    D = _k.VirtualAllocEx(hp, None, SIZE, 0x3000, 0x40); assert D, ctypes.get_last_error()
    _wr(hp, D + O_MAGIC, MAGIC); _wr(hp, D + O_CONST, consts())
    for h in range(len(HOOKS)): _wr(hp, D + o_ctl(h) + 0x10, struct.pack('<Q', D + o_ring(h)))
    _wr(hp, D + O_SPIN, spin_stub(D, base + ENTRY_RVA))
    assert _rd(hp, base + PTR_RVA, 8) == b'\0' * 8
    _wr(hp, base + PTR_RVA, struct.pack('<Q', D), 0x04)
    assert _rd(hp, base + ENTRY_RVA, 13) == ENTRY_ORIG, _rd(hp, base + ENTRY_RVA, 13).hex()
    _wr(hp, base + ENTRY_RVA, b'\x49\xbb' + struct.pack('<Q', D + O_SPIN) + b'\x41\xff\xe3', 0x40)   # mov r11,imm64; jmp r11 (13 B)
    _k.FlushInstructionCache(hp, None, 0)
    return D


def install(hp, base, D, timeout=60.0):
    """After resume: wait at the entry stub, load cryptnet, hook, restore the entry, release. Returns a summary string."""
    import time
    t0 = time.time()
    while _rd(hp, D + O_FLAG_A, 1) != b'\1':
        code = w.DWORD(); _k.GetExitCodeProcess(hp, ctypes.byref(code))
        assert code.value == 259, 'game exited before its entry point (%d)' % code.value
        assert time.time() - t0 < timeout, 'entry stub not reached'
        time.sleep(0.01)
    t_entry = time.time() - t0
    lla = local_fn('kernel32.dll', 'LoadLibraryW')
    for dll in ('winhttp.dll', 'wintrust.dll', 'cryptnet.dll'):
        path = ('C:\\Windows\\System32\\' + dll + '\0').encode('utf-16le')
        _wr(hp, D + 0x200, path)
        th = _k.CreateRemoteThread(hp, None, 0, lla, D + 0x200, 0, None); assert th, ctypes.get_last_error()
        assert _k.WaitForSingleObject(th, 15000) == 0, 'LoadLibraryW %s timed out' % dll
        _k.CloseHandle(th)
    done = []
    for h, (name, dll, fn, n) in enumerate(HOOKS):
        f = local_fn(dll, fn)                       # system DLLs share their base across processes in one boot
        orig = check_reloc(f, n)
        assert _rd(hp, f, n) == orig, ('remote bytes differ (different base?)', name)
        stub = hook_stub(h, D + o_code(h), D, orig, f + n, force=(h != 1 or os.environ.get('E14_GUARD_FORCE_WVT', '1') == '1'))
        assert len(stub) < 0x400
        _wr(hp, D + o_code(h), stub)
        _wr(hp, D + o_ctl(h) + 0x18, struct.pack('<Q', f))
        site = b'\x48\xb8' + struct.pack('<Q', D + o_code(h)) + b'\xff\xe0'
        _wr(hp, f, site + b'\x90' * (n - len(site)), 0x40)
        done.append('%s@0x%x' % (name, f))
    _wr(hp, base + ENTRY_RVA, ENTRY_ORIG, 0x40)
    _k.FlushInstructionCache(hp, None, 0)
    _wr(hp, D + O_FLAG_B, b'\1')
    return 'net_guard D=0x%x entry reached %.2fs hooks %s' % (D, t_entry, ' '.join(done))


if __name__ == '__main__':   # self-check: disassemble the stubs for a dummy block address
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    D = 0x7ff700000000
    for h, (name, dll, fn, n) in enumerate(HOOKS):
        f = local_fn(dll, fn); orig = check_reloc(f, n)
        s = hook_stub(h, D + o_code(h), D, orig, f + n)
        print('==', name, len(s), 'bytes, relocated', orig.hex())
        for i in md.disasm(s, D + o_code(h)): print('  %x %-28s %s %s' % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
    s = spin_stub(D, 0x140000000 + ENTRY_RVA)
    print('== spin'); [print('  %x %-28s %s %s' % (i.address, i.bytes.hex(), i.mnemonic, i.op_str)) for i in md.disasm(s, D + O_SPIN)]
