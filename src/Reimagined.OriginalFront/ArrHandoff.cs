using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// Keep these trials out of the default catalogue and off ordinary loose-trial paths.
// No inferred predecessor, aid-win battle or duty director is enabled by this route.
internal static class ArrHandoff
{
    private static readonly int[] Ids = [65900,65901,65904,65965,65954,65956,65957,65958,65959,65960,65962,65963];
    private static readonly (int Id, string Bg)[] Areas = [
        (129,"s1t2"), (130,"w1t1"), (131,"w1t2"), (134,"s1f1"), (137,"s1f3"), (141,"w1f2"),
        (145,"w1f3"), (147,"w1f5"), (153,"f1f3"), (155,"r1f1"), (156,"l1f1"), (351,"l1e1")];
    private static readonly string[] Required = [
        "OF_MARKET","OF_CRATE","OF_INTERCEPT","OF_OATH","OF_CROSSROADS","OF_SEARCH65956","OF_FORK65956","OF_BANQUET",
        "OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_QUEST_SCENE_FLAGS","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
        "OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE"];
    private static readonly string[] Separate = ["OF_CONTENT_PROFILE","OF_MSQ_BATCH","OF_EXPANSION_QUEST_TRIAL",
        "OF_QUEST_VARS_COMPLETE","OF_UNLOCK_ROUTE_TRIAL","OF_JOB_EVENT_TRIAL","OF_ARTISAN_ROUTE_TRIAL"];
    private static readonly string[] Off = ["OF_PREGRANT","OF_INV_TEST_KIT","OF_NO_QUESTS","OF_NO_TRAVEL",
        "OF_PILLARS","OF_MARSHAL","OF_THUNDER_REPLAY"];

    internal static bool Contains(int id) => Ids.Contains(id);
    internal static bool Complete(QuestCatalog catalog) => Ids.All(id => catalog.Find(id)?.IsTrial == true);

    internal static bool Ready(string project, IReadOnlyList<int> requested, bool spawnDataset,
        StationTrial.Switches stations, Func<int,string?> map, Action<string> say)
    {
        if (!requested.Any(Contains)) return false;
        static string? Get(string key) => Environment.GetEnvironmentVariable(key);
        if (!spawnDataset || !stations.EventEnemies || stations.BattleMode is not (null or StationTrial.BattleInstance) ||
            Get("OF_QUEST_BATTLE") is not (null or "" or StationTrial.BattleInstance) ||
            Get("OF_ARR_PROFILE") != "arr-handoff" || !requested.SequenceEqual(Ids) ||
            Get(QuestTrial.Switch) != string.Join(",", Ids) || Get("OF_QUEST_LOCK_INTERIM") != "0" ||
            Get("OF_QUEST_CUTSCENE_FLAGS") != "0" || Required.Any(k => Get(k) != "1") ||
            Separate.Any(k => !string.IsNullOrEmpty(Get(k))) || Off.Any(k => Get(k) is not (null or "" or "0")))
        {
            say("ARR handoff disabled: incomplete or mixed trial settings");
            return false;
        }
        if (Areas.Any(area => map(area.Id) != area.Bg))
        {
            say("ARR handoff disabled: missing or mismatched terrain");
            return false;
        }
        try
        {
            if (VerifiedSources(project)) return true;
        }
        catch (Exception e) when (e is IOException or InvalidDataException or UnauthorizedAccessException or JsonException or
            KeyNotFoundException or InvalidOperationException or FormatException or ArgumentException or OverflowException) { }
        say("ARR handoff disabled: inconsistent quest, scene or target evidence");
        return false;
    }

    // This digest covers the reviewed switch, parent, scene chain, object, enemy and range bindings.
    // As in arr_handoff.py, concatenate each trial and its scene in route order, UTF-8 with LF.
    private static bool VerifiedSources(string project)
    {
        const string reviewed = "64BCCF3CAE8C1CCD63782256A1841E5680F9C6875F4454A9D9DD11C2FB2E9F64";
        var targets = new List<(int Area, string Table, string Key, int Actor, int Site, Vector3 Position)>();
        static Vector3 Position(JsonElement actor)
        {
            var p = actor.GetProperty("position");
            if (p.GetArrayLength() != 3) throw new JsonException();
            return new(p[0].GetSingle(), p[1].GetSingle(), p[2].GetSingle());
        }
        string Source(string path, long limit)
        {
            var file = new FileInfo(Path.Combine(project,"data/original-client",path));
            if (!file.Exists || file.Length <= 0 || file.Length > limit) throw new InvalidDataException();
            return File.ReadAllText(file.FullName).Replace("\r\n","\n");
        }
        using var digest = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        foreach (var id in Ids)
        {
            var trial = Source($"quests/trial/{id}.json",128*1024);
            var scene = Source($"quests/trial/scenes/{id}.json",128*1024);
            digest.AppendData(Encoding.UTF8.GetBytes(trial));
            digest.AppendData(Encoding.UTF8.GetBytes(scene));
            using var doc = JsonDocument.Parse(trial);
            foreach (var step in doc.RootElement.GetProperty("steps").EnumerateArray())
            {
                Add("targetEnpc","npcs","enpcBaseId","enpcBaseId");
                Add("targetEobj","eobjs","eobjId","eobjBaseId");
                void Add(string group, string table, string key, string identity)
                {
                    foreach (var t in step.GetProperty(group).EnumerateArray())
                        targets.Add((t.GetProperty("territoryId").GetInt32(),table,identity,t.GetProperty(key).GetInt32(),
                            t.GetProperty("levelRow").GetInt32(),Position(t)));
                }
            }
        }
        if (Convert.ToHexString(digest.GetHashAndReset()) != reviewed) return false;
        foreach (var (id,bg) in Areas)
        {
            using var actors = JsonDocument.Parse(Source($"npcs/{id}.json",1024*1024));
            var placements = actors.RootElement;
            if (placements.GetProperty("territory").GetInt32() != id || placements.GetProperty("bg").GetString() != bg)
                return false;
            foreach (var t in targets.Where(t => t.Area == id))
            {
                var rows = placements.GetProperty(t.Table).EnumerateArray()
                    .Where(a => a.GetProperty("instanceId").GetInt64() == t.Site).Take(2).ToArray();
                if (rows.Length != 1 || rows[0].GetProperty(t.Key).GetInt32() != t.Actor ||
                    !(Vector3.Distance(Position(rows[0]), t.Position) <= .02f)) return false;
            }
        }
        using var ranges = JsonDocument.Parse(Source("quests/range-triggers.json",256*1024));
        return ranges.RootElement.GetProperty("rows").EnumerateArray()
            .Where(r => Contains(r.GetProperty("questId").GetInt32()))
            .Select(r => (r.GetProperty("questId").GetInt32(), r.GetProperty("seq").GetInt32(),
                r.GetProperty("territory").GetInt32(), r.GetProperty("levelRow").GetInt32(),
                r.GetProperty("shape").GetString())).Order()
            .SequenceEqual([(65904,3,147,5584274,"cylinder"), (65904,4,147,5584276,"cylinder"),
                            (65954,4,155,5607357,"cylinder"), (65954,5,155,5607356,"cylinder")]);
    }
}
