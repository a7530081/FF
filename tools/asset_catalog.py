"""Incremental local asset catalog and verified extraction cache.

Only metadata and requested resources are read from the immutable source export.
Use Python 3.11+ and the standard library. No source assets are uploaded.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import zipfile
import zlib


PROJECT = Path(__file__).resolve().parents[1]
SCHEMA_VERSION = 2
MEMBER_PATTERN = re.compile(r"^([0-9a-f]{8})_(\d+)_[0-9a-f]{12}(\.[a-z0-9]+)$")


def configuration() -> dict:
    config = json.loads((PROJECT / "config/project.json").read_text("utf-8-sig"))
    for key in ("catalog", "cache", "evidence"):
        config[key] = str(PROJECT / config[key])
    return config


def connect(path: Path | str) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=60)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version not in (0, 1, SCHEMA_VERSION):
        db.close()
        raise ValueError(f"Unsupported asset catalog schema version {version}")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS archives (
            id INTEGER PRIMARY KEY,
            repo TEXT NOT NULL,
            pack TEXT NOT NULL,
            path TEXT NOT NULL UNIQUE,
            size INTEGER NOT NULL,
            mtime_ns INTEGER NOT NULL,
            manifest_size INTEGER NOT NULL,
            manifest_mtime_ns INTEGER NOT NULL,
            entry_count INTEGER NOT NULL,
            indexed_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY,
            archive_id INTEGER NOT NULL REFERENCES archives(id) ON DELETE CASCADE,
            member TEXT NOT NULL,
            path_hash TEXT,
            suffix TEXT NOT NULL,
            kind INTEGER,
            source_dat TEXT,
            source_offset INTEGER,
            raw_size INTEGER NOT NULL,
            compressed_size INTEGER NOT NULL,
            crc32 TEXT NOT NULL,
            header_offset INTEGER NOT NULL,
            UNIQUE(archive_id, member)
        );
        CREATE INDEX IF NOT EXISTS assets_hash ON assets(path_hash);
        CREATE INDEX IF NOT EXISTS assets_suffix ON assets(suffix);
        CREATE TABLE IF NOT EXISTS known_paths (
            path_hash TEXT NOT NULL,
            path TEXT NOT NULL,
            repo TEXT NOT NULL,
            pack TEXT NOT NULL,
            member_prefix TEXT NOT NULL,
            PRIMARY KEY(path, repo, pack)
        );
        CREATE INDEX IF NOT EXISTS known_paths_hash ON known_paths(path_hash);
        CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS classifications (
            asset_id INTEGER PRIMARY KEY REFERENCES assets(id) ON DELETE CASCADE,
            format TEXT NOT NULL,
            confidence TEXT NOT NULL,
            evidence_json TEXT NOT NULL,
            scanner_version TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS classifications_format ON classifications(format);
        CREATE TABLE IF NOT EXISTS dependencies (
            source_asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
            target_path TEXT NOT NULL,
            target_hash TEXT NOT NULL,
            target_asset_id INTEGER REFERENCES assets(id) ON DELETE SET NULL,
            relation TEXT NOT NULL,
            evidence_json TEXT NOT NULL,
            PRIMARY KEY(source_asset_id, target_path, relation)
        );
        CREATE INDEX IF NOT EXISTS dependencies_target ON dependencies(target_asset_id);
    """)
    db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
    return db


