from ed import rep
R='D:/Download/remake/src/'
# ---- Combat APIs
rep(R+'Reimagined.Combat/CombatWorld.Territory.cs', """    public void SetHealthForTestAid(string actorId, int health)""", """    /// <summary>E19 item use (original-client route): HP restored by an item (TC ItemAction 847); returns the HP actually gained.</summary>
    public int RestoreHealthFromItem(string actorId, int amount)
    {
        var actor = RequireActor(actorId);
        if (actor.Health <= 0 || amount <= 0) return 0;
        var before = actor.Health;
        actor.Health = Math.Min(actor.MaxHealth, actor.Health + amount);
        return actor.Health - before;
    }

    /// <summary>E19 item use: MP restored by an item (TC ItemAction 848, INFERRED layout).</summary>
    public int RestoreManaFromItem(string actorId, int amount)
    {
        var actor = RequireActor(actorId);
        if (actor.Health <= 0 || amount <= 0) return 0;
        var before = actor.Mana;
        actor.Mana = Math.Min(actor.MaxMana, actor.Mana + amount);
        return actor.Mana - before;
    }

    /// <summary>E19 (client ClientTrigger 105, MEASURED sender 0xa4e280): the human cancelled its own cast.</summary>
    public bool CancelCastByClient(string actorId)
    {
        var actor = RequireActor(actorId);
        if (actor.Cast is null) return false;
        CancelCast(actor, "client-cancel");
        return true;
    }

    /// <summary>E19 (client ClientTrigger 104 ManuallyRemoveEffect): the human removed one of its own statuses (right-click).
    /// Removes the data statuses whose TC Status row is <paramref name="sourceStatusId"/>; returns how many.</summary>
    public int RemoveStatusByClient(string actorId, int sourceStatusId)
    {
        var actor = RequireActor(actorId);
        var gone = actor.Statuses.Where(kv => (int)Prop(kv.Value.Definition, "sourceStatusId") == sourceStatusId).Select(kv => kv.Key).ToList();
        foreach (var k in gone) actor.Statuses.Remove(k);
        if (sourceStatusId == 1204 && actor.LucidUntil > Tick) { actor.LucidUntil = Tick; gone.Add("lucid"); }
        return gone.Count;
    }

    public void SetHealthForTestAid(string actorId, int health)""")
# ---- consume op
rep(R+'Reimagined.Runs/ClientInventory.cs', """                case "discard":
                    if (req.SrcContainer == InvContainers.Equipped) return "cannot-discard-equipped";""", """                case "consume":
                    // E19 item use (client 473 type 2): one item of the stack is used up
                    if (req.SrcContainer == InvContainers.Equipped) return "cannot-use-equipped";
                    if (src.Quantity <= 1) w.Set(req.SrcContainer, req.SrcSlot, null); else src.Quantity -= 1;
                    return null;
                case "discard":
                    if (req.SrcContainer == InvContainers.Equipped) return "cannot-discard-equipped";""")
rep(R+'Reimagined.Runs/ClientInventory.cs', """        if (req.Op != "discard") primary.Add((req.DstContainer, req.DstSlot));""", """        if (req.Op is not ("discard" or "consume")) primary.Add((req.DstContainer, req.DstSlot));""")
rep(R+'Reimagined.Runs/ClientInventory.cs', """            if (!InvContainers.Movable(req.SrcContainer) || req.Op != "discard" && !InvContainers.Movable(req.DstContainer)) return "container-not-movable";
            if (req.SrcSlot < 0 || req.SrcSlot >= InvContainers.Capacity(req.SrcContainer) ||
                req.Op != "discard" && (req.DstSlot < 0 || req.DstSlot >= InvContainers.Capacity(req.DstContainer))) return "slot-out-of-range";""",
"""            var single = req.Op is "discard" or "consume";
            if (!InvContainers.Movable(req.SrcContainer) || !single && !InvContainers.Movable(req.DstContainer)) return "container-not-movable";
            if (req.SrcSlot < 0 || req.SrcSlot >= InvContainers.Capacity(req.SrcContainer) ||
                !single && (req.DstSlot < 0 || req.DstSlot >= InvContainers.Capacity(req.DstContainer))) return "slot-out-of-range";""")
