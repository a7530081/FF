# E17: golden default-path bytes from the UNMODIFIED front (run once before any E17 edit). Output work/e17/golden-default.json.
# Read back by work/original-client-run/test_e17_flight.py: with OF_FLIGHT/OF_DIVE/OF_PILLION unset the same calls must give the same bytes.
import argparse, json, os, sys, threading, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); RUN = os.path.join(HERE, '..', 'original-client-run'); sys.path.insert(0, RUN)
for k in ('OF_FLIGHT', 'OF_DIVE', 'OF_PILLION', 'OF_FLIGHT_TEST_ZONES'):
    os.environ.pop(k, None)
import zone_c as zc, bridge_front as bf, travel_flow as tfl, event_packets as ep, inventory_flow as flow
import golden_cases as gc
out = gc.collect(zc, bf, tfl, ep, flow)
with open(os.path.join(HERE, 'golden-default.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=1, sort_keys=True)
print('golden cases', len(out))
