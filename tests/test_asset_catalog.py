"""Regression checks for source provenance, incremental rebuilds and atomic caches."""
from concurrent.futures import ThreadPoolExecutor
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile


MODULE_PATH = Path(__file__).resolve().parents[1] / "tools/asset_catalog.py"
SPEC = importlib.util.spec_from_file_location("asset_catalog", MODULE_PATH)
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)


class AssetCatalogTests(unittest.TestCase):
    def setUp(self):
        test_root = MODULE_PATH.parents[1] / "state/test-work"
        test_root.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=test_root)
        self.root = Path(self.temporary.name)
        self.archive = self.root / "ffxiv/040000.zip"
        self.archive.parent.mkdir()
        self.member = "12345678_0_000000000080.mdl"
        self.payload = b"realistic-model-fixture\x00" * 3000
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as file:
            file.writestr(self.member, self.payload)
        self.write_manifest()
        self.database = self.root / "catalog.sqlite"
        self.db = catalog.connect(self.database)

    def tearDown(self):
        self.db.close()
        self.temporary.cleanup()

    def write_manifest(self, incorrect_size=False):
        with self.archive.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["hash", "archive_file", "source_dat", "offset", "kind", "bytes", "status"])
            writer.writerow(["12345678", self.member, "game/sqpack/ffxiv/040000.win32.dat0",
                             128, 3, len(self.payload) + int(incorrect_size), "ok"])

    def first_asset(self):
        return self.db.execute("SELECT id FROM assets").fetchone()[0]

    def test_index_is_incremental_and_retains_source_offsets(self):
        self.assertTrue(catalog.index_archive(self.db, self.archive))
        first = self.first_asset()
        self.assertFalse(catalog.index_archive(self.db, self.archive))
        row = catalog.asset_record(self.db, first)
        self.assertEqual(row["source_offset"], 128)
        self.assertEqual(row["raw_size"], len(self.payload))

    def test_failed_replacement_rolls_back_archive_and_assets(self):
        catalog.index_archive(self.db, self.archive)
        original = dict(catalog.asset_record(self.db, self.first_asset()))
        self.write_manifest(incorrect_size=True)
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            catalog.index_archive(self.db, self.archive)
        self.assertEqual(dict(catalog.asset_record(self.db, self.first_asset())), original)

    def test_cache_repairs_corrupt_payload_and_manifest(self):
        catalog.index_archive(self.db, self.archive)
        cache = self.root / "cache"
        first = catalog.materialize(self.db, self.first_asset(), cache)
        self.assertFalse(first["cache_hit"])
        second = catalog.materialize(self.db, self.first_asset(), cache)
        self.assertTrue(second["cache_hit"])
        Path(first["output"]).write_bytes(b"x" * len(self.payload))
        repaired = catalog.materialize(self.db, self.first_asset(), cache)
        self.assertFalse(repaired["cache_hit"])
        self.assertEqual(Path(repaired["output"]).read_bytes(), self.payload)
        manifest = next(cache.rglob("*.json"))
        manifest.write_text("{broken", encoding="utf-8")
        catalog.materialize(self.db, self.first_asset(), cache)
        self.assertEqual(json.loads(manifest.read_text())["sha256"], first["sha256"])

    def test_changed_source_requires_reindexing(self):
        catalog.index_archive(self.db, self.archive)
        with zipfile.ZipFile(self.archive, "a") as file:
            file.writestr("new.bin", b"new")
        with self.assertRaisesRegex(ValueError, "Source archive changed"):
            catalog.materialize(self.db, self.first_asset(), self.root / "cache")

    def test_concurrent_readers_materialize_complete_identical_bytes(self):
        catalog.index_archive(self.db, self.archive)
        asset_id = self.first_asset()

        def run(_):
            db = catalog.connect(self.database)
            try:
                return catalog.materialize(db, asset_id, self.root / "cache")
            finally:
                db.close()

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(run, range(8)))
        self.assertEqual(len({record["sha256"] for record in results}), 1)
        self.assertEqual(Path(results[0]["output"]).read_bytes(), self.payload)
        self.assertEqual(len(list((self.root / "cache").rglob("*.mdl"))), 1)
        self.assertFalse(any(path.name.startswith("tmp") for path in (self.root / "cache").rglob("*")))


if __name__ == "__main__":
    unittest.main()
