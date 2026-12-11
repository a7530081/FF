"""Read bounded native EXH/EXD rows with source column evidence.

EXDSchema orders fields by physical data offset. The local TC Action sheet
predates its added Unknown28 bit, so one explicitly validated adaptation is used.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import re
import struct


FORMATS = {1: ">?", 2: ">b", 3: ">B", 4: ">h", 5: ">H", 6: ">i", 7: ">I",
           9: ">f", 10: ">q", 11: ">Q"}


@dataclass(frozen=True)
class Sheet:
    name: str
    rows: dict[int, dict]
    columns: list[dict]
    sources: list[dict]
    adaptation: str | None = None


def decode_text(value: bytes) -> str:
    # Display-only text. Raw encoded SeString bytes are retained separately.
    stripped = re.sub(rb"\x02[^\x03]*\x03", b"", value)
    return stripped.decode("utf-8", errors="replace")


def fingerprint(path: Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def read_sheet(root: Path, name: str, schema_root: Path | None = None, *, row_ids: set[int] | None = None,
               source_columns: set[int] | None = None) -> Sheet:
    header_path = root / (name + ".exh")
    header = header_path.read_bytes()
    if header[:4] != b"EXHF":
        raise ValueError(f"Invalid EXH signature for {name}")
    fixed_size = struct.unpack_from(">H", header, 6)[0]
    column_count, page_count, language_count = struct.unpack_from(">HHH", header, 8)
    raw_columns = list(struct.iter_unpack(">HH", header[32:32 + 4 * column_count]))
    physical = sorted(enumerate(raw_columns), key=lambda item: (item[1][1], item[1][0]))
    names = []
    adaptation = None
    if schema_root is not None:
        schema = schema_root / (name + ".yml")
        if schema.exists():
            names = re.findall(r"^  - name: (.+)$", schema.read_text("utf-8-sig"), re.MULTILINE)
            if name == "Action" and len(names) == column_count + 1 and column_count == 70:
                names.remove("Unknown28")
                adaptation = "Local 70-column TC Action omits upstream Unknown28 packed bit."
            if len(names) != column_count:
                raise ValueError(f"Schema mismatch for {name}: {len(names)} fields vs {column_count} columns")
    if not names:
        names = [f"Column{index}" for index in range(column_count)]
    columns = [{"name": label, "sourceColumn": original, "type": kind, "offset": offset}
               for label, (original, (kind, offset)) in zip(names, physical)]
    if source_columns is not None:
        columns = [c for c in columns if c["sourceColumn"] in source_columns]
        if len(columns) != len(source_columns):
            raise ValueError(f"Requested undefined column of {name}")
    pages_start = 32 + column_count * 4
    page_ids = [struct.unpack_from(">I", header, pages_start + index * 8)[0] for index in range(page_count)]
    language_start = pages_start + page_count * 8
    languages = [struct.unpack_from("<H", header, language_start + index * 2)[0]
                 for index in range(language_count)]
    sources = [fingerprint(header_path)]
    result = {}
    for page_index, page in enumerate(page_ids):
        if row_ids is not None and not any(row >= page and
                (page_index + 1 == len(page_ids) or row < page_ids[page_index + 1]) for row in row_ids):
            continue
        preferred = root / f"{name}_{page}_tc.exd"
        path = preferred if 8 in languages and preferred.exists() else root / f"{name}_{page}.exd"
        data = path.read_bytes()
        sources.append(fingerprint(path))
        if data[:4] != b"EXDF":
            raise ValueError(f"Invalid EXD signature for {path}")
        index_size = struct.unpack_from(">I", data, 8)[0]
        for row_id, offset in struct.iter_unpack(">II", data[32:32 + index_size]):
            if row_ids is not None and row_id not in row_ids:
                continue
            length, subrows = struct.unpack_from(">IH", data, offset)
            if subrows != 1:
                raise ValueError(f"Subrow sheet {name} requires a dedicated reader")
            body = data[offset + 6:offset + 6 + length]
            if len(body) != length or len(body) < fixed_size:
                raise ValueError(f"Truncated {name} row {row_id}")
            values = {}
            for column in columns:
                kind, position = column["type"], column["offset"]
                if kind == 0:
                    start = fixed_size + struct.unpack_from(">I", body, position)[0]
                    if start >= len(body):
                        raise ValueError(f"String offset outside {name} row {row_id}")
                    raw = body[start:].split(b"\0", 1)[0]
                    values[column["name"]] = decode_text(raw)
                    values[column["name"] + "RawHex"] = raw.hex()
                elif 25 <= kind <= 32:
                    values[column["name"]] = bool(body[position] & (1 << (kind - 25)))
                else:
                    values[column["name"]] = struct.unpack_from(FORMATS[kind], body, position)[0]
            result[row_id] = values
    return Sheet(name, result, columns, sources, adaptation)
