import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import check_capabilities as cc   # noqa: E402

PY = "x = 1\nSUPPORTED_CAPABILITIES = {'guild-join', 'scene-zone-move', 'hand-over'}   # note {not this}\n"
CS = ('public static readonly IReadOnlySet<string> FrontServedCapabilities = '
      'new HashSet<string>(StringComparer.Ordinal) { "guild-join", "scene-zone-move", "hand-over" };\n')


def project(py, cs):
    root = tempfile.mkdtemp()
    for rel, text in ((cc.PY_FILE, py), (cc.CS_FILE, cs)):
        if text is None:
            continue
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path))
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
    return root


class CapabilityParity(unittest.TestCase):
    def test_parsers_read_the_real_declarations(self):
        want = {'guild-join', 'scene-zone-move', 'hand-over'}
        self.assertEqual(cc.parse_python(PY), want)
        self.assertEqual(cc.parse_csharp(CS), want)

    def test_missing_declaration_is_none(self):
        self.assertIsNone(cc.parse_python('OTHER = {1}\n'))
        self.assertIsNone(cc.parse_csharp('class A {}\n'))

    def test_identical_lists_exit_0(self):
        self.assertEqual(cc.main(['--root', project(PY, CS)]), 0)

    def test_extra_on_one_side_exits_1(self):
        self.assertEqual(cc.main(['--root', project(PY.replace("'hand-over'", "'hand-over', 'cutscene'"), CS)]), 1)
        self.assertEqual(cc.main(['--root', project(PY, CS.replace('"hand-over"', '"hand-over", "cutscene"'))]), 1)

    def test_compare_names_each_side(self):
        self.assertEqual(cc.compare({'a', 'b'}, {'b', 'c'}), (['a'], ['c']))

    def test_missing_file_or_list_exits_2(self):
        self.assertEqual(cc.main(['--root', project(PY, None)]), 2)
        self.assertEqual(cc.main(['--root', project('nothing here\n', CS)]), 2)


if __name__ == '__main__':
    unittest.main()
