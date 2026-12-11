from pathlib import Path
R=Path(__file__).resolve().parent/'wt'
def edit(path,old,new):
 p=R/path;s=p.read_text(encoding='utf-8-sig');assert old in s,path+' pattern';p.write_text(s.replace(old,new,1),encoding='utf-8')
edit('src/Reimagined.Runs/ClientQuests.cs','public bool IsEventEnemy => EventLevelRow != 0;','public bool IsEventEnemy => EventLevelRow != 0;\n    public QuestEnemyPlacement? Placement { get; init; }')
edit('src/Reimagined.Runs/ClientQuests.cs','public sealed record QuestRewardItemDef','public sealed record QuestEnemyPlacement(int TerritoryId, int BNpcBaseId, double X, double Y, double Z, double Yaw);\n\npublic sealed record QuestRewardItemDef')
edit('src/Reimagined.Runs/ClientQuests.cs','{ EventLevelRow = row });','''{ EventLevelRow = row, Placement = ParsePlacement(k, row) });''')
edit('src/Reimagined.Runs/ClientQuests.cs','    public static QuestCatalog Load(string playableJsonPath)','''    private static QuestEnemyPlacement? ParsePlacement(JsonElement kill, int row)
    {
        if (row == 0 || !kill.TryGetProperty("eventEnemy", out var ev) || !ev.TryGetProperty("placement", out var p) || p.ValueKind != JsonValueKind.Object) return null;
        if (!p.TryGetProperty("levelId", out var id) || id.GetInt32() != row || !p.TryGetProperty("levelType", out var t) || t.GetInt32() != 9) return null;
        if (!p.TryGetProperty("position", out var pos) || pos.ValueKind != JsonValueKind.Array || pos.GetArrayLength() != 3) return null;
        var xyz = pos.EnumerateArray().Select(x => x.GetDouble()).ToArray();
        var territory = p.GetProperty("territoryId").GetInt32();
        var bnpc = kill.TryGetProperty("bnpcBaseId", out var b) && b.ValueKind == JsonValueKind.Number ? b.GetInt32() : 0;
        var yaw = p.TryGetProperty("yaw", out var y) && y.ValueKind == JsonValueKind.Number ? y.GetDouble() : 0;
        if (territory <= 0 || bnpc <= 0 || xyz.Any(x => !double.IsFinite(x)) || !double.IsFinite(yaw)) return null;
        return new(territory, bnpc, xyz[0], xyz[1], xyz[2], yaw);
    }

    public static QuestCatalog Load(string playableJsonPath)''')
edit('src/Reimagined.Runs/RunService.Quests.cs','    private QuestRules QRules()', '''    // Codex K1 wiring: reads only active, uncredited members; does not invent missing placement coordinates.
    public List<StoryQuestSpawn> QuestFieldSpawns(Operation operation) => store.Mutate(operation,
        new { kind = "quest-field-spawns", operation.CharacterId }, state =>
    {
        var rules = QRules(); var log = LogOf(Own(state, operation)); var result = new List<StoryQuestSpawn>();
        foreach (var (id, progress) in log.Active)
        {
            if (rules.Catalog.Find(id) is not { } q || q.Step(progress.Seq) is not { } step || !QuestRules.IsK1Step(step)) continue;
            foreach (var k in rules.EventEnemyGroup(log, q))
                if (k.Placement is { } p) result.Add(new(q.Id, step.Seq, k.EventLevelRow, k.BNpcNameId, k.Name, p.BNpcBaseId,
                    q.Level, p.TerritoryId, p.X, p.Y, p.Z, p.Yaw, null, "client-sheet Level placement; quest-level stats INFERRED"));
        }
        return result;
    });

    public QuestOutcome QuestAbandon(Operation operation, int questId) => store.Mutate(operation,
        new { kind = "quest-abandon", operation.CharacterId, questId }, state =>
    {
        var log = LogOf(Own(state, operation));
        return log.Active.Remove(questId) ? new QuestOutcome("abandon", questId, true, null, null, true, false, null, [])
            : Refuse("abandon", questId, "not-active");
    });

    private QuestRules QRules()''')
