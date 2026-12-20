# Static dependency sensitivity

From this directory with the existing Python environment, run
`python -B scan.py --sensitivity` for a read-only check. Add `--self-test`
for the slower independent comparison. Run `python -B test_sensitivity.py`
for synthetic regression cases. The sensitivity run already checks the
snapshots. Use it without `--check` or `--write`.

## Current batch and dedicated escort

Run `python -I -S -B -X utf8 scan.py --batch-only --check` to reuse the
pinned legacy checks and verify the three new escort profiles, batch
projection and stop conditions. The dedicated 66726 route stops before
CFC 66. The batch keeps its reserved row closed. Of 723 other rows, 544
have a report action and 22 have actions for every stage through report.
This leaves no missing source IDs for the old single-addition analysis.
Only the ID graph can reach 1,035. Removing the known partial routes
before propagating dependencies gives an optimistic upper bound of 224.

Use `scan.py --host-summary msq-host-<32 lowercase hex digits>` with a
complete packaged host run for the same profile and manifest. The tool
checks individual stages, payout and rejection evidence against the
isolated host summary and release manifest. It refuses partial runs.
The command prints a separate result and never edits either snapshot.

## Historical baseline before the batch

The current inventory includes 70057 and 69421 alongside the 19 compiled
routes. Of the same 1,035 rows, 311 have a source and 224 meet the merged
prerequisite graph. The 2.0 graph includes 218 rows across all three cities.
69421 still requires 66984, which is outside that closure. Both independent
Thunder profiles select 69421 and contribute one distinct source together.

The three Dawn profiles now select 69410 after 66711. The default quests
69411, 69412, 69413 and 66725 then satisfy their graph prerequisites.
The 95 ARR profiles cover 114 distinct trial IDs. Combined with the 143
default IDs, that gives 257 named or default sources. Their merged graph
reaches the same 224 rows as the full source inventory. The reference
graph ignores mutually exclusive profiles, quest flags and character state.

Both graphs stop at 66726. Adding that row in memory gives the named graph
two more rows, 66726 and 66727. Trial 66728 lacks a named profile. The
full graph instead reaches 239 rows before 66897. A second simulated
addition of 66897 gives another 12 rows, including 66984 and 69421.
Neither simulated addition counts toward the current inventory.

Of 724 one-source simulations, only 66726 changes the closure. It connects
14 existing rows in addition to itself. Of the 87 existing rows outside the
closure, 73 remain outside after that addition. The first six layers gain
14, 11, 11, 5, 2 and 1 existing rows. The last gain is at layer 580. The
all-present simulation reaches every row in 684 layers, including 35 with
parallel prerequisites. These are graph calculations. No client or host
was launched and no progress was granted.

## Historical baseline at 8511c701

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
