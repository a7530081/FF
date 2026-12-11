"""CUTB section survey for a later parser (WP02 round 3, item 4). Structure dump only; no playback parser.
Writes evidence/story/cutb-sections.json: directory (offset/size/span) of three small cutscenes, the hex of one TMLB block and a
census of the chunk tags found by a tag+size scan over the 49 cutscenes of the first-60-quest survey."""
import json, re, sqlite3, struct, collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_quest_scenes as B
P = B.PROJECT
db = sqlite3.connect("file:%s?mode=ro" % (B.PACK / "index/assets.sqlite").as_posix(), uri=True)
BASE = 116  # observed: absolute = offset + 116 in all files checked (see docs)


def load(path):
    return (B.PACK / db.execute("select raw from assets where kind='cutb' and game_path=?", ("cut/" + path + ".cutb",)).fetchone()[0]).read_bytes()


def directory(b):
    n = struct.unpack("<I", b[8:12])[0]
    ents = []
    for i in range(n):
        t, h, o, s = struct.unpack("<4sIII", b[12 + 16 * i:28 + 16 * i])
        ents.append({"tag": t.decode(), "o": o, "abs": o + BASE, "size": s})
    for i, e in enumerate(ents):
        nxt = sorted(x["o"] for x in ents if x["o"] > e["o"])
        e["spanToNextOffset"] = (nxt[0] - e["o"]) if nxt else None
    return n, ents


def hexrows(b, a, n):
    return ["%05d  %s" % (i, b[i:i + 16].hex(" ")) for i in range(a, a + n, 16)]


def main():
    sv = json.load(open(P / "evidence/story/cutb-survey.json", encoding="utf8"))
    paths = {}
    for q in sv["quests"]:
        for c in q["cutscenes"]:
            if "bytes" in c:
                paths[c["path"]] = c["bytes"]
    small = sorted(paths.items(), key=lambda x: x[1])[:3]
    out = {"note": "absolute section start = directory offset + 116 (a fixed 100-byte block follows the directory); a section's size field exceeds the 16-aligned span to the next offset by 2 to 17 bytes, so bound sections by the next offset. Header: 'CUTB', u32 file size, u32 directory entry count; entry: tag, u32 16, u32 offset, u32 size.", "files": []}
    for p, n in small:
        b = load(p)
        cnt, ents = directory(b)
        f = {"path": p, "bytes": n, "headerHex": b[:12].hex(" "), "entries": cnt, "directory": ents, "blockAfterDirectoryHex": b[12 + 16 * cnt:12 + 16 * cnt + 100].hex(" "),
             "fileSizeFieldEqualsBytes": struct.unpack("<I", b[4:8])[0] == len(b)}
        out["files"].append(f)
    b = load(small[0][0])
    cnt, ents = directory(b)
    t = [e for e in ents if e["tag"] == "CTTL"][0]
    out["cttlExample"] = {"file": small[0][0], "abs": t["abs"], "size": t["size"], "hex": hexrows(b, t["abs"], 208),
                          "reading": ["TMLB u32 size(=section size) u32 child count(7)", "TMDH size16: id, flags", "TMAL size16: u32 action byte length, u32 count",
                                      "TMAC size28 x1: index, 0, u32 0xff000004-style actor/object id, length, 2", "TMTR size24 x2: track index, length, 1, 0",
                                      "C071 size32 x2: payload records tagged 'C'+3 digits then u32 size", "u16 list 02 03 04 05 06 (child indices)"]}
    tags = collections.Counter(); sizes = collections.defaultdict(collections.Counter)
    rx = re.compile(rb"(TM[A-Z]{2}|C\d{3})(.{4})", re.S)
    for p in paths:
        b = load(p)
        for m in rx.finditer(b):
            sz = struct.unpack("<I", m.group(2))[0]
            if 8 <= sz <= 20000 and sz % 4 == 0:
                tags[m.group(1).decode()] += 1; sizes[m.group(1).decode()][sz] += 1
    out["tagCensus"] = {"files": len(paths), "tags": {t: {"count": c, "sizesMostCommon": sizes[t].most_common(3)} for t, c in tags.most_common(40)},
                        "distinctTags": len(tags)}
    (P / "evidence/story/cutb-sections.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    for f in out["files"]:
        print(f["path"], f["bytes"], f["entries"], [(e["tag"], e["abs"], e["size"], e["spanToNextOffset"]) for e in f["directory"]][:12])
    print(json.dumps(out["tagCensus"], ensure_ascii=False)[:1800])


main()
