using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class SaucerGamesActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        var wasSaucer = Environment.GetEnvironmentVariable(SaucerSwitch);
        var wasGames = Environment.GetEnvironmentVariable(Switch);
        try
        {
            var scratch = Path.Combine(dir, "saucer-games-" + Guid.NewGuid().ToString("N"));
            if (Path.Exists(scratch)) throw new IOException("New test directory required");
            Directory.CreateDirectory(scratch);
            Exercise(project, scratch, check);
        }
        catch (Exception ex)
        {
            check(false, "Saucer games replay stopped: " + ex.GetType().Name + " " + ex.Message);
        }
        finally
        {
            Environment.SetEnvironmentVariable(SaucerSwitch, wasSaucer);
            Environment.SetEnvironmentVariable(Switch, wasGames);
        }
    }

    private static void Exercise(string project, string scratch, Action<bool, string> check)
    {
        using var runs = new RunService(JobData.LoadManifest(Path.Combine(project, "data/jobs")),
            Path.Combine(scratch, "synthetic.json"));
        const string owner = "saucer-games-owner", first = "games-a";
        var actor = runs.CreateCharacter(new("saucer-games-create", owner, first), "THM").Career;
        actor.ClientQuests = new();
        actor.ClientSaucer = new() { Balance = 79, Revision = 1 };
        actor.Gil = 100;
        var log = actor.ClientQuests.Completed;
        var name = first;
        var now = DateTimeOffset.UnixEpoch;
        var here = new RoomWarpState(144, new(54.2457f, 21.3473f, 80.3082f), false, false, false, false, false, log);
        var seat = here;
        var diagnostics = new List<string>();
        var context = new ActivityContext(project, runs, label => new(label, owner, name), () => actor,
            () => here, () => now, diagnostics.Add);
        Environment.SetEnvironmentVariable(SaucerSwitch, "1");
        Environment.SetEnvironmentVariable(Switch, null);
        check(Attach(context) == null, "games off by default");
        Environment.SetEnvironmentVariable(Switch, "1");
        Environment.SetEnvironmentVariable(SaucerSwitch, null);
        check(Attach(context) == null, "games require base service");
        Environment.SetEnvironmentVariable(SaucerSwitch, "1");
        check(Attach(context with { Project = scratch }) == null && diagnostics.Count == 1, "reject missing sources");

        var service = Attach(context) ?? throw new InvalidDataException("Station catalogue failed");
        var router = new ActivityRouter();
        void Mount(SaucerGamesActivity replacement)
        {
            service = replacement;
            router = new();
            router.Register(service);
        }
        Mount(service);
        Reply Call(object body)
        {
            var message = JsonSerializer.SerializeToNode(body)!.AsObject();
            message["type"] = "saucer-games-op";
            message["ctx"] = 38;
            Reply? reply = null;
            if (!router.TryHandle("saucer-games-op", message, result => reply = (Reply)result) ||
                reply is not { ctx: 38, type: "saucer-games-result" })
                throw new InvalidDataException("Invalid reply");
            return reply;
        }

        JsonObject Data(Reply reply) => reply.accepted && reply.data != null
            ? JsonSerializer.SerializeToNode(reply.data)!.AsObject()
            : throw new InvalidDataException("Rejected " + reply.op + " " + reply.reason);
        string Ticket(Reply reply) => Data(reply)["ticket"]!.GetValue<string>();
        Reply Prepare(int placement = 7742737) => Call(new { op = "table.prepare", placement });
        Reply Start(string ticket) => Call(new { op = "table.start", ticket });
        Reply Leave(string ticket) => Call(new { op = "table.leave", ticket });
        Reply Discard(string ticket, int tile) => Call(new { op = "table.discard", ticket, tile });
        Reply Tsumo(string ticket) => Call(new { op = "table.tsumo", ticket });
        string Wallet() => JsonSerializer.Serialize(new { actor.Gil, actor.ClientSaucer });
        void Unlock(int id) { log.Add(id); actor.RewardedQuestIds.Add(id); }

        check(!Call(new { op = "invalid-action" }).accepted, "unknown action rejected");
        check(Prepare().reason == "saucer-locked", "base quest required");
        log.Add(65970);
        check(Prepare().reason == "saucer-locked", "completed-only entry cannot bypass formal completion");
        Unlock(65970);
        check(Prepare().reason == "table-locked", "table quest required");
        log.Add(68737);
        check(Prepare().reason == "table-locked", "unpaid table quest rejected");
        Unlock(68737);
        check(!Prepare(7780979).accepted && !Prepare(2009669).accepted, "wrong placement and base ID denied");
        var prepared = Ticket(Prepare());
        check(!Tsumo(prepared).accepted && !Discard(prepared, 0).accepted && !Prepare().accepted, "confirmation required");
        check(!Call(new { op = "table.start", ticket = prepared, seed = 0 }).accepted, "no chosen random seed");
        check(!Call(new { op = "table.start", ticket = prepared, territory = 144 }).accepted, "no trusted position from input");
        var turn = Start(prepared);
        var view = Data(turn);
        var own = view["hand"]!["tiles"]!.AsArray().Select(t => t!.GetValue<int>()).ToArray();
        check(own.Length == 14 && own.Distinct().Count() == 14 && view["hand"]!["remaining"]!.GetValue<int>() == 69,
            "production shuffle and live wall");
        check(view["hand"]!.AsObject().All(p => p.Key is "tiles" or "discards" or "remaining" or "canTsumo" or
            "outcome" or "winner" or "shapes"), "only public tiles and own hand");
        var token = Ticket(turn);
        check(!Start(prepared).accepted && !Start(token).accepted, "start once");
        check(!Discard(token, Enumerable.Range(0, 136).First(n => !own.Contains(n))).accepted, "cannot discard hidden tile");
        check(!Call(new { op = "table.discard", ticket = token, tile = "0" }).accepted &&
            !Call(new { op = "table.discard", ticket = token, tile = 4294967296L }).accepted &&
            !Call(new { op = "table.discard", ticket = token, tile = true }).accepted, "strict tile values");
        check(!Call(new { op = "table.tsumo", ticket = token, winner = 0 }).accepted, "forged winner rejected");
        var competing = new Reply[2];
        Parallel.For(0, 2, i => competing[i] = Discard(token, own[0]));
        var accepted = competing.Single(r => r.accepted);
        check(competing.Count(r => r.reason == "stale-ticket") == 1 && !Leave(token).accepted, "one discard per ticket");
        check(Ticket(accepted) == Data(Call(new { op = "status" }))["practice"]!["ticket"]!.GetValue<string>(),
            "refresh can recover after lost reply");
        check(Leave(Ticket(accepted)).accepted && !Leave(Ticket(accepted)).accepted, "single leave");

        foreach (var bad in new[] { seat with { Territory = 388 }, seat with { Feet = new(float.NaN, 0, 0) },
            seat with { Feet = seat.Feet + new Vector3(4.1f, 0, 0) }, seat with { InCombat = true },
            seat with { InDuty = true }, seat with { Mounted = true }, seat with { DeathReturning = true },
            seat with { ZonePending = true }, seat with { CompletedQuests = new HashSet<int> { 65970 } } })
        {
            token = Ticket(Prepare());
            here = bad;
            check(!Start(token).accepted, "location or quest change cancels practice");
            here = seat;
            check(!Start(token).accepted, "stale ticket cannot revive");
        }
        token = Ticket(Prepare());
        actor.ClientSaucer.TicketId = "pending";
        check(Start(token).reason == "saucer-busy", "active ticket blocks a table");
        actor.ClientSaucer.TicketId = null;
        token = Ticket(Prepare());
        name = "different";
        check(!Start(token).accepted, "operation mismatch");
        name = first;
        token = Ticket(Prepare());
        actor.CharacterId = name = "games-b";
        check(Start(token).reason == "character-changed", "new actor has no access");
        actor.CharacterId = name = first;
        check(!Start(token).accepted, "original ticket invalidated");
        token = Ticket(Prepare());
        now = now.AddMinutes(5);
        check(Start(token).reason == "ticket-expired", "idle ticket expires at boundary");
        token = Ticket(Prepare());
        now = now.AddSeconds(-1);
        check(Start(token).reason == "ticket-expired", "clock rollback");
        token = Ticket(Prepare());
        Environment.SetEnvironmentVariable(Switch, null);
        check(!Start(token).accepted, "switch off while seated");
        Environment.SetEnvironmentVariable(Switch, "1");
        check(!Start(token).accepted, "re-enable cannot revive a ticket");
        token = Ticket(Prepare());
        Mount(Attach(context)!);
        check(!Start(token).accepted, "reconnecting clears practice");
        foreach (var bad in new[] { "null", "0.5", "-1", "1e60", "[]", "{}", "\"42\"", "true" })
        {
            var message = JsonNode.Parse("{\"type\":\"saucer-games-op\",\"op\":\"status\",\"ctx\":" + bad + "}")!.AsObject();
            check(service.Handle(message) is Reply { accepted: false }, "bad context " + bad);
        }
        check(service.Handle(new JsonObject()) is Reply { accepted: false } &&
            service.Handle(null!) is Reply { accepted: false }, "missing route fields");

        var original = Wallet();
        foreach (var station in service.stations.Values.Where(s => s.Machine != null))
        {
            here = seat with { Territory = station.Territory, Feet = station.Point };
            for (int i = 0; i < 3; ++i)
            {
                var data = Data(Call(new { op = "challenge.inspect", placement = station.Placement, difficulty = i }));
                var rules = data["rules"]!;
                check(!data["playable"]!.GetValue<bool>() && (station.Machine == 2359301
                    ? rules["attempts"]!.GetValue<int>() == i + 4 && rules["speed"] == null
                    : rules["speed"]!.GetValue<string>() == new[] { "非常快", "快", "慢" }[i] && rules["attempts"] == null),
                    $"challenge {station.Placement} tier {i}");
            }
            check(!Call(new { op = "challenge.inspect", placement = station.Placement, difficulty = 3 }).accepted &&
                !Call(new { op = "challenge.inspect", placement = station.Placement, difficulty = 0, gauge = 0 }).accepted,
                "no bogus tier or hit");
            check(!Call(new { op = "challenge.clear", placement = station.Placement, prize = 5 }).accepted,
                "no claim or payment");
            here = seat;
            check(!Call(new { op = "challenge.inspect", placement = station.Placement, difficulty = 1 }).accepted,
                "no off-site challenge");
        }
        check(!Call(new { op = "fashion.inspect" }).accepted, "fashion requires own unlock");
        Unlock(68617);
        actor.ClientInventory = new();
        foreach (int slot in new[] { 0, 1, 2, 5, 11, 12, 13 })
            actor.ClientInventory.Set(InvContainers.Equipped, slot, new ItemStack { ItemId = slot + 1 });
        var fashion = Data(Call(new { op = "fashion.inspect" }))["rules"]!;
        check(fashion["slots"]!.AsArray().Count == 11 && fashion["worn"]!.ToJsonString() == "[0,2,11,12]",
            "equipped slots exclude offhand, waist and soul crystal");
        check(!Call(new { op = "fashion.inspect", score = 100 }).accepted, "no reported fashion score");
        actor.ClientStore = new() { Minions = [0, 1, 3] };
        check(Data(Call(new { op = "minions.inspect" }))["missing"]!.GetValue<string>() == "three-owned-species",
            "two valid minions");
        actor.ClientStore.Minions.Add(5);
        check(Data(Call(new { op = "minions.inspect" }))["rules"]!["rosterReady"]!.GetValue<bool>(),
            "three valid minions");
        check(!Call(new { op = "minions.inspect", roster = new[] { 1, 3, 5 } }).accepted, "no custom roster");
        check(Data(Call(new { op = "race.inspect" }))["rules"]!["tutorial"]!.GetValue<int>() == 481 &&
            Call(new { op = "race.inspect", rank = 2 }).accepted && Call(new { op = "race.inspect", rank = 14 }).accepted &&
            !Call(new { op = "race.inspect", rank = 1 }).accepted && !Call(new { op = "race.inspect", rank = 15 }).accepted,
            "distinct tutorial and ranked entry checks");
        foreach (var pool in new[] { 36, 37, 38 })
            check(Data(Call(new { op = "gate.inspect", pool }))["rules"]!["events"]!.AsArray().Count == 3,
                "three scheduled candidates in pool " + pool);
        check(!Call(new { op = "gate.inspect", pool = 39 }).accepted &&
            !Call(new { op = "gate.inspect", pool = 36, time = 20 }).accepted, "no injected GATE time");

        // Reconstruct the three supplied random.Random(seed) walls for seeds 0, 41 and 11.
        // Digest the complete ordered [action,seat,physical tile] tuples against solo-hand/replay.json.
        (int Base, int Table, int Draws, int? Winner, string? Shape, string Wall, string Hash)[] fixtures =
        [
            (2009669, 0, 57, 0, "七對子",
                "2C4C5E797F1D036831367119590E412B35063A176D323B6F7616526955582F4B2E04641002866343300F77147D6105496525702653732234155B6E875623130D3E75855439456C1E1C481808291F833F5F0050330B015C072184383D461A514E28377E6A473C2A57095D7B271280815A4420664F0C60782411401B74724A2D7A4D677C82420A6B62",
                "448ABC3A51ACDA695AEA68BAECEE46B871EC61836CF52D4623A003EA96C7CD98"),
            (2009707, 1, 63, 2, "standard-shape",
                "36273130185F687352356F3D774560415B5951234E7B7C2C4485501E74257D723A0E6C8467214C051A79572B422D6A0882143E29000139402F5666197E874365110A811D323F80340B0D5A33266E6917494D03701C7522061671120C6D7A8647103C5D2E76091B5E2437044B640F074A4F58532015285C7813387F6B541F6302834648622A3B5561",
                "FEDE888FF6F439C9D553BF4ED8FF9C2CC2FF912E23BC54D4040AB914A02E5EDE"),
            (2009708, 2, 70, null, null,
                "375F506F866C222C6B7D7C7083803C09275A1C601652216D3E3572177A100E857B1F633D2A060F5C8136402E137515112B690C4D4A661A5D2D6564495661451B570248315947330D686224415B2820554634236E3A0A54003F25761D42194B38293B03741E7F040708436A014F14784E5E537E324C0551587167440B1226391884792F3082877773",
                "8BA2DFF6A0ED3BB7007644313ABBDE27AEF60E68340A65C3EF868B6A4BE77084")
        ];
        foreach (var sample in fixtures)
        {
            var events = new List<object[]>();
            Mount(new SaucerGamesActivity(context, service.stations,
                () => Convert.FromHexString(sample.Wall).Select(b => (int)b).ToArray(),
                (action, who, tile) => events.Add([action, who, tile])));
            var table = service.stations.Values.Single(s => s.BaseId == sample.Base);
            here = seat with { Feet = table.Point };
            var confirm = Prepare(table.Placement);
            check(Data(confirm)["table"]!.GetValue<int>() == sample.Table, "native table " + sample.Table);
            var current = Start(Ticket(confirm));
            var game = service.visit!.Game!;
            check(!Tsumo(Ticket(current)).accepted, "unmatched self-draw refused");
            var valid = game.Conserved();
            for (int i = 0; i < 19 && game.Outcome == null; i++)
            {
                current = game.CanDrawWin ? Tsumo(Ticket(current)) : Discard(Ticket(current), game.TestChoice());
                valid &= current.accepted && game.Conserved();
            }
            var digest = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(events)));
            check(valid && digest == sample.Hash && game.Remaining == 70 - sample.Draws && game.Winner == sample.Winner &&
                (sample.Shape == null ? game.Outcome == "exhaustive-draw" :
                    game.Outcome == "closed-self-draw" && game.Forms.SequenceEqual(new[] { sample.Shape })),
                $"full action history, result and conservation at table {sample.Table}");
            token = Ticket(current);
            check(!Discard(token, 0).accepted && !Tsumo(token).accepted && Leave(token).accepted, "closed hand cannot replay");
        }
        int[] wall = Enumerable.Range(0, 136).ToArray();
        for (var i = 0; i < 4; ++i)
            (wall[i * 4], wall[108 + i]) = (wall[108 + i], wall[i * 4]);
        var winds = new Hand(wall);
        check(winds.Discard(108) && winds.Conserved() && winds.Outcome == "four-identical-first-winds",
            "same first wind across four seats");
        int[] thirteen = [0, 1, 32, 36, 68, 72, 104, 108, 112, 116, 120, 124, 128, 132];
        check(Hand.Shapes(thirteen).SequenceEqual(new[] { "國士無雙" }), "thirteen orphans");
        int[] dual = [0, 1, 4, 5, 8, 9, 12, 13, 16, 17, 20, 21, 24, 25];
        check(Hand.Shapes(dual).SequenceEqual(new[] { "standard-shape", "七對子" }), "ambiguous closed hand");
        wall[0] = wall[1];
        bool duplicateDenied = false;
        try { _ = new Hand(wall); } catch (InvalidDataException) { duplicateDenied = true; }
        check(duplicateDenied, "physical tile uniqueness");
        check(original == Wallet() && diagnostics.Count == 1, "wallet and revision unchanged, no host exceptions");
    }
}
