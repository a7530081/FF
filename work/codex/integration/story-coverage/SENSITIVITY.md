# Static dependency sensitivity

From this directory with the existing Python environment, run
`python -B scan.py --sensitivity` for a read-only check. Add `--self-test`
for the slower independent comparison. Run `python -B test_sensitivity.py`
for synthetic regression cases. No snapshot refresh is required.

## Baseline at 8511c701

Of 1,035 graph rows, 309 have registered sources including trial and compiled
entries. Of those, 213 satisfy the static prerequisite closure. Each of the
726 absent sources was independently treated as present in memory. Only
70057 changes the closure, connecting 10 additional registered rows.
The other 86 registered rows cannot be reached by a single addition.

Each pair in waves.bands counts newly eligible missing rows followed by
additional registered rows reached in that layer. The model assumes all
eligible missing rows become available simultaneously and exhausts registered
dependencies before counting the next layer. Layers 1 through 6 each have one
missing row and respectively connect 10, 14, 9, 1, 11 and 5 registered rows.
That is 50 of the 96 initially disconnected rows, leaving 46. The last
registered gain occurs at layer 582. All 726 missing rows span 686 layers,
35 with parallel prerequisites available. No rows remain unreachable in
the all-present simulation.

The reference closure matched the baseline, every single addition, every
layer and the all-present graph. All 42 refusal checks and snapshot checks
passed. These counts measure dependency structure only. Layers do not
estimate development time, runtime eligibility or client playability.
