"""Bounded native FFXIV ZIP header and dependency evidence scanner.

Original ZIPs are opened read-only. JSONL records are keyed by repo/pack/member.
A format identification reports observed evidence and never implies playback.
"""
from __future__ import annotations
import argparse
from collections import Counter
import json
import hashlib
from pathlib import Path
import re
import struct
import time
import zipfile

PATHS = re.compile(rb"(?i)(?:chara|bgcommon|bg|ui|sound|music|vfx|cut|game_script|common)/[a-z0-9_./-]{1,230}\.(?:tex|atex|mdl|mtrl|scd|pap|sklb|avfx|lgb|sgb|cut|tmb|shpk|shcd|skp|eid)")
SIGNATURES = {
    b" dgg": ("ggd", "Grass grid magic from Physis ggd parser"),
    b"dzg\x00": ("gzd", "Grass zone data magic"),
    b"uldh": ("uld", "UI layout header magic"),
    b"UWB1": ("uwb", "Underwater binary magic"),
    b"LCB1": ("lcb", "Light clipping binary magic"),
    b"SVB1": ("svb", "Sky visibility binary magic"),
    b"CUTB": ("cutb", "Cutscene binary magic"),
    b"ENVB": ("envb", "Environment binary magic"),
    b"AMB\x00": ("amb", "Ambient set magic"),
    b"OBSB": ("obsb", "Object behavior set magic"),
    b"plks": ("skp", "Skeleton parameter reversed magic"),
    b"die\x00": ("eid", "Bind point reversed magic"),
    b"pap ": ("pap", "PAP animation package magic"),
    b"blks": ("sklb", "SKLB reversed magic blks"),
    b"AVFX": ("avfx", "AVFX effect resource magic"),
    b"XFVA": ("avfx", "AVFX reversed magic XFVA"),
    b"TMLB": ("tmb", "TMB timeline magic"),
    b"TMBB": ("tmb", "TMB timeline magic"),
    b"LGB1": ("lgb", "LGB1 level group magic"),
    b"SGB1": ("sgb", "SGB1 shared group magic"),
    b"LVB1": ("lvb", "LVB1 level resource magic"),
    b"SEDBSSCF": ("scd", "SCD sound container magic"),
    b"ShPk": ("shpk", "Shader package magic"),
    b"ShCd": ("shcd", "Shader code magic"),
    b"EXHF": ("exh", "Excel header magic"),
    b"EXDF": ("exd", "Excel data magic"),
    b"EXLT": ("exl", "Excel root list magic"),
    b"\x1bLua": ("luac", "Lua compiled bytecode magic"),
}
def identify(prefix: bytes, total: int) -> dict:
    for magic, (format_name, evidence) in SIGNATURES.items():
        if prefix.startswith(magic):
            result={"format":format_name,"evidence":evidence,"confidence":"signature"}
            if format_name=="sklb" and len(prefix)>=12:
                result["version_bytes"]=prefix[4:8].hex()
                result["havok_markers"]=[token.decode() for token in [b"hkaSkeleton",b"hkRootLevelContainer",b"TAG0"] if token in prefix]
            if format_name=="pap" and len(prefix)>=26:
                result["header_bytes"]=prefix[:32].hex()
            return result
    # MTRL has no ASCII signature. Validate current format version, 16-bit total
    # length, table counts and string region instead of classifying on one integer.
    if len(prefix)>=16:
        version, file_size, data_set_size, strings_size, shader_offset, texture_count, uv_count, color_count, extra_size = struct.unpack_from("<IHHHHBBBB",prefix)
        strings_start=16+4*(texture_count+uv_count+color_count)
        if (version in (0x01030000,0x01020000) and file_size==total
            and 0<texture_count<=16 and uv_count<=8 and color_count<=8
            and strings_start+strings_size+extra_size+data_set_size<=total
            and shader_offset<strings_size):
            return {"format":"mtrl","confidence":"structure","evidence":"MTRL version, exact file size, bounded offset tables and string block","version":version,"texture_count":texture_count,"strings_start":strings_start,"strings_size":strings_size}
    # ATEX resources are SqPack standard blocks and therefore were exported as BIN.
    # The TEX 80-byte header and first surface bounds provide structural evidence.
    if len(prefix)>=80:
        attribute, texture_format, width, height, depth, mip = struct.unpack_from("<IIHHHB",prefix)
        valid_formats={0x1130,0x1131,0x1132,0x1133,0x1140,0x1150,0x1240,0x1440,0x1441,0x1450,0x1451,0x2140,0x2150,0x2250,0x2260,0x2350,0x2460,0x2470,0x3420,0x3430,0x3431,0x6120,0x6230,0x6330,0x6432,0x7140,0x7250,0x7350,0x7450}
        surface=struct.unpack_from("<I",prefix,28)[0]
        if texture_format in valid_formats and 0<width<=16384 and 0<height<=16384 and 0<depth<=2048 and 1<=mip&127<=13 and 80<=surface<total and attribute&0x13C00000:
            return {"format":"tex","confidence":"structure","evidence":"80-byte texture header, recognized format, bounded dimensions and first surface","texture_format":texture_format,"width":width,"height":height,"depth":depth,"mips":mip&127}
    if len(prefix)>=64:
        entry_count,version,nodes,polygons=struct.unpack_from("<4I",prefix)
        if entry_count==0 and version==1 and 0<nodes<1000000 and polygons<100000000:
            return {"format":"pcb_candidate","confidence":"candidate","evidence":"PCB mesh prefix with version and counts; full tree validation required","nodes":nodes,"polygons":polygons,"magic_hex":prefix[:16].hex()}
    return {"format":"unknown","confidence":"unknown","evidence":"No verified header rule","magic_hex":prefix[:16].hex()}