def import_scan(db: sqlite3.Connection, path: Path) -> dict:
    """Import scanner evidence only if source CRC and sizes match the catalog."""
    scanner_path = PROJECT / "tools/asset_formats/scan_bins.py"
    with scanner_path.open("rb") as file:
        importer_scanner_hash = hashlib.file_digest(file, "sha256").hexdigest()
    with db:
        db.execute("DROP TABLE IF EXISTS temp.scan_stage")
        db.execute("""CREATE TEMP TABLE scan_stage (
            repo TEXT, pack TEXT, member TEXT, size INTEGER, crc32 TEXT,
            format TEXT, confidence TEXT, evidence_json TEXT, scanner_version TEXT,
            PRIMARY KEY(repo,pack,member))""")
        records = 0
        batch = []
        with path.open(encoding="utf-8-sig") as source:
            for line in source:
                if not line.strip():
                    continue
                row = json.loads(line)
                batch.append((row["repo"], row["pack"], row["member"], row["size"], row["crc32"],
                              row["format"], row["confidence"], json.dumps(row, ensure_ascii=False),
                              row.get("scanner_sha256", "unversioned-source-evidence")))
                records += 1
                if len(batch) >= 5000:
                    db.executemany("INSERT OR REPLACE INTO scan_stage VALUES(?,?,?,?,?,?,?,?,?)", batch)
                    batch.clear()
        db.executemany("INSERT OR REPLACE INTO scan_stage VALUES(?,?,?,?,?,?,?,?,?)", batch)
        matches = db.execute("""
            SELECT COUNT(*) FROM scan_stage s JOIN archives r ON r.repo=s.repo AND r.pack=s.pack
            JOIN assets a ON a.archive_id=r.id AND a.member=s.member
            WHERE a.raw_size=s.size AND a.crc32=s.crc32
        """).fetchone()[0]
        unique_records = db.execute("SELECT COUNT(*) FROM scan_stage").fetchone()[0]
        if matches != unique_records:
            raise ValueError(f"Scanner evidence does not match current assets: {matches}/{unique_records}")
        db.execute("""
            INSERT INTO classifications(asset_id,format,confidence,evidence_json,scanner_version)
            SELECT a.id,s.format,s.confidence,s.evidence_json,s.scanner_version
            FROM scan_stage s JOIN archives r ON r.repo=s.repo AND r.pack=s.pack
            JOIN assets a ON a.archive_id=r.id AND a.member=s.member
            WHERE a.raw_size=s.size AND a.crc32=s.crc32
            ON CONFLICT(asset_id) DO UPDATE SET format=excluded.format,
                confidence=excluded.confidence,evidence_json=excluded.evidence_json,
                scanner_version=excluded.scanner_version
        """)
        # Only the scanner's embedded path strings become dependency candidates.
        # A target is bound when its CRC path hash resolves to one asset, preserving
        # ambiguous or absent references instead of silently choosing a resource.
        observed = db.execute("""
            SELECT a.id,s.evidence_json FROM scan_stage s
            JOIN archives r ON r.repo=s.repo AND r.pack=s.pack
            JOIN assets a ON a.archive_id=r.id AND a.member=s.member
        """)
        dependency_count = 0
        for asset_id, evidence in observed:
            row = json.loads(evidence)
            for native_path in row.get("dependencies", []):
                if not isinstance(native_path, str):
                    raise ValueError("Dependency paths must be source strings")
                path_hash = f"{zlib.crc32(native_path.lower().encode()) ^ 0xffffffff:08x}"
                candidates = db.execute("SELECT id FROM assets WHERE path_hash=?", (path_hash,)).fetchall()
                target_id = candidates[0][0] if len(candidates) == 1 else None
                db.execute("""
                    INSERT INTO dependencies VALUES(?,?,?,?,?,?)
                    ON CONFLICT(source_asset_id,target_path,relation) DO UPDATE SET
                      target_hash=excluded.target_hash,target_asset_id=excluded.target_asset_id,
                      evidence_json=excluded.evidence_json
                """, (asset_id, native_path, path_hash, target_id, "embedded-path",
                      json.dumps({"scanner_version": row.get("scanner_sha256", "unversioned-source-evidence"),
                                  "matches": len(candidates)})))
                dependency_count += 1
        db.execute("DROP TABLE scan_stage")
    return {"records_read": records, "unique_records": unique_records,
            "verified_assets": matches, "dependency_observations": dependency_count,
            "scanner_sha256_at_import": importer_scanner_hash}


