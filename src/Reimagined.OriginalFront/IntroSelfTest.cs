using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-intro self-test block (switch OF_QUEST_INTRO, default off; engineering check only, never run in the client). Bridge level, because
/// only a Bridge has the opening exit: with OF_OPENING=1 and OF_QUEST_INTRO=1 a new THM career accepts the second main quest in 182 and
/// gets ONE quest-result (op accept, event item counter set) followed by exactly one zone to 130; the three ToDos are credited one by one in
/// the city, the quest reaches 255 only after the third, and the report completes it. With the intro switch off the same accept carries no
/// item counter and intro-todo is an unknown op. The measured level / gil after the two quests feed the station 3-4 notes of the docs.
/// </summary>
public static class IntroSelfTest
{
    public static void Run(Args a, string dir, Action<bool, string> check)
    {
        var introBefore = Environment.GetEnvironmentVariable(IntroTourTable.Switch);
        var openingBefore = Environment.GetEnvironmentVariable(OpeningData.Switch);
        List<JsonObject> D(Bridge b) => b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
        double[] home = [-144.305, -3.155, -163.06];
        JsonObject Sel(string id) => new()
        {
            ["type"] = "select", ["careerId"] = id, ["name"] = "Intro THM", ["job"] = "THM", ["classJob"] = 0, ["startTerritory"] = 130,
            ["startPos"] = new JsonArray(home[0], home[1], home[2]), ["weaponItem"] = 0, ["openingTerritory"] = 182
        };
        JsonObject QOp(long ctx, string op, int quest, int npc) => new() { ["type"] = "quest-op", ["ctx"] = ctx, ["op"] = op, ["questId"] = quest, ["npc"] = npc, ["choice"] = 0 };
        JsonObject Todo(long ctx, int quest, string kind, int npc, int aetheryte) => new()
        { ["type"] = "quest-op", ["ctx"] = ctx, ["op"] = "intro-todo", ["questId"] = quest, ["kind"] = kind, ["npc"] = npc, ["aetheryte"] = aetheryte };
        JsonObject? Result(List<JsonObject> ms) => ms.FirstOrDefault(m => (string?)m["type"] == "quest-result");
        bool Accepted(JsonObject? m) => m is not null && m["accepted"]!.GetValue<bool>();
        int[] Vars(JsonObject? m) => m?["entry"]?["vars"]?.AsArray().Select(v => (int)v!).ToArray() ?? [];
        int Seq(JsonObject? m) => (int?)m?["entry"]?["seq"] ?? -1;
        string Show(JsonObject? m) => m is null ? "none" : $"{m["op"]}:{m["accepted"]}:{m["reason"]} seq {Seq(m)} vars [{string.Join(",", Vars(m))}]";
        try
        {
            var table = IntroTourTable.Load(a.ProjectRoot);
            var live = QuestCatalog.Load(Path.Combine(a.ProjectRoot, "data", "original-client", "quests", "playable.json"));
            check(table.Quests.Count == 7 && table.Quests.Keys.All(id => live.Find(id) is { } q && q.Capabilities.Contains("attune")),
                $"E26-intro data: {IntroTourTable.RelativePath} lists the 7 attune quests of playable.json ({string.Join(",", table.Quests.Keys.Order())})");
            var row = table.Find(66106) ?? throw new InvalidOperationException("66106 not in the intro table");
            var second = live.Find(66106)!;
            var first = live.Quests.Values.Single(q => q.IssuerTerritory == 182 && q.ReceiverTerritory == 182 && q.Previous.Count == 0);
            int iItem = Array.IndexOf(QuestCatalog.CounterNames, row.ItemCounter);
            int Nib(int[] v, string counter) { var i = Array.IndexOf(QuestCatalog.CounterNames, counter); return v.Length == 6 ? (v[i / 2] >> (4 * (i % 2))) & 0xF : -1; }

            // ---- off: opening on, intro off = the E26-opening behaviour (no item counter, no intro-todo op)
            Environment.SetEnvironmentVariable(OpeningData.Switch, "1");
            Environment.SetEnvironmentVariable(IntroTourTable.Switch, null);
            using (var off = new Bridge(a with { StateDir = Path.Combine(dir, "intro-off"), TestCareerLevel = 0 }))
            {
                off.Load(); off.Handle(new JsonObject { ["type"] = "hello" }); D(off);
                off.Handle(Sel("oc-intro-off")); D(off);
                off.Handle(QOp(1, "accept", first.Id, first.IssuerNpc)); off.Handle(QOp(2, "complete", first.Id, first.ReceiverNpc)); D(off);
                off.Handle(QOp(3, "accept", second.Id, second.IssuerNpc));
                var acc = Result(D(off));
                off.Handle(Todo(4, second.Id, "guild", row.GuildNpc, 0));
                var todo = Result(D(off));
                check(Accepted(acc) && Vars(acc).All(v => v == 0) && todo is not null && !Accepted(todo) && (string?)todo["reason"] == "unknown-op",
                    $"E26-intro off: accept of {second.Id} carries no item counter and intro-todo is an unknown op: {Show(acc)} | {Show(todo)}");
            }

            // ---- on: opening + intro
            Environment.SetEnvironmentVariable(IntroTourTable.Switch, "1");
            using (var on = new Bridge(a with { StateDir = Path.Combine(dir, "intro-on"), TestCareerLevel = 0 }))
            {
                on.Load(); on.Handle(new JsonObject { ["type"] = "hello" }); D(on);
                on.Handle(Sel("oc-intro-on")); D(on);
                on.Handle(QOp(1, "accept", first.Id, first.IssuerNpc)); on.Handle(QOp(2, "complete", first.Id, first.ReceiverNpc)); D(on);
                on.Handle(new JsonObject { ["type"] = "pos", ["x"] = 21.5, ["y"] = 7.45, ["z"] = -80.0, ["rot"] = 0.5 }); D(on);
                on.Handle(QOp(3, "accept", second.Id, second.IssuerNpc));
                var a2 = D(on);
                var iResult = a2.FindIndex(m => (string?)m["type"] == "quest-result");
                var zones = a2.Select((m, i) => (m, i)).Where(x => (string?)x.m["type"] == "zone").ToList();
                var acc = Result(a2);
                check(a2.Count(m => (string?)m["type"] == "quest-result") == 1 && Accepted(acc) && (string?)acc!["op"] == "accept" && Seq(acc) == 1 && Nib(Vars(acc), row.ItemCounter) == 1 &&
                    Vars(acc).Select((v, i) => i == iItem / 2 ? v == 1 << (4 * (iItem % 2)) : v == 0).All(x => x) &&
                    zones.Count == 1 && zones[0].i > iResult && (int)zones[0].m["territory"]! == 130,
                    $"E26-intro on + opening: accepting {second.Id} gives ONE quest-result (op accept, {row.ItemCounter}=1 for event item {row.EventItemId}), then exactly one zone to 130: {Show(acc)} zones {zones.Count}");
                on.Handle(QOp(4, "talk", second.Id, row.GuildNpc));
                var talk = Result(D(on));
                check(talk is not null && !Accepted(talk) && (string?)talk["reason"] == "intro-uses-todo-op", "E26-intro on: the old talk op cannot advance an intro quest: " + Show(talk));
                on.Handle(Todo(5, second.Id, "aetheryte", 0, row.AetheryteId));
                var early = Result(D(on));
                on.Handle(Todo(6, second.Id, "guild", row.GuildNpc, 0));
                var g = Result(D(on));
                check(early is not null && !Accepted(early) && (string?)early["reason"] == "attune-first" && Accepted(g) && Seq(g) == 1 && Nib(Vars(g), row.GuildCounter) == 1 &&
                    Nib(Vars(g), row.ItemCounter) == 1, $"E26-intro on: aetheryte ToDo needs the attunement first; the guild ToDo alone sets {row.GuildCounter} and stays at seq 1: {Show(early)} | {Show(g)}");
                on.Handle(new JsonObject { ["type"] = "aetheryte-op", ["ctx"] = 7L, ["op"] = "attune", ["id"] = row.AetheryteId });
                var att = D(on).FirstOrDefault(m => (string?)m["type"] == "aetheryte-result");
                on.Handle(Todo(8, second.Id, "aetheryte", 0, row.AetheryteId));
                var ae = Result(D(on));
                on.Handle(Todo(9, second.Id, "merchant", row.MerchantNpc, 0));
                var me = Result(D(on));
                check(att is not null && att["accepted"]!.GetValue<bool>() && Accepted(ae) && Seq(ae) == 1 && Nib(Vars(ae), row.AetheryteCounter) == 1 &&
                    Accepted(me) && Seq(me) == 255 && Vars(me).Length == 6 && Vars(me).All(v => v == 0),
                    $"E26-intro on: attune {row.AetheryteId}, aetheryte ToDo ({row.AetheryteCounter}) keeps seq 1, the third ToDo (merchant hand-over) moves to 255 with cleared counters: {att?.ToJsonString()} | {Show(ae)} | {Show(me)}");
                on.Handle(QOp(10, "complete", second.Id, second.ReceiverNpc));
                var done = Result(D(on));
                on.Handle(new JsonObject { ["type"] = "quest-sync" });
                var qs = D(on).FirstOrDefault(m => (string?)m["type"] == "quest-state");
                var level = (int?)qs?["level"] ?? -1;
                var gil = (long?)done?["reward"]?["loot"]?["gil"] ?? -1;
                check(Accepted(done) && qs is not null && qs["completed"]!.AsArray().Any(c => (int)c! == second.Id),
                    $"E26-intro on: report at {second.ReceiverNpc} completes {second.Id}; MEASURED in the rules after the two level-1 main quests: level {level}, gil {gil}");
                // station 3 (66131 前往烏爾達哈調車庫, level 4): what the rules answer right after the intro quest
                var next = live.Find(66131)!;
                on.Handle(QOp(11, "accept", next.Id, next.IssuerNpc));
                var n = Result(D(on));
                check(n is not null && (Accepted(n) == (level >= next.Level)) && (Accepted(n) || (string?)n["reason"] == "level"),
                    $"E26-intro station 3: accept of {next.Id} (level {next.Level}) at level {level} right after the intro quest -> {Show(n)}");
            }
        }
        catch (Exception ex) { check(false, "E26-intro self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally
        {
            Environment.SetEnvironmentVariable(IntroTourTable.Switch, introBefore);
            Environment.SetEnvironmentVariable(OpeningData.Switch, openingBefore);
        }
    }
}
