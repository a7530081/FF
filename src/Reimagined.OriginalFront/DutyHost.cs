using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E16 merge of work/lane-duty (PATCH.md 2 and 4), only attached when OF_DUTY=1 (default path untouched). JSON lines, no sockets:
///   front -> rules {"type":"duty-sync"}                         -> {"type":"duty-state", unlocked[], cleared[], active}
///   front -> rules {"type":"duty-op","ctx","op":...}            -> {"type":"duty-result","ctx","op","accepted","reason","action",...}
///     ops: list | register {cfc} | commence {answer} | loaded | event {kind:"boss-down", bnpcName} | coffer {index} | wipe | leave {mode} | abandon
/// The bridge supplies a field check whenever instance combat is enabled. Standalone rules
/// replays can omit that check. A successful registration alone cannot prove world entry.
/// </summary>
public sealed class DutyHost(DutyCatalog catalog, RunService runs, Func<string, Operation> op, Action<string> say,
    Func<(string JobId, string Role, int Level, IReadOnlyCollection<int> QuestsSeen, (int Territory, double X, double Y, double Z, double Rot) Here)> who)
{
    public DutyCatalog Catalog => catalog;
    /// <summary>Installed by the combat host after its maps are loaded. Leave null for a standalone rules replay.</summary>
    public Func<DutyDef, bool>? FieldAvailable { get; set; }
    // Only the integrated host supplies inventory and matching sheet data.
    // Standalone progression simulations deliberately have neither.
    internal Func<DutyDef, string?>? EquipmentRefusal { get; set; }
    internal Func<DutyDef, int>? EquipmentSyncLimit { get; set; }
    public const string FieldRefusal = "duty-field-unavailable";
    internal Func<bool>? MoogleAtLaunch { get; set; }
    internal Func<bool>? LeviathanAtLaunch { get; set; }
    public bool CanEnterField(DutyDef duty) => duty.Cfc==72
        ? QuestRules.LeviathanTrial && duty.LeviathanCombat!=null && duty.LeviathanTail!=null &&
          LeviathanAtLaunch!=null && EquipmentRefusal!=null && FieldAvailable?.Invoke(duty)==true
        : duty.Cfc==66
        ? QuestRules.MoogleTrial && duty.MoogleCombat!=null && MoogleAtLaunch!=null &&
          EquipmentRefusal!=null && FieldAvailable?.Invoke(duty)==true
        : duty.Cfc==77
        ? (duty.ThunderObservation!=null ^ duty.ThunderCombat!=null) &&
          EquipmentRefusal!=null && FieldAvailable?.Invoke(duty)==true
        : FieldAvailable?.Invoke(duty) ?? true;
    public Func<int,int,int,(int Territory,double X,double Y,double Z,double Rot)?>? FinaleLanding { get; set; }

    public static (int Territory,double X,double Y,double Z,double Rot)? FinaleExit(
        DutySession session,string operation,int seq,
        Func<int,int,int,(int Territory,double X,double Y,double Z,double Rot)?> resolve)
    {
        if (operation!="leave" || session.Phase!=DutyPhase.Cleared || session.Duty.UnlockQuest!=70058 ||
            (session.Duty.Cfc,session.Duty.Territory,seq) is not ((16,1044,3) or (830,1048,5))) return null;
        return resolve(seq,session.Duty.Cfc,session.Duty.Territory);
    }
    public DutySession? Active { get; private set; }
    public IReadOnlySet<int> Cleared => runs.DutyClearSnapshot(op("duty-clear-sync"));
    /// <summary>store lane: called once per clear with (duty, first clear, clear key); Program.cs awards 戰利水晶 (OF_STORE_CURRENCY=1).</summary>
    public Action<DutyDef, bool, string>? StoreClear { get; set; }
    private int nextInstance = 1;
    private DutyDifficultyRegistration? registrationIdentity;

    // The finder may lose its reply during a transition, before it knows the new ticket.
    internal void CancelPendingFieldTrial()
    {
        if (Active is not {Duty.Cfc:66 or 72, Phase:DutyPhase.Registered} pending) return;
        pending.Leave();
        Active = null;
        registrationIdentity = null;
    }

    // Only the bridge can cancel a just-started transition. No gameplay request calls this.
    internal object RefuseArrival(DutySession pending, long ctx)
    {
        if (ReferenceEquals(Active, pending) && pending.Phase == DutyPhase.Entered)
        {
            if (pending.Duty.Cfc is (66 or 72)) pending.Leave();
            Active = null;
            registrationIdentity = null;
        }
        return Result(ctx, "commence", false, "duty-arrival-unavailable");
    }

    // Earlier in-process callers omit these optional fields. An explicit mismatching
    // identity must never be treated as the current duty, even for a same-named boss.
    private static bool MatchesRequest(DutyDef duty, JsonObject message, int? instance = null)
    {
        bool Match(string field, int expected) => !message.TryGetPropertyValue(field, out var value) ||
            value is JsonValue v && v.TryGetValue<int>(out var actual) && actual == expected;
        return Match("cfc", duty.Cfc) && Match("territory", duty.Territory) &&
            Match("instanceContentRow", duty.InstanceContentRow) && (!instance.HasValue || Match("instance", instance.Value)) &&
            (!message.TryGetPropertyValue("difficulty", out var label) || label is JsonValue text &&
                text.TryGetValue<string>(out var difficulty) && difficulty == DutyDifficultyCatalog.RegisteredDifficulty(duty.Cfc));
    }

    private bool MatchesRegistration(DutySession session, JsonObject message) =>
        registrationIdentity is { } id && MatchesRequest(session.Duty, message, session.Instance) &&
        id.Matches(session, new(session.Duty.Cfc, session.Duty.Territory, session.Duty.InstanceContentRow), session.Instance);

    /// <summary>E22 rule original-duty-clear-exp-v1 (data/original-client/duties/clear-exp.json, T1 InstanceContent): EXP per clear by CFC.</summary>
    public Dictionary<int, long> ClearExp { get; set; } = [];
    /// <summary>E24: coffer item grant through the inventory lane (Program wires InventoryHost.OnCofferItem and emits its inv-loot message).</summary>
    public Func<int, string, (bool Accepted, string? Reason)>? CofferGrant { get; set; }
    /// <summary>E26-duty (host with OF_OPENING=1 and, since E26-fix, OF_OPENING_NO_EXIT=1 only; null otherwise, so nothing changes): true while the character stands in an opening territory.
    /// Registration is refused there (rule opening-no-exit-v1: no way out but the quest move), for the client op, a Duty Finder path and the
    /// `duty start` test aid alike (skipUnlock does not skip it). The reason text equals TravelHost.OpeningRefusal (checked in the self-test);
    /// it is a local constant because Duty.Checks compiles this file without TravelHost.cs.</summary>
    public Func<bool>? InQuestBattle { get; set; }
    public Func<bool>? InOpening { get; set; }
    public Func<bool>? IsArtisan { get; set; }
    public const string OpeningRefusal = "opening-territory";
    public static Dictionary<int, long> LoadClearExp(string dir)
    {
        var res = new Dictionary<int, long>();
        var path = Path.Combine(dir, "clear-exp.json");
        if (!File.Exists(path)) return res;
        using var doc = System.Text.Json.JsonDocument.Parse(File.ReadAllBytes(path));
        foreach (var d in doc.RootElement.GetProperty("duties").EnumerateObject())
        {
            var clear = d.Value.GetProperty("clearExp").GetInt64();
            if (clear <= 0) clear = d.Value.GetProperty("finalBossExp").GetInt64() + d.Value.GetProperty("bossExp").EnumerateArray().Sum(x => x.GetInt64());
            res[int.Parse(d.Name)] = clear;
        }
        return res;
    }

    /// <summary>AI members per role (implementation_choice: the jobs the companion planner already serves; distinct inside one party).</summary>
    public static readonly IReadOnlyDictionary<string, string[]> RoleJobs = new Dictionary<string, string[]>
    {
        ["tank"] = ["GLA", "MRD"], ["healer"] = ["CNJ", "SCH"], ["damage"] = ["ARC", "LNC", "PGL", "ROG", "THM"]
    };

    private object Award(long ctx, string name, DutySession s)
    {
        long exp = ClearExp.TryGetValue(s.Duty.Cfc, out var ce) && ce > 0 ? ce : 0;
        var (first, gil) = runs.AwardDutyClear(op("duty-clear-award"), s.Duty.Cfc, s.Duty.ClearGil, exp);
        StoreClear?.Invoke(s.Duty, first, $"{s.Duty.Cfc}-{s.Instance}");
        if (exp > 0) say($"duty clear EXP {exp} ({s.Duty.Name}, InstanceContent T1)");
        return Result(ctx, name, true, null, "award", new { firstClear = first, gil, exp, coffers = s.Duty.Coffers.Count });
    }

    // Internal bridge path only. A matching name or placement from a duty-op is insufficient.
    internal object? OnFieldWipe(long tick) => HandleCore(new JsonObject
        { ["type"]="duty-op", ["ctx"]=0L, ["op"]="wipe" },tick,false,true);

    internal object? OnLeviathanFieldDefeat(DutySession session,Func<bool> verify)
    {
        if (!ReferenceEquals(Active,session) || session is not {Phase:DutyPhase.Entered,Launch.Territory:135,
            Duty:{Cfc:72,Territory:281,InstanceContentRow:20017,TotalPlayers:8,LeviathanCombat:not null,LeviathanTail:not null}} ||
            !MatchesRegistration(session,new JsonObject()) || !CanEnterField(session.Duty) ||
            !runs.LeviathanRegistered(op("leviathan-verify"),session) || !verify() ||
            !session.LeviathanFieldCleared || session.Phase!=DutyPhase.Cleared) return null;
        return Award(0,"event",session);
    }

    internal object? OnMoogleFieldDefeat(DutySession session, Func<bool> verify)
    {
        if (!ReferenceEquals(Active,session) || session is not {Phase:DutyPhase.Entered,
            Duty:{Cfc:66,Territory:1067,InstanceContentRow:20011,TotalPlayers:8,MoogleCombat:not null},Launch.Territory:152} ||
            !MatchesRegistration(session,new JsonObject()) || !CanEnterField(session.Duty) ||
            !runs.MoogleRegistered(op("moogle-verify"),session) || !verify() ||
            !session.MoogleFieldCleared || session.Phase!=DutyPhase.Cleared) return null;
        return Award(0,"event",session);
    }

    internal object? OnThunderFieldDefeat(DutySession session, Func<bool> verify)
    {
        if (!ReferenceEquals(Active,session) || session.Phase!=DutyPhase.Entered ||
            session.Duty.ThunderCombat==null || !MatchesRegistration(session,new JsonObject()) ||
            !CanEnterField(session.Duty) || !verify() || !session.ThunderFieldCleared ||
            session.Phase!=DutyPhase.Cleared) return null;
        return Award(0,"event",session);
    }

    public object? OnInstanceDefeat(int? territory, int nameId, bool retreated, long tick, long placement=0, int baseId=0)
    {
        if (retreated || Active is not { Phase: DutyPhase.Entered } session || session.Duty.Territory != territory) return null;
        if (session.Duty.Cfc is 66 or 72) return null; // Only the bound field can prove the complete encounter.
        if (session.Duty.Cfc==77)
        {
            // This placement identifies only a candidate. Never send an award, advance
            // a quest, or call the generic final-boss path on a review observation.
            if (session.ObserveThunderDefeat(session.Duty.Territory,nameId,placement,baseId))
                say($"duty: 77 instance {session.Instance} target observed; director evidence pending");
            return null;
        }
        if (session.BossesDown.Contains(nameId) || !session.Duty.Bosses.Any(b => b.BNpcNameId == nameId)) return null;
        // The trial uses the installed legacy placement. No base substitution from other builds.
        if (session.Duty.Cfc==830 && !session.ExpectedUltima(nameId,placement,baseId)) return null;
        if (session.Duty.Cfc is 15 or 16 && !session.Duty.Bosses.Any(b=>b.BNpcNameId==nameId && b.RequiredSpawn==(placement,baseId))) return null;
        if (session.Duty.Cfc==58 && (session.Duty.Bosses is not [{ RequiredSpawn:{} expected }] ||
            expected!=(placement,baseId))) return null;
        if (session.Duty.Cfc is 1 or 2 or 3 or 4 or 56 && session.Duty.Bosses.Any(b=>b.BNpcNameId==nameId &&
            b.RequiredSpawn is {} source && source!=(placement,baseId))) return null;
        if (session.Duty.Cfc==6 && (territory!=1040 || nameId!=422 || placement!=3632938 || baseId!=255)) return null;
        // Three placements share the same name. Only the upper chamber is a trial clear.
        if (session.Duty.Cfc==11 && (territory!=1042 || nameId!=1680 || placement!=4001014 || baseId!=1455)) return null;
        if (session.Duty.Cfc==8 && (territory!=1041 || nameId!=1279 || placement!=3977791 || baseId!=428)) return null;
        return HandleCore(new JsonObject { ["type"] = "duty-op", ["ctx"] = 0L, ["op"] = "event",
            ["kind"] = "boss-down", ["bnpcName"] = nameId }, tick, false, true, placement, baseId);
    }

    // LogMessageContentOpen occurs in the briefing scene, before the instance step.
    // Keep later story stages eligible after the first clear.
    public static IEnumerable<int> UnlockQuests(QuestSnapshot snapshot) =>
        snapshot.Completed.Concat(snapshot.Active.Where(a => a.Quest switch
        {
            66726 => a.Seq == 7,
            66897 => a.Seq == 1,
            69421 => a.Seq == 5,
            65781 => a.Seq is 4 or 255,
            66213 => a.Seq is 2 or 255,
            66196 => a.Seq is 3 or 4 or 5 or 255,
            66055 => a.Seq is 2 or 3 or 255,
            70058 => a.Seq is 2 or 3 or 4 or 5 or 6 or 7 or 255,
            66393 or 69409 => a.Seq is 2 or 255,
            66368 or 66488 => a.Seq is 3 or 4 or 255,
            66337 => a.Seq is 2 or 3 or 4 or 255,
            66050 => a.Seq is 2 or 3 or 255,
            65879 => a.Seq is 4 or 5 or 255,
            _ => true
        }).Select(a => a.Quest));

    public static bool UltimaUnlocked(QuestSnapshot snapshot) =>
        snapshot.Completed.Contains(70058) || snapshot.Active.Any(a=>a.Quest==70058 && a.Seq is 4 or 5 or 6 or 7 or 255);

    private bool Eligible(DutyDef duty, int level, IReadOnlyCollection<int> quests) =>
        (duty.UnlockQuest == 0 || quests.Contains(duty.UnlockQuest)) && level >= duty.LevelRequired &&
        (duty.Cfc != 830 || UltimaUnlocked(runs.GetQuestSnapshot(op("quest-sync")))) &&
        (duty.Cfc != 72 || LeviathanAtLaunch?.Invoke()==true &&
            runs.GetQuestSnapshot(op("quest-sync")).Active.Any(q=>q.Quest==66897 && q.Seq==1)) &&
        (duty.MoogleCombat == null || MoogleAtLaunch?.Invoke()==true &&
            runs.GetQuestSnapshot(op("quest-sync")).Active.Any(q=>q.Quest==66726 && q.Seq==7)) &&
        (duty.Cfc != 77 || runs.GetQuestSnapshot(op("quest-sync")).Active.Any(q => q.Quest==69421 && q.Seq==5));

    public IEnumerable<int> Unlocked()
    {
        var w = who();
        return catalog.Duties.Values.Where(d => Eligible(d, w.Level, w.QuestsSeen) && CanEnterField(d)).Select(d => d.Cfc);
    }

    public object Sync() => new
    {
        type = "duty-state", unlocked = Unlocked().OrderBy(x => x).ToArray(), cleared = Cleared.OrderBy(x => x).ToArray(),
        active = Active is { } s ? new { cfc = s.Duty.Cfc, instance = s.Instance, state = s.Phase.ToString().ToLowerInvariant(), territory = s.Duty.Territory } : null
    };

    /// <summary>Party slots with jobs: the player's own slot keeps its job; recruits take distinct jobs per role (never the player's job).</summary>
    public static List<(DutySlot Slot, string Job)> FillParty(List<DutySlot> plan, string playerJob,
        SkillCatalog? skills = null, int level = 0)
    {
        // The field world derives the same seven builds from the actual skill
        // catalogue. Missing roles or a stale leader must fail before entering.
        if (skills != null)
        {
            if (plan.Count == 8)
            {
                var recruits = CompanionPlanner.PlanFullDuty(skills, playerJob, level, plan);
                if (recruits == null) return [];
                int next = 0;
                return plan.Select(s => (s, s.Player ? playerJob : recruits[next++].JobId)).ToList();
            }
            var player = skills.Jobs.FirstOrDefault(j => j.Id == playerJob);
            if (player == null || player.IsArtisan || !DutyParty.HasFullParty(plan, 4) ||
                !plan.SequenceEqual(DutyParty.Plan(4, player.PartyRole)!)) return [];
        }
        // Keep existing light-party choices, excluding the leader's base class too.
        var used = new HashSet<string>(StringComparer.Ordinal) { playerJob };
        if (skills != null) used.Add(skills.ProgressionTrack(playerJob));
        var res = new List<(DutySlot, string)>();
        foreach (var s in plan)
        {
            if (s.Player) { res.Add((s, playerJob)); continue; }
            var job = RoleJobs[s.Role].FirstOrDefault(j => !used.Contains(j) && (skills == null ||
                skills.Jobs.Any(x => x.Id == j && x.PartyRole == s.Role && (x.BaseJobId == null || x.PromotionLevel <= level)) &&
                skills.Builds.Any(b => b.JobIds.Contains(j))));
            if (job == null) return [];
            used.Add(job); res.Add((s, job));
        }
        return res;
    }

    private object Result(long ctx, string opName, bool ok, string? reason, string action = "none", object? extra = null)
    {
        var o = new JsonObject { ["type"] = "duty-result", ["ctx"] = ctx, ["op"] = opName, ["accepted"] = ok, ["reason"] = reason, ["action"] = action };
        if (Active is { } s) { o["cfc"] = s.Duty.Cfc; o["instance"] = s.Instance; o["territory"] = s.Duty.Territory; o["state"] = s.Phase.ToString().ToLowerInvariant(); }
        if (extra is not null) foreach (var (k, v) in JsonNode.Parse(System.Text.Json.JsonSerializer.Serialize(extra))!.AsObject()) o[k] = v?.DeepClone();
        if (!ok) say($"duty: {opName} refused: {reason}");
        return o;
    }

    /// <summary>Handles duty-sync and duty-op (null for another type). Never throws.</summary>
    public object? Handle(JsonObject m, long tick, bool skipUnlock = false) => HandleCore(m,tick,skipUnlock,false);

    private object? HandleCore(JsonObject m, long tick, bool skipUnlock, bool fieldDeath, long placement=0, int baseId=0)
    {
        var type = (string?)m["type"] ?? "";
        if (type == "duty-sync") return Sync();
        if (type != "duty-op") return null;
        var ctx = (long?)m["ctx"] ?? 0; var name = (string?)m["op"] ?? "";
        try
        {
            switch (name)
            {
                case "list":
                    return Result(ctx, name, true, null, "state", new { unlocked = Unlocked().Select(c => new { cfc = c, name = catalog.Duties[c].Name }).ToArray() });
                case "register":
                {
                    var cfc = (int?)m["cfc"] ?? 0;
                    if (Active is not null) return Result(ctx, name, false, "duty-in-progress");
                    if (InQuestBattle?.Invoke() == true) return Result(ctx, name, false, "quest-battle-busy");
                    if (!catalog.Duties.TryGetValue(cfc, out var d)) return Result(ctx, name, false, "unknown-duty");
                    if (!MatchesRequest(d, m)) return Result(ctx, name, false, "duty-registration-mismatch");
                    if (IsArtisan?.Invoke() == true) return Result(ctx, name, false, "combat-job-required");
                    if (InOpening is not null && InOpening()) return Result(ctx, name, false, OpeningRefusal);   // E26-duty
                    var w = who();
                    if ((!skipUnlock || d.Cfc==72 || d.ThunderCombat!=null || d.MoogleCombat!=null) && !Eligible(d, w.Level, w.QuestsSeen)) return Result(ctx, name, false, "duty-locked");
                    // Test aids may skip quest eligibility, never the field or party identity.
                    if (!CanEnterField(d)) return Result(ctx, name, false, FieldRefusal);
                    if (EquipmentRefusal?.Invoke(d) is { } equipment)
                        return Result(ctx, name, false, equipment);
                    if (DutyParty.Plan(d.TotalPlayers, w.Role) is not { } plan) return Result(ctx, name, false, "party-size-unsupported");
                    var registration = new DutySession(d, nextInstance++, plan, w.Here);
                    if (DutyDifficultyRegistration.Capture(registration) is not { } identity)
                        return Result(ctx, name, false, "invalid-duty-registration");
                    if (d.Cfc==72 && (w.Here.Territory!=135 || !runs.RegisterLeviathan(op("leviathan-registration"),registration)))
                        return Result(ctx,name,false,"leviathan-registration-required");
                    if (d.Cfc==66 && (w.Here.Territory!=152 || !runs.RegisterMoogle(op("moogle-registration"),registration)))
                        return Result(ctx,name,false,"moogle-registration-required");
                    if (d.Cfc==77 && ((d.ThunderObservation==null && d.ThunderCombat==null) ||
                        !runs.RegisterThunder(op("thunder-registration"),registration)))
                        return Result(ctx, name, false, "thunder-registration-required");
                    if (registration.TotoBound) runs.RegisterToto(op("toto-registration"),registration);
                    if (registration.ManorBound && RunService.ManorEnabled) runs.RegisterManor(op("manor-registration"),registration);
                    registrationIdentity = identity;
                    Active=registration;
                    say($"duty: registered {d.Cfc} {d.Name} ({d.TotalPlayers} players); queue pops at once (implementation_choice)");
                    return Result(ctx, name, true, null, "ready", new { timeLimitMin = d.TimeLimitMin, levelSync = d.LevelSync });
                }
                case "commence":
                {
                    if (Active is not { } s) return Result(ctx, name, false, "not-registered");
                    if (!MatchesRegistration(s, m) || s.Duty.Cfc is (66 or 72) && (!m.ContainsKey("instance") || !m.ContainsKey("cfc") ||
                        m["answer"] is not JsonValue reply || !reply.TryGetValue<string>(out var answer) || answer is not ("commence" or "withdraw")))
                        return Result(ctx, name, false, "duty-registration-mismatch");
                    // A delayed withdrawal must not discard a party that has already zoned in.
                    if (s.Phase != DutyPhase.Registered) return Result(ctx, name, false, "not-registered");
                    if ((string?)m["answer"] == "withdraw")
                    {
                        if (s.Duty.Cfc is (66 or 72)) CancelPendingFieldTrial();
                        else { Active = null; registrationIdentity = null; }
                        return Result(ctx, name, true, null, "none");
                    }
                    if (InQuestBattle?.Invoke() == true) return Result(ctx, name, false, "quest-battle-busy");
                    if (IsArtisan?.Invoke() == true) return Result(ctx, name, false, "combat-job-required");
                    // A field can become unavailable after recruitment. Retain the queue for withdrawal.
                    if (!CanEnterField(s.Duty))
                        return Result(ctx, name, false, FieldRefusal);
                    if (EquipmentRefusal?.Invoke(s.Duty) is { } equipment)
                        return Result(ctx, name, false, equipment);
                    var leader = who();
                    if (s.Duty.Cfc==72 && (s.Launch.Territory!=135 || leader.Here.Territory!=135 ||
                        !Eligible(s.Duty,leader.Level,leader.QuestsSeen) || !runs.LeviathanRegistered(op("leviathan-confirm"),s)))
                        return Result(ctx,name,false,"leviathan-registration-required");
                    if (s.Duty.Cfc==66 && (s.Launch.Territory!=152 || leader.Here.Territory!=152 ||
                        !Eligible(s.Duty,leader.Level,leader.QuestsSeen) || !runs.MoogleRegistered(op("moogle-confirm"),s)))
                        return Result(ctx,name,false,"moogle-registration-required");
                    if (s.Duty.Cfc==77 && (leader.Here.Territory!=s.Launch.Territory ||
                        !Eligible(s.Duty,leader.Level,leader.QuestsSeen)))
                        return Result(ctx,name,false,"thunder-registration-required");
                    int level = s.Duty.LevelSync > 0 ? Math.Min(leader.Level, s.Duty.LevelSync) : leader.Level;
                    var assigned = FillParty(s.Party, leader.JobId, runs.Catalog, level);
                    if (assigned.Count != s.Duty.TotalPlayers)
                        return Result(ctx, name, false, "duty-party-unavailable");
                    if (s.Enter(tick) is { } why) return Result(ctx, name, false, why);
                    var party = assigned.Select(p => new { slot = p.Slot.Slot, party = p.Slot.Party, role = p.Slot.Role, jobId = p.Job, player = p.Slot.Player }).ToArray();
                    var pos = s.Duty.Entrance ?? [0, 0, 0];
                    return Result(ctx, name, true, null, "enter", new { x = pos[0], y = pos[1], z = pos[2], rot = 0.0, popRange = 0, timeLimitMin = s.Duty.TimeLimitMin, party,
                        note = "arrival = INFERRED entrance marker (lane-duty M4); instance packets beyond PrepareZoning/InitZone unknown" });
                }
                case "event" when (string?)m["kind"] == "boss-down":
                {
                    if (Active is not { } s) return Result(ctx, name, false, "not-in-duty");
                    if (!MatchesRegistration(s, m)) return Result(ctx, name, false, "duty-registration-mismatch");
                    if (s.Duty.Cfc is 66 or 72 || !fieldDeath && s.Duty.FieldFinalOnly) return Result(ctx,name,false,"duty-field-event-required");
                    if (s.TotoBound && !fieldDeath) return Result(ctx,name,false,"toto-placement-required");
                    if (s.Duty.Cfc is 2 or 3 or 4 && !fieldDeath && s.Duty.Bosses.Any(b=>b.RequiredSpawn!=null))
                        return Result(ctx,name,false,s.Duty.Cfc switch { 2=>"tam-tara-placement-required", 3=>"copperbell-placement-required", _=>"sastasha-placement-required" });
                    if (s.Duty.Cfc==56 && !fieldDeath && s.Duty.Bosses.Any(b=>b.RequiredSpawn!=null))
                        return Result(ctx,name,false,"ifrit-placement-required");
                    if (s.Duty.Cfc==58 && !fieldDeath) return Result(ctx,name,false,"garuda-placement-required");
                    if (s.Duty.Cfc==11 && !fieldDeath) return Result(ctx,name,false,"vigil-placement-required");
                    if (s.Duty.Cfc==8 && !fieldDeath) return Result(ctx,name,false,"bray-placement-required");
                    if (s.Duty.Cfc==6 && !fieldDeath) return Result(ctx,name,false,"manor-placement-required");
                    if (s.Duty.Cfc==15 && !fieldDeath) return Result(ctx,name,false,"castrum-placement-required");
                    if (s.Duty.Cfc==16 && !fieldDeath) return Result(ctx,name,false,"praetorium-placement-required");
                    if (s.Duty.Cfc==830 && !fieldDeath) return Result(ctx,name,false,"ultima-placement-required");
                    // Only the field observer can credit a kill in combat mode, including
                    // legacy catalogue entries without an explicit final placement.
                    if (!fieldDeath && FieldAvailable is not null)
                        return Result(ctx,name,false,"duty-field-event-required");
                    int nameId=(int?)m["bnpcName"] ?? 0;
                    var error=s.Duty.Cfc is 15 or 16 or 830 ? s.TrialDefeat(nameId,placement,baseId) : s.BossDown(nameId,placement,baseId);
                    if (error!=null) return Result(ctx,name,false,error);
                    if (s.Phase != DutyPhase.Cleared) return Result(ctx, name, true, null, "state");
                    return Award(ctx,name,s);
                }
                case "coffer":
                {
                    if (Active is not { } s) return Result(ctx, name, false, "not-in-duty");
                    if (!MatchesRegistration(s, m)) return Result(ctx, name, false, "duty-registration-mismatch");
                    // E24 (owner click, e24-dsas): the client's own chest click (op 383) names no coffer row: index -1 = the next unopened one
                    var index = (int?)m["index"] ?? -1;
                    if (index < 0) index = Enumerable.Range(0, s.Duty.Coffers.Count).Where(i => !s.CoffersOpened.Contains(i)).DefaultIfEmpty(-1).First();
                    if (index < 0 && s.Duty.Coffers.Count > 0) return Result(ctx, name, false, "already-opened");
                    var (item, why) = s.OpenCoffer(index);
                    if (why is not null) return Result(ctx, name, false, why);
                    if (item == 0) return Result(ctx, name, true, null, "award", new { items = Array.Empty<object>() });
                    if (CofferGrant is { } grant)
                    {   // E24: through the inventory lane (inv-loot -> client container + obtain line), keyed per duty instance and coffer
                        var (ok, reason) = grant(item, $"{s.Duty.Cfc}-{s.Instance}-{index}");
                        if (!ok && DutySession.RetryCoffer(reason)) s.ReturnCoffer(index, item);
                        return Result(ctx, name, ok, ok ? null : reason, "award", new { items = new[] { new { item, qty = 1 } } });
                    }
                    var g = runs.GrantItem(op("duty-coffer"), item, 1);
                    if (!g.Result.Accepted && DutySession.RetryCoffer(g.Result.Reason)) s.ReturnCoffer(index, item);
                    return Result(ctx, name, g.Result.Accepted, g.Result.Accepted ? null : g.Result.Reason, "award", new { items = new[] { new { item, qty = 1 } } });
                }
                case "wipe":
                {
                    if (Active is not { } s) return Result(ctx, name, false, "not-in-duty");
                    if (!MatchesRegistration(s, m)) return Result(ctx, name, false, "duty-registration-mismatch");
                    if (s.Duty.Cfc is 66 or 72 && !fieldDeath) return Result(ctx,name,false,"duty-field-event-required");
                    return s.Wipe() is { } why ? Result(ctx, name, false, why) : Result(ctx, name, true, null, "state", new { wipes = s.Wipes });
                }
                case "leave" or "abandon":
                {
                    if (Active is not { } s) return Result(ctx, name, false, "not-in-duty");
                    if (s.Duty.Cfc==72 && s.Phase==DutyPhase.Registered)
                        return Result(ctx,name,false,"duty-not-entered");
                    // Abandon remains available if the roster was damaged, but never targets another instance.
                    if (!MatchesRequest(s.Duty, m, s.Instance) || name == "leave" && !MatchesRegistration(s, m))
                        return Result(ctx, name, false, "duty-registration-mismatch");
                    bool windReturn = s.Duty.Cfc==58 && s.Phase==DutyPhase.Cleared && name=="leave" &&
                        runs.GetQuestSnapshot(op("garuda-return")).Active.Any(x=>x.Quest==66055 && x.Seq==3);
                    bool airship = s.Duty.Cfc==11 && s.Phase==DutyPhase.Cleared && name=="leave" &&
                        runs.GetQuestSnapshot(op("vigil-return")).Active.Any(x=>x.Quest==66488 && x.Seq==4);
                    var finale=FinaleLanding is {} resolve && s.Duty.Cfc is 16 or 830
                        ? FinaleExit(s,name,runs.GetQuestSnapshot(op("finale-return")).Active.FirstOrDefault(x=>x.Quest==70058)?.Seq ?? 0,resolve)
                        : null;
                    if (s.TotoBound && s.Phase==DutyPhase.Cleared)
                        runs.TotoReturn(op("toto-return"),s);
                    if (s.ManorBound && RunService.ManorEnabled && s.Phase==DutyPhase.Cleared)
                        runs.ManorReturn(op("manor-return"),s);
                    if (s.Leave() is { } why) return Result(ctx, name, false, why);
                    var l = finale ?? s.Launch; Active = null; registrationIdentity = null;
                    // Trial arrival at the airship landing, TC Level 4332874 (inferred).
                    if (windReturn) l=(130,-40.7974,84,-1.47258,-1.91366); // TC POPRANGE2
                    if (airship) l=(132,10.1149,-21.9709,119.751,-1.57826);
                    var r = Result(ctx, name, true, null, "return", new { cfc = s.Duty.Cfc, instance = s.Instance, returnTerritory = l.Territory, x = l.X, y = l.Y, z = l.Z, rot = l.Rot, mode = (string?)m["mode"] ?? "alone" });
                    return r;
                }
                default:
                    return Result(ctx, name, false, "unknown-op");
            }
        }
        catch (Exception e) { return Result(ctx, name, false, e is RuleException r ? r.Code : "internal-error"); }
    }
}
