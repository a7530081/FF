"""Read-only EXH/EXD reader/writer for store page generation (own code; mirrors client header math at 0x1f56190).
Reads only the TC named_tables export; writes nothing by itself."""
import struct
from pathlib import Path
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
LANG_SUFFIX = {0: "", 1: "_ja", 2: "_en", 3: "_de", 4: "_fr", 5: "_chs", 6: "_cht", 7: "_ko", 8: "_tc"}
FM = {0: None, 1: ">?", 2: ">b", 3: ">B", 4: ">h", 5: ">H", 6: ">i", 7: ">I", 9: ">f", 0xA: ">q", 0xB: ">Q"}


class Exh:
    def __init__(self, sheet, root=EXD):
        b = (Path(root) / f"{sheet}.exh").read_bytes()
        assert b[:4] == b"EXHF"
        self.sheet = sheet
        self.raw = b
        self.dsz, ncol, npage, nlang = struct.unpack_from(">HHHH", b, 6)
        self.variant = struct.unpack_from(">H", b, 0x10)[0]
        self.rows = struct.unpack_from(">I", b, 0x14)[0]
        self.cols = [struct.unpack_from(">HH", b, 0x20 + 4 * i) for i in range(ncol)]
        base = 0x20 + 4 * ncol
        self.pages = [struct.unpack_from(">II", b, base + 8 * i) for i in range(npage)]
        self.langs = [struct.unpack_from("<H", b, base + 8 * npage + 2 * i)[0] for i in range(nlang)]

    def page_name(self, start, lang=8):
        suf = LANG_SUFFIX[lang] if lang in self.langs and lang else ""
        return f"{self.sheet}_{start}{suf}.exd"


def parse_exd(b):
    """-> list of (rowid, offset, size, subrows, bytes(fixed+strings)) using the same header math the client uses."""
    assert b[:4] == b"EXDF"
    otsz, dsz = struct.unpack_from(">II", b, 8)
    out = []
    for i in range(otsz // 8):
        rid, off = struct.unpack_from(">II", b, 0x20 + 8 * i)
        size, sub = struct.unpack_from(">IH", b, off)
        out.append((rid, off, size, sub, b[off + 6: off + 6 + size]))
    return out


def build_exd(header_tail, rows):
    """rows: list of (rowid, subrows, body bytes). Rebuild an EXDF page (rows 4-byte aligned like TC pages)."""
    ot = b""
    data = b""
    base = 0x20 + 8 * len(rows)
    for rid, sub, body in rows:
        ot += struct.pack(">II", rid, base + len(data))
        rec = struct.pack(">IH", len(body), sub) + body
        pad = (-len(rec)) % 4
        data += rec + b"\0" * pad
    hdr = b"EXDF" + header_tail[:4] + struct.pack(">II", len(ot), len(data)) + header_tail[12:28]
    return hdr + ot + data


def read_col(exh, body, ci, sub_index=0):
    t, o = exh.cols[ci]
    if exh.variant == 2:
        base = sub_index * (exh.dsz + 2) + 2
    else:
        base = 0
    if t == 0:
        so = struct.unpack_from(">I", body, base + o)[0]
        s = body[exh.dsz + so: body.index(b"\0", exh.dsz + so)] if exh.variant != 2 else None
        return s.decode("utf-8", "replace") if s is not None else None
    if 0x19 <= t <= 0x20:
        return bool(body[base + o] >> (t - 0x19) & 1)
    return struct.unpack_from(FM[t], body, base + o)[0]


def load_page(sheet, start, lang=8, root=EXD):
    exh = Exh(sheet, root)
    p = Path(root) / exh.page_name(start, lang)
    b = p.read_bytes()
    return exh, p, b, parse_exd(b)
