"""Offline regression tests. Only synthetic files under a temporary directory."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build


class MsqPreflightChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.index = self.root / "data/original-client/quests/msq-batch/index.json"
        self.digest = build.hashlib.sha256(b"{}\n").hexdigest()
        self.pins = {
            "IndexHash": ("src/Reimagined.Runs/MsqBatchCatalog.cs", f'    public const string IndexHash = "{self.digest}";'),
            "INDEX_SHA256": ("work/original-client-run/msq_runtime.py", f"INDEX_SHA256 = '{self.digest}'\nraise AssertionError"),
            "MSQ_CURRENT_INDEX": ("work/codex/integration/dependencies/verify.py",
                                  f'MSQ_PREVIOUS_INDEX = "{"0" * 64}"\nMSQ_CURRENT_INDEX = "{self.digest}"'),
        }

    def batch(self):
        self.index.parent.mkdir(parents=True)
        self.index.write_bytes(b"{}\r\n")
        for name, text in self.pins.values():
            path = self.root / name
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")

    def test_core_only_or_complete_batch(self):
        build.msq_preflight(self.root)
        self.batch()
        build.msq_preflight(self.root)
        self.index.unlink()
        with self.assertRaisesRegex(SystemExit, "index.json"):
            build.msq_preflight(self.root)

    def test_each_pin_required(self):
        self.batch()
        for key, (name, text) in self.pins.items():
            with self.subTest(key=key):
                path = self.root / name
                path.write_text(text.replace(self.digest, "1" * 64), encoding="utf-8")
                with self.assertRaisesRegex(SystemExit, key):
                    build.msq_preflight(self.root)
                path.write_text(text, encoding="utf-8")

    def test_previous_or_duplicate_current_is_insufficient(self):
        self.batch()
        name, text = self.pins["MSQ_CURRENT_INDEX"]
        for invalid in (f'MSQ_PREVIOUS_INDEX = "{self.digest}"', text + "\n" + text):
            (self.root / name).write_text(invalid, encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "MSQ_CURRENT_INDEX"):
                build.msq_preflight(self.root)

    def test_changed_index_stops_before_build(self):
        self.batch()
        self.index.write_bytes(b"[]\n")
        for args in ([], ["--publish"]):
            with patch.object(build, "ROOT", self.root), patch.object(build.sys, "argv", ["build.py", *args]), \
                    patch.object(build, "duty_hashes", side_effect=AssertionError):
                with self.assertRaisesRegex(SystemExit, "MSQ index.json mismatch"):
                    build.main()


class PackageChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        names = ["Reimagined." + m + ".dll" for m in build.run.SERVER_MODULES if m != "Domain"]
        names.extend([build.HOST + ".deps.json", build.HOST + ".runtimeconfig.json"])
        hashes = {name: build.hashlib.sha256(name.encode()).hexdigest() for name in names}
        self.target = root / build.release_id(hashes)
        self.target.mkdir()
        for name in names:
            (self.target / name).write_bytes(name.encode())
        self.file = self.target / names[0]
        self.manifest = dict(release=self.target.name, sha256=hashes,
                             selftest="SELFTEST 384/384", runtime="dotnet8 + aspnetcore8")
        self.write_manifest()

    def write_manifest(self):
        (self.target / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def upgrade(self):
        self.root = self.target.parent
        for name in build.DUTY_FILES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"{}")
        external = build.duty_hashes(self.root)
        release = build.release_id(self.manifest["sha256"], external)
        self.target = self.target.rename(self.root / release)
        self.manifest.update(profile=build.PROFILE, externalSha256=external, release=release)
        self.write_manifest()
        self.data = self.root / "data/original-client/spawns/encounters"

    def test_current(self):
        self.upgrade()
        self.assertEqual(len(self.manifest["externalSha256"]), 40)
        for source in ("spawns/encounters/duty-hp-cohorts.json","spawns/encounters/1048.json",
                       "duties/cfc-4.json","duties/cfc-8.json","duties/cfc-830.json"):
            self.assertIn("data/original-client/"+source,self.manifest["externalSha256"])
        self.assertEqual(len(list(self.target.iterdir())), 8)
        build.verify_package(self.target, self.root)

    def test_current_not_downgradable(self):
        self.upgrade()
        del self.manifest["profile"], self.manifest["externalSha256"]
        self.write_manifest()
        self.assertRaises(SystemExit, build.verify_package, self.target, self.root)

    def test_missing_rules(self):
        self.upgrade()
        (self.data / "duty-cast-rules.json").unlink()
        self.assertRaises(SystemExit, build.verify_package, self.target, self.root)

    def test_empty_input(self):
        self.upgrade()
        (self.data / "1036.hp.json").write_bytes(b"")
        self.assertRaises(SystemExit, build.duty_hashes, self.root)

    def test_changed_data_rejected_even_with_manifest_update(self):
        self.upgrade()
        (self.data / "1039.json").write_bytes(b"[]")
        self.assertRaises(SystemExit, build.verify_package, self.target, self.root)
        hashes = build.duty_hashes(self.root)
        self.assertNotEqual(build.release_id(self.manifest["sha256"], hashes), self.target.name)
        self.manifest["externalSha256"] = hashes
        self.write_manifest()
        self.assertRaises(SystemExit, build.verify_package, self.target, self.root)

    def test_smaller_or_redirected_scope_even_with_new_id(self):
        self.upgrade()
        pinned = self.manifest["externalSha256"]
        del pinned["data/original-client/duties/cfc-1.json"]
        for extra in (False, True):
            if extra:
                pinned["../other.json"] = "0" * 64
            release = build.release_id(self.manifest["sha256"], pinned)
            self.target = self.target.rename(self.root / release)
            self.manifest["release"] = release
            self.write_manifest()
            self.assertRaises(SystemExit, build.verify_package, self.target, self.root)

    def test_untracked_sidecar(self):
        self.upgrade()
        (self.data / "1047.hp.json").write_bytes(b"{}")
        self.assertRaises(SystemExit, build.verify_package, self.target, self.root)

    def test_duplicate_field(self):
        self.upgrade()
        path = self.target / "manifest.json"
        path.write_text('{"profile":"unknown",' + json.dumps(self.manifest)[1:], encoding="utf-8")
        self.assertRaises(SystemExit, build.verify_package, self.target, self.root)

    def test_clean(self):
        build.verify_package(self.target)

    def test_verify_skips_source_preflight(self):
        with patch.object(build.sys, "argv", ["build.py", "--verify", self.target.name]), \
                patch.object(build, "release_path", return_value=self.target), \
                patch.object(build, "msq_preflight", side_effect=AssertionError):
            build.main()

    def test_changed_even_with_updated_manifest(self):
        self.file.write_bytes(b"changed")
        self.manifest["sha256"][self.file.name] = build.sha(self.file)
        self.write_manifest()
        self.assertRaises(SystemExit, build.verify_package, self.target)

    def test_incomplete(self):
        self.manifest["selftest"] = "SELFTEST 383/384"
        self.write_manifest()
        self.assertRaises(SystemExit, build.verify_package, self.target)

    def test_extra(self):
        (self.target / "extra").touch()
        self.assertRaises(SystemExit, build.verify_package, self.target)

    def test_missing(self):
        self.file.unlink()
        self.assertRaises(SystemExit, build.verify_package, self.target)

    def test_invalid_name(self):
        self.assertRaises(SystemExit, build.release_path, "../other")


if __name__ == "__main__":
    unittest.main()