edit('src/Reimagined.OriginalFront/QuestHost.cs','Action<string> say)','Action<string> say, Action<IReadOnlyList<StoryQuestSpawn>>? setQuestSpawns = null)')
edit('src/Reimagined.OriginalFront/QuestHost.cs','    private readonly HashSet<string> killKeys', '''    public const string EventEnemyCapability = "event-enemies"; // exact existing generator/data spelling (plural)
    public static bool EventEnemiesEnabled => QuestCatalog.FrontServedCapabilities.Contains(EventEnemyCapability);
    public void RefreshSpawns()
    {
        if (!EventEnemiesEnabled || setQuestSpawns is null) return;
        try { setQuestSpawns(runs.QuestFieldSpawns(op("quest-field-spawns"))); }
        catch (Exception e) { say("quests: spawn sync failed: " + Code(e)); }
    }
    public static bool TryEventIdentity(string? id, out int quest, out int seq, out int level)
    {
        quest = seq = level = 0;
        if (id is null || !id.StartsWith("qq", StringComparison.Ordinal)) return false;
        var parts = id[2..].Split('.');
        return parts.Length == 4 && int.TryParse(parts[0], out quest) && quest > 0 && int.TryParse(parts[1], out seq) && seq is >= 0 and <= 255
            && int.TryParse(parts[2], out level) && level > 0 && long.TryParse(parts[3], out var instance) && instance > 0;
    }
    private readonly HashSet<string> killKeys''')