def dependency_graph(db: sqlite3.Connection, asset_id: int) -> dict:
    asset = dict(asset_record(db, asset_id))
    classification = db.execute("SELECT * FROM classifications WHERE asset_id=?", (asset_id,)).fetchone()
    return {"asset": asset, "classification": dict(classification) if classification else None,
            "dependencies": [dict(row) for row in db.execute(
                "SELECT * FROM dependencies WHERE source_asset_id=? ORDER BY target_path", (asset_id,))]}


def source_manifest(path: Path) -> dict[str, dict]:
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if row["archive_file"] and row["status"].startswith("ok"):
                if row["archive_file"] in rows:
                    raise ValueError(f"Duplicate source manifest member in {path}")
                rows[row["archive_file"]] = row
    return rows


def index_archive(db: sqlite3.Connection, path: Path, force: bool = False) -> bool:
    stat = path.stat()
    manifest_path = path.with_suffix(".csv")
    manifest_stat = manifest_path.stat()
    previous = db.execute("SELECT * FROM archives WHERE path=?", (str(path),)).fetchone()
    fingerprint = (stat.st_size, stat.st_mtime_ns, manifest_stat.st_size, manifest_stat.st_mtime_ns)
    if previous and not force:
        previous_fingerprint = tuple(previous[key] for key in (
            "size", "mtime_ns", "manifest_size", "manifest_mtime_ns"))
        if fingerprint == previous_fingerprint:
            return False

    source_rows = source_manifest(manifest_path)
    with zipfile.ZipFile(path) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        if len(source_rows) != len(infos):
            raise ValueError(f"ZIP/CSV member count mismatch for {path}: {len(infos)} vs {len(source_rows)}")
        with db:
            # Each archive replacement is one transaction, including its metadata.
            # A crash preserves the previous committed archive and its asset IDs.
            db.execute("DELETE FROM archives WHERE path=?", (str(path),))
            cursor = db.execute("""
                INSERT INTO archives(repo,pack,path,size,mtime_ns,manifest_size,
                                     manifest_mtime_ns,entry_count,indexed_at)
                VALUES(?,?,?,?,?,?,?,?,?)
            """, (path.parent.name, path.stem, str(path), *fingerprint, len(infos),
                  dt.datetime.now(dt.timezone.utc).isoformat()))
            archive_id = cursor.lastrowid
            batch = []
            for info in infos:
                row = source_rows.get(info.filename)
                if row is None or int(row["bytes"]) != info.file_size:
                    raise ValueError(f"Missing or inconsistent source metadata: {path}/{info.filename}")
                if info.flag_bits & 1:
                    raise ValueError(f"Encrypted member is unsupported: {info.filename}")
                batch.append((archive_id, info.filename, row["hash"], Path(info.filename).suffix.lower(),
                              int(row["kind"]), row["source_dat"], int(row["offset"]), info.file_size,
                              info.compress_size, f"{info.CRC:08x}", info.header_offset))
                if len(batch) >= 5000:
                    insert_assets(db, batch)
                    batch.clear()
            insert_assets(db, batch)
    return True


def insert_assets(db: sqlite3.Connection, rows: list[tuple]) -> None:
    db.executemany("""
        INSERT INTO assets(archive_id,member,path_hash,suffix,kind,source_dat,source_offset,
                           raw_size,compressed_size,crc32,header_offset)
        VALUES(?,?,?,?,?,?,?,?,?,?,?)
    """, rows)


def import_known_paths(db: sqlite3.Connection, root: Path) -> None:
    source = root / "resource-paths.csv"
    values = []
    with source.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            key = f"{zlib.crc32(row['game_path'].lower().encode()) ^ 0xffffffff:08x}"
            values.append((key, row["game_path"], row["repo"], Path(row["zip"]).stem,
                           row["member_name_prefix"]))
    # Synonym entries preserve exact source paths, without guessing a suffix.
    for row in db.execute("""
        SELECT a.path_hash,a.member,r.repo,r.pack FROM assets a
        JOIN archives r ON r.id=a.archive_id WHERE a.member LIKE 'synonyms/%'
    """):
        values.append((row["path_hash"], row["member"][9:], row["repo"], row["pack"], row["member"]))
    with db:
        db.execute("DELETE FROM known_paths")
        db.executemany("INSERT OR IGNORE INTO known_paths VALUES(?,?,?,?,?)", values)


