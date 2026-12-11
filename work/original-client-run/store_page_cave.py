"""In-memory page substitution for the 商城 page (launch_mem form). Own code; nothing in the install is touched.

Where (MS, static disassembly of the TC exe copy, see HOOKS.md 8.3):
  0x1f55d70  builds "%s_%d_%s.exd" and queues an async file request; callback object vtable 0x2416fc8 = [0x1f55ad0, 0x1f55960, 0x1f55900, 0x1f56bc0]
  0x1f56bc0  load completion -> 0x1f56190 (page parse)
  0x1f561b3  mov rax,[rdx]; mov r13,rcx; mov rcx,rdx; call [rax+0x20]   ; rax = page bytes of the loaded file resource
  0x1f561bf  mov rbx,rax; mov [rsp+0x48],rax                            ; <- HOOK (8 bytes), resumes at 0x1f561c7
  0x1f561c7.. reads the EXDF header from rbx (offset-table size at +8, row offsets at +0x20), creates one row object per row that points INTO
             the page bytes (0x1f4ce00 gets rdi+6), so a substituted page must stay mapped for the life of the process.
The cave compares the first 0x28 bytes of the page the client just loaded (EXDF header + first offset entry) with each table entry; on a match
it continues with our page instead. Pages that match nothing run unchanged. Table/pages live in one block the launcher allocates with
VirtualAllocEx (like net_guard.prepare) and never frees.
"""
import struct

HOOK_RVA = 0x1f561bf
HOOK_ORIG = "488bd848894424 48".replace(" ", "")
RESUME_RVA = 0x1f561c7
CAVE_RVA = 0x1fcdec0          # .text tail after the store cave (0x1fcdd40..0x1fcde11); reserve 0x1fcdec0..0x1fcdf3f
CAVE_END = 0x1fcdf40


def cave_bytes(table_va):
    """Position-dependent only through the final jmp (rel32 from CAVE_RVA) and the table address (absolute)."""
    c = bytearray()
    c += b"\x49\xba" + struct.pack("<Q", table_va)        # mov r10, table
    c += b"\x4d\x8b\x0a"                                   # mov r9, [r10]      ; count
    c += b"\x49\x83\xc2\x08"                               # add r10, 8
    loop = len(c)
    c += b"\x4d\x85\xc9"                                   # test r9, r9
    je_done = len(c); c += b"\x74\x00"                     # je done
    jne_next = []
    for k in range(5):                                     # 5 qwords = 0x28 bytes
        c += b"\x48\x8b\x48" + bytes([8 * k])              # mov rcx, [rax+8k]
        c += b"\x49\x3b\x4a" + bytes([8 * k])              # cmp rcx, [r10+8k]
        jne_next.append(len(c)); c += b"\x75\x00"          # jne next
    c += b"\x49\x8b\x42\x28"                               # mov rax, [r10+0x28] ; our page
    jmp_done = len(c); c += b"\xeb\x00"                    # jmp done
    nxt = len(c)
    c += b"\x49\x83\xc2\x30"                               # add r10, 0x30
    c += b"\x49\xff\xc9"                                   # dec r9
    c += b"\xeb" + struct.pack("<b", loop - (len(c) + 2))  # jmp loop
    done = len(c)
    c += b"\x48\x8b\xd8"                                   # mov rbx, rax        (original)
    c += b"\x48\x89\x44\x24\x48"                           # mov [rsp+0x48], rax (original)
    c += b"\xe9" + struct.pack("<i", RESUME_RVA - (CAVE_RVA + len(c) + 5))
    c[je_done + 1] = done - (je_done + 2)
    c[jmp_done + 1] = done - (jmp_done + 2)
    for p in jne_next:
        c[p + 1] = nxt - (p + 2)
    assert CAVE_RVA + len(c) <= CAVE_END
    return bytes(c)


def hook_bytes():
    return b"\xe9" + struct.pack("<i", CAVE_RVA - (HOOK_RVA + 5)) + b"\x90" * 3


def block_bytes(block_va, pages):
    """pages: [(fingerprint 0x28 bytes, page bytes)] -> the RW block written at block_va: u64 count, entries {fp, u64 page va}, pages
    (16-aligned)."""
    n = len(pages)
    head = 8 + 0x30 * n
    off = (head + 15) & ~15
    table = bytearray(struct.pack("<Q", n))
    body = bytearray()
    for fp, pg in pages:
        assert len(fp) == 0x28 and pg[:4] == b"EXDF"
        table += fp + struct.pack("<Q", block_va + off + len(body))
        body += pg + b"\0" * ((-len(pg)) % 16)
    return bytes(table) + b"\0" * (off - head) + bytes(body)


def patches(table_va):
    """launch_mem form (rva, orig_hex, new_hex): cave first, then the jump into it (same order rule as E3/E4/E5/E10)."""
    cv = cave_bytes(table_va)
    return [(CAVE_RVA, "00" * len(cv), cv.hex()), (HOOK_RVA, HOOK_ORIG, hook_bytes().hex())]
