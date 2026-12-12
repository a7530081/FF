# replay-msq-3 READY

**Verdict: ready** as inert test data plus checker. 98 of 99 quests have a complete step sequence; 70058 is partial (seq 6). Engineering only, not client evidence.

**Switch:** none needed. The 104 new files are not read by src/ or the front. Apply: `git apply work/e27/lanes/replay-msq-3/replay-msq-3.patch`.

**Unblocks:** a walker or replay-real-host can assert each of the last-third 2.0 quests (orders 200-298) on its own with `tests/fixtures/e28-replay/<questId>.json`, using `check_fixtures.walk` as the reference completion rule.

**Conflicts:** none in paths (tests/fixtures/e28-replay/ and tools/replay-msq-3/ are new). 39 fixtures embed lane definitions, so after the integrator merges a changed definition, rebuild (HOOKS.md item 3). Format is mine because tool-walker has no folder yet; adapt when it lands.
