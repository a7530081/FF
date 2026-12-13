import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from compare_runs import compare, background_errors


def run(*pairs):
    return dict(suites=[dict(name=k, status=s, first=list(lines)) for k, s, *lines in pairs])


class Comparison(unittest.TestCase):
    def test_failures(self):
        results = compare(run(('a', 'fail', 'one'), ('b', 'fail'), ('c', 'pass')),
                          run(('a', 'fail', 'two'), ('b', 'fail'), ('c', 'timeout')))
        self.assertEqual(results, {'changed_failure': ['a'], 'persistent_failure': ['b'], 'new_failure': ['c']})

    def test_coverage(self):
        self.assertEqual(compare(run(('a', 'pass'), ('b', 'fail')), run(('b', 'skip'))),
                         {'lost_coverage': ['a', 'b']})

    def test_recovered(self):
        self.assertEqual(compare(run(('a', 'fail'), ('b', 'fail')),
                                 run(('a', 'pass'), ('b', 'flaky-pass'), ('c', 'pass'))),
                         {'recovered': ['a'], 'retry_pass': ['b'], 'added_pass': ['c']})

    def test_background(self):
        with TemporaryDirectory() as root:
            logs = Path(root) / 'logs'
            logs.mkdir()
            (logs / 'check.log').write_text('PASS\nException in thread x\nRULES HANDLER ERROR Traceback xx\n')
            self.assertEqual(background_errors(Path(root) / 'result.json'), {'check.log': [2, 3]})

    def test_invalid(self):
        for doc in (run(), run(('a', 'pass'), ('a', 'fail')), run(('a', 'other'))):
            with self.assertRaises(ValueError):
                compare(doc, run(('a', 'pass')))


if __name__ == '__main__':
    unittest.main()
