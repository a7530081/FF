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
