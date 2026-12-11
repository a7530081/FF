"""Single-file native reads and small format parsers used by build_spawns.py.

- Reads one file at a time from the exported archives indexed in state/assets.sqlite (same lookup as
  tools/asset_formats/export_enemy_effects.py: CRC32 of the lower-case full path, xor 0xffffffff).
  No archive scan, no write to the TC installation.
- TMB entries via tools/asset_formats/native_vfx.tmb (C002/C010/C012/C063 layouts).
- C042 (Footstep) and C053 (Voiceline) field layouts follow VFXEditor at the commit pinned by the
  TW 7.3 reference (docs/references/tw-7-3/FFXIV_TW_7_3_Reference.md section 5):
  https://github.com/0ceal0t/Dalamud-VFXEditor/tree/49012104303caae373ac4b37b385a3affedca472/VFXEditor/Formats/TmbFormat/Entries
  C042 = Enabled(i32) Unk2(i32) BindId(i32) SoundId(i32); C053 = Unk1(i32) Unk2(i32) BindId(i16) SoundId(i16) Unk3(i16) Flags(u16).
- PAP header: 'pap ', u32 version, u16 animation count, u16 model id, u8 model type, u8 variant,
  u32 info offset, u32 havok offset, u32 timeline offset; 0x28-byte info records (name[32], u16 type,
  u16 havok index, u8 face). Embedded TMLB blocks follow the timeline offset in animation order.
  Verified on m0013 and m0001/m0005 resident PAPs (names and counts agree with existing exports).
- SCD header: tables at u16 @0x0E; u16 sound-entry count, u16 track count, u16 audio-section count.
  The audio-section count was checked equal to AudioBridge 'audioSections' on 7 existing reports.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
import struct
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/asset_formats"))
from native_vfx import tmb  # noqa: E402

VFXEDITOR_COMMIT = "49012104303caae373ac4b37b385a3affedca472"
_DB = None
_ZIPS: dict[str, zipfile.ZipFile] = {}


def path_hash(path: str) -> str:
    return f"{zlib.crc32(path.lower().encode()) ^ 0xffffffff:08x}"


def db():
    global _DB
    if _DB is None:
        _DB = sqlite3.connect("file:" + (ROOT / "state/assets.sqlite").as_posix() + "?mode=ro", uri=True)
    return _DB


def lookup(path: str) -> dict:
    rows = db().execute(
        "SELECT assets.id, archives.path, assets.member, assets.raw_size FROM assets "
        "JOIN archives ON assets.archive_id=archives.id WHERE path_hash=?", (path_hash(path),)).fetchall()
    if len(rows) != 1:
        return {"nativePath": path, "inIndex": bool(rows), "matches": len(rows)}
    return {"nativePath": path, "inIndex": True, "matches": 1, "catalogAssetId": rows[0][0],
            "rawSize": rows[0][3], "_archive": rows[0][1], "_member": rows[0][2]}


def read(path: str) -> tuple[bytes | None, dict]:
    info = lookup(path)
    if info.get("matches") != 1:
        return None, info
    archive = info["_archive"]
    if archive not in _ZIPS:
        _ZIPS[archive] = zipfile.ZipFile(archive)
    data = _ZIPS[archive].read(info["_member"])
    info["sha256"] = hashlib.sha256(data).hexdigest()
    return data, info


def public(info: dict) -> dict:
    return {k: v for k, v in info.items() if not k.startswith("_")}


def scd_header(data: bytes) -> dict | None:
    if not data or data[:8] != b"SEDBSSCF":
        return None
    table = struct.unpack_from("<H", data, 0x0E)[0]
    sounds, tracks, audio = struct.unpack_from("<HHH", data, table)
    return {"soundEntryCount": sounds, "trackCount": tracks, "audioSectionCount": audio}


def tmb_events(blob: bytes) -> list[dict]:
    report = tmb(blob)
    out = []
    for e in report["entries"]:
        tag = e["tag"]
        if not tag.startswith("C"):
            continue
        o = e["offset"]
        item = {"tag": tag, "time": e.get("time")}
        if tag == "C042":
            enabled, _u2, bind, sound = struct.unpack_from("<iiii", blob, o + 12)
            item.update(enabled=enabled, bindId=bind, soundId=sound)
        elif tag == "C053":
            u1, u2, bind, sound, u3, flags = struct.unpack_from("<iihhhH", blob, o + 12)
            item.update(bindId=bind, soundId=sound, unknown=[u1, u2, u3], flags=flags)
        elif tag in ("C002", "C010", "C012", "C063"):
            item["path"] = e.get("path")
            if tag == "C063":
                item["soundIndex"] = e.get("soundIndex")
            if tag == "C010":
                item["frameRange"] = e.get("animationFrameRange")
        out.append(item)
    return out


def pap_sound_events(data: bytes) -> dict:
    if data[:4] != b"pap ":
        raise ValueError("not a PAP")
    count, model = struct.unpack_from("<HH", data, 8)
    info, _havok, timeline = struct.unpack_from("<III", data, 14)
    anims = []
    p = timeline
    for i in range(count):
        o = info + i * 0x28
        name = data[o:o + 32].split(b"\0")[0].decode("ascii", "replace")
        kind, havok_index = struct.unpack_from("<HH", data, o + 32)
        p = data.find(b"TMLB", p)
        if p < 0:
            raise ValueError("PAP timeline count mismatch")
        size = struct.unpack_from("<I", data, p + 4)[0]
        events = tmb_events(data[p:p + size])
        p += size
        anims.append({"name": name, "type": kind, "havokIndex": havok_index,
                      "events": [e for e in events if e["tag"] in ("C042", "C053", "C063", "C012")]})
    return {"modelId": model, "animationCount": count, "animations": anims}


SCD_STRING = re.compile(rb"sound/[A-Za-z0-9_./-]+\.scd")


def avfx_sounds(data: bytes) -> list[str]:
    """SdNm strings inside an AVFX (emitter sounds); string scan only, scheduling not decoded."""
    return sorted({m.decode("ascii") for m in SCD_STRING.findall(data or b"")})
