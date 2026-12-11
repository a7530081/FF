"""Sheet access helpers for build_skill_defs.py.

Reuses local_excel.read_sheet for plain sheets and adds a bounded subrow
(variant 2) reader. Unschema'd columns keep local_excel's convention:
ColumnN is the N-th column in physical (offset, type) order; the original
EXH column index is kept as sourceColumn in the column list.
"""
from __future__ import annotations

from pathlib import Path
import struct

from local_excel import FORMATS, Sheet, decode_text, fingerprint, read_sheet

DEFAULT_TABLES = Path(r"D:\Download\FINAL FANTASY XIV TC\素材提取\named_tables\exd")
DEFAULT_SCHEMAS = Path(__file__).resolve().parent / "schemas"


def _header(root: Path, name: str):
    header_path = root / (name + ".exh")
    header = header_path.read_bytes()
    if header[:4] != b"EXHF":
        raise ValueError(f"Invalid EXH signature for {name}")
    fixed_size = struct.unpack_from(">H", header, 6)[0]
    column_count, page_count, language_count = struct.unpack_from(">HHH", header, 8)
    variant = header[0x11]
    raw_columns = list(struct.iter_unpack(">HH", header[32:32 + 4 * column_count]))
    pages_start = 32 + column_count * 4
    page_ids = [struct.unpack_from(">I", header, pages_start + i * 8)[0] for i in range(page_count)]
    language_start = pages_start + page_count * 8
    languages = [struct.unpack_from("<H", header, language_start + i * 2)[0] for i in range(language_count)]
    return header_path, fixed_size, variant, raw_columns, page_ids, languages


def read_subrow_sheet(root: Path, name: str) -> Sheet:
    """Read a variant-2 (subrow) sheet. Rows map to {subrowId: values}."""
    header_path, fixed_size, variant, raw_columns, page_ids, languages = _header(root, name)
    if variant != 2:
        raise ValueError(f"{name} is not a subrow sheet")
    physical = sorted(enumerate(raw_columns), key=lambda item: (item[1][1], item[1][0]))
    columns = [{"name": f"Column{i}", "sourceColumn": original, "type": kind, "offset": offset}
               for i, (original, (kind, offset)) in enumerate(physical)]
    sources = [fingerprint(header_path)]
    result: dict[int, dict] = {}
    for page in page_ids:
        preferred = root / f"{name}_{page}_tc.exd"
        path = preferred if 8 in languages and preferred.exists() else root / f"{name}_{page}.exd"
        data = path.read_bytes()
        sources.append(fingerprint(path))
        if data[:4] != b"EXDF":
            raise ValueError(f"Invalid EXD signature for {path}")
        index_size = struct.unpack_from(">I", data, 8)[0]
        for row_id, offset in struct.iter_unpack(">II", data[32:32 + index_size]):
            length, subrows = struct.unpack_from(">IH", data, offset)
            base = offset + 6
            string_base = base + subrows * (fixed_size + 2)
            entries = {}
            for index in range(subrows):
                start = base + index * (fixed_size + 2)
                subrow_id = struct.unpack_from(">H", data, start)[0]
                body = data[start + 2:start + 2 + fixed_size]
                values = {}
                for column in columns:
                    kind, position = column["type"], column["offset"]
                    if kind == 0:
                        text_start = string_base + struct.unpack_from(">I", body, position)[0]
                        raw = data[text_start:].split(b"\0", 1)[0]
                        values[column["name"]] = decode_text(raw)
                        values[column["name"] + "RawHex"] = raw.hex()
                    elif 25 <= kind <= 32:
                        values[column["name"]] = bool(body[position] & (1 << (kind - 25)))
                    else:
                        values[column["name"]] = struct.unpack_from(FORMATS[kind], body, position)[0]
                entries[subrow_id] = values
            result[row_id] = entries
    return Sheet(name, result, columns, sources, None)


def load(root: Path, name: str, schemas: Path | None = None) -> Sheet:
    schema = schemas if schemas is not None and (schemas / (name + ".yml")).exists() else None
    return read_sheet(root, name, schema)


def load_raw(root: Path, name: str) -> Sheet:
    """Read without a schema (physical ColumnN naming)."""
    return read_sheet(root, name, None)
