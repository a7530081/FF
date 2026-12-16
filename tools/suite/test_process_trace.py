import datetime
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from run import ROOT, Suite, execute


class ProcessTrace(unittest.TestCase):
    def test_failure_then_retry(self):
        with tempfile.TemporaryDirectory() as tmp, patch('run.ROOT', tmp):
            Path(tmp, 'logs').mkdir()
            script = ("import os, pathlib, sys; print(os.getpid()); "
                      "flag = pathlib.Path('attempt'); retry = flag.exists(); "
                      "flag.touch(); sys.exit(0 if retry else 7)")
            # Windows venv launchers create a grandchild with a different PID.
            exe = getattr(sys, '_base_executable', sys.executable)
            suite = Suite('trace', 'fast', [exe, '-I', '-B', '-c', script],
                          cwd=tmp, retry='any')
            result = execute(suite, tmp)
            self.assertEqual(result['status'], 'flaky-pass')
            self.assertEqual((result['exit'], result['retry']['exit']), (7, 0))
            for attempt in (result, result['retry']):
                trace = attempt['process']
                lines = Path(tmp, attempt['log']).read_text(encoding='utf-8').splitlines()
                self.assertEqual(lines[1:], [str(trace['pid'])])
                start = datetime.datetime.fromisoformat(trace['started'])
                end = datetime.datetime.fromisoformat(trace['observed_end'])
                self.assertIsNotNone(start.utcoffset())
                self.assertIsNotNone(end.utcoffset())
                self.assertLessEqual(start, end)
            if os.name == 'nt':
                self.assertEqual(result['process']['exit_hex'], '0x00000007')
            self.assertNotIn('exit_hex', result['retry']['process'])

    def test_skip_has_no_child(self):
        result = execute(Suite('skip', 'fast', [], skip='not selected'), ROOT)
        self.assertNotIn('process', result)


if __name__ == '__main__':
    unittest.main()
