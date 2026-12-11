# HOTBAR.DAT reader/patcher (offline; format MEASURED from two files only, client acceptance of a patched file UNVERIFIED).
#
# Files: work/original-client-run/userdata/FFXIV_CHR0040000000000001/HOTBAR.DAT and ..._0002/HOTBAR.DAT (the game's own
# per-character copy; read only here). Observed layout (both files, identical header):
#   bytes 0..15   header: u32 0x00040002, u32 204800 (body size), u32 149760 (used), u32 0
#   bytes 16..    body, every byte XOR 0x31, 204800 bytes (padding decodes from raw 0x00 to 0x31); then 16 raw zero bytes
#   decoded body  array of 8-byte records, first 18720 (= 149760/8) in use:
#                 u32 id, u8 block, u8 bar, u8 slot, u8 slotType
#   block = ClassJob row (0 = shared/cross bars; 1..42 observed), bar 0..?, slot 0..15; slotType 1 = Action (Fast Blade 9 in
#   block 1, Blizzard 142 in block 7, ...); other types seen: 10, 12 (meaning not decoded here).
#   Empty slot = id 0 and slotType 0. No checksum field was found (header u32[3] and the trailer are zero in both files);
#   a hidden checksum cannot be excluded.
# Not an official format description; no external parser was used. Usage (never overwrites the source):
#   python -B hotbar_dat.py --in <HOTBAR.DAT> --out <new file> --class GLA [--job PLD]
import json
import struct
import sys
from pathlib import Path

HEADER = 16
KEY = 0x31
REC = 8


def decode(raw):
    if len(raw) < HEADER + REC:
        raise ValueError('too short')
    ver, body, used, tail = struct.unpack_from('<4I', raw, 0)
    if ver != 0x40002 or used % REC or used > body:
        raise ValueError('unexpected header %r' % ((ver, body, used, tail),))
    dec = bytes(b ^ KEY for b in raw[HEADER:HEADER + body])
    return (ver, body, used, tail), bytearray(dec)


def encode(header, dec, raw_tail):
    return struct.pack('<4I', *header) + bytes(b ^ KEY for b in dec) + raw_tail


def records(dec, used):
    for i in range(0, used, REC):
        yield i, struct.unpack_from('<IBBBB', dec, i)


def index(dec, used):
    """(block, bar, slot) -> byte offset of the record."""
    return {(b, bar, slot): off for off, (_id, b, bar, slot, _t) in records(dec, used)}


def set_slots(raw, edits):
    """edits: {(block, bar, slot): (actionId, slotType)}. Returns new bytes; raises if a slot does not exist in the file."""
    header, dec = decode(raw)
    idx = index(dec, header[2])
    for key, (aid, typ) in edits.items():
        if key not in idx:
            raise KeyError('no record for block/bar/slot %r' % (key,))
        struct.pack_into('<IBBBB', dec, idx[key], aid, key[0], key[1], key[2], typ)
    return encode(header, dec, raw[HEADER + header[1]:])


def get_slots(raw, block, bar=0):
    header, dec = decode(raw)
    return {slot: (aid, t) for _o, (aid, b, br, slot, t) in records(dec, header[2]) if b == block and br == bar}


def layout_edits(progression, abbr, bars=1):
    """edits for one ClassJob from a generated progression file (hotbar[abbr].bars[:bars], slotType 1)."""
    h = progression['hotbar'][abbr]
    edits = {}
    for bi, bar in enumerate(h['bars'][:bars]):
        for si, aid in enumerate(bar):
            edits[(h['hotbarDatBlock'], bi, si)] = (aid, h['slotType'])
    return edits


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--class', dest='cls', required=True)
    ap.add_argument('--job')
    ap.add_argument('--progression-dir', default=str(Path(__file__).parent / 'changed' / 'data' / 'original-client' / 'progression'))
    a = ap.parse_args(argv)
    if Path(a.out).resolve() == Path(a.src).resolve():
        raise SystemExit('refusing to overwrite the source file')
    prog = json.load(open(Path(a.progression_dir) / (a.cls + '.json'), encoding='utf-8'))
    raw = open(a.src, 'rb').read()
    edits = layout_edits(prog, a.cls)
    if a.job:
        edits.update(layout_edits(prog, a.job))
    open(a.out, 'wb').write(set_slots(raw, edits))
    print('wrote', a.out, len(edits), 'slots')


if __name__ == '__main__':
    main(sys.argv[1:])
