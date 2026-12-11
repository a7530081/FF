# Start the UNMODIFIED exe copy suspended, overwrite external host strings in memory with 127.0.0.1, resume.
import ctypes,sys,struct,pefile
from ctypes import wintypes as w
exe,args,cwd=sys.argv[1],sys.argv[2],sys.argv[3]
raw=open(exe,'rb').read(); pe=pefile.PE(data=raw,fast_load=True)
hosts=['neolobby%02d.ffxiv.com'%i for i in list(range(1,13))+[98]]+['config-dl.ffxiv.com','dctravel.ffxiv.com','frontier.ffxiv.com']
patches=[]
for h in hosts:
    u=h.encode('utf-16le'); r='127.0.0.1'.encode('utf-16le'); r+=b'\0'*(len(u)-len(r)); i=raw.find(u)
    while i>=0: patches.append((pe.get_rva_from_offset(i),r)); i=raw.find(u,i+1)
a=b'companion-stg-config-upload.staging.finalfantasyxiv.com'; i=raw.find(a)
while i>=0: patches.append((pe.get_rva_from_offset(i),b'127.0.0.1'+b'/'*(len(a)-9))); i=raw.find(a,i+1)
k=ctypes.WinDLL('kernel32',use_last_error=True); nt=ctypes.WinDLL('ntdll')
class SI(ctypes.Structure): _fields_=[('cb',w.DWORD),('r',w.LPWSTR),('d',w.LPWSTR),('t',w.LPWSTR),('x',w.DWORD),('y',w.DWORD),('xs',w.DWORD),('ys',w.DWORD),('xc',w.DWORD),('yc',w.DWORD),('fa',w.DWORD),('fl',w.DWORD),('sw',w.WORD),('cr',w.WORD),('lr',ctypes.c_void_p),('i',w.HANDLE),('o',w.HANDLE),('e',w.HANDLE)]
class PI(ctypes.Structure): _fields_=[('hp',w.HANDLE),('ht',w.HANDLE),('pid',w.DWORD),('tid',w.DWORD)]
class PBI(ctypes.Structure): _fields_=[('es',ctypes.c_void_p),('peb',ctypes.c_void_p),('am',ctypes.c_void_p),('bp',ctypes.c_void_p),('upid',ctypes.c_void_p),('ipid',ctypes.c_void_p)]
si=SI(); si.cb=ctypes.sizeof(si); pi=PI()
cmd=ctypes.create_unicode_buffer('"%s" %s'%(exe,args))
k.CreateProcessW.argtypes=[w.LPCWSTR,w.LPWSTR,ctypes.c_void_p,ctypes.c_void_p,w.BOOL,w.DWORD,ctypes.c_void_p,w.LPCWSTR,ctypes.POINTER(SI),ctypes.POINTER(PI)]
if not k.CreateProcessW(exe,cmd,None,None,False,0x4,None,cwd,ctypes.byref(si),ctypes.byref(pi)): raise ctypes.WinError(ctypes.get_last_error())
try:
    pbi=PBI(); nt.NtQueryInformationProcess(w.HANDLE(pi.hp),0,ctypes.byref(pbi),ctypes.sizeof(pbi),None)
    buf=ctypes.c_uint64(); n=ctypes.c_size_t()
    k.ReadProcessMemory.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
    k.WriteProcessMemory.argtypes=k.ReadProcessMemory.argtypes
    k.VirtualProtectEx.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_size_t,w.DWORD,ctypes.POINTER(w.DWORD)]
    assert k.ReadProcessMemory(pi.hp,pbi.peb+0x10,ctypes.byref(buf),8,ctypes.byref(n))
    base=buf.value; ok=0
    for rva,data in patches:
        old=w.DWORD(); assert k.VirtualProtectEx(pi.hp,base+rva,len(data),0x04,ctypes.byref(old))
        assert k.WriteProcessMemory(pi.hp,base+rva,data,len(data),ctypes.byref(n)) and n.value==len(data)
        chk=ctypes.create_string_buffer(len(data)); assert k.ReadProcessMemory(pi.hp,base+rva,chk,len(data),ctypes.byref(n)) and chk.raw==data
        k.VirtualProtectEx(pi.hp,base+rva,len(data),old.value,ctypes.byref(old)); ok+=1
    assert ok==len(patches)==18,(ok,len(patches))
    # experiment (2026-12-06): the lobby slot byte [obj+0x1188] is 0 when "start game" runs without the
    # launcher's data-centre choice, and fn 0x1bc5610 aborts unless the slot is 1..13. Force slot 1 at both reads.
    import os
    if os.environ.get('E1_FORCE_SLOT','1')=='1':
        for rva,orig,new in [(0x4a7e74,'440fb68e88110000','41b90100000066 90'),(0x4a7957,'450fb68a88110000','41b90100000066 90')]:
            orig=bytes.fromhex(orig); new=bytes.fromhex(new.replace(' ',''))
            chk=ctypes.create_string_buffer(8); assert k.ReadProcessMemory(pi.hp,base+rva,chk,8,ctypes.byref(n)) and chk.raw==orig,(hex(rva),chk.raw.hex())
            old=w.DWORD(); assert k.VirtualProtectEx(pi.hp,base+rva,8,0x40,ctypes.byref(old))
            assert k.WriteProcessMemory(pi.hp,base+rva,new,8,ctypes.byref(n)) and n.value==8
            k.VirtualProtectEx(pi.hp,base+rva,8,old.value,ctypes.byref(old))
        k.FlushInstructionCache.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_size_t]; k.FlushInstructionCache(pi.hp,None,0)
    # stage C (2026-12-06): client->server Oodle off. Both bundle senders (0x1bed860, class with parser 0x1be8xxx; 0x1c33900,
    # class with parser 0x1c326xx) only compress when their 2nd argument (compressor provider) is non-null:
    #   test rdx,rdx ; je <skip>   -> the skip path leaves bundle byte +0x21 = 0 and sends the plain bundle.
    # Patch: that je (0f 84 a5 00 00 00) becomes jmp to the same target (e9 a6 00 00 00 90), i.e. "provider is null".
    # 0x1c3c710 (the Oodle encode wrapper) has no other callers. E1_NO_OODLE_SEND=0 disables this.
    if os.environ.get('E1_NO_OODLE_SEND','1')=='1':
        for rva,orig,new in [(0x1bed8c0,'0f84a5000000','e9a600000090'),(0x1c33960,'0f84a5000000','e9a600000090')]:
            orig=bytes.fromhex(orig); new=bytes.fromhex(new)
            chk=ctypes.create_string_buffer(6); assert k.ReadProcessMemory(pi.hp,base+rva,chk,6,ctypes.byref(n)) and chk.raw==orig,(hex(rva),chk.raw.hex())
            old=w.DWORD(); assert k.VirtualProtectEx(pi.hp,base+rva,6,0x40,ctypes.byref(old))
            assert k.WriteProcessMemory(pi.hp,base+rva,new,6,ctypes.byref(n)) and n.value==6
            k.VirtualProtectEx(pi.hp,base+rva,6,old.value,ctypes.byref(old))
        k.FlushInstructionCache.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_size_t]; k.FlushInstructionCache(pi.hp,None,0)
    # stage E3.0 (2026-12-06, static analysis only; docs/original-client-e3.md E3.0): no-input login. Default OFF.
    # Lobby agent update 0x4acb30 switches on [agent+0x11d7]. State 9 = title idle: at 0x4ad3ba it tests the
    # "data centre chosen" flag [+0x131a] and only then calls 0x4bf100(agent,out,slot=[+0x1319]) (same path as Start:
    # 0x4afd40 slot, 0x4b6420 lobby connect, which moves the state to 0xb at 0x4b6812).
    #   E3_AUTO_START=1: 0x4ad3c1 je 0x4ad3ec -> 2-byte nop, and 0x4ad3c3 movzx r8d,[rdi+0x1319] -> mov r8d,1 (slot 1 = LobbyHost01).
    # State 2 = character list: its first pass with the list present (guard [+0x1206]==0xFF) copies the pre-selected index
    # ([+0x1179] = 0, set at 0x4b3656) and jumps away at 0x4ad823. 0x4ad857 is the "Yes" branch of the login dialog
    # (state 17): state = 2, call 0x4af460(agent, [+0x1179]) = log in with the selected character.
    #   E3_AUTO_CHARA=1: 0x4ad823 jmp 0x4adb4c -> jmp 0x4ad857 (runs once, while [+0x1206] is still 0xFF).
    # Live run auto-1796520974 showed 0x4af460 does NOT log in: with no +0x70c flags it calls 0x4b8080, which opens the
    # SelectYesno Lobby row 25 "要以<name>登入嗎？" with callback kind 3 to the agent. The agent's ReceiveEvent is vtable slot 0
    # (ctor 0x4a69d4 stores vtable 0x202ecf8, slot 0 = 0x4bb6f0); kind != 0 goes to the table at 0x4bec98, kind 3 = 0x4bd5d1,
    # which on value 0 (Yes; getter 0x6059d0) starts the login (0x4bd759, 0x4bd768, sets [+0x1310]=1). 0x4bd5b2 already
    # re-dispatches ReceiveEvent(agent, ret, values, count, 3) itself. So, also under E3_AUTO_CHARA, the body of 0x4b8080
    # (callers 0x4af941 and 0x4bd5a8 only) is replaced by a 68-byte stub: ReceiveEvent(agent, &ret, &AtkValue{Int 0}, 1, 3),
    # i.e. "Yes" is answered without the dialog being created.
    AUTO_YES='534883ec5031c04889442430488944243848894424404889442448c64424300348c744242003000000488d5424404c8d44243041b901000000488b01ff104883c4505bc3'
    AUTO_YES_ORIG='48895c240848896c24104889742418574881ecb0000000488be94533c0488b89280a0000488bfa418d5019488b01ff5048488bd84885c07509488d35bb53b701eb22488b'
    E3=[]
    if os.environ.get('E3_AUTO_START','0')=='1':
        E3+=[(0x4ad3c1,'7429','6690'),(0x4ad3c3,'440fb68719130000','41b8010000006690')]
    if os.environ.get('E3_AUTO_CHARA','0')=='1':
        E3+=[(0x4ad823,'e924030000','e92f000000'),(0x4b8080,AUTO_YES_ORIG,AUTO_YES)]
    # stage E4 (2026-12-06, docs/original-client-play.md "Native cast bar"): E4_CAST_QUEUE=1 (default OFF). Static analysis
    # (work/original-client-study/e4_castbar_check.py, ALL ORIGINAL BYTES MATCH): the central cast bar, cast animation and recast
    # sweep only run on the client's own ActionManager path (UseAction core 0x899a9f.., OpenCastBar 0x8abd60); the ActorCast
    # handler 0xa73400 never starts a local cast. So an unused ActorControl category (0x750; 0x73d..0x76b go to the default
    # case 0xa80fc1) is made to fill the client's own action queue (ActionManager 0x2722d30: +0x6c type, +0x70 id, +0x78 target,
    # +0x80/+0x88 cleared, +0x68 queued=1 last); the next ActionManager update (0x8a0307) calls UseAction(mode 1) itself, so the
    # native request 473 -> cast bar -> recast -> animation lock path runs and the server validates the resulting request.
    #   hook 0xa73e25 'cmp ebx,0x76c' -> 'jmp 0x1fcdbb0; nop'; cave 0x1fcdbb0 (zero-filled tail of .text, RX): cmp ebx,0x750;
    #   jne orig; fill queue; jmp 0xa81153 (handled exit); orig: cmp ebx,0x76c; jmp 0xa73e2b. The cave makes no call.
    E4_HOOK='e9869d550190'
    E4_STUB=('81fb50070000753e488d05715175008b4c247089486c8b4c24788948708b4d8848c1e1208b55804809d14889487831c9488988800000008988880000'
             '00c6406801e95d35abfe81fb6c070000e92a62aafe')
    # stage E10 (docs/original-client-play.md E10 item 1): the same stub plus a CLEAR form. 0x750 with p1 (type) == 0 writes
    # byte [AM+0x68] = 0 and nothing else; the update 0x8a0206 'cmp byte [rbx+0x68],1; jne 0x8a0326' then skips the slot
    # (MEASURED, work/original-client-study/e7_upd.asm), so an action the rules dropped (target died) is never requested.
    # 94 bytes at 0x1fcdbb0..0x1fcdc0e (still below the E5 caves at 0x1fcdc20); bytes checked with capstone (E10 notes).
    # E10_QUEUE_CLEAR=0 keeps the E4 stub.
    E10_STUB=('81fb50070000754b488d05715175008b4c247085c9743389486c8b4c24788948708b4d8848c1e1208b55804809d14889487831c948898880000000'
              '898888000000c6406801e95935abfec6406800e95035abfe81fb6c070000e91d62aafe')
    if os.environ.get('E4_CAST_QUEUE','0')=='1':
        stub = E10_STUB if os.environ.get('E10_QUEUE_CLEAR','1')=='1' else E4_STUB
        E3+=[(0x1fcdbb0,'00'*(len(stub)//2),stub),(0xa73e25,'81fb6c070000',E4_HOOK)]   # cave first, then the jump into it
    # stage E10 (2026-12-06, static analysis only, work/e10/automove/findings.txt + build_patch.py/.out, bytes checked with capstone):
    # E10_AUTOMOVE=1 (default ON). The AC dispatcher's 'ja 0xa80fc1' at 0xa73e3d (taken only by categories 0x73d..0x76b, after the
    # E4/E10 hook at 0xa73e25) goes to a cave at 0x1fcdc80..0x1fcdd1b (after E5 cave B, which ends at 0x1fcdc76):
    #   ACS 0x751 (local player only, r14 == [0x2918af0]): Character::MoveTo 0x8c1ed0(chara, x, y, z, rot, NULL params = run);
    #   ACS 0x752: native stop 0x1704b00(chara+0x1f0, 0); anything else: the original jump. Calls return into the dispatcher's
    #   handled exit 0xa81153 (pushed). While a MoveTo runs the client ignores keyboard movement (MEASURED 0x17151c2).
    if os.environ.get('E10_AUTOMOVE','1')=='1':
        E10_MOVE=('81fb510700000f841100000081fb520700000f844f000000e92433abfe4d85f60f8470000000488b0543ae94004c39f00f8560000000'
                  'f30f104c2470f30f10542478f30f105d808b45888944242048c7442428000000004c89f1488d057234abfe50e9e9418ffe4d85f60f84'
                  '26000000488b05f9ad94004c39f00f8516000000498d8ef001000031d2488d054334abfe50e9ea6d73ffe93834abfe')
        E3+=[(0x1fcdc80,'00'*(len(E10_MOVE)//2),E10_MOVE),(0xa73e3d,'0f877ed10000','0f873d9e5501')]
    # stage E5 (2026-12-06, static analysis only; work/original-client-study/e5_verifytrust_check.py, ALL ORIGINAL BYTES MATCH):
    # E5_NO_NET_VERIFY=1 (default ON) - Authenticode checks inside the exe never retrieve URLs (OCSP/CRL/AIA).
    # The exe has exactly two WinVerifyTrust calls, both WINTRUST_ACTION_GENERIC_VERIFY_V2 on a file, WINTRUST_DATA cbStruct 0x58
    # (x64: dwUIChoice@0x18 fdwRevocationChecks@0x1c dwProvFlags@0x48), dwStateAction 0:
    #   A 0x1c7044b (fn 0x1c7038c, via IAT thunk 0x1d0412c): Logitech LED SDK loader 0x1c7063c verifies the DLL named by
    #     HKLM\SOFTWARE\Classes\CLSID\{A6519E67-7632-4375-AFDF-CAA889744403}\ServerBinary (signer "Logitech Inc") before
    #     LoadLibraryW. fdwRevocationChecks 0, dwProvFlags 0 -> default Authenticode policy may fetch revocation online.
    #     Only reached when that key exists (absent on this PC). CryptVerifyMessageSignature 0x1c70574 is the same function
    #     (verifies the embedded PKCS#7 locally; no URL retrieval of its own).
    #   B 0x1f2d432 (fn 0x1f2d380, 'call rbx' = WinVerifyTrust from GetProcAddress, global 0x2dd7dc8): statically linked NVIDIA
    #     NGX (DLSS) secure loader. fdwRevocationChecks 1 (WHOLECHAIN), dwProvFlags |= 0x1000 (CACHE_ONLY) already.
    # Patch (wintrust.h: WTD_REVOKE_NONE 0, WTD_REVOCATION_CHECK_NONE 0x10, WTD_CACHE_ONLY_URL_RETRIEVAL 0x1000):
    #   A: 0x1c7043d 'mov dword [rbp-0x78],2' -> jmp cave 0x1fcdc20: inc [0x2df0f80]; dwProvFlags [rbp-0x48]=0x1010; original mov; jmp 0x1c70444
    #   B: 0x1f2d40b 'mov dword [rbp-0xd],1'  -> jmp cave 0x1fcdc60: inc [0x2df0f84]; fdwRevocationChecks=0; dwProvFlags|=0x10; jmp 0x1f2d412
    # Caves: .text page tail past VirtualSize 0x1fcdba2 and past the E4 cave (0x1fcdbb0..0x1fcdc01), RX, loader zero-filled.
    # Counters: .data page tail past VirtualSize 0x2df0360 (RW, zero, unused); read_marker.py <pid> prints them.
    # Effect: only revocation/URL retrieval is skipped; signature, chain-to-trusted-root and signer checks are unchanged.
    if os.environ.get('E5_NO_NET_VERIFY','1')=='1':
        E5_CAVE_A='ff055a33e200c745b810100000c7458802000000e90b28caff'
        E5_CAVE_B='ff051e33e200c745f300000000834d1f10e99cf7f5ff'
        E3+=[(0x2df0f80,'0000000000000000','0000000000000000'),   # markers must read zero (not used by the game)
             (0x1fcdc20,'00'*(len(E5_CAVE_A)//2),E5_CAVE_A),(0x1fcdc60,'00'*(len(E5_CAVE_B)//2),E5_CAVE_B),
             (0x1c7043d,'c7458802000000','e9ded735009090'),(0x1f2d40b,'c745f301000000','e950080a009090')]
    # store lane (work/lane-store-impl, work/lane-store-re/patch.json option B; OF_STORE_FITTING_PATCH=1, default OFF): the try-on window's
    # 購買 button (jump-table entry 0xdd6cf0, value 0) goes to a 158-byte cave at 0x1fcdd40..0x1fcddde that sends ClientTrigger 119
    # cmd 0xF100 {entry, sub, category, piece} and exits normally (window stays open). Cave after the E10 move cave (ends 0x1fcdd1b), below
    # the page end 0x1fce000. Revert = write 8b6bdd00 back to 0xdd6cf0. MS by disassembly; the runtime effect is measurement M1.
    if os.environ.get('OF_STORE_FITTING_PATCH','0')=='1':
        STORE_CAVE='488b472831d24531c04531c9c7442420000000004885c07476440fb748044183f920730c4d6bd170460fb74c1008eb034531c980b8481100000074530fb688491100004869c9880300004c8b90100e00004c8b98180e00004d29d34c39d9732f4901ca418b12440fb6804a1100004181f8ff0000007418453b8280030000730f418d4801c1e107418b0c0a894c2420b900f10000e8870faafee9f38ee0fe'
        E3+=[(0x1fcdd40,'00'*(len(STORE_CAVE)//2),STORE_CAVE),(0xdd6cf0,'8b6bdd00','40ddfc01')]   # cave first, then the table entry
    # store lane DELTA 2026-12-08b (work/lane-store-impl/HOOKS.md 8): 商城 page. OF_STORE_PAGE=1 (default OFF). Our sheet pages
    # (tools/store/build_store_pages.py -> work/original-client-run/store-pages/, hash-checked against data/original-client/store/
    # store-page-map.json) go into one RW block that is never freed; an 8-byte hook at 0x1f561bf (after the Excel page parser 0x1f56190
    # got the page bytes from [res]+0x20) jumps to a 100-byte cave at 0x1fcdec0 that swaps a page whose first 0x28 bytes match. MS static.
    try: os.remove(os.path.join(os.path.dirname(os.path.abspath(__file__)),'logs','store-page-injected.json'))   # stale marker of an older launch
    except OSError: pass
    # DELTA 2026-12-08c (HOOKS.md 9): OF_STORE_WEB=1 adds the WebURL page (every TC web link -> our loopback store URL; a new token
    # per launch in logs/store-web.json) to the same block and cave.
    if os.environ.get('OF_STORE_PAGE','0')=='1' or os.environ.get('OF_STORE_WEB','0')=='1':
        sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import store_page, store_page_cave, store_web
        PGP=store_page.launcher_pages() if os.environ.get('OF_STORE_PAGE','0')=='1' else []
        # DELTA 2026-12-08d (HOOKS.md 10): OF_STORE_OVERLAY=1 -> every WebURL row is the path of our overlay-ping.exe (the client's own
        # ShellExecute starts it; it toggles the in-game overlay over loopback). Without the exe the rows stay loopback URLs.
        SW=store_web.new_session() if os.environ.get('OF_STORE_WEB','0')=='1' else None
        OVT=store_web.overlay_ping_target(store_web.OVERLAY_PING) if SW and store_web.overlay_on() and store_web.OVERLAY_PING.is_file() else None
        PG=PGP+([store_web.weburl_page(SW,target=OVT)] if SW else [])
        if SW: store_web.note_game_pid(pi.pid)   # the front finds the game window from this pid (read-only) for the overlay
        if PG:
            k.VirtualAllocEx.restype=ctypes.c_void_p; k.VirtualAllocEx.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_size_t,w.DWORD,w.DWORD]
            SZ=len(store_page_cave.block_bytes(0,PG)); BA=k.VirtualAllocEx(pi.hp,None,SZ,0x3000,0x04); assert BA,ctypes.get_last_error()
            BLK=store_page_cave.block_bytes(BA,PG)
            assert k.WriteProcessMemory(pi.hp,BA,BLK,len(BLK),ctypes.byref(n)) and n.value==len(BLK)
            E3+=store_page_cave.patches(BA)   # cave first, then the hook
            if PGP: store_page.write_marker(store_page.load_map()['mapSha256'],pi.pid)   # the bridge opens the page only for this map
    for rva,orig,new in E3:
        orig=bytes.fromhex(orig); new=bytes.fromhex(new); L=len(orig); assert len(new)==L
        chk=ctypes.create_string_buffer(L); assert k.ReadProcessMemory(pi.hp,base+rva,chk,L,ctypes.byref(n)) and chk.raw==orig,(hex(rva),chk.raw.hex())
        old=w.DWORD(); assert k.VirtualProtectEx(pi.hp,base+rva,L,0x40,ctypes.byref(old))
        assert k.WriteProcessMemory(pi.hp,base+rva,new,L,ctypes.byref(n)) and n.value==L
        k.VirtualProtectEx(pi.hp,base+rva,L,old.value,ctypes.byref(old))
    if E3:
        k.FlushInstructionCache.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_size_t]; k.FlushInstructionCache(pi.hp,None,0)
        try:   # E5 is default ON, so this runs every launch: a log failure must not kill the game
            ld=os.path.join(os.path.dirname(os.path.abspath(__file__)),'logs'); os.makedirs(ld,exist_ok=True)
            with open(os.path.join(ld,'launch-patches.log'),'a') as f:   # stdout must stay the bare pid
                import time; f.write('%d E3.0 patches applied: %s E5=%s\n'%(time.time(),[hex(r) for r,_,_ in E3],os.environ.get('E5_NO_NET_VERIFY','1')))
        except OSError: pass
    # stage E14 task 0 (net_guard.py): in-process egress guard (WinHttpConnect loopback-only, WinVerifyTrust and
    # CryptRetrieveObjectByUrlW forced to no-revocation / cache-only), installed while the exe waits at its entry point.
    # E14_NET_GUARD=0 disables it (then only the E5 exe-site patches apply).
    guard = os.environ.get('E14_NET_GUARD','1')=='1'
    if guard:
        sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import net_guard
        D=net_guard.prepare(pi.hp,base)
    k.ResumeThread(w.HANDLE(pi.ht))
    if guard:
        msg=net_guard.install(pi.hp,base,D)
        try:
            import time
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'logs','launch-patches.log'),'a') as f: f.write('%d pid=%d %s\n'%(time.time(),pi.pid,msg))
        except OSError: pass
except BaseException:
    k.TerminateProcess(w.HANDLE(pi.hp),1); raise
print(pi.pid)
