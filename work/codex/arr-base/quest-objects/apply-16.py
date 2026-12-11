"""Apply the EObj placement guard to an independent, layered ARR checkout."""
import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY = HERE.parent / '07-quest-battle/entry-supplement/prepare.py'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    root = parser.parse_args().root.resolve(strict=True)
    if not root.is_relative_to(HERE.parent.parent) or not (root / '.git').is_dir():
        parser.error('supply an independent checkout under work/codex')
    patch = HERE / '16-eobj-placement.patch'
    spec = importlib.util.spec_from_file_location('arr_prepare', ENTRY)
    prep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prep)
    files = prep.paths(patch)
    if set(files) != {'src/Reimagined.Runs/ClientQuests.cs', 'tests/Reimagined.Quests.Checks/Program.cs'}:
        raise ValueError('unexpected patch scope')
    print(json.dumps(prep.apply(root, patch, files)))


if __name__ == '__main__':
    main()
