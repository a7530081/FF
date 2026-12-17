// Included only by Test-Estate.ps1. These malformed inputs are confined to fresh synthetic careers.
#if ESTATE_FAULT_TESTS
using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;

namespace Reimagined.Runs;

public sealed partial class RunService
{
    internal static void EstateFaults(string project, string scratch, Action<bool, string> check)
    {
        var expected = Path.Combine(project, "work", "e27", "suite", "estate-transaction");
        if (!string.Equals(Path.GetFullPath(scratch), Path.GetFullPath(expected), StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Unexpected synthetic root");
        var data = EstateCatalog.Load(Path.Combine(project, EstateHost.CatalogPath));
        var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        var starters = StarterData.Load(project);
        const int board = 4387737, outdoor = 6686, permit = 6320;
        var valid = new ClientEstateState(1, board, 4, permit, [new EstateFurnishing(3, outdoor, true, null)]);
        var location = new RoomWarpState(339, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
        foreach (var mode in new[] { SaveMode.Deferred, SaveMode.WriteThrough })
        {
            var folder = Path.Combine(scratch, "faults-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(folder);
            using var service = new RunService(skills, Path.Combine(folder, "synthetic.json"), saveMode: mode);
            service.AttachItems(items, starters);
            var sequence = 0;
            Operation Op(string kind) => new($"fault-{kind}-{++sequence}", "fixture-owner", "fixture-main");
            service.CreateCharacter(Op("create"), "THM");
            service.CreateCharacter(Op("alt") with { CharacterId = "fixture-alt" }, "THM");
            service.CreateCharacter(Op("other") with { CharacterId = "fixture-other", OwnerId = "fixture-other-owner" }, "THM");
            var host = new EstateHost(service, data, Op, () => location,
                (actor, request, site) => new EstateApproval(actor, request, 1, site.Territory, true, PlacementLimit: 1));
            var status = new JsonObject { ["op"] = "status" };
            var get = new JsonObject { ["op"] = "retrieve", ["placard"] = board, ["revision"] = 4, ["token"] = 3 };
            void Inject(Action<Career> fault, string character = "fixture-main")
            {
                service.store.UpdateUntracked(character, state => { fault(state.Careers[character]); return true; });
                service.Flush();
            }
            string Snapshot() => service.store.Read(s => JsonSerializer.Serialize(s, Json.Options));
            void Denied(string reason, string label)
            {
                var before = Snapshot();
                var query = host.Handle(status);
                var result = host.Handle(get);
                check(!query.Accepted && query.Reason == reason && query.Estate is null && query.Storage is null &&
                    query.Gil is null && !result.Accepted && result.Reason == reason && result.Changed.Count == 0 &&
                    Snapshot() == before, $"{mode} rejects {label} without returning ambiguous records or altering balances");
            }

            Inject(c => c.ClientEstate = valid with { Furnishings = [valid.Furnishings[0], valid.Furnishings[0]] });
            Denied("estate-invalid-state", "two claims to a single object token");
            Inject(c => c.ClientEstate = valid with { Furnishings = [valid.Furnishings[0] with { Token = 42 }] });
            Denied("estate-invalid-state", "unissued object token");
            Inject(c => c.ClientEstate = valid with { Permit = 6323 });
            Denied("estate-invalid-state", "incompatible saved permit");
            Inject(c => c.ClientEstate = valid);
            Inject(c => c.ClientEstate = valid with { Ward = 2 }, "fixture-alt");
            Denied("estate-ownership-conflict", "a second personal plot for the owner");
            Inject(c => c.ClientEstate = null, "fixture-alt");
            Inject(c => c.ClientEstate = valid, "fixture-other");
            Denied("estate-ownership-conflict", "another owner claiming the same ward and board");
            Inject(c => c.ClientEstate = valid with { Ward = 2 }, "fixture-other");
            var claim = host.Handle(get);
            check(claim is { Accepted: true, Estate.Revision: 5, Estate.Furnishings.Count: 0, Changed.Count: 1 },
                $"{mode} valid claim and another owner's different ward");
            var source = claim.Changed.Single();
            var place = new JsonObject
            {
                ["op"] = "place", ["placard"] = board, ["revision"] = 5, ["item"] = outdoor,
                ["container"] = source.Container, ["slot"] = source.Slot,
                ["x"] = 1, ["y"] = 2, ["z"] = 3, ["yaw"] = 0
            };
            void SetItem(ItemStack stack) => Inject(c => c.ClientInventory!.Set(source.Container, source.Slot, stack));
            foreach (var (name, item) in new[]
            {
                ("appearance", new ItemStack { ItemId = outdoor, Look = new ItemLook(0, 1, 0) }),
                ("condition", new ItemStack { ItemId = outdoor, Condition = 29999 }),
                ("high quality", new ItemStack { ItemId = outdoor, Hq = true }),
                ("quantity", new ItemStack { ItemId = outdoor, Quantity = 2 })
            })
            {
                SetItem(item);
                var before = Snapshot();
                check(host.Handle(place).Reason == "estate-source-mismatch" && Snapshot() == before,
                    $"{mode} a transfer would lose {name} so the original stack is preserved");
            }
            SetItem(new ItemStack { ItemId = outdoor });
            var put = host.Handle(place);
            check(put is { Accepted: true, Estate.Revision: 6, Storage.Yard.Placed: 1, Changed.Count: 1 } &&
                put.Estate.Furnishings.Single().Token == 6 &&
                host.Handle(place).Reason == "estate-stale-revision" &&
                service.GetInventorySnapshot(Op("bag")).Slots.All(s => s.ItemId != outdoor),
                $"{mode} a valid replacement consumes one ordinary item under a new token");
        }
    }
}
#endif
