using System.Text.Json;
using static Reimagined.Runs.StationObjectives;
using static Reimagined.Runs.StationObjectives.ActionKind;

// Projection only. Neither scene selection nor the presence of a spawn proves host success.
internal static class OreCheck
{
    public static void Run(string root)
    {
        static void Require(bool ok, string where)
        {
            if (!ok) throw new InvalidDataException("65843: " + where);
        }
        JsonDocument Read(string file) => JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, "data", file)));
        static int N(JsonElement e, string key) => e.GetProperty(key).GetInt32();
        using var story = Read("story/msq/quests/65843.json");
        using var names = Read("story/msq/enemy-bindings.json");
        using var scenes = Read("original-client/quests/scenes/65843.json");
        using var kills = Read("original-client/quest-kills.json");
        var q = story.RootElement;
        var todo = q.GetProperty("objectives").GetProperty("todos")[0];
        var obj = todo.GetProperty("levelDetails")[0];
        var item = q.GetProperty("itemsUsed")[0];
        Require(N(q, "id") == 65843 && N(todo, "completesSeq") == 1 && N(todo, "qty") == 0 &&
            N(obj, "territoryId") == 141 && N(obj, "object") == 2000268 && N(obj, "levelId") == 3505674 &&
            N(item, "eventItemId") == 2000212, "ore target or item");
        var actions = scenes.RootElement.GetProperty("interactions").EnumerateArray()
            .Where(x => N(x, "sequence") == 1).ToDictionary(x => N(x.GetProperty("actor"), "listenerRow"));
        Require(actions.Count == 5 && actions.Values.All(x => !x.GetProperty("completesStep").GetBoolean()) &&
            N(actions[1].GetProperty("actor"), "id") == N(obj, "object"), "listener map");
        var bindings = names.RootElement.GetProperty("quests").GetProperty("65843").GetProperty("enemies");
        var rows = q.GetProperty("enemies").EnumerateArray().ToDictionary(
            e => e.GetProperty("instruction").GetString()!, e => N(e, "layoutInstanceId"));
        Require(rows.Count == 3, "three source placements");
        var stage = new Stage(71, 9, 65843, 1, 141);
        var ore = new Proof(stage, 1, true, PlaceOre, 1, N(obj, "object"), N(obj, "levelId"), Item: N(item, "eventItemId"));
        Proof Enemy(int i)
        {
            var key = $"ENEMY{i}";
            var row = rows[key];
            var binding = bindings.GetProperty(key);
            var actor = actions[i + 2].GetProperty("actor");
            Require(row == actor.GetProperty("condition")[1].GetInt32() && N(actor, "id") == 187 &&
                N(binding, "layoutInstanceId") == row && N(binding, "bNpcBaseId") == 187 &&
                N(binding.GetProperty("territory"), "id") == stage.Zone && N(binding, "bNpcNameId") == 575,
                key + " listener and reference placement");
            return new(stage, i + 2, true, Defeat, i + 2, N(actor, "id"), row, N(binding, "bNpcNameId"), Life: 10 + i);
        }
        var enemies = Enumerable.Range(0, 3).Select(Enemy).ToArray();
        var summary = kills.RootElement.GetProperty("kills").EnumerateArray().Where(x => N(x, "questId") == 65843).ToArray();
        Require(summary.Length == 3 && summary.All(x => N(x, "seq") == 1 && N(x, "todoIndex") == 0 &&
            N(x, "territory") == 141 && N(x, "bnpcNameId") == 575 && N(x, "bnpcBaseId") == 187 &&
            N(x, "count") == 3 && x.GetProperty("counter").GetString() == "AL"), "shared counter");
        // The derived list can repeat ENEMY0. Its row count is never evidence of independent positions.
        var listed = summary.Select(x => N(x.GetProperty("spawn").GetProperty("points")[0], "levelRow")).ToHashSet();
        Require(listed.SetEquals(rows.Values) && summary.All(x =>
            rows[x.GetProperty("enemyInstruction").GetString()!] == N(x.GetProperty("spawn").GetProperty("points")[0],"levelRow")),
            "duplicate or misplaced derived enemy");
        var missing = rows.Values.Except(listed).Order().ToArray();
        var permutations = 0;
        foreach (var a in enemies)
        foreach (var b in enemies.Where(x => x != a))
        {
            var c = enemies.Single(x => x != a && x != b);
            Proof[] log = [ore, a with { Ordinal = 2 }, b with { Ordinal = 3 }, c with { Ordinal = 4 }];
            Require(Project(stage, log) == default, "off by default");
            for (int n = 1; n <= log.Length; n++)
            {
                var p = Project(stage, log[..n], true);
                Require(p.Supported && p.PlacedOre && p.AL == n - 1 && p.ThresholdReached == (n == 4),
                    "confirmed prefix " + n);
            }
            permutations++;
        }
        int denied = 0;
        void Reject(params Proof[] log)
        {
            Require(Project(stage, log, true) == default, "invalid proof " + denied);
            denied++;
        }
        var first = enemies[0];
        var second = enemies[1];
        Reject(first with { Ordinal = 1 });
        Reject(ore with { Confirmed = false });
        Reject(ore with { Item = 0 });
        Reject(ore with { Slot = 0 });
        Reject(ore, ore with { Ordinal = 2 });
        Reject(ore, first with { Confirmed = false });
        Reject(ore, first with { Name = 901 });
        Reject(ore, first with { Instance = second.Instance });
        Reject(ore, first with { Context = stage with { Attempt = 10 } });
        Reject(ore, first with { Context = stage with { Owner = 72 } });
        Reject(ore, first with { Context = stage with { Zone = 140 } });
        Reject(ore, first, first with { Ordinal = 3, Life = 99 });
        Reject(ore, first, second with { Life = first.Life });
        Require(permutations == 6, "projection permutations");
        Console.WriteLine($"65843 projection only: {permutations} orders, {denied} denied, quest-kills distinct={listed.Count}/3 missing=[{string.Join(",", missing)}]; spawn order and item seed OPEN");
    }
}
