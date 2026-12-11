#!/usr/bin/env python
"""Dump TC display names from the (read-only) local sheets for joining.

usage: python -I -B dump_tc_names.py <repo-root> <exd-dir> <out-dir>
Reads BNpcName (col0) and ContentFinderCondition (name column auto-detected by id 17 = Pharos Sirius)
via tools/job_audit/local_excel.py; writes bnpcname-tc.json and cfc-tc.json.
"""
import json
import sys
from pathlib import Path

root, exd, out = [Path(a) for a in sys.argv[1:4]]
sys.path.insert(0, str(root / 'tools/job_audit'))
import local_excel as L  # noqa: E402

bn = L.read_sheet(exd, 'BNpcName', None, source_columns={0}).rows
names = {str(k): v['Column0'] for k, v in bn.items() if v.get('Column0')}
json.dump(names, open(out / 'bnpcname-tc.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
cf = L.read_sheet(exd, 'ContentFinderCondition', root / 'tools/job_audit/schemas').rows
r17 = cf[17]
print('cfc17 string columns:', {k: v for k, v in r17.items() if isinstance(v, str) and not k.endswith('RawHex') and v})
col = None
for k, v in r17.items():
    if isinstance(v, str) and '天狼星' in v:
        col = k
        break
cfc = {str(k): v[col] for k, v in cf.items() if col and v.get(col)}
json.dump({'nameColumn': col, 'rows': cfc}, open(out / 'cfc-tc.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
print(len(names), 'BNpcName;', len(cfc), 'CFC; column', col)