def build(db: sqlite3.Connection, root: Path, force: bool = False) -> dict:
    report = json.loads((root / "summary.json").read_text("utf-8-sig"))
    archive_paths = [root / pack["repo"] / (pack["pack"] + ".zip") for pack in report["packs"]]
    changed = 0
    for path in archive_paths:
        if index_archive(db, path, force):
            changed += 1
            print(f"Indexed {path.parent.name}/{path.stem}", flush=True)
    expected_paths = {str(path) for path in archive_paths}
    actual_paths = {row[0] for row in db.execute("SELECT path FROM archives")}
    if actual_paths - expected_paths:
        raise ValueError("Catalog contains archives outside the current export manifest")
    import_known_paths(db, root)
    counts = stats(db)
    if counts["assets"] != report["files"] or counts["raw_bytes"] != report["bytes"]:
        raise ValueError(f"Catalog/export totals disagree: {counts}")
    with db:
        db.execute("INSERT OR REPLACE INTO metadata VALUES('export_root',?)", (str(root),))
        db.execute("INSERT OR REPLACE INTO metadata VALUES('source_version',?)", (report["version"],))
    return {"changed_archives": changed, **counts}


def stats(db: sqlite3.Connection) -> dict:
    totals = db.execute("SELECT COUNT(*),COALESCE(SUM(raw_size),0) FROM assets").fetchone()
    return {
        "archives": db.execute("SELECT COUNT(*) FROM archives").fetchone()[0],
        "assets": totals[0],
        "raw_bytes": totals[1],
        "known_paths": db.execute("SELECT COUNT(*) FROM known_paths").fetchone()[0],
        "suffixes": {row[0]: row[1] for row in db.execute(
            "SELECT suffix,COUNT(*) FROM assets GROUP BY suffix ORDER BY COUNT(*) DESC")},
    }


