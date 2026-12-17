using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class HuntActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        string? flag = Environment.GetEnvironmentVariable(HuntBills.Switch);
        string? gc = Environment.GetEnvironmentVariable(CompanyActivityRules.Switch);
        try
        {
            Exercise(project, dir, check);
        }
        finally
        {
            Environment.SetEnvironmentVariable(HuntBills.Switch, flag);
            Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, gc);
        }
    }

    private static void Exercise(string project, string dir, Action<bool, string> check)
    {
        string scratch = Path.Combine(dir, "hunts-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(scratch);
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        using var runs = new RunService(catalog, Path.Combine(scratch, "synthetic.json"));
        static Career Dummy(string name, int rank = 9, string owner = "owner")
        {
            // Company state is test-only, deserialized through the same JsonInclude property as the server.
            var c = JsonSerializer.Deserialize<Career>(JsonSerializer.Serialize(new
            {
                ClientCompany = new ClientCompanyAccount(1, rank, 0, 1)
            }))!;
            c.CharacterId = name;
            c.OwnerId = owner;
            c.SelectedJobId = "MRD";
            c.Progress["MRD"] = new() { Level = 50 };
            c.UnlockedJobs.Add("MRD");
            c.ClientQuests = new() { Completed = [65847, 66217, 66220, 67100] };
            c.RewardedQuestIds = [.. c.ClientQuests.Completed];
            return c;
        }
        var original = Dummy("synthetic-a");
        var c = original;
        var now = DateTimeOffset.UnixEpoch.AddDays(4);
        var board = new RoomWarpState(128, new(94.3663f, 40.247f, 60.4801f), false, false, false, false, false, c.ClientQuests!.Completed);
        var here = board;
        var reports = new List<string>();
        var context = new ActivityContext(project, runs, id => new(id, c.OwnerId, c.CharacterId), () => c, () => here, () => now, reports.Add);
        Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, "1");
        Environment.SetEnvironmentVariable(HuntBills.Switch, "true");
        check(Attach(context) is null, "hunts literal opt-in only");
        Environment.SetEnvironmentVariable(HuntBills.Switch, "1");
        var table = Path.Combine(project, "data/original-client/e27-sys-hunts/hunts-table.json");
        var replay = HuntBills.SelfCheck(table);
        check(replay == "PASS 29 hunt-bill replay checks", replay);
        bool InvalidTable(Action<JsonObject> alter)
        {
            var root = JsonNode.Parse(File.ReadAllBytes(table))!.AsObject();
            alter(root);
            try { HuntBills.Parse(JsonSerializer.SerializeToElement(root)); }
            catch (InvalidDataException) { return true; }
            return false;
        }
        check(InvalidTable(x => x["arrLines"]![0]!["territoryId"] = 53), "hunts reject map in place of territory");
        check(InvalidTable(x => x["arrLines"]![1]!["sub"] = 0), "hunts reject duplicate line");
        check(InvalidTable(x => x["arrLines"]![3]!["fateId"] = 0), "hunts reject missing FATE");
        check(InvalidTable(x => x["boardScript"]!["boardEObj"]!["128"] = 2004440), "hunts reject mismatched board");
        var service = Attach(context)!;
        check(service.bills is not null && service.boards.Count == 3 && service.notes.Count == 540,
            "hunts load and join " + string.Join(", ", reports));
        check(service.bills!.Accept("synthetic-unposted", 0, 1, true) == "hunts-no-posting" &&
            service.bills.Accept("synthetic-unposted", 4, 51, true) == "hunts-no-posting", "hunts no unkeyed hold");
        var router = new ActivityRouter();
        router.Register(service);
        Reply Send(JsonObject request)
        {
            Reply? reply = null;
            if (!router.TryHandle("hunts-op", request, result => reply = (Reply)result) || reply is null)
                throw new InvalidOperationException("hunts route missing");
            return reply;
        }
        JsonObject Request(string op, int kind = 0, string? offer = null)
        {
            JsonObject obj = new() { ["type"] = "hunts-op", ["ctx"] = 7, ["op"] = op, ["orderType"] = kind };
            if (op is "board" or "accept") obj["instance"] = 4889754;
            if (offer != null) obj["offer"] = offer;
            return obj;
        }
        Reply Call(string op, int kind = 0, string? offer = null) => Send(Request(op, kind, offer));
        JsonElement Body(Reply reply) => reply.accepted ? JsonSerializer.SerializeToElement(reply.data)
            : throw new InvalidOperationException(reply.reason);
        string Quote(int type = 0) => Body(Call("board", type)).GetProperty("offer").GetString()!;
        HuntBills.Progress[] Progress(int kind = 0) => Body(Call("status", kind)).GetProperty("progress").Deserialize<HuntBills.Progress[]>()!;
        Reply Page(int page, bool company = false) => Send(new() { ["op"] = company ? "company-log" : "log", ["page"] = page });
        var empty = Attach(context with { Project = scratch })!;
        check(((Reply)empty.Handle(Request("board"))).reason == "hunts-unavailable" &&
            ((Reply)empty.Handle(new() { ["op"] = "log", ["page"] = 1 })).reason == "hunts-log-unavailable", "hunts missing data refuses");
        foreach (var json in new[] { "{}", """{"op":[],"ctx":false}""", """{"op":"board","ctx":18446744073709551615}""",
            """{"op":"accept","offer":{},"instance":"4889754","orderType":0}""", """{"op":"kill","count":3}""",
            """{"op":"claim","sub":0}""", """{"op":"log","page":1.5}""", """{"op":"status","orderType":0,"owner":"other"}""",
            """{"op":"status","orderType":0,"receipt":"k"}""", """{"op":"board","orderType":0,"instance":4889754,"order":1}""",
            """{"op":"board","orderType":0,"instance":4889754,"rank":9}""", """{"op":"post","order":1}""" })
            check(Send(JsonNode.Parse(json)!.AsObject()) is { accepted: false, reason: not null, type: "hunts-result" }, "hunts malformed or forged " + json);

        here = board with { Territory = 134 };
        var note = Body(Page(1));
        check(note.GetProperty("referenceOnly").GetBoolean() && note.GetProperty("row").GetInt32() == 30001 &&
            note.GetProperty("completedSourceQuests")[0].GetInt32() == 65847 &&
            note.GetProperty("targets")[0].GetProperty("candidateHere").GetBoolean(), "hunts class page and territory candidate");
        check(Body(Page(30, true)).GetProperty("row").GetInt32() == 1000030 && !Page(31, true).accepted, "hunts company page bounds");
        c.SelectedJobId = "WAR";
        c.UnlockedJobs.Add("WAR");
        check(Body(Page(1)).GetProperty("row").GetInt32() == 30001, "hunts promoted class uses parent");
        c.SelectedJobId = "MRD";
        here = board;
        Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, null);
        check(Call("board").reason == "hunts-rank" && !Page(1, true).accepted && Page(1).accepted,
            "hunts disabled company rules preserve class references only");
        Environment.SetEnvironmentVariable(CompanyActivityRules.Switch, "1");
        check(Call("board").reason == "hunts-no-posting" && Call("board", 1).reason == "hunts-order-type",
            "hunts no default posting and foreign board rejected");
        check(!service.Post(0, 51, now, now.AddDays(1)) && !service.Post(0, 1, now, now) &&
            !service.Post(0, 1, now.AddHours(1), now.AddDays(1)), "hunts reject mismatched, expired and future postings");
        check(service.Post(0, 1, now, now.AddDays(1)) && service.Post(4, 51, now, now.AddDays(7)) &&
            !service.Post(0, 2, now, now.AddDays(2)), "hunts independent nonoverlapping server postings");
        c = Dummy("low", 8);
        check(Call("board").reason == "hunts-rank", "hunts low rank");
        c = original;
        c.RewardedQuestIds.Remove(67100);
        check(Call("board").reason == "hunts-unlock-quest", "hunts no unpaid unlock");
        c.RewardedQuestIds.Add(67100);
        c.Progress["MRD"].Level = 49;
        check(Call("board").reason == "hunts-level", "hunts low level");
        c.Progress["MRD"].Level = 50;
        foreach (var invalid in new[] { board with { InCombat = true }, board with { InDuty = true }, board with { DeathReturning = true },
            board with { ZonePending = true }, board with { Mounted = true }, board with { Territory = 130 },
            board with { Feet = board.Feet + Vector3.UnitX * 8.01f }, board with { Feet = new(float.NaN, 0, 0) } })
        {
            here = invalid;
            check(!Call("board").accepted, "hunts unsafe or distant board refused");
        }
        here = board;
        string old = Quote();
        c = Dummy(original.CharacterId, owner: "other-owner");
        check(Call("accept", 0, old).reason == "hunts-stale-offer", "hunts quote bound to owner");
        c = original;
        string q = Quote();
        check(Call("accept", 0, old).reason == "hunts-stale-offer" && Call("accept", 4, q).reason == "hunts-stale-offer",
            "hunts outdated and wrong kind offer rejected");
        check(Call("accept", 0, q) is { accepted: true, ctx: 7 } && !Call("accept", 0, q).accepted &&
            Call("accept", 4, Quote(4)).accepted && Progress().Length == 5 && Progress(4).Length == 1, "hunts hold once per board");
        here = board with { Territory = 155, InCombat = true };
        void Observe(string id, int name = 785, int territory = 155, int? duty = null) => router.Observe(new(territory, name, id, duty));
        Observe("wrong-zone", territory: 53);
        Observe("wrong-name", 786);
        Observe("in-duty", duty: 1);
        Observe("duty/1/785");
        Observe("");
        check(Progress()[0].Kills == 0, "hunts no invalid actor, area, name or duty receipt");
        Observe("k1");
        Observe("k1");
        check(Progress()[0].Kills == 1, "hunts confirmed field defeat once");
        c = Dummy("synthetic-b");
        Observe("foreign");
        check(Progress().Length == 0, "hunts no cross-character data");
        here = board;
        check(Call("accept", 0, Quote()).accepted, "hunts independent second character");
        here = board with { Territory = 155 };
        Observe("k1");
        check(Progress()[0].Kills == 0, "hunts refuse another character's credited death receipt");
        c = original;
        Observe("k2");
        Observe("k3");
        Observe("k4");
        here = board with { Territory = 140 };
        Observe("missing-fate", 869, 140);
        check(Progress()[0] is { Kills: 3, Claimed: false } && Progress()[3].Kills == 0 &&
            service.bills!.FateUnknown == 1 && c.Gil == 0 && c.Progress["MRD"].Experience == 0, "hunts cap, no FATE credit and no payout");
        here = board with { Territory = 148 };
        Observe("unknown-placement", 2919, 148);
        check(Progress(4)[0].Kills == 0, "hunts no credit for unplaced weekly elite");
        now = now.AddDays(1);
        here = board;
        check(Progress().Length == 0 && Progress(4).Length == 1 && Call("board").reason == "hunts-no-posting",
            "hunts daily expiry independent of weekly");
        now = now.AddMinutes(-1);
        check(Progress().Length == 0 && Call("board").reason == "hunts-no-posting", "hunts no expiry reversal");
        now = now.AddMinutes(1);
        check(service.Post(0, 2, now, now.AddDays(1)), "hunts next period accepted");
        string expiring = Quote();
        now = now.AddDays(1);
        check(!Call("accept", 0, expiring).accepted && Progress().Length == 0, "hunts expired offer refused");
        now = now.AddDays(5);
        check(Progress(4).Length == 0, "hunts weekly expiry");
        Environment.SetEnvironmentVariable(HuntBills.Switch, null);
        check(!Page(1).accepted && Attach(context) is null, "hunts disabled");
    }
}