def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--limit-per-archive",type=int,default=2000,help="0 scans all BIN entries")
    parser.add_argument("--prefix-bytes",type=int,default=4096)
    parser.add_argument("--pack",action="append",help="Optional repo/pack filter")
    parser.add_argument("--resume",action="store_true")
    args=parser.parse_args()
    if not 64<=args.prefix_bytes<=65536: parser.error("prefix-bytes must be 64..65536")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    scanner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
    completed={}
    if args.resume and args.output.exists():
        with args.output.open(encoding="utf-8") as file:
            for line in file:
                record=json.loads(line)
                completed[(record["repo"],record["pack"],record["member"])]=(record.get("size"),record.get("crc32"))
    counts=Counter();unknown=Counter();archives=[];errors=[];started=time.time()
    mode="a" if args.resume else "w"
    with args.output.open(mode,encoding="utf-8") as output:
        for archive_path in sorted(args.assets.glob("*/*.zip")):
            repo=archive_path.parent.name;pack=archive_path.stem
            if args.pack and repo+"/"+pack not in args.pack:continue
            try:
                with zipfile.ZipFile(archive_path) as archive:
                    candidates=[info for info in archive.infolist() if info.filename.endswith(".bin")]
                    candidates.sort(key=lambda info:info.header_offset)
                    total_candidates=len(candidates)
                    limit=args.limit_per_archive
                    if limit and len(candidates)>limit:
                        # Even coverage of the entire ZIP physical order.
                        candidates=[candidates[i*(len(candidates)-1)//(limit-1)] for i in range(limit)] if limit>1 else candidates[:1]
                    scanned=0
                    for info in candidates:
                        if completed.get((repo,pack,info.filename))==(info.file_size,f"{info.CRC:08x}"):continue
                        try:
                            with archive.open(info) as file:prefix=file.read(args.prefix_bytes)
                            details=identify(prefix,info.file_size)
                            record={"scanner_sha256":scanner_sha256,"repo":repo,"pack":pack,"member":info.filename,"size":info.file_size,"crc32":f"{info.CRC:08x}",**details,"dependencies":sorted(set(match.group().decode("ascii") for match in PATHS.finditer(prefix)))}
                            output.write(json.dumps(record,ensure_ascii=False,separators=(",",":"))+"\n")
                            counts[record["format"]]+=1
                            if record["format"]=="unknown":unknown[prefix[:8].hex()]+=1
                            scanned+=1
                        except Exception as error:
                            errors.append({"repo":repo,"pack":pack,"member":info.filename,"error":str(error)})
                    output.flush()
                    archives.append({"repo":repo,"pack":pack,"bin_entries":total_candidates,"sampled_this_run":scanned})
                    print(json.dumps(archives[-1]),flush=True)
            except Exception as error:
                errors.append({"archive":str(archive_path),"error":str(error)})
    summary={"scanner_sha256":scanner_sha256,"started_utc":started_utc,"output":str(args.output),"prefix_bytes":args.prefix_bytes,"limit_per_archive":args.limit_per_archive,"counts_this_run":dict(counts),"unknown_signatures_this_run":unknown.most_common(40),"archives":archives,"errors":errors,"seconds":round(time.time()-started,2),"scope":"Header/structure identification and prefix string references. Does not prove semantic completeness or animation playback."}
    args.output.with_suffix(".summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"counts":dict(counts),"errors":len(errors),"seconds":summary["seconds"]}),flush=True)
if __name__=="__main__":main()


