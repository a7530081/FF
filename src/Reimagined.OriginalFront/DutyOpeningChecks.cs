using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-duty self-test block (engineering check only, never run in the client). With OF_OPENING=1 AND OF_OPENING_NO_EXIT=1 (E26-fix: the
/// second switch is new and default off, so OF_OPENING=1 alone stays what it was at c7c326c) the opening-territory rule (opening-no-exit-v1)
/// also covers duty registration and the `travel to` test aid, which never pass TravelHost:
///   DutyHost.InOpening null (every host without both switches) = registration as before; true = refused with "opening-territory" before a
///   session exists, also for the `duty start` aid (skipUnlock); `travel to` from 181/182/183 is refused unless OF_OPENING_TESTAID_EXIT=1.
/// Also: a registration that was withdrawn (the Duty Finder path of the front, ctx 0x4446) leaves the host free for the next register.
/// Sets and restores its own switches, so a switch left in the launching shell cannot change the result.
/// </summary>
public static class DutyOpeningChecks
{
    public const string RescueSwitch = "OF_OPENING_TESTAID_EXIT";

    public static void Run(Args a, string dir, Action<bool, string> check)
    {
        string[] names = [OpeningData.Switch, "OF_DUTY", "OF_DUTY_COMBAT", RescueSwitch, OpeningExitData.Switch, IntroTourTable.Switch, Bridge.OpeningNoExitSwitch];
        var before = names.Select(Environment.GetEnvironmentVariable).ToArray();
        List<JsonObject> D(Bridge b) => b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
        JsonObject Sel(string id, int? opening)
        {
            var o = new JsonObject { ["type"] = "select", ["careerId"] = id, ["name"] = "Duty Opening", ["job"] = "THM", ["classJob"] = 0, ["startTerritory"] = 130,
                ["startPos"] = new JsonArray(-144.305, -3.155, -163.06), ["weaponItem"] = 0 };
            if (opening is { } ot) o["openingTerritory"] = ot;
            return o;
        }
        JsonObject Cmd(string name) => new() { ["type"] = "command", ["name"] = name };
        JsonObject DOp(long ctx, string op, int cfc = 0) { var o = new JsonObject { ["type"] = "duty-op", ["ctx"] = ctx, ["op"] = op }; if (cfc != 0) o["cfc"] = cfc; return o; }
        List<JsonObject> Res(List<JsonObject> ms, string op) => ms.Where(m => (string?)m["type"] == "duty-result" && (string?)m["op"] == op).ToList();
        bool Refused(List<JsonObject> ms, string op, string reason) => Res(ms, op) is { Count: 1 } r && !r[0]["accepted"]!.GetValue<bool>() && (string?)r[0]["reason"] == reason;
        bool Moved(List<JsonObject> ms) => ms.Any(m => (string?)m["type"] is "zone" or "entered");
        bool Said(List<JsonObject> ms, string part) => ms.Any(m => (string?)m["type"] == "log" && ((string?)m["text"] ?? "").Contains(part, StringComparison.Ordinal));
        JsonObject? Active(Bridge b) { b.Handle(new JsonObject { ["type"] = "duty-sync" }); return D(b).LastOrDefault(m => (string?)m["type"] == "duty-state"); }
        string Show(IEnumerable<JsonObject> ms) => string.Join(" ", ms.Where(m => (string?)m["type"] is "duty-result" or "zone" or "log" or "entered").Select(m => m.ToJsonString())).Replace("\r", "").Replace("\n", " ");
        try
        {
            foreach (var n in names) Environment.SetEnvironmentVariable(n, null);
            check(DutyHost.OpeningRefusal == TravelHost.OpeningRefusal,
                $"E26-duty: DutyHost.OpeningRefusal ({DutyHost.OpeningRefusal}) is the same text as TravelHost.OpeningRefusal (DutyHost.cs is compiled into Duty.Checks without TravelHost.cs, so it keeps its own constant)");

            // ---- unit level: the guard itself (no world; register and withdraw never touch RunService)
            {
                var duties = DutyCatalog.Load(Path.Combine(a.ProjectRoot, "data/original-client/duties"));
                var seq = 0; var inOpening = false; var asked = 0;
                DutyHost Host(bool wire)
                {
                    var h = new DutyHost(duties, null!, _ => new Operation("dutyopen-" + ++seq, "owner", "character"), _ => { }, () => ("THM", "damage", 20, new[] { 65781 }, (182, 1.0, 2.0, 3.0, 0.0)));
                    if (wire) h.InOpening = () => { asked++; return inOpening; };
                    return h;
                }
                JsonObject R(DutyHost h, JsonObject m, bool skip = false) => JsonNode.Parse(System.Text.Json.JsonSerializer.Serialize(h.Handle(m, 0, skip)))!.AsObject();
                var plain = Host(false);
                var p1 = R(plain, DOp(1, "register", 4));
                check(plain.InOpening is null && p1["accepted"]!.GetValue<bool>() && (string?)p1["action"] == "ready" && plain.Active is not null,
                    "E26-duty off: a host without the delegate (InOpening null, every host without OF_OPENING=1) registers as before: " + p1.ToJsonString());
                var wired = Host(true); inOpening = true;
                var w1 = R(wired, DOp(2, "register", 4)); var noSession1 = wired.Active is null;
                var w2 = R(wired, DOp(3, "register", 4), skip: true); var noSession2 = wired.Active is null;
                var w3 = R(wired, DOp(4, "register", 999999));
                check(!w1["accepted"]!.GetValue<bool>() && (string?)w1["reason"] == DutyHost.OpeningRefusal && noSession1 && !w2["accepted"]!.GetValue<bool>() && (string?)w2["reason"] == DutyHost.OpeningRefusal && noSession2 &&
                    (string?)w3["reason"] == "unknown-duty" && asked == 2,
                    $"E26-duty on: in an opening territory register is refused ({DutyHost.OpeningRefusal}) before a session exists, also with skipUnlock (the `duty start` aid); an unknown duty keeps its own reason: " + w1.ToJsonString());
                inOpening = false;
                var w4 = R(wired, DOp(5, "register", 4));
                check(w4["accepted"]!.GetValue<bool>() && (string?)w4["action"] == "ready" && wired.Active is not null,
                    "E26-duty on: the same host outside the opening territory registers normally: " + w4.ToJsonString());
                // the Duty Finder path of the front (ctx 0x4446): register, then withdraw; the next register (e.g. `duty start`) is not blocked
                var f = Host(false);
                var f1 = R(f, DOp(0x4446, "register", 4));
                var held = R(f, DOp(0, "register", 4), skip: true);
                var wd = DOp(0x4446, "commence"); wd["answer"] = "withdraw"; var f2 = R(f, wd);
                var freed = f.Active is null;
                var f3 = R(f, DOp(0, "register", 4), skip: true);
                check((long)f1["ctx"]! == 0x4446 && (string?)f1["action"] == "ready" && (string?)held["reason"] == "duty-in-progress" && f2["accepted"]!.GetValue<bool>() && (string?)f2["action"] == "none" &&
                    (long)f2["ctx"]! == 0x4446 && freed && f3["accepted"]!.GetValue<bool>() && (string?)f3["action"] == "ready",
                    "E26-duty finder: a registration left open answers duty-in-progress to the next register; after `commence answer=withdraw` (what the front sends on timeout, zone change or disconnect) the next register is accepted: " + f2.ToJsonString());
            }

            // ---- host level, OF_OPENING=1 + OF_DUTY=1: a new career in 182
            Environment.SetEnvironmentVariable(OpeningData.Switch, "1");
            Environment.SetEnvironmentVariable("OF_DUTY", "1");
            Environment.SetEnvironmentVariable("OF_DUTY_COMBAT", "0");
            var state = Path.Combine(dir, "duty-opening");
            // E26-fix: OF_OPENING=1 WITHOUT the guard switch is what it was at c7c326c: no refusal in 182. The variable is set in the environment here on
            // purpose: only Program.Main reads it, so a Bridge that was not given OpeningNoExit ignores it (a shell export cannot reach a self-test).
            Environment.SetEnvironmentVariable(Bridge.OpeningNoExitSwitch, "1");
            using (var p1 = new Bridge(a with { StateDir = Path.Combine(dir, "duty-opening-plain-a"), TestCareerLevel = 0 }))
            {
                p1.Load(); p1.Handle(new JsonObject { ["type"] = "hello" }); D(p1);
                p1.Handle(Sel("dc-plain-a", 182)); var pe = D(p1).LastOrDefault(m => (string?)m["type"] == "entered");
                p1.Handle(new JsonObject { ["type"] = "ready" }); D(p1);
                p1.Handle(Cmd("travel to 130 21.5 7.45 -80.0")); var pt = D(p1);
                var pz = pt.FirstOrDefault(m => (string?)m["type"] == "zone");
                check(!p1.OpeningNoExit && pe is not null && (int)pe["territory"]! == 182 && pz is not null && (int)pz["territory"]! == 130 && !Said(pt, "refused in the opening territory"),
                    $"E26-fix off ({Bridge.OpeningNoExitSwitch} not given to the Bridge, although exported): with OF_OPENING=1 alone `travel to 130 x y z` from 182 zones to 130 as at c7c326c: " + Show(pt));
            }
            using (var p2 = new Bridge(a with { StateDir = Path.Combine(dir, "duty-opening-plain-b"), TestCareerLevel = 0 }))
            {
                p2.Load(); p2.Handle(new JsonObject { ["type"] = "hello" }); D(p2);
                p2.Handle(Sel("dc-plain-b", 182)); var pe = D(p2).LastOrDefault(m => (string?)m["type"] == "entered");
                p2.Handle(new JsonObject { ["type"] = "ready" }); D(p2);
                p2.Handle(Cmd("duty start 4")); var ps = D(p2);
                check(pe is not null && (int)pe["territory"]! == 182 && !ps.Any(m => (string?)m["reason"] == DutyHost.OpeningRefusal) &&
                    ps.Any(m => (string?)m["type"] == "duty-result" && (string?)m["action"] == "enter") && p2.InDuty,
                    "E26-fix off: with OF_OPENING=1 alone `duty start 4` from 182 is not refused as opening-territory and enters the duty as at c7c326c: " + Show(ps.Where(m => (string?)m["type"] == "duty-result")));
            }
            Environment.SetEnvironmentVariable(Bridge.OpeningNoExitSwitch, null);
            using (var b = new Bridge(a with { StateDir = state, TestCareerLevel = 0 }) { OpeningNoExit = true })
            {
                b.Load(); b.Handle(new JsonObject { ["type"] = "hello" }); D(b);
                b.Handle(Sel("dc-open", 182)); var entered = D(b).LastOrDefault(m => (string?)m["type"] == "entered");
                b.Handle(new JsonObject { ["type"] = "ready" }); D(b);
                var in182 = entered is not null && (int)entered["territory"]! == 182;
                b.Handle(Cmd("duty start 4")); var s1 = D(b);
                var st1 = Active(b);
                check(in182 && Refused(s1, "register", DutyHost.OpeningRefusal) && Refused(s1, "commence", "not-registered") && !Moved(s1) && !b.InDuty && st1 is not null && st1["active"] is null &&
                    Said(s1, "duty: register refused: " + DutyHost.OpeningRefusal),
                    "E26-duty on: `duty start 4` in 182 is refused (opening-territory), no session, no zone change, one line to the player: " + Show(s1));
                b.Handle(DOp(0x4446, "register", 4)); var s2 = D(b);
                check(Refused(s2, "register", DutyHost.OpeningRefusal) && (long)Res(s2, "register")[0]["ctx"]! == 0x4446 && !Moved(s2) && !b.InDuty,
                    "E26-duty on: a client `duty-op register` in 182 is refused the same way (ctx echoed): " + Show(s2));
                b.Handle(Cmd("travel to 130")); var s3 = D(b);
                b.Handle(Cmd("travel to 130 21.5 7.45 -80.0")); var s3b = D(b);
                b.Handle(Cmd("travel to 140")); var s3c = D(b);
                check(!Moved(s3) && !Moved(s3b) && !Moved(s3c) && Said(s3, "travel to 130 refused in the opening territory 182") && Said(s3b, "travel to 130 refused in the opening territory 182") &&
                    Said(s3c, "travel to 140 refused in the opening territory 182") && Said(s3, RescueSwitch),
                    $"E26-duty on: `travel to` (town, town with coordinates, field) is refused in 182 and names {RescueSwitch}: " + Show(s3));
                Environment.SetEnvironmentVariable(RescueSwitch, "0");
                b.Handle(Cmd("travel to 130")); var s4 = D(b);
                Environment.SetEnvironmentVariable(RescueSwitch, "1");      // read per call: no new host needed
                b.Handle(Cmd("travel to 130 21.5 7.45 -80.0")); var s5 = D(b);
                Environment.SetEnvironmentVariable(RescueSwitch, null);
                var z5 = s5.FirstOrDefault(m => (string?)m["type"] == "zone");
                check(!Moved(s4) && z5 is not null && (int)z5["territory"]! == 130 && Math.Abs((double)z5["x"]! - 21.5) < 0.01 && Math.Abs((double)z5["z"]! + 80.0) < 0.01,
                    $"E26-duty on: {RescueSwitch}=0 still refuses; =1 lets `travel to 130 x y z` through as the labelled rescue (one zone to 130): " + Show(s5));
                b.Handle(new JsonObject { ["type"] = "ready" }); D(b);
                b.Handle(Cmd("travel to 130 22.0 7.45 -80.0")); var s6 = D(b);
                b.Handle(new JsonObject { ["type"] = "ready" }); D(b);
                b.Handle(Cmd("duty start 4")); var s7 = D(b);
                var enter = s7.FirstOrDefault(m => (string?)m["type"] == "duty-result" && (string?)m["action"] == "enter");
                check(Moved(s6) && !Said(s6, "refused in the opening territory") && enter is not null && (int)enter["territory"]! == 1036 && b.InDuty,
                    "E26-duty on: in the city (130) neither guard fires: `travel to` moves without the override and `duty start 4` enters Sastasha: " + Show(s7.Where(m => (string?)m["type"] == "duty-result")));
            }

            // ---- OF_OPENING off (OF_DUTY=1): no map of kind "opening" exists and the delegate is not attached
            Environment.SetEnvironmentVariable(OpeningData.Switch, null);
            using (var off = new Bridge(a with { StateDir = state, TestCareerLevel = 0 }))
            {
                off.Load(); off.Handle(new JsonObject { ["type"] = "hello" }); D(off);
                off.Handle(Sel("dc-off", 182)); var e = D(off).LastOrDefault(m => (string?)m["type"] == "entered");
                off.Handle(new JsonObject { ["type"] = "ready" }); D(off);
                off.Handle(Cmd("travel to 130 21.5 7.45 -80.0")); var t = D(off);
                off.Handle(new JsonObject { ["type"] = "ready" }); D(off);
                off.Handle(Cmd("duty start 4")); var s = D(off);
                check(e is not null && (int)e["territory"]! == 130 && Moved(t) && !Said(t, "refused in the opening territory") &&
                    s.Any(m => (string?)m["type"] == "duty-result" && (string?)m["action"] == "enter") && off.InDuty,
                    "E26-duty off (OF_OPENING unset): `travel to` and `duty start 4` behave as before (a new career starts in 130 even when a front names 182): " + Show(s.Where(m => (string?)m["type"] == "duty-result")));
            }
        }
        catch (Exception ex) { check(false, "E26-duty self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        finally
        {
            for (var i = 0; i < names.Length; i++) Environment.SetEnvironmentVariable(names[i], before[i]);
        }
    }
}
