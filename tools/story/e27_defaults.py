"""Cross-check declared capabilities and default placement visibility without starting a host."""
import re
import sys
from functools import lru_cache
from pathlib import Path


@lru_cache(None)
def snapshot(root):
    root = Path(root).resolve()
    sys.path.insert(0, str(root / 'work/original-client-run'))
    try:
        import event_flow as front
    finally:
        sys.path.pop(0)
    if Path(front.__file__).resolve().parent != root / 'work/original-client-run':
        raise ValueError('Shadowed event_flow')
    cs = (root / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf-8-sig')
    line, = [s for s in cs.splitlines() if ' FrontServedCapabilities = ' in s]
    served = frozenset(re.findall(r'"([^"]+)"', line))
    if not served or served != front.SUPPORTED_CAPABILITIES:
        raise ValueError('Capability mismatch between quest rules and event flow')
    data = root / 'data/original-client'
    placements = frozenset(int(p.stem) for p in (data / 'npcs').glob('*.json')
                           if p.stem.isdigit() and front.NpcTable.runtime_path(data, int(p.stem), env={}))
    return served, placements