edit('src/Reimagined.OriginalFront/QuestHost.cs','try { return State(runs.GetQuestSnapshot(op("quest-sync"))); }','try { RefreshSpawns(); return State(runs.GetQuestSnapshot(op("quest-sync"))); }')
edit('src/Reimagined.OriginalFront/QuestHost.cs','"accept" => runs.QuestAccept','"abandon" when EventEnemiesEnabled => runs.QuestAbandon(op("quest-abandon"), q),\n                        "accept" => runs.QuestAccept')
edit('src/Reimagined.OriginalFront/QuestHost.cs','                    return QuestResult(ctx, o);','                    if (o.Accepted) RefreshSpawns();\n                    return QuestResult(ctx, o);')
edit('src/Reimagined.OriginalFront/QuestHost.cs','if (o.Accepted && o.Entry is { } e) { say(', 'if (o.Accepted && o.Entry is { } e) { RefreshSpawns(); say(')
edit('src/Reimagined.OriginalFront/QuestHost.cs','OnEnemyDefeated(int bnpcNameId, string killKey)','OnEnemyDefeated(int bnpcNameId, string killKey, string? monsterId = null)')
edit('src/Reimagined.OriginalFront/QuestHost.cs','        return res;\n    }\n}', '''        if (EventEnemiesEnabled && TryEventIdentity(monsterId, out var quest, out var seq, out var row))
        {
            try
            {
                var active = runs.GetQuestSnapshot(op("quest-sync")).Active.FirstOrDefault(e => e.Quest == quest);
                if (active is not null && active.Seq == seq)
                {
                    var outcome = runs.QuestEventEnemyKill(op("quest-event-enemy-kill"), quest, row, bnpcNameId);
                    if (outcome.Accepted && outcome.Entry is { } entry) res.Add(new { type = "quest-update", entry = Entry(entry) });
                }
            }
            catch (Exception e) { say("quests: event enemy credit failed: " + Code(e)); }
        }
        if (EventEnemiesEnabled && res.Count > 0) RefreshSpawns();
        return res;
    }
}''')
edit('src/Reimagined.OriginalFront/Program.cs','new QuestHost(runs, Op, Say);','new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true));')
edit('src/Reimagined.OriginalFront/Program.cs','    private void RememberStart()\n    {','    private void RememberStart()\n    {\n        questHost?.RefreshSpawns(); // constructor, login and every ZoneChanged entry synchronize K1 placements')
edit('src/Reimagined.OriginalFront/Program.cs','OnEnemyDefeated(corpseQ.BNpcNameId, $"{slainQ}-{corpseQ.Generation}")','OnEnemyDefeated(corpseQ.BNpcNameId, $"{slainQ}-{corpseQ.Generation}", slainQ)')
edit('src/Reimagined.Server/FieldWorld.QuestSpawns.cs','    public void SetQuestSpawns(string characterId, IReadOnlyList<StoryQuestSpawn> desired)','    private long eventEnemyInstance;\n    public void SetQuestSpawns(string characterId, IReadOnlyList<StoryQuestSpawn> desired, bool originalClientEventEnemies = false)')
edit('src/Reimagined.Server/FieldWorld.QuestSpawns.cs','if (wanted.ContainsKey(key) || m.State == MonsterState.Engaged) continue;','if (wanted.ContainsKey(key) || (!originalClientEventEnemies && m.State == MonsterState.Engaged)) continue;\n            if (originalClientEventEnemies && m.State == MonsterState.Engaged) Disengage(s, m, s.LastSeen, "quest-step-ended");')
edit('src/Reimagined.Server/FieldWorld.QuestSpawns.cs','var id = "q" + spawn.Key;','var id = "q" + spawn.Key + (originalClientEventEnemies ? "." + System.Threading.Interlocked.Increment(ref eventEnemyInstance) : "");')
edit('src/Reimagined.Server/FieldWorld.QuestSpawns.cs','v3 is not null ? v3.Health(spawn.Level) : FieldMonsterRules.FieldHealth(monsterHp, spawn.Level), false,','originalClientEventEnemies ? FieldMonsterRules.Health(spawn.Level) : (v3 is not null ? v3.Health(spawn.Level) : FieldMonsterRules.FieldHealth(monsterHp, spawn.Level)), false,')
edit('src/Reimagined.Server/FieldWorld.QuestSpawns.cs','Level: v3 is not null ? spawn.Level : 0','Level: originalClientEventEnemies || v3 is not null ? spawn.Level : 0')
# New checks exercise the same JSON host callback without Server/collision/state dependencies.
p=R/'tests/Reimagined.Quests.Checks/Program.cs';s=p.read_text(encoding='utf-8-sig');at='Console.WriteLine($"QUEST CHECKS {total - failed}/{total}");'
tests='''
Check("codex_event_placement_loads_native_65938", () =>
{
    var defs = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/definitions-e25d.json"));
    var q = defs.Find(65938)!; var k = q.Step(1)!.Kills.Single();
    Eq(3927183, k.EventLevelRow); Eq(134, k.Placement!.TerritoryId); Eq(39, k.Placement.BNpcBaseId);
    Eq(-320.943, k.Placement.X); Eq(25.954, k.Placement.Y); Eq(-526.726, k.Placement.Z);
});
Check("codex_event_identity_rejects_unrelated_and_malformed", () =>
{
    True(QuestHost.TryEventIdentity("qq65938.1.3927183.17", out var q, out var seq, out var row));
    Eq(65938,q); Eq(1,seq); Eq(3927183,row);
    foreach (var id in new[]{ "m134.3927183", "qb7.42", "qq1.256.3.4", "qq1.1.-3.4", "qq1.1.3", "qq1.1.3.4.extra" })
        True(!QuestHost.TryEventIdentity(id,out _,out _,out _),id);
});
Check("codex_disabled_capability_does_not_call_spawn_sink", () =>
{
    var calls=0;var service=Fresh("codex-disabled");var host=new QuestHost(service,_=>Op(),_=>{},_=>calls++);
    host.Sync();host.RefreshSpawns();host.OnEnemyDefeated(962,"disabled","qq65938.1.3927183.1");
    Eq(0,calls);True(!QuestHost.EventEnemiesEnabled);
});
Check("codex_k1_host_updates_dedupes_cleans_abandons_and_reaccepts", () =>
{
    var caps=(HashSet<string>)QuestCatalog.FrontServedCapabilities;var added=caps.Add(QuestHost.EventEnemyCapability);
    try
    {
        var member=new QuestKillDef(962,"n962",1,"") { EventLevelRow=3927183,Placement=new(134,39,-320.943,25.954,-526.726,0.7019) };
        var q=Syn(9301,new QuestStepDef(1,"kill",[],[member]));var catalog=new QuestCatalog([q],new Dictionary<int,HashSet<int>>());
        var service=Fresh("codex-enabled");service.AttachQuests(catalog,shops);IReadOnlyList<StoryQuestSpawn> desired=[];
        var host=new QuestHost(service,_=>Op(),_=>{},x=>desired=x);
        object Msg(string op)=>host.Handle(J("{\\"type\\":\\"quest-op\\",\\"op\\":\\""+op+"\\",\\"questId\\":9301,\\"npc\\":100}"))!;
        True((bool)Jn(Msg("accept"))["accepted"]!);Eq(1,desired.Count);Eq(q.Level,desired[0].Level);
        Eq(0,host.OnEnemyDefeated(962,"ambient","m134.1").Count);Eq(1,desired.Count);
        Eq(1,host.OnEnemyDefeated(962,"event-1","qq9301.1.3927183.1").Count);Eq(0,desired.Count);
        Eq(0,host.OnEnemyDefeated(962,"event-1","qq9301.1.3927183.1").Count);
        True((bool)Jn(Msg("abandon"))["accepted"]!);True((bool)Jn(Msg("accept"))["accepted"]!);Eq(1,desired.Count);
        Eq(0,host.OnEnemyDefeated(1,"wrong-name","qq9301.1.3927183.2").Count);
        Eq(0,host.OnEnemyDefeated(962,"stale-seq","qq9301.2.3927183.3").Count);
        Eq(1,host.OnEnemyDefeated(962,"event-2","qq9301.1.3927183.4").Count);
        True((bool)Jn(Msg("complete"))["accepted"]!);host.Sync();Eq(0,desired.Count);
    }
    finally { if(added)caps.Remove(QuestHost.EventEnemyCapability); }
});
'''
assert at in s;s=s.replace(at,tests+'\n'+at);p.write_text(s,encoding='utf-8')
print('Applied six-file wiring proposal only inside independent worktree.')
