"""Program.cs and DutyHost.cs edits for the store (HOOKS.md section 1). Anchors are exact text of the current files (2026-12-08);
apply_file refuses if any anchor is missing or appears more than once."""

PROGRAM_CS = [
    # 1. host field
    ("    private TravelHost? travelHost;",
     "    private StoreHost? storeHost;       // store lane (work/lane-store-impl): 水晶商城 (改編), only with OF_STORE=1\n"
     "    private TravelHost? travelHost;"),
    # 2. attach at start-up (after the items lane: the store needs the bag rules)
    ("        inventory = new InventoryHost(runs, Op, Say);\n",
     "        inventory = new InventoryHost(runs, Op, Say);\n"
     "        // store lane: data/original-client/store/catalogue.json (+ unlock-items.json). OF_STORE=1 only (default off)\n"
     "        var storeData = Path.Combine(project, \"data/original-client/store/catalogue.json\");\n"
     "        if (Environment.GetEnvironmentVariable(\"OF_STORE\") == \"1\" && File.Exists(storeData))\n"
     "        {\n"
     "            runs.AttachStore(StoreCatalog.Load(storeData));\n"
     "            storeHost = new StoreHost(runs, Op, Say);\n"
     "            Console.WriteLine($\"STORE attached (OF_STORE=1): {runs.StoreCatalogue!.Items.Count} products, {runs.StoreCatalogue.UnlockItems.Count} unlock items; code only, never run live\");\n"
     "        }\n"),
    # 3. duty clear award (DutyHost.StoreClear, see DUTYHOST_CS)
    ("            dutyHost = new DutyHost(DutyCatalog.Load(dutyData), runs, Op, Say, DutyWho);\n",
     "            dutyHost = new DutyHost(DutyCatalog.Load(dutyData), runs, Op, Say, DutyWho);\n"
     "            if (storeHost is not null && Environment.GetEnvironmentVariable(\"OF_STORE_CURRENCY\") == \"1\")\n"
     "                dutyHost.StoreClear = (d, first, key) => { if (storeHost.OnDutyClear(null, d.TotalPlayers, d.LevelSync > 0 ? d.LevelSync : d.LevelRequired, d.Cfc, key) is { } crystals) Emit(crystals); };\n"),
    # 4. store messages
    ("            case \"inv-sync\":\n",
     "            case \"store-sync\" or \"store-op\":\n"
     "                Emit(storeHost is not null ? storeHost.Handle(m) : new { type = type == \"store-sync\" ? \"store-state\" : \"store-result\", ctx = (long?)m[\"ctx\"] ?? 0,\n"
     "                    op = (string?)m[\"op\"] ?? type, accepted = false, reason = \"store-disabled\", error = \"store-disabled\" });\n"
     "                break;\n"
     "            case \"inv-sync\":\n"),
    # 5. item use: unlock items first (null = not an unlock item, the potion/food path goes on)
    ("            case \"item-use\":\n                ItemUse(m);\n",
     "            case \"item-use\":\n"
     "                if (storeHost?.ItemUse(m) is { } storeUse) { Console.WriteLine($\"TIMELINE item-use store {JsonSerializer.Serialize(storeUse, json)}\"); Emit(storeUse); break; }\n"
     "                ItemUse(m);\n"),
    # 6. kill award next to the loot roll (rank 1: the kill record has no rank; FieldMonsterHpV3.Rank needs the observed HP, gap G7)
    ("                inventory.OnEnemyDefeated(corpse.BNpcNameId, $\"{slain}-{corpse.Generation}\") is { } dropped) Emit(dropped);\n",
     "                inventory.OnEnemyDefeated(corpse.BNpcNameId, $\"{slain}-{corpse.Generation}\") is { } dropped) Emit(dropped);\n"
     "        // store lane: 戰利水晶 by chance per kill (store-currency-v1, implementation_choice). OF_STORE_CURRENCY=1 only\n"
     "        if (storeHost is not null && Environment.GetEnvironmentVariable(\"OF_STORE_CURRENCY\") == \"1\")\n"
     "            foreach (var e in events)\n"
     "                if (e.Kind == \"enemy-defeated\" && e.TargetId is { } slainS && Defeated(v, slainS) is { } corpseS)\n"
     "                {\n"
     "                    var lvS = v.Monsters.FirstOrDefault(x => x.Id == slainS)?.Level ?? v.RecentKills.LastOrDefault(k => k.MonsterId == slainS)?.Level ?? 1;\n"
     "                    if (storeHost.OnEnemyDefeated(lvS, 1, $\"{slainS}-{corpseS.Generation}\") is { } crystals) Emit(crystals);\n"
     "                }\n"),
]

# Delta for a tree that already merged the first drop (2026-12-08): OnDutyClear now takes the ContentFinderCondition row (first clear is
# decided by the persisted ClientStoreState.ClearedDuties), so the merged line that passed `first` must change.
PROGRAM_CS.insert(0,
    ("                dutyHost.StoreClear = (d, first, key) => { if (storeHost.OnDutyClear(null, d.TotalPlayers, d.LevelSync > 0 ? d.LevelSync : d.LevelRequired, first, key) is { } crystals) Emit(crystals); };\n",
     "                dutyHost.StoreClear = (d, first, key) => { if (storeHost.OnDutyClear(null, d.TotalPlayers, d.LevelSync > 0 ? d.LevelSync : d.LevelRequired, d.Cfc, key) is { } crystals) Emit(crystals); };\n"))

DUTYHOST_CS = [
    ("    public HashSet<int> Cleared { get; } = [];\n",
     "    public HashSet<int> Cleared { get; } = [];\n"
     "    /// <summary>store lane: called once per clear with (duty, first clear, clear key); Program.cs awards 戰利水晶 (OF_STORE_CURRENCY=1).</summary>\n"
     "    public Action<DutyDef, bool, string>? StoreClear { get; set; }\n"),
    ("                    var first = Cleared.Add(s.Duty.Cfc);\n",
     "                    var first = Cleared.Add(s.Duty.Cfc);\n"
     "                    StoreClear?.Invoke(s.Duty, first, $\"{s.Duty.Cfc}-{s.Instance}\");\n"),
]
