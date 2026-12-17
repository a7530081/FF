"""Offline regression tests. Only synthetic files under a temporary directory."""
import json
from pathlib import Path
import tempfile
import unittest

import build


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
