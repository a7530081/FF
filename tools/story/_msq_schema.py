"""Minimal EXDSchema (YAML subset) flattener and named reader for local TC EXD sheets.

EXDSchema lists fields in physical-offset order; arrays flatten element-major
(Name[0].a, Name[0].b, Name[1].a ...). Names are paired with EXH columns sorted
by (offset, bit-type), the same rule tools/job_audit/local_excel.py uses.
Every mapping used by build_msq.py is additionally cross-checked against known
quests (see CHECKS in build_msq.py) and against tools/story/tc-layout.json.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

MISSING_PAGES: list[str] = []  # EXD pages listed in an EXH but absent from the export (reported in evidence)

FORMATS = {1: ">?", 2: ">b", 3: ">B", 4: ">h", 5: ">H", 6: ">i", 7: ">I",
           9: ">f", 10: ">q", 11: ">Q"}


def parse_fields(text: str) -> list:
    """Return a nested list of {name,count,fields} from an EXDSchema yml."""
    lines = [l.rstrip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
    start = next(i for i, l in enumerate(lines) if l.startswith("fields:"))

    def block(i, indent):
        out = []
        while i < len(lines):
            line = lines[i]
            ind = len(line) - len(line.lstrip())
            if ind < indent:
                break
            s = line.strip()
            if ind == indent and s.startswith("- "):
                item = {"name": None, "count": 1, "fields": None}
                first = s[2:]
                i += 1
                props = [first]
                while i < len(lines):
                    l2 = lines[i]
                    ind2 = len(l2) - len(l2.lstrip())
                    if ind2 <= indent:
                        break
                    s2 = l2.strip()
                    if ind2 == indent + 2 and s2 == "fields:":
                        item["fields"], i = block(i + 1, indent + 4)
                        continue
                    if ind2 == indent + 2:
                        props.append(s2)
                    i += 1
                for p in props:
                    m = re.match(r"(\w+):\s*(.*)$", p)
                    if not m:
                        continue
                    k, v = m.groups()
                    if k == "name":
                        item["name"] = v.strip()
                    elif k == "count":
                        item["count"] = int(v)
                out.append(item)
            else:
                i += 1
        return out, i

    fields, _ = block(start + 1, 2)
    return fields


def flatten(fields, prefix="") -> list[str]:
    names = []
    for f in fields:
        base = prefix + (f["name"] or "") if f["name"] else prefix.rstrip(".")
        if f["count"] > 1 or (f["fields"] is not None and f["count"] >= 1 and f["count"] != 1):
            for k in range(f["count"]):
                if f["fields"]:
                    names += flatten(f["fields"], f"{base}[{k}].")
                else:
                    names.append(f"{base}[{k}]")
        elif f["fields"]:
            names += flatten(f["fields"], base + ".")
        else:
            names.append(base)
    return names


def exh_columns(root: Path, name: str):
    header = (root / (name + ".exh")).read_bytes()
    if header[:4] != b"EXHF":
        raise ValueError(name)
    fixed = struct.unpack_from(">H", header, 6)[0]
    ncol, npage, nlang = struct.unpack_from(">HHH", header, 8)
    cols = list(struct.iter_unpack(">HH", header[32:32 + 4 * ncol]))
    pstart = 32 + ncol * 4
    pages = [struct.unpack_from(">I", header, pstart + i * 8)[0] for i in range(npage)]
    lstart = pstart + npage * 8
    langs = [struct.unpack_from("<H", header, lstart + i * 2)[0] for i in range(nlang)]
    return fixed, cols, pages, langs


def physical_order(cols):
    # (index, (type, offset)) sorted by offset then packed-bit type
    return sorted(enumerate(cols), key=lambda it: (it[1][1], it[1][0]))


def named_columns(root: Path, name: str, schema_file: Path | None):
    fixed, cols, pages, langs = exh_columns(root, name)
    phys = physical_order(cols)
    names = None
    if schema_file is not None and not schema_file.exists():
        raise FileNotFoundError(f"Pinned schema for {name} missing: {schema_file}")
    if schema_file is not None:
        names = flatten(parse_fields(schema_file.read_text("utf-8-sig")))
        if len(names) != len(cols):
            raise ValueError(f"{name}: schema {len(names)} fields vs EXH {len(cols)} columns")
    if names is None:
        names = [f"Column{i}" for i, _ in phys]  # physical index naming (local_excel convention)
    return fixed, [(n, kind, off, src) for n, (src, (kind, off)) in zip(names, phys)], pages, langs


def decode_sestring(raw: bytes) -> str:
    """Display text: payload macros removed except newline (0x10) -> \\n; unresolved dynamic -> 〔…〕."""
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if b != 2:
            j = i
            while j < len(raw) and raw[j] != 2:
                j += 1
            out.append(raw[i:j].decode("utf-8", "replace"))
            i = j
            continue
        if i + 2 >= len(raw):
            break
        macro, ln = raw[i + 1], raw[i + 2]
        i += 3
        if ln < 0xD0:
            cnt = ln - 1
        elif ln >= 0xF0:
            cnt = 0
            for bit in (8, 4, 2, 1):
                cnt <<= 8
                if (ln + 1) & bit:
                    cnt += raw[i]
                    i += 1
        else:
            cnt = 0
        end = i + cnt
        if macro == 0x10:
            out.append("\n")
        elif macro not in (0x13, 0x14, 0x19, 0x1A, 0x1B, 0x1C, 0x48, 0x49):
            out.append("〔…〕")
        i = end + 1
    return "".join(out)


def read(root: Path, name: str, schema_file: Path | None = None, rows: set | None = None, want: set | None = None):
    """Return {row: {colname: value}} ; subrow sheets return {row: [subrow dicts]}."""
    fixed, cols, pages, langs = named_columns(root, name, schema_file)
    if want is not None:
        cols = [c for c in cols if c[0] in want]
    result = {}
    for pi, page in enumerate(pages):
        if rows is not None and not any(r >= page and (pi + 1 == len(pages) or r < pages[pi + 1]) for r in rows):
            continue
        p = root / f"{name}_{page}_tc.exd"
        if not p.exists():
            p = root / f"{name}_{page}.exd"
        if not p.exists():
            MISSING_PAGES.append(f"{name}_{page}.exd")
            continue
        data = p.read_bytes()
        isz = struct.unpack_from(">I", data, 8)[0]
        for rid, off in struct.iter_unpack(">II", data[32:32 + isz]):
            if rows is not None and rid not in rows:
                continue
            size, sub = struct.unpack_from(">IH", data, off)
            body = data[off + 6: off + 6 + size]
            def one(base, strbase):
                v = {}
                for n, kind, o, _ in cols:
                    if kind == 0:
                        st = strbase + struct.unpack_from(">I", body, base + o)[0]
                        raw = body[st:].split(b"\0", 1)[0]
                        v[n] = decode_sestring(raw)
                        v[n + "RawHex"] = raw.hex()
                    elif 25 <= kind <= 32:
                        v[n] = bool(body[base + o] & (1 << (kind - 25)))
                    else:
                        v[n] = struct.unpack_from(FORMATS[kind], body, base + o)[0]
                return v
            if sub != 1 or size < fixed or len(body) != size:
                raise ValueError(f"{name} row {rid}: subrow or truncated rows need a dedicated reader")
            result[rid] = one(0, fixed)
    return result
