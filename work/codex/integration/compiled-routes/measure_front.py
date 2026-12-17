"""Measure the cost of querying immutable route IDs, excluding client and server startup."""
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "work/original-client-run"))
import compiled_routes as catalog
import expansion_quests as quests

def measure():
    options = dict.fromkeys((*catalog.GATES, catalog.PROOF), "1")
    attempts = 200
    def baseline():
        return tuple(catalog.manifest(quests._DATA, quests._read))
    def indexed():
        return catalog.identifiers(quests._DATA, quests._read)
    with patch.object(catalog, "os", SimpleNamespace(environ=options)):
        catalog._groups.cache_clear()
        expected = baseline()
        if not expected or indexed() != expected:
            raise ValueError("IDs differ")
        def sample(read):
            t = perf_counter_ns()
            for _ in range(attempts):
                if read() != expected:
                    raise ValueError("IDs changed")
            return (perf_counter_ns() - t) / 1e6
        rows = []
        for n in range(9):
            pair = (baseline, indexed) if n % 2 == 0 else (indexed, baseline)
            rows.append({read.__name__: round(sample(read), 4) for read in pair})
        # Turn proof off without clearing the cache, then disable the whole pack.
        options[catalog.PROOF] = "0"
        basic = tuple(q for q, route in catalog.manifest(quests._DATA, quests._read).items()
                      if not route["requiresSceneProof"] and not route["terminalFadeSites"])
        if indexed() != basic or catalog.identifiers(quests._DATA, quests._read, True) != expected:
            raise ValueError("Gate result was cached")
        options[catalog.SWITCH] = "0"
        if indexed():
            raise ValueError("Disabled catalog visible")
        info = catalog._groups.cache_info()
        if info.misses != 1:
            raise ValueError("Repeated immutable ID parsing")
        catalog._groups.cache_clear()
    return {"manifestSha256": catalog.MANIFEST_SHA256, "definitions": len(expected),
            "callsPerSample": attempts, "unit": "ms", "warmCacheMisses": info.misses,
            "median": {key: median(row[key] for row in rows) for key in rows[0]}, "samples": rows}

if __name__ == "__main__":
    print(json.dumps(measure(), sort_keys=True))
