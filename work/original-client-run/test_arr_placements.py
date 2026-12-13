"""Offline placement isolation. No network or game process."""
import os
from pathlib import Path
from unittest.mock import patch

from event_flow import NpcTable

DATA = Path(__file__).resolve().parents[2] / 'data/original-client'
EXPECTED = {144: 138, 250: 4, 339: 27, 340: 1, 341: 1, 388: 2}
KEY = 'OF_BLK_TERRITORIES_ARR'

for value in (None, '0', 'true', '1'):
    with patch.dict(os.environ):
        if value is None:
            os.environ.pop(KEY, None)
        else:
            os.environ[KEY] = value
        assert NpcTable.load_runtime(DATA, 128).territory == 128
        for terr, count in EXPECTED.items():
            if value != '1':
                assert NpcTable.runtime_path(DATA, terr) is None
                try:
                    NpcTable.load_runtime(DATA, terr)
                except FileNotFoundError:
                    continue
                raise AssertionError('placement enabled without opt-in')
            table = NpcTable.load_runtime(DATA, terr)
            assert table.territory == terr and len(table.npcs) == count
            if terr == 144:
                assert len(table.doc['eobjs']) == 73
                assert any(n.get('handlers') for n in table.npcs)
print('PASS ARR placements: 6 gated, 128 unchanged, mixed-source 144 loaded')
