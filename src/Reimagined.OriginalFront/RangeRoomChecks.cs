using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-ranges self-test block (switches OF_QUEST_RANGE and OF_ROOM_WARP, both default off; engineering check only, never run in the client).
/// Off: the quest op "range" is the unknown op it always was and a "room-warp" message produces no output at all. On: the range op reaches
/// RunService.QuestRange; a door click moves the character through the Bridge's own arrival path (140 -> 砂之家 212 -> inner door -> 140),
/// refusals only say why, and a relog inside the room comes back in the room.
/// Sets and restores its own switches, so a switch left in the launching shell cannot change the result.
/// </summary>
public static class RangeRoomChecks
{
    public static void Run(Args a, string dir, Action<bool, string> check)
    {
        var rangeBefore = Environment.GetEnvironmentVariable(QuestRangeTable.Switch);
        var roomBefore = Environment.GetEnvironmentVariable(RoomWarpHost.Switch);
        var condBefore = Environment.GetEnvironmentVariable(RoomWarpHost.ConditionSwitch);
        List<JsonObject> D(Bridge b) => b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
        JsonObject Sel(string id) => new()
        {
            ["type"] = "select", ["careerId"] = id, ["name"] = "Room THM", ["job"] = "THM", ["classJob"] = 0, ["startTerritory"] = 130,
            ["startPos"] = new JsonArray(-144.305, -3.155, -163.06), ["weaponItem"] = 0
        };
        JsonObject Cmd(string name) => new() { ["type"] = "command", ["name"] = name };
        JsonObject Ready() => new() { ["type"] = "ready" };
        JsonObject Pos(double x, double y, double z) => new() { ["type"] = "pos", ["x"] = x, ["y"] = y, ["z"] = z, ["rot"] = 0.5 };
        JsonObject Door(int warpRow, long instance, int handler) => new() { ["type"] = RoomWarpHost.MessageType, ["warpRow"] = warpRow, ["instance"] = instance, ["handler"] = handler, ["targetType"] = 1 };
        JsonObject Range(long ctx, int quest, int row) => new() { ["type"] = "quest-op", ["ctx"] = ctx, ["op"] = "range", ["questId"] = quest, ["levelRow"] = row, ["source"] = "client" };
        List<JsonObject> Of(List<JsonObject> ms, string type) => ms.Where(m => (string?)m["type"] == type).ToList();
        bool At(JsonObject m, double x, double y, double z, double tol = 0.6) =>
            Math.Abs((double)m["x"]! - x) < tol && Math.Abs((double)m["y"]! - y) < 3.5 && Math.Abs((double)m["z"]! - z) < tol;
        string Show(IEnumerable<JsonObject> ms) => string.Join(" ", ms.Where(m => (string?)m["type"] is "quest-result" or "zone" or "log" or "warp" or "entered")
            .Select(m => (string?)m["type"] is "zone" or "entered" ? $"{m["type"]}@{m["territory"]}({m["x"]},{m["y"]},{m["z"]})" : m.ToJsonString()));
        string Refusal(List<JsonObject> ms) => string.Join("|", Of(ms, "log").Select(m => (string?)m["text"] ?? "").Where(t => t.StartsWith("room warp", StringComparison.Ordinal)));
        List<JsonObject> Start(Bridge b, string id)
        {
            b.Load(); b.Handle(new JsonObject { ["type"] = "hello" }); D(b);
            b.Handle(Sel(id)); b.Handle(Ready());
            return D(b);
        }
        try
        {
            var table = RoomWarpHost.Load(a.ProjectRoot);
            var enter = table.Records.Single(r => r.WarpRow == 131088);     // 進入砂之家 (140 -> 212)
            var leave = table.Records.Single(r => r.WarpRow == 131089);     // 離開砂之家 (212 -> 140)
            var innerIn = table.Records.Single(r => r.WarpRow == 131090);   // 進入拂曉之間 (212, requires 66045 [+ 65879, not playable])
            var innerOut = table.Records.Single(r => r.WarpRow == 131091);  // 離開拂曉之間 (212)

            // ---- off: both switches unset. "range" is an unknown op; a room-warp message is ignored without any output
            Environment.SetEnvironmentVariable(QuestRangeTable.Switch, null);
            Environment.SetEnvironmentVariable(RoomWarpHost.Switch, null);
            Environment.SetEnvironmentVariable(RoomWarpHost.ConditionSwitch, null);
            using (var off = new Bridge(a with { StateDir = Path.Combine(dir, "ranges-off"), TestCareerLevel = 0 }))
            {
                Start(off, "oc-ranges-off");
                off.Handle(Range(1, 66608, 4307802)); var r1 = D(off);
                off.Handle(Door(enter.WarpRow, enter.InstanceId, enter.WarpRow)); var d1 = D(off);
                var res = Of(r1, "quest-result").SingleOrDefault();
                check(res is not null && (bool)res["accepted"]! == false && (string?)res["reason"] == "unknown-op" && d1.Count == 0,
                    $"E26-ranges off (OF_QUEST_RANGE and OF_ROOM_WARP unset): quest-op range is answered unknown-op as before and a {RoomWarpHost.MessageType} message produces no output ({d1.Count} lines): " + Show(r1));
            }

            // ---- range on: the op reaches RunService.QuestRange (the rules themselves are checked by tests/Reimagined.QuestRange.Checks)
            Environment.SetEnvironmentVariable(QuestRangeTable.Switch, "1");
            using (var on = new Bridge(a with { StateDir = Path.Combine(dir, "ranges-on"), TestCareerLevel = 0 }))
            {
                Start(on, "oc-ranges-on");
                on.Handle(Range(1, 66608, 4307802)); var known = Of(D(on), "quest-result").SingleOrDefault();
                on.Handle(Range(2, 66608, 1)); var unknown = Of(D(on), "quest-result").SingleOrDefault();
                on.Handle(Door(enter.WarpRow, enter.InstanceId, enter.WarpRow)); var d1 = D(on);
                check((string?)known?["reason"] == "not-active" && (long?)known?["ctx"] == 1 && (string?)unknown?["reason"] == "unknown-range" && d1.Count == 0,
                    $"E26-ranges range on (OF_QUEST_RANGE=1 alone): the op is answered by the range rules (inactive quest: {known?["reason"]}; unknown Level row: {unknown?["reason"]}); room-warp still has no case");
            }
            Environment.SetEnvironmentVariable(QuestRangeTable.Switch, null);

            // ---- rooms on: 140 -> 212 -> inner door (condition) -> out again -> 140; refusals; relog inside the room
            Environment.SetEnvironmentVariable(RoomWarpHost.Switch, "1");
            var state = Path.Combine(dir, "rooms-on");
            using (var b = new Bridge(a with { StateDir = state, TestCareerLevel = 0 }))
            {
                Start(b, "oc-rooms");
                b.Handle(Range(9, 66608, 4307802)); var rangeOff = Of(D(b), "quest-result").SingleOrDefault();
                b.Handle(Door(enter.WarpRow, enter.InstanceId, enter.WarpRow)); var wrongTerr = D(b);                       // still in 130
                b.Handle(Cmd($"travel to 140 {enter.Position.X + 30:F2} {enter.Position.Y:F2} {enter.Position.Z:F2}")); var toField = D(b);
                b.Handle(Door(enter.WarpRow, enter.InstanceId, enter.WarpRow)); var pending = D(b);                         // no 'ready' yet after the zone
                b.Handle(Ready()); D(b);
                b.Handle(Door(enter.WarpRow, enter.InstanceId, enter.WarpRow)); var far = D(b);                             // 30 m from the door
                b.Handle(Door(999999, enter.InstanceId, 0)); var unknownDoor = D(b);
                check((string?)rangeOff?["reason"] == "unknown-op" && Of(toField, "zone").Any(z => (int)z["territory"]! == 140) &&
                    Refusal(wrongTerr).Contains("wrong-territory", StringComparison.Ordinal) && Of(wrongTerr, "zone").Count == 0 &&
                    Refusal(pending).Contains("zone-change-pending", StringComparison.Ordinal) && Refusal(far).Contains("too-far", StringComparison.Ordinal) &&
                    Refusal(unknownDoor).Contains("unknown-door", StringComparison.Ordinal) && far.Concat(pending).Concat(unknownDoor).All(m => (string?)m["type"] is not ("zone" or "warp")),
                    $"E26-ranges rooms on (OF_ROOM_WARP=1 alone): refusals only say why and move nobody (other territory: {Refusal(wrongTerr)}; before the client is ready: {Refusal(pending)}; 30 m away: {Refusal(far)}; unknown row: {Refusal(unknownDoor)}); range stays unknown-op");

                b.Handle(Cmd($"travel to 140 {enter.Position.X - 2:F2} {enter.Position.Y:F2} {enter.Position.Z:F2}")); b.Handle(Ready()); D(b);
                b.Handle(Door(enter.WarpRow, enter.InstanceId, 0xD0095)); var into = D(b);
                var zin = Of(into, "zone").SingleOrDefault();
                check(zin is not null && (int)zin["territory"]! == 212 && At(zin, enter.Dest.X, enter.Dest.Y, enter.Dest.Z, 0.05) && Math.Abs((double)zin["rot"]! - enter.DestFacing) < 0.001,
                    $"E26-ranges entry: 進入砂之家 (140, door {enter.InstanceId}) -> one zone to 212 at PopRange {enter.PopRange} ({enter.Dest.X:F2},{enter.Dest.Y:F2},{enter.Dest.Z:F2}) facing {enter.DestFacing:F3}: " + Show(into));

                b.Handle(Ready()); b.Handle(Pos(innerIn.Position.X - 1.5, innerIn.Position.Y, innerIn.Position.Z)); D(b);
                b.Handle(Door(innerIn.WarpRow, innerIn.InstanceId, innerIn.WarpRow)); var gated = D(b);
                var gateOk = innerIn.RequiredQuests.SequenceEqual(new[] { 66045, 65879 }) && innerIn.RequiredQuestsEnforced.SequenceEqual(new[] { 66045 }) &&
                    Refusal(gated).Contains("quest-required-66045", StringComparison.Ordinal) && gated.All(m => (string?)m["type"] is not ("zone" or "warp"));
                check(gateOk, $"E26-ranges inner door condition: 進入拂曉之間 requires {string.Join("+", innerIn.RequiredQuests)} (TC WarpCondition 21); the playable one ({string.Join(",", innerIn.RequiredQuestsEnforced)}) is enforced: {Refusal(gated)}");
            }
            Environment.SetEnvironmentVariable(RoomWarpHost.ConditionSwitch, "0");
            using (var b = new Bridge(a with { StateDir = state, TestCareerLevel = 0 }))
            {
                var relog = Start(b, "oc-rooms");                                                                        // relog: the save is inside 212
                var here = RoomWarpHost.Load(a.ProjectRoot);
                var back212 = relog.FirstOrDefault(m => (string?)m["type"] is "entered" or "zone");
                b.Handle(Pos(innerIn.Position.X - 1.5, innerIn.Position.Y, innerIn.Position.Z)); D(b);
                b.Handle(Door(innerIn.WarpRow, innerIn.InstanceId, innerIn.WarpRow)); var inner = D(b);
                var w1 = Of(inner, "warp").SingleOrDefault();
                b.Handle(Door(innerOut.WarpRow, innerOut.InstanceId, innerOut.WarpRow)); var back = D(b);
                var w2 = Of(back, "warp").SingleOrDefault();
                check(!here.EnforceConditions && back212 is not null && (int)back212["territory"]! == 212 && At(back212, enter.Dest.X, enter.Dest.Y, enter.Dest.Z, 0.05) && w1 is not null && At(w1, innerIn.Dest.X, innerIn.Dest.Y, innerIn.Dest.Z, 0.05) && Of(inner, "zone").Count == 0 &&
                    w2 is not null && At(w2, innerOut.Dest.X, innerOut.Dest.Y, innerOut.Dest.Z, 0.05) && Of(back, "zone").Count == 0,
                    $"E26-ranges relog + inner doors (OF_ROOM_WARP_COND=0): a relog inside 212 comes back in 212 at the saved point ({back212?["type"]}@{back212?["territory"]}); " +
                    $"進入拂曉之間 and 離開拂曉之間 are one warp each inside the room, no zone: {Show(inner)} {Show(back)}");

                b.Handle(Pos(leave.Position.X + 1.5, leave.Position.Y, leave.Position.Z)); D(b);
                b.Handle(Door(leave.WarpRow, leave.InstanceId, leave.WarpRow)); var outside = D(b);
                var zout = Of(outside, "zone").SingleOrDefault();
                check(zout is not null && (int)zout["territory"]! == 140 && At(zout, leave.Dest.X, leave.Dest.Y, leave.Dest.Z),
                    $"E26-ranges exit: 離開砂之家 (212, door {leave.InstanceId}) -> one zone to field 140 near PopRange {leave.PopRange} ({leave.Dest.X:F2},{leave.Dest.Y:F2},{leave.Dest.Z:F2}), grounded by the field arrival: " + Show(outside));
            }
        }
        catch (Exception ex) { check(false, "E26-ranges self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally
        {
            Environment.SetEnvironmentVariable(QuestRangeTable.Switch, rangeBefore);
            Environment.SetEnvironmentVariable(RoomWarpHost.Switch, roomBefore);
            Environment.SetEnvironmentVariable(RoomWarpHost.ConditionSwitch, condBefore);
        }
    }
}
