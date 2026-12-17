using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static class ArtisanHandInHostChecks
{
    internal static void Run(string project, string scratch, ItemCatalog items, StarterData starters, QuestCatalog source,
        TerritoryCatalog world, Func<Operation> op, Action<bool, string> check, Func<RunService, Career> get,
        Action<RunService, ArtisanClass> learn, Func<RunService, int, InventoryRequest> equip, bool sample)
    {
        var prior = Environment.GetEnvironmentVariable("OF_DOH_HANDIN");
        try
        {
            void Set(string? ids) => Environment.SetEnvironmentVariable("OF_DOH_HANDIN", ids);
            foreach (var bad in new[] { null, "", "1", "65741 ", " 65741", "65741,65741", "65741,66149", "65741,", "6574a", "６５７４１" })
            {
                Set(bad);
                check(ArtisanCatalog.RequestedHandIns().Length == 0, "no broad or malformed authorization");
            }
            Set("65741");
            var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
            jobs.AttachArtisans(project, items);
            ArtisanRouteGate Attach() => ArtisanRouteGate.Attach(source, jobs.Artisans, project, world, _ => {});
            foreach (var bad in new[] { "65675", "99999", "1", "66149", "65741,99999" })
            {
                Set(bad);
                var denied = Attach();
                check(denied.Catalog.Quests.Count == source.Quests.Count + 22 && !denied.Contains(65741),
                    "invalid list must preserve only introductions");
            }
            Set("65741");
            var gate = Attach();
            check(gate.Contains(65741) && !gate.Contains(65675) && gate.Catalog.Quests.Count == source.Quests.Count + 23,
                "one verified route");
            const int q = 65741, npc = 1000153, instance = 1141132, zone = 132;
            var site = world.Npcs.Find(zone, npc, instance)!.Position;
            var current = site;
            float facing = 1;
            long tick = 100, context = 0;
            int territory = zone;
            string character = "character";
            var cls = jobs.Artisans!.Find("CRP")!;
            using var service = new RunService(jobs, Path.Combine(scratch, "single-65741.json"), saveMode: SaveMode.Deferred);
            service.AttachQuests(gate.Catalog);
            service.AttachItems(items, starters);
            service.CreateCharacter(op(), "THM");
            service.GrantUnlockFlag(op(), "armoury");
            learn(service, cls);
            var binding = gate.CreateHandIns(service, () => character, () => territory, () => current, () => tick, () => facing)!;
            var host = new QuestHost(service, _ => op(), _ => {}) { ArtisanHandIns = binding };
            JsonObject Request(string kind, long token = 0)
            {
                var offer = kind == "artisan-offer"; var confirm = kind == "artisan-confirm"; var cancel = kind == "artisan-cancel";
                var scene = offer ? 0 : confirm ? 100 : 1;
                var msg = new JsonObject
                {
                    ["type"] = "quest-op", ["ctx"] = ++context, ["questId"] = q, ["op"] = kind, ["seq"] = offer ? 0 : 255,
                    ["npc"] = npc, ["instance"] = instance, ["scene"] = scene, ["result"] = cancel ? 0 : 1,
                    ["scenes"] = confirm ? new JsonArray(1, 100) : new JsonArray(scene)
                };
                if (confirm || cancel) msg["selectionCtx"] = token;
                if (confirm) msg["choice"] = -1;
                return msg;
            }
            bool Send(JsonObject m, bool ok, string reason, bool print = false)
            {
                var reply = JsonSerializer.SerializeToElement(host.Handle(JsonNode.Parse(m.ToJsonString())!.AsObject()));
                var result = reply.GetProperty("accepted").GetBoolean();
                check(result == ok && reply.GetProperty("op").GetString() == m["op"]!.GetValue<string>(),
                    reason + " " + reply.GetProperty("reason").GetString());
                if (print && sample) Console.WriteLine("ARTISAN_HANDIN " + reply.GetRawText());
                return result;
            }
            host.Handle(new JsonObject { ["type"] = "quest-grant", ["quests"] = new JsonArray(q) });
            check(!get(service).ClientQuests!.Completed.Contains(q), "test-aid grant blocked without an expansion delegate");
            Send(Request("accept"), false, "ordinary offer");
            Send(Request("artisan-offer"), false, "wrong current job");
            check(service.ArtisanToolChange(op(), equip(service, cls.ToolItem), true).Result.Accepted, "65741 tool");
            var first = Request("artisan-offer");
            first["instance"] = instance + 1;
            Send(first, false, "wrong offer instance");
            Send(Request("artisan-offer"), true, "verified offer", true);
            Send(Request("artisan-offer"), false, "offer replay");
            Send(Request("artisan-confirm", 1), false, "confirmation without selection");
            Send(Request("artisan-select"), false, "missing selection");
            check(service.GrantItem(op(), 5361, 3).Result.Accepted, "seed selected stack");
            var startingBalance = get(service).Gil;
            JsonObject Select()
            {
                var slot = get(service).ClientInventory!.All().Single(c => c.Stack.ItemId == 5361);
                var m = Request("artisan-select");
                m["selection"] = new JsonArray(new JsonObject
                {
                    ["container"] = slot.Container, ["slot"] = slot.Slot, ["itemId"] = 5361,
                    ["quantity"] = 1, ["beforeCount"] = slot.Stack.Quantity, ["hq"] = false
                });
                return m;
            }
            long Stage(bool print = false)
            {
                var msg = Select();
                Send(msg, true, "stage without payment", print);
                return msg["ctx"]!.GetValue<long>();
            }
            void NotSettled(int expected = 3)
            {
                var c = get(service);
                check(c.ClientInventory!.Count(5361) == expected && c.Gil == startingBalance &&
                    c.ClientQuests!.Active.ContainsKey(q) && !c.RewardedQuestIds.Contains(q), "no early or stale payment");
            }
            foreach (var bad in new[] { "container", "slot", "itemId", "beforeCount", "quantity", "hq" })
            {
                var malformed = Select();
                malformed["selection"]![0]![bad] = 90000;
                Send(malformed, false, "bad selected " + bad);
            }
            var trick = Select();
            trick["cancelled"] = false;
            Send(trick, false, "forbidden metadata");
            var replay = Select();
            Send(replay, true, "stage for replay");
            Send(replay, false, "select replay");
            Send(Request("artisan-confirm", replay["ctx"]!.GetValue<long>()), false, "replayed context no longer active");
            var token = Stage();
            Send(Request("artisan-cancel", token), true, "cancel", true);
            Send(Request("artisan-confirm", token), false, "cancelled");
            NotSettled();
            token = Stage();
            Send(Request("complete"), false, "ordinary completion");
            Send(Request("artisan-confirm", token), false, "intervening event");
            token = Stage();
            Send(Request("artisan-confirm", token - 1), false, "wrong context");
            Send(Request("artisan-confirm", token), false, "invalid confirmation consumed");
            token = Stage();
            var badChoice = Request("artisan-confirm", token);
            badChoice["choice"] = 0;
            Send(badChoice, false, "unconfirmed choice");
            token = Stage();
            character = "another";
            Send(Request("artisan-confirm", token), false, "different character");
            character = "character";
            token = Stage();
            current = site + Vector3.UnitX;
            Send(Request("artisan-confirm", token), false, "walked within NPC range");
            current = site;
            token = Stage();
            facing += 1;
            Send(Request("artisan-confirm", token), false, "turned away");
            token = Stage();
            territory++;
            Send(Request("artisan-confirm", token), false, "left the zone");
            territory = zone;
            token = Stage();
            tick += 3601;
            Send(Request("artisan-confirm", token), false, "confirmation expired");
            token = Stage();
            binding.Invalidate();
            Send(Request("artisan-confirm", token), false, "event interrupted");
            token = Stage();
            binding.ResetSession();
            Send(Request("artisan-confirm", token), false, "new session cannot confirm old selection");
            context = 0;
            token = Stage();
            check(token == 1, "fresh front can restart the context counter");
            Send(Request("artisan-cancel", token), true, "cancel fresh selection");
            token = Stage();
            var malformedHeader = Request("artisan-confirm", token);
            malformedHeader["ctx"] = "invalid";
            host.Handle(malformedHeader);
            Send(Request("artisan-confirm", token), false, "failed parsing invalidates the pending selection");
            token = Stage();
            Set("1");
            Send(Request("artisan-confirm", token), false, "disabled before payment");
            Set("65741");
            NotSettled();
            token = Stage();
            check(service.GrantItem(op(), 5361, 1).Result.Accepted, "stack changed");
            Send(Request("artisan-confirm", token), false, "stale stack");
            NotSettled(4);
            token = Stage();
            check(service.GrantItem(op(), 5056, 1).Result.Accepted, "other slot changed");
            Send(Request("artisan-confirm", token), false, "stale inventory");
            NotSettled(4);
            token = Stage(true);
            NotSettled(4);
            var final = Request("artisan-confirm", token);
            Send(final, true, "reward confirmation", true);
            Send(final, false, "confirmation replay");
            Send(Request("artisan-confirm", token), false, "reuse old token");
            var paid = get(service);
            check(paid.ClientInventory!.Count(5361) == 3 && paid.ClientQuests!.Completed.Contains(q) &&
                paid.RewardedQuestIds.Contains(q) && paid.Gil == startingBalance + gate.Catalog.Find(q)!.Rewards.Gil,
                "settled exact selection once");
        }
        finally { Environment.SetEnvironmentVariable("OF_DOH_HANDIN", prior); }
    }
}
