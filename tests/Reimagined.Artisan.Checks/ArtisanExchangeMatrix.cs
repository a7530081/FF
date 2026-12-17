using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static class ArtisanExchangeMatrix
{
    public const string Approved = "65741,65675,65676,65828,65829,65830,65810,65811,65812,66146,66147," +
        "65745,65642,65671,66071,66123,66125,66113,66114,66116,65790,65791,65793,66135,66136,66138," +
        "65744,65540,65541,66644,66645,66646";

    internal static void Run(string project, string scratch, ItemCatalog items, StarterData starters, QuestCatalog source,
        TerritoryCatalog world, Func<Operation> op, Action<bool, string> check, Func<RunService, Career> get,
        Action<RunService, ArtisanClass> learn, Func<RunService, int, InventoryRequest> equip, bool sample)
    {
        var prior = Environment.GetEnvironmentVariable("OF_DOH_HANDIN");
        try
        {
            void Set(string list) => Environment.SetEnvironmentVariable("OF_DOH_HANDIN", list);
            Set("65675,65741");
            var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
            jobs.AttachArtisans(project, items);
            var data = jobs.Artisans!;
            ArtisanRouteGate Attach(QuestCatalog basis) => ArtisanRouteGate.Attach(basis, data, project, world, _ => {});
            var subset = Attach(source);
            check(subset.Contains(65741) && subset.Contains(65675) && !subset.Contains(65676),
                "whitelist accepts complete chains in any order");
            var duplicate = source.WithIsolatedTrial(data.HandIns.Single(r => r.Quest.Id == 65675).Quest);
            var collision = Attach(duplicate);
            check(!collision.Contains(65741) && collision.Catalog.Find(65741) == null,
                "existing trial collision prevents all exchange registrations");

            Set(Approved);
            var gate = Attach(source);
            check(gate.Catalog.Quests.Count == source.Quests.Count + 54 && !gate.Contains(66149), "exact matrix");
            using var manifest = JsonDocument.Parse(File.ReadAllText(Path.Combine(project,
                "work/codex/integration/artisan-front/handin-plans.json")));
            var plans = manifest.RootElement.GetProperty("quests").EnumerateArray().ToDictionary(p => p.GetProperty("questId").GetInt32());
            check(plans.Keys.ToHashSet().SetEquals(ArtisanCatalog.RequestedHandIns()), "32 reviewed plans only");
            var completed = 0;
            var different = 0;
            foreach (var cls in data.Classes)
            {
                var job = cls.Job.Id;
                using var s = new RunService(jobs, Path.Combine(scratch, $"matrix-{job}.json"), saveMode: SaveMode.Deferred);
                s.AttachItems(items, starters);
                s.AttachQuests(gate.Catalog);
                s.CreateCharacter(op(), "THM");
                s.GrantUnlockFlag(op(), "armoury");
                learn(s, cls);
                check(s.ArtisanToolChange(op(), equip(s, cls.ToolItem), true).Result.Accepted, "matrix tool " + job);
                var zone = 0;
                var feet = Vector3.Zero;
                long ctx = 1;
                var binding = gate.CreateHandIns(s, () => "character", () => zone, () => feet, () => ctx)!;
                var host = new QuestHost(s, _ => op(), _ => {}) { ArtisanHandIns = binding };

                foreach (var route in data.HandIns.Where(r => r.Class == cls && r.SupportsSingleExchange).OrderBy(r => r.Quest.Level))
                {
                    var q = route.Quest;
                    var plan = plans[q.Id].GetProperty("steps");
                    void Verify(bool ok, string note) => check(ok, $"matrix {q.Id} {note}");
                    while (get(s).Progress[job].Level < q.Level)
                    {
                        var level = get(s).Progress[job];
                        s.GrantCareerExperience(op(), job, RunService.CareerExperienceToNext(level.Level) - level.Experience);
                    }
                    void Move(int i)
                    {
                        zone = plan[i].GetProperty("territory").GetInt32();
                        var p = plan[i].GetProperty("position");
                        feet = new(p[0].GetSingle(), p[1].GetSingle(), p[2].GetSingle());
                    }
                    JsonObject Message(string action, long token = 0)
                    {
                        var row = plan[action == "artisan-offer" ? 0 : 1];
                        var scenes = row.GetProperty("scenes").EnumerateArray().Select(v => v.GetInt32()).ToArray();
                        if (action == "artisan-select") scenes = scenes[..1];
                        var m = new JsonObject
                        {
                            ["type"] = "quest-op", ["op"] = action, ["ctx"] = ++ctx, ["questId"] = q.Id, ["result"] = 1,
                            ["seq"] = row.GetProperty("seq").GetInt32(), ["npc"] = row.GetProperty("npc").GetInt32(),
                            ["instance"] = row.GetProperty("instance").GetInt32(), ["scene"] = scenes[^1],
                            ["scenes"] = JsonSerializer.SerializeToNode(scenes)
                        };
                        if (action == "artisan-confirm")
                        {
                            m["selectionCtx"] = token;
                            m["choice"] = q.Rewards.OptionalItems.Count - 1;
                        }
                        if (action == "artisan-select")
                        {
                            var picked = get(s).ClientInventory!.All().Where(p => p.Container != InvContainers.Equipped &&
                                p.Stack.ItemId == route.ItemId).Select(p => new
                                {
                                    container = p.Container, slot = p.Slot, itemId = p.Stack.ItemId, beforeCount = p.Stack.Quantity,
                                    quantity = route.Quantity / route.SelectionSlots, hq = p.Stack.Hq
                                }).ToArray();
                            Verify(picked.Length == route.SelectionSlots, "explicit inventory fixture");
                            m["selection"] = JsonSerializer.SerializeToNode(picked);
                        }
                        return m;
                    }
                    JsonElement Send(JsonObject request, bool expected, string note)
                    {
                        var response = JsonSerializer.SerializeToElement(host.Handle(JsonNode.Parse(request.ToJsonString())!.AsObject()));
                        Verify(response.GetProperty("accepted").GetBoolean() == expected &&
                            response.GetProperty("questId").GetInt32() == q.Id &&
                            response.GetProperty("op").GetString() == request["op"]!.GetValue<string>(),
                            note + " " + response.GetProperty("reason").GetString());
                        return response;
                    }
                    Move(0);
                    Verify(!gate.Allow(q.Id, "grant", new JsonObject(), zone, feet, () => s.GetQuestSnapshot(op())),
                        "normal quest grants cannot bypass registration");
                    var offer = Send(Message("artisan-offer"), true, "offer");
                    Verify(offer.GetProperty("entry").GetProperty("acceptJob").GetInt32() == cls.Job.SourceClassJobId &&
                        offer.GetProperty("entry").GetProperty("seq").GetInt32() == 255, "report stage");
                    Verify(s.GrantItem(op(), route.ItemId, route.Quantity).Result.Accepted, "seed exact required items");
                    if (q.IssuerNpc != q.ReceiverNpc)
                    {
                        different++;
                        var wrong = Message("artisan-select");
                        wrong["npc"] = q.IssuerNpc;
                        wrong["instance"] = plan[0].GetProperty("instance").GetInt32();
                        Send(wrong, false, "issuer cannot accept receiver delivery");
                    }
                    Move(1);
                    var invalid = Message("artisan-select");
                    invalid["scenes"] = new JsonArray(999);
                    Send(invalid, false, "wrong trade scene");
                    var before = get(s);
                    long Stage()
                    {
                        var sel = Message("artisan-select");
                        var output = Send(sel, true, "select");
                        Verify(output.GetProperty("reward").ValueKind == JsonValueKind.Null &&
                            get(s).ClientInventory!.Count(route.ItemId) == route.Quantity, "no early award");
                        return sel["ctx"]!.GetValue<long>();
                    }
                    var malformed = Message("artisan-confirm", Stage());
                    malformed["choice"] = q.Rewards.OptionalItems.Count == 0 ? 1 : -1;
                    Send(malformed, false, "missing or extra reward choice");
                    var success = Message("artisan-confirm", Stage());
                    var result = Send(success, true, "pay one transaction");
                    if (sample && q.Id is 66644 or 65675)
                        Console.WriteLine("MATRIX " + result.GetRawText());
                    Send(success, false, "repeated confirmation");
                    var after = get(s);
                    Verify(after.ClientInventory!.Count(route.ItemId) == 0 && after.RewardedQuestIds.Contains(q.Id) &&
                        after.Gil == before.Gil + q.Rewards.Gil && after.ClientQuests!.Completed.Contains(q.Id),
                        "exact currency and item deltas");
                    var loot = result.GetProperty("reward").GetProperty("loot");
                    Verify(loot.GetProperty("gil").GetInt64() == after.Gil, "client balance");
                    foreach (var change in loot.GetProperty("changed").EnumerateArray())
                    {
                        var container = change.GetProperty("c").GetInt32();
                        if (container == InvContainers.Gil) continue;
                        var state = after.ClientInventory!.Get(container, change.GetProperty("s").GetInt32());
                        Verify((state?.ItemId ?? 0) == change.GetProperty("item").GetInt32() &&
                            (state?.Quantity ?? 0) == change.GetProperty("qty").GetInt32(), "final slot state including reused slots");
                    }
                    completed++;
                }
            }
            check(completed == 32 && different == 5, "32 explicit transactions and five different receivers");
        }
        finally { Environment.SetEnvironmentVariable("OF_DOH_HANDIN", prior); }
    }
}
