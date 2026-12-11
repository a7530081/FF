"""Convert a selected set of city modules from an existing SceneBridge manifest."""
from pathlib import Path
import argparse
import json
import sys

from convert_scene_models import main as convert


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--dotnet', type=Path, required=True)
    parser.add_argument('--bridge', type=Path, required=True)
    parser.add_argument('--sqpack', type=Path, required=True)
    parser.add_argument('--names', nargs='+', required=True)
    args = parser.parse_args()
    source = json.loads(args.manifest.read_text(encoding='utf-8-sig'))
    modules = {}
    for instance in source['instances']:
        path = instance['modelPath']
        filename = path.rsplit('/', 1)[-1]
        if filename in args.names and '/twn/' in path:
            modules.setdefault(filename, instance)
    unavailable = set(args.names) - modules.keys()
    if unavailable:
        raise SystemExit('Unverified city modules: ' + ', '.join(sorted(unavailable)))
    args.cache.mkdir(exist_ok=True, parents=True)
    selection = args.cache / 'selected-models.json'
    selection.write_text(json.dumps({'sourcePath': source['sourcePath'],
        'instances': list(modules.values())}, indent=2), encoding='utf-8')
    sys.argv = [sys.argv[0], str(selection), '--cache', str(args.cache / 'models'),
        '--dotnet', str(args.dotnet), '--bridge', str(args.bridge), '--sqpack', str(args.sqpack),
        '--limit', str(len(modules))]
    convert()


if __name__ == '__main__':
    main()
