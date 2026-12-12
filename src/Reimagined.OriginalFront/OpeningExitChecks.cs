using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-cutflags part B self-test block (switch OF_OPENING_EXIT, default off; engineering check only, never run in the client).
/// Off (OF_OPENING=1 alone): an accept that carries the front's "deferExit" key is answered byte for byte like one without it (quest-result,
/// then one zone at the same point). On: the arrival point is the quest's PopRange; with the key the zone waits for "opening exit ready";
/// without the key it happens at accept time; a relog repairs a pending exit; a missing PopRange keeps the same-point move.
/// Sets and restores its own switches, so a switch left in the launching shell cannot change the result.
/// </summary>
public static class OpeningExitChecks
{
    public static void Run(Args a, string dir, Action<bool, string> check)
    {
        var exitBefore = Environment.GetEnvironmentVariable(OpeningExitData.Switch);
        var openingBefore = Environment.GetEnvironmentVariable(OpeningData.Switch);
        var introBefore = Environment.GetEnvironmentVariable(IntroTourTable.Switch);
        var aidBefore = Environment.GetEnvironmentVariable("OF_QUEST_TEST_AID");
        List<JsonObject> D(Bridge b) => b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
        JsonObject Sel(string id, string job, int opening) => new()
        {
            ["type"] = "select", ["careerId"] = id, ["name"] = "Exit " + job, ["job"] = job, ["classJob"] = 0, ["startTerritory"] = 130,
            ["startPos"] = new JsonArray(-144.305, -3.155, -163.06), ["weaponItem"] = 0, ["openingTerritory"] = opening
        };
        JsonObject QOp(long ctx, string op, int quest, int npc, bool defer = false)
        {
            var o = new JsonObject { ["type"] = "quest-op", ["ctx"] = ctx, ["op"] = op, ["questId"] = quest, ["npc"] = npc, ["choice"] = 0 };
            if (defer) o[OpeningExitData.DeferKey] = true;
            return o;
        }
        JsonObject Cmd(string name) => new() { ["type"] = "command", ["name"] = name };
        JsonObject Pos(double x, double y, double z) => new() { ["type"] = "pos", ["x"] = x, ["y"] = y, ["z"] = z, ["rot"] = 0.5 };
        List<JsonObject> Of(List<JsonObject> ms, string type) => ms.Where(m => (string?)m["type"] == type).ToList();
        bool Near(JsonObject m, int territory, double x, double y, double z, double? rot = null) => (int)m["territory"]! == territory &&
            Math.Abs((double)m["x"]! - x) < 0.01 && Math.Abs((double)m["y"]! - y) < 0.01 && Math.Abs((double)m["z"]! - z) < 0.01 &&
            (rot is not { } r || Math.Abs((double)m["rot"]! - r) < 0.001);
        string Show(IEnumerable<JsonObject> ms) => string.Join(" ", ms.Where(m => (string?)m["type"] is "quest-result" or "zone" or "log" or OpeningExitData.MessageType or "entered")
            .Select(m => (string?)m["type"] is "zone" or "entered" ? $"{m["type"]}@{m["territory"]}({m["x"]},{m["y"]},{m["z"]};{m["rot"]})" : m.ToJsonString()));
        try
        {
            var live = QuestCatalog.Load(Path.Combine(a.ProjectRoot, "data", "original-client", "quests", "playable.json"));
            var cities = new Dictionary<int, int> { [182] = 130, [183] = 132, [181] = 128 };
            var catalog = TerritoryCatalog.Load(a.ProjectRoot);
            var rows = OpeningExitData.Load(a.ProjectRoot);
            var ruleQuests = live.Quests.Values.Where(q => cities.Any(c => OpeningRules.ExitCity(q, c.Key, cities) == c.Value)).Select(q => q.Id).Order().ToArray();
            // MEASURED-static arrival points (state/conversion-cache/territories/<bg>/scene/markers.json popRanges; yaw = atan2(m8, m10))
            (int City, long Pop, double X, double Y, double Z, double Facing)[] want =
                [(130, 4110794, 22.201, 7.000, -82.878, -0.2569), (132, 2280858, 28.854, -8.000, 115.084, -1.5686), (128, 4127823, 14.826, 40.145, -4.458, 1.9067)];
            var probe = new OpeningExit(); probe.Use(rows.Values);
            bool PointOk(OpeningExitRow r)
            {
                var w = want.FirstOrDefault(x => x.City == r.CityTerritory);
                var p = probe.Resolve(r.Quest, r.CityTerritory, catalog, 1, 2, 3, 0.25);
                return w.Pop != 0 && r.PopRange == w.Pop && p.PopRange == w.Pop && Math.Abs(p.X - w.X) < 0.01 && Math.Abs(p.Y - w.Y) < 0.01 && Math.Abs(p.Z - w.Z) < 0.01 && Math.Abs(p.Facing - w.Facing) < 0.001;
            }
            check(rows.Count == 7 && rows.Keys.Order().SequenceEqual(ruleQuests) && rows.Values.All(r => cities.TryGetValue(r.OpeningTerritory, out var c) && c == r.CityTerritory) && rows.Values.All(PointOk) &&
                rows[65644].Label.StartsWith("INFERRED candidate", StringComparison.Ordinal) && rows[65644].AfterAcceptScene is null && rows[66104].AfterAcceptScene == 50 && rows[65621].AfterAcceptScene == 50,
                $"E26-cutflags data: {OpeningExitData.RelativePath} lists the {ruleQuests.Length} quests of rule opening-exit-on-accept-v1 ({string.Join(",", rows.Keys.Order())}); each PopRange resolves in its city map " +
                "(130 @4110794 (22.20,7.00,-82.88) yaw -0.257; 132 @2280858 (28.85,-8.00,115.08) yaw -1.569; 128 @4127823 (14.83,40.15,-4.46) yaw 1.907, Limsa labelled INFERRED candidate)");

            // ---- unit level (fake arrival): fallbacks and the silent no-ops
            {
                var calls = new List<(int T, double X, double Y, double Z, double R)>(); var said = new List<string>(); var sent = new List<object>();
                bool Arrive(int t, double x, double y, double z, double r, string why) { calls.Add((t, x, y, z, r)); return true; }
                var feet = new Vector3(21.5f, 7.45f, -80f);
                var u = new OpeningExit(); u.Use([new OpeningExitRow(66106, 182, 130, 999999999, 50, "test: PopRange id not in the map"), new OpeningExitRow(66105, 182, 132, 4110794, 50, "test: wrong city"),
                    new OpeningExitRow(66104, 182, 130, null, 50, "test: no PopRange")]);
                u.Accepted(new JsonObject(), "c", 66106, "q", 182, 130, catalog, feet, 0.5, 1, Arrive, sent.Add, said.Add);
                u.Accepted(new JsonObject(), "c", 66105, "q", 182, 130, catalog, feet, 0.5, 1, Arrive, sent.Add, said.Add);
                u.Accepted(new JsonObject(), "c", 66104, "q", 182, 130, catalog, feet, 0.5, 1, Arrive, sent.Add, said.Add);
                u.Accepted(new JsonObject(), "c", 12345, "q", 182, 130, catalog, feet, 0.5, 1, Arrive, sent.Add, said.Add);
                check(calls.Count == 4 && calls.All(c => c.T == 130 && Math.Abs(c.X - 21.5) < 1e-4 && Math.Abs(c.Y - 7.45) < 1e-4 && Math.Abs(c.Z + 80) < 1e-4 && c.R == 0.5) && sent.Count == 0 && said.Count == 0,
                    $"E26-cutflags fallback: a PopRange id missing from the city map, a row naming another city, a row without PopRange and a quest without a row all keep the same-point move ({calls.Count} moves, nothing pending)");
                calls.Clear();
                u.Use(rows.Values);
                u.Ready("c", 182, false, catalog, feet, 0.5, 2, Arrive, said.Add);                                     // nothing pending
                u.Accepted(new JsonObject { [OpeningExitData.DeferKey] = true }, "c", 66106, "q", 182, 130, catalog, feet, 0.5, 3, Arrive, sent.Add, said.Add);
                var heldAfterAccept = u.Pending is { Quest: 66106, City: 130 } && calls.Count == 0 && sent.Count == 1;
                u.Ready("c", 130, false, catalog, feet, 0.5, 4, Arrive, said.Add);                                     // already in the city: dropped
                var droppedInCity = u.Pending is null && calls.Count == 0;
                u.Accepted(new JsonObject { [OpeningExitData.DeferKey] = true }, "c", 66106, "q", 182, 130, catalog, feet, 0.5, 5, Arrive, sent.Add, said.Add);
                u.Ready("other", 182, false, catalog, feet, 0.5, 6, Arrive, said.Add);                                 // another character: dropped
                var droppedOther = u.Pending is null && calls.Count == 0;
                u.Accepted(new JsonObject { [OpeningExitData.DeferKey] = "yes" }, "c", 66106, "q", 182, 130, catalog, feet, 0.5, 7, Arrive, sent.Add, said.Add);   // not a JSON true: no wait
                check(heldAfterAccept && droppedInCity && droppedOther && calls.Count == 1 && calls[0].T == 130 && Math.Abs(calls[0].X - 22.201) < 0.01 && said.Count == 0 && sent.Count == 2,
                    "E26-cutflags unit: ready with nothing pending, ready while already in the city and ready for another character move nobody and say nothing to the player; a key that is not JSON true does not wait");
                calls.Clear(); said.Clear();
                bool Refuse(int t, double x, double y, double z, double r, string why) => false;
                u.Accepted(new JsonObject(), "c", 66106, "q", 182, 130, catalog, feet, 0.5, 8, Refuse, sent.Add, said.Add);
                var fixedAt = u.Repair("c", 66106, 130, catalog, new TownLocation(182, 40.211, 4.0, -151.389, -1.6591));
                var sameAt = new OpeningExit().Repair("c", 66106, 130, catalog, new TownLocation(182, 40.211, 4.0, -151.389, -1.6591));
                check(said.Count == 1 && said[0].Contains("refused", StringComparison.Ordinal) && fixedAt is { TerritoryId: 130 } && Math.Abs(fixedAt.X - 22.201) < 0.01 && Math.Abs(fixedAt.Z + 82.878) < 0.01 &&
                    sameAt == new TownLocation(130, 40.211, 4.0, -151.389, -1.6591),
                    $"E26-cutflags unit: a refused arrival tells the player once and leaves the quest accepted; the login repair point is the PopRange ({fixedAt.X},{fixedAt.Y},{fixedAt.Z}) and, without a row, the saved point in the city");
            }

            var first = live.Quests.Values.Single(q => q.IssuerTerritory == 182 && q.ReceiverTerritory == 182 && q.Previous.Count == 0);
            var second = live.Find(66106)!;       // THM variant (StartClassJobId 7)
            List<JsonObject> ToSecond(Bridge b, string id, string job, int opening, QuestDef q1)
            {
                b.Load(); b.Handle(new JsonObject { ["type"] = "hello" }); D(b);
                b.Handle(Sel(id, job, opening)); var entered = D(b);
                b.Handle(QOp(1, "accept", q1.Id, q1.IssuerNpc)); b.Handle(QOp(2, "complete", q1.Id, q1.ReceiverNpc)); D(b);
                return entered;
            }

            // ---- off: OF_OPENING=1 alone. The front's key changes nothing (byte for byte), the command is the unknown command it always was
            Environment.SetEnvironmentVariable(OpeningData.Switch, "1");
            Environment.SetEnvironmentVariable(OpeningExitData.Switch, null);
            Environment.SetEnvironmentVariable(IntroTourTable.Switch, null);
            {
                var outs = new List<List<string>>();
                foreach (var defer in new[] { false, true })
                    using (var off = new Bridge(a with { StateDir = Path.Combine(dir, "exit-off-" + defer), TestCareerLevel = 0 }))
                    {
                        ToSecond(off, "oc-exit-off", "THM", 182, first);
                        off.Handle(Pos(21.5, 7.45, -80.0)); off.Drain();
                        off.Handle(QOp(3, "accept", second.Id, second.IssuerNpc, defer));
                        outs.Add(off.Drain());
                        if (defer) { off.Handle(Cmd(OpeningExitData.ReadyCommand)); outs.Add(off.Drain()); }
                    }
                var plain = outs[0].Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
                var zones = Of(plain, "zone");
                var late = outs[2].Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
                check(outs[0].SequenceEqual(outs[1]) && zones.Count == 1 && Near(zones[0], 130, 21.5, 7.45, -80.0) && Of(plain, OpeningExitData.MessageType).Count == 0 &&
                    Of(late, "zone").Count == 0 && late.Any(m => (string?)m["type"] == "log" && ((string?)m["text"] ?? "").StartsWith("unknown command", StringComparison.Ordinal)),
                    $"E26-cutflags off (OF_OPENING=1, OF_OPENING_EXIT unset): the accept answer with and without the front's {OpeningExitData.DeferKey} key is identical line for line ({outs[0].Count} lines: quest-result, then one zone to 130 at the same point), " +
                    $"no {OpeningExitData.MessageType} message, and the ready command is still an unknown command: " + Show(plain));
            }

            // ---- on, front asked to wait: quest-result + pending, no zone; ready -> one zone at the PopRange; second ready silent; relog at the PopRange
            Environment.SetEnvironmentVariable(OpeningExitData.Switch, "1");
            using (var on = new Bridge(a with { StateDir = Path.Combine(dir, "exit-on"), TestCareerLevel = 0 }))
            {
                ToSecond(on, "oc-exit-on", "THM", 182, first);
                on.Handle(Pos(21.5, 7.45, -80.0)); D(on);
                on.Handle(QOp(3, "accept", second.Id, second.IssuerNpc, defer: true));
                var acc = D(on);
                var iResult = acc.FindIndex(m => (string?)m["type"] == "quest-result" && m["accepted"]!.GetValue<bool>());
                var iPending = acc.FindIndex(m => (string?)m["type"] == OpeningExitData.MessageType);
                check(iResult >= 0 && iPending > iResult && Of(acc, "zone").Count == 0 && (string?)acc[iPending]["state"] == "pending" && (int)acc[iPending]["questId"]! == second.Id &&
                    (int)acc[iPending]["city"]! == 130 && (long)acc[iPending]["popRange"]! == 4110794,
                    $"E26-cutflags on, front asked to wait: accepting {second.Id} sends the quest-result, then {OpeningExitData.MessageType} pending (city 130, PopRange 4110794) and NO zone: " + Show(acc));
                on.Handle(new JsonObject { ["type"] = "quest-sync" });
                var qs = D(on).FirstOrDefault(m => (string?)m["type"] == "quest-state");
                on.Handle(Cmd(OpeningExitData.ReadyCommand));
                var go = D(on);
                var zones = Of(go, "zone");
                check(qs is not null && qs["active"]!.AsArray().Any(e => (int)e!["quest"]! == second.Id && (int)e["seq"]! == 1) &&
                    zones.Count == 1 && Near(zones[0], 130, 22.201, 7.000, -82.878, -0.2569) && !Of(go, "log").Any(m => ((string?)m["text"] ?? "").Contains("unknown command", StringComparison.Ordinal)),
                    $"E26-cutflags on: \"{OpeningExitData.ReadyCommand}\" gives exactly one zone to 130 at PopRange 4110794 (22.201, 7.000, -82.878) with the PopRange yaw; the quest was already active at seq 1: " + Show(go));
                on.Handle(Cmd(OpeningExitData.ReadyCommand));
                var again = D(on);
                check(Of(again, "zone").Count == 0 && Of(again, "log").Count == 0 && again.All(m => (string?)m["type"] == "mode"),
                    $"E26-cutflags on: a second ready (nothing pending, already in the city) is silent: no zone, no log line to the player ({again.Count} message(s): {string.Join(",", again.Select(m => (string?)m["type"]))})");
                on.Handle(Sel("oc-exit-on", "THM", 182));
                var back = Of(D(on), "entered").LastOrDefault();
                check(back is not null && Near(back, 130, 22.201, 7.000, -82.878), "E26-cutflags on: relog after the move enters 130 at the saved PopRange point: " + (back is null ? "none" : Show([back])));
            }

            // ---- on, front did not ask (front without the switch): the move happens at accept time, at the PopRange
            using (var mixed = new Bridge(a with { StateDir = Path.Combine(dir, "exit-mixed"), TestCareerLevel = 0 }))
            {
                ToSecond(mixed, "oc-exit-mixed", "THM", 182, first);
                mixed.Handle(Pos(21.5, 7.45, -80.0)); D(mixed);
                mixed.Handle(QOp(3, "accept", second.Id, second.IssuerNpc));
                var acc = D(mixed);
                var iResult = acc.FindIndex(m => (string?)m["type"] == "quest-result" && m["accepted"]!.GetValue<bool>());
                var zones = acc.Select((m, i) => (m, i)).Where(x => (string?)x.m["type"] == "zone").ToList();
                check(iResult >= 0 && zones.Count == 1 && zones[0].i > iResult && Near(zones[0].m, 130, 22.201, 7.000, -82.878, -0.2569) && Of(acc, OpeningExitData.MessageType).Count == 0,
                    "E26-cutflags on, front without the switch: the quest-result is followed at once by one zone to 130 at the PopRange point (nobody is left waiting): " + Show(acc));
            }

            // ---- on, pending exit never released (front gone): the next login enters the city at the PopRange
            {
                var state = Path.Combine(dir, "exit-relog");
                using (var lost = new Bridge(a with { StateDir = state, TestCareerLevel = 0 }))
                {
                    ToSecond(lost, "oc-exit-relog", "THM", 182, first);
                    lost.Handle(QOp(3, "accept", second.Id, second.IssuerNpc, defer: true));
                    var acc = D(lost);
                    check(Of(acc, "zone").Count == 0 && Of(acc, OpeningExitData.MessageType).Count == 1, "E26-cutflags on: pending exit before the lost session: " + Show(acc));
                }
                using var next = new Bridge(a with { StateDir = state, TestCareerLevel = 0 });
                next.Load(); next.Handle(new JsonObject { ["type"] = "hello" }); D(next);
                next.Handle(Sel("oc-exit-relog", "THM", 182));
                var e = Of(D(next), "entered").LastOrDefault();
                next.Handle(Cmd(OpeningExitData.ReadyCommand));
                var stale = D(next);
                check(e is not null && Near(e, 130, 22.201, 7.000, -82.878) && Of(stale, "zone").Count == 0,
                    "E26-cutflags on: a pending exit that was never released is repaired at the next login: the career enters 130 at the PopRange point, and a late ready does nothing: " + (e is null ? "none" : Show([e])));
            }

            // ---- on + intro (OF_QUEST_INTRO=1): the intro accept answers op accept and is deferred the same way
            Environment.SetEnvironmentVariable(IntroTourTable.Switch, "1");
            using (var intro = new Bridge(a with { StateDir = Path.Combine(dir, "exit-intro"), TestCareerLevel = 0 }))
            {
                ToSecond(intro, "oc-exit-intro", "THM", 182, first);
                intro.Handle(QOp(3, "accept", second.Id, second.IssuerNpc, defer: true));
                var acc = D(intro);
                var res = Of(acc, "quest-result");
                intro.Handle(Cmd(OpeningExitData.ReadyCommand));
                var zones = Of(D(intro), "zone");
                check(res.Count == 1 && res[0]["accepted"]!.GetValue<bool>() && (string?)res[0]["op"] == "accept" && res[0]["entry"]!["vars"]!.AsArray().Any(v => (int)v! != 0) &&
                    Of(acc, "zone").Count == 0 && Of(acc, OpeningExitData.MessageType).Count == 1 && zones.Count == 1 && Near(zones[0], 130, 22.201, 7.000, -82.878),
                    "E26-cutflags on + OF_QUEST_INTRO=1: the intro accept (ONE quest-result, op accept, item counter set) is held the same way and released by the ready command: " + Show(acc));
            }
            Environment.SetEnvironmentVariable(IntroTourTable.Switch, null);

            // ---- Gridania: 183 -> 132 at PopRange 2280858
            using (var gri = new Bridge(a with { StateDir = Path.Combine(dir, "exit-gridania"), TestCareerLevel = 0 }))
            {
                var g1 = live.Quests.Values.Single(q => q.IssuerTerritory == 183 && q.ReceiverTerritory == 183 && q.Previous.Count == 0);
                var g2 = live.Find(65621)!;       // LNC variant (StartClassJobId 4)
                var entered = Of(ToSecond(gri, "oc-exit-gri", "LNC", 183, g1), "entered").LastOrDefault();
                gri.Handle(QOp(3, "accept", g2.Id, g2.IssuerNpc, defer: true));
                var acc = D(gri);
                gri.Handle(Cmd(OpeningExitData.ReadyCommand));
                var zones = Of(D(gri), "zone");
                check(entered is not null && (int)entered["territory"]! == 183 && Of(acc, "zone").Count == 0 && Of(acc, OpeningExitData.MessageType).Count == 1 &&
                    zones.Count == 1 && Near(zones[0], 132, 28.854, -8.000, 115.084, -1.5686),
                    $"E26-cutflags on, Gridania: {g2.Id} accepted in 183 waits, then one zone to 132 at PopRange 2280858 (28.854, -8.000, 115.084): " + Show(acc.Concat(zones)));
            }

            // ---- Limsa: 181 -> 128 at the INFERRED candidate PopRange 4127823 (the prerequisite 65643 is not playable: granted by the labelled test aid)
            Environment.SetEnvironmentVariable("OF_QUEST_TEST_AID", "1");
            using (var lim = new Bridge(a with { StateDir = Path.Combine(dir, "exit-limsa"), TestCareerLevel = 0 }))
            {
                var l2 = live.Find(65644)!;       // MRD variant (StartClassJobId 3)
                lim.Load(); lim.Handle(new JsonObject { ["type"] = "hello" }); D(lim);
                lim.Handle(Sel("oc-exit-lim", "MRD", 181));
                var entered = Of(D(lim), "entered").LastOrDefault();
                lim.Handle(new JsonObject { ["type"] = "quest-grant", ["quests"] = new JsonArray(l2.Previous.Select(p => (JsonNode)p).ToArray()) }); D(lim);
                lim.Handle(QOp(3, "accept", l2.Id, l2.IssuerNpc, defer: true));
                var acc = D(lim);
                lim.Handle(Cmd(OpeningExitData.ReadyCommand));
                var zones = Of(D(lim), "zone");
                check(entered is not null && (int)entered["territory"]! == 181 && Of(acc, "zone").Count == 0 && Of(acc, OpeningExitData.MessageType).Count == 1 &&
                    zones.Count == 1 && Near(zones[0], 128, 14.826, 40.145, -4.458, 1.9067),
                    $"E26-cutflags on, Limsa: {l2.Id} accepted in 181 (prerequisite by test aid) waits, then one zone to 128 at the INFERRED candidate PopRange 4127823 (14.826, 40.145, -4.458): " + Show(acc.Concat(zones)));
            }
        }
        catch (Exception ex) { check(false, "E26-cutflags self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally
        {
            Environment.SetEnvironmentVariable(OpeningExitData.Switch, exitBefore);
            Environment.SetEnvironmentVariable(OpeningData.Switch, openingBefore);
            Environment.SetEnvironmentVariable(IntroTourTable.Switch, introBefore);
            Environment.SetEnvironmentVariable("OF_QUEST_TEST_AID", aidBefore);
        }
    }
}
