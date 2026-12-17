using System.Numerics;
using System.Text.Json;

namespace Reimagined.Runs;

// The catalog sees a closed objective, never a generic kill step. Only the validated
// encounter can feed the source-backed K1 group to QuestRules.EventEnemyKilled.
public sealed class JobEventTrial
{
    public sealed record Site(int Zone, int Actor, int Instance, Vector3 Feet);
    public sealed record Member(int Row, int Base, int Name, string Label, int Level, QuestEnemyPlacement Location);
    public QuestDef Entry { get; }
    internal QuestDef Group { get; }
    public Site Npc { get; }
    public Site Wait { get; }
    public int WaitAction { get; }
    public IReadOnlyList<Member> Enemies { get; }

    private JobEventTrial(QuestDef def, Site npc, Site wait, int action, Member[] enemies)
    {
        var kills = enemies.Select(e => new QuestKillDef(e.Name, e.Label, 1, "")
            { EventLevelRow = e.Row, Placement = e.Location }).ToArray();
        Group = def with { IsTrial = true, Steps = def.Steps.Select(s =>
            s.Seq == 1 ? s with { Kills = kills } : s).ToArray() };
        Entry = Group with { Steps = Group.Steps.Select(s => s.Seq == 1
            ? new QuestStepDef(1, "job-event", [], []) : s).ToArray() };
        Npc = npc;
        Wait = wait;
        WaitAction = action;
        Enemies = Array.AsReadOnly(enemies);
    }

