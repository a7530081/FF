"""Bound an enemy's integer max HP from clean, pre-death observations.

Example using invented data, repeated fight 1 and target 2 local labels:
  python -B bound_hp.py --clean --sample 1 2 25000 50 --sample 1 2 40000 20

Start at full health. Count only actual HP lost by this one target, from all
sources. Exclude heals, shields, overkill, resets, max HP changes, stale UI
readings or clamped displays. No files or logs are read. The same rounding
mode applies throughout. Nearest includes both possible half-percent ties,
so its bounds are conservative. A null upper limit means no finite bound.
"""
import argparse
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    fight: int
    target: int
    damage: int
    percent: int


MODES = ("floor", "ceil", "nearest")


def _bounds(samples, mode):
    lower, upper = 1, None
    for obs in samples:
        if not obs.damage:  # full HP already checked
            continue
        # In half-percent units, loss = 200 * damage / maxHP.
        # Floor of remaining HP implies loss in (k-2,k]; ceil implies [k,k+2).
        k = 2 * (100 - obs.percent)
        lo, hi = {"floor": (k - 2, k), "ceil": (k, k + 2),
                  "nearest": (k - 1, k + 1)}[mode]
        if hi <= 0:
            return None
        n = 200 * obs.damage
        first = n // hi + 1 if mode == "ceil" else (n + hi - 1) // hi
        lower = max(lower, obs.damage + 1, first)
        if lo > 0:
            last = (n - 1) // lo if mode == "floor" else n // lo
            upper = last if upper is None else min(upper, last)
        if upper is not None and upper < lower:
            return None
    return {"min": lower, "max": upper}


def estimate(samples, *, clean, rounding="unknown"):
    """Return the union of valid intervals, keeping disjoint ranges separate."""
    if clean is not True:
        raise ValueError("Confirm clean damage from full HP to a living target.")
    if rounding not in (*MODES, "unknown"):
        raise ValueError("Unknown rounding mode.")
    samples = list(samples)
    if not samples:
        raise ValueError("Provide a sample.")
    previous = None
    for obs in samples:
        if not isinstance(obs, Sample) or any(type(v) is not int for v in vars(obs).values()):
            raise ValueError("Each sample requires four integers.")
        if obs.fight <= 0 or obs.target <= 0 or obs.damage < 0 or not 0 <= obs.percent <= 100:
            raise ValueError("Invalid label, damage or remaining percent.")
        if obs.damage == 0 and obs.percent != 100:
            raise ValueError("Expected full HP before damage.")
        if previous:
            if (previous.fight, previous.target) != (obs.fight, obs.target):
                raise ValueError("Use one fight and one target instance.")
            if (obs.damage < previous.damage or obs.percent > previous.percent or
                    (obs.damage == previous.damage and obs.percent != previous.percent)):
                raise ValueError("Samples must follow cumulative damage in chronological order.")
        previous = obs
    if not previous.damage:
        raise ValueError("At least one sample must show damage.")
    modes = MODES if rounding == "unknown" else (rounding,)
    feasible = {mode: b for mode in modes if (b := _bounds(samples, mode)) is not None}
    if not feasible:
        raise ValueError("No integer max HP fits all samples with one rounding mode.")
    ranges = []
    for b in sorted(feasible.values(), key=lambda r: r["min"]):
        if not ranges or (ranges[-1]["max"] is not None and b["min"] > ranges[-1]["max"] + 1):
            ranges.append(b.copy())
        elif b["max"] is None:
            ranges[-1]["max"] = None
        elif ranges[-1]["max"] is not None:
            ranges[-1]["max"] = max(ranges[-1]["max"], b["max"])
    return {"fight": previous.fight, "target": previous.target, "samples": len(samples),
            "hp_ranges": ranges, "by_rounding": feasible}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--clean", action="store_true", required=True,
                        help="Confirm the clean, same-target observations described above.")
    parser.add_argument("--rounding", choices=(*MODES, "unknown"), default="unknown")
    parser.add_argument("--sample", type=int, nargs=4, action="append", required=True,
                        metavar=("FIGHT", "TARGET", "DAMAGE", "PERCENT"),
                        help="Repeat in time order. Use positive local labels and cumulative damage.")
    args = parser.parse_args(argv)
    try:
        result = estimate([Sample(*row) for row in args.sample], clean=args.clean, rounding=args.rounding)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
