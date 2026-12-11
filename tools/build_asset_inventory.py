"""Audit the installed TC export from its existing catalog and SqPack indexes, without reading DAT/ZIP payloads."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import struct
import tempfile
import zipfile
import zlib


PROJECT = Path(__file__).resolve().parents[1]
REFERENCE = PROJECT / "state/reference-pack/ffxiv_codex_reference"
DEFAULT_OUT = PROJECT / "state/asset-audit"
MATCH_COLUMNS = ["local_asset_id","local_path","source_path","match_evidence","reference_table",
                 "reference_row_id","reference_field","runtime_approved","reference_record_number","reference_derivation"]
ICON_TABLES = {"action_reference_tw","blue_mage_action_candidates_tw","carnivale_enemy_briefing_tw",
    "craft_actions_tw","equipment_tw","hunt_target_location_refs_tw","items_tw","journal_genres_tw",
    "statuses_tw","trait_reference_tw","weapons_and_tools_tw"}


def load_json(path):
    return json.loads(path.read_text("utf-8-sig"))


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def game_crc(text):
    return zlib.crc32(text.encode("utf-8")) ^ 0xffffffff


def legal_path(path):
    return ("/" in path and not path.startswith("/") and not any(x in path for x in ("..", ":", "{", "}", "\0", "\n")))


def path_specs(reference):
    script = reference/"scripts/inventory_assets.py"
    spec = importlib.util.spec_from_file_location("verified_reference_inventory", script)
    lib = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lib)
    refs = defaultdict(list)
    explicit, icons = set(), set()
    data = reference/"data"
    for table in sorted({p.stem for p in data.iterdir() if p.suffix in (".jsonl", ".json", ".csv")}):
        file = next(p for ext in (".jsonl", ".json", ".csv") if (p := data/(table+ext)).exists())
        for number, row in enumerate(lib.table_rows(file), 1):
            if not isinstance(row, dict): continue
            row_id = next((row[k] for k in row if k.endswith("_id") and not k.startswith(("source_","local_"))), None)
            for field, value in lib.strings(row):
                key = field.rsplit(".",1)[-1].split("[",1)[0].lower()
                if "path" not in key or key in ("local_path","local_asset_path"): continue
                if len(value)>600 or "://" in value or any(k in value for k in "{}[]\n"): continue
                native = lib.normalize(value)
                if native.split("/")[0] not in lib.CANONICAL_ROOTS or Path(native).suffix.lower() not in lib.REFERENCE_EXTS: continue
                explicit.add(native.casefold())
                refs[native.casefold()].append((native,table,row_id,field,number,"explicit_reference_path"))
            if table in ICON_TABLES:
                for field in ("icon_id","target_small_icon_id","target_large_icon_id"):
                    icon = row.get(field)
                    if not str(icon).isdigit() or not 0<int(icon)<1000000: continue
                    icon = int(icon)
                    native = f"ui/icon/{icon//1000*1000:06d}/{icon:06d}.tex"
                    icons.add(native)
                    refs[native].append((native,table,row_id,field,number,"numeric_icon_path_convention"))
    return lib,refs,explicit,icons


def index_records(path, fmt):
    with path.open("rb") as source:
        head = source.read(16)
        if head[:6] != b"SqPack": raise ValueError(f"Invalid index signature: {path}")
        source.seek(struct.unpack_from("<I",head,12)[0]+8)
        offset, length = struct.unpack("<II",source.read(8))
        source.seek(offset)
        data = source.read(length)
        if len(data)!=length: raise ValueError(f"Truncated index {path}")
    return struct.iter_unpack(fmt, data)


def resolve_indexes(index_root, archives, paths):
    # The full-path CRC and the folder/name CRC pair must identify the same DAT number and byte offset.
    by_pair = defaultdict(list)
    for path in paths:
        if legal_path(path):
            directory, name = path.rsplit("/",1)
            by_pair[(game_crc(directory)<<32)|game_crc(name)].append((game_crc(path),path))
    resolved = defaultdict(set)
    for a in archives:
        prefix = index_root/a["repo"]/(a["pack"]+".win32")
        part = [(key,loc) for key,loc,_ in index_records(Path(str(prefix)+".index"),"<QII")
                if key in by_pair and not loc&1]
        wanted = {full for key,_ in part for full,_ in by_pair[key]}
        full_index = {key:loc for key,loc in index_records(Path(str(prefix)+".index2"),"<II") if key in wanted and not loc&1}
        for key,loc in part:
            for full,native in by_pair[key]:
                if full_index.get(full)==loc: resolved[a["id"],loc,full].add(native)
    return resolved


def local_files(root):
    files = []
    for directory, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not (Path(directory)/d).is_symlink())
        files.extend(Path(directory)/n for n in sorted(names) if not (Path(directory)/n).is_symlink())
    return files


def loose_native(relative):
    if relative.startswith("named_tables/exd/"):
        return relative[len("named_tables/"):].casefold(), "named_export_relative_path"
    match = re.fullmatch(r"PNG圖示/ui/icon/(\d{6})\.png", relative)
    if match and 1 <= int(match[1]) <= 300:
        return f"ui/icon/000000/{match[1]}.tex", "named_export_png_conversion"
    if relative.startswith("movies/") and relative.endswith(".bk2"):
        return "game/movie/"+relative[len("movies/"):], "movie_export_copy"
    return None, None


def verify_outputs(output,reference):
    summary_path=output/"asset_inventory_summary.json"
    summary=load_json(summary_path)
    root=Path(summary["asset_root"])
    totals,storage=Counter(),Counter()
    samples={}
    verified_reference_paths=set()
    with (output/"asset_inventory.jsonl").open(encoding="utf-8") as inventory, (output/"asset_path_matches.csv").open(encoding="utf-8-sig",newline="") as csvfile:
        matches=csv.DictReader(csvfile)
        match=next(matches,None)
        for line in inventory:
            record=json.loads(line)
            layer=record["storage"]
            storage[layer]+=1
            totals["bytes"]+=record["bytes"]
            paths=set(record["candidate_source_paths"])
            visited=set()
            while match and match["local_asset_id"]==record["local_asset_id"]:
                path=match["source_path"].casefold()
                if match["local_path"]!=record["local_path"] or path not in paths or match["runtime_approved"]!="False":
                    raise ValueError(f"Conflicting CSV reference for {record['local_path']}")
                visited.add(path)
                totals["match_csv_rows"]+=1
                if match["reference_table"]:
                    assert int(match["reference_record_number"])>0 and match["reference_field"]
                    totals["reference_rows"]+=1
                    verified_reference_paths.add(path)
                match=next(matches,None)
            if paths!=visited: raise ValueError(f"Inventory/CSV path mismatch for {record['local_path']}")
            if layer!="archive_member" or len(paths)!=1 or record["bytes"]>2*1024*1024: continue
            path=next(iter(paths))
            ext=Path(path).suffix
            if ext in {".mdl",".tmb",".tex",".scd",".exd"} and ext not in samples:
                archive,member=record["local_path"].split("!/",1)
                with zipfile.ZipFile(root/archive) as zf:
                    payload=zf.read(member)
                crc=f"{zlib.crc32(payload):08x}"
                if len(payload)!=record["bytes"] or crc!=record["metadata"]["content_crc32"]:
                    raise ValueError(f"Sample data differs for {member}")
                samples[ext]=dict(source_path=path,local_path=record["local_path"],bytes=len(payload),crc32=crc)
        if match: raise ValueError("CSV includes records without an inventory identity")
    if dict(storage)!=summary["storage_counts"] or any(value!=summary[key] for key,value in totals.items()):
        raise ValueError("Export summary does not match independent output counts")
    if len(samples)!=5: raise ValueError("Could not verify the five native formats")
    _,refs,explicit,icons=path_specs(reference)
    if len(verified_reference_paths)!=summary["reference_unique_paths_matched"] or set(verified_reference_paths)-refs.keys():
        raise ValueError("Published CSV paths differ from the reference source")
    summary["reference_explicit_paths_matched"]=len(explicit & verified_reference_paths)
    summary["reference_icon_paths_matched"]=len(icons & verified_reference_paths)
    unresolved=[]
    for path in sorted(refs.keys()-verified_reference_paths):
        _,table,rid,field,number,rule=refs[path][0]
        unresolved.append(dict(path=path,source_table=table,source_row_id=rid,source_field=field,
            source_record_number=number,derivation=rule,reference_count=len(refs[path]),status="no_confirmed_local_path_match"))
    summary["unresolved_reference_paths"]=unresolved
    summary["output_check"]={"inventory_records":sum(storage.values()),"matches_and_links_checked":totals["match_csv_rows"],
        "checked_sample_payloads":list(samples.values()),"catalog_payload_scan":False}
    staged=summary_path.with_suffix(".checking.tmp")
    staged.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n","utf-8")
    os.replace(staged,summary_path)
    print(f"Verified {sum(storage.values())} inventory rows, {totals['match_csv_rows']} path rows and {len(samples)} sample payloads.",flush=True)


def build(output, reference):
    config = load_json(PROJECT/"config/project.json")
    root = Path(config["source_export"])
    install = Path(config["source_install"])
    if output.is_relative_to(install.resolve()) or output.is_relative_to(reference.resolve()):
        raise ValueError("Choose an output folder outside the game installation and reference pack")
    dbfile = PROJECT/config["catalog"]
    db = sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    db.execute("BEGIN")
    archives = list(db.execute("SELECT * FROM archives ORDER BY id"))
    metadata = dict(db.execute("SELECT key,value FROM metadata"))
    report = load_json(root/"summary.json")
    build_id = report["version"].strip()
    if Path(metadata["export_root"])!=root or build_id!=metadata["source_version"] or build_id!=(install/"game/ffxivgame.ver").read_text().strip():
        raise ValueError("Catalog, extraction summary, or installed build differs")
    for a in archives:
        path = Path(a["path"])
        for source, size, mtime in ((path,a["size"],a["mtime_ns"]), (path.with_suffix(".csv"),a["manifest_size"],a["manifest_mtime_ns"])):
            stat = source.stat()
            if stat.st_size!=size or stat.st_mtime_ns!=mtime: raise ValueError(f"Catalog input changed: {source}")
    lib,refs,explicit,icons = path_specs(reference)
    loose = local_files(root)
    candidates = set(refs)
    known = defaultdict(dict)
    archive_ids = {(a["repo"],a["pack"]):a["id"] for a in archives}
    for path,repo,pack,prefix in db.execute("SELECT path,repo,pack,member_prefix FROM known_paths"):
        native = path.casefold()
        known[archive_ids[repo,pack]].setdefault(prefix, set()).add(native)
        candidates.add(native)
    candidates.update(p.casefold() for p, in db.execute("SELECT DISTINCT target_path FROM dependencies"))
    loose_paths = {p.relative_to(root).as_posix():loose_native(p.relative_to(root).as_posix()) for p in loose}
    candidates.update(path for path,_ in loose_paths.values() if path)
    resolved = resolve_indexes(install/"game/sqpack", archives, candidates)
    print(f"{len(archives)} source archives, {len(refs)} public reference paths, {len(resolved)} paired index locators.",flush=True)
    totals, types, extensions, states, layers, modes = (Counter() for _ in range(6))
    classification = Counter()
    ambiguity = 0
    matched_refs = set()
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output,prefix=".building-") as temp:
        tmp = Path(temp)
        with (tmp/"asset_inventory.jsonl").open("w",encoding="utf-8",newline="\n") as inventory, (tmp/"asset_path_matches.csv").open("w",encoding="utf-8-sig",newline="") as csvfile:
            writer=csv.writer(csvfile)
            writer.writerow(MATCH_COLUMNS)
            def emit(relative, size, ext, format_hint, storage, found, details):
                nonlocal ambiguity
                local_id = "path_"+hashlib.sha256(relative.encode("utf-8")).hexdigest()[:24]
                identity = sorted(found)
                if len(identity)>1:
                    state="ambiguous_source_paths"
                    ambiguity+=1
                elif identity:
                    state="path_identity_matched_pending_binding"
                else:
                    state="path_unmapped" if storage=="archive_member" else "not_in_current_reference_index"
                linked = any(p in refs for p in identity)
                if linked: totals["records_with_reference"]+=1
                for p in identity:
                    source_kind=found[p]
                    modes[source_kind]+=1
                    if p not in refs:
                        writer.writerow((local_id,relative,p,source_kind,None,None,None,False,None,None))
                        totals["match_csv_rows"]+=1
                    else:
                        matched_refs.add(p)
                        for spelling,table,rid,field,number,rule in refs[p]:
                            writer.writerow((local_id,relative,spelling,source_kind,table,rid,field,False,number,rule))
                            totals["match_csv_rows"]+=1
                            totals["reference_rows"]+=1
                entry={"local_asset_id":local_id,"local_path":relative,"bytes":size,"extension":ext,
                       "asset_type_hint":format_hint,"sha256":None,"storage":storage,"source_client_build":build_id,
                       "match_status":state,"candidate_source_paths":identity,"match_evidence_types":sorted(set(found.values())),
                       "reference_path_matched":linked,"metadata":details,"runtime_approved":False}
                inventory.write(json.dumps(entry,ensure_ascii=False,separators=(",",":"))+"\n")
                totals["files"]+=1
                totals["bytes"]+=size
                totals[storage+"_bytes"]+=size
                layers[storage]+=1
                types[format_hint]+=1
                extensions[ext]+=1
                states[state]+=1
            for a in archives:
                label=Path(a["path"]).relative_to(root).as_posix()+"!/"
                count=0
                for row in db.execute("""SELECT x.id,x.member,x.path_hash,x.suffix,x.source_dat,x.source_offset,x.raw_size,
                    x.compressed_size,x.crc32,x.kind,c.format,c.confidence FROM assets x
                    LEFT JOIN classifications c ON c.asset_id=x.id WHERE archive_id=? ORDER BY x.id""",(a["id"],)):
                    aid,member,crc,ext,dat,offset,size,compressed,content_crc,kind,fmt,confidence=row
                    slot=int(dat.rsplit(".dat",1)[1])
                    loc=(offset//8)|(slot<<1)
                    found={p:"paired_sqpack_indexes_and_exported_locator" for p in resolved.get((a["id"],loc,int(crc,16)),())}
                    prefix=member if member.startswith("synonyms/") else member.rsplit(".",1)[0]
                    for p in known[a["id"]].get(prefix,()):
                        if game_crc(p)!=int(crc,16): raise ValueError(f"Catalog path hash mismatch {p}")
                        found[p]="named_synonym_in_archive" if member.startswith("synonyms/") else "export_resource_path_map"
                    details={"catalog_id":aid,"path_crc32":crc,"content_crc32":content_crc,"sqpack_kind":kind,
                             "source_dat":dat.replace("\\","/"),"dat_offset":offset,"zip_compressed_bytes":compressed}
                    if fmt:
                        details.update(scanner_format=fmt,scanner_confidence=confidence)
                        classification[fmt]+=1
                    hint=lib.EXT_TYPES.get(ext,ext.lstrip(".") or "unclassified")
                    if ext==".bin" and fmt and fmt!="unknown": hint=lib.EXT_TYPES.get("."+fmt.lower(),fmt.lower())
                    emit(label+member,size,ext,hint,"archive_member",found,details)
                    count+=1
                if count!=a["entry_count"]: raise ValueError(f"Wrong archive count for {a['pack']}")
            if layers["archive_member"]!=report["files"] or totals["archive_member_bytes"]!=report["bytes"]:
                raise ValueError("Export summary does not reconcile with member count and size")
            for path in loose:
                rel=path.relative_to(root).as_posix()
                native,method=loose_paths[rel]
                ext=path.suffix.lower()
                storage=("archive_container" if ext==".zip" else "exported_loose_asset" if native else "export_support_file")
                details=lib.metadata(path)
                if "metadata_read_error" in details: raise ValueError(f"Cannot read metadata for {path}")
                found={native:method} if native else {}
                emit(rel,path.stat().st_size,ext,lib.EXT_TYPES.get(ext,{"bk2":"bink_video","zip":"archive"}.get(ext[1:],ext[1:])),storage,found,details)
        summary={"asset_root":str(root),"source_client_build":build_id,"edition":"TW",
            "reference_server_patch":"7.3","reference_snapshot_commit":"8adc04cbe4eb469017025a80d9a439451805523d",
            "input_catalog":dbfile.relative_to(PROJECT).as_posix(),"reference_directory":str(reference.relative_to(PROJECT)) if reference.is_relative_to(PROJECT) else str(reference),
            "reference_file_manifest_sha256":fingerprint(reference/"FILE_MANIFEST.json"),"extraction_summary_sha256":fingerprint(root/"summary.json"),
            "export_tool_sha256":{p.name:fingerprint(p) for p in sorted(root.glob("*.py"))},
            "catalog_archive_count":len(archives),"archive_fingerprints_verified":len(archives),"storage_counts":dict(layers),
            **dict(totals),"bytes_counting":"Logical archive members, physical ZIP containers and other exported files are separate storage layers. Use archive_member_bytes for unique catalog payload bytes.",
            "asset_type_counts":dict(types),"extension_counts":dict(extensions),"path_match_counts":dict(states),"source_path_evidence_counts":dict(modes),
            "previous_scanner_classifications":dict(classification),"reference_explicit_unique_paths":len(explicit),
            "reference_icon_convention_unique_paths":len(icons),"reference_unique_paths":len(refs),"reference_unique_paths_matched":len(matched_refs),
            "reference_unique_paths_unmatched":len(refs.keys()-matched_refs),"ambiguous_records":ambiguity,
            "hashes_computed":False,"content_hash_policy":"SHA-256 null for asset payloads. Existing ZIP CRC32 is separate from SqPack path CRC32. No compressed payload was rescanned.",
            "duplicate_content_groups":None,"read_errors":[],"source_assets_modified":False,"runtime_bindings_automatically_approved":False,
            "scope":"The export root including loose files and logical ZIP members. Project conversion-cache is outside this export. Archive existence uses ZIP/CSV size and mtime stored by the original ZIP directory index. Loose files were enumerated directly.",
            "stages":{"file_inventory":"indexed","source_path":"per-record match_status","container_dependencies":"individual scanner evidence in assets.sqlite; this audit did not decode payloads","engine_import":"unverified_by_this_audit","event_binding":"unverified_by_this_audit","tc_in_game_comparison":"unverified_by_this_audit"},
            "unmatched_means":"A missing path match does not mean an asset is absent. Full and split SqPack hashes must agree on the DAT location. Numeric icons are table-derived candidates whose path identity was tested. No basename matching.",
            "reference_record_number":"One-based input record within the named reference-pack data table, counting data rows; JSONL takes precedence over JSON and CSV. It disambiguates repeated parent row IDs."}
        (tmp/"asset_inventory_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n","utf-8")
        for name in ("asset_inventory.jsonl","asset_path_matches.csv","asset_inventory_summary.json"):
            os.replace(tmp/name,output/name)
    db.close()
    print(json.dumps(dict(totals),ensure_ascii=False),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=DEFAULT_OUT)
    parser.add_argument("--reference",type=Path,default=REFERENCE)
    parser.add_argument("--verify-only",action="store_true",help="Reconcile the published JSONL and CSV and check five small source archive members")
    args=parser.parse_args()
    if not args.verify_only:
        build(args.out.resolve(),args.reference.resolve())
    verify_outputs(args.out.resolve(),args.reference.resolve())