    public static bool Switches => Environment.GetEnvironmentVariable("OF_QUEST_LOCK_INTERIM") == "0" &&
        Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0" &&
        Environment.GetEnvironmentVariable("OF_SOUL_CRYSTALS") == "1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES") == "1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW") == "1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ") == "1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN") == "1";

    public static bool Selected(int q) => Switches && (q, Environment.GetEnvironmentVariable("OF_JOB_EVENT_TRIAL")) is
        (66622, "66622") or (66622 or 66623, "66622,66623");

    private static void Require(bool condition, string key)
    {
        if (!condition) throw new InvalidDataException("job-event-" + key);
    }
    private static int Id(JsonElement element, string key) => element.GetProperty(key).GetInt32();
    private static Vector3 Pos(JsonElement element)
    {
        var coordinates = element.GetProperty("position").EnumerateArray().Select(a => a.GetSingle()).ToArray();
        Require(coordinates.Length == 3 && coordinates.All(float.IsFinite), "position");
        return new(coordinates[0], coordinates[1], coordinates[2]);
    }
    private static JsonElement Only(JsonElement parent, string array, string key, int id) =>
        parent.GetProperty(array).EnumerateArray().Single(obj => Id(obj, key) == id);

    // This is a strict loader for the two existing records. No search by common name, map,
    // job level or similar-looking enemy. Any inconsistent input disables the whole selection.
    public static List<JobEventTrial> Load(string root, Func<int,bool> served, ItemCatalog items)
    {
        if (!Selected(66622)) return [];
        Require(items.Find(4546) is { } crystal && crystal.Slots.Contains(13), "stone");
        string Client(string path) => Path.Combine(root, "data/original-client", path);
        JsonDocument Open(string path) => JsonDocument.Parse(File.ReadAllBytes(Client(path)));
        using var classes = Open("quests/class-ARC-BRD.json");
        using var actors = Open("npcs/153.json");
        using var actions = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/jobs/generated/brd/actions.json")));
        var source = QuestCatalog.LoadStationReview(Client("quests/definitions-e25d.json"), (_,_) => { }, true);
        var options = new List<JobEventTrial>();
        foreach (var q in new[] {66622,66623}.Where(Selected))
        {
            var first = q == 66622;
            var zone = first ? 137 : 145;
            var cid = first ? 3561 : 116;
            var waitId = first ? 2002366 : 2002365;
            var level = first ? 35 : 40;
            var rowIds = first ? new[] {4305637,4305638,4305639} : [4305478,4305479];
            var bases = first ? new[] {1943,1944,1945} : [193,194];
            var names = first ? new[] {2051,2051,2051} : [2049,2050];
            var def = source.Find(q) ?? throw new InvalidDataException("job-event-definition");
            Require(served(zone) && served(153), "map");
            Require(def.Level == level && def.Previous.SequenceEqual([q-1]) && def.PreviousJoin == "all" &&
                def.IssuerNpc == 1006750 && def.ReceiverNpc == 1006750 &&
                def.IssuerTerritory == 153 && def.ReceiverTerritory == 153 &&
                QuestRules.CategoryJobs.TryGetValue(def.CategoryName, out var jobs) && jobs.SequenceEqual(["BRD"]) &&
                def.Capabilities.SequenceEqual(["event-enemies"]) && def.Steps is
                    [{Seq:0, Type:"accept"}, {Seq:1, Type:"kill"}, {Seq:255, Type:"report"}] &&
                def.Rewards is { Gil:0, ExpFactor:400, Items.Count:0, OptionalItems.Count:0 }, "contract");
            var battle = def.Step(1)!;
            Require(QuestRules.IsK1Step(battle) && battle.TargetEobjs.SequenceEqual([waitId]) &&
                battle.Kills.Select(k => k.EventLevelRow).SequenceEqual(rowIds), "members");
            var cls = Only(classes.RootElement, "quests", "questId", q);
            var constants = cls.GetProperty("defines");
            var methods = cls.GetProperty("luaBindings").GetProperty("isAcceptEvent");
            Require(Id(constants, "ACTOR0") == 1006750 && Id(constants, "EOBJECT0") == waitId &&
                Id(constants, "LOC_WS") == cid && Id(constants, "EVENT_ACTION_WAITING2_MIDDLE") == 12 &&
                methods.EnumerateArray().Any(m => m.GetProperty("actorDefine").GetString() == "EOBJECT0" &&
                    Id(m, "actorValue") == waitId && Id(m,"seq")==1 && m.GetProperty("returns").GetBoolean()) &&
                cls.GetProperty("steps").EnumerateArray().Any(s => Id(s,"seq")==1 &&
                    s.GetProperty("alsoTypes").EnumerateArray().Any(t=>t.GetString()=="wait-at-location")), "trigger");
            var sheet = Only(actions.RootElement,"actions","id",cid).GetProperty("sheet");
            Require(Id(sheet,"unlockLink")==q && Id(sheet,"unlockLevel")==level, "unlock");
            using var script = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,$"data/story/scenes/{q}.json")));
            bool Has(int scene, string method) => Only(script.RootElement,"scenes","scene",scene).GetProperty("steps")
                .EnumerateArray().Any(z => z.TryGetProperty("method",out var kind) && kind.GetString()==method);
            Require(Id(script.RootElement,"questId")==q && Has(0,"QuestOffer") && Has(1,"QuestAccepted") &&
                Has(3,"ScenarioMessage") && Has(4,"QuestReward") && Has(4,"QuestCompleted") && Has(5,"LearningAction"), "scene");
            using var npcs = Open($"npcs/{zone}.json");
            var person = Only(actors.RootElement,"npcs","instanceId",4254700);
            var obj = Only(npcs.RootElement,"eobjs","eobjBaseId",waitId);
            Require(Id(person,"enpcBaseId")==1006750 && Id(obj,"instanceId")== (first ? 4305561 : 4305464), "site");
            using var spawns = Open($"spawns/{zone}.json");
            var table = spawns.RootElement.GetProperty("separate");
            var members = new List<Member>();
            for (int index=0; index<rowIds.Length; index++)
            {
                int row = rowIds[index], bn = bases[index], name = names[index];
                var member = battle.Kills[index];
                var pos = member.Placement ?? throw new InvalidDataException("job-event-placement");
                var listener = Only(cls,"listenerParamsRaw","conditionValue",row);
                Require(Id(constants,"ENEMY"+index)==row && Id(listener,"conditionType")==3 &&
                    Id(listener,"listener")==bn && Id(listener,"actorSpawnSeq")==1 && Id(listener,"actorDespawnSeq")==255 &&
                    pos.TerritoryId==zone && pos.BNpcBaseId==bn && member.BNpcNameId==(first ? 2051 : 273 + index), "listener");
                var detail = Only(table, "levelSheet","levelRowId",row);
                var twin = detail.GetProperty("legacyTwin");
                var legacy = table.GetProperty("legacyQuest").EnumerateArray().Single(g =>
                    g.GetProperty("points").EnumerateArray().Any(p=>Id(p,"instanceId")==row));
                var point = Only(legacy,"points","instanceId",row);
                var identity = legacy.GetProperty("bnpcName");
                var label = identity.GetProperty("tcName").GetProperty("value").GetString();
                var spot = new Vector3((float)pos.X,(float)pos.Y,(float)pos.Z);
                Require(Id(detail.GetProperty("bnpcBase"),"value")==bn && Id(twin,"instanceId")==row &&
                    twin.GetProperty("baseEqual").GetBoolean() && Id(twin,"bnpcNameId")==name &&
                    !string.IsNullOrWhiteSpace(label) && twin.GetProperty("tcName").GetString()==label &&
                    Id(legacy.GetProperty("bnpcBase"),"value")==bn && Id(identity.GetProperty("id"),"value")==name &&
                    legacy.GetProperty("layer").GetString()==obj.GetProperty("layer").GetString() &&
                    Id(point,"level") is >0 and <=100 && Vector3.Distance(Pos(detail),spot)<=.003f &&
                    Vector3.Distance(Pos(point),spot)<=.003f, "layout");
                members.Add(new(row,bn,name,label!,Id(point,"level"),pos));
            }
            options.Add(new(def, new(153,1006750,4254700,Pos(person)), new(zone,waitId,Id(obj,"instanceId"),Pos(obj)),
                12, members.ToArray()));
        }
        return options;
    }
}
