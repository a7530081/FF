using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-fix self-test block (engineering check only, never run in the client): the after-step move of trial quest 65643 (the lift of
/// territory 181) is made by the HOST on the front's command "trial move &lt;quest&gt;", so the town position and the saved location move with
/// the character and a relog returns to the upper deck. Before this the move was a front-only ActorSetPos and a relog at seq 255 put the
/// character back on the lower deck with no served way up. The mechanism (ActorSetPos in place) stays INFERRED.
/// Off (no OF_QUEST_TRIAL ids on the Bridge): the command is an unknown command as before. Sets and restores its own switches.
/// </summary>
public static class TrialMoveChecks
{
    public static void Run(Args a, string dir, Action<bool, string> check)
    {
        const int Trial = 65643, Issuer = 1001028, Lift = 1002732;
        string[] names = [OpeningData.Switch, OpeningExitData.Switch, IntroTourTable.Switch, QuestTrial.Switch];
        var before = names.Select(Environment.GetEnvironmentVariable).ToArray();
        List<JsonObject> D(Bridge b) => b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
        JsonObject Sel(string id) => new()
        {
            ["type"] = "select", ["careerId"] = id, ["name"] = "Trial Move", ["job"] = "MRD", ["classJob"] = 0, ["startTerritory"] = 128,
            ["startPos"] = new JsonArray(-144.305, -3.155, -163.06), ["weaponItem"] = 0, ["openingTerritory"] = 181
        };
        JsonObject Cmd(string name) => new() { ["type"] = "command", ["name"] = name };
        JsonObject QOp(long ctx, string op, int npc) => new() { ["type"] = "quest-op", ["ctx"] = ctx, ["op"] = op, ["questId"] = Trial, ["npc"] = npc, ["choice"] = 0 };
        List<JsonObject> Warps(List<JsonObject> ms) => ms.Where(m => (string?)m["type"] == "warp").ToList();
        bool Unknown(List<JsonObject> ms) => ms.Any(m => (string?)m["type"] == "log" && ((string?)m["text"] ?? "").Contains("unknown command trial move", StringComparison.Ordinal));
        bool At(JsonObject m, double x, double y, double z) => Math.Abs((double)m["x"]! - x) < 0.01 && Math.Abs((double)m["y"]! - y) < 0.01 && Math.Abs((double)m["z"]! - z) < 0.01;
        string Show(IEnumerable<JsonObject> ms) => string.Join(" ", ms.Where(m => (string?)m["type"] is "quest-result" or "warp" or "log" or "entered" or "zone").Select(m => m.ToJsonString()));
        try
        {
            foreach (var n in names) Environment.SetEnvironmentVariable(n, null);
            var mv = QuestTrial.AfterStepMove(a.ProjectRoot, Trial, 255);
            check(mv is { Seq: 1, NextSeq: 255, Territory: 181, PopRange: 4127803 } && QuestTrial.AfterStepMove(a.ProjectRoot, Trial, 1) is null &&
                QuestTrial.AfterStepMove(a.ProjectRoot, Trial, -1) is null && QuestTrial.AfterStepMove(a.ProjectRoot, 66130, 255) is null && QuestTrial.AfterStepMove(a.ProjectRoot, 99999, 255) is null,
                $"E26-fix data: trial/65643.json has one after-step move, reached at seq 255: PopRange 4127803 in 181 at ({mv?.X},{mv?.Y},{mv?.Z}); no move for seq 1, an inactive quest, a quest without a trial file");
            if (mv is null) return;

            Environment.SetEnvironmentVariable(OpeningData.Switch, "1");
            var state = Path.Combine(dir, "trial-move");
            using (var b = new Bridge(a with { StateDir = state, TestCareerLevel = 0 }) { QuestTrialIds = [Trial] })
            {
                b.Load(); b.Handle(new JsonObject { ["type"] = "hello" }); D(b);
                b.Handle(Sel("tm-on")); var entered = D(b).LastOrDefault(m => (string?)m["type"] == "entered");
                b.Handle(new JsonObject { ["type"] = "ready" }); D(b);
                var in181 = entered is not null && (int)entered["territory"]! == 181 && !At(entered, mv.X, mv.Y, mv.Z);
                b.Handle(Cmd("trial move 65643")); var early = D(b);
                b.Handle(QOp(1, "accept", Issuer)); var acc = D(b);
                b.Handle(Cmd("trial move 65643")); var atSeq1 = D(b);
                var accepted = acc.Any(m => (string?)m["type"] == "quest-result" && m["accepted"]!.GetValue<bool>());
                check(in181 && accepted && Warps(early).Count == 0 && Warps(atSeq1).Count == 0 && !Unknown(early) && !acc.Any(m => (string?)m["type"] is "zone" or "warp"),
                    "E26-fix on: a new MRD career starts in 181 on the lower deck; `trial move 65643` before the accept and at seq 1 moves nobody (console line only): " + Show(acc));
                b.Handle(QOp(2, "talk", Lift)); var talk = D(b);
                var reached = talk.FirstOrDefault(m => (string?)m["type"] == "quest-result") is { } tr && tr["accepted"]!.GetValue<bool>() && (int?)tr["entry"]?["seq"] == 255;
                b.Handle(Cmd("trial move 66130")); var other = D(b);
                b.Handle(Cmd("trial move 65643")); var moved = D(b);
                var w = Warps(moved);
                check(reached && Warps(talk).Count == 0 && Warps(other).Count == 0 && w.Count == 1 && At(w[0], mv.X, mv.Y, mv.Z) && ((string?)w[0]["reason"] ?? "").Contains("INFERRED", StringComparison.Ordinal) &&
                    !moved.Any(m => (string?)m["type"] == "zone"),
                    "E26-fix on: the accepted talk alone sends no warp; `trial move 65643` at seq 255 sends exactly one `warp` to PopRange 4127803 (reason labelled INFERRED), no zone change; another id moves nobody: " + Show(moved));
                b.Handle(Cmd("trial move 65643")); var again = D(b);
                check(Warps(again).Count == 1 && At(Warps(again)[0], mv.X, mv.Y, mv.Z),
                    "E26-fix on: repeating the command while the quest is still at seq 255 moves to the same point again (rescue after a fall, control file)");
            }
            using (var r = new Bridge(a with { StateDir = state, TestCareerLevel = 0 }) { QuestTrialIds = [Trial] })
            {
                r.Load(); r.Handle(new JsonObject { ["type"] = "hello" }); D(r);
                r.Handle(Sel("tm-on")); var ms = D(r); var e = ms.LastOrDefault(m => (string?)m["type"] == "entered");
                check(e is not null && (int)e["territory"]! == 181 && At(e, mv.X, mv.Y, mv.Z),
                    $"E26-fix relog: a second host on the same save enters 181 at the lift's upper point ({e?["x"]},{e?["y"]},{e?["z"]}), not at the opening start: " + Show(ms.Where(m => (string?)m["type"] == "entered")));
            }
            // ---- off: a Bridge without trial ids (the variable in the environment is ignored: only Program.Main reads it)
            Environment.SetEnvironmentVariable(QuestTrial.Switch, "65643");
            using (var off = new Bridge(a with { StateDir = Path.Combine(dir, "trial-move-off"), TestCareerLevel = 0 }))
            {
                off.Load(); off.Handle(new JsonObject { ["type"] = "hello" }); D(off);
                off.Handle(Sel("tm-off")); D(off);
                off.Handle(new JsonObject { ["type"] = "ready" }); D(off);
                off.Handle(Cmd("trial move 65643")); var o = D(off);
                check(off.QuestTrialIds.Count == 0 && Warps(o).Count == 0 && Unknown(o),
                    "E26-fix off: without trial ids on the Bridge (variable exported or not) `trial move 65643` is an unknown command as before: " + Show(o));
            }
        }
        catch (Exception ex) { check(false, "E26-fix trial move self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally
        {
            for (var i = 0; i < names.Length; i++) Environment.SetEnvironmentVariable(names[i], before[i]);
        }
    }
}