# ---- InventoryHost.Consume
rep(R+'Reimagined.OriginalFront/InventoryHost.cs', """    private static object Result(long ctx, string name, InventoryOutcome o) => new""", """    /// <summary>E19 item use: one item of the stack at (container, slot) is used up; the inv-result shape (accepted, changed slots).</summary>
    public object Consume(long ctx, int container, int slot, int item)
    {
        try { return Result(ctx, "consume", runs.InventoryOperate(op("inv-consume"), new InventoryRequest("consume", container, slot, 1, item))); }
        catch (RuleException e)
        {
            return new { type = "inv-result", ctx, op = "consume", accepted = false, reason = e.Code, changed = Array.Empty<object>(), truth = Array.Empty<object>(),
                equippedChanged = false, itemLevel = 0, equipped = Array.Empty<object>(), job = "", level = 0, gil = 0L };
        }
    }

    private static object Result(long ctx, string name, InventoryOutcome o) => new""")
# ---- Program: gauge emit
p=R+'Reimagined.OriginalFront/Program.cs'
rep(p, """            // E6: the job gauge from the rules' own element state (the values used for damage and MP)
            var g = (me.AstralFire, me.UmbralIce, me.UmbralHearts, me.Polyglot, me.Paradox, me.EnochianActive, me.ElementalMaximum);
            if (g != shownGauge)
            {
                shownGauge = g;
                Emit(new { type = "gauge", jobId = me.JobId, astralFire = me.AstralFire, umbralIce = me.UmbralIce, umbralHearts = me.UmbralHearts,
                    polyglot = me.Polyglot, paradox = me.Paradox, enochian = me.EnochianActive, elementalMaximum = me.ElementalMaximum });
            }""", """            // E6: the job gauge from the rules' own element state (the values used for damage and MP).
            // E19 (generic job gauge): every job's gauge resources (ActorSnapshot.Resources: kit gauges such as oath, beastGauge, lily,
            // bloodLily, aetherflow, repertoire), BLM Astral Soul and the Polyglot timer, and the tank stance flag. The front encodes the
            // ActorGauge 987 payload per ClassJob (work/lane-gauges/gauge_wire.json). The key leaves the timer out (the client ticks it).
            var res = me.Resources ?? new Dictionary<string, ResourceSnapshot>();
            var resKey = string.Join(",", res.Where(r => r.Key != "mana").OrderBy(r => r.Key, StringComparer.Ordinal).Select(r => $"{r.Key}={r.Value.Value}/{r.Value.Maximum}"));
            var g = (me.JobId, me.AstralFire, me.UmbralIce, me.UmbralHearts, me.Polyglot, me.Paradox, me.EnochianActive, me.ElementalMaximum, me.AstralSoul, me.TankStanceActive, resKey);
            if (g != shownGauge)
            {
                shownGauge = g;
                // Polyglot/Enochian timer: ms left of the 30 s window (ActionParam 27, MEASURED client max); the rules count progress up
                var polyMs = me.EnochianActive && me.PolyglotMaximum > 0
                    ? (int)Math.Clamp(30000 - me.PolyglotProgressTicks * 1000L / CombatWorld.TicksPerSecond, 0, 30000) : 0;
                Emit(new { type = "gauge", jobId = me.JobId, astralFire = me.AstralFire, umbralIce = me.UmbralIce, umbralHearts = me.UmbralHearts,
                    polyglot = me.Polyglot, paradox = me.Paradox, enochian = me.EnochianActive, elementalMaximum = me.ElementalMaximum,
                    astralSoul = me.AstralSoul, polyglotTimerMs = polyMs, tankStance = me.TankStanceActive,
                    resources = res.Where(r => r.Key != "mana").ToDictionary(r => r.Key, r => new[] { r.Value.Value, r.Value.Maximum }) });
            }""")
rep(p, "    private (int, int, int, int, bool, bool, int) shownGauge = (-1, 0, 0, 0, false, false, 0);",
 "    private (string, int, int, int, int, bool, bool, int, int, bool, string) shownGauge = NoGauge;\n    private static readonly (string, int, int, int, int, bool, bool, int, int, bool, string) NoGauge = (\"\", -1, 0, 0, 0, false, false, 0, 0, false, \"\");")