def asset_record(db: sqlite3.Connection, asset_id: int) -> sqlite3.Row:
    row = db.execute("""
        SELECT a.*,r.path AS archive_path,r.size AS archive_size,r.mtime_ns AS archive_mtime_ns,
               r.repo,r.pack FROM assets a JOIN archives r ON r.id=a.archive_id WHERE a.id=?
    """, (asset_id,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown asset ID {asset_id}")
    return row


def materialize(db: sqlite3.Connection, asset_id: int, cache: Path) -> dict:
    row = asset_record(db, asset_id)
    archive_path = Path(row["archive_path"])
    stat = archive_path.stat()
    if (stat.st_size, stat.st_mtime_ns) != (row["archive_size"], row["archive_mtime_ns"]):
        raise ValueError("Source archive changed. Rebuild the catalog before materializing it.")
    # Cache names are generated from metadata, never from untrusted archive paths.
    identity = hashlib.sha256(json.dumps([
        str(archive_path), stat.st_size, stat.st_mtime_ns, row["member"], row["crc32"]
    ]).encode()).hexdigest()
    folder = cache / identity[:2]
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / (identity + row["suffix"])
    manifest = folder / (identity + ".json")
    if output.exists() and manifest.exists():
        try:
            old = json.loads(manifest.read_text("utf-8"))
        except (ValueError, UnicodeError):
            old = {}
        if output.stat().st_size == row["raw_size"] and old.get("sha256"):
            with output.open("rb") as payload:
                if hashlib.file_digest(payload, "sha256").hexdigest() == old["sha256"]:
                    return {**old, "cache_hit": True}
    temporary = None
    try:
        digest = hashlib.sha256()
        crc = 0
        length = 0
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as target:
            temporary = Path(target.name)
            with zipfile.ZipFile(archive_path) as archive, archive.open(row["member"]) as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    target.write(chunk)
                    digest.update(chunk)
                    crc = zlib.crc32(chunk, crc)
                    length += len(chunk)
            target.flush()
            os.fsync(target.fileno())
        if length != row["raw_size"] or f"{crc:08x}" != row["crc32"]:
            raise ValueError("Requested asset failed CRC/size verification")
        record = {
            "asset_id": asset_id, "repo": row["repo"], "pack": row["pack"],
            "archive": str(archive_path), "member": row["member"], "output": str(output),
            "source_dat": row["source_dat"], "source_offset": row["source_offset"],
            "raw_bytes": length, "crc32": row["crc32"], "sha256": digest.hexdigest(),
        }
        os.replace(temporary, output)
        temporary = None
        # A crash between these two replacements leaves a payload that will be
        # regenerated and revalidated. A manifest never points to partial bytes.
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as target:
            temporary = Path(target.name)
            json.dump(record, target, ensure_ascii=False, indent=2)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary, manifest)
        temporary = None
        return {**record, "cache_hit": False}
    finally:
        if temporary is not None:
            with contextlib.suppress(FileNotFoundError):
                temporary.unlink()


def search(db: sqlite3.Connection, text: str, limit: int, suffix: str | None) -> list[dict]:
    if not 1 <= limit <= 1000:
        raise ValueError("Search limit must be between 1 and 1000")
    clause = "a.suffix=?" if suffix else "1=1"
    params = [suffix] if suffix else []
    # A normal file path gets a fast hash lookup. The path table also supports
    # substring discovery of source names that have already been recovered.
    if "/" in text and "." in text:
        clause += " AND a.path_hash=?"
        params.append(f"{zlib.crc32(text.lower().encode()) ^ 0xffffffff:08x}")
    elif text:
        clause += " AND (a.member LIKE ? OR a.path_hash=? OR a.id IN (SELECT a2.id FROM assets a2 " \
                  "JOIN known_paths p ON p.path_hash=a2.path_hash WHERE p.path LIKE ?))"
        params.extend(["%" + text + "%", text.lower(), "%" + text + "%"])
    params.append(limit)
    return [dict(row) for row in db.execute(f"""
        SELECT a.id,r.repo,r.pack,a.member,a.raw_size,a.suffix,a.crc32,
          (SELECT GROUP_CONCAT(p.path,' | ') FROM known_paths p
           WHERE p.path_hash=a.path_hash AND p.repo=r.repo AND p.pack=r.pack) AS known_paths
        FROM assets a JOIN archives r ON r.id=a.archive_id
        WHERE {clause} ORDER BY a.id LIMIT ?
    """, params)]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    config = configuration()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path(config["catalog"]))
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("build")
    command.add_argument("--root", type=Path, default=Path(config["source_export"]))
    command.add_argument("--force", action="store_true")
    commands.add_parser("stats")
    command = commands.add_parser("search")
    command.add_argument("text", nargs="?", default="")
    command.add_argument("--suffix")
    command.add_argument("--limit", type=int, default=20)
    command = commands.add_parser("materialize")
    command.add_argument("asset_id", type=int)
    command.add_argument("--cache", type=Path, default=Path(config["cache"]))
    command = commands.add_parser("import-scan")
    command.add_argument("path", type=Path)
    command = commands.add_parser("dependencies")
    command.add_argument("asset_id", type=int)
    args = parser.parse_args()
    with contextlib.closing(connect(args.db)) as db:
        if args.command == "build":
            result = build(db, args.root.resolve(), args.force)
        elif args.command == "stats":
            result = stats(db)
        elif args.command == "search":
            result = search(db, args.text, args.limit, args.suffix)
        elif args.command == "import-scan":
            result = import_scan(db, args.path)
        elif args.command == "dependencies":
            result = dependency_graph(db, args.asset_id)
        else:
            result = materialize(db, args.asset_id, args.cache)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
