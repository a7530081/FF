"""Negative tests for the read-only release audit. Uses no live directories or data."""
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_release as audit


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        self.mods = {"synthetic.dll": "f"*64}
        self.valid = {"modules": dict(self.mods),
                      "scenarios": [{"name": nm, "errors": [], "result": True}
                                    for nm in audit.host.NAMES]}

    def test_fresh_validation(self):
        with patch.object(audit.host, "validate", side_effect=lambda nm, r: [] if r["result"] else ["failed"]):
            self.assertEqual(len(audit.host.NAMES), len(audit.validate_scenarios(self.valid, self.mods)))
            for mutate in (
                lambda x: x.update(unknown=True),
                lambda x: x.pop("modules"),
                lambda x: x["modules"].clear(),
                lambda x: x["modules"].update(extra="a"*64),
                lambda x: x["modules"].update({"synthetic.dll": "a"*64}),
                lambda x: x["scenarios"].pop(),
                lambda x: x["scenarios"].append(x["scenarios"][0]),
                lambda x: x["scenarios"][0].update(name=x["scenarios"][1]["name"]),
                lambda x: x["scenarios"][0].update(name="../test"),
                lambda x: x["scenarios"][0].update(errors=["missing"]),
                lambda x: x["scenarios"][0].update(result=False),
                lambda x: x["scenarios"].__setitem__(0, "invalid"),
            ):
                bad = deepcopy(self.valid)
                mutate(bad)
                with self.assertRaises(audit.Invalid):
                    audit.validate_scenarios(bad, self.mods)

    def test_reject_unsafe_result_identifiers_before_access(self):
        for unsafe in ("../services-12345678", r"..\services-12345678", "services-12345678/path",
                       "services-12345678.", "services-12345678\n", "Services-12345678", None, ""):
            with patch.object(Path, "resolve", side_effect=AssertionError), self.assertRaises(audit.Invalid):
                audit.directory(Path(), unsafe, r"services-[a-z0-9_]{8}")

    def test_ambiguous_json(self):
        for data in (b'{"a":1,"a":2}', b'{"a":{"x":1,"x":2}}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.assertRaises((ValueError, SystemExit)):
                audit.document(data)

    def test_bad_fingerprint_or_label_stops_before_disk(self):
        for expected, label in (("0"*63, "a"*8), ("x"*64, "a"*8), ("0"*64, "HEAD")):
            with patch.object(audit.package, "release_path", side_effect=AssertionError), self.assertRaises(audit.Invalid):
                audit.inspect_release("candidate", "", "", expected, "profile", label)


class SessionChecks(unittest.TestCase):
    """Use a complete synthetic package and a tiny scenario set, never a real session."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        suite = self.root / "work/e27/suite"
        self.session = "live-a1b2c3d4"
        self.folder = self.root / "work/codex/cache" / self.session
        self.stage = "v2-12345678"
        self.results = "services-abcdefgh"
        self.revision = "12345678" + "a"*32
        self.external = "b"*64
        self.files = self.folder / "pin.json"
        self.built = suite / self.stage / "package"
        self.logs = suite / "results" / self.results

        for module, name, value in (
                (audit.host, "ROOT", self.root), (audit.host, "SUITE", suite),
                (audit.host, "NAMES", ("combined",)), (audit.host, "MIGRATED", {}),
                (audit.host, "validate", lambda name, row: []),
                (audit.inputs, "snapshot", lambda release, profile: {"files": {}, "absent": []}),
                (audit.inputs, "token", lambda index: self.external)):
            override = patch.object(module, name, value)
            override.start()
            self.addCleanup(override.stop)

        names = ["Reimagined." + m + ".dll" for m in audit.package.run.SERVER_MODULES if m != "Domain"]
        names.extend((audit.host.DLL[:-4] + ".deps.json", audit.host.DLL[:-4] + ".runtimeconfig.json"))
        hashes = {name: audit.digest(name.encode()) for name in names}
        duty = {k: audit.digest(k.encode()) for k in audit.package.DUTY_FILES}
        override = patch.object(audit.package, "duty_hashes", return_value=duty)
        override.start()
        self.addCleanup(override.stop)
        self.release = audit.package.release_id(hashes, duty)
        self.installed = self.folder / "server/releases" / self.release
        manifest = json.dumps(dict(release=self.release, profile=audit.package.PROFILE, sha256=hashes,
                                   selftest="SELFTEST 384/384", runtime="dotnet8 + aspnetcore8",
                                   externalSha256=duty)).encode()
        for target in (self.installed, self.built):
            target.mkdir(parents=True)
            for name in names:
                (target / name).write_bytes(name.encode())
            (target / "manifest.json").write_bytes(manifest)

        self.logs.mkdir(parents=True)
        row = dict(chapterRegistered=1, difficultyRows=2, expansionRows=3)
        (self.logs / "combined.log").write_bytes(b"SERVICE_REPORT " + json.dumps(row).encode() + b"\n")
        report = dict(modules={k: v for k, v in hashes.items() if k.endswith(".dll")},
                      scenarios=[dict(name="combined", errors=[], **row)])
        (self.logs / "checks.json").write_bytes(json.dumps(report).encode())

        local = {}
        for rel in audit.SESSION_HELPERS:
            for base in (self.root, self.folder):
                dst = base / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(rel.encode())
            local[rel] = audit.digest(rel.encode())
        self.launcher = self.folder / "Play-Original.ps1"
        self.prologue = (r'''param([switch]$CheckOnly)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath "$PSScriptRoot\..\..\..\..").Path
$dotnet="$root\work\engine_route\dotnet\dotnet.exe"
''' + "# $release='v2-0000000000000000'\n")
        self.assign = f"$release='{self.release}'\n"
        self.select_dll = r'$dll=Join-Path $PSScriptRoot "server\releases\$release\Reimagined.OriginalFront.dll"' + "\n"
        script = (self.prologue + self.assign + self.select_dll).replace("\n", "\r\n").encode("utf-8-sig")
        self.launcher.write_bytes(script)
        local[self.launcher.name] = audit.digest(script)
        self.pin = dict(release=self.release, source=self.revision, manifest=audit.digest(manifest),
                        external=self.external, local=local)
        self.write_pin()

    def write_pin(self, **changes):
        self.files.write_bytes(json.dumps({**self.pin, **changes}).encode())

    def inspect(self, revision=None):
        return audit.inspect_release(self.release, self.stage, self.results, self.external,
                                     audit.inputs.PROFILE, revision or self.revision, session=self.session)

    def test_success_and_shared_release_unchanged(self):
        with patch.object(audit.package, "release_path", side_effect=AssertionError), \
                patch.object(audit.package, "verify_package", wraps=audit.package.verify_package) as verify:
            result = self.inspect()
            self.assertEqual(verify.call_count, 2)
            self.assertEqual(result.pop("session"), self.session)
            self.assertEqual(result.pop("verifiedSessionHelpers"), len(audit.SESSION_HELPERS))
        with patch.object(audit.package, "release_path", return_value=self.installed) as shared:
            summary = audit.inspect_release(self.release, self.stage, self.results, self.external,
                                            audit.inputs.PROFILE, self.revision)
            shared.assert_called_once_with(self.release)
            self.assertEqual(summary, result)

    def test_source_prefix(self):
        self.assertEqual(self.inspect(self.revision[:8])["sourceLabel"], self.revision[:8])
        self.write_pin(source=self.revision[:8])
        self.assertEqual(self.inspect()["sourceLabel"], self.revision)

    def test_mismatched_pin(self):
        for field, bad in (("release", "v2-" + "a"*16), ("external", "a"*64), ("manifest", "a"*64),
                           ("source", self.revision[:8] + "b"*32), ("source", "HEAD"),
                           ("source", self.revision[:7]), ("local", {})):
            with self.subTest(field=field, bad=bad), self.assertRaises(audit.Invalid):
                self.write_pin(**{field: bad})
                self.inspect()

    def test_invalid_session_and_release_before_disk(self):
        for bad in ("", "/tmp", "../live-12345678", r"live-12345678\..", "live-00000000.",
                    "live-00000000\n", "live-00000000:ads", "live-0000000x", "LIVE-00000000"):
            with patch.object(Path, "lstat", side_effect=AssertionError), self.assertRaises(audit.Invalid):
                audit.session_package(bad, self.release, self.external, self.revision)
        with patch.object(Path, "lstat", side_effect=AssertionError), self.assertRaises(audit.Invalid):
            audit.session_package(self.session, "../" + self.release, self.external, self.revision)

    def test_reject_redirected_parent_and_helper(self):
        original = Path.lstat
        for redirected in (self.folder.parent, self.folder, self.folder / "server", self.installed.parent,
                           self.installed, self.files, self.launcher, self.folder / "work", self.folder / audit.SESSION_HELPERS[0]):
            def fake_lstat(path):
                if path == redirected:
                    return SimpleNamespace(st_mode=original(path).st_mode,
                                           st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                return original(path)
            with self.subTest(path=redirected), patch.object(Path, "lstat", fake_lstat), \
                    self.assertRaises(audit.inputs.CheckError):
                self.inspect()

    def test_only_fixed_helpers_are_read(self):
        self.write_pin(local={**self.pin["local"], "../unexpected.py": "f"*64, "state/forbidden": "f"*64})
        with patch.object(audit, "checked_file", wraps=audit.checked_file) as checked:
            self.inspect()
            self.assertEqual({args[1] for args, _ in checked.call_args_list},
                             {*audit.SESSION_HELPERS, "pin.json", "manifest.json", "Play-Original.ps1"})

    def test_helper_mismatch_even_with_rewritten_local_pin(self):
        rel = "work/original-client-run/e27_loot_coffers_front.py"
        (self.folder / rel).write_bytes(b"changed")
        with self.assertRaises(audit.Invalid):
            self.inspect()
        self.write_pin(local={**self.pin["local"], rel: audit.digest(b"changed")})
        with self.assertRaises(audit.Invalid):
            self.inspect()

    def test_session_change_during_snapshot(self):
        def mutate(*args):
            self.write_pin(source=self.revision[:8])
            return {"files": {}, "absent": []}
        with patch.object(audit.inputs, "snapshot", side_effect=mutate), self.assertRaises(audit.Invalid):
            self.inspect()

    def test_no_weakened_staged_or_service_checks(self):
        for path in (self.logs / "combined.log", self.built / audit.host.DLL, self.built / "manifest.json"):
            saved = path.read_bytes()
            path.write_bytes(b"changed")
            with self.subTest(path=path), self.assertRaises(audit.Invalid):
                self.inspect()
            path.write_bytes(saved)
        with patch.object(audit.inputs, "token", return_value="0"*64), self.assertRaises(audit.Invalid):
            self.inspect()

    def test_launcher_rejects_wrong_version_or_multiple_assignments_even_if_pinned(self):
        wrong = "$release='v2-0000000000000000'\n"
        for selection in (wrong, self.assign * 2, self.assign + wrong, wrong + self.assign,
                          "$ReLeAse = 'v2-0000000000000000'\n" + self.assign,
                          "# " + self.assign, "<#\n" + self.assign + "#>\n",
                          "if ($false) {\n" + self.assign + "}\n",
                          "$value = @'\n" + self.assign + "'@\n"):
            with self.subTest(selection=selection), self.assertRaises(audit.Invalid):
                self.repin_launcher(self.prologue + selection + self.select_dll)
                self.inspect()

    def repin_launcher(self, text):
        script = text.encode()
        self.launcher.write_bytes(script)
        self.write_pin(local={**self.pin["local"], self.launcher.name: audit.digest(script)})

    def test_launcher_exact_digest_and_fixed_dll(self):
        self.launcher.write_bytes(self.launcher.read_bytes() + b"# changed")
        with self.assertRaisesRegex(audit.Invalid, "launcher digest"):
            self.inspect()
        for dll in (self.select_dll.replace("$release", "v2-0000000000000000"),
                    self.select_dll + "$dll='elsewhere'\n",
                    self.select_dll + "$RELEASE='v2-0000000000000000'\n"):
            with self.subTest(dll=dll), self.assertRaises(audit.Invalid):
                self.repin_launcher(self.prologue + self.assign + dll)
                self.inspect()

    def test_session_cli(self):
        args = ["verify_release", "--release", self.release, "--stage", self.stage, "--results",
                self.results, "--expect", self.external, "--source-label", self.revision, "--session", self.session]
        with patch.object(sys, "argv", args), patch.object(sys, "stdout", new_callable=StringIO) as out:
            self.assertEqual(audit.main(), 0)
            self.assertEqual(json.loads(out.getvalue())["session"], self.session)


if __name__ == "__main__":
    unittest.main()
