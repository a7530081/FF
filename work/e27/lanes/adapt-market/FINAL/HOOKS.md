# adapt-market HOOKS (for the integrator)

Apply in this order, from the repo root:

1. `git apply work/e27/lanes/adapt-market/FINAL/e27-adapt-market-1-core.patch`
   - New files only. The patch builds and runs with no hook.
   - It adds a file under `src/Reimagined.Runs`, which default globbing compiles. That file is pure and nothing calls it.
2. `git apply work/e27/lanes/adapt-market/FINAL/e27-adapt-market-2-glue.patch`.
   - Also safe with no hook. Its two source files are wrapped in `#if E27_ADAPT_MARKET` and compile to nothing until H1b/H1c define the constant (verified: OriginalFront builds with 0 errors and 0 warnings with both patches and no hooks).
   - The glue check project defines the constant itself, so it builds only after H1.
3. Apply H1a to H1c together. Then apply H2 to H7.
   - Every hook is one line.
   - The feature stays inert unless `OF_E27_MARKET=1`.

## Rules (.NET)

**H1a** `src/Reimagined.Runs/State.cs`: insert directly after the line `    public ClientStoreState? ClientStore { get; set; }`:
```
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] public E27MarketState? E27Market { get; set; }   // E27 adapt-market (改編): NPC-simulated market board state. Null until first used.
```

**H1b** `src/Reimagined.Runs/Reimagined.Runs.csproj`, and **H1c** `src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj`. In each file, insert after the first line `    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>`:
```
    <DefineConstants>$(DefineConstants);E27_ADAPT_MARKET</DefineConstants>   <!-- E27 adapt-market (改編) -->
```

**H2** `src/Reimagined.OriginalFront/Program.cs`: insert after the line `    private StoreHost? storeHost; ...`:
```
    private E27AdaptMarketHost? marketHost;   // E27 adapt-market (改編): NPC-simulated market board, only with OF_E27_MARKET=1
```

**H3** `src/Reimagined.OriginalFront/Program.cs`: insert before the line `        if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange = ChangeClassByWeapon;   // E21 scope E`. This is after the store attach block, so AttachItems has already run.
```
        marketHost = E27AdaptMarketHost.Attach(runs, project, Op, Say);   // E27 adapt-market (改編): null unless OF_E27_MARKET=1
```

**H4** `src/Reimagined.OriginalFront/Program.cs`: insert before the first line `            case "inv-sync":`:
```
            case "market-op": Emit(marketHost is not null ? marketHost.Handle(m) : E27AdaptMarketHost.Disabled(m)); break;
```

## Front (Python, `work/original-client-run/bridge_front.py`)

**H5** Insert before the line `try:   # store lane (work/lane-store-impl): 水晶商城 ...`:
```
mkf = __import__('e27_adapt_market_flow') if os.environ.get('OF_E27_MARKET') == '1' else None   # E27 adapt-market (改編): NPC-simulated market board, default off
```

**H6** In the chat handler, insert before the line `                if stf is not None and self._store_on() and text.split()[:1] == ['store']:`:
```
                if mkf is not None and text.split()[:1] == ['market']: m_ = mkf.parse_chat(ch[1], self.inv_alloc.next()); (self.link.send(**m_) if m_ else self.L('MARKET usage: ' + mkf.USAGE)); return   # E27 adapt-market
```

**H7** Insert before the line `    def r_store_result(self, m):`. Rules messages are dispatched by `r_<type>`, so this method receives `market-result`:
```
    def r_market_result(self, m): (m.get('accepted') and self.inv_mirror is not None and m.get('changed') and self.inv_mirror.apply(m['changed'], None)); self._store_send(mkf.result_steps(m, log=self.L) if mkf is not None else [], 'market-result %s' % m.get('op'))   # E27 adapt-market
```

## Suite runner (optional)

- **H8** `work/e14/run-suites.sh`: add `OF_E27_MARKET OF_E27_MARKET_VIRTUAL_RETAINER` to the list of unset switches.
- `test_e27_adapt_market_flow.py` is picked up by the existing `test_*.py` loop and is pure.
- The two new .NET check projects are not in the runner. Run them by hand (STATUS.md, "What I ran").

## Checked in scratch

All hooks above were applied to a scratch copy of the working tree (2026-12-12) on top of both patches:

- `dotnet build src/Reimagined.OriginalFront`: 0 errors, 0 warnings.
- `bridge_front.py` with H5 to H7 passes `py_compile`.

Without any hook, the same build after both patches also gives 0 errors and 0 warnings.

## FINAL additions (2026-12-12, HEAD f61df076)

- **Patches.** `FINAL/e27-adapt-market-1-core.patch` and `FINAL/e27-adapt-market-2-glue.patch` are byte-identical to the lane-root patches. Both were re-checked against HEAD: `--check` passes for each on its own, and glue also passes after core.
- **Hook applier.** `FINAL/apply_hooks.py <tree>` inserts H1a–H7. It reads the hook lines verbatim from the fenced blocks above, so do not reorder them.
  - Every anchor occurs exactly once at HEAD and once in the working tree.
  - The applier was run on a scratch HEAD copy. Results:
    - OriginalFront built with 0 warnings and 0 errors;
    - core 13/13, glue 5/5, Python 16/16;
    - bridge_front.py `py_compile` OK.
- **Shared anchors with other lanes.** All of these are one-line inserts and compatible in any order. Re-run each lane's applier against the merged tree.
  - adapt-mail H1 also inserts after `public ClientStoreState? ClientStore`.
  - adapt-mail H2, c5-sys-chocobo-companion, wire-crafting and wire-gathering also insert after `private StoreHost? storeHost;`.
  - adapt-mail B3 also inserts before the `['store']` chat line.
- **Live display check (REVIEW R1).** LogMessage 398 and 399 take a `Town` row parameter, which the host leaves empty. Check what the client shows. Do not invent a city.
- **Retainers (REVIEW R2).** Once a retainer roster exists, set `E27MarketRetainers` from it, and stop using `OF_E27_MARKET_VIRTUAL_RETAINER`.
