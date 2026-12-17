"""Compare only the generated in-process test views to the project's existing item/model adapters."""
from pathlib import Path
import json
import os
import sys


HERE = Path(__file__).resolve().parent
FRONT = HERE.parents[2] / 'original-client-run'
sys.path.insert(0, str(FRONT))
import inventory_flow as inventory  # noqa: E402
import e27_glamour_wire as glamour  # noqa: E402


def require(ok, name):
    if not ok:
        raise SystemExit('FAIL cosmetics display ' + name)


def check(snapshot, active):
    slot, = (s for s in snapshot['slots'] if (s['c'], s['s']) == (1000, 2))
    equipped = snapshot['equipped']
    head, = (s for s in equipped if s['slot'] == 2)
    require(slot['item'] == head['item'] == 2655, 'physical head item')
    item, settings = inventory._wire(slot)
    require(item == 2655, 'slot retains the physical item id')
    require(settings.get('condition') == slot['cond'], 'condition')
    oslot = inventory.GEAR_ORDER.index(2)
    if active:
        require(slot['glamour'] == head['glamour'] == settings['glamour'] == 2643, 'projected source')
        require(slot['stains'] == head['stains'] == [1, 2] and settings['stains'] == (1, 2), 'independent channels')
        require(glamour.second_stains(equipped)[oslot] == 2, 'second equipment channel')
        require(head['glamourMain'] != head['main'], 'appearance and physical model differ')
    else:
        require(not any(key in source for source in [slot, head, settings] for key in ['glamour', 'stains']),
                'no residual custom fields')
    return inventory.spawn_models(equipped)[2][oslot]


def main():
    snapshot = HERE / '.scratch/bin/CosmeticsSmoke/debug/synthetic-views.json'
    views = json.loads(snapshot.read_text('utf-8'))
    os.environ[glamour.SWITCH] = '1'
    projected = check(views['projected'], True)
    cleared = check(views['cleared'], False)
    os.environ[glamour.SWITCH] = '0'
    disabled = check(views['disabled'], False)
    require(projected != cleared == disabled, 'display resets after dispel and remains physical with switch off')
    print('Cosmetics display 3/3 synthetic views read by existing inventory adapter')


if __name__ == '__main__':
    main()
