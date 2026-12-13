using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E27 wire-mounts-minions offline checks (engineering check only, never run in the client). Drives TravelHost through
/// E27MountsMinionsHost.Wrap with the same JSON messages the front sends (travel_flow.client_message for 473 type 13 mount, CT 101 dismount;
/// water swim as the travel-op message because CT 608 has no row in docs/original-client-travel-packets.md). Sets and restores its own switch.
/// Saves go only under <paramref name="dir"/>. Caller: the Bridge self-test (HOOKS.md) or work/e27/lanes/wire-mounts-minions/harness.
/// Data (read-only): data/jobs, data/original-client/items, data/original-client/travel (Mount 34 大陸行鳥 seats 2, territory 140 西薩納蘭 mountAllowed).
/// </summary>
public static class E27MountsMinionsChecks
{
    private const int Duo = 34, Gobu = 4, Field = 140;

    public static void Run(string projectRoot, string dir, Action<bool, string> check)
    {
        var before = Environment.GetEnvironmentVariable(E27MountsMinionsHost.Switch);
        try
        {
            var items = ItemCatalog.Load(Path.Combine(projectRoot, "data/original-client/items/items.json"));
            var starters = StarterData.Load(projectRoot);
            var travel = TravelCatalog.Load(Path.Combine(projectRoot, "data/original-client/travel"));
            check(travel.Mounts.TryGetValue(Duo, out var duo) && duo.Seats == 2 && travel.Territories[Field].MountAllowed && travel.Territories[Field].Pillion,
                "E27-mm data: Mount 34 has 2 seats and territory 140 allows mounts and pillion (data/original-client/travel)");
            var n = 0;
            (RunService Runs, TravelHost Host, Func<string, Operation> Op, List<string> Said) Fresh(string tag)
            {
                var save = Path.Combine(dir, "e27-mm-" + tag + "-" + Guid.NewGuid().ToString("N"), "careers.json");
                Directory.CreateDirectory(Path.GetDirectoryName(save)!);
                var s = new RunService(JobData.LoadManifest(Path.Combine(projectRoot, "data/jobs")), save);
                s.AttachItems(items, starters); s.AttachTravel(travel);
                Operation Op(string what) => new($"e27mm-{what}-{++n}", "owner", "character");
                s.CreateCharacter(Op("create"), "THM");
                s.SaveTownLocation("owner", "character", new TownLocation(Field, 0, 0, 0, 0));
                var said = new List<string>();
                return (s, new TravelHost(s, Op, said.Add, () => (Field, false, false)), Op, said);
            }
            JsonObject T(long ctx, string op, JsonObject? extra = null)
            {
                var m = new JsonObject { ["type"] = "travel-op", ["ctx"] = ctx, ["op"] = op };
                foreach (var (k, v) in extra ?? new JsonObject()) m[k] = v?.DeepClone();
                return m;
            }
            JsonObject Send((RunService Runs, TravelHost Host, Func<string, Operation> Op, List<string> Said) w, JsonObject m) =>
                JsonSerializer.SerializeToNode(E27MountsMinionsHost.Wrap(w.Runs, w.Op, m, w.Host.Handle, w.Said.Add)!)!.AsObject();
            List<string> Ids(JsonNode? a) => (a as JsonArray)?.Select(x => (string?)x ?? "").ToList() ?? [];
            void Party((RunService Runs, TravelHost Host, Func<string, Operation> Op, List<string> Said) w, int mount)
            {
                Send(w, T(1, "unlock-mount", new JsonObject { ["mount"] = mount }));
                Send(w, T(2, "mount", new JsonObject { ["mount"] = mount, ["seq"] = 3 }));
                Send(w, T(3, "seat", new JsonObject { ["companions"] = new JsonArray("ally-a", "ally-b") }));
            }
            var swim = new JsonObject { ["mode"] = "swim" };

            // ---- off: Wrap is exactly TravelHost.Handle (same JSON) and shows the main gap (own-mount member kept, nobody released)
            Environment.SetEnvironmentVariable(E27MountsMinionsHost.Switch, null);
            var offA = Fresh("off-a"); var offB = Fresh("off-b");
            Party(offA, Duo); Party(offB, Duo);
            var offWrapped = Send(offA, T(10, "water", new JsonObject { ["mode"] = "swim", ["releasePartyMounts"] = true }));
            var offPlain = JsonSerializer.SerializeToNode(offB.Host.Handle(T(10, "water", swim))!)!.AsObject();
            check(offWrapped.ToJsonString() == offPlain.ToJsonString(), "E27-mm off: water swim through Wrap equals TravelHost.Handle byte for byte: " + offWrapped.ToJsonString());
            check((bool?)offWrapped["accepted"] == true && Ids(offWrapped["released"]).Count == 0 && offWrapped["companionMounts"]?["ally-b"] is not null && offWrapped["e27"] is null,
                "E27-mm off: main gap kept as is (released [], ally-b still on its own mount): " + offWrapped.ToJsonString());

            // ---- on: ground swim releases the passenger and the own-mount member
            Environment.SetEnvironmentVariable(E27MountsMinionsHost.Switch, "1");
            var on = Fresh("on-swim"); Party(on, Duo);
            var seated = on.Runs.GetCharacter("owner", "character").Career.ClientTravel!;
            check(seated.Passengers.ContainsKey("ally-a") && seated.CompanionMounts.ContainsKey("ally-b"), "E27-mm on: ally-a on seat 1, ally-b on its own mount before the swim");
            var w = Send(on, T(11, "water", new JsonObject { ["mode"] = "swim", ["releasePartyMounts"] = false, ["fromFlight"] = true }));
            var after = on.Runs.GetCharacter("owner", "character").Career.ClientTravel!;
            check((bool?)w["accepted"] == true && (int?)w["mounted"] == 0 && Ids(w["released"]).OrderBy(x => x, StringComparer.Ordinal).SequenceEqual(["ally-a", "ally-b"])
                  && Ids(w["releasedCompanionMounts"]).SequenceEqual(["ally-b"]) && (string?)w["e27"] == E27MountsMinionsHost.Tag
                  && after.Passengers.Count == 0 && after.CompanionMounts.Count == 0 && after.Swimming && after.Mounted == 0,
                "E27-mm on: swim while mounted on the ground releases ally-a and ally-b and clears both sets: " + w.ToJsonString());

            // ---- on: not mounted -> untouched answer; shore/surface pass through
            var foot = Fresh("on-foot");
            var f1 = Send(foot, T(12, "water", swim));
            check((bool?)f1["accepted"] == true && f1["e27"] is null && Ids(f1["released"]).Count == 0, "E27-mm on: swim on foot is the plain answer: " + f1.ToJsonString());
            var f2 = Send(foot, T(13, "water", new JsonObject { ["mode"] = "shore" }));
            check((bool?)f2["accepted"] == true && f2["e27"] is null, "E27-mm on: shore passes through: " + f2.ToJsonString());

            // ---- on: flying -> Water refuses "flying"; nobody is taken off
            var fly = Fresh("on-fly"); Party(fly, Duo);
            Send(fly, T(20, "unlock-flight", new JsonObject { ["territory"] = Field }));
            var up = Send(fly, T(21, "fly"));
            var wf = Send(fly, T(22, "water", swim));
            var still = fly.Runs.GetCharacter("owner", "character").Career.ClientTravel!;
            check((bool?)up["accepted"] == true && (bool?)wf["accepted"] == false && (string?)wf["reason"] == "flying" && wf["e27"] is null
                  && still.Passengers.ContainsKey("ally-a") && still.CompanionMounts.ContainsKey("ally-b"),
                "E27-mm on: swim while flying stays refused and keeps the party mounted: " + up.ToJsonString() + " " + wf.ToJsonString());

            // ---- on: dismount reports the own-mount member as released; off it does not
            var d1 = Fresh("on-dis"); Party(d1, Duo);
            var dis = Send(d1, T(30, "dismount", new JsonObject { ["seq"] = 7, ["onGround"] = true }));
            check((bool?)dis["accepted"] == true && Ids(dis["released"]).OrderBy(x => x, StringComparer.Ordinal).SequenceEqual(["ally-a", "ally-b"]) && Ids(dis["releasedCompanionMounts"]).SequenceEqual(["ally-b"]),
                "E27-mm on: dismount released = passenger + own-mount member: " + dis.ToJsonString());
            var d2 = Send(d1, T(31, "dismount", new JsonObject { ["seq"] = 8, ["onGround"] = true }));
            check((bool?)d2["accepted"] == false && (string?)d2["reason"] == "not-mounted" && d2["e27"] is null, "E27-mm on: second dismount is the plain not-mounted refusal: " + d2.ToJsonString());
            Environment.SetEnvironmentVariable(E27MountsMinionsHost.Switch, null);
            var d3 = Fresh("off-dis"); Party(d3, Duo);
            var dOff = Send(d3, T(32, "dismount", new JsonObject { ["seq"] = 9, ["onGround"] = true }));
            check(Ids(dOff["released"]).SequenceEqual(["ally-a"]) && dOff["e27"] is null, "E27-mm off: dismount released only the passenger (main behaviour): " + dOff.ToJsonString());

            // ---- on: other ops are byte-identical to the plain host (mount on a 1-seat mount, unknown op)
            Environment.SetEnvironmentVariable(E27MountsMinionsHost.Switch, "1");
            var g1 = Fresh("on-other-a"); var g2 = Fresh("on-other-b");
            var m1 = Send(g1, T(40, "unlock-mount", new JsonObject { ["mount"] = Gobu }));
            var m2 = JsonSerializer.SerializeToNode(g2.Host.Handle(T(40, "unlock-mount", new JsonObject { ["mount"] = Gobu }))!)!.AsObject();
            check(m1.ToJsonString() == m2.ToJsonString(), "E27-mm on: unlock-mount is unchanged: " + m1.ToJsonString());
            var notTravel = new JsonObject { ["type"] = "travel-sync" };
            check(JsonSerializer.Serialize(E27MountsMinionsHost.Wrap(g1.Runs, g1.Op, notTravel, g1.Host.Handle)) == JsonSerializer.Serialize(g2.Host.Handle(notTravel)),
                "E27-mm on: travel-sync passes through unchanged");
        }
        catch (Exception ex) { check(false, "E27-mm checks threw " + ex.GetType().Name + ": " + ex.Message); }
        finally { Environment.SetEnvironmentVariable(E27MountsMinionsHost.Switch, before); }
    }
}
