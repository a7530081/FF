"""Produce a bounded, evidence-based asset capability audit from the local catalog."""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

from asset_catalog import PROJECT, configuration, connect


def make_audit(database: Path) -> dict:
    with connect(database) as db:
        total = db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        bins = db.execute("SELECT COUNT(*) FROM assets WHERE suffix='.bin'").fetchone()[0]
        scanned_bins = db.execute("""
            SELECT COUNT(*) FROM classifications c JOIN assets a ON c.asset_id=a.id
            WHERE a.suffix='.bin'
        """).fetchone()[0]
        identified = [dict(row) for row in db.execute("""
            SELECT c.format,c.confidence,COUNT(*) AS resources
            FROM classifications c JOIN assets a ON c.asset_id=a.id
            WHERE a.suffix='.bin' GROUP BY c.format,c.confidence ORDER BY resources DESC
        """)]
        dependency_counts = db.execute("""
            SELECT COUNT(*),SUM(target_asset_id IS NOT NULL),SUM(target_asset_id IS NULL)
            FROM dependencies
        """).fetchone()
        source_version = db.execute("SELECT value FROM metadata WHERE key='source_version'").fetchone()[0]
        source = db.execute("SELECT value FROM metadata WHERE key='export_root'").fetchone()[0]
        unversioned = db.execute("""
            SELECT COUNT(*) FROM classifications WHERE scanner_version='unversioned-source-evidence'
        """).fetchone()[0]
        evidence = {
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source_export": source,
            "source_version": source_version,
            "catalog_assets": total,
            "bin_resources": bins,
            "scanned_bin_resources": scanned_bins,
            "unscanned_bin_resources": bins - scanned_bins,
            "format_observations": identified,
            "unversioned_scan_records": unversioned,
            "dependencies": {"observed": dependency_counts[0], "uniquely_resolved": dependency_counts[1] or 0,
                             "missing_or_ambiguous": dependency_counts[2] or 0},
            "capabilities": {
                "verified_on_demand_extraction": "Engineering checks and four actual cached resources passed.",
                "original_mesh_and_material_render": "pending",
                "skeleton_animation_playback": "pending",
                "vfx_timeline_attachment": "pending",
                "original_scene_collision_and_environment": "pending",
                "native_audio_playback": "pending",
                "regional_gameplay_tables": "Sampled _tc rows; full semantic import pending.",
            },
            "limits": [
                "Native file suffixes are export labels, not semantic completeness evidence.",
                "Signature matches identify containers; they do not establish payload playback.",
                "Candidate formats require full structure validation before promotion.",
                "Embedded paths are dependency observations; relative or distant strings may be absent.",
                "Missing-or-ambiguous counts do not establish missing files in the source installation.",
            ],
        }
    with (PROJECT / "docs/MASTER-SPEC-V2.md").open("rb") as file:
        evidence["master_spec_sha256"] = hashlib.file_digest(file, "sha256").hexdigest()
    return evidence


def write_report(evidence: dict, path: Path) -> None:
    lines = [
        "# Asset capability audit", "",
        f"Source client version {evidence['source_version']}. Source assets remain local.", "",
        f"The catalog contains {evidence['catalog_assets']:,} resources. Of {evidence['bin_resources']:,} BIN resources, "
        f"{evidence['scanned_bin_resources']:,} have header evidence and {evidence['unscanned_bin_resources']:,} remain unscanned.",
        "", "## Observed BIN formats", "",
        "| Format | Evidence confidence | Resources |", "|---|---|---:|",
    ]
    for row in evidence["format_observations"]:
        lines.append(f"| {row['format']} | {row['confidence']} | {row['resources']:,} |")
    dependencies = evidence["dependencies"]
    lines += ["", "## Dependency evidence", "",
              f"Observed {dependencies['observed']:,} unique source-to-path relations. "
              f"Uniquely resolved {dependencies['uniquely_resolved']:,}; missing or ambiguous "
              f"{dependencies['missing_or_ambiguous']:,}.", "", "## Capability gates", "",
              "| Capability | Current evidence |", "|---|---|"]
    for capability, result in evidence["capabilities"].items():
        lines.append(f"| {capability} | {result} |")
    lines += ["", "## Evidence limits", ""]
    lines.extend("- " + limit for limit in evidence["limits"])
    lines += ["", f"Unversioned earlier scanner records: {evidence['unversioned_scan_records']:,}. "
              "Their source CRC/size was validated on import. Exact scanner source provenance remains unrecorded.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path(configuration()["catalog"]))
    args = parser.parse_args()
    evidence = make_audit(args.db)
    output = PROJECT / "evidence/asset-audit.json"
    output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(evidence, PROJECT / "docs/asset-audit.md")
    print(json.dumps({key: evidence[key] for key in [
        "catalog_assets", "bin_resources", "scanned_bin_resources", "unscanned_bin_resources", "dependencies"
    ]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
