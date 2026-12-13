"""Static capabilities and unflagged NPC coverage. Never import or start the game front."""
import ast
import os
import re
from pathlib import Path

STATIC = {'cutscene', 'guild-join', 'hand-over', 'scene-zone-move',
          'quest-battle', 'quest-var-sync', 'event-abort-cleanup'}
OPT_IN = {'quest-battle', 'quest-var-sync', 'event-abort-cleanup'}


def exd_path():
    raw = os.environ.get('E27_TC_EXD') or os.environ.get('FFXIV_TC_EXD')
    if not raw or not Path(raw).is_dir():
        raise ValueError('Set E27_TC_EXD to the read-only named_tables/exd directory')
    return Path(raw)


def defaults(root):
    root = Path(root)
    py = (root / 'work/original-client-run/event_flow.py').read_text('utf8')
    cs = (root / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf8')
    supported = ast.literal_eval(re.search(r'(?m)^SUPPORTED_CAPABILITIES\s*=\s*(\{[^}]*\})', py).group(1))
    declared = set(re.findall(r'"([a-z-]+)"', re.search(r'FrontServedCapabilities\s*=[^{]*\{([^}]*)\}', cs).group(1)))
    if supported != STATIC or declared != STATIC:
        raise ValueError('Review the static capability sets on both ends')
    if not all(k in py for k in ('qv.served(', 'qbp.capability_on()', 'eab.on()', 'OF_E27_EXPANSION_NPCS', 'OF_BLK_TERRITORIES_ARR')):
        raise ValueError('Review default gates before refreshing coverage')
    expansion = ast.literal_eval(re.search(r'EXPANSION_PLACEMENTS = frozenset\((\{[^}]*\})\)', py).group(1))
    arr = ast.literal_eval(re.search(r"if territory in (\([0-9, ]+\)) and os.environ.get\('OF_BLK_TERRITORIES_ARR'", py).group(1))
    present = {int(p.stem) for p in (root / 'data/original-client/npcs').glob('*.json') if p.stem.isdigit()}
    return present - set(expansion) - set(arr)