s=open(p,encoding='utf-8',newline='').read(); s=s.replace("shownGauge = (-1, 0, 0, 0, false, false, 0);","shownGauge = NoGauge;"); open(p,'w',encoding='utf-8',newline='').write(s)
# ---- stance statuses
rep(p, """            if (actor.LucidUntil > now) Add(actor.Id, 1204, actor.LucidUntil, actor.Id);""", """            if (actor.LucidUntil > now) Add(actor.Id, 1204, actor.LucidUntil, actor.Id);
            // E19: tank stance as its TC Status (work/lane-gauges gauge-wire.md 3: the gauge's stance gem reads the status registry):
            // 79 鋼鐵信念 (GLA/PLD), 91 守護 (MRD/WAR), 743 深惡痛絕 (DRK), 1833 王家之盾 (GNB)
            if (actor.TankStanceActive && StanceStatus.TryGetValue(actor.JobId, out var stance)) Add(actor.Id, stance, 0, actor.Id);""")
rep(p, """    public const int FirestarterStatus = 165;""", """    public const int FirestarterStatus = 165;
    public static readonly Dictionary<string, int> StanceStatus = new(StringComparer.Ordinal) { ["GLA"] = 79, ["PLD"] = 79, ["MRD"] = 91, ["WAR"] = 91, ["DRK"] = 743, ["GNB"] = 1833 };""")
# ---- handlers
rep(p, """            case "intent-failed":""", """            case "player-target":
                PlayerTarget((string?)m["target"]);
                break;
            case "item-use":
                ItemUse(m);
                break;
            case "status-off":
                StatusOff((int?)m["statusId"] ?? 0);
                break;
            case "cast-cancel":
            {
                var ok = fields.Present(CharacterId) && fields.WorldOf(CharacterId).CancelCastByClient(CharacterId);
                Console.WriteLine($"TIMELINE client-cast-cancel accepted={ok} hostT={Now():F3}");
                Emit(new { type = "cast-cancel-result", accepted = ok });
                break;
            }
            case "howto-seen":
                HowtoSeen((int?)m["id"] ?? -1);
                break;
            case "emote":
                Console.WriteLine($"TIMELINE emote {(int?)m["emote"]} target {(string?)m["target"]} hostT={Now():F3}");
                if (questHost is not null && questHost.OnEmote((int?)m["emote"] ?? 0, (string?)m["target"]) is { } emoteAnswer) Emit(emoteAnswer);
                break;
            case "intent-failed":""")
rep(p, """            level = (career.Progress.TryGetValue(career.SelectedJobId, out var jp) ? jp.Level : 1), hp, mp, auto = Auto, allies = wantAllies });""",
 """            level = (career.Progress.TryGetValue(career.SelectedJobId, out var jp) ? jp.Level : 1), hp, mp, auto = Auto, allies = wantAllies,
            howtoSeen = HowtoSeenList() });""")
rep(p, """            case var tv when tv.StartsWith("travel ", StringComparison.Ordinal):""", """            case var sl when sl.StartsWith("setlevel ", StringComparison.Ordinal) && int.TryParse(sl[9..].Trim(), out var wantLevel):
                SetLevelTestAid(wantLevel); break;     // E19 TEST AID (labelled)
            case var tv when tv.StartsWith("travel ", StringComparison.Ordinal):""")
# ---- new methods (before Sprint section)
rep(p, """    // ------------------------------------------------------------------ E18 衝刺 (Sprint, Action 3 / GeneralAction 4)""", """    // ------------------------------------------------------------------ E19: client requests (CT 3 / 104 / 105 / 306 / 500, 473 type 2)
    /// <summary>E19 (rule original-front-player-target-v1, implementation_choice): the human's own target choice (client CT 3 SetTarget,
    /// MEASURED 0x5ed46d, forwarded by the front only when it differs from the target the auto-cast itself queued) becomes the player's
    /// preferred target (CombatWorld.SetTarget): the next decisions aim at it while it lives. A non-enemy or dead target is ignored.</summary>
    private void PlayerTarget(string? target)
    {
        if (!fields.Present(CharacterId)) return;
        var r = fields.WorldOf(CharacterId).SetTarget(CharacterId, target);
        Console.WriteLine($"TIMELINE player-target {target ?? "none"} accepted={r.Accepted} reason={r.Reason} hostT={Now():F3}");
    }

    private void StatusOff(int statusId)
    {
        var n = 0;
        if (fields.Present(CharacterId)) n = fields.WorldOf(CharacterId).RemoveStatusByClient(CharacterId, statusId);
        if (eventStatuses.TryGetValue(CharacterId, out var d) && d.Remove(statusId)) n++;
        shownStatus.Remove(CharacterId);
        Console.WriteLine($"TIMELINE status-off {statusId} removed={n} hostT={Now():F3}");
        Emit(new { type = "status-off-result", statusId, removed = n });
    }

    // HowTo (active help) ids the client reported as shown (CT 306), per character, in <state>/howto-seen.json (E19; replaces the blanket
    // --howto-seen 1 so a new character gets each TC guide once)
    private Dictionary<string, SortedSet<int>>? howto;
    private string HowtoPath => Path.Combine(a.StateDir, "howto-seen.json");
    private Dictionary<string, SortedSet<int>> HowtoAll()
    {
        if (howto is not null) return howto;
        howto = new(StringComparer.Ordinal);
        try
        {
            if (File.Exists(HowtoPath) && JsonSerializer.Deserialize<Dictionary<string, int[]>>(File.ReadAllText(HowtoPath)) is { } saved)
                foreach (var (k, v) in saved) howto[k] = new SortedSet<int>(v);
        }
        catch (Exception e) when (e is IOException or JsonException) { Console.WriteLine("HOWTO seen file unreadable: " + e.Message); }
        return howto;
    }
    private int[] HowtoSeenList() => HowtoAll().TryGetValue(CharacterId ?? "", out var s) ? s.ToArray() : [];
    private void HowtoSeen(int id)
    {
        if (id < 0 || id >= 37 * 8 || CharacterId is null) return;
        var all = HowtoAll();
        if (!all.TryGetValue(CharacterId, out var set)) all[CharacterId] = set = [];
        if (!set.Add(id)) return;
        try { File.WriteAllText(HowtoPath, JsonSerializer.Serialize(all.ToDictionary(k => k.Key, k => k.Value.ToArray()))); }
        catch (IOException e) { Console.WriteLine("HOWTO seen save failed: " + e.Message); }
        Console.WriteLine($"HOWTO seen {id} stored for {CharacterId} ({set.Count} ids)");
    }

    /// <summary>E19 item use (client ActionRequest 473 type 2, MEASURED sender 0x8999af): TC ItemAction of the item
    /// (data/original-client/items/item-actions.json from the local Item/ItemAction sheets): 847 HP potion (% of max HP, capped), 848 MP
    /// potion (INFERRED same layout), 844 food (Status 進食 48 for the row's seconds; the food's stat bonus is NOT applied: gap). One item is
    /// used up from the client's container/slot; the item's own recast (Item.Cooldowns seconds) is kept per ItemAction type.</summary>
    private Dictionary<int, JsonElement>? itemActions;
    private readonly Dictionary<int, double> itemReadyAt = [];
    private void ItemUse(JsonObject m)
    {
        var seq = (int?)m["seq"] ?? 0; var raw = (int?)m["item"] ?? 0; var item = raw % 1_000_000; var hq = raw >= 1_000_000 || ((bool?)m["hq"] ?? false);
        var c = (int?)m["c"] ?? -1; var s = (int?)m["s"] ?? -1; var ctx = (long?)m["ctx"] ?? 0;
        if (itemActions is null)
        {
            itemActions = [];
            var path = Path.Combine(a.ProjectRoot, "data", "original-client", "items", "item-actions.json");
            if (File.Exists(path))
                foreach (var p in JsonDocument.Parse(File.ReadAllText(path)).RootElement.GetProperty("items").EnumerateObject())
                    itemActions[int.Parse(p.Name)] = p.Value.Clone();
        }
        object Refuse(string why) { Console.WriteLine($"TIMELINE item-use seq={seq} item={item} refused {why}"); return new { type = "item-result", seq, item, hq, accepted = false, reason = why }; }
        if (!itemActions.TryGetValue(item, out var ia)) { Emit(Refuse("no-item-action")); return; }
        var type = ia.GetProperty("type").GetInt32();
        var data = (hq ? ia.GetProperty("hq") : ia.GetProperty("nq")).EnumerateArray().Select(x => x.GetInt32()).ToArray();
        var recast = ia.GetProperty("recastSeconds").GetDouble();
        var now = Now();
        if (itemReadyAt.TryGetValue(type, out var ready) && now < ready) { Emit(Refuse($"recast {ready - now:F1} s")); return; }
        if (InDuty && type == 844) { Emit(Refuse("in-duty")); return; }
        if (inventory is null) { Emit(Refuse("no-inventory")); return; }
        var present = fields.Present(CharacterId);
        var me = present ? fields.WorldOf(CharacterId).Snapshot().Actors.FirstOrDefault(x => x.Id == CharacterId) : null;
        if (me is { Health: <= 0 }) { Emit(Refuse("dead")); return; }
        var inv = inventory.Consume(ctx, c, s, item);
        var invEl = JsonSerializer.SerializeToElement(inv, json);
        if (!invEl.GetProperty("accepted").GetBoolean()) { Emit(Refuse("inventory " + invEl.GetProperty("reason").GetString())); return; }
        int amount = 0, statusId = 0; double seconds = 0;
        if (type is 847 or 848 && me is not null)
        {
            var max = type == 847 ? me.MaxHealth : me.MaxMana;
            var want = Math.Min(max * data[0] / 100, data[1]);
            amount = type == 847 ? fields.WorldOf(CharacterId).RestoreHealthFromItem(CharacterId, want) : fields.WorldOf(CharacterId).RestoreManaFromItem(CharacterId, want);
        }
        else if (type == 844)
        {
            statusId = data[0]; seconds = data[2];
            if (present) AddEventStatus(CharacterId, statusId, fields.WorldOf(CharacterId).Tick + (long)(seconds * CombatWorld.TicksPerSecond), CharacterId);
        }
        if (recast > 0) itemReadyAt[type] = now + recast;
        Console.WriteLine($"TIMELINE item-use seq={seq} item={item} hq={hq} type={type} amount={amount} status={statusId} {seconds}s recast={recast}s from {c}/{s} hostT={now:F3}");
        Emit(new { type = "item-result", seq, item, hq, accepted = true, actionType = type, amount, statusId, seconds, recastSeconds = recast, inv });
    }

    /// <summary>E19 TEST AID (labelled; experiment saves only): 'setlevel N' raises the selected job to level N in session (career EXP grant
    /// outside the field run, the run restarted at the same spot); the diff then sends the level message (UpdateClassInfo, traits).</summary>
    private void SetLevelTestAid(int level)
    {
        if (!a.StateDir.Replace('\\\\', '/').Contains("/state/original-client-runs/", StringComparison.Ordinal)) { Say("TEST AID setlevel refused: only for state/original-client-runs/<name>"); return; }
        var c = Career(); var job = c.SelectedJobId;
        var p = c.Progress.TryGetValue(job, out var jp) ? jp : null;
        var from = p?.Level ?? 1; long need = 0;
        for (var l = from; l < Math.Min(level, 100); l++) need += RunService.CareerExperienceToNext(l);
        need -= p?.Experience ?? 0;
        if (need <= 0) { Say($"TEST AID setlevel {level}: already Lv{from}"); return; }
        var inField = fields.Present(CharacterId);
        if (inField) fields.Leave(CharacterId, "test-setlevel", tick);
        runs.GrantCareerExperience(Op("test-setlevel"), job, need);
        if (inField) { fields.Resume(runs.GetCharacter(Owner, CharacterId), tick); ApplyCompanions(); }
        Console.WriteLine($"TEST LEVEL setlevel {job} {from} -> {Career().Progress[job].Level} (TEST AID)");
        Say($"TEST AID setlevel {job} Lv{from} -> Lv{Career().Progress[job].Level}");
    }

    // ------------------------------------------------------------------ E18 衝刺 (Sprint, Action 3 / GeneralAction 4)""")
print('e2 ok')
